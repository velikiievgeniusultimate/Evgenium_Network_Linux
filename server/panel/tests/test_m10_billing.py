"""Comprehensive tests for M10 Panel Billing API, Broker lock safety, Shaper sync, and CSP/UI."""
from contextlib import closing
import json
from pathlib import Path
import re
import socket
import socketserver
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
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
