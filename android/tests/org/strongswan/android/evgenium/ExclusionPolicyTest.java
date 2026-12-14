/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import static org.junit.Assert.*;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Map;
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
    assertFalse(subnets.contains("224.0.0.0/4"));
  }

  @Test
  public void legacyJsonDefaultsAppsToDirectRoute() {
    String legacyJson = "{\n"
        + "  \"schema\": 1,\n"
        + "  \"applications\": [\"ru.sberbankmobile\", \"com.whatsapp\"],\n"
        + "  \"networks\": [],\n"
        + "  \"disabled_base\": []\n"
        + "}\n";
    ExclusionPolicy.State restored = ExclusionPolicy.fromJson(legacyJson, "com.evgenium.network");
    assertEquals(ExclusionPolicy.ROUTE_DIRECT, restored.routeForApplication("ru.sberbankmobile"));
    assertEquals(ExclusionPolicy.ROUTE_DIRECT, restored.routeForApplication("com.whatsapp"));
    assertEquals(ExclusionPolicy.ROUTE_MAIN_VPN, restored.routeForApplication("com.not.in.list"));
    assertTrue(restored.appRoutes.isEmpty());
    assertTrue(restored.proxyAssignedApps().isEmpty());

    SortedSet<String> excluded = restored.effectiveExcludedApps("com.evgenium.network");
    assertTrue(excluded.contains("ru.sberbankmobile"));
    assertTrue(excluded.contains("com.whatsapp"));
    assertTrue(excluded.contains("com.android.captiveportallogin"));
  }

  @Test
  public void perAppRoutesControlEffectiveExcludedAppsAndProxyMap() {
    String proxyIdA = "550e8400-e29b-41d4-a716-446655440000";
    String proxyIdB = "550e8400-e29b-41d4-a716-446655440001";
    ExclusionPolicy.State state = ExclusionPolicy.State.defaults()
        .addApplication("com.app.direct", "com.evgenium.network")
        .addApplication("com.app.vpn", "com.evgenium.network")
        .addApplication("com.app.proxied", "com.evgenium.network")
        .setApplicationRoute("com.app.vpn", ExclusionPolicy.ROUTE_MAIN_VPN)
        .setApplicationRoute("com.app.proxied", ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyIdA)
        .setApplicationRoute("com.app.addedvia", ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyIdB);

    assertEquals(ExclusionPolicy.ROUTE_DIRECT, state.routeForApplication("com.app.direct"));
    assertEquals(ExclusionPolicy.ROUTE_MAIN_VPN, state.routeForApplication("com.app.vpn"));
    assertEquals(
        ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyIdA, state.routeForApplication("com.app.proxied"));
    assertEquals(
        ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyIdB, state.routeForApplication("com.app.addedvia"));

    SortedSet<String> excluded = state.effectiveExcludedApps("com.evgenium.network");
    assertTrue(excluded.contains("com.app.direct"));
    assertFalse(excluded.contains("com.app.vpn"));
    assertFalse(excluded.contains("com.app.proxied"));
    assertFalse(excluded.contains("com.app.addedvia"));
    assertTrue(excluded.contains("com.android.captiveportallogin"));

    Map<String, String> proxied = state.proxyAssignedApps();
    assertEquals(2, proxied.size());
    assertEquals(proxyIdA, proxied.get("com.app.proxied"));
    assertEquals(proxyIdB, proxied.get("com.app.addedvia"));

    for (String badRoute : new String[] {null, "", "unknown", "proxy:", "proxy:bad id"}) {
      try {
        state.setApplicationRoute("com.app.direct", badRoute);
        fail("Expected rejection for route: " + badRoute);
      } catch (IllegalArgumentException expected) {
      }
    }
    try {
      state.setApplicationRoute("com.evgenium.network", ExclusionPolicy.ROUTE_DIRECT);
      fail("Expected rejection for self package");
    } catch (IllegalArgumentException expected) {
    }
  }

  @Test
  public void clearProxyReferencesResetsOnlyMatchingAppsToMainVpn() {
    String proxyA = "11111111-1111-4111-8111-111111111111";
    String proxyB = "22222222-2222-4222-8222-222222222222";
    ExclusionPolicy.State state = ExclusionPolicy.State.defaults()
        .addApplication("com.app.a1", "com.evgenium.network")
        .addApplication("com.app.a2", "com.evgenium.network")
        .addApplication("com.app.b1", "com.evgenium.network")
        .addApplication("com.app.direct", "com.evgenium.network")
        .setApplicationRoute("com.app.a1", ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyA)
        .setApplicationRoute("com.app.a2", ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyA)
        .setApplicationRoute("com.app.b1", ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyB);

    ExclusionPolicy.State cleared = state.clearProxyReferences(proxyA);
    assertEquals(ExclusionPolicy.ROUTE_MAIN_VPN, cleared.routeForApplication("com.app.a1"));
    assertEquals(ExclusionPolicy.ROUTE_MAIN_VPN, cleared.routeForApplication("com.app.a2"));
    assertEquals(
        ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyB, cleared.routeForApplication("com.app.b1"));
    assertEquals(ExclusionPolicy.ROUTE_DIRECT, cleared.routeForApplication("com.app.direct"));

    SortedSet<String> excluded = cleared.effectiveExcludedApps("com.evgenium.network");
    assertFalse(excluded.contains("com.app.a1"));
    assertFalse(excluded.contains("com.app.a2"));
    assertFalse(excluded.contains("com.app.b1"));
    assertTrue(excluded.contains("com.app.direct"));
  }

  @Test
  public void appRoutesJsonRoundTripAndFingerprintChanges() {
    String proxyA = "11111111-1111-4111-8111-111111111111";
    ExclusionPolicy.State directState = ExclusionPolicy.State.defaults()
        .addApplication("com.example.one", "com.evgenium.network")
        .addApplication("com.example.two", "com.evgenium.network");
    ExclusionPolicy.State vpnState =
        directState.setApplicationRoute("com.example.one", ExclusionPolicy.ROUTE_MAIN_VPN);
    ExclusionPolicy.State proxyState =
        vpnState.setApplicationRoute("com.example.two", ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyA)
            .addNetwork("8.8.8.8")
            .setBaseEnabled(ExclusionPolicy.BASE_NET_DISCOVERY, false);

    assertNotEquals(directState.fingerprint(), vpnState.fingerprint());
    assertNotEquals(vpnState.fingerprint(), proxyState.fingerprint());

    String json = proxyState.toJsonString();
    ExclusionPolicy.State restored = ExclusionPolicy.fromJson(json, "com.evgenium.network");
    assertEquals(proxyState.fingerprint(), restored.fingerprint());
    assertEquals(ExclusionPolicy.ROUTE_MAIN_VPN, restored.routeForApplication("com.example.one"));
    assertEquals(
        ExclusionPolicy.ROUTE_PROXY_PREFIX + proxyA, restored.routeForApplication("com.example.two"));

    // removeApplication cleans appRoutes; removeNetwork preserves remaining appRoutes
    ExclusionPolicy.State trimmed = restored.removeApplication("com.example.two").removeNetwork("8.8.8.8/32");
    assertTrue(trimmed.proxyAssignedApps().isEmpty());
    assertEquals(ExclusionPolicy.ROUTE_MAIN_VPN, trimmed.routeForApplication("com.example.one"));
  }
}
