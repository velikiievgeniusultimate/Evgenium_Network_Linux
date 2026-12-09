#!/usr/bin/env python3
"""Close only the direct ingress if revocation snapshots go stale (24 hours)."""
import hashlib
import json
import re
import ssl
import subprocess
import time
from pathlib import Path

ROOT = Path('/etc/evgenium-direct')


def call(args, data=None):
    return subprocess.run(args, input=data, text=True, capture_output=True, timeout=15)


def swan(*args):
    return call(['ip', 'netns', 'exec', 'evg-direct', 'swanctl', *args, '--uri', 'unix:///run/evgenium-direct/charon.vici'])


def wait_crl_valid(path):
    res = call(['openssl', 'crl', '-in', str(path), '-noout', '-lastupdate'])
    if res.returncode == 0 and 'lastUpdate=' in res.stdout:
        lu = ssl.cert_time_to_seconds(res.stdout.strip().removeprefix('lastUpdate='))
        now = time.time()
        if now < lu:
            time.sleep(min(2.0, max(0.0, lu - now + 0.05)))


def _crl_serials(path):
    res = call(['openssl', 'crl', '-in', str(path), '-noout', '-text'])
    if res.returncode:
        raise RuntimeError('crl_read_failed')
    return sorted({(m.lstrip('0').upper() or '0') for m in re.findall(r'Serial Number:\s*([A-Fa-f0-9]+)', res.stdout)})


def init_state(root=ROOT):
    perm_path = root / 'devices-permanent.pem'
    dev_path = root / 'devices.pem'
    last_perm_serials = None
    try:
        if perm_path.exists():
            last_perm_serials = _crl_serials(perm_path)
        elif dev_path.exists():
            last_perm_serials = _crl_serials(dev_path)
    except Exception:
        last_perm_serials = None
    return {
        'last': None,
        'last_perm_serials': last_perm_serials,
        'opened': False,
        'delayed': False,
    }


def step(ctx, root=ROOT):
    state = json.loads((root / 'revocations.json').read_text())
    age = time.time() - state['issued']
    fresh = 0 <= age < 86400
    if (age > 60) != ctx['delayed']:
        ctx['delayed'] = age > 60
        print('revocation_delivery_delayed' if ctx['delayed'] else 'revocation_delivery_recovered', flush=True)
    dev_path = root / 'devices.pem'
    digest = hashlib.sha256(dev_path.read_bytes()).hexdigest()
    if fresh and digest != ctx['last']:
        wait_crl_valid(dev_path)
        result = swan('--load-creds', '--noprompt', '--file', str(root / 'connection.conf'))
        if result.returncode or 'failed' in (result.stdout + result.stderr).lower():
            raise RuntimeError('crl_load_failed')
        if call(['systemctl', 'is-active', '--quiet', 'evgenium-direct-evgt-rs']).returncode == 0:
            if call(['systemctl', 'kill', '-s', 'HUP', 'evgenium-direct-evgt-rs']).returncode:
                raise RuntimeError('crl_reload_failed')
        ctx['last'] = digest
    perm_path = root / 'devices-permanent.pem'
    if fresh and perm_path.exists():
        perm_serials = _crl_serials(perm_path)
        if ctx['last_perm_serials'] is None and not perm_serials:
            ctx['last_perm_serials'] = perm_serials
        elif perm_serials != ctx['last_perm_serials']:
            wait_crl_valid(perm_path)
            for unit in ['evgenium-direct-tls', 'evgenium-direct-health', 'evgenium-direct-evgt']:
                if call(['systemctl', 'try-restart', unit]).returncode:
                    raise RuntimeError('crl_reload_failed')
            ctx['last_perm_serials'] = perm_serials
    disabled = set(state['disabled'])
    if disabled or not fresh:
        listing = swan('--list-sas', '--raw')
        if listing.returncode:
            raise RuntimeError('sessions_unavailable')
        for part in listing.stdout.split('list-sa event ')[1:]:
            header = part.split('child-sas', 1)[0]
            remote = re.search(r'(?<![\w-])remote-id=([^\s{}]+)', header)
            number = re.search(r'(?<![\w-])uniqueid=(\d+)(?=[\s}])', header)
            if number and (not fresh or remote and remote[1] in disabled):
                swan('--terminate', '--ike-id', number[1])
    if fresh != ctx['opened']:
        rules = 'flush set inet evg_direct permit\n' + ('add element inet evg_direct permit { 10.203.93.2 }\n' if fresh else '')
        if call(['nft', '-f', '-'], rules).returncode:
            raise RuntimeError('gate_failed')
        ctx['opened'] = fresh
        print('direct_ingress_ready' if fresh else 'direct_ingress_revocation_stale', flush=True)


def main():
    ctx = init_state(ROOT)
    while True:
        try:
            step(ctx, ROOT)
        except Exception as e:
            call(['nft', 'flush', 'set', 'inet', 'evg_direct', 'permit'])
            ctx['opened'] = False
            print(type(e).__name__, flush=True)
        time.sleep(2)


if __name__ == '__main__':
    main()
