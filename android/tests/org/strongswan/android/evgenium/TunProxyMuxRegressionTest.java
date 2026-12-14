/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import static org.junit.Assert.*;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Base64;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.Test;

/**
 * Gate 2 Challenger regression & boundary tests for TunProxyMux, ProxyClient, ProxyPolicy,
 * and ExclusionPolicy.
 */
public class TunProxyMuxRegressionTest {

  private static final ProxyClient.SocketProtector ALLOW_PROTECT =
      new ProxyClient.SocketProtector() {
        @Override
        public boolean protect(Socket socket) {
          return true;
        }

        @Override
        public boolean protect(DatagramSocket socket) {
          return true;
        }
      };

  private static final ProxyClient.AddressResolver LOOPBACK_RESOLVER =
      host -> new InetAddress[] {InetAddress.getByName("127.0.0.1")};

  private static int ip(int a, int b, int c, int d) {
    return ((a & 0xFF) << 24) | ((b & 0xFF) << 16) | ((c & 0xFF) << 8) | (d & 0xFF);
  }

  @Test
  public void finWaitAppDoesNotDropQueuedOutboundDataOnFin() throws Exception {
    CountDownLatch allowRead = new CountDownLatch(1);
    try (ServerSocket ss = new ServerSocket()) {
      ss.setReceiveBufferSize(4096);
      ss.bind(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), 0));
      AtomicInteger serverRxBytes = new AtomicInteger();
      Thread srv =
          new Thread(
              () -> {
                try (Socket c = ss.accept()) {
                  c.setReceiveBufferSize(4096);
                  DataInputStream din = new DataInputStream(c.getInputStream());
                  OutputStream out = c.getOutputStream();
                  din.readUnsignedByte();
                  int nm = din.readUnsignedByte();
                  din.readFully(new byte[nm]);
                  out.write(new byte[] {0x05, 0x00});
                  out.flush();
                  din.readFully(new byte[10]);
                  out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                  out.flush();

                  // Half-close server->client so TunProxyMux enters FIN_WAIT_APP
                  c.shutdownOutput();
                  allowRead.await(2, TimeUnit.SECONDS);

                  byte[] buf = new byte[4096];
                  int total = 0;
                  int n;
                  while ((n = c.getInputStream().read(buf)) >= 0) {
                    total += n;
                  }
                  serverRxBytes.set(total);
                } catch (Exception ignored) {
                }
              });
      srv.start();

      ProxyPolicy.ProxyEntry proxy =
          ProxyPolicy.ProxyEntry.create(
              "FinWaitRace",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "",
              "");
      BlockingQueue<byte[]> toTun = new LinkedBlockingQueue<>();
      TunProxyMux.PacketSink sink =
          new TunProxyMux.PacketSink() {
            @Override
            public void toTun(byte[] p, int l) {
              toTun.offer(Arrays.copyOf(p, l));
            }

            @Override
            public void toCharon(byte[] p, int l) {}
          };
      TunProxyMux.RouteLookup lookup =
          new TunProxyMux.RouteLookup() {
            @Override
            public TunProxyMux.RouteMatch resolveIpv4(
                int proto, int sIp, int sPort, int dIp, int dPort, boolean syn) {
              return new TunProxyMux.RouteMatch(20030, proxy);
            }

            @Override
            public boolean isProxiedIpv6(
                int proto, byte[] sIp, int sPort, byte[] dIp, int dPort) {
              return false;
            }
          };

      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        int appIp = ip(10, 77, 0, 2);
        int dstIp = ip(93, 184, 216, 34);
        int sport = 44201;
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, sport, 80, 100, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0),
            40);
        byte[] synAck = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(synAck);
        int muxSeq = IpPacket.tcpSeq(synAck, 20);
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, sport, 80, 101, muxSeq + 1, IpPacket.TCP_ACK, 4096, null, null, 0, 0),
            40);

        byte[] finPkt = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(finPkt);
        assertTrue((IpPacket.tcpFlags(finPkt, 20) & IpPacket.TCP_FIN) != 0);
        int ackForFin = IpPacket.tcpSeq(finPkt, 20) + 1;
        // ACK server's FIN so sndUna == sndNxt while in FIN_WAIT_APP
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, sport, 80, 101, ackForFin, IpPacket.TCP_ACK, 4096, null, null, 0, 0),
            40);

        // Pump chunks until outbound buffer is full (rcvWnd == 0), then send FIN while outLen > 0
        int seq = 101;
        byte[] chunk = new byte[1240];
        Arrays.fill(chunk, (byte) 'A');
        int expectedTotal = 0;
        for (int k = 0; k < 2000; k++) {
          byte[] seg =
              IpPacket.buildTcpPacket(
                  appIp,
                  dstIp,
                  sport,
                  80,
                  seq,
                  ackForFin,
                  IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                  4096,
                  null,
                  chunk,
                  0,
                  chunk.length);
          router.onTunPacket(seg, seg.length);
          byte[] a = toTun.poll(1, TimeUnit.SECONDS);
          assertNotNull(a);
          int ackN = IpPacket.tcpAck(a, 20);
          int wnd = IpPacket.tcpWindow(a, 20);
          seq = ackN;
          expectedTotal = ackN - 101;
          if (wnd == 0) break;
        }
        assertTrue(expectedTotal > 0);
        byte[] fin =
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                sport,
                80,
                seq,
                ackForFin,
                IpPacket.TCP_FIN | IpPacket.TCP_ACK,
                4096,
                null,
                null,
                0,
                0);
        router.onTunPacket(fin, fin.length);
        allowRead.countDown();

        srv.join(4000);
        assertEquals(
            "Queued outbound bytes already ACKed to app must be flushed before closing proxy socket",
            expectedTotal,
            serverRxBytes.get());
      }
    }
  }

  @Test
  public void lastAckDoesNotDropQueuedOutboundDataOnFinalAck() throws Exception {
    CountDownLatch allowRead = new CountDownLatch(1);
    try (ServerSocket ss = new ServerSocket()) {
      ss.setReceiveBufferSize(4096);
      ss.bind(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), 0));
      AtomicInteger serverRxBytes = new AtomicInteger();
      CountDownLatch serverHandshakeDone = new CountDownLatch(1);
      CountDownLatch appFinSent = new CountDownLatch(1);
      Thread srv =
          new Thread(
              () -> {
                try (Socket c = ss.accept()) {
                  c.setReceiveBufferSize(4096);
                  DataInputStream din = new DataInputStream(c.getInputStream());
                  OutputStream out = c.getOutputStream();
                  din.readUnsignedByte();
                  int nm = din.readUnsignedByte();
                  din.readFully(new byte[nm]);
                  out.write(new byte[] {0x05, 0x00});
                  out.flush();
                  din.readFully(new byte[10]);
                  out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                  out.flush();
                  serverHandshakeDone.countDown();

                  appFinSent.await(2, TimeUnit.SECONDS);
                  // Close server->client while outbound buffer still holds un-flushed app data
                  c.shutdownOutput();
                  allowRead.await(2, TimeUnit.SECONDS);

                  byte[] buf = new byte[4096];
                  int total = 0;
                  int n;
                  while ((n = c.getInputStream().read(buf)) >= 0) {
                    total += n;
                  }
                  serverRxBytes.set(total);
                } catch (Exception ignored) {
                }
              });
      srv.start();

      ProxyPolicy.ProxyEntry proxy =
          ProxyPolicy.ProxyEntry.create(
              "LastAckRace",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "",
              "");
      BlockingQueue<byte[]> toTun = new LinkedBlockingQueue<>();
      TunProxyMux.PacketSink sink =
          new TunProxyMux.PacketSink() {
            @Override
            public void toTun(byte[] p, int l) {
              toTun.offer(Arrays.copyOf(p, l));
            }

            @Override
            public void toCharon(byte[] p, int l) {}
          };
      TunProxyMux.RouteLookup lookup =
          new TunProxyMux.RouteLookup() {
            @Override
            public TunProxyMux.RouteMatch resolveIpv4(
                int proto, int sIp, int sPort, int dIp, int dPort, boolean syn) {
              return new TunProxyMux.RouteMatch(20031, proxy);
            }

            @Override
            public boolean isProxiedIpv6(
                int proto, byte[] sIp, int sPort, byte[] dIp, int dPort) {
              return false;
            }
          };

      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        int appIp = ip(10, 77, 0, 2);
        int dstIp = ip(93, 184, 216, 34);
        int sport = 44202;
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, sport, 80, 100, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0),
            40);
        byte[] synAck = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(synAck);
        assertTrue(serverHandshakeDone.await(2, TimeUnit.SECONDS));
        int muxSeq = IpPacket.tcpSeq(synAck, 20);
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, sport, 80, 101, muxSeq + 1, IpPacket.TCP_ACK, 4096, null, null, 0, 0),
            40);

        int seq = 101;
        byte[] chunk = new byte[1240];
        Arrays.fill(chunk, (byte) 'B');
        int expectedTotal = 0;
        for (int k = 0; k < 2000; k++) {
          byte[] seg =
              IpPacket.buildTcpPacket(
                  appIp,
                  dstIp,
                  sport,
                  80,
                  seq,
                  muxSeq + 1,
                  IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                  4096,
                  null,
                  chunk,
                  0,
                  chunk.length);
          router.onTunPacket(seg, seg.length);
          byte[] a = toTun.poll(1, TimeUnit.SECONDS);
          assertNotNull(a);
          int ackN = IpPacket.tcpAck(a, 20);
          int wnd = IpPacket.tcpWindow(a, 20);
          seq = ackN;
          expectedTotal = ackN - 101;
          if (wnd == 0) break;
        }
        assertTrue(expectedTotal > 0);
        // Send app FIN -> enters CLOSE_WAIT_PROXY with outLen > 0
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                sport,
                80,
                seq,
                muxSeq + 1,
                IpPacket.TCP_FIN | IpPacket.TCP_ACK,
                4096,
                null,
                null,
                0,
                0),
            40);
        appFinSent.countDown();

        // Wait for server FIN -> LAST_ACK, then ACK it while outLen > 0
        byte[] srvFin = null;
        long dl = System.currentTimeMillis() + 3000;
        while (System.currentTimeMillis() < dl) {
          byte[] pkt = toTun.poll(500, TimeUnit.MILLISECONDS);
          if (pkt == null) break;
          if ((IpPacket.tcpFlags(pkt, 20) & IpPacket.TCP_FIN) != 0) {
            srvFin = pkt;
            break;
          }
        }
        assertNotNull(srvFin);
        int ackForFin = IpPacket.tcpSeq(srvFin, 20) + 1;
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, sport, 80, seq + 1, ackForFin, IpPacket.TCP_ACK, 4096, null, null, 0, 0),
            40);
        allowRead.countDown();

        srv.join(4000);
        assertEquals(
            "LAST_ACK final ACK must not close socket while outbound buffer still has queued bytes",
            expectedTotal,
            serverRxBytes.get());
      }
    }
  }

  @Test
  public void wraparoundBidirectionalAcrossBoundary() throws Exception {
    try (ServerSocket ss = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
      AtomicReference<byte[]> serverReceived = new AtomicReference<>(new byte[0]);
      Thread srv =
          new Thread(
              () -> {
                try (Socket c = ss.accept()) {
                  DataInputStream din = new DataInputStream(c.getInputStream());
                  OutputStream out = c.getOutputStream();
                  din.readUnsignedByte();
                  int nm = din.readUnsignedByte();
                  din.readFully(new byte[nm]);
                  out.write(new byte[] {0x05, 0x00});
                  out.flush();
                  din.readFully(new byte[10]);
                  out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                  out.flush();
                  ByteArrayOutputStream rx = new ByteArrayOutputStream();
                  byte[] buf = new byte[256];
                  int n;
                  while ((n = c.getInputStream().read(buf)) >= 0) {
                    rx.write(buf, 0, n);
                  }
                  serverReceived.set(rx.toByteArray());
                  out.write(rx.toByteArray());
                  out.flush();
                } catch (IOException ignored) {
                }
              });
      srv.start();

      ProxyPolicy.ProxyEntry proxy =
          ProxyPolicy.ProxyEntry.create(
              "Wrap", ProxyPolicy.PROTOCOL_SOCKS5, false, "127.0.0.1", ss.getLocalPort(), "", "");
      BlockingQueue<byte[]> toTun = new LinkedBlockingQueue<>();
      TunProxyMux.PacketSink sink =
          new TunProxyMux.PacketSink() {
            @Override
            public void toTun(byte[] p, int l) {
              toTun.offer(Arrays.copyOf(p, l));
            }

            @Override
            public void toCharon(byte[] p, int l) {}
          };
      TunProxyMux.RouteLookup lookup =
          new TunProxyMux.RouteLookup() {
            @Override
            public TunProxyMux.RouteMatch resolveIpv4(
                int proto, int sIp, int sPort, int dIp, int dPort, boolean syn) {
              return new TunProxyMux.RouteMatch(10001, proxy);
            }

            @Override
            public boolean isProxiedIpv6(
                int proto, byte[] sIp, int sPort, byte[] dIp, int dPort) {
              return false;
            }
          };

      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        int appIp = ip(10, 77, 0, 2);
        int dstIp = ip(93, 184, 216, 34);
        int appIsn = 0xFFFFFFF0;
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, 41001, 80, appIsn, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0),
            40);

        byte[] synAck = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(synAck);
        assertEquals(appIsn + 1, IpPacket.tcpAck(synAck, 20));
        int muxIsn = IpPacket.tcpSeq(synAck, 20);

        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                41001,
                80,
                appIsn + 1,
                muxIsn + 1,
                IpPacket.TCP_ACK,
                4096,
                null,
                null,
                0,
                0),
            40);

        byte[] payload = new byte[48];
        for (int i = 0; i < payload.length; i++) payload[i] = (byte) ('A' + (i % 26));
        byte[] p1 =
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                41001,
                80,
                appIsn + 1,
                muxIsn + 1,
                IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                4096,
                null,
                payload,
                0,
                24);
        router.onTunPacket(p1, p1.length);
        byte[] ack1 = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(ack1);
        assertEquals(0x00000009, IpPacket.tcpAck(ack1, 20));

        byte[] p2 =
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                41001,
                80,
                0x00000009,
                muxIsn + 1,
                IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                4096,
                null,
                payload,
                24,
                24);
        router.onTunPacket(p2, p2.length);
        byte[] ack2 = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(ack2);
        assertEquals(0x00000021, IpPacket.tcpAck(ack2, 20));

        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                41001,
                80,
                0x00000021,
                muxIsn + 1,
                IpPacket.TCP_FIN | IpPacket.TCP_ACK,
                4096,
                null,
                null,
                0,
                0),
            40);

        ByteArrayOutputStream echoed = new ByteArrayOutputStream();
        boolean sawFin = false;
        long dl = System.currentTimeMillis() + 3000;
        while (System.currentTimeMillis() < dl && !sawFin) {
          byte[] pkt = toTun.poll(1, TimeUnit.SECONDS);
          if (pkt == null) break;
          int fl = IpPacket.tcpFlags(pkt, 20);
          int hl = IpPacket.tcpHeaderLen(pkt, 20);
          int pl = pkt.length - 20 - hl;
          if (pl > 0) echoed.write(pkt, 20 + hl, pl);
          if ((fl & IpPacket.TCP_FIN) != 0) sawFin = true;
          if (pl > 0 || (fl & IpPacket.TCP_FIN) != 0) {
            int nextAck = IpPacket.tcpSeq(pkt, 20) + pl + ((fl & IpPacket.TCP_FIN) != 0 ? 1 : 0);
            router.onTunPacket(
                IpPacket.buildTcpPacket(
                    appIp,
                    dstIp,
                    41001,
                    80,
                    0x00000022,
                    nextAck,
                    IpPacket.TCP_ACK,
                    4096,
                    null,
                    null,
                    0,
                    0),
                40);
          }
        }
        assertTrue(sawFin);
        assertArrayEquals(payload, serverReceived.get());
        assertArrayEquals(payload, echoed.toByteArray());
      }
      srv.join(2000);
    }
  }

  @Test
  public void asymmetricWindowScaleAndAbsentWs() throws Exception {
    try (ServerSocket ss = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
      Thread srv =
          new Thread(
              () -> {
                try (Socket c = ss.accept()) {
                  DataInputStream din = new DataInputStream(c.getInputStream());
                  OutputStream out = c.getOutputStream();
                  din.readUnsignedByte();
                  int nm = din.readUnsignedByte();
                  din.readFully(new byte[nm]);
                  out.write(new byte[] {0x05, 0x00});
                  out.flush();
                  din.readFully(new byte[10]);
                  out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                  out.flush();
                  byte[] data = new byte[600];
                  Arrays.fill(data, (byte) 'Z');
                  out.write(data);
                  out.flush();
                  Thread.sleep(500);
                } catch (Exception ignored) {
                }
              });
      srv.start();

      ProxyPolicy.ProxyEntry proxy =
          ProxyPolicy.ProxyEntry.create(
              "Ws7", ProxyPolicy.PROTOCOL_SOCKS5, false, "127.0.0.1", ss.getLocalPort(), "", "");
      BlockingQueue<byte[]> toTun = new LinkedBlockingQueue<>();
      TunProxyMux.PacketSink sink =
          new TunProxyMux.PacketSink() {
            @Override
            public void toTun(byte[] p, int l) {
              toTun.offer(Arrays.copyOf(p, l));
            }

            @Override
            public void toCharon(byte[] p, int l) {}
          };
      TunProxyMux.RouteLookup lookup =
          new TunProxyMux.RouteLookup() {
            @Override
            public TunProxyMux.RouteMatch resolveIpv4(
                int proto, int sIp, int sPort, int dIp, int dPort, boolean syn) {
              return new TunProxyMux.RouteMatch(10002, proxy);
            }

            @Override
            public boolean isProxiedIpv6(
                int proto, byte[] sIp, int sPort, byte[] dIp, int dPort) {
              return false;
            }
          };

      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        int appIp = ip(10, 77, 0, 2);
        int dstIp = ip(93, 184, 216, 34);
        byte[] synOpts = new byte[] {0x01, 0x03, 0x03, 0x07}; // WS=7
        byte[] syn =
            IpPacket.buildTcpPacket(
                appIp, dstIp, 41002, 80, 1000, 0, IpPacket.TCP_SYN, 65535, synOpts, null, 0, 0);
        router.onTunPacket(syn, syn.length);

        byte[] synAck = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(synAck);
        assertEquals(65535, IpPacket.tcpWindow(synAck, 20));
        assertEquals(2, IpPacket.parseTcpWindowScale(synAck, 20, synAck.length));
        int muxIsn = IpPacket.tcpSeq(synAck, 20);

        // ACK with rawWnd = 2 => 2 << 7 = 256 bytes allowed in flight
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, 41002, 80, 1001, muxIsn + 1, IpPacket.TCP_ACK, 2, null, null, 0, 0),
            40);

        byte[] seg1 = toTun.poll(3, TimeUnit.SECONDS);
        assertNotNull(seg1);
        assertEquals(256, seg1.length - 20 - IpPacket.tcpHeaderLen(seg1, 20));
        assertEquals(32768, IpPacket.tcpWindow(seg1, 20));

        byte[] extra = toTun.poll(250, TimeUnit.MILLISECONDS);
        if (extra != null) {
          int s = IpPacket.tcpSeq(extra, 20);
          int l = extra.length - 20 - IpPacket.tcpHeaderLen(extra, 20);
          assertFalse(IpPacket.seqGt(s + l, muxIsn + 1 + 256));
        }

        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                41002,
                80,
                1001,
                muxIsn + 1 + 256,
                IpPacket.TCP_ACK,
                10,
                null,
                null,
                0,
                0),
            40);
        int remaining = 0;
        long dl = System.currentTimeMillis() + 2000;
        while (remaining < 344 && System.currentTimeMillis() < dl) {
          byte[] pkt = toTun.poll(500, TimeUnit.MILLISECONDS);
          if (pkt == null) break;
          int s = IpPacket.tcpSeq(pkt, 20);
          int l = pkt.length - 20 - IpPacket.tcpHeaderLen(pkt, 20);
          if (IpPacket.seqGe(s, muxIsn + 1 + 256) && l > 0) remaining += l;
        }
        assertEquals(344, remaining);
      }
      srv.join(2000);
    }
  }

  @Test
  public void slowProxyBackpressureZeroWindowDoesNotBlockConcurrentOrMainVpn() throws Exception {
    CountDownLatch allowServerRead = new CountDownLatch(1);
    CountDownLatch serverAccepted = new CountDownLatch(1);
    ByteArrayOutputStream serverRx = new ByteArrayOutputStream();
    try (ServerSocket ssSlow = new ServerSocket();
        ServerSocket ssFast = new ServerSocket(0, 8, InetAddress.getByName("127.0.0.1"))) {
      ssSlow.setReceiveBufferSize(4096);
      ssSlow.bind(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), 0));

      Thread slowSrv =
          new Thread(
              () -> {
                try (Socket c = ssSlow.accept()) {
                  c.setReceiveBufferSize(4096);
                  DataInputStream din = new DataInputStream(c.getInputStream());
                  OutputStream out = c.getOutputStream();
                  din.readUnsignedByte();
                  int nm = din.readUnsignedByte();
                  din.readFully(new byte[nm]);
                  out.write(new byte[] {0x05, 0x00});
                  out.flush();
                  din.readFully(new byte[10]);
                  out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                  out.flush();
                  serverAccepted.countDown();
                  allowServerRead.await(10, TimeUnit.SECONDS);
                  byte[] buf = new byte[4096];
                  int n;
                  while ((n = c.getInputStream().read(buf)) >= 0) {
                    serverRx.write(buf, 0, n);
                  }
                } catch (Exception ignored) {
                }
              });
      Thread fastSrv =
          new Thread(
              () -> {
                try (Socket c = ssFast.accept()) {
                  DataInputStream din = new DataInputStream(c.getInputStream());
                  OutputStream out = c.getOutputStream();
                  din.readUnsignedByte();
                  int nm = din.readUnsignedByte();
                  din.readFully(new byte[nm]);
                  out.write(new byte[] {0x05, 0x00});
                  out.flush();
                  din.readFully(new byte[10]);
                  out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                  out.flush();
                  byte[] buf = new byte[4];
                  din.readFully(buf);
                  out.write(buf);
                  out.flush();
                } catch (IOException ignored) {
                }
              });
      slowSrv.start();
      fastSrv.start();

      ProxyPolicy.ProxyEntry slowProxy =
          ProxyPolicy.ProxyEntry.create(
              "Slow", ProxyPolicy.PROTOCOL_SOCKS5, false, "127.0.0.1", ssSlow.getLocalPort(), "", "");
      ProxyPolicy.ProxyEntry fastProxy =
          ProxyPolicy.ProxyEntry.create(
              "Fast", ProxyPolicy.PROTOCOL_SOCKS5, false, "127.0.0.1", ssFast.getLocalPort(), "", "");

      BlockingQueue<byte[]> toTunSlow = new LinkedBlockingQueue<>();
      BlockingQueue<byte[]> toTunFast = new LinkedBlockingQueue<>();
      BlockingQueue<byte[]> toCharon = new LinkedBlockingQueue<>();
      TunProxyMux.PacketSink sink =
          new TunProxyMux.PacketSink() {
            @Override
            public void toTun(byte[] p, int l) {
              byte[] copy = Arrays.copyOf(p, l);
              if (IpPacket.dstPort(copy, 20) == 42001) toTunSlow.offer(copy);
              else toTunFast.offer(copy);
            }

            @Override
            public void toCharon(byte[] p, int l) {
              toCharon.offer(Arrays.copyOf(p, l));
            }
          };
      TunProxyMux.RouteLookup lookup =
          new TunProxyMux.RouteLookup() {
            @Override
            public TunProxyMux.RouteMatch resolveIpv4(
                int proto, int sIp, int sPort, int dIp, int dPort, boolean syn) {
              if (sPort == 42001) return new TunProxyMux.RouteMatch(20010, slowProxy);
              if (sPort == 42002) return new TunProxyMux.RouteMatch(20011, fastProxy);
              return null;
            }

            @Override
            public boolean isProxiedIpv6(
                int proto, byte[] sIp, int sPort, byte[] dIp, int dPort) {
              return false;
            }
          };

      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        int appIp = ip(10, 77, 0, 2);
        int dstIp = ip(93, 184, 216, 34);
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, 42001, 80, 10000, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0),
            40);
        byte[] synAckSlow = toTunSlow.poll(3, TimeUnit.SECONDS);
        assertNotNull(synAckSlow);
        assertTrue(serverAccepted.await(2, TimeUnit.SECONDS));
        int slowMuxSeq = IpPacket.tcpSeq(synAckSlow, 20);
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                42001,
                80,
                10001,
                slowMuxSeq + 1,
                IpPacket.TCP_ACK,
                65535,
                null,
                null,
                0,
                0),
            40);

        int nextSeq = 10001;
        int ackedAtZero = -1;
        byte[] chunk = new byte[1240];
        for (int i = 0; i < 2000; i++) {
          byte[] seg =
              IpPacket.buildTcpPacket(
                  appIp,
                  dstIp,
                  42001,
                  80,
                  nextSeq,
                  slowMuxSeq + 1,
                  IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                  65535,
                  null,
                  chunk,
                  0,
                  chunk.length);
          router.onTunPacket(seg, seg.length);
          byte[] a = toTunSlow.poll(1, TimeUnit.SECONDS);
          assertNotNull(a);
          nextSeq = IpPacket.tcpAck(a, 20);
          if (IpPacket.tcpWindow(a, 20) == 0) {
            ackedAtZero = nextSeq;
            break;
          }
        }
        assertTrue(ackedAtZero > 10001);

        // Concurrent MAIN_VPN passthrough and fast session must not be blocked
        byte[] mainVpnPkt =
            IpPacket.buildTcpPacket(
                appIp, dstIp, 42099, 443, 1, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0);
        router.onTunPacket(mainVpnPkt, mainVpnPkt.length);
        assertNotNull(toCharon.poll(500, TimeUnit.MILLISECONDS));

        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp, dstIp, 42002, 80, 20000, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0),
            40);
        byte[] synAckFast = toTunFast.poll(2, TimeUnit.SECONDS);
        assertNotNull(synAckFast);
        int fastMuxSeq = IpPacket.tcpSeq(synAckFast, 20);
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                42002,
                80,
                20001,
                fastMuxSeq + 1,
                IpPacket.TCP_ACK,
                65535,
                null,
                null,
                0,
                0),
            40);
        byte[] ping = "FAST".getBytes(StandardCharsets.US_ASCII);
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                42002,
                80,
                20001,
                fastMuxSeq + 1,
                IpPacket.TCP_PSH | IpPacket.TCP_ACK,
                65535,
                null,
                ping,
                0,
                4),
            44);
        assertNotNull(toTunFast.poll(2, TimeUnit.SECONDS));
        assertNotNull(toTunFast.poll(2, TimeUnit.SECONDS));

        allowServerRead.countDown();
        byte[] wndUpdate = null;
        long dl = System.currentTimeMillis() + 3000;
        while (System.currentTimeMillis() < dl) {
          byte[] a = toTunSlow.poll(500, TimeUnit.MILLISECONDS);
          if (a == null) break;
          if (IpPacket.tcpWindow(a, 20) > 0 && IpPacket.tcpAck(a, 20) == ackedAtZero) {
            wndUpdate = a;
            break;
          }
        }
        assertNotNull(wndUpdate);
        router.onTunPacket(
            IpPacket.buildTcpPacket(
                appIp,
                dstIp,
                42001,
                80,
                ackedAtZero,
                slowMuxSeq + 1,
                IpPacket.TCP_FIN | IpPacket.TCP_ACK,
                65535,
                null,
                null,
                0,
                0),
            40);
        slowSrv.join(3000);
        assertEquals(ackedAtZero - 10001, serverRx.size());
      }
      fastSrv.join(2000);
    }
  }

  @Test
  public void unicodeEmojiAndSpecialJsonBoundaries() throws Exception {
    ProxyPolicy.SecretCodec codec =
        new ProxyPolicy.SecretCodec() {
          @Override
          public String seal(String pt) {
            return "S:"
                + Base64.getEncoder().encodeToString(pt.getBytes(StandardCharsets.UTF_8));
          }

          @Override
          public String unseal(String s) {
            return new String(
                Base64.getDecoder().decode(s.substring(2)), StandardCharsets.UTF_8);
          }
        };

    String emoji64 = "🚀".repeat(64);
    ProxyPolicy.ProxyEntry p1 =
        ProxyPolicy.ProxyEntry.create(
            emoji64, ProxyPolicy.PROTOCOL_SOCKS5, false, "191.102.136.112", 8000, "u", "  pw\"\\  ");
    assertEquals(emoji64, p1.name);
    assertEquals("  pw\"\\  ", p1.password);

    try {
      ProxyPolicy.ProxyEntry.create(
          "🚀".repeat(65), ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 80, "", "");
      fail("Expected 65 emoji codepoints to be rejected");
    } catch (IllegalArgumentException expected) {
    }

    ProxyPolicy.ProxyEntry p2 =
        ProxyPolicy.ProxyEntry.create(
            "Кириллица \"Прокси\" \\ №2",
            ProxyPolicy.PROTOCOL_HTTP_HTTPS,
            true,
            "proxy.example.com",
            443,
            "юзер",
            "  p\t\"\\  ");
    ProxyPolicy.State s = ProxyPolicy.State.defaults().upsert(p1).upsert(p2);
    ProxyPolicy.State restored = ProxyPolicy.fromJson(s.toJsonString(codec), codec);
    assertEquals(s, restored);
    assertEquals("  p\t\"\\  ", restored.findById(p2.id).password);
  }

  @Test
  public void concurrentUdpSessionsNeverStarveTcpDials() throws Exception {
    try (DatagramSocket udpRelay = new DatagramSocket(0, InetAddress.getByName("127.0.0.1"));
        ServerSocket ss = new ServerSocket(0, 64, InetAddress.getByName("127.0.0.1"))) {
      final int relayPort = udpRelay.getLocalPort();
      final AtomicBoolean running = new AtomicBoolean(true);
      Thread server =
          new Thread(
              () -> {
                while (running.get() && !ss.isClosed()) {
                  try {
                    final Socket c = ss.accept();
                    new Thread(
                            () -> {
                              try (Socket sock = c) {
                                DataInputStream din = new DataInputStream(sock.getInputStream());
                                OutputStream out = sock.getOutputStream();
                                din.readUnsignedByte();
                                int nm = din.readUnsignedByte();
                                din.readFully(new byte[nm]);
                                out.write(new byte[] {0x05, 0x00});
                                out.flush();
                                byte[] req = new byte[10];
                                din.readFully(req);
                                if (req[1] == 0x03) {
                                  // UDP ASSOCIATE: keep control connection open until client closes
                                  out.write(
                                      new byte[] {
                                        0x05,
                                        0x00,
                                        0x00,
                                        0x01,
                                        127,
                                        0,
                                        0,
                                        1,
                                        (byte) (relayPort >>> 8),
                                        (byte) (relayPort & 0xFF)
                                      });
                                  out.flush();
                                  while (running.get() && sock.getInputStream().read() >= 0) {}
                                } else if (req[1] == 0x01) {
                                  out.write(new byte[] {0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0});
                                  out.flush();
                                  out.write("191.102.136.112".getBytes(StandardCharsets.US_ASCII));
                                  out.flush();
                                }
                              } catch (IOException ignored) {
                              }
                            })
                        .start();
                  } catch (IOException e) {
                    break;
                  }
                }
              });
      server.start();

      ProxyPolicy.ProxyEntry proxy =
          ProxyPolicy.ProxyEntry.create(
              "BurstTest",
              ProxyPolicy.PROTOCOL_SOCKS5,
              false,
              "127.0.0.1",
              ss.getLocalPort(),
              "",
              "");
      BlockingQueue<byte[]> toTun = new LinkedBlockingQueue<>();
      TunProxyMux.PacketSink sink =
          new TunProxyMux.PacketSink() {
            @Override
            public void toTun(byte[] p, int l) {
              if (IpPacket.isTcp(p, l)) {
                toTun.offer(Arrays.copyOf(p, l));
              }
            }

            @Override
            public void toCharon(byte[] p, int l) {}
          };
      TunProxyMux.RouteLookup lookup =
          new TunProxyMux.RouteLookup() {
            @Override
            public TunProxyMux.RouteMatch resolveIpv4(
                int proto, int sIp, int sPort, int dIp, int dPort, boolean syn) {
              return new TunProxyMux.RouteMatch(10174, proxy);
            }

            @Override
            public boolean isProxiedIpv6(
                int proto, byte[] sIp, int sPort, byte[] dIp, int dPort) {
              return false;
            }
          };

      try (TunProxyMux.Router router =
          new TunProxyMux.Router(sink, lookup, ALLOW_PROTECT, LOOPBACK_RESOLVER, null)) {
        int appIp = ip(10, 77, 0, 2);
        int dnsIp = ip(1, 1, 1, 1);
        byte[] q = new byte[] {0x11, 0x22, 0x01, 0x00};
        // Open 24 concurrent long-lived UDP ASSOCIATE sessions (simulating Chrome DNS burst)
        for (int i = 0; i < 24; i++) {
          byte[] udp = IpPacket.buildUdpPacket(appIp, dnsIp, 50000 + i, 53, q, 0, q.length);
          router.onTunPacket(udp, udp.length);
        }
        Thread.sleep(150);

        // Now send a TCP SYN — must receive SYN-ACK promptly without executor starvation!
        byte[] syn =
            IpPacket.buildTcpPacket(
                appIp, ip(104, 26, 12, 205), 43210, 443, 700, 0, IpPacket.TCP_SYN, 65535, null, null, 0, 0);
        router.onTunPacket(syn, syn.length);
        byte[] synAck = toTun.poll(2, TimeUnit.SECONDS);
        assertNotNull("TCP SYN must not be starved by active UDP ASSOCIATE receivers", synAck);
        assertEquals(IpPacket.TCP_SYN | IpPacket.TCP_ACK, IpPacket.tcpFlags(synAck, 20));
      } finally {
        running.set(false);
      }
    }
  }
}
