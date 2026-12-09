#!/bin/bash
# Native server installation / zero-downtime upgrade. No VPN service or global firewall reload.
set -euo pipefail
base=$(cd -- "$(dirname -- "$0")" && pwd)
srv=$(cd -- "$base/.." && pwd)
[[ $EUID -eq 0 ]] || { echo 'Run as root' >&2; exit 1; }
[[ -f /usr/local/sbin/evgenium-token-issuer ]] || { echo 'Existing enrollment service required' >&2; exit 1; }
export DEBIAN_FRONTEND=noninteractive
if ! dpkg -s python3-flask python3-gunicorn python3-qrcode python3-cryptography >/dev/null 2>&1; then
  apt-get update
  apt-get install -y --no-install-recommends python3-flask python3-gunicorn python3-qrcode python3-cryptography
fi
getent passwd evg-panel >/dev/null || useradd --system --home-dir /var/lib/evgenium-panel --shell /usr/sbin/nologin evg-panel
getent group evg-panel-tunnel >/dev/null || groupadd --system evg-panel-tunnel
install -d -m 2750 -o evg-panel -g evg-panel-tunnel /var/lib/evgenium-panel-http
install -d -m 755 /opt/evgenium-panel /opt/evgenium-panel/templates /opt/evgenium-panel/static /opt/evgenium-panel/telemetry
install -d -m 700 -o evg-panel -g evg-panel /var/lib/evgenium-panel
install -d -m 700 /var/lib/evgenium-panel-broker
install -d -m 750 -o root -g evg-panel /var/lib/evgenium-telemetry /etc/evgenium-telemetry
install -d -m 750 -o root -g evg-panel /etc/evgenium-panel
install -m 644 "$base"/{app,broker,wsgi}.py /opt/evgenium-panel/
install -m 644 "$base"/templates/* /opt/evgenium-panel/templates/
install -m 644 "$base"/static/* /opt/evgenium-panel/static/
if [[ -f "$srv/billing.py" ]]; then
  install -m 644 "$srv/billing.py" /opt/evgenium-panel/billing.py
  install -m 644 "$srv/billing.py" /usr/local/sbin/billing.py
fi
if [[ -f "$srv/bandwidth_shaper.py" ]]; then
  install -m 644 "$srv/bandwidth_shaper.py" /opt/evgenium-panel/bandwidth_shaper.py
fi
if [[ -d "$srv/telemetry" ]]; then
  install -m 644 "$srv"/telemetry/*.py /opt/evgenium-panel/telemetry/
fi
python3 - <<'PY'
import hashlib,json,secrets,time,grp,os
from pathlib import Path
from cryptography.fernet import Fernet
path=Path('/etc/evgenium-panel/config.json')
if not path.exists():
 os.umask(0o077)
 bootstrap=secrets.token_urlsafe(32)
 config={'state_dir':'/var/lib/evgenium-panel','encryption_key':Fernet.generate_key().decode(),
         'allowed_hosts':['panel.velikiievgenius.com'],'https_proxy':True,
         'broker_socket':'/run/evgenium-panel-broker/admin.sock',
         'telemetry_db':'/var/lib/evgenium-telemetry/telemetry.sqlite3',
         'bootstrap_hash':hashlib.sha256(bootstrap.encode()).hexdigest(),'bootstrap_expires':int(time.time())+86400}
 path.write_text(json.dumps(config));path.chmod(0o640);os.chown(path,0,grp.getgrnam('evg-panel').gr_gid)
 Path('/root/evgenium-panel-bootstrap.txt').write_text(bootstrap+'\n')
PY
cat > /etc/systemd/system/evgenium-panel-broker.service <<'EOF'
[Unit]
Description=Evgenium restricted account administration broker
After=evgenium-enrollment.service strongswan.service
[Service]
ExecStart=/usr/bin/python3 /opt/evgenium-panel/broker.py
RuntimeDirectory=evgenium-panel-broker
RuntimeDirectoryMode=0750
UMask=0077
Restart=on-failure
RestartSec=3
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/evgenium-enrollment /var/lib/evgenium-panel-broker
RestrictAddressFamilies=AF_UNIX AF_NETLINK
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
MemoryMax=128M
CPUQuota=25%
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/evgenium-telemetry.service <<'EOF'
[Unit]
Description=EvgeniumVPN zero-destination privacy telemetry & shaper reconciler
After=network-online.target strongswan.service evgenium-link-rs.service evgenium-resilient-link.service
[Service]
ExecStart=/usr/bin/python3 /opt/evgenium-panel/telemetry/collector.py
RuntimeDirectory=evgenium-telemetry
RuntimeDirectoryMode=0750
UMask=0027
Restart=on-failure
RestartSec=3
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/evgenium-telemetry /var/lib/evgenium-panel-broker
RestrictAddressFamilies=AF_UNIX AF_NETLINK AF_INET AF_INET6
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
MemoryMax=128M
CPUQuota=15%
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/evgenium-panel.service <<'EOF'
[Unit]
Description=Evgenium owner web panel
After=evgenium-panel-broker.service evgenium-telemetry.service
Requires=evgenium-panel-broker.service
[Service]
User=evg-panel
Group=evg-panel
WorkingDirectory=/opt/evgenium-panel
ExecStart=/usr/bin/python3 -m gunicorn --bind 127.0.0.1:9081 --bind unix:/var/lib/evgenium-panel-http/panel.sock --umask 7 --workers 2 --threads 2 --timeout 120 --limit-request-line 4096 --limit-request-field_size 4096 wsgi:application
Environment=EVG_PANEL_CONFIG=/etc/evgenium-panel/config.json
UMask=0077
Restart=on-failure
RestartSec=3
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/evgenium-panel /var/lib/evgenium-panel-http
ReadOnlyPaths=/var/lib/evgenium-telemetry -/run/evgenium-telemetry
InaccessiblePaths=/root /var/lib/evgenium-enrollment /var/lib/evgenium-panel-broker
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
MemoryMax=256M
CPUQuota=40%
[Install]
WantedBy=multi-user.target
EOF
# The root issuer owns CA operations; the unprivileged web app never gains CA access.
install -d -m 755 /etc/systemd/system/evgenium-enrollment.service.d
enroll_dropin=/etc/systemd/system/evgenium-enrollment.service.d/panel-revocation.conf
enroll_new=$(cat <<'EOF'
[Service]
ReadWritePaths=/etc/swanctl/x509crl
RestrictAddressFamilies=
RestrictAddressFamilies=AF_UNIX AF_NETLINK
EOF
)
need_enroll_restart=0
if [[ ! -f "$enroll_dropin" ]] || [[ "$(cat "$enroll_dropin")" != "$enroll_new" ]]; then
  printf '%s\n' "$enroll_new" > "$enroll_dropin"
  need_enroll_restart=1
fi
systemctl daemon-reload
if [[ $need_enroll_restart -eq 1 ]] || ! systemctl is-active --quiet evgenium-enrollment; then
  systemctl restart evgenium-enrollment
fi
systemctl enable --now evgenium-panel-broker.service evgenium-telemetry.service evgenium-panel.service
cat > /etc/systemd/system/evgenium-billing-sync.service <<'EOF'
[Unit]
Description=EvgeniumVPN periodic billing access reconciler
After=evgenium-enrollment.service strongswan.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/sbin/evgenium-token-issuer sync-access
UMask=0077
NoNewPrivileges=yes
ProtectSystem=strict
PrivateTmp=yes
ReadWritePaths=/var/lib/evgenium-enrollment /etc/swanctl/x509crl /root/evgenium-ikev2-pki
RestrictAddressFamilies=AF_UNIX AF_NETLINK
AmbientCapabilities=CAP_NET_ADMIN
CapabilityBoundingSet=CAP_NET_ADMIN
EOF
cat > /etc/systemd/system/evgenium-billing-sync.timer <<'EOF'
[Unit]
Description=EvgeniumVPN periodic billing access sync (60s)
[Timer]
OnBootSec=60
OnUnitInactiveSec=60
AccuracySec=5s
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now evgenium-billing-sync.timer
# Subsequent installation updates only these dedicated services without touching VPN tunnels.
systemctl restart evgenium-panel-broker.service evgenium-telemetry.service evgenium-panel.service
systemctl is-active --quiet evgenium-panel-broker evgenium-telemetry evgenium-panel
echo 'Panel installed on loopback 127.0.0.1:9081; bootstrap is root-only.'
