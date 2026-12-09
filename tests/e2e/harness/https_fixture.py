"""Ephemeral local HTTPS fixture server and stalling TCP server for E2E tests."""
from __future__ import annotations

import http.server
import ssl
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable


def create_tls_cert(out_dir: Path, cn: str = "127.0.0.1", extra_dns: tuple[str, ...] = ("localhost",)) -> tuple[Path, Path]:
    """Generate a self-signed CA/server certificate using openssl for local HTTPS fixtures."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cert_path = out_dir / "server.crt"
    key_path = out_dir / "server.key"
    cfg_path = out_dir / "openssl.cnf"
    san_items = ["IP:127.0.0.1", *[f"DNS:{name}" for name in extra_dns]]
    cfg_path.write_text(
        "[req]\n"
        "distinguished_name=dn\n"
        "x509_extensions=v3_req\n"
        "prompt=no\n"
        "[dn]\n"
        f"CN={cn}\n"
        "[v3_req]\n"
        "basicConstraints=CA:TRUE\n"
        "keyUsage=critical,digitalSignature,keyEncipherment,keyCertSign\n"
        "extendedKeyUsage=serverAuth\n"
        f"subjectAltName={','.join(san_items)}\n"
    )
    cp = subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(key_path),
            "-out",
            str(cert_path),
            "-days",
            "2",
            "-config",
            str(cfg_path),
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if cp.returncode != 0:
        raise RuntimeError(f"openssl cert generation failed: {cp.stderr}")
    return cert_path, key_path


class EphemeralHttpsServer:
    """Serves a static or dynamic route map over HTTPS on 127.0.0.1:<ephemeral_port>."""

    def __init__(
        self,
        routes: dict[str, tuple[int, str, bytes]] | None = None,
        handler_fn: Callable[[str, dict[str, str]], tuple[int, dict[str, str], bytes]] | None = None,
        extra_dns: tuple[str, ...] = ("localhost", "raw.githubusercontent.com", "github.com"),
    ) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="evg_e2e_https_")
        self._tmp = Path(self._tmpdir.name)
        self.cert_path, self.key_path = create_tls_cert(self._tmp, extra_dns=extra_dns)
        self.routes = dict(routes or {})
        self.handler_fn = handler_fn
        self.requests: list[tuple[str, str]] = []
        outer = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, _fmt: str, *_args: object) -> None:
                return

            def do_HEAD(self) -> None:
                self._serve(head_only=True)

            def do_GET(self) -> None:
                self._serve(head_only=False)

            def _serve(self, *, head_only: bool) -> None:
                outer.requests.append((self.command, self.path))
                if outer.handler_fn is not None:
                    status, hdrs, body = outer.handler_fn(self.path, dict(self.headers))
                elif self.path in outer.routes:
                    status, ctype, body = outer.routes[self.path]
                    hdrs = {"Content-Type": ctype}
                else:
                    status, hdrs, body = 404, {"Content-Type": "text/plain"}, b"not found"
                self.send_response(status)
                for k, v in hdrs.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(body)

        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=str(self.cert_path), keyfile=str(self.key_path))
        self._httpd.socket = ctx.wrap_socket(self._httpd.socket, server_side=True)
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralHttpsServer":
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=2)
        self._tmpdir.cleanup()

    def url(self, path: str, host: str = "127.0.0.1") -> str:
        return f"https://{host}:{self.port}{path}"


class SlowChunkHttpsServer:
    """Serves a payload in chunks with optional delay/stall to test inactivity vs total timeout."""

    def __init__(self, payload: bytes, chunk_size: int = 1024, chunk_delay: float = 0.0, stall_after: int | None = None) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="evg_e2e_slow_")
        self.cert_path, self.key_path = create_tls_cert(Path(self._tmpdir.name))
        self.payload = payload
        self.chunk_size = chunk_size
        self.chunk_delay = chunk_delay
        self.stall_after = stall_after
        self._stop = threading.Event()
        outer = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, _fmt: str, *_args: object) -> None:
                return

            def do_GET(self) -> None:
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(outer.payload)))
                self.end_headers()
                sent = 0
                try:
                    for offset in range(0, len(outer.payload), outer.chunk_size):
                        if outer._stop.is_set():
                            return
                        if outer.stall_after is not None and sent >= outer.stall_after:
                            outer._stop.wait(timeout=10.0)
                            return
                        part = outer.payload[offset : offset + outer.chunk_size]
                        self.wfile.write(part)
                        self.wfile.flush()
                        sent += len(part)
                        if outer.chunk_delay > 0:
                            time.sleep(outer.chunk_delay)
                except (BrokenPipeError, ConnectionResetError):
                    return

        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=str(self.cert_path), keyfile=str(self.key_path))
        self._httpd.socket = ctx.wrap_socket(self._httpd.socket, server_side=True)
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    def __enter__(self) -> "SlowChunkHttpsServer":
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._stop.set()
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=2)
        self._tmpdir.cleanup()
