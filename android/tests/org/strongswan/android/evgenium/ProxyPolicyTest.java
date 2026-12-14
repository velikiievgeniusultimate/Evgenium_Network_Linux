/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import static org.junit.Assert.*;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import org.junit.Test;

public class ProxyPolicyTest {

  private static final ProxyPolicy.SecretCodec TEST_CODEC = new ProxyPolicy.SecretCodec() {
    @Override
    public String seal(String plaintext) {
      return "SEALED:" + Base64.getEncoder().encodeToString(plaintext.getBytes(StandardCharsets.UTF_8));
    }

    @Override
    public String unseal(String sealed) {
      if (!sealed.startsWith("SEALED:")) {
        throw new IllegalArgumentException("bad seal");
      }
      byte[] raw = Base64.getDecoder().decode(sealed.substring("SEALED:".length()));
      return new String(raw, StandardCharsets.UTF_8);
    }
  };

  @Test
  public void createsValidSocks5AndHttpEntries() {
    ProxyPolicy.ProxyEntry socks = ProxyPolicy.ProxyEntry.create(
        "  TestSocks5  ",
        ProxyPolicy.PROTOCOL_SOCKS5,
        true, // forced false for SOCKS5
        "191.102.136.112",
        8000,
        " 5mdqkq ",
        "KC7Xsq");
    assertEquals("TestSocks5", socks.name);
    assertEquals(ProxyPolicy.PROTOCOL_SOCKS5, socks.protocol);
    assertFalse(socks.useTls);
    assertEquals("SOCKS5", socks.protocolLabel());
    assertEquals("191.102.136.112", socks.host);
    assertEquals(8000, socks.port);
    assertEquals("5mdqkq", socks.username);
    assertEquals("KC7Xsq", socks.password);
    assertTrue(socks.hasCredentials());

    ProxyPolicy.ProxyEntry http = ProxyPolicy.ProxyEntry.create(
        "WebProxy", ProxyPolicy.PROTOCOL_HTTP_HTTPS, false, "proxy.example.com", 3128, "", "");
    assertEquals("HTTP/HTTPS", http.protocolLabel());
    assertFalse(http.useTls);
    assertFalse(http.hasCredentials());

    ProxyPolicy.ProxyEntry https = ProxyPolicy.ProxyEntry.create(
        "TlsProxy", ProxyPolicy.PROTOCOL_HTTP_HTTPS, true, "[2001:db8::1]", 443, "u", "");
    assertEquals("HTTPS (TLS)", https.protocolLabel());
    assertTrue(https.useTls);
    assertEquals("2001:db8::1", https.host);
    assertTrue(https.hasCredentials());
  }

  @Test
  public void acceptsValidHostsAndRejectsInvalidHosts() {
    for (String ok : new String[] {
      "191.102.136.112",
      "127.0.0.1",
      "localhost",
      "my-proxy-1.example.org",
      "::1",
      "2001:db8::1",
      "[2001:db8::1]",
      "::ffff:192.0.2.1"
    }) {
      ProxyPolicy.ProxyEntry entry = ProxyPolicy.ProxyEntry.create(
          "Valid", ProxyPolicy.PROTOCOL_SOCKS5, false, ok, 1080, "", "");
      assertFalse(entry.host.isEmpty());
    }

    for (String bad : new String[] {
      "",
      "   ",
      "user@191.102.136.112",
      "proxy.example.com/path",
      "proxy.example.com?x=1",
      "proxy.example.com#frag",
      "191.102.136.112:8000",
      "proxy com",
      "proxy\ncom",
      "999.999.999.999",
      "1.2.3",
      ".example.com",
      "example.com.",
      "exam..ple.com",
      "-bad.com",
      "bad-.com",
      "[::1",
      "::1]",
      "2001::db8::1"
    }) {
      try {
        ProxyPolicy.ProxyEntry.create(
            "BadHost", ProxyPolicy.PROTOCOL_SOCKS5, false, bad, 1080, "", "");
        fail("Expected rejection for host: " + bad);
      } catch (IllegalArgumentException expected) {
      }
    }
  }

  @Test
  public void validatesPortsNamesAndCredentials() {
    for (int badPort : new int[] {-1, 0, 65536, 100000}) {
      try {
        ProxyPolicy.ProxyEntry.create(
            "P", ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", badPort, "", "");
        fail("Expected rejection for port: " + badPort);
      } catch (IllegalArgumentException expected) {
      }
    }
    ProxyPolicy.ProxyEntry.create("Min", ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 1, "", "");
    ProxyPolicy.ProxyEntry.create("Max", ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 65535, "", "");

    // Name bounds: 1..64 codepoints, no control chars
    String exact64 = "a".repeat(64);
    ProxyPolicy.ProxyEntry.create(exact64, ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 1080, "", "");
    for (String badName : new String[] {"", "   ", "a".repeat(65), "bad\nname", "bad\0name"}) {
      try {
        ProxyPolicy.ProxyEntry.create(
            badName, ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 1080, "", "");
        fail("Expected rejection for name: " + badName);
      } catch (IllegalArgumentException expected) {
      }
    }

    // Password is NOT trimmed; 255 UTF-8 bytes allowed, 256 rejected
    ProxyPolicy.ProxyEntry spacedPw = ProxyPolicy.ProxyEntry.create(
        "Spaced", ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 1080, "user", "  pass  ");
    assertEquals("  pass  ", spacedPw.password);

    ProxyPolicy.ProxyEntry.create(
        "MaxCred", ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 1080, "u".repeat(255), "p".repeat(255));
    for (String badCred : new String[] {"a".repeat(256), "\u0410".repeat(128), "a\nb", "a\rb", "a\0b"}) {
      try {
        ProxyPolicy.ProxyEntry.create(
            "BadU", ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 1080, badCred, "");
        fail("Expected username rejection");
      } catch (IllegalArgumentException expected) {
      }
      try {
        ProxyPolicy.ProxyEntry.create(
            "BadP", ProxyPolicy.PROTOCOL_SOCKS5, false, "1.2.3.4", 1080, "", badCred);
        fail("Expected password rejection");
      } catch (IllegalArgumentException expected) {
      }
    }
  }

  @Test
  public void enforcesCaseInsensitiveUniqueNamesAndMaxProxies() {
    ProxyPolicy.ProxyEntry p1 = ProxyPolicy.ProxyEntry.create(
        "HomeProxy", ProxyPolicy.PROTOCOL_SOCKS5, false, "191.102.136.112", 8000, "5mdqkq", "KC7Xsq");
    ProxyPolicy.ProxyEntry dupName = ProxyPolicy.ProxyEntry.create(
        "homeproxy", ProxyPolicy.PROTOCOL_HTTP_HTTPS, false, "10.0.0.2", 3128, "", "");

    ProxyPolicy.State state = ProxyPolicy.State.defaults().upsert(p1);
    try {
      state.upsert(dupName);
      fail("Expected duplicate case-insensitive name rejection");
    } catch (IllegalArgumentException expected) {
    }

    // Updating the same ID with different case name is allowed
    ProxyPolicy.ProxyEntry renamedSameId = new ProxyPolicy.ProxyEntry(
        p1.id, "homeproxy", ProxyPolicy.PROTOCOL_SOCKS5, false, "191.102.136.112", 8001, "5mdqkq", "KC7Xsq");
    state = state.upsert(renamedSameId);
    assertEquals(1, state.proxies.size());
    assertEquals(8001, state.findById(p1.id).port);
    assertNotNull(state.findByNameIgnoreCase("HOMEPROXY"));

    // MAX_PROXIES = 64
    List<ProxyPolicy.ProxyEntry> many = new ArrayList<>();
    for (int i = 0; i < ProxyPolicy.MAX_PROXIES; i++) {
      many.add(ProxyPolicy.ProxyEntry.create(
          "Proxy-" + i, ProxyPolicy.PROTOCOL_SOCKS5, false, "10.0.0.1", 1080 + i, "", ""));
    }
    ProxyPolicy.State full = new ProxyPolicy.State(many);
    assertEquals(ProxyPolicy.MAX_PROXIES, full.proxies.size());
    try {
      full.upsert(ProxyPolicy.ProxyEntry.create(
          "Extra", ProxyPolicy.PROTOCOL_SOCKS5, false, "10.0.0.1", 9999, "", ""));
      fail("Expected MAX_PROXIES limit rejection");
    } catch (IllegalArgumentException expected) {
    }

    ProxyPolicy.State removed = full.removeById(many.get(0).id);
    assertEquals(ProxyPolicy.MAX_PROXIES - 1, removed.proxies.size());
    assertNull(removed.findById(many.get(0).id));
  }

  @Test
  public void jsonRoundTripSealsPasswordsAndFingerprintOmitsPlaintext() throws Exception {
    ProxyPolicy.ProxyEntry p1 = ProxyPolicy.ProxyEntry.create(
        "Мой прокси \"1\"",
        ProxyPolicy.PROTOCOL_SOCKS5,
        false,
        "191.102.136.112",
        8000,
        "5mdqkq",
        " KC7Xsq\\\"\n".replace("\n", ""));
    ProxyPolicy.ProxyEntry p2 = ProxyPolicy.ProxyEntry.create(
        "NoAuth",
        ProxyPolicy.PROTOCOL_HTTP_HTTPS,
        true,
        "proxy.example.com",
        443,
        "",
        "");

    ProxyPolicy.State state = ProxyPolicy.State.defaults().upsert(p1).upsert(p2);
    String json = state.toJsonString(TEST_CODEC);
    assertFalse("JSON must not contain plaintext password", json.contains("KC7Xsq"));
    assertTrue(json.contains("\"sealed_password\": \"SEALED:"));
    assertTrue(json.contains("\"sealed_password\": \"\""));

    String fp = state.fingerprint();
    assertFalse("Fingerprint must not contain plaintext password", fp.contains("KC7Xsq"));

    ProxyPolicy.State restored = ProxyPolicy.fromJson(json, TEST_CODEC);
    assertEquals(state, restored);
    assertEquals(fp, restored.fingerprint());
    assertEquals(p1.password, restored.findById(p1.id).password);

    // Changing only password changes fingerprint
    ProxyPolicy.ProxyEntry changedPw = new ProxyPolicy.ProxyEntry(
        p1.id, p1.name, p1.protocol, p1.useTls, p1.host, p1.port, p1.username, "other-pw");
    assertNotEquals(fp, state.upsert(changedPw).fingerprint());

    // KeyStore failure on a single entry clears only that password safely
    ProxyPolicy.SecretCodec failingCodec = new ProxyPolicy.SecretCodec() {
      @Override
      public String seal(String plaintext) {
        return plaintext;
      }

      @Override
      public String unseal(String sealed) throws Exception {
        throw new SecurityException("keystore reset");
      }
    };
    ProxyPolicy.State recovered = ProxyPolicy.fromJson(json, failingCodec);
    assertEquals(2, recovered.proxies.size());
    assertEquals("", recovered.findById(p1.id).password);
    assertEquals("191.102.136.112", recovered.findById(p1.id).host);

    // Corrupt JSON fails safely
    assertEquals(0, ProxyPolicy.fromJson("{broken", TEST_CODEC).proxies.size());
    assertEquals(0, ProxyPolicy.fromJson("{\"schema\": 99, \"proxies\": []}", TEST_CODEC).proxies.size());
  }
}
