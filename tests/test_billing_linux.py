import contextlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tunnel = load('billing_linux_tunnel', 'src/vpn_tunnel.py')
vpn = load('billing_linux_vpnctl', 'src/vpnctl.py')
TOKEN = 'EVN1-' + 'a' * 43
OTHER = 'EVN1-' + 'b' * 43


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
                {'date': '2026-12-01', 'state': 'paid'},
                {'date': '2026-12-09', 'state': 'grace'},
            ],
        },
    }
    data.update(overrides)
    return data


class LinuxBillingTests(unittest.TestCase):
    def test_billing_status_local_cache_only_zero_network_and_symlink_guard(self):
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)), \
                patch.object(tunnel, 'STATE', Path(td) / 'state.json'), \
                patch.object(tunnel, 'tls_request', side_effect=AssertionError('must not hit network')), \
                patch.object(tunnel, '_portal_billing_request', side_effect=AssertionError('must not hit portal')), \
                patch.object(tunnel, 'command', return_value=subprocess.CompletedProcess([], 3, '', '')) as cmd:
            self.assertEqual(tunnel.billing_status(refresh=False), {})
            tunnel.write(Path(td) / 'token', TOKEN)
            self.assertEqual(tunnel.billing_status(refresh=False), {})

            (Path(td) / 'billing.json').write_text('{corrupt')
            self.assertEqual(tunnel.billing_status(refresh=False), {})

            (Path(td) / 'billing.json').write_text(json.dumps({'hello': 'world'}))
            self.assertEqual(tunnel.billing_status(refresh=False), {})

            target = Path(td) / 'secret.json'
            target.write_text(json.dumps(sample_billing()))
            (Path(td) / 'billing.json').unlink()
            (Path(td) / 'billing.json').symlink_to(target)
            self.assertEqual(tunnel.billing_status(refresh=False), {})
            (Path(td) / 'billing.json').unlink()

            tunnel.write(Path(td) / 'billing.json', json.dumps({**sample_billing(), 'token': TOKEN}))
            cached = tunnel.billing_status(refresh=False)
            self.assertTrue(cached['available'])
            self.assertTrue(cached['cached'])
            self.assertFalse(cached['stale'])
            self.assertNotIn('token', cached)
            self.assertEqual(cached['tariff'], 'standard')

            st = tunnel.status()
            self.assertEqual(st['billing']['status'], 'grace_unpaid')
            self.assertNotIn(TOKEN, str(st))
            for call in cmd.call_args_list:
                self.assertIn(call.args[0][:2], (['systemctl', 'is-active'], ['nft', 'list']))

    def test_billing_refresh_fetches_caches_and_handles_http200_suspensions(self):
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)):
            with self.assertRaises(ValueError):
                tunnel.billing_status(refresh=True)

            tunnel.write(Path(td) / 'token', TOKEN)
            disabled = sample_billing(access_enabled=False, vpn_allowed=False, status='disabled_by_admin', unpaid_notice=False, remaining_days=5)
            with patch.object(tunnel, 'tls_request', return_value={'ok': True, 'billing': {**disabled, 'token': TOKEN}}) as req, \
                    patch.object(tunnel, 'namespace', return_value=contextlib.nullcontext()):
                res = tunnel.billing_status(refresh=True)
            req.assert_called_once()
            self.assertEqual(req.call_args.args[0], tunnel.SERVER)
            self.assertEqual(req.call_args.args[1], '/billing')
            self.assertEqual(req.call_args.args[2]['token'], TOKEN)
            self.assertEqual(len(req.call_args.args[2]['device']), 32)
            self.assertEqual((Path(td) / 'billing.json').stat().st_mode & 0o777, 0o600)
            self.assertNotIn(TOKEN, (Path(td) / 'billing.json').read_text())
            self.assertTrue(res['available'])
            self.assertFalse(res['cached'])
            self.assertFalse(res['stale'])
            self.assertEqual(res['sync_error'], '')
            self.assertEqual(res['status'], 'disabled_by_admin')
            self.assertFalse(res['vpn_allowed'])

            inf = sample_billing(tariff='infinite', tariff_label='Бесконечный', status='active_infinite', in_grace=False, unpaid_notice=False, remaining_days=None)
            with patch.object(tunnel, 'tls_request', return_value={'ok': True, 'billing': inf}), \
                    patch.object(tunnel, 'namespace', return_value=contextlib.nullcontext()):
                res_inf = tunnel.billing_status(refresh=True)
            self.assertIsNone(res_inf['remaining_days'])
            self.assertEqual(res_inf['tariff'], 'infinite')

    def test_billing_refresh_stale_fallback_on_errors(self):
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)), \
                patch.object(tunnel, 'STATE', Path(td) / 'state.json'), \
                patch.object(tunnel, 'command', return_value=subprocess.CompletedProcess([], 3, '', '')):
            tunnel.write(Path(td) / 'token', TOKEN)
            with patch.object(tunnel, 'tls_request', side_effect=RuntimeError('request_rejected')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=AssertionError('must not call portal on RuntimeError')):
                empty_rej = tunnel.billing_status(refresh=True)
            self.assertEqual(empty_rej, {'available': False, 'cached': False, 'stale': True, 'sync_error': 'request_rejected'})
            self.assertEqual((Path(td) / 'billing.json').stat().st_mode & 0o777, 0o600)
            self.assertEqual(tunnel.billing_status(refresh=False), empty_rej)
            self.assertEqual(tunnel.status()['billing'], empty_rej)

            with patch.object(tunnel, 'tls_request', side_effect=OSError('timeout')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=OSError('portal timeout')):
                empty_unavail = tunnel.billing_status(refresh=True)
            self.assertEqual(empty_unavail, {'available': False, 'cached': False, 'stale': True, 'sync_error': 'unavailable'})
            self.assertEqual(tunnel.billing_status(refresh=False), empty_unavail)
            self.assertEqual(tunnel.status()['billing'], empty_unavail)

            with patch.object(tunnel, 'tls_request', return_value={'ok': True, 'billing': sample_billing()}):
                fresh = tunnel.billing_status(refresh=True)
            self.assertFalse(fresh['stale'])
            self.assertEqual(fresh['sync_error'], '')
            self.assertFalse(tunnel.billing_status(refresh=False)['stale'])
            self.assertEqual(tunnel.billing_status(refresh=False)['sync_error'], '')

            with patch.object(tunnel, 'tls_request', side_effect=RuntimeError('request_rejected')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=AssertionError('must not call portal on RuntimeError')):
                stale_rej = tunnel.billing_status(refresh=True)
            self.assertTrue(stale_rej['available'])
            self.assertTrue(stale_rej['stale'])
            self.assertEqual(stale_rej['sync_error'], 'request_rejected')
            self.assertEqual(stale_rej['status'], 'grace_unpaid')
            persisted_rej = tunnel.billing_status(refresh=False)
            self.assertTrue(persisted_rej['stale'])
            self.assertEqual(persisted_rej['sync_error'], 'request_rejected')
            self.assertEqual(tunnel.status()['billing']['sync_error'], 'request_rejected')

            for exc in (OSError('net down'), ssl.SSLError('tls'), ValueError('bad json'), KeyError('k'), http.client.HTTPException('http')):
                with patch.object(tunnel, 'tls_request', side_effect=exc), \
                        patch.object(tunnel, '_portal_billing_request', side_effect=OSError('portal down')):
                    stale_unavail = tunnel.billing_status(refresh=True)
                self.assertTrue(stale_unavail['available'])
                self.assertTrue(stale_unavail['stale'])
                self.assertEqual(stale_unavail['sync_error'], 'unavailable')
                self.assertEqual(tunnel.billing_status(refresh=False)['sync_error'], 'unavailable')

            # Successful refresh clears previously persisted stale / sync_error flags
            with patch.object(tunnel, 'tls_request', return_value={'ok': True, 'billing': sample_billing(tariff='infinite', tariff_label='Бесконечный', status='active_infinite', unpaid_notice=False, remaining_days=None)}):
                cleared = tunnel.billing_status(refresh=True)
            self.assertFalse(cleared['stale'])
            self.assertEqual(cleared['sync_error'], '')
            after_read = tunnel.billing_status(refresh=False)
            self.assertFalse(after_read['stale'])
            self.assertEqual(after_read['sync_error'], '')
            self.assertEqual(after_read['status'], 'active_infinite')

    def test_billing_refresh_uses_namespace_when_netns_exists(self):
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)):
            tunnel.write(Path(td) / 'token', TOKEN)
            entered = []

            @contextlib.contextmanager
            def fake_ns():
                entered.append(True)
                yield

            real_exists = Path.exists

            def fake_exists(path_obj):
                if str(path_obj) == '/run/netns/' + tunnel.NS:
                    return True
                return real_exists(path_obj)

            with patch.object(Path, 'exists', fake_exists), \
                    patch.object(tunnel, 'namespace', fake_ns), \
                    patch.object(tunnel, 'tls_request', return_value={'ok': True, 'billing': sample_billing()}):
                res = tunnel.billing_status(refresh=True)
            self.assertTrue(entered)
            self.assertEqual(res['status'], 'grace_unpaid')

    def test_sync_device_name_and_enroll_opportunistic_cache_and_token_change_unlink(self):
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)), \
                patch.object(tunnel, 'STATE', Path(td) / 'state.json'):
            tunnel.write(Path(td) / 'token', TOKEN)
            with patch.object(tunnel, 'tls_request', return_value={
                'ok': True,
                'device': {'name': 'Linux-1', 'number': 1},
                'billing': sample_billing(tariff='custom', tariff_label='Нестандартный', status='active_custom', unpaid_notice=False, remaining_days=12),
            }):
                dev = tunnel.sync_device_name()
            self.assertEqual(dev['device_name'], 'Linux-1')
            self.assertEqual(tunnel.billing_status()['tariff'], 'custom')
            self.assertEqual(tunnel.billing_status()['remaining_days'], 12)

            # Absent or invalid billing in /device must not break sync_device_name
            with patch.object(tunnel, 'tls_request', return_value={'ok': True, 'device': {'name': 'Linux-1', 'number': 1}, 'billing': 'bad'}):
                dev2 = tunnel.sync_device_name()
            self.assertEqual(dev2['device_name'], 'Linux-1')
            self.assertFalse(dev2['device_name_pending'])

            # Pre-existing stale/sync_error is cleared when /device returns SM1 device['billing']
            with patch.object(tunnel, 'tls_request', side_effect=OSError('offline')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=OSError('portal offline')):
                tunnel.billing_status(refresh=True)
            self.assertTrue(tunnel.billing_status()['stale'])
            with patch.object(tunnel, 'tls_request', return_value={
                'ok': True,
                'device': {'name': 'Linux-1', 'number': 1, 'billing': sample_billing(tariff='custom', tariff_label='Нестандартный', status='active_custom', unpaid_notice=False, remaining_days=7)},
            }):
                tunnel.sync_device_name()
            self.assertFalse(tunnel.billing_status()['stale'])
            self.assertEqual(tunnel.billing_status()['sync_error'], '')
            self.assertEqual(tunnel.billing_status()['remaining_days'], 7)

            # Switching token unlinks billing.json
            self.assertTrue((Path(td) / 'billing.json').exists())
            with patch.object(tunnel, 'command', return_value=subprocess.CompletedProcess([], 3, '', '')), \
                    patch.object(tunnel, 'sync_device_name', return_value={'device_name': '', 'device_number': None, 'device_name_pending': False}):
                tunnel.save_token(OTHER)
            self.assertFalse((Path(td) / 'billing.json').exists())
            self.assertEqual(tunnel.billing_status(), {})

            # enroll() opportunistically caches reply['billing'] and clears prior stale/sync_error
            with patch.object(tunnel, 'tls_request', side_effect=RuntimeError('request_rejected')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=AssertionError('must not call portal')):
                tunnel.billing_status(refresh=True)
            self.assertEqual(tunnel.billing_status()['sync_error'], 'request_rejected')
            tunnel.write(Path(td) / 'client-key.pem', 'key')
            (Path(td) / 'client-key.pem').chmod(0o600)
            tunnel.write(Path(td) / 'request.pem', 'CSR')
            enroll_reply = {
                'ok': True,
                'profile': {'ca': tunnel.PINNED_CA, 'server': tunnel.SERVER, 'identity': 'device-' + 'a' * 24, 'certificate': 'CERT'},
                'billing': sample_billing(tariff='infinite', tariff_label='Бесконечный', status='active_infinite', remaining_days=None),
            }
            with patch.object(tunnel, 'stage'), \
                    patch.object(tunnel, 'namespace', return_value=contextlib.nullcontext()), \
                    patch.object(tunnel, 'command'), \
                    patch.object(tunnel, 'tls_request', return_value=enroll_reply), \
                    patch.object(tunnel.ssl.SSLContext, 'load_cert_chain'), \
                    patch.object(tunnel, 'physical_route', return_value={'dev': 'eth0', 'gateway': '10.0.0.1', 'prefsrc': '10.0.0.2'}):
                identity, addr = tunnel.enroll()
            self.assertEqual(identity, 'device-' + 'a' * 24)
            self.assertEqual(addr, tunnel.SERVER)
            self.assertEqual(tunnel.billing_status()['tariff'], 'infinite')
            self.assertFalse(tunnel.billing_status()['stale'])
            self.assertEqual(tunnel.billing_status()['sync_error'], '')

    def test_status_data_includes_billing_and_8443_rules_and_m8_tuning_preserved(self):
        with patch.object(vpn.vpn_tunnel, 'status', return_value={'active': False, 'guard': False, 'billing': {'tariff': 'infinite'}}), \
                patch.object(vpn, 'service_active', return_value=False), \
                patch.object(vpn.policy, 'public', return_value={}):
            st = vpn.status_data()
        self.assertEqual(st['billing'], {'tariff': 'infinite'})

        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)), \
                patch.object(tunnel, 'RUNTIME', Path(td) / 'run'), \
                patch.object(tunnel, 'inside') as inside_mock, \
                patch.object(tunnel, 'command'), \
                patch.object(tunnel.platform, 'machine', return_value='x86_64'):
            tunnel.daemon_configs('device-' + 'a' * 24, '38.180.164.67')
            conn = (Path(td) / 'connection.conf').read_text()
            self.assertIn('esp_proposals = aes256gcm16,chacha20poly1305', conn)
            self.assertIn('replay_window = 1024', conn)
            nft_rules = [c.kwargs['data'] for c in inside_mock.call_args_list if c.args and c.args[0][:2] == ['nft', '-f']]
            self.assertTrue(any('195.209.211.163, 38.180.164.67' in r and '8443' in r for r in nft_rules))

            inside_mock.reset_mock()
            tunnel.daemon_configs('device-' + 'a' * 24, tunnel.SERVER)
            nft_same = [c.kwargs['data'] for c in inside_mock.call_args_list if c.args and c.args[0][:2] == ['nft', '-f']]
            self.assertTrue(any('{ 195.209.211.163 } tcp dport 8443 accept' in r for r in nft_same))

        src = (ROOT / 'src/vpn_tunnel.py').read_text()
        for snippet in ("'mtu','1400'", "'txqueuelen','4096'", "'qdisc','replace'", "'root','fq'", "tcp_congestion_control=bbr", "MemoryMax=512M"):
            self.assertIn(snippet, src)
        self.assertIn("dict.fromkeys((SERVER, address))", src)

    def test_billing_portal_fallback_success_and_error_transitions(self):
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)), \
                patch.object(tunnel, 'STATE', Path(td) / 'state.json'):
            tunnel.write(Path(td) / 'token', TOKEN)

            # Seed stale cache first
            with patch.object(tunnel, 'tls_request', side_effect=OSError('primary down')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=OSError('portal down')):
                stale = tunnel.billing_status(refresh=True)
            self.assertTrue(stale['stale'])
            self.assertEqual(stale['sync_error'], 'unavailable')

            # (a) Primary OSError -> portal fallback succeeds and clears stale/sync_error
            fresh_payload = sample_billing(tariff='infinite', tariff_label='Бесконечный', status='active_infinite', unpaid_notice=False, remaining_days=None)
            with patch.object(tunnel, 'tls_request', side_effect=OSError('8443 blocked')), \
                    patch.object(tunnel, '_portal_billing_request', return_value={'ok': True, 'billing': fresh_payload}) as portal_mock:
                res = tunnel.billing_status(refresh=True)
            portal_mock.assert_called_once()
            self.assertTrue(res['available'])
            self.assertFalse(res['stale'])
            self.assertEqual(res['sync_error'], '')
            self.assertEqual(res['status'], 'active_infinite')
            self.assertFalse(tunnel.billing_status(refresh=False)['stale'])
            self.assertEqual(tunnel.billing_status(refresh=False)['sync_error'], '')

            # (a2) Primary HTTP 503 (HTTPException) -> portal fallback succeeds and clears stale/sync_error
            with patch.object(tunnel, 'tls_request', side_effect=OSError('down')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=OSError('down')):
                tunnel.billing_status(refresh=True)
            self.assertTrue(tunnel.billing_status(refresh=False)['stale'])

            grace_payload = sample_billing(status='grace_unpaid', remaining_days=0)
            with patch.object(tunnel, 'tls_request', side_effect=http.client.HTTPException('http_503')), \
                    patch.object(tunnel, '_portal_billing_request', return_value={'ok': True, 'billing': grace_payload}) as portal_mock:
                res_503 = tunnel.billing_status(refresh=True)
            portal_mock.assert_called_once()
            self.assertFalse(res_503['stale'])
            self.assertEqual(res_503['sync_error'], '')
            self.assertEqual(res_503['status'], 'grace_unpaid')

            # (c) Primary OSError + portal RuntimeError('request_rejected') -> sync_error == 'request_rejected'
            with patch.object(tunnel, 'tls_request', side_effect=OSError('8443 blocked')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=RuntimeError('request_rejected')):
                rej = tunnel.billing_status(refresh=True)
            self.assertTrue(rej['available'])
            self.assertTrue(rej['stale'])
            self.assertEqual(rej['sync_error'], 'request_rejected')

            # (d) Primary OSError + portal OSError -> sync_error == 'unavailable' preserving stale cache
            with patch.object(tunnel, 'tls_request', side_effect=OSError('8443 blocked')), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=OSError('portal blocked')):
                unavail = tunnel.billing_status(refresh=True)
            self.assertTrue(unavail['available'])
            self.assertTrue(unavail['stale'])
            self.assertEqual(unavail['sync_error'], 'unavailable')
            self.assertEqual(unavail['status'], 'grace_unpaid')

    def test_tls_request_503_vs_401_403_and_portal_fallback_routing(self):
        def make_conn(status, body):
            resp = MagicMock()
            resp.status = status
            resp.read.return_value = body
            conn = MagicMock()
            conn.getresponse.return_value = resp
            return conn

        with patch.object(tunnel.socket, 'create_connection', return_value=MagicMock()), \
                patch.object(tunnel.ssl.SSLContext, 'wrap_socket', return_value=MagicMock()):
            with patch.object(tunnel.http.client, 'HTTPConnection', return_value=make_conn(503, b'{"ok":false,"error":"billing_unavailable"}')):
                with self.assertRaises(http.client.HTTPException) as ctx503:
                    tunnel.tls_request(tunnel.SERVER, '/billing', {'token': TOKEN, 'device': 'a' * 32})
                self.assertIn('http_503', str(ctx503.exception))

            for status in (401, 403):
                with patch.object(tunnel.http.client, 'HTTPConnection', return_value=make_conn(status, b'{"ok":false,"error":"rejected"}')):
                    with self.assertRaises(RuntimeError) as ctx4xx:
                        tunnel.tls_request(tunnel.SERVER, '/billing', {'token': TOKEN, 'device': 'a' * 32})
                    self.assertEqual(str(ctx4xx.exception), 'request_rejected')

        # Verify end-to-end inside billing_status: real tls_request 503 triggers portal, 401/403 does not
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)), \
                patch.object(tunnel, 'STATE', Path(td) / 'state.json'):
            tunnel.write(Path(td) / 'token', TOKEN)
            with patch.object(tunnel.socket, 'create_connection', return_value=MagicMock()), \
                    patch.object(tunnel.ssl.SSLContext, 'wrap_socket', return_value=MagicMock()):
                with patch.object(tunnel.http.client, 'HTTPConnection', return_value=make_conn(503, b'{"ok":false}')), \
                        patch.object(tunnel, '_portal_billing_request', return_value={'ok': True, 'billing': sample_billing()}) as portal_mock:
                    res = tunnel.billing_status(refresh=True)
                portal_mock.assert_called_once()
                self.assertFalse(res['stale'])
                self.assertEqual(res['sync_error'], '')

                for status in (401, 403):
                    with patch.object(tunnel.http.client, 'HTTPConnection', return_value=make_conn(status, b'{"ok":false}')), \
                            patch.object(tunnel, '_portal_billing_request', side_effect=AssertionError('must not call portal on 401/403')):
                        res_4xx = tunnel.billing_status(refresh=True)
                    self.assertEqual(res_4xx['sync_error'], 'request_rejected')

    def test_namespace_exited_before_portal_billing_request(self):
        with tempfile.TemporaryDirectory() as td, patch.object(tunnel, 'ROOT', Path(td)), \
                patch.object(tunnel, 'STATE', Path(td) / 'state.json'):
            tunnel.write(Path(td) / 'token', TOKEN)
            events = []
            ns_active = {'depth': 0}

            @contextlib.contextmanager
            def fake_ns():
                ns_active['depth'] += 1
                events.append('enter_ns')
                try:
                    yield
                finally:
                    ns_active['depth'] -= 1
                    events.append('exit_ns')

            real_exists = Path.exists

            def fake_exists(path_obj):
                if str(path_obj) == '/run/netns/' + tunnel.NS:
                    return True
                return real_exists(path_obj)

            def fake_tls(*args, **kwargs):
                self.assertEqual(ns_active['depth'], 1, 'tls_request must run inside namespace()')
                events.append('tls_request')
                raise OSError('blocked inside netns')

            def fake_portal(payload, timeout=5):
                self.assertEqual(ns_active['depth'], 0, '_portal_billing_request must run AFTER exiting namespace()')
                events.append('portal')
                return {'ok': True, 'billing': sample_billing()}

            with patch.object(Path, 'exists', fake_exists), \
                    patch.object(tunnel, 'namespace', fake_ns), \
                    patch.object(tunnel, 'tls_request', side_effect=fake_tls), \
                    patch.object(tunnel, '_portal_billing_request', side_effect=fake_portal):
                res = tunnel.billing_status(refresh=True)

            self.assertEqual(events, ['enter_ns', 'tls_request', 'exit_ns', 'portal'])
            self.assertFalse(res['stale'])
            self.assertEqual(res['sync_error'], '')

    def test_portal_billing_request_session_csrf_cookie_and_statuses(self):
        payload = {'token': TOKEN, 'device': 'd' * 32}

        def make_https_pair(session_status, session_body, cookies, billing_status, billing_body):
            sess_headers = MagicMock()
            sess_headers.get_all.return_value = cookies
            sess_resp = MagicMock()
            sess_resp.status = session_status
            sess_resp.headers = sess_headers
            sess_resp.read.return_value = session_body
            sess_conn = MagicMock()
            sess_conn.getresponse.return_value = sess_resp

            bill_resp = MagicMock()
            bill_resp.status = billing_status
            bill_resp.read.return_value = billing_body
            bill_conn = MagicMock()
            bill_conn.getresponse.return_value = bill_resp
            return sess_conn, bill_conn

        # 200 OK flow: verifies GET /api/session + cookie/CSRF + POST /api/billing headers and body
        sess_conn, bill_conn = make_https_pair(
            200,
            b'{"ok":true,"csrf":"csrf-secret-123"}',
            ['__Host-evg_connect=sid-abc-999; Path=/; HttpOnly; Secure; SameSite=Lax'],
            200,
            json.dumps({'ok': True, 'billing': sample_billing()}).encode(),
        )
        with patch.object(tunnel.http.client, 'HTTPSConnection', side_effect=[sess_conn, bill_conn]) as https_cls:
            res = tunnel._portal_billing_request(payload, timeout=5)
        self.assertTrue(res['ok'])
        self.assertEqual(res['billing']['status'], 'grace_unpaid')
        self.assertEqual(https_cls.call_args_list[0].args[:2], (tunnel.PORTAL_HOST, 443))
        self.assertEqual(https_cls.call_args_list[1].args[:2], (tunnel.PORTAL_HOST, 443))
        sess_conn.request.assert_called_once_with(
            'GET', '/api/session', headers={'Accept': 'application/json', 'Connection': 'close'}
        )
        sess_conn.close.assert_called_once()
        bill_conn.request.assert_called_once_with(
            'POST',
            '/api/billing',
            body=json.dumps(payload, separators=(',', ':')).encode(),
            headers={
                'Content-Type': 'application/json',
                'Cookie': '__Host-evg_connect=sid-abc-999',
                'X-CSRF-Token': 'csrf-secret-123',
                'Connection': 'close',
            },
        )
        bill_conn.close.assert_called_once()

        # 401 and 403 on POST /api/billing -> RuntimeError('request_rejected')
        for status in (401, 403):
            sc, bc = make_https_pair(
                200,
                b'{"csrf":"c1"}',
                ['__Host-evg_connect=s1; Path=/'],
                status,
                b'{"ok":false,"error":"invalid_token"}',
            )
            with patch.object(tunnel.http.client, 'HTTPSConnection', side_effect=[sc, bc]):
                with self.assertRaises(RuntimeError) as ctx:
                    tunnel._portal_billing_request(payload, timeout=5)
                self.assertEqual(str(ctx.exception), 'request_rejected')
            sc.close.assert_called_once()
            bc.close.assert_called_once()

        # 5xx on POST /api/billing -> HTTPException
        for status in (500, 503):
            sc, bc = make_https_pair(
                200,
                b'{"csrf":"c1"}',
                ['__Host-evg_connect=s1; Path=/'],
                status,
                b'{"ok":false,"error":"billing_unavailable"}',
            )
            with patch.object(tunnel.http.client, 'HTTPSConnection', side_effect=[sc, bc]):
                with self.assertRaises(http.client.HTTPException):
                    tunnel._portal_billing_request(payload, timeout=5)
            bc.close.assert_called_once()

        # 5xx on GET /api/session -> HTTPException without issuing POST /api/billing
        sc, _ = make_https_pair(502, b'bad gateway', [], 200, b'{}')
        with patch.object(tunnel.http.client, 'HTTPSConnection', side_effect=[sc]):
            with self.assertRaises(http.client.HTTPException):
                tunnel._portal_billing_request(payload, timeout=5)
        sc.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
