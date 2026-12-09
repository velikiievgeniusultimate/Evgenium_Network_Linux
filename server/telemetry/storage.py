"""SQLite TRUNCATE-journal time-series & incident storage with automatic rollups and retention."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import time

from .privacy import assert_zero_destination_record

WINDOWS = {
    '15m': (900, 'raw', 5),
    '1h': (3600, '1m', 60),
    '24h': (86400, '1m', 60),
    '7d': (7 * 86400, '5m', 300),
}

RAW_RETENTION_S = 1800
ROLLUP_1M_RETENTION_S = 26 * 3600
ROLLUP_5M_RETENTION_S = 8 * 86400
INCIDENT_RETENTION_S = 30 * 86400
MAX_INCIDENTS = 50000


class TelemetryStore:
    """Thread/process-safe SQLite store (TRUNCATE journal, ?mode=ro safe) for sanitized VPN telemetry."""

    def __init__(self, db_path='/var/lib/evgenium-telemetry/telemetry.sqlite3', readonly=False):
        self.db_path = Path(db_path)
        self.readonly = readonly
        if not readonly:
            self.db_path.parent.mkdir(parents=True, exist_ok=True, mode=0o750)
            self._init_schema()

    @contextmanager
    def connect(self, immediate=False):
        if self.readonly:
            uri = f'file:{self.db_path}?mode=ro'
            conn = sqlite3.connect(uri, uri=True, timeout=15)
        else:
            conn = sqlite3.connect(self.db_path, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute('PRAGMA busy_timeout=15000')
            if not self.readonly:
                conn.execute('PRAGMA journal_mode=TRUNCATE')
                conn.execute('PRAGMA synchronous=NORMAL')
                if immediate:
                    conn.execute('BEGIN IMMEDIATE')
                yield conn
                conn.commit()
            else:
                yield conn
        except Exception:
            if not self.readonly:
                conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self):
        with self.connect() as c:
            mode_row = c.execute('PRAGMA journal_mode').fetchone()
            cur_mode = str(mode_row[0]).lower() if mode_row else ''
            if cur_mode == 'wal':
                c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            c.execute('PRAGMA journal_mode=TRUNCATE')
            c.execute('PRAGMA synchronous=NORMAL')
            c.executescript('''
            CREATE TABLE IF NOT EXISTS system_samples (
                ts INTEGER NOT NULL,
                node TEXT NOT NULL,
                online INTEGER NOT NULL,
                cpu_pct REAL NOT NULL,
                cpu_user_pct REAL NOT NULL,
                cpu_sys_pct REAL NOT NULL,
                cpu_iowait_pct REAL NOT NULL,
                cpu_softirq_pct REAL NOT NULL,
                cpu_steal_pct REAL NOT NULL,
                load1 REAL NOT NULL,
                load5 REAL NOT NULL,
                load15 REAL NOT NULL,
                ram_used_mb INTEGER NOT NULL,
                ram_total_mb INTEGER NOT NULL,
                ram_avail_mb INTEGER NOT NULL,
                disk_used_gb REAL NOT NULL,
                disk_total_gb REAL NOT NULL,
                disk_pct REAL NOT NULL,
                nic_rx_mbps REAL NOT NULL,
                nic_tx_mbps REAL NOT NULL,
                nic_drops INTEGER NOT NULL,
                nic_errors INTEGER NOT NULL,
                nics_json TEXT NOT NULL,
                sessions_wg INTEGER NOT NULL,
                sessions_ikev2 INTEGER NOT NULL,
                sessions_tunnel_rs INTEGER NOT NULL,
                units_json TEXT NOT NULL,
                PRIMARY KEY (node, ts)
            );
            CREATE TABLE IF NOT EXISTS system_rollups (
                bucket_ts INTEGER NOT NULL,
                resolution TEXT NOT NULL,
                node TEXT NOT NULL,
                online_pct REAL NOT NULL,
                cpu_pct REAL NOT NULL,
                cpu_max_pct REAL NOT NULL,
                load1 REAL NOT NULL,
                ram_used_mb INTEGER NOT NULL,
                ram_total_mb INTEGER NOT NULL,
                disk_pct REAL NOT NULL,
                nic_rx_mbps REAL NOT NULL,
                nic_tx_mbps REAL NOT NULL,
                nic_drops INTEGER NOT NULL,
                nic_errors INTEGER NOT NULL,
                sessions_wg INTEGER NOT NULL,
                sessions_ikev2 INTEGER NOT NULL,
                sessions_tunnel_rs INTEGER NOT NULL,
                PRIMARY KEY (resolution, node, bucket_ts)
            );
            CREATE TABLE IF NOT EXISTS link_samples (
                ts INTEGER PRIMARY KEY,
                mode TEXT NOT NULL,
                endpoint_matches_mode INTEGER NOT NULL,
                inner_ok INTEGER NOT NULL,
                egress_ok INTEGER,
                egress_age_s INTEGER,
                rx_mbps REAL NOT NULL,
                tx_mbps REAL NOT NULL,
                rtt_ms REAL,
                tunnel_rtt_ms REAL,
                loss_delta INTEGER NOT NULL,
                fec_sent_delta INTEGER NOT NULL,
                fec_recovered_delta INTEGER NOT NULL,
                reordered_delta INTEGER NOT NULL,
                aead_err_delta INTEGER NOT NULL,
                replay_drop_delta INTEGER NOT NULL,
                send_err_delta INTEGER NOT NULL,
                peer_ready INTEGER NOT NULL,
                handshakes INTEGER NOT NULL,
                per_proto_json TEXT NOT NULL,
                paths_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS link_rollups (
                bucket_ts INTEGER NOT NULL,
                resolution TEXT NOT NULL,
                mode TEXT NOT NULL,
                inner_ok_pct REAL NOT NULL,
                egress_ok_pct REAL,
                rx_mbps REAL NOT NULL,
                rx_max_mbps REAL NOT NULL,
                tx_mbps REAL NOT NULL,
                tx_max_mbps REAL NOT NULL,
                rtt_ms REAL,
                rtt_p95_ms REAL,
                loss_delta INTEGER NOT NULL,
                fec_recovered_delta INTEGER NOT NULL,
                aead_err_delta INTEGER NOT NULL,
                PRIMARY KEY (resolution, bucket_ts)
            );
            CREATE TABLE IF NOT EXISTS client_samples (
                ts INTEGER NOT NULL,
                account_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                identity TEXT NOT NULL,
                protocol TEXT NOT NULL,
                virtual_ip TEXT NOT NULL,
                online INTEGER NOT NULL,
                upload_mbps REAL NOT NULL,
                download_mbps REAL NOT NULL,
                upload_bytes_delta INTEGER NOT NULL,
                download_bytes_delta INTEGER NOT NULL,
                upload_total_bytes INTEGER NOT NULL,
                download_total_bytes INTEGER NOT NULL,
                load_share_pct REAL NOT NULL,
                uptime_s INTEGER,
                handshake_at INTEGER,
                limit_download_mbps REAL,
                limit_upload_mbps REAL,
                throttled_drops INTEGER NOT NULL,
                throttled_overlimits INTEGER NOT NULL,
                PRIMARY KEY (device_id, ts)
            );
            CREATE INDEX IF NOT EXISTS idx_client_samples_ts ON client_samples(ts);
            CREATE TABLE IF NOT EXISTS client_rollups (
                bucket_ts INTEGER NOT NULL,
                resolution TEXT NOT NULL,
                account_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                protocol TEXT NOT NULL,
                online_pct REAL NOT NULL,
                upload_mbps_avg REAL NOT NULL,
                upload_mbps_max REAL NOT NULL,
                download_mbps_avg REAL NOT NULL,
                download_mbps_max REAL NOT NULL,
                upload_bytes INTEGER NOT NULL,
                download_bytes INTEGER NOT NULL,
                load_share_pct REAL NOT NULL,
                throttled_drops INTEGER NOT NULL,
                throttled_overlimits INTEGER NOT NULL,
                PRIMARY KEY (resolution, device_id, bucket_ts)
            );
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_start INTEGER NOT NULL,
                ts_end INTEGER,
                duration_s INTEGER NOT NULL DEFAULT 0,
                node TEXT NOT NULL,
                component TEXT NOT NULL,
                severity TEXT NOT NULL,
                event_code TEXT NOT NULL,
                title_ru TEXT NOT NULL,
                title_en TEXT NOT NULL,
                detail_ru TEXT NOT NULL,
                detail_en TEXT NOT NULL,
                recovery_action TEXT NOT NULL DEFAULT '',
                resolved INTEGER NOT NULL DEFAULT 0,
                fingerprint TEXT NOT NULL DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_incidents_ts ON incidents(ts_start DESC);
            CREATE INDEX IF NOT EXISTS idx_incidents_fp ON incidents(fingerprint, resolved);
            CREATE TABLE IF NOT EXISTS collector_state (
                key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL
            );
            ''')
        try:
            os.chmod(self.db_path, 0o640)
        except OSError:
            pass

    def get_state(self, key, default=None):
        with self.connect() as c:
            row = c.execute('SELECT value_json FROM collector_state WHERE key=?', (key,)).fetchone()
            return json.loads(row['value_json']) if row else default

    def set_state(self, key, value):
        with self.connect(immediate=True) as c:
            c.execute(
                'INSERT OR REPLACE INTO collector_state(key, value_json) VALUES (?, ?)',
                (key, json.dumps(value, separators=(',', ':'))),
            )

    def write_tick(self, ts, system_samples, link_sample, client_samples):
        """Persist one 5-second sample set after strict zero-destination validation."""
        for s in system_samples:
            assert_zero_destination_record(s, 'system_sample')
        if link_sample:
            assert_zero_destination_record(link_sample, 'link_sample')
        for cs in client_samples:
            assert_zero_destination_record(cs, 'client_sample')

        with self.connect(immediate=True) as c:
            for s in system_samples:
                c.execute(
                    '''INSERT OR REPLACE INTO system_samples VALUES (
                        ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
                    )''',
                    (
                        ts, s['node'], 1 if s.get('online') else 0,
                        float(s.get('cpu_pct', 0.0)), float(s.get('cpu_user_pct', 0.0)),
                        float(s.get('cpu_sys_pct', 0.0)), float(s.get('cpu_iowait_pct', 0.0)),
                        float(s.get('cpu_softirq_pct', 0.0)), float(s.get('cpu_steal_pct', 0.0)),
                        float(s.get('load1', 0.0)), float(s.get('load5', 0.0)), float(s.get('load15', 0.0)),
                        int(s.get('ram_used_mb', 0)), int(s.get('ram_total_mb', 0)), int(s.get('ram_avail_mb', 0)),
                        float(s.get('disk_used_gb', 0.0)), float(s.get('disk_total_gb', 0.0)), float(s.get('disk_pct', 0.0)),
                        float(s.get('nic_rx_mbps', 0.0)), float(s.get('nic_tx_mbps', 0.0)),
                        int(s.get('nic_drops', 0)), int(s.get('nic_errors', 0)),
                        json.dumps(s.get('nics', {}), separators=(',', ':')),
                        int(s.get('sessions_wg', 0)), int(s.get('sessions_ikev2', 0)),
                        int(s.get('sessions_tunnel_rs', 0)),
                        json.dumps(s.get('units', {}), separators=(',', ':')),
                    ),
                )

            if link_sample:
                c.execute(
                    '''INSERT OR REPLACE INTO link_samples VALUES (
                        ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
                    )''',
                    (
                        ts, link_sample.get('mode', 'unknown'),
                        1 if link_sample.get('endpoint_matches_mode') else 0,
                        1 if link_sample.get('inner_ok') else 0,
                        None if link_sample.get('egress_ok') is None else (1 if link_sample['egress_ok'] else 0),
                        link_sample.get('egress_age_s'),
                        float(link_sample.get('rx_mbps', 0.0)), float(link_sample.get('tx_mbps', 0.0)),
                        link_sample.get('rtt_ms'), link_sample.get('tunnel_rtt_ms'),
                        int(link_sample.get('loss_delta', 0)), int(link_sample.get('fec_sent_delta', 0)),
                        int(link_sample.get('fec_recovered_delta', 0)), int(link_sample.get('reordered_delta', 0)),
                        int(link_sample.get('aead_err_delta', 0)), int(link_sample.get('replay_drop_delta', 0)),
                        int(link_sample.get('send_err_delta', 0)),
                        1 if link_sample.get('peer_ready') else 0,
                        int(link_sample.get('handshakes', 0)),
                        json.dumps(link_sample.get('per_proto', []), separators=(',', ':')),
                        json.dumps(link_sample.get('paths', {}), separators=(',', ':')),
                    ),
                )

            for cs in client_samples:
                c.execute(
                    '''INSERT OR REPLACE INTO client_samples VALUES (
                        ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
                    )''',
                    (
                        ts, cs['account_id'], cs['device_id'], cs['identity'],
                        cs['protocol'], cs.get('virtual_ip', ''),
                        1 if cs.get('online') else 0,
                        float(cs.get('upload_mbps', 0.0)), float(cs.get('download_mbps', 0.0)),
                        int(cs.get('upload_bytes_delta', 0)), int(cs.get('download_bytes_delta', 0)),
                        int(cs.get('upload_total_bytes', 0)), int(cs.get('download_total_bytes', 0)),
                        float(cs.get('load_share_pct', 0.0)),
                        cs.get('uptime_s'), cs.get('handshake_at'),
                        cs.get('limit_download_mbps'), cs.get('limit_upload_mbps'),
                        int(cs.get('throttled_drops', 0)), int(cs.get('throttled_overlimits', 0)),
                    ),
                )

            self._rollup_and_prune(c, ts)

    def _rollup_and_prune(self, c, now_ts):
        for res, step in (('1m', 60), ('5m', 300)):
            bucket = (now_ts // step) * step
            b_end = bucket + step
            c.execute(
                '''INSERT OR REPLACE INTO system_rollups
                   SELECT ?, ?, node,
                          AVG(online)*100.0, AVG(cpu_pct), MAX(cpu_pct), AVG(load1),
                          CAST(AVG(ram_used_mb) AS INTEGER), MAX(ram_total_mb), AVG(disk_pct),
                          AVG(nic_rx_mbps), AVG(nic_tx_mbps), MAX(nic_drops), MAX(nic_errors),
                          CAST(ROUND(AVG(sessions_wg)) AS INTEGER),
                          CAST(ROUND(AVG(sessions_ikev2)) AS INTEGER),
                          CAST(ROUND(AVG(sessions_tunnel_rs)) AS INTEGER)
                   FROM system_samples
                   WHERE ts >= ? AND ts < ?
                   GROUP BY node
                   HAVING COUNT(*) > 0''',
                (bucket, res, bucket, b_end),
            )
            c.execute(
                '''INSERT OR REPLACE INTO link_rollups
                   SELECT ?, ?, MAX(mode),
                          AVG(inner_ok)*100.0,
                          CASE WHEN COUNT(egress_ok)>0 THEN AVG(egress_ok)*100.0 ELSE NULL END,
                          AVG(rx_mbps), MAX(rx_mbps),
                          AVG(tx_mbps), MAX(tx_mbps),
                          AVG(rtt_ms), MAX(rtt_ms),
                          SUM(loss_delta), SUM(fec_recovered_delta), SUM(aead_err_delta)
                   FROM link_samples
                   WHERE ts >= ? AND ts < ?
                   HAVING COUNT(*) > 0''',
                (bucket, res, bucket, b_end),
            )
            c.execute(
                '''INSERT OR REPLACE INTO client_rollups
                   SELECT ?, ?, MAX(account_id), device_id, MAX(protocol),
                          AVG(online)*100.0,
                          AVG(upload_mbps), MAX(upload_mbps),
                          AVG(download_mbps), MAX(download_mbps),
                          SUM(upload_bytes_delta), SUM(download_bytes_delta),
                          AVG(load_share_pct),
                          SUM(throttled_drops), SUM(throttled_overlimits)
                   FROM client_samples
                   WHERE ts >= ? AND ts < ?
                   GROUP BY device_id
                   HAVING COUNT(*) > 0''',
                (bucket, res, bucket, b_end),
            )

        c.execute('DELETE FROM system_samples WHERE ts < ?', (now_ts - RAW_RETENTION_S,))
        c.execute('DELETE FROM link_samples WHERE ts < ?', (now_ts - RAW_RETENTION_S,))
        c.execute('DELETE FROM client_samples WHERE ts < ?', (now_ts - RAW_RETENTION_S,))
        c.execute("DELETE FROM system_rollups WHERE resolution='1m' AND bucket_ts < ?", (now_ts - ROLLUP_1M_RETENTION_S,))
        c.execute("DELETE FROM link_rollups WHERE resolution='1m' AND bucket_ts < ?", (now_ts - ROLLUP_1M_RETENTION_S,))
        c.execute("DELETE FROM client_rollups WHERE resolution='1m' AND bucket_ts < ?", (now_ts - ROLLUP_1M_RETENTION_S,))
        c.execute("DELETE FROM system_rollups WHERE resolution='5m' AND bucket_ts < ?", (now_ts - ROLLUP_5M_RETENTION_S,))
        c.execute("DELETE FROM link_rollups WHERE resolution='5m' AND bucket_ts < ?", (now_ts - ROLLUP_5M_RETENTION_S,))
        c.execute("DELETE FROM client_rollups WHERE resolution='5m' AND bucket_ts < ?", (now_ts - ROLLUP_5M_RETENTION_S,))
        c.execute('DELETE FROM incidents WHERE ts_start < ?', (now_ts - INCIDENT_RETENTION_S,))
        c.execute('DELETE FROM incidents WHERE id <= (SELECT COALESCE(MAX(id), 0) - ? FROM incidents)', (MAX_INCIDENTS,))

    def upsert_incident(self, record):
        assert_zero_destination_record(record, 'incident_record')
        with self.connect(immediate=True) as c:
            fp = record.get('fingerprint', '')
            if fp and not record.get('resolved'):
                existing = c.execute(
                    'SELECT id, ts_start FROM incidents WHERE fingerprint=? AND resolved=0 ORDER BY id DESC LIMIT 1',
                    (fp,),
                ).fetchone()
                if existing:
                    dur = max(0, int(record['ts_start']) - int(existing['ts_start']))
                    c.execute(
                        'UPDATE incidents SET duration_s=?, detail_ru=?, detail_en=? WHERE id=?',
                        (dur, record['detail_ru'], record['detail_en'], existing['id']),
                    )
                    return existing['id']
            cur = c.execute(
                '''INSERT INTO incidents(
                    ts_start, ts_end, duration_s, node, component, severity,
                    event_code, title_ru, title_en, detail_ru, detail_en,
                    recovery_action, resolved, fingerprint
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (
                    int(record['ts_start']),
                    record.get('ts_end'),
                    int(record.get('duration_s', 0)),
                    record['node'], record['component'], record['severity'],
                    record['event_code'], record['title_ru'], record['title_en'],
                    record['detail_ru'], record['detail_en'],
                    record.get('recovery_action', ''),
                    1 if record.get('resolved') else 0,
                    fp,
                ),
            )
            return cur.lastrowid

    def resolve_incident(self, fingerprint, ts_end, recovery_action=''):
        with self.connect(immediate=True) as c:
            rows = c.execute(
                'SELECT id, ts_start FROM incidents WHERE fingerprint=? AND resolved=0',
                (fingerprint,),
            ).fetchall()
            for r in rows:
                dur = max(0, int(ts_end) - int(r['ts_start']))
                c.execute(
                    'UPDATE incidents SET ts_end=?, duration_s=?, resolved=1, recovery_action=CASE WHEN ?!="" THEN ? ELSE recovery_action END WHERE id=?',
                    (int(ts_end), dur, recovery_action, recovery_action, r['id']),
                )

    def query_servers(self, window='15m', now=None):
        duration_s, res, _ = WINDOWS.get(window, WINDOWS['15m'])
        now_ts = int(now if now is not None else time.time())
        since = now_ts - duration_s
        with self.connect() as c:
            latest_nodes = {}
            for node_name in ('hsvds', 'estonia'):
                row = c.execute(
                    'SELECT * FROM system_samples WHERE node=? ORDER BY ts DESC LIMIT 1',
                    (node_name,),
                ).fetchone()
                if row:
                    d = dict(row)
                    d['online'] = bool(d['online'])
                    d['nics'] = json.loads(d.pop('nics_json', '{}'))
                    d['units'] = json.loads(d.pop('units_json', '{}'))
                    latest_nodes[node_name] = d

            latest_link = c.execute('SELECT * FROM link_samples ORDER BY ts DESC LIMIT 1').fetchone()
            link_now = None
            if latest_link:
                link_now = dict(latest_link)
                link_now['endpoint_matches_mode'] = bool(link_now['endpoint_matches_mode'])
                link_now['inner_ok'] = bool(link_now['inner_ok'])
                link_now['egress_ok'] = None if link_now['egress_ok'] is None else bool(link_now['egress_ok'])
                link_now['peer_ready'] = bool(link_now['peer_ready'])
                link_now['per_proto'] = json.loads(link_now.pop('per_proto_json', '[]'))
                link_now['paths'] = json.loads(link_now.pop('paths_json', '{}'))

            if res == 'raw':
                sys_rows = c.execute(
                    '''SELECT ts, node, cpu_pct, ram_used_mb, ram_total_mb, nic_rx_mbps, nic_tx_mbps,
                              sessions_wg, sessions_ikev2, sessions_tunnel_rs, online
                       FROM system_samples WHERE ts >= ? ORDER BY ts ASC''',
                    (since,),
                ).fetchall()
                link_rows = c.execute(
                    '''SELECT ts, mode, inner_ok, egress_ok, rx_mbps, tx_mbps, rtt_ms, tunnel_rtt_ms,
                              loss_delta, fec_recovered_delta, aead_err_delta
                       FROM link_samples WHERE ts >= ? ORDER BY ts ASC''',
                    (since,),
                ).fetchall()
            else:
                sys_rows = c.execute(
                    '''SELECT bucket_ts AS ts, node, cpu_pct, ram_used_mb, ram_total_mb, nic_rx_mbps, nic_tx_mbps,
                              sessions_wg, sessions_ikev2, sessions_tunnel_rs,
                              CASE WHEN online_pct >= 50 THEN 1 ELSE 0 END AS online
                       FROM system_rollups WHERE resolution=? AND bucket_ts >= ? ORDER BY bucket_ts ASC''',
                    (res, since),
                ).fetchall()
                link_rows = c.execute(
                    '''SELECT bucket_ts AS ts, mode,
                              CASE WHEN inner_ok_pct >= 50 THEN 1 ELSE 0 END AS inner_ok,
                              CASE WHEN egress_ok_pct IS NULL THEN NULL WHEN egress_ok_pct >= 50 THEN 1 ELSE 0 END AS egress_ok,
                              rx_mbps, tx_mbps, rtt_ms, NULL AS tunnel_rtt_ms,
                              loss_delta, fec_recovered_delta, aead_err_delta
                       FROM link_rollups WHERE resolution=? AND bucket_ts >= ? ORDER BY bucket_ts ASC''',
                    (res, since),
                ).fetchall()

        series_sys = {'hsvds': [], 'estonia': []}
        for r in sys_rows:
            d = dict(r)
            d['online'] = bool(d['online'])
            node_name = d.pop('node')
            series_sys.setdefault(node_name, []).append(d)

        series_link = []
        for r in link_rows:
            d = dict(r)
            d['inner_ok'] = bool(d['inner_ok'])
            d['egress_ok'] = None if d['egress_ok'] is None else bool(d['egress_ok'])
            series_link.append(d)

        return assert_zero_destination_record({
            'window': window,
            'sampled_at': now_ts,
            'nodes': latest_nodes,
            'link': link_now,
            'series': {'servers': series_sys, 'link': series_link},
        })

    def query_clients(self, window='15m', now=None):
        duration_s, res, _ = WINDOWS.get(window, WINDOWS['15m'])
        now_ts = int(now if now is not None else time.time())
        since = now_ts - duration_s
        with self.connect() as c:
            latest = c.execute(
                '''SELECT cs.* FROM client_samples cs
                   INNER JOIN (
                       SELECT device_id, MAX(ts) AS max_ts FROM client_samples GROUP BY device_id
                   ) latest ON cs.device_id = latest.device_id AND cs.ts = latest.max_ts'''
            ).fetchall()

            if res == 'raw':
                agg = c.execute(
                    '''SELECT device_id,
                              SUM(upload_bytes_delta) AS upload_bytes,
                              SUM(download_bytes_delta) AS download_bytes,
                              AVG(upload_mbps) AS upload_mbps_avg,
                              MAX(upload_mbps) AS upload_mbps_max,
                              AVG(download_mbps) AS download_mbps_avg,
                              MAX(download_mbps) AS download_mbps_max,
                              AVG(load_share_pct) AS load_share_avg,
                              SUM(throttled_drops) AS drops_window,
                              SUM(throttled_overlimits) AS overlimits_window
                       FROM client_samples WHERE ts >= ? GROUP BY device_id''',
                    (since,),
                ).fetchall()
                hist_rows = c.execute(
                    '''SELECT ts, device_id, upload_mbps, download_mbps
                       FROM client_samples WHERE ts >= ? ORDER BY ts ASC''',
                    (since,),
                ).fetchall()
            else:
                agg = c.execute(
                    '''SELECT device_id,
                              SUM(upload_bytes) AS upload_bytes,
                              SUM(download_bytes) AS download_bytes,
                              AVG(upload_mbps_avg) AS upload_mbps_avg,
                              MAX(upload_mbps_max) AS upload_mbps_max,
                              AVG(download_mbps_avg) AS download_mbps_avg,
                              MAX(download_mbps_max) AS download_mbps_max,
                              AVG(load_share_pct) AS load_share_avg,
                              SUM(throttled_drops) AS drops_window,
                              SUM(throttled_overlimits) AS overlimits_window
                       FROM client_rollups WHERE resolution=? AND bucket_ts >= ? GROUP BY device_id''',
                    (res, since),
                ).fetchall()
                hist_rows = c.execute(
                    '''SELECT bucket_ts AS ts, device_id,
                              upload_mbps_avg AS upload_mbps,
                              download_mbps_avg AS download_mbps
                       FROM client_rollups WHERE resolution=? AND bucket_ts >= ? ORDER BY bucket_ts ASC''',
                    (res, since),
                ).fetchall()

        agg_map = {r['device_id']: dict(r) for r in agg}
        sparklines = {}
        for r in hist_rows:
            sparklines.setdefault(r['device_id'], []).append({
                'ts': r['ts'],
                'upload_mbps': round(float(r['upload_mbps']), 3),
                'download_mbps': round(float(r['download_mbps']), 3),
            })

        devices = {}
        for r in latest:
            d = dict(r)
            did = d['device_id']
            a = agg_map.get(did, {})
            devices[did] = {
                'account_id': d['account_id'],
                'device_id': did,
                'identity': d['identity'],
                'protocol': d['protocol'],
                'virtual_ip': d['virtual_ip'],
                'online': bool(d['online']),
                'upload_mbps': round(float(d['upload_mbps']), 3),
                'download_mbps': round(float(d['download_mbps']), 3),
                'upload_total_bytes': int(d['upload_total_bytes']),
                'download_total_bytes': int(d['download_total_bytes']),
                'upload_window_bytes': int(a.get('upload_bytes') or 0),
                'download_window_bytes': int(a.get('download_bytes') or 0),
                'upload_mbps_max': round(float(a.get('upload_mbps_max') or 0.0), 3),
                'download_mbps_max': round(float(a.get('download_mbps_max') or 0.0), 3),
                'load_share_pct': round(float(d['load_share_pct']), 2),
                'uptime_s': d['uptime_s'],
                'handshake_at': d['handshake_at'],
                'limit_download_mbps': d['limit_download_mbps'],
                'limit_upload_mbps': d['limit_upload_mbps'],
                'throttled_drops': int(a.get('drops_window') or 0),
                'throttled_overlimits': int(a.get('overlimits_window') or 0),
                'history': sparklines.get(did, [])[-60:],
            }
        return assert_zero_destination_record({
            'window': window,
            'sampled_at': now_ts,
            'devices': devices,
        })

    def query_incidents(self, window='24h', severity='all', component='all', node='all', limit=200, now=None):
        duration_s, res, _ = WINDOWS.get(window, WINDOWS['24h'])
        now_ts = int(now if now is not None else time.time())
        since = now_ts - duration_s

        clauses = ['ts_start >= ?']
        params = [since]
        if severity and severity != 'all':
            clauses.append('severity = ?')
            params.append(severity)
        if component and component != 'all':
            clauses.append('component = ?')
            params.append(component)
        if node and node != 'all':
            clauses.append('node = ?')
            params.append(node)
        where_sql = ' AND '.join(clauses)

        with self.connect() as c:
            items = [
                dict(r)
                for r in c.execute(
                    f'SELECT * FROM incidents WHERE {where_sql} ORDER BY ts_start DESC, id DESC LIMIT ?',
                    (*params, int(limit)),
                ).fetchall()
            ]
            all_win = [
                dict(r)
                for r in c.execute(
                    'SELECT * FROM incidents WHERE ts_start >= ? ORDER BY ts_start ASC',
                    (since,),
                ).fetchall()
            ]
            if res == 'raw':
                link_stats = c.execute(
                    '''SELECT COUNT(*) AS n,
                              COALESCE(AVG(inner_ok), 1.0) AS inner_avg,
                              AVG(egress_ok) AS egress_avg
                       FROM link_samples WHERE ts >= ?''',
                    (since,),
                ).fetchone()
            else:
                link_stats = c.execute(
                    '''SELECT COUNT(*) AS n,
                              COALESCE(AVG(inner_ok_pct)/100.0, 1.0) AS inner_avg,
                              AVG(egress_ok_pct)/100.0 AS egress_avg
                       FROM link_rollups WHERE resolution=? AND bucket_ts >= ?''',
                    (res, since),
                ).fetchone()

        for item in items:
            item['resolved'] = bool(item['resolved'])

        crit_count = sum(1 for r in all_win if r['severity'] == 'crit')
        warn_count = sum(1 for r in all_win if r['severity'] == 'warn')
        info_count = sum(1 for r in all_win if r['severity'] == 'info')
        open_count = sum(1 for r in all_win if not r['resolved'])

        downtime_s = sum(
            max(0, int(r['duration_s'] or ((now_ts - r['ts_start']) if not r['resolved'] else 0)))
            for r in all_win
            if r['severity'] == 'crit' and r['node'] == 'interserver'
        )
        if link_stats and link_stats['n']:
            avail_pct = round(float(link_stats['inner_avg']) * 100.0, 3)
        else:
            avail_pct = round(max(0.0, 100.0 - (downtime_s / max(1, duration_s)) * 100.0), 3)

        failures_for_mtbf = [r for r in all_win if r['severity'] in ('crit', 'warn')]
        mtbf_s = round(duration_s / len(failures_for_mtbf)) if failures_for_mtbf else duration_s

        by_component = {}
        for r in all_win:
            by_component[r['component']] = by_component.get(r['component'], 0) + 1

        bucket_step = 3600 if duration_s >= 3600 else 60
        bucket_map = {}
        for r in all_win:
            b = (int(r['ts_start']) // bucket_step) * bucket_step
            slot = bucket_map.setdefault(b, {'ts': b, 'crit': 0, 'warn': 0, 'info': 0})
            if r['severity'] in ('crit', 'warn', 'info'):
                slot[r['severity']] += 1
        histogram = [bucket_map[k] for k in sorted(bucket_map)]

        return assert_zero_destination_record({
            'window': window,
            'sampled_at': now_ts,
            'kpis': {
                'availability_pct': avail_pct,
                'mtbf_s': mtbf_s,
                'total': len(all_win),
                'open': open_count,
                'crit': crit_count,
                'warn': warn_count,
                'info': info_count,
                'by_component': by_component,
            },
            'histogram': histogram,
            'items': items,
        })
