"""Evgenium public port client. The parent owns the control channel via stdin."""
import asyncio
import contextlib
import json
import os
import socket
import ssl
import struct
import sys
import threading

HOST = 'connect.velikiievgenius.com'
PUBLIC_IP = '195.209.211.163'
PATH = '/api/public-port/tunnel'
UPGRADE = 'evgenium-port-v1'


async def send(writer, data):
    writer.write(data)
    await writer.drain()


async def message(writer, value):
    await send(writer, json.dumps(value, separators=(',', ':')).encode() + b'\n')


async def receive(reader):
    line = await reader.readline()
    if not line or len(line) > 1024:
        raise ConnectionError('control channel closed')
    return json.loads(line)


async def frame(writer, payload):
    await send(writer, struct.pack('!H', len(payload)) + payload)


async def read_frame(reader):
    length, = struct.unpack('!H', await reader.readexactly(2))
    return await reader.readexactly(length)


async def tcp_bridge(raw_reader, raw_writer, tunnel_reader, tunnel_writer):
    async def upload():
        while True:
            block = await raw_reader.read(32768)
            await frame(tunnel_writer, block)
            if not block:
                return

    async def download():
        while True:
            block = await read_frame(tunnel_reader)
            if not block:
                raw_writer.write_eof()
                return
            await send(raw_writer, block)

    tasks = [asyncio.create_task(f()) for f in (upload, download)]
    try:
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        raw_writer.close()
        tunnel_writer.close()
        await asyncio.gather(*tasks, return_exceptions=True)


async def channel(ctx, request):
    reader, writer = await asyncio.open_connection(HOST, 443, ssl=ctx, server_hostname=HOST, limit=8192)
    try:
        headers = f'GET {PATH} HTTP/1.1\r\nHost: {HOST}\r\nConnection: Upgrade\r\nUpgrade: {UPGRADE}\r\n\r\n'
        await send(writer, headers.encode('ascii'))
        reply = await reader.readuntil(b'\r\n\r\n')
        if reply.split(b' ', 2)[1] != b'101':
            raise ConnectionError('Сервис открытия портов недоступен.')
        await message(writer, request)
        return reader, writer
    except BaseException:
        writer.close()
        raise


async def serve_peer(ctx, instruction, local):
    reader, writer = await asyncio.wait_for(channel(ctx, {'join': instruction['join']}), 8)
    try:
        if instruction['protocol'] == 'tcp':
            local_reader, local_writer = await asyncio.wait_for(asyncio.open_connection('127.0.0.1', local), 5)
            await tcp_bridge(local_reader, local_writer, reader, writer)
        else:
            loop = asyncio.get_running_loop()
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                udp.connect(('127.0.0.1', local))
                udp.setblocking(False)

                async def responses():
                    while True:
                        await frame(writer, await loop.sock_recv(udp, 65535))

                responder = asyncio.create_task(responses())
                try:
                    while True:
                        await loop.sock_sendall(udp, await read_frame(reader))
                finally:
                    responder.cancel()
                    await asyncio.gather(responder, return_exceptions=True)
    finally:
        writer.close()


async def open_port(token, device, local, protocol, ready):
    if type(local) is not int or not 1 <= local <= 65535 or protocol not in ('tcp','udp','both'):
        raise ValueError('Укажите локальный порт от 1 до 65535.')
    ctx = ssl.create_default_context()
    reader, writer = await asyncio.wait_for(channel(ctx, dict(token=token, device=device, protocol=protocol)), 12)
    peers = set()

    async def relay(instruction):
        with contextlib.suppress(OSError, EOFError, ValueError, asyncio.TimeoutError):
            await serve_peer(ctx, instruction, local)

    try:
        reply = await asyncio.wait_for(receive(reader), 10)
        port = reply.get('port')
        if type(port) is not int or not 32000 <= port <= 32199:
            raise ValueError({'denied':'Токен или устройство не подтверждены.', 'busy':'Для устройства уже открыт порт или достигнут лимит.'}.get(reply.get('error'), 'HSVDS не смог открыть порт.'))
        ready(f'{PUBLIC_IP}:{port}')
        while True:
            item = await asyncio.wait_for(receive(reader), 45)
            if item.get('ping'):
                await message(writer, {'pong': True})
            elif len(peers) < 64:
                task = asyncio.create_task(relay(item))
                peers.add(task)
                task.add_done_callback(peers.discard)
    finally:
        writer.close()
        for task in peers:
            task.cancel()
        await asyncio.gather(*peers, return_exceptions=True)


def run_owned(token, device, port, protocol):
    def watch_parent():
        sys.stdin.buffer.read(1)
        os._exit(0)

    threading.Thread(target=watch_parent, daemon=True).start()
    asyncio.run(open_port(token, device, port, protocol, lambda address: print(address, flush=True)))


if __name__ == '__main__':
    try:
        value = json.loads(sys.stdin.buffer.readline(2048))
        run_owned(value['token'], value['device'], value['port'], value['protocol'])
    except (ValueError, KeyError, OSError, EOFError, asyncio.TimeoutError) as error:
        print(str(error) if isinstance(error, ValueError) else 'Связь с HSVDS прервана.', file=sys.stderr, flush=True)
        sys.exit(1)
