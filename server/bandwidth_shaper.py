"""Two-tier fair kernel bandwidth shaper (tc HTB + fq_codel) for WireGuard & IKEv2.

R3-safe placement on HSVDS:
  100% of forwarded WireGuard (10.78.0.0/16) & IKEv2 (10.77.0.0/24) traffic
  traverses `evg-relay-host` (root netns) <-> `evg-relay-peer` (netns `evg-link`):
    - Client Download (Estonia -> Client): egress HTB + fq_codel on `evg-relay-peer`
      (inside `netns evg-link`), matching `ip dst <vip>/32`. Optional matching
      egress HTB on `evg-clients` for WG `dst <vip>/32` covers local Russia-exit.
    - Client Upload (Client -> Estonia): egress HTB + fq_codel on `evg-relay-host`
      (root netns), matching `ip src <vip>/32`.
  - Tier 1 (Root `1:1`): aggregate cap at 475 Mbps (`ROOT_AGGREGATE_CAP_MBPS`)
    just below the ~510-575 Mbps external HSVDS<->Estonia policer so queuing stays
    under local fq_codel rather than hitting external tail-drops.
  - Priority class `1:10` (`rate 25mbit ceil 60mbit prio 0 quantum 300`, `fq_codel`)
    with `u32` `prio 1` rules matching ONLY ICMP, UDP/TCP port 53 (header only),
    and small control/keepalive/ACK packets (<128B IP length) — strictly zero
    destination/DNS-name/URL/SNI inspection.
  - Tier 2 (Per-client classes + default fallback `1:9999` capped at 200 Mbps):
    every client defaults to 200 Mbps (`DEFAULT_CLIENT_LIMIT_MBPS`) with equal
    fair-share `rate` allocation across active clients (`sum(rates) <= 475 Mbps`).
"""
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time

DEFAULT_LIMITS_PATH = '/var/lib/evgenium-panel-broker/limits.json'
MIN_MBPS = 0.5
MAX_MBPS = 1000.0
DEFAULT_CLIENT_LIMIT_MBPS = 200.0
ROOT_AGGREGATE_CAP_MBPS = 475.0
CONTROL_RESERVE_MBPS = 25.0
CONTROL_CEIL_MBPS = 60.0
DEFAULT_FALLBACK_RATE_MBPS = 10.0
AVAILABLE_SHARE_MBPS = ROOT_AGGREGATE_CAP_MBPS - CONTROL_RESERVE_MBPS
CLIENT_SHARE_POOL_MBPS = AVAILABLE_SHARE_MBPS - DEFAULT_FALLBACK_RATE_MBPS
CONTROL_CLASS_HEX = '10'
CONTROL_CLASS_MINOR = int(CONTROL_CLASS_HEX, 16)
DEFAULT_CLASS_HEX = '9999'
DEFAULT_CLASS_MINOR = int(DEFAULT_CLASS_HEX, 16)
RESERVED_MINORS = frozenset({0, 1, 10, CONTROL_CLASS_MINOR, DEFAULT_CLASS_MINOR})
SHAPER_MODE = 'two_tier_htb_fq_codel'


def validate_mbps(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('invalid_speed_limit')
    val = float(value)
    if not math.isfinite(val) or val < MIN_MBPS or val > MAX_MBPS:
        raise ValueError('invalid_speed_limit')
    return round(val, 2)


def validate_id(value, length, name):
    if not isinstance(value, str) or not re.fullmatch(rf'[a-f0-9]{{{length}}}', value):
        raise ValueError(name)
    return value


def vip_to_minor(vip_str):
    """Deterministic class minor ID in 10..9990 for a client VIP (`10.77.x.y` or `10.78.x.y`)."""
    addr = ipaddress.ip_address(vip_str.split('/')[0])
    octets = addr.packed
    if octets[0] == 10 and octets[1] == 77:
        return 1000 + octets[2] * 256 + octets[3] if octets[2] == 0 else 1500 + ((octets[2] * 256 + octets[3]) % 1000)
    return 2500 + ((octets[2] * 256 + octets[3]) % 7400)


class SubprocessRunner:
    """Default CommandRunner executing ip/tc commands."""

    def run(self, argv, check=False, timeout=5):
        cp = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        if check and cp.returncode != 0:
            raise RuntimeError(f'command_failed:{" ".join(argv)}:{cp.stderr.strip()}')
        return cp


class BandwidthShaper:
    """Manages persistent per-account/per-device speed limits and kernel `tc` HTB rules."""

    def __init__(
        self,
        limits_path=DEFAULT_LIMITS_PATH,
        runner=None,
        relay_host_if='evg-relay-host',
        relay_peer_if='evg-relay-peer',
        relay_peer_netns='evg-link',
        wg_if='evg-clients',
    ):
        self.limits_path = Path(limits_path)
        self.runner = runner or SubprocessRunner()
        self.relay_host_if = relay_host_if
        self.relay_peer_if = relay_peer_if
        self.relay_peer_netns = relay_peer_netns
        self.wg_if = wg_if

    def load_limits(self):
        try:
            data = json.loads(self.limits_path.read_text())
            if isinstance(data, dict):
                data.setdefault('accounts', {})
                data.setdefault('devices', {})
                return data
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            pass
        return {'accounts': {}, 'devices': {}}

    def save_limits(self, data):
        self.limits_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        tmp = self.limits_path.with_suffix('.new')
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream, separators=(',', ':'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, self.limits_path)

    def set_limit(self, account_id, download_mbps=None, upload_mbps=None, device_id=None, unlimited=False):
        validate_id(account_id, 24, 'invalid_account')
        if device_id is not None:
            validate_id(device_id, 32, 'device_missing')
        is_unlimited = bool(unlimited)
        dn = None if is_unlimited else validate_mbps(download_mbps)
        up = None if is_unlimited else validate_mbps(upload_mbps)
        data = self.load_limits()
        now = int(time.time())
        if device_id is None:
            if not is_unlimited and dn is None and up is None:
                data['accounts'].pop(account_id, None)
            else:
                entry = {
                    'download_mbps': dn,
                    'upload_mbps': up,
                    'updated_at': now,
                }
                if is_unlimited:
                    entry['unlimited'] = True
                data['accounts'][account_id] = entry
        else:
            if not is_unlimited and dn is None and up is None:
                data['devices'].pop(device_id, None)
            else:
                entry = {
                    'account_id': account_id,
                    'download_mbps': dn,
                    'upload_mbps': up,
                    'updated_at': now,
                }
                if is_unlimited:
                    entry['unlimited'] = True
                data['devices'][device_id] = entry
        self.save_limits(data)
        return data

    def clear_limit(self, account_id, device_id=None):
        validate_id(account_id, 24, 'invalid_account')
        data = self.load_limits()
        if device_id is not None:
            validate_id(device_id, 32, 'device_missing')
            data['devices'].pop(device_id, None)
        else:
            data['accounts'].pop(account_id, None)
            for did in [k for k, v in data['devices'].items() if v.get('account_id') == account_id]:
                data['devices'].pop(did, None)
        self.save_limits(data)
        return data

    @staticmethod
    def effective_limit(limits, account_id, device_id):
        dev_lim = (limits.get('devices') or {}).get(device_id) or {}
        acc_lim = (limits.get('accounts') or {}).get(account_id) or {}

        def _resolve_dir(key):
            if dev_lim.get(key) is not None:
                return float(dev_lim[key]), 'device'
            if dev_lim.get('unlimited') is True:
                return ROOT_AGGREGATE_CAP_MBPS, 'device_unlimited'
            if acc_lim.get(key) is not None:
                return float(acc_lim[key]), 'account'
            if acc_lim.get('unlimited') is True:
                return ROOT_AGGREGATE_CAP_MBPS, 'account_unlimited'
            return DEFAULT_CLIENT_LIMIT_MBPS, 'default'

        dn, dn_src = _resolve_dir('download_mbps')
        up, up_src = _resolve_dir('upload_mbps')
        return {
            'download_mbps': dn,
            'upload_mbps': up,
            'download_source': dn_src,
            'upload_source': up_src,
            'is_default': (dn_src == 'default' and up_src == 'default'),
            'unlimited': (dn_src.endswith('_unlimited') and up_src.endswith('_unlimited')),
        }

    def _iface_exists(self, iface, netns=None):
        cmd = (['ip', 'netns', 'exec', netns] if netns else []) + ['ip', 'link', 'show', 'dev', iface]
        return self.runner.run(cmd).returncode == 0

    def _tc(self, args, netns=None, check=False):
        cmd = (['ip', 'netns', 'exec', netns] if netns else []) + ['tc'] + args
        return self.runner.run(cmd, check=check)

    def _ensure_root_htb(self, iface, netns=None):
        """Idempotent two-tier HTB root `1:1` (475M), priority `1:10` (25M/60M), fallback `1:9999` (10M/200M)."""
        cp = self._tc(['qdisc', 'show', 'dev', iface], netns=netns)
        if 'htb 1:' not in (cp.stdout or ''):
            self._tc(['qdisc', 'replace', 'dev', iface, 'root', 'handle', '1:', 'htb', 'default', DEFAULT_CLASS_HEX], netns=netns, check=True)
        root_kbit = int(round(ROOT_AGGREGATE_CAP_MBPS * 1000))
        ctrl_rate_kbit = int(round(CONTROL_RESERVE_MBPS * 1000))
        ctrl_ceil_kbit = int(round(CONTROL_CEIL_MBPS * 1000))
        fb_rate_kbit = int(round(DEFAULT_FALLBACK_RATE_MBPS * 1000))
        fb_ceil_kbit = int(round(DEFAULT_CLIENT_LIMIT_MBPS * 1000))

        self._tc([
            'class', 'replace', 'dev', iface, 'parent', '1:', 'classid', '1:1',
            'htb', 'rate', f'{root_kbit}kbit', 'ceil', f'{root_kbit}kbit',
            'burst', '512kb', 'cburst', '512kb', 'quantum', '60000',
        ], netns=netns, check=True)
        self._tc([
            'class', 'replace', 'dev', iface, 'parent', '1:1', 'classid', f'1:{CONTROL_CLASS_HEX}',
            'htb', 'rate', f'{ctrl_rate_kbit}kbit', 'ceil', f'{ctrl_ceil_kbit}kbit',
            'burst', '32kb', 'cburst', '32kb', 'quantum', '300', 'prio', '0',
        ], netns=netns, check=True)
        self._tc([
            'qdisc', 'replace', 'dev', iface, 'parent', f'1:{CONTROL_CLASS_HEX}', 'handle', f'{CONTROL_CLASS_HEX}:', 'fq_codel',
        ], netns=netns, check=True)
        self._tc([
            'class', 'replace', 'dev', iface, 'parent', '1:1', 'classid', f'1:{DEFAULT_CLASS_HEX}',
            'htb', 'rate', f'{fb_rate_kbit}kbit', 'ceil', f'{fb_ceil_kbit}kbit',
            'burst', '128kb', 'cburst', '128kb', 'quantum', '1500', 'prio', '2',
        ], netns=netns, check=True)
        self._tc([
            'qdisc', 'replace', 'dev', iface, 'parent', f'1:{DEFAULT_CLASS_HEX}', 'handle', f'{DEFAULT_CLASS_HEX}:', 'fq_codel',
        ], netns=netns, check=True)

        # Priority u32 rules (prio 1, strictly before per-client VIP filters).
        # Zero-Destination Privacy: inspect ONLY L3 protocol, port 53 header, and IP total len (<128B).
        prio1_rules = (
            ('800::1', ['match', 'ip', 'protocol', '1', '0xff']),
            ('800::2', ['match', 'ip', 'protocol', '17', '0xff', 'match', 'ip', 'dport', '53', '0xffff']),
            ('800::3', ['match', 'ip', 'protocol', '17', '0xff', 'match', 'ip', 'sport', '53', '0xffff']),
            ('800::4', ['match', 'ip', 'protocol', '6', '0xff', 'match', 'ip', 'dport', '53', '0xffff']),
            ('800::5', ['match', 'ip', 'protocol', '6', '0xff', 'match', 'ip', 'sport', '53', '0xffff']),
            ('800::6', ['match', 'u16', '0x0000', '0xff80', 'at', '2']),
        )
        for handle_id, match_args in prio1_rules:
            self._tc([
                'filter', 'replace', 'dev', iface, 'parent', '1:', 'protocol', 'ip',
                'prio', '1', 'handle', handle_id, 'u32', *match_args, 'flowid', f'1:{CONTROL_CLASS_HEX}',
            ], netns=netns, check=True)

    def _existing_managed_classes(self, iface, netns=None):
        cp = self._tc(['class', 'show', 'dev', iface], netns=netns)
        minors = set()
        for line in (cp.stdout or '').splitlines():
            m = re.search(r'class htb 1:([0-9a-fA-F]+)\s', line)
            if m:
                minor = int(m.group(1), 16)
                if minor not in RESERVED_MINORS and minor >= 100:
                    minors.add(minor)
        return minors

    @staticmethod
    def _assign_minors(wanted_vips):
        """Deterministically assign non-colliding HTB minor IDs >= 100 for `{vip: value}`."""
        wanted_by_minor = {}
        used_minors = set()
        for vip, value in sorted((wanted_vips or {}).items()):
            minor = max(100, vip_to_minor(vip))
            while minor in used_minors or minor in RESERVED_MINORS:
                minor += 1
            used_minors.add(minor)
            wanted_by_minor[minor] = (vip, value)
        return wanted_by_minor

    @staticmethod
    def _compute_fair_rates(wanted_vips, online_vips=None):
        """Allocate per-VIP `(rate_kbit, ceil_kbit)` with `sum(rate_kbit) <= CLIENT_SHARE_POOL_MBPS * 1000`."""
        if not wanted_vips:
            return {}
        pool_kbit = int(round(CLIENT_SHARE_POOL_MBPS * 1000))
        root_kbit = int(round(ROOT_AGGREGATE_CAP_MBPS * 1000))
        ceil_by_vip = {
            vip: max(500, min(root_kbit, int(round(float(mbps) * 1000))))
            for vip, mbps in wanted_vips.items()
        }
        all_vips = list(wanted_vips)
        if online_vips is None:
            active_set = set(all_vips)
        else:
            active_set = set(online_vips) & set(all_vips)
            if not active_set:
                active_set = set(all_vips)

        off_vips = [v for v in all_vips if v not in active_set]
        on_vips = [v for v in all_vips if v in active_set]
        total_n = len(all_vips)
        off_cap_kbit = min(2000, max(100, pool_kbit // max(1, total_n)))

        off_used = 0
        rates = {}
        for v in off_vips:
            r = min(ceil_by_vip[v], off_cap_kbit)
            rates[v] = (r, ceil_by_vip[v])
            off_used += r

        rem_kbit = max(0, pool_kbit - off_used)
        on_share_kbit = max(100, rem_kbit // max(1, len(on_vips)))
        for v in on_vips:
            r = min(ceil_by_vip[v], on_share_kbit)
            r = max(100, r)
            rates[v] = (r, ceil_by_vip[v])
        return rates

    def _apply_iface_rules(self, iface, direction, wanted_vips, netns=None, online_vips=None):
        """Synchronize two-tier HTB classes & u32 filters on `iface` for `{vip: ceil_mbps}`."""
        if not self._iface_exists(iface, netns=netns):
            return {'iface': iface, 'netns': netns, 'present': False, 'rules': 0}

        self._ensure_root_htb(iface, netns=netns)

        if not wanted_vips:
            for minor in sorted(self._existing_managed_classes(iface, netns=netns)):
                self._tc(['filter', 'del', 'dev', iface, 'parent', '1:', 'protocol', 'ip', 'prio', str(minor)], netns=netns)
                self._tc(['class', 'del', 'dev', iface, 'classid', f'1:{minor:x}'], netns=netns)
            return {'iface': iface, 'netns': netns, 'present': True, 'rules': 0}

        wanted_by_minor = self._assign_minors(wanted_vips)
        fair_rates = self._compute_fair_rates(wanted_vips, online_vips=online_vips)

        existing_minors = self._existing_managed_classes(iface, netns=netns)
        for stale in sorted(existing_minors - set(wanted_by_minor)):
            self._tc(['filter', 'del', 'dev', iface, 'parent', '1:', 'protocol', 'ip', 'prio', str(stale)], netns=netns)
            self._tc(['class', 'del', 'dev', iface, 'classid', f'1:{stale:x}'], netns=netns)

        match_dir = 'dst' if direction == 'download' else 'src'
        for minor, (vip, _ceil_mbps) in sorted(wanted_by_minor.items()):
            minor_hex = f'{minor:x}'
            rate_kbit, ceil_kbit = fair_rates[vip]
            burst_kb = max(32, min(256, rate_kbit // 40))
            cburst_kb = max(32, min(256, ceil_kbit // 40))
            self._tc([
                'class', 'replace', 'dev', iface, 'parent', '1:1', 'classid', f'1:{minor_hex}',
                'htb', 'rate', f'{rate_kbit}kbit', 'ceil', f'{ceil_kbit}kbit',
                'burst', f'{burst_kb}kb', 'cburst', f'{cburst_kb}kb',
                'quantum', '1500', 'prio', '1',
            ], netns=netns, check=True)
            self._tc([
                'qdisc', 'replace', 'dev', iface, 'parent', f'1:{minor_hex}', 'handle', f'{minor_hex}:', 'fq_codel',
            ], netns=netns, check=True)
            # Clear prior prio entry cleanly before replacing so IP changes for same minor never conflict
            self._tc(['filter', 'del', 'dev', iface, 'parent', '1:', 'protocol', 'ip', 'prio', str(minor)], netns=netns)
            self._tc([
                'filter', 'replace', 'dev', iface, 'parent', '1:', 'protocol', 'ip', 'prio', str(minor),
                'u32', 'match', 'ip', match_dir, f'{vip}/32', 'flowid', f'1:{minor_hex}',
            ], netns=netns, check=True)

        return {'iface': iface, 'netns': netns, 'present': True, 'rules': len(wanted_by_minor), 'minors': wanted_by_minor}

    def resolve_active_targets(self, accounts, ike_sessions=None, limits=None, wg_sessions=None):
        """Return `{vip: ceil_mbps}` for all enabled WG & active IKEv2 devices (default 200 Mbps)."""
        limits = limits if limits is not None else self.load_limits()
        ike_vips_by_identity = {}
        for sess in ike_sessions or []:
            if sess.get('state') == 'ESTABLISHED' and sess.get('identity'):
                vips = [v.split('/')[0] for v in (sess.get('virtual_ips') or []) if v]
                if vips:
                    ike_vips_by_identity[sess['identity']] = vips

        wg_online_identities = None
        if wg_sessions is not None:
            wg_online_identities = {
                s.get('identity')
                for s in wg_sessions
                if s.get('state') == 'ESTABLISHED' and s.get('identity')
            }

        dl_relay = {}
        ul_relay = {}
        dl_wg_local = {}
        mapping = {}
        online_vips = set()

        for acc_id, acc in (accounts or {}).items():
            if not acc.get('enabled') or acc.get('deleted') or acc.get('delete_pending'):
                continue
            for dev_id, dev in (acc.get('devices') or {}).items():
                if dev.get('disabled') or dev.get('revoke_pending'):
                    continue
                eff = self.effective_limit(limits, acc_id, dev_id)
                proto = dev.get('type', 'ikev2')
                ident = dev.get('identity', '')
                if proto == 'wireguard' and dev.get('address'):
                    vips = [str(dev['address']).split('/')[0]]
                    is_online = True if wg_online_identities is None else (ident in wg_online_identities)
                else:
                    vips = ike_vips_by_identity.get(ident, [])
                    is_online = bool(vips)

                for vip in vips:
                    try:
                        ip_obj = ipaddress.ip_address(vip)
                    except ValueError:
                        continue
                    if ip_obj.version != 4:
                        continue
                    dl_relay[vip] = eff['download_mbps']
                    if proto == 'wireguard':
                        dl_wg_local[vip] = eff['download_mbps']
                    ul_relay[vip] = eff['upload_mbps']
                    mapping[vip] = {'account_id': acc_id, 'device_id': dev_id, 'protocol': proto}
                    if is_online:
                        online_vips.add(vip)

        return {
            'dl_relay': dl_relay,
            'ul_relay': ul_relay,
            'dl_wg_local': dl_wg_local,
            'mapping': mapping,
            'online_vips': online_vips,
        }

    def reconcile(self, accounts, ike_sessions=None, wg_sessions=None):
        """Apply two-tier fair HTB limits (`200 Mbps` default, `475 Mbps` root, `1:10` priority) onto kernel `tc`."""
        limits = self.load_limits()
        targets = self.resolve_active_targets(accounts, ike_sessions, limits=limits, wg_sessions=wg_sessions)
        online_vips = targets['online_vips']
        res_dl = self._apply_iface_rules(self.relay_peer_if, 'download', targets['dl_relay'], netns=self.relay_peer_netns, online_vips=online_vips)
        res_ul = self._apply_iface_rules(self.relay_host_if, 'upload', targets['ul_relay'], netns=None, online_vips=online_vips)
        res_wg = self._apply_iface_rules(self.wg_if, 'download', targets['dl_wg_local'], netns=None, online_vips=online_vips)
        return {
            'download_relay': res_dl,
            'upload_relay': res_ul,
            'download_wg_local': res_wg,
            'active_limited_vips': len(targets['mapping']),
            'active_shaped_clients': len(targets['mapping']),
            'online_shaped_clients': len(online_vips),
        }

    def collect_stats(self, accounts, ike_sessions=None):
        """Read `tc -s class show` counters (JSON or iproute2-6.1 text) mapped per device_id."""
        limits = self.load_limits()
        targets = self.resolve_active_targets(accounts, ike_sessions, limits=limits)
        if not targets['mapping']:
            return {}

        def _minor_map(vip_dict):
            assigned = self._assign_minors(vip_dict)
            return {
                minor: targets['mapping'][vip]['device_id']
                for minor, (vip, _) in assigned.items()
                if vip in targets['mapping'] and minor not in RESERVED_MINORS
            }

        dl_relay_map = _minor_map(targets['dl_relay'])
        ul_relay_map = _minor_map(targets['ul_relay'])
        dl_wg_map = _minor_map(targets['dl_wg_local'])

        out = {}
        dl_relay_ok = False
        iface_specs = [
            (self.relay_peer_if, self.relay_peer_netns, dl_relay_map, 'dl_relay'),
            (self.relay_host_if, None, ul_relay_map, 'ul_relay'),
            (self.wg_if, None, dl_wg_map, 'dl_wg'),
        ]
        for iface, netns, minor_to_device, role in iface_specs:
            if role == 'dl_wg' and dl_relay_ok:
                # Avoid double-counting WG download across evg-relay-peer and evg-clients
                continue
            if not minor_to_device:
                continue
            cp = self._tc(['-s', '-j', 'class', 'show', 'dev', iface], netns=netns)
            if cp.returncode != 0:
                continue
            if role == 'dl_relay':
                dl_relay_ok = True
            raw = (cp.stdout or '').strip()
            if not raw:
                continue
            if raw.startswith('['):
                try:
                    rows = json.loads(raw)
                except ValueError:
                    rows = []
                for item in rows:
                    if item.get('kind') and item.get('kind') != 'htb':
                        continue
                    handle = str(item.get('handle', ''))
                    if not handle.startswith('1:'):
                        continue
                    try:
                        minor = int(handle.split(':', 1)[1], 16)
                    except ValueError:
                        continue
                    if minor in RESERVED_MINORS:
                        continue
                    did = minor_to_device.get(minor)
                    if not did:
                        continue
                    st = item.get('stats') if isinstance(item.get('stats'), dict) else item
                    slot = out.setdefault(did, {'drops': 0, 'overlimits': 0})
                    slot['drops'] += int(st.get('drops', 0))
                    slot['overlimits'] += int(st.get('overlimits', 0))
            else:
                current_minor = None
                for line in raw.splitlines():
                    stripped = line.lstrip()
                    if stripped.startswith('class '):
                        m_cls = re.match(r'^class\s+htb\s+1:([0-9a-fA-F]+)\b', stripped)
                        if m_cls:
                            minor = int(m_cls.group(1), 16)
                            current_minor = minor if (minor not in RESERVED_MINORS and minor in minor_to_device) else None
                        else:
                            # Reset on any child class (e.g. `class fq_codel 9c9:4 ...`) to prevent double-counting
                            current_minor = None
                        continue
                    if current_minor is not None:
                        m_st = re.search(r'dropped\s+(\d+),\s+overlimits\s+(\d+)', line)
                        if m_st:
                            did = minor_to_device.get(current_minor)
                            if did:
                                slot = out.setdefault(did, {'drops': 0, 'overlimits': 0})
                                slot['drops'] += int(m_st.group(1))
                                slot['overlimits'] += int(m_st.group(2))
        return out

    def collect_control_stats(self):
        """Read `1:10` priority control-class counters across relay interfaces without double-counting."""
        total_drops = 0
        total_overlimits = 0
        total_packets = 0
        total_bytes = 0
        dl_relay_ok = False
        for iface, netns, role in (
            (self.relay_peer_if, self.relay_peer_netns, 'dl_relay'),
            (self.relay_host_if, None, 'ul_relay'),
            (self.wg_if, None, 'dl_wg'),
        ):
            if role == 'dl_wg' and dl_relay_ok:
                continue
            cp = self._tc(['-s', '-j', 'class', 'show', 'dev', iface], netns=netns)
            if cp.returncode != 0:
                continue
            if role == 'dl_relay':
                dl_relay_ok = True
            raw = (cp.stdout or '').strip()
            if not raw:
                continue
            if raw.startswith('['):
                try:
                    rows = json.loads(raw)
                except ValueError:
                    rows = []
                for item in rows:
                    if item.get('kind') and item.get('kind') != 'htb':
                        continue
                    handle = str(item.get('handle', ''))
                    if handle != f'1:{CONTROL_CLASS_HEX}':
                        continue
                    st = item.get('stats') if isinstance(item.get('stats'), dict) else item
                    total_drops += int(st.get('drops', 0))
                    total_overlimits += int(st.get('overlimits', 0))
                    total_packets += int(st.get('packets', 0))
                    total_bytes += int(st.get('bytes', 0))
            else:
                in_ctrl = False
                for line in raw.splitlines():
                    stripped = line.lstrip()
                    if stripped.startswith('class '):
                        in_ctrl = bool(re.match(rf'^class\s+htb\s+1:{CONTROL_CLASS_HEX}\b', stripped))
                        continue
                    if in_ctrl:
                        m_st = re.search(r'Sent\s+(\d+)\s+bytes\s+(\d+)\s+pkt\s+\(dropped\s+(\d+),\s+overlimits\s+(\d+)', line)
                        if m_st:
                            total_bytes += int(m_st.group(1))
                            total_packets += int(m_st.group(2))
                            total_drops += int(m_st.group(3))
                            total_overlimits += int(m_st.group(4))
        return {
            'control_drops': total_drops,
            'control_overlimits': total_overlimits,
            'control_packets': total_packets,
            'control_bytes': total_bytes,
        }

    def policy_summary(self, accounts=None, ike_sessions=None, wg_sessions=None):
        """Return sanitized shaper policy & control-class health summary for panel API/UI."""
        active_shaped = 0
        if accounts is not None:
            targets = self.resolve_active_targets(accounts, ike_sessions, wg_sessions=wg_sessions)
            active_shaped = len(targets['mapping'])
        ctrl = self.collect_control_stats()
        return {
            'default_limit_mbps': DEFAULT_CLIENT_LIMIT_MBPS,
            'root_cap_mbps': ROOT_AGGREGATE_CAP_MBPS,
            'control_reserve_mbps': CONTROL_RESERVE_MBPS,
            'fair_share_active': True,
            'control_class_drops': ctrl['control_drops'],
            'control_class_overlimits': ctrl['control_overlimits'],
            'control_class_packets': ctrl['control_packets'],
            'active_shaped_clients': active_shaped,
            'mode': SHAPER_MODE,
        }
