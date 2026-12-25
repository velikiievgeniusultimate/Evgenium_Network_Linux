# Резерв диагностики Android

На StarFive в каталоге `/opt/evg-report-inbox` находятся `standby_reports.py`,
`standby_live.py`, `android_reports.py`, `src/support_reports.py` (рядом с ними),
открытый сертификат `evgenium-ca.pem` и подписанный начальный список отзыва
`devices.crl`. Нужны Python 3 и cryptography с поддержкой UTC-свойств X.509.
Каталог `renewed/` доступен только root. При необходимости положите в него
PEM действующего открытого сертификата устройства с именем SHA-256 от DER
SubjectPublicKeyInfo в нижнем регистре с расширением `.pem`. Обновите загруженные
systemd credentials перезапуском в момент, когда нет открытых резервных заявок.

Сервис `evg-report-inbox.service` принимает запросы на loopback. В контексте
http nginx подключается `standby_limits.nginx`, внутри HTTPS-виртуального хоста
подключается `standby_reports.nginx`. Прямого доступа к базе отчётов через HTTP
нет. Путь оператора ограничен исходящим IP HSVDS и отдельным секретом на сервере.

Файлы `/etc/evg-report-inbox/operator` на StarFive и
`/etc/evgenium-live/starfive` на HSVDS содержат одинаковое случайное 256-битное
значение в hex. Создайте его один раз, передайте через административный SSH
и ограничьте доступ правами 0600 для root. Не добавляйте ключ в APK или Git.
На HSVDS положите `operator.py` и `sync_standby_crl.py` в `/opt/evgenium-live`.
Установите одноимённые службы и таймер из `live_support/evg-standby-crl.*`.
Таймер отправляет открытый список отзыва каждые пять минут. StarFive проверяет
подпись центра и дату, отказывается от более старого списка и при потере связи
использует последнюю действительную копию. Время применения отзыва может
увеличиться при сбое связи между серверами.

Проверки на HSVDS

```sh
sudo systemctl show -p Result evg-standby-crl.service
sudo systemctl is-active evg-standby-crl.timer
sudo /opt/evgenium-live/operator.py list
```

Команды оператора описаны в `live_support/Stupid_Mode/04-Android.txt`. Номер
с префиксом `sf-` означает резервную заявку. Для неё поддерживаются просмотр
и закрытие. Запуск программ, управление Android и передача файлов отсутствуют.

Проверки на StarFive

```sh
sudo systemctl is-active evg-report-inbox
sudo nginx -t
sudo cat /run/evg-report-inbox/active.json
```

Отчёты и квоты хранятся в закрытой базе
`/var/lib/evg-report-inbox/reports.sqlite3`. Не публикуйте содержимое отчётов
или файлы профилей. Автономные тесты используют отдельный временный центр.

```sh
python3 -m unittest server/test_standby_reports.py
```
