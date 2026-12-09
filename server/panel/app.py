"""EvgeniumVPN owner panel: password + replay-resistant TOTP, server-side sessions, zero-destination telemetry."""
import base64
from contextlib import contextmanager
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import struct
import sys
import time
from urllib.parse import quote
from cryptography.fernet import Fernet
from flask import Flask, request, jsonify, g, render_template, abort
from werkzeug.middleware.proxy_fix import ProxyFix

_PANEL_DIR = Path(__file__).resolve().parent
for _cand in (_PANEL_DIR, _PANEL_DIR.parent):
    if (_cand / 'telemetry').is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

from telemetry.privacy import assert_zero_destination_record
from telemetry.storage import TelemetryStore, WINDOWS

COOKIE = 'evg_panel_session'
DEVICE_COOKIE = 'evg_panel_device'
REMEMBER_SECONDS = 30 * 86400


def totp(secret, counter, digits=6):
    digest = hmac.new(base64.b32decode(secret), struct.pack('>Q', counter), hashlib.sha1).digest()
    offset = digest[-1] & 15
    return str((struct.unpack('>I', digest[offset:offset + 4])[0] & 0x7fffffff) % 10 ** digits).zfill(digits)


def match_totp(secret, code, last=-1, now=None):
    if not isinstance(code, str) or not re.fullmatch('[0-9]{6}', code):
        return None
    step = int(time.time() if now is None else now) // 30
    for counter in (step, step - 1, step + 1):
        if counter > last and hmac.compare_digest(totp(secret, counter), code):
            return counter
    return None


def password_hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1, maxmem=67108864)
    return base64.b64encode(salt + digest).decode()


def password_valid(password, stored):
    try:
        raw = base64.b64decode(stored, validate=True)
        return hmac.compare_digest(password_hash(password, raw[:16]), stored)
    except (ValueError, TypeError):
        return False


def rpc(path, body):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(95)
        sock.connect(path)
        sock.sendall(json.dumps(body).encode() + b'\n')
        with sock.makefile('rb') as reader:
            raw = reader.readline(4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024 or not raw.endswith(b'\n'):
        raise OSError('broker_response')
    return json.loads(raw)


def _valid_window(value):
    return value if value in WINDOWS else '15m'


def _default_shaper_policy(active_clients=0):
    return {
        'default_limit_mbps': 200.0,
        'root_cap_mbps': 475.0,
        'control_reserve_mbps': 25.0,
        'fair_share_active': True,
        'control_class_drops': 0,
        'control_class_overlimits': 0,
        'control_class_packets': 0,
        'active_shaped_clients': int(active_clients),
        'mode': 'two_tier_htb_fq_codel',
    }


def create_app(config=None, broker_call=None):
    cfg = config or json.loads(Path(os.environ.get('EVG_PANEL_CONFIG', '/etc/evgenium-panel/config.json')).read_text())
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=4096, MAX_FORM_PARTS=8)
    if cfg.get('https_proxy'):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_for=1)
    state = Path(cfg['state_dir'])
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    cipher = Fernet(cfg['encryption_key'].encode())
    database = state / 'panel.sqlite3'
    telemetry_db = Path(cfg.get('telemetry_db', '/var/lib/evgenium-telemetry/telemetry.sqlite3'))
    broker_call = broker_call or (lambda body: rpc(cfg['broker_socket'], body))

    @contextmanager
    def db():
        conn = sqlite3.connect(database, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute('PRAGMA busy_timeout=10000')
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS owner(id INTEGER PRIMARY KEY CHECK(id=1), username TEXT NOT NULL, password TEXT NOT NULL, totp TEXT NOT NULL, last_counter INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, kind TEXT NOT NULL, csrf TEXT NOT NULL, created INTEGER NOT NULL, seen INTEGER NOT NULL, expires INTEGER NOT NULL, secret TEXT);
        CREATE TABLE IF NOT EXISTS attempts(bucket TEXT PRIMARY KEY, start INTEGER NOT NULL, count INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts INTEGER NOT NULL, event TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS trusted_browsers(id TEXT PRIMARY KEY, created INTEGER NOT NULL, expires INTEGER NOT NULL);
        ''')
    database.chmod(0o600)

    def read_telemetry(fn, fallback):
        if not telemetry_db.exists():
            return assert_zero_destination_record(fallback)
        try:
            store = TelemetryStore(telemetry_db, readonly=True)
            return assert_zero_destination_record(fn(store))
        except Exception:
            return assert_zero_destination_record(fallback)

    def read_shaper_policy(fallback_active=0):
        policy = read_telemetry(
            lambda s: s.get_state('shaper_policy') or _default_shaper_policy(fallback_active),
            _default_shaper_policy(fallback_active),
        )
        if not isinstance(policy, dict):
            return _default_shaper_policy(fallback_active)
        merged = _default_shaper_policy(fallback_active)
        merged.update(policy)
        if not merged.get('active_shaped_clients') and fallback_active:
            merged['active_shaped_clients'] = int(fallback_active)
        return assert_zero_destination_record(merged)

    def audit(c, event, subject=''):
        c.execute('INSERT INTO audit(ts,event,subject) VALUES(?,?,?)', (int(time.time()), event, subject))
        c.execute('DELETE FROM audit WHERE id <= (SELECT COALESCE(MAX(id),0)-10000 FROM audit)')

    def limit(c, bucket, maximum, period=900):
        now = int(time.time())
        c.execute('DELETE FROM attempts WHERE start < ?', (now - 86400,))
        row = c.execute('SELECT * FROM attempts WHERE bucket=?', (bucket,)).fetchone()
        if row and row['start'] > now - period:
            if row['count'] >= maximum:
                return False
            c.execute('UPDATE attempts SET count=count+1 WHERE bucket=?', (bucket,))
        else:
            c.execute('INSERT OR REPLACE INTO attempts VALUES(?,?,1)', (bucket, now))
        return True

    def attempt():
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            allowed = limit(c, 'login:' + request.remote_addr, 8) and limit(c, 'login-global', 80)
        if not allowed:
            abort(429)

    def new_session(kind='anonymous', secret=None):
        sid = secrets.token_urlsafe(32)
        now = int(time.time())
        csrf = secrets.token_urlsafe(32)
        with db() as c:
            c.execute('DELETE FROM sessions WHERE expires < ? OR seen < ?', (now, now - 1800))
            if getattr(g, 'sid_hash', None):
                c.execute('DELETE FROM sessions WHERE id=?', (g.sid_hash,))
            c.execute(
                'INSERT INTO sessions VALUES(?,?,?,?,?,?,?)',
                (hashlib.sha256(sid.encode()).hexdigest(), kind, csrf, now, now, now + (28800 if kind == 'owner' else 600), secret),
            )
        g.set_sid = sid
        g.session = {'kind': kind, 'csrf': csrf, 'secret': secret}
        return csrf

    def owner_required():
        if not g.session or g.session['kind'] != 'owner':
            abort(401)

    def browser_hash():
        value = request.cookies.get(DEVICE_COOKIE, '')
        return hashlib.sha256(value.encode()).hexdigest() if re.fullmatch('[A-Za-z0-9_-]{43}', value) else ''

    def remembered(c):
        return c.execute('SELECT 1 FROM trusted_browsers WHERE id=? AND expires>?', (browser_hash(), int(time.time()))).fetchone() is not None

    def remember(c):
        now = int(time.time())
        value = secrets.token_urlsafe(32)
        c.execute('DELETE FROM trusted_browsers WHERE expires<=? OR id=?', (now, browser_hash()))
        c.execute('INSERT INTO trusted_browsers VALUES(?,?,?)', (hashlib.sha256(value.encode()).hexdigest(), now, now + REMEMBER_SECONDS))
        c.execute('DELETE FROM trusted_browsers WHERE id IN (SELECT id FROM trusted_browsers ORDER BY created DESC LIMIT -1 OFFSET 50)')
        g.set_device = value

    @app.before_request
    def guard():
        g.set_sid = None
        g.set_device = None
        g.session = None
        g.sid_hash = None
        if request.host not in cfg['allowed_hosts']:
            abort(400)
        if cfg.get('https_proxy') and not request.is_secure:
            abort(400)
        if not cfg.get('https_proxy') and request.remote_addr not in ('127.0.0.1', '::1'):
            abort(403)
        sid = request.cookies.get(COOKIE, '')
        if re.fullmatch('[A-Za-z0-9_-]{43}', sid):
            g.sid_hash = hashlib.sha256(sid.encode()).hexdigest()
            with db() as c:
                row = c.execute('SELECT * FROM sessions WHERE id=?', (g.sid_hash,)).fetchone()
                now = int(time.time())
                if row and row['expires'] > now and row['seen'] > now - 1800:
                    g.session = dict(row)
                    c.execute('UPDATE sessions SET seen=? WHERE id=?', (now, g.sid_hash))
                elif row:
                    c.execute('DELETE FROM sessions WHERE id=?', (g.sid_hash,))
        if request.method == 'POST':
            if request.headers.get('Origin') not in (None, request.host_url.rstrip('/')):
                abort(403)
            if request.headers.get('Sec-Fetch-Site') == 'cross-site':
                abort(403)
            if request.content_type != 'application/json':
                abort(415)
            if not isinstance(request.get_json(), dict):
                abort(400)
            if not g.session or not hmac.compare_digest(request.headers.get('X-CSRF-Token', ''), g.session['csrf']):
                abort(403)

    @app.after_request
    def security(response):
        response.headers.update({
            'Cache-Control': 'no-store',
            'Pragma': 'no-cache',
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'Referrer-Policy': 'no-referrer',
            'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
            'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        })
        if cfg.get('https_proxy'):
            response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        if getattr(g, 'set_sid', None):
            response.set_cookie(COOKIE, g.set_sid, secure=bool(cfg.get('https_proxy')), httponly=True, samesite='Strict', path='/')
        if getattr(g, 'set_device', None):
            response.set_cookie(DEVICE_COOKIE, g.set_device, max_age=REMEMBER_SECONDS, secure=bool(cfg.get('https_proxy')), httponly=True, samesite='Strict', path='/')
        return response

    for code in (400, 401, 403, 404, 413, 415, 429, 500):
        app.register_error_handler(
            code,
            lambda e: (
                jsonify(error={
                    400: 'invalid_request',
                    401: 'login_required',
                    403: 'request_rejected',
                    404: 'not_found',
                    413: 'too_large',
                    415: 'json_required',
                    429: 'too_many_attempts',
                    500: 'internal_error',
                }[e.code]),
                e.code,
            ),
        )

    @app.get('/')
    def index():
        return render_template('index.html')

    @app.get('/api/session')
    def current():
        if not g.session:
            with db() as c:
                c.execute('BEGIN IMMEDIATE')
                allowed = limit(c, 'session:' + request.remote_addr, 120, 60)
            if not allowed:
                abort(429)
            new_session()
        with db() as c:
            configured = c.execute('SELECT 1 FROM owner').fetchone() is not None
            known = remembered(c)
            if g.session['kind'] == 'owner' and not known:
                remember(c)
                known = True
        return jsonify(authenticated=g.session['kind'] == 'owner', remembered=known, setup_required=not configured, csrf=g.session['csrf'])

    @app.post('/api/setup/start')
    def setup_start():
        attempt()
        body = request.get_json()
        with db() as c:
            if c.execute('SELECT 1 FROM owner').fetchone():
                abort(403)
        supplied = body.get('bootstrap', '')
        if not isinstance(supplied, str) or not hmac.compare_digest(hashlib.sha256(supplied.encode()).hexdigest(), cfg['bootstrap_hash']) or time.time() > cfg['bootstrap_expires']:
            abort(403)
        secret = base64.b32encode(secrets.token_bytes(20)).decode()
        csrf = new_session('setup', cipher.encrypt(secret.encode()).decode())
        return jsonify(csrf=csrf, qr='/api/setup/qr')

    @app.get('/api/setup/qr')
    def setup_qr():
        if not g.session or g.session['kind'] != 'setup':
            abort(403)
        import qrcode
        import qrcode.image.svg
        secret = cipher.decrypt(g.session['secret'].encode()).decode()
        uri = 'otpauth://totp/' + quote('EvgeniumVPN:admin') + '?secret=' + secret + '&issuer=EvgeniumVPN&algorithm=SHA1&digits=6&period=30'
        image = qrcode.make(uri, image_factory=qrcode.image.svg.SvgPathImage)
        output = io.BytesIO()
        image.save(output)
        return app.response_class(output.getvalue(), mimetype='image/svg+xml')

    @app.post('/api/setup/finish')
    def setup_finish():
        if not g.session or g.session['kind'] != 'setup':
            abort(403)
        attempt()
        body = request.get_json()
        password = body.get('password', '')
        if not isinstance(password, str) or not 14 <= len(password) <= 256:
            return jsonify(error='password_length'), 400
        secret = cipher.decrypt(g.session['secret'].encode()).decode()
        counter = match_totp(secret, body.get('code'))
        if counter is None:
            return jsonify(error='invalid_code'), 400
        digest = password_hash(password)
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT 1 FROM owner').fetchone():
                abort(403)
            c.execute('INSERT INTO owner VALUES(1,?,?,?,?)', ('admin', digest, cipher.encrypt(secret.encode()).decode(), counter))
            c.execute('DELETE FROM sessions')
            remember(c)
            audit(c, 'owner_initialized')
        csrf = new_session('owner')
        return jsonify(ok=True, csrf=csrf)

    @app.post('/api/login')
    def login():
        attempt()
        body = request.get_json()
        password = body.get('password', '')
        if not isinstance(password, str) or len(password) > 256:
            abort(400)
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            owner = c.execute('SELECT * FROM owner WHERE id=1').fetchone()
            valid = bool(owner) and (password_valid(password, owner['password']) if password else remembered(c))
            counter = match_totp(cipher.decrypt(owner['totp'].encode()).decode(), body.get('code'), owner['last_counter']) if valid else None
            if counter is not None:
                c.execute('UPDATE owner SET last_counter=? WHERE id=1', (counter,))
                remember(c)
                audit(c, 'login_success')
            else:
                audit(c, 'login_failed')
        if counter is None:
            return jsonify(error='invalid_credentials'), 401
        csrf = new_session('owner')
        return jsonify(ok=True, csrf=csrf)

    @app.post('/api/logout')
    def logout():
        with db() as c:
            c.execute('DELETE FROM sessions WHERE id=?', (g.sid_hash,))
            audit(c, 'logout')
        response = jsonify(ok=True)
        response.delete_cookie(COOKIE, path='/', secure=bool(cfg.get('https_proxy')), httponly=True, samesite='Strict')
        return response

    @app.post('/api/browser/forget')
    def forget_browser():
        with db() as c:
            c.execute('DELETE FROM trusted_browsers WHERE id=?', (browser_hash(),))
            c.execute('DELETE FROM sessions WHERE id=?', (g.sid_hash,))
            audit(c, 'browser_forgotten')
        response = jsonify(ok=True)
        for cookie in (COOKIE, DEVICE_COOKIE):
            response.delete_cookie(cookie, path='/', secure=bool(cfg.get('https_proxy')), httponly=True, samesite='Strict')
        return response

    def call(body, event=None):
        owner_required()
        try:
            result = broker_call(body)
        except (OSError, ValueError):
            return jsonify(error='broker_unavailable'), 503
        if not result.get('ok'):
            return jsonify(error=result.get('error', 'broker_unavailable')), 400
        if event:
            with db() as c:
                audit(c, event, body.get('id', result.get('data', {}).get('id', '')))
        return jsonify(result['data'])

    @app.get('/api/dashboard')
    def dashboard():
        owner_required()
        try:
            result = broker_call({'op': 'snapshot'})
        except (OSError, ValueError):
            return jsonify(error='broker_unavailable'), 503
        if not result.get('ok'):
            return jsonify(error=result.get('error', 'broker_unavailable')), 400
        data = dict(result['data'])
        if 'shaper_policy' not in data:
            active_devs = sum(len(a.get('devices') or []) for a in data.get('accounts', []))
            data['shaper_policy'] = read_shaper_policy(fallback_active=active_devs)
        return jsonify(data)

    @app.post('/api/accounts')
    def issue():
        return call({'op': 'issue', 'name': request.get_json().get('name')}, 'account_created')

    @app.post('/api/accounts/<account_id>/reveal')
    def reveal(account_id):
        return call({'op': 'reveal', 'id': account_id}, 'token_revealed')

    @app.post('/api/accounts/<account_id>/import')
    def import_token(account_id):
        return call({'op': 'import', 'id': account_id, 'token': request.get_json().get('token')}, 'legacy_token_imported')

    @app.post('/api/accounts/<account_id>/rename')
    def rename(account_id):
        return call({'op': 'rename', 'id': account_id, 'name': request.get_json().get('name')}, 'account_renamed')

    @app.post('/api/accounts/<account_id>/devices/<device_id>/rename')
    def rename_device(account_id, device_id):
        return call({'op': 'rename-device', 'id': account_id, 'device': device_id, 'name': request.get_json().get('name')}, 'device_renamed')

    @app.post('/api/accounts/<account_id>/devices/<device_id>/revoke')
    def revoke_device(account_id, device_id):
        owner_required()
        if request.get_json().get('confirm') is not True:
            return jsonify(error='confirmation_required'), 400
        return call({'op': 'revoke-device', 'id': account_id, 'device': device_id}, 'device_revoked')

    @app.post('/api/accounts/<account_id>/delete')
    def delete_account(account_id):
        return call({'op': 'delete', 'id': account_id}, 'account_deleted')

    @app.post('/api/limits/account/<account_id>')
    def limit_account(account_id):
        owner_required()
        body = request.get_json()
        dn = body.get('download_mbps')
        up = body.get('upload_mbps')
        unlimited = bool(body.get('unlimited') is True or body.get('mode') == 'unlimited')
        if body.get('clear') is True or (not unlimited and dn is None and up is None):
            return call({'op': 'clear-limit', 'id': account_id}, 'limit_cleared')
        payload = {'op': 'set-limit', 'id': account_id, 'download_mbps': dn, 'upload_mbps': up}
        if unlimited:
            payload['unlimited'] = True
        return call(payload, 'limit_updated')

    @app.post('/api/limits/device/<account_id>/<device_id>')
    def limit_device(account_id, device_id):
        owner_required()
        body = request.get_json()
        dn = body.get('download_mbps')
        up = body.get('upload_mbps')
        unlimited = bool(body.get('unlimited') is True or body.get('mode') == 'unlimited')
        if body.get('clear') is True or (not unlimited and dn is None and up is None):
            return call({'op': 'clear-limit', 'id': account_id, 'device': device_id}, 'limit_cleared')
        payload = {'op': 'set-limit', 'id': account_id, 'device': device_id, 'download_mbps': dn, 'upload_mbps': up}
        if unlimited:
            payload['unlimited'] = True
        return call(payload, 'limit_updated')

    @app.post('/api/billing/<account_id>/access')
    def billing_access(account_id):
        body = request.get_json()
        return call({'op': 'billing-toggle-access', 'id': account_id, 'enabled': body.get('enabled')}, 'billing_access_updated')

    @app.post('/api/billing/<account_id>/tariff')
    def billing_tariff(account_id):
        body = request.get_json()
        return call({'op': 'billing-set-tariff', 'id': account_id, 'tariff': body.get('tariff')}, 'billing_tariff_updated')

    @app.post('/api/billing/<account_id>/start-standard')
    def billing_start_standard(account_id):
        return call({'op': 'billing-start-standard', 'id': account_id}, 'billing_standard_started')

    @app.post('/api/billing/<account_id>/mark-paid')
    def billing_mark_paid(account_id):
        return call({'op': 'billing-mark-paid', 'id': account_id}, 'billing_payment_confirmed')

    @app.post('/api/billing/<account_id>/calendar/toggle')
    def billing_calendar_toggle(account_id):
        body = request.get_json()
        return call(
            {'op': 'billing-calendar-toggle', 'id': account_id, 'date': body.get('date'), 'state': body.get('state')},
            'billing_calendar_updated',
        )

    @app.post('/api/billing/<account_id>/calendar/add-days')
    def billing_calendar_add_days(account_id):
        body = request.get_json()
        return call({'op': 'billing-calendar-add-days', 'id': account_id, 'days': body.get('days', 1)}, 'billing_calendar_updated')

    @app.post('/api/billing/<account_id>/calendar/add-month')
    def billing_calendar_add_month(account_id):
        return call({'op': 'billing-calendar-add-month', 'id': account_id}, 'billing_calendar_updated')

    @app.get('/api/billing/<account_id>/calendar')
    def billing_calendar(account_id):
        return call({'op': 'billing-calendar', 'id': account_id, 'month': request.args.get('month', '')})

    @app.get('/api/analytics/overview')
    def analytics_overview():
        owner_required()
        window = _valid_window(request.args.get('window', '15m'))
        now_ts = int(time.time())
        servers = read_telemetry(
            lambda s: s.query_servers(window=window, now=now_ts),
            {'window': window, 'sampled_at': now_ts, 'nodes': {}, 'link': None, 'series': {'servers': {'hsvds': [], 'estonia': []}, 'link': []}},
        )
        clients = read_telemetry(
            lambda s: s.query_clients(window=window, now=now_ts),
            {'window': window, 'sampled_at': now_ts, 'devices': {}},
        )
        incidents = read_telemetry(
            lambda s: s.query_incidents(window='24h', now=now_ts),
            {'window': '24h', 'sampled_at': now_ts, 'kpis': {'availability_pct': 100.0, 'mtbf_s': 86400, 'total': 0, 'open': 0, 'crit': 0, 'warn': 0, 'info': 0, 'by_component': {}}, 'histogram': [], 'items': []},
        )
        shaper_policy = read_shaper_policy(fallback_active=len(clients['devices']))
        total_dl_mbps = round(sum(d.get('download_mbps', 0.0) for d in clients['devices'].values()), 3)
        total_ul_mbps = round(sum(d.get('upload_mbps', 0.0) for d in clients['devices'].values()), 3)
        return jsonify(assert_zero_destination_record({
            'window': window,
            'sampled_at': now_ts,
            'privacy_mode': 'zero_destination',
            'total_download_mbps': total_dl_mbps,
            'total_upload_mbps': total_ul_mbps,
            'shaper_policy': shaper_policy,
            'servers': servers,
            'availability_24h': incidents['kpis'],
        }))

    @app.get('/api/analytics/clients')
    def analytics_clients():
        owner_required()
        window = _valid_window(request.args.get('window', '15m'))
        now_ts = int(time.time())
        data = read_telemetry(
            lambda s: s.query_clients(window=window, now=now_ts),
            {'window': window, 'sampled_at': now_ts, 'devices': {}},
        )
        data = dict(data)
        data['shaper_policy'] = read_shaper_policy(fallback_active=len(data.get('devices', {})))
        return jsonify(assert_zero_destination_record(data))

    @app.get('/api/analytics/servers')
    def analytics_servers():
        owner_required()
        window = _valid_window(request.args.get('window', '15m'))
        now_ts = int(time.time())
        data = read_telemetry(
            lambda s: s.query_servers(window=window, now=now_ts),
            {'window': window, 'sampled_at': now_ts, 'nodes': {}, 'link': None, 'series': {'servers': {'hsvds': [], 'estonia': []}, 'link': []}},
        )
        data = dict(data)
        data['shaper_policy'] = read_shaper_policy()
        return jsonify(assert_zero_destination_record(data))

    @app.get('/api/analytics/incidents')
    def analytics_incidents():
        owner_required()
        window = _valid_window(request.args.get('window', '24h'))
        severity = request.args.get('severity', 'all')
        if severity not in ('all', 'info', 'warn', 'crit'):
            severity = 'all'
        component = re.sub(r'[^a-z0-9_-]', '', request.args.get('component', 'all').lower())[:24] or 'all'
        node = request.args.get('node', 'all')
        if node not in ('all', 'hsvds', 'estonia', 'interserver'):
            node = 'all'
        now_ts = int(time.time())
        data = read_telemetry(
            lambda s: s.query_incidents(window=window, severity=severity, component=component, node=node, now=now_ts),
            {'window': window, 'sampled_at': now_ts, 'kpis': {'availability_pct': 100.0, 'mtbf_s': 86400, 'total': 0, 'open': 0, 'crit': 0, 'warn': 0, 'info': 0, 'by_component': {}}, 'histogram': [], 'items': []},
        )
        return jsonify(data)

    @app.get('/api/audit')
    def activity():
        owner_required()
        with db() as c:
            rows = [dict(r) for r in c.execute('SELECT ts,event,subject FROM audit ORDER BY id DESC LIMIT 50')]
        return jsonify(items=rows)

    return app
