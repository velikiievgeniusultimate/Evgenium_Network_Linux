"""Stability & failure incident analyzer ("Что ломается, когда и как").

Correlates:
  - /var/log/evgenium-link/health.jsonl (incremental byte-offset + rotation safe)
  - /run/evgenium-link-rs/stats.json (packet loss, AEAD errors, peer_ready)
  - evgenium-tunnel-rs Prometheus counters (TLS errors, CRL rejections, queue drops)
  - WireGuard & IKEv2 session flaps / short-lived drops (account/device only, ZERO remote_host)
  - Systemd unit transitions & NRestarts increases (HSVDS + Estonia)
  - Targeted sanitized journalctl error pattern counts (strict allowlist codes only)
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import time

from .privacy import sanitize_health_row


def parse_iso_utc(utc_str, fallback):
    try:
        dt = datetime.strptime(utc_str, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
    except Exception:
        return int(fallback)


_SAFE_JOURNAL_PATTERNS = (
    ('auth_failed', re.compile(r'authentication failed|EAP-TLS.*failed|peer not authenticated', re.I),
     'Ошибка аутентификации клиента', 'Client authentication failure'),
    ('cert_error', re.compile(r'certificate.*(expired|revoked|untrusted|invalid)|CRL', re.I),
     'Отклонён или истёк сертификат', 'Certificate validation/CRL rejection'),
    ('handshake_timeout', re.compile(r'retransmit.*giving up|handshake.*(timeout|failed)|deleting half-open', re.I),
     'Таймаут рукопожатия туннеля', 'Tunnel handshake timeout'),
    ('transport_io', re.compile(r'broken pipe|connection reset|ENETUNREACH|EHOSTUNREACH|sendmsg', re.I),
     'Сетевая ошибка транспорта', 'Transport socket/network error'),
)


class IncidentEngine:
    """Stateful incident detector persisting structured events into TelemetryStore."""

    def __init__(self, store, health_log='/var/log/evgenium-link/health.jsonl', journal_runner=None):
        self.store = store
        self.health_log = Path(health_log)
        self.journal_runner = journal_runner or subprocess.run
        self._state = self.store.get_state('incident_engine', {}) or {}

    def _save_state(self):
        self.store.set_state('incident_engine', self._state)

    def process_health_jsonl(self, now_ts=None):
        """Incrementally tail health.jsonl with inode + offset tracking."""
        ts_now = int(now_ts if now_ts is not None else time.time())
        if not self.health_log.exists():
            return []
        st = self.health_log.stat()
        inode = int(st.st_ino)
        size = int(st.st_size)
        prev_inode = self._state.get('health_inode')
        offset = int(self._state.get('health_offset', 0))
        if prev_inode != inode or offset > size:
            # First attach or rotated: if brand-new attach, start near tail (last 256 KiB)
            offset = max(0, size - 262144) if prev_inode is None else 0

        events = []
        with self.health_log.open('rb') as f:
            f.seek(offset)
            chunk = f.read(2 * 1024 * 1024)
            new_offset = f.tell()

        for raw_line in chunk.splitlines():
            try:
                parsed = json.loads(raw_line)
                row = sanitize_health_row(parsed)
            except Exception:
                continue
            if not row:
                continue
            row_ts = parse_iso_utc(row.get('utc', ''), ts_now)
            mode = row.get('mode') or 'unknown'

            if not row.get('inner_ok'):
                fp = 'interserver:inner_down'
                mp_reason = (row.get('main_probe') or {}).get('reason', 'probe_failed')
                self.store.upsert_incident({
                    'ts_start': row_ts,
                    'node': 'interserver',
                    'component': 'resilient-link',
                    'severity': 'crit',
                    'event_code': 'link_inner_down',
                    'title_ru': f'Потеряна связность канала ({mode})',
                    'title_en': f'Interserver tunnel unreachable ({mode})',
                    'detail_ru': f'Проверка внутреннего канала {mode} не прошла ({mp_reason}), подряд сбоев: {row.get("failures", 1)}.',
                    'detail_en': f'Inner tunnel probe on {mode} failed ({mp_reason}), consecutive failures: {row.get("failures", 1)}.',
                    'recovery_action': '',
                    'resolved': False,
                    'fingerprint': fp,
                })
            else:
                self.store.resolve_incident('interserver:inner_down', row_ts, 'inner_probe_restored')

            if row.get('egress_ok') is False:
                self.store.upsert_incident({
                    'ts_start': row_ts,
                    'node': 'interserver',
                    'component': 'resilient-link',
                    'severity': 'crit',
                    'event_code': 'egress_outage',
                    'title_ru': 'Потерян внешний выход через Эстонию',
                    'title_en': 'Estonia internet egress check failed',
                    'detail_ru': f'Активный транспорт {mode} не подтвердил внешний egress через Эстонию.',
                    'detail_en': f'External egress verification via Estonia failed while on {mode}.',
                    'recovery_action': '',
                    'resolved': False,
                    'fingerprint': 'interserver:egress_down',
                })
            elif row.get('egress_ok') is True:
                self.store.resolve_incident('interserver:egress_down', row_ts, 'egress_restored')

            if not row.get('endpoint_matches_mode', True):
                self.store.upsert_incident({
                    'ts_start': row_ts,
                    'node': 'interserver',
                    'component': 'resilient-link',
                    'severity': 'warn',
                    'event_code': 'endpoint_mismatch',
                    'title_ru': f'Рассинхрон endpoint для режима {mode}',
                    'title_en': f'Endpoint mismatch for mode {mode}',
                    'detail_ru': f'Фактический endpoint WG не соответствует выбранному режиму {mode}.',
                    'detail_en': f'Active WG endpoint does not match selected mode {mode}.',
                    'recovery_action': '',
                    'resolved': False,
                    'fingerprint': 'interserver:endpoint_mismatch',
                })
            else:
                self.store.resolve_incident('interserver:endpoint_mismatch', row_ts, 'endpoint_synced')

            if row.get('action') == 'switch_own_transport':
                target = row.get('target') or 'unknown'
                reason = row.get('reason') or 'switch'
                ok = bool(row.get('action_ok'))
                sev = 'warn' if reason == 'failed_path' or not ok else 'info'
                ev = {
                    'ts_start': row_ts,
                    'ts_end': row_ts,
                    'duration_s': 0,
                    'node': 'interserver',
                    'component': 'resilient-link',
                    'severity': sev,
                    'event_code': 'link_failover',
                    'title_ru': f'Переключение транспорта: {mode} → {target}',
                    'title_en': f'Transport failover: {mode} -> {target}',
                    'detail_ru': f'Причина: {reason}. Переключение {"успешно" if ok else "с ошибкой"}.',
                    'detail_en': f'Reason: {reason}. Switch {"succeeded" if ok else "failed"}.',
                    'recovery_action': f'switch_to_{target}',
                    'resolved': True,
                    'fingerprint': '',
                }
                self.store.upsert_incident(ev)
                events.append(ev)

            if row.get('transport_repair'):
                tr = row['transport_repair']
                ev = {
                    'ts_start': row_ts,
                    'ts_end': row_ts,
                    'duration_s': 0,
                    'node': 'interserver',
                    'component': 'resilient-link',
                    'severity': 'warn',
                    'event_code': 'transport_repair',
                    'title_ru': f'Автоперезапуск транспорта {tr.get("path", "")}',
                    'title_en': f'Auto-restarted transport {tr.get("path", "")}',
                    'detail_ru': f'Причина: {tr.get("reason", "probe_failures")}. Результат: {"ОК" if tr.get("ok") else "ошибка"}.',
                    'detail_en': f'Reason: {tr.get("reason", "probe_failures")}. Result: {"OK" if tr.get("ok") else "error"}.',
                    'recovery_action': f'restart_{tr.get("path", "transport")}',
                    'resolved': bool(tr.get('ok')),
                    'fingerprint': '',
                }
                self.store.upsert_incident(ev)
                events.append(ev)

        self._state['health_inode'] = inode
        self._state['health_offset'] = new_offset
        self._save_state()
        return events

    def evaluate_tick(self, ts, hsvds_sys, estonia_sys, link_sample, tunnel_rs_hsvds, client_samples):
        """Evaluate live counter deltas, unit states, and client flaps for incidents."""
        # 1. evgenium-link-rs anomalies
        if link_sample and link_sample.get('mode') == 'linkrs':
            if not link_sample.get('peer_ready'):
                self.store.upsert_incident({
                    'ts_start': ts, 'node': 'interserver', 'component': 'linkrs',
                    'severity': 'crit', 'event_code': 'linkrs_peer_unready',
                    'title_ru': 'evgenium-link-rs: нет рукопожатия с Эстонией',
                    'title_en': 'evgenium-link-rs peer not ready',
                    'detail_ru': 'Поле peer_ready=false; канал не подтвердил активную эпоху шифрования.',
                    'detail_en': 'peer_ready=false; encrypted interserver epoch not established.',
                    'resolved': False, 'fingerprint': 'linkrs:peer_unready',
                })
            else:
                self.store.resolve_incident('linkrs:peer_unready', ts, 'peer_ready')

            if link_sample.get('aead_err_delta', 0) > 0:
                self.store.upsert_incident({
                    'ts_start': ts, 'ts_end': ts, 'duration_s': 0,
                    'node': 'interserver', 'component': 'linkrs',
                    'severity': 'warn', 'event_code': 'linkrs_aead_error',
                    'title_ru': f'evgenium-link-rs: ошибки AEAD (+{link_sample["aead_err_delta"]})',
                    'title_en': f'evgenium-link-rs AEAD errors (+{link_sample["aead_err_delta"]})',
                    'detail_ru': 'Обнаружены отброшенные пакеты с неверной аутентификацией/эпохой.',
                    'detail_en': 'Packets rejected due to AEAD authentication or epoch mismatch.',
                    'resolved': True, 'fingerprint': '',
                })
            if link_sample.get('send_err_delta', 0) > 0:
                self.store.upsert_incident({
                    'ts_start': ts, 'ts_end': ts, 'duration_s': 0,
                    'node': 'interserver', 'component': 'linkrs',
                    'severity': 'warn', 'event_code': 'linkrs_send_error',
                    'title_ru': f'evgenium-link-rs: ошибки отправки (+{link_sample["send_err_delta"]})',
                    'title_en': f'evgenium-link-rs send errors (+{link_sample["send_err_delta"]})',
                    'detail_ru': 'Сбой записи в raw-сокет или TUN-очередь.',
                    'detail_en': 'Socket sendmmsg or TUN queue write error recorded.',
                    'resolved': True, 'fingerprint': '',
                })
            if link_sample.get('loss_delta', 0) >= 50:
                self.store.upsert_incident({
                    'ts_start': ts, 'ts_end': ts, 'duration_s': 0,
                    'node': 'interserver', 'component': 'linkrs',
                    'severity': 'warn', 'event_code': 'linkrs_packet_loss',
                    'title_ru': f'Всплеск потерь пакетов link-rs (+{link_sample["loss_delta"]})',
                    'title_en': f'evgenium-link-rs packet loss spike (+{link_sample["loss_delta"]})',
                    'detail_ru': f'Невосстановленная потеря seq на участке HSVDS ↔ Эстония: +{link_sample["loss_delta"]} пакетов за интервал.',
                    'detail_en': f'Unrecovered sequence gap between HSVDS and Estonia: +{link_sample["loss_delta"]} packets in interval.',
                    'resolved': True, 'fingerprint': '',
                })

        # 2. evgenium-tunnel-rs TLS/queue counter deltas
        prev_trs = self._state.get('prev_tunnel_rs', {})
        if tunnel_rs_hsvds:
            for metric, code, sev, ru_t, en_t in (
                ('tls_handshake_errors_total', 'tunnel_rs_tls_error', 'warn',
                 'Ошибки TLS-рукопожатия evgenium-tunnel-rs', 'evgenium-tunnel-rs TLS handshake errors'),
                ('crl_rejections_total', 'tunnel_rs_crl_reject', 'info',
                 'Отклонение отозванного сертификата (CRL)', 'Revoked client certificate rejected (CRL)'),
                ('queue_drops_total', 'tunnel_rs_queue_drop', 'warn',
                 'Переполнение очереди evgenium-tunnel-rs', 'evgenium-tunnel-rs datagram queue drops'),
            ):
                cur_val = int(tunnel_rs_hsvds.get(metric, 0))
                old_val = prev_trs.get(metric)
                if old_val is not None and cur_val > old_val:
                    delta = cur_val - old_val
                    self.store.upsert_incident({
                        'ts_start': ts, 'ts_end': ts, 'duration_s': 0,
                        'node': 'hsvds', 'component': 'tunnel-rs',
                        'severity': sev, 'event_code': code,
                        'title_ru': f'{ru_t} (+{delta})',
                        'title_en': f'{en_t} (+{delta})',
                        'detail_ru': f'Счётчик {metric} увеличился на {delta} (всего {cur_val}).',
                        'detail_en': f'Counter {metric} incremented by {delta} (total {cur_val}).',
                        'resolved': True, 'fingerprint': '',
                    })
            self._state['prev_tunnel_rs'] = dict(tunnel_rs_hsvds)

        # 3. Systemd unit health & NRestarts transitions (HSVDS + Estonia)
        prev_units = self._state.get('prev_units', {})
        for node_name, sys_rec in (('hsvds', hsvds_sys), ('estonia', estonia_sys)):
            if not sys_rec:
                continue
            if node_name == 'estonia':
                if not sys_rec.get('online'):
                    self.store.upsert_incident({
                        'ts_start': ts, 'node': 'estonia', 'component': 'systemd',
                        'severity': 'crit', 'event_code': 'estonia_unreachable',
                        'title_ru': 'Эстония недоступна для телеметрии по evg-wg',
                        'title_en': 'Estonia telemetry unreachable over evg-wg',
                        'detail_ru': 'Внутренний опрос 10.203.81.1 не отвечает.',
                        'detail_en': 'Internal probe to 10.203.81.1 timed out or failed.',
                        'resolved': False, 'fingerprint': 'estonia:unreachable',
                    })
                    continue
                self.store.resolve_incident('estonia:unreachable', ts, 'telemetry_restored')

            units = sys_rec.get('units') or {}
            node_prev = prev_units.setdefault(node_name, {})
            for unit, info in units.items():
                active = info.get('active', 'unknown')
                restarts = int(info.get('restarts', 0))
                fp = f'unit:{node_name}:{unit}:down'
                if active in ('failed', 'inactive', 'deactivating'):
                    self.store.upsert_incident({
                        'ts_start': ts, 'node': node_name, 'component': 'systemd',
                        'severity': 'crit' if unit in ('strongswan', 'evgenium-link-rs', 'evgenium-resilient-link') else 'warn',
                        'event_code': 'unit_down',
                        'title_ru': f'Служба {unit} на {node_name.upper()} остановлена ({active})',
                        'title_en': f'Service {unit} on {node_name.upper()} is {active}',
                        'detail_ru': f'Состояние systemd: {active}/{info.get("sub", "")}.',
                        'detail_en': f'Systemd state: {active}/{info.get("sub", "")}.',
                        'resolved': False, 'fingerprint': fp,
                    })
                elif active == 'active':
                    self.store.resolve_incident(fp, ts, 'unit_active')

                old_restarts = node_prev.get(unit)
                if old_restarts is not None and restarts > old_restarts:
                    self.store.upsert_incident({
                        'ts_start': ts, 'ts_end': ts, 'duration_s': 0,
                        'node': node_name, 'component': 'systemd',
                        'severity': 'warn', 'event_code': 'unit_restarted',
                        'title_ru': f'Перезапуск службы {unit} ({node_name.upper()})',
                        'title_en': f'Service {unit} restarted ({node_name.upper()})',
                        'detail_ru': f'Счётчик NRestarts вырос: {old_restarts} → {restarts}.',
                        'detail_en': f'NRestarts increased from {old_restarts} to {restarts}.',
                        'recovery_action': 'systemd_auto_restart',
                        'resolved': True, 'fingerprint': '',
                    })
                node_prev[unit] = restarts
        self._state['prev_units'] = prev_units

        # 4. Client short-lived session drops & flaps (strictly device_id/protocol, zero IPs)
        prev_clients = self._state.get('prev_clients', {})
        flap_history = self._state.get('flap_history', {})
        for cs in client_samples:
            did = cs['device_id']
            proto = cs['protocol']
            online = bool(cs.get('online'))
            uptime = cs.get('uptime_s')
            prev = prev_clients.get(did)
            if prev:
                was_online = bool(prev.get('online'))
                prev_uptime = prev.get('uptime_s')
                # IKEv2 abrupt drop or rapid re-establish (uptime reset while remaining online)
                dropped_short = was_online and (not online) and (prev_uptime is not None and prev_uptime < 60)
                restarted_fast = was_online and online and (prev_uptime is not None and uptime is not None and uptime + 10 < prev_uptime)
                if dropped_short or restarted_fast:
                    hist = [t for t in flap_history.get(did, []) if t >= ts - 600]
                    hist.append(ts)
                    flap_history[did] = hist
                    if len(hist) >= 2:
                        self.store.upsert_incident({
                            'ts_start': ts, 'ts_end': ts, 'duration_s': 0,
                            'node': 'hsvds', 'component': proto,
                            'severity': 'warn', 'event_code': 'client_session_flap',
                            'title_ru': f'Частые переподключения устройства ({proto.upper()})',
                            'title_en': f'Frequent client session flaps ({proto.upper()})',
                            'detail_ru': f'Устройство {did[:8]}… переподключилось {len(hist)} раз за 10 мин.',
                            'detail_en': f'Device {did[:8]}… reconnected {len(hist)} times within 10 minutes.',
                            'resolved': True, 'fingerprint': '',
                        })
            prev_clients[did] = {'online': online, 'uptime_s': uptime}
        self._state['prev_clients'] = prev_clients
        self._state['flap_history'] = flap_history
        self._save_state()

    def scan_journal_errors(self, now_ts=None):
        """Scan recent systemd journal errors matching ONLY safe allowlisted error classes."""
        ts_now = int(now_ts if now_ts is not None else time.time())
        last_scan = int(self._state.get('last_journal_ts', ts_now - 60))
        if ts_now - last_scan < 30:
            return
        since_str = datetime.fromtimestamp(max(0, last_scan), tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        try:
            cp = self.journal_runner(
                [
                    'journalctl',
                    '-u', 'strongswan',
                    '-u', 'evgenium-link-rs',
                    '-u', 'evgenium-resilient-link',
                    '-u', 'evgenium-tunnel-rs-hsvds',
                    '--since', since_str,
                    '-p', 'err..emerg',
                    '-o', 'json',
                    '--no-pager',
                ],
                capture_output=True, text=True, timeout=3,
            )
        except Exception:
            self._state['last_journal_ts'] = ts_now
            self._save_state()
            return

        counts = {}
        for line in (cp.stdout or '').splitlines()[:500]:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            unit = str(entry.get('_SYSTEMD_UNIT', 'systemd')).removesuffix('.service')
            msg = str(entry.get('MESSAGE', ''))
            for code, pat, ru_t, en_t in _SAFE_JOURNAL_PATTERNS:
                if pat.search(msg):
                    key = (unit, code, ru_t, en_t)
                    counts[key] = counts.get(key, 0) + 1
                    break

        for (unit, code, ru_t, en_t), cnt in counts.items():
            comp = 'ikev2' if 'strongswan' in unit else ('linkrs' if 'link-rs' in unit else ('tunnel-rs' if 'tunnel-rs' in unit else 'resilient-link'))
            self.store.upsert_incident({
                'ts_start': ts_now, 'ts_end': ts_now, 'duration_s': 0,
                'node': 'hsvds', 'component': comp,
                'severity': 'warn', 'event_code': f'journal_{code}',
                'title_ru': f'{ru_t} ({unit}, ×{cnt})',
                'title_en': f'{en_t} ({unit}, x{cnt})',
                'detail_ru': f'В журнале службы {unit} зафиксировано событий класса {code}: {cnt}.',
                'detail_en': f'Systemd journal for {unit} logged {cnt} sanitized events of class {code}.',
                'resolved': True, 'fingerprint': '',
            })

        self._state['last_journal_ts'] = ts_now
        self._save_state()
