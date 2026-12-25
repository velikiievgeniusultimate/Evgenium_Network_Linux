#!/usr/bin/python3
"""Operator entry point on HSVDS, called from the existing administrative SSH session."""
import argparse
import base64
import datetime
import json
import http.client
import sys
import os
from pathlib import Path
import re
import socket
import time

ACTIVE = Path('/run/evgenium-live/active.json')
KEY = '/root/.ssh/evgenium-live-operator'


STANDBY_KEY = Path('/etc/evgenium-live/starfive')


def standby(action='list', ticket=None, *, strict=False):
    """Fixed HTTPS endpoint. The only permitted operator actions are list and close."""
    if not STANDBY_KEY.is_file():
        return []
    conn = http.client.HTTPSConnection('clbb-downloads.velikiievgenius.com', timeout=4)
    try:
        body = dict(action=action)
        if ticket is not None:
            body['id'] = ticket
        conn.request('POST', '/evgenium/v1/live-operator', json.dumps(body).encode(),
                     {'Content-Type': 'application/json', 'X-Evg-Operator': STANDBY_KEY.read_text().strip()})
        response = conn.getresponse()
        if response.status == 404:
            return []
        if response.status != 200:
            raise OSError('StarFive HTTP')
        data = json.loads(response.read(16385))
        if action == 'close':
            return data.get('closed') is True
        result = []
        for row in data['tickets']:
            if not re.fullmatch('sf-[a-f0-9]{16}', row['id']) or row['platform'] != 'android':
                raise ValueError('invalid ticket')
            result.append(dict(id=row['id'], platform='android', seen=int(row['seen']), sample=row['sample']))
        return result
    except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException):
        if ticket is not None or strict:
            raise SystemExit('StarFive сейчас недоступен.')
        print('Не удалось проверить резервные заявки StarFive.', file=sys.stderr)
        return []
    finally:
        conn.close()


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
        rows = cases() + standby()
        if not rows: print('Открытых заявок нет.')
        for c in rows:
            status = ('телеметрия' if c['platform']=='android' else 'терминал готов' if c['session'] else 'ожидание клиента')
            print(c['id'], c['platform'], status)
        return
    if args.id.startswith('sf-'):
        if not re.fullmatch('sf-[a-f0-9]{16}', args.id):
            raise SystemExit('Неверный номер заявки.')
        if args.command == 'join':
            raise SystemExit('На телефоне доступна только диагностика. Используйте watch.')
        if args.command == 'close':
            if not standby('close', args.id):
                raise SystemExit('Открытая заявка не найдена.')
            print('Доступ закрыт.')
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
        available = standby(strict=True) if args.id.startswith('sf-') else cases()
        case = next((c for c in available if c['id']==args.id), None)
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
