#!/usr/bin/env python3
"""Read-only Estonia node telemetry probe & HSVDS poller.

On Estonia (`/usr/local/sbin/evgenium-estonia-telemetry`), outputs strictly JSON
containing ONLY system health, NIC byte/drop/error counters, `evgenium-link-rs`
stats, `evgenium-direct-evgt-rs` Prometheus session/error counters, and systemd
unit health — ZERO client destinations, domains, DNS, SNI, or peer WAN IPs.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.request

from .privacy import assert_zero_destination_record, sanitize_linkrs_stats

ESTONIA_UNITS = (
    'evgenium-link-rs',
    'evgenium-direct-evgt-rs',
    'evgenium-direct-evgt',
    'evgenium-direct-ike',
    'evgenium-direct-tls',
    'evgenium-direct-gre',
    'evgenium-direct-health',
    'evgenium-ru-link-tcp',  # Shared TLS receiver for the Home standby.
    'evgenium-carrier-xhttp-cf',
    'x-ui',
    'nginx',
)
ESTONIA_NICS = ('eth0', 'evg-ru-wg', 'evg-link-rs', 'evg-gre-wan', 'evg-dir-host')


def read_proc_stat(path='/proc/stat'):
    try:
        for line in Path(path).read_text().splitlines():
            if line.startswith('cpu '):
                parts = [int(x) for x in line.split()[1:]]
                while len(parts) < 8:
                    parts.append(0)
                return {
                    'user': parts[0] + parts[1],
                    'sys': parts[2],
                    'idle': parts[3],
                    'iowait': parts[4],
                    'irq': parts[5],
                    'softirq': parts[6],
                    'steal': parts[7],
                    'total': sum(parts[:8]),
                }
    except OSError:
        pass
    return None


def compute_cpu_pct(prev, cur):
    if not prev or not cur:
        return {
            'cpu_pct': 0.0, 'cpu_user_pct': 0.0, 'cpu_sys_pct': 0.0,
            'cpu_iowait_pct': 0.0, 'cpu_softirq_pct': 0.0, 'cpu_steal_pct': 0.0,
        }
    dt = cur['total'] - prev['total']
    if dt <= 0:
        return {
            'cpu_pct': 0.0, 'cpu_user_pct': 0.0, 'cpu_sys_pct': 0.0,
            'cpu_iowait_pct': 0.0, 'cpu_softirq_pct': 0.0, 'cpu_steal_pct': 0.0,
        }
    d_idle = max(0, cur['idle'] - prev['idle'])
    d_iowait = max(0, cur['iowait'] - prev['iowait'])
    busy = max(0, dt - d_idle - d_iowait)
    return {
        'cpu_pct': round(busy * 100.0 / dt, 1),
        'cpu_user_pct': round(max(0, cur['user'] - prev['user']) * 100.0 / dt, 1),
        'cpu_sys_pct': round(max(0, cur['sys'] - prev['sys']) * 100.0 / dt, 1),
        'cpu_iowait_pct': round(d_iowait * 100.0 / dt, 1),
        'cpu_softirq_pct': round(max(0, cur['softirq'] - prev['softirq'] + cur['irq'] - prev['irq']) * 100.0 / dt, 1),
        'cpu_steal_pct': round(max(0, cur['steal'] - prev['steal']) * 100.0 / dt, 1),
    }


def read_meminfo(path='/proc/meminfo'):
    vals = {}
    try:
        for line in Path(path).read_text().splitlines():
            k, rest = line.split(':', 1)
            vals[k.strip()] = int(rest.strip().split()[0])
    except (OSError, ValueError):
        return {'ram_total_mb': 0, 'ram_avail_mb': 0, 'ram_used_mb': 0}
    total_mb = round(vals.get('MemTotal', 0) / 1024)
    avail_mb = round(vals.get('MemAvailable', vals.get('MemFree', 0)) / 1024)
    return {
        'ram_total_mb': total_mb,
        'ram_avail_mb': avail_mb,
        'ram_used_mb': max(0, total_mb - avail_mb),
    }


def read_loadavg(path='/proc/loadavg'):
    try:
        parts = Path(path).read_text().split()
        return float(parts[0]), float(parts[1]), float(parts[2])
    except (OSError, ValueError, IndexError):
        return 0.0, 0.0, 0.0


def read_disk(path='/'):
    try:
        st = os.statvfs(path)
        total = st.f_blocks * st.f_frsize
        avail = st.f_bavail * st.f_frsize
        used = max(0, total - st.f_bfree * st.f_frsize)
        pct = round((used * 100.0 / total), 1) if total > 0 else 0.0
        return {
            'disk_total_gb': round(total / (1024 ** 3), 2),
            'disk_used_gb': round(used / (1024 ** 3), 2),
            'disk_pct': pct,
        }
    except OSError:
        return {'disk_total_gb': 0.0, 'disk_used_gb': 0.0, 'disk_pct': 0.0}


def read_proc_net_dev(path='/proc/net/dev', interfaces=None):
    wanted = set(interfaces) if interfaces else None
    out = {}
    try:
        for line in Path(path).read_text().splitlines()[2:]:
            if ':' not in line:
                continue
            iface, rest = line.split(':', 1)
            iface = iface.strip()
            if wanted and iface not in wanted:
                continue
            cols = [int(x) for x in rest.split()]
            if len(cols) < 16:
                continue
            out[iface] = {
                'rx_bytes': cols[0],
                'rx_packets': cols[1],
                'rx_errs': cols[2],
                'rx_drop': cols[3],
                'tx_bytes': cols[8],
                'tx_packets': cols[9],
                'tx_errs': cols[10],
                'tx_drop': cols[11],
            }
    except OSError:
        pass
    return out


def parse_prometheus_metrics(text):
    metrics = {}
    for line in (text or '').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{[^}]*\})?\s+([-+eE0-9.]+)$', line)
        if not m:
            continue
        name, val = m.group(1), m.group(2)
        try:
            metrics[name] = float(val)
        except ValueError:
            continue
    return metrics


def read_http_metrics(url, timeout=1.5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return parse_prometheus_metrics(resp.read(262144).decode('utf-8', 'replace'))
    except Exception:
        return {}


def read_systemd_units(units, runner=None):
    out = {}
    run = runner or subprocess.run
    for unit in units:
        try:
            cp = run(
                ['systemctl', 'show', unit, '-p', 'ActiveState', '-p', 'SubState', '-p', 'NRestarts'],
                capture_output=True, text=True, timeout=2,
            )
            info = {}
            for line in (cp.stdout or '').splitlines():
                if '=' in line:
                    k, v = line.split('=', 1)
                    info[k] = v.strip()
            out[unit] = {
                'active': info.get('ActiveState', 'unknown'),
                'sub': info.get('SubState', 'unknown'),
                'restarts': int(info.get('NRestarts', '0') or 0),
            }
        except Exception:
            out[unit] = {'active': 'unknown', 'sub': 'unknown', 'restarts': 0}
    return out


def collect_estonia_local():
    """Collect read-only local metrics when executed on Estonia."""
    l1, l5, l15 = read_loadavg()
    mem = read_meminfo()
    disk = read_disk('/')
    nics = read_proc_net_dev(interfaces=ESTONIA_NICS)
    stat_raw = read_proc_stat()
    linkrs = None
    try:
        linkrs = sanitize_linkrs_stats(json.loads(Path('/run/evgenium-link-rs/stats.json').read_text()))
    except Exception:
        linkrs = None
    tunnel_rs_metrics = read_http_metrics('http://127.0.0.1:24596/metrics', timeout=1.5)
    units = read_systemd_units(ESTONIA_UNITS)
    payload = {
        'ts': int(time.time()),
        'node': 'estonia',
        'online': True,
        'proc_stat': stat_raw,
        'load1': l1,
        'load5': l5,
        'load15': l15,
        **mem,
        **disk,
        'nics': nics,
        'linkrs': linkrs,
        'tunnel_rs': {
            'active_sessions': int(tunnel_rs_metrics.get('evgenium_tunnel_active_sessions', tunnel_rs_metrics.get('active_sessions', 0))),
            'tls_handshake_errors_total': int(tunnel_rs_metrics.get('evgenium_tunnel_tls_handshake_errors_total', tunnel_rs_metrics.get('tls_handshake_errors_total', 0))),
            'crl_rejections_total': int(tunnel_rs_metrics.get('evgenium_tunnel_crl_rejections_total', tunnel_rs_metrics.get('crl_rejections_total', 0))),
            'queue_drops_total': int(tunnel_rs_metrics.get('evgenium_tunnel_queue_drops_total', tunnel_rs_metrics.get('queue_drops_total', 0))),
            'heartbeat_rtt_ms': round(tunnel_rs_metrics.get('evgenium_tunnel_heartbeat_rtt_microseconds', tunnel_rs_metrics.get('heartbeat_rtt_microseconds', 0.0)) / 1000.0, 2),
        },
        'units': units,
    }
    return assert_zero_destination_record(payload)


class EstoniaPoller:
    """Polls Estonia read-only over internal evg-wg (`10.203.81.2 -> 10.203.81.1:22`)."""

    def __init__(
        self,
        key_path='/etc/evgenium-telemetry/estonia_probe_key',
        known_hosts='/etc/evgenium-telemetry/known_hosts',
        netns='evg-link',
        target='root@10.203.81.1',
        runner=None,
    ):
        self.key_path = Path(key_path)
        self.known_hosts = Path(known_hosts)
        self.netns = netns
        self.target = target
        self.runner = runner or subprocess.run
        self._prev_stat = None
        self._prev_nics = None
        self._prev_ts = None

    def poll_raw(self):
        if not self.key_path.exists():
            return None
        cmd = [
            'ip', 'netns', 'exec', self.netns,
            'ssh',
            '-F', '/dev/null',
            '-i', str(self.key_path),
            '-o', 'BatchMode=yes',
            '-o', 'ConnectTimeout=3',
            '-o', 'ServerAliveInterval=2',
            '-o', 'ServerAliveCountMax=1',
            '-o', f'UserKnownHostsFile={self.known_hosts}',
            '-o', 'StrictHostKeyChecking=yes' if self.known_hosts.exists() else 'StrictHostKeyChecking=no',
            self.target,
        ]
        try:
            cp = self.runner(cmd, capture_output=True, text=True, timeout=5)
            if cp.returncode != 0 or not cp.stdout.strip():
                return None
            return assert_zero_destination_record(json.loads(cp.stdout.strip().splitlines()[-1]))
        except Exception:
            return None

    def poll(self, now_ts=None):
        ts = int(now_ts if now_ts is not None else time.time())
        raw = self.poll_raw()
        if not raw or not raw.get('online'):
            return {
                'ts': ts,
                'node': 'estonia',
                'online': False,
                'cpu_pct': 0.0, 'cpu_user_pct': 0.0, 'cpu_sys_pct': 0.0,
                'cpu_iowait_pct': 0.0, 'cpu_softirq_pct': 0.0, 'cpu_steal_pct': 0.0,
                'load1': 0.0, 'load5': 0.0, 'load15': 0.0,
                'ram_used_mb': 0, 'ram_total_mb': 0, 'ram_avail_mb': 0,
                'disk_used_gb': 0.0, 'disk_total_gb': 0.0, 'disk_pct': 0.0,
                'nic_rx_mbps': 0.0, 'nic_tx_mbps': 0.0, 'nic_drops': 0, 'nic_errors': 0,
                'nics': {},
                'sessions_wg': 0, 'sessions_ikev2': 0, 'sessions_tunnel_rs': 0,
                'units': {},
                'linkrs': None,
                'tunnel_rs': {},
            }

        dt = max(1.0, float(ts - self._prev_ts)) if self._prev_ts else 5.0
        cpu = compute_cpu_pct(self._prev_stat, raw.get('proc_stat'))
        self._prev_stat = raw.get('proc_stat')

        nics_out = {}
        raw_nics = raw.get('nics') or {}
        total_rx_mbps = 0.0
        total_tx_mbps = 0.0
        total_drops = 0
        total_errors = 0
        for iface, counters in raw_nics.items():
            prev_c = (self._prev_nics or {}).get(iface)
            rx_delta = max(0, counters['rx_bytes'] - prev_c['rx_bytes']) if (prev_c and counters['rx_bytes'] >= prev_c['rx_bytes']) else 0
            tx_delta = max(0, counters['tx_bytes'] - prev_c['tx_bytes']) if (prev_c and counters['tx_bytes'] >= prev_c['tx_bytes']) else 0
            rx_mbps = round((rx_delta * 8.0) / (dt * 1_000_000.0), 3)
            tx_mbps = round((tx_delta * 8.0) / (dt * 1_000_000.0), 3)
            drops = int(counters.get('rx_drop', 0)) + int(counters.get('tx_drop', 0))
            errs = int(counters.get('rx_errs', 0)) + int(counters.get('tx_errs', 0))
            nics_out[iface] = {
                'rx_mbps': rx_mbps,
                'tx_mbps': tx_mbps,
                'drops': drops,
                'errors': errs,
            }
            if iface == 'eth0':
                total_rx_mbps = rx_mbps
                total_tx_mbps = tx_mbps
            total_drops += drops
            total_errors += errs

        if total_rx_mbps == 0.0 and total_tx_mbps == 0.0 and nics_out:
            first = next(iter(nics_out.values()))
            total_rx_mbps = first['rx_mbps']
            total_tx_mbps = first['tx_mbps']

        self._prev_nics = raw_nics
        self._prev_ts = ts

        tunnel_rs = raw.get('tunnel_rs') or {}
        return assert_zero_destination_record({
            'ts': ts,
            'node': 'estonia',
            'online': True,
            **cpu,
            'load1': float(raw.get('load1', 0.0)),
            'load5': float(raw.get('load5', 0.0)),
            'load15': float(raw.get('load15', 0.0)),
            'ram_used_mb': int(raw.get('ram_used_mb', 0)),
            'ram_total_mb': int(raw.get('ram_total_mb', 0)),
            'ram_avail_mb': int(raw.get('ram_avail_mb', 0)),
            'disk_used_gb': float(raw.get('disk_used_gb', 0.0)),
            'disk_total_gb': float(raw.get('disk_total_gb', 0.0)),
            'disk_pct': float(raw.get('disk_pct', 0.0)),
            'nic_rx_mbps': total_rx_mbps,
            'nic_tx_mbps': total_tx_mbps,
            'nic_drops': total_drops,
            'nic_errors': total_errors,
            'nics': nics_out,
            'sessions_wg': 0,
            'sessions_ikev2': 0,
            'sessions_tunnel_rs': int(tunnel_rs.get('active_sessions', 0)),
            'units': raw.get('units') or {},
            'linkrs': raw.get('linkrs'),
            'tunnel_rs': tunnel_rs,
        })


if __name__ == '__main__':
    print(json.dumps(collect_estonia_local(), separators=(',', ':')))
