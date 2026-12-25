/* SPDX-License-Identifier: GPL-2.0-or-later */
package org.strongswan.android.evgenium;
import java.util.Locale;
final class UserMessages {
  static String connection(String error) {
    String e = error == null ? "" : error.toLowerCase(Locale.ROOT);
    if (e.contains("profile_storage") || e.contains("renewal_failed_storage"))
      return "Не удалось обновить профиль на телефоне. Проверьте свободное место и повторите подключение.";
    if (e.contains("renewal_failed_")) {
      if (e.contains("renewal_failed_profile"))
        return "Не удалось проверить новый профиль устройства. Запустите полную диагностику.";
      if (e.contains("renewal_failed_auth"))
        return "Сервер отклонил продление доступа. Проверьте токен в настройках.";
      if (e.contains("renewal_failed_keystore"))
        return "Не удалось открыть ключ устройства. Подтвердите токен в настройках.";
      if (e.contains("renewal_failed_tls") || e.contains("renewal_failed_certificate"))
        return "Срок сертификата истёк. Защищённое соединение для продления не установлено. Откройте «Полная диагностика».";
      return "Срок сертификата истёк. Не удалось получить новый. Откройте «Полная диагностика».";
    }
    if (e.contains("auth") || e.contains("http_403"))
      return "Сервер не подтвердил доступ. Проверьте токен или обратитесь к владельцу VPN.";
    if (e.contains("certificatenotyetvalid"))
      return "Сертификат ещё не вступил в силу. Проверьте дату и время телефона.";
    if (e.contains("certificateexpired"))
      return "Срок сертификата истёк. Откройте «Полная диагностика» для проверки продления.";
    if (e.contains("certificate") || e.contains("certpath"))
      return "Не удалось проверить сертификат. Запустите полную диагностику в настройках.";
    if (e.contains("unknownhost") || e.contains("dns"))
      return "Не удалось найти сервер по имени. Проверьте соединение и повторите подключение.";
    if (e.contains("timeout") || e.contains("timed out"))
      return "Сервер пока не ответил";
    if (e.contains("unexpected_exit"))
      return "Маршрут не подтвердил выход через Эстонию и не прошёл проверку.";
    return "Подключение пока не установлено";
  }
}
