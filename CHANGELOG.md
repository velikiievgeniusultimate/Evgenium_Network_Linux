## Android 0.3.3 — EvgeniumVPN

- При смене сети приложение проверяет последний рабочий вход. При обрыве одновременно проверяет доступность запасных входов и возвращается к прежнему, если он ожил во время поиска.
- Автоматический режим быстрее проходит молчащие маршруты. Для медленных сетей сохранена повторная попытка с полным временем ожидания. Ручной выбор и измеренный порядок остаются в силе.
- Если сервис проверки IP задерживается, приложение подключает запасные проверки. Статус «Подключено» появляется после подтверждения выхода в Эстонии.

## Linux 0.7.3 — EvgeniumVPN

- Убраны два режима EvgeniumTunnel-RS. Доступны HSVDS, TLS и обычный EvgeniumTunnel напрямую или через HSVDS. Обновление сохраняет порядок и замеры этих четырёх вариантов. Выбор удалённого режима переводится в автоматический.
- При обрыве клиент одновременно проверяет доступность резервных входов. В первую очередь пробует ответившие и сохраняет все остальные для повторной попытки.
- В автоматическом режиме первая попытка согласования ограничена семью секундами на маршрут. После полного круга клиент даёт медленным соединениям до 35 секунд. При ручном выборе сохраняется полный срок.
- Клиент быстрее замечает остановку транспорта и перепроверяет внешний IP через второй сервис при задержке первого.

## Windows 0.3.3 — EvgeniumVPN

- При потере связи клиент повторяет проверку через четверть секунды. Время ожидания зависит от последнего успешного ответа. На медленных сетях остаётся запас времени.
- При сбое клиент сразу проверяет смену локальной сети. В автоматическом режиме он переключает маршрут с сохранением адаптера, защиты и порядка подключений. Ручной выбор остаётся в силе.

## Серверы VPN · 25 декабря 2026

- Между HSVDS и Эстонией работают LinkRS, GRE, Home и XHTTP через Cloudflare.
- Серверы больше не перебирают пять неработающих маршрутов и не пытаются перезапускать их службы. Панель проверяет действующие резервы.
- Изменение действует сразу для всех подключений через HSVDS. Переустанавливать приложение, менять токен или профиль не нужно. Клиентские режимы сохранены.

## Android 0.3.2 — EvgeniumVPN

- Исправлено сохранение сертификата при одновременном обновлении экрана. Приложение проверяет запись профиля до удаления старого зашифрованного токена.
- При сбое продления приложение сообщает причину. Рекомендация проверить часы появляется, если сертификат ещё не вступил в силу.
- Если HSVDS недоступен с телефона, отчёты и живые заявки могут работать через StarFive. Передача начинается после подтверждения. Живая заявка закрывается при сворачивании приложения.
- В выборе обновлений появляется надпись «Экспериментальной версии нет», если нет отдельной более новой сборки.

## Linux 0.7.2 — EvgeniumVPN

- Добавлен резервный запрос статуса подписки к порталу `https://connect.velikiievgenius.com/api/billing` (`GET /api/session` + `POST /api/billing` с CSRF и cookie) при сетевой ошибке или ответе `5xx` от основного узла `:8443/billing`, с сохранением немедленного отклонения без fallback при `4xx` (`400`/`401`/`403`).
- Резервный запрос `/api/billing` выполняется в сетевом пространстве хоста после выхода из `namespace()`, не ослабляя правила защиты `NAMESPACE_GUARD` и `FULL_GUARD`.

## Windows 0.3.2 — EvgeniumVPN

- Убран английский суффикс `" (period expired)"` из сообщений о завершении льготного периода и неактивного дня тарифа в `Desktop.cs` (полная русская локализация).
- В `Evgenium.ps1` (`Enroll`, вызываемом из `Set-Token` и `Rename-Device`) добавлена защита локального кэша подписки `billing.json` при отказе `403 billing_disabled` для нового неприменённого устройства (`device -ceq $State.device`).

## Android 0.3.1 — EvgeniumVPN

- Обновление `0.3.1` (`versionCode 24`): в `Credentials.java` разделена обработка ошибок при обновлении подписки — `HTTP_403` и отказ `billing_disabled` / `access_disabled` больше не очищают сохранённый валидный кэш подписки, тогда как `HTTP_401` и `bootstrap_rejected` по-прежнему очищают кэш.

## Linux 0.7.1 — EvgeniumVPN

- Добавлено отображение статуса подписки, тарифа, остатка дней и интерактивного календаря оплаты в Qt6 QML GUI и CLI (`vpn billing`, `vpn billing --json`, `vpn billing --refresh`, без раскрытия токена и без сетевых обращений при локальном чтении статуса).
- Интегрирована настройка межсерверного канала `evgenium-link-rs` (`M8`, MTU 1400), обновление локальной политики и устойчивое взаимодействие с двухуровневым шейпером и телеметрией сервера (`M9`).
- Добавлена немедленная реакция клиента на блокировку/разблокировку доступа со стороны панели владельца (единый объединённый CRL IKEv2 и мгновенная синхронизация WireGuard).

## Windows 0.3.1 — EvgeniumVPN

- Добавлен блок подписки и интерактивный календарь оплаты в графическом интерфейсе Windows (`Desktop.cs` / `Desktop.ps1` / `Evgenium.ps1`) с синхронизацией через `/api/billing` и хранением локального кэша в защищённом профиле пользователя (`DPAPI` / ACL).
- Сохранена полная совместимость с механизмом обновлений `0.2.11` / `0.3.0`, выбором каналов (`stable` и `experimental`), российским выходом для BlueStacks и нативным IP Helper API.

## Linux 0.7.0 — EvgeniumVPN

- Продукт переименован в `EvgeniumVPN` с сохранением совместимости системных путей, сервисов systemd и маршрутов обновления.
- Добавлена универсальная поддержка производных дистрибутивов Linux через разбор `ID` и `ID_LIKE` (Arch/EndeavourOS/CachyOS/Manjaro, Fedora/Nobara, Debian/Ubuntu/Linux Mint/Pop!_OS) и диагностика immutable-сред.
- Добавлен выбор канала обновлений (`stable` и `experimental`) в CLI (`vpn update --channel`) и Qt6 QML GUI с отображением статуса, проверкой SemVer-даунгрейда и проверкой доверенных доменов.
- Интегрирован нативный Rust-транспорт `evgenium-tunnel-rs` (`ee-evgt-rs`, `ee-evgt-ru-rs`) с параллельной работой рядом со старой сетью и исправлены ошибки сетевых маршрутов без шлюза, ретраев загрузки и фонового контроля канала.

## Windows 0.3.0 — EvgeniumVPN

- Продукт переименован в `EvgeniumVPN` в интерфейсе, трее, службе и установщике с очисткой старого ярлыка `Evgenium Network.lnk` и сохранением профилей пользователей `0.2.11`.
- Переведены загрузка обновлений, диагностика и вызовы движка в асинхронный неблокирующий режим (`EvgeniumHttp` + `RunWithPump`) с индикацией статуса и прогресса.
- Исправлен сбой `Get-LAN` при отсутствии шлюза IPv4, переведён выбор физического интерфейса в `EvgeniumEngine` на нативный Win32 IP Helper API (`iphlpapi.dll` без `powershell.exe`), расширена поддержка WireGuard-подсети до `10.78.0.0/16` и улучшена диагностика ошибок хоста/прокси.
- Добавлен выбор канала обновлений (`stable` и `experimental`) в графическом интерфейсе и SemVer-сравнение версий с сохранением совместимости манифеста для `0.2.11`.

## Android 0.3.0 — EvgeniumVPN

- Приложение переименовано в `EvgeniumVPN` (с сохранением `com.evgenium.network` и подписи) и обновлено до версии `0.3.0` (`versionCode 23`).
- Добавлен диалог выбора канала обновлений (`stable` и `experimental`) при сохранении совместимости `releases/android/beta.json`.
- Заменён жёсткий лимит загрузки APK на таймаут простоя чтения с отображением процентов, уточнена диагностика ошибок, добавлен резервный HTTPS-маршрут регистрации и стабилизирован `TunnelCarrier`.
- Добавлены отображение статуса подписки, тарифа и календаря оплаты на главном экране (`HomeActivity` / `Credentials` / `BootstrapTls`) и усиление выбора маршрутов и привязки сокетов к физической сети (`Engine` / `NetworkAccess`).

## Windows 0.2.11 — живая заявка

Кнопка «Открыть живую заявку» открывает совместный терминал в отдельном окне. Доступ подтверждает пользователь. Закрытие окна завершает сеанс.

## Linux 0.6.6 — живая заявка

Один и тот же сеанс поддержки открывается из графического приложения и командой `vpn live-support`. Для подключения разработчика используется HSVDS.

## Android 0.2.11-beta — живая диагностика

Открытая заявка показывает разработчику состояние VPN, тип сети и счётчики приложения. Закрытие диалога останавливает передачу.

## Windows 0.2.10 — восстановление при обрыве маршрута
- При потере связи клиент переключает транспорт внутри действующего VPN. Резервный маршрут сохраняет адаптер Windows и его сетевые настройки.
- Резервная проверка внешнего IP работает по HTTPS даже при сбое DNS.
- Клиент заново открывает соединение с локальным ретранслятором при закрытии его управляющего канала.
- Полный анализ проверяет доступность сетевого ядра на ПК и сохраняет этап сбоя. Результаты для сайтов привязаны к проверенному маршруту.

## Windows 0.2.9 — восстановление сети приложений

- Кнопка «Восстановить» заново применяет конфигурацию VPN, проверяет DNS адаптера, эстонский IP и доступ к Discord из Windows. При подтверждённом отказе одиночного локального ручного прокси клиент может выключить его на время подключения.
- Проверка эстонского IP обращается к запасному сервису, если основной задерживает ответ.
- DNS внутри VPN получил запасные варианты через TCP и HTTPS. Регистрация и отправка отчёта могут восстановить связь с сервером при сбое системного прокси.
- Диагностика распознаёт полный ответ Discord с кодом 206. При сбое отправки интерфейс показывает путь к сохранённому отчёту.

## Windows 0.2.8 — диагностика Discord и очистка Zapret

- Полный анализ проверяет Discord и отправляет результат с экрана приложения.
- Отдельная команда показывает обнаруженные компоненты Flowseal и позволяет подтвердить их удаление.

## Linux 0.6.5 — Открыть порт

- Публичный адрес HSVDS для локального сервера по TCP и UDP. Для открытия нужен подтверждённый токен.

## Windows 0.2.7 — Открыть порт

- Во вкладке «Открыть порт» можно выдать публичный адрес локальному серверу, скопировать его и закрыть доступ.

## Linux 0.6.4 — прямой запуск приложения

- `vpn run-direct -- ПРОГРАММА [АРГУМЕНТЫ]` направляет IPv4-соединения и DNS приложения и его дочерних процессов через физическое подключение, даже когда VPN включён.
- Если физический интерфейс недоступен или изменился, защищённый запуск блокирует выход через VPN. После смены интерфейса запустите приложение заново.

## Windows 0.2.6 — обход по папке установки

- Во вкладке приложений можно выбрать папку установки. Правило охватывает исполняемые файлы в ней и её подпапках, в том числе сетевые помощники.
- Системный DNS Windows продолжает идти через VPN.

## Linux 0.6.3 — остановка VPN во время подключения

- При отключении VPN клиент сразу прерывает незавершённое согласование IKE. Служба успевает завершить фоновые процессы до истечения тайм-аута systemd.
- Если остановка службы завершилась ошибкой, клиент сохраняет блокировку трафика до подтверждённого отключения.

## Linux 0.6.2 — устойчивость при сбое DNS

- В режиме `include` сбой системного DNS отображается в статусе. Проверенный VPN-туннель остаётся подключённым, а системный резолвер сохраняет свои настройки.
- Проверка выхода через VPN сначала обращается к HTTPS по IP через локальный SOCKS, поэтому для неё системный DNS не нужен.

## Linux 0.6.1 — панический поиск VPN

- `vpn panic on|off|status`: бесконечное восстановление подготовки, быстрый циклический перебор всех маршрутов, без предварительного замера скорости.
- В паническом режиме systemd запускает VPN после загрузки и перезапускает упавший процесс без лимита попыток. `vpn off` останавливает и отключает автозапуск.
- Включительный режим и DIRECT-исключения сохраняются. Изменения правил при отсутствующем транспортном интерфейсе отклоняются до восстановления, чтобы не сохранять неприменённую защиту.

## Linux 0.6.0 — RISC-V CLI и включительный VPN

- Добавлена установка `--cli-only` для Debian/Ubuntu, включая riscv64; Qt и GUI не устанавливаются и не добавляются при обновлении CLI.
- Используется официальный Xray linux-riscv64 с SHA-256; EvgeniumTunnel riscv64 уже присутствует в закреплённом релизе.
- `vpn mode include` и независимые `vpn include app|site|port|dns` направляют через VPN только выбранные исходящие соединения. Остальное, системный DNS и ответы входящих серверов остаются DIRECT.
- При потере VPN выбранное блокируется, а DIRECT сохраняется; прежний режим `all` и его списки сохранены. Обновление не включает VPN автоматически.
- Добавлены проверки реальных пакетов, обрыва VPN, входящих ответов и обновления CLI без GUI, а также локальная установка проверенного архива через `--release-file`.

## Linux 0.5.12

- Установщик сохраняет действующие записи приложения и виджета KDE. При обновлении интерфейса он перестраивает кеш меню один раз, если изменились регистрационные данные. Ручная установка по-прежнему позволяет пересобрать кеш.

## Linux 0.5.11

- При открытии окна кнопка «Подключить» ждёт данных о сохранённом токене. Если туннель работает или включена защита, кнопка показывает «Отключить». Во время выполняющейся операции кнопка остаётся недоступной.

## Linux 0.5.10

- Исправлено подключение EvgeniumTunnel через HSVDS. После установки туннеля правила защиты блокировали его TCP-соединение с ретранслятором, из-за чего переставал работать DNS и клиент переключался на запасной вход. Теперь защитный фильтр разрешает этот порт для транспортного интерфейса VPN.

## Linux 0.5.9

- Исправлены предупреждения systemd при чтении трёх файлов служб VPN. Клиент создаёт их с правами `0644` и при обновлении исправляет права на ранее созданных штатных файлах. Токены, приватные ключи и сохранённые правила фильтрации записываются с правами `0600`.
- Локальные службы теперь называются `evgenium-vpn.service`, `evgenium-vpn-recovery.service` и `evgenium-vpn-killswitch.service`. Новое расположение токена и сертификатов — `/etc/vpn-manager/tunnel`. Отключённый клиент переносит их при обновлении. Если соединение открыто или действует защита после обрыва, перенос происходит при обычном отключении VPN. Команды, настройки маршрутов и токен сохраняются.

## Linux 0.5.8 / Windows 0.2.4

- Route Deadlock Steam Datagram Relay UDP directly for the IPv4 addresses and port ranges published by Valve. The rule can be disabled in the base network exceptions.

## 0.5.6 — собственная рамка окна

- Компактная верхняя полоса в цветах приложения: перетаскивание, собственные кнопки «Свернуть» и «Закрыть», без кнопки разворота.
- Изменение размера за края и углы через оконную систему, с сохранением минимального размера и масштаба интерфейса.

## 0.5.4 — единый стиль Crimson Ribbon

- Графитовая тема, малиново-красные акценты, светлый текст и абстрактная эмблема из двух спиралей в Linux-клиенте и веб-панели.
- Обновлены значки приложения и виджета, карточки, поля ввода и переключатели исключений. Кнопки доступны с клавиатуры.
- Сетевое поведение, токены, исключения и рейтинг маршрутов сохранены.

## 0.5.2 — дополнительный вход EvgeniumTunnel через HSVDS

- Пятый участник рейтинга: зашифрованный EvgeniumTunnel через российский TCP-вход с выходом в Эстонии. Российский узел не расшифровывает TLS и не хранит ключи устройств.
- Система сравнивает новый путь с прежними при следующем подключении. Три проигрыша, переключение и «Восстановить» работают как прежде; токены сохраняются.
- Правила защиты разрешают только фиксированный адрес и порт нового транспорта. Все остальные ограничения прямого выхода сохраняются.
- Новый вариант включён в добровольные отчёты. Скорость зависит от провайдера: российский вход не назначается победителем заранее.

## 0.5.0 — резервирование, рейтинг и отчёты по согласию

- Сохранённый рейтинг российского, прямого UDP и прямого TLS-входов. При отказе — следующий путь; три проигрыша исключают путь до «Восстановить».
- Защищённый DNS внутри VPN: UDP/TCP/DoH, восстановление процесса и обход неисправного системного резолвера с возвратом исходных настроек при отключении.
- Подтверждение серьёзной просадки приёма или отдачи перед переключением; ограниченные замеры только при использовании VPN.
- GUI и CLI позволяют просмотреть обезличенный отчёт и отправить его только с явным согласием. Сервер проверяет состав, ограничивает объём и срок хранения.
- Служба автоматически перезапускает аварийно завершившийся процесс клиента; массовое уничтожение старых соединений исключено.
- Серверные компоненты: независимые пробы резервных транспортов, восстановление зависших путей, ограниченные кольцевые захваты зашифрованных пакетов и прямой вход Эстонии с отзывом сертификатов.
- Нулевые потери при переключении и доступность каждого транспорта у любого провайдера не гарантируются. Подробности и ограничения — в RESILIENCE.md.

## 0.5.1 — EvgeniumTunnel в общем рейтинге

- Добавлен четвёртый вариант: прямой вход в Эстонию через собственный EvgeniumTunnel.
- Бинарник транспорта устанавливается автоматически с проверкой закреплённого SHA-256; существующие токены и сертификаты сохраняются.
- Новый состав вариантов пересчитывается при следующем подключении; «Восстановить» повторяет замер и сбрасывает три проигрыша как раньше.
- Сервер проверяет сертификат устройства и подписанный список отзыва; лимиты соединений и блокировка при устаревших данных отзыва сохраняются.
- Отчёты по согласию поддерживают все четыре маршрута.

## 0.4.0 — единый VPN и работающие исключения

- Полноценный CLI: этапы подключения, проверенный IP, управление базовыми правилами, Waydroid и именем устройства.
- Серверная нумерация устройств и пользовательские имена в клиенте и веб-панели, с сохранением сертификатов.
- Исправлена совместимость формата команд GUI и DNS-запросов, привязанных к интерфейсу. Проверен простой виджет Plasma.

- Токенный туннель HSVDS → Эстония стал единственным основным режимом; VLESS-профили, экспериментальная вкладка и пользовательская диагностика удалены.
- Приложения, домены/IP и порты управляют прямым выходом через локальный обработчик правил, без старого удалённого VLESS-подключения.
- Добавлены отдельные DNS-исключения, отключаемые базовые правила и независимый Waydroid (по умолчанию напрямую).
- Убраны проверки и упоминания неподдерживаемого семейства адресов из интерфейса; защитная фильтрация сохранена.
- Обновление сохраняет токен, мигрирует явные исключения и архивирует прежние профили перед удалением.
- Добавлены реальные изолированные проверки маршрутизации, DNS и поведения при отказе локального обработчика.

## 0.3.2 — вход через HSVDS, выход через Эстонию

- Экспериментальный VPN подключается к российскому HSVDS вместо StarFive; существующие токены, ключи устройств и CA сохраняются.
- IKEv2 использует UDP 24550: стандартные порты 500/4500 не проходят проверенный домашний маршрут. TLS выдачи сертификатов остаётся на 8443.
- При повторном запуске после миграции сохранённый kill switch атомарно обновляет только разрешение транспорта; прямой выход приложений и IPv6 остаются закрыты.
- Удалён LAN fallback старого сервера, обновлены подписи интерфейса. Автоматическая установка зависимостей сохранена.
- Панель и выдача сертификатов перенесены на HSVDS с сохранением пароля, TOTP и базы пользователей. Межсерверный канал имеет TCP и Hysteria транспорты.

## 0.3.1 (unreleased; desktop validation incomplete)

- Clear obsolete manager DNS NAT mappings across mode transitions; verify cached UDP sockets in an offline namespace regression.
- Preserve loopback DNS stubs under the full-device guard; regression-test the actual Linux NAT path in an isolated namespace.
- Add full-device token VPN through StarFive and the independent Estonia relay.
- Install native StrongSwan and required tools automatically on Arch/Fedora.
- Guard IPv4 routing and tunneled DNS; block IPv6 and plaintext after IPsec/relay failure.
- Preserve ordinary VPN DIRECT lists, use separate namespace to avoid local address collisions.
- Add scoped server relay service, boot guard, bounded recovery and fault checks.

## 0.3.0-ru.3

- Undo the erroneous removal of ordinary Xray VPN application exceptions in 0.3.0-ru.2.
- Restore Firefox/Codex entries from the saved list on update, preserving intervening edits and keeping the backup.
- Do not change experimental VPN behavior in this correction.

## 0.3.0-ru.2

- Save the client token separately from connecting; lock the field with a masked ID after success.
- Add Confirm / Change / Cancel controls, persist saved state across app restarts, and reject token replacement while the tunnel is running.
- Remove Firefox and Codex DIRECT application exceptions once during update, preserving a backup and other rules.
- Package the token-based experiment for the existing `vpn update` stable/testing channels.

## 0.2.28

- Fix recurring DNS startup failure when every CERT-EE address is unavailable: use independently operated Cloudflare and Google resolvers through VLESS. A/AAAA use the parallel pool; other types use Cloudflare. CERT-EE filtering is no longer applied.
- Clarify isolated probe failure messages to identify HTTPS/DNS checks.
- Verified the previous CERT-EE pool times out while both replacement providers answer UDP and TCP through the same Estonia profile.

## 0.2.27

- Fix reproducible startup DNS failure: replace the single nonresponsive CERT-EE endpoint with the native Xray resolver and parallel CERT-EE IPv4 backends. A/AAAA requests can fail over; other query types remain forwarded to the primary CERT-EE endpoint through VLESS. No system/LAN DNS fallback is added.
- Extend the isolated profile probe with UDP/TCP checks through the actual DNS handler; HTTPS-only success no longer hides that handler failing.
- Keep GUI poll state separate from mutating action state, preserve action errors across polls, prevent overlapping polls, and add a client watchdog. Match backend action lifetime to the manager deadline and handle disconnected poll clients without recursive BrokenPipe responses.
- Publish shared operation/connecting state for CLI, GUI and Plasma. Do not present a starting core as a completed VPN connection; block concurrent UI toggles and show the widget's remembered profile.
- Roll back unexpected activation exceptions and interrupts; bound exceptional cleanup to 60 seconds, preserve guarded warm rollback, and refuse restarting a running core when its previous config is unavailable.
- Align GUI profile activation and widget toggle with the console diagnostic-monitor lifecycle.
- Add regression tests, real pinned-Xray DNS failover integration, real Qt tests for poll/action races and missing responses, and stable/testing update archives.

## 0.2.26 — 2026-10-09

- Check the cold-start route and server TCP reachability before changing TUN, DNS or kill-switch rules. Leave another VPN untouched and report the transport failure directly.
- Add `vpn diagnostic probe [CONFIG]`: authenticated, temporary localhost SOCKS checks of the actual VLESS profile through the current network, without changing routes, DNS, services or firewall rules.
- Save `startup_failed` diagnostics when `vpn diagnostic on` cannot activate the tunnel; preserve the original activation error.
- Bound probe lifetime, clean up the child process and temporary credentials on failure, and publish stable/testing archives for `vpn update`.
- This release improves safe startup and diagnosis; it does not claim to remove ISP blocking or repair an unreachable remote endpoint.

## 0.2.25 — 2026-10-09

- Fix ISP/router DNS escaping an active Xray tunnel through LAN exceptions.
- Redirect host IPv4/IPv6 TCP/UDP port-53 queries to loopback-only DNS listeners; forward only through VLESS to Estonian CERT-EE.
- Block stale physical DNS connections, flush systemd DNS cache, and enable interception only after the listeners start.
- Preserve shutdown and legacy rollback behavior without editing resolv.conf.
- Publish stable/testing archives for `vpn update`; add DNS routing and startup regression tests.

# Changelog

## 0.2.24

- Bound external manager commands to 60 seconds and mutating operations to 10 minutes so stalled calls release the operation lock.
- Wait up to 15 seconds for concurrent operations and report the owning PID/command instead of an unexplained immediate rejection.
- Explicitly release locks on success and exceptions, and serialize post-update migration and internal sync. Never remove an occupied lock file.
- Publish portable archives to stable and testing for `vpn update`. Already hung older versions may require one reboot before updating.

## 0.2.22

- Экспериментальная диагностика доставляет ошибки подключения и глобальные тесты напрямую по HTTPS/mTLS, включая режим с активным kill switch и неработающим IKEv2.
- Фоновая очередь, подтверждение приёма, паузы 15–300 секунд, состояние доставки и ручная кнопка повторной диагностики. Отчёты содержат только фиксированные категории и счётчики, без сырых журналов.
- Служебное исключение ограничено root-сокетом с маркировкой, одним IP и TCP-портом. Отключение временной диагностики останавливает отправитель.
- Публичный коллектор принимает только отчёты с персональным сертификатом; API файлов и контрольные замеры остаются внутри VPN.
- Правило установщика sudo читается после wheel для совместимости со SteamOS.


## 0.2.21

- add a background Global Test button with progress, cancellation and durable report delivery
- test Russian bridge stability: losses/MTU, checksummed transfers and resume, parallel load, idle and reconnects
- retain the kill switch during daemon restart and compare with gateway-side Russian service probes/resource counters
- replace default foreign service probes and DNS with Russian services and Yandex DNS
- keep synthetic test data and bounded typed reports; no personal files or raw connection logs


## 0.2.20

- add an opt-in Experimental page and a StarFive IKEv2/EAP-TLS backend
- import personal device certificates, keep Xray and IKEv2 mutually exclusive,
  and preserve a fail-closed IPv4/IPv6 guard after tunnel failure or reboot
- add temporary domain-only diagnostics sent through the VPN over mutual TLS;
  collection can be disabled on the client and centrally on the gateway
- provide gateway setup, certificate issuance/revocation and isolated integration tests
- first test stage exits through Russia; Estonia forwarding is not configured
- retain the portable update archive format for existing `vpn update` installations


## 0.2.19

- publish the common manager archive through both stable and testing update channels
- lock real `ui action` operations, preserve profile selection on idempotent success,
  and reject a stale saved configuration fingerprint even when runtime config matches

- use a new version so locally installed 0.2.18 candidates also receive fixes
- pass 14 native regression/package checks on both Arch aarch64 and x86_64;
  Fedora installer support retained, but no fresh Fedora runtime test claimed

## 0.2.18 (candidate, superseded by 0.2.19)

- serialize VPN mutation commands so GUI, CLI and autostart cannot race core stop/start
- make `vpn on PROFILE` idempotent when the exact configuration is already healthy
- reuse verified IPv4-only mode for the identical active configuration for up to 24 hours; do not repeat known-failing IPv6 negotiation on every start
- check actual HTTPS transport readiness with a bounded two-provider quorum, without restarting the core between probes
- convert probe subprocess timeouts into transactional failures and bypass inherited HTTP proxy environment for probes
- preserve Xray pin, TLS certificate validation, rollback and fail-closed kill switch

This fixes demonstrated startup logic defects; it does not claim to repair an
unidentified remote XHTTP/server timeout.

## 0.2.17

- add `vpn diagnostic on [PROFILE]` for non-invasive long-running failure capture
- probe independent DNS, HTTPS and UDP targets every five seconds using quorum rules so one unavailable website is ignored
- passively detect XHTTP transport stalls, active TUN socket backlogs and repeated failures for domains already in use
- store minute-level Xray resource, kernel TCP, TUN, physical-link and route/DNS metrics to reveal gradual degradation
- record detailed snapshots only during real multi-target, structural or repeated active-flow failures
- never restart Xray or alter routing from diagnostic mode
- provide `vpn diagnostic status|report|off` with up to 100 GiB of rotating diagnostic history
- add `vpn diagnostic mark NOTE` to timestamp user-visible failures for later correlation
- keep Xray 26.7.28 and normal `vpn on` behavior unchanged

## 0.2.16

- retry transient HTTPS failures (including HTTP 429/500/502/503/504) while downloading GitHub manifests, checksums and Xray assets
- keep certificate verification fail-closed; TLS certificate errors are never retried with weaker security
- retry the whole response read so interrupted release-asset transfers cannot leave a partial core download
- make rerunning `install.sh` recover an installation where the manager/GUI were installed but the final Xray download failed
- explicitly run the idempotent core repair step after updating an existing/partial installation
- keep Xray 26.7.28 and all VPN routing, kill-switch, Waydroid and DIRECT behavior unchanged

## 0.2.15

- add clean-install support for Fedora Linux alongside Arch Linux
- install only official distro dependencies with dnf on Fedora, including the Qt 6 QML runner used by the standalone KDE GUI
- support Fedora's `qml-qt6` and `/usr/lib64/qt6/bin/qml` runtime locations
- use `python3` portably instead of assuming an unversioned `python` command during installation
- discover the distro `nologin` path and restore SELinux labels when `restorecon` is available
- keep Xray 26.7.28, the fail-closed kill switch, Waydroid routing and existing VPN behavior unchanged

## 0.2.14

- update the pinned official Xray core from 26.6.27 to 26.7.28
- pick up upstream Linux TUN `autoOutboundsInterface` fix merged in Xray-core PR #6413
- keep the existing fail-closed kill switch, DIRECT rules, Waydroid policy and profile behavior unchanged
- preserve SHA-256 verification, config validation and automatic Xray binary rollback during core updates

## 0.2.13

- add an independent `VPN для Waydroid` switch in the standalone E-VPN application
- when the main VPN is off, Waydroid is always direct regardless of the stored Waydroid preference
- when the main VPN is on, Waydroid can either follow Xray TUN or use a dedicated IPv4 physical policy route
- add a Waydroid-specific fail-closed FORWARD guard so a TUN failure cannot silently leak Waydroid traffic
- apply Waydroid changes live without restarting Xray and keep the Plasma widget intentionally unchanged

## 0.2.12

- fix the standalone GUI sidebar layout and make every navigation row fully clickable
- add a dedicated VPN profiles page with one-click switching between configs
- expose VPN profiles and config directory through the existing local UI state API
- add an original E-VPN application icon inspired by an anime drill-pigtail silhouette and install it for the desktop entry and Plasma widget

## 0.2.11

- replace the Plasma-owned settings dialog with a standalone Evgenium Network application
- keep the desktop widget minimal: `E-VPN`, ON/OFF switch and a gear that launches the standalone GUI
- add a custom Qt Quick interface for VPN status, DIRECT applications, sites/IPs, server ports and diagnostics
- add one-click exclusions from currently running applications in the standalone GUI
- install an `evgenium-network` launcher and desktop-menu entry without adding new package dependencies
- keep the manager release archive backward-compatible with old updaters by embedding GUI assets inside `vpnctl.py`

## 0.2.10

- fix the Plasma settings gear by explicitly enabling the configuration interface
- trigger Plasma 6's shell-owned `configure` action through `Applet::internalAction()` with the older action API kept as a fallback
- show a widget tooltip error if Plasma still fails to expose a configure action

## 0.2.9

- shrink the Plasma desktop widget to `E-VPN` + one switch + one settings gear
- open the native Plasma configuration window instead of expanding the desktop widget
- add graphical tabs for DIRECT applications, domains/IP networks, server ports and VPN status
- add one-click DIRECT exclusions from currently running desktop processes
- add safe machine-readable `vpn ui state|running|action` helpers for the Plasma settings UI

## 0.2.8

- fix Plasma 6 widget loading: representation and tooltip properties now use the direct `PlasmoidItem` API
- keep the 0.2.7 widget behavior and local `vpn status --json` / `vpn toggle` contract unchanged

## 0.2.7

- add a Plasma 6 desktop widget with a one-click VPN ON/OFF switch and a compact settings gear
- add `vpn toggle` and remember the last successful VPN profile across `vpn off`
- add `vpn status --json` for a stable machine-readable local UI interface
- add `vpn widget install|remove`; the widget is embedded in the signed/hashed manager release rather than downloaded separately
- expose current DIRECT app/domain/network counts in the widget settings scaffold for future GUI editing

## 0.2.6

- automatically rebuild an active Xray runtime after manager migration
- apply new DIRECT application and localhost SOCKS rules without a manual VPN cycle

## 0.2.5

- add `vpn app add/remove/list` for case-sensitive Xray process DIRECT rules
- migrate existing installs to `~/Vpn/DIRECT apps.txt` and include EWM by default
- add a localhost-only DIRECT SOCKS endpoint at `127.0.0.1:18443`
- let EWM route only its updater downloads outside the VPN without excluding all `curl` traffic

## 0.2.4

- fix SERVER-port bypass: 0.2.3 incorrectly sent the mark back to `main`, whose preferred default is still `xraytun`
- build dedicated routing table 51820 from the physical interface routes
- send marked established server replies to table 51820 instead of `main`
- verify the marked route resolves to the physical interface and never to `xraytun`
- migrate an active 0.2.3 installation during `vpn update` without requiring VPN off/on

## 0.2.3

- add `vpn port add/remove/list` for inbound services behind full-TUN
- default `vpn port add PORT` to TCP; support UDP and both
- policy-route established server replies through the normal main table
- keep unrelated process traffic inside the VPN
- persist server-port rules in `~/Vpn/SERVER ports.txt`
- atomically replace the nftables kill-switch table during live rule changes
- remove tracked Python bytecode from the repository

## 0.2.2

- add `vpn direct` command family
- add/remove DIRECT domains, individual IPs and CIDRs without editing text files manually
- add DNS snapshot discovery using system DNS plus Cloudflare, Google and Quad9 recursive resolvers
- follow DNS CNAMEs and collect both A and AAAA answers
- managed DNS snapshots can be refreshed with `vpn direct refresh`
- active VPN rules are re-applied automatically after DIRECT changes
- warn before broad IP snapshots because CDN IPs may be shared

## 0.2.1 — 2026-08-08

First stable GitHub baseline.

- Xray-core engine replaces Mihomo.
- VLESS + XHTTP + REALITY share-link importer.
- Native Xray TUN routing.
- nftables kill switch.
- Real IPv4 DNS/HTTPS health check before `vpn on` reports success.
- Automatic IPv6 VPN-egress probe.
- IPv4-only fail-closed fallback when the remote VPS has no IPv6.
- UDP-over-VLESS health test.
- IPv4 and IPv6 direct-leak tests.
- DIRECT domain/network routing files.
- Atomic local manager updater with `current` / `previous` release layout.
- Compatible Xray core pinned to 26.6.27.

## 0.2.0

- Initial Xray-based migration release.

## 0.1.x

- Early Mihomo-based prototypes. Deprecated.
## 0.5.5 — быстрое подключение через HSVDS

- При первом запуске, повреждённом рейтинге или исчерпании всех маршрутов обычное подключение начинает с HSVDS UDP, затем пробует резервы. Длительное первичное сравнение скоростей больше не задерживает подключение; «Восстановить» сохраняет полный пересчёт рейтинга.
- Обычное включение сбрасывает блокировку неудачных запусков собственной службы. Токены, исключения, GUI и виджет сохранены.
- Серверный маршрут HSVDS → Эстония восстановлен независимо от клиентского обновления. Рост скорости этим выпуском не заявляется.
