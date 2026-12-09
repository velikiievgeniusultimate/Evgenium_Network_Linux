# Отчёт по реализации аналитики, приватной телеметрии и ограничения скорости для `panel.velikiievgenius.com` (F16 / M9)

**Дата:** 2026-12-09 UTC  
**Статус:** **ВЫПОЛНЕНО И ВНЕДРЕНО В ПРОДАКШН** (zero-downtime деплой на `HSVDS` и `Estonia`, все автотесты 105/105 PASS, живые проверки пройдены, двухуровневый справедливый шейпер `200 Мбит/с` по умолчанию / `475 Мбит/с` корень + приоритет `1:10` активен на живом `HSVDS`).

---

## 1. Архитектура решения

Реализация строго сохраняет двухпроцессную модель изоляции привилегий `panel.velikiievgenius.com` и инварианты безопасности/совместимости (R3, F5):

1. **`server/telemetry/` — непрерывный демон телеметрии (`evgenium-telemetry.service`):**
   - `privacy.py`: жёсткая allowlist-санитизация и инвариантный валидатор `assert_zero_destination_record()`, запрещающий любые домены, URL (`http/https/ws/ftp/socks`), DNS-запросы, SNI, целевые внешние IPv4/IPv6 и порты, дампы пакетов, `conntrack`, `wg show ... dump`, `/var/log/evgenium-link/services.jsonl` и `remote_host` (WAN IP клиентов); `is_allowed_ip_string()` строго отклоняет невалидные/неразрешённые строки (`False` при `ValueError`).
   - `storage.py`: SQLite в режиме `PRAGMA journal_mode=TRUNCATE` (`PRAGMA busy_timeout=15000`, короткие `BEGIN IMMEDIATE`-транзакции, без `immutable=1` fallback в `evg-panel` `?mode=ro`) на `/var/lib/evgenium-telemetry/telemetry.sqlite3` (`0640 root:evg-panel`) с 5-секундными сырыми сэмплами (`15m`), минутными роллапами (`1h`/`24h`) и 5-минутными роллапами (`7d`), `MAX(nic_drops)/MAX(nic_errors)` в `system_rollups`, `HAVING COUNT(*) > 0` в роллапах (защита от `link_sample=None`), точной привязкой `availability_pct` по окнам (`15m`→`link_samples`, `1h`/`24h`→`1m`, `7d`→`5m`), плюс таблица инцидентов (30 дней, до 50 000 записей).
   - `collector.py`: опрашивает `HSVDS` (`/proc/{stat,meminfo,loadavg,net/dev}`, `statvfs`, `systemctl show`, `wg show latest-handshakes|transfer`, `swanctl --list-sas --raw` с немедленным удалением `remote-host`, `/run/evgenium-link-rs/stats.json`, `/var/lib/evgenium-link/resilient-health-state.json`, `127.0.0.1:24597/metrics`), рассчитывает реальный битрейт `upload_mbps` / `download_mbps` и потиковые дельты `throttled_drops` / `throttled_overlimits` из счётчиков `tc` с сохранением `_prev_shaper` при временных сбоях `collect_stats()`, долю нагрузки `%` каждого устройства, сохраняет `shaper_policy` в `collector_state`/`snapshot.json` и пересогласовывает динамические `remote-vips` в `tc`.
   - `incidents.py`: инкрементальный tail `/var/log/evgenium-link/health.jsonl` (с отслеживанием `inode` и смещения), детектирование `inner_ok=false`, `egress_ok=false`, failover-переключений (`switch_own_transport`), `transport_repair`, всплесков потерь / AEAD-ошибок `evgenium-link-rs`, ошибок TLS/CRL/очереди `evgenium-tunnel-rs`, рестартов `systemd` (`NRestarts`), коротких флапов клиентских сессий (без WAN IP) и санитизированных классов ошибок `journalctl`.
   - `estonia_telemetry.py`: лёгкий read-only скрипт `/usr/local/sbin/evgenium-estonia-telemetry` на Эстонии (без `wg` CLI — только `/proc`, `statvfs`, `evgenium-link-rs`, `127.0.0.1:24596/metrics`, `systemctl show`), опрашиваемый с `HSVDS` внутри `netns evg-link` по внутреннему туннелю `10.203.81.2 → 10.203.81.1:22` через forced-command SSH-ключ с плавной деградацией при недоступности.

2. **`server/bandwidth_shaper.py` — двухуровневый справедливый шейпер на уровне ядра (`tc` HTB + `fq_codel`):**
   - Использует транзитную пару `evg-relay-host` (root netns) ↔ `evg-relay-peer` (`netns evg-link`), через которую проходит 100% форвардируемого трафика как WireGuard (`10.78.0.0/16`), так и IKEv2 (`10.77.0.0/24`):
     - **Скачивание (Estonia → Client):** egress `tc` HTB + `fq_codel` на `evg-relay-peer` (`match ip dst <vip>/32`) + синхронный egress на `evg-clients` для локального Russia-exit WG.
     - **Отдача (Client → Estonia):** egress `tc` HTB + `fq_codel` на `evg-relay-host` (`match ip src <vip>/32`).
   - **Корневой потолок канала (`1:1`, `ROOT_AGGREGATE_CAP_MBPS = 475.0 Мбит/с`):** намеренно выставлен ниже порога внешнего межсерверного полисера (`~510–575 Мбит/с`, доказанного в `docs/INTERSERVER_1G_REPORT.md`), чтобы очереди управлялись локально на `HSVDS` дисциплиной `fq_codel` без 40%-ных внешних дропов полисера.
   - **Стандартный лимит по умолчанию (`DEFAULT_CLIENT_LIMIT_MBPS = 200.0 Мбит/с`) + справедливое деление полосы:** каждый существующий и новый клиент (WireGuard и IKEv2) по умолчанию ограничен на **`200 Мбит/с`** (`ceil`), а гарантированный `rate` распределяется справедливо между активными клиентами из пула `440 Мбит/с` (`475 - 25 - 10`, сумма `rate` строго `<= 475 Мбит/с` без оверкоммита). Индивидуальные лимиты (`0.5..1000.0` Мбит/с) или явный режим без индивидуального лимита (`unlimited: true`, до `475 Мбит/с` общего пула) задаются из панели; сброс (`clear-limit`) возвращает клиента к `200 Мбит/с` по умолчанию. Класс по умолчанию `1:9999` (`rate 10mbit ceil 200mbit prio 2`, `fq_codel`) гарантирует ограничение `200 Мбит/с` даже для новых подключений между 5-секундными циклами `reconcile()`.
   - **Приоритетная защита keepalive, рукопожатий, DNS и ICMP (`1:10`, `prio 0`, `rate 25mbit ceil 60mbit`, `quantum 300`, `fq_codel`):** фильтры `u32` на `prio 1` (строго до клиентских VIP-фильтров) направляют в `1:10` исключительно **ICMP** (`ip protocol 1`), **порт 53** (`UDP/TCP dport/sport 53`, только заголовок L4 — ноль инспекции имён DNS!) и **короткие управляющие/keepalive/ACK-пакеты** (`ip total len < 128` байт).
   - Персистентное хранение переопределений в `/var/lib/evgenium-panel-broker/limits.json` (`0600`), автоматическая очистка при отзыве устройства или удалении аккаунта, автоматическая привязка динамических IKEv2 `remote-vips`, детерминированный распределитель minor ID `>= 100` (`_assign_minors`, без коллизий с `1:10` и `1:9999`) и сбор `collect_control_stats()` / `policy_summary()`.

3. **`server/panel/` — бэкенд, безопасность и RU/EN интерфейс:**
   - `broker.py`: добавлены операции `get-limits`, `set-limit` (включая `unlimited`), `clear-limit`, `shaper_policy` в `snapshot`, расширен список служб в `health()`, `parse_connections()` прогоняется через `sanitize_client_session()` (удаляя `remote_host` и внешние `virtual_ips`).
   - `app.py`: добавлены owner-only маршруты `/api/analytics/overview`, `/api/analytics/clients`, `/api/analytics/servers`, `/api/analytics/incidents`, `/api/limits/account/<id>`, `/api/limits/device/<id>/<dev_id>` с передачей `shaper_policy` и сохранением `evg_panel_session`, `evg_panel_device`, `scrypt` + TOTP, `ProxyFix`, `MAX_CONTENT_LENGTH=4096` и строгого CSP `'self'`.
   - `templates/index.html`, `static/panel.css`, `static/panel.js`: добавлен баннер состояния справедливого шейпера (`Root Cap: 475 Mbps`, `Default Client Cap: 200 Mbps`, `Fair Sharing: HTB + fq_codel`, `Keepalive/DNS/ICMP Priority (1:10): 0 drops`, число активных клиентов), бейджи `200 Мбит/с (по умолч.)` / `200 Mbps (default)` и `475 Мбит/с (без инд. лимита)` / `475 Mbps (uncapped)`, кнопки пресетов `200` / `Без инд. лимита (475)` / `Сбросить на 200 Мбит/с`, полный перевод предлогинного экрана входа (`#page-label`, `#auth-title`, `#auth-subtitle`, `#updated`) при переключении `RU / EN`, а также интерактивные SVG-графики (без CDN) и лента стабильности.
   - `install.sh`: идемпотентное обновление `/opt/evgenium-panel/`, настройка `evgenium-telemetry.service` и обновление `ReadOnlyPaths` в `evgenium-panel.service` без сброса `panel.sqlite3`, `config.json`, `accounts.json`, `vault.key` и без затрагивания активных VPN-туннелей.

---

## 2. Локальная верификация (пройдено 100%)

| Набор тестов | Команда | Результат |
|---|---|---|
| E2E F5 (нерегрессия портала и брендинга `EvgeniumVPN`) | `python3 tests/e2e/run_e2e.py --feature F5 -v` | **14/14 PASS** (`T1=5, T2=5, T3=3, T4=1`) |
| Отзыв аккаунтов и сертификатов | `python3 -m unittest discover -s tests -p "test_account_revocation.py" -v` | **4/4 PASS** |
| WireGuard enrollment и запрет `wg dump` | `python3 -m unittest discover -s tests -p "test_wireguard_enrollment.py" -v` | **14/14 PASS** |
| Новые stdlib-тесты приватности, шейпера и Эстонии | `python3 -m unittest discover -s tests -p "test_panel_*.py" -v` | **3/3 PASS** |
| Полный набор тестов панели (auth, TOTP, CSRF, API, privacy, shaper 200M/475M/1:10, rollups, incidents, UI/CSP) | `<scratch_venv>/bin/python -m unittest discover -s server/panel/tests -v` | **70/70 PASS** |

---

## 3. Живой деплой, проверка приватности и изолированное тестирование шейпера (`HSVDS` / `Estonia`)

1. **Zero-Downtime деплой на `Estonia` и `HSVDS`:**
   - На `Estonia` (`10.203.81.1`) развёрнут read-only скрипт `/usr/local/sbin/evgenium-estonia-telemetry` и принудительный SSH-ключ (`command="/usr/local/sbin/evgenium-estonia-telemetry",no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty`) по внутреннему туннелю `evg-wg` (`10.203.81.2 → 10.203.81.1:22`, без правки `nftables`). Проверка: `HSVDS_TO_ESTONIA_SSH_OK estonia True ram_total_mb= 3915 linkrs_peer_ready= True units= 12`.
   - На `HSVDS` (`195.209.211.163`) выполнен `server/panel/install.sh`. Все службы активны (`active`): `evgenium-panel-broker`, `evgenium-telemetry`, `evgenium-panel`, `evgenium-panel-tunnel`, `evgenium-connect-front`. SHA-256 всех 13 файлов в `/opt/evgenium-panel/` и 3 файлов на `Estonia` совпадает с репозиторием на 100%.
   - Внешняя проверка `https://panel.velikiievgenius.com/`: `HTTP/2 200`, строгий `Content-Security-Policy: default-src 'self'...`, `Strict-Transport-Security: max-age=31536000`, `/static/panel.js?v=m9-2` (`61155` Б, `HTTP/2 200`) и `/static/panel.css?v=crimson-4` (`17454` Б, `HTTP/2 200`), `/api/session` выдаёт корректный JSON с CSRF-токеном, `/api/analytics/overview` без авторизации возвращает `401`.
   - Живое дерево `tc` на `HSVDS` после деплоя:
     - `evg-relay-peer` (`netns evg-link`): `40` классов HTB (`1:1` `475Mbit`, `1:10` `25Mbit/60Mbit prio 0`, `1:9999` `10Mbit/200Mbit prio 2`, + `37` активных клиентских VIP), `1:10` обработал `3,061` пак. (`dropped 0`).
     - `evg-relay-host`: `40` классов HTB, `1:10` обработал `8,488` пак. (`dropped 0`).
     - `evg-clients`: `29` классов HTB (`1:1`, `1:10`, `1:9999`, + `26` WG peers), `1:10` обработал `697` пак. (`dropped 0`).

2. **Живая проверка телеметрии и Zero-Destination Privacy (`evg-panel` `?mode=ro` без `immutable=1`):**
   - Непривилегированный пользователь `evg-panel` прочитал живую БД `/var/lib/evgenium-telemetry/telemetry.sqlite3` (`journal_mode=TRUNCATE`, без `immutable=1`!) через прямой `sqlite3.connect('file:...?mode=ro', uri=True)` (`DIRECT_MODE_RO_SYSTEM_COUNT=734`) и `TelemetryStore(..., readonly=True)`, прошёл `assert_zero_destination_record()` по всем 4 окнам (`15m`/`1h`/`24h`/`7d`), всем строкам всех 9 таблиц (`system_samples=734`, `client_samples=19451`, `incidents=138`, и др.) и `/run/evgenium-telemetry/snapshot.json` (`clients_online=15`, `clients_total=53`, `shaper_policy`: `default_limit_mbps=200.0`, `root_cap_mbps=475.0`, `control_class_drops=0`, `control_class_packets=13522`, `active_shaped_clients=37`).

3. **Реальное изолированное тестирование двухуровневого шейпера и конкуренции нескольких клиентов (`BandwidthShaper` на ядре `HSVDS` `6.8.0-134-generic`):**
   - Изолированная пара одноразовых пространств имён `evg-m9-cli ↔ evg-m9-srv` (`10.78.250.1 ↔ 10.78.250.11..14`, `MTU 1360`), правила применены непосредственно через `BandwidthShaper.reconcile()`:
     - **1 неконфигурированный клиент (дефолт `200 Мбит/с`):** **`190.42 Мбит/с`** (чётко ограничен дефолтным потолком `200 Мбит/с`, а не `475 Мбит/с` или `10G`).
     - **3 тяжёлых TCP-клиента (`-P 4` каждый) + 4-й клиент с непрерывным ICMP (`ping -i 0.1`):**
       - Клиент 1: **`109.40 Мбит/с`** / без 4-го TCP-потока: **`150.37 Мбит/с`**
       - Клиент 2: **`109.22 Мбит/с`** / без 4-го TCP-потока: **`150.79 Мбит/с`**
       - Клиент 3: **`109.58 Мбит/с`** / без 4-го TCP-потока: **`150.99 Мбит/с`**
       - 4-й клиент (при одновременной TCP-нагрузке): **`124.08 Мбит/с`**
       - Агрегат под `1:1` (`475 Мбит/с`): **`452.28 Мбит/с`** (`452.14 Мбит/с` при 3 тяжёлых потоках — строго `<= 475 Мбит/с`, до внешнего полисера `~510–575 Мбит/с` не доходит).
       - **ICMP у 4-го клиента под полной нагрузкой:** **`0%` потерь** (`50/50` и `45/45` доставлено), RTT **`0.025–0.029 мс`** (макс. `0.048–0.101 мс`).
       - **Приоритетный класс `1:10`:** `138` пакетов (`10,910` байт), **`dropped 0, overlimits 0`**.
   - Также проверено `25` комбинаций паритета `effectiveLimit()` между `panel.js` (через `node`) и `BandwidthShaper.effective_limit()`.

4. **Проверка неразрушения действующей сети (R3 Pre-Check vs Post-Check):**
   - `wg show evg-clients peers`: `26 → 26` (без изменений).
   - `swanctl` `ESTABLISHED` SAs: `11 → 11` (без изменений).
   - `evgenium-link-rs`, `evgenium-resilient-link` (`HSVDS`) и `evgenium-link-rs`, `evgenium-direct-evgt-rs`, `x-ui`, `nginx` (`Estonia`): `active → active`.
   - БД `/var/lib/evgenium-panel/panel.sqlite3`: `owner=1 → 1`, `sessions=4 → 4`, `trusted_browsers=4 → 4`, `audit=56 → 56` (сессии, браузеры и TOTP владельца сохранены).
   - Временные пространства имён `evg-m9-cli` / `evg-m9-srv` и временные директории удалены.
