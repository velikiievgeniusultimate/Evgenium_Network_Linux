#!/usr/bin/env python3
"""Continuous 5s zero-destination telemetry collector daemon (`evgenium-telemetry.service`)."""
import argparse
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bandwidth_shaper import BandwidthShaper, DEFAULT_LIMITS_PATH
from telemetry.estonia_telemetry import (
    EstoniaPoller,
    compute_cpu_pct,
    read_disk,
    read_http_metrics,
    read_loadavg,
    read_meminfo,
    read_proc_net_dev,
    read_proc_stat,
    read_systemd_units,
)
from telemetry.incidents import IncidentEngine
from telemetry.privacy import (
    assert_zero_destination_record,
    sanitize_client_session,
    sanitize_health_row,
    sanitize_linkrs_stats,
)
from telemetry.storage import TelemetryStore

HSVDS_UNITS = (
    'strongswan',
    'evgenium-link-rs',
    'evgenium-resilient-link',
    'evgenium-tunnel-rs-hsvds',
    'evgenium-wireguard-ingress',
    'evgenium-enrollment',
    'evgenium-connect-front',
    'evgenium-panel',
    'evgenium-panel-broker',
    'evgenium-panel-tunnel',
    'evgenium-link-xhttp-cf',
    'evgenium-direct-gre',
)
HSVDS_NICS = ('enp3s0', 'evg-clients', 'evg-link-rs', 'evg-relay-host', 'evg-gre-wan')


def atomic_json_group(path, data, group_name='evg-panel', mode=0o640):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o750)
    tmp = path.with_suffix('.tmp')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, 'w') as stream:
        json.dump(data, stream, separators=(',', ':'))
        stream.flush()
        os.fsync(stream.fileno())
    try:
        import grp
        gid = grp.getgrnam(group_name).gr_gid
        os.chown(path.parent, 0, gid)
        os.chown(tmp, 0, gid)
    except (ImportError, KeyError, PermissionError):
        pass
    os.replace(tmp, path)


def load_module(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def parse_swanctl_sanitized(raw):
    """Parse `swanctl --list-sas --raw` stripping `remote-host` immediately."""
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


def delta_counter(prev_val, cur_val):
    if prev_val is None:
        return 0
    if cur_val >= prev_val:
        return cur_val - prev_val
    return cur_val


class Collector:
    """Samples HSVDS, Estonia, VPN clients, interserver link, and shaper stats."""

    def __init__(
        self,
        store,
        shaper=None,
        estonia_poller=None,
        accounts_loader=None,
        wg_loader=None,
        swanctl_loader=None,
        health_state_path='/var/lib/evgenium-link/resilient-health-state.json',
        health_log_path='/var/log/evgenium-link/health.jsonl',
        linkrs_stats_path='/run/evgenium-link-rs/stats.json',
        snapshot_path='/run/evgenium-telemetry/snapshot.json',
        tunnel_rs_url='http://127.0.0.1:24597/metrics',
        hsvds_stat_reader=None,
        hsvds_nics_reader=None,
        hsvds_units_reader=None,
    ):
        self.store = store
        self.shaper = shaper or BandwidthShaper()
        self.estonia_poller = estonia_poller or EstoniaPoller()
        self.accounts_loader = accounts_loader
        self.wg_loader = wg_loader
        self.swanctl_loader = swanctl_loader
        self.health_state_path = Path(health_state_path)
        self.linkrs_stats_path = Path(linkrs_stats_path)
        self.snapshot_path = Path(snapshot_path)
        self.tunnel_rs_url = tunnel_rs_url
        self.hsvds_stat_reader = hsvds_stat_reader or read_proc_stat
        self.hsvds_nics_reader = hsvds_nics_reader or (lambda: read_proc_net_dev(interfaces=HSVDS_NICS))
        self.hsvds_units_reader = hsvds_units_reader or (lambda: read_systemd_units(HSVDS_UNITS))
        self.incidents = IncidentEngine(store, health_log=health_log_path)

        self._prev_ts = None
        self._prev_hsvds_stat = None
        self._prev_hsvds_nics = None
        self._prev_linkrs = None
        self._prev_clients = {}
        self._prev_shaper = {}
        self._prev_ike_vips = {}
        self._tick_count = 0

    def _read_ikev2(self):
        if self.swanctl_loader:
            return [sanitize_client_session(s) for s in (self.swanctl_loader() or [])]
        try:
            cp = subprocess.run(['swanctl', '--list-sas', '--raw'], capture_output=True, text=True, timeout=4)
            if cp.returncode == 0:
                return parse_swanctl_sanitized(cp.stdout)
        except Exception:
            pass
        return []

    def _read_wg(self):
        if self.wg_loader:
            return [sanitize_client_session(s) for s in (self.wg_loader() or [])]
        return []

    def _read_accounts(self):
        if self.accounts_loader:
            return self.accounts_loader() or {}
        try:
            return json.loads(Path('/var/lib/evgenium-enrollment/accounts.json').read_text())
        except Exception:
            return {}

    def _collect_hsvds_system(self, ts, dt, wg_online_cnt, ike_online_cnt, trs_sessions):
        stat_now = self.hsvds_stat_reader()
        cpu = compute_cpu_pct(self._prev_hsvds_stat, stat_now)
        self._prev_hsvds_stat = stat_now

        l1, l5, l15 = read_loadavg()
        mem = read_meminfo()
        disk = read_disk('/')
        raw_nics = self.hsvds_nics_reader() or {}
        nics_out = {}
        rx_main = 0.0
        tx_main = 0.0
        drops_total = 0
        errs_total = 0
        for iface, counters in raw_nics.items():
            prev_c = (self._prev_hsvds_nics or {}).get(iface)
            rx_d = delta_counter(prev_c['rx_bytes'], counters['rx_bytes']) if prev_c else 0
            tx_d = delta_counter(prev_c['tx_bytes'], counters['tx_bytes']) if prev_c else 0
            rx_m = round((rx_d * 8.0) / (dt * 1_000_000.0), 3)
            tx_m = round((tx_d * 8.0) / (dt * 1_000_000.0), 3)
            dr = int(counters.get('rx_drop', 0)) + int(counters.get('tx_drop', 0))
            er = int(counters.get('rx_errs', 0)) + int(counters.get('tx_errs', 0))
            nics_out[iface] = {'rx_mbps': rx_m, 'tx_mbps': tx_m, 'drops': dr, 'errors': er}
            if iface == 'enp3s0':
                rx_main, tx_main = rx_m, tx_m
            drops_total += dr
            errs_total += er
        if rx_main == 0.0 and tx_main == 0.0 and nics_out:
            first = next(iter(nics_out.values()))
            rx_main, tx_main = first['rx_mbps'], first['tx_mbps']
        self._prev_hsvds_nics = raw_nics

        units = self.hsvds_units_reader() or {}
        return {
            'ts': ts,
            'node': 'hsvds',
            'online': True,
            **cpu,
            'load1': l1,
            'load5': l5,
            'load15': l15,
            'ram_used_mb': mem['ram_used_mb'],
            'ram_total_mb': mem['ram_total_mb'],
            'ram_avail_mb': mem['ram_avail_mb'],
            'disk_used_gb': disk['disk_used_gb'],
            'disk_total_gb': disk['disk_total_gb'],
            'disk_pct': disk['disk_pct'],
            'nic_rx_mbps': rx_main,
            'nic_tx_mbps': tx_main,
            'nic_drops': drops_total,
            'nic_errors': errs_total,
            'nics': nics_out,
            'sessions_wg': wg_online_cnt,
            'sessions_ikev2': ike_online_cnt,
            'sessions_tunnel_rs': trs_sessions,
            'units': units,
        }

    def _collect_link(self, ts, dt, tunnel_rtt_ms):
        health_row = None
        try:
            health_row = sanitize_health_row(json.loads(self.health_state_path.read_text()))
        except Exception:
            health_row = None

        linkrs = None
        try:
            linkrs = sanitize_linkrs_stats(json.loads(self.linkrs_stats_path.read_text()))
        except Exception:
            linkrs = None

        rx_mbps = 0.0
        tx_mbps = 0.0
        loss_d = fec_sent_d = fec_rec_d = reord_d = aead_d = replay_d = send_d = 0
        if linkrs:
            prev = self._prev_linkrs
            if prev:
                rx_d = delta_counter(prev['rx_bytes'], linkrs['rx_bytes'])
                tx_d = delta_counter(prev['tx_bytes'], linkrs['tx_bytes'])
                rx_mbps = round((rx_d * 8.0) / (dt * 1_000_000.0), 3)
                tx_mbps = round((tx_d * 8.0) / (dt * 1_000_000.0), 3)
                loss_d = delta_counter(prev['loss'], linkrs['loss'])
                fec_sent_d = delta_counter(prev['fec_sent'], linkrs['fec_sent'])
                fec_rec_d = delta_counter(prev['fec_recovered'], linkrs['fec_recovered'])
                reord_d = delta_counter(prev['reordered'], linkrs['reordered'])
                aead_d = delta_counter(prev['aead_err'], linkrs['aead_err'])
                replay_d = delta_counter(prev['replay_drop'], linkrs['replay_drop'])
                send_d = delta_counter(prev['send_err'], linkrs['send_err'])
            self._prev_linkrs = linkrs

        mp = (health_row or {}).get('main_probe') or {}
        return {
            'ts': ts,
            'mode': (health_row or {}).get('mode') or ('linkrs' if linkrs else 'unknown'),
            'endpoint_matches_mode': bool((health_row or {}).get('endpoint_matches_mode', True)),
            'inner_ok': bool((health_row or {}).get('inner_ok', bool(linkrs and linkrs.get('peer_ready')))),
            'egress_ok': (health_row or {}).get('egress_ok'),
            'egress_age_s': (health_row or {}).get('egress_age_s'),
            'rx_mbps': rx_mbps,
            'tx_mbps': tx_mbps,
            'rtt_ms': mp.get('ms'),
            'tunnel_rtt_ms': tunnel_rtt_ms,
            'loss_delta': loss_d,
            'fec_sent_delta': fec_sent_d,
            'fec_recovered_delta': fec_rec_d,
            'reordered_delta': reord_d,
            'aead_err_delta': aead_d,
            'replay_drop_delta': replay_d,
            'send_err_delta': send_d,
            'peer_ready': bool(linkrs.get('peer_ready')) if linkrs else False,
            'handshakes': int(linkrs.get('handshakes', 0)) if linkrs else 0,
            'per_proto': (linkrs or {}).get('per_proto', []),
            'paths': (health_row or {}).get('paths', {}),
        }

    def collect_once(self, now_ts=None):
        ts = int(now_ts if now_ts is not None else time.time())
        dt = max(1.0, float(ts - self._prev_ts)) if self._prev_ts else 5.0
        self._tick_count += 1

        accounts = self._read_accounts()
        wg_sessions = self._read_wg()
        ike_sessions = self._read_ikev2()
        all_sessions = wg_sessions + ike_sessions

        session_by_id = {}
        for s in all_sessions:
            ident = s.get('identity')
            if not ident:
                continue
            cur = session_by_id.setdefault(ident, [])
            cur.append(s)

        # Reconcile shaper when IKEv2 dynamic VIPs change or every 3 cycles (15s)
        ike_vips_now = {
            s['identity']: tuple(sorted(s.get('virtual_ips') or []))
            for s in ike_sessions if s.get('state') == 'ESTABLISHED'
        }
        if ike_vips_now != self._prev_ike_vips or self._tick_count % 3 == 1:
            try:
                self.shaper.reconcile(accounts, ike_sessions, wg_sessions=wg_sessions)
            except Exception:
                pass
            self._prev_ike_vips = ike_vips_now

        limits = self.shaper.load_limits()
        shaper_stats = {}
        shaper_stats_ok = False
        try:
            shaper_stats = self.shaper.collect_stats(accounts, ike_sessions)
            shaper_stats_ok = True
        except Exception:
            shaper_stats = {}
            shaper_stats_ok = False

        # Build raw per-device counters & compute upload (bytes_in) vs download (bytes_out)
        client_rows = []
        seen_dev_ids = set()
        total_bps = 0.0
        for acc_id, acc in accounts.items():
            if acc.get('deleted'):
                continue
            for dev_id, dev in (acc.get('devices') or {}).items():
                if dev.get('disabled') and dev.get('revoked'):
                    continue
                seen_dev_ids.add(dev_id)
                ident = dev.get('identity', '')
                proto = dev.get('type', 'ikev2')
                sess_list = session_by_id.get(ident, [])
                online = any(s.get('state') == 'ESTABLISHED' for s in sess_list)
                # Server RX = client upload (`bytes_in`); Server TX = client download (`bytes_out`)
                upload_total = sum(
                    sum(ch.get('bytes_in', 0) for ch in s.get('children', []))
                    for s in sess_list
                )
                download_total = sum(
                    sum(ch.get('bytes_out', 0) for ch in s.get('children', []))
                    for s in sess_list
                )
                prev = self._prev_clients.get(dev_id)
                up_delta = delta_counter(prev['up'], upload_total) if (prev and sess_list) else 0
                dn_delta = delta_counter(prev['dn'], download_total) if (prev and sess_list) else 0
                if sess_list:
                    self._prev_clients[dev_id] = {'up': upload_total, 'dn': download_total}

                up_mbps = round((up_delta * 8.0) / (dt * 1_000_000.0), 3)
                dn_mbps = round((dn_delta * 8.0) / (dt * 1_000_000.0), 3)
                total_bps += up_mbps + dn_mbps

                vip = ''
                if proto == 'wireguard' and dev.get('address'):
                    vip = str(dev['address']).split('/')[0]
                elif sess_list:
                    for s in sess_list:
                        if s.get('virtual_ips'):
                            vip = s['virtual_ips'][0].split('/')[0]
                            break

                uptimes = [s['connected_seconds'] for s in sess_list if s.get('connected_seconds') is not None]
                handshakes = [s['handshake_at'] for s in sess_list if s.get('handshake_at') is not None]
                eff_lim = self.shaper.effective_limit(limits, acc_id, dev_id)
                st_info = shaper_stats.get(dev_id)
                prev_sh = self._prev_shaper.get(dev_id)
                if not shaper_stats_ok:
                    drops_delta = 0
                    over_delta = 0
                elif st_info is None:
                    drops_delta = 0
                    over_delta = 0
                    self._prev_shaper[dev_id] = {'drops': 0, 'overlimits': 0}
                else:
                    cur_drops = int(st_info.get('drops', 0))
                    cur_over = int(st_info.get('overlimits', 0))
                    if prev_sh is None:
                        drops_delta = 0
                        over_delta = 0
                    else:
                        drops_delta = delta_counter(prev_sh['drops'], cur_drops)
                        over_delta = delta_counter(prev_sh['overlimits'], cur_over)
                    self._prev_shaper[dev_id] = {'drops': cur_drops, 'overlimits': cur_over}

                client_rows.append({
                    'ts': ts,
                    'account_id': acc_id,
                    'device_id': dev_id,
                    'identity': ident,
                    'protocol': proto,
                    'virtual_ip': vip,
                    'online': online,
                    'upload_mbps': up_mbps,
                    'download_mbps': dn_mbps,
                    'upload_bytes_delta': up_delta,
                    'download_bytes_delta': dn_delta,
                    'upload_total_bytes': upload_total,
                    'download_total_bytes': download_total,
                    'load_share_pct': 0.0,
                    'uptime_s': max(uptimes) if uptimes else None,
                    'handshake_at': max(handshakes) if handshakes else None,
                    'limit_download_mbps': eff_lim.get('download_mbps'),
                    'limit_upload_mbps': eff_lim.get('upload_mbps'),
                    'throttled_drops': drops_delta,
                    'throttled_overlimits': over_delta,
                })

        for stale_did in list(self._prev_shaper):
            if stale_did not in seen_dev_ids:
                del self._prev_shaper[stale_did]
        for stale_did in list(self._prev_clients):
            if stale_did not in seen_dev_ids:
                del self._prev_clients[stale_did]

        if total_bps > 0:
            for row in client_rows:
                row['load_share_pct'] = round(((row['upload_mbps'] + row['download_mbps']) / total_bps) * 100.0, 2)

        trs_raw = read_http_metrics(self.tunnel_rs_url, timeout=1.0)
        trs_hsvds = {
            'active_sessions': int(trs_raw.get('evgenium_tunnel_active_sessions', trs_raw.get('active_sessions', 0))),
            'tls_handshake_errors_total': int(trs_raw.get('evgenium_tunnel_tls_handshake_errors_total', trs_raw.get('tls_handshake_errors_total', 0))),
            'crl_rejections_total': int(trs_raw.get('evgenium_tunnel_crl_rejections_total', trs_raw.get('crl_rejections_total', 0))),
            'queue_drops_total': int(trs_raw.get('evgenium_tunnel_queue_drops_total', trs_raw.get('queue_drops_total', 0))),
            'heartbeat_rtt_ms': round(trs_raw.get('evgenium_tunnel_heartbeat_rtt_microseconds', trs_raw.get('heartbeat_rtt_microseconds', 0.0)) / 1000.0, 2) or None,
        }

        wg_online_cnt = sum(1 for s in wg_sessions if s.get('state') == 'ESTABLISHED')
        ike_online_cnt = sum(1 for s in ike_sessions if s.get('state') == 'ESTABLISHED')
        hsvds_sys = self._collect_hsvds_system(ts, dt, wg_online_cnt, ike_online_cnt, trs_hsvds['active_sessions'])
        estonia_sys = self.estonia_poller.poll(now_ts=ts)
        link_sample = self._collect_link(ts, dt, trs_hsvds.get('heartbeat_rtt_ms'))

        self.store.write_tick(ts, [hsvds_sys, estonia_sys], link_sample, client_rows)
        self.incidents.process_health_jsonl(now_ts=ts)
        self.incidents.evaluate_tick(ts, hsvds_sys, estonia_sys, link_sample, trs_hsvds, client_rows)
        self.incidents.scan_journal_errors(now_ts=ts)

        try:
            shaper_policy = self.shaper.policy_summary(accounts, ike_sessions, wg_sessions=wg_sessions)
        except Exception:
            shaper_policy = {
                'default_limit_mbps': 200.0,
                'root_cap_mbps': 475.0,
                'control_reserve_mbps': 25.0,
                'fair_share_active': True,
                'control_class_drops': 0,
                'control_class_overlimits': 0,
                'control_class_packets': 0,
                'active_shaped_clients': 0,
                'mode': 'two_tier_htb_fq_codel',
            }
        assert_zero_destination_record(shaper_policy, 'shaper_policy')
        self.store.set_state('shaper_policy', shaper_policy)

        snapshot = assert_zero_destination_record({
            'sampled_at': ts,
            'nodes': {'hsvds': hsvds_sys, 'estonia': estonia_sys},
            'link': link_sample,
            'clients_online': sum(1 for r in client_rows if r['online']),
            'clients_total': len(client_rows),
            'shaper_policy': shaper_policy,
        })
        atomic_json_group(self.snapshot_path, snapshot)
        self._prev_ts = ts
        return snapshot


def main():
    parser = argparse.ArgumentParser(description='EvgeniumVPN zero-destination telemetry collector')
    parser.add_argument('--db', default='/var/lib/evgenium-telemetry/telemetry.sqlite3')
    parser.add_argument('--snapshot', default='/run/evgenium-telemetry/snapshot.json')
    parser.add_argument('--limits', default=DEFAULT_LIMITS_PATH)
    parser.add_argument('--issuer', default='/usr/local/sbin/evgenium-token-issuer')
    parser.add_argument('--interval', type=int, default=5)
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()

    os.umask(0o027)
    store = TelemetryStore(args.db)

    def _fix_db_perms():
        try:
            import grp
            gid = grp.getgrnam('evg-panel').gr_gid
            os.chown(Path(args.db).parent, 0, gid)
            os.chown(args.db, 0, gid)
            Path(args.db).chmod(0o640)
            for suffix in ('-journal', '-wal', '-shm'):
                p = Path(str(args.db) + suffix)
                if p.exists():
                    os.chown(p, 0, gid)
                    p.chmod(0o640)
        except (ImportError, KeyError, PermissionError):
            pass

    _fix_db_perms()

    issuer_mod = load_module('evg_issuer', args.issuer) if Path(args.issuer).exists() else None
    collector = Collector(
        store=store,
        shaper=BandwidthShaper(limits_path=args.limits),
        accounts_loader=issuer_mod.accounts if issuer_mod else None,
        wg_loader=(lambda: issuer_mod.wireguard.connections().get('items', [])) if issuer_mod else None,
    )

    running = True
    def _stop(*_):
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    while running:
        t0 = time.monotonic()
        try:
            collector.collect_once()
            _fix_db_perms()
        except Exception as exc:
            print(f'telemetry tick error: {exc}', file=sys.stderr)
        if args.once:
            break
        elapsed = time.monotonic() - t0
        sleep_s = max(0.5, args.interval - elapsed)
        for _ in range(int(sleep_s * 5)):
            if not running:
                break
            time.sleep(0.2)


if __name__ == '__main__':
    main()
