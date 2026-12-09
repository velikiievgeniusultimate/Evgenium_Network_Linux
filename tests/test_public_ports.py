import asyncio
import contextlib
import errno
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'server/public_ports')]
import public_port as client
from relay import Relay


class PublicPortTest(unittest.IsolatedAsyncioTestCase):
    async def test_token_public_tcp_udp_and_close(self):
        token = 'EVN1-'+'a'*43
        device = '1'*32
        async def auth(t, d):
            return 'test' if (t,d) == (token,device) else None

        relay = Relay(auth, '127.0.0.1')
        front = await asyncio.start_server(relay.handle,'127.0.0.1',0)
        async def dial(ctx, request):
            reader, writer = await asyncio.open_connection('127.0.0.1',front.sockets[0].getsockname()[1])
            await client.send(writer,f'GET {client.PATH} HTTP/1.1\r\nConnection: Upgrade\r\nUpgrade: {client.UPGRADE}\r\n\r\n'.encode())
            self.assertIn(b'101', await reader.readuntil(b'\r\n\r\n'))
            await client.message(writer,request)
            return reader,writer

        async def echo(r,w):
            data = await r.read()
            w.write(data)
            await w.drain()
            w.close()

        class Echo(asyncio.DatagramProtocol):
            def connection_made(self, transport):
                self.transport = transport
            def datagram_received(self, data, addr):
                self.transport.sendto(data,addr)
        loop = asyncio.get_running_loop()
        for _ in range(64):
            service = await asyncio.start_server(echo,'127.0.0.1',0)
            local = service.sockets[0].getsockname()[1]
            try:
                udp, _ = await loop.create_datagram_endpoint(Echo,local_addr=('127.0.0.1',local))
                break
            except OSError as exc:
                service.close()
                await service.wait_closed()
                if exc.errno != errno.EADDRINUSE:
                    raise
        else:
            raise RuntimeError('Failed to acquire a free TCP+UDP port on 127.0.0.1')
        try:
            with patch.object(client,'channel',dial):
                with self.assertRaises(ValueError):
                    await client.open_port('EVN1-'+'b'*43,device,local,'both',self.fail)
                self.assertFalse(relay.ports)
                ready = loop.create_future()
                app = asyncio.create_task(client.open_port(token,device,local,'both',ready.set_result))
                try:
                    address = await asyncio.wait_for(ready,3)
                    port = int(address.split(':')[1])
                    with self.assertRaises(ValueError):
                        await client.open_port(token,device,local,'both',self.fail)
                    r,w = await asyncio.open_connection('127.0.0.1',port)
                    payload=os.urandom(95000)
                    w.write(payload)
                    w.write_eof()
                    self.assertEqual(await asyncio.wait_for(r.read(),5),payload)
                    w.close()
                    import socket
                    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                        sock.setblocking(False)
                        await loop.sock_sendto(sock,b'game',('127.0.0.1',port))
                        self.assertEqual((await asyncio.wait_for(loop.sock_recvfrom(sock,2048),5))[0],b'game')
                finally:
                    app.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await app
                for _ in range(50):
                    if not relay.ports: break
                    await asyncio.sleep(.02)
                self.assertFalse(relay.ports)
                with self.assertRaises(OSError):
                    await asyncio.open_connection('127.0.0.1',port)
        finally:
            udp.close()
            service.close()
            front.close()
            await service.wait_closed()
            await front.wait_closed()
