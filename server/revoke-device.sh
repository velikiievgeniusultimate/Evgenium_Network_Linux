#!/bin/bash
# Revocation affects IKEv2 and the mTLS diagnostic endpoint.
set -euo pipefail
umask 077
identity=${1:-}
[[ "$identity" =~ ^device-[a-f0-9]{24}$ ]] || { echo 'Expected device-<24 hex digits>' >&2; exit 1; }
pki=/root/evgenium-ikev2-pki
exec 9>"$pki/ca.lock"
flock -x 9
mkdir -p -m 0700 /var/lib/evgenium-enrollment
openssl ca -batch -config "$pki/ca.conf" -revoke "$pki/$identity/cert.pem"
openssl ca -batch -config "$pki/ca.conf" -gencrl -out /var/lib/evgenium-enrollment/devices-permanent.pem.new
chmod 0644 /var/lib/evgenium-enrollment/devices-permanent.pem.new
mv /var/lib/evgenium-enrollment/devices-permanent.pem.new /var/lib/evgenium-enrollment/devices-permanent.pem
exec 9>&-
/usr/bin/python3 /usr/local/sbin/evgenium-token-issuer sync-access >/dev/null
# End existing sessions too: certificate checks happen during authentication.
swanctl --terminate --ike evgenium >/dev/null || true
systemctl restart evgenium-diagnostic-collector
if systemctl cat evgenium-diagnostic-direct.service >/dev/null 2>&1; then
    systemctl restart evgenium-diagnostic-direct.service
fi
echo 'Certificate revoked. Existing test VPN sessions were disconnected; unrevoked devices may reconnect.'
