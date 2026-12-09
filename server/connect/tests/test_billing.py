"""Unit tests for M10 device-authenticated /api/billing endpoints and /api/enroll billing embedding."""
import base64
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('evgenium_connect_billing_app', ROOT / 'app.py')
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)

BASE = 'https://connect.test'
TOKEN = 'EVN1-' + 't' * 43
DEVICE = 'a' * 32
KEY = base64.b64encode(bytes(range(32))).decode()
SERVER_KEY = base64.b64encode(bytes(range(1, 33))).decode()


def sample_billing(**overrides):
    data = {
        'schema': 1,
        'timezone': 'Europe/Moscow',
        'today': '2026-12-09',
        'tariff': 'standard',
        'tariff_label': 'Стандартный',
        'access_enabled': True,
        'vpn_allowed': True,
        'status': 'grace_unpaid',
        'in_grace': True,
        'unpaid_notice': True,
        'unpaid_text': 'Текущий месяц не оплачен',
        'remaining_days': 0,
        'paid_until': '2026-12-08',
        'grace_until': '2027-01-08',
        'next_payment_date': '2026-12-09',
        'calendar': {
            'year': 2026,
            'month': 12,
            'days': [
                {'date': f'2026-12-{d:02d}', 'state': 'paid' if d <= 8 else 'grace'}
                for d in range(1, 32)
            ],
        },
    }
    data.update(overrides)
    return data


class ConnectBillingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.calls = []
        self.reply = {'ok': True, 'billing': sample_billing()}

        def issuer(body):
            self.calls.append(body)
            return self.reply

        self.app = web.create_app(
            {'state_dir': self.tmp.name, 'allowed_hosts': ['connect.test'], 'https_proxy': True},
            issuer,
        )
        self.client = self.app.test_client()
        self.csrf = self.client.get('/api/session', base_url=BASE).json['csrf']

    def post(self, path, body=None, headers=None):
        return self.client.post(
            path,
            base_url=BASE,
            json={'token': TOKEN, 'device': DEVICE} if body is None else body,
            headers={'X-CSRF-Token': self.csrf, **(headers or {})},
        )

    def test_billing_status_endpoints_return_200_even_when_suspended(self):
        for ep in ('/api/billing', '/api/billing/status'):
            self.reply = {'ok': True, 'billing': sample_billing(access_enabled=False, vpn_allowed=False, status='disabled_by_admin', in_grace=False)}
            resp = self.post(ep)
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(resp.json['ok'])
            self.assertFalse(resp.json['billing']['vpn_allowed'])
            self.assertEqual(resp.json['billing']['status'], 'disabled_by_admin')
            self.assertEqual(self.calls[-1], {'operation': 'billing-status', 'token': TOKEN, 'device': DEVICE})
            self.assertNotIn(TOKEN, resp.text)

    def test_billing_requires_csrf_and_valid_inputs(self):
        self.assertEqual(self.app.test_client().post('/api/billing', base_url=BASE, json={'token': TOKEN, 'device': DEVICE}).status_code, 403)
        self.assertEqual(self.post('/api/billing', {'token': 'bad', 'device': DEVICE}).status_code, 400)
        self.assertEqual(self.post('/api/billing', {'token': TOKEN, 'device': 'bad'}).status_code, 400)
        self.assertEqual(self.post('/api/billing', {'token': TOKEN, 'device': DEVICE, 'extra': 1}).status_code, 400)
        self.assertEqual(self.calls, [])

    def test_invalid_token_returns_401_and_corrupt_billing_returns_503(self):
        for err in ('invalid_token_or_device', 'device_disabled'):
            self.reply = {'ok': False, 'error': err}
            resp = self.post('/api/billing')
            self.assertEqual(resp.status_code, 401)
            self.assertNotIn(TOKEN, resp.text)

        self.reply = {'ok': True, 'billing': {'schema': 999}}
        self.assertEqual(self.post('/api/billing').status_code, 503)

    def test_enroll_embeds_safe_billing_when_present(self):
        self.reply = {
            'ok': True,
            'profile': {
                'schema': 1, 'device': DEVICE, 'account': 'b' * 24,
                'device_name': 'Устройство-1', 'device_number': 1,
                'public_key': SERVER_KEY, 'endpoint': '195.209.211.163:51820',
                'address': '10.78.0.2/32', 'dns': ['1.1.1.1'], 'mtu': 1280,
                'allowed_ips': ['0.0.0.0/0', '::/0'],
            },
            'billing': sample_billing(),
        }
        resp = self.post('/api/enroll', {'token': TOKEN, 'device': DEVICE, 'public_key': KEY, 'name': 'PC'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json['billing']['status'], 'grace_unpaid')
        self.assertEqual(resp.json['billing']['unpaid_text'], 'Текущий месяц не оплачен')


if __name__ == '__main__':
    unittest.main()
