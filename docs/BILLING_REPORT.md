# Отчёт по реализации биллинга, управления доступом и релизов 3 платформ (M10 / SM1–SM5)

**Дата:** 2026-12-09 UTC  
**Статус:** **ВНЕДРЕНО В ПРОДАКШН (ZERO-DOWNTIME)** — серверный стек биллинга и исправления SM1 развёрнуты на `HSVDS` и `Estonia` без разрыва активных VPN-сессий (`R3`), релизы Linux (`v0.7.1`), Windows (`windows-v0.3.1`) и подписанный Android (`android-v0.3.0`, `versionCode 23`) опубликованы на GitHub.

---

## 1. Архитектура системы биллинга и контроля доступа

1. **Трёхуровневая модель тарифов и Master Access Switch (`server/billing.py`):**
   - **Master Access Switch (`manual_enabled`):** мгновенный главный рубильник доступа на уровне аккаунта, независимо от выбранного тарифа.
   - **Три тарифа (`Europe/Moscow`, `MSK`):**
     - `infinite` (`Бесконечный`) — бессрочный доступ при `manual_enabled = True`;
     - `custom` (`Нестандартный`) — ручной кликабельный календарь с отдельными оплаченными днями, `+1 день` и `+1 месяц`;
     - `standard` (`Стандартный`) — месячный расчёт с `31`-дневным льготным периодом (`grace_unpaid`, плашка «Текущий месяц не оплачен»), автоматическим продлением от текущей даты оплаты (`mark_paid`) и поддержкой точечного отключения дней (`toggle_day(..., 'off')` → `suspended_calendar`).
   - **Zero-Disconnect Migration Default:** каждый существующий неудалённый аккаунт из `/var/lib/evgenium-enrollment/accounts.json`, отсутствующий в `billing.json`, автоматически оценивается как `tariff = "infinite"` (`Бесконечный`), `manual_enabled = True`, `vpn_allowed = True`.

2. **Изоляция привилегий и Zero-Destination Privacy:**
   - Веб-панель `evg-panel` (`server/panel/app.py`, `InaccessiblePaths=/var/lib/evgenium-enrollment`) взаимодействует только через UNIX-сокет брокера `/run/evgenium-panel-broker/admin.sock` с проверкой `SO_PEERCRED` (`uid == evg-panel`).
   - Корневой брокер `evgenium-panel-broker` и корневой сервис `evgenium-token-issuer` (`accounts.lock`, `ca.lock`) изолированно управляют `accounts.json`, `billing.json`, WireGuard (`evg-clients`) и IKEv2 CRL.
   - Клиентские эндпоинты `/api/billing`, `/api/billing/status` (`connect.velikiievgenius.com`) и `:8443/billing` (`server/diagnostic_collector.py`) проходят строгую валидацию `safe_billing()` и `assert_zero_destination_record()`, не раскрывают токен и возвращают `200` со статусом подписки даже при блокировке доступа (`vpn_allowed = False`).
   - Периодический таймер `evgenium-billing-sync.timer` (каждые `60s`) вызывает `/usr/bin/python3 /usr/local/sbin/evgenium-token-issuer sync-access` для автоматического согласования полномочий по времени `MSK`.

---

## 2. Ремедиация SM1 (4 замечания `challenger_m10_sm1`)

1. **[Critical] Единый объединённый CA-подписанный CRL (`HSVDS` + `Estonia`):**
   - **Проблема:** два отдельных CRL (`devices.pem` и `suspended.pem`) от одного CA приводили к отбрасыванию более старого CRL в strongSwan (`crl_is_newer`) и игнорированию второго блока PEM в OpenSSL `-CRLfile`.
   - **Решение:**
     - `server/token_issuer.py` формирует **единый объединённый CRL** `/etc/swanctl/x509crl/runtime-crl.pem` (`0644`, под `ca.lock`), объединяя все отозванные `'R'`-строки `PKI/index.txt` с временно заблокированными по биллингу `'V'`-сертификатами (`_build_merged_crl`), не модифицируя `PKI/index.txt` и удаляя конкурирующие `devices.pem` / `suspended.pem`.
     - Постоянный CRL (только реальные `'R'`-отзывы) записывается в `/var/lib/evgenium-enrollment/devices-permanent.pem` (`0644`) вне `/etc/swanctl/x509crl/` и `/root/` (совместимо с `ProtectHome=yes` в `evgenium-diagnostic-{collector,direct}`).
     - `server/diagnostic_collector.py` читает `devices-permanent.pem`, поэтому временно приостановленные по биллингу устройства не блокируются по mTLS на `:8443` и сохраняют возможность получать статус подписки.
     - `scripts/direct-ingress/evgenium-tunnel-rs-hsvds.service` обновлён параметром `--crl /etc/swanctl/x509crl/runtime-crl.pem`.
     - На `Estonia` (`revocation-{sync,import,watch}.py`) синхронизируются объединённый `devices.pem` (перезагружается через `swanctl --load-creds` + `SIGHUP evgenium-direct-evgt-rs` с `0` разрывов) и `devices-permanent.pem` (перезапуск `evgenium-direct-{tls,health,evgt}` выполняется **только** при изменении множества серийных номеров `last_perm_serials`).

2. **[Medium] `server/billing.py` `add_month` на конце месяца и устаревший `anchor_day`:**
   - При ручных мутациях (`add_days`, `toggle_day`) на `custom`/`infinite` очищается устаревший `anchor_day`.
   - В `add_month()` сохранённый `anchor_day` переиспользуется только когда `start = paid_end + 1d` совпадает с `anchor_day` или его зажимом на конец месяца; иначе `anchor_day = start.day` (исключён перескок через два месяца, напр. `Jan 31 + 1d + 1m -> 2026-02-28`, `29` дней).

3. **[Low] `toggle_day(..., 'off')` внутри тарифа `standard`:**
   - `evaluate_account()` учитывает `custom_days[today] == 'off'` в `standard` (`vpn_allowed = False`, `status = 'suspended_calendar'`, `remaining_days = 0`), а `mark_paid()` очищает `'off'`-переопределения в интервале `[ref, new_paid_through]`.

4. **[Note] Параллельная обработка burst-запросов в `server/token_issuer.py`:**
   - `UnixStreamServer` заменён на `ThreadingIssuerServer(socketserver.ThreadingUnixStreamServer)` с `request_queue_size = 32` и `daemon_threads = True`; потоки синхронизируются по `accounts.lock` и `ca.lock`.

---

## 3. Подготовка сборок и релизов 3 платформ

| Платформа | Версия | Артефакты и проверка |
|---|---|---|
| **Linux (CLI + Qt6 QML GUI)** | `0.7.1` | Восстановлены `dist/vpn-manager-0.7.0.tar.gz*` (`v0.7.0`). Обновлены `VERSION`, `src/vpnctl.py`, `CHANGELOG.md` (`## Linux 0.7.1 — EvgeniumVPN`). Детерминированный пересбор `scripts/build_release.py --channels stable experimental testing`: `dist/vpn-manager-0.7.1.tar.gz` (`139446` Б, `sha256: 20d465b74a280495aeabccba3beaff12a9b0f11446a16bc1673ab6abb51e4984`), обновлены `update/{stable,experimental,testing}.json`, опубликован релиз `v0.7.1`. `tests/test_release.py`: `2/2 OK`. |
| **Windows (x64 WPF + Go Engine)** | `0.3.1` | Обновлены `windows/VERSION`, `windows/Evgenium.ps1`, `windows/README.txt`, `windows/widgets/Package.appxmanifest` (`0.3.1.0`), `server/connect/templates/index.html` (`windows-v0.3.1`), `windows/test_windows_contracts.py` и `CHANGELOG.md` (`## Windows 0.3.1 — EvgeniumVPN`). `windows` unit-тесты: `24/24 OK (skipped=4 Windows-only)`. Опубликован релиз `windows-v0.3.1` (`Evgenium-Windows-0.3.1-x64-Setup.exe`, `24625864` Б, `sha256: 995ddc7fa331ba68575f7590430a7c636ce76406943889b107bd3a71ca05acc3`), манифесты `releases/windows/stable.json` и `releases/windows/experimental.json` обновлены до `0.3.1`. |
| **Android (APK + GPL-2.0 Bundle)** | `0.3.0` (`versionCode 23`) | Локальная релизная сборка и подпись (`EVG_ANDROID_RELEASE=1`, `EVG_SIGNING_DIR=/home/Evgenius/Desktop/Evgenium-Android-Release`): `Evgenium-Android-0.3.0.apk` (`sha256: bb38208008f993fc8926a68e834de840efeb070ddc43276bc9871bb744b4dcf9`). Проверено `apksigner verify --print-certs` (`2cc051f3ec0950ac29a3e86772449e9d8492fed078e323768d25facb397f9aee` — точное совпадение с `android/release-certificate.der`) и `zipalign -c -P 16 4`. Опубликован стабильный релиз [`android-v0.3.0`](https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/tag/android-v0.3.0) с GPL-2.0 комплектом (`Evgenium-Android-0.3.0-sources.tar.gz`, `SBOM.json`, `SHA256SUMS`, `SOURCE-README.txt`). Обновлены `releases/android/{stable,experimental,beta}.json`, `android/update-manifest.py --check` пройден. |

---

## 4. Zero-Downtime деплой и Live-проверка (`HSVDS` & `Estonia`, соблюдение `R3`)

### 4.1 Соблюдение `R3` (`ownpc` и непрерывность работы)
- К хосту `ownpc` не выполнялось никаких обращений.
- На `HSVDS` перед деплоем зафиксировано: `7` активных IKEv2 SA (`swanctl --list-sas`), `28` WireGuard-пиров на `evg-clients` (в ходе live-работы выросло до `29` до smoke-теста), `2` активных соединения `:24579` (`evgenium-tcp-relay`), `0` активных подключений `:24583`, `LISTEN 0 128` на `10.77.0.1:8443` и `195.209.211.163:8443`, `panel.sqlite3` `PRAGMA integrity_check = ok`.
- При обновлении `Estonia` перезапущен **только** `evgenium-direct-revocation.service`; сервисы `evgenium-link-rs`, `evgenium-direct-evgt` (`:24578`), `evgenium-direct-evgt-rs` (`:24582`), `evgenium-direct-tls` (`:24571`), `evgenium-direct-ike`, `evgenium-direct-health` сохранили `NRestarts=0` и исходные `ExecMainStartTimestamp`; пересылка `:24579` и `net.ipv4.conf.evg-link-rs.forwarding=1` не нарушены.
- При обновлении `HSVDS` сервисы `strongswan`, `evgenium-link-rs`, `evgenium-tcp-relay` (`:24579`), `evgenium-wireguard-ingress` (`evg-clients`), база `panel.sqlite3` и `/etc/evgenium-panel/config.json` не затрагивались (`NRestarts=0`, все `7` IKEv2 SAs и активные `:24579` соединения сохранены).
- `sync-access` создал `/var/lib/evgenium-enrollment/devices-permanent.pem` (`0644`) и `/etc/swanctl/x509crl/runtime-crl.pem` (`0644`), удалил `/etc/swanctl/x509crl/devices.pem`, `evgenium-tunnel-rs-hsvds.service` перезапущен при `0` активных подключений `:24583` с флагом `--crl /etc/swanctl/x509crl/runtime-crl.pem`, `evgenium-billing-sync.service` завершается успешно, оба `:8443` коллектора работают с `LISTEN 0 128`.

### 4.2 R3-безопасный live smoke-тест (эфимерный WireGuard-only аккаунт)
- Проверены публичные эндпоинты:
  - `https://panel.velikiievgenius.com/` (`HTTP/2 200`, строгий CSP `default-src 'self'`, HSTS `max-age=31536000`), `/api/session` (CSRF), `/api/dashboard` без сессии (`401`).
  - `https://connect.velikiievgenius.com/` содержит ссылку на `windows-v0.3.1`.
- Все `14` существующих неудалённых аккаунтов на `HSVDS` по умолчанию имеют `tariff = "infinite"`, `access_enabled = True`, `vpn_allowed = True`.
- Создан временный WG-only аккаунт `__sm5_wg_smoke__` (без выпуска и отзыва сертификатов IKEv2):
  - Регистрация через `https://connect.velikiievgenius.com/api/enroll` (`address = 10.78.0.113/32`), количество пиров `evg-clients` выросло с `29` до `30`.
  - `POST https://connect.velikiievgenius.com/api/billing` и `POST https://195.209.211.163:8443/billing` вернули `200`, `tariff = "infinite"` (`Бесконечный`), `vpn_allowed = True`, и прошли `assert_zero_destination_record()`.
  - `Master Switch OFF` + `sync-access`: пир удалён из `evg-clients` (`29`), `/api/billing` возвращает `access_enabled = False, vpn_allowed = False`, `/api/enroll` отклонён (`401 token_invalid`), при этом на `Estonia` синхронизированы `devices.pem` и `devices-permanent.pem` при `0` рестартов `:24578`/`:24571`/`health`.
  - `Master Switch ON`: пир восстановлен в `evg-clients` (`30`).
- После удаления тестового аккаунта (`{'deleted': True}`) и очистки временной записи `billing.json`: `evg-clients` вернулся к исходным `29` пирам, `7` IKEv2 SA и `devices-permanent.pem` не изменились, все сервисы `HSVDS` и `Estonia` активны с `NRestarts=0`.
