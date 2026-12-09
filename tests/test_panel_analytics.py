"""Standalone stdlib unit tests for M9 telemetry, privacy, and bandwidth shaper."""
import ast
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / 'server'
PANEL = SERVER / 'panel'
sys.path.insert(0, str(SERVER))

from bandwidth_shaper import BandwidthShaper, vip_to_minor
from telemetry.collector import Collector, delta_counter, parse_swanctl_sanitized
from telemetry.estonia_telemetry import EstoniaPoller, compute_cpu_pct, parse_prometheus_metrics
from telemetry.incidents import IncidentEngine
from telemetry.privacy import FORBIDDEN_KEYS, PrivacyViolationError, assert_zero_destination_record
from telemetry.storage import TelemetryStore


class FakeRunner:
    def __init__(self):
        self.existing = {(None, 'evg-relay-host'), ('evg-link', 'evg-relay-peer'), (None, 'evg-clients')}
        self.tc_classes = {}
        self.commands = []

    def run(self, argv, check=False, timeout=5):
        self.commands.append(list(argv))
        netns = None
        rest = list(argv)
        if len(rest) >= 4 and rest[:3] == ['ip', 'netns', 'exec']:
            netns = rest[3]
            rest = rest[4:]
        if rest[:3] == ['ip', 'link', 'show'] and 'dev' in rest:
            iface = rest[rest.index('dev') + 1]
            return subprocess.CompletedProcess(argv, 0 if (netns, iface) in self.existing else 1, '', '')
        if rest[:3] == ['tc', 'qdisc', 'show'] and 'dev' in rest:
            iface = rest[rest.index('dev') + 1]
            has = bool(self.tc_classes.get((netns, iface)))
            return subprocess.CompletedProcess(argv, 0, 'qdisc htb 1: root default 9999\n' if has else 'qdisc noqueue\n', '')
        if rest[:3] == ['tc', 'class', 'show'] and 'dev' in rest:
            iface = rest[rest.index('dev') + 1]
            lines = [f'class htb 1:{m} parent 1:1' for m in sorted(self.tc_classes.get((netns, iface), set()))]
            return subprocess.CompletedProcess(argv, 0, '\n'.join(lines), '')
        if rest[:3] == ['tc', 'class', 'replace'] and 'classid' in rest:
            iface = rest[rest.index('dev') + 1]
            cid = rest[rest.index('classid') + 1].split(':', 1)[1]
            self.tc_classes.setdefault((netns, iface), set()).add(cid)
        if rest[:3] == ['tc', 'class', 'del'] and 'classid' in rest:
            iface = rest[rest.index('dev') + 1]
            cid = rest[rest.index('classid') + 1].split(':', 1)[1]
            self.tc_classes.setdefault((netns, iface), set()).discard(cid)
        return subprocess.CompletedProcess(argv, 0, '', '')


class PanelAnalyticsStdlibTests(unittest.TestCase):
    def test_zero_destination_privacy_static_and_schema(self):
        for path in list((SERVER / 'telemetry').glob('*.py')) + [SERVER / 'bandwidth_shaper.py', PANEL / 'app.py', PANEL / 'broker.py']:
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
                    for bad in ('tcpdump', 'tshark', 'conntrack', 'services.jsonl'):
                        self.assertNotIn(bad, node.value, f'{bad} found in {path}')
                    self.assertNotIn('wg show', node.value, f'wg show found in {path}')
        raw_vici = 'list-sa event {v {state=ESTABLISHED remote-host=203.0.113.99 remote-id=device-abc remote-vips=[10.77.0.17] established=30 child-sas {c1 {bytes-in=10 bytes-out=20}}}}'
        parsed = parse_swanctl_sanitized(raw_vici)
        self.assertEqual(len(parsed), 1)
        self.assertNotIn('remote_host', parsed[0])
        self.assertNotIn('203.0.113.99', json.dumps(parsed))

        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / 't.sqlite3'
            TelemetryStore(db)
            with closing(sqlite3.connect(db)) as c:
                for (tbl,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                    for col in [r[1].lower() for r in c.execute(f'PRAGMA table_info({tbl})')]:
                        self.assertNotIn(col, FORBIDDEN_KEYS)

        with self.assertRaises(PrivacyViolationError):
            assert_zero_destination_record({'domain': 'example.com'})
        with self.assertRaises(PrivacyViolationError):
            assert_zero_destination_record({'ip': '1.1.1.1'})

    def test_shaper_end_to_end_rules_and_estonia_offline_collector(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            runner = FakeRunner()
            shaper = BandwidthShaper(root / 'limits.json', runner=runner)
            aid, did = 'a' * 24, 'b' * 32
            did2 = 'c' * 32
            accounts = {aid: {'enabled': True, 'devices': {
                did: {'type': 'wireguard', 'identity': 'wg:k1', 'address': '10.78.0.4/32'},
                did2: {'type': 'wireguard', 'identity': 'wg:k2', 'address': '10.78.0.5/32'},
            }}}
            # Default 200 Mbps applies automatically without limits.json
            self.assertEqual(shaper.effective_limit(shaper.load_limits(), aid, did)['download_mbps'], 200.0)
            shaper.set_limit(aid, download_mbps=25, upload_mbps=10, device_id=did)
            res = shaper.reconcile(accounts, [])
            self.assertEqual(res['active_limited_vips'], 2)
            cmds = [' '.join(c) for c in runner.commands]
            self.assertTrue(any('10.78.0.4/32' in c for c in cmds))
            self.assertTrue(any('10.78.0.5/32' in c for c in cmds))
            self.assertTrue(any('classid 1:1 htb rate 475000kbit ceil 475000kbit' in c for c in cmds))
            self.assertTrue(any('classid 1:10 htb rate 25000kbit ceil 60000kbit' in c for c in cmds))
            self.assertEqual(shaper.policy_summary(accounts)['default_limit_mbps'], 200.0)

            store = TelemetryStore(root / 't.sqlite3')
            col = Collector(
                store=store,
                shaper=shaper,
                estonia_poller=EstoniaPoller(key_path=root / 'no_key'),
                accounts_loader=lambda: accounts,
                wg_loader=lambda: [{'identity': 'wg:k1', 'state': 'ESTABLISHED', 'virtual_ips': [], 'children': [{'bytes_in': 1000, 'bytes_out': 2000}], 'type': 'wireguard'}],
                swanctl_loader=lambda: [],
                health_state_path=root / 'hs.json',
                health_log_path=root / 'hl.jsonl',
                linkrs_stats_path=root / 'lr.json',
                snapshot_path=root / 'snap.json',
                hsvds_stat_reader=lambda: {'user': 10, 'sys': 5, 'idle': 85, 'iowait': 0, 'irq': 0, 'softirq': 0, 'steal': 0, 'total': 100},
                hsvds_nics_reader=lambda: {},
                hsvds_units_reader=lambda: {'strongswan': {'active': 'active', 'sub': 'running', 'restarts': 0}},
            )
            snap = col.collect_once(now_ts=1765281600)
            self.assertFalse(snap['nodes']['estonia']['online'])
            self.assertEqual(delta_counter(500, 100), 100)
            self.assertGreater(vip_to_minor('10.77.0.2'), 0)

    def test_estonia_cpu_and_prometheus_parsing(self):
        prev = {'user': 100, 'sys': 50, 'idle': 800, 'iowait': 20, 'irq': 5, 'softirq': 20, 'steal': 5, 'total': 1000}
        cur = {'user': 200, 'sys': 100, 'idle': 1500, 'iowait': 40, 'irq': 10, 'softirq': 40, 'steal': 10, 'total': 1900}
        cpu = compute_cpu_pct(prev, cur)
        self.assertGreater(cpu['cpu_pct'], 0.0)
        prom = parse_prometheus_metrics('evgenium_tunnel_active_sessions 4\nevgenium_tunnel_heartbeat_rtt_microseconds 25880\n')
        self.assertEqual(prom['evgenium_tunnel_active_sessions'], 4.0)


if __name__ == '__main__':
    unittest.main()
