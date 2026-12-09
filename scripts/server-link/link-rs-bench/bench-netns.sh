#!/usr/bin/env bash
set -euo pipefail

# Isolated R3-safe benchmark namespace & firewall wrapper for evgenium-link-rs.
# NEVER touches active evg-gre-wan (proto 47), evg-ru-wg, evgenium-link-cf-*,
# strongswan, evg-clients, or evg-aead-user (proto 253/254).

NS="evg-link-bench"
TUN_IF="evg-link-rs"
HSVDS_IP="195.209.211.163"
EE_IP="38.180.164.67"
HSVDS_TUN_CIDR="10.203.200.2/30"
EE_TUN_CIDR="10.203.200.1/30"
NFT_COMMENT="evgenium-link-rs-bench"
EE_TABLE="evg_link_rs_bench"
RESERVED_PROTOS=(47 253 254)

usage() {
    cat <<'EOF'
Usage:
  bench-netns.sh up       --role <ru|ee> [--protos <comma-list>]
  bench-netns.sh down     --role <ru|ee>
  bench-netns.sh snapshot --role <ru|ee>
EOF
}

validate_protos() {
    local csv=$1
    if [[ -z "${csv//[, ]/}" ]]; then
        echo "ERROR: --protos must not be empty" >&2
        exit 2
    fi
    IFS=',' read -ra items <<< "$csv"
    if (( ${#items[@]} == 0 )); then
        echo "ERROR: --protos must not be empty" >&2
        exit 2
    fi
    for p in "${items[@]}"; do
        p="${p// /}"
        if [[ ! "$p" =~ ^[0-9]+$ ]] || (( p < 1 || p > 255 )); then
            echo "ERROR: invalid IPv4 protocol number '$p'" >&2
            exit 2
        fi
        for r in "${RESERVED_PROTOS[@]}"; do
            if (( p == r )); then
                echo "ERROR: refusing R3-reserved protocol $p (47/253/254)" >&2
                exit 2
            fi
        done
    done
}

delete_ru_nft_rules() {
    local handle
    while read -r handle; do
        if [[ "$handle" =~ ^[0-9]+$ ]]; then
            nft delete rule inet firewall input handle "$handle" || true
        fi
    done < <(nft -a list chain inet firewall input 2>/dev/null | awk -v tag="\"$NFT_COMMENT\"" 'index($0, tag) {print $NF}')
}

cmd_down() {
    local role=$1
    pkill -f "[e]vgenium-link-rs.*--netns $NS" >/dev/null 2>&1 || true
    pkill -f "[e]vgenium-link-rs.*bench --mode server --listen 10\.203\.200\." >/dev/null 2>&1 || true
    if ip netns list 2>/dev/null | grep -qw "$NS"; then
        ip -n "$NS" link del "$TUN_IF" >/dev/null 2>&1 || true
        ip netns del "$NS" >/dev/null 2>&1 || true
    fi
    if [[ "$role" == "ru" ]]; then
        delete_ru_nft_rules
    else
        nft delete table inet "$EE_TABLE" >/dev/null 2>&1 || true
    fi
}

cmd_up() {
    local role=$1
    local protos=$2
    validate_protos "$protos"
    cmd_down "$role"

    ip netns add "$NS"
    ip -n "$NS" link set lo up
    ip netns exec "$NS" sysctl -qw net.ipv4.tcp_congestion_control=bbr 2>/dev/null || true
    ip netns exec "$NS" sysctl -qw net.core.default_qdisc=fq 2>/dev/null || true

    if [[ "$role" == "ru" ]]; then
        local nft_set
        nft_set=$(echo "$protos" | sed 's/,/, /g')
        nft insert rule inet firewall input iifname "enp3s0" ip saddr "$EE_IP" ip daddr "$HSVDS_IP" \
            ip protocol "{ $nft_set }" counter accept comment "\"$NFT_COMMENT\""
        echo "UP role=ru ns=$NS tun_cidr=$HSVDS_TUN_CIDR nft_protos={$nft_set}"
    else
        nft -f - <<EOF
table inet $EE_TABLE {
    chain input {
        type filter hook input priority -12; policy accept;
        iifname "$TUN_IF" accept comment "$NFT_COMMENT"
    }
}
EOF
        echo "UP role=ee ns=$NS tun_cidr=$EE_TUN_CIDR"
    fi
}

cmd_snapshot() {
    local role=$1
    echo "=== R3 HEALTH SNAPSHOT role=$role utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
    echo "netns: $(ip netns list | tr '\n' ';')"
    if [[ "$role" == "ru" ]]; then
        ip -s link show dev evg-gre-wan 2>/dev/null | head -n 6 || true
        echo "wg_peers: $(wg show evg-clients peers 2>/dev/null | wc -l)"
        echo "ike_sas: $(swanctl --list-sas 2>/dev/null | grep -c ESTABLISHED || true)"
        echo "evg_aead_user: $(systemctl is-active evg-aead-user 2>/dev/null || true)"
        echo "resilient_state: $(cat /var/lib/evgenium-link/resilient-health-state.json 2>/dev/null || true)"
        echo "bench_nft_rules: $(nft -a list chain inet firewall input 2>/dev/null | grep -c "$NFT_COMMENT" || true)"
        echo "firewall_input_hash: $(nft -s list chain inet firewall input 2>/dev/null | sha256sum | awk '{print $1}')"
    else
        ip -s link show dev evg-gre-wan 2>/dev/null | head -n 6 || true
        ip -s link show dev evg-ru-wg 2>/dev/null | head -n 6 || true
        echo "evg_direct_services: $(systemctl is-active evgenium-direct-ike evgenium-direct-tls evgenium-direct-evgt evgenium-direct-evgt-rs 2>/dev/null | tr '\n' ' ')"
        echo "evg_aead_user: $(systemctl is-active evg-aead-user 2>/dev/null || true)"
        echo "bench_nft_table_present: $(nft list table inet "$EE_TABLE" >/dev/null 2>&1 && echo yes || echo no)"
    fi
}

if (( $# < 1 )); then
    usage
    exit 1
fi

ACTION=$1
shift
ROLE=""
PROTOS="142,103,140,141,143,144,145,146"

while (( $# > 0 )); do
    case "$1" in
        --role) ROLE="$2"; shift 2 ;;
        --protos) PROTOS="$2"; shift 2 ;;
        *) echo "Unknown arg: $1" >&2; usage; exit 1 ;;
    esac
done

if [[ "$ROLE" != "ru" && "$ROLE" != "ee" ]]; then
    echo "ERROR: --role must be 'ru' or 'ee'" >&2
    exit 1
fi

case "$ACTION" in
    up) cmd_up "$ROLE" "$PROTOS" ;;
    down) cmd_down "$ROLE" ;;
    snapshot) cmd_snapshot "$ROLE" ;;
    *) usage; exit 1 ;;
esac
