"""Strict zero-destination privacy enforcement for EvgeniumVPN telemetry.

Guarantees by construction that NO client destination data (domains, URLs,
DNS queries, SNI, external target IPs/ports, packet payloads, conntrack tuples,
or client public WAN IPs like `remote_host`) ever enter telemetry storage,
RAM snapshots, logs, or API responses.
"""
import ipaddress
import re

FORBIDDEN_KEYS = frozenset({
    'remote_host',
    'remote-host',
    'client_ip',
    'client_wan_ip',
    'public_ip',
    'real_ip',
    'peer_endpoint',
    'endpoint_ip',
    'domain',
    'domains',
    'url',
    'urls',
    'uri',
    'uris',
    'dns',
    'dns_query',
    'dns_queries',
    'qname',
    'query_name',
    'sni',
    'tls_sni',
    'http_host',
    'host_header',
    'hostname',
    'dest_ip',
    'dst_ip',
    'destination',
    'destination_ip',
    'destination_port',
    'dest_port',
    'dst_port',
    'target_ip',
    'target_port',
    'remote_addr',
    'payload',
    'packet_payload',
    'conntrack',
    'services_check',
    'visited',
})

ALLOWED_TELEMETRY_FIELDS = {
    'system_sample': frozenset({
        'ts', 'node', 'online', 'cpu_pct', 'cpu_user_pct', 'cpu_sys_pct',
        'cpu_iowait_pct', 'cpu_softirq_pct', 'cpu_steal_pct',
        'load1', 'load5', 'load15', 'ram_used_mb', 'ram_total_mb', 'ram_avail_mb',
        'disk_used_gb', 'disk_total_gb', 'disk_pct',
        'nic_rx_mbps', 'nic_tx_mbps', 'nic_drops', 'nic_errors', 'nics',
        'sessions_wg', 'sessions_ikev2', 'sessions_tunnel_rs', 'units',
    }),
    'link_sample': frozenset({
        'ts', 'mode', 'endpoint_matches_mode', 'inner_ok', 'egress_ok', 'egress_age_s',
        'rx_mbps', 'tx_mbps', 'rtt_ms', 'tunnel_rtt_ms',
        'loss_delta', 'fec_sent_delta', 'fec_recovered_delta', 'reordered_delta',
        'aead_err_delta', 'replay_drop_delta', 'send_err_delta',
        'peer_ready', 'handshakes', 'per_proto', 'paths',
    }),
    'client_sample': frozenset({
        'ts', 'account_id', 'device_id', 'identity', 'protocol', 'virtual_ip',
        'online', 'upload_mbps', 'download_mbps',
        'upload_bytes_delta', 'download_bytes_delta',
        'upload_total_bytes', 'download_total_bytes',
        'load_share_pct', 'uptime_s', 'handshake_at',
        'limit_download_mbps', 'limit_upload_mbps',
        'throttled_drops', 'throttled_overlimits',
    }),
    'incident_record': frozenset({
        'id', 'ts_start', 'ts_end', 'duration_s', 'node', 'component',
        'severity', 'event_code', 'title_ru', 'title_en', 'detail_ru', 'detail_en',
        'recovery_action', 'resolved', 'fingerprint',
    }),
}

_URL_RE = re.compile(r'(?:https?|wss?|ftp|socks[45]?)://', re.IGNORECASE)
_ALLOWED_INTERNAL_NETS = (
    ipaddress.ip_network('10.77.0.0/16'),
    ipaddress.ip_network('10.78.0.0/16'),
    ipaddress.ip_network('10.203.0.0/16'),
    ipaddress.ip_network('127.0.0.0/8'),
    ipaddress.ip_network('::1/128'),
)
_KNOWN_SERVER_IPS = frozenset({'195.209.211.163', '38.180.164.67'})
_IPV4_RE = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
_IPV6_TOKEN_RE = re.compile(r'[0-9a-fA-F:\[\]/]+')
_DOMAIN_RE = re.compile(
    r'(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}(?::\d{1,5})?(?![\w.-])',
    re.IGNORECASE,
)


class PrivacyViolationError(ValueError):
    """Raised when telemetry payload contains forbidden destination/PII fields."""


def is_allowed_ip_string(ip_text):
    if not isinstance(ip_text, str):
        return False
    s = ip_text.strip()
    if not s:
        return False
    try:
        if '/' in s:
            net_ip, prefix = s.split('/', 1)
            addr = ipaddress.ip_address(net_ip)
            prefix_int = int(prefix)
            if not (0 <= prefix_int <= addr.max_prefixlen):
                return False
        else:
            addr = ipaddress.ip_address(s)
    except ValueError:
        return False
    if str(addr) in _KNOWN_SERVER_IPS:
        return True
    return any(addr in net for net in _ALLOWED_INTERNAL_NETS)


def assert_zero_destination_record(obj, path=''):
    """Recursively verify that `obj` contains zero forbidden keys, URLs, domains, or external IPs."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            key_lower = str(k).strip().lower()
            cur = f'{path}.{k}' if path else str(k)
            if key_lower in FORBIDDEN_KEYS:
                raise PrivacyViolationError(f'Forbidden telemetry key: {cur}')
            assert_zero_destination_record(v, cur)
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            assert_zero_destination_record(item, f'{path}[{idx}]')
    elif isinstance(obj, str):
        if _URL_RE.search(obj):
            raise PrivacyViolationError(f'Forbidden URL in telemetry value at {path}')
        for match in _IPV4_RE.findall(obj):
            if not is_allowed_ip_string(match):
                raise PrivacyViolationError(f'Forbidden external IP {match} in telemetry at {path}')
        for tok in _IPV6_TOKEN_RE.findall(obj):
            if tok.count(':') < 2:
                continue
            cand = tok.split('/', 1)[0]
            if cand.startswith('[') and ']' in cand:
                cand = cand[1:cand.index(']')]
            else:
                cand = cand.strip('[]')
            try:
                addr = ipaddress.ip_address(cand)
            except ValueError:
                continue
            if isinstance(addr, ipaddress.IPv6Address) and not is_allowed_ip_string(str(addr)):
                raise PrivacyViolationError(f'Forbidden external IPv6 {cand} in telemetry at {path}')
        m_dom = _DOMAIN_RE.search(obj)
        if m_dom:
            raise PrivacyViolationError(f'Forbidden domain-like string {m_dom.group(0)} in telemetry at {path}')
    return obj


def sanitize_client_session(session):
    """Strip any non-allowlisted fields (especially `remote_host`) from a VPN session."""
    if not isinstance(session, dict):
        return {}
    vips = []
    for ip in session.get('virtual_ips') or []:
        ip_str = str(ip).strip()
        if ip_str and is_allowed_ip_string(ip_str):
            vips.append(ip_str)
    children = []
    for ch in session.get('children') or []:
        if isinstance(ch, dict):
            children.append({
                'bytes_in': max(0, int(ch.get('bytes_in') or 0)),
                'bytes_out': max(0, int(ch.get('bytes_out') or 0)),
            })
    return {
        'identity': str(session.get('identity') or ''),
        'state': str(session.get('state') or 'unknown'),
        'virtual_ips': vips,
        'connected_seconds': (
            int(session['connected_seconds'])
            if session.get('connected_seconds') is not None
            else None
        ),
        'handshake_at': (
            int(session['handshake_at'])
            if session.get('handshake_at') is not None
            else None
        ),
        'children': children,
        'type': str(session.get('type') or 'ikev2'),
    }


def sanitize_health_row(row):
    """Allowlist-sanitize a row from /var/log/evgenium-link/health.jsonl."""
    if not isinstance(row, dict):
        return None
    paths_out = {}
    raw_paths = row.get('paths')
    if isinstance(raw_paths, dict):
        for pname, pval in raw_paths.items():
            if not isinstance(pval, dict):
                continue
            key = re.sub(r'[^a-z0-9_-]', '', str(pname).lower())[:24]
            if not key:
                continue
            paths_out[key] = {
                'ok': bool(pval.get('ok')),
                'ms': round(float(pval['ms']), 1) if isinstance(pval.get('ms'), (int, float)) else None,
                'reason': str(pval.get('reason') or '')[:32],
            }
    mp = row.get('main_probe') if isinstance(row.get('main_probe'), dict) else {}
    tr = row.get('transport_repair') if isinstance(row.get('transport_repair'), dict) else None
    out = {
        'utc': str(row.get('utc') or '')[:32],
        'mode': re.sub(r'[^a-z0-9_-]', '', str(row.get('mode') or '').lower())[:24],
        'local_ok': bool(row.get('local_ok')),
        'inner_ok': bool(row.get('inner_ok')),
        'endpoint_matches_mode': bool(row.get('endpoint_matches_mode', True)),
        'main_probe': {
            'ok': bool(mp.get('ok')),
            'ms': round(float(mp['ms']), 1) if isinstance(mp.get('ms'), (int, float)) else None,
            'reason': str(mp.get('reason') or '')[:32],
        },
        'paths': paths_out,
        'failures': int(row.get('failures') or 0),
        'action': str(row['action'])[:40] if row.get('action') else None,
        'target': re.sub(r'[^a-z0-9_-]', '', str(row['target']).lower())[:24] if row.get('target') else None,
        'action_ok': bool(row['action_ok']) if 'action_ok' in row else None,
        'reason': str(row['reason'])[:48] if row.get('reason') else None,
        'transport_repair': {
            'path': re.sub(r'[^a-z0-9_-]', '', str(tr.get('path') or '').lower())[:24],
            'ok': bool(tr.get('ok')),
            'reason': str(tr.get('reason') or '')[:48],
        } if tr else None,
        'egress_ok': row.get('last_egress_ok') if row.get('egress_ok') is None else bool(row.get('egress_ok')),
        'egress_age_s': int(row['egress_age_s']) if isinstance(row.get('egress_age_s'), (int, float)) else None,
    }
    return assert_zero_destination_record(out)


def sanitize_linkrs_stats(stats):
    """Allowlist-sanitize /run/evgenium-link-rs/stats.json."""
    if not isinstance(stats, dict):
        return None
    per_proto = []
    for item in stats.get('per_proto') or []:
        if not isinstance(item, dict):
            continue
        per_proto.append({
            'proto': int(item.get('proto') or 0),
            'tx_pkts': max(0, int(item.get('tx_pkts') or 0)),
            'tx_bytes': max(0, int(item.get('tx_bytes') or 0)),
            'rx_pkts': max(0, int(item.get('rx_pkts') or 0)),
            'rx_bytes': max(0, int(item.get('rx_bytes') or 0)),
            'send_err': max(0, int(item.get('send_err') or 0)),
            'aead_err': max(0, int(item.get('aead_err') or 0)),
        })
    out = {
        'uptime_ms': max(0, int(stats.get('uptime_ms') or 0)),
        'peer_ready': bool(stats.get('peer_ready')),
        'handshakes': max(0, int(stats.get('handshakes') or 0)),
        'tx_pkts': max(0, int(stats.get('tx_pkts') or 0)),
        'tx_bytes': max(0, int(stats.get('tx_bytes') or 0)),
        'rx_pkts': max(0, int(stats.get('rx_pkts') or 0)),
        'rx_bytes': max(0, int(stats.get('rx_bytes') or 0)),
        'loss': max(0, int(stats.get('loss') or 0)),
        'fec_sent': max(0, int(stats.get('fec_sent') or 0)),
        'fec_recovered': max(0, int(stats.get('fec_recovered') or 0)),
        'reordered': max(0, int(stats.get('reordered') or 0)),
        'aead_err': max(0, int(stats.get('aead_err') or 0)),
        'replay_drop': max(0, int(stats.get('replay_drop') or 0)),
        'send_err': max(0, int(stats.get('send_err') or 0)),
        'non_ipv4_drop': max(0, int(stats.get('non_ipv4_drop') or 0)),
        'tun_write_err': max(0, int(stats.get('tun_write_err') or 0)),
        'per_proto': per_proto,
    }
    return assert_zero_destination_record(out)
