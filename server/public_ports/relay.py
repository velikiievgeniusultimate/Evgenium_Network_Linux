"""TLS terminates at the HSVDS front. Each authenticated control owns its listeners."""
import asyncio
import re
import secrets
import time

from public_port import PATH, UPGRADE, frame, message, read_frame, receive, send, tcp_bridge


async def authorize(token, device):
    reader, writer = await asyncio.open_unix_connection('/run/evgenium-wireguard/enroll.sock')
    try:
        await message(writer, dict(operation='port-authorize', token=token, device=device))
        reply = await asyncio.wait_for(receive(reader), 4)
        return reply.get('account') if reply.get('ok') else None
    finally:
        writer.close()


class Lease(asyncio.DatagramProtocol):
    def __init__(self, server, control):
        self.server = server
        self.control = control
        self.tcp = self.udp = None
        self.tasks = set()
        self.queues = {}
        self.closed = False

    def track(self, coro):
        task = asyncio.create_task(coro)
        self.server.active_peers += 1
        self.tasks.add(task)
        def finished(peer):
            self.tasks.discard(peer)
            self.server.active_peers -= 1
        task.add_done_callback(finished)

    def full(self):
        return self.closed or len(self.tasks) >= 48 or self.server.active_peers >= 128

    async def rendezvous(self, protocol):
        ticket = secrets.token_urlsafe(32)
        ready = asyncio.get_running_loop().create_future()
        self.server.pending[ticket] = ready
        try:
            await message(self.control, dict(join=ticket, protocol=protocol))
            return await asyncio.wait_for(ready, 10)
        except BaseException:
            if ready.done() and not ready.cancelled():
                ready.result()[1].close()
            raise
        finally:
            self.server.pending.pop(ticket, None)

    def accept(self, reader, writer):
        if self.full():
            writer.close()
            return

        async def bridge():
            try:
                peer, remote = await self.rendezvous('tcp')
                await tcp_bridge(reader, writer, peer, remote)
            except (OSError, EOFError, asyncio.TimeoutError):
                pass
            finally:
                writer.close()

        self.track(bridge())

    def datagram_received(self, data, addr):
        if self.closed:
            return
        queue = self.queues.get(addr)
        if queue is None:
            if self.full():
                return
            queue = self.queues[addr] = asyncio.Queue(4)
            self.track(self.udp_peer(addr, queue))
        if not queue.full():
            queue.put_nowait(data)

    async def udp_peer(self, addr, queue):
        writer = None
        tasks = []
        try:
            reader, writer = await self.rendezvous('udp')
            async def incoming():
                while True:
                    await frame(writer, await asyncio.wait_for(queue.get(), 90))
            async def outgoing():
                while True:
                    self.udp.sendto(await read_frame(reader), addr)
            tasks = [asyncio.create_task(f()) for f in (incoming, outgoing)]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except (OSError, EOFError, asyncio.TimeoutError):
            pass
        finally:
            self.queues.pop(addr, None)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if writer:
                writer.close()

    async def bind(self, host, port, protocol):
        if protocol in ('tcp','both'):
            self.tcp = await asyncio.start_server(self.accept, host, port, backlog=32)
        if protocol in ('udp','both'):
            self.udp, _ = await asyncio.get_running_loop().create_datagram_endpoint(lambda: self, local_addr=(host, port))

    def close(self):
        self.closed = True
        for listener in (self.tcp, self.udp):
            if listener:
                listener.close()
        for task in self.tasks:
            task.cancel()


class Relay:
    def __init__(self, auth=authorize, host='0.0.0.0'):
        self.auth = auth
        self.host = host
        self.leases = {}
        self.ports = set()
        self.pending = {}
        self.authenticating = 0
        self.active_peers = 0

    async def handle(self, reader, writer):
        handed_off = False
        try:
            headers = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 5)
            lines = headers.lower().split(b'\r\n')
            if lines[0] != f'get {PATH} http/1.1'.encode() or f'upgrade: {UPGRADE}'.encode() not in lines:
                return
            await send(writer, f'HTTP/1.1 101 Switching Protocols\r\nConnection: Upgrade\r\nUpgrade: {UPGRADE}\r\n\r\n'.encode())
            request = await asyncio.wait_for(receive(reader), 5)
            if not isinstance(request, dict):
                return
            if 'join' in request:
                ready = self.pending.pop(request['join'], None)
                if ready and not ready.done():
                    ready.set_result((reader, writer))
                    handed_off = True
                return
            await self.open(request, reader, writer)
        except (EOFError, OSError, ValueError, TypeError, KeyError, asyncio.TimeoutError, asyncio.LimitOverrunError):
            pass
        finally:
            if not handed_off:
                writer.close()

    async def open(self, request, reader, writer):
        token, device, protocol = (request.get(k) for k in ('token','device','protocol'))
        if self.authenticating >= 12 or not isinstance(token,str) or not re.fullmatch(r'EVN1-[\w-]{43}', token, re.ASCII) or not isinstance(device,str) or not re.fullmatch('[a-f0-9]{32}',device) or protocol not in ('tcp','udp','both'):
            await message(writer, {'error':'denied'})
            return
        self.authenticating += 1
        try:
            owner = await self.auth(token, device)
        finally:
            self.authenticating -= 1
        if not owner:
            await message(writer, {'error':'denied'})
            return
        key = (owner, device)
        if key in self.leases or len(self.leases) >= 100 or sum(k[0] == owner for k in self.leases) >= 12:
            await message(writer, {'error':'busy'})
            return
        lease = self.leases[key] = Lease(self, writer)
        port = None
        try:
            available = list(set(range(32000,32200)) - self.ports)
            secrets.SystemRandom().shuffle(available)
            for candidate in available:
                if candidate in self.ports:
                    continue
                self.ports.add(candidate)
                try:
                    await lease.bind(self.host, candidate, protocol)
                    port = candidate
                    break
                except OSError:
                    lease.close()
                    self.ports.discard(candidate)
                    lease = self.leases[key] = Lease(self, writer)
            if port is None:
                await message(writer, {'error':'busy'})
                return
            await message(writer, {'port':port})
            last_check = time.monotonic()
            while True:
                await message(writer, {'ping':True})
                if await asyncio.wait_for(receive(reader), 20) != {'pong':True}:
                    break
                if time.monotonic()-last_check >= 25:
                    if await self.auth(token, device) != owner:
                        break
                    last_check = time.monotonic()
                # Wake on control EOF as soon as the owner closes the port.
                try:
                    await asyncio.wait_for(reader.readexactly(1), 8)
                    break
                except asyncio.TimeoutError:
                    pass
        finally:
            lease.close()
            self.leases.pop(key, None)
            self.ports.discard(port)


async def main():
    server = await asyncio.start_server(Relay().handle, '127.0.0.1', 9094, limit=8192)
    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    asyncio.run(main())
