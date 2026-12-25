#!/usr/bin/env python3
"""Narrow Unix RPC for account administration; never reads the CA private key."""
import argparse
import hashlib
import hmac
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import pwd
import re
import secrets
import socket
import socketserver
import struct
import sys
import subprocess
import threading
import time
import unicodedata
from cryptography.fernet import Fernet

_PANEL_DIR = Path(__file__).resolve().parent
for _cand in (_PANEL_DIR, _PANEL_DIR.parent):
    if (_cand / 'bandwidth_shaper.py').exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
    if (_cand / 'telemetry').is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
    if (_cand / 'billing.py').exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import billing
from bandwidth_shaper import BandwidthShaper
from telemetry.privacy import sanitize_client_session


def atomic_json(path, data):
    temporary = path.with_suffix('.new')
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(data, stream, ensure_ascii=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def name_key(name):
    if not isinstance(name, str):
        raise ValueError('invalid_name')
    name = unicodedata.normalize('NFKC', name).strip()
    if not 1 <= len(name) <= 80 or any(unicodedata.category(c).startswith('C') for c in name):
        raise ValueError('invalid_name')
    return name, ' '.join(name.casefold().split())


def load_issuer(path):
    loader = importlib.machinery.SourceFileLoader('existing_issuer', str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Accounts:
    def __init__(self, issuer, vault, shaper=None):
        self.issuer = issuer
        self.vault = Path(vault)
        self.vault.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.shaper = shaper or BandwidthShaper(limits_path=self.vault / 'limits.json')
        self._op_lock = threading.RLock()
        key = self.vault / 'vault.key'
        try:
            fd = os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(Fernet.generate_key())
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError:
            pass
        self.cipher = Fernet(key.read_bytes())

    def tokens(self):
        try:
            return json.loads((self.vault / 'tokens.json').read_text())
        except FileNotFoundError:
            return {}

    def issue(self, name):
        name, key = name_key(name)
        with self._op_lock:
            with self.issuer.locked():
                data = self.issuer.accounts()
                if any(not a.get('deleted') and name_key(a['name'])[1] == key for a in data.values()):
                    raise ValueError('person_exists')
                token = 'EVN1-' + secrets.token_urlsafe(32)
                account_id = secrets.token_hex(12)
                vault = self.tokens()
                vault[account_id] = self.cipher.encrypt(token.encode()).decode()
                # Save the encrypted secret first. A crash can leave only an unreferenced vault entry.
                atomic_json(self.vault / 'tokens.json', vault)
                data[account_id] = {
                    'name': name,
                    'token_hash': hashlib.sha256(token.encode()).hexdigest(),
                    'enabled': True,
                    'created': int(time.time()),
                    'devices': {},
                }
                atomic_json(self.issuer.ROOT / 'accounts.json', data)
                return {'id': account_id}

    def token(self, account_id, existing=None):
        if not isinstance(account_id, str) or not re.fullmatch('[a-f0-9]{24}', account_id):
            raise ValueError('invalid_account')
        with self._op_lock:
            with self.issuer.locked():
                account = self.issuer.accounts().get(account_id)
                if not account or account.get('deleted') or account.get('delete_pending'):
                    raise ValueError('account_missing')
                vault = self.tokens()
                if existing is not None:
                    if not isinstance(existing, str) or not re.fullmatch(self.issuer.TOKEN_PATTERN, existing):
                        raise ValueError('token_mismatch')
                    if not hmac.compare_digest(account['token_hash'], hashlib.sha256(existing.encode()).hexdigest()):
                        raise ValueError('token_mismatch')
                    vault[account_id] = self.cipher.encrypt(existing.encode()).decode()
                    atomic_json(self.vault / 'tokens.json', vault)
                    return {'saved': True}
                if account_id not in vault:
                    raise ValueError('legacy_token_unavailable')
                token = self.cipher.decrypt(vault[account_id].encode()).decode()
                if not hmac.compare_digest(account['token_hash'], hashlib.sha256(token.encode()).hexdigest()):
                    raise ValueError('token_changed_outside_panel')
                return {'token': token}

    def rename(self, account_id, name, device=None):
        if not isinstance(account_id, str) or not re.fullmatch('[a-f0-9]{24}', account_id):
            raise ValueError('invalid_account')
        with self._op_lock:
            with self.issuer.locked():
                data = self.issuer.accounts()
                account = data.get(account_id)
                if not account or account.get('deleted') or account.get('delete_pending'):
                    raise ValueError('account_missing')
                if device is None:
                    name, key = name_key(name)
                    if any(i != account_id and not a.get('deleted') and name_key(a['name'])[1] == key for i, a in data.items()):
                        raise ValueError('person_exists')
                    account['name'] = name
                else:
                    if not isinstance(device, str) or not re.fullmatch('[a-f0-9]{32}', device) or device not in account.get('devices', {}):
                        raise ValueError('device_missing')
                    name = self.issuer.normalize_device_name(name)
                    self.issuer.ensure_device_names(account)[device]['name'] = name
                atomic_json(self.issuer.ROOT / 'accounts.json', data)
                return {'name': name}

    def delete(self, account_id):
        if not isinstance(account_id, str) or not re.fullmatch('[a-f0-9]{24}', account_id):
            raise ValueError('invalid_account')
        with self._op_lock:
            try:
                with socket.socket(socket.AF_UNIX) as client:
                    client.settimeout(90)
                    client.connect(str(self.issuer.SOCKET))
                    client.sendall(json.dumps({'operation': 'admin-delete-account', 'id': account_id}).encode() + b'\n')
                    with client.makefile('rb') as reader:
                        raw = reader.readline(4097)
                if len(raw) > 4096 or not raw.endswith(b'\n') or not json.loads(raw).get('ok'):
                    raise ValueError('delete_incomplete')
            except (OSError, ValueError):
                raise ValueError('delete_incomplete') from None
            with self.issuer.locked():
                data = self.issuer.accounts()
                account = data.get(account_id)
                if not account or not account.get('deleted'):
                    raise ValueError('delete_incomplete')
                vault = self.tokens()
                vault.pop(account_id, None)
                atomic_json(self.vault / 'tokens.json', vault)
                self.shaper.clear_limit(account_id)
                try:
                    self.shaper.reconcile(self._shaper_accounts(data), connections().get('items', []))
                except Exception:
                    pass
            return {'deleted': True}

    def revoke_device(self, account_id, device):
        if not isinstance(account_id, str) or not re.fullmatch('[a-f0-9]{24}', account_id):
            raise ValueError('invalid_account')
        if not isinstance(device, str) or not re.fullmatch('[a-f0-9]{32}', device):
            raise ValueError('device_missing')
        with self._op_lock:
            try:
                with socket.socket(socket.AF_UNIX) as client:
                    client.settimeout(90)
                    client.connect(str(self.issuer.SOCKET))
                    client.sendall(json.dumps({'operation': 'admin-revoke-device', 'id': account_id, 'device': device}).encode() + b'\n')
                    with client.makefile('rb') as reader:
                        raw = reader.readline(4097)
                if len(raw) > 4096 or not raw.endswith(b'\n') or not json.loads(raw).get('ok'):
                    raise ValueError('revoke_incomplete')
            except (OSError, ValueError):
                raise ValueError('revoke_incomplete') from None
            with self.issuer.locked():
                data = self.issuer.accounts()
                account = data.get(account_id, {})
                record = account.get('devices', {}).get(device, {})
                if not record.get('revoked') or record.get('revoke_pending'):
                    raise ValueError('revoke_incomplete')
                self.shaper.clear_limit(account_id, device_id=device)
                try:
                    self.shaper.reconcile(self._shaper_accounts(data), connections().get('items', []))
                except Exception:
                    pass
            return {'revoked': True}

    def get_limits(self):
        with self._op_lock:
            return self.shaper.load_limits()

    def set_limit(self, account_id, download_mbps=None, upload_mbps=None, device=None, unlimited=False):
        if not isinstance(account_id, str) or not re.fullmatch('[a-f0-9]{24}', account_id):
            raise ValueError('invalid_account')
        with self._op_lock:
            with self.issuer.locked():
                data = self.issuer.accounts()
                account = data.get(account_id)
                if not account or account.get('deleted') or account.get('delete_pending'):
                    raise ValueError('account_missing')
                if device is not None:
                    if not isinstance(device, str) or not re.fullmatch('[a-f0-9]{32}', device) or device not in account.get('devices', {}):
                        raise ValueError('device_missing')
                    dev = account['devices'][device]
                    if dev.get('disabled') or dev.get('revoke_pending'):
                        raise ValueError('device_missing')
                limits = self.shaper.set_limit(
                    account_id,
                    download_mbps=download_mbps,
                    upload_mbps=upload_mbps,
                    device_id=device,
                    unlimited=bool(unlimited),
                )
                reconcile_status = self.shaper.reconcile(self._shaper_accounts(data), connections().get('items', []))
                return {'limits': limits, 'shaper': reconcile_status}

    def clear_limit(self, account_id, device=None):
        if not isinstance(account_id, str) or not re.fullmatch('[a-f0-9]{24}', account_id):
            raise ValueError('invalid_account')
        with self._op_lock:
            with self.issuer.locked():
                data = self.issuer.accounts()
                if device is not None and (not isinstance(device, str) or not re.fullmatch('[a-f0-9]{32}', device)):
                    raise ValueError('device_missing')
                limits = self.shaper.clear_limit(account_id, device_id=device)
                reconcile_status = self.shaper.reconcile(self._shaper_accounts(data), connections().get('items', []))
                return {'limits': limits, 'shaper': reconcile_status}

    def billing_path(self):
        return self.issuer.ROOT / 'billing.json'

    def _shaper_accounts(self, data, bdoc=None):
        if bdoc is None:
            bdoc = billing.load_billing(self.billing_path())
        filtered = {}
        for aid, acc in data.items():
            if billing.evaluate_account(bdoc, aid)['vpn_allowed']:
                filtered[aid] = acc
            else:
                copy_acc = dict(acc)
                copy_acc['enabled'] = False
                filtered[aid] = copy_acc
        return filtered

    def _validate_account_id(self, account_id):
        if not isinstance(account_id, str) or not re.fullmatch('[a-f0-9]{24}', account_id):
            raise ValueError('invalid_account')

    def _require_active_account(self, data, account_id):
        account = data.get(account_id)
        if not account or account.get('deleted') or account.get('delete_pending'):
            raise ValueError('account_missing')
        return account

    def _reconcile_access(self, account_id=None):
        with self._op_lock:
            sock_path = getattr(self.issuer, 'SOCKET', None)
            if sock_path and Path(sock_path).exists():
                try:
                    with socket.socket(socket.AF_UNIX) as client:
                        client.settimeout(30)
                        client.connect(str(sock_path))
                        client.sendall(json.dumps({'operation': 'admin-reconcile-access', 'id': account_id}).encode() + b'\n')
                        with client.makefile('rb') as reader:
                            raw = reader.readline(4097)
                    if len(raw) > 4096 or not raw.endswith(b'\n') or not json.loads(raw).get('ok'):
                        raise ValueError('reconcile_failed')
                except (OSError, ValueError):
                    raise ValueError('reconcile_failed') from None
            with self.issuer.locked():
                data = self.issuer.accounts()
                bdoc = billing.load_billing(self.billing_path())
                try:
                    self.shaper.reconcile(self._shaper_accounts(data, bdoc), connections().get('items', []))
                except Exception:
                    pass

    def _mutate_billing(self, account_id, fn, reconcile=True):
        self._validate_account_id(account_id)
        with self._op_lock:
            with self.issuer.locked():
                data = self.issuer.accounts()
                self._require_active_account(data, account_id)
                bdoc = billing.load_billing(self.billing_path())
                state = fn(bdoc)
                billing.save_billing(self.billing_path(), bdoc)
            if reconcile:
                self._reconcile_access(account_id)
            return {'id': account_id, 'billing': state}

    def billing_access(self, account_id, enabled):
        return self._mutate_billing(account_id, lambda bdoc: billing.set_manual_access(bdoc, account_id, enabled), reconcile=True)

    def billing_set_tariff(self, account_id, tariff):
        return self._mutate_billing(account_id, lambda bdoc: billing.set_tariff(bdoc, account_id, tariff), reconcile=True)

    def billing_start_standard(self, account_id):
        return self._mutate_billing(account_id, lambda bdoc: billing.start_standard(bdoc, account_id), reconcile=True)

    def billing_mark_paid(self, account_id):
        return self._mutate_billing(account_id, lambda bdoc: billing.mark_paid(bdoc, account_id), reconcile=True)

    def billing_calendar_toggle(self, account_id, date_str, state=None):
        return self._mutate_billing(
            account_id,
            lambda bdoc: billing.toggle_day(bdoc, account_id, date_str, state=state),
            reconcile=True,
        )

    def billing_calendar_add_days(self, account_id, days=1):
        return self._mutate_billing(
            account_id,
            lambda bdoc: billing.add_days(bdoc, account_id, days=days),
            reconcile=True,
        )

    def billing_calendar_add_month(self, account_id):
        return self._mutate_billing(account_id, lambda bdoc: billing.add_month(bdoc, account_id), reconcile=True)

    def billing_calendar_view(self, account_id, month_str=None):
        self._validate_account_id(account_id)
        with self._op_lock:
            with self.issuer.locked():
                data = self.issuer.accounts()
                self._require_active_account(data, account_id)
                bdoc = billing.load_billing(self.billing_path())
                state = billing.evaluate_account(bdoc, account_id, month=month_str or None)
            return {'id': account_id, 'billing': state}

    def listing(self):
        with self._op_lock:
            with self.issuer.locked():
                data = self.issuer.accounts()
                vault = self.tokens()
                bdoc = billing.load_billing(self.billing_path())
                before = json.dumps(data, sort_keys=True)
                for a in data.values():
                    self.issuer.ensure_device_names(a)
                if json.dumps(data, sort_keys=True) != before:
                    atomic_json(self.issuer.ROOT / 'accounts.json', data)
                return [
                    {
                        'id': key,
                        'name': a['name'],
                        'enabled': bool(a.get('enabled')),
                        'created': a.get('created'),
                        'token_hint': a['token_hash'][:8],
                        'token_available': key in vault,
                        'delete_pending': bool(a.get('delete_pending')),
                        'billing': billing.evaluate_account(bdoc, key),
                        'devices': [
                            {
                                'id': device,
                                'identity': d['identity'],
                                'name': a['device_names'][device]['name'],
                                'number': a['device_names'][device]['number'],
                                'enrolled': d.get('enrolled'),
                                'disabled': bool(d.get('disabled')),
                                'type': d.get('type', 'ikev2'),
                                'address': d.get('address'),
                                'revoke_pending': bool(d.get('revoke_pending')),
                                'enroll_pending': bool(d.get('enroll_pending')),
                            }
                            for device, d in a.get('devices', {}).items()
                        ],
                    }
                    for key, a in data.items()
                    if not a.get('deleted')
                ]


def text(value):
    return value.decode('utf-8', 'replace') if isinstance(value, bytes) else str(value)


def parse_connections(raw):
    """Parse `swanctl --list-sas --raw` without storing or returning client WAN `remote-host`."""
    out = []
    for event in raw.split('list-sa event ')[1:]:
        def field(key, default=''):
            match = re.search(r'(?<![\w-])' + re.escape(key) + r'=([^\s{}]+)', event)
            return match[1] if match else default

        identity = field('remote-id')
        if not identity:
            continue
        vips = re.search(r'remote-vips=\[([^]]*)\]', event)
        child_bytes = lambda key: sum(int(n) for n in re.findall(r'(?<![\w-])' + key + r'=(\d+)', event))
        out.append(sanitize_client_session({
            'identity': identity,
            'state': field('state', 'unknown'),
            'virtual_ips': vips[1].split() if vips else [],
            'connected_seconds': int(field('established', '0')),
            'children': [{'bytes_in': child_bytes('bytes-in'), 'bytes_out': child_bytes('bytes-out')}],
            'type': 'ikev2',
        }))
    return out


def connections():
    """Read the installed strongSwan client; unavailable means unknown, not offline."""
    try:
        result = subprocess.run(['swanctl', '--list-sas', '--raw'], capture_output=True, text=True, timeout=4)
        if result.returncode or len(result.stdout) > 4 * 1024 * 1024:
            raise ValueError('vici_unavailable')
        return {'available': True, 'items': parse_connections(result.stdout), 'sampled_at': int(time.time())}
    except Exception:
        return {'available': False, 'items': [], 'sampled_at': int(time.time())}


def all_connections(issuer):
    ike = connections()
    wg = issuer.wireguard.connections()
    return {
        'available': ike['available'] and wg['available'],
        'sources': {'ikev2': ike['available'], 'wireguard': wg['available']},
        'items': ike['items'] + wg['items'],
        'sampled_at': int(time.time()),
    }


def last_record(path, keys):
    try:
        with Path(path).open('rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 65536))
            lines = f.read().splitlines()
        for line in reversed(lines):
            try:
                row = json.loads(line)
                if 'utc' in row:
                    return {k: row[k] for k in keys if k in row}
            except (ValueError, UnicodeError):
                continue
    except OSError:
        pass
    return None


def health():
    states = {}
    units = (
        'strongswan',
        'evgenium-enrollment',
        'evgenium-relay',
        'evgenium-link',
        'evgenium-link-rs',
        'evgenium-resilient-link',
        'evgenium-tunnel-rs-hsvds',
        'evgenium-wireguard-ingress',
        'evgenium-connect-front',
        'evgenium-panel-tunnel',
        'evgenium-telemetry',
        'evgenium-home-bridge',
        'evgenium-link-home',
        'evgenium-link-xhttp-cf',
        'evgenium-direct-gre',
    )
    for unit in units:
        try:
            r = subprocess.run(['systemctl', 'is-active', unit], capture_output=True, text=True, timeout=2)
            states[unit] = r.stdout.strip() or 'unknown'
        except subprocess.TimeoutExpired:
            states[unit] = 'unknown'
    memory = {line.split(':')[0]: int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()}
    return {
        'sampled_at': int(time.time()),
        'services': states,
        'load_average': list(os.getloadavg()),
        'memory_available_mib': round(memory['MemAvailable'] / 1024),
        'resource_hold': Path('/var/lib/evgenium-link/resource-hold').exists(),
        'link': last_record(
            '/var/log/evgenium-link/health.jsonl',
            ('utc', 'inner_ok', 'local_ok', 'mode', 'last_egress_ok', 'egress_age_s', 'handshake_age_s', 'action', 'action_ok'),
        ),
    }


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(15)
        uid = struct.unpack('3i', self.connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
        if uid != self.server.allowed_uid:
            return
        try:
            raw = self.rfile.readline(4097)
            if len(raw) > 4096 or not raw.endswith(b'\n'):
                raise ValueError('request_size')
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError('invalid_request')
            op = data.get('op')
            accounts = self.server.accounts
            if op == 'snapshot':
                conns = all_connections(accounts.issuer)
                health_info = health()
                ike_items = [s for s in conns.get('items', []) if s.get('type') != 'wireguard']
                wg_items = [s for s in conns.get('items', []) if s.get('type') == 'wireguard']
                with accounts._op_lock:
                    with accounts.issuer.locked():
                        acc_map = accounts.issuer.accounts()
                        bdoc = billing.load_billing(accounts.billing_path())
                    listed = accounts.listing()
                    limits = accounts.get_limits()
                    shaper_policy = accounts.shaper.policy_summary(
                        accounts._shaper_accounts(acc_map, bdoc), ike_items, wg_sessions=wg_items,
                    )
                result = {
                    'accounts': listed,
                    'connections': conns,
                    'health': health_info,
                    'limits': limits,
                    'shaper_policy': shaper_policy,
                }
            elif op == 'issue':
                result = accounts.issue(data.get('name'))
            elif op == 'reveal':
                result = accounts.token(data.get('id'))
            elif op == 'import':
                result = accounts.token(data.get('id'), data.get('token', ''))
            elif op == 'rename':
                result = accounts.rename(data.get('id'), data.get('name'))
            elif op == 'rename-device':
                result = accounts.rename(data.get('id'), data.get('name'), data.get('device', ''))
            elif op == 'revoke-device':
                result = accounts.revoke_device(data.get('id'), data.get('device'))
            elif op == 'delete':
                result = accounts.delete(data.get('id'))
            elif op == 'get-limits':
                result = accounts.get_limits()
            elif op == 'set-limit':
                result = accounts.set_limit(
                    data.get('id'),
                    download_mbps=data.get('download_mbps'),
                    upload_mbps=data.get('upload_mbps'),
                    device=data.get('device'),
                    unlimited=bool(data.get('unlimited') is True or data.get('mode') == 'unlimited'),
                )
            elif op == 'clear-limit':
                result = accounts.clear_limit(data.get('id'), device=data.get('device'))
            elif op == 'billing-toggle-access':
                result = accounts.billing_access(data.get('id'), data.get('enabled'))
            elif op == 'billing-set-tariff':
                result = accounts.billing_set_tariff(data.get('id'), data.get('tariff'))
            elif op == 'billing-start-standard':
                result = accounts.billing_start_standard(data.get('id'))
            elif op == 'billing-mark-paid':
                result = accounts.billing_mark_paid(data.get('id'))
            elif op == 'billing-calendar-toggle':
                result = accounts.billing_calendar_toggle(data.get('id'), data.get('date'), data.get('state'))
            elif op == 'billing-calendar-add-days':
                result = accounts.billing_calendar_add_days(data.get('id'), data.get('days', 1))
            elif op == 'billing-calendar-add-month':
                result = accounts.billing_calendar_add_month(data.get('id'))
            elif op == 'billing-calendar':
                result = accounts.billing_calendar_view(data.get('id'), data.get('month'))
            else:
                raise ValueError('operation_not_allowed')
            response = {'ok': True, 'data': result}
        except billing.BillingCorruptError:
            response = {'ok': False, 'error': 'billing_corrupt'}
        except ValueError as error:
            allowed = {
                'revoke_incomplete', 'invalid_name', 'invalid_device_name', 'device_missing',
                'delete_incomplete', 'person_exists', 'invalid_account', 'account_missing',
                'token_mismatch', 'legacy_token_unavailable', 'token_changed_outside_panel',
                'operation_not_allowed', 'request_size', 'invalid_speed_limit',
                'invalid_date', 'invalid_tariff', 'invalid_days', 'invalid_month',
                'billing_not_standard', 'reconcile_failed', 'billing_corrupt',
            }
            response = {'ok': False, 'error': str(error) if str(error) in allowed else 'invalid_request'}
        except Exception:
            response = {'ok': False, 'error': 'broker_unavailable'}
        self.wfile.write(json.dumps(response, separators=(',', ':')).encode() + b'\n')


class ThreadingBrokerServer(socketserver.ThreadingUnixStreamServer):
    request_queue_size = 32
    daemon_threads = True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--socket', default='/run/evgenium-panel-broker/admin.sock')
    parser.add_argument('--issuer', default='/usr/local/sbin/evgenium-token-issuer')
    parser.add_argument('--vault', default='/var/lib/evgenium-panel-broker')
    parser.add_argument('--user', default='evg-panel')
    args = parser.parse_args()
    os.umask(0o077)
    user = pwd.getpwnam(args.user)
    path = Path(args.socket)
    path.parent.mkdir(mode=0o750, exist_ok=True)
    os.chown(path.parent, 0, user.pw_gid)
    path.unlink(missing_ok=True)
    with ThreadingBrokerServer(str(path), Handler) as server:
        server.allowed_uid = user.pw_uid
        server.accounts = Accounts(load_issuer(args.issuer), args.vault)
        os.chown(path, 0, user.pw_gid)
        path.chmod(0o660)
        server.serve_forever()


if __name__ == '__main__':
    main()
