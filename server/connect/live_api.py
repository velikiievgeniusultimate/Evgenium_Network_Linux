"""Public ticket operations. Operator admission stays on the HSVDS SSH side."""
import re
from flask import abort, jsonify, request


def register(app, issuer, broker, limited):
    @app.post('/api/live/<action>')
    def live(action):
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            abort(400)
        if action == 'open':
            limited('live-open', 12, 600, 160)
            if set(body) != {'token','device','platform','key','consent'} or body['consent'] is not True:
                abort(400)
            if not isinstance(body['token'],str) or not re.fullmatch(r'EVN1-[A-Za-z0-9_-]{43}',body['token']):
                abort(400)
            if not isinstance(body['device'],str) or not re.fullmatch('[a-f0-9]{32}',body['device']):
                abort(400)
            try:
                authorized = issuer(dict(operation='port-authorize', token=body['token'],device=body['device']))
            except (OSError,ValueError):
                abort(503)
            if authorized.get('ok') is not True:
                abort(401)
            data = {k: body[k] for k in ('device','platform','key')}
        elif action in ('pulse','close'):
            allowed = {'id','secret'} | ({'session','sample'} if action == 'pulse' else set())
            if set(body)-allowed or any(not isinstance(body.get(k),str) or not re.fullmatch(pattern,body[k])
                for k,pattern in (('id','[0-9a-f]{16}'),('secret','[A-Za-z0-9_-]{43}'))):
                abort(400)
            data = body
        else:
            abort(404)
        try:
            result = broker(dict(data, op=action))
        except (OSError,ValueError):
            abort(503)
        if 'error' in result:
            abort({'closed':404,'busy':409,'invalid':400}.get(result['error'],503))
        return jsonify(result)
