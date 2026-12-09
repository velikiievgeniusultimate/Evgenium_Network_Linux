# Отчёт по боевому развёртыванию `evgenium-link-rs` (`HSVDS ↔ Estonia`) и тюнингу `OwnPC ↔ HSVDS` до стабильных ~500 Мбит/с

**Дата:** 2026-12-09 UTC  
**Узлы:** `OwnPC` (`EvgeniusPC`, Arch Linux `7.2.9-zen1-1-zen`, Ryzen 7 9800X3D, `enp13s0` RTL8126, российский интернет ~500 Мбит/с) ↔ `HSVDS` (`195.209.211.163`, Москва/РФ) ↔ `Estonia` (`38.180.164.67`, Таллин/Эстония)  
**Клиент:** `EvgeniumVPN 0.7.0` (`evn-policy` Xray TUN + `evn-vpn` strongSwan IKEv2 `aes256gcm16`)  
**Межсерверный транспорт:** `evgenium-link-rs` (`proto 142`, `MTU 1440`, `AES-128-GCM`, `32 MiB` buffers) с живым резервом `evg-gre-wan` (`GRE 47`)

---

## 1. Краткий инженерный итог

1. **Боевой подъём `evgenium-link-rs` (`HSVDS ↔ Estonia`, R3-совместимо):**
   - `evgenium-link-rs.service` развёрнут на `HSVDS` (`10.203.120.2/30`) и `Estonia` (`10.203.120.1/30`) по протоколу IPv4 `142` (`MTU 1440`, `--fec-k 0`, `--queues 2`, `--socket-buf-mb 32`, `--metrics 127.0.0.1:24610`) в качестве приоритетного транспорта (`mode=linkrs`) в `resilient-health.py`.
   - `evg-gre-wan` (`GRE 47`, `10.203.119.0/30`) оставлен поднятым и непрерывно опрашиваемым (`evg-probe-gre`, `paths.gre.ok == true`) как живой резерв: при сбое `linkrs` переключение на `gre` происходит за ~4–6 с, а обратный возврат на `linkrs` — автоматически через 180 с стабильной работы без разрыва клиентских сессий `strongSwan`, `evg-clients` и `StarFive vpn 0.6.1`.
   - Скорость внутри магистрального `evg-wg` (`10.203.81.2 → 10.203.81.1`, `MTU 1280`): **`466.22 Мбит/с`** (`RU→EE TCP P=8`), **`489.63 Мбит/с`** (`EE→RU TCP P=8`), **`472.97 Мбит/с`** (`RU→EE UDP 500M`).
2. **Тюнинг `OwnPC ↔ HSVDS` до стабильных ~500 Мбит/с (94–96% физического потолка канала):**
   - После устранения пяти узких мест (`rmem_max/wmem_max 208 КиБ → 32 МиБ`, `cubic/fq_codel → bbr+fq`, `chacha20poly1305 →` аппаратный `aes256gcm16` (`rfc4106(gcm(aes))`) с `replay_window=1024`, `MTU 1280 → 1400`, и замены межсерверного `GRE 47` с 32% потерь на `evgenium-link-rs`):
     - **Прямой эталон без VPN (`OwnPC ↔ HSVDS` после BBR + 32 MiB):** **`522–525 Мбит/с`** (`-P 1`) / **`530–531 Мбит/с`** (`-P 4`).
     - **Полный Host VPN `OwnPC ↔ HSVDS` (`evn-policy` + IKEv2 `aes256gcm16`):** **`507 Мбит/с` DL (`-P 1`)**, **`498–504 Мбит/с` DL (`-P 4/-P 8`)**, **`488 Мбит/с` UL (`-P 1`)**, **`484–485 Мбит/с` UL (`-P 4/-P 8`)**; UDP `420M` = **`415 Мбит/с` (`0.68%` потерь)** UL / **`409 Мбит/с` (`2.6%`)** DL; UDP `500M` = **`472 Мбит/с` (`5.1%`)** UL / **`448 Мбит/с` (`10%`)** DL.
     - **Длительная нагрузка `30 с` (`OwnPC ↔ HSVDS`, Host `evn-policy`, `-P 4`):** **`491 Мбит/с` DL** (`1.71 ГБ` за 30 с, `199` ретрансмитов, без провалов/зависаний во всех 30 интервалах) и **`495 Мбит/с` UL** (`1.73 ГБ` за 30 с, без обрывов).
3. **Сквозная скорость `OwnPC → HSVDS → Estonia` (`38.180.164.67`):**
   - Host (`evn-policy`) вырос с исходных `32.45 Мбит/с` DL / `12.10 Мбит/с` UL (`-P 1`) и `151.99 Мбит/с` DL (`-P 4`) до **`276.18 Мбит/с` DL (`×8.5`) / `332.63 Мбит/с` UL (`×27.5`)** в 1 поток (`-P 1`) и **`406.41 Мбит/с` DL / `449.36 Мбит/с` UL** в 4 потока (`-P 4`), при RTT `57.474 мс` (`0%` потерь) и `0` ретрансмитах на DL.

---

## 2. Диагностика узких мест и изменения «До / После»

| Компонент | Было (Baseline M8) | Стало (Final M8) | Эффект |
|---|---|---|---|
| **Межсерверный линк `HSVDS ↔ Estonia`** | `evg-gre-wan` (`GRE 47`, `~281.5 Мбит/с`, `~32%` потерь), `evg-wg` `MTU 1280` | `evgenium-link-rs` (`proto 142`, `MTU 1440`, `AES-128-GCM`, `32 MiB`) + `evg-wg` `MTU 1360` / `MSS 1320`, `GRE 47` в горячем резерве | Устранены потери и просадка `cubic`/`BBR` до Эстонии |
| **Ядро / sysctl (`HSVDS`, `Estonia`, `OwnPC`)** | `HSVDS`: `rmem_max=wmem_max=212992` (< BDP `1.65 МБ`), `cubic + fq_codel`; `OwnPC`: `cubic + fq_codel`, `4 MiB` | `/etc/sysctl.d/99-evgenium-tuning.conf`: `bbr`, `fq`, `rmem_max=wmem_max=33554432`, `tcp_rmem/wmem` до `32 MiB`, `netdev_max_backlog=16384`, `optmem_max=262144` | Однопоточный TCP `OwnPC↔HSVDS` вырос с `8.10` до `522 Мбит/с` (**×64**) |
| **Шифр ESP IKEv2 (`x86_64`)** | `chacha20poly1305` (HSVDS `evgenium.conf` ставил `chacha20poly1305` первым; DL `evn-vpn` ограничивался `328–355 Мбит/с`) | `HSVDS` `/etc/swanctl/conf.d/evgenium.conf`: `esp_proposals = aes256gcm16,chacha20poly1305,aes256-sha256` (`swanctl --load-conns`); `src/vpn_tunnel.py`: `aes256gcm16,chacha20poly1305` на `x86_64/amd64` (`rfc4106(gcm(aes))`, `AES-NI/VAES`), `chacha20poly1305` сохраняется для `riscv64` (`StarFive`) | `evn-vpn` DL вырос с `328–355` до `426–453 Мбит/с` (+20–38%) при нулевом влиянии на R3 |
| **MTU, очереди и окно повтора клиента (`EvgeniumVPN 0.7.0`)** | `Evgenium 0.6.3`: `evn-policy`/`evn-full-*` `MTU 1280`, `replay_window=32`, `MemoryMax=256M` | `MTU 1400`, `txqueuelen 4096`, `qdisc fq`, `bbr` в `evn-vpn`, `replay_window=1024`, `MemoryMax=512M` | Полное насыщение 500M-линии без reorder-дропов IPsec |

### Изменения в репозитории

- **Production `evgenium-link-rs` и отказоустойчивость (`scripts/server-link/`):**
  - `scripts/server-link/link-rs/{evgenium-link-rs.service,evgenium-link-rs-hold.path,evgenium-link-rs-hold.service,firewall.py,resilient-link.conf,ru.example.json,est.example.json,prod.env.example,probes-hsvds.example.json,probes-est.example.json,deploy.sh,README.md}`
  - `scripts/server-link/gre/transport-hsvds.py` (`ENDPOINTS['linkrs'] = ('10.203.120.1', 24547, 'evg-link-rs')`)
  - `scripts/server-link/resilience/resilient-health.py` (`ORDER` с `'linkrs'` на 1-м месте, маппинги endpoint/systemd-юнита)
  - `scripts/server-link/link-hsvds.sh`, `scripts/server-link/link-star.sh`, `scripts/server-link/relay-star.py`, `server/connect/infra/relay-hsvds.py`, `server/setup-starfive.sh` (`MTU 1360`, `MSS 1320`, `esp_proposals = aes256gcm16,chacha20poly1305,aes256-sha256`)
- **Клиентский тюнинг и детерминированная сборка (`0.7.0`):**
  - `src/vpn_tunnel.py` (`MTU 1400`, `txqueuelen 4096`, `fq`, `bbr`, `aes256gcm16,chacha20poly1305` на `x86_64`, `replay_window=1024`, `MemoryMax=512M`)
  - `src/network_policy.py` (`evn-policy` TUN `mtu: 1400`)
  - `tests/test_server_resilience.py`, `tests/test_network_policy.py`
  - Пересобраны `src/vpnctl.py`, `dist/vpn-manager-0.7.0.tar.gz` (`sha256: 57aee8afb1f7f14b8205dcc509b50f44b98ccd1626da3039c1f2e16a5b6893c3`) и `update/*.json` командой `python3 scripts/build_release.py`.

---

## 3. Сводная таблица замеров

### 3.1 `OwnPC ↔ HSVDS` (эталон без VPN vs `Evgenium 0.6.3` vs `EvgeniumVPN 0.7.0` с `aes256gcm16`)

| Режим и направление | `-P 1` | `-P 4` | `-P 8` | UDP / 30s длительный тест |
|---|---|---|---|---|
| **Raw без VPN (`cubic` + `208 KiB`)** | `8.10` UL / `294` DL | `417` UL / `471` DL | `518` UL / `526` DL | UDP `500M`: `484` UL (`2.5%`) / `394` DL |
| **Raw без VPN (`BBR + fq + 32 MiB`)** | **`522` UL / `525` DL** | **`530` UL / `531` DL** | — | Физический потолок линии OwnPC ↔ HSVDS |
| **`Evgenium 0.6.3` (`evn-vpn`, `chacha20`, `MTU 1280`)** | `110` UL / `302` DL | `322` UL / `378` DL | — | — |
| **`0.7.0` `evn-vpn` (`chacha20`, `MTU 1400`)** | `492` UL / `355` DL | `481` UL / `328` DL | — | До смены приоритета на HSVDS |
| **`0.7.0` `evn-vpn` (`aes256gcm16`, `MTU 1400`)** | **`494` UL / `426` DL** *(s: `515`/`441`)* | **`491` UL / `453` DL** *(s: `581`/`486`)* | **`476` UL / `449` DL** *(s: `647`/`508`)* | UDP `450M`: `438` (`2.1%`) UL / `427` (`5.1%`) DL; `500M`: **`477` (`4.1%`) UL / `457` (`8.6%`) DL** |
| **`0.7.0` Host (`evn-policy`, `aes256gcm16`, `MTU 1400`)** | **`488` UL / `507` DL** *(s: `530`/`524`)* | **`484` UL / `498` DL** *(s: `683`/`515`)* | **`485` UL / `504` DL** *(s: `822`/`524`)* | UDP `420M`: **`415` (`0.68%`) UL / `409` (`2.6%`) DL**; `500M`: **`472` (`5.1%`) UL / `448` (`10%`) DL**; **30 с (`-P 4`): `491` DL (`1.71 ГБ`, `199` retr) / `495` UL (`1.73 ГБ`)** |

*(Примечание: указаны значения `receiver`, в скобках `s:` — `sender` на `iperf3`; UDP на `evn-policy`/`evn-vpn` запускался с `-l 1200` к `195.209.211.163:5201` поверх IPsec `10.77.0.17`.)*

### 3.2 Сквозной канал `OwnPC → HSVDS → Estonia` (`38.180.164.67`)

| Сценарий | `-P 1` UL / DL | `-P 4` UL / DL | `-P 8` UL / DL | UDP / Задержка |
|---|---|---|---|---|
| **Baseline (`0.6.3` Host, `GRE 47`)** | `12.10` / `32.45 Мбит/с` | `—` / `151.99 Мбит/с` | — | Cloudflare/Hetzner |
| **`0.7.0` Host (`evn-policy` → `aes256gcm16` → `linkrs`)** | **`332.63` / `276.18 Мбит/с`** *(1 / 0 retr)* | **`449.36` / `406.41 Мбит/с`** *(553 / 0 retr)* | **`420.35` / `267.14 Мбит/с`** *(4296 / 0 retr)* | Cloudflare `curl` 1-поток: **`163.88` DL / `106.51 Мбит/с` UL** |
| **`0.7.0` `evn-vpn` netns (`linkrs` стартовый отрезок)** | **`325.89` / `314.50 Мбит/с`** *(0 retr на DL)* | **`365.39` / `286.77 Мбит/с`** | **`336.95` / `264.68 Мбит/с`** | `evn-vpn` ping RTT **`57.474 мс`** (`0%` loss); UDP `380M`: **`376.94` (`0.95%`) UL / `375.23 Мбит/с` (`1.22%`) DL**; UDP `400M` (`gre` резерв): **`391.11` (`2.1%`) / `396.29 Мбит/с` (`0.86%`)**; UDP `450M`: **`426.20` / `436.62 Мбит/с`** |

*(Примечание: при насыщении межсерверного `evg-wg` потоком >350–450 Мбит/с ICMP-пробы `evg-probe-linkrs` в общей очереди могут испытывать >1 с задержки, вызывая штатный failover на `gre` и автоматический возврат на `linkrs` через 180 с — оба транспорта обеспечивают ~375–436 Мбит/с UDP до Эстонии после BBR+32M+MTU1360.)*

---

## 4. Воспроизводимые команды замеров

```bash
# На HSVDS (временно на время теста с правилом nftables comment "m8-temp-iperf" для 10.77.0.17):
iperf3 -s -D -p 5201

# На OwnPC (Host через evn-policy + IPsec aes256gcm16 -> HSVDS):
iperf3 -c 195.209.211.163 -p 5201 -t 6 -P 1          # UL
iperf3 -c 195.209.211.163 -p 5201 -t 6 -P 1 -R       # DL
iperf3 -c 195.209.211.163 -p 5201 -t 30 -P 4 -R      # Длительный 30s DL
iperf3 -c 195.209.211.163 -p 5201 -t 30 -P 4         # Длительный 30s UL
iperf3 -c 195.209.211.163 -p 5201 -u -b 420M -t 5 -l 1200 [-R]

# Внутри netns evn-vpn (прямой IPsec без Xray TUN):
sudo ip netns exec evn-vpn iperf3 -c 10.77.0.1 -p 5201 -t 6 -P 4 [-R]
sudo ip netns exec evn-vpn iperf3 -c 195.209.211.163 -p 5201 -u -b 500M -t 6 -l 1200 [-R]

# Сквозной OwnPC -> HSVDS -> Estonia (на Estonia evgenium-link-rs bench --mode server --listen 38.180.164.67:24615):
evgenium-link-rs bench --mode client --remote 38.180.164.67:24615 --proto tcp --streams 4 --duration 8 --congestion bbr [--reverse]
```

---

## 5. Логи failover / failback `evgenium-link-rs ↔ GRE 47` (`/var/log/evgenium-link/health.jsonl`)

1. **Контролируемый тест остановки `evgenium-link-rs.service` (HSVDS):**
   - `2026-12-09T12:04:24Z`: `mode="linkrs", failures=2, action="switch_own_transport", target="gre", action_ok=true, reason="failed_path"` -> переход на `10.203.119.1:24547` за ~4 с.
   - `2026-12-09T12:07:29Z`: `mode="gre", failures=0, action="switch_own_transport", target="linkrs", action_ok=true, reason="preferred_path_stable_180s"` -> возврат на `10.203.120.1:24547`.
   - Во время обоих переключений `StarFive vpn 0.6.1` оставался непрерывно `ПОДКЛЮЧЕНО` с exit IP `38.180.164.67`, а `evg-clients` (`26` peers) и `strongSwan` (`10` SAs) не потеряли ни одной сессии.
2. **Failover под реальной 450M-нагрузкой и авто-возврат:**
   - `2026-12-09T13:01:50Z`: `action="switch_own_transport", target="gre", reason="failed_path"` -> `2026-12-09T13:04:51Z`: `action="switch_own_transport", target="linkrs", reason="preferred_path_stable_180s"`.

---

## 6. Проверка чистоты R3 и сохранности OwnPC (Pre-Check vs Post-Check)

| Проверка | До M8 | После M8 (Post-Cleanup) | Статус |
|---|---|---|---|
| **HSVDS `evg-clients` WG peers** | `26` | `26` | Без потерь |
| **HSVDS `strongSwan` ESTABLISHED SAs** | `9–10` | `10` | Без потерь |
| **HSVDS `evg-gre-wan` (`GRE 47`)** | `UP`, `0` err | `UP`, `0` err (`paths.gre.ok=true`) | Живой резерв |
| **HSVDS/Estonia `evgenium-link-rs` `/health`** | — (bench) | `{"ok":true}`, `mode="linkrs"` | Основной канал |
| **HSVDS `evg-aead-user`, `evgenium-tunnel-rs-hsvds`** | `active` | `active` | Сохранены |
| **Estonia `evg-direct-*` (4 юнита), `x-ui`** | `active` | `active` | Сохранены |
| **StarFive `vpn 0.6.1` (`109.194.67.159:5555`)** | `38.180.164.67` | `ПОДКЛЮЧЕНО` (`6ч 48м+`), `38.180.164.67` | Без единого обрыва |
| **OwnPC SSH-доступ и политика** | `"tcp:22:both"`, `ownpc-hsvds-tunnel` | `"tcp:22:both"`, `ownpc-hsvds-tunnel` `active`, `EvgeniumVPN 0.7.0 ПОДКЛЮЧЕНО` (`38.180.164.67`), `0` ингибиторов, `~/m8_bench` удалён | Чисто |
| **Временные `m8-temp-*` правила/процессы на HSVDS/Estonia** | `0` | `0` правил `m8-temp`, `0` процессов `iperf3` / `bench` | Чисто |
