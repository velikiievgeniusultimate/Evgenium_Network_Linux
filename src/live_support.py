"""Attended support. Run only inside a visible, ordinary user's terminal."""
import base64
import ctypes
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import platform
import re
import secrets
import select
import shutil
import socket
import socketserver
import signal
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.request

HOST = 'connect.velikiievgenius.com'
BASE = 'https://' + HOST
RELEASE = 'v0.41.1'
PACKAGES = {
    ('linux','x86_64'): ('linux_amd64','3007d4ce09e9f70a390e1b52e5a0b591fc9fa473196ca76d8f72b5f1cd723b31'),
    ('linux','riscv64'): ('linux_riscv64','bb67b364ea67e1156bea86bbc07cd92acf224536be4339b2826d1f878d26ec84'),
    ('linux','aarch64'): ('linux_arm64','25353fd52538acb9b2a5c95f2d9d3caa6df14f50413c2a56f33cded83b9bc1e9'),
    ('windows','amd64'): ('windows_amd64','7d50afedb81aa91cedadf774ec2a9cad949d1081f3a8383c2bb47be4ab11afc6'),
}


class WindowConnection(socketserver.ThreadingTCPServer):
    """The foreground process owns every relay socket. OS close also covers a crash."""
    daemon_threads = True

    def __init__(self):
        self.password = secrets.token_hex(24)
        self.expected = b'Basic '+base64.b64encode(('ticket:'+self.password).encode())
        self.peers = threading.BoundedSemaphore(3)
        self.lock = threading.Lock()
        self.clients = set()
        self.closed = False
        super().__init__(('127.0.0.1',0),RelayConnection)
        self.thread = threading.Thread(target=self.serve_forever,daemon=True)
        self.thread.start()

    def disconnect(self):
        with self.lock:
            self.closed = True
            for client in tuple(self.clients):
                try: client.shutdown(socket.SHUT_RDWR)
                except OSError: pass
        self.shutdown()
        self.server_close()

    @property
    def url(self):
        return f'http://ticket:{self.password}@127.0.0.1:{self.server_address[1]}'


class RelayConnection(socketserver.StreamRequestHandler):
    def handle(self):
        if not self.server.peers.acquire(blocking=False): return
        try:
            with self.server.lock:
                if self.server.closed: return
                self.server.clients.add(self.request)
            self.request.settimeout(4)
            if self.rfile.readline(512).strip() not in (
                f'CONNECT {HOST}:443 HTTP/1.1'.encode(),f'CONNECT {HOST}:443 HTTP/1.0'.encode()):
                return
            auth = b''
            for _ in range(16):
                line = self.rfile.readline(1024)
                if line == b'\r\n': break
                key,sep,value = line.partition(b':')
                if not sep or not line.endswith(b'\n'): return
                if key.lower() == b'proxy-authorization': auth = value.strip()
            else: return
            if not secrets.compare_digest(auth,self.server.expected): return
            with socket.create_connection((HOST,443),timeout=7) as remote:
                self.wfile.write(b'HTTP/1.1 200 Connection established\r\n\r\n')
                self.request.settimeout(12)
                remote.settimeout(12)
                while True:
                    ready,_,_ = select.select([self.request,remote],[],[],20)
                    for source in ready:
                        data=source.recv(32768)
                        if not data: return
                        (remote if source is self.request else self.request).sendall(data)
        except OSError:
            return
        finally:
            with self.server.lock:
                self.server.clients.discard(self.request)
            self.server.peers.release()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Portal:
    def __init__(self):
        self.http = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        with self.http.open(BASE+'/api/session', timeout=7) as reply:
            self.csrf = json.load(reply)['csrf']

    def post(self, action, body):
        req = urllib.request.Request(BASE+'/api/live/'+action, json.dumps(body).encode(),
            headers={'Content-Type':'application/json','X-CSRF-Token':self.csrf})
        with self.http.open(req, timeout=7) as reply:
            return json.load(reply)


def install_tool(folder, system):
    spec = PACKAGES.get((system,platform.machine().lower()))
    if spec is None:
        raise RuntimeError('Для этой архитектуры пока нет проверенной сборки совместного терминала.')
    archive_name, digest = spec
    archive = folder/'upterm.tar.gz'
    # The mirror is on HSVDS so installation also works without a route to GitHub.
    url = BASE+'/static/live-support/'+RELEASE+'/upterm_'+archive_name+'.tar.gz'
    hasher = hashlib.sha256()
    with urllib.request.urlopen(url,timeout=12) as response, archive.open('wb') as dest:
        size = 0
        while block := response.read(65536):
            size += len(block)
            if size > 20000000: raise ValueError('Слишком большой архив терминала.')
            dest.write(block)
            hasher.update(block)
    if hasher.hexdigest() != digest: raise ValueError('Контрольная сумма терминала не совпала.')
    name = 'upterm.exe' if system == 'windows' else 'upterm'
    with tarfile.open(archive, 'r:gz') as package:
        member = package.getmember(name)
        if not member.isfile() or member.size > 60000000: raise ValueError('Повреждён архив терминала.')
        with package.extractfile(member) as source, (folder/name).open('xb') as dest:
            shutil.copyfileobj(source,dest)
    (folder/name).chmod(0o700)
    return folder/name


# Upterm uses a per-session daemon even for foreground hosts. A pipe held
# exclusively by the window owner also closes on SIGKILL / TerminateProcess.
# The cleanup child has no network role and only stops this temporary session.
CLEANUP = r"""
import os, shutil, subprocess, sys, time
sys.stdin.buffer.read()
tool, name, directory = sys.argv[1:]
for attempt in range(10):
    try:
        exitcode = subprocess.run([tool, 'session', 'stop', name], stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4).returncode
        if exitcode == 0: break
    except (OSError, subprocess.TimeoutExpired): pass
    time.sleep(.2)
for attempt in range(10):
    try:
        shutil.rmtree(directory)
        break
    except FileNotFoundError: break
    except OSError: time.sleep(.2)
"""


def run_owned(token, device):
    system = 'windows' if os.name == 'nt' else 'linux'
    if (system == 'windows' and ctypes.windll.shell32.IsUserAnAdmin()) or (system == 'linux' and os.geteuid() == 0):
        raise RuntimeError('Откройте заявку от обычного пользователя.')
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError('Для совместной работы нужно видимое окно терминала.')
    print('Живая заявка Evgenium\nРазработчик сможет работать в этом терминале с правами вашей учётной записи. '
          'Вы увидите ввод и результат. Закройте это окно в любой момент, чтобы отключить доступ. '
          'Заявка действует до 30 минут.\n')
    if input('Нажмите Enter, чтобы разрешить доступ, или закройте окно для отмены. ').strip():
        return
    generate = shutil.which('ssh-keygen')
    if system != 'windows' and not generate:
        raise RuntimeError('Требуется компонент «Клиент OpenSSH» с программой ssh-keygen.')
    with tempfile.TemporaryDirectory(prefix='evg-live-') as tmp:
        folder = Path(tmp)
        print('Загружаю и проверяю терминал с HSVDS…', flush=True)
        tool = install_tool(folder,system)
        key = folder/'identity'
        if system == 'windows':
            engine = Path(__file__).resolve().with_name('EvgeniumEngine.exe')
            pair = json.loads(subprocess.check_output([str(engine),'support-keygen'],timeout=8))
            key.write_bytes(pair.pop('private').encode('ascii'))
            pub = pair['public']
        else:
            subprocess.run([generate,'-q','-t','ed25519','-N','','-f',str(key)],check=True,timeout=12)
            pub = ' '.join((folder/'identity.pub').read_text().split()[:2])
        portal = Portal()
        case = portal.post('open',dict(token=token,device=device,platform=system,key=pub,consent=True))
        auth = {k: case[k] for k in ('id','secret')}
        proc = connection = cleanup = None
        try:
            slot = int(case['slot'])
            if slot not in range(4) or not re.fullmatch('[a-f0-9]{16}',case['id']): raise ValueError('Некорректная заявка.')
            for k in ('relay','operator'):
                if not re.fullmatch('ssh-ed25519 [A-Za-z0-9+/]{68}',case[k]): raise ValueError('Некорректный ключ заявки.')
            known = folder/'known_hosts'
            known.write_text(f'[{HOST}]:443 {case["relay"]}\n',encoding='ascii')
            allowed = folder/'operator.pub'
            allowed.write_text(case['operator']+'\n',encoding='ascii')
            name = 'evg-'+case['id'][:10]
            env = os.environ.copy()
            env.pop('SSH_AUTH_SOCK',None)
            for name in ('CONFIG','DATA','STATE','CACHE','RUNTIME'):
                directory = folder/name.lower()
                directory.mkdir(mode=0o700)
                env['XDG_'+name+('_DIR' if name=='RUNTIME' else '_HOME')] = str(directory)
            for var in list(env):
                if var.startswith('UPTERM_'): del env[var]
            print('Заявка '+case['id']+' · Закройте окно, чтобы завершить сеанс.',flush=True)
            if not re.fullmatch('[A-Za-z0-9_-]{43}',case['wire']): raise ValueError('Некорректный адрес заявки.')
            connection = WindowConnection()
            env.pop('NO_PROXY',None)
            env.pop('no_proxy',None)
            if system == 'windows':
                shared = [os.path.join(os.environ['SystemRoot'],'System32','WindowsPowerShell','v1.0','powershell.exe')]
            else:
                # The relay keeps private XDG state; the shared shell needs the real desktop bus and user services.
                shared = ['/usr/bin/env']
                xdg = [k for k in env if k.startswith('XDG_') and env[k].startswith(str(folder)+'/')]
                for k in xdg:
                    shared.extend(['-u',k])
                shared.extend(k+'='+os.environ[k] for k in xdg if k in os.environ)
                shared.append(os.environ.get('SHELL','/bin/sh'))
            args = [str(tool),'host','--proxy',connection.url,'--name',name,'--server',f'wss://{HOST}/api/live/ws/{case["wire"]}',
                    '--authorized-keys',str(allowed),'--known-hosts',str(known),'--private-key',str(key),
                    '--no-sftp','--no-forwarding','--no-exec','--accept','--join-timeout','10m','--',*shared]
            cleanup = subprocess.Popen([sys.executable,'-I','-c',CLEANUP,str(tool),name,str(folder)],
                env=env,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                start_new_session=system=='linux',creationflags=subprocess.CREATE_NO_WINDOW if system=='windows' else 0)
            proc = subprocess.Popen(args,env=env)
            end = time.monotonic()+min(1800,case['ttl'])
            acknowledged = time.monotonic()
            session = ''
            while proc.poll() is None and time.monotonic()<end:
                if not session:
                    info = subprocess.run([str(tool),'session','info',name,'-o','json'],env=env,
                        stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
                    if info.returncode == 0:
                        session = json.loads(info.stdout).get('sessionId','')
                try:
                    portal.post('pulse',dict(auth,session=session))
                    acknowledged = time.monotonic()
                except urllib.error.HTTPError as error:
                    if error.code in (403,404): break
                except OSError:
                    pass
                if time.monotonic()-acknowledged >= 25: break
                try: proc.wait(timeout=3)
                except subprocess.TimeoutExpired: pass
            if proc.poll() not in (0,None):
                raise RuntimeError('Терминал завершился до подключения. Сообщение причины указано выше.')
        finally:
            if connection:
                connection.disconnect()
            if cleanup:
                cleanup.stdin.close()
                try: cleanup.wait(timeout=10)
                except subprocess.TimeoutExpired: pass
            if proc and proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            try: portal.post('close',auth)
            except OSError: pass


def interactive(token,device):
    def hangup(*_):
        raise KeyboardInterrupt
    if os.name == 'posix':
        signal.signal(signal.SIGHUP,hangup)
        signal.signal(signal.SIGTERM,hangup)
    try:
        run_owned(token,device)
    except KeyboardInterrupt:
        return
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as err:
        if isinstance(err,urllib.error.HTTPError):
            why={401:'Проверьте токен устройства.',409:'Уже открыта заявка или все места заняты.',503:'Сервис поддержки временно недоступен.'}.get(err.code,'Сервис вернул HTTP '+str(err.code))
        else:
            why=str(err)
        print('Живая заявка завершена. '+why,flush=True)
        if sys.stdin.isatty():
            try: input('Нажмите Enter, чтобы закрыть окно.')
            except EOFError: pass


def windows_identity():
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [('size',wintypes.DWORD),('data',ctypes.c_void_p)]

    state = json.loads((Path(os.environ['LOCALAPPDATA'])/'EvgeniumNetwork/private/state.json').read_text('utf-8-sig'))
    encrypted = base64.b64decode(state['token'],validate=True)
    buf = ctypes.create_string_buffer(encrypted)
    source = Blob(len(encrypted),ctypes.cast(buf,ctypes.c_void_p))
    value = Blob()
    ok = ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(source),None,None,None,None,1,ctypes.byref(value))
    if not ok: raise OSError('Windows не открыла токен этой учётной записи.')
    try:
        return ctypes.string_at(value.data,value.size).decode('utf-8'), state['device']
    finally:
        ctypes.memset(value.data,0,value.size)
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(value.data))


if __name__ == '__main__' and os.name == 'nt':
    try:
        interactive(*windows_identity())
    except (OSError,ValueError,TypeError,KeyError):
        print('Не удалось открыть сохранённый токен. Подтвердите его в приложении.')
        if sys.stdin.isatty(): input('Нажмите Enter, чтобы закрыть окно.')
