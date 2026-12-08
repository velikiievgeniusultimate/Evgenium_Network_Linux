"""One in-memory, foreground support lease per enrolled client. Local RPC only."""
import asyncio
import base64
import binascii
import contextlib
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import struct
import time

RUNTIME = Path('/run/evgenium-live')
CONFIG = Path('/etc/evgenium-live')
BINARY = '/opt/evgenium-live/uptermd'
SLOTS = 4
LIFETIME = 1800
HEARTBEAT = 45
SSH_BASE = 19360
WS_BASE = 19370


def public_key(value):
    if not isinstance(value, str) or not re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/]{68}', value):
        raise ValueError('key')
    try:
        wire = base64.b64decode(value.split()[1], validate=True)
    except binascii.Error:
        raise ValueError('key') from None
    if len(wire) != 51 or wire[:19] != b'\0\0\0\x0bssh-ed25519\0\0\0\x20' or not any(wire[19:]):
        raise ValueError('key')
    return value


class Broker:
    def __init__(self):
        self.cases = {}
        self.lock = asyncio.Lock()

    async def close(self, case):
        proc = case['process']
        if proc and proc.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), 2)
            except asyncio.TimeoutError:
                with contextlib.suppress(ProcessLookupError):
                    proc.kill()
                await proc.wait()
        (RUNTIME / (case['id'] + '.pub')).unlink(missing_ok=True)
        self.cases.pop(case['id'], None)
        self.publish()

    def publish(self):
        # Only the owner on HSVDS may read this. No bearer secrets or account tokens.
        visible = [{k: c[k] for k in ('id', 'platform', 'slot', 'session', 'sample', 'seen')}
                   for c in self.cases.values()]
        path = RUNTIME / 'active.tmp'
        path.write_text(json.dumps(visible))
        path.replace(RUNTIME / 'active.json')

    async def expire(self):
        for case in list(self.cases.values()):
            now = time.monotonic()
            if now >= case['end'] or now >= case['pulse'] or (case['process'] and case['process'].returncode is not None):
                await self.close(case)

    async def handle(self, body):
        async with self.lock:
            await self.expire()
            if body.get('op') == 'open':
                device = body['device']
                platform = body['platform']
                if not re.fullmatch('[a-f0-9]{32}', device) or platform not in ('linux', 'windows', 'android'):
                    raise ValueError('device')
                key = None if platform == 'android' else public_key(body['key'])
                if any(c['device'] == device for c in self.cases.values()):
                    return {'error': 'busy'}
                occupied = {c['slot'] for c in self.cases.values()}
                slot = next((i for i in range(SLOTS) if i not in occupied), None)
                if slot is None:
                    return {'error': 'busy'}
                case_id = secrets.token_hex(8)
                secret = secrets.token_urlsafe(32)
                now = time.monotonic()
                case = dict(id=case_id, device=device, secret=secret, wire=secrets.token_urlsafe(32), channels=0, platform=platform, slot=slot,
                            session='', sample={}, seen=int(time.time()), end=now+LIFETIME,
                            pulse=now+HEARTBEAT, process=None)
                result = dict(id=case_id, secret=secret, ttl=LIFETIME, slot=slot)
                if key:
                    auth = RUNTIME / (case_id + '.pub')
                    relay_key = public_key(' '.join((CONFIG/'relay.pub').read_text().split()[:2]))
                    operator_key = public_key(' '.join((CONFIG/'operator.pub').read_text().split()[:2]))
                    auth.write_text(key + '\n')
                    addr = '127.0.0.1:' + str(SSH_BASE+slot)
                    try:
                        case['process'] = await asyncio.create_subprocess_exec(
                            BINARY, '--private-key', str(CONFIG/'relay'), '--authorized-keys', str(auth),
                            '--ssh-addr', addr, '--node-addr', addr,
                            '--ws-addr', '127.0.0.1:'+str(WS_BASE+slot),
                            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL,
                            stderr=asyncio.subprocess.DEVNULL)
                        for _ in range(50):
                            await asyncio.sleep(.04)
                            if case['process'].returncode is not None:
                                raise OSError('relay exited')
                            try:
                                _, w = await asyncio.open_connection('127.0.0.1', WS_BASE+slot)
                            except OSError:
                                continue
                            w.close()
                            await w.wait_closed()
                            break
                        else:
                            raise OSError('relay startup')
                    except BaseException:
                        await self.close(case)
                        raise
                    result.update(relay=relay_key, operator=operator_key, wire=case['wire'])
                self.cases[case_id] = case
                self.publish()
                return result
            case = self.cases.get(body.get('id'))
            if not case or not secrets.compare_digest(case['secret'], str(body.get('secret', ''))):
                return {'error': 'closed'}
            if body.get('op') == 'close':
                await self.close(case)
                return {'closed': True}
            if body.get('op') != 'pulse':
                raise ValueError('operation')
            session = body.get('session', '')
            if not isinstance(session, str) or not re.fullmatch('[A-Za-z0-9]{0,64}', session):
                raise ValueError('session')
            if case['session'] and session and case['session'] != session:
                raise ValueError('different session')
            sample = body.get('sample', {})
            keys = {'running','verified','diagnosing','network','route','mtu','dns_servers','validated','rx','tx'}
            if not isinstance(sample, dict) or set(sample)-keys:
                raise ValueError('snapshot')
            for k, v in sample.items():
                if k == 'network':
                    if v not in ('wifi','cellular','other','unknown'): raise ValueError('network')
                elif k == 'route':
                    if v not in ('none','ru-udp','ee-tls','ee-evgt','ee-evgt-ru'): raise ValueError('route')
                elif k in ('mtu','dns_servers'):
                    if type(v) is not int or not 0 <= v <= (65535 if k=='mtu' else 64): raise ValueError('link')
                elif k in ('rx','tx'):
                    if type(v) is not int or not 0 <= v < 2**63: raise ValueError('counter')
                elif type(v) is not bool: raise ValueError('state')
            case.update(session=session or case['session'], sample=sample, seen=int(time.time()),
                        pulse=time.monotonic()+HEARTBEAT)
            self.publish()
            return {'active': True}

    async def websocket(self, reader, writer):
        case = upstream = None
        tasks = []
        try:
            head = (await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 4)).decode('ascii')
            lines = head.split('\r\n')
            match = re.fullmatch(r'GET /api/live/ws/([A-Za-z0-9_-]{43}) HTTP/1\.1', lines[0])
            headers = {}
            for line in lines[1:]:
                if not line: continue
                key, value = line.split(':', 1)
                key = key.lower()
                if key in headers: raise ValueError('duplicate')
                headers[key] = value.strip()
            key = headers.get('sec-websocket-key','')
            if not (match and headers.get('upgrade','').lower() == 'websocket'
                    and headers.get('upterm-client-version') == 'SSH-2.0-upterm-host-client'
                    and headers.get('sec-websocket-version') == '13' and re.fullmatch(r'[A-Za-z0-9+/]{22}==',key)):
                raise ValueError('upgrade')
            candidate = next((v for v in self.cases.values() if secrets.compare_digest(v['wire'],match[1])), None)
            now = time.monotonic()
            if not candidate or not candidate['process'] or candidate['channels'] >= 2 or now >= min(candidate['end'],candidate['pulse']):
                raise ValueError('closed')
            case = candidate
            case['channels'] += 1
            incoming,upstream = await asyncio.wait_for(asyncio.open_connection('127.0.0.1',WS_BASE+case['slot']),2)
            # Fixed upstream, host-registration role only. Never relay visitor-supplied headers or routing.
            upstream.write(('GET / HTTP/1.1\r\nHost: localhost\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n'
                            'Upterm-Client-Version: SSH-2.0-upterm-host-client\r\nAuthorization: Basic Og==\r\n'
                            'Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: '+key+'\r\n\r\n').encode())
            await upstream.drain()
            async def copy(source,dest):
                while block := await source.read(32768):
                    dest.write(block)
                    await dest.drain()
            tasks = [asyncio.create_task(copy(reader,upstream)), asyncio.create_task(copy(incoming,writer))]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except (ValueError,OSError,asyncio.TimeoutError,asyncio.IncompleteReadError,asyncio.LimitOverrunError):
            if upstream is None:
                writer.write(b'HTTP/1.1 404 Not Found\r\nConnection: close\r\nContent-Length: 0\r\n\r\n')
        finally:
            for task in tasks: task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
            if upstream: upstream.close()
            if case: case['channels'] -= 1
            writer.close()

    async def rpc(self, reader, writer):
        try:
            raw = await asyncio.wait_for(reader.readline(), 3)
            body = json.loads(raw)
            if isinstance(body,dict) and body.get('op') == 'operator-close':
                peer = writer.get_extra_info('socket').getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12)
                if struct.unpack('3i',peer)[1] != 0:
                    raise ValueError('owner')
                async with self.lock:
                    case = self.cases.get(body.get('id'))
                    if case: await self.close(case)
                    result = {'closed':bool(case)}
            else:
                result = await self.handle(body)
        except (ValueError, KeyError, TypeError, TimeoutError, OSError):
            result = {'error':'invalid'}
        try:
            writer.write(json.dumps(result).encode()+b'\n')
            await writer.drain()
        finally:
            writer.close()


async def serve():
    broker = Broker()
    broker.publish()
    path = RUNTIME/'control.sock'
    path.unlink(missing_ok=True)
    listener = await asyncio.start_unix_server(broker.rpc, path, limit=4096)
    path.chmod(0o660)
    websocket = await asyncio.start_server(broker.websocket, '127.0.0.1', 19350, limit=8192)
    stop = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)
    try:
        async with listener, websocket:
            while not stop.is_set():
                async with broker.lock:
                    await broker.expire()
                with contextlib.suppress(asyncio.TimeoutError):
                    await asyncio.wait_for(stop.wait(), 1)
    finally:
        async with broker.lock:
            for case in list(broker.cases.values()):
                await broker.close(case)


if __name__ == '__main__':
    asyncio.run(serve())
