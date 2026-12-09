#!/usr/bin/env bash
set -euo pipefail

# Rootless end-to-end integration test using `unshare -Urm` with isolated
# host_a <-> host_b (veth) and inner_a <-> inner_b (multi-queue TUN + SOCK_RAW).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
BIN="${1:-$REPO_ROOT/transport/evgenium-link-rs/target/release/evgenium-link-rs}"

if [[ ! -x "$BIN" ]]; then
    echo "ERROR: binary not found or not executable: $BIN" >&2
    exit 1
fi

if ! command -v unshare >/dev/null 2>&1; then
    echo "ERROR: unshare not found" >&2
    exit 1
fi

unshare -Urmn bash -s "$BIN" <<'INNER_EOF'
set -euo pipefail
BIN="$1"
TMPDIR_LOCAL="$(mktemp -d)"
cleanup() {
    pkill -P $$ >/dev/null 2>&1 || true
    rm -rf "$TMPDIR_LOCAL"
}
trap cleanup EXIT

mount -t tmpfs tmpfs /run/netns

ip netns add host_a
ip netns add host_b
ip netns add inner_a
ip netns add inner_b

ip link add veth_a type veth peer name veth_b
ip link set veth_a netns host_a
ip link set veth_b netns host_b

ip -n host_a addr add 172.31.200.1/30 dev veth_a
ip -n host_b addr add 172.31.200.2/30 dev veth_b
ip -n host_a link set lo up
ip -n host_b link set lo up
ip -n host_a link set veth_a up
ip -n host_b link set veth_b up
ip -n inner_a link set lo up
ip -n inner_b link set lo up

# Verify raw probe first
ip netns exec host_a "$BIN" probe \
    --mode server --transport raw \
    --local-ip 172.31.200.1 --peer-ip 172.31.200.2 \
    --protocols 142,103,41,143 --psk local-unshare-psk --duration-secs 4 \
    >"$TMPDIR_LOCAL/probe_srv.log" 2>&1 &
PROBE_SRV_PID=$!
sleep 0.3

ip netns exec host_b "$BIN" probe \
    --mode client --transport raw \
    --local-ip 172.31.200.2 --peer-ip 172.31.200.1 \
    --protocols 142,103,41,143 --psk local-unshare-psk --count 5 --gap-ms 2 --timeout-ms 500
wait "$PROBE_SRV_PID" || true

# Start encrypted multi-protocol raw IPv4 tunnel (with FEC k=8 on proto 143)
ip netns exec host_a "$BIN" tunnel \
    --transport raw \
    --local-ip 172.31.200.1 --peer-ip 172.31.200.2 \
    --protocols 142,103,41 --fec-proto 143 --fec-k 8 \
    --tun evg-link-rs --netns inner_a --tun-cidr 10.203.200.1/30 \
    --mtu 1440 --queues 2 --stripe per-flow --cipher aes-128-gcm \
    --psk local-unshare-psk \
    --stats-file "$TMPDIR_LOCAL/stats_a.json" \
    >"$TMPDIR_LOCAL/tun_a.log" 2>&1 &
TUN_A_PID=$!

ip netns exec host_b "$BIN" tunnel \
    --transport raw \
    --local-ip 172.31.200.2 --peer-ip 172.31.200.1 \
    --protocols 142,103,41 --fec-proto 143 --fec-k 8 \
    --tun evg-link-rs --netns inner_b --tun-cidr 10.203.200.2/30 \
    --mtu 1440 --queues 2 --stripe per-flow --cipher aes-128-gcm \
    --psk local-unshare-psk \
    --stats-file "$TMPDIR_LOCAL/stats_b.json" \
    >"$TMPDIR_LOCAL/tun_b.log" 2>&1 &
TUN_B_PID=$!

# Wait for handshake & TUN interfaces
for _ in $(seq 1 30); do
    if grep -q '"peer_ready": true' "$TMPDIR_LOCAL/stats_a.json" 2>/dev/null \
       && grep -q '"peer_ready": true' "$TMPDIR_LOCAL/stats_b.json" 2>/dev/null; then
        break
    fi
    sleep 0.2
done

echo "=== Ping inside encrypted TUN ==="
ip netns exec inner_b ping -c 3 -W 1 10.203.200.1

echo "=== TCP & UDP Bench inside encrypted TUN ==="
ip netns exec inner_a "$BIN" bench --mode server --listen 10.203.200.1:19000 \
    >"$TMPDIR_LOCAL/bench_srv.log" 2>&1 &
BENCH_SRV_PID=$!
sleep 0.2

ip netns exec inner_b "$BIN" bench --mode client --remote 10.203.200.1:19000 \
    --proto tcp --streams 4 --duration 2
ip netns exec inner_b "$BIN" bench --mode client --remote 10.203.200.1:19000 \
    --proto udp --streams 2 --rate-mbps 100 --duration 2

kill "$BENCH_SRV_PID" "$TUN_A_PID" "$TUN_B_PID" >/dev/null 2>&1 || true
wait "$TUN_A_PID" "$TUN_B_PID" >/dev/null 2>&1 || true

echo "=== Stats A ==="
cat "$TMPDIR_LOCAL/stats_a.json"
echo "=== Stats B ==="
cat "$TMPDIR_LOCAL/stats_b.json"
INNER_EOF
