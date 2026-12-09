#!/usr/bin/env bash
set -euo pipefail

# Idempotent helper to install/update production evgenium-link-rs units and firewall scripts on HSVDS/Estonia.
# Expects /etc/evgenium-link-rs/prod.env (0600) and /opt/evgenium-link-rs/config.json (0600) to exist.

ROLE="${1:-}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/../../.." && pwd)"
BIN_SRC="${REPO_ROOT}/transport/evgenium-link-rs/target/release/evgenium-link-rs"

if [[ "$ROLE" != "ru" && "$ROLE" != "est" ]]; then
  echo "Usage: $0 <ru|est>" >&2
  exit 2
fi

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run as root." >&2
  exit 1
fi

install -d -m 0700 /etc/evgenium-link-rs /opt/evgenium-link-rs
if [[ -f "$BIN_SRC" ]]; then
  install -o root -g root -m 0755 "$BIN_SRC" /usr/local/bin/evgenium-link-rs
fi
install -o root -g root -m 0700 "$SCRIPT_DIR/firewall.py" /opt/evgenium-link-rs/firewall.py
install -o root -g root -m 0644 "$SCRIPT_DIR/evgenium-link-rs.service" /etc/systemd/system/evgenium-link-rs.service
install -o root -g root -m 0644 "$SCRIPT_DIR/evgenium-link-rs-hold.path" /etc/systemd/system/evgenium-link-rs-hold.path
install -o root -g root -m 0644 "$SCRIPT_DIR/evgenium-link-rs-hold.service" /etc/systemd/system/evgenium-link-rs-hold.service

if [[ "$ROLE" == "ru" ]]; then
  install -d -m 0755 /etc/systemd/system/evgenium-resilient-link.service.d
  install -o root -g root -m 0644 "$SCRIPT_DIR/resilient-link.conf" /etc/systemd/system/evgenium-resilient-link.service.d/linkrs.conf
else
  install -o root -g root -m 0644 "$SCRIPT_DIR/99-evgenium-link-rs.rules" /etc/udev/rules.d/99-evgenium-link-rs.rules
  udevadm control --reload-rules || true
fi

systemctl daemon-reload
systemctl enable evgenium-link-rs.service evgenium-link-rs-hold.path
echo "Installed evgenium-link-rs for role=$ROLE (review /etc/evgenium-link-rs/prod.env and /opt/evgenium-link-rs/config.json before starting)."
