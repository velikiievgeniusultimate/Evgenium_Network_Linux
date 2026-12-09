"""Unit and integration tests for M10 server billing, reversible enforcement, and collector API."""
import base64
from datetime import date
import importlib.util
import io
import json
from pathlib import Path
import runpy
import shutil
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / 'server'
sys.path.insert(0, str(SERVER))

import billing
from telemetry.privacy import assert_zero_destination_record


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def wg_key(num):
    return base64.b64encode(bytes([num]) * 32).decode()


class BillingStateMachineTests(unittest.TestCase):
    def test_add_one_month_anchor_clamping_and_rollover(self):
        d1 = date(2026, 1, 30)
        d2 = billing.add_one_month(d1, 30)
        d3 = billing.add_one_month(d2, 30)
        self.assertEqual(d2, date(2026, 2, 28))
        self.assertEqual(d3, date(2026, 3, 30))

        leap1 = date(2024, 1, 31)
        leap2 = billing.add_one_month(leap1, 31)
        leap3 = billing.add_one_month(leap2, 31)
        self.assertEqual(leap2, date(2024, 2, 29))
        self.assertEqual(leap3, date(2024, 3, 31))

        self.assertEqual(billing.add_one_month(date(2026, 12, 31), 31), date(2027, 1, 31))

    def test_zero_disconnect_default_and_persistence_mode(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'billing.json'
            doc = billing.load_billing(p)
            aid = 'a' * 24
            state = billing.evaluate_account(doc, aid, today=date(2026, 12, 9))
            self.assertEqual(state['tariff'], 'infinite')
            self.assertEqual(state['tariff_label'], 'Бесконечный')
            self.assertTrue(state['access_enabled'])
            self.assertTrue(state['vpn_allowed'])
            self.assertEqual(state['status'], 'active_infinite')
            self.assertIsNone(state['remaining_days'])
            self.assertFalse(state['unpaid_notice'])
            assert_zero_destination_record(state)

            billing.set_manual_access(doc, aid, False, today=date(2026, 12, 9))
            billing.save_billing(p, doc)
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            reloaded = billing.load_billing(p)
            state2 = billing.evaluate_account(reloaded, aid, today=date(2026, 12, 9))
            self.assertFalse(state2['access_enabled'])
            self.assertFalse(state2['vpn_allowed'])
            self.assertEqual(state2['status'], 'disabled_by_admin')
            assert_zero_destination_record(state2)

    def test_custom_tariff_calendar_toggles_and_add_actions(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = 'b' * 24
        today = date(2026, 1, 30)
        billing.set_tariff(doc, aid, 'custom', today=today)
        st = billing.evaluate_account(doc, aid, today=today)
        self.assertFalse(st['vpn_allowed'])
        self.assertEqual(st['status'], 'suspended_calendar')
        self.assertEqual(st['remaining_days'], 0)

        # +1 month from 2026-01-30 marks 2026-01-30..2026-02-27 paid (29 days)
        st = billing.add_month(doc, aid, today=today)
        self.assertTrue(st['vpn_allowed'])
        self.assertEqual(st['status'], 'active_custom')
        self.assertEqual(st['paid_until'], '2026-02-27')
        self.assertEqual(st['remaining_days'], 29)

        # Second +1 month preserves anchor=30 -> 2026-02-28..2026-03-29 paid (30 more days = 59)
        st = billing.add_month(doc, aid, today=today)
        self.assertEqual(st['paid_until'], '2026-03-29')
        self.assertEqual(st['remaining_days'], 59)

        # +1 day appends 2026-03-30
        st = billing.add_days(doc, aid, days=1, today=today)
        self.assertEqual(st['paid_until'], '2026-03-30')
        self.assertEqual(st['remaining_days'], 60)

        # Toggle today off suspends immediately
        st = billing.toggle_day(doc, aid, '2026-01-30', state='off', today=today)
        self.assertFalse(st['vpn_allowed'])
        self.assertEqual(st['status'], 'suspended_calendar')
        assert_zero_destination_record(st)

    def test_add_month_month_end_clamping_and_stale_anchor_resets(self):
        # Jan 31 + 1d + 1m -> 2026-02-28 (29d), not 2026-03-31
        doc = {'schema': 1, 'accounts': {}}
        aid = 'd' * 24
        today = date(2026, 1, 31)
        billing.set_tariff(doc, aid, 'custom', today=today)
        billing.add_days(doc, aid, days=1, today=today)
        st = billing.add_month(doc, aid, today=today)
        self.assertEqual(st['paid_until'], '2026-02-28')
        self.assertEqual(st['remaining_days'], 29)

        # Jan 31 + 1m + 1d + 1m -> 2026-03-31 (60d)
        doc2 = {'schema': 1, 'accounts': {}}
        billing.set_tariff(doc2, aid, 'custom', today=today)
        billing.add_month(doc2, aid, today=today)
        billing.add_days(doc2, aid, days=1, today=today)
        st2 = billing.add_month(doc2, aid, today=today)
        self.assertEqual(st2['paid_until'], '2026-03-31')
        self.assertEqual(st2['remaining_days'], 60)

        # Jan 31 + 1m + 2d + 1m -> 2026-04-01 (61d, stale anchor_day=31 cleared)
        doc3 = {'schema': 1, 'accounts': {}}
        billing.set_tariff(doc3, aid, 'custom', today=today)
        billing.add_month(doc3, aid, today=today)
        billing.add_days(doc3, aid, days=2, today=today)
        st3 = billing.add_month(doc3, aid, today=today)
        self.assertEqual(st3['paid_until'], '2026-04-01')
        self.assertEqual(st3['remaining_days'], 61)

        # Jan 15 + 1m + 20d + 1m -> exact 1 month from Mar 7 = 2026-04-06 (82d)
        doc4 = {'schema': 1, 'accounts': {}}
        jan15 = date(2026, 1, 15)
        billing.set_tariff(doc4, aid, 'custom', today=jan15)
        billing.add_month(doc4, aid, today=jan15)
        billing.add_days(doc4, aid, days=20, today=jan15)
        st4 = billing.add_month(doc4, aid, today=jan15)
        self.assertEqual(st4['paid_until'], '2026-04-06')
        self.assertEqual(st4['remaining_days'], 82)

        # toggle_day also clears stale anchor_day in custom/infinite mode
        doc5 = {'schema': 1, 'accounts': {}}
        billing.set_tariff(doc5, aid, 'custom', today=jan15)
        billing.add_month(doc5, aid, today=jan15)
        billing.toggle_day(doc5, aid, '2026-02-15', state='paid', today=jan15)
        st5 = billing.add_month(doc5, aid, today=jan15)
        self.assertEqual(st5['paid_until'], '2026-03-15')

    def test_standard_toggle_day_off_suspends_and_mark_paid_clears_off_overrides(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = 'e' * 24
        today = date(2026, 12, 9)
        st0 = billing.start_standard(doc, aid, today=today)
        self.assertTrue(st0['vpn_allowed'])
        self.assertEqual(st0['status'], 'active_paid')

        # Explicit 'off' on today suspends immediately with remaining_days == 0
        st_off = billing.toggle_day(doc, aid, '2026-12-09', state='off', today=today)
        self.assertFalse(st_off['vpn_allowed'])
        self.assertEqual(st_off['status'], 'suspended_calendar')
        self.assertFalse(st_off['in_grace'])
        self.assertEqual(st_off['remaining_days'], 0)
        assert_zero_destination_record(st_off)

        # Also mark a future day in [ref, new_paid_through] as 'off'
        billing.toggle_day(doc, aid, '2026-12-20', state='off', today=today)

        # Confirming payment clears 'off' overrides inside [ref, new_paid_through] and restores VPN
        st_paid = billing.mark_paid(doc, aid, today=today)
        self.assertTrue(st_paid['vpn_allowed'])
        self.assertEqual(st_paid['status'], 'active_paid')
        self.assertGreater(st_paid['remaining_days'], 0)
        day_map = {d['date']: d['state'] for d in st_paid['calendar']['days']}
        self.assertEqual(day_map['2026-12-09'], 'paid')
        self.assertEqual(day_map['2026-12-20'], 'paid')
        assert_zero_destination_record(st_paid)

    def test_standard_tariff_grace_debt_month_and_mark_paid_lifecycle(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = 'c' * 24
        # Admin prepares 3 remaining paid days in infinite mode, then clicks "Начать стандартный тариф"
        start_day = date(2026, 12, 9)
        billing.add_days(doc, aid, days=3, today=start_day)
        st = billing.start_standard(doc, aid, today=start_day)
        self.assertEqual(st['tariff'], 'standard')
        self.assertEqual(st['status'], 'active_paid')
        self.assertTrue(st['vpn_allowed'])
        self.assertFalse(st['unpaid_notice'])
        self.assertEqual(st['paid_until'], '2026-12-11')
        self.assertEqual(st['remaining_days'], 3)
        self.assertEqual(st['next_payment_date'], '2026-12-12')
        self.assertEqual(st['grace_until'], '2027-01-11')

        # On 2026-12-12, paid period ended -> enters grace/debt month (VPN still works + notice!)
        st_grace = billing.evaluate_account(doc, aid, today=date(2026, 12, 12))
        self.assertEqual(st_grace['status'], 'grace_unpaid')
        self.assertTrue(st_grace['vpn_allowed'])
        self.assertTrue(st_grace['in_grace'])
        self.assertTrue(st_grace['unpaid_notice'])
        self.assertEqual(st_grace['unpaid_text'], 'Текущий месяц не оплачен')
        self.assertEqual(st_grace['remaining_days'], 0)
        assert_zero_destination_record(st_grace)

        # Check calendar day states for 2026-12: 09..11 paid, 12..31 grace
        day_map = {d['date']: d['state'] for d in st_grace['calendar']['days']}
        self.assertEqual(day_map['2026-12-11'], 'paid')
        self.assertEqual(day_map['2026-12-12'], 'grace')
        self.assertEqual(day_map['2026-12-31'], 'grace')

        # Admin confirms payment on 2026-12-15 -> debt month closes green, next month becomes grace
        st_paid = billing.mark_paid(doc, aid, today=date(2026, 12, 15))
        self.assertEqual(st_paid['status'], 'active_paid')
        self.assertTrue(st_paid['vpn_allowed'])
        self.assertFalse(st_paid['in_grace'])
        self.assertFalse(st_paid['unpaid_notice'])
        self.assertEqual(st_paid['unpaid_text'], '')
        self.assertEqual(st_paid['paid_until'], '2027-01-11')
        self.assertEqual(st_paid['next_payment_date'], '2027-01-12')
        self.assertEqual(st_paid['grace_until'], '2027-02-11')
        day_map_paid = {d['date']: d['state'] for d in st_paid['calendar']['days']}
        self.assertEqual(day_map_paid['2026-12-12'], 'paid')
        self.assertEqual(day_map_paid['2026-12-31'], 'paid')

        # If next grace month (2027-01-12..2027-02-11) expires unpaid, on 2027-02-12 VPN suspends
        st_susp = billing.evaluate_account(doc, aid, today=date(2027, 2, 12))
        self.assertEqual(st_susp['status'], 'suspended_unpaid')
        self.assertFalse(st_susp['vpn_allowed'])
        self.assertFalse(st_susp['in_grace'])
        self.assertTrue(st_susp['unpaid_notice'])
        assert_zero_destination_record(st_susp)

        # Payment when overdue closes overdue month green AND restores active VPN for 1 month from today
        st_restored = billing.mark_paid(doc, aid, today=date(2027, 2, 15))
        self.assertEqual(st_restored['status'], 'active_paid')
        self.assertTrue(st_restored['vpn_allowed'])
        self.assertFalse(st_restored['unpaid_notice'])
        self.assertEqual(st_restored['paid_until'], '2027-03-14')
        self.assertEqual(st_restored['next_payment_date'], '2027-03-15')

        # Master Access Switch OFF overrides active_paid without deleting standard state
        st_off = billing.set_manual_access(doc, aid, False, today=date(2027, 2, 15))
        self.assertEqual(st_off['status'], 'disabled_by_admin')
        self.assertFalse(st_off['vpn_allowed'])
        self.assertFalse(st_off['access_enabled'])
        st_on = billing.set_manual_access(doc, aid, True, today=date(2027, 2, 15))
        self.assertEqual(st_on['status'], 'active_paid')
        self.assertTrue(st_on['vpn_allowed'])


class ReversibleEnforcementAndApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.i = load_module('issuer_m10_test', SERVER / 'token_issuer.py')
        self.i.ROOT = self.root / 'accounts'
        self.i.ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.i.PKI = self.root / 'pki'
        self.i.PKI.mkdir(parents=True)
        self.i.CRL = self.root / 'crl' / 'runtime-crl.pem'
        self.i.CRL.parent.mkdir(parents=True)
        p = self.i.PKI
        (p / 'index.txt').touch()
        (p / 'serial').write_text('1000\n')
        (p / 'ca.conf').write_text(
            f'[ca]\ndefault_ca=ca_test\n[ca_test]\ndir={p}\ndatabase=$dir/index.txt\n'
            f'new_certs_dir=$dir\nserial=$dir/serial\ncertificate=$dir/ca.pem\n'
            f'private_key=$dir/ca-key.pem\ndefault_md=sha256\ndefault_days=30\n'
            f'default_crl_days=30\ncrl_extensions=crl_ext\npolicy=names\nunique_subject=no\n'
            f'[names]\ncommonName=supplied\n[crl_ext]\nauthorityKeyIdentifier=keyid:always\n'
        )
        subprocess.run(
            ['openssl', 'req', '-new', '-x509', '-nodes', '-newkey', 'rsa:2048', '-days', '30',
             '-subj', '/CN=TestCA',
             '-addext', 'basicConstraints=critical,CA:TRUE',
             '-addext', 'keyUsage=critical,keyCertSign,cRLSign',
             '-keyout', str(p / 'ca-key.pem'), '-out', str(p / 'ca.pem')],
            check=True, capture_output=True,
        )
        subprocess.run(['openssl', 'ca', '-batch', '-config', str(p / 'ca.conf'), '-gencrl', '-out', str(self.i.CRL)], check=True, capture_output=True)
        subprocess.run(['openssl', 'ca', '-batch', '-config', str(p / 'ca.conf'), '-gencrl', '-out', str(self.i.permanent_crl_path())], check=True, capture_output=True)

        self.names = ['device-' + 'a' * 24, 'device-' + 'b' * 24]
        self.certs = []
        (p / 'client.ext').write_text(
            '[client]\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=clientAuth\n'
        )
        for idx, ident in enumerate(self.names):
            cert = p / f'client-{idx}.pem'
            csr = p / f'{idx}.csr'
            key = p / f'{idx}.key'
            subprocess.run(['openssl', 'req', '-new', '-nodes', '-newkey', 'rsa:2048', '-subj', '/CN=' + ident, '-keyout', str(key), '-out', str(csr)], check=True, capture_output=True)
            subprocess.run(['openssl', 'ca', '-batch', '-config', str(p / 'ca.conf'), '-extensions', 'client', '-extfile', str(p / 'client.ext'), '-in', str(csr), '-out', str(cert)], check=True, capture_output=True)
            self.certs.append(cert)

        self.i.wireguard.CONFIG = self.root / 'wg.json'
        self.i.write_json(self.i.wireguard.CONFIG, {
            'interface': 'evg-clients', 'subnet': '10.78.0.0/24',
            'public_key': wg_key(99), 'endpoint': '195.209.211.163:51820',
        })
        self.peers = {}

        def fake_wg(args):
            if args[1:4] == ['show', 'evg-clients', 'peers']:
                return '\n'.join(self.peers)
            if args[5] == 'remove':
                self.peers.pop(args[4], None)
            else:
                self.peers[args[4]] = args[6]
            return ''

        patch.object(self.i.wireguard, 'command', side_effect=fake_wg).start()
        self.addCleanup(patch.stopall)

        self.t1 = self.i.issue('User One')
        self.t2 = self.i.issue('User Two')
        data = self.i.accounts()
        self.id1, self.id2 = list(data)
        self.i.enroll_wireguard({'operation': 'wireguard-enroll', 'token': self.t1, 'device': '1' * 32, 'public_key': wg_key(1)})
        self.i.enroll_wireguard({'operation': 'wireguard-enroll', 'token': self.t2, 'device': '2' * 32, 'public_key': wg_key(2)})
        data = self.i.accounts()
        data[self.id1]['devices']['a' * 32] = {'identity': self.names[0], 'enrolled': 1}
        data[self.id2]['devices']['b' * 32] = {'identity': self.names[1], 'enrolled': 1}
        self.i.write_json(self.i.ROOT / 'accounts.json', data)

        self.calls = []
        self.alive1 = True
        self.orig_run = self.i.run
        self.orig_sub = subprocess.run

        def fake_run(args):
            self.calls.append(list(args))
            if args[0] == 'openssl':
                return self.orig_run(args)
            if args[:2] == ['swanctl', '--list-sas']:
                s1 = f'list-sa event {{vpn {{uniqueid=11 state=ESTABLISHED remote-id={self.names[0]} child-sas {{c1 {{uniqueid=91}}}}}}}}\n' if self.alive1 else ''
                s2 = f'list-sa event {{vpn {{uniqueid=22 state=ESTABLISHED remote-id={self.names[1]} child-sas {{c2 {{uniqueid=92}}}}}}}}\n'
                return (s1 + s2 + 'list-sas reply {}').encode()
            return b''

        def fake_sub(args, **kw):
            if args[0] == 'openssl':
                return self.orig_sub(args, **kw)
            self.calls.append(list(args))
            if args[:2] == ['swanctl', '--terminate']:
                self.assertEqual(args, ['swanctl', '--terminate', '--ike-id', '11'])
                self.alive1 = False
                return subprocess.CompletedProcess(args, 0)
            if args == ['systemctl', 'is-active', '--quiet', 'evgenium-tunnel-rs-hsvds']:
                return subprocess.CompletedProcess(args, 0)
            return subprocess.CompletedProcess(args, 0)

        self.fake_run = fake_run
        self.fake_sub = fake_sub

    def test_reversible_suspension_preserves_permanent_pki_and_other_users(self):
        perm_index_before = (self.i.PKI / 'index.txt').read_bytes()
        perm_crl_before = self.i.permanent_crl_path().read_bytes()
        # Legacy competing files in /etc/swanctl/x509crl/ must be removed
        (self.i.CRL.parent / 'devices.pem').write_text('stale')
        (self.i.CRL.parent / 'suspended.pem').write_text('stale')

        # Suspend User 1 via Master Switch
        bdoc = billing.load_billing(self.i.billing_path())
        billing.set_manual_access(bdoc, self.id1, False)
        billing.save_billing(self.i.billing_path(), bdoc)

        with patch.object(self.i, 'run', side_effect=self.fake_run), patch.object(self.i.subprocess, 'run', side_effect=self.fake_sub):
            with self.i.locked():
                res = self.i.reconcile_access_locked()

        self.assertEqual(res['peers'], 1)
        self.assertTrue(res['crl_updated'])
        self.assertEqual(res['suspended_ike'], 1)
        # Only User 1 WG peer removed; User 2 stays connected
        self.assertNotIn(wg_key(1), self.peers)
        self.assertIn(wg_key(2), self.peers)
        # Permanent index.txt and devices-permanent.pem are completely untouched!
        self.assertEqual((self.i.PKI / 'index.txt').read_bytes(), perm_index_before)
        self.assertEqual(self.i.permanent_crl_path().read_bytes(), perm_crl_before)
        # Strictly one CRL file in crl/
        self.assertFalse((self.i.CRL.parent / 'devices.pem').exists())
        self.assertFalse((self.i.CRL.parent / 'suspended.pem').exists())
        # Merged runtime-crl.pem revokes ONLY User 1 cert, User 2 cert stays valid!
        r1 = subprocess.run(['openssl', 'verify', '-CAfile', str(self.i.PKI / 'ca.pem'), '-CRLfile', str(self.i.CRL), '-crl_check', str(self.certs[0])], capture_output=True)
        self.assertNotEqual(r1.returncode, 0)
        self.assertIn(b'certificate revoked', r1.stderr)
        subprocess.run(['openssl', 'verify', '-CAfile', str(self.i.PKI / 'ca.pem'), '-CRLfile', str(self.i.CRL), '-crl_check', str(self.certs[1])], check=True, capture_output=True)
        # devices-permanent.pem still accepts BOTH User 1 and User 2!
        subprocess.run(['openssl', 'verify', '-CAfile', str(self.i.PKI / 'ca.pem'), '-CRLfile', str(self.i.permanent_crl_path()), '-crl_check', str(self.certs[0])], check=True, capture_output=True)
        subprocess.run(['openssl', 'verify', '-CAfile', str(self.i.PKI / 'ca.pem'), '-CRLfile', str(self.i.permanent_crl_path()), '-crl_check', str(self.certs[1])], check=True, capture_output=True)
        # SIGHUP sent to evgenium-tunnel-rs-hsvds, NEVER restarted strongswan/diagnostic
        self.assertIn(['systemctl', 'kill', '-s', 'HUP', 'evgenium-tunnel-rs-hsvds'], self.calls)
        self.assertFalse(any(c[0] == 'systemctl' and c[1] == 'restart' for c in self.calls))
        # Enroll & port-authorize reject suspended User 1, while billing-status works!
        with self.assertRaisesRegex(PermissionError, 'access_disabled'):
            self.i.enroll_wireguard({'operation': 'wireguard-enroll', 'token': self.t1, 'device': '1' * 32, 'public_key': wg_key(1)})
        st = self.i.billing_status({'operation': 'billing-status', 'token': self.t1, 'device': '1' * 32})
        self.assertFalse(st['vpn_allowed'])
        self.assertEqual(st['status'], 'disabled_by_admin')

        # Re-enable User 1 -> merged runtime-crl.pem clears User 1, cert & WG peer restored!
        billing.set_manual_access(bdoc, self.id1, True)
        billing.save_billing(self.i.billing_path(), bdoc)
        self.calls.clear()
        with patch.object(self.i, 'run', side_effect=self.fake_run), patch.object(self.i.subprocess, 'run', side_effect=self.fake_sub):
            with self.i.locked():
                res2 = self.i.reconcile_access_locked()
        self.assertEqual(res2['peers'], 2)
        self.assertTrue(res2['crl_updated'])
        self.assertIn(wg_key(1), self.peers)
        subprocess.run(['openssl', 'verify', '-CAfile', str(self.i.PKI / 'ca.pem'), '-CRLfile', str(self.i.CRL), '-crl_check', str(self.certs[0])], check=True, capture_output=True)

    def _assert_crl_decision(self, crl_path, cert_path, expect_revoked):
        res = self.orig_sub(
            ['openssl', 'verify', '-CAfile', str(self.i.PKI / 'ca.pem'), '-CRLfile', str(crl_path), '-crl_check', str(cert_path)],
            capture_output=True,
        )
        if expect_revoked:
            self.assertNotEqual(res.returncode, 0, f'{cert_path.name} expected revoked in {crl_path.name}')
            self.assertIn(b'certificate revoked', res.stderr)
        else:
            self.assertEqual(res.returncode, 0, f'{cert_path.name} expected valid in {crl_path.name}: {res.stderr.decode()}')
        if shutil.which('pki'):
            pki_res = self.orig_sub(
                ['pki', '--verify', '-v', '2', '--cacert', str(self.i.PKI / 'ca.pem'), '--crl', str(crl_path), '--in', str(cert_path)],
                capture_output=True, text=True,
            )
            if expect_revoked:
                self.assertNotEqual(pki_res.returncode, 0, f'pki --verify expected revoked for {cert_path.name}')
                self.assertIn('revoked', (pki_res.stdout + pki_res.stderr).lower())
            else:
                self.assertEqual(pki_res.returncode, 0, f'pki --verify expected valid for {cert_path.name}: {pki_res.stdout}\n{pki_res.stderr}')

    def test_dual_crl_interleaving_rejects_both_with_openssl_and_pki(self):
        # Issue two additional accounts/certs (c2 and control c3) alongside self.certs[0] (c0) and self.certs[1] (c1)
        p = self.i.PKI
        extra_tokens = [self.i.issue('User Three'), self.i.issue('User Four')]
        data = self.i.accounts()
        extra_ids = [aid for aid in data if aid not in (self.id1, self.id2)]
        self.assertEqual(len(extra_ids), 2)
        id0, id1, id2, id3 = self.id1, self.id2, extra_ids[0], extra_ids[1]
        extra_names = ['device-' + 'c' * 24, 'device-' + 'd' * 24]
        for idx, (aid, ident, dev_ch) in enumerate(zip([id2, id3], extra_names, ['c', 'd']), start=2):
            cert = p / f'client-{idx}.pem'
            csr = p / f'{idx}.csr'
            key = p / f'{idx}.key'
            subprocess.run(['openssl', 'req', '-new', '-nodes', '-newkey', 'rsa:2048', '-subj', '/CN=' + ident, '-keyout', str(key), '-out', str(csr)], check=True, capture_output=True)
            subprocess.run(['openssl', 'ca', '-batch', '-config', str(p / 'ca.conf'), '-extensions', 'client', '-extfile', str(p / 'client.ext'), '-in', str(csr), '-out', str(cert)], check=True, capture_output=True)
            self.certs.append(cert)
            data[aid]['devices'][dev_ch * 32] = {'identity': ident, 'enrolled': 1}
        self.i.write_json(self.i.ROOT / 'accounts.json', data)
        c0, c1, c2, c3 = self.certs

        def fake_run_multi(args):
            self.calls.append(list(args))
            if args[0] == 'openssl':
                return self.orig_run(args)
            if args[:2] == ['swanctl', '--list-sas']:
                return b'list-sas reply {}'
            return b''

        def fake_sub_multi(args, **kw):
            if args[0] == 'openssl':
                return self.orig_sub(args, **kw)
            self.calls.append(list(args))
            return subprocess.CompletedProcess(args, 0)

        with patch.object(self.i, 'run', side_effect=fake_run_multi), patch.object(self.i.subprocess, 'run', side_effect=fake_sub_multi):
            # 1. Permanently revoke c0
            self.assertTrue(self.i.delete_account(id0)['deleted'])
            # 2. Billing-suspend c1
            bdoc = billing.load_billing(self.i.billing_path())
            billing.set_manual_access(bdoc, id1, False)
            billing.save_billing(self.i.billing_path(), bdoc)
            with self.i.locked():
                self.i.reconcile_access_locked()

            for cert, exp_rt, exp_perm in [(c0, True, True), (c1, True, False), (c2, False, False), (c3, False, False)]:
                self._assert_crl_decision(self.i.CRL, cert, exp_rt)
                self._assert_crl_decision(self.i.permanent_crl_path(), cert, exp_perm)

            # 3. Unsuspend c1
            billing.set_manual_access(bdoc, id1, True)
            billing.save_billing(self.i.billing_path(), bdoc)
            with self.i.locked():
                self.i.reconcile_access_locked()

            for cert, exp_rt, exp_perm in [(c0, True, True), (c1, False, False), (c2, False, False), (c3, False, False)]:
                self._assert_crl_decision(self.i.CRL, cert, exp_rt)
                self._assert_crl_decision(self.i.permanent_crl_path(), cert, exp_perm)

            # 4. Re-suspend c1, then permanently revoke c2
            billing.set_manual_access(bdoc, id1, False)
            billing.save_billing(self.i.billing_path(), bdoc)
            with self.i.locked():
                self.i.reconcile_access_locked()
            self.assertTrue(self.i.delete_account(id2)['deleted'])

        # Final proof: runtime-crl.pem rejects c0, c1, c2 and accepts c3; devices-permanent.pem rejects c0, c2 ONLY
        for cert, exp_rt, exp_perm in [(c0, True, True), (c1, True, False), (c2, True, True), (c3, False, False)]:
            self._assert_crl_decision(self.i.CRL, cert, exp_rt)
            self._assert_crl_decision(self.i.permanent_crl_path(), cert, exp_perm)
        self.assertEqual([f.name for f in self.i.CRL.parent.iterdir()], ['runtime-crl.pem'])

    def test_threading_issuer_server_handles_12_concurrent_clients_without_drops(self):
        sock_path = self.root / 'issuer.sock'
        srv = self.i.ThreadingIssuerServer(str(sock_path), self.i.Handler)
        srv.wireguard_only = False
        self.assertIsInstance(srv, socketserver.ThreadingUnixStreamServer)
        self.assertGreaterEqual(srv.request_queue_size, 32)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        barrier = threading.Barrier(12)
        results = []
        errors = []
        lock = threading.Lock()

        def worker(idx):
            try:
                barrier.wait(timeout=5)
                if idx % 2 == 0:
                    payload = {'operation': 'billing-status', 'token': self.t1, 'device': '1' * 32}
                else:
                    payload = {'operation': 'device', 'token': self.t2, 'device': '2' * 32, 'name': f'Device-{idx}'}
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                    s.settimeout(10)
                    s.connect(str(sock_path))
                    s.sendall(json.dumps(payload).encode() + b'\n')
                    line = s.makefile('rb').readline()
                resp = json.loads(line)
                with lock:
                    results.append(resp)
            except Exception as exc:
                with lock:
                    errors.append(exc)

        threads = [threading.Thread(target=worker, args=(idx,)) for idx in range(12)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=15)

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 12)
        self.assertTrue(all(r.get('ok') is True for r in results), results)

    def test_wireguard_socket_billing_status_and_admin_reconcile_root_check(self):
        # Restricted serve-wireguard socket serves billing-status even when suspended, gates port-authorize
        bdoc = billing.load_billing(self.i.billing_path())
        billing.set_manual_access(bdoc, self.id1, False)
        billing.save_billing(self.i.billing_path(), bdoc)

        for op, expect_ok in [('billing-status', True), ('port-authorize', False)]:
            handler = object.__new__(self.i.Handler)
            handler.server = SimpleNamespace(wireguard_only=True)
            handler.connection = MagicMock()
            handler.rfile = io.BytesIO(json.dumps({'operation': op, 'token': self.t1, 'device': '1' * 32}).encode() + b'\n')
            handler.wfile = io.BytesIO()
            with patch.object(self.i.time, 'sleep'):
                handler.handle()
            resp = json.loads(handler.wfile.getvalue())
            self.assertEqual(resp['ok'], expect_ok, op)
            if expect_ok:
                self.assertFalse(resp['billing']['vpn_allowed'])

        # Non-root peer cannot invoke admin-reconcile-access on issuer.sock
        handler = object.__new__(self.i.Handler)
        handler.server = SimpleNamespace(wireguard_only=False)
        handler.connection = MagicMock()
        handler.connection.getsockopt.return_value = struct.pack('3i', 123, 1000, 1000)
        handler.rfile = io.BytesIO(json.dumps({'operation': 'admin-reconcile-access', 'id': self.id1}).encode() + b'\n')
        handler.wfile = io.BytesIO()
        with patch.object(self.i, 'reconcile_access_locked') as rec, patch.object(self.i.time, 'sleep'):
            handler.handle()
            rec.assert_not_called()
        self.assertFalse(json.loads(handler.wfile.getvalue())['ok'])

    def test_diagnostic_collector_billing_endpoints(self):
        collector = load_module('collector_m10_test', SERVER / 'diagnostic_collector.py')
        for enrollment_mode in (True, False):
            for path in ('/billing', '/billing/status'):
                handler = object.__new__(collector.Handler)
                handler.server = SimpleNamespace(enrollment=enrollment_mode, direct_only=True)
                handler.path = path
                handler.connection = MagicMock()
                handler.connection.getpeercert.return_value = None if enrollment_mode else b'cert-der'
                body = json.dumps({'token': self.t1, 'device': '1' * 32}).encode()
                handler.headers = {'Content-Length': str(len(body))}
                handler.rfile = io.BytesIO(body)
                handler.reply = MagicMock()
                sock = MagicMock()
                sock.__enter__.return_value = sock
                sock.makefile.return_value = io.BytesIO(b'{"ok":true,"billing":{"vpn_allowed":false,"status":"disabled_by_admin"}}\n')
                with patch.object(collector.socket, 'socket', return_value=sock):
                    handler.do_POST()
                sent = json.loads(sock.sendall.call_args.args[0])
                self.assertEqual(sent['operation'], 'billing-status')
                handler.reply.assert_called_once_with(200, {'ok': True, 'billing': {'vpn_allowed': False, 'status': 'disabled_by_admin'}})

        # Invalid token returns 401
        handler = object.__new__(collector.Handler)
        handler.server = SimpleNamespace(enrollment=True, direct_only=True)
        handler.path = '/billing'
        body = json.dumps({'token': self.t1, 'device': '1' * 32}).encode()
        handler.headers = {'Content-Length': str(len(body))}
        handler.rfile = io.BytesIO(body)
        handler.reply = MagicMock()
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.makefile.return_value = io.BytesIO(b'{"ok":false,"error":"invalid_token_or_device"}\n')
        with patch.object(collector.socket, 'socket', return_value=sock):
            handler.do_POST()
        handler.reply.assert_called_once_with(401, {'ok': False, 'error': 'invalid_token_or_device'})


class DirectIngressBillingSyncTests(unittest.TestCase):
    def _setup_pki(self, root):
        pki = root / 'pki'
        pki.mkdir(parents=True)
        (pki / 'index.txt').touch()
        (pki / 'serial').write_text('1000\n')
        (pki / 'ca.conf').write_text(
            f'[ca]\ndefault_ca=ca_test\n[ca_test]\ndir={pki}\ndatabase=$dir/index.txt\n'
            f'new_certs_dir=$dir\nserial=$dir/serial\ncertificate=$dir/ca.pem\n'
            f'private_key=$dir/ca-key.pem\ndefault_md=sha256\ndefault_days=30\n'
            f'default_crl_days=30\ncrl_extensions=crl_ext\npolicy=names\nunique_subject=no\n'
            f'[names]\ncommonName=supplied\n[crl_ext]\nauthorityKeyIdentifier=keyid:always\n'
        )
        subprocess.run(
            ['openssl', 'req', '-new', '-x509', '-nodes', '-newkey', 'rsa:2048', '-days', '30',
             '-subj', '/CN=TestCA', '-keyout', str(pki / 'ca-key.pem'), '-out', str(pki / 'ca.pem')],
            check=True, capture_output=True,
        )
        certs = []
        for idx in range(3):
            cert = pki / f'c{idx}.pem'
            csr = pki / f'c{idx}.csr'
            key = pki / f'c{idx}.key'
            subprocess.run(['openssl', 'req', '-new', '-nodes', '-newkey', 'rsa:2048', '-subj', f'/CN=device-{"a" * 23}{idx}', '-keyout', str(key), '-out', str(csr)], check=True, capture_output=True)
            subprocess.run(['openssl', 'ca', '-batch', '-config', str(pki / 'ca.conf'), '-in', str(csr), '-out', str(cert)], check=True, capture_output=True)
            certs.append(cert)
        return pki, certs

    def _gencrl_with_certs(self, pki, revoked_indices, out_path):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            idx_file = td_path / 'index.txt'
            lines = []
            rev_utc = time.strftime('%y%m%d%H%M%SZ', time.gmtime())
            for row in (pki / 'index.txt').read_text().splitlines():
                cols = row.split('\t')
                serial = cols[3]
                if any(f'device-{"a" * 23}{i}' in cols[5] for i in revoked_indices):
                    lines.append(f'R\t{cols[1]}\t{rev_utc}\t{serial}\tunknown\t{cols[5]}')
            idx_file.write_text('\n'.join(lines) + ('\n' if lines else ''))
            conf = td_path / 'ca.conf'
            conf.write_text(
                f'[ca]\ndefault_ca=tmp_ca\n[tmp_ca]\ndatabase={idx_file}\n'
                f'certificate={pki / "ca.pem"}\nprivate_key={pki / "ca-key.pem"}\n'
                f'default_md=sha256\ndefault_crl_days=30\ncrl_extensions=crl_ext\n'
                f'[crl_ext]\nauthorityKeyIdentifier=keyid:always\n'
            )
            subprocess.run(['openssl', 'ca', '-batch', '-config', str(conf), '-gencrl', '-out', str(out_path)], check=True, capture_output=True)

    def test_revocation_sync_sends_single_merged_crl_and_permanent_crl(self):
        sync = load_module('revocation_sync_m10_test', ROOT / 'scripts/direct-ingress/revocation-sync.py')
        accounts_data = {
            'a' * 24: {'enabled': True, 'devices': {'1' * 32: {'identity': 'device-' + 'a' * 24}}},
            'b' * 24: {'enabled': True, 'devices': {'2' * 32: {'identity': 'device-' + 'b' * 24}}},
        }
        billing_data = {'schema': 1, 'accounts': {'a' * 24: {'manual_enabled': False, 'tariff': 'infinite', 'custom_days': {}, 'standard': None}}}

        def fake_exists(path):
            return str(path) in (
                '/var/lib/evgenium-enrollment/accounts.json',
                '/var/lib/evgenium-enrollment/billing.json',
                '/etc/swanctl/x509crl/runtime-crl.pem',
                '/var/lib/evgenium-enrollment/devices-permanent.pem',
            )

        def fake_read(path):
            if str(path) == '/var/lib/evgenium-enrollment/accounts.json':
                return json.dumps(accounts_data)
            if str(path) == '/var/lib/evgenium-enrollment/billing.json':
                return json.dumps(billing_data)
            if str(path) == '/etc/swanctl/x509crl/runtime-crl.pem':
                return '-----BEGIN X509 CRL-----\nMERGED\n-----END X509 CRL-----\n'
            if str(path) == '/var/lib/evgenium-enrollment/devices-permanent.pem':
                return '-----BEGIN X509 CRL-----\nPERM\n-----END X509 CRL-----\n'
            raise FileNotFoundError(path)

        with patch.object(sync.Path, 'exists', autospec=True, side_effect=fake_exists), \
                patch.object(sync.Path, 'read_text', autospec=True, side_effect=fake_read), \
                patch.object(sync, 'send_snapshot', return_value='public') as send:
            self.assertEqual(sync.sync(), 'public')
        payload = send.call_args.args[0]
        self.assertEqual(payload['disabled'], ['device-' + 'a' * 24])
        self.assertIn('MERGED', payload['crl'])
        self.assertIn('PERM', payload['permanent_crl'])
        self.assertNotIn('suspended_crl', payload)

    def test_revocation_import_writes_merged_and_permanent_crls_and_cleans_stale(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pki, _ = self._setup_pki(root)
            direct = root / 'direct'
            direct.mkdir()
            (direct / 'x509crl').mkdir()
            shutil.copy(pki / 'ca.pem', direct / 'ca.pem')
            # Stale pre-remediation files that must be cleaned
            (direct / 'suspended.pem').write_text('stale')
            (direct / 'runtime-crl.pem').write_text('stale')
            (direct / 'x509crl' / 'suspended.pem').write_text('stale')

            merged_src = root / 'merged.pem'
            perm_src = root / 'perm.pem'
            self._gencrl_with_certs(pki, [0, 1], merged_src)
            self._gencrl_with_certs(pki, [0], perm_src)

            payload = {
                'issued': int(time.time()),
                'disabled': ['device-' + 'a' * 24],
                'crl': merged_src.read_text(),
                'permanent_crl': perm_src.read_text(),
            }
            runner = (
                "import pathlib, runpy, sys\n"
                "orig = pathlib.Path\n"
                "target = orig(sys.argv[1])\n"
                "def pathed(*args, **kwargs):\n"
                "    if args:\n"
                "        s = str(args[0])\n"
                "        if s == '/etc/evgenium-direct':\n"
                "            return target\n"
                "        if s.startswith('/etc/evgenium-direct/'):\n"
                "            return target / s.removeprefix('/etc/evgenium-direct/')\n"
                "    return orig(*args, **kwargs)\n"
                "pathlib.Path = pathed\n"
                "runpy.run_path(sys.argv[2], run_name='__main__')\n"
            )
            res = subprocess.run(
                [sys.executable, '-c', runner, str(direct), str(ROOT / 'scripts/direct-ingress/revocation-import.py')],
                input=json.dumps(payload).encode(),
                capture_output=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr.decode())
            self.assertEqual(res.stdout.decode().strip(), 'accepted')
            self.assertEqual((direct / 'devices.pem').read_text(), payload['crl'])
            self.assertEqual((direct / 'devices-permanent.pem').read_text(), payload['permanent_crl'])
            self.assertFalse((direct / 'suspended.pem').exists())
            self.assertFalse((direct / 'runtime-crl.pem').exists())
            self.assertFalse((direct / 'x509crl' / 'suspended.pem').exists())

            # Legacy suspended_crl field must be rejected
            bad_payload = {**payload, 'issued': int(time.time()) + 1, 'suspended_crl': perm_src.read_text()}
            bad_res = subprocess.run(
                [sys.executable, '-c', runner, str(direct), str(ROOT / 'scripts/direct-ingress/revocation-import.py')],
                input=json.dumps(bad_payload).encode(),
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(bad_res.returncode, 0)
            self.assertEqual((direct / 'devices.pem').read_text(), payload['crl'])

    def _run_watch_cycles(self, direct, on_sleep):
        watch_path = ROOT / 'scripts/direct-ingress/revocation-watch.py'
        calls = []
        orig_sub_run = subprocess.run
        orig_path = Path
        tick = {'n': 0}

        class StopWatch(BaseException):
            pass

        def pathed(*args, **kwargs):
            if args:
                s = str(args[0])
                if s == '/etc/evgenium-direct':
                    return direct
                if s.startswith('/etc/evgenium-direct/'):
                    return direct / s.removeprefix('/etc/evgenium-direct/')
            return orig_path(*args, **kwargs)

        def fake_sub_run(args, **kwargs):
            if args and args[0] == 'openssl':
                return orig_sub_run(args, **kwargs)
            calls.append(list(args))
            if len(args) >= 4 and args[3] == 'swanctl' and '--list-sas' in args:
                return subprocess.CompletedProcess(args, 0, 'list-sas reply {}\n', '')
            return subprocess.CompletedProcess(args, 0, '', '')

        def fake_sleep(secs):
            if secs < 1.9:
                return
            tick['n'] += 1
            on_sleep(tick['n'], StopWatch)

        with patch('pathlib.Path', side_effect=pathed), \
                patch('subprocess.run', side_effect=fake_sub_run), \
                patch('time.sleep', side_effect=fake_sleep):
            try:
                runpy.run_path(str(watch_path), run_name='__main__')
            except StopWatch:
                pass
        return calls

    def test_revocation_watch_cold_start_and_bootstrap_zero_restarts_until_perm_serial_changes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pki, _ = self._setup_pki(root)

            # Case 1: Pre-M10 cold start (devices.pem with [c0], no devices-permanent.pem),
            # then M10 bootstrap creates devices-permanent.pem=[c0] + merged devices.pem=[c0, c1].
            # Expect ZERO systemctl try-restart calls!
            direct1 = root / 'direct1'
            direct1.mkdir()
            self._gencrl_with_certs(pki, [0], direct1 / 'devices.pem')
            (direct1 / 'revocations.json').write_text(json.dumps({'issued': int(time.time()), 'disabled': []}))

            calls1 = self._run_watch_cycles(direct1, lambda n, exc: (
                (self._gencrl_with_certs(pki, [0], direct1 / 'devices-permanent.pem'),
                 self._gencrl_with_certs(pki, [0, 1], direct1 / 'devices.pem'))
                if n == 1 else (_ for _ in ()).throw(exc())
            ))
            self.assertFalse(any(c[:2] == ['systemctl', 'try-restart'] for c in calls1), calls1)
            self.assertTrue(any('swanctl' in c and '--load-creds' in c for c in calls1), calls1)
            self.assertIn(['systemctl', 'kill', '-s', 'HUP', 'evgenium-direct-evgt-rs'], calls1)

            # Case 2: Restarting watch when devices-permanent.pem already exists does NOT try-restart
            calls2 = self._run_watch_cycles(direct1, lambda n, exc: (_ for _ in ()).throw(exc()))
            self.assertFalse(any(c[:2] == ['systemctl', 'try-restart'] for c in calls2), calls2)

            # Case 3: Genuine new permanent serial (c2) in devices-permanent.pem DOES trigger try-restart!
            calls3 = self._run_watch_cycles(direct1, lambda n, exc: (
                (self._gencrl_with_certs(pki, [0, 2], direct1 / 'devices-permanent.pem'),
                 self._gencrl_with_certs(pki, [0, 1, 2], direct1 / 'devices.pem'))
                if n == 1 else (_ for _ in ()).throw(exc())
            ))
            for unit in ('evgenium-direct-tls', 'evgenium-direct-health', 'evgenium-direct-evgt'):
                self.assertIn(['systemctl', 'try-restart', unit], calls3)
            self.assertIn(['systemctl', 'kill', '-s', 'HUP', 'evgenium-direct-evgt-rs'], calls3)


if __name__ == '__main__':
    unittest.main()
