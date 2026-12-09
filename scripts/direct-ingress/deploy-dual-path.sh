#!/usr/bin/env bash
# Zero-downtime R3 dual-path deployment configuration & verification helper for evgenium-tunnel-rs.
# Dedicated side-by-side endpoints (disjoint from all legacy services):
#   HSVDS   -> 195.209.211.163:24583 (metrics 127.0.0.1:24597)
#   Estonia -> 38.180.164.67:24582   (metrics 127.0.0.1:24596)
set -euo pipefail

HSVDS_HOST="195.209.211.163"
HSVDS_PORT=24583
ESTONIA_HOST="38.180.164.67"
ESTONIA_PORT=24582

echo "EvgeniumVPN Dual-Path R3 Endpoints:"
echo "  HSVDS   (evgenium-tunnel-rs-hsvds.service): ${HSVDS_HOST}:${HSVDS_PORT}"
echo "  Estonia (evgenium-direct-evgt-rs.service):  ${ESTONIA_HOST}:${ESTONIA_PORT}"
