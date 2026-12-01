/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import static org.junit.Assert.*;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.SortedSet;
import org.junit.Test;

public class ExclusionPolicyTest {

  @Test
  public void normalizesIpv4AndCidrs() {
    assertEquals("77.88.8.8/32", ExclusionPolicy.normalizeNetwork("77.88.8.8"));
    assertEquals("192.168.1.0/24", ExclusionPolicy.normalizeNetwork("192.168.1.55/24"));
    assertEquals("10.20.0.0/16", ExclusionPolicy.normalizeNetwork(" 10.20.30.40/16 "));
  }

  @Test
  public void rejectsInvalidAndReservedNetworks() {
    String[] bad = {
      "",
      "example.com",
      "2001:db8::/32",
      "0.0.0.0/0",
      "127.0.0.1",
      "127.0.0.0/8",
      "10.77.0.1",
      "10.77.0.0/24",
      "10.0.0.0/8",
      "172.29.246.1",
      "198.18.254.2",
      "195.209.211.163",
      "38.180.164.67",
      "1.1.1.1",
      "1.0.0.1",
      "9.9.9.9",
      "256.1.1.1",
      "192.168.1.1/33",
      "01.2.3.4"
    };
    for (String value : bad) {
      try {
        ExclusionPolicy.normalizeNetwork(value);
        fail("Expected rejection for: " + value);
      } catch (IllegalArgumentException expected) {
      }
    }
  }

  @Test
  public void validatesApplicationsAndBlocksSelf() {
    assertEquals("ru.sberbankmobile",
        ExclusionPolicy.normalizeApplication("  ru.sberbankmobile ", "com.evgenium.network"));
    for (String bad : new String[] {
      "", "singleword", "bad package", "com.evgenium.network", "com.evgenium.network.lab", "org.example.self"
    }) {
      try {
        ExclusionPolicy.normalizeApplication(bad, "org.example.self");
        fail("Expected rejection for: " + bad);
      } catch (IllegalArgumentException expected) {
      }
    }
  }

  @Test
  public void lanBaseExclusionSubtractsVpnTunnelRange() {
    ExclusionPolicy.State state = ExclusionPolicy.State.defaults();
    List<String> effective = state.effectiveExcludedNetworkList(Collections.singletonList("10.0.0.0/8"));
    ExclusionPolicy.Cidr vpnRange = ExclusionPolicy.parseCidrUnchecked("10.77.0.0/24");
    assertFalse(effective.isEmpty());
    for (String cidr : effective) {
      assertFalse("Must never exclude VPN tunnel subnet: " + cidr,
          ExclusionPolicy.parseCidrUnchecked(cidr).overlaps(vpnRange));
    }
    // Nearby LAN addresses outside 10.77.0.0/24 must still be covered.
    ExclusionPolicy.Cidr neighbor = ExclusionPolicy.parseCidrUnchecked("10.77.1.5/32");
    boolean covered = false;
    for (String cidr : effective) {
      if (ExclusionPolicy.parseCidrUnchecked(cidr).contains(neighbor)) {
        covered = true;
        break;
      }
    }
    assertTrue("Expected LAN neighbor 10.77.1.5 to remain excluded", covered);
  }

  @Test
  public void returnsNullSubnetsWhenAllExcludedRulesDisabled() {
    ExclusionPolicy.State state = ExclusionPolicy.State.defaults()
        .setBaseEnabled(ExclusionPolicy.BASE_NET_LAN, false)
        .setBaseEnabled(ExclusionPolicy.BASE_NET_LINKLOCAL, false)
        .setBaseEnabled(ExclusionPolicy.BASE_NET_DISCOVERY, false);
    assertNull(state.effectiveExcludedSubnets(Collections.singletonList("192.168.1.0/24")));
  }

  @Test
  public void simultaneousAppsAndIpsWithJsonRoundTrip() throws Exception {
    ExclusionPolicy.State state = ExclusionPolicy.State.defaults()
        .addApplication("ru.sberbankmobile", "com.evgenium.network")
        .addApplication("com.whatsapp", "com.evgenium.network")
        .addNetwork("77.88.8.8")
        .addNetwork("192.168.50.10/24")
        .setBaseEnabled(ExclusionPolicy.BASE_NET_DISCOVERY, false);

    String json = state.toJsonString();
    ExclusionPolicy.State restored = ExclusionPolicy.fromJson(json, "com.evgenium.network");

    assertEquals(state.fingerprint(), restored.fingerprint());
    assertFalse(restored.isBaseEnabled(ExclusionPolicy.BASE_NET_DISCOVERY));
    assertTrue(restored.isBaseEnabled(ExclusionPolicy.BASE_NET_LAN));

    SortedSet<String> apps = restored.effectiveExcludedApps("com.evgenium.network");
    assertTrue(apps.contains("ru.sberbankmobile"));
    assertTrue(apps.contains("com.whatsapp"));
    assertTrue(apps.contains("com.android.captiveportallogin"));
    assertFalse(apps.contains("com.evgenium.network"));

    String subnets = restored.effectiveExcludedSubnets(Arrays.asList("192.168.1.0/24"));
    assertNotNull(subnets);
    assertTrue(subnets.contains("77.88.8.8/32"));
    assertTrue(subnets.contains("192.168.50.0/24"));
    assertTrue(subnets.contains("192.168.1.0/24"));
    assertTrue(subnets.contains("169.254.0.0/16"));
    assertFalse(subnets.contains("224.0.0.251/32"));
  }
}
