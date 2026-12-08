#!/usr/bin/python3
"""Operator entry point on HSVDS, called from the existing administrative SSH session."""
import argparse
import base64
import datetime
import json
import os
from pathlib import Path
import re
import socket
import time

ACTIVE = Path('/run/evgenium-live/active.json')
KEY = '/root/.ssh/evgenium-live-operator'


def cases():
    if not ACTIVE.exists():
        raise SystemExit('Сервис заявок сейчас недоступен.')
    return json.loads(ACTIVE.read_text())


def main():
    parser = argparse.ArgumentParser(description='Живые заявки Evgenium')
    sub = parser.add_subparsers(dest='command',required=True)
    sub.add_parser('list')
    for command in ('watch','join','close'):
        sub.add_parser(command).add_argument('id')
    args = parser.parse_args()
    if args.command=='list':
        rows = cases()
        if not rows: print('Открытых заявок нет.')
        for c in rows:
            status = ('телеметрия' if c['platform']=='android' else 'терминал готов' if c['session'] else 'ожидание клиента')
            print(c['id'], c['platform'], status)
        return
    if args.command=='close':
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(4)
            sock.connect('/run/evgenium-live/control.sock')
            sock.sendall(json.dumps(dict(op='operator-close',id=args.id)).encode()+b'\n')
            if not json.loads(sock.makefile('rb').readline(1024)).get('closed'):
                raise SystemExit('Открытая заявка не найдена.')
            print('Доступ закрыт.')
        return
    while True:
        case = next((c for c in cases() if c['id']==args.id), None)
        if not case: raise SystemExit('Заявка закрыта или номер неверен.')
        if args.command=='join':
            if case['platform']=='android': raise SystemExit('На телефоне доступна живая диагностика. Используйте watch.')
            session = case['session']
            if not re.fullmatch('[A-Za-z0-9]{1,64}',session): raise SystemExit('Клиент ещё не подтвердил терминал.')
            port = 19360+case['slot']
            node = base64.urlsafe_b64encode(f'127.0.0.1:{port}'.encode()).decode()
            os.execv('/usr/bin/ssh',['ssh','-F','/dev/null','-tt','-o','BatchMode=yes','-o','IdentitiesOnly=yes',
                '-o','HostKeyAlias=evgenium-live','-o','UserKnownHostsFile=/etc/evgenium-live/known_hosts',
                '-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','-o','ForwardAgent=no',
                '-i',KEY,'-p',str(port),'-l',session+':'+node,'127.0.0.1'])
        stamp = datetime.datetime.fromtimestamp(case['seen'],datetime.timezone.utc).isoformat(timespec='seconds')
        print(stamp, case['platform'], json.dumps(case['sample'],ensure_ascii=False), flush=True)
        time.sleep(5)


if __name__=='__main__':
    main()
