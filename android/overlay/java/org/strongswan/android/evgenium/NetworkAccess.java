/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;
import android.content.Context;
import android.net.*;
import android.os.ParcelFileDescriptor;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.TreeSet;
/**
 * Never select IMS/emergency/carrier provisioning networks as Internet
 * transport.
 */
public final class NetworkAccess {
  public static Network select(Context context) {
    ConnectivityManager cm = context.getSystemService(ConnectivityManager.class);
    Network active = cm.getActiveNetwork(), candidate = null;
    int best = -1;
    for (Network n : cm.getAllNetworks()) {
      NetworkCapabilities c = cm.getNetworkCapabilities(n);
      if (c == null || c.hasTransport(NetworkCapabilities.TRANSPORT_VPN)
          || !c.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
          || !c.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_RESTRICTED))
        continue;
      int score = (c.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED) ? 4 : 0)
          + (n.equals(active) ? 2 : 0)
          + (c.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) ? 1 : 0);
      if (score > best) {
        candidate = n;
        best = score;
      }
    }
    return candidate;
  }
  public static String kind(Context context, Network network) {
    ConnectivityManager cm = context.getSystemService(ConnectivityManager.class);
    NetworkCapabilities c = network == null ? null : cm.getNetworkCapabilities(network);
    if (c == null)
      return "unknown";
    if (c.hasTransport(NetworkCapabilities.TRANSPORT_WIFI))
      return "wifi";
    if (c.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR))
      return "cellular";
    return "other";
  }
  public static List<String> localSubnets(Context context, Network network) {
    if (network == null) return Collections.emptyList();
    try {
      ConnectivityManager cm = context.getSystemService(ConnectivityManager.class);
      if (cm == null) return Collections.emptyList();
      NetworkCapabilities caps = cm.getNetworkCapabilities(network);
      if (caps == null || caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN)) {
        return Collections.emptyList();
      }
      // Carrier cellular interfaces are not a user's local LAN.
      if (caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)
          && !caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
          && !caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)) {
        return Collections.emptyList();
      }
      LinkProperties lp = cm.getLinkProperties(network);
      if (lp == null) return Collections.emptyList();
      TreeSet<String> result = new TreeSet<>();
      for (LinkAddress la : lp.getLinkAddresses()) {
        InetAddress addr = la.getAddress();
        int prefix = la.getPrefixLength();
        if (!(addr instanceof Inet4Address)) continue;
        if (addr.isLoopbackAddress() || addr.isLinkLocalAddress()
            || addr.isMulticastAddress() || addr.isAnyLocalAddress()) continue;
        if (prefix < 8 || prefix > 30) continue;
        byte[] raw = addr.getAddress();
        long ip = ((raw[0] & 0xFFL) << 24)
            | ((raw[1] & 0xFFL) << 16)
            | ((raw[2] & 0xFFL) << 8)
            | (raw[3] & 0xFFL);
        ExclusionPolicy.Cidr cidr = new ExclusionPolicy.Cidr(ip, prefix);
        result.add(cidr.toString());
      }
      return new ArrayList<>(result);
    } catch (Exception ignored) {
      return Collections.emptyList();
    }
  }
  private static final Object UNDERLYING_LOCK = new Object();
  private static java.lang.ref.WeakReference<VpnService> lastUnderlyingService =
      new java.lang.ref.WeakReference<>(null);
  private static Network lastUnderlyingNetwork;

  public static boolean bind(VpnService service, int fd) {
    Network network = select(service);
    if (network == null)
      return false;
    try (ParcelFileDescriptor duplicate = ParcelFileDescriptor.fromFd(fd)) {
      network.bindSocket(duplicate.getFileDescriptor());
      synchronized (UNDERLYING_LOCK) {
        if (lastUnderlyingService.get() != service || !network.equals(lastUnderlyingNetwork)) {
          service.setUnderlyingNetworks(new Network[] {network});
          lastUnderlyingService = new java.lang.ref.WeakReference<>(service);
          lastUnderlyingNetwork = network;
        }
      }
      return true;
    } catch (Exception e) {
      android.util.Log.w("Evgenium", "bind_transport_" + e.getClass().getSimpleName());
      return false;
    }
  }
}
