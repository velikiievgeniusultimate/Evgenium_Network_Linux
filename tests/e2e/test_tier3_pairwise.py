"""Tier 3: Cross-Feature Pairwise Combination E2E tests (>= 13 tests across F1..F13)."""
from __future__ import annotations

import http.client
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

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
    validate_linux_manifest,
    validate_windows_0211_manifest,
    validate_windows_channel_manifest,
)
from harness.netns import generate_ephemeral_pki, run_in_netns
from harness.qml_driver import run_qml_offscreen, start_gui_bridge_with_stub_vpn
from harness.sandbox import build_synthetic_release_tarball, run_install_manifest_check, run_vpnctl_sandbox
from harness.tags import feature, tier


class TestTier3Pairwise(unittest.TestCase):
    @tier(3)
    @feature("F1", "F2")
    def test_pair_f01_f02_audit_and_baseline_reference_same_endpoints(self) -> None:
        audit_p = REPO_ROOT / "docs/AUDIT_REPORT.md"
        bench_p = REPO_ROOT / "docs/BENCHMARKS_BASELINE.md"
        if not audit_p.is_file() or not bench_p.is_file():
            self.fail("[AWAITING M1] docs/AUDIT_REPORT.md and docs/BENCHMARKS_BASELINE.md must both exist")
        a_txt = audit_p.read_text(encoding="utf-8")
        b_txt = bench_p.read_text(encoding="utf-8")
        self.assertIn("195.209.211.163", b_txt)
        self.assertIn("38.180.164.67", b_txt)
        self.assertTrue("StarFive" in a_txt or "BENCHMARKS_BASELINE" in a_txt)

    @tier(3)
    @feature("F3", "F4")
    def test_pair_f03_f04_rust_and_legacy_tunnels_coexist_in_netns(self) -> None:
        from test_f03_rust_tunnel import _find_or_build_rust_binary

        binary = _find_or_build_rust_binary()
        with tempfile.TemporaryDirectory(prefix="evg_t3_coex_") as td:
            pki = generate_ephemeral_pki(Path(td))
            code = f"""
import socket, ssl, subprocess, threading, time
def free_p(k):
    s = socket.socket(socket.AF_INET, k); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
echo_p = free_p(socket.SOCK_DGRAM); rust_tls = free_p(socket.SOCK_STREAM); rust_udp = free_p(socket.SOCK_DGRAM); leg_tls = free_p(socket.SOCK_STREAM)
ctx_s = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx_s.load_cert_chain({str(pki['server_cert'])!r}, {str(pki['server_key'])!r})
ctx_s.load_verify_locations({str(pki['ca_cert'])!r}); ctx_s.verify_mode = ssl.CERT_REQUIRED
ls = socket.socket(); ls.bind(('127.0.0.1', leg_tls)); ls.listen(1)
threading.Thread(target=lambda: ls.accept()[0].close(), daemon=True).start()
echo = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); echo.bind(('127.0.0.1', echo_p)); echo.settimeout(3)
srv = subprocess.Popen([{str(binary)!r}, '--mode', 'server', '--listen', f'127.0.0.1:{{rust_tls}}', '--remote', f'127.0.0.1:{{echo_p}}', '--cert', {str(pki['server_cert'])!r}, '--key', {str(pki['server_key'])!r}, '--ca', {str(pki['ca_cert'])!r}])
time.sleep(0.4)
cli = subprocess.Popen([{str(binary)!r}, '--mode', 'client', '--listen', f'127.0.0.1:{{rust_udp}}', '--remote', f'127.0.0.1:{{rust_tls}}', '--cert', {str(pki['client_cert'])!r}, '--key', {str(pki['client_key'])!r}, '--ca', {str(pki['ca_cert'])!r}])
try:
    time.sleep(0.4)
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.settimeout(2)
    u.sendto(b'PAIR_F3_F4', ('127.0.0.1', rust_udp))
    pkt, peer = echo.recvfrom(512); echo.sendto(pkt, peer)
    assert u.recvfrom(512)[0] == b'PAIR_F3_F4'
    print('PAIR_OK')
finally:
    cli.terminate(); srv.terminate(); ls.close(); cli.wait(timeout=3); srv.wait(timeout=3)
"""
            cp = run_in_netns(code, timeout=20)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    @tier(3)
    @feature("F3", "F6")
    def test_pair_f03_f06_bundled_cli_preserves_order_on_rs_retirement(self) -> None:
        import runpy
        vt = runpy.run_path(str(REPO_ROOT / "src/vpnctl.py"))["vpn_tunnel"]
        with tempfile.TemporaryDirectory() as folder:
            vt.ROOT = Path(folder)
            old = ["ee-evgt-rs", "ee-evgt-ru", "ee-tls", "ee-evgt-ru-rs", "ru-udp", "ee-evgt"]
            rank = vt.rank_api.Ranking(vt.ROOT / "ranking.json", old)
            rank.bootstrap()
            rank.save()
            (vt.ROOT / "selection.json").write_text(json.dumps({"route": "ee-evgt-rs"}))
            choices = vt.route_choices()
            self.assertEqual(choices["selected"], "auto")
            self.assertEqual(choices["order"], ["ee-evgt-ru", "ee-tls", "ru-udp", "ee-evgt"])
            self.assertEqual(set(choices["entries"]), set(choices["order"]))

    @tier(3)
    @feature("F4", "F12")
    def test_pair_f04_f12_starfive_dual_path_dry_run_and_invariant_guard(self) -> None:
        rep = sf_harness.run_dry_run()
        self.assertTrue(rep["ok"])
        tampered = {**rep, "after": {**rep["after"], "vpn_active": False}}
        self.assertTrue(any("vpn active state changed" in e for e in sf_harness.validate_dual_path_result(tampered)))

    @tier(3)
    @feature("F5", "F6")
    def test_pair_f05_f06_portal_and_readme_rebrand_keep_compat_slug_and_evg_conf(self) -> None:
        portal_html = (REPO_ROOT / "server/connect/templates/index.html").read_text(encoding="utf-8")
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        connect_js = (REPO_ROOT / "server/connect/static/connect.js").read_text(encoding="utf-8")
        self.assertIn("EvgeniumVPN", portal_html, "[AWAITING M2] Portal not rebranded to EvgeniumVPN")
        self.assertIn("EvgeniumVPN", readme, "[AWAITING M3] README not rebranded to EvgeniumVPN")
        self.assertIn("velikiievgeniusultimate/Evgenium_Network_Linux", readme)
        self.assertIn("EVG-", connect_js)

    @tier(3)
    @feature("F5", "F8")
    def test_pair_f05_f08_windows_client_and_server_reports_agree_on_routes_and_wg_subnet(self) -> None:
        spec = importlib.util.spec_from_file_location("evg_t3_wr", REPO_ROOT / "server/connect/windows_reports.py")
        wr = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(wr)
        ps1 = (REPO_ROOT / "windows/Evgenium.ps1").read_text(encoding="utf-8")
        policy_go = (REPO_ROOT / "windows/engine/policy.go").read_text(encoding="utf-8")
        for route in wr.ROUTES:
            self.assertIn(route, policy_go)
        self.assertIn("10\\.78\\.0\\.", ps1)

    @tier(3)
    @feature("F5", "F10")
    def test_pair_f05_f10_android_fallback_enrollment_matches_connect_portal(self) -> None:
        creds = (REPO_ROOT / "android/overlay/java/org/strongswan/android/evgenium/Credentials.java").read_text(encoding="utf-8")
        btls = (REPO_ROOT / "android/overlay/java/org/strongswan/android/evgenium/BootstrapTls.java").read_text(encoding="utf-8")
        connect_app = (REPO_ROOT / "server/connect/app.py").read_text(encoding="utf-8")
        self.assertIn("/api/enroll", connect_app)
        self.assertIn("connect.velikiievgenius.com", creds + btls, "[AWAITING M5] Android lacks connect.velikiievgenius.com enrollment fallback")

    @tier(3)
    @feature("F6", "F7")
    def test_pair_f06_f07_bwrap_upgrade_preserves_identity_and_supports_channel_flag(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_t3_f6_f7_") as td:
            td_p = Path(td)
            tar_070, sha_070 = build_synthetic_release_tarball(td_p, "0.7.0")
            tar_071, sha_071 = build_synthetic_release_tarball(td_p, "0.7.1")
            manifest_stable = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz",
                "sha256": sha_070,
            }
            manifest_exp = {
                "schema": 1,
                "channel": "experimental",
                "version": "0.7.1",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.1.tar.gz",
                "sha256": sha_071,
            }
            res = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest_stable),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/experimental.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest_exp),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_070),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.1.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_071),
                    },
                },
                commands=[
                    {"argv": ["/usr/local/bin/vpn", "update"]},
                    {"argv": ["/usr/local/bin/vpn", "update", "--help"]},
                    {"argv": ["/usr/local/bin/vpn", "update", "--channel", "experimental"]},
                    {"argv": ["/usr/local/bin/vpn", "version"]},
                ],
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            r_upg, r_help, r_exp, r_ver = res.extra["results"]
            self.assertEqual(r_upg["returncode"], 0, r_upg["stderr"])
            self.assertEqual(res.extra["identity"]["token"], "EVN1-" + "A" * 43)
            self.assertEqual(r_help["returncode"], 0, r_help["stderr"])
            self.assertIn("--channel", r_help["stdout"], f"[AWAITING M3] `vpn update --help` lacks --channel flag: {r_help['stdout']}")
            self.assertEqual(r_exp["returncode"], 0, f"[AWAITING M3] `vpn update --channel experimental` failed: {r_exp['stderr']}")
            self.assertIn("0.7.1", r_ver["stdout"], f"[AWAITING M3] experimental update did not activate 0.7.1: {r_ver['stdout']}")

    @tier(3)
    @feature("F7", "F12")
    def test_pair_f07_f12_origin_allowlist_plus_sha256_block_spoofed_updates(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_t3_orig_") as td:
            td_p = Path(td)
            tar_070, _sha_070 = build_synthetic_release_tarball(td_p, "0.7.0")
            tar_071, sha_071 = build_synthetic_release_tarball(td_p, "0.7.1")
            spoofed_manifest = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.1",
                "url": "https://evil.example:{PORT}/vpn-manager-0.7.1.tar.gz",
                "sha256": sha_071,
            }
            res = run_vpnctl_sandbox(
                initial_tarball=tar_070,
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(spoofed_manifest),
                    },
                    "/vpn-manager-0.7.1.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_071),
                    },
                },
                commands=[
                    {"argv": ["/usr/local/bin/vpn", "update"]},
                    {"argv": ["/usr/local/bin/vpn", "version"]},
                ],
            )
            r_upd, r_ver = res.extra["results"]
            self.assertNotEqual(r_upd["returncode"], 0, "[AWAITING M3] Untrusted origin evil.example was not blocked")
            self.assertNotIn("VERSION внутри", r_upd["stderr"], "Test artifact mismatch masked origin check")
            self.assertTrue(
                res.extra["current_target"].endswith("/0.7.0"),
                f"[AWAITING M3] Untrusted origin replaced /opt/vpn-manager/current -> {res.extra['current_target']}",
            )
            self.assertIn("0.7.0", r_ver["stdout"])

    @tier(3)
    @feature("F8", "F9")
    def test_pair_f08_f09_windows_async_ui_and_channel_selection(self) -> None:
        from test_f08_windows_client import _has_windows_background_dispatch

        dps1 = (REPO_ROOT / "windows/Desktop.ps1").read_text(encoding="utf-8")
        dcs = (REPO_ROOT / "windows/Desktop.cs").read_text(encoding="utf-8")
        ps1 = (REPO_ROOT / "windows/Evgenium.ps1").read_text(encoding="utf-8")
        self.assertTrue("experimental" in (dps1 + dcs + ps1).lower(), "[AWAITING M4] Missing Windows experimental channel UI")
        self.assertTrue(
            _has_windows_background_dispatch(dps1, dcs),
            "[AWAITING M4] Missing async background UI update execution",
        )

    @tier(3)
    @feature("F9", "F13")
    def test_pair_f09_f13_legacy_windows_0211_discovers_evgeniumvpn_stable_release(self) -> None:
        m = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        validate_windows_0211_manifest(m)
        try:
            validate_windows_channel_manifest(m, "stable")
        except ManifestValidationError as exc:
            self.fail(f"[AWAITING M4/M6] Windows stable.json lacks channel contract fields: {exc}")
        self.assertGreaterEqual(compare_semver(m["version"], "0.3.0"), 0, f"[AWAITING M4/M6] Windows stable.json version={m['version']!r} < 0.3.0")

    @tier(3)
    @feature("F10", "F11")
    def test_pair_f10_f11_android_channel_picker_with_inactivity_timeout_and_errors(self) -> None:
        from test_f10_android_client import _has_android_differentiated_errors

        app_upd = (REPO_ROOT / "android/overlay/java/org/strongswan/android/evgenium/AppUpdates.java").read_text(encoding="utf-8")
        self.assertIn("experimental.json", app_upd, "[AWAITING M5] Missing experimental.json channel URL")
        self.assertNotIn("deadline = android.os.SystemClock.elapsedRealtime() + 180000", app_upd, "[AWAITING M5] Fixed 180s wall-clock deadline still present")
        ok_err, msg = _has_android_differentiated_errors(app_upd)
        self.assertTrue(ok_err, msg)
        self.assertIn("temporary.delete()", app_upd)

    @tier(3)
    @feature("F11", "F13")
    def test_pair_f11_f13_legacy_android_0211_beta_discovers_evgeniumvpn_stable_release(self) -> None:
        beta = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        try:
            offered = validate_android_0211_manifest(beta, installed_vc=22)
        except ManifestValidationError as exc:
            self.fail(f"[AWAITING M5/M6] beta.json not updated for 0.2.11-beta -> 0.3.0 discovery: {exc}")
        self.assertGreaterEqual(offered, 23)

    @tier(3)
    @feature("F6", "F13")
    def test_pair_f06_f13_install_sh_validator_accepts_repo_stable_manifest_and_archive(self) -> None:
        stable = json.loads((REPO_ROOT / "update/stable.json").read_text(encoding="utf-8"))
        rc, out, err = run_install_manifest_check(stable, "velikiievgeniusultimate/Evgenium_Network_Linux")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.splitlines()[0], stable["version"])
        self.assertGreaterEqual(compare_semver(stable["version"], "0.7.0"), 0, f"[AWAITING M3/M6] stable.json still at {stable['version']!r}")

    @tier(3)
    @feature("F7")
    def test_pair_f07_qml_offscreen_and_gui_bridge_channel_roundtrip(self) -> None:
        stub = (
            "#!/usr/bin/env python3\n"
            "import base64, json, sys, urllib.parse\n"
            "d = json.loads(urllib.parse.unquote(base64.b64decode(sys.stdin.read().strip(), altchars=b'-_').decode()))\n"
            "print('UPD:' + str(d.get('channel')))\n"
        )
        _mod, srv, cleanup = start_gui_bridge_with_stub_vpn(stub, token="t3-qml-tok")
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request(
                "POST",
                "/api/action",
                body=json.dumps({"action": "update", "channel": "stable"}).encode(),
                headers={"Content-Type": "application/json", "X-Evgenium-Token": "t3-qml-tok"},
            )
            resp = conn.getresponse()
            data = json.loads(resp.read().decode())
            conn.close()
            self.assertEqual(resp.status, 200)
            self.assertEqual(data["output"], "UPD:stable")
        finally:
            cleanup()

        cp, _rec = run_qml_offscreen(
            """
            Timer {
                interval: 150; running: true
                onTriggered: { Qt.exit(0) }
            }
            """
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
