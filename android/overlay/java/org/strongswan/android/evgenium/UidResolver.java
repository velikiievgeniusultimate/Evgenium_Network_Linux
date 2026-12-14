/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import android.content.Context;
import android.content.pm.PackageManager;
import android.net.ConnectivityManager;
import android.os.Build;
import android.os.Process;
import android.system.OsConstants;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.TreeMap;

/**
 * Resolves active per-app proxy assignments from {@link ExclusionPolicy} + {@link ProxyVault}
 * and maps packets to kernel socket UIDs with a bounded 4096-entry LRU flow cache.
 */
public final class UidResolver {
  public static final int MAX_FLOW_CACHE = 4096;
  private static final long INVALID_UID_TTL_MS = 500L;
  private static final long VALID_UID_TTL_MS = 180_000L;
  private static final InetAddress WILDCARD_V4;

  static {
    try {
      WILDCARD_V4 = InetAddress.getByAddress(new byte[] {0, 0, 0, 0});
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  private static final class FlowKey {
    final int proto;
    final int srcIp;
    final int srcPort;
    final int dstIp;
    final int dstPort;
    final int hash;

    FlowKey(int proto, int srcIp, int srcPort, int dstIp, int dstPort) {
      this.proto = proto;
      this.srcIp = srcIp;
      this.srcPort = srcPort;
      this.dstIp = dstIp;
      this.dstPort = dstPort;
      int h = proto;
      h = 31 * h + srcIp;
      h = 31 * h + srcPort;
      h = 31 * h + dstIp;
      h = 31 * h + dstPort;
      this.hash = h;
    }

    @Override
    public boolean equals(Object o) {
      if (this == o) return true;
      if (!(o instanceof FlowKey)) return false;
      FlowKey k = (FlowKey) o;
      return proto == k.proto
          && srcIp == k.srcIp
          && srcPort == k.srcPort
          && dstIp == k.dstIp
          && dstPort == k.dstPort;
    }

    @Override
    public int hashCode() {
      return hash;
    }
  }

  private static final class FlowEntry {
    final int uid;
    final long timestampMs;

    FlowEntry(int uid, long timestampMs) {
      this.uid = uid;
      this.timestampMs = timestampMs;
    }
  }

  private final Context appContext;
  private final ConnectivityManager connectivityManager;
  private final int selfUid;
  private final Map<Integer, ProxyPolicy.ProxyEntry> uidToProxy;
  private final Map<FlowKey, FlowEntry> flowCache =
      new LinkedHashMap<FlowKey, FlowEntry>(256, 0.75f, true) {
        @Override
        protected boolean removeEldestEntry(Map.Entry<FlowKey, FlowEntry> eldest) {
          return size() > MAX_FLOW_CACHE;
        }
      };

  private UidResolver(
      Context appContext,
      ConnectivityManager connectivityManager,
      int selfUid,
      Map<Integer, ProxyPolicy.ProxyEntry> uidToProxy) {
    this.appContext = appContext;
    this.connectivityManager = connectivityManager;
    this.selfUid = selfUid;
    this.uidToProxy = uidToProxy;
  }

  public static UidResolver load(Context context) {
    Context app = context.getApplicationContext();
    if (app == null) app = context;
    ExclusionPolicy.State exclusions = ExclusionPolicy.load(app);
    ProxyPolicy.State proxies = ProxyVault.load(app);
    PackageManager pm = app.getPackageManager();
    int myUid = Process.myUid();

    Map<String, String> sortedAssigned = new TreeMap<>(exclusions.proxyAssignedApps());
    Map<Integer, ProxyPolicy.ProxyEntry> map = new LinkedHashMap<>();
    for (Map.Entry<String, String> entry : sortedAssigned.entrySet()) {
      String pkg = entry.getKey();
      String proxyId = entry.getValue();
      ProxyPolicy.ProxyEntry proxy = proxies.findById(proxyId);
      if (proxy == null) {
        continue; // Fail-safe: missing proxy stays on MAIN_VPN
      }
      try {
        int uid = pm.getPackageUid(pkg, 0);
        if (uid >= 0 && uid != myUid && !map.containsKey(uid)) {
          map.put(uid, proxy);
        }
      } catch (Exception ignored) {
        // Package uninstalled or unavailable
      }
    }
    ConnectivityManager cm = app.getSystemService(ConnectivityManager.class);
    return new UidResolver(app, cm, myUid, Collections.unmodifiableMap(map));
  }

  public boolean isEmpty() {
    return uidToProxy.isEmpty();
  }

  public Map<Integer, ProxyPolicy.ProxyEntry> uidToProxyMap() {
    return uidToProxy;
  }

  public ProxyPolicy.ProxyEntry proxyForUid(int uid) {
    if (uid < 0 || uid == selfUid) return null;
    return uidToProxy.get(uid);
  }

  public int resolveUid(
      int proto, int srcIp, int srcPort, int dstIp, int dstPort, boolean isTcpSyn) {
    if (uidToProxy.isEmpty()) return Process.INVALID_UID;
    long now = System.currentTimeMillis();
    FlowKey key = new FlowKey(proto, srcIp, srcPort, dstIp, dstPort);
    if (!isTcpSyn) {
      synchronized (flowCache) {
        FlowEntry cached = flowCache.get(key);
        if (cached != null) {
          long ttl = cached.uid == Process.INVALID_UID ? INVALID_UID_TTL_MS : VALID_UID_TTL_MS;
          if (now - cached.timestampMs <= ttl) {
            return cached.uid;
          }
          flowCache.remove(key);
        }
      }
    }
    int uid = lookupKernelUid(proto, srcIp, srcPort, dstIp, dstPort);
    if (uid != Process.INVALID_UID || !isTcpSyn) {
      synchronized (flowCache) {
        flowCache.put(key, new FlowEntry(uid, now));
      }
    }
    return uid;
  }

  public boolean isProxiedIpv6(
      int proto, byte[] srcIp, int srcPort, byte[] dstIp, int dstPort) {
    if (uidToProxy.isEmpty() || srcIp == null || dstIp == null) return false;
    int uid = Process.INVALID_UID;
    if (Build.VERSION.SDK_INT >= 29 && connectivityManager != null) {
      try {
        InetSocketAddress local =
            new InetSocketAddress(InetAddress.getByAddress(srcIp), srcPort);
        InetSocketAddress remote =
            new InetSocketAddress(InetAddress.getByAddress(dstIp), dstPort);
        int osProto = proto == IpPacket.PROTO_TCP ? OsConstants.IPPROTO_TCP : OsConstants.IPPROTO_UDP;
        uid = connectivityManager.getConnectionOwnerUid(osProto, local, remote);
        if (uid == Process.INVALID_UID && osProto == OsConstants.IPPROTO_UDP) {
          InetSocketAddress wildcard6 =
              new InetSocketAddress(InetAddress.getByAddress(new byte[16]), 0);
          uid = connectivityManager.getConnectionOwnerUid(osProto, local, wildcard6);
        }
      } catch (Exception ignored) {
        uid = Process.INVALID_UID;
      }
    } else {
      String path = proto == IpPacket.PROTO_TCP ? "/proc/net/tcp6" : "/proc/net/udp6";
      uid = lookupProcNetIpv6(new File(path), srcIp, srcPort, dstIp, dstPort, proto == IpPacket.PROTO_UDP);
    }
    return proxyForUid(uid) != null;
  }

  private int lookupKernelUid(int proto, int srcIp, int srcPort, int dstIp, int dstPort) {
    int osProto = proto == IpPacket.PROTO_TCP ? OsConstants.IPPROTO_TCP : OsConstants.IPPROTO_UDP;
    if (Build.VERSION.SDK_INT >= 29 && connectivityManager != null) {
      try {
        InetSocketAddress local = new InetSocketAddress(IpPacket.intToInet4(srcIp), srcPort);
        InetSocketAddress remote = new InetSocketAddress(IpPacket.intToInet4(dstIp), dstPort);
        int uid = connectivityManager.getConnectionOwnerUid(osProto, local, remote);
        if (uid == Process.INVALID_UID && osProto == OsConstants.IPPROTO_UDP) {
          uid =
              connectivityManager.getConnectionOwnerUid(
                  osProto, local, new InetSocketAddress(WILDCARD_V4, 0));
        }
        return uid;
      } catch (Exception ignored) {
        return Process.INVALID_UID;
      }
    }
    boolean isUdp = proto == IpPacket.PROTO_UDP;
    int uid =
        lookupProcNetIpv4(
            new File(isUdp ? "/proc/net/udp" : "/proc/net/tcp"),
            srcIp,
            srcPort,
            dstIp,
            dstPort,
            isUdp);
    if (uid == Process.INVALID_UID) {
      uid =
          lookupProcNetIpv4MappedV6(
              new File(isUdp ? "/proc/net/udp6" : "/proc/net/tcp6"),
              srcIp,
              srcPort,
              dstIp,
              dstPort,
              isUdp);
    }
    return uid;
  }

  static int lookupProcNetIpv4(
      File procFile, int srcIp, int srcPort, int dstIp, int dstPort, boolean allowWildcardRemote) {
    String localTarget = formatProcIpv4AddrPort(srcIp, srcPort);
    String remoteTarget = formatProcIpv4AddrPort(dstIp, dstPort);
    String wildcardRemote = "00000000:0000";
    return scanProcNet(procFile, localTarget, remoteTarget, allowWildcardRemote ? wildcardRemote : null);
  }

  static int lookupProcNetIpv4MappedV6(
      File procFile, int srcIp, int srcPort, int dstIp, int dstPort, boolean allowWildcardRemote) {
    String localTarget = formatProcMappedV6AddrPort(srcIp, srcPort);
    String remoteTarget = formatProcMappedV6AddrPort(dstIp, dstPort);
    String wildcardRemote = "00000000000000000000000000000000:0000";
    return scanProcNet(procFile, localTarget, remoteTarget, allowWildcardRemote ? wildcardRemote : null);
  }

  private static int lookupProcNetIpv6(
      File procFile,
      byte[] srcIp,
      int srcPort,
      byte[] dstIp,
      int dstPort,
      boolean allowWildcardRemote) {
    String localTarget = formatProcIpv6AddrPort(srcIp, srcPort);
    String remoteTarget = formatProcIpv6AddrPort(dstIp, dstPort);
    String wildcardRemote = "00000000000000000000000000000000:0000";
    return scanProcNet(procFile, localTarget, remoteTarget, allowWildcardRemote ? wildcardRemote : null);
  }

  private static int scanProcNet(
      File procFile, String localTarget, String remoteTarget, String wildcardRemote) {
    if (procFile == null || !procFile.exists()) return Process.INVALID_UID;
    int wildcardMatch = Process.INVALID_UID;
    try (BufferedReader br =
        new BufferedReader(
            new InputStreamReader(new FileInputStream(procFile), StandardCharsets.US_ASCII))) {
      String line;
      boolean first = true;
      while ((line = br.readLine()) != null) {
        if (first) {
          first = false;
          continue;
        }
        String trimmed = line.trim();
        if (trimmed.isEmpty()) continue;
        String[] cols = trimmed.split("\\s+");
        if (cols.length < 8) continue;
        String local = cols[1];
        String remote = cols[2];
        if (!localTarget.equalsIgnoreCase(local)) continue;
        int uid = parseUid(cols[7]);
        if (uid < 0) continue;
        if (remoteTarget.equalsIgnoreCase(remote)) {
          return uid;
        }
        if (wildcardRemote != null && wildcardRemote.equalsIgnoreCase(remote)) {
          wildcardMatch = uid;
        }
      }
    } catch (Exception ignored) {
    }
    return wildcardMatch;
  }

  private static int parseUid(String s) {
    try {
      return Integer.parseInt(s);
    } catch (NumberFormatException e) {
      return Process.INVALID_UID;
    }
  }

  static String formatProcIpv4AddrPort(int ip, int port) {
    // /proc/net/tcp|udp stores IPv4 in little-endian 32-bit hex on Android ARM/x86
    int le = Integer.reverseBytes(ip);
    return String.format(Locale.ROOT, "%08X:%04X", le, port & 0xFFFF);
  }

  static String formatProcMappedV6AddrPort(int ip, int port) {
    int le = Integer.reverseBytes(ip);
    return String.format(
        Locale.ROOT, "0000000000000000FFFF0000%08X:%04X", le, port & 0xFFFF);
  }

  private static String formatProcIpv6AddrPort(byte[] addr16, int port) {
    StringBuilder sb = new StringBuilder(37);
    for (int word = 0; word < 4; word++) {
      int base = word * 4;
      // Linux /proc/net/tcp6 prints each 32-bit word in host (little-endian) byte order
      int leWord =
          ((addr16[base + 3] & 0xFF) << 24)
              | ((addr16[base + 2] & 0xFF) << 16)
              | ((addr16[base + 1] & 0xFF) << 8)
              | (addr16[base] & 0xFF);
      sb.append(String.format(Locale.ROOT, "%08X", leWord));
    }
    sb.append(':').append(String.format(Locale.ROOT, "%04X", port & 0xFFFF));
    return sb.toString();
  }

  @Override
  public boolean equals(Object o) {
    if (this == o) return true;
    if (!(o instanceof UidResolver)) return false;
    UidResolver that = (UidResolver) o;
    return Objects.equals(uidToProxy, that.uidToProxy);
  }

  @Override
  public int hashCode() {
    return uidToProxy.hashCode();
  }
}
