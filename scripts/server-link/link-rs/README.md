# Production `evgenium-link-rs` Carrier (`HSVDS ↔ Estonia`) with Live `GRE 47` Fallback

Production underlay deployment of `transport/evgenium-link-rs/` between `HSVDS` (`195.209.211.163`) and `Estonia` (`38.180.164.67`), preserving `evg-gre-wan` (`GRE 47`, `10.203.119.0/30`) as an active, continuously probed live standby (R3).

## Architecture

- **Tunnel interface (root netns):** `evg-link-rs`, `MTU 1440`, `10.203.120.2/30` (HSVDS) ↔ `10.203.120.1/30` (Estonia).
- **Transport:** Raw IPv4 protocol `142`, `--fec-k 0`, `--cipher aes-128-gcm`, `--queues 2`, `--stripe per-flow`, `--socket-buf-mb 32`.
- **Health & Metrics:** `127.0.0.1:24610` (`/health`, `/stats.json`, `/metrics`) and `/run/evgenium-link-rs/stats.json`.
- **Overlay (`evg-wg`):** Remains inside `ip netns evg-link` (`10.203.81.2/30` ↔ `10.203.81.1/30`). Failover/failback switches `evg-wg`'s outer endpoint between `10.203.120.1:24547` (`linkrs`) and `10.203.119.1:24547` (`gre`) with zero session or conntrack drops.
- **Independent probe:** `evg-probe-linkrs` (`10.203.90.10/32`, UDP listen `24628`) probes `10.203.81.1` continuously through `10.203.120.1:24547` regardless of which carrier is currently active.

## Files

- `evgenium-link-rs.service` — root-netns systemd unit (`EnvironmentFile=/etc/evgenium-link-rs/prod.env`, `ExecStartPre`/`ExecStopPost` `firewall.py`).
- `evgenium-link-rs-hold.path` / `evgenium-link-rs-hold.service` — stops `evgenium-link-rs.service` if `/var/lib/evgenium-link/resource-hold` is created.
- `firewall.py` — creates `table inet evg_link_rs` (priority `-40`, WG UDP `:24547` + ICMP only, forward drop) and HSVDS `inet firewall input` rule for protocol `142`, tracked cleanly via `owned.json`.
- `resilient-link.conf` — drop-in for `evgenium-resilient-link.service` (`Wants`/`After=evgenium-link-rs.service`).
- `ru.example.json`, `est.example.json`, `prod.env.example`, `probes-hsvds.example.json`, `probes-est.example.json` — configuration templates.
- `deploy.sh` — idempotent installation helper for `/usr/local/bin/evgenium-link-rs`, `/opt/evgenium-link-rs/`, and `/etc/systemd/system/`.
