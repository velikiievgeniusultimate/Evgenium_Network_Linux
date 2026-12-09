# Аудит проекта Evgenium Network (`Evgenium_Network_Linux` → `EvgeniumVPN`)

**Дата аудита:** 2026-12-09  
**Базовый коммит:** `ead76dd` (`main`)  
**Область аудита:** Linux-клиент и установщик, Windows-клиент и Go-движок, Android-клиент, серверная часть (`token_issuer`, `wireguard_backend`, `diagnostic_collector`, портал `connect`/`panel`, скрипты `direct-ingress` и `server-link`), система самообновления и CI/CD-процессы (`.github/workflows/`).

---

## 1. Резюме и ключевые выводы

1. **Критические блокировки универсальности («мало тестеров — код обязан работать везде»):**
   - Установщик Linux (`install.sh:42-53`) и модуль телеметрии (`src/support_reports.py:19, 60-62`) проверяют только точный `ID` дистрибутива без разбора `ID_LIKE`, отсекая производные Arch/Fedora/Debian/Ubuntu (Linux Mint, Pop!_OS, Kali, CachyOS, Nobara, Bazzite, AlmaLinux и др.).
   - В Linux (`src/vpn_tunnel.py:946-956`) и Windows (`windows/Evgenium.ps1:187-197`) сетевой слой падает при отсутствии IPv4-шлюза по умолчанию (PPPoE `ppp0`, LTE `wwan0`, IPv6-only или кратковременный обрыв Wi-Fi).
   - На Windows `physicalIndex()` (`windows/engine/bridge_windows.go:45-62`) каждые 30 секунд и при каждом UDP-соединении запускает `powershell.exe`, что создаёт задержки 300–1000 мс и провоцирует срабатывания Windows Defender / EDR.

2. **Проблемы производительности и транспорта (подтверждено живыми тестами и кодом):**
   - Python-реализация TLS-транспорта (`src/tls_transport.py:6-30`) использует `asyncio.Queue(32)` с молчаливым отбрасыванием пакетов при переполнении (`except asyncio.QueueFull: pass`), жёстко фиксирует первый порт UDP-пира и вызывает `await writer.drain()` на каждый пакет без батчинга и `TCP_NODELAY`.
   - При каждом подключении после сброса кэша (`src/vpn_tunnel.py:1574-1591`) клиент последовательно перебирает всех кандидатов и гоняет внешние замеры через `speed.cloudflare.com`, что занимает 2–7 минут. Фоновый `egress_health()` опрашивает внешние HTTPS-эндпоинты каждые 2–5 с и обрывает здоровый туннель после двух кратковременных таймаутов.
   - Межсерверный линк `HSVDS ↔ Estonia` (`evg-link`) деградировал по прямым каналам (`tcp`, `hy`, `home`, `reality`, `xhttp` в состоянии `no_reply` с `2026-12-06T12:19:53Z–12:20:04Z` из-за сетевой фильтрации прямых TCP/UDP/ICMP-пакетов с RU на `38.180.164.67`), а канал `evgt` сломан отдельно из-за просроченных с `2026-11-21T21:12:25Z` сертификатов `/etc/evgenium-tunnel/{server,client}.pem`. На текущий момент `evg-link` держится на `gre` (протокол IP 47, RTT ~25.5 мс) и резервном `xhttpcf` (через Cloudflare).

3. **Критические ограничения обновлений, каналов и переименования в `EvgeniumVPN` (R4, R5):**
   - Ни одна из трёх клиентских платформ (Linux, Windows, Android) не имеет выбора канала обновлений (`stable` vs `experimental`).
   - Существующие клиенты жёстко привязаны к текущему слагу GitHub-репозитория `velikiievgeniusultimate/Evgenium_Network_Linux`, строгим форматам версий (`^\d+\.\d+\.\d+$` в Windows/Linux) и фиксированным путям манифестов/ассетов (`update/stable.json`, `releases/windows/stable.json` + `Evgenium-Windows-<ver>-x64-Setup.exe`, `releases/android/beta.json`).
   - В репозитории и на серверах/рабочей станции **отсутствует** релизный Android-ключ подписи (`release.p12` + `store-password.txt`, соответствующий `UpdatePolicy.SIGNER` = `2cc051f3...`). Без передачи этого ключа пользователем невозможно подписать релизный APK `0.3.0` для автообновления с `0.2.11-beta`.

4. **Критическая мина в масштабировании пула WireGuard:**
   - Пул WireGuard `10.78.0.0/24` ограничен 253 адресами за всё время жизни сервиса (tombstone-записи не освобождаются; на живом HSVDS занято уже 103/253).
   - Слепое расширение до `/16` сломает адресацию IPv6 в `server/connect/app.py:68` (`int(address.ip) & 255` даст коллизии между `10.78.0.x` и `10.78.1.x`) и заблокирует подключение всех текущих Windows-клиентов `0.2.11` (`windows/Evgenium.ps1:135`, `windows/engine/policy.go:130`).

---

## 2. Полный реестр найденных багов и краевых случаев

### 2.1 Linux-клиент и установщик

| # | Серьёзность | Компонент / место | Описание бага и влияние | Рекомендуемое исправление |
|---|---|---|---|---|
| L1 | **High** | `install.sh:42-53`, `src/support_reports.py:19, 60-62` | Игнорируется `ID_LIKE` в `/etc/os-release`. Linux Mint, Pop!_OS, Kali, LMDE, CachyOS, Nobara, Bazzite, Alma/Rocky падают на установке; в телеметрии неизвестные `ID` сводятся к `'other'`. | Разбирать оба поля `ID` и `ID_LIKE`, маппить семейства `arch`/`fedora`/`debian`, отдельно диагностировать immutable-ОС (`ostree`, SteamOS, NixOS). |
| L2 | **High** | `install.sh:152-160, 344` | На Fedora без KDE (`qt6-qtdeclarative` не установлен) установщик падает без `--cli-only`. При `--repair` строка `344` безусловно перезаписывает `manager_manifest_url` на `stable.json`, сбрасывая выбранный канал. | Предлагать установку `qt6-qtdeclarative` + `qt6-qtdeclarative-devel` (или fallback на CLI с предупреждением); использовать `setdefault` / явный флаг `--channel`. |
| L3 | **High** | `src/vpn_tunnel.py:131, 143-160`, `src/vpnctl.py:3990-4002` | В `vpn_tunnel.py:ensure_dependencies()` нет обхода битых сторонних реп Arch (`arch_install_dependencies` есть только в `install.sh:66-94`). Кроме того, `ensure_evgt_binary()` (`line 131`) делает одиночный `urlopen(..., timeout=30)` без ретраев и падает при активном kill switch после аварийного обрыва. | Перенести `arch_install_dependencies` в `vpnctl`/`vpn_tunnel`; использовать ретраи `http_get` и предзагружать/включать бинарник туннеля на этапе `install.sh` / обновления. |
| L4 | **Critical** | `src/vpnctl.py:1495-1553, 2081, 4123, 4133, 4205`, `src/evgenium_gui.qml:140-146, 629`, `update/testing.json` | 1) Нет выбора канала `stable` / `experimental` в CLI и GUI. 2) Проверка `if version == MANAGER_VERSION:` (`line 2081`) допускает тихий даунгрейд при откате манифеста или старом кэше CDN. 3) `http_get()` (`line 1497`) проверяет только `scheme == "https"`, но не домен (в отличие от `install.sh:250-254` и Android `UpdatePolicy.allowed`). 4) В `evgenium_gui.qml:140-146, 629` колбэк `action()` игнорирует `_reply.output` — нажатие «Проверить обновления» не показывает пользователю статус. 5) `self_test` (`line 4133`) и `support_reports.py:17` требуют `^\d+\.\d+\.\d+$`, отвергая суффиксы `-exp.1`. | Добавить `--channel stable\|experimental` и модальный диалог выбора в GUI с выводом результата; сравнивать SemVer (запретить неявный даунгрейд); добавить allowlist доменов GitHub; поддержать экспериментальные сборки через `experimental.json` (числовой или SemVer с пререлизом после обновления регексов). |
| L5 | **High** | `src/tls_transport.py:6-30, 67` | `asyncio.Queue(32)` молча теряет пакеты (`except asyncio.QueueFull: pass`); `if self.peer != peer: return` (`line 11`) фиксирует первый локальный UDP-порт навечно (ломает реконнект); `await writer.drain()` вызывается на каждый пакет без `TCP_NODELAY` и батчинга; сервер ограничен 64 сессиями суммарно (`line 67`). | Заменить на нативный Rust-транспорт `evgenium-tunnel-rs` (очередь 1024+, батчинг до 32 фреймов, `TCP_NODELAY`, heartbeat RTT, высокий лимит сессий). |
| L6 | **High** | `src/vpn_tunnel.py:283, 314-320, 1574-1591, 1606-1635` | При перекалибровке (`rebuild`) все кандидаты проверяются последовательно с `speed.cloudflare.com` (2–7 минут). Во время работы `egress_health()` дёргает внешние URL каждые 2–5 секунд; 2 сбоя подряд за 10 с рвут стабильный туннель (`path_health_failed`). | Проверять внутренний `/health` и `/blob` на `10.77.0.1:8443` параллельно/с жёстким таймаутом 5–10 с; отделить внешний IP-чек от 2–5-секундного heartbeat. |
| L7 | **High** | `src/vpn_tunnel.py:946-956, 1114, 1642-1643`, `src/network_policy.py:425` | `physical_route()` требует `r.get('gateway')` (ломается на PPPoE/LTE `dev`-маршрутах без шлюза); проверка `/sys/class/net/<dev>/carrier` (`line 1642`) не видит captive-порталы и может давать `OSError` на виртуальных/некоторых Wi-Fi драйверах; `enroll()` (`line 1114`) стучится только в `195.209.211.163:8443` без fallback; IP/порты дублируются в 4 nft-шаблонах. | Поддержать point-to-point default-маршруты без `gateway`; проверять L3-связность; вынести конфиг эндпоинтов в общий модуль/подписанный bootstrap; добавить fallback enrollment. |
| L8 | **Medium** | `src/vpnctl.py:162-387, 1439`, `src/evgenium_gui.py:217`, `scripts/build_release.py:71-93` | Риск рассинхрона 9 base64-встроек внутри `src/vpnctl.py`; Plasma 6-виджет дергает `sudo -n /usr/local/sbin/vpnctl` каждые 1.5 с (~57 600 записей в audit/journal за сутки); захардкожен `/usr/bin/python3`; в `evgenium_gui.py:217` всего 5 терминалов (нет `ptyxis`, `kgx`, `kitty`, `alacritty`, `foot`, `wezterm`). | Публиковать несекретный статус в world-readable `/run/vpn-manager/public-state.json` (виджет читает файл без `sudo`); использовать `command -v python3`; расширить список терминалов. |

### 2.2 Windows-клиент и Go-движок

| # | Серьёзность | Компонент / место | Описание бага и влияние | Рекомендуемое исправление |
|---|---|---|---|---|
| W1 | **Critical** | `windows/Desktop.ps1:22-59`, `windows/Evgenium.ps1:146-151, 167, 318, 325` | Действия `Update-App` (`Invoke-RestMethod` 20 с + `Invoke-WebRequest` 180 с), `Enroll` и `Invoke-Engine` (30 с) выполняются синхронно в UI STA-потоке WPF без `PumpEvents()`. Окно и трей намертво зависают до 3 минут. | Перенести сетевые запросы и загрузку инсталлятора в фоновый Runspace / `HttpClient`/`WebClient` async с прогрессом и отзывчивым UI. |
| W2 | **High** | `windows/Evgenium.ps1:187-197` | `Get-LAN` вызывает `Get-NetRoute -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0' -ErrorAction Stop`. При кратковременном обрыве Wi-Fi или IPv6-only хосте падает весь `Connect-Vpn` / `Write-EngineConfig`. | Заменить `-ErrorAction Stop` на `-ErrorAction SilentlyContinue` и безопасно возвращать пустой список. |
| W3 | **Critical** | `windows/Evgenium.ps1:9, 301-305, 324-328`, `windows/installer.iss:84-96`, `windows/build.ps1:6, 15` | 1) URL манифеста жёстко зашит на `stable.json`, нет канала `experimental`. 2) `Validate-Manifest` (`0.2.11`) жёстко требует `version -match '^\d{1,3}\.\d{1,3}\.\d{1,3}$'` и URL `.../windows-v<ver>/Evgenium-Windows-<ver>-x64-Setup.exe`. 3) `[version]$manifest.version` и Inno `CompareVersion` (`StrToIntDef`) падают на любых суффиксах `-exp`/`-beta`. | Для R5 сохранить совместимость `stable.json` (`version: "0.3.0"`, строгий URL/имя инсталлятора). В `0.3.0` добавить выбор `stable`/`experimental`, корректный SemVer-компаратор и поддержку `experimental.json`. |
| W4 | **High** | `windows/engine/bridge_windows.go:45-62`, `windows/engine/main_windows.go:382-385` | `physicalIndex()` порождает дочерний `powershell.exe` каждые 30 с (`physicalLAN()`) и при каждом `nativeUDP()` dial. Даёт всплески 300–1000 мс, нагрузку на CPU и ложные алерты Defender/EDR. | Перевести на нативный Win32 IP Helper API (`GetBestRoute2` / `GetIpForwardTable2` из `iphlpapi.dll` по аналогии с `GetBestInterfaceEx` в `guard_windows.go:359`). |
| W5 | **High** | `windows/Evgenium.ps1:135`, `windows/engine/policy.go:98-99, 126-132` | Жёсткий лимит подсети `10.78.0.2..254/32` (`10.78.0.0/24`) и зашитый `195.209.211.163:51820`. Расширение серверного WG до `/16` без обновления клиентов сломает `0.2.11`. Общие Reality UUID/PublicKey/ShortID на всех клиентов усложняют точечный отзыв (смягчено ключами WG внутри). | В `0.3.0` расширить проверку в `Validate-Profile` и `policy.go` на `10.78.0.0/16` (исключая `.0.0`, `.0.1`, `.255.255`), а на сервере использовать двухфазную выдачу адресов. |
| W6 | **Medium** | `windows/WindowsNetwork.cs:65-73`, `windows/widgets/`, `windows/build.ps1:47-56`, `windows/Host.cs:61-63` | `UsesManualProxy` проверяет только 2 домена (возможны промахи на PAC/частичных `ProxyOverride`); прототип `windows/widgets/` не собирается в релиз; 5 рантаймов в одном пакете (`.NET 4 + PS 5.1 + Go + xray.exe + Python 3.14.10 embed`); `Host.cs` скрывает детали исключения в общем `MessageBox`. | Уточнить эвристику прокси, детализировать диагностику ошибок в `Host.cs`, в долгосрочной архитектуре объединить движок и ретранслятор в единый Rust-бинарник. |

### 2.3 Android-клиент

| # | Серьёзность | Компонент / место | Описание бага и влияние | Рекомендуемое исправление |
|---|---|---|---|---|
| A1 | **High** | `android/overlay/java/org/strongswan/android/evgenium/AppUpdates.java:61-62, 109-117, 136-138` | Жёсткий общий дедлайн 180 с на скачивание ~33.2 МБ APK (`SystemClock.elapsedRealtime() + 180000`) обрывает загрузку на медленном мобильном интернете (<1.5 Мбит/с). Единый `catch (Exception e)` (`line 136`) перетирает **все** ошибки (включая предупреждение `.lab` со строки `62`, ошибки подписи/хеша/сети) фразой `"Не удалось обновить. Повторите позже."`. Нет процента загрузки. | Заменить общий 180-с лимит на таймаут простоя чтения (stall watchdog ~30 с при потолке 20 мин), показывать процент загрузки и выводить точные причины ошибок на русском. |
| A2 | **High** | `AppUpdates.java:15-16, 73-74`, `UpdatePolicy.java:6, 21-25`, `HomeActivity.java:489` | Жёстко зашит `releases/android/beta.json`, нет выбора `stable` / `experimental`. Проверка `offered <= installed` опирается только на `version_code`. Без сохранения/синхронизации `beta.json` существующие `0.2.11-beta` (`versionCode 22`) не увидят `0.3.0`. | Добавить диалог выбора канала (`stable` / `experimental`) при нажатии на обновление, поддерживать `stable.json` и `experimental.json`, а `beta.json` обновить на `0.3.0` (`version_code: 23`) ради R5. |
| A3 | **High** | `Credentials.java:171, 250`, `TunnelCarrier.java:208-213, 244-260`, `HomeActivity.java:62-100` | `enroll()` и `rename()` идут только на `RU` (`195.209.211.163:8443`) без резервного эндпоинта. `TunnelCarrier` гоняет UDP IKEv2 поверх одного TCP TLS-сокета (TCP-over-TCP HoL-блокировки на 3G/LTE) и фиксирует первый UDP-порт пира (`lines 208-213`). `HomeActivity` опрашивает UI каждую секунду. | Добавить fallback эндпоинт в `Credentials`, переходить к событийному обновлению UI и в перспективе перенести транспорт на QUIC/MASQUE datagrams через Rust (`cargo-ndk`). |
| A4 | **Medium** | `android/prepare.py:14, 18-20, 120`, `HomeActivity.java:164, 331, 492` | В `prepare.py:120` остался вывод `'Prepared Evgenium Android 0.2.10 beta'` при `versionName "0.2.11-beta"`; в `HomeActivity.java:331` зашито `"Тестовая версия · " + version()`, в строках UI и манифесте используется `Evgenium Network`. | Актуализировать брендинг на `EvgeniumVPN`, убрать надпись «Тестовая версия» для релизных стабильных сборок, синхронизировать версию `0.3.0` (`versionCode 23`). |

### 2.4 Серверная часть, портал (`connect`/`panel`), enrollment и межсерверный линк

| # | Серьёзность | Компонент / место | Описание бага и влияние | Рекомендуемое исправление |
|---|---|---|---|---|
| S1 | **Critical** | `server/wireguard_backend.py:36, 46, 69-77`, `server/connect/app.py:68`, `server/connect/infra/{ingress.py,relay-hsvds.py}` | Лимит 253 адресов `10.78.0.2..254` в `evg-clients` без переиспользования tombstones (занято 103/253 на HSVDS). В `server/connect/app.py:68` формула IPv6 `'fd78:6576:6765::' + format(int(address.ip) & 255, 'x') + '/128'` вызовет **коллизию IPv6-адресов** при выходе за `/24`. | Двухфазный переход на `10.78.0.0/16`: исправить маску на `& 0xffff`, обновить правила на сервере, выдавать `10.78.0.x` старым клиентам `0.2.11` и `10.78.1.x+` новым `0.3.0+`, добавить безопасную очистку tombstones >30 дней. |
| S2 | **High** | `scripts/direct-ingress/revocation-watch.py:21-22`, `server/token_issuer.py:89-91` | При изменении `devices.pem` (отзыв **одного** устройства) `revocation-watch.py` делает `systemctl try-restart evgenium-direct-tls evgenium-direct-health evgenium-direct-evgt`, обрывая **всех** активных клиентов Эстонии! Аналогично `token_issuer.py:89-91` перезапускает `evgenium-diagnostic-*`. | Реализовать hot-reload CRL (`SIGHUP` или отслеживание mtime/sha256 файла в `evgenium-tunnel-rs` и коллекторе) с отключением только отозванного пира. |
| S3 | **High** | `server/connect/templates/index.html:84-85`, `server/token_issuer.py:148-158, 202-204`, `server/diagnostic_collector.py:50, 351` | На портале `connect` висит устаревшая ссылка `windows-v0.2.5` и текст `"Версия 0.2.3"`. `token_issuer.py` при каждом запросе линейно сканирует и полностью перезаписывает `accounts.json` с `fsync`. `diagnostic_collector.py:351` зажат `BoundedSemaphore(8)`. | Обновить портал до `EvgeniumVPN` и актуального релиза (`windows-v0.3.0` / `/releases/latest`); оптимизировать хранилище/семафор при росте нагрузки. |
| S4 | **High** | Живая инфраструктура `HSVDS ↔ Estonia` (`evg-link`, `/etc/evgenium-tunnel/*.pem`, `/etc/evgenium-link/probes.json`) | Прямые каналы `tcp`, `hy`, `home`, `reality`, `xhttp` недоступны с `2026-12-06T12:19:53Z` (`no_reply`, блокировка RU→EE на `38.180.164.67`). Канал `evgt` неработоспособен с `2026-11-21T21:12:25Z` из-за истёкших сертификатов на HSVDS и Эстонии; в `probes.json` порт `evgt`-зонда (`24561`) расходится с `24569` в `transport.py`. | Перевыпустить mTLS-сертификаты `evgt`, выровнять порт в `probes.json`, не трогать рабочие `gre` и `xhttpcf` в рамках Stage 2 (R3), развернуть `evgenium-tunnel-rs` на новых выделенных портах. |
| S5 | **Medium** | `scripts/direct-ingress/revocation-sync.py:40`, `revocation-watch.py:14, 38` | `revocation-sync.py` читает `accounts.json` без `accounts.lock`. `revocation-watch.py` жёстко закрывает весь прямой вход Эстонии при отставании синхронизации на 24 ч (`age >= 86400`), поэтому критичен мониторинг `revocation_delivery_delayed`. | Использовать `accounts.lock` или согласованный снимок + алерт на `age > 60s`. |

### 2.5 Безопасность, брендинг и CI/CD-процессы

| # | Серьёзность | Компонент / место | Описание бага и влияние | Рекомендуемое исправление |
|---|---|---|---|---|
| C1 | **Critical** | `install.sh:5, 252`, `windows/Evgenium.ps1:9, 303`, `android/.../AppUpdates.java:15-16` | Переименование GitHub-репозитория или имён релизных архивов немедленно сломает самообновление всех уже установленных клиентов (`0.6.6`, `0.2.11`, `0.2.11-beta`). | Переименовать сам продукт (`EvgeniumVPN`), интерфейсы, документацию и заголовки релизов, но **сохранить** slug `velikiievgeniusultimate/Evgenium_Network_Linux`, пути к манифестам и формат ассетов. |
| C2 | **High** | `.github/workflows/test.yml:27-28, 78`, `.github/scripts/publish-windows.sh:6-58`, `android-lab.yml` | 1) `test.yml:27-28` требует точного совпадения `src/vpnctl.py`, `dist/`, `update/` с выводом `build_release.py` (иначе падает `git diff --exit-code`). 2) `git diff --quiet HEAD^1 HEAD -- VERSION` в `test.yml:78` и `windows.yml:104` пропустит автопубликацию при прямом push нескольких коммитов в `main`. 3) `publish-windows.sh` публикует с `--latest=false` и обновляет только `stable.json`. 4) В секретах GitHub и на серверах нет `release.p12` для Android. | При любых правках в `src/` обязательно запускать `scripts/build_release.py`; при релизе вливать через PR/единый коммит с `VERSION` или исправить сравнение коммитов; добавить поддержку канала `experimental` в публикацию; запросить `release.p12` у владельца проекта для подписи Android `0.3.0`. |

---

## 3. Матрица универсальности (минимум тестеров — максимум покрытия)

| Платформа / среда | Сценарий без тестеров | Текущее поведение | Целевое универсальное решение |
|---|---|---|---|
| **Linux-производные** | Manjaro/CachyOS/EndeavourOS без `/etc/arch-release`; Mint/Pop!_OS/Kali; Nobara/Bazzite | Отказ `install.sh` на старте; `'other'` в отчётах | Детекция по `ID` + `ID_LIKE`, разделение семейств `arch`/`fedora`/`debian` |
| **Linux Immutable / не-systemd** | Fedora Silverblue/Bazzite (`rpm-ostree`), SteamOS, NixOS, openSUSE, Alpine | Несовместимость `dnf`/`apt`/`pacman` и read-only `/usr` | Явный preflight-диагноз с понятным сообщением до изменений в системе; `#!/usr/bin/env python3` |
| **Linux Desktop / Wayland** | Fedora GNOME (без `qt6-qtdeclarative`), Fedora 41+ (`ptyxis`), Hyprland/Sway, headless SSH | Сбой без `--cli-only`, не открывается `live-support`, тихий клик по «Обновить» | Автоопределение GUI/Wayland/headless, расширенный список терминалов, вывод статуса в QML |
| **Linux-сети** | PPPoE (`ppp0`), LTE/WWAN (`wwan0`) без `gateway`, IPv6-only, потеря carrier | Исключение `no_physical_route` / неверное определение офлайна | Поддержка маршрутов вида `default dev <iface>` без `gateway`; L3-проверка вместо голого `carrier` |
| **Windows 10/11** | Медленный интернет / задержка ответа GitHub, кратковременный дроп Wi-Fi, жёсткий EDR, PAC-прокси | Зависание окна на 3 мин, падение `Get-LAN`, 30-с спаун `powershell.exe` | Асинхронные операции в WPF, `SilentlyContinue` в `Get-LAN`, нативный `iphlpapi.dll` в Go |
| **Android 8–16 OEM** | 3G/слабый LTE, агрессивный Doze (Xiaomi/Samsung/Huawei), `.lab`-сборки | Обрыв загрузки APK через 180 с, потеря текста ошибки `.lab`, одна точка enrollment | Stall-таймаут чтения + прогресс %, точная диагностика ошибок, fallback enrollment |

---

## 4. Смелые архитектурные предложения

### 4.1 Единое Rust-ядро `evgenium-tunnel-rs` и дорожная карта к QUIC/MASQUE Multipath
- **Немедленный этап (Stage 2 / M2–M3):** написать `transport/evgenium-tunnel-rs` на Rust (`tokio` + `rustls` TLS 1.3 mTLS, совместимость с протоколом `EVGT` / ALPN `evgenium/2` с fallback на `evgenium/1`), статически собрать для `x86_64` и `riscv64` (StarFive). Это сразу заменяет узкое место Python `Queue(32)` в `src/tls_transport.py` (переход к очередям 1024–4096, батчингу до 32 фреймов, `TCP_NODELAY`, heartbeat RTT и hot-reload CRL без разрыва активных клиентов).
- **Долгосрочная эволюция (Stage 3):**
  - **Собственный QUIC / MASQUE Multipath туннель (`quinn` + RFC 9221 `DATAGRAM`):** полностью убирает TCP-over-TCP head-of-line blocking на IKEv2/WireGuard поверх TLS, добавляет бесшовную миграцию соединения (`Wi-Fi ↔ LTE` без разрыва TCP-сессий внутри VPN), опциональный адаптивный FEC (Reed-Solomon) на потерях и автоматический откат на TLS 1.3 / XHTTP-Reality при блокировке UDP провайдером.
  - **Унификация клиентов через FFI:** сборка того же Rust-крейта как `cdylib`/`staticlib` для Windows (`Wintun` + `windows-rs` WFP вместо связки из 5 рантаймов `.NET + PS + Go + xray + Python`) и для Android (`cargo-ndk` JNI вместо `TunnelCarrier.java`).

### 4.2 Подписанная динамическая bootstrap-конфигурация (Ed25519)
- Вынести ~30 разрозненных захардкоженных IP, портов, CA и Reality-ключей в компактный JSON-манифест `bootstrap.json`, подписанный ключом Ed25519 (публичный ключ зашит в бинарниках).
- Доставка через несколько независимых каналов (`connect.velikiievgenius.com/bootstrap.json`, зеркало GitHub raw, внутритуннельный `/config`). Позволяет ротировать порты, ключи Reality и добавлять резервные точки входа без ожидания обновления приложений у всех пользователей.

### 4.3 Безопасное расширение WireGuard-пула до `10.78.0.0/16`
- Фаза 1: исправить `server/connect/app.py:68` (`& 0xffff` для IPv6), расширить серверные правила `evg-clients` / nftables / SNAT (`ingress.py`, `relay-hsvds.py`, `wireguard_backend.py`) на `10.78.0.0/16`, и выпустить `0.3.0` клиентов с поддержкой `/16`.
- Фаза 2: аллокатор на сервере выдаёт `10.78.0.2..254` в приоритете устаревшим клиентам, а `10.78.1.0+` — новым версиям `0.3.0+`; дополнительно вводится очистка tombstones старше 30 дней при отсутствии активных conntrack/WG-сессий.

### 4.4 Единая архитектура каналов `stable` / `experimental` и безопасный ребрендинг в `EvgeniumVPN`
- Все три платформы получают явный выбор канала при действии «Обновить»:
  - **Linux:** `vpn update --channel stable|experimental` + диалог в `evgenium_gui.qml`, манифесты `update/stable.json` и `update/experimental.json` (с зеркалированием в `update/testing.json` для совместимости с `test.yml`).
  - **Windows:** диалог выбора в `Desktop.cs`/`Evgenium.ps1`, манифесты `releases/windows/stable.json` и `releases/windows/experimental.json`, SemVer-компаратор, сохранение схемы 2 и `Evgenium-Windows-0.3.0-x64-Setup.exe` для автообновления с `0.2.11`.
  - **Android:** диалог выбора канала в `HomeActivity`/`AppUpdates`, манифесты `releases/android/stable.json` и `releases/android/experimental.json` плюс синхронизация `releases/android/beta.json` на `0.3.0` (`version_code: 23`) для автообновления с `0.2.11-beta`.
- Брендинг обновляется на `EvgeniumVPN` во всех UI/документации/установщиках при сохранении системных путей (`/etc/vpn-manager/`, systemd units, Inno `AppId`, `com.evgenium.network`, GitHub-репозиторий `Evgenium_Network_Linux`), чтобы не потерять профили и токены пользователей.

---

## 5. План внедрения Этапа 2 (M2–M6) и план совместной работы сетей (R3)

### 5.1 План совместного существования старой и новой сети (Требование R3)
При развёртывании нового туннеля на живых серверах **запрещено** модифицировать или перезапускать работающие клиентские службы: `strongSwan` (`:24550`, `:443`), WireGuard `evg-clients` (`:51820`), Reality ingress (`:24580`, `:24581`), `evgenium-direct-tls` (`:24571`), `evgenium-direct-evgt` (`:24578`), `evgenium-tcp-relay` (`:24579`), `evg-link` (`evg-gre-wan` / `xhttpcf`), `haproxy` (`:80/:443`).
1. **Новые выделенные порты и юниты:** `evgenium-tunnel-rs` поднимается на Эстонии (в `evg-direct`, юнит `evgenium-direct-evgt-rs.service`, например `TCP 24582`) и на HSVDS (сквозной проброс, например `TCP 24583`), направляя расшифрованный UDP IKEv2 на существующий `127.0.0.1:4500` в `evg-direct`.
2. **Точечные правила nftables:** добавляются отдельные правила `accept`/`dnat` только на новые порты `24582`/`24583` в выделенных цепочках/комментариях без сброса существующих таблиц и conntrack-состояний.
3. **Проверка на StarFive-Connect перед релизом:** изолированный прогон в `ip netns` подтверждает одновременную работу legacy-маршрутов (`ru-udp`, `ru-wg`, `ee-evgt-ru`) и новых маршрутов `evgenium-tunnel-rs` без падения живого `STARFIVE`.

### 5.2 Дорожная карта по вехам (Milestones M2–M6)
- **M2 — Rust-туннель и серверная часть:** разработка и сборка `transport/evgenium-tunnel-rs` (`x86_64`, `riscv64`), side-by-side деплой на HSVDS и Эстонию по плану R3, обновление `server/connect/` и `server/panel/` (ребрендинг `EvgeniumVPN`, исправление ссылки `windows-v0.2.5`, подготовка к `/16`).
- **M3 — Linux-клиент `EvgeniumVPN` (`0.7.0`):** ребрендинг, `ID_LIKE`-универсальность `install.sh` и `support_reports.py`, фиксы `vpn_tunnel.py` и `evgenium_gui.qml`, интеграция `evgenium-tunnel-rs`, CLI+GUI селектор каналов `stable`/`experimental`, пересборка `src/vpnctl.py`, `dist/`, `update/*.json`.
- **M4 — Windows-клиент `EvgeniumVPN` (`0.3.0`):** ребрендинг, асинхронный WPF UI при загрузке/подключении, фикс `Get-LAN`, нативный Win32 IP Helper API в `EvgeniumEngine` вместо спауна `powershell.exe`, выбор канала `stable`/`experimental` при полной совместимости с `0.2.11` `Validate-Manifest`.
- **M5 — Android-клиент `EvgeniumVPN` (`0.3.0`, `versionCode 23`):** ребрендинг, stall-таймаут и прогресс загрузки APK, понятная диагностика ошибок, выбор канала `stable`/`experimental` + синхронизация `beta.json`. **Блокер M5/M6:** для подписания релизного APK с `SIGNER` `2cc051f3...` пользователь должен предоставить `release.p12` и `store-password.txt` (в окружении отсутствуют).
- **M6 — Сквозная верификация и стабильный релиз на GitHub:** прогон E2E-тестов (Tiers 1–4 + Tier 5), проверка совместной работы старой и новой сетей через `StarFive-Connect`, публикация стабильных релизов (`v0.7.0`, `windows-v0.3.0`, `android-v0.3.0` при наличии ключа) и подтверждение штатного обновления предыдущих версий.

---

## 6. Сводка живых замеров через StarFive-Connect (результаты Этапа 1)

Все замеры выполнены в изолированных `ip netns` (`evg-bench` для WireGuard и `evg-bench-ike` с `AF_UNIX` + `unshare --mount` для IKEv2) с одноразовой тестовой учётной записью (удалена в `trap EXIT`) и идентичным stateless-хешем `table inet firewall` до и после (`4cdaf9c5...`):

| Маршрут | Handshake / старт | Выходной IPv4 | IPv6 | `ping 1.1.1.1` (avg) | CF Down 8 МБ | CF Up 8 МБ | Коллектор `10.77.0.1:8443` | Discord CDN |
|---|---|---|---|---|---|---|---|---|
| **Прямой выход (`evn-policy -> direct`)** | TLS `100–163 мс` | `109.194.67.159` | — | `0.50 мс` *(tun)* | `91.09 Мбит/с` | `95.77 Мбит/с` | — | **FAIL** (6 с таймаут) |
| **`ru-wg`** (`195.209.211.163:51820`) | `9.1 мс` | `38.180.164.67` | Заблокирован | `67.04 мс` | `38.12 Мбит/с` | `6.69 Мбит/с` | Недоступен (заблокирован WG) | `200 OK` (`0.339 с`) |
| **`ru-tcp`** (Reality TCP `:24580`) | `68.9 мс` | `38.180.164.67` | Заблокирован | `73.50 мс` | `26.05 Мбит/с` | `8.84 Мбит/с` | Недоступен (заблокирован WG) | `200 OK` (`0.355 с`) |
| **`ru-xhttp`** (Reality XHTTP `:24581`) | `9.2 мс` | `38.180.164.67` | Заблокирован | `67.64 мс` | `23.33 Мбит/с` | `7.63 Мбит/с` | Недоступен (заблокирован WG) | `200 OK` (`0.323 с`) |
| **`ru-udp`** (IKEv2 `:24550`, `AF_UNIX`-мост) | `500.8 мс` | `38.180.164.67` | Заблокирован | `64.39 мс` | `26.37 Мбит/с` | `8.05 Мбит/с` | `/blob 8M`: `34.13 Мбит/с`, `/up 8M`: `22.08 Мбит/с` | `200 OK` (`0.286 с`) |
| **`ee-evgt-ru`** (`:24579` → `xhttpcf`) | `6.58 с` / таймаут `>35 с` | — | — | — | — | — | `/health`: `1.59 с`, `/blob 2M`: таймаут (Cloudflare `524`) | — |
| **`ee-udp` / `ee-tls` / `ee-evgt`** (`38.180.164.67`) | Таймаут | — | — | — | — | — | — | — |

*Подробные воспроизводимые команды, сырые выводы, верификация изоляции `ip netns` (pre-check / post-check) и диагностика `evg-link` вынесены в [`docs/BENCHMARKS_BASELINE.md`](BENCHMARKS_BASELINE.md).*
