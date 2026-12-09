#!/usr/bin/env python3
"""Restricted SSH command. Accept only a CA-verified CRL and disabled identities."""
import fcntl,json,os,re,subprocess,sys,time
from pathlib import Path
os.umask(0o077)
root=Path('/etc/evgenium-direct')
raw=sys.stdin.buffer.read(2*1024*1024+1)
if len(raw)>2*1024*1024:sys.exit(2)
data=json.loads(raw)
allowed={'issued','crl','disabled'}
if set(data) not in (allowed, allowed | {'permanent_crl'}):sys.exit(2)
if type(data['issued']) is not int or abs(time.time()-data['issued'])>60:sys.exit(2)
if not isinstance(data['disabled'],list) or len(data['disabled'])>10000:sys.exit(2)
if any(not isinstance(x,str) or not re.fullmatch('device-[a-f0-9]{24}',x) for x in data['disabled']):sys.exit(2)
if not isinstance(data['crl'],str) or len(data['crl'])>1500000:sys.exit(2)
perm_crl=data.get('permanent_crl')
if perm_crl is not None and (not isinstance(perm_crl,str) or len(perm_crl)>1500000):sys.exit(2)
lock_fd=os.open(root/'.revocation.lock',os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
with os.fdopen(lock_fd,'a') as lock_file:
 fcntl.flock(lock_file,fcntl.LOCK_EX)
 previous=root/'revocations.json'
 if previous.exists() and json.loads(previous.read_text())['issued']>data['issued']:sys.exit(2)
 tmp=root/f'devices.new.{os.getpid()}'
 tmp_perm=root/f'devices-permanent.new.{os.getpid()}'
 tmp_rev=root/f'revocations.new.{os.getpid()}'
 try:
  tmp.write_text(data['crl'])
  r=subprocess.run(['openssl','crl','-in',str(tmp),'-CAfile',str(root/'ca.pem'),'-verify','-noout'],capture_output=True,timeout=5)
  if r.returncode:sys.exit(2)
  if perm_crl is not None:
   tmp_perm.write_text(perm_crl)
   rp=subprocess.run(['openssl','crl','-in',str(tmp_perm),'-CAfile',str(root/'ca.pem'),'-verify','-noout'],capture_output=True,timeout=5)
   if rp.returncode:sys.exit(2)
   os.chmod(tmp_perm,0o644)
   os.replace(tmp_perm,root/'devices-permanent.pem')
  os.chmod(tmp,0o644)
  os.replace(tmp,root/'devices.pem')
  for stale in (root/'suspended.pem',root/'runtime-crl.pem',root/'x509crl'/'suspended.pem'):
   stale.unlink(missing_ok=True)
  tmp_rev.write_text(json.dumps({'issued':data['issued'],'disabled':data['disabled']}))
  os.replace(tmp_rev,previous)
 finally:
  tmp.unlink(missing_ok=True)
  tmp_perm.unlink(missing_ok=True)
  tmp_rev.unlink(missing_ok=True)
print('accepted')
