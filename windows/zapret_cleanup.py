"""Find and uninstall verified files from Flowseal distributions; never run their scripts."""
import contextlib
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

CATALOG = json.loads(Path(__file__).with_name('flowseal-catalog.json').read_text('utf-8'))
TEXT = {'.bat', '.txt', '.md', '.ps1', '.lua', '.enabled'}
GENERATED = {'ipset_switched.flag', 'lists/ipset-all.test-backup.txt', 'lists/ipset-exclude-user.txt',
             'lists/list-general-user.txt', 'lists/list-exclude-user.txt', 'utils/check_updates.enabled',
             'utils/game_filter.enabled', 'utils/youtube_ws.enabled', 'bin/game_filter.enabled'}
MUTABLE = {'lists/ipset-all.txt', 'lists/ipset-all.txt.backup', 'bin/active_discord_udp.bin',
           'bin/active_game_udp.bin'}
EXECUTABLES = {'winws.exe', 'winws2.exe'}
DRIVERS = ('WinDivert', 'WinDivert14')
MAX_FILE = 32 * 1024 * 1024


def git_hash(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def official(rel, data):
    hashes = CATALOG['files'].get(rel, ())
    if git_hash(data) in hashes:
        return True
    if hashes and Path(rel).suffix in TEXT:
        lf = data.replace(b'\r\n', b'\n')
        return git_hash(lf) in hashes or git_hash(lf.replace(b'\n', b'\r\n')) in hashes
    return False


def ordinary(path):
    info = path.lstat()
    return not (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400)


def safe_path(path):
    return all(ordinary(item) for item in (path, *path.parents))


def read_small(path, limit=MAX_FILE):
    if not safe_path(path) or not path.is_file() or path.stat().st_size > limit:
        return None
    with path.open('rb') as f:
        data = f.read(limit+1)
    return data if len(data) <= limit else None


def verified_root(root, names):
    markers = sorted(n for n in names if n.startswith('service') and n.endswith('.bat') and n in CATALOG['files'])
    if not markers:
        return False
    def matches(rel):
        try:
            data = read_small(root/rel)
            return data is not None and official(rel, data)
        except OSError:
            return False
    corroboration = ('bin/winws2.exe','bin/winws.exe','winws.exe','general.bat','discord.bat','service_remove.bat')
    return any(matches(marker) and any(rel != marker and matches(rel) for rel in corroboration)
               for marker in markers)



def hosts_without_blocks(data):
    """Match complete publisher snapshots. Preserve all unrelated bytes, order and line endings."""
    bom = b''
    codec = 'latin1'
    for prefix, encoding in ((b'\xff\xfe','utf-16-le'),(b'\xfe\xff','utf-16-be'),(b'\xef\xbb\xbf','utf-8')):
        if data.startswith(prefix):
            bom, codec = prefix, encoding
            break
    try:
        lines = data[len(bom):].decode(codec).splitlines(keepends=True)
    except UnicodeError:
        return data, 0
    values = [line.strip().lower().encode('utf-8') for line in lines]
    blocks = sorted(CATALOG['hosts'], key=lambda row: -row[1])
    keep, i, count = [], 0, 0
    while i < len(lines):
        first = hashlib.sha256(values[i]).hexdigest()
        for start, n, digest in blocks:
            if first == start and hashlib.sha256(b'\n'.join(values[i:i+n])).hexdigest() == digest:
                count += 1
                i += n
                break
        else:
            keep.append(lines[i])
            i += 1
    return bom+''.join(keep).encode(codec), count


class Findings:
    def __init__(self):
        self.roots = set()
        self.files = {}
        self.dirs = set()
        self.skipped = 0
        self.possible = set()

    def remember(self, path, data):
        self.files[path] = hashlib.sha256(data).hexdigest()

    def package(self, root):
        self.roots.add(root)
        paths = set(CATALOG['files']) | GENERATED
        results = root/'utils/test results'
        if results.is_dir() and safe_path(results):
            paths.update('utils/test results/'+p.name for p in results.iterdir()
                         if re.fullmatch(r'test_results_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.txt', p.name))
        for rel in paths:
            p = root/rel
            try:
                data = read_small(p)
                if data is None: continue
                if rel in GENERATED or rel in MUTABLE or rel.startswith('utils/test results/') or official(rel,data):
                    self.remember(p,data)
                    self.dirs.update(d for d in p.parents if root in d.parents)
            except FileNotFoundError:
                continue
            except OSError:
                self.skipped += 1
        if root.name.lower().startswith('zapret') and root.parent != root:
            self.dirs.add(root)

    def scan(self, roots, excluded=()):
        for start in roots:
            def failed(_):
                self.skipped += 1
            for base, dirs, names in os.walk(start, onerror=failed):
                folder = Path(base)
                try:
                    dirs[:] = [n for n in dirs if n != '.git' and folder/n not in excluded and ordinary(folder/n)]
                    if verified_root(folder, {n.lower() for n in names}):
                        self.package(folder)
                    for n in names:
                        path = folder/n
                        if n.lower() in EXECUTABLES and path not in self.files:
                            data = read_small(path)
                            if data and any(official(rel,data) for rel in (n.lower(),'bin/'+n.lower())):
                                self.possible.add(path)
                        elif n.lower() == 'zapret_hosts.txt':
                            data = read_small(path, 512*1024)
                            if data:
                                rest, count = hosts_without_blocks(data)
                                if count and not rest.strip():
                                    self.remember(path,data)
                        elif n.lower().endswith(('.zip','.rar','.tar.gz')):
                            digests = CATALOG['archives'].get(str(path.lstat().st_size))
                            if digests:
                                data = read_small(path, MAX_FILE)
                                if data and hashlib.sha256(data).hexdigest() in digests:
                                    self.remember(path,data)
                except OSError:
                    self.skipped += 1


def native(lib, name, args, restype):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, restype
    return fn


def check(value):
    if not value:
        raise ctypes.WinError(ctypes.get_last_error())
    return value


def library(name):
    return ctypes.WinDLL(name, use_last_error=True)


def system_directory():
    buf = ctypes.create_unicode_buffer(32768)
    check(library('kernel32').GetSystemDirectoryW(buf,len(buf)))
    return Path(buf.value)


@contextlib.contextmanager
def locked_file(path, access, directory=False):
    """Keep the Windows object pinned for both verification and mutation."""
    import msvcrt
    k = library('kernel32')
    H, D, P, S = wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR
    open_file = native(k,'CreateFileW',[S,D,D,P,D,D,H],H)
    handle = open_file(str(path), access | 0x80000000, 1, None, 3,
                       0x00200000 | (0x02000000 if directory else 0),None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        buf = ctypes.create_unicode_buffer(32768)
        size = check(native(k,'GetFinalPathNameByHandleW',[H,wintypes.LPWSTR,D,D],D)(handle,buf,len(buf),0))
        if size >= len(buf) or not buf.value.startswith('\\\\?\\') or Path(buf.value[4:]) != path or not safe_path(path):
            raise OSError('path changed')
        if directory:
            yield handle, None
        else:
            # Transfer handle ownership to the file descriptor.
            flags = os.O_BINARY | (os.O_RDWR if access & 0x40000000 else os.O_RDONLY)
            fd = msvcrt.open_osfhandle(handle,flags)
            raw_handle, handle = handle, None
            with os.fdopen(fd,'r+b' if flags & os.O_RDWR else 'rb') as stream:
                info = os.fstat(fd)
                if info.st_nlink != 1 or not stat.S_ISREG(info.st_mode):
                    raise OSError('shared file')
                yield raw_handle, stream
    finally:
        if handle:
            native(k,'CloseHandle',[H],wintypes.BOOL)(handle)


def discard(handle):
    delete = ctypes.c_ubyte(1)
    fn = native(library('kernel32'),'SetFileInformationByHandle',
                [wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD],wintypes.BOOL)
    check(fn(handle,4,ctypes.byref(delete),1))


def delete_verified(path, expected):
    with locked_file(path,0x10000) as (handle, stream):
        if os.fstat(stream.fileno()).st_size > MAX_FILE or hashlib.file_digest(stream,'sha256').hexdigest() != expected:
            raise OSError('file changed after preview')
        discard(handle)


def fixed_disks():
    k=library('kernel32')
    return [Path(chr(i+65)+':\\') for i in range(26) if k.GetLogicalDrives() & (1<<i)
            and k.GetDriveTypeW(chr(i+65)+':\\') == 3]


def service_image(name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,'SYSTEM\\CurrentControlSet\\Services\\'+name) as key:
            value=winreg.QueryValueEx(key,'ImagePath')[0]
            try: marker=bool(winreg.QueryValueEx(key,'zapret-discord-youtube')[0])
            except FileNotFoundError: marker=False
    except FileNotFoundError:
        return None, False
    value=os.path.expandvars(value.strip()).removeprefix('\\??\\')
    match=re.match(r'^"([^"]+)"|^(.+?\.(?:sys|exe))(?=\s|$)',value,re.I)
    if not match: return None,False
    p=Path((match[1] or match[2]).removeprefix('\\??\\'))
    return (p if p.is_absolute() and re.fullmatch('[a-zA-Z]:',p.drive) else None),marker


def service_owned(name, path, marker, found):
    if not path: return False
    if name == 'zapret':
        if path.name.lower() not in EXECUTABLES: return False
        return path in found.files or (marker and not path.exists())
    return name in DRIVERS and path.name.lower() in ('windivert64.sys','windivert32.sys') and path in found.files


def service_change(name, found):
    # A running shared driver may still be in use by another application.
    # Only delete a driver registration once it has stopped and its image belongs to this bundle.
    path, marker=service_image(name)
    if not service_owned(name,path,marker,found): return False
    lib=library('advapi32')
    H,D=wintypes.HANDLE,wintypes.DWORD
    close=native(lib,'CloseServiceHandle',[H],wintypes.BOOL)
    scm=check(native(lib,'OpenSCManagerW',[wintypes.LPCWSTR,wintypes.LPCWSTR,D],H)(None,None,1))
    try:
        svc=check(native(lib,'OpenServiceW',[H,wintypes.LPCWSTR,D],H)(scm,name,0x10004 | (0x20 if name=='zapret' else 0)))
        try:
            status=(D*7)()
            query=native(lib,'QueryServiceStatus',[H,ctypes.c_void_p],wintypes.BOOL)
            check(query(svc,status))
            if status[1]!=1 and name=='zapret':
                control=native(lib,'ControlService',[H,D,ctypes.c_void_p],wintypes.BOOL)
                if status[1]!=3:check(control(svc,1,status))
            for _ in range(20):
                check(query(svc,status))
                if status[1]==1:break
                time.sleep(.15)
            if status[1]!=1:return False
            check(native(lib,'DeleteService',[H],wintypes.BOOL)(svc))
            return True
        finally:close(svc)
    finally:close(scm)


def active_processes(found):
    k=library('kernel32')
    D,H=wintypes.DWORD,wintypes.HANDLE
    pids=(D*32768)();used=D()
    check(native(k,'K32EnumProcesses',[ctypes.c_void_p,D,ctypes.POINTER(D)],wintypes.BOOL)(pids,ctypes.sizeof(pids),ctypes.byref(used)))
    result={}
    for pid in pids[:used.value//ctypes.sizeof(D)]:
        handle=native(k,'OpenProcess',[D,wintypes.BOOL,D],H)(0x1000,False,pid)
        if not handle:continue
        try:
            p=process_path(k,handle)
            if p and p.name.lower() in EXECUTABLES and p in found.files:result[pid]=p
        finally:native(k,'CloseHandle',[H],wintypes.BOOL)(handle)
    return result


def process_path(k,handle):
    buf=ctypes.create_unicode_buffer(32768);size=wintypes.DWORD(len(buf))
    fn=native(k,'QueryFullProcessImageNameW',[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)],wintypes.BOOL)
    return Path(buf.value) if fn(handle,0,buf,ctypes.byref(size)) else None


def stop_process(pid,path,expected):
    k=library('kernel32')
    handle=native(k,'OpenProcess',[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD],wintypes.HANDLE)(0x101001,False,pid)
    if not handle:
        if ctypes.get_last_error()==87:return  # The captured PID has exited.
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if process_path(k,handle)!=path:return
        data=read_small(path)
        if data is None or hashlib.sha256(data).hexdigest()!=expected:raise OSError('image changed')
        check(native(k,'TerminateProcess',[wintypes.HANDLE,wintypes.UINT],wintypes.BOOL)(handle,0))
        k.WaitForSingleObject(wintypes.HANDLE(handle),3000)
    finally:native(k,'CloseHandle',[wintypes.HANDLE],wintypes.BOOL)(handle)


def dialog(text, confirm=False):
    return library('user32').MessageBoxW(None,text,'EvgeniumVPN · Поиск и устранение Zapret',
                                         0x40000 | (0x124 if confirm else 0x40)) == 6


def main():
    found=Findings()
    system=system_directory()
    found.scan(fixed_disks(), excluded=(system.parent,Path(__file__).resolve().parent))
    processes=active_processes(found) if found.roots else {}
    uncertain={str(path) for path in found.possible if path not in found.files}
    services={}
    for name in ('zapret',*DRIVERS):
        p,marker=service_image(name)
        if service_owned(name,p,marker,found):services[name]=p
        elif p:uncertain.add(name+' — '+str(p))
    hosts=system/'drivers/etc/hosts'
    try:
        data=read_small(hosts,512*1024) if hosts.exists() else None
    except OSError:
        found.skipped+=1
        data=None
    remainder,blocks=hosts_without_blocks(data) if data else (None,0)
    archives=[str(p) for p in found.files if not any(r in p.parents for r in found.roots)]
    locations=sorted(map(str,found.roots))+archives
    details='\n'.join(locations[:15])
    if len(locations)>15:details+=f'\n… ещё {len(locations)-15}'
    status=f'Файлов: {len(found.files)}. Процессов: {len(processes)}. Блоков hosts: {blocks}.\nСлужбы: '+(', '.join(services) or 'нет')+'.'
    if found.skipped:status+=f'\nНедоступных мест при поиске: {found.skipped}.'
    if uncertain:status+='\nСовпадения без доказанной связи с Flowseal (будут сохранены):\n'+'\n'.join(sorted(uncertain)[:8])
    if not (found.files or services or blocks):
        dialog('Подтверждённых компонентов Flowseal не обнаружено.\n'+status)
        return 3
    if not dialog(status+'\n'+details+'\n\nУдалить найденные компоненты и их пользовательские списки? Подтверждение также остановит запущенный Zapret.',True):
        return 2
    issues=[]
    zapret_removed=True
    if 'zapret' in services:
        try:zapret_removed=service_change('zapret',found)
        except OSError:zapret_removed=False
        if not zapret_removed:issues.append('Не удалось удалить службу zapret.')
    for pid,path in processes.items():
        try:stop_process(pid,path,found.files[path])
        except OSError:issues.append(str(path))
    keep=set()
    for name in DRIVERS:
        if name in services:
            try: removed=service_change(name,found)
            except OSError:removed=False
            if not removed:
                keep.add(services[name]);issues.append(name+' остался активен или используется другим приложением.')
    if blocks:
        try:
            with locked_file(hosts,0x40000000) as (_,stream):
                if stream.read(len(data)+1)!=data:raise OSError('hosts changed')
                try:
                    stream.seek(0);stream.write(remainder);stream.truncate();stream.flush();os.fsync(stream.fileno())
                except OSError:
                    stream.seek(0);stream.write(data);stream.truncate();raise
        except OSError:issues.append('Не удалось обновить hosts.')
    # Keep identification files for an installation that still has a locked
    # driver/service, so a second pass after reboot can finish the same job.
    blocked = {root for root in found.roots if any(root in path.parents for path in keep)}
    if not zapret_removed:
        blocked.update(root for root in found.roots if root in services['zapret'].parents)
    removed=0
    for path,digest in found.files.items():
        if path in keep or any(root in path.parents for root in blocked):continue
        try:delete_verified(path,digest);removed+=1
        except FileNotFoundError:pass
        except OSError:issues.append(str(path))
    for path in sorted(found.dirs,key=lambda p:-len(p.parts)):
        try:
            with locked_file(path,0x10000,directory=True) as (handle,_):discard(handle)
        except OSError:pass # May contain the user's own files.
    summary=f'Удалено файлов: {removed}.'
    if issues:summary+='\nОсталось проверить:\n'+'\n'.join(issues[:12])+f'\nВсего: {len(issues)}.'
    dialog(summary)
    return 4 if issues else 0


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        dialog('Проверка прервана. '+str(exc)[:280])
        sys.exit(1)
