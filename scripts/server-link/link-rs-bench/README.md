# Isolated Interserver Link Bench Harness (`evgenium-link-rs`)

R3-safe setup/teardown and snapshot tooling for testing `transport/evgenium-link-rs` between **HSVDS (`195.209.211.163`)** and **Estonia (`38.180.164.67`)**.

## R3 Isolation Guarantees
- Runs all tunnel data-plane interfaces (`evg-link-rs`) inside an isolated network namespace `evg-link-bench` (`10.203.200.2/30` on HSVDS, `10.203.200.1/30` on Estonia).
- Sets `tcp_congestion_control=bbr` and `default_qdisc=fq` **only inside `evg-link-bench`** (no host `sysctl` changes).
- Rejects protocols `47` (`evg-gre-wan`), `253`, and `254` (`evg-aead-user`).
- Inserts comment-tagged (`"evgenium-link-rs-bench"`) `nftables` rules only for the selected test protocols in HSVDS `inet firewall input`, and cleans them up in `down` / `trap EXIT`.

## Usage
```bash
# Pre-check R3 state
sudo ./bench-netns.sh snapshot --role ru

# Setup isolated namespace + nft accept for test protocols
sudo ./bench-netns.sh up --role ru --protos 142,103,140,141,143,144,145,146

# Teardown (always run in trap EXIT)
sudo ./bench-netns.sh down --role ru
```
