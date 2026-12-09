"""F3: Rust Core Tunnel evgenium-tunnel-rs (M2) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT
from harness.netns import generate_ephemeral_pki, run_in_netns
from harness.tags import feature, tier

RUST_DIR = REPO_ROOT / "transport/evgenium-tunnel-rs"


def _find_or_build_rust_binary() -> Path:
    cargo_toml = RUST_DIR / "Cargo.toml"
    if not cargo_toml.is_file():
        raise AssertionError(f"[AWAITING M2] Missing Rust tunnel crate: {cargo_toml}")
    cp = subprocess.run(
        ["cargo", "build", "--manifest-path", str(cargo_toml)],
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if cp.returncode != 0:
        raise AssertionError(f"cargo build failed:\n{cp.stdout}\n{cp.stderr}")
    for candidate in (
        RUST_DIR / "target/debug/evgenium-tunnel-rs",
        RUST_DIR / "target/release/evgenium-tunnel-rs",
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    raise AssertionError("evgenium-tunnel-rs binary not produced by cargo build")


class TestF03RustTunnel(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F3")
    def test_t1_rust_tunnel_crate_builds_cleanly(self) -> None:
        binary = _find_or_build_rust_binary()
        self.assertTrue(binary.is_file())

    @tier(1)
    @feature("F3")
    def test_t1_rust_tunnel_cli_contract_flags_supported(self) -> None:
        binary = _find_or_build_rust_binary()
        cp = subprocess.run([str(binary), "--help"], capture_output=True, text=True, timeout=10, check=False)
        out = cp.stdout + cp.stderr
        self.assertEqual(cp.returncode, 0, out)
        for flag in ("--mode", "--listen", "--remote", "--cert", "--key", "--ca"):
            self.assertIn(flag, out, f"Missing required CLI flag {flag}")

    @tier(1)
    @feature("F3")
    def test_t1_rust_tunnel_cargo_tests_pass(self) -> None:
        cargo_toml = RUST_DIR / "Cargo.toml"
        if not cargo_toml.is_file():
            self.fail(f"[AWAITING M2] Missing Rust tunnel crate: {cargo_toml}")
        cp = subprocess.run(
            ["cargo", "test", "--manifest-path", str(cargo_toml)],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    @tier(1)
    @feature("F3")
    def test_t1_rust_tunnel_mtls_loopback_datagram_roundtrip_in_netns(self) -> None:
        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_f03_pki_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import hashlib, os, socket, subprocess, time
def free_udp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p
def free_tcp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p
echo_port = free_udp_port()
tls_port = free_tcp_port()
cli_udp_port = free_udp_port()
# UDP echo backend simulating target WireGuard/IKEv2 peer
echo = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
echo.bind(('127.0.0.1', echo_port))
echo.settimeout(5)

srv_proc = subprocess.Popen([
    {str(binary)!r}, '--mode', 'server',
    '--listen', f'127.0.0.1:{{tls_port}}',
    '--remote', f'127.0.0.1:{{echo_port}}',
    '--cert', {str(pki['server_cert'])!r},
    '--key', {str(pki['server_key'])!r},
    '--ca', {str(pki['ca_cert'])!r},
])
time.sleep(0.4)
cli_proc = subprocess.Popen([
    {str(binary)!r}, '--mode', 'client',
    '--listen', f'127.0.0.1:{{cli_udp_port}}',
    '--remote', f'127.0.0.1:{{tls_port}}',
    '--cert', {str(pki['client_cert'])!r},
    '--key', {str(pki['client_key'])!r},
    '--ca', {str(pki['ca_cert'])!r},
])
try:
    time.sleep(0.5)
    # Wait for one echo roundtrip in separate thread-less loop
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.settimeout(3)
    for i in range(25):
        payload = f'evg-pkt-{{i:03d}}-'.encode() + os.urandom(256)
        sender.sendto(payload, ('127.0.0.1', cli_udp_port))
        pkt, peer = echo.recvfrom(4096)
        echo.sendto(pkt, peer)
        got, _ = sender.recvfrom(4096)
        assert hashlib.sha256(got).digest() == hashlib.sha256(payload).digest()
    print('RUST_TUNNEL_ROUNDTRIP_OK')
finally:
    cli_proc.terminate(); srv_proc.terminate()
    cli_proc.wait(timeout=3); srv_proc.wait(timeout=3)
"""
            cp = run_in_netns(code, timeout=30)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("RUST_TUNNEL_ROUNDTRIP_OK", cp.stdout)

    @tier(1)
    @feature("F3")
    def test_t1_rust_tunnel_metrics_endpoint_reports_counters(self) -> None:
        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_f03_metrics_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import socket, subprocess, time, urllib.request
def free_tcp():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
tls_port = free_tcp()
metrics_port = free_tcp()
proc = subprocess.Popen([
    {str(binary)!r}, '--mode', 'server',
    '--listen', f'127.0.0.1:{{tls_port}}',
    '--remote', '127.0.0.1:4500',
    '--cert', {str(pki['server_cert'])!r},
    '--key', {str(pki['server_key'])!r},
    '--ca', {str(pki['ca_cert'])!r},
    '--metrics', f'127.0.0.1:{{metrics_port}}',
])
try:
    time.sleep(0.5)
    with urllib.request.urlopen(f'http://127.0.0.1:{{metrics_port}}/metrics', timeout=3) as r:
        body = r.read().decode()
        assert len(body) > 0
    print('METRICS_OK')
finally:
    proc.terminate(); proc.wait(timeout=3)
"""
            cp = run_in_netns(code, timeout=20)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("METRICS_OK", cp.stdout)

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F3")
    def test_t2_rust_tunnel_rejects_untrusted_rogue_client_cert(self) -> None:
        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_f03_rogue_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import socket, subprocess, time
def free_port(kind):
    s = socket.socket(socket.AF_INET, kind); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
echo_port = free_port(socket.SOCK_DGRAM)
tls_port = free_port(socket.SOCK_STREAM)
cli_udp = free_port(socket.SOCK_DGRAM)
echo = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); echo.bind(('127.0.0.1', echo_port)); echo.settimeout(1.2)
srv = subprocess.Popen([
    {str(binary)!r}, '--mode', 'server', '--listen', f'127.0.0.1:{{tls_port}}',
    '--remote', f'127.0.0.1:{{echo_port}}', '--cert', {str(pki['server_cert'])!r},
    '--key', {str(pki['server_key'])!r}, '--ca', {str(pki['ca_cert'])!r},
])
time.sleep(0.4)
cli = subprocess.Popen([
    {str(binary)!r}, '--mode', 'client', '--listen', f'127.0.0.1:{{cli_udp}}',
    '--remote', f'127.0.0.1:{{tls_port}}', '--cert', {str(pki['rogue_cert'])!r},
    '--key', {str(pki['rogue_key'])!r}, '--ca', {str(pki['ca_cert'])!r},
])
try:
    time.sleep(0.4)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.sendto(b'rogue-should-not-pass', ('127.0.0.1', cli_udp))
    try:
        echo.recvfrom(1024)
        raise AssertionError('Rogue certificate was accepted!')
    except socket.timeout:
        print('ROGUE_REJECTED_OK')
finally:
    cli.terminate(); srv.terminate(); cli.wait(timeout=3); srv.wait(timeout=3)
"""
            cp = run_in_netns(code, timeout=20)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("ROGUE_REJECTED_OK", cp.stdout)

    @tier(2)
    @feature("F3")
    def test_t2_rust_tunnel_missing_cert_exits_nonzero(self) -> None:
        binary = _find_or_build_rust_binary()
        cp = subprocess.run(
            [
                str(binary),
                "--mode",
                "server",
                "--listen",
                "127.0.0.1:0",
                "--remote",
                "127.0.0.1:4500",
                "--cert",
                "/nonexistent/cert.pem",
                "--key",
                "/nonexistent/key.pem",
                "--ca",
                "/nonexistent/ca.pem",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertNotEqual(cp.returncode, 0)

    @tier(2)
    @feature("F3")
    def test_t2_rust_tunnel_port_in_use_fails_cleanly(self) -> None:
        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_f03_busy_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import socket, subprocess
s = socket.socket(); s.bind(('127.0.0.1', 0)); s.listen(1)
port = s.getsockname()[1]
cp = subprocess.run([
    {str(binary)!r}, '--mode', 'server', '--listen', f'127.0.0.1:{{port}}',
    '--remote', '127.0.0.1:4500', '--cert', {str(pki['server_cert'])!r},
    '--key', {str(pki['server_key'])!r}, '--ca', {str(pki['ca_cert'])!r},
], capture_output=True, text=True, timeout=5)
s.close()
assert cp.returncode != 0
print('PORT_BUSY_FAIL_OK')
"""
            cp = run_in_netns(code, timeout=15)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    @tier(2)
    @feature("F3")
    def test_t2_rust_tunnel_survives_malformed_tcp_frame_noise(self) -> None:
        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_f03_noise_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import socket, subprocess, time
s0 = socket.socket(); s0.bind(('127.0.0.1', 0)); port = s0.getsockname()[1]; s0.close()
srv = subprocess.Popen([
    {str(binary)!r}, '--mode', 'server', '--listen', f'127.0.0.1:{{port}}',
    '--remote', '127.0.0.1:4500', '--cert', {str(pki['server_cert'])!r},
    '--key', {str(pki['server_key'])!r}, '--ca', {str(pki['ca_cert'])!r},
])
try:
    time.sleep(0.4)
    with socket.create_connection(('127.0.0.1', port), timeout=3) as junk:
        junk.sendall(b'GET / HTTP/1.1\\r\\n\\r\\n' + b'\\xff' * 512)
    time.sleep(0.3)
    assert srv.poll() is None, 'Server crashed on malformed TCP noise'
    print('NOISE_RESILIENCE_OK')
finally:
    srv.terminate(); srv.wait(timeout=3)
"""
            cp = run_in_netns(code, timeout=15)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    @tier(2)
    @feature("F3")
    def test_t2_rust_tunnel_graceful_sigterm_exit(self) -> None:
        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_f03_term_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import socket, subprocess, time
s0 = socket.socket(); s0.bind(('127.0.0.1', 0)); port = s0.getsockname()[1]; s0.close()
srv = subprocess.Popen([
    {str(binary)!r}, '--mode', 'server', '--listen', f'127.0.0.1:{{port}}',
    '--remote', '127.0.0.1:4500', '--cert', {str(pki['server_cert'])!r},
    '--key', {str(pki['server_key'])!r}, '--ca', {str(pki['ca_cert'])!r},
])
time.sleep(0.4)
srv.terminate()
rc = srv.wait(timeout=5)
assert rc is not None
print('SIGTERM_OK')
"""
            cp = run_in_netns(code, timeout=15)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
