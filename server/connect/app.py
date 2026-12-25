"""Public device enrollment. No owner credentials or client private keys are read here."""
from contextlib import contextmanager
import base64
import hashlib
import hmac
import http.client
import ssl
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import time

from flask import Flask, abort, g, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

COOKIE = '__Host-evg_connect'
TOKEN = re.compile(r'EVN1-[A-Za-z0-9_-]{43}\Z')
DEVICE = re.compile(r'[a-f0-9]{32}\Z')


def rpc(path, body):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(20)
        sock.connect(path)
        sock.sendall(json.dumps(body, ensure_ascii=False).encode() + b'\n')
        with sock.makefile('rb') as reader:
            raw = reader.readline(16385)
    if len(raw) > 16384 or not raw.endswith(b'\n'):
        raise OSError('invalid_backend_response')
    return json.loads(raw)


def valid_key(value):
    if not isinstance(value, str):
        return False
    try:
        raw = base64.b64decode(value, validate=True)
        return len(raw) == 32 and raw != bytes(32) and base64.b64encode(raw).decode() == value
    except (ValueError, TypeError):
        return False


def safe_profile(result, device, endpoint):
    """Whitelist fields and validate all values that the browser puts in a .conf."""
    p = result.get('profile')
    if not isinstance(p, dict) or p.get('schema') != 1 or p.get('device') != device:
        raise ValueError('invalid_profile')
    if not valid_key(p.get('public_key')) or p.get('endpoint') != endpoint:
        raise ValueError('invalid_profile')
    address = ipaddress.ip_interface(p['address'])
    if address.version != 4 or address.network.prefixlen != 32:
        raise ValueError('invalid_profile')
    dns = p.get('dns')
    if not isinstance(dns, list) or not 1 <= len(dns) <= 3:
        raise ValueError('invalid_profile')
    dns = [str(ipaddress.ip_address(v)) for v in dns]
    if p.get('allowed_ips') != ['0.0.0.0/0', '::/0'] or not isinstance(p.get('mtu'), int) or not 1280 <= p['mtu'] <= 1420:
        raise ValueError('invalid_profile')
    name = p.get('device_name')
    if not isinstance(name, str) or not 1 <= len(name) <= 64 or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError('invalid_profile')
    return dict(schema=1, device=device, account=str(p.get('account', ''))[:64],
                device_name=name, device_number=p.get('device_number'), public_key=p['public_key'],
                endpoint=endpoint, address=str(address),
                addresses=[str(address), 'fd78:6576:6765::' + format(int(address.ip) & 0xffff, 'x') + '/128'],
                dns=dns, mtu=p['mtu'],
                allowed_ips=['0.0.0.0/0', '::/0'])


_DATE_RE = re.compile(r'\d{4}-\d{2}-\d{2}\Z')
_VALID_TARIFFS = {'infinite', 'custom', 'standard'}
_VALID_STATUSES = {
    'active_infinite', 'active_custom', 'active_paid', 'grace_unpaid',
    'suspended_calendar', 'suspended_unpaid', 'disabled_by_admin',
}
_VALID_DAY_STATES = {'paid', 'grace', 'off', 'infinite'}


def safe_billing(raw):
    """Whitelist and validate billing payload returned to client apps."""
    if not isinstance(raw, dict) or raw.get('schema') != 1:
        raise ValueError('invalid_billing')
    if raw.get('timezone') != 'Europe/Moscow':
        raise ValueError('invalid_billing')
    today = raw.get('today')
    if not isinstance(today, str) or not _DATE_RE.fullmatch(today):
        raise ValueError('invalid_billing')
    tariff = raw.get('tariff')
    tariff_label = raw.get('tariff_label')
    status = raw.get('status')
    if tariff not in _VALID_TARIFFS or status not in _VALID_STATUSES:
        raise ValueError('invalid_billing')
    if not isinstance(tariff_label, str) or not 1 <= len(tariff_label) <= 40 or any(ord(c) < 32 for c in tariff_label):
        raise ValueError('invalid_billing')
    for flag in ('access_enabled', 'vpn_allowed', 'in_grace', 'unpaid_notice'):
        if not isinstance(raw.get(flag), bool):
            raise ValueError('invalid_billing')
    unpaid_text = raw.get('unpaid_text', '')
    if not isinstance(unpaid_text, str) or len(unpaid_text) > 120 or any(ord(c) < 32 for c in unpaid_text):
        raise ValueError('invalid_billing')
    remaining_days = raw.get('remaining_days')
    if remaining_days is not None and (type(remaining_days) is not int or not 0 <= remaining_days <= 36500):
        raise ValueError('invalid_billing')
    opt_dates = {}
    for key in ('paid_until', 'grace_until', 'next_payment_date'):
        val = raw.get(key)
        if val is not None and (not isinstance(val, str) or not _DATE_RE.fullmatch(val)):
            raise ValueError('invalid_billing')
        opt_dates[key] = val
    cal = raw.get('calendar')
    if not isinstance(cal, dict) or type(cal.get('year')) is not int or type(cal.get('month')) is not int:
        raise ValueError('invalid_billing')
    if not (2020 <= cal['year'] <= 2100 and 1 <= cal['month'] <= 12):
        raise ValueError('invalid_billing')
    days_raw = cal.get('days')
    if not isinstance(days_raw, list) or not 28 <= len(days_raw) <= 31:
        raise ValueError('invalid_billing')
    days_clean = []
    for item in days_raw:
        if not isinstance(item, dict):
            raise ValueError('invalid_billing')
        d_str = item.get('date')
        d_state = item.get('state')
        if not isinstance(d_str, str) or not _DATE_RE.fullmatch(d_str) or d_state not in _VALID_DAY_STATES:
            raise ValueError('invalid_billing')
        days_clean.append({'date': d_str, 'state': d_state})
    return {
        'schema': 1,
        'timezone': 'Europe/Moscow',
        'today': today,
        'tariff': tariff,
        'tariff_label': tariff_label,
        'access_enabled': raw['access_enabled'],
        'vpn_allowed': raw['vpn_allowed'],
        'status': status,
        'in_grace': raw['in_grace'],
        'unpaid_notice': raw['unpaid_notice'],
        'unpaid_text': unpaid_text,
        'remaining_days': remaining_days,
        **opt_dates,
        'calendar': {
            'year': cal['year'],
            'month': cal['month'],
            'days': days_clean,
        },
    }


def ikev2_request(action, body):
    """Reuse the pinned, token-authenticated service on this host. Never expose the admin socket."""
    if action not in ('enroll', 'device'):
        raise ValueError('action')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cafile='/etc/evgenium-connect/ikev2-ca.pem')
    conn = http.client.HTTPSConnection('195.209.211.163', 8443, timeout=7, context=ctx)
    try:
        conn.request('POST', '/' + action, json.dumps(body, separators=(',', ':')).encode(),
                     {'Content-Type': 'application/json', 'Connection': 'close'})
        response = conn.getresponse()
        if response.status in (401, 403):
            raise PermissionError('denied')
        if response.status != 200:
            raise OSError('issuer')
        raw = response.read(20001)
        if len(raw) > 20000:
            raise ValueError('size')
        return json.loads(raw)
    finally:
        conn.close()


def ikev2_reply(action, result):
    if not isinstance(result, dict) or result.get('ok') is not True:
        raise ValueError('issuer')
    if action == 'device':
        d = result['device']
        if not isinstance(d['name'], str) or type(d['number']) is not int:
            raise ValueError('device')
        return dict(ok=True, device=dict(name=d['name'], number=d['number']))
    profile = result['profile']
    if (profile['schema'] != 1 or profile['server'] != '195.209.211.163'
            or not re.fullmatch('device-[0-9a-f]{24}', profile['identity'])
            or not re.fullmatch('[0-9a-f]{24}', profile['account'])
            or not isinstance(profile['device_name'], str) or type(profile['device_number']) is not int
            or any(not re.fullmatch(r'-----BEGIN CERTIFICATE-----[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----\s*',
                                    profile[field]) for field in ('certificate', 'ca'))):
        raise ValueError('profile')
    return dict(ok=True, profile={k: profile[k] for k in (
        'schema', 'server', 'identity', 'account', 'device_name', 'device_number', 'certificate', 'ca')})


def create_app(config=None, issuer_call=None):
    cfg = config or json.loads(Path(os.environ.get('EVG_CONNECT_CONFIG', '/etc/evgenium-connect/config.json')).read_text())
    app = Flask(__name__, root_path=str(Path(__file__).resolve().parent))
    app.config.update(MAX_CONTENT_LENGTH=192*1024, MAX_FORM_PARTS=2)
    # Gunicorn must bind to loopback only; nginx overwrites these two headers.
    if cfg.get('https_proxy', True):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    state = Path(cfg['state_dir'])
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    database = state / 'connect.sqlite3'
    issuer_call = issuer_call or (lambda body: rpc(cfg.get('issuer_socket', '/run/evgenium-wireguard/enroll.sock'), body))

    @contextmanager
    def db():
        connection = sqlite3.connect(database, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute('PRAGMA busy_timeout=10000')
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, csrf TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(bucket TEXT PRIMARY KEY, start INTEGER NOT NULL, count INTEGER NOT NULL);
        ''')
    database.chmod(0o600)

    def limited(kind, maximum, period, global_maximum):
        now = int(time.time())
        identity = hashlib.sha256((request.remote_addr or 'unknown').encode()).hexdigest()
        allowed = True
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('DELETE FROM attempts WHERE start < ?', (now - 86400,))
            for bucket, cap in ((kind + ':' + identity, maximum), (kind + ':global', global_maximum)):
                row = c.execute('SELECT start,count FROM attempts WHERE bucket=?', (bucket,)).fetchone()
                if row and row['start'] > now - period:
                    if row['count'] >= cap:
                        allowed = False
                    else:
                        c.execute('UPDATE attempts SET count=count+1 WHERE bucket=?', (bucket,))
                else:
                    c.execute('INSERT OR REPLACE INTO attempts VALUES(?,?,1)', (bucket, now))
        if not allowed:
            abort(429)

    @app.before_request
    def guard():
        if request.path != '/api/report' and request.content_length and request.content_length > 2048:
            abort(413)
        g.set_cookie = None
        g.session = None
        if request.host not in cfg.get('allowed_hosts', ['connect.velikiievgenius.com']) or not request.is_secure or request.query_string:
            abort(400)
        if request.method not in ('GET', 'HEAD', 'POST'):
            abort(405)
        sid = request.cookies.get(COOKIE, '')
        if re.fullmatch('[A-Za-z0-9_-]{43}', sid):
            with db() as c:
                row = c.execute('SELECT csrf,expires FROM sessions WHERE id=?', (hashlib.sha256(sid.encode()).hexdigest(),)).fetchone()
                if row and row['expires'] > int(time.time()):
                    g.session = dict(row)
        if request.method == 'POST':
            if request.headers.get('Origin') not in (None, request.host_url.rstrip('/')) or request.headers.get('Sec-Fetch-Site') == 'cross-site':
                abort(403)
            if request.mimetype != 'application/json':
                abort(415)
            csrf = request.headers.get('X-CSRF-Token', '')
            if not re.fullmatch('[A-Za-z0-9_-]{43}', csrf) or not g.session or not hmac.compare_digest(csrf, g.session['csrf']):
                abort(403)

    @app.after_request
    def security(response):
        response.headers.update({
            'Cache-Control': 'no-store', 'Pragma': 'no-cache', 'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer',
            'Strict-Transport-Security': 'max-age=31536000',
            'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
            'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
        })
        if getattr(g, 'set_cookie', None):
            response.set_cookie(COOKIE, g.set_cookie, max_age=7200, secure=True, httponly=True, samesite='Strict', path='/')
        if response.status_code == 429:
            response.headers['Retry-After'] = '900'
        return response

    errors = {400: 'invalid_request', 401: 'token_invalid', 403: 'request_rejected', 404: 'not_found',
              405: 'method_not_allowed', 409: 'device_conflict', 413: 'too_large', 415: 'json_required',
              429: 'too_many_attempts', 500: 'internal_error', 503: 'enrollment_unavailable'}
    for code in errors:
        app.register_error_handler(code, lambda e: (jsonify(error=errors[e.code]), e.code))

    @app.get('/')
    def index():
        return render_template('index.html')

    @app.get('/api/session')
    def session():
        if not g.session:
            limited('session', cfg.get('session_limit', 40), 900, cfg.get('session_global_limit', 1000))
            sid = secrets.token_urlsafe(32)
            csrf = secrets.token_urlsafe(32)
            now = int(time.time())
            with db() as c:
                c.execute('DELETE FROM sessions WHERE expires <= ?', (now,))
                c.execute('INSERT INTO sessions VALUES(?,?,?)', (hashlib.sha256(sid.encode()).hexdigest(), csrf, now + 7200))
            g.set_cookie = sid
            return jsonify(csrf=csrf)
        return jsonify(csrf=g.session['csrf'])

    @app.post('/api/ikev2/enroll', defaults={'action': 'enroll'})
    @app.post('/api/ikev2/device', defaults={'action': 'device'})
    def android_ikev2(action):
        limited('ikev2-' + action, 30, 900, 300)
        body = request.get_json(silent=True)
        field = 'csr' if action == 'enroll' else 'name'
        if (not isinstance(body, dict) or set(body) != {'token', 'device', field}
                or not isinstance(body['token'], str) or not TOKEN.fullmatch(body['token'])
                or not isinstance(body['device'], str) or not DEVICE.fullmatch(body['device'])
                or not isinstance(body[field], str)):
            abort(400)
        if action == 'enroll':
            if not re.fullmatch(r'-----BEGIN CERTIFICATE REQUEST-----[A-Za-z0-9+/=\r\n]{100,1900}'
                                r'-----END CERTIFICATE REQUEST-----\s*', body['csr']):
                abort(400)
        elif not 1 <= len(body['name'].strip()) <= 64 or not body['name'].isprintable():
            abort(400)
        try:
            return jsonify(ikev2_reply(action, ikev2_request(action, body)))
        except PermissionError:
            abort(403)
        except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
            abort(503)

    @app.post('/api/enroll')
    def enroll():
        limited('enroll', cfg.get('enroll_limit', 30), 900, cfg.get('enroll_global_limit', 300))
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) - {'token', 'device', 'name', 'public_key'}:
            abort(400)
        token, device, key, name = body.get('token'), body.get('device'), body.get('public_key'), body.get('name', '')
        if not isinstance(token, str) or not TOKEN.fullmatch(token) or not isinstance(device, str) or not DEVICE.fullmatch(device) or not valid_key(key):
            abort(400)
        if not isinstance(name, str) or len(name) > 64 or any(ord(c) < 32 or ord(c) == 127 for c in name):
            abort(400)
        try:
            result = issuer_call(dict(operation='wireguard-enroll', token=token, device=device, name=name.strip(), public_key=key))
        except (OSError, ValueError, TypeError):
            abort(503)
        if not isinstance(result, dict):
            abort(503)
        if not result.get('ok'):
            error = result.get('error')
            if error in ('billing_disabled', 'access_disabled'):
                return jsonify(error='billing_disabled'), 403
            if error in ('token_invalid', 'invalid_token', 'invalid_token_or_device', 'unauthorized', 'token_disabled', 'account_disabled'):
                abort(401)
            if error in ('device_conflict', 'public_key_conflict'):
                abort(409)
            if error in ('too_many_attempts', 'rate_limited'):
                abort(429)
            abort(503)
        try:
            profile = safe_profile(result, device, cfg.get('endpoint', '195.209.211.163:51820'))
        except (ValueError, TypeError, KeyError):
            abort(503)
        payload = {'ok': True, 'profile': profile}
        if 'billing' in result and result['billing'] is not None:
            try:
                payload['billing'] = safe_billing(result['billing'])
            except (ValueError, TypeError, KeyError):
                abort(503)
        return jsonify(payload)

    @app.post('/api/billing')
    @app.post('/api/billing/status')
    def billing_status():
        limited('billing', cfg.get('billing_limit', 60), 900, cfg.get('billing_global_limit', 600))
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) != {'token', 'device'}:
            abort(400)
        token, device = body.get('token'), body.get('device')
        if not isinstance(token, str) or not TOKEN.fullmatch(token) or not isinstance(device, str) or not DEVICE.fullmatch(device):
            abort(400)
        try:
            result = issuer_call(dict(operation='billing-status', token=token, device=device))
        except (OSError, ValueError, TypeError):
            abort(503)
        if not isinstance(result, dict):
            abort(503)
        if not result.get('ok'):
            error = result.get('error')
            if error in ('token_invalid', 'invalid_token', 'invalid_token_or_device', 'unauthorized', 'token_disabled', 'account_disabled', 'device_disabled'):
                abort(401)
            if error in ('too_many_attempts', 'rate_limited'):
                abort(429)
            abort(503)
        try:
            b = safe_billing(result.get('billing'))
        except (ValueError, TypeError, KeyError):
            abort(503)
        return jsonify(ok=True, billing=b)

    @app.post('/api/report')
    def report():
        try:
            from windows_reports import clean_windows
        except ModuleNotFoundError:
            from server.connect.windows_reports import clean_windows
        limited('report', 12, 3600, 200)
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) != {'token', 'device', 'public_key', 'report'}:
            abort(400)
        token, device, key = body['token'], body['device'], body['public_key']
        if not isinstance(token, str) or not TOKEN.fullmatch(token) or not isinstance(device, str) or not DEVICE.fullmatch(device) or not valid_key(key):
            abort(400)
        try:
            clean = clean_windows(body['report'])
        except (ValueError, TypeError, KeyError, OverflowError):
            abort(400)
        try:
            # The existing restricted issuer authenticates the same token/device
            # key; empty name preserves its server-assigned device name.
            reply = issuer_call(dict(operation='wireguard-enroll', token=token, device=device, public_key=key, name=''))
        except (OSError, ValueError, TypeError):
            abort(503)
        if not isinstance(reply, dict) or not reply.get('ok'):
            abort(401)
        try:
            profile = safe_profile(reply, device, cfg.get('endpoint', '195.209.211.163:51820'))
        except (ValueError, TypeError, KeyError):
            abort(503)
        directory = state / 'reports'
        directory.mkdir(mode=0o700, exist_ok=True)
        now = int(time.time())
        files = list(directory.glob('windows-????????????????????????????????.json'))
        for old in files:
            if old.stat().st_mtime < now - 7*86400:
                old.unlink()
        if sum(p.stat().st_size for p in directory.glob('windows-*.json')) > 64*1024*1024:
            abort(507)
        document = dict(received=now, account=profile['account'], device=device, report=clean)
        destination = directory / ('windows-' + clean['report_id'] + '.json')
        try:
            fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            try:
                existing = json.loads(destination.read_text())
            except (OSError, ValueError):
                abort(503)
            if existing.get('account') != profile['account'] or existing.get('device') != device or existing.get('report') != clean:
                abort(409)
            return jsonify(ok=True, report_id=clean['report_id'])
        with os.fdopen(fd, 'w') as output:
            json.dump(document, output, ensure_ascii=False, separators=(',', ':'))
        return jsonify(ok=True, report_id=clean['report_id'])

    try:
        from live_api import register
    except ModuleNotFoundError:
        from server.connect.live_api import register
    register(app, issuer_call, lambda body: rpc('/run/evgenium-live/control.sock', body), limited)
    return app
