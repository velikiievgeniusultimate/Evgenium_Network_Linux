"""Self-check tests verifying that E2E harnesses, sandboxes, netns, QML driver, and validators work."""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT, STARFIVE_DIR
from harness.https_fixture import EphemeralHttpsServer, SlowChunkHttpsServer
from harness.manifest_validators import (
    ANDROID_RELEASE_SIGNER,
    ManifestValidationError,
    compare_semver,
    validate_android_0211_manifest,
    validate_linux_manifest,
    validate_windows_0211_manifest,
    validate_windows_channel_manifest,
)
from harness.netns import generate_ephemeral_pki, has_unshare_netns, run_in_netns
from harness.os_release import NEGATIVE_DISTROS, POSITIVE_DISTROS
from harness.qml_driver import find_qml6, find_qmllint, run_qml_offscreen, start_gui_bridge_with_stub_vpn
from harness.sandbox import run_install_distro_probe, run_install_manifest_check, run_vpnctl_sandbox
from harness.tags import tier


class TestInfraSelfCheck(unittest.TestCase):
    @tier(0)
    def test_selfcheck_bwrap_distro_isolation_no_host_leak(self) -> None:
        # Even though host may be Arch (/etc/arch-release exists), bwrap tmpfs /etc must isolate Fedora cleanly
        fedora = next(d for d in POSITIVE_DISTROS if d.distro_id == "fedora")
        rc, _out, err, detected = run_install_distro_probe(fedora.os_release_text, arch_release=False)
        self.assertEqual(rc, 0, f"bwrap probe failed: {err}")
        self.assertEqual(detected, "fedora")

        alpine_text = dict(NEGATIVE_DISTROS)["alpine"]
        rc_neg, _out2, _err2, _det2 = run_install_distro_probe(alpine_text, arch_release=False)
        self.assertNotEqual(rc_neg, 0)

    @tier(0)
    def test_selfcheck_bwrap_vpnctl_sandbox_066_smoke(self) -> None:
        tarball = REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz"
        self.assertTrue(tarball.is_file(), "Missing dist/vpn-manager-0.6.6.tar.gz")
        res = run_vpnctl_sandbox(
            initial_tarball=tarball,
            commands=[
                {"argv": ["/usr/local/bin/vpn", "version"]},
                {"argv": ["/usr/local/bin/vpn", "ui", "state"]},
            ],
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.extra["results"][0]["returncode"], 0)
        self.assertIn("0.6.6", res.extra["results"][0]["stdout"])
        state = json.loads(res.extra["results"][1]["stdout"])
        self.assertEqual(state["manager_version"], "0.6.6")

    @tier(0)
    def test_selfcheck_bwrap_install_manifest_validator(self) -> None:
        manifest = {
            "schema": 1,
            "channel": "stable",
            "version": "0.6.6",
            "url": "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.6.6.tar.gz",
            "sha256": "54e85a055b71880989ff670ed50fd768f3754ce609fdd0becf3ee08450db114f",
        }
        rc, out, err = run_install_manifest_check(manifest, "velikiievgeniusultimate/Evgenium_Network_Linux")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.splitlines()[0], "0.6.6")

    @tier(0)
    def test_selfcheck_unshare_netns_and_ephemeral_pki(self) -> None:
        self.assertTrue(has_unshare_netns(), "unshare and ip required")
        with tempfile.TemporaryDirectory(prefix="evg_sc_pki_") as td:
            pki = generate_ephemeral_pki(Path(td))
            for key in ("ca_cert", "server_cert", "server_key", "client_cert", "client_key", "rogue_cert"):
                self.assertTrue(pki[key].is_file())
            code = f"""
import socket, ssl, threading
ctx_s = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx_s.load_cert_chain({str(pki['server_cert'])!r}, {str(pki['server_key'])!r})
ctx_s.load_verify_locations({str(pki['ca_cert'])!r})
ctx_s.verify_mode = ssl.CERT_REQUIRED
srv = socket.socket()
srv.bind(('127.0.0.1', 0))
srv.listen(1)
port = srv.getsockname()[1]
def accept_one():
    conn, _ = srv.accept()
    with ctx_s.wrap_socket(conn, server_side=True) as tls:
        data = tls.recv(32)
        tls.sendall(data[::-1])
t = threading.Thread(target=accept_one, daemon=True)
t.start()
ctx_c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
ctx_c.load_cert_chain({str(pki['client_cert'])!r}, {str(pki['client_key'])!r})
ctx_c.load_verify_locations({str(pki['ca_cert'])!r})
with ctx_c.wrap_socket(socket.create_connection(('127.0.0.1', port)), server_hostname='localhost') as cli:
    cli.sendall(b'ping')
    assert cli.recv(32) == b'gnip'
srv.close()
print('NETNS_MTLS_OK')
"""
            cp = run_in_netns(code)
            self.assertEqual(cp.returncode, 0, cp.stderr)
            self.assertIn("NETNS_MTLS_OK", cp.stdout)

    @tier(0)
    def test_selfcheck_qml6_offscreen_and_gui_bridge(self) -> None:
        self.assertIsNotNone(find_qml6(), "qml6 runtime required")
        self.assertIsNotNone(find_qmllint(), "qmllint required")
        cp, _reqs = run_qml_offscreen(
            """
            Timer {
                interval: 150; running: true
                onTriggered: {
                    if (root.visible === undefined) Qt.exit(1)
                    Qt.exit(0)
                }
            }
            """
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

        stub = "#!/usr/bin/env python3\nimport sys\nprint('SELFCHECK_BRIDGE_OK')\n"
        _mod, srv, cleanup = start_gui_bridge_with_stub_vpn(stub, token="sc-token")
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            body = json.dumps({"action": "update"}).encode()
            conn.request("POST", "/api/action", body=body, headers={"Content-Type": "application/json", "X-Evgenium-Token": "sc-token"})
            resp = conn.getresponse()
            data = json.loads(resp.read().decode())
            conn.close()
            self.assertEqual(resp.status, 200)
            self.assertEqual(data["output"], "SELFCHECK_BRIDGE_OK")
        finally:
            cleanup()

    @tier(0)
    def test_selfcheck_https_fixture_and_stalling_server(self) -> None:
        with EphemeralHttpsServer({"/hello.json": (200, "application/json", b'{"ok":true}')}) as srv:
            import ssl
            import urllib.request

            ctx = ssl.create_default_context(cafile=str(srv.cert_path))
            with urllib.request.urlopen(srv.url("/hello.json"), context=ctx, timeout=5) as r:
                self.assertEqual(json.loads(r.read().decode()), {"ok": True})

        with SlowChunkHttpsServer(b"A" * 4096, chunk_size=1024, stall_after=1024) as slow:
            import ssl
            import urllib.request

            ctx = ssl.create_default_context(cafile=str(slow.cert_path))
            with urllib.request.urlopen(f"https://127.0.0.1:{slow.port}/apk", context=ctx, timeout=0.4) as r:
                first = r.read(1024)
                self.assertEqual(len(first), 1024)
                with self.assertRaises((TimeoutError, OSError)):
                    r.read(1024)

    @tier(0)
    def test_selfcheck_legacy_validators_on_current_repo_manifests(self) -> None:
        win_m = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        validate_windows_0211_manifest(win_m)
        self.assertGreaterEqual(compare_semver(win_m["version"], "0.3.2"), 0)

        and_m = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        expected_vc = int(and_m["version_code"])
        self.assertGreaterEqual(expected_vc, 24)
        # Against vc=22 (0.2.11-beta) or expected_vc-1 it must pass and return expected_vc; against expected_vc it must report up-to-date
        self.assertEqual(validate_android_0211_manifest(and_m, installed_vc=22), expected_vc)
        self.assertEqual(validate_android_0211_manifest(and_m, installed_vc=expected_vc - 1), expected_vc)
        with self.assertRaises(ManifestValidationError):
            validate_android_0211_manifest(and_m, installed_vc=expected_vc)

        der_sha = hashlib.sha256((REPO_ROOT / "android/release-certificate.der").read_bytes()).hexdigest()
        self.assertEqual(der_sha, ANDROID_RELEASE_SIGNER)
        self.assertLess(compare_semver("0.3.0", "0.3.1-rc.1"), 0)
        self.assertLess(compare_semver("0.3.1-rc.1", "0.3.1"), 0)

        # Negative path-prefix & query-suffix bypass checks for manifest validators
        with self.assertRaises(ManifestValidationError):
            validate_linux_manifest(
                {
                    "schema": 1,
                    "channel": "stable",
                    "version": "0.7.0",
                    "sha256": "a" * 64,
                    "released_at": "2026-12-09T00:00:00Z",
                    "url": "https://raw.githubusercontent.com/attacker/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/x.tar.gz",
                }
            )
        with self.assertRaises(ManifestValidationError):
            validate_windows_channel_manifest(
                {
                    "schema": 2,
                    "channel": "experimental",
                    "version": "0.3.1-rc.1",
                    "prerelease": True,
                    "installer_sha256": "a" * 64,
                    "installer_size": 200000,
                    "installer_url": "https://github.com/attacker/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/x/y.exe",
                },
                "experimental",
            )
        with self.assertRaises(ManifestValidationError):
            validate_windows_channel_manifest(
                {
                    "schema": 2,
                    "channel": "experimental",
                    "version": "0.3.1-rc.1",
                    "prerelease": True,
                    "installer_sha256": "a" * 64,
                    "installer_size": 200000,
                    "installer_url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/x/payload.zip?ext=.exe",
                },
                "experimental",
            )
        # Encoded %2e%2e path traversal rejection regression checks
        with self.assertRaises(ManifestValidationError):
            validate_linux_manifest(
                {
                    "schema": 1,
                    "channel": "stable",
                    "version": "0.7.0",
                    "sha256": "a" * 64,
                    "released_at": "2026-12-09T00:00:00Z",
                    "url": "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/%2e%2e/evil/dist/x.tar.gz",
                }
            )
        with self.assertRaises(ManifestValidationError):
            validate_windows_channel_manifest(
                {
                    "schema": 2,
                    "channel": "experimental",
                    "version": "0.3.1-rc.1",
                    "prerelease": True,
                    "installer_sha256": "a" * 64,
                    "installer_size": 200000,
                    "installer_url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/%2e%2e/evil.exe",
                },
                "experimental",
            )

    @tier(0)
    def test_selfcheck_standalone_harnesses_dry_run(self) -> None:
        sf = subprocess.run(
            ["python3", str(REPO_ROOT / "tests/e2e/starfive_dual_path_harness.py"), "--dry-run", "--json"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(sf.returncode, 0, sf.stderr)
        sf_json = json.loads(sf.stdout)
        self.assertTrue(sf_json["ok"])
        self.assertEqual(sf_json["ssh_script_exists"], (STARFIVE_DIR / "ssh-starfive.sh").is_file())

        gh_help = subprocess.run(
            ["python3", str(REPO_ROOT / "tests/e2e/github_release_e2e.py"), "--help"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(gh_help.returncode, 0, gh_help.stderr)
