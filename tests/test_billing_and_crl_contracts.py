"""Deterministic regression tests for billing calendar edges, corruption fail-closed handling, CRL, and Estonia sync.

Uses stdlib + unittest.mock + openssl CLI only (NO flask import) so CI runs without flask.
"""
from datetime import date, datetime, timedelta, timezone
import fcntl
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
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
if str(SERVER) not in sys.path:
    sys.path.insert(0, str(SERVER))

import billing


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class BillingCalendarAndCorruptionContractTests(unittest.TestCase):
    def test_leap_year_month_end_and_feb29_anchors(self):
        # Non-leap Jan 31 -> Feb 28 -> Mar 31
        self.assertEqual(billing.add_one_month(date(2025, 1, 31), 31), date(2025, 2, 28))
        self.assertEqual(billing.add_one_month(date(2025, 2, 28), 31), date(2025, 3, 31))

        # Leap Jan 31 -> Feb 29 -> Mar 31
        self.assertEqual(billing.add_one_month(date(2024, 1, 31), 31), date(2024, 2, 29))
        self.assertEqual(billing.add_one_month(date(2024, 2, 29), 31), date(2024, 3, 31))

        # Leap Feb 29 without larger anchor -> Mar 29 -> Apr 29
        d1 = billing.add_one_month(date(2024, 2, 29))
        d2 = billing.add_one_month(d1, 29)
        self.assertEqual(d1, date(2024, 3, 29))
        self.assertEqual(d2, date(2024, 4, 29))

        # Standard started on 2024-02-29 anchors at 29 across March & April, and clamps to Feb 28 in 2025
        doc = {'schema': 1, 'accounts': {}}
        aid = 'a' * 24
        st = billing.start_standard(doc, aid, today=date(2024, 2, 29))
        self.assertEqual(st['paid_until'], '2024-03-28')
        self.assertEqual(st['next_payment_date'], '2024-03-29')
        self.assertEqual(st['grace_until'], '2024-04-28')
        self.assertEqual(doc['accounts'][aid]['standard']['anchor_day'], 29)

        # Leap Jan 31 standard -> paid_through Feb 28, grace_start Feb 29, grace_end_excl Mar 31
        doc_leap = {'schema': 1, 'accounts': {}}
        st_leap = billing.start_standard(doc_leap, aid, today=date(2024, 1, 31))
        self.assertEqual(st_leap['paid_until'], '2024-02-28')
        self.assertEqual(st_leap['next_payment_date'], '2024-02-29')
        self.assertEqual(st_leap['grace_until'], '2024-03-30')
        st_leap2 = billing.mark_paid(doc_leap, aid, today=date(2024, 2, 29))
        self.assertEqual(st_leap2['paid_until'], '2024-03-30')
        self.assertEqual(st_leap2['next_payment_date'], '2024-03-31')

    def test_msk_midnight_utc_boundary_rollover(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = 'b' * 24
        billing.start_standard(doc, aid, today=date(2026, 11, 9))
        # paid_through = 2026-12-08, grace_start = 2026-12-09
        real_datetime = datetime

        class FakeDateTime:
            current_utc = real_datetime(2026, 12, 8, 20, 59, 59, tzinfo=timezone.utc)

            @classmethod
            def now(cls, tz=None):
                return cls.current_utc.astimezone(tz) if tz else cls.current_utc.replace(tzinfo=None)

        with patch.object(billing, 'datetime', FakeDateTime):
            # 2026-12-08T20:59:59Z == 2026-12-08T23:59:59+03:00 (still paid)
            self.assertEqual(billing.msk_today(), date(2026, 12, 8))
            st_before = billing.evaluate_account(doc, aid)
            self.assertEqual(st_before['today'], '2026-12-08')
            self.assertEqual(st_before['status'], 'active_paid')
            self.assertEqual(st_before['remaining_days'], 1)

            # 2026-12-08T21:00:00Z == 2026-12-09T00:00:00+03:00 (rolled into grace)
            FakeDateTime.current_utc = real_datetime(2026, 12, 8, 21, 0, 0, tzinfo=timezone.utc)
            self.assertEqual(billing.msk_today(), date(2026, 12, 9))
            st_after = billing.evaluate_account(doc, aid)
            self.assertEqual(st_after['today'], '2026-12-09')
            self.assertEqual(st_after['status'], 'grace_unpaid')
            self.assertTrue(st_after['in_grace'])
            self.assertEqual(st_after['remaining_days'], 0)

    def test_standard_off_overrides_cleared_by_mark_paid_and_add_month(self):
        aid = 'c' * 24
        today = date(2026, 12, 1)

        # 1) mark_paid clears 'off' on today and interior future days inside [ref, new_paid_through]
        doc1 = {'schema': 1, 'accounts': {}}
        billing.start_standard(doc1, aid, today=today)
        billing.toggle_day(doc1, aid, '2026-12-01', state='off', today=today)
        billing.toggle_day(doc1, aid, '2026-12-15', state='off', today=today)
        billing.toggle_day(doc1, aid, '2027-01-10', state='off', today=today)
        billing.toggle_day(doc1, aid, '2027-02-05', state='off', today=today)
        st1 = billing.mark_paid(doc1, aid, today=today)
        self.assertTrue(st1['vpn_allowed'])
        self.assertEqual(st1['status'], 'active_paid')
        self.assertEqual(st1['paid_until'], '2027-01-31')
        self.assertNotEqual(doc1['accounts'][aid]['custom_days'].get('2026-12-01'), 'off')
        self.assertNotEqual(doc1['accounts'][aid]['custom_days'].get('2026-12-15'), 'off')
        self.assertEqual(doc1['accounts'][aid]['custom_days'].get('2027-01-10'), 'paid')
        self.assertEqual(doc1['accounts'][aid]['custom_days'].get('2027-02-05'), 'off')

        # 2) add_month ALSO clears 'off' across [ref, new_paid_through]
        doc2 = {'schema': 1, 'accounts': {}}
        billing.start_standard(doc2, aid, today=today)
        billing.toggle_day(doc2, aid, '2026-12-01', state='off', today=today)
        billing.toggle_day(doc2, aid, '2026-12-15', state='off', today=today)
        billing.toggle_day(doc2, aid, '2027-01-15', state='off', today=today)
        billing.toggle_day(doc2, aid, '2027-02-05', state='off', today=today)
        st2 = billing.add_month(doc2, aid, today=today)
        self.assertTrue(st2['vpn_allowed'])
        self.assertEqual(st2['status'], 'active_paid')
        self.assertEqual(st2['paid_until'], '2027-01-31')
        self.assertNotIn('off', {
            k: v for k, v in doc2['accounts'][aid]['custom_days'].items()
            if '2026-12-01' <= k <= '2027-01-31'
        }.values())
        self.assertEqual(doc2['accounts'][aid]['custom_days'].get('2027-02-05'), 'off')
        day_map2 = {d['date']: d['state'] for d in st2['calendar']['days']}
        self.assertEqual(day_map2['2026-12-01'], 'paid')
        self.assertEqual(day_map2['2026-12-15'], 'paid')

    def test_standard_toggle_day_and_add_days_preserve_anchor_day_31(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = 'd' * 24
        jan31 = date(2026, 1, 31)
        st0 = billing.start_standard(doc, aid, today=jan31)
        self.assertEqual(doc['accounts'][aid]['standard']['anchor_day'], 31)
        self.assertEqual(st0['paid_until'], '2026-02-27')
        self.assertEqual(st0['next_payment_date'], '2026-02-28')
        self.assertEqual(st0['grace_until'], '2026-03-30')

        # add_days crosses into Feb 28 (grace_start becomes Mar 1), must NOT clobber anchor_day=31
        st1 = billing.add_days(doc, aid, days=1, today=jan31)
        self.assertEqual(doc['accounts'][aid]['standard']['anchor_day'], 31)
        self.assertEqual(st1['paid_until'], '2026-02-28')
        self.assertEqual(st1['next_payment_date'], '2026-03-01')
        self.assertEqual(st1['grace_until'], '2026-04-29')

        # toggle_day on pt+1 advances pt to Mar 1 while preserving anchor_day=31
        st2 = billing.toggle_day(doc, aid, '2026-03-01', state='paid', today=jan31)
        self.assertEqual(doc['accounts'][aid]['standard']['anchor_day'], 31)
        self.assertEqual(st2['paid_until'], '2026-03-01')
        self.assertEqual(st2['grace_until'], '2026-04-29')

        # toggle_day('off') on pt shrinks pt back to Feb 28 while preserving anchor_day=31
        st3 = billing.toggle_day(doc, aid, '2026-03-01', state='off', today=jan31)
        self.assertEqual(doc['accounts'][aid]['standard']['anchor_day'], 31)
        self.assertEqual(st3['paid_until'], '2026-02-28')
        self.assertEqual(st3['grace_until'], '2026-04-29')

        # Subsequent add_month uses preserved anchor_day=31 -> add_one_month(2026-03-01, 31) = 2026-04-30 -> paid_until 2026-04-29
        st4 = billing.add_month(doc, aid, today=jan31)
        self.assertEqual(doc['accounts'][aid]['standard']['anchor_day'], 31)
        self.assertEqual(st4['paid_until'], '2026-04-29')
        self.assertEqual(st4['next_payment_date'], '2026-04-30')

    def test_standard_interior_off_and_explicit_paid_match_calendar(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = 'e' * 24
        dec01 = date(2026, 12, 1)
        billing.start_standard(doc, aid, today=dec01)
        # paid_through = 2026-12-31; mark interior 2026-12-05 as 'off'
        billing.toggle_day(doc, aid, '2026-12-05', state='off', today=dec01)

        st1 = billing.evaluate_account(doc, aid, today=dec01)
        self.assertTrue(st1['vpn_allowed'])
        self.assertEqual(st1['status'], 'active_paid')
        self.assertEqual(st1['paid_until'], '2026-12-04')
        self.assertEqual(st1['remaining_days'], 4)
        cal1 = {d['date']: d['state'] for d in st1['calendar']['days']}
        contiguous_cal = 0
        for d in range(1, 32):
            if cal1[f'2026-12-{d:02d}'] == 'paid':
                contiguous_cal += 1
            else:
                break
        self.assertEqual(st1['remaining_days'], contiguous_cal)
        self.assertEqual(cal1['2026-12-05'], 'off')

        # On the 'off' day itself -> suspended_calendar with paid_until=None, remaining_days=0
        st_off = billing.evaluate_account(doc, aid, today=date(2026, 12, 5))
        self.assertFalse(st_off['vpn_allowed'])
        self.assertEqual(st_off['status'], 'suspended_calendar')
        self.assertIsNone(st_off['paid_until'])
        self.assertEqual(st_off['remaining_days'], 0)

        # Explicit 'paid' override on a grace day activates that day and contiguous run
        doc2 = {'schema': 1, 'accounts': {}}
        billing.start_standard(doc2, aid, today=date(2026, 11, 1))
        # std_pt = 2026-11-30, grace = 2026-12-01..2026-12-31
        billing.toggle_day(doc2, aid, '2026-12-01', state='paid', today=date(2026, 12, 1))
        billing.toggle_day(doc2, aid, '2026-12-02', state='paid', today=date(2026, 12, 1))
        st_grace_paid = billing.evaluate_account(doc2, aid, today=date(2026, 12, 1))
        self.assertTrue(st_grace_paid['vpn_allowed'])
        self.assertEqual(st_grace_paid['status'], 'active_paid')
        self.assertFalse(st_grace_paid['in_grace'])
        self.assertEqual(st_grace_paid['paid_until'], '2026-12-02')
        self.assertEqual(st_grace_paid['remaining_days'], 2)

        # Contiguous explicit 'paid' extension past std_pt without mutating std_pt
        doc3 = {'schema': 1, 'accounts': {}}
        billing.start_standard(doc3, aid, today=dec01)
        doc3['accounts'][aid]['custom_days']['2027-01-01'] = 'paid'
        doc3['accounts'][aid]['custom_days']['2027-01-02'] = 'paid'
        st_ext = billing.evaluate_account(doc3, aid, today=dec01, month='2027-01')
        self.assertEqual(st_ext['paid_until'], '2027-01-02')
        self.assertEqual(st_ext['remaining_days'], 33)
        cal_ext = {d['date']: d['state'] for d in st_ext['calendar']['days']}
        self.assertEqual(cal_ext['2027-01-01'], 'paid')
        self.assertEqual(cal_ext['2027-01-02'], 'paid')
        self.assertEqual(cal_ext['2027-01-03'], 'grace')

    def test_custom_tariff_today_off_with_future_paid_and_gaps_and_pruning(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = 'f' * 24
        today = date(2026, 12, 9)
        billing.set_tariff(doc, aid, 'custom', today=today)
        billing.toggle_day(doc, aid, '2026-12-10', state='paid', today=today)
        billing.toggle_day(doc, aid, '2026-12-11', state='paid', today=today)

        # Today is off even though future days are paid -> paid_until MUST be None and remaining_days == 0
        st_off = billing.evaluate_account(doc, aid, today=today)
        self.assertFalse(st_off['vpn_allowed'])
        self.assertEqual(st_off['status'], 'suspended_calendar')
        self.assertIsNone(st_off['paid_until'])
        self.assertEqual(st_off['remaining_days'], 0)

        # Today paid, tomorrow off, day+2 paid -> contiguous run is only 1 day (today)
        billing.toggle_day(doc, aid, '2026-12-09', state='paid', today=today)
        billing.toggle_day(doc, aid, '2026-12-10', state='off', today=today)
        st_gap = billing.evaluate_account(doc, aid, today=today)
        self.assertTrue(st_gap['vpn_allowed'])
        self.assertEqual(st_gap['status'], 'active_custom')
        self.assertEqual(st_gap['paid_until'], '2026-12-09')
        self.assertEqual(st_gap['remaining_days'], 1)

        # Pruning when custom_days > 4000 prefers old 'off' entries first
        custom_days = doc['accounts'][aid]['custom_days']
        for i in range(4050):
            d = date(2020, 1, 1) + timedelta(days=i)
            if d == today:
                continue
            custom_days[d.isoformat()] = 'off' if i < 200 else 'paid'
        self.assertGreater(len(custom_days), billing.MAX_CUSTOM_DAYS)
        billing.toggle_day(doc, aid, '2026-12-12', state='paid', today=today)
        self.assertLessEqual(len(doc['accounts'][aid]['custom_days']), billing.MAX_CUSTOM_DAYS)
        self.assertNotIn('2020-01-01', doc['accounts'][aid]['custom_days'])
        self.assertEqual(doc['accounts'][aid]['custom_days'].get('2026-12-09'), 'paid')

    def test_tariff_switch_matrix_and_grace_unpaid_expiration(self):
        doc = {'schema': 1, 'accounts': {}}
        aid = '1' * 24
        t0 = date(2026, 12, 1)

        # infinite -> standard
        st = billing.set_tariff(doc, aid, 'standard', today=t0)
        self.assertEqual(st['tariff'], 'standard')
        self.assertEqual(st['status'], 'active_paid')
        self.assertEqual(st['paid_until'], '2026-12-31')

        # standard -> custom (retains contiguous paid range)
        st = billing.set_tariff(doc, aid, 'custom', today=t0)
        self.assertEqual(st['tariff'], 'custom')
        self.assertEqual(st['status'], 'active_custom')
        self.assertEqual(st['remaining_days'], 31)

        # custom -> standard (preserves existing standard schedule)
        st = billing.set_tariff(doc, aid, 'standard', today=t0)
        self.assertEqual(st['tariff'], 'standard')
        self.assertEqual(st['status'], 'active_paid')

        # standard -> infinite
        st = billing.set_tariff(doc, aid, 'infinite', today=t0)
        self.assertEqual(st['tariff'], 'infinite')
        self.assertEqual(st['status'], 'active_infinite')
        self.assertIsNone(st['remaining_days'])

        # infinite -> custom
        st = billing.set_tariff(doc, aid, 'custom', today=t0)
        self.assertEqual(st['tariff'], 'custom')
        self.assertEqual(st['status'], 'active_custom')

        # custom -> infinite
        st = billing.set_tariff(doc, aid, 'infinite', today=t0)
        self.assertEqual(st['tariff'], 'infinite')
        self.assertEqual(st['status'], 'active_infinite')

        # Switch back to standard and verify grace_unpaid exact boundary expiration:
        # paid_through = 2026-12-31, grace_start = 2027-01-01, grace_end_excl = 2027-02-01
        billing.set_tariff(doc, aid, 'standard', today=t0)
        st_last_grace = billing.evaluate_account(doc, aid, today=date(2027, 1, 31))
        self.assertEqual(st_last_grace['status'], 'grace_unpaid')
        self.assertTrue(st_last_grace['vpn_allowed'])
        self.assertTrue(st_last_grace['in_grace'])
        self.assertEqual(st_last_grace['grace_until'], '2027-01-31')

        st_expired = billing.evaluate_account(doc, aid, today=date(2027, 2, 1))
        self.assertEqual(st_expired['status'], 'suspended_unpaid')
        self.assertFalse(st_expired['vpn_allowed'])
        self.assertFalse(st_expired['in_grace'])
        self.assertTrue(st_expired['unpaid_notice'])

    def test_load_billing_default_vs_corrupt_and_save_billing_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            missing = root / 'billing.json'
            self.assertEqual(billing.load_billing(missing), {'schema': 1, 'accounts': {}})

            bad_cases = [
                b'{not-json',
                b'\xff\xfe\xfd',
                b'[]',
                b'"string"',
                b'{"schema":1,"accounts":[]}',
                json.dumps({'schema': 1, 'accounts': {'a' * 24: {'updated_at': 'bad'}}}).encode(),
                json.dumps({'schema': 1, 'accounts': {'a' * 24: {'updated_at': True}}}).encode(),
                json.dumps({'schema': 1, 'accounts': {'a' * 24: {'updated_at': False}}}).encode(),
            ]
            corrupt_path = root / 'corrupt.json'
            for idx, raw in enumerate(bad_cases):
                with self.subTest(case=idx):
                    corrupt_path.write_bytes(raw)
                    with self.assertRaises(billing.BillingCorruptError):
                        billing.load_billing(corrupt_path)

            # save_billing preserves 0o600 and leaves no PID/TID temp file
            doc = {'schema': 1, 'accounts': {'a' * 24: billing.default_record()}}
            old_umask = os.umask(0o000)
            try:
                billing.save_billing(missing, doc)
            finally:
                os.umask(old_umask)
            self.assertEqual(missing.stat().st_mode & 0o777, 0o600)
            self.assertEqual([p.name for p in root.iterdir() if '.new.' in p.name], [])

            # Failure during os.replace cleans up PID/TID temp file
            with patch.object(billing.os, 'replace', side_effect=OSError('disk full')):
                with self.assertRaises(OSError):
                    billing.save_billing(missing, doc)
            self.assertEqual([p.name for p in root.iterdir() if '.new.' in p.name], [])


class CryptoCrlAndEstoniaSyncContractTests(unittest.TestCase):
    def _setup_pki(self, root, issue_certs=1):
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
             '-subj', '/CN=TestCA',
             '-addext', 'basicConstraints=critical,CA:TRUE',
             '-addext', 'keyUsage=critical,keyCertSign,cRLSign',
             '-keyout', str(pki / 'ca-key.pem'), '-out', str(pki / 'ca.pem')],
            check=True, capture_output=True,
        )
        certs = []
        (pki / 'client.ext').write_text(
            '[client]\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=clientAuth\n'
        )
        for idx in range(issue_certs):
            cert = pki / f'c{idx}.pem'
            csr = pki / f'c{idx}.csr'
            key = pki / f'c{idx}.key'
            ident = f'device-{"a" * 23}{idx}'
            subprocess.run(['openssl', 'req', '-new', '-nodes', '-newkey', 'rsa:2048', '-subj', f'/CN={ident}', '-keyout', str(key), '-out', str(csr)], check=True, capture_output=True)
            subprocess.run(['openssl', 'ca', '-batch', '-config', str(pki / 'ca.conf'), '-extensions', 'client', '-extfile', str(pki / 'client.ext'), '-in', str(csr), '-out', str(cert)], check=True, capture_output=True)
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

    def test_cold_start_openssl_gencrl_and_sync_suspended_crl_on_empty_pki(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pki, _ = self._setup_pki(root, issue_certs=0)
            self.assertEqual((pki / 'index.txt').read_text(), '')

            # Direct cold-start openssl ca -gencrl on empty PKI/index.txt succeeds
            cold_crl = root / 'cold.pem'
            res = subprocess.run(
                ['openssl', 'ca', '-batch', '-config', str(pki / 'ca.conf'), '-gencrl', '-out', str(cold_crl)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            ver = subprocess.run(
                ['openssl', 'crl', '-in', str(cold_crl), '-CAfile', str(pki / 'ca.pem'), '-verify', '-noout'],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(ver.returncode, 0, ver.stderr)

            # sync_suspended_crl initializes both devices-permanent.pem and runtime-crl.pem from cold state
            issuer = load_module('issuer_cold_crl_test', SERVER / 'token_issuer.py')
            issuer.ROOT = root / 'enrollment'
            issuer.PKI = pki
            issuer.CRL = root / 'crl' / 'runtime-crl.pem'
            orig_run = issuer.run
            orig_sub = subprocess.run

            def fake_run(args):
                if args and args[0] == 'openssl':
                    return orig_run(args)
                return b'list-sas reply {}\n'

            def fake_sub(args, **kw):
                if args and args[0] == 'openssl':
                    return orig_sub(args, **kw)
                return subprocess.CompletedProcess(args, 0, '', '')

            with patch.object(issuer, 'run', side_effect=fake_run), patch.object(issuer.subprocess, 'run', side_effect=fake_sub):
                out1 = issuer.sync_suspended_crl(set())
                self.assertEqual(out1, {'crl_updated': True, 'suspended_ike': 0})
                self.assertTrue(issuer.permanent_crl_path().exists())
                self.assertTrue(issuer.CRL.exists())
                out2 = issuer.sync_suspended_crl(set())
                self.assertEqual(out2, {'crl_updated': False, 'suspended_ike': 0})

                # Issue a client cert, suspend it via _build_merged_crl, and verify permanent vs runtime separation
                ident = 'device-' + 'a' * 24
                cert = pki / 'c0.pem'
                csr = pki / 'c0.csr'
                key = pki / 'c0.key'
                (pki / 'client.ext').write_text(
                    '[client]\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=clientAuth\n'
                )
                subprocess.run(['openssl', 'req', '-new', '-nodes', '-newkey', 'rsa:2048', '-subj', f'/CN={ident}', '-keyout', str(key), '-out', str(csr)], check=True, capture_output=True)
                subprocess.run(['openssl', 'ca', '-batch', '-config', str(pki / 'ca.conf'), '-extensions', 'client', '-extfile', str(pki / 'client.ext'), '-in', str(csr), '-out', str(cert)], check=True, capture_output=True)
                perm_before = issuer.permanent_crl_path().read_bytes()
                idx_before = (pki / 'index.txt').read_text()
                self.assertTrue(idx_before.startswith('V\t'))

                self.assertTrue(issuer._build_merged_crl({ident}, issuer.CRL, force_advance=False))
                self.assertEqual(issuer.permanent_crl_path().read_bytes(), perm_before)
                self.assertEqual((pki / 'index.txt').read_text(), idx_before)
                rt_v = orig_sub(['openssl', 'verify', '-CAfile', str(pki / 'ca.pem'), '-CRLfile', str(issuer.CRL), '-crl_check', str(cert)], capture_output=True)
                self.assertNotEqual(rt_v.returncode, 0)
                self.assertIn(b'certificate revoked', rt_v.stderr)
                perm_v = orig_sub(['openssl', 'verify', '-CAfile', str(pki / 'ca.pem'), '-CRLfile', str(issuer.permanent_crl_path()), '-crl_check', str(cert)], capture_output=True)
                self.assertEqual(perm_v.returncode, 0, perm_v.stderr)

    def test_token_issuer_handler_and_cli_billing_disabled_and_corrupt_contracts(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            issuer = load_module('issuer_contract_test', SERVER / 'token_issuer.py')
            issuer.ROOT = root / 'enrollment'
            issuer.ROOT.mkdir(mode=0o700, parents=True)
            issuer.PKI = root / 'pki'
            issuer.PKI.mkdir()
            issuer.CRL = root / 'crl' / 'runtime-crl.pem'
            issuer.CRL.parent.mkdir()
            issuer.wireguard.CONFIG = root / 'wg.json'
            issuer.write_json(issuer.wireguard.CONFIG, {
                'interface': 'evg-clients', 'subnet': '10.78.0.0/24',
                'public_key': 'A' * 43 + '=', 'endpoint': '195.209.211.163:51820',
            })

            token = issuer.issue('Contract User')
            data = issuer.accounts()
            aid = next(iter(data))
            dev = 'a' * 32
            data[aid]['device_names'] = {dev: {'number': 1, 'name': 'Устройство-1'}}
            issuer.write_json(issuer.ROOT / 'accounts.json', data)

            bdoc = billing.load_billing(issuer.billing_path())
            billing.set_manual_access(bdoc, aid, False)
            billing.save_billing(issuer.billing_path(), bdoc)

            def call_handler(payload, wireguard_only=False, uid=0):
                h = object.__new__(issuer.Handler)
                h.server = SimpleNamespace(wireguard_only=wireguard_only)
                h.connection = MagicMock()
                h.connection.getsockopt.return_value = struct.pack('3i', 1, uid, uid)
                h.rfile = io.BytesIO(json.dumps(payload).encode() + b'\n')
                h.wfile = io.BytesIO()
                with patch.object(issuer.time, 'sleep'):
                    h.handle()
                return json.loads(h.wfile.getvalue())

            # Suspended enroll -> billing_disabled (NOT invalid_token_or_device)
            csr = '-----BEGIN CERTIFICATE REQUEST-----\n' + ('A' * 120) + '\n-----END CERTIFICATE REQUEST-----\n'
            resp_ike = call_handler({'token': token, 'device': dev, 'csr': csr}, wireguard_only=False)
            self.assertEqual(resp_ike, {'ok': False, 'error': 'billing_disabled'})

            wg_pub = 'AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE='
            resp_wg = call_handler({'operation': 'wireguard-enroll', 'token': token, 'device': dev, 'public_key': wg_pub}, wireguard_only=True)
            self.assertEqual(resp_wg, {'ok': False, 'error': 'billing_disabled'})

            resp_port = call_handler({'operation': 'port-authorize', 'token': token, 'device': dev}, wireguard_only=True)
            self.assertEqual(resp_port, {'ok': False, 'error': 'billing_disabled'})

            # Corrupt billing.json -> billing_corrupt in Handler and fail-closed in sync-access / sync-wireguard
            issuer.billing_path().write_text('{corrupt-json')
            for payload, wg_only in [
                ({'operation': 'billing-status', 'token': token, 'device': dev}, False),
                ({'token': token, 'device': dev, 'csr': csr}, False),
                ({'operation': 'wireguard-enroll', 'token': token, 'device': dev, 'public_key': wg_pub}, True),
                ({'operation': 'admin-reconcile-access', 'id': aid}, False),
            ]:
                self.assertEqual(call_handler(payload, wireguard_only=wg_only), {'ok': False, 'error': 'billing_corrupt'})

            with patch.object(issuer.wireguard, 'sync') as wg_sync, patch.object(issuer, 'sync_suspended_crl') as crl_sync:
                with patch.object(sys, 'argv', ['token_issuer.py', 'sync-access']):
                    with self.assertRaises(issuer.billing.BillingCorruptError):
                        issuer.main()
                with patch.object(sys, 'argv', ['token_issuer.py', 'sync-wireguard']):
                    with self.assertRaises(issuer.billing.BillingCorruptError):
                        issuer.main()
                wg_sync.assert_not_called()
                crl_sync.assert_not_called()

    def test_revocation_sync_fails_closed_on_corrupt_billing_json(self):
        sync_mod = load_module('revocation_sync_contract', ROOT / 'scripts/direct-ingress/revocation-sync.py')
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'accounts.json').write_text(json.dumps({
                'a' * 24: {'enabled': True, 'devices': {'1' * 32: {'identity': 'device-' + 'a' * 24}}},
            }))
            (root / 'runtime-crl.pem').write_text('-----BEGIN X509 CRL-----\nTEST\n-----END X509 CRL-----\n')
            bad_billing = root / 'billing.json'
            orig_path = Path

            def pathed(*args, **kwargs):
                if args:
                    s = str(args[0])
                    if s == '/var/lib/evgenium-enrollment/accounts.json':
                        return root / 'accounts.json'
                    if s == '/var/lib/evgenium-enrollment/billing.json':
                        return bad_billing
                    if s == '/var/lib/evgenium-enrollment/accounts.lock':
                        return root / 'accounts.lock'
                    if s == '/etc/swanctl/x509crl/runtime-crl.pem':
                        return root / 'runtime-crl.pem'
                    if s == '/var/lib/evgenium-enrollment/devices-permanent.pem':
                        return root / 'devices-permanent.pem'
                return orig_path(*args, **kwargs)

            for payload in (b'{corrupt', b'\xff\xfe', b'[]', json.dumps({'schema': 1, 'accounts': {'a' * 24: {'updated_at': True}}}).encode()):
                bad_billing.write_bytes(payload)
                with patch.object(sync_mod, 'Path', side_effect=pathed), \
                        patch.object(sync_mod, 'send_snapshot') as send:
                    with self.assertRaisesRegex(ValueError, 'corrupt_billing|invalid_updated_at') as cm1:
                        sync_mod.sync()
                    self.assertEqual(type(cm1.exception).__name__, 'BillingCorruptError')
                    send.assert_not_called()
                    with patch.object(sys, 'argv', ['revocation-sync.py', '--once']):
                        with self.assertRaisesRegex(ValueError, 'corrupt_billing|invalid_updated_at') as cm2:
                            sync_mod.main()
                    self.assertEqual(type(cm2.exception).__name__, 'BillingCorruptError')
                    send.assert_not_called()

    def test_revocation_watch_clock_skew_wait_bounds_and_empty_perm_bootstrap(self):
        watch = load_module('revocation_watch_contract', ROOT / 'scripts/direct-ingress/revocation-watch.py')
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pki, _ = self._setup_pki(root, issue_certs=3)
            direct = root / 'direct'
            direct.mkdir()
            self._gencrl_with_certs(pki, [1], direct / 'devices.pem')

            orig_sub = subprocess.run
            calls = []

            def fake_call(args, data=None):
                if args and args[0] == 'openssl':
                    return orig_sub(args, input=data, text=True, capture_output=True, timeout=15)
                calls.append((list(args), data))
                if '--list-sas' in args:
                    return subprocess.CompletedProcess(
                        args, 0,
                        'list-sa event {vpn {uniqueid=42 state=ESTABLISHED remote-id=device-' + ('a' * 23) + '0 child-sas {}}}\nlist-sas reply {}\n',
                        '',
                    )
                return subprocess.CompletedProcess(args, 0, '', '')

            # 1) Bounded negative skew (-60s) tolerates direct ingress without flushing permit or killing SAs
            now = 1_800_000_000.0
            (direct / 'revocations.json').write_text(json.dumps({'issued': int(now + 60), 'disabled': []}))
            ctx = watch.init_state(direct)
            with patch.object(watch, 'call', side_effect=fake_call), \
                    patch.object(watch.time, 'time', return_value=now), \
                    patch.object(watch.time, 'sleep'):
                buf = io.StringIO()
                with patch.object(sys, 'stdout', buf):
                    watch.step(ctx, direct)
            self.assertTrue(ctx['opened'])
            self.assertIn('revocation_clock_skew_negative', buf.getvalue())
            self.assertFalse(any('--terminate' in c[0] for c in calls))
            self.assertFalse(any(c[0][:2] == ['systemctl', 'try-restart'] for c in calls))

            # 2) Extreme negative skew (< -300s) AND stale (>= 86400s) both fail closed and kill SAs + flush permit
            for bad_issued in (int(now - 86400), int(now + 301)):
                calls.clear()
                ctx['opened'] = True
                (direct / 'revocations.json').write_text(json.dumps({'issued': bad_issued, 'disabled': []}))
                with patch.object(watch, 'call', side_effect=fake_call), \
                        patch.object(watch.time, 'time', return_value=now), \
                        patch.object(sys, 'stdout', io.StringIO()):
                    watch.step(ctx, direct)
                self.assertFalse(ctx['opened'], f'expected closed for issued={bad_issued}')
                self.assertTrue(any('--terminate' in c[0] and '42' in c[0] for c in calls), calls)
                nft_calls = [c for c in calls if c[0] == ['nft', '-f', '-']]
                self.assertTrue(nft_calls and 'add element' not in nft_calls[-1][1], nft_calls)

            # 3) wait_crl_valid bounded under negative skew with every sleep < 1.9s
            sleeps = []
            clock = {'t': 1_700_000_000.0}
            future_utc = time.strftime('%b %d %H:%M:%S %Y GMT', time.gmtime(clock['t'] + 30))

            def fake_sleep(secs):
                sleeps.append(secs)
                clock['t'] += secs

            with patch.object(watch, 'call', return_value=subprocess.CompletedProcess([], 0, f'lastUpdate={future_utc}\n', '')), \
                    patch.object(watch.time, 'time', side_effect=lambda: clock['t']), \
                    patch.object(watch.time, 'sleep', side_effect=fake_sleep):
                watch.wait_crl_valid(direct / 'devices.pem')
            self.assertTrue(sleeps)
            self.assertTrue(all(0 < s < 1.9 for s in sleeps), sleeps)
            self.assertLessEqual(sum(sleeps), 5.0 + 1e-9)

            # 4) init_state with suspended devices.pem + missing then empty devices-permanent.pem -> 0 try-restart;
            #    subsequent real permanent revocation -> restarts all 3 units
            direct2 = root / 'direct2'
            direct2.mkdir()
            self._gencrl_with_certs(pki, [1], direct2 / 'devices.pem')
            (direct2 / 'revocations.json').write_text(json.dumps({'issued': int(now), 'disabled': []}))
            with patch.object(watch, 'call', side_effect=fake_call):
                ctx2 = watch.init_state(direct2)
            self._gencrl_with_certs(pki, [], direct2 / 'devices-permanent.pem')
            calls.clear()
            with patch.object(watch, 'call', side_effect=fake_call), \
                    patch.object(watch.time, 'time', return_value=now), \
                    patch.object(watch.time, 'sleep'), \
                    patch.object(sys, 'stdout', io.StringIO()):
                watch.step(ctx2, direct2)
            self.assertFalse(any(c[0][:2] == ['systemctl', 'try-restart'] for c in calls), calls)

            self._gencrl_with_certs(pki, [0], direct2 / 'devices-permanent.pem')
            self._gencrl_with_certs(pki, [0, 1], direct2 / 'devices.pem')
            calls.clear()
            with patch.object(watch, 'call', side_effect=fake_call), \
                    patch.object(watch.time, 'time', return_value=now), \
                    patch.object(watch.time, 'sleep'), \
                    patch.object(sys, 'stdout', io.StringIO()):
                watch.step(ctx2, direct2)
            for unit in ('evgenium-direct-tls', 'evgenium-direct-health', 'evgenium-direct-evgt'):
                self.assertIn(['systemctl', 'try-restart', unit], [c[0] for c in calls])

    def test_revocation_import_and_watch_coordinate_via_flock(self):
        watch = load_module('revocation_watch_flock', ROOT / 'scripts/direct-ingress/revocation-watch.py')
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pki, _ = self._setup_pki(root, issue_certs=2)
            direct = root / 'direct'
            direct.mkdir()
            shutil.copy(pki / 'ca.pem', direct / 'ca.pem')
            self._gencrl_with_certs(pki, [], direct / 'devices.pem')
            self._gencrl_with_certs(pki, [], direct / 'devices-permanent.pem')
            now = int(time.time())
            (direct / 'revocations.json').write_text(json.dumps({'issued': now - 10, 'disabled': []}))

            new_crl = root / 'new.pem'
            self._gencrl_with_certs(pki, [0], new_crl)
            payload = {
                'issued': now,
                'disabled': ['device-' + 'a' * 23 + '0'],
                'crl': new_crl.read_text(),
                'permanent_crl': new_crl.read_text(),
            }

            # Child process acquires LOCK_EX on .revocation.lock, signals readiness, and waits for stdin EOF
            holder_code = (
                "import fcntl, os, pathlib, sys\n"
                "lock = pathlib.Path(sys.argv[1]) / '.revocation.lock'\n"
                "fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)\n"
                "with os.fdopen(fd, 'a') as f:\n"
                "    fcntl.flock(f, fcntl.LOCK_EX)\n"
                "    sys.stdout.write('LOCKED\\n'); sys.stdout.flush()\n"
                "    sys.stdin.read()\n"
            )
            holder = subprocess.Popen(
                [sys.executable, '-c', holder_code, str(direct)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            try:
                self.assertEqual(holder.stdout.readline().strip(), 'LOCKED')

                orig_sub = subprocess.run

                def fake_call(args, data=None):
                    if args and args[0] == 'openssl':
                        return orig_sub(args, input=data, text=True, capture_output=True, timeout=15)
                    if '--list-sas' in args:
                        return subprocess.CompletedProcess(args, 0, 'list-sa reply {}\n', '')
                    return subprocess.CompletedProcess(args, 0, '', '')

                ctx = {'last': None, 'last_perm_serials': [], 'bootstrap_serials': None, 'opened': False, 'delayed': False, 'skew_warned': False}
                step_done = threading.Event()
                step_err = []

                def run_step():
                    try:
                        with patch.object(watch, 'call', side_effect=fake_call), \
                                patch.object(sys, 'stdout', io.StringIO()):
                            watch.step(ctx, direct)
                    except BaseException as exc:
                        step_err.append(exc)
                    finally:
                        step_done.set()

                th = threading.Thread(target=run_step, daemon=True)
                th.start()
                # Also start revocation-import.py while LOCK_EX is held: it must block until holder releases!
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
                imp = subprocess.Popen(
                    [sys.executable, '-c', runner, str(direct), str(ROOT / 'scripts/direct-ingress/revocation-import.py')],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                imp.stdin.write(json.dumps(payload))
                imp.stdin.close()
                imp.stdin = None

                # Neither step() nor import can proceed while holder owns LOCK_EX
                self.assertFalse(step_done.wait(timeout=0.15))
                self.assertIsNone(imp.poll())

                # Release holder lock; both watch.step and revocation-import complete cleanly
                holder.stdin.close()
                holder.stdin = None
                holder.wait(timeout=5)
                th.join(timeout=5)
                out, err = imp.communicate(timeout=5)
                self.assertEqual(imp.returncode, 0, err)
                self.assertEqual(out.strip(), 'accepted')
                self.assertTrue(step_done.is_set())
                self.assertEqual(step_err, [])
                self.assertTrue(ctx['opened'])
            finally:
                for pipe in (holder.stdin, holder.stdout, holder.stderr):
                    if pipe is not None:
                        try:
                            pipe.close()
                        except OSError:
                            pass
                if holder.poll() is None:
                    holder.kill()
                holder.wait(timeout=5)


if __name__ == '__main__':
    unittest.main()
