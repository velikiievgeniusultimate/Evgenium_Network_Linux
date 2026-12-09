/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;

import static org.junit.Assert.*;

import java.io.IOException;
import java.net.SocketTimeoutException;
import java.net.UnknownHostException;
import javax.net.ssl.SSLException;
import org.junit.Test;

public class UpdateChannelAndErrorsTest {

  @Test
  public void routesChannelsWithSafeDefaultFallback() {
    assertEquals(
        "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/releases/android/stable.json",
        UpdatePolicy.manifestUrl(UpdatePolicy.CHANNEL_STABLE));
    assertEquals(
        "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/releases/android/experimental.json",
        UpdatePolicy.manifestUrl(UpdatePolicy.CHANNEL_EXPERIMENTAL));
    assertEquals(
        UpdatePolicy.STABLE_MANIFEST,
        UpdatePolicy.manifestUrl(null));
    assertEquals(
        UpdatePolicy.STABLE_MANIFEST,
        UpdatePolicy.manifestUrl("unknown"));
    assertEquals("Стабильная версия", UpdatePolicy.channelLabel(UpdatePolicy.CHANNEL_STABLE));
    assertEquals("Экспериментальная версия", UpdatePolicy.channelLabel(UpdatePolicy.CHANNEL_EXPERIMENTAL));
  }

  @Test
  public void computesBoundedProgressPercentage() {
    assertEquals(0, UpdatePolicy.progressPercent(0, 33215239));
    assertEquals(0, UpdatePolicy.progressPercent(-5, 33215239));
    assertEquals(0, UpdatePolicy.progressPercent(100, 0));
    assertEquals(50, UpdatePolicy.progressPercent(500, 1000));
    assertEquals(100, UpdatePolicy.progressPercent(1000, 1000));
    assertEquals(100, UpdatePolicy.progressPercent(1500, 1000));
  }

  @Test
  public void distinguishesDowngradeAndEqualityFromUpgrade() {
    assertTrue(UpdatePolicy.isDowngrade(24, 23));
    assertFalse(UpdatePolicy.isDowngrade(23, 23));
    assertFalse(UpdatePolicy.isDowngrade(22, 23));

    try {
      UpdatePolicy.validate(UpdatePolicy.PACKAGE, UpdatePolicy.SIGNER, 23, 23, 23);
      fail("Equal versionCode must be rejected");
    } catch (SecurityException expected) {
    }
    try {
      UpdatePolicy.validate(UpdatePolicy.PACKAGE, UpdatePolicy.SIGNER, 24, 23, 23);
      fail("Downgrade versionCode must be rejected");
    } catch (SecurityException expected) {
    }
    try {
      UpdatePolicy.validate(UpdatePolicy.PACKAGE, UpdatePolicy.SIGNER, 22, 23, 22);
      fail("Archive versionCode mismatch must be rejected");
    } catch (SecurityException expected) {
    }
    UpdatePolicy.validate(UpdatePolicy.PACKAGE, UpdatePolicy.SIGNER, 22, 23, 23);
  }

  @Test
  public void enforcesOriginAllowlist() {
    assertTrue(UpdatePolicy.allowed(UpdatePolicy.STABLE_MANIFEST));
    assertTrue(UpdatePolicy.allowed(UpdatePolicy.EXPERIMENTAL_MANIFEST));
    assertTrue(UpdatePolicy.allowed("https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/android-v0.3.0/Evgenium-Android-0.3.0.apk"));
    assertFalse(UpdatePolicy.allowed("http://github.com/a.apk"));
    assertFalse(UpdatePolicy.allowed("https://user@github.com/a.apk"));
    assertFalse(UpdatePolicy.allowed("https://github.com:8443/a.apk"));
    assertFalse(UpdatePolicy.allowed("https://evil.example/a.apk"));
  }

  @Test
  public void describesSpecificUpdateErrorsClearly() {
    assertEquals("Сначала установите релизную версию",
        UpdatePolicy.describeError(new IOException("Сначала установите релизную версию")));
    assertEquals("Обновление скоро будет доступно",
        UpdatePolicy.describeError(new IOException("update_pending_signing_key")));
    assertTrue(UpdatePolicy.describeError(new SecurityException("update_integrity")).contains("SHA-256"));
    assertTrue(UpdatePolicy.describeError(new SecurityException("update_identity_or_version")).contains("версии"));
    assertTrue(UpdatePolicy.describeError(new SecurityException("installed_signer")).contains("подпись"));
    assertTrue(UpdatePolicy.describeError(new SecurityException("update_apk")).contains("APK"));
    assertTrue(UpdatePolicy.describeError(new SocketTimeoutException("timeout")).contains("ожидания"));
    assertTrue(UpdatePolicy.describeError(new UnknownHostException("dns")).contains("DNS"));
    assertTrue(UpdatePolicy.describeError(new SSLException("tls")).contains("TLS"));
    assertTrue(UpdatePolicy.describeError(new IOException("update_http_404")).contains("404"));
    assertTrue(UpdatePolicy.describeError(new IOException("update_origin")).contains("источник"));
    assertTrue(UpdatePolicy.describeError(new IOException("update_redirects")).contains("перенаправлений"));
    assertTrue(UpdatePolicy.describeError(new IOException("update_size")).contains("Размер"));
    assertTrue(UpdatePolicy.describeError(new IOException("update_total_timeout")).contains("времени"));
    assertTrue(UpdatePolicy.describeError(new IOException("update_manifest")).contains("манифеста"));
    assertEquals("Не удалось обновить. Повторите позже.",
        UpdatePolicy.describeError(new RuntimeException("unexpected")));
  }
}
