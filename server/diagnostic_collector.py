#!/usr/bin/env python3
"""Private mTLS collector: bounded pseudonymous reports; no HTTP access logging."""
import calendar
import hashlib
import http.server
import ipaddress
import json
import os
from pathlib import Path
import re
import ssl
import threading
import time
import urllib.parse
import socket
import argparse

LOG = Path('/var/log/evgenium-experimental')
LOCK = threading.Lock()
SUPPORT_LIMITS = {}  # certificate fingerprint -> (hour, accepted report IDs)
MAX_SIZE = 32 * 1024 * 1024
MAX_AGE = 7 * 86400
RU_DOMAINS = ('yandex.ru', 'mail.ru', 'www.rt.ru')
BLOCK = hashlib.shake_256(b'evgenium-starfive-integrity-v1').digest(65536)
MAX_BLOB = 64 * 1024 * 1024


def blob_chunks(size, offset=0):
    while size:
        chunk = BLOCK[offset % len(BLOCK):][:min(size, len(BLOCK)-offset % len(BLOCK))]
        yield chunk
        offset += len(chunk)
        size -= len(chunk)


def blob_hash(size, offset=0):
    digest = hashlib.sha256()
    for chunk in blob_chunks(size, offset):
        digest.update(chunk)
    return digest.hexdigest()


def server_metrics():
    result = {'load1': int(float(Path('/proc/loadavg').read_text().split()[0])*1000)}
    ticks = [int(x) for x in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
    result.update(cpu_total_ticks=sum(ticks[:8]), cpu_idle_ticks=ticks[3]+ticks[4])
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'): result['memory_available_kb'] = int(line.split()[1])
    for line in Path('/proc/net/dev').read_text().splitlines():
        if line.strip().startswith(os.environ.get('EVG_UPLINK', 'enp3s0')+':'):
            values = [int(x) for x in line.split(':',1)[1].split()]
            result.update(rx_bytes=values[0], rx_errors=values[2], rx_dropped=values[3],
                          tx_bytes=values[8], tx_errors=values[10], tx_dropped=values[11])
    return result


def control_probes():
    # Probe without following redirects or recording HTTP bodies/cookies.
    probes=[]
    for domain in RU_DOMAINS:
        start=time.monotonic(); code=0
        try:
            addresses=socket.getaddrinfo(domain,443,socket.AF_INET,socket.SOCK_STREAM)
            address=next(x[4][0] for x in addresses if ipaddress.ip_address(x[4][0]).is_global)
            with socket.create_connection((address,443),timeout=4) as sock:
                with ssl.create_default_context().wrap_socket(sock,server_hostname=domain) as conn:
                    conn.sendall(('HEAD / HTTP/1.1\r\nHost: '+domain+'\r\nConnection: close\r\n\r\n').encode())
                    parts=conn.recv(256).split(b'\r\n',1)[0].split()
                    if len(parts)>1 and parts[1].isdigit(): code=int(parts[1])
        except (OSError,StopIteration): pass
        probes.append({'domain':domain,'ok':bool(code),'http_status':code,
                       'latency_ms':round((time.monotonic()-start)*1000)})
    return {'probes':probes, 'metrics':server_metrics()}



def clean_report(body):
    if not isinstance(body, dict) or body.get('schema') != 1:
        raise ValueError('schema')
    if body.get('event') == 'support_bundle':
        if body.get('system') == 'android':
            from android_reports import clean_android
            return clean_android(body)
        from support_reports import clean_bundle
        return clean_bundle(body)
    if body.get('event') == 'global_test':
        return clean_global_report(body)
    if body.get('event') == 'connection_diagnostic':
        stages={'prepare','daemon','credentials','guard','handshake','dns','health','connected','disconnected','manual'}
        errors={'none','certificate','tls','authentication','proposal','permission','timeout','network','other','kernel_ipsec_unavailable'}
        if body.get('stage') not in stages or body.get('error') not in errors: raise ValueError('category')
        if not re.fullmatch('[a-f0-9]{32}',str(body.get('report_id',''))): raise ValueError('report_id')
        elapsed=body.get('elapsed_ms')
        if type(elapsed) is not int or not 0 <= elapsed <= 1800000: raise ValueError('elapsed')
        version=str(body.get('manager',''))
        if not re.fullmatch(r'[0-9A-Za-z._+-]{1,32}',version): raise ValueError('manager')
        result = {'schema':1,'event':'connection_diagnostic','manager':version,
                'report_id':body['report_id'],'stage':body['stage'],'error':body['error'],
                'elapsed_ms':elapsed,'guard':body.get('guard') is True,'ipsec':body.get('ipsec') is True}
        for key in ('ike_received','ike_sent','retransmits'):
            value=body.get(key,0)
            if type(value) is not int or not 0 <= value <= 1000: raise ValueError('counter')
            result[key]=value
        platform=body.get('platform','other')
        if platform not in {'steamos','arch','fedora','other'}: raise ValueError('platform')
        result['platform']=platform
        backend=body.get('ipsec_backend','kernel')
        if backend not in ('kernel','userspace'): raise ValueError('backend')
        result['ipsec_backend']=backend
        stamp=body.get('time',0)
        if type(stamp) is not int or not 0 <= stamp <= 4102444800: raise ValueError('time')
        result['time']=stamp
        previous=body.get('previous_delivery_error','')
        if previous and not re.fullmatch(r'(credentials|route|tcp|tls|http)_(certificate|tls|authentication|proposal|permission|timeout|network|other|disabled|invalid_report|rejected|ack_mismatch)',str(previous)):
            raise ValueError('delivery_error')
        result['previous_delivery_error']=previous
        return result
    if body.get('event') not in ('sample', 'site_report'):
        raise ValueError('event')
    probes = body.get('probes')
    if not isinstance(probes, list) or not 1 <= len(probes) <= 8:
        raise ValueError('probes')
    result = []
    for item in probes:
        if not isinstance(item, dict):
            raise ValueError('probe')
        name = item.get('domain', '')
        if not isinstance(name, str) or len(name) > 253 or not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?', name) or '.' not in name:
            raise ValueError('domain')
        if any(not x or len(x) > 63 or x.startswith('-') or x.endswith('-') for x in name.split('.')):
            raise ValueError('domain')
        try:
            ipaddress.ip_address(name)
        except ValueError:
            pass
        else:
            raise ValueError('ip')
        result.append({'domain': name, 'ok': item.get('ok') is True,
                       'latency_ms': max(0, min(120000, int(item.get('latency_ms', 0)))),
                       'http_status': max(0, min(599, int(item.get('http_status', 0))))})
    version = body.get('manager', '')
    if not isinstance(version, str) or not re.fullmatch(r'[0-9.]{1,20}', version):
        raise ValueError('version')
    return {'schema': 1, 'event': body['event'], 'manager': version, 'probes': result}


TEST_KINDS = {'health','ping','download','upload','resume','parallel','idle','reconnect','daemon_restart','guard','ru_probe','server_control','counters'}
TEST_OUTCOMES = {'completed','failed','cancelled'}
TEST_METRICS = {'bytes','received_bytes','elapsed_ms','mbps_milli','sent','received','loss_milli','rtt_min_us','rtt_avg_us','rtt_max_us','rtt_mdev_us','http_status','latency_ms','offset','attempt','size','packets_in','packets_out','bytes_in','bytes_out','load1','cpu_total_ticks','cpu_idle_ticks','memory_available_kb','rx_bytes','rx_errors','rx_dropped','tx_bytes','tx_errors','tx_dropped','retrans_segments','out_segments','timeouts','xfrm_errors','duration_ms','at_ms'}


def clean_global_report(body):
    version=body.get('manager',''); run=body.get('run','')
    if not isinstance(version,str) or not re.fullmatch(r'[0-9.]{1,20}',version): raise ValueError('version')
    if not isinstance(run,str) or not re.fullmatch(r'[a-f0-9]{24}',run): raise ValueError('run')
    outcome=body.get('outcome')
    if outcome not in TEST_OUTCOMES: raise ValueError('outcome')
    records=body.get('records')
    if not isinstance(records,list) or len(records)>256: raise ValueError('records')
    result=[]
    for item in records:
        if not isinstance(item,dict) or item.get('kind') not in TEST_KINDS: raise ValueError('kind')
        row={'kind':item['kind'],'ok':item.get('ok') is True}
        if 'domain' in item:
            if item['domain'] not in RU_DOMAINS: raise ValueError('domain')
            row['domain']=item['domain']
        for key in TEST_METRICS:
            if key in item:
                value=item[key]
                if type(value) is not int or not 0 <= value <= 10**18: raise ValueError('metric')
                row[key]=value
        if 'error' in item:
            if item['error'] not in {'other','http','timeout','tls','network'}: raise ValueError('error')
            row['error']=item['error']
        if 'integrity' in item: row['integrity']=item['integrity'] is True
        result.append(row)
    duration=body.get('duration_ms',0)
    if type(duration) is not int or not 0 <= duration <= 1800000: raise ValueError('duration')
    previous=body.get('previous_delivery_error','')
    if previous and not re.fullmatch(r'(credentials|route|tcp|tls|http)_(certificate|tls|authentication|proposal|permission|timeout|network|other|disabled|invalid_report|rejected|ack_mismatch)',str(previous)):
        raise ValueError('delivery_error')
    return {'schema':1,'event':'global_test','manager':version,'run':run,
            'outcome':outcome,'duration_ms':duration,'records':result,
            'previous_delivery_error':previous}


def prune():
    LOG.mkdir(mode=0o700, parents=True, exist_ok=True)
    now = time.time()
    for path in LOG.glob('*.jsonl'):
        try:
            created = calendar.timegm(time.strptime(path.stem, '%Y-%m-%d'))
        except ValueError:
            created = path.stat().st_mtime
        if now - created > MAX_AGE:
            path.unlink()


def store_report(cert, body):
    record = clean_report(body)
    # Stable only for this individual certificate; no account, machine or peer IP.
    record['device'] = hashlib.sha256(cert).hexdigest()[:24]
    record['received'] = int(time.time())
    with LOCK:
        prune()
        if record['event'] == 'support_bundle':
            hour = int(time.time()) // 3600
            for device in list(SUPPORT_LIMITS):
                if SUPPORT_LIMITS[device][0] != hour: del SUPPORT_LIMITS[device]
            device = record['device']
            if device not in SUPPORT_LIMITS:
                if len(SUPPORT_LIMITS) >= 8192: raise ValueError('report_capacity')
                SUPPORT_LIMITS[device] = (hour, set())
            ids = SUPPORT_LIMITS[device][1]
            if record['report_id'] in ids: return
            if len(ids) >= 6: raise ValueError('hourly_limit')
        path = LOG / (time.strftime('%Y-%m-%d', time.gmtime()) + '.jsonl')
        if path.exists() and path.stat().st_size >= MAX_SIZE:
            raise ValueError('daily_limit')
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'a') as f:
            f.write(json.dumps(record, separators=(',', ':')) + '\n')
        if record['event'] == 'support_bundle': ids.add(record['report_id'])


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def setup(self):
        self.request.settimeout(8)
        self.request = self.server.context.wrap_socket(self.request, server_side=True)
        super().setup()
        self.connection.settimeout(10)
    def log_message(self, *args):
        pass
    def reply(self, status, body):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def transfer_receipt(self, sid, result):
        # This event can only be produced here, never submitted through /report.
        record = {'event':'transfer_receipt','flow_id':sid,'received_at':int(time.time()),
                  'device':hashlib.sha256(self.connection.getpeercert(binary_form=True)).hexdigest()[:24],
                  **{k:result[k] for k in ('size','received','complete','elapsed_ms','max_read_ms')}}
        with LOCK:
            prune()
            path=LOG/(time.strftime('%Y-%m-%d',time.gmtime())+'.jsonl')
            if path.exists() and path.stat().st_size>=MAX_SIZE:return
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'a') as f:f.write(json.dumps(record,separators=(',',':'))+'\n')
    def do_GET(self):
        if getattr(self.server,'direct_only',False):
            self.reply(404,{}); return
        path=urllib.parse.urlsplit(self.path)
        if path.path == '/health':
            self.reply(200, {'service': 'evgenium-starfive', 'egress': 'EE-relay', 'test_api':1})
        elif path.path == '/control':
            self.reply(200, control_probes())
        elif path.path == '/blob':
            try:
                query=urllib.parse.parse_qs(path.query)
                size=int(query.get('size',['0'])[0]); offset=0; count=size
                if not 1 <= size <= MAX_BLOB: raise ValueError('size')
                header=self.headers.get('Range','')
                if header:
                    match=re.fullmatch(r'bytes=(\d+)-(\d*)',header)
                    if not match: raise ValueError('range')
                    offset=int(match[1]); end=int(match[2]) if match[2] else size-1
                    if not 0 <= offset <= end < size: raise ValueError('range')
                    count=end-offset+1
            except (ValueError,TypeError):
                self.reply(416,{}); return
            self.send_response(206 if header else 200)
            self.send_header('Content-Type','application/octet-stream')
            self.send_header('Content-Length',str(count))
            self.send_header('Accept-Ranges','bytes')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-SHA256',blob_hash(count,offset))
            if header: self.send_header('Content-Range',f'bytes {offset}-{offset+count-1}/{size}')
            self.end_headers()
            for chunk in blob_chunks(count,offset): self.wfile.write(chunk)
        else:
            self.reply(404, {})
    def enroll(self, operation="enroll"):
        # The first device has no certificate yet. Only this route accepts a token.
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 20000 or self.headers.get('Transfer-Encoding'):
                raise ValueError('size')
            body = json.loads(self.rfile.read(size))
            if not isinstance(body,dict):raise ValueError('body')
            body['operation']=operation
            raw = json.dumps(body, separators=(',', ':')).encode()+b'\n'
            if len(raw) > 20000:
                raise ValueError('size')
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as issuer:
                issuer.settimeout(30)
                issuer.connect('/run/evgenium-enrollment/issuer.sock')
                issuer.sendall(raw)
                with issuer.makefile('rb') as stream:
                    reply = json.loads(stream.readline(20001))
            self.reply(200 if reply.get('ok') else 403, reply)
        except (ValueError, TypeError, OSError):
            self.reply(503, {'ok': False, 'error': 'enrollment_unavailable'})

    def billing_status(self):
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 256 or self.headers.get('Transfer-Encoding'):
                raise ValueError('size')
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or set(body) != {'token', 'device'}:
                raise ValueError('body')
            token, device = body.get('token'), body.get('device')
            if not isinstance(token, str) or not isinstance(device, str):
                raise ValueError('body')
            raw = json.dumps({'operation': 'billing-status', 'token': token, 'device': device}, separators=(',', ':')).encode() + b'\n'
            if len(raw) > 512:
                raise ValueError('size')
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as issuer:
                issuer.settimeout(15)
                issuer.connect('/run/evgenium-enrollment/issuer.sock')
                issuer.sendall(raw)
                with issuer.makefile('rb') as stream:
                    reply = json.loads(stream.readline(20001))
            if reply.get('ok'):
                self.reply(200, reply)
            elif reply.get('error') in ('invalid_token_or_device', 'invalid_token', 'device_disabled'):
                self.reply(401, {'ok': False, 'error': 'invalid_token_or_device'})
            else:
                self.reply(400, {'ok': False, 'error': reply.get('error', 'invalid_request')})
        except (ValueError, TypeError):
            self.reply(400, {'ok': False, 'error': 'invalid_request'})
        except OSError:
            self.reply(503, {'ok': False, 'error': 'billing_unavailable'})

    def do_POST(self):
        if getattr(self.server, 'enrollment', False) and self.path in ('/enroll','/device'):
            self.enroll('device' if self.path=='/device' else 'enroll'); return
        if getattr(self.server, 'enrollment', False) and self.path in ('/billing', '/billing/status'):
            self.billing_status(); return
        # Enrollment never turns report/upload APIs into anonymous endpoints.
        if not self.connection.getpeercert(binary_form=True):
            self.reply(403, {'accepted': False}); return
        if self.path in ('/billing', '/billing/status'):
            self.billing_status(); return
        if not Path('/etc/evgenium-diagnostics-enabled').exists():
            self.reply(403, {}); return
        try:
            if self.path in ('/transfer-start', '/transfer-upload', '/transfer-result'):
                from transfer_probe import handle
                handle(self); return
            if self.path in ('/packet-session', '/packet-result'):
                if getattr(self.server, 'direct_only', False):
                    self.reply(404, {}); return
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 128 or self.headers.get('Transfer-Encoding'): raise ValueError('size')
                from packet_probe import request
                result = request(self.path, json.loads(self.rfile.read(size)),
                                 self.connection.getpeercert(binary_form=True), self.client_address[0])
                self.reply(200, result); return
            if getattr(self.server,'direct_only',False) and self.path != '/report':
                self.reply(404,{}); return
            size=int(self.headers.get('Content-Length','0'))
            if self.path == '/upload':
                if not 0 < size <= 8*1024*1024: raise ValueError('size')
                digest=hashlib.sha256(); remaining=size
                while remaining:
                    data=self.rfile.read(min(65536,remaining))
                    if not data: raise ValueError('truncated')
                    digest.update(data); remaining-=len(data)
                self.reply(200,{'received_bytes':size,'sha256':digest.hexdigest()}); return
            if self.path != '/report' or not 0 < size <= 131072:
                raise ValueError('size')
            body=json.loads(self.rfile.read(size))
            store_report(self.connection.getpeercert(binary_form=True), body)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            self.reply(400, {'accepted': False}); return
        self.reply(200, {'accepted': True, 'report_id':body.get('report_id','')})


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True
    slots = threading.BoundedSemaphore(64)
    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except Exception:
            self.slots.release()
            raise
    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()
    def handle_error(self, request, address):
        # No peer addresses or handshake failures in persistent HTTP logs.
        pass


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--listen',default='10.77.0.1')
    parser.add_argument('--direct-only',action='store_true')
    parser.add_argument('--enrollment', action='store_true')
    parser.add_argument('--pki-dir')
    args=parser.parse_args()
    prune()
    server = Server((args.listen, 8443), Handler)
    if args.enrollment and not args.direct_only:
        parser.error("Enrollment is allowed only on the public direct endpoint")
    server.direct_only=args.direct_only
    server.enrollment=args.enrollment
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(str(Path(args.pki_dir)/'server.pem') if args.pki_dir else '/etc/swanctl/x509/starfive.pem', str(Path(args.pki_dir)/'server-key.pem') if args.pki_dir else '/etc/swanctl/private/starfive.pem')
    context.verify_mode = ssl.CERT_OPTIONAL if args.enrollment else ssl.CERT_REQUIRED
    context.load_verify_locations(str(Path(args.pki_dir)/'ca.pem') if args.pki_dir else '/etc/swanctl/x509ca/starfive-ca.pem')
    if args.pki_dir:
        perm_crl = Path(args.pki_dir)/'devices-permanent.pem'
        crl_file = perm_crl if perm_crl.exists() else Path(args.pki_dir)/'devices.pem'
    else:
        perm_crl = Path('/var/lib/evgenium-enrollment/devices-permanent.pem')
        crl_file = perm_crl if perm_crl.exists() else Path('/etc/swanctl/x509crl/devices.pem')
    context.load_verify_locations(str(crl_file))
    context.verify_flags |= ssl.VERIFY_CRL_CHECK_LEAF
    server.context = context
    def retention_worker():
        while True:
            time.sleep(3600)
            try:
                with LOCK:
                    prune()
            except OSError:
                print('report_retention_failed', flush=True)
    threading.Thread(target=retention_worker, name='report-retention', daemon=True).start()
    server.serve_forever()
