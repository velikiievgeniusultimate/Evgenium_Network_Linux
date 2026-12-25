/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;
import java.io.IOException;
import java.net.SocketTimeoutException;
import java.net.URI;
import java.net.UnknownHostException;
import java.util.Arrays;
import javax.net.ssl.SSLException;
final class UpdatePolicy {
  static final String PACKAGE = "com.evgenium.network";
  static final String SIGNER = "2cc051f3ec0950ac29a3e86772449e9d8492fed078e323768d25facb397f9aee";
  static final String CHANNEL_STABLE = "stable";
  static final String CHANNEL_EXPERIMENTAL = "experimental";
  static final String STABLE_MANIFEST = "https://raw.githubusercontent.com/velikiievgeniusultimate/"
      + "Evgenium_Network_Linux/main/releases/android/stable.json";
  static final String EXPERIMENTAL_MANIFEST = "https://raw.githubusercontent.com/velikiievgeniusultimate/"
      + "Evgenium_Network_Linux/main/releases/android/experimental.json";
  static final String NO_EXPERIMENTAL = "Экспериментальной версии нет";
  static boolean hasExperimental(long stable, String stableHash, long test, String testHash) {
    return test > stable && !stableHash.equalsIgnoreCase(testHash);
  }
  static String normalizeChannel(String channel) {
    if (channel != null && CHANNEL_EXPERIMENTAL.equalsIgnoreCase(channel.trim()))
      return CHANNEL_EXPERIMENTAL;
    return CHANNEL_STABLE;
  }
  static String manifestUrl(String channel) {
    return CHANNEL_EXPERIMENTAL.equals(normalizeChannel(channel))
        ? EXPERIMENTAL_MANIFEST
        : STABLE_MANIFEST;
  }
  static String channelLabel(String channel) {
    return CHANNEL_EXPERIMENTAL.equals(normalizeChannel(channel))
        ? "Экспериментальная версия"
        : "Стабильная версия";
  }
  static int progressPercent(long downloaded, long total) {
    if (total <= 0 || downloaded <= 0)
      return 0;
    if (downloaded >= total)
      return 100;
    return (int) Math.min(100L, Math.max(0L, (downloaded * 100L) / total));
  }
  static boolean isDowngrade(long installed, long offered) {
    return offered < installed;
  }
  static String describeError(Throwable e) {
    if (e == null)
      return "Не удалось обновить. Повторите позже.";
    String msg = e.getMessage();
    if ("lab_package_unsupported".equals(msg) || "Сначала установите релизную версию".equals(msg))
      return "Сначала установите релизную версию";
    if ("update_pending_signing_key".equals(msg))
      return "Обновление скоро будет доступно";
    if (e instanceof SecurityException) {
      if ("update_integrity".equals(msg))
        return "Ошибка проверки контрольной суммы обновления (SHA-256).";
      if ("update_identity_or_version".equals(msg))
        return "Несовпадение подписи, пакета или версии обновления.";
      if ("update_apk".equals(msg))
        return "Скачанный APK-файл повреждён.";
      if ("installed_signer".equals(msg))
        return "Установленная версия имеет другую подпись. Обновление невозможно.";
      if ("update_signers".equals(msg))
        return "Неверная или отсутствующая подпись APK-файла.";
      return "Ошибка безопасности при проверке обновления.";
    }
    if (e instanceof SocketTimeoutException)
      return "Превышено время ожидания сети при загрузке обновления.";
    if (e instanceof UnknownHostException)
      return "Нет доступа к серверу обновлений (ошибка DNS).";
    if (e instanceof SSLException)
      return "Ошибка защищённого соединения (TLS) при загрузке обновления.";
    String className = e.getClass().getSimpleName();
    if ("JSONException".equals(className) || "update_manifest".equals(msg))
      return "Некорректный формат манифеста обновления.";
    if (msg != null && msg.startsWith("update_http_"))
      return "Сервер обновлений вернул ошибку HTTP " + msg.substring("update_http_".length()) + ".";
    if ("update_origin".equals(msg))
      return "Недопустимый источник загрузки обновления.";
    if ("update_redirects".equals(msg))
      return "Слишком много перенаправлений при загрузке обновления.";
    if ("update_size".equals(msg))
      return "Размер файла обновления не совпадает с манифестом.";
    if ("update_total_timeout".equals(msg))
      return "Загрузка обновления заняла слишком много времени.";
    if ("update_save".equals(msg))
      return "Не удалось сохранить файл обновления в кэш.";
    if (e instanceof IOException)
      return "Сетевая ошибка при проверке или загрузке обновления.";
    return "Не удалось обновить. Повторите позже.";
  }
  static boolean allowed(String url) {
    try {
      URI u = new URI(url);
      return "https".equals(u.getScheme()) && u.getUserInfo() == null
          && (u.getPort() == -1 || u.getPort() == 443)
          && Arrays
                 .asList("raw.githubusercontent.com", "github.com", "objects.githubusercontent.com",
                     "release-assets.githubusercontent.com")
                 .contains(u.getHost());
    } catch (Exception e) {
      return false;
    }
  }
  static void validate(String pkg, String signer, long installed, long offered, long archive) {
    if (!PACKAGE.equals(pkg) || !SIGNER.equals(signer) || offered <= installed
        || archive != offered)
      throw new SecurityException("update_identity_or_version");
  }
  static String hex(byte[] data) {
    StringBuilder s = new StringBuilder();
    for (byte b : data) s.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
    return s.toString();
  }
}
