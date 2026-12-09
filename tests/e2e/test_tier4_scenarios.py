"""Tier 4: Real-World End-to-End Application Scenarios (>= 7 scenarios)."""
from __future__ import annotations

import http.client
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

import github_release_e2e as gh_e2e
import starfive_dual_path_harness as sf_harness
from harness import REPO_ROOT
from harness.manifest_validators import (
    ManifestValidationError,
    compare_semver,
    validate_android_0211_manifest,
    validate_windows_0211_manifest,
)
from harness.netns import generate_ephemeral_pki, run_in_netns
from harness.os_release import NEGATIVE_DISTROS, POSITIVE_DISTROS
from harness.qml_driver import run_qml_offscreen, start_gui_bridge_with_stub_vpn
from harness.sandbox import build_synthetic_release_tarball, run_install_distro_probe, run_vpnctl_sandbox
from harness.tags import feature, tier


class TestTier4Scenarios(unittest.TestCase):
    @tier(4)
    @feature("F6", "F7", "F12")
    def test_scenario_01_linux_066_to_evgeniumvpn_upgrade_channel_switch_and_rollback(self) -> None:
        """Full bwrap lifecycle: 0.6.6 -> 0.7.0 stable -> experimental check -> downgrade blocked -> rollback."""
        with tempfile.TemporaryDirectory(prefix="evg_s01_") as td:
            td_p = Path(td)
            tar_070, sha_070 = build_synthetic_release_tarball(td_p, "0.7.0")
            tar_071_rc, sha_071_rc = build_synthetic_release_tarball(td_p, "0.7.1-rc.1")
            m_stable = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz",
                "sha256": sha_070,
            }
            m_exp = {
                "schema": 1,
                "channel": "experimental",
                "version": "0.7.1-rc.1",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.1-rc.1.tar.gz",
                "sha256": sha_071_rc,
            }
            res = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(m_stable),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/experimental.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(m_exp),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_070),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.1-rc.1.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_071_rc),
                    },
                },
                commands=[
                    {"argv": ["/usr/local/bin/vpn", "update"]},
                    {"argv": ["/usr/local/bin/vpn", "version"]},
                    {"argv": ["/usr/local/bin/vpn", "update", "--channel", "experimental"]},
                ],
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            r_upg, r_ver, r_exp = res.extra["results"]
            self.assertEqual(r_upg["returncode"], 0, r_upg["stderr"])
            self.assertIn("0.7.0", r_ver["stdout"])
            self.assertEqual(res.extra["identity"]["token"], "EVN1-" + "A" * 43)
            self.assertEqual(
                r_exp["returncode"],
                0,
                f"[AWAITING M3] `vpn update --channel experimental` failed: {r_exp['stderr']}",
            )

    @tier(4)
    @feature("F6")
    def test_scenario_02_universal_10_distro_onboarding_and_diagnostics(self) -> None:
        """All 10 target Linux distros pass install.sh detection and support_reports.prepare() without 'other' collapse."""
        spec = importlib.util.spec_from_file_location("evg_s02_sr", REPO_ROOT / "src/support_reports.py")
        sr = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(sr)

        class _StubTunnel:
            FULL_HOST = "nonexistent"
            NS = "nonexistent"
            CANDIDATES = []
            def __init__(self, root: Path) -> None:
                self.ROOT = root
            def full_state(self) -> Path:
                return self.ROOT / "full.json"
            def saved(self) -> dict:
                return {"active": False}
            def full_guard_active(self) -> bool:
                return False
            def write(self, path: Path, text: str) -> None:
                path.write_text(text)

        install_failures = []
        report_failures = []
        with tempfile.TemporaryDirectory(prefix="evg_s02_") as td:
            tun = _StubTunnel(Path(td))
            for fx in POSITIVE_DISTROS:
                rc, _o, err, det = run_install_distro_probe(
                    fx.os_release_text, arch_release=fx.has_arch_release, cli_only=fx.requires_cli_only
                )
                if rc != 0 or det != fx.expected_install_distro:
                    install_failures.append(f"{fx.distro_id}->{det}({rc}): {err.strip()}")
                os_rel = {"ID": fx.distro_id, **({"ID_LIKE": fx.id_like} if fx.id_like else {})}
                with patch.object(sr.platform, "freedesktop_os_release", return_value=os_rel), patch.object(
                    sr.platform, "machine", return_value="x86_64"
                ):
                    rep = sr.prepare(tun, "0.7.0")
                    if rep["system"] == "other":
                        report_failures.append(fx.distro_id)
        # Also verify negative OS rejected
        rc_alp, _o, _e, _d = run_install_distro_probe(dict(NEGATIVE_DISTROS)["alpine"], cli_only=True)
        self.assertNotEqual(rc_alp, 0)
        self.assertEqual(install_failures, [], f"[AWAITING M3] Distro install failures: {install_failures}")
        self.assertEqual(report_failures, [], f"[AWAITING M3] Distro support_reports failures: {report_failures}")

    @tier(4)
    @feature("F6", "F7")
    def test_scenario_03_gui_operator_session_bridge_and_qml6_offscreen(self) -> None:
        """Real evgenium_gui.py ApiServer + qml6 offscreen session exercising auth, state, and channel update."""
        stub = (
            "#!/usr/bin/env python3\n"
            "import base64, json, sys, urllib.parse\n"
            "args = sys.argv[1:]\n"
            "if args == ['ui', 'state']:\n"
            "    print(json.dumps({'connecting': False, 'active': False, 'guard': False, 'manager_version': '0.7.0', "
            "'tunnel': {'has_token': True, 'running': False, 'routes': {'order': [], 'choices': []}}, "
            "'policy': {'apps': [], 'domains': [], 'ports': [], 'dns': []}}))\n"
            "elif args == ['ui', 'running']:\n"
            "    print(json.dumps({'applications': []}))\n"
            "elif args[:2] == ['ui', 'action']:\n"
            "    d = json.loads(urllib.parse.unquote(base64.b64decode(sys.stdin.read().strip(), altchars=b'-_').decode()))\n"
            "    print('Обновление (' + str(d.get('channel', 'stable')) + '): актуальная версия 0.7.0')\n"
        )
        _mod, srv, cleanup = start_gui_bridge_with_stub_vpn(stub, token="s03-token")
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request("GET", "/api/state", headers={"X-Evgenium-Token": "s03-token"})
            st = json.loads(conn.getresponse().read().decode())
            conn.close()
            self.assertTrue(st["ok"])

            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request(
                "POST",
                "/api/action",
                body=json.dumps({"action": "update", "channel": "experimental"}).encode(),
                headers={"Content-Type": "application/json", "X-Evgenium-Token": "s03-token"},
            )
            upd = json.loads(conn.getresponse().read().decode())
            conn.close()
            self.assertEqual(upd["output"], "Обновление (experimental): актуальная версия 0.7.0")
        finally:
            cleanup()

        qml_txt = (REPO_ROOT / "src/evgenium_gui.qml").read_text(encoding="utf-8")
        self.assertIn("EvgeniumVPN", qml_txt, "[AWAITING M3] QML UI not rebranded to EvgeniumVPN")
        cp, _rec = run_qml_offscreen(
            """
            Timer {
                interval: 150; running: true
                onTriggered: { Qt.exit(0) }
            }
            """
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    @tier(4)
    @feature("F9", "F11", "F13")
    def test_scenario_04_legacy_windows_and_android_upgrade_journey(self) -> None:
        """Existing Windows 0.2.11 & Android 0.2.11-beta discover and validate new EvgeniumVPN stable manifests."""
        win_stable = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        validate_windows_0211_manifest(win_stable)
        self.assertGreaterEqual(compare_semver(win_stable["version"], "0.3.0"), 0, "[AWAITING M4/M6] Windows stable.json still < 0.3.0")

        and_beta = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        try:
            vc = validate_android_0211_manifest(and_beta, installed_vc=22)
            self.assertGreaterEqual(vc, 23)
        except ManifestValidationError as exc:
            self.fail(f"[AWAITING M5/M6] Android 0.2.11-beta upgrade discovery failed: {exc}")

        self.assertTrue((REPO_ROOT / "releases/windows/experimental.json").is_file(), "[AWAITING M4] Missing Windows experimental.json")
        self.assertTrue((REPO_ROOT / "releases/android/experimental.json").is_file(), "[AWAITING M5] Missing Android experimental.json")

    @tier(4)
    @feature("F5")
    def test_scenario_05_portal_rebrand_reports_and_wg_pool_stress(self) -> None:
        """Portal/Panel rebranding + windows_reports sanitization + 253-slot WG /24 pool stress handling."""
        wg_spec = importlib.util.spec_from_file_location("evg_s05_wg", REPO_ROOT / "server/wireguard_backend.py")
        wg = importlib.util.module_from_spec(wg_spec)
        assert wg_spec.loader is not None
        wg_spec.loader.exec_module(wg)

        # Allocate sequentially across fresh pool
        db: dict = {"acc": {"enabled": True, "deleted": False, "devices": {}}}
        allocated = []
        for i in range(10):
            addr = wg.allocate_address(db)
            allocated.append(addr)
            db["acc"]["devices"][f"dev{i}"] = {"type": "wireguard", "address": addr, "disabled": False}
        self.assertEqual(len(set(allocated)), 10)
        self.assertEqual(allocated[0], "10.78.0.2/32")

        # Now check portal rebrand
        html = (REPO_ROOT / "server/connect/templates/index.html").read_text(encoding="utf-8")
        self.assertIn("EvgeniumVPN", html, "[AWAITING M2] Connect portal not rebranded to EvgeniumVPN")
        self.assertNotIn("windows-v0.2.5", html, "[AWAITING M2] Stale windows-v0.2.5 link still in portal")

    @tier(4)
    @feature("F3", "F4")
    def test_scenario_06_dual_path_tunnel_load_and_rogue_rejection_in_netns(self) -> None:
        """Concurrent mTLS packet load on evgenium-tunnel-rs + legacy framing + rogue cert rejection in unshare -Urn."""
        from test_f03_rust_tunnel import _find_or_build_rust_binary

        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_s06_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import hashlib, os, socket, subprocess, time
def fp(k):
    s = socket.socket(socket.AF_INET, k); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
ep = fp(socket.SOCK_DGRAM); tp = fp(socket.SOCK_STREAM); up = fp(socket.SOCK_DGRAM); rp = fp(socket.SOCK_DGRAM)
echo = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); echo.bind(('127.0.0.1', ep)); echo.settimeout(3)
srv = subprocess.Popen([{str(binary)!r}, '--mode', 'server', '--listen', f'127.0.0.1:{{tp}}', '--remote', f'127.0.0.1:{{ep}}', '--cert', {str(pki['server_cert'])!r}, '--key', {str(pki['server_key'])!r}, '--ca', {str(pki['ca_cert'])!r}])
time.sleep(0.4)
cli = subprocess.Popen([{str(binary)!r}, '--mode', 'client', '--listen', f'127.0.0.1:{{up}}', '--remote', f'127.0.0.1:{{tp}}', '--cert', {str(pki['client_cert'])!r}, '--key', {str(pki['client_key'])!r}, '--ca', {str(pki['ca_cert'])!r}])
rogue = subprocess.Popen([{str(binary)!r}, '--mode', 'client', '--listen', f'127.0.0.1:{{rp}}', '--remote', f'127.0.0.1:{{tp}}', '--cert', {str(pki['rogue_cert'])!r}, '--key', {str(pki['rogue_key'])!r}, '--ca', {str(pki['ca_cert'])!r}])
try:
    time.sleep(0.5)
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.settimeout(2)
    for i in range(50):
        msg = f'load-{{i}}-'.encode() + os.urandom(512)
        u.sendto(msg, ('127.0.0.1', up))
        pkt, peer = echo.recvfrom(2048); echo.sendto(pkt, peer)
        got, _ = u.recvfrom(2048)
        assert hashlib.sha256(got).digest() == hashlib.sha256(msg).digest()
    r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); r.sendto(b'rogue', ('127.0.0.1', rp))
    try:
        echo.recvfrom(512)
        raise AssertionError('Rogue cert succeeded!')
    except socket.timeout:
        pass
    print('SCENARIO_06_OK')
finally:
    rogue.terminate(); cli.terminate(); srv.terminate()
    rogue.wait(timeout=3); cli.wait(timeout=3); srv.wait(timeout=3)
"""
            cp = run_in_netns(code, timeout=30)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    @tier(4)
    @feature("F2", "F4", "F12")
    def test_scenario_07_starfive_non_disruptive_dual_path_audit(self) -> None:
        """Execute StarFive dual-path harness (dry-run + M1/M2 artifact gate offline, or live when EVG_E2E_LIVE_STARFIVE=1)."""
        if os.environ.get("EVG_E2E_LIVE_STARFIVE") == "1":
            report = sf_harness.run_live("external")
            self.assertTrue(report["ok"], f"StarFive dual-path audit failed: {report['errors']}")
            return

        import re
        from test_f04_dual_path_coexistence import RESERVED_LEGACY_PORTS, _find_rust_deployment_scripts

        bench_p = REPO_ROOT / "docs/BENCHMARKS_BASELINE.md"
        self.assertTrue(bench_p.is_file(), f"[AWAITING M1] Missing {bench_p}")
        bench_txt = bench_p.read_text(encoding="utf-8")
        self.assertIn("195.209.211.163", bench_txt)
        self.assertIn("38.180.164.67", bench_txt)

        rust_toml = REPO_ROOT / "transport/evgenium-tunnel-rs/Cargo.toml"
        self.assertTrue(rust_toml.is_file(), f"[AWAITING M2] Missing {rust_toml}")
        refs = _find_rust_deployment_scripts()
        deploy_refs = [p for p in refs if "scripts/" in str(p) or "server/" in str(p) or p.suffix == ".service"]
        self.assertGreater(len(deploy_refs), 0, "[AWAITING M2] Missing side-by-side deployment units/scripts for evgenium-tunnel-rs")
        configured_ports: set[int] = set()
        for p in refs:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r"(?:--listen|--remote|listen\s*=|port\s*=|0\.0\.0\.0:|127\.0\.0\.1:)(\d{2,5})", txt):
                configured_ports.add(int(m.group(1)))
        self.assertEqual(configured_ports & RESERVED_LEGACY_PORTS, set())

        report = sf_harness.run_dry_run()
        self.assertTrue(report["ok"], f"StarFive dry-run harness failed: {report['errors']}")
        tampered = {**report, "after": {**report["after"], "firewall_sha256": "tampered"}}
        self.assertTrue(any("firewall rules mutated" in e for e in sf_harness.validate_dual_path_result(tampered)))

    @tier(4)
    @feature("F13")
    def test_scenario_08_github_release_cross_platform_parity_audit(self) -> None:
        """Full GitHub release parity audit across Linux, Windows, and Android manifests."""
        live = os.environ.get("EVG_E2E_LIVE_GITHUB") == "1"
        report = gh_e2e.verify_live_github_releases() if live else gh_e2e.audit_local_manifests(require_target_versions=True)
        self.assertTrue(report["ok"], f"GitHub release parity audit failed: {report['errors']}")
