/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.Context;
import android.os.ParcelFileDescriptor;
import android.system.ErrnoException;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructPollfd;
import android.util.Log;
import java.io.DataInputStream;
import java.io.EOFException;
import java.io.FileDescriptor;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.Socket;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.strongswan.android.logic.CharonVpnService;

/**
 * Per-app TUN packet multiplexer and user-space TCP/UDP/DNS proxy router.
 *
 * <p>When no installed application has a valid proxy assignment, {@link #attach} takes the
 * zero-overhead fast path and returns {@code systemTun.detachFd()} directly to strongSwan.
 * Otherwise it interposes an {@code AF_UNIX SOCK_DGRAM} socketpair between {@code systemTun}
 * and native {@code charon}, forwarding non-proxied traffic unmodified to {@code charon} and
 * routing proxied UIDs fail-closed through their configured SOCKS5 or HTTP/HTTPS proxy.
 */
public final class TunProxyMux {
  public static final int TUN_MTU = 1280;
  public static final int TCP_MSS = TUN_MTU - 40;
  public static final int READ_BUFFER_BYTES = 65535;
  public static final int MAX_OUTBOUND_BUFFER = 131072;
  public static final int MAX_TCP_SESSIONS = 128;
  public static final int MAX_UDP_SESSIONS = 128;
  public static final int DIAL_TIMEOUT_MS = 8000;
  public static final long TCP_IDLE_TIMEOUT_MS = 180_000L;
  public static final long UDP_IDLE_TIMEOUT_MS = 60_000L;
  public static final long FIN_WAIT_TIMEOUT_MS = 15_000L;
  public static final long TCP_RTO_MS = 300L;
  private static final int SOCKET_BUF_BYTES = 2 * 1024 * 1024;

  private static final Object ACTIVE_LOCK = new Object();
  private static volatile TunProxyMux active;

  private final ParcelFileDescriptor systemTun;
  private final ParcelFileDescriptor muxPfd;
  private final FileDescriptor pipeReadFd;
  private final FileDescriptor pipeWriteFd;
  private final Object tunWriteLock = new Object();
  private final Object muxWriteLock = new Object();
  private final Router router;
  private volatile UidResolver uidResolver;
  private volatile boolean closed;
  private Thread tunReaderThread;
  private Thread muxToTunThread;

  private TunProxyMux(
      CharonVpnService service,
      ParcelFileDescriptor systemTun,
      ParcelFileDescriptor muxPfd,
      FileDescriptor pipeReadFd,
      FileDescriptor pipeWriteFd,
      UidResolver initialResolver) {
    this.systemTun = systemTun;
    this.muxPfd = muxPfd;
    this.pipeReadFd = pipeReadFd;
    this.pipeWriteFd = pipeWriteFd;
    this.uidResolver = initialResolver;
    final Context appContext =
        service.getApplicationContext() != null ? service.getApplicationContext() : service;

    PacketSink sink =
        new PacketSink() {
          @Override
          public void toTun(byte[] packet, int len) {
            writeFd(systemTun.getFileDescriptor(), tunWriteLock, packet, len);
          }

          @Override
          public void toCharon(byte[] packet, int len) {
            writeFd(muxPfd.getFileDescriptor(), muxWriteLock, packet, len);
          }
        };

    RouteLookup lookup =
        new RouteLookup() {
          @Override
          public RouteMatch resolveIpv4(
              int proto, int srcIp, int srcPort, int dstIp, int dstPort, boolean isTcpSyn) {
            UidResolver r = uidResolver;
            if (r == null || r.isEmpty()) return null;
            int uid = r.resolveUid(proto, srcIp, srcPort, dstIp, dstPort, isTcpSyn);
            ProxyPolicy.ProxyEntry entry = r.proxyForUid(uid);
            return entry == null ? null : new RouteMatch(uid, entry);
          }

          @Override
          public boolean isProxiedIpv6(
              int proto, byte[] srcIp, int srcPort, byte[] dstIp, int dstPort) {
            UidResolver r = uidResolver;
            return r != null && r.isProxiedIpv6(proto, srcIp, srcPort, dstIp, dstPort);
          }
        };

    this.router =
        new Router(
            sink,
            lookup,
            ProxyClient.androidProtector(service),
            ProxyClient.androidResolver(appContext),
            msg -> Log.w("Evgenium", msg));
  }

  public static int attach(CharonVpnService service, ParcelFileDescriptor systemTun) {
    synchronized (ACTIVE_LOCK) {
      closeCurrentLocked();
      if (service == null || systemTun == null) {
        closePfdQuietly(systemTun);
        return -1;
      }
      UidResolver resolver = UidResolver.load(service);
      if (resolver.isEmpty()) {
        return systemTun.detachFd();
      }

      FileDescriptor charonSide = new FileDescriptor();
      FileDescriptor muxSide = new FileDescriptor();
      ParcelFileDescriptor charonPfd = null;
      ParcelFileDescriptor muxPfd = null;
      FileDescriptor[] pipe = null;
      try {
        Os.socketpair(OsConstants.AF_UNIX, OsConstants.SOCK_DGRAM, 0, charonSide, muxSide);
        tuneSocketBuf(charonSide);
        tuneSocketBuf(muxSide);
        charonPfd = ParcelFileDescriptor.dup(charonSide);
        muxPfd = ParcelFileDescriptor.dup(muxSide);
        pipe = Os.pipe();
      } catch (Throwable t) {
        Log.e("Evgenium", "mux_attach_" + t.getClass().getSimpleName());
        closePfdQuietly(charonPfd);
        closePfdQuietly(muxPfd);
        closePipeQuietly(pipe);
        closePfdQuietly(systemTun);
        return -1;
      } finally {
        closeRawFdQuietly(charonSide);
        closeRawFdQuietly(muxSide);
      }

      TunProxyMux mux =
          new TunProxyMux(service, systemTun, muxPfd, pipe[0], pipe[1], resolver);
      active = mux;
      mux.start();
      return charonPfd.detachFd();
    }
  }

  public static void closeCurrent() {
    synchronized (ACTIVE_LOCK) {
      closeCurrentLocked();
    }
  }

  private static void closeCurrentLocked() {
    TunProxyMux cur = active;
    if (cur != null) {
      active = null;
      cur.close();
    }
  }

  public static boolean isActive() {
    TunProxyMux cur = active;
    return cur != null && !cur.closed;
  }

  public static void reloadRoutes(Context context) {
    TunProxyMux cur = active;
    if (cur != null && !cur.closed && context != null) {
      cur.reload(context);
    }
  }

  private void reload(Context context) {
    UidResolver prev = this.uidResolver;
    UidResolver next = UidResolver.load(context);
    this.uidResolver = next;

    Map<Integer, ProxyPolicy.ProxyEntry> oldMap = prev.uidToProxyMap();
    Map<Integer, ProxyPolicy.ProxyEntry> newMap = next.uidToProxyMap();
    Set<Integer> changedUids = new HashSet<>();
    for (Map.Entry<Integer, ProxyPolicy.ProxyEntry> entry : oldMap.entrySet()) {
      Integer uid = entry.getKey();
      ProxyPolicy.ProxyEntry updated = newMap.get(uid);
      if (!Objects.equals(entry.getValue(), updated)) {
        changedUids.add(uid);
      }
    }
    if (!changedUids.isEmpty()) {
      router.closeSessionsForUids(changedUids);
    }
  }

  private void start() {
    tunReaderThread = new Thread(this::tunReaderLoop, "evgenium-tun-mux-in");
    muxToTunThread = new Thread(this::muxToTunLoop, "evgenium-tun-mux-out");
    tunReaderThread.start();
    muxToTunThread.start();
  }

  private void tunReaderLoop() {
    byte[] buf = new byte[READ_BUFFER_BYTES];
    StructPollfd[] pollFds = new StructPollfd[2];
    pollFds[0] = new StructPollfd();
    pollFds[0].fd = systemTun.getFileDescriptor();
    pollFds[0].events = (short) OsConstants.POLLIN;
    pollFds[1] = new StructPollfd();
    pollFds[1].fd = pipeReadFd;
    pollFds[1].events = (short) OsConstants.POLLIN;

    while (!closed) {
      try {
        int rc = Os.poll(pollFds, -1);
        if (rc <= 0 || closed) continue;
        if ((pollFds[1].revents & (OsConstants.POLLIN | OsConstants.POLLERR | OsConstants.POLLHUP))
            != 0) {
          break;
        }
        if ((pollFds[0].revents & (OsConstants.POLLERR | OsConstants.POLLHUP | OsConstants.POLLNVAL))
            != 0) {
          break;
        }
        if ((pollFds[0].revents & OsConstants.POLLIN) != 0) {
          int n = Os.read(systemTun.getFileDescriptor(), buf, 0, buf.length);
          if (n <= 0) break;
          router.onTunPacket(buf, n);
        }
      } catch (ErrnoException e) {
        if (e.errno == OsConstants.EINTR || e.errno == OsConstants.EAGAIN) continue;
        if (!closed) Log.w("Evgenium", "mux_tun_read_errno_" + e.errno);
        break;
      } catch (Throwable t) {
        if (!closed) Log.w("Evgenium", "mux_tun_read_" + t.getClass().getSimpleName());
        break;
      }
    }
  }

  private void muxToTunLoop() {
    byte[] buf = new byte[READ_BUFFER_BYTES];
    StructPollfd[] pollFds = new StructPollfd[2];
    pollFds[0] = new StructPollfd();
    pollFds[0].fd = muxPfd.getFileDescriptor();
    pollFds[0].events = (short) OsConstants.POLLIN;
    pollFds[1] = new StructPollfd();
    pollFds[1].fd = pipeReadFd;
    pollFds[1].events = (short) OsConstants.POLLIN;

    while (!closed) {
      try {
        int rc = Os.poll(pollFds, -1);
        if (rc <= 0 || closed) continue;
        if ((pollFds[1].revents & (OsConstants.POLLIN | OsConstants.POLLERR | OsConstants.POLLHUP))
            != 0) {
          break;
        }
        if ((pollFds[0].revents & (OsConstants.POLLERR | OsConstants.POLLHUP | OsConstants.POLLNVAL))
            != 0) {
          break;
        }
        if ((pollFds[0].revents & OsConstants.POLLIN) != 0) {
          int n = Os.read(muxPfd.getFileDescriptor(), buf, 0, buf.length);
          if (n <= 0) break;
          writeFd(systemTun.getFileDescriptor(), tunWriteLock, buf, n);
        }
      } catch (ErrnoException e) {
        if (e.errno == OsConstants.EINTR || e.errno == OsConstants.EAGAIN) continue;
        if (!closed) Log.w("Evgenium", "mux_charon_read_errno_" + e.errno);
        break;
      } catch (Throwable t) {
        if (!closed) Log.w("Evgenium", "mux_charon_read_" + t.getClass().getSimpleName());
        break;
      }
    }
    if (!closed) {
      closeCurrentAsync();
    }
  }

  private void closeCurrentAsync() {
    Thread t =
        new Thread(
            () -> {
              synchronized (ACTIVE_LOCK) {
                if (active == TunProxyMux.this) {
                  active = null;
                }
              }
              close();
            },
            "evgenium-mux-close");
    t.setDaemon(true);
    t.start();
  }

  private void writeFd(FileDescriptor fd, Object lock, byte[] data, int len) {
    if (closed || fd == null || len <= 0) return;
    synchronized (lock) {
      if (closed) return;
      try {
        int off = 0;
        while (off < len && !closed) {
          int written = Os.write(fd, data, off, len - off);
          if (written <= 0) break;
          off += written;
        }
      } catch (ErrnoException | IOException ignored) {
      }
    }
  }

  private void close() {
    if (closed) return;
    closed = true;
    try {
      Os.write(pipeWriteFd, new byte[] {1}, 0, 1);
    } catch (Throwable ignored) {
    }
    router.close();
    Thread self = Thread.currentThread();
    joinQuietly(tunReaderThread, self);
    joinQuietly(muxToTunThread, self);
    closePfdQuietly(muxPfd);
    closePfdQuietly(systemTun);
    closeRawFdQuietly(pipeReadFd);
    closeRawFdQuietly(pipeWriteFd);
  }

  private static void joinQuietly(Thread t, Thread self) {
    if (t != null && t != self) {
      try {
        t.join(800);
      } catch (InterruptedException ignored) {
        Thread.currentThread().interrupt();
      }
    }
  }

  private static void tuneSocketBuf(FileDescriptor fd) {
    try {
      Os.setsockoptInt(fd, OsConstants.SOL_SOCKET, OsConstants.SO_SNDBUF, SOCKET_BUF_BYTES);
    } catch (Throwable ignored) {
    }
    try {
      Os.setsockoptInt(fd, OsConstants.SOL_SOCKET, OsConstants.SO_RCVBUF, SOCKET_BUF_BYTES);
    } catch (Throwable ignored) {
    }
  }

  private static void closePfdQuietly(ParcelFileDescriptor pfd) {
    if (pfd != null) {
      try {
        pfd.close();
      } catch (IOException ignored) {
      }
    }
  }

  private static void closeRawFdQuietly(FileDescriptor fd) {
    if (fd != null && fd.valid()) {
      try {
        Os.close(fd);
      } catch (Throwable ignored) {
      }
    }
  }

  private static void closePipeQuietly(FileDescriptor[] pipe) {
    if (pipe != null) {
      for (FileDescriptor fd : pipe) {
        closeRawFdQuietly(fd);
      }
    }
  }

  // ---- Pure-Java Protocol Engine (testable in JVM without Android TUN/socketpair) ----

  public interface PacketSink {
    void toTun(byte[] packet, int len);

    void toCharon(byte[] packet, int len);
  }

  public interface Logger {
    void log(String message);
  }

  public static final class RouteMatch {
    public final int uid;
    public final ProxyPolicy.ProxyEntry proxy;

    public RouteMatch(int uid, ProxyPolicy.ProxyEntry proxy) {
      this.uid = uid;
      this.proxy = proxy;
    }
  }

  public interface RouteLookup {
    RouteMatch resolveIpv4(
        int proto, int srcIp, int srcPort, int dstIp, int dstPort, boolean isTcpSyn);

    boolean isProxiedIpv6(int proto, byte[] srcIp, int srcPort, byte[] dstIp, int dstPort);
  }

  private static final class TcpKey {
    final int srcIp, srcPort, dstIp, dstPort;
    final int hash;

    TcpKey(int srcIp, int srcPort, int dstIp, int dstPort) {
      this.srcIp = srcIp;
      this.srcPort = srcPort;
      this.dstIp = dstIp;
      this.dstPort = dstPort;
      int h = srcIp;
      h = 31 * h + srcPort;
      h = 31 * h + dstIp;
      h = 31 * h + dstPort;
      this.hash = h;
    }

    @Override
    public boolean equals(Object o) {
      if (this == o) return true;
      if (!(o instanceof TcpKey)) return false;
      TcpKey k = (TcpKey) o;
      return srcIp == k.srcIp && srcPort == k.srcPort && dstIp == k.dstIp && dstPort == k.dstPort;
    }

    @Override
    public int hashCode() {
      return hash;
    }
  }

  private static final class UdpKey {
    final int srcIp, srcPort;
    final String proxyId;
    final int hash;

    UdpKey(int srcIp, int srcPort, String proxyId) {
      this.srcIp = srcIp;
      this.srcPort = srcPort;
      this.proxyId = proxyId;
      int h = srcIp;
      h = 31 * h + srcPort;
      h = 31 * h + proxyId.hashCode();
      this.hash = h;
    }

    @Override
    public boolean equals(Object o) {
      if (this == o) return true;
      if (!(o instanceof UdpKey)) return false;
      UdpKey k = (UdpKey) o;
      return srcIp == k.srcIp && srcPort == k.srcPort && proxyId.equals(k.proxyId);
    }

    @Override
    public int hashCode() {
      return hash;
    }
  }

  private static final class UnackedSeg {
    final int seq;
    final byte[] payload;
    final int flags;
    long lastSentMs;
    int retries;

    UnackedSeg(int seq, byte[] payload, int flags, long lastSentMs, int retries) {
      this.seq = seq;
      this.payload = payload;
      this.flags = flags;
      this.lastSentMs = lastSentMs;
      this.retries = retries;
    }

    int seqLen() {
      return payload.length > 0 ? payload.length : ((flags & IpPacket.TCP_FIN) != 0 ? 1 : 0);
    }
  }

  private static final class QueuedUdp {
    final int dstIp;
    final int dstPort;
    final byte[] payload;
    final byte[] origPacket;
    final int origLen;

    QueuedUdp(int dstIp, int dstPort, byte[] payload, byte[] origPacket, int origLen) {
      this.dstIp = dstIp;
      this.dstPort = dstPort;
      this.payload = payload;
      this.origPacket = origPacket;
      this.origLen = origLen;
    }
  }

  public static final class Router implements AutoCloseable {
    private static final byte[] EMPTY = new byte[0];
    private static final int DNS_FALLBACK_IP = 0x01010101; // 1.1.1.1

    private final PacketSink sink;
    private final RouteLookup routeLookup;
    private final ProxyClient.SocketProtector protector;
    private final ProxyClient.AddressResolver addressResolver;
    private final Logger logger;

    private final ConcurrentHashMap<TcpKey, TcpSession> tcpSessions = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<UdpKey, UdpSession> udpSessions = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, Long> socks5UdpFailedUntilMs = new ConcurrentHashMap<>();

    private final ThreadPoolExecutor dialExecutor;
    private final ThreadPoolExecutor udpDialExecutor;
    private final ExecutorService ioExecutor;
    private final ScheduledExecutorService timerExecutor;
    private volatile long lastIcmpMs;
    private volatile boolean closed;

    public Router(
        PacketSink sink,
        RouteLookup routeLookup,
        ProxyClient.SocketProtector protector,
        ProxyClient.AddressResolver addressResolver,
        Logger logger) {
      this.sink = sink;
      this.routeLookup = routeLookup;
      this.protector = protector;
      this.addressResolver = addressResolver;
      this.logger = logger != null ? logger : msg -> {};

      this.dialExecutor =
          new ThreadPoolExecutor(
              16,
              16,
              30L,
              TimeUnit.SECONDS,
              new LinkedBlockingQueue<>(128),
              daemonFactory("evgenium-proxy-dial"),
              new ThreadPoolExecutor.AbortPolicy());
      this.dialExecutor.allowCoreThreadTimeOut(true);
      this.udpDialExecutor =
          new ThreadPoolExecutor(
              8,
              8,
              30L,
              TimeUnit.SECONDS,
              new LinkedBlockingQueue<>(64),
              daemonFactory("evgenium-proxy-udp-dial"),
              new ThreadPoolExecutor.AbortPolicy());
      this.udpDialExecutor.allowCoreThreadTimeOut(true);
      this.ioExecutor = Executors.newCachedThreadPool(daemonFactory("evgenium-proxy-io"));
      this.timerExecutor =
          Executors.newSingleThreadScheduledExecutor(daemonFactory("evgenium-proxy-timer"));
      this.timerExecutor.scheduleWithFixedDelay(
          this::maintenanceTick, 100L, 100L, TimeUnit.MILLISECONDS);
    }

    private static ThreadFactory daemonFactory(String prefix) {
      AtomicInteger seq = new AtomicInteger();
      return r -> {
        Thread t = new Thread(r, prefix + "-" + seq.incrementAndGet());
        t.setDaemon(true);
        return t;
      };
    }

    private static long nowMs() {
      return System.nanoTime() / 1_000_000L;
    }

    public int activeTcpCount() {
      return tcpSessions.size();
    }

    public int activeUdpCount() {
      return udpSessions.size();
    }

    public void onTunPacket(byte[] packet, int len) {
      if (closed || packet == null || len <= 0) return;
      int ver = IpPacket.version(packet, len);
      if (ver == 6) {
        handleIpv6(packet, len);
        return;
      }
      if (!IpPacket.isIpv4(packet, len)) {
        sink.toCharon(packet, len);
        return;
      }
      if (IpPacket.isFragmented(packet)) {
        sink.toCharon(packet, len);
        return;
      }

      int ihl = IpPacket.ihlBytes(packet);
      int totalLen = IpPacket.totalLength(packet);
      int proto = IpPacket.protocol(packet);
      int srcIp = IpPacket.srcIp(packet);
      int dstIp = IpPacket.dstIp(packet);

      if (proto == IpPacket.PROTO_TCP && IpPacket.isTcp(packet, len)) {
        int srcPort = IpPacket.srcPort(packet, ihl);
        int dstPort = IpPacket.dstPort(packet, ihl);
        if (IpPacket.isReservedOrVpnInternal(dstIp)) {
          sink.toCharon(packet, len);
          return;
        }
        int flags = IpPacket.tcpFlags(packet, ihl);
        boolean isSyn =
            (flags & IpPacket.TCP_SYN) != 0 && (flags & IpPacket.TCP_ACK) == 0;
        TcpKey key = new TcpKey(srcIp, srcPort, dstIp, dstPort);
        TcpSession existing = tcpSessions.get(key);
        if (existing != null && !isSyn) {
          existing.onTunSegment(packet, ihl, totalLen);
          return;
        }
        RouteMatch match = routeLookup.resolveIpv4(proto, srcIp, srcPort, dstIp, dstPort, isSyn);
        if (match == null) {
          sink.toCharon(packet, len);
          return;
        }
        if (!isSyn) {
          if (existing != null) {
            existing.onTunSegment(packet, ihl, totalLen);
          } else if ((flags & IpPacket.TCP_RST) == 0) {
            // Stray non-SYN packet for a proxied UID with no session: reply RST (fail closed)
            int ackSeq = IpPacket.tcpSeq(packet, ihl) + Math.max(0, totalLen - ihl - IpPacket.tcpHeaderLen(packet, ihl));
            if ((flags & IpPacket.TCP_FIN) != 0) ackSeq += 1;
            int rstSeq = (flags & IpPacket.TCP_ACK) != 0 ? IpPacket.tcpAck(packet, ihl) : 0;
            byte[] rst =
                IpPacket.buildTcpPacket(
                    dstIp,
                    srcIp,
                    dstPort,
                    srcPort,
                    rstSeq,
                    ackSeq,
                    IpPacket.TCP_RST | ((flags & IpPacket.TCP_ACK) == 0 ? IpPacket.TCP_ACK : 0),
                    0,
                    null,
                    null,
                    0,
                    0);
            sink.toTun(rst, rst.length);
          }
          return;
        }
        handleTcpSyn(key, match.uid, match.proxy, packet, ihl, totalLen);
        return;
      }

      if (proto == IpPacket.PROTO_UDP && IpPacket.isUdp(packet, len)) {
        int srcPort = IpPacket.srcPort(packet, ihl);
        int dstPort = IpPacket.dstPort(packet, ihl);
        boolean isDns = dstPort == 53;
        boolean reservedDst = IpPacket.isReservedOrVpnInternal(dstIp);
        // Reserved/loopback/multicast bypasses proxy EXCEPT UDP/53 to VPN internal DNS if ever hit
        if (reservedDst && (!isDns || (dstIp & 0xFF000000) == 0x7F000000 || (dstIp & 0xF0000000) == 0xE0000000)) {
          sink.toCharon(packet, len);
          return;
        }
        RouteMatch match = routeLookup.resolveIpv4(proto, srcIp, srcPort, dstIp, dstPort, false);
        if (match == null) {
          sink.toCharon(packet, len);
          return;
        }
        handleUdp(match.uid, match.proxy, packet, ihl, totalLen);
        return;
      }

      sink.toCharon(packet, len);
    }

    private void handleIpv6(byte[] packet, int len) {
      if (!IpPacket.isIpv6(packet, len)) {
        sink.toCharon(packet, len);
        return;
      }
      int nextHdr = IpPacket.ipv6NextHeader(packet);
      if ((nextHdr == IpPacket.PROTO_TCP || nextHdr == IpPacket.PROTO_UDP) && len >= 44) {
        byte[] srcIp = IpPacket.ipv6SrcAddr(packet);
        byte[] dstIp = IpPacket.ipv6DstAddr(packet);
        int srcPort = IpPacket.u16(packet, 40);
        int dstPort = IpPacket.u16(packet, 42);
        if (routeLookup.isProxiedIpv6(nextHdr, srcIp, srcPort, dstIp, dstPort)) {
          // Drop IPv6 from proxied UIDs (fail closed; never leak outside proxy)
          return;
        }
      }
      sink.toCharon(packet, len);
    }

    private void handleTcpSyn(
        TcpKey key,
        int uid,
        ProxyPolicy.ProxyEntry proxy,
        byte[] packet,
        int ihl,
        int totalLen) {
      int incomingIsn = IpPacket.tcpSeq(packet, ihl);
      int peerWs = IpPacket.parseTcpWindowScale(packet, ihl, totalLen);
      TcpSession existing = tcpSessions.get(key);
      if (existing != null) {
        if (existing.matchesSameSyn(incomingIsn)) {
          existing.onDuplicateSyn();
          return;
        }
        // Rapid port reuse or stale session: close silently without RST and replace
        tcpSessions.remove(key, existing);
        existing.closeSilently();
      }
      if (tcpSessions.size() >= MAX_TCP_SESSIONS) {
        evictOldestTcp();
        if (tcpSessions.size() >= MAX_TCP_SESSIONS) {
          sendRstForSyn(key, incomingIsn);
          return;
        }
      }
      TcpSession session = new TcpSession(key, uid, proxy, incomingIsn, peerWs);
      tcpSessions.put(key, session);
      try {
        dialExecutor.execute(session::dialAndRun);
      } catch (Throwable rejected) {
        tcpSessions.remove(key, session);
        session.failClosedWithRst();
      }
    }

    private void sendRstForSyn(TcpKey key, int incomingIsn) {
      byte[] rst =
          IpPacket.buildTcpPacket(
              key.dstIp,
              key.srcIp,
              key.dstPort,
              key.srcPort,
              0,
              incomingIsn + 1,
              IpPacket.TCP_RST | IpPacket.TCP_ACK,
              0,
              null,
              null,
              0,
              0);
      sink.toTun(rst, rst.length);
    }

    private void evictOldestTcp() {
      TcpSession oldest = null;
      for (TcpSession s : tcpSessions.values()) {
        if (oldest == null || s.lastActivityMs < oldest.lastActivityMs) {
          oldest = s;
        }
      }
      if (oldest != null && tcpSessions.remove(oldest.key, oldest)) {
        oldest.failClosedWithRst();
      }
    }

    private void handleUdp(
        int uid, ProxyPolicy.ProxyEntry proxy, byte[] packet, int ihl, int totalLen) {
      int srcIp = IpPacket.srcIp(packet);
      int dstIp = IpPacket.dstIp(packet);
      int srcPort = IpPacket.srcPort(packet, ihl);
      int dstPort = IpPacket.dstPort(packet, ihl);
      int udpLen = IpPacket.udpLength(packet, ihl);
      int payloadLen = udpLen - 8;
      byte[] payload =
          payloadLen > 0
              ? Arrays.copyOfRange(packet, ihl + 8, ihl + 8 + payloadLen)
              : EMPTY;

      if (ProxyPolicy.PROTOCOL_HTTP_HTTPS.equals(proxy.protocol)) {
        if (dstPort == 53 && payloadLen > 0) {
          byte[] origCopy = Arrays.copyOf(packet, totalLen);
          submitDnsOverTcp(proxy, srcIp, srcPort, dstIp, dstPort, payload, origCopy, totalLen, true);
        } else if (dstPort == 443) {
          sendPortUnreachableRateLimited(packet, totalLen);
        }
        return;
      }

      // SOCKS5
      Long failedUntil = socks5UdpFailedUntilMs.get(proxy.id);
      if (failedUntil != null && nowMs() < failedUntil) {
        if (dstPort == 53 && payloadLen > 0) {
          byte[] origCopy = Arrays.copyOf(packet, totalLen);
          submitDnsOverTcp(proxy, srcIp, srcPort, dstIp, dstPort, payload, origCopy, totalLen, false);
        } else if (dstPort == 443) {
          sendPortUnreachableRateLimited(packet, totalLen);
        }
        return;
      }

      UdpKey ukey = new UdpKey(srcIp, srcPort, proxy.id);
      UdpSession session = udpSessions.get(ukey);
      if (session == null) {
        if (udpSessions.size() >= MAX_UDP_SESSIONS) {
          evictOldestUdp();
        }
        UdpSession created = new UdpSession(ukey, uid, proxy);
        UdpSession raced = udpSessions.putIfAbsent(ukey, created);
        if (raced == null) {
          session = created;
          try {
            udpDialExecutor.execute(session::openAndRun);
          } catch (Throwable rejected) {
            udpSessions.remove(ukey, session);
            session.closeQuietly();
            if (dstPort == 53 && payloadLen > 0) {
              submitDnsOverTcp(
                  proxy,
                  srcIp,
                  srcPort,
                  dstIp,
                  dstPort,
                  payload,
                  Arrays.copyOf(packet, totalLen),
                  totalLen,
                  false);
            } else if (dstPort == 443) {
              sendPortUnreachableRateLimited(packet, totalLen);
            }
            return;
          }
        } else {
          session = raced;
        }
      }
      byte[] origCopy = (dstPort == 53 || dstPort == 443) ? Arrays.copyOf(packet, totalLen) : null;
      session.enqueueOrSend(dstIp, dstPort, payload, origCopy, totalLen);
    }

    private void evictOldestUdp() {
      UdpSession oldest = null;
      for (UdpSession s : udpSessions.values()) {
        if (oldest == null || s.lastActivityMs < oldest.lastActivityMs) {
          oldest = s;
        }
      }
      if (oldest != null && udpSessions.remove(oldest.key, oldest)) {
        oldest.closeQuietly();
      }
    }

    private void submitDnsOverTcp(
        ProxyPolicy.ProxyEntry proxy,
        int srcIp,
        int srcPort,
        int origDstIp,
        int dstPort,
        byte[] query,
        byte[] origPacket,
        int origLen,
        boolean sendIcmpOnHttpReject) {
      try {
        ioExecutor.execute(
            () -> {
              int targetIp =
                  IpPacket.isReservedOrVpnInternal(origDstIp) ? DNS_FALLBACK_IP : origDstIp;
              try (ProxyClient.TcpTunnel tunnel =
                  ProxyClient.connectTcp(
                      proxy, targetIp, 53, DIAL_TIMEOUT_MS, protector, addressResolver)) {
                tunnel.socket.setSoTimeout(DIAL_TIMEOUT_MS);
                byte[] framed = new byte[2 + query.length];
                framed[0] = (byte) ((query.length >>> 8) & 0xFF);
                framed[1] = (byte) (query.length & 0xFF);
                System.arraycopy(query, 0, framed, 2, query.length);
                tunnel.out.write(framed);
                tunnel.out.flush();

                DataInputStream din = new DataInputStream(tunnel.in);
                int respLen = din.readUnsignedShort();
                if (respLen <= 0 || respLen > 65535) return;
                byte[] resp = new byte[respLen];
                din.readFully(resp);
                byte[] udpReply =
                    IpPacket.buildUdpPacket(
                        origDstIp, srcIp, dstPort, srcPort, resp, 0, resp.length);
                sink.toTun(udpReply, udpReply.length);
              } catch (ProxyClient.HttpStatusException e) {
                if (sendIcmpOnHttpReject && origPacket != null) {
                  sendPortUnreachableRateLimited(origPacket, origLen);
                }
              } catch (IOException e) {
                if (sendIcmpOnHttpReject && origPacket != null) {
                  sendPortUnreachableRateLimited(origPacket, origLen);
                }
              }
            });
      } catch (Throwable ignored) {
      }
    }

    private void sendPortUnreachableRateLimited(byte[] origPacket, int origLen) {
      long now = nowMs();
      if (now - lastIcmpMs < 25L) return;
      lastIcmpMs = now;
      byte[] icmp = IpPacket.buildIcmpUnreachable(origPacket, origLen, 3, 3);
      if (icmp != null) {
        sink.toTun(icmp, icmp.length);
      }
    }

    public void closeSessionsForUids(Set<Integer> uids) {
      if (uids == null || uids.isEmpty()) return;
      for (Iterator<Map.Entry<TcpKey, TcpSession>> it = tcpSessions.entrySet().iterator();
          it.hasNext(); ) {
        TcpSession s = it.next().getValue();
        if (uids.contains(s.uid)) {
          it.remove();
          s.failClosedWithRst();
        }
      }
      for (Iterator<Map.Entry<UdpKey, UdpSession>> it = udpSessions.entrySet().iterator();
          it.hasNext(); ) {
        UdpSession s = it.next().getValue();
        if (uids.contains(s.uid)) {
          it.remove();
          s.closeQuietly();
        }
      }
    }

    private void maintenanceTick() {
      if (closed) return;
      long now = nowMs();
      for (TcpSession s : tcpSessions.values()) {
        s.onTimer(now);
      }
      for (UdpSession s : udpSessions.values()) {
        if (now - s.lastActivityMs > UDP_IDLE_TIMEOUT_MS || s.isControlClosed()) {
          if (udpSessions.remove(s.key, s)) {
            s.closeQuietly();
          }
        }
      }
    }

    @Override
    public void close() {
      if (closed) return;
      closed = true;
      timerExecutor.shutdownNow();
      dialExecutor.shutdownNow();
      udpDialExecutor.shutdownNow();
      for (TcpSession s : tcpSessions.values()) {
        s.closeSilently();
      }
      tcpSessions.clear();
      for (UdpSession s : udpSessions.values()) {
        s.closeQuietly();
      }
      udpSessions.clear();
      ioExecutor.shutdownNow();
    }

    private enum TcpState {
      SYN_RECEIVED,
      SYN_SENT_BACK,
      ESTABLISHED,
      CLOSE_WAIT_PROXY,
      FIN_WAIT_APP,
      LAST_ACK,
      CLOSED
    }

    private final class TcpSession {
      final TcpKey key;
      final int uid;
      final ProxyPolicy.ProxyEntry proxy;
      final int appIsn;
      final int sndIsn;
      final boolean useWs;
      final int sndScale;
      final int rcvScale;
      final long createdMs;

      volatile long lastActivityMs;
      long finWaitStartedMs;

      TcpState state = TcpState.SYN_RECEIVED;
      int rcvNxt;
      int sndUna;
      int sndNxt;
      int sndWnd = 65535;

      ProxyClient.TcpTunnel tunnel;

      // Bounded async outbound buffer (systemTun -> proxy)
      final byte[] outBuf = new byte[MAX_OUTBOUND_BUFFER];
      int outHead;
      int outTail;
      int outLen;
      boolean writerScheduled;
      boolean wasZeroWindow;
      boolean finReceivedFromApp;
      boolean shutdownOutputStarted;
      boolean outputShutdown;
      boolean proxyEof;

      // Retransmit queue (proxy -> systemTun)
      final ArrayDeque<UnackedSeg> unacked = new ArrayDeque<>();
      int unackedBytes;

      TcpSession(
          TcpKey key,
          int uid,
          ProxyPolicy.ProxyEntry proxy,
          int appIsn,
          int peerWs) {
        this.key = key;
        this.uid = uid;
        this.proxy = proxy;
        this.appIsn = appIsn;
        this.rcvNxt = appIsn + 1;
        this.sndIsn = ThreadLocalRandom.current().nextInt();
        this.sndUna = this.sndIsn;
        this.sndNxt = this.sndIsn + 1;
        this.useWs = peerWs >= 0;
        this.sndScale = this.useWs ? Math.min(14, peerWs) : 0;
        this.rcvScale = this.useWs ? 2 : 0;
        this.createdMs = nowMs();
        this.lastActivityMs = this.createdMs;
      }

      synchronized boolean matchesSameSyn(int seq) {
        return state != TcpState.CLOSED && appIsn == seq;
      }

      synchronized void onDuplicateSyn() {
        lastActivityMs = nowMs();
        if (state == TcpState.SYN_SENT_BACK) {
          sendSynAckLocked();
        }
      }

      private int currentRcvWndLocked() {
        int avail = Math.max(0, MAX_OUTBOUND_BUFFER - outLen);
        int wnd = Math.min(65535, avail >>> rcvScale);
        if (wnd == 0) wasZeroWindow = true;
        return wnd;
      }

      private void sendSynAckLocked() {
        byte[] opts;
        if (useWs) {
          opts =
              new byte[] {
                0x02,
                0x04,
                (byte) (TCP_MSS >>> 8),
                (byte) (TCP_MSS & 0xFF),
                0x01,
                0x03,
                0x03,
                (byte) rcvScale
              };
        } else {
          opts =
              new byte[] {
                0x02, 0x04, (byte) (TCP_MSS >>> 8), (byte) (TCP_MSS & 0xFF)
              };
        }
        // RFC 7323: window field in SYN and SYN-ACK is never scaled
        int initialWnd = Math.min(65535, MAX_OUTBOUND_BUFFER);
        byte[] pkt =
            IpPacket.buildTcpPacket(
                key.dstIp,
                key.srcIp,
                key.dstPort,
                key.srcPort,
                sndIsn,
                rcvNxt,
                IpPacket.TCP_SYN | IpPacket.TCP_ACK,
                initialWnd,
                opts,
                null,
                0,
                0);
        sink.toTun(pkt, pkt.length);
      }

      void dialAndRun() {
        ProxyClient.TcpTunnel opened;
        try {
          opened =
              ProxyClient.connectTcp(
                  proxy, key.dstIp, key.dstPort, DIAL_TIMEOUT_MS, protector, addressResolver);
        } catch (IOException e) {
          logger.log("proxy_dial_failed_" + e.getClass().getSimpleName());
          tcpSessions.remove(key, this);
          failClosedWithRst();
          return;
        }
        synchronized (this) {
          if (closed || state == TcpState.CLOSED || tcpSessions.get(key) != this) {
            ProxyClient.closeQuietly(opened.socket);
            return;
          }
          this.tunnel = opened;
          this.state = TcpState.SYN_SENT_BACK;
          this.lastActivityMs = nowMs();
          sendSynAckLocked();
        }
        try {
          ioExecutor.execute(this::runUpstreamReader);
        } catch (Throwable rejected) {
          tcpSessions.remove(key, this);
          failClosedWithRst();
        }
      }

      private boolean isFullyClosedBothDirectionsLocked() {
        return proxyEof
            && sndUna == sndNxt
            && finReceivedFromApp
            && outLen == 0
            && outputShutdown;
      }

      void onTunSegment(byte[] pkt, int ihl, int totalLen) {
        byte[] replyToSend = null;
        boolean closeNow = false;
        boolean closeAfterReply = false;
        synchronized (this) {
          if (state == TcpState.CLOSED) return;
          lastActivityMs = nowMs();
          int flags = IpPacket.tcpFlags(pkt, ihl);
          if ((flags & IpPacket.TCP_RST) != 0) {
            closeNow = true;
          } else {
            if ((flags & IpPacket.TCP_ACK) != 0) {
              int ackNum = IpPacket.tcpAck(pkt, ihl);
              int rawWnd = IpPacket.tcpWindow(pkt, ihl);
              if (state == TcpState.SYN_SENT_BACK && ackNum == sndIsn + 1) {
                sndUna = ackNum;
                sndWnd = rawWnd << sndScale;
                state = TcpState.ESTABLISHED;
                notifyAll();
              } else if (state != TcpState.SYN_RECEIVED) {
                sndWnd = rawWnd << sndScale;
                if (IpPacket.seqGt(ackNum, sndUna) && IpPacket.seqLe(ackNum, sndNxt)) {
                  acknowledgeUpToLocked(ackNum);
                  sndUna = ackNum;
                  notifyAll();
                }
              }
              if (isFullyClosedBothDirectionsLocked()) {
                closeNow = true;
              }
            }

            if (!closeNow && state != TcpState.SYN_RECEIVED) {
              int tcpHdrLen = IpPacket.tcpHeaderLen(pkt, ihl);
              int payloadOff = ihl + tcpHdrLen;
              int payloadLen = totalLen - payloadOff;
              int segSeq = IpPacket.tcpSeq(pkt, ihl);
              boolean sendAck = false;

              if (payloadLen > 0 && !finReceivedFromApp) {
                if (IpPacket.seqLe(segSeq, rcvNxt)
                    && IpPacket.seqGt(segSeq + payloadLen, rcvNxt)) {
                  int skip = IpPacket.seqDiff(rcvNxt, segSeq);
                  int newBytes = payloadLen - skip;
                  int avail = MAX_OUTBOUND_BUFFER - outLen;
                  int take = Math.min(newBytes, avail);
                  if (take > 0) {
                    appendOutboundLocked(pkt, payloadOff + skip, take);
                    rcvNxt += take;
                    scheduleWriterLocked();
                  }
                  sendAck = true;
                } else {
                  // Duplicate/old segment or out-of-order future segment: re-ACK rcvNxt
                  sendAck = true;
                }
              }

              if ((flags & IpPacket.TCP_FIN) != 0 && !finReceivedFromApp) {
                int finSeq = segSeq + Math.max(0, payloadLen);
                if (finSeq == rcvNxt) {
                  finReceivedFromApp = true;
                  rcvNxt += 1;
                  sendAck = true;
                  if (state == TcpState.ESTABLISHED) {
                    state = TcpState.CLOSE_WAIT_PROXY;
                  } else if (state == TcpState.FIN_WAIT_APP) {
                    state = TcpState.LAST_ACK;
                    finWaitStartedMs = nowMs();
                  }
                  scheduleWriterLocked();
                  if (isFullyClosedBothDirectionsLocked()) {
                    closeAfterReply = true;
                  }
                  notifyAll();
                }
              }

              if (sendAck) {
                replyToSend =
                    IpPacket.buildTcpPacket(
                        key.dstIp,
                        key.srcIp,
                        key.dstPort,
                        key.srcPort,
                        sndNxt,
                        rcvNxt,
                        IpPacket.TCP_ACK,
                        currentRcvWndLocked(),
                        null,
                        null,
                        0,
                        0);
              }
            }
          }
        }

        if (closeNow) {
          tcpSessions.remove(key, this);
          closeSilently();
          return;
        }
        if (replyToSend != null) {
          sink.toTun(replyToSend, replyToSend.length);
        }
        if (closeAfterReply) {
          tcpSessions.remove(key, this);
          closeSilently();
        }
      }

      private void appendOutboundLocked(byte[] src, int off, int len) {
        int first = Math.min(len, MAX_OUTBOUND_BUFFER - outTail);
        System.arraycopy(src, off, outBuf, outTail, first);
        if (first < len) {
          System.arraycopy(src, off + first, outBuf, 0, len - first);
        }
        outTail = (outTail + len) % MAX_OUTBOUND_BUFFER;
        outLen += len;
      }

      private void scheduleWriterLocked() {
        if (!writerScheduled && !shutdownOutputStarted && tunnel != null && state != TcpState.CLOSED) {
          writerScheduled = true;
          try {
            ioExecutor.execute(this::runAsyncWriter);
          } catch (Throwable rejected) {
            writerScheduled = false;
            tcpSessions.remove(key, this);
            failClosedWithRst();
          }
        }
      }

      private void runAsyncWriter() {
        while (true) {
          byte[] chunk = null;
          Socket sockToShutdown = null;
          OutputStream out;
          synchronized (this) {
            if (closed || state == TcpState.CLOSED || tunnel == null) {
              writerScheduled = false;
              return;
            }
            if (outLen > 0) {
              int n = Math.min(outLen, 16384);
              chunk = new byte[n];
              int first = Math.min(n, MAX_OUTBOUND_BUFFER - outHead);
              System.arraycopy(outBuf, outHead, chunk, 0, first);
              if (first < n) {
                System.arraycopy(outBuf, 0, chunk, first, n - first);
              }
            } else {
              if (finReceivedFromApp && !shutdownOutputStarted && !outputShutdown) {
                shutdownOutputStarted = true;
                sockToShutdown = tunnel.socket;
              }
              writerScheduled = false;
              if (sockToShutdown == null) {
                return;
              }
            }
            out = tunnel.out;
          }

          if (sockToShutdown != null) {
            try {
              sockToShutdown.shutdownOutput();
            } catch (IOException | UnsupportedOperationException ignored) {
            }
            boolean closeAfterShutdown;
            synchronized (this) {
              outputShutdown = true;
              if (state == TcpState.LAST_ACK) {
                finWaitStartedMs = nowMs();
              }
              closeAfterShutdown = isFullyClosedBothDirectionsLocked();
            }
            if (closeAfterShutdown) {
              tcpSessions.remove(key, this);
              closeSilently();
            }
            return;
          }

          try {
            out.write(chunk);
            out.flush();
          } catch (IOException e) {
            tcpSessions.remove(key, this);
            failClosedWithRst();
            return;
          }

          byte[] wndUpdate = null;
          synchronized (this) {
            if (closed || state == TcpState.CLOSED) {
              writerScheduled = false;
              return;
            }
            outHead = (outHead + chunk.length) % MAX_OUTBOUND_BUFFER;
            outLen -= chunk.length;
            lastActivityMs = nowMs();
            int avail = MAX_OUTBOUND_BUFFER - outLen;
            if (wasZeroWindow && avail >= MAX_OUTBOUND_BUFFER / 2) {
              wasZeroWindow = false;
              wndUpdate =
                  IpPacket.buildTcpPacket(
                      key.dstIp,
                      key.srcIp,
                      key.dstPort,
                      key.srcPort,
                      sndNxt,
                      rcvNxt,
                      IpPacket.TCP_ACK,
                      currentRcvWndLocked(),
                      null,
                      null,
                      0,
                      0);
            }
          }
          if (wndUpdate != null) {
            sink.toTun(wndUpdate, wndUpdate.length);
          }
        }
      }

      private void runUpstreamReader() {
        InputStream in;
        synchronized (this) {
          long waitDeadline = nowMs() + 10_000L;
          while (!closed
              && state != TcpState.CLOSED
              && (state == TcpState.SYN_RECEIVED || state == TcpState.SYN_SENT_BACK)) {
            long rem = waitDeadline - nowMs();
            if (rem <= 0) {
              tcpSessions.remove(key, this);
              failClosedWithRst();
              return;
            }
            try {
              wait(Math.min(250L, rem));
            } catch (InterruptedException e) {
              Thread.currentThread().interrupt();
              return;
            }
          }
          if (closed || state == TcpState.CLOSED || tunnel == null) return;
          in = tunnel.in;
        }

        byte[] readBuf = new byte[TCP_MSS * 4];
        try {
          while (!closed) {
            int n = in.read(readBuf);
            if (n < 0) {
              byte[] finPkt = null;
              synchronized (this) {
                if (closed || state == TcpState.CLOSED || proxyEof) return;
                proxyEof = true;
                int finSeq = sndNxt;
                sndNxt += 1;
                lastActivityMs = nowMs();
                finWaitStartedMs = lastActivityMs;
                state = finReceivedFromApp ? TcpState.LAST_ACK : TcpState.FIN_WAIT_APP;
                unacked.addLast(
                    new UnackedSeg(
                        finSeq,
                        EMPTY,
                        IpPacket.TCP_FIN | IpPacket.TCP_ACK,
                        lastActivityMs,
                        0));
                finPkt =
                    IpPacket.buildTcpPacket(
                        key.dstIp,
                        key.srcIp,
                        key.dstPort,
                        key.srcPort,
                        finSeq,
                        rcvNxt,
                        IpPacket.TCP_FIN | IpPacket.TCP_ACK,
                        currentRcvWndLocked(),
                        null,
                        null,
                        0,
                        0);
              }
              sink.toTun(finPkt, finPkt.length);
              return;
            }
            if (n == 0) continue;

            int offset = 0;
            while (offset < n) {
              byte[] dataPkt;
              synchronized (this) {
                while (!closed
                    && state != TcpState.CLOSED
                    && (unackedBytes >= MAX_OUTBOUND_BUFFER
                        || sndWnd <= 0
                        || IpPacket.seqDiff(sndNxt, sndUna) >= Math.max(1, sndWnd))) {
                  try {
                    wait(200L);
                  } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    return;
                  }
                }
                if (closed || state == TcpState.CLOSED) return;
                int inFlight = Math.max(0, IpPacket.seqDiff(sndNxt, sndUna));
                int room = Math.max(1, sndWnd - inFlight);
                int segLen = Math.min(TCP_MSS, Math.min(n - offset, room));
                byte[] payload = Arrays.copyOfRange(readBuf, offset, offset + segLen);
                int segSeq = sndNxt;
                sndNxt += segLen;
                long now = nowMs();
                lastActivityMs = now;
                unacked.addLast(
                    new UnackedSeg(
                        segSeq, payload, IpPacket.TCP_PSH | IpPacket.TCP_ACK, now, 0));
                unackedBytes += segLen;
                dataPkt =
                    IpPacket.buildTcpPacket(
                        key.dstIp,
                        key.srcIp,
                        key.dstPort,
                        key.srcPort,
                        segSeq,
                        rcvNxt,
                        IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                        currentRcvWndLocked(),
                        null,
                        payload,
                        0,
                        payload.length);
                offset += segLen;
              }
              sink.toTun(dataPkt, dataPkt.length);
            }
          }
        } catch (IOException e) {
          if (!closed && state != TcpState.CLOSED) {
            tcpSessions.remove(key, this);
            failClosedWithRst();
          }
        }
      }

      private void acknowledgeUpToLocked(int ackNum) {
        while (!unacked.isEmpty()) {
          UnackedSeg head = unacked.peekFirst();
          int headLen = head.seqLen();
          int headEnd = head.seq + headLen;
          if (IpPacket.seqLe(headEnd, ackNum)) {
            unacked.pollFirst();
            unackedBytes = Math.max(0, unackedBytes - head.payload.length);
          } else if (head.payload.length > 0 && IpPacket.seqGt(ackNum, head.seq)) {
            int acked = IpPacket.seqDiff(ackNum, head.seq);
            byte[] rem = Arrays.copyOfRange(head.payload, acked, head.payload.length);
            unacked.pollFirst();
            unacked.addFirst(new UnackedSeg(ackNum, rem, head.flags, head.lastSentMs, 0));
            unackedBytes = Math.max(0, unackedBytes - acked);
            break;
          } else {
            break;
          }
        }
      }

      void onTimer(long now) {
        byte[] retransmitPkt = null;
        boolean rstAndClose = false;
        boolean closeSilent = false;
        synchronized (this) {
          if (state == TcpState.CLOSED) return;
          if (state == TcpState.SYN_RECEIVED && now - createdMs > DIAL_TIMEOUT_MS + 2000L) {
            rstAndClose = true;
          } else if ((state == TcpState.FIN_WAIT_APP || state == TcpState.LAST_ACK)
              && outLen == 0
              && now - finWaitStartedMs > FIN_WAIT_TIMEOUT_MS) {
            closeSilent = true;
          } else if (now - lastActivityMs > TCP_IDLE_TIMEOUT_MS) {
            rstAndClose = true;
          } else if (!unacked.isEmpty()) {
            UnackedSeg head = unacked.peekFirst();
            long rto = TCP_RTO_MS << Math.min(4, head.retries);
            if (now - head.lastSentMs >= rto) {
              if (head.retries >= 8) {
                rstAndClose = true;
              } else {
                head.retries++;
                head.lastSentMs = now;
                retransmitPkt =
                    IpPacket.buildTcpPacket(
                        key.dstIp,
                        key.srcIp,
                        key.dstPort,
                        key.srcPort,
                        head.seq,
                        rcvNxt,
                        head.flags,
                        currentRcvWndLocked(),
                        null,
                        head.payload,
                        0,
                        head.payload.length);
              }
            }
          }
        }
        if (rstAndClose) {
          tcpSessions.remove(key, this);
          failClosedWithRst();
        } else if (closeSilent) {
          tcpSessions.remove(key, this);
          closeSilently();
        } else if (retransmitPkt != null) {
          sink.toTun(retransmitPkt, retransmitPkt.length);
        }
      }

      void failClosedWithRst() {
        byte[] rst;
        synchronized (this) {
          if (state == TcpState.CLOSED) return;
          state = TcpState.CLOSED;
          rst =
              IpPacket.buildTcpPacket(
                  key.dstIp,
                  key.srcIp,
                  key.dstPort,
                  key.srcPort,
                  sndNxt,
                  rcvNxt,
                  IpPacket.TCP_RST | IpPacket.TCP_ACK,
                  0,
                  null,
                  null,
                  0,
                  0);
          closeResourcesLocked();
          notifyAll();
        }
        sink.toTun(rst, rst.length);
      }

      void closeSilently() {
        synchronized (this) {
          if (state == TcpState.CLOSED) return;
          state = TcpState.CLOSED;
          closeResourcesLocked();
          notifyAll();
        }
      }

      private void closeResourcesLocked() {
        unacked.clear();
        unackedBytes = 0;
        if (tunnel != null) {
          ProxyClient.closeQuietly(tunnel.socket);
          tunnel = null;
        }
      }
    }

    private final class UdpSession {
      final UdpKey key;
      final int uid;
      final ProxyPolicy.ProxyEntry proxy;
      final ArrayDeque<QueuedUdp> pending = new ArrayDeque<>(16);
      volatile long lastActivityMs = nowMs();
      ProxyClient.Socks5UdpSession assoc;
      boolean sessionClosed;
      boolean failed;

      UdpSession(UdpKey key, int uid, ProxyPolicy.ProxyEntry proxy) {
        this.key = key;
        this.uid = uid;
        this.proxy = proxy;
      }

      void openAndRun() {
        ProxyClient.Socks5UdpSession opened;
        try {
          opened =
              ProxyClient.openSocks5UdpAssociate(
                  proxy, DIAL_TIMEOUT_MS, protector, addressResolver);
        } catch (IOException e) {
          socks5UdpFailedUntilMs.put(proxy.id, nowMs() + 60_000L);
          List<QueuedUdp> toFallback;
          synchronized (this) {
            failed = true;
            sessionClosed = true;
            toFallback = new ArrayList<>(pending);
            pending.clear();
          }
          udpSessions.remove(key, this);
          for (QueuedUdp q : toFallback) {
            if (q.dstPort == 53 && q.payload.length > 0) {
              submitDnsOverTcp(
                  proxy,
                  key.srcIp,
                  key.srcPort,
                  q.dstIp,
                  q.dstPort,
                  q.payload,
                  q.origPacket,
                  q.origLen,
                  false);
            } else if (q.dstPort == 443 && q.origPacket != null) {
              sendPortUnreachableRateLimited(q.origPacket, q.origLen);
            }
          }
          return;
        }

        List<QueuedUdp> flush;
        synchronized (this) {
          if (closed || sessionClosed || udpSessions.get(key) != this) {
            opened.close();
            return;
          }
          this.assoc = opened;
          flush = new ArrayList<>(pending);
          pending.clear();
        }
        for (QueuedUdp q : flush) {
          sendThroughAssoc(opened, q.dstIp, q.dstPort, q.payload);
        }
        try {
          ioExecutor.execute(() -> monitorControlSocket(opened));
          ioExecutor.execute(() -> runUdpReceiver(opened));
        } catch (Throwable t) {
          udpSessions.remove(key, this);
          closeQuietly();
        }
      }

      void enqueueOrSend(
          int dstIp, int dstPort, byte[] payload, byte[] origPacket, int origLen) {
        ProxyClient.Socks5UdpSession activeAssoc;
        synchronized (this) {
          lastActivityMs = nowMs();
          if (sessionClosed || failed) {
            if (dstPort == 53 && payload.length > 0) {
              submitDnsOverTcp(
                  proxy,
                  key.srcIp,
                  key.srcPort,
                  dstIp,
                  dstPort,
                  payload,
                  origPacket,
                  origLen,
                  false);
            } else if (dstPort == 443 && origPacket != null) {
              sendPortUnreachableRateLimited(origPacket, origLen);
            }
            return;
          }
          if (assoc == null) {
            if (pending.size() < 16) {
              pending.addLast(new QueuedUdp(dstIp, dstPort, payload, origPacket, origLen));
            }
            return;
          }
          activeAssoc = assoc;
        }
        sendThroughAssoc(activeAssoc, dstIp, dstPort, payload);
      }

      private void sendThroughAssoc(
          ProxyClient.Socks5UdpSession activeAssoc, int dstIp, int dstPort, byte[] payload) {
        try {
          activeAssoc.sendTo(dstIp, dstPort, payload, 0, payload.length);
        } catch (IOException e) {
          udpSessions.remove(key, this);
          closeQuietly();
        }
      }

      private void monitorControlSocket(ProxyClient.Socks5UdpSession opened) {
        try {
          InputStream in = opened.controlSocket.getInputStream();
          byte[] discard = new byte[64];
          while (!closed && !sessionClosed) {
            if (in.read(discard) < 0) break;
          }
        } catch (IOException ignored) {
        } finally {
          udpSessions.remove(key, this);
          closeQuietly();
        }
      }

      private void runUdpReceiver(ProxyClient.Socks5UdpSession opened) {
        byte[] buf = new byte[READ_BUFFER_BYTES];
        DatagramPacket dp = new DatagramPacket(buf, buf.length);
        try {
          while (!closed && !sessionClosed) {
            opened.udpSocket.receive(dp);
            lastActivityMs = nowMs();
            ProxyClient.UnwrappedUdp unwrapped =
                ProxyClient.unwrapUdpDatagram(dp.getData(), dp.getLength());
            if (unwrapped == null) continue;
            byte[] udpPkt =
                IpPacket.buildUdpPacket(
                    unwrapped.srcIp,
                    key.srcIp,
                    unwrapped.srcPort,
                    key.srcPort,
                    unwrapped.payload,
                    0,
                    unwrapped.payload.length);
            sink.toTun(udpPkt, udpPkt.length);
          }
        } catch (IOException ignored) {
        } finally {
          udpSessions.remove(key, this);
          closeQuietly();
        }
      }

      synchronized boolean isControlClosed() {
        return assoc != null && assoc.controlSocket.isClosed();
      }

      synchronized void closeQuietly() {
        if (sessionClosed) return;
        sessionClosed = true;
        pending.clear();
        if (assoc != null) {
          assoc.close();
          assoc = null;
        }
      }
    }
  }
}
