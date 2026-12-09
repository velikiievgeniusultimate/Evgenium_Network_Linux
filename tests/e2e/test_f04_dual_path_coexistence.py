"""F4: Live Server Dual-Path Coexistence (M2, R3) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

import starfive_dual_path_harness as sf_harness
from harness import REPO_ROOT
from harness.netns import generate_ephemeral_pki, run_in_netns
from harness.tags import feature, tier

RESERVED_LEGACY_PORTS = {443, 51820, 24550, 24570, 24571, 24578, 24579, 24580, 24581}


def _find_rust_deployment_scripts() -> list[Path]:
    candidates = []
    for base in (REPO_ROOT / "scripts", REPO_ROOT / "server", REPO_ROOT / "transport"):
        if base.is_dir():
            for p in base.rglob("*"):
                if p.is_file() and p.suffix in (".sh", ".service", ".py", ".md", ".toml"):
                    txt = p.read_text(encoding="utf-8", errors="ignore")
                    if "evgenium-tunnel-rs" in txt:
                        candidates.append(p)
    return candidates


class TestF04DualPathCoexistence(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F4")
    def test_t1_rust_tunnel_deployment_artifacts_exist_side_by_side(self) -> None:
        rust_toml = REPO_ROOT / "transport/evgenium-tunnel-rs/Cargo.toml"
        self.assertTrue(rust_toml.is_file(), "[AWAITING M2] Missing transport/evgenium-tunnel-rs/Cargo.toml")
        refs = _find_rust_deployment_scripts()
        deploy_refs = [p for p in refs if "scripts/" in str(p) or "server/" in str(p) or p.suffix == ".service"]
        self.assertGreater(len(deploy_refs), 0, "[AWAITING M2] Missing side-by-side server deployment scripts/units for evgenium-tunnel-rs")

    @tier(1)
    @feature("F4")
    def test_t1_rust_tunnel_ports_disjoint_from_legacy_production_ports(self) -> None:
        refs = _find_rust_deployment_scripts()
        if not refs:
            self.fail("[AWAITING M2] No evgenium-tunnel-rs deployment configuration found to audit port separation")
        configured_ports: set[int] = set()
        for p in refs:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r"(?:--listen|--remote|listen\s*=|port\s*=|0\.0\.0\.0:|127\.0\.0\.1:)(\d{2,5})", txt):
                configured_ports.add(int(m.group(1)))
        overlap = configured_ports & RESERVED_LEGACY_PORTS
        self.assertEqual(overlap, set(), f"Rust tunnel config overlaps legacy ports: {overlap}")

    @tier(1)
    @feature("F4")
    def test_t1_legacy_evgenium_tunnel_framing_and_alpn_preserved(self) -> None:
        go_main = (REPO_ROOT / "transport/evgenium-tunnel/main.go").read_text(encoding="utf-8")
        self.assertIn("evgenium/1", go_main)
        self.assertIn('"EVGT\\x00\\x01\\x00\\x00"', go_main)
        tls_py = (REPO_ROOT / "src/tls_transport.py").read_text(encoding="utf-8")
        self.assertIn("24571", tls_py)

    @tier(1)
    @feature("F4")
    def test_t1_netns_concurrent_legacy_and_rust_tunnel_coexistence(self) -> None:
        rust_toml = REPO_ROOT / "transport/evgenium-tunnel-rs/Cargo.toml"
        if not rust_toml.is_file():
            self.fail("[AWAITING M2] Cannot run dual-path coexistence until transport/evgenium-tunnel-rs exists")
        from test_f03_rust_tunnel import _find_or_build_rust_binary

        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_f04_coex_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import socket, ssl, subprocess, threading, time
def free_port(kind):
    s = socket.socket(socket.AF_INET, kind); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
echo_port = free_port(socket.SOCK_DGRAM)
rust_tls = free_port(socket.SOCK_STREAM)
rust_udp = free_port(socket.SOCK_DGRAM)
legacy_tls = free_port(socket.SOCK_STREAM)

# Legacy simulated TLS 1.3 evgenium/1 listener on separate port
ctx_s = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx_s.load_cert_chain({str(pki['server_cert'])!r}, {str(pki['server_key'])!r})
ctx_s.load_verify_locations({str(pki['ca_cert'])!r})
ctx_s.verify_mode = ssl.CERT_REQUIRED
ctx_s.set_alpn_protocols(['evgenium/1'])
leg_sock = socket.socket(); leg_sock.bind(('127.0.0.1', legacy_tls)); leg_sock.listen(2)
def leg_srv():
    conn, _ = leg_sock.accept()
    with ctx_s.wrap_socket(conn, server_side=True) as t:
        t.sendall(t.recv(64))
threading.Thread(target=leg_srv, daemon=True).start()

echo = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); echo.bind(('127.0.0.1', echo_port)); echo.settimeout(4)
srv = subprocess.Popen([
    {str(binary)!r}, '--mode', 'server', '--listen', f'127.0.0.1:{{rust_tls}}',
    '--remote', f'127.0.0.1:{{echo_port}}', '--cert', {str(pki['server_cert'])!r},
    '--key', {str(pki['server_key'])!r}, '--ca', {str(pki['ca_cert'])!r},
])
time.sleep(0.4)
cli = subprocess.Popen([
    {str(binary)!r}, '--mode', 'client', '--listen', f'127.0.0.1:{{rust_udp}}',
    '--remote', f'127.0.0.1:{{rust_tls}}', '--cert', {str(pki['client_cert'])!r},
    '--key', {str(pki['client_key'])!r}, '--ca', {str(pki['ca_cert'])!r},
])
try:
    time.sleep(0.5)
    # 1. Verify legacy evgenium/1 stream still works concurrently
    ctx_c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx_c.load_cert_chain({str(pki['client_cert'])!r}, {str(pki['client_key'])!r})
    ctx_c.load_verify_locations({str(pki['ca_cert'])!r})
    ctx_c.set_alpn_protocols(['evgenium/1'])
    with ctx_c.wrap_socket(socket.create_connection(('127.0.0.1', legacy_tls)), server_hostname='localhost') as lc:
        lc.sendall(b'EVGT-legacy-ok')
        assert lc.recv(64) == b'EVGT-legacy-ok'
    # 2. Verify new Rust tunnel datagram concurrently
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.settimeout(3)
    u.sendto(b'RUST-new-ok', ('127.0.0.1', rust_udp))
    pkt, peer = echo.recvfrom(1024); echo.sendto(pkt, peer)
    got, _ = u.recvfrom(1024)
    assert got == b'RUST-new-ok'
    print('DUAL_PATH_COEXISTENCE_OK')
finally:
    cli.terminate(); srv.terminate(); leg_sock.close()
    cli.wait(timeout=3); srv.wait(timeout=3)
"""
            cp = run_in_netns(code, timeout=25)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            self.assertIn("DUAL_PATH_COEXISTENCE_OK", cp.stdout)

    @tier(1)
    @feature("F4")
    def test_t1_starfive_dual_path_harness_dry_run_validates_coexistence(self) -> None:
        report = sf_harness.run_dry_run()
        self.assertTrue(report["ok"], report.get("errors"))
        self.assertTrue(report["simultaneous_coexistence"])

    @tier(1)
    @feature("F4")
    @unittest.skipUnless(os.environ.get("EVG_E2E_LIVE_STARFIVE") == "1", "Live StarFive test gated by EVG_E2E_LIVE_STARFIVE=1")
    def test_t1_live_starfive_dual_path_coexistence(self) -> None:
        report = sf_harness.run_live("external")
        self.assertTrue(report["ok"], f"Live StarFive dual-path failed: {report['errors']}")

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F4")
    def test_t2_harness_detects_codex_egress_mutation(self) -> None:
        before = {"tunnel_service": "active", "watchdog_timer": "active", "vpn_active": True,
                  "codex_egress_ip": "38.180.164.67", "host_direct_ip": "109.194.67.159", "firewall_sha256": "abc"}
        after = {**before, "codex_egress_ip": "109.194.67.159", "leaked_test_netns": []}
        errors = sf_harness.validate_snapshot_invariants(before, after)
        self.assertTrue(any("codex egress IP changed" in e for e in errors))

    @tier(2)
    @feature("F4")
    def test_t2_harness_detects_stopped_tunnel_service_or_watchdog(self) -> None:
        before = {"tunnel_service": "active", "watchdog_timer": "active", "vpn_active": True,
                  "codex_egress_ip": "38.180.164.67", "host_direct_ip": "109.194.67.159", "firewall_sha256": "abc"}
        after = {**before, "tunnel_service": "inactive", "watchdog_timer": "inactive"}
        errors = sf_harness.validate_snapshot_invariants(before, after)
        self.assertTrue(any("tunnel service disrupted" in e for e in errors))
        self.assertTrue(any("watchdog timer disrupted" in e for e in errors))

    @tier(2)
    @feature("F4")
    def test_t2_harness_detects_leaked_test_netns_and_firewall_change(self) -> None:
        before = {"tunnel_service": "active", "watchdog_timer": "active", "vpn_active": True,
                  "codex_egress_ip": "38.180.164.67", "host_direct_ip": "109.194.67.159", "firewall_sha256": "abc"}
        after = {**before, "firewall_sha256": "tampered", "leaked_test_netns": ["evg-e2e-999"]}
        errors = sf_harness.validate_snapshot_invariants(before, after)
        self.assertTrue(any("firewall rules mutated" in e for e in errors))
        self.assertTrue(any("not cleaned up" in e for e in errors))

    @tier(2)
    @feature("F4")
    def test_t2_legacy_go_tunnel_enforces_loopback_udp_constraint(self) -> None:
        go_main = (REPO_ROOT / "transport/evgenium-tunnel/main.go").read_text(encoding="utf-8")
        self.assertIn("udp_listener_must_be_loopback", go_main)
        self.assertIn("udp_peer_must_be_local", go_main)

    @tier(2)
    @feature("F4")
    def test_t2_dual_path_validator_rejects_partial_path_failure(self) -> None:
        report = sf_harness.run_dry_run()
        report["paths"]["new_rust_estonia"]["ok"] = False
        errors = sf_harness.validate_dual_path_result(report)
        self.assertTrue(any("new_rust_estonia" in e for e in errors))
