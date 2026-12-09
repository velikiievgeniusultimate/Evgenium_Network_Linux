"""Comprehensive M9 tests: Zero-destination privacy, tc shaper, telemetry, incidents, and panel API/UI."""
import ast
from contextlib import closing
import json
import math
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from cryptography.fernet import Fernet

PANEL = Path(__file__).resolve().parents[1]
SERVER = PANEL.parent
sys.path.insert(0, str(PANEL))
sys.path.insert(0, str(SERVER))

import app as web
import broker
from bandwidth_shaper import (
    BandwidthShaper,
    CONTROL_CLASS_MINOR,
    DEFAULT_CLASS_MINOR,
    DEFAULT_CLIENT_LIMIT_MBPS,
    ROOT_AGGREGATE_CAP_MBPS,
    vip_to_minor,
)
from telemetry.collector import Collector, delta_counter, parse_swanctl_sanitized
from telemetry.estonia_telemetry import EstoniaPoller, compute_cpu_pct, parse_prometheus_metrics
from telemetry.privacy import (
    FORBIDDEN_KEYS,
    PrivacyViolationError,
    assert_zero_destination_record,
    is_allowed_ip_string,
)
from telemetry.storage import TelemetryStore


class FakeRunner:
    """Deterministic CommandRunner simulating Linux `ip` & `tc` interfaces."""

    def __init__(self, existing_ifaces=None, tc_classes=None, tc_json=None):
        self.existing_ifaces = set(existing_ifaces or {
            (None, 'evg-relay-host'),
            ('evg-link', 'evg-relay-peer'),
            (None, 'evg-clients'),
        })
        self.tc_classes = dict(tc_classes or {})
        self.tc_json = dict(tc_json or {})
        self.commands = []

    def run(self, argv, check=False, timeout=5):
        self.commands.append(list(argv))
        netns = None
        rest = list(argv)
        if len(rest) >= 4 and rest[0] == 'ip' and rest[1] == 'netns' and rest[2] == 'exec':
            netns = rest[3]
            rest = rest[4:]

        if rest[:3] == ['ip', 'link', 'show'] and 'dev' in rest:
            iface = rest[rest.index('dev') + 1]
            rc = 0 if (netns, iface) in self.existing_ifaces else 1
            return subprocess.CompletedProcess(argv, rc, 'up\n' if rc == 0 else '', '')

        if rest[:3] == ['tc', 'qdisc', 'show'] and 'dev' in rest:
            iface = rest[rest.index('dev') + 1]
            classes = self.tc_classes.get((netns, iface), set())
            out = 'qdisc htb 1: root refcnt 2 r2q 64 default 9999\n' if classes else 'qdisc noqueue 0: dev\n'
            return subprocess.CompletedProcess(argv, 0, out, '')

        if rest[:3] == ['tc', 'class', 'show'] and 'dev' in rest:
            iface = rest[rest.index('dev') + 1]
            classes = sorted(self.tc_classes.get((netns, iface), set()))
            lines = [f'class htb 1:{m} parent 1:1 rate 10Mbit' for m in classes]
            return subprocess.CompletedProcess(argv, 0, '\n'.join(lines) + ('\n' if lines else ''), '')

        if rest[:4] == ['tc', '-s', '-j', 'class'] and 'dev' in rest:
            iface = rest[rest.index('dev') + 1]
            payload = self.tc_json.get((netns, iface), [])
            out = payload if isinstance(payload, str) else json.dumps(payload)
            return subprocess.CompletedProcess(argv, 0, out, '')

        if rest[:3] == ['tc', 'class', 'replace'] and 'classid' in rest:
            iface = rest[rest.index('dev') + 1]
            cid = rest[rest.index('classid') + 1].split(':', 1)[1]
            self.tc_classes.setdefault((netns, iface), set()).add(cid)

        if rest[:3] == ['tc', 'class', 'del'] and 'classid' in rest:
            iface = rest[rest.index('dev') + 1]
            cid = rest[rest.index('classid') + 1].split(':', 1)[1]
            self.tc_classes.setdefault((netns, iface), set()).discard(cid)

        return subprocess.CompletedProcess(argv, 0, '', '')


class ZeroDestinationPrivacyTests(unittest.TestCase):
    def test_static_ast_and_source_privacy_audit(self):
        """Prove no M9 module invokes traffic capture, wg dump, conntrack, or reads services.jsonl."""
        files = (
            list((SERVER / 'telemetry').glob('*.py'))
            + [SERVER / 'bandwidth_shaper.py', PANEL / 'app.py', PANEL / 'broker.py']
        )
        forbidden_tokens = ('tcpdump', 'tshark', 'conntrack', 'services.jsonl', 'dnsmasq', 'systemd-resolved')
        for path in files:
            src = path.read_text(encoding='utf-8')
            tree = ast.parse(src, filename=str(path))
            docstrings = {ast.get_docstring(tree, clean=False)}
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    docstrings.add(ast.get_docstring(node, clean=False))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if node.value in docstrings:
                        continue
                    if path.name == 'privacy.py' and node.value in FORBIDDEN_KEYS:
                        continue
                    for tok in forbidden_tokens:
                        self.assertNotIn(tok, node.value, f'Forbidden token {tok!r} found in {path}')
                    self.assertNotIn('wg show', node.value, f'Unexpected wg show in {path}')
                    if 'swanctl' in node.value:
                        self.assertEqual(node.value, 'swanctl')

        # Ensure parse_connections & parse_swanctl_sanitized strip remote-host and external virtual_ips
        raw_vici = (
            'list-sa event {evg {uniqueid=9 state=ESTABLISHED remote-host=203.0.113.55 '
            'remote-id=device-0123456789abcdef01234567 remote-vips=[10.77.0.17 198.51.100.77 203.0.113.55:443] '
            'established=120 child-sas {c1 {state=INSTALLED bytes-in=111 bytes-out=222}}}}\nlist-sas reply {}'
        )
        for item in broker.parse_connections(raw_vici) + parse_swanctl_sanitized(raw_vici):
            self.assertNotIn('remote_host', item)
            self.assertNotIn('203.0.113.55', json.dumps(item))
            self.assertNotIn('198.51.100.77', json.dumps(item))
            self.assertEqual(item['virtual_ips'], ['10.77.0.17'])

    def test_privacy_validator_rejects_destinations_and_external_ips(self):
        assert_zero_destination_record({
            'identity': 'wg:abc+123=',
            'virtual_ip': '10.78.0.2',
            'node': 'hsvds',
            'protocol': 'wireguard',
            'utc': '2026-12-09T12:00:00Z',
            'fingerprint': 'unit:hsvds:evgenium-link-rs:down',
            'title_en': 'evgenium-link-rs peer not ready',
            'detail_en': 'Inner tunnel probe on linkrs failed (probe_failed), RTT 25.88 ms.',
            'upload_mbps': 12.5,
            'download_mbps': 44.1,
        })
        self.assertTrue(is_allowed_ip_string('10.78.0.5/32'))
        self.assertTrue(is_allowed_ip_string('10.77.0.17'))
        self.assertTrue(is_allowed_ip_string('::1'))
        for bad_ip in ('203.0.113.55:443', 'https://bad.test', '10.78.0.1/bad', 'not-an-ip', '2001:4860:4860::8888', ''):
            self.assertFalse(is_allowed_ip_string(bad_ip), f'Expected False for {bad_ip!r}')

        for bad in (
            {'domain': 'example.com'},
            {'remote_host': '198.51.100.10'},
            {'dns_query': 'youtube.com'},
            {'sni': 'github.com'},
            {'note': 'https://example.org/watch'},
            {'note': 'ftp://files.example.net/a'},
            {'virtual_ip': '8.8.8.8'},
            {'ipv6': '2001:4860:4860::8888'},
            {'ipv6_br': '[2606:4700:4700::1111]:443'},
            {'host_str': 'sub.bad.test'},
        ):
            with self.assertRaises(PrivacyViolationError):
                assert_zero_destination_record(bad)

    def test_sqlite_schema_has_zero_forbidden_columns(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / 'telemetry.sqlite3'
            TelemetryStore(db_path)
            with closing(sqlite3.connect(db_path)) as c:
                tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
                for tbl in tables:
                    cols = [r[1].lower() for r in c.execute(f'PRAGMA table_info({tbl})').fetchall()]
                    for col in cols:
                        self.assertNotIn(col, FORBIDDEN_KEYS, f'Forbidden column {col} in {tbl}')


class BandwidthShaperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.runner = FakeRunner()
        self.shaper = BandwidthShaper(limits_path=self.root / 'limits.json', runner=self.runner)
        self.acc_id = 'a' * 24
        self.wg_dev = 'b' * 32
        self.ike_dev = 'c' * 32
        self.accounts = {
            self.acc_id: {
                'name': 'Tester',
                'enabled': True,
                'devices': {
                    self.wg_dev: {'type': 'wireguard', 'identity': 'wg:key1', 'address': '10.78.0.5/32'},
                    self.ike_dev: {'type': 'ikev2', 'identity': 'device-' + 'd' * 24},
                },
            }
        }
        self.ike_sessions = [
            {'identity': 'device-' + 'd' * 24, 'state': 'ESTABLISHED', 'virtual_ips': ['10.77.0.22']},
        ]

    def tearDown(self):
        self.tmp.cleanup()

    def test_validation_bounds(self):
        for bad in (0.1, 0.49, 1000.1, -5, True, '50', float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                self.shaper.set_limit(self.acc_id, download_mbps=bad)
        self.shaper.set_limit(self.acc_id, download_mbps=50, upload_mbps=25.5)
        lim = self.shaper.load_limits()['accounts'][self.acc_id]
        self.assertEqual(lim['download_mbps'], 50.0)
        self.assertEqual(lim['upload_mbps'], 25.5)

    def test_reconcile_wg_and_dynamic_ikev2_with_two_tier_default_and_priority(self):
        # Without limits.json, both WG & IKEv2 default to 200 Mbps under 475 Mbps root + 1:10 priority
        eff_def = self.shaper.effective_limit(self.shaper.load_limits(), self.acc_id, self.wg_dev)
        self.assertEqual(eff_def['download_mbps'], DEFAULT_CLIENT_LIMIT_MBPS)
        self.assertEqual(eff_def['upload_mbps'], DEFAULT_CLIENT_LIMIT_MBPS)
        self.assertTrue(eff_def['is_default'])

        res_def = self.shaper.reconcile(self.accounts, self.ike_sessions)
        self.assertEqual(res_def['active_limited_vips'], 2)
        cmds_def = [' '.join(c) for c in self.runner.commands]
        self.assertTrue(any('evg-relay-peer' in c and 'classid 1:1 htb rate 475000kbit ceil 475000kbit' in c for c in cmds_def))
        self.assertTrue(any('evg-relay-peer' in c and 'classid 1:10 htb rate 25000kbit ceil 60000kbit' in c and 'prio 0' in c for c in cmds_def))
        self.assertTrue(any('evg-relay-peer' in c and 'classid 1:9999 htb rate 10000kbit ceil 200000kbit' in c for c in cmds_def))
        self.assertTrue(any('evg-relay-host' in c and 'classid 1:1 htb rate 475000kbit ceil 475000kbit' in c for c in cmds_def))
        # Priority prio 1 u32 filters for ICMP, UDP/TCP port 53, and <128B packets
        self.assertTrue(any('prio 1 handle 800::1 u32 match ip protocol 1 0xff flowid 1:10' in c for c in cmds_def))
        self.assertTrue(any('prio 1 handle 800::2 u32 match ip protocol 17 0xff match ip dport 53 0xffff flowid 1:10' in c for c in cmds_def))
        self.assertTrue(any('prio 1 handle 800::6 u32 match u16 0x0000 0xff80 at 2 flowid 1:10' in c for c in cmds_def))

        # Apply custom override (50/20 Mbps)
        self.runner.commands.clear()
        self.shaper.set_limit(self.acc_id, download_mbps=50, upload_mbps=20)
        res = self.shaper.reconcile(self.accounts, self.ike_sessions)
        self.assertEqual(res['active_limited_vips'], 2)
        self.assertEqual(res['download_relay']['rules'], 2)
        self.assertEqual(res['upload_relay']['rules'], 2)
        self.assertEqual(res['download_wg_local']['rules'], 1)

        cmds = [' '.join(c) for c in self.runner.commands]
        # Download matches dst on evg-relay-peer (in netns evg-link); Upload matches src on evg-relay-host
        self.assertTrue(any('ip netns exec evg-link tc filter replace dev evg-relay-peer' in c and 'match ip dst 10.77.0.22/32' in c for c in cmds))
        self.assertTrue(any('ip netns exec evg-link tc filter replace dev evg-relay-peer' in c and 'match ip dst 10.78.0.5/32' in c for c in cmds))
        self.assertTrue(any('tc filter replace dev evg-relay-host' in c and 'match ip src 10.77.0.22/32' in c for c in cmds))
        self.assertTrue(any('tc filter replace dev evg-relay-host' in c and 'match ip src 10.78.0.5/32' in c for c in cmds))

        # Verify tc -s -j stats parsing with hex class handle AND iproute2-6.1 plain-text fallback,
        # ignoring 1:10 control and 1:9999 fallback without colliding with device stats
        m_ike = vip_to_minor('10.77.0.22')
        self.runner.tc_json[('evg-link', 'evg-relay-peer')] = [
            {'handle': f'1:{m_ike:x}', 'stats': {'drops': 7, 'overlimits': 42}},
            {'handle': '1:10', 'stats': {'drops': 2, 'overlimits': 5, 'packets': 900, 'bytes': 64000}},
            {'handle': '1:9999', 'stats': {'drops': 99, 'overlimits': 99}},
        ]
        self.runner.tc_json[(None, 'evg-relay-host')] = (
            'class htb 1:10 parent 1:1 leaf 10: prio 0 rate 25Mbit ceil 60Mbit\n'
            ' Sent 12000 bytes 150 pkt (dropped 1, overlimits 3 requeues 0)\n'
            f'class htb 1:{m_ike:x} parent 1:1 prio 1 rate 20Mbit ceil 20Mbit\n'
            ' Sent 12345 bytes 100 pkt (dropped 3, overlimits 19 requeues 0)\n'
        )
        stats = self.shaper.collect_stats(self.accounts, self.ike_sessions)
        self.assertEqual(stats[self.ike_dev], {'drops': 10, 'overlimits': 61})
        ctrl = self.shaper.collect_control_stats()
        self.assertEqual(ctrl['control_drops'], 3)
        self.assertEqual(ctrl['control_overlimits'], 8)
        self.assertEqual(ctrl['control_packets'], 1050)

        # Explicit uncapped override raises ceil to ROOT_AGGREGATE_CAP_MBPS (475 Mbps)
        self.shaper.set_limit(self.acc_id, unlimited=True)
        eff_unlim = self.shaper.effective_limit(self.shaper.load_limits(), self.acc_id, self.wg_dev)
        self.assertEqual(eff_unlim['download_mbps'], ROOT_AGGREGATE_CAP_MBPS)
        self.assertTrue(eff_unlim['unlimited'])

        # Clear limit -> returns client to 200 Mbps default while keeping 1:1, 1:10, 1:9999 intact
        self.shaper.clear_limit(self.acc_id)
        eff_reset = self.shaper.effective_limit(self.shaper.load_limits(), self.acc_id, self.wg_dev)
        self.assertEqual(eff_reset['download_mbps'], DEFAULT_CLIENT_LIMIT_MBPS)
        self.assertTrue(eff_reset['is_default'])
        res2 = self.shaper.reconcile(self.accounts, self.ike_sessions)
        self.assertEqual(res2['active_limited_vips'], 2)
        self.assertTrue({'1', '10', '9999'}.issubset(self.runner.tc_classes[('evg-link', 'evg-relay-peer')]))
        self.assertTrue({'1', '10', '9999'}.issubset(self.runner.tc_classes[(None, 'evg-relay-host')]))

    def test_fair_rate_budget_never_exceeds_475_mbps_across_many_clients(self):
        # Create 40 active clients (20 online, 20 offline) and verify sum(rates) + 25 + 10 <= 475 Mbps
        devs = {}
        wg_sessions = []
        for idx in range(40):
            did = f'{idx:032x}'
            vip = f'10.78.{idx // 250}.{idx % 250 + 2}'
            devs[did] = {'type': 'wireguard', 'identity': f'wg:c{idx}', 'address': f'{vip}/32'}
            if idx < 20:
                wg_sessions.append({'identity': f'wg:c{idx}', 'state': 'ESTABLISHED', 'virtual_ips': []})
        accounts = {self.acc_id: {'name': 'Scale', 'enabled': True, 'devices': devs}}
        targets = self.shaper.resolve_active_targets(accounts, [], wg_sessions=wg_sessions)
        rates = self.shaper._compute_fair_rates(targets['dl_relay'], online_vips=targets['online_vips'])
        total_rate_kbit = sum(r for r, _ in rates.values())
        self.assertLessEqual(total_rate_kbit + 25000 + 10000, int(ROOT_AGGREGATE_CAP_MBPS * 1000))
        # Every client class has ceil == 200 Mbps (200000 kbit), and minors never collide with 10, 16, or 9999
        for _, ceil_kbit in rates.values():
            self.assertEqual(ceil_kbit, 200000)
        assigned = self.shaper._assign_minors(targets['dl_relay'])
        self.assertEqual(len(assigned), 40)
        for minor in assigned:
            self.assertGreaterEqual(minor, 100)
            self.assertNotIn(minor, (10, CONTROL_CLASS_MINOR, DEFAULT_CLASS_MINOR))

        # 3 heavy default clients share 440 Mbps pool equally (~146.67 Mbps rate, 200 Mbps ceil)
        three = {'10.78.0.11': 200.0, '10.78.0.12': 200.0, '10.78.0.13': 200.0}
        three_rates = self.shaper._compute_fair_rates(three)
        for vip, (rk, ck) in three_rates.items():
            self.assertEqual(rk, 146666, f'Expected equal share for {vip}')
            self.assertEqual(ck, 200000)

    def test_broker_cleans_limit_on_device_revoke_and_account_delete(self):
        issuer = broker.load_issuer(SERVER / 'token_issuer.py')
        issuer.ROOT = self.root / 'enrollment'
        accounts = broker.Accounts(issuer, self.root / 'vault', shaper=self.shaper)
        aid = accounts.issue('Alice')['id']
        with issuer.locked():
            d = issuer.accounts()
            d[aid]['devices'][self.wg_dev] = {'type': 'wireguard', 'identity': 'wg:k1', 'address': '10.78.0.9/32', 'enrolled': 1}
            issuer.write_json(issuer.ROOT / 'accounts.json', d)
        accounts.set_limit(aid, download_mbps=15, upload_mbps=15, device=self.wg_dev)
        self.assertIn(self.wg_dev, self.shaper.load_limits()['devices'])
        accounts.clear_limit(aid, device=self.wg_dev)
        self.assertNotIn(self.wg_dev, self.shaper.load_limits()['devices'])

    def test_vip_collision_resolution_and_fq_codel_non_double_counting(self):
        # 10.78.0.1 and 10.78.28.233 both hash to vip_to_minor == 2501 (0x9c5)
        self.assertEqual(vip_to_minor('10.78.0.1'), 2501)
        self.assertEqual(vip_to_minor('10.78.28.233'), 2501)
        dev1 = '1' * 32
        dev2 = '2' * 32
        accounts = {
            self.acc_id: {
                'name': 'Colliders',
                'enabled': True,
                'devices': {
                    dev1: {'type': 'wireguard', 'identity': 'wg:d1', 'address': '10.78.0.1/32'},
                    dev2: {'type': 'wireguard', 'identity': 'wg:d2', 'address': '10.78.28.233/32'},
                },
            }
        }
        self.shaper.set_limit(self.acc_id, download_mbps=10, upload_mbps=None, device_id=dev1)
        self.shaper.set_limit(self.acc_id, download_mbps=20, upload_mbps=30, device_id=dev2)
        res = self.shaper.reconcile(accounts, [])
        self.assertEqual(res['download_relay']['minors'][2501][0], '10.78.0.1')
        self.assertEqual(res['download_relay']['minors'][2502][0], '10.78.28.233')
        # Upload also covers both VIPs (dev1 defaults to 200 Mbps, dev2 overridden to 30 Mbps)
        self.assertEqual(res['upload_relay']['minors'][2501][0], '10.78.0.1')
        self.assertEqual(res['upload_relay']['minors'][2502][0], '10.78.28.233')

        # Simulate iproute2 6.1.0 text output with fq_codel child classes on relay_peer & relay_host
        self.runner.tc_json[('evg-link', 'evg-relay-peer')] = (
            'class htb 1:9c5 parent 1:1 prio 1 rate 10Mbit ceil 10Mbit\n'
            ' Sent 1000 bytes 10 pkt (dropped 11, overlimits 111 requeues 0)\n'
            'class fq_codel 9c5:4 parent 9c5:\n'
            ' Sent 100 bytes 1 pkt (dropped 99, overlimits 999 requeues 0)\n'
            'class htb 1:9c6 parent 1:1 prio 1 rate 20Mbit ceil 20Mbit\n'
            ' Sent 2000 bytes 20 pkt (dropped 22, overlimits 222 requeues 0)\n'
            'class fq_codel 9c6:4 parent 9c6:\n'
            ' Sent 200 bytes 2 pkt (dropped 88, overlimits 888 requeues 0)\n'
            'class htb 1:10 parent 1:1 prio 0 rate 25Mbit ceil 60Mbit\n'
            ' Sent 50 bytes 1 pkt (dropped 5, overlimits 5 requeues 0)\n'
            'class htb 1:9999 parent 1:1 prio 2 rate 10Mbit ceil 200Mbit\n'
            ' Sent 50 bytes 1 pkt (dropped 77, overlimits 777 requeues 0)\n'
        )
        self.runner.tc_json[(None, 'evg-relay-host')] = (
            'class htb 1:9c6 parent 1:1 prio 1 rate 30Mbit ceil 30Mbit\n'
            ' Sent 3000 bytes 30 pkt (dropped 33, overlimits 333 requeues 0)\n'
            'class fq_codel 9c6:4 parent 9c6:\n'
            ' Sent 300 bytes 3 pkt (dropped 66, overlimits 666 requeues 0)\n'
        )
        # Put non-zero on evg-clients too to verify it is NOT double-counted when relay_peer succeeds
        self.runner.tc_json[(None, 'evg-clients')] = (
            'class htb 1:9c5 parent 1:1\n'
            ' Sent 0 bytes 0 pkt (dropped 500, overlimits 500 requeues 0)\n'
        )
        stats = self.shaper.collect_stats(accounts, [])
        self.assertEqual(stats[dev1], {'drops': 11, 'overlimits': 111})
        self.assertEqual(stats[dev2], {'drops': 55, 'overlimits': 555})


class TelemetryAndIncidentsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = TelemetryStore(self.root / 'telemetry.sqlite3')

    def tearDown(self):
        self.tmp.cleanup()

    def test_counter_deltas_direction_semantics_and_rollups(self):
        self.assertEqual(delta_counter(None, 1000), 0)
        self.assertEqual(delta_counter(1000, 1500), 500)
        self.assertEqual(delta_counter(5000, 200), 200)  # reset safe

        acc_id = 'a' * 24
        dev_id = 'b' * 32
        accounts = {acc_id: {'name': 'Bob', 'enabled': True, 'devices': {dev_id: {'type': 'wireguard', 'identity': 'wg:bob', 'address': '10.78.0.2/32'}}}}
        runner = FakeRunner()
        shaper = BandwidthShaper(limits_path=self.root / 'limits.json', runner=runner)
        shaper.set_limit(acc_id, download_mbps=50, upload_mbps=10, device_id=dev_id)

        health_state = self.root / 'health-state.json'
        health_log = self.root / 'health.jsonl'
        linkrs_stats = self.root / 'linkrs.json'
        health_state.write_text(json.dumps({
            'utc': '2026-12-09T12:00:00Z', 'mode': 'linkrs', 'inner_ok': True,
            'endpoint_matches_mode': True, 'main_probe': {'ok': True, 'ms': 28.4, 'reason': 'reply'},
            'paths': {'linkrs': {'ok': True, 'ms': 28.4, 'reason': 'reply'}, 'gre': {'ok': True, 'ms': 44.1, 'reason': 'reply'}},
            'last_egress_ok': True, 'egress_age_s': 5,
        }))
        linkrs_stats.write_text(json.dumps({
            'uptime_ms': 60000, 'peer_ready': True, 'handshakes': 1,
            'tx_pkts': 1000, 'tx_bytes': 1_000_000, 'rx_pkts': 2000, 'rx_bytes': 2_000_000,
            'loss': 0, 'fec_sent': 0, 'fec_recovered': 0, 'reordered': 0,
            'aead_err': 0, 'replay_drop': 0, 'send_err': 0, 'per_proto': [],
        }))

        wg_counters = {'in': 1_000_000, 'out': 5_000_000}
        ee_poller = EstoniaPoller(key_path=self.root / 'missing_key')  # simulates Estonia offline cleanly
        collector = Collector(
            store=self.store,
            shaper=shaper,
            estonia_poller=ee_poller,
            accounts_loader=lambda: accounts,
            wg_loader=lambda: [{
                'identity': 'wg:bob', 'state': 'ESTABLISHED', 'virtual_ips': [],
                'handshake_at': 1700000000, 'children': [{'bytes_in': wg_counters['in'], 'bytes_out': wg_counters['out']}], 'type': 'wireguard',
            }],
            swanctl_loader=lambda: [],
            health_state_path=health_state,
            health_log_path=health_log,
            linkrs_stats_path=linkrs_stats,
            snapshot_path=self.root / 'snapshot.json',
            hsvds_stat_reader=lambda: {'user': 100, 'sys': 50, 'idle': 850, 'iowait': 0, 'irq': 0, 'softirq': 0, 'steal': 0, 'total': 1000},
            hsvds_nics_reader=lambda: {'enp3s0': {'rx_bytes': 1000, 'tx_bytes': 1000, 'rx_drop': 0, 'tx_drop': 0, 'rx_errs': 0, 'tx_errs': 0}},
            hsvds_units_reader=lambda: {'strongswan': {'active': 'active', 'sub': 'running', 'restarts': 0}},
        )

        t0 = 1765281600
        collector.collect_once(now_ts=t0)

        # Advance 5 seconds: client uploaded 2.5 MB (bytes_in) = 4 Mbps, downloaded 10 MB (bytes_out) = 16 Mbps
        wg_counters['in'] += 2_500_000
        wg_counters['out'] += 10_000_000
        linkrs_stats.write_text(json.dumps({
            'uptime_ms': 65000, 'peer_ready': True, 'handshakes': 1,
            'tx_pkts': 2000, 'tx_bytes': 6_000_000, 'rx_pkts': 4000, 'rx_bytes': 12_000_000,
            'loss': 0, 'fec_sent': 0, 'fec_recovered': 0, 'reordered': 0,
            'aead_err': 0, 'replay_drop': 0, 'send_err': 0, 'per_proto': [],
        }))
        snap = collector.collect_once(now_ts=t0 + 5)
        self.assertFalse(snap['nodes']['estonia']['online'])

        c_data = self.store.query_clients(window='15m', now=t0 + 5)
        dev_stats = c_data['devices'][dev_id]
        self.assertAlmostEqual(dev_stats['upload_mbps'], 4.0, places=2)
        self.assertAlmostEqual(dev_stats['download_mbps'], 16.0, places=2)
        self.assertEqual(dev_stats['limit_download_mbps'], 50.0)
        self.assertEqual(dev_stats['limit_upload_mbps'], 10.0)

        # Rollup queries (`1h` and `7d`) return aggregated buckets cleanly
        for win in ('15m', '1h', '24h', '7d'):
            s_q = self.store.query_servers(window=win, now=t0 + 5)
            self.assertGreaterEqual(len(s_q['series']['link']), 1)
            c_q = self.store.query_clients(window=win, now=t0 + 5)
            self.assertIn(dev_id, c_q['devices'])

    def test_shaper_counter_deltas_prevent_sum_inflation(self):
        acc_id = 'a' * 24
        dev_id = 'b' * 32
        accounts = {acc_id: {'name': 'Bob', 'enabled': True, 'devices': {dev_id: {'type': 'wireguard', 'identity': 'wg:bob', 'address': '10.78.0.2/32'}}}}
        shaper = BandwidthShaper(limits_path=self.root / 'limits.json', runner=FakeRunner())
        stats_seq = [
            {},  # tick 0: unthrottled (0 -> 0)
            {dev_id: {'drops': 5, 'overlimits': 100}},   # tick 1: fresh class starts 0 -> 5, 100
            {dev_id: {'drops': 5, 'overlimits': 100}},   # tick 2: static
            {dev_id: {'drops': 5, 'overlimits': 100}},   # tick 3: static
            {dev_id: {'drops': 8, 'overlimits': 140}},   # tick 4: +3 drops, +40 overlimits
            {dev_id: {'drops': 2, 'overlimits': 10}},    # tick 5: class reset (cur < prev) -> +2, +10
        ]
        idx = {'i': 0}
        def fake_collect_stats(*_a, **_kw):
            val = stats_seq[min(idx['i'], len(stats_seq) - 1)]
            idx['i'] += 1
            return val
        shaper.collect_stats = fake_collect_stats

        col = Collector(
            store=self.store,
            shaper=shaper,
            estonia_poller=EstoniaPoller(key_path=self.root / 'missing_key'),
            accounts_loader=lambda: accounts,
            wg_loader=lambda: [{'identity': 'wg:bob', 'state': 'ESTABLISHED', 'virtual_ips': [], 'children': [{'bytes_in': 100, 'bytes_out': 200}], 'type': 'wireguard'}],
            swanctl_loader=lambda: [],
            health_state_path=self.root / 'hs.json',
            health_log_path=self.root / 'hl.jsonl',
            linkrs_stats_path=self.root / 'lr.json',
            snapshot_path=self.root / 'snap.json',
            hsvds_stat_reader=lambda: {'user': 10, 'sys': 5, 'idle': 85, 'iowait': 0, 'irq': 0, 'softirq': 0, 'steal': 0, 'total': 100},
            hsvds_nics_reader=lambda: {},
            hsvds_units_reader=lambda: {},
        )
        t0 = 1765281600
        for step in range(6):
            col.collect_once(now_ts=t0 + step * 5)

        for win in ('15m', '1h', '24h', '7d'):
            c_q = self.store.query_clients(window=win, now=t0 + 25)
            self.assertEqual(c_q['devices'][dev_id]['throttled_drops'], 10, f'window {win}')
            self.assertEqual(c_q['devices'][dev_id]['throttled_overlimits'], 150, f'window {win}')

    def test_transient_collect_stats_failure_preserves_prev_shaper_and_none_link_rollup(self):
        # Verify write_tick with link_sample=None in a fresh bucket does NOT fail NOT NULL constraint
        t0 = 1765281600
        self.store.write_tick(
            t0,
            [{'ts': t0, 'node': 'hsvds', 'online': True}],
            None,
            [],
        )

        # Verify transient collect_stats() failure preserves _prev_shaper (no cumulative spike on recovery)
        acc_id = 'a' * 24
        dev_id = 'b' * 32
        accounts = {acc_id: {'name': 'Bob', 'enabled': True, 'devices': {dev_id: {'type': 'wireguard', 'identity': 'wg:bob', 'address': '10.78.0.2/32'}}}}
        shaper = BandwidthShaper(limits_path=self.root / 'limits.json', runner=FakeRunner())
        seq = [
            {dev_id: {'drops': 10, 'overlimits': 100}},
            {dev_id: {'drops': 12, 'overlimits': 120}},
            RuntimeError('transient tc error'),
            {dev_id: {'drops': 15, 'overlimits': 135}},
        ]
        idx = {'i': 0}
        def flaky_collect(*_a, **_kw):
            item = seq[idx['i']]
            idx['i'] += 1
            if isinstance(item, Exception):
                raise item
            return item
        shaper.collect_stats = flaky_collect

        col = Collector(
            store=self.store,
            shaper=shaper,
            estonia_poller=EstoniaPoller(key_path=self.root / 'missing_key'),
            accounts_loader=lambda: accounts,
            wg_loader=lambda: [{'identity': 'wg:bob', 'state': 'ESTABLISHED', 'virtual_ips': [], 'children': [{'bytes_in': 100, 'bytes_out': 200}], 'type': 'wireguard'}],
            swanctl_loader=lambda: [],
            health_state_path=self.root / 'hs.json',
            health_log_path=self.root / 'hl.jsonl',
            linkrs_stats_path=self.root / 'lr.json',
            snapshot_path=self.root / 'snap.json',
            hsvds_stat_reader=lambda: {'user': 10, 'sys': 5, 'idle': 85, 'iowait': 0, 'irq': 0, 'softirq': 0, 'steal': 0, 'total': 100},
            hsvds_nics_reader=lambda: {},
            hsvds_units_reader=lambda: {},
        )
        for step in range(4):
            col.collect_once(now_ts=t0 + 60 + step * 5)

        # Total recorded delta must be (12-10) + 0 (err) + (15-12) = 5 drops, 35 overlimits (NOT 17 / 155!)
        c_q = self.store.query_clients(window='15m', now=t0 + 80)
        self.assertEqual(c_q['devices'][dev_id]['throttled_drops'], 5)
        self.assertEqual(c_q['devices'][dev_id]['throttled_overlimits'], 35)

    def test_truncate_mode_readonly_reads_without_immutable_and_migrates_wal(self):
        wal_db = self.root / 'legacy_wal.sqlite3'
        with closing(sqlite3.connect(wal_db)) as c:
            c.execute('PRAGMA journal_mode=WAL')
            c.execute('CREATE TABLE marker(x TEXT)')
            c.execute("INSERT INTO marker VALUES ('wal_row')")
            c.commit()

        migrated = TelemetryStore(wal_db)
        with migrated.connect() as c:
            self.assertEqual(c.execute('PRAGMA journal_mode').fetchone()[0].lower(), 'truncate')
        with closing(sqlite3.connect(wal_db)) as c:
            self.assertNotEqual(c.execute('PRAGMA journal_mode').fetchone()[0].lower(), 'wal')

        # Write a fresh tick and verify readonly TelemetryStore reads it on a read-only directory (no immutable=1!)
        ts = 1765281600
        migrated.write_tick(
            ts,
            [{'ts': ts, 'node': 'hsvds', 'online': True, 'nic_drops': 10, 'nic_errors': 2}],
            {'ts': ts, 'mode': 'linkrs', 'inner_ok': True, 'egress_ok': True},
            [],
        )
        ro_dir = self.root / 'ro_dir'
        ro_dir.mkdir()
        ro_db = ro_dir / 'telemetry.sqlite3'
        ro_db.write_bytes(wal_db.read_bytes())
        jnl = Path(str(wal_db) + '-journal')
        if jnl.exists():
            Path(str(ro_db) + '-journal').write_bytes(jnl.read_bytes())
        ro_dir.chmod(0o555)
        try:
            ro_store = TelemetryStore(ro_db, readonly=True)
            srv = ro_store.query_servers(window='15m', now=ts)
            self.assertIn('hsvds', srv['nodes'])
            self.assertEqual(srv['nodes']['hsvds']['nic_drops'], 10)
        finally:
            ro_dir.chmod(0o755)

    def test_system_rollups_max_nic_drops_and_incidents_availability_windows(self):
        t0 = 1765285200
        # 50 minutes ago: 1-minute outage (outside 30m raw retention, inside 1h/24h/7d)
        t_out = t0 - 3000
        self.store.write_tick(
            t_out,
            [{'ts': t_out, 'node': 'hsvds', 'online': True, 'nic_drops': 10, 'nic_errors': 2}],
            {'ts': t_out, 'mode': 'linkrs', 'inner_ok': False, 'egress_ok': False},
            [],
        )
        self.store.write_tick(
            t_out + 5,
            [{'ts': t_out + 5, 'node': 'hsvds', 'online': True, 'nic_drops': 12, 'nic_errors': 3}],
            {'ts': t_out + 5, 'mode': 'linkrs', 'inner_ok': False, 'egress_ok': False},
            [],
        )
        # Recent healthy tick inside 15m window
        self.store.write_tick(
            t0 - 10,
            [{'ts': t0 - 10, 'node': 'hsvds', 'online': True, 'nic_drops': 12, 'nic_errors': 3}],
            {'ts': t0 - 10, 'mode': 'linkrs', 'inner_ok': True, 'egress_ok': True},
            [],
        )

        # Verify system_rollups uses MAX(nic_drops), MAX(nic_errors), not SUM
        with closing(sqlite3.connect(self.root / 'telemetry.sqlite3')) as c:
            row = c.execute(
                "SELECT nic_drops, nic_errors FROM system_rollups WHERE resolution='1m' AND node='hsvds' ORDER BY bucket_ts ASC LIMIT 1"
            ).fetchone()
            self.assertEqual(tuple(row), (12, 3))

        # 15m uses link_samples (100%), while 1h/24h (1m rollup) and 7d (5m rollup) see the earlier outage (<100%)
        self.assertEqual(self.store.query_incidents(window='15m', now=t0)['kpis']['availability_pct'], 100.0)
        for win in ('1h', '24h', '7d'):
            avail = self.store.query_incidents(window=win, now=t0)['kpis']['availability_pct']
            self.assertLess(avail, 100.0, f'Expected <100% availability for {win}, got {avail}')

    def test_health_jsonl_incident_detection_and_resolution(self):
        health_log = self.root / 'health.jsonl'
        rows = [
            {'utc': '2026-12-09T12:00:00Z', 'mode': 'linkrs', 'inner_ok': False, 'main_probe': {'ok': False, 'ms': 1001.0, 'reason': 'no_reply'}, 'failures': 2, 'endpoint_matches_mode': True, 'last_egress_ok': False, 'paths': {}},
            {'utc': '2026-12-09T12:00:04Z', 'mode': 'linkrs', 'inner_ok': False, 'action': 'switch_own_transport', 'target': 'gre', 'action_ok': True, 'reason': 'failed_path', 'failures': 2, 'endpoint_matches_mode': True, 'paths': {}},
            {'utc': '2026-12-09T12:00:12Z', 'mode': 'gre', 'inner_ok': True, 'main_probe': {'ok': True, 'ms': 44.0, 'reason': 'reply'}, 'failures': 0, 'endpoint_matches_mode': True, 'last_egress_ok': True, 'paths': {}},
        ]
        health_log.write_text('\n'.join(json.dumps(r) for r in rows) + '\n')
        from telemetry.incidents import IncidentEngine
        eng = IncidentEngine(self.store, health_log=health_log)
        eng.process_health_jsonl(now_ts=1765281620)
        inc = self.store.query_incidents(window='1h', now=1765281620)
        codes = [i['event_code'] for i in inc['items']]
        self.assertIn('link_inner_down', codes)
        self.assertIn('egress_outage', codes)
        self.assertIn('link_failover', codes)
        down_ev = [i for i in inc['items'] if i['event_code'] == 'link_inner_down'][0]
        self.assertTrue(down_ev['resolved'])
        self.assertEqual(down_ev['duration_s'], 12)


class PanelAnalyticsAndLimitsApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.bootstrap = 'a' * 43
        self.key = Fernet.generate_key().decode()
        self.calls = []
        self.telemetry_db = self.root / 'telemetry.sqlite3'
        TelemetryStore(self.telemetry_db)

        def rpc(data):
            self.calls.append(data)
            return {'ok': True, 'data': {'limits': {'accounts': {}, 'devices': {}}}}

        self.config = {
            'state_dir': str(self.root),
            'telemetry_db': str(self.telemetry_db),
            'encryption_key': self.key,
            'allowed_hosts': ['localhost'],
            'https_proxy': True,
            'bootstrap_hash': web.hashlib.sha256(self.bootstrap.encode()).hexdigest(),
            'bootstrap_expires': time.time() + 3600,
        }
        self.app = web.create_app(self.config, rpc)
        self.client = self.app.test_client()
        self.csrf = self.client.get('/api/session', base_url='https://localhost').json['csrf']

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, path, data):
        resp = self.client.post(path, json=data, base_url='https://localhost', headers={'X-CSRF-Token': self.csrf})
        if resp.is_json and resp.json.get('csrf'):
            self.csrf = resp.json['csrf']
        return resp

    def login_owner(self):
        self.post('/api/setup/start', {'bootstrap': self.bootstrap})
        with closing(sqlite3.connect(self.root / 'panel.sqlite3')) as c:
            enc = c.execute("SELECT secret FROM sessions WHERE kind='setup'").fetchone()[0]
        secret = Fernet(self.key.encode()).decrypt(enc.encode()).decode()
        step = int(time.time()) // 30
        self.assertEqual(self.post('/api/setup/finish', {'password': 'long secure test password', 'code': web.totp(secret, step)}).status_code, 200)

    def test_analytics_and_limits_require_auth_csrf_and_pass_privacy(self):
        for ep in ('/api/analytics/overview', '/api/analytics/clients', '/api/analytics/servers', '/api/analytics/incidents'):
            self.assertEqual(self.client.get(ep, base_url='https://localhost').status_code, 401)
        acc_path = '/api/limits/account/' + 'a' * 24
        self.assertEqual(self.post(acc_path, {'download_mbps': 50}).status_code, 401)

        self.login_owner()
        self.assertEqual(self.client.post(acc_path, json={'download_mbps': 50}, base_url='https://localhost').status_code, 403)
        self.assertEqual(self.post(acc_path, {'download_mbps': 50, 'upload_mbps': 20}).status_code, 200)
        self.assertEqual(self.calls[-1], {'op': 'set-limit', 'id': 'a' * 24, 'download_mbps': 50, 'upload_mbps': 20})
        self.assertEqual(self.post(acc_path, {'clear': True}).status_code, 200)
        self.assertEqual(self.calls[-1], {'op': 'clear-limit', 'id': 'a' * 24})

        dev_path = '/api/limits/device/' + 'a' * 24 + '/' + 'b' * 32
        self.assertEqual(self.post(dev_path, {'download_mbps': 15, 'upload_mbps': None}).status_code, 200)
        self.assertEqual(self.calls[-1], {'op': 'set-limit', 'id': 'a' * 24, 'device': 'b' * 32, 'download_mbps': 15, 'upload_mbps': None})

        for ep in ('/api/analytics/overview?window=15m', '/api/analytics/clients?window=1h', '/api/analytics/servers?window=24h', '/api/analytics/incidents?window=7d'):
            resp = self.client.get(ep, base_url='https://localhost')
            self.assertEqual(resp.status_code, 200)
            assert_zero_destination_record(resp.json)
            if ep != '/api/analytics/incidents?window=7d':
                sp = resp.json['shaper_policy']
                self.assertEqual(sp['default_limit_mbps'], 200.0)
                self.assertEqual(sp['root_cap_mbps'], 475.0)
                self.assertEqual(sp['control_reserve_mbps'], 25.0)
                self.assertTrue(sp['fair_share_active'])
                self.assertEqual(sp['mode'], 'two_tier_htb_fq_codel')

        dash = self.client.get('/api/dashboard', base_url='https://localhost')
        self.assertEqual(dash.status_code, 200)
        self.assertEqual(dash.json['shaper_policy']['default_limit_mbps'], 200.0)
        self.assertEqual(self.post(acc_path, {'unlimited': True}).status_code, 200)
        self.assertEqual(self.calls[-1], {'op': 'set-limit', 'id': 'a' * 24, 'download_mbps': None, 'upload_mbps': None, 'unlimited': True})

    def test_ui_csp_no_cdn_and_accurate_direction_arrows(self):
        html = (PANEL / 'templates' / 'index.html').read_text(encoding='utf-8')
        js = (PANEL / 'static' / 'panel.js').read_text(encoding='utf-8')
        self.assertIn('EvgeniumVPN', html)
        self.assertNotIn('Evgenium Network', html)
        self.assertNotIn('http://', html)
        self.assertNotIn('https://', html)
        self.assertNotRegex(html, r'<script[^>]*>[^<]+</script>')
        self.assertNotIn('<style', html)
        # Verify client download (↓) uses download_mbps / bytes_out, and upload (↑) uses upload_mbps / bytes_in
        self.assertIn('bytes_out', js)
        self.assertIn('bytes_in', js)
        self.assertIn('dlBytes=cd?cd.download_window_bytes', js)
        self.assertIn('ulBytes=cd?cd.upload_window_bytes', js)
        # Verify merged per-direction effectiveLimit, 200 Mbps default badge, shaper banner & pre-login RU/EN I18N
        self.assertIn('function effectiveLimit(limits,accId,devId)', js)
        self.assertIn('default_200_badge', js)
        self.assertIn('shaper-policy-banner', html)
        self.assertIn('applyAuthTranslations', js)
        self.assertIn('auth_title_login', js)
        self.assertIn('ERROR_I18N', js)
        self.assertIn('AUDIT_I18N', js)
        self.assertIn('dlg_limit_apply', js)
        self.assertIn('data-i18n="dlg_limit_apply"', html)


if __name__ == '__main__':
    unittest.main()
