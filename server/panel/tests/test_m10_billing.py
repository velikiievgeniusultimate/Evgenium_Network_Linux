"""Comprehensive tests for M10 Panel Billing API, Broker lock safety, Shaper sync, and CSP/UI."""
from contextlib import closing
import fcntl
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from cryptography.fernet import Fernet

PANEL = Path(__file__).resolve().parents[1]
SERVER = PANEL.parent
for p in (str(PANEL), str(SERVER)):
    if p not in sys.path:
        sys.path.insert(0, p)

import app as web
import billing
import broker
from bandwidth_shaper import BandwidthShaper
from telemetry.privacy import assert_zero_destination_record


class FakeShaperRunner:
    def __init__(self):
        self.commands = []

    def run(self, argv, check=False, timeout=5):
        self.commands.append(list(argv))
        rest = list(argv)
        if len(rest) >= 4 and rest[:3] == ['ip', 'netns', 'exec']:
            rest = rest[4:]
        if rest[:3] == ['tc', 'qdisc', 'show']:
            return subprocess.CompletedProcess(argv, 0, 'qdisc htb 1: root default 9999\n', '')
        if rest[:3] == ['tc', 'class', 'show']:
            return subprocess.CompletedProcess(argv, 0, '', '')
        return subprocess.CompletedProcess(argv, 0, '', '')


class BrokerBillingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.issuer = broker.load_issuer(SERVER / 'token_issuer.py')
        self.issuer.ROOT = self.root / 'enrollment'
        self.runner = FakeShaperRunner()
        self.shaper = BandwidthShaper(self.root / 'vault/limits.json', runner=self.runner)
        self.accounts = broker.Accounts(self.issuer, self.root / 'vault', shaper=self.shaper)
        self.aid = self.accounts.issue('Alice')['id']
        with self.issuer.locked():
            data = self.issuer.accounts()
            data[self.aid]['devices']['1' * 32] = {
                'type': 'wireguard', 'identity': 'wg:abc', 'address': '10.78.0.2/32', 'enrolled': 1,
            }
            self.issuer.write_json(self.issuer.ROOT / 'accounts.json', data)

    def test_listing_defaults_to_infinite_and_reconcile_releases_lock_before_socket(self):
        items = self.accounts.listing()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['billing']['tariff'], 'infinite')
        self.assertTrue(items[0]['billing']['vpn_allowed'])

        reconcile_calls = []
        sock_path = self.root / 'issuer.sock'
        self.issuer.SOCKET = sock_path
        accounts_ref = self.accounts

        class MockIssuerHandler(socketserver.StreamRequestHandler):
            def handle(self):
                req = json.loads(self.rfile.readline(4097))
                # Verify accounts.lock is NOT held by broker when calling issuer.SOCKET!
                with accounts_ref.issuer.locked():
                    reconcile_calls.append(req)
                self.wfile.write(b'{"ok":true,"result":{"peers":0}}\n')

        srv = socketserver.UnixStreamServer(str(sock_path), MockIssuerHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        self.addCleanup(srv.shutdown)
        self.addCleanup(srv.server_close)

        res = self.accounts.billing_access(self.aid, False)
        self.assertFalse(res['billing']['access_enabled'])
        self.assertFalse(res['billing']['vpn_allowed'])
        self.assertEqual(res['billing']['status'], 'disabled_by_admin')
        self.assertEqual(len(reconcile_calls), 1)
        self.assertEqual(reconcile_calls[0]['operation'], 'admin-reconcile-access')

        # accounts.json['enabled'] MUST stay True so client /billing auth still works!
        self.assertTrue(self.issuer.accounts()[self.aid]['enabled'])
        # Shaper must have skipped suspended client's 10.78.0.2/32 without editing bandwidth_shaper.py
        cmds = [' '.join(c) for c in self.runner.commands]
        self.assertFalse(any('10.78.0.2/32' in c for c in cmds))

        # Re-enabling restores shaper target
        self.runner.commands.clear()
        res2 = self.accounts.billing_access(self.aid, True)
        self.assertTrue(res2['billing']['vpn_allowed'])
        cmds2 = [' '.join(c) for c in self.runner.commands]
        self.assertTrue(any('10.78.0.2/32' in c for c in cmds2))

    def test_handler_dispatches_all_billing_ops_and_error_allowlist(self):
        srv = type('Srv', (), {'allowed_uid': 0, 'accounts': self.accounts})()

        def rpc(payload):
            h = object.__new__(broker.Handler)
            h.server = srv
            h.connection = type('Conn', (), {
                'settimeout': lambda *a: None,
                'getsockopt': lambda *a: b'\x00' * 12,
            })()
            h.rfile = __import__('io').BytesIO(json.dumps(payload).encode() + b'\n')
            h.wfile = __import__('io').BytesIO()
            h.handle()
            return json.loads(h.wfile.getvalue())

        r1 = rpc({'op': 'billing-calendar-add-days', 'id': self.aid, 'days': 5})
        self.assertTrue(r1['ok'])
        self.assertEqual(r1['data']['billing']['tariff'], 'infinite')

        r2 = rpc({'op': 'billing-start-standard', 'id': self.aid})
        self.assertTrue(r2['ok'])
        self.assertEqual(r2['data']['billing']['tariff'], 'standard')
        self.assertEqual(r2['data']['billing']['remaining_days'], 5)

        r3 = rpc({'op': 'billing-mark-paid', 'id': self.aid})
        self.assertTrue(r3['ok'])
        self.assertGreater(r3['data']['billing']['remaining_days'], 25)

        r4 = rpc({'op': 'billing-calendar-add-month', 'id': self.aid})
        self.assertTrue(r4['ok'])
        r5 = rpc({'op': 'billing-calendar-toggle', 'id': self.aid, 'date': '2026-12-09', 'state': 'paid'})
        self.assertTrue(r5['ok'])
        r6 = rpc({'op': 'billing-calendar', 'id': self.aid, 'month': '2027-01'})
        self.assertTrue(r6['ok'])
        self.assertEqual(r6['data']['billing']['calendar']['month'], 1)

        # Error allowlist check
        bad_date = rpc({'op': 'billing-calendar-toggle', 'id': self.aid, 'date': 'not-a-date'})
        self.assertEqual(bad_date, {'ok': False, 'error': 'invalid_date'})
        bad_tariff = rpc({'op': 'billing-set-tariff', 'id': self.aid, 'tariff': 'gold'})
        self.assertEqual(bad_tariff, {'ok': False, 'error': 'invalid_tariff'})

        # Corrupt billing.json maps BillingCorruptError -> billing_corrupt
        self.accounts.billing_path().write_text('{corrupt-json')
        for op in (
            {'op': 'billing-calendar', 'id': self.aid, 'month': '2026-12'},
            {'op': 'billing-toggle-access', 'id': self.aid, 'enabled': False},
        ):
            self.assertEqual(rpc(op), {'ok': False, 'error': 'billing_corrupt'})

    def test_threading_broker_serializes_mutations_and_slow_snapshot_never_blocks_billing_or_limits(self):
        self.assertIsInstance(
            broker.ThreadingBrokerServer,
            type,
        )
        self.assertTrue(issubclass(broker.ThreadingBrokerServer, socketserver.ThreadingUnixStreamServer))
        self.assertGreaterEqual(broker.ThreadingBrokerServer.request_queue_size, 32)
        self.assertTrue(broker.ThreadingBrokerServer.daemon_threads)

        # Mock issuer.SOCKET with a ThreadingUnixStreamServer that asserts accounts.lock is released before socket RPC
        issuer_sock = self.root / 'issuer.sock'
        self.issuer.SOCKET = issuer_sock
        lock_release_ok = []
        issuer_ref = self.issuer

        class MockThreadingIssuerHandler(socketserver.StreamRequestHandler):
            def handle(self):
                _ = json.loads(self.rfile.readline(4097))
                # Non-blocking LOCK_EX on a fresh fd proves accounts.lock is NOT held by broker across issuer.SOCKET
                with (issuer_ref.ROOT / 'accounts.lock').open('a') as f:
                    try:
                        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        lock_release_ok.append(True)
                        fcntl.flock(f, fcntl.LOCK_UN)
                    except BlockingIOError:
                        lock_release_ok.append(False)
                self.wfile.write(b'{"ok":true,"result":{"peers":0}}\n')

        class MockThreadingIssuerServer(socketserver.ThreadingUnixStreamServer):
            daemon_threads = True
            request_queue_size = 32

        issuer_srv = MockThreadingIssuerServer(str(issuer_sock), MockThreadingIssuerHandler)
        issuer_thread = threading.Thread(target=issuer_srv.serve_forever, daemon=True)
        issuer_thread.start()
        self.addCleanup(issuer_srv.server_close)
        self.addCleanup(issuer_srv.shutdown)

        broker_sock = self.root / 'broker.sock'
        srv = broker.ThreadingBrokerServer(str(broker_sock), broker.Handler)
        srv.allowed_uid = os.geteuid()
        srv.accounts = self.accounts
        srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
        srv_thread.start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def call_broker(payload):
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(10)
                s.connect(str(broker_sock))
                s.sendall(json.dumps(payload).encode() + b'\n')
                line = s.makefile('rb').readline()
            return json.loads(line)

        # 1) Concurrent _mutate_billing calls serialize cleanly via _op_lock without lost updates
        dates = [f'2026-12-{day:02d}' for day in range(1, 13)]
        barrier = threading.Barrier(len(dates))
        results = []
        errors = []
        res_lock = threading.Lock()

        def mutate_worker(d_str):
            try:
                barrier.wait(timeout=5)
                resp = call_broker({'op': 'billing-calendar-toggle', 'id': self.aid, 'date': d_str, 'state': 'paid'})
                with res_lock:
                    results.append(resp)
            except Exception as exc:
                with res_lock:
                    errors.append(exc)

        threads = [threading.Thread(target=mutate_worker, args=(d,)) for d in dates]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=15)

        self.assertEqual(errors, [])
        self.assertEqual(len(results), len(dates))
        self.assertTrue(all(r.get('ok') is True for r in results), results)
        self.assertEqual(len(lock_release_ok), len(dates))
        self.assertTrue(all(lock_release_ok), lock_release_ok)
        bdoc = billing.load_billing(self.accounts.billing_path())
        custom_days = bdoc['accounts'][self.aid]['custom_days']
        for d in dates:
            self.assertEqual(custom_days.get(d), 'paid', f'lost update for {d}: {custom_days}')

        # 2) Slow snapshot() in all_connections/health must NOT block concurrent billing or limits RPCs
        snap_entered = threading.Event()
        snap_release = threading.Event()
        snap_result = {}

        def slow_all_connections(_issuer):
            snap_entered.set()
            snap_release.wait(timeout=10)
            return {'available': True, 'sources': {'ikev2': True, 'wireguard': True}, 'items': [], 'sampled_at': int(time.time())}

        fake_health = {
            'sampled_at': int(time.time()), 'services': {}, 'load_average': [0.1, 0.1, 0.1],
            'memory_available_mib': 512, 'resource_hold': False, 'link': None,
        }

        with patch.object(broker, 'all_connections', side_effect=slow_all_connections), \
                patch.object(broker, 'health', return_value=fake_health), \
                patch.object(broker, 'connections', return_value={'available': True, 'items': []}):
            snap_thread = threading.Thread(
                target=lambda: snap_result.update(call_broker({'op': 'snapshot'})),
                daemon=True,
            )
            snap_thread.start()
            self.assertTrue(snap_entered.wait(timeout=5))

            # While snapshot() is blocked in slow subprocess collection, billing & limits calls succeed immediately
            r_bill = call_broker({'op': 'billing-calendar-toggle', 'id': self.aid, 'date': '2026-12-20', 'state': 'paid'})
            r_set_lim = call_broker({'op': 'set-limit', 'id': self.aid, 'download_mbps': 25, 'upload_mbps': 25})
            r_get_lim = call_broker({'op': 'get-limits'})
            self.assertTrue(r_bill.get('ok'), r_bill)
            self.assertTrue(r_set_lim.get('ok'), r_set_lim)
            self.assertTrue(r_get_lim.get('ok'), r_get_lim)
            self.assertEqual(r_get_lim['data']['accounts'][self.aid]['download_mbps'], 25)

            # Release snapshot() and confirm it completes cleanly
            snap_release.set()
            snap_thread.join(timeout=10)
            self.assertTrue(snap_result.get('ok'), snap_result)

        # 3) Corrupt billing.json over real socket returns billing_corrupt
        self.accounts.billing_path().write_text('{broken')
        self.assertEqual(call_broker({'op': 'billing-calendar', 'id': self.aid, 'month': '2026-12'}), {'ok': False, 'error': 'billing_corrupt'})


class PanelBillingApiAndUiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bootstrap = 'a' * 43
        self.key = Fernet.generate_key().decode()
        self.calls = []
        self.aid = 'a' * 24

        def rpc(data):
            self.calls.append(data)
            bdoc = {'schema': 1, 'accounts': {}}
            sample = billing.evaluate_account(bdoc, self.aid)
            if data['op'] == 'snapshot':
                return {'ok': True, 'data': {
                    'accounts': [{'id': self.aid, 'name': 'Test', 'enabled': True, 'billing': sample, 'devices': []}],
                    'connections': {'available': True, 'items': []},
                    'health': {'sampled_at': int(time.time()), 'services': {}, 'load_average': [0.1, 0.1, 0.1], 'memory_available_mib': 512},
                    'limits': {'accounts': {}, 'devices': {}},
                }}
            return {'ok': True, 'data': {'id': self.aid, 'billing': sample}}

        self.config = {
            'state_dir': str(self.root),
            'encryption_key': self.key,
            'allowed_hosts': ['localhost'],
            'https_proxy': True,
            'bootstrap_hash': web.hashlib.sha256(self.bootstrap.encode()).hexdigest(),
            'bootstrap_expires': time.time() + 3600,
        }
        self.app = web.create_app(self.config, rpc)
        self.client = self.app.test_client()
        self.csrf = self.client.get('/api/session', base_url='https://localhost').json['csrf']

    def post(self, path, data):
        resp = self.client.post(path, json=data, base_url='https://localhost', headers={'X-CSRF-Token': self.csrf})
        if resp.is_json and resp.json.get('csrf'):
            self.csrf = resp.json['csrf']
        return resp

    def login_owner(self):
        self.assertEqual(self.post('/api/setup/start', {'bootstrap': self.bootstrap}).status_code, 200)
        with closing(sqlite3.connect(self.root / 'panel.sqlite3')) as c:
            enc = c.execute("SELECT secret FROM sessions WHERE kind='setup'").fetchone()[0]
        secret = Fernet(self.key.encode()).decrypt(enc.encode()).decode()
        step = int(time.time()) // 30
        self.assertEqual(self.post('/api/setup/finish', {'password': 'long secure test password', 'code': web.totp(secret, step)}).status_code, 200)

    def test_billing_routes_require_owner_csrf_and_pass_zero_destination(self):
        self.assertEqual(self.post(f'/api/billing/{self.aid}/access', {'enabled': False}).status_code, 401)
        self.assertEqual(self.client.get(f'/api/billing/{self.aid}/calendar?month=2026-12', base_url='https://localhost').status_code, 401)
        self.assertEqual(self.calls, [])

        self.login_owner()
        # Missing CSRF rejected
        self.assertEqual(self.client.post(f'/api/billing/{self.aid}/access', json={'enabled': False}, base_url='https://localhost').status_code, 403)

        cases = [
            ('POST', f'/api/billing/{self.aid}/access', {'enabled': False}, {'op': 'billing-toggle-access', 'id': self.aid, 'enabled': False}),
            ('POST', f'/api/billing/{self.aid}/tariff', {'tariff': 'custom'}, {'op': 'billing-set-tariff', 'id': self.aid, 'tariff': 'custom'}),
            ('POST', f'/api/billing/{self.aid}/start-standard', {}, {'op': 'billing-start-standard', 'id': self.aid}),
            ('POST', f'/api/billing/{self.aid}/mark-paid', {}, {'op': 'billing-mark-paid', 'id': self.aid}),
            ('POST', f'/api/billing/{self.aid}/calendar/toggle', {'date': '2026-12-09', 'state': 'paid'}, {'op': 'billing-calendar-toggle', 'id': self.aid, 'date': '2026-12-09', 'state': 'paid'}),
            ('POST', f'/api/billing/{self.aid}/calendar/add-days', {'days': 1}, {'op': 'billing-calendar-add-days', 'id': self.aid, 'days': 1}),
            ('POST', f'/api/billing/{self.aid}/calendar/add-month', {}, {'op': 'billing-calendar-add-month', 'id': self.aid}),
        ]
        for _, path, body, expected_rpc in cases:
            resp = self.post(path, body)
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(self.calls[-1], expected_rpc)
            assert_zero_destination_record(resp.json)

        cal = self.client.get(f'/api/billing/{self.aid}/calendar?month=2026-12', base_url='https://localhost')
        self.assertEqual(cal.status_code, 200)
        self.assertEqual(self.calls[-1], {'op': 'billing-calendar', 'id': self.aid, 'month': '2026-12'})
        assert_zero_destination_record(cal.json)

        audit = self.client.get('/api/audit', base_url='https://localhost').json['items']
        events = {item['event'] for item in audit}
        self.assertTrue({'billing_access_updated', 'billing_tariff_updated', 'billing_standard_started', 'billing_payment_confirmed', 'billing_calendar_updated'} <= events)

    def test_ui_billing_elements_strict_csp_i18n_and_installer(self):
        html = (PANEL / 'templates/index.html').read_text(encoding='utf-8')
        js = (PANEL / 'static/panel.js').read_text(encoding='utf-8')
        css = (PANEL / 'static/panel.css').read_text(encoding='utf-8')
        install_sh = (PANEL / 'install.sh').read_text(encoding='utf-8')

        self.assertNotIn('style=', html)
        self.assertNotIn('onclick=', html)
        self.assertNotIn('<style', html)
        self.assertNotRegex(html, r'<script[^>]*>[^<]+</script>')
        for eid in ('billing-dialog', 'billing-access-switch', 'billing-start-standard', 'billing-mark-paid', 'billing-unpaid-alert', 'cal-grid', 'cal-add-day', 'cal-add-month'):
            self.assertIn(eid, html)
        for cls in ('.access-switch', '.cal-grid', '.cal-day.state-paid', '.cal-day.state-grace', '.cal-day.state-off', '.cal-day.state-infinite'):
            self.assertIn(cls, css)
        for key in ('master_access_on', 'tariff_infinite', 'tariff_custom', 'tariff_standard', 'btn_start_standard', 'btn_mark_paid', 'billing_unpaid_banner', 'billing_access_updated', 'invalid_date'):
            self.assertIn(key, js)
        self.assertIn('/opt/evgenium-panel/billing.py', install_sh)
        self.assertIn('/usr/local/sbin/billing.py', install_sh)
        self.assertIn('evgenium-billing-sync.timer', install_sh)


if __name__ == '__main__':
    unittest.main()
