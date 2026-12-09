# Baseline Benchmarks & Infrastructure Diagnostics (Stage 1)

**Date:** 2026-12-09 UTC  
**Test Node:** `StarFive` (`riscv64`, Debian 13, `109.194.67.159:5555` / `192.168.0.163:22`, connected via `/home/Evgenius/Desktop/StarFive-Connect/StarFive-Connect/ssh-starfive.sh external`)  
**Targets:** `HSVDS` (`195.209.211.163`) & `Estonia` (`38.180.164.67`)  
**Repo Baseline:** `HEAD` `ead76dd` (`main`)

---

## 1. Isolation Guarantees & Methodology

All benchmarks were executed without disturbing live services on StarFive (`vpn` `0.6.1` `STARFIVE` #6 in `include` mode, `evgenium-starfive-tunnel`, `evgenium-policy`, `table inet firewall`, `strongswan.service` `/run/charon.*`, `nginx`, `clbb-report-server`, `mmo-auth`, `telegram-codex`) or active client tunnels on HSVDS and Estonia:

1. **Disposable HSVDS Enrollment Identity:** Provisioned temporary test accounts via `evgenium-token-issuer issue` and deleted them via `issuer.sock` `admin-delete-account` inside `trap EXIT` (all `EVN1-...` tokens and private keys redacted; `active_m1: []`, `active_accounts: 14`, `non_bench_records: 19`; note that `admin-delete-account` retains tombstone records in `accounts.json`, bringing total records including tombstones to `29` and lifetime WG allocations to `104/253`).
2. **WireGuard Routes (`ru-wg`, `ru-tcp`, `ru-xhttp`) in `evg-bench`:** Created `evg-wg-bench` (`type wireguard`) in the host namespace and moved it into isolated `ip netns add evg-bench` (`ip link set evg-wg-bench netns evg-bench`), keeping the outer UDP socket in the host namespace while routing all `evg-bench` IPv4/IPv6 traffic (`0.0.0.0/0`, `::/0`) exclusively through `evg-wg-bench`. For `ru-tcp` (`:24580`) and `ru-xhttp` (`:24581`), ran temporary `/usr/local/bin/xray` in the host namespace (`dokodemo-door` `127.0.0.1:24680 -> VLESS+Reality`). Zero `nftables` modifications on host.
3. **IKEv2 Routes (`ru-udp`, `ee-evgt-ru`) in `evg-bench-ike`:**
   - Created `ip netns add evg-bench-ike` with a private `dummy0` (`172.30.0.2/30`, default via `172.30.0.1`), a netns-local `nftables` `evg_bench_nat` `redirect to :24650`, and a Python `AF_UNIX SOCK_DGRAM` bridge (`/run/evg-bench-ike/ike.sock`) between `evg-bench-ike` `0.0.0.0:24650` and host UDP (or host `evgenium-tunnel-0.3.0` `-udp-listen 127.0.0.1:24673 -udp-peer 127.0.0.1:24674`).
   - Isolated `charon-systemd` via `STRONGSWAN_CONF=/run/evg-bench-ike/strongswan.conf` (`vici { socket = unix:///run/evg-bench-ike/charon.vici }`, disabling `error-notify`, `lookip`, `agent`, `resolve`, `kernel-libipsec`, `bypass-lan`, `ha`) and invoked `swanctl` inside `unshare --mount` bind-mounting `/run/evg-bench-ike/swanctl_etc -> /etc/swanctl` and `/run/evg-bench-ike/charon.vici -> /run/charon.vici` (AppArmor-compliant without touching host `/etc/swanctl` or `/run/charon.*`).

### 1.1 Methodology Caveats
- **Userspace `AF_UNIX` bridge overhead (`ru-udp`, `ee-evgt-ru`):** The Python `AF_UNIX SOCK_DGRAM` relay introduces two userspace socket hops per packet on StarFive (`riscv64`) compared to kernel-only `ru-wg`; it provides an accurate lower-bound throughput baseline without touching `table inet firewall` or `evn-starfive`.
- **Host `evn-policy` hop (`MTU 1280`):** Unmarked host-namespace traffic (Direct Baseline, `ru-wg`, `ru-tcp`, `ru-xhttp`, and `relay_host.py`) traverses `evn-policy` (`xray` `tun` in `include` mode, `MTU 1280`) -> `direct` (`eth0`). Note that `ping 1.1.1.1` from the host namespace (`0.497 ms`) hits `evn-policy`'s local `tun` interface rather than WAN ICMP, whereas `ping 1.1.1.1` inside `evg-bench` and `evg-bench-ike` traverses the actual VPN tunnel to Estonia (`64–73 ms`).
- **`ee-evgt-ru` degraded server carrier:** Because direct RU→EE `38.180.164.67:24578` is blackholed upstream, HSVDS `evgenium-tcp-relay` (`:24579`) falls back to `127.0.0.1:24594` -> `xhttpcf` (`xhttp-backup.velikiievgenius.com:443` Cloudflare proxy -> Estonia `10.203.93.2:24578`).

---

## 2. Pre-Check & Post-Check StarFive Health Verification

| Check | Pre-Check (`2026-12-09T08:20:04Z`) | Post-Check (`2026-12-09T08:42:25Z`) | Match |
|---|---|---|---|
| `vpn status --json` (`path` / `active` / `guard` / `device_name`) | `ru-udp` / `true` / `true` / `STARFIVE` (#6) | `ru-udp` / `true` / `true` / `STARFIVE` (#6) | Exact |
| `ip -4 route show default` | `default via 192.168.0.1 dev eth0 proto dhcp src 192.168.0.163 metric 1024` | `default via 192.168.0.1 dev eth0 proto dhcp src 192.168.0.163 metric 1024` | Exact |
| `sudo ip netns list` | `evn-starfive (id: 0)` | `evn-starfive (id: 0)` | Exact |
| `sudo nft -s list table inet firewall \| sha256sum` | `4cdaf9c556383776135e9c0b5376dbd4fdf668e5281152d5a1edf8871dde6c09` | `4cdaf9c556383776135e9c0b5376dbd4fdf668e5281152d5a1edf8871dde6c09` | Exact |
| `systemctl is-active` (7 host units) | All 7 `active` | All 7 `active` | Exact |
| `stat -c "%i %Y %n" /run/charon.*` | `134974 1796796963 .enfy`, `134973 1796796963 .lkp`, `133196 1796780261 .vici` | `134974 1796796963 .enfy`, `134973 1796796963 .lkp`, `133196 1796780261 .vici` | Exact |

*(Note: stateful `nft list table inet firewall | sha256sum` varies every second due to dynamic `set ssh4` `expires` timers; stateless `nft -s` hash was verified identical before and after.)*

<details>
<summary>Verbatim Pre-Check & Post-Check Outputs</summary>

```text
=== PRE-CHECK ===
2026-12-09T08:20:04Z
{"connecting": false, "active": true, "guard": true, "manager_version": "0.6.1", "tunnel": {"phase": "connected", "message": "Подключено: HSVDS → Эстония.", "progress": 100, "active": true, "updated": 1796804404, "metrics": {"ok": true, "available": false, "integrity": true, "score": 1.0}, "scope": "selected", "since": 1796796971, "retry": 1, "error_code": "", "path": "ru-udp", "running": true, "panic": true, "has_token": true, "token_hint": "EVN1-•••• · ID 810a118e", "device_name": "STARFIVE", "device_number": 6, "device_name_pending": false, "routes": {"selected": "auto", "choices": [{"id": "ru-udp", "label": "HSVDS → Эстония"}, {"id": "ee-tls", "label": "Эстония через TLS"}, {"id": "ee-evgt", "label": "Эстония через EvgeniumTunnel"}, {"id": "ee-evgt-ru", "label": "EvgeniumTunnel · HSVDS → Эстония"}], "order": ["ru-udp", "ee-tls", "ee-evgt", "ee-evgt-ru"], "entries": {"ru-udp": {"ok": true, "available": false, "integrity": true, "score": 1.0}, "ee-tls": {"ok": false, "score": 0}, "ee-evgt": {"ok": false, "score": 0}, "ee-evgt-ru": {"ok": false, "score": 0}}}, "isolated": false, "full_device": false, "guard": true, "protocol": "IKEv2 → Эстония"}, ...}
default via 192.168.0.1 dev eth0 proto dhcp src 192.168.0.163 metric 1024
evn-starfive (id: 0)
4cdaf9c556383776135e9c0b5376dbd4fdf668e5281152d5a1edf8871dde6c09  -
active (x7: nginx clbb-report-server mmo-auth telegram-codex evgenium-starfive-tunnel evgenium-policy strongswan)
134974 1796796963 /run/charon.enfy
134973 1796796963 /run/charon.lkp
133196 1796780261 /run/charon.vici

=== POST-CHECK ===
2026-12-09T08:42:25Z
{"connecting": false, "active": true, "guard": true, "manager_version": "0.6.1", "tunnel": {"phase": "connected", "message": "Подключено: HSVDS → Эстония.", "progress": 100, "active": true, "updated": 1796805745, "metrics": {"ok": true, "available": false, "integrity": true, "score": 1.0}, "scope": "selected", "since": 1796796971, "retry": 1, "error_code": "", "path": "ru-udp", "running": true, "panic": true, "has_token": true, "token_hint": "EVN1-•••• · ID 810a118e", "device_name": "STARFIVE", "device_number": 6, "device_name_pending": false, "routes": {"selected": "auto", "choices": [{"id": "ru-udp", "label": "HSVDS → Эстония"}, {"id": "ee-tls", "label": "Эстония через TLS"}, {"id": "ee-evgt", "label": "Эстония через EvgeniumTunnel"}, {"id": "ee-evgt-ru", "label": "EvgeniumTunnel · HSVDS → Эстония"}], "order": ["ru-udp", "ee-tls", "ee-evgt", "ee-evgt-ru"], "entries": {"ru-udp": {"ok": true, "available": false, "integrity": true, "score": 1.0}, "ee-tls": {"ok": false, "score": 0}, "ee-evgt": {"ok": false, "score": 0}, "ee-evgt-ru": {"ok": false, "score": 0}}}, "isolated": false, "full_device": false, "guard": true, "protocol": "IKEv2 → Эстония"}, ...}
default via 192.168.0.1 dev eth0 proto dhcp src 192.168.0.163 metric 1024
evn-starfive (id: 0)
4cdaf9c556383776135e9c0b5376dbd4fdf668e5281152d5a1edf8871dde6c09  -
active (x7)
134974 1796796963 /run/charon.enfy
134973 1796796963 /run/charon.lkp
133196 1796780261 /run/charon.vici
```

</details>

---

## 3. Direct Port Reachability & StarFive Direct Baseline

### 3.1 TCP Port Probes from StarFive (`109.194.67.159`, timeout 4s)

| Target | Port | Purpose | Result | Connect Latency |
|---|---|---|---|---|
| HSVDS (`195.209.211.163`) | `8443` | Enrollment / Collector mTLS | OK | `22.1 ms` |
| HSVDS (`195.209.211.163`) | `24579` | `evgenium-tcp-relay` (`ee-evgt-ru`) | OK | `1.1 ms` *(local `evn-policy` tun)* |
| HSVDS (`195.209.211.163`) | `24580` | Xray Reality TCP (`ru-tcp`) | OK | `4.6 ms` *(local `evn-policy` tun)* |
| HSVDS (`195.209.211.163`) | `24581` | Xray Reality XHTTP (`ru-xhttp`) | OK | `1.1 ms` *(local `evn-policy` tun)* |
| HSVDS (`195.209.211.163`) | `443` | HAProxy (`connect` / `panel`) | OK | `3.1 ms` *(local `evn-policy` tun)* |
| Estonia (`38.180.164.67`) | `443` | Direct HTTPS / `ee-udp` | **FAIL** | `TimeoutError: timed out` |
| Estonia (`38.180.164.67`) | `24571` | Direct `tls_transport` (`ee-tls`) | **FAIL** | `TimeoutError: timed out` |
| Estonia (`38.180.164.67`) | `24578` | Direct `evgenium-tunnel` (`ee-evgt`) | **FAIL** | `TimeoutError: timed out` |
| Estonia (`38.180.164.67`) | `21814` | Direct 3x-ui Xray | **FAIL** | `TimeoutError: timed out` |

---

## 4. Isolated Route Benchmark Summary

| Route | Transport & Endpoint | Connect / Handshake | Exit IPv4 | IPv6 Status | `ping 1.1.1.1` Avg RTT (Loss) | CF Down 2 MiB (r1 / r2) | CF Down 8 MiB | CF Up 2 MiB (r1 / r2) | CF Up 8 MiB | `10.77.0.1:8443` Collector | Discord CDN |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Direct Baseline** | `eth0` via `evn-policy` (`direct`) | TLS `100–163 ms` | `109.194.67.159` | N/A (IPv4 test) | `0.50 ms` *(local tun)* | `42.62 Mbps` | **`91.09 Mbps`** | `41.63 Mbps` | **`95.77 Mbps`** | N/A (private VPN) | **FAIL** (6s timeout) |
| **`ru-wg`** | WG UDP `195.209.211.163:51820` | WG `9.1 ms` (1st HTTPS `507.6 ms`) | `38.180.164.67` | Blocked (timeout) | `67.04 ms` (0%) | `19.16 / 18.40 Mbps` | **`38.12 Mbps`** | `12.90 / 12.70 Mbps` | `6.69 Mbps` | Unreachable (blocked by WG) | `200 OK` (`0.339 s`) |
| **`ru-tcp`** | WG + Reality TCP `195.209.211.163:24580` | WG `68.9 ms` (1st HTTPS `677.4 ms`) | `38.180.164.67` | Blocked (timeout) | `73.50 ms` (0%) | `14.23 / 13.93 Mbps` | `26.05 Mbps` | `6.93 / 7.05 Mbps` | `8.84 Mbps` | Unreachable (blocked by WG) | `200 OK` (`0.355 s`) |
| **`ru-xhttp`** | WG + Reality XHTTP `195.209.211.163:24581` | WG `9.2 ms` (1st HTTPS `493.4 ms`) | `38.180.164.67` | Blocked (timeout) | `67.64 ms` (0%) | `14.39 / 16.35 Mbps` | `23.33 Mbps` | `8.76 / 7.25 Mbps` | `7.63 Mbps` | Unreachable (blocked by WG) | `200 OK` (`0.323 s`) |
| **`ru-udp`** | IKEv2 UDP `195.209.211.163:24550` (`AF_UNIX` bridge) | `500.8 ms` | `38.180.164.67` | Blocked (`ECONNREFUSED`) | `64.39 ms` (0%) | `14.97 / 15.18 Mbps` | `26.37 Mbps` | `12.85 / 14.14 Mbps` | `8.05 Mbps` | `/health` `178.3 ms`; `/blob 2M` `25.85/26.26`; **`/blob 8M` `34.13 Mbps`**; `/up 4M` `13.21`, **`8M` `22.08 Mbps`** | `200 OK` (`0.286 s`) |
| **`ee-evgt-ru`** | EvgeniumTunnel + IKEv2 `195.209.211.163:24579` → `xhttpcf` fallback | Run 1: `6577.2 ms`; Run 2: timeout `>35s` | — *(stalled)* | — | — | — | — | — | — | Run 1: `/health` `200 OK` in `1587.1 ms`, `/blob 2M` timed out `>30s` (Cloudflare HTTP `524`) | — |
| **`ee-udp` / `ee-tls` / `ee-evgt`** | Direct `38.180.164.67:{443,24571,24578}` | **Timeout** | — | — | — | — | — | — | — | — | — |

---

## 5. Reproducible Commands & Raw Benchmark Outputs

<details>
<summary>Reproducible Commands (Secrets Redacted)</summary>

```bash
SF="bash /home/Evgenius/Desktop/StarFive-Connect/StarFive-Connect/ssh-starfive.sh external"
HSVDS="ssh -o BatchMode=yes -i /home/Evgenius/Desktop/HSVDS/privatekey-1154658.pem ubuntu@195.209.211.163"

# 1. Pre-check on StarFive
$SF 'vpn status --json; ip -4 route show default; sudo ip netns list; sudo nft -s list table inet firewall | sha256sum; stat -c "%i %Y %n" /run/charon.*'

# 2. Provision disposable HSVDS account (delete in trap EXIT via issuer.sock admin-delete-account)
TOKEN=$($HSVDS 'sudo /usr/bin/python3 /usr/local/sbin/evgenium-token-issuer issue "m1-bench-$(date +%s)"')

# 3. WG routes (ru-wg :51820, ru-tcp :24580, ru-xhttp :24581):
# Enroll via https://connect.velikiievgenius.com/api/session + /api/enroll,
# create ip link evg-wg-bench type wireguard, move into ip netns evg-bench,
# measure api.ipify.org, api64.ipify.org, ping 1.1.1.1, speed.cloudflare.com (__down & __up), discord CDN.

# 4. IKEv2 routes (ru-udp :24550, ee-evgt-ru :24579):
# Enroll 1 CSR via https://195.209.211.163:8443/enroll,
# run charon-systemd inside evg-bench-ike with STRONGSWAN_CONF=/run/evg-bench-ike/strongswan.conf,
# bridge via AF_UNIX SOCK_DGRAM + netns-local nft redirect to :24650,
# invoke swanctl inside unshare --mount (bind-mounting swanctl_etc -> /etc/swanctl and charon.vici -> /run/charon.vici).
```

</details>

<details>
<summary>Raw Measurements (Direct, ru-wg, ru-tcp, ru-xhttp, ru-udp, ee-evgt-ru)</summary>

```text
=== DIRECT BASELINE ===
PING 1.1.1.1: 4 packets transmitted, 4 received, 0% packet loss, rtt min/avg/max/mdev = 0.429/0.497/0.527/0.039 ms
direct_probe: dns=0.001900 tcp=0.002975 tls=0.162681 ttfb=0.235015 total=0.235178
cf_down_2m: size=2097152 time=0.393604s speed_bps=5328075
cf_down_8m: size=8388608 time=0.736752s speed_bps=11385931
cf_up_2m: size=2097152 time=0.402980s speed_bps=5204109
cf_up_8m: size=8388608 time=0.700755s speed_bps=11970814
direct_discord_cdn: code=000 size=0 time=6.002854s (FAIL timeout)

=== ROUTE: ru-wg (195.209.211.163:51820) ===
wg_handshake_ms=9.1 first_ipify_total_ms=507.6 exit_ip=38.180.164.67
ipv6_check: curl: (28) Connection timed out after 4002 milliseconds (IPv6_BLOCKED_OR_TIMEOUT)
collector_10_77_0_1_8443: UNREACHABLE TimeoutError: timed out
ping_1_1_1_1: 4 packets transmitted, 4 received, 0% packet loss, rtt min/avg/max/mdev = 65.764/67.035/68.373/1.257 ms
probe_1b: dns=0.071637 tcp=0.138575 tls=0.230330 ttfb=0.340726 total=0.340905
cf_down_2m_r1: size=2097152 time=0.875835s speed_bps=2394460
cf_down_2m_r2: size=2097152 time=0.911695s speed_bps=2300278
cf_down_8m: size=8388608 time=1.760626s speed_bps=4764559
cf_up_2m_r1: size=2097152 time=1.300649s speed_bps=1612388
cf_up_2m_r2: size=2097152 time=1.321369s speed_bps=1587105
cf_up_8m: size=8388608 time=10.024801s speed_bps=836785
discord_cdn: code=200 size=1268 time=0.339379s

=== ROUTE: ru-tcp (127.0.0.1:24680 -> 195.209.211.163:24580) ===
wg_handshake_ms=68.9 first_ipify_total_ms=677.4 exit_ip=38.180.164.67
ipv6_check: curl: (28) Connection timed out after 4002 milliseconds (IPv6_BLOCKED_OR_TIMEOUT)
collector_10_77_0_1_8443: UNREACHABLE TimeoutError: timed out
ping_1_1_1_1: 4 packets transmitted, 4 received, 0% packet loss, rtt min/avg/max/mdev = 71.035/73.499/76.040/2.091 ms
probe_1b: dns=0.075777 tcp=0.154138 tls=0.255543 ttfb=0.442968 total=0.443154
cf_down_2m_r1: size=2097152 time=1.178916s speed_bps=1778881
cf_down_2m_r2: size=2097152 time=1.204150s speed_bps=1741603
cf_down_8m: size=8388608 time=2.576240s speed_bps=3256143
cf_up_2m_r1: size=2097152 time=2.420456s speed_bps=866428
cf_up_2m_r2: size=2097152 time=2.379841s speed_bps=881215
cf_up_8m: size=8388608 time=7.594932s speed_bps=1104500
discord_cdn: code=200 size=1268 time=0.354765s

=== ROUTE: ru-xhttp (127.0.0.1:24680 -> 195.209.211.163:24581) ===
wg_handshake_ms=9.2 first_ipify_total_ms=493.4 exit_ip=38.180.164.67
ipv6_check: curl: (28) Connection timed out after 4002 milliseconds (IPv6_BLOCKED_OR_TIMEOUT)
collector_10_77_0_1_8443: UNREACHABLE TimeoutError: timed out
ping_1_1_1_1: 4 packets transmitted, 4 received, 0% packet loss, rtt min/avg/max/mdev = 66.510/67.637/69.987/1.400 ms
probe_1b: dns=0.067691 tcp=0.131933 tls=0.255277 ttfb=0.364824 total=0.365007
cf_down_2m_r1: size=2097152 time=1.166239s speed_bps=1798218
cf_down_2m_r2: size=2097152 time=1.025968s speed_bps=2044071
cf_down_8m: size=8388608 time=2.876138s speed_bps=2916622
cf_up_2m_r1: size=2097152 time=1.914799s speed_bps=1095233
cf_up_2m_r2: size=2097152 time=2.315678s speed_bps=905631
cf_up_8m: size=8388608 time=8.795455s speed_bps=953743
discord_cdn: code=200 size=1268 time=0.322589s

=== ROUTE: ru-udp (195.209.211.163:24550, AF_UNIX bridged) ===
ike_initiate_ms=500.8 rc=0
collector_health: status=200 ms=178.3 body={"service": "evgenium-starfive", "egress": "EE-relay", "test_api": 1}
collector_blob_2097152_r1: status=200 bytes=2097152 time=0.6491s mbps=25.85 sha_match=True
collector_blob_2097152_r2: status=200 bytes=2097152 time=0.6389s mbps=26.26 sha_match=True
collector_blob_8388608_r1: status=200 bytes=8388608 time=1.9661s mbps=34.13 sha_match=True
collector_upload_4194304: status=200 time=2.5393s mbps=13.21
collector_upload_8388608: status=200 time=3.0388s mbps=22.08
exit_ipv4: 38.180.164.67
ipv6_check: curl: (7) Failed to connect to api64.ipify.org port 443 after 69 ms: Could not connect to server (IPv6_BLOCKED_OR_TIMEOUT)
ping_1_1_1_1: 4 packets transmitted, 4 received, 0% packet loss, rtt min/avg/max/mdev = 61.117/64.393/66.807/2.098 ms
probe_1b: dns=0.079434 tcp=0.155395 tls=0.263894 ttfb=0.389849 total=0.390067
cf_down_2m_r1: size=2097152 time=1.120843s speed_bps=1871048
cf_down_2m_r2: size=2097152 time=1.105122s speed_bps=1897665
cf_down_8m: size=8388608 time=2.545081s speed_bps=3296008
cf_up_2m_r1: size=2097152 time=1.305769s speed_bps=1606066
cf_up_2m_r2: size=2097152 time=1.186124s speed_bps=1768071
cf_up_8m: size=8388608 time=8.337939s speed_bps=1006076
discord_cdn: code=200 size=1268 time=0.286458s

=== ROUTE: ee-evgt-ru (195.209.211.163:24579 -> xhttpcf fallback) ===
Run 1: ike_initiate_ms=6577.2 rc=0; collector_health: status=200 ms=1587.1; collector_blob_2097152_r1: TimeoutError (read timeout 30s)
Run 2: swanctl --initiate timed out after 35s
HSVDS evgenium-link-xhttp-cf journal: "XHTTP is dialing to tcp:xhttp-backup.velikiievgenius.com:443, mode packet-up ... unexpected status 524"
```

</details>

---

## 6. HSVDS ↔ Estonia Interserver Link (`evg-link`) Diagnostics

Verified read-only on HSVDS (`195.209.211.163`) and Estonia (`38.180.164.67` via `evg-link` netns `10.203.81.1`):

1. **Current Active Carriers (`/var/lib/evgenium-link/resilient-health-state.json` at `2026-12-09T08:20:28Z`):**
   - `mode: "gre"`, `actual_endpoint: "10.203.119.1:24547"`, `local_ok: true`, `inner_ok: true`, `main_probe: 90.3 ms`.
   - `paths.gre`: `ok: true` (`92.6 ms`); `ping 10.203.119.1`: `0%` packet loss, `min/avg/max = 24.950/25.479/25.953 ms`.
   - `paths.xhttpcf`: `ok: true` (`194.8 ms`).
   - `paths.{tcp, hy, home, reality, xhttp, evgt}`: all `ok: false, reason: "no_reply"`.
2. **Verified Root Causes of `no_reply`:**
   - **Upstream RU → EE IP blackhole on `38.180.164.67`:** All direct TCP/UDP/ICMP carriers (`hy`, `xhttp`, `home`, `reality`, `tcp`) failed simultaneously within 11 seconds on `2026-12-06T12:19:53Z–12:20:04Z` across three independent Russian source IPs (`195.209.211.163`, `109.194.67.159`, and workstation), while all 9 Estonia services (`evgenium-ru-link-hy`, `evgenium-ru-link-tcp`, `evgenium-carrier-reality`, `evgenium-carrier-xhttp`, `evgenium-carrier-xhttp-cf`, `evgenium-direct-evgt`, `evgenium-direct-ike`, `evgenium-direct-tls`, `x-ui`) remain `active` and accept non-RU TLS handshakes. IP proto 47 (`gre`) and Cloudflare-proxied `xhttpcf` bypass the filter.
   - **Expired `evgt` mTLS certificates (independent failure):** Both HSVDS `/etc/evgenium-tunnel/client.pem` (`CN=evgenium-client`) and Estonia `/etc/evgenium-tunnel/server.pem` (`CN=evgenium-server`) expired on **`Nov 21 21:12:25 2026 GMT`** (`notBefore=Oct 21 21:12:25 2026 GMT`). In addition, `/etc/evgenium-link/probes.json` points `evgt` probe to `127.0.0.1:24561` while `evgenium-link-evgt` uses `:24569`.

---

## 7. Android Release Signing Keystore Check

- `android/overlay/java/org/strongswan/android/evgenium/UpdatePolicy.java:6-7` and `android/release-certificate.der` pin:
  - `PACKAGE = "com.evgenium.network"`
  - `SIGNER = "2cc051f3ec0950ac29a3e86772449e9d8492fed078e323768d25facb397f9aee"` (`subject=O=Evgenium, CN=Evgenium Network`).
- `gh secret list -R velikiievgeniusultimate/Evgenium_Network_Linux` contains only `EVG_WINDOWS_E2E_TOKEN`.
- `release.p12` and `store-password.txt` are **not present** on the local workstation, GitHub Secrets, StarFive, HSVDS, or Estonia.
- **M5/M6 Requirement:** `0.2.11-beta` (`versionCode 22`) rejects any update APK not signed by `2cc051f3...`; the user must supply `EVG_SIGNING_DIR` (`release.p12` + `store-password.txt`) to sign the `0.3.0` (`versionCode 23`) release APK.

---

## 8. Bottleneck Analysis Feeding Directly Into Stage 2

1. **Ingress & Link Bandwidth:** Direct StarFive WAN achieves `91–96 Mbps` to Cloudflare; over `ru-wg` (`38.12 Mbps` 8 MiB down) and `ru-udp` (`34.13 Mbps` 8 MiB collector down, `26.37 Mbps` CF down) throughput drops ~2.5–3x due to RU↔EE GRE encapsulation (`MTU 1440` → inner `1280`), StarFive `riscv64` crypto/userspace relay overhead, and TCP-in-TCP when using `ru-tcp` (`26.05 Mbps`) / `ru-xhttp` (`23.33 Mbps`).
2. **Broken/Unstable Fallback Routes (`ee-evgt-ru`, `ee-tls`, `ee-evgt`, `ee-udp`):** Direct Estonia paths time out from RU, and `ee-evgt-ru` over `xhttpcf` `packet-up` suffers multi-second handshake stalls (`6.58s`) and HTTP `524` Origin Timeouts under sustained load. Stage 2's `evgenium-tunnel-rs` should be deployed side-by-side on dedicated new ports (R3) with larger bounded queues (1024+), `TCP_NODELAY`, vectored frame batching, and hot-reload CRL support.
3. **WG `10.78.0.0/24` Pool Headroom:** `104/253` lifetime addresses (including tombstones) are now occupied on HSVDS; Stage 2 must execute the safe 2-phase `/16` expansion (`server/connect/app.py:68` `& 0xffff` fix + `0.3.0` client `/16` support before issuing `10.78.1.x`).
