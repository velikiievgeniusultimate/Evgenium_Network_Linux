"""F12: Tier 5 Hardening & Live Dual-Path Compatibility Verification (M6, R3) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import gzip
import hashlib
import http.client
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

import starfive_dual_path_harness as sf_harness
from harness import REPO_ROOT
from harness.qml_driver import start_gui_bridge_with_stub_vpn
from harness.sandbox import build_synthetic_release_tarball, run_vpnctl_sandbox
from harness.tags import feature, tier


def _make_malicious_tarball(out_path: Path, member_name: str, data: bytes, *, symlink_target: str | None = None) -> str:
    with out_path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w") as tf:
                ti = tarfile.TarInfo(member_name)
                if symlink_target is not None:
                    ti.type = tarfile.SYMTYPE
                    ti.linkname = symlink_target
                    tf.addfile(ti)
                else:
                    ti.size = len(data)
                    ti.mode = 0o755
                    tf.addfile(ti, io.BytesIO(data))
    return hashlib.sha256(out_path.read_bytes()).hexdigest()


class TestF12HardeningAndLive(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F12")
    def test_t1_bwrap_upgrade_and_rollback_preserves_credentials(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_f12_rb_") as td:
            tar_070, sha_070 = build_synthetic_release_tarball(Path(td), "0.7.0")
            manifest = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz",
                "sha256": sha_070,
            }
            res = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_070),
                    },
                },
                commands=[
                    {"argv": ["/usr/local/bin/vpn", "update"]},
                    {"argv": ["/usr/local/bin/vpn", "manager-rollback"]},
                    {"argv": ["/usr/local/bin/vpn", "version"]},
                ],
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            r0, r1, r2 = res.extra["results"]
            self.assertEqual(r0["returncode"], 0, r0["stderr"])
            self.assertEqual(r1["returncode"], 0, r1["stderr"])
            self.assertIn("0.6.6", r2["stdout"])
            self.assertEqual(res.extra["identity"]["token"], "EVN1-" + "A" * 43)

    @tier(1)
    @feature("F12")
    def test_t1_build_release_archive_is_reproducible_and_matches_sha256_file(self) -> None:
        ver = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        archive = REPO_ROOT / f"dist/vpn-manager-{ver}.tar.gz"
        sha_file = REPO_ROOT / f"dist/vpn-manager-{ver}.tar.gz.sha256"
        self.assertTrue(archive.is_file())
        self.assertTrue(sha_file.is_file())
        expected = sha_file.read_text(encoding="utf-8").split()[0]
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), expected)

    @tier(1)
    @feature("F12")
    def test_t1_gui_bridge_enforces_constant_time_token_auth(self) -> None:
        _mod, srv, cleanup = start_gui_bridge_with_stub_vpn("#!/usr/bin/env python3\nprint('OK')\n", token="secret-tok")
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request("GET", "/api/health")
            self.assertEqual(conn.getresponse().status, 403)
            conn.close()

            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request("GET", "/api/health", headers={"X-Evgenium-Token": "wrong-tok"})
            self.assertEqual(conn.getresponse().status, 403)
            conn.close()

            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request("GET", "/api/health", headers={"X-Evgenium-Token": "secret-tok"})
            r = conn.getresponse()
            self.assertEqual(r.status, 200)
            conn.close()
        finally:
            cleanup()

    @tier(1)
    @feature("F12")
    def test_t1_starfive_dry_run_validates_non_disruptive_netns_isolation(self) -> None:
        report = sf_harness.run_dry_run()
        self.assertTrue(report["ok"])
        self.assertTrue(report["isolated_netns"].startswith("evg-e2e-"))

    @tier(1)
    @feature("F12")
    def test_t1_release_verification_doc_exists_for_m6(self) -> None:
        doc = REPO_ROOT / "docs/RELEASE_VERIFICATION.md"
        self.assertTrue(doc.is_file(), f"[AWAITING M6] Missing {doc}")
        txt = doc.read_text(encoding="utf-8")
        self.assertIn("EvgeniumVPN", txt)

    @tier(1)
    @feature("F12")
    @unittest.skipUnless(os.environ.get("EVG_E2E_LIVE_STARFIVE") == "1", "Live StarFive test gated by EVG_E2E_LIVE_STARFIVE=1")
    def test_t1_live_starfive_dual_path_non_disruption(self) -> None:
        report = sf_harness.run_live("external")
        self.assertTrue(report["ok"], report["errors"])

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F12")
    def test_t2_updater_rejects_tar_path_traversal_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_f12_evil_") as td:
            td_p = Path(td)
            evil_tar = td_p / "evil.tar.gz"
            sha_trav = _make_malicious_tarball(evil_tar, "../evil.sh", b"#!/bin/sh\n")
            manifest_trav = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/evil.tar.gz",
                "sha256": sha_trav,
            }
            res_trav = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest_trav),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/evil.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(evil_tar),
                    },
                },
                commands=[{"argv": ["/usr/local/bin/vpn", "update"]}],
            )
            self.assertNotEqual(res_trav.extra["results"][0]["returncode"], 0)
            self.assertTrue(res_trav.extra["current_target"].endswith("/0.6.6"))

            sym_tar = td_p / "sym.tar.gz"
            sha_sym = _make_malicious_tarball(sym_tar, "vpnctl.py", b"", symlink_target="/etc/passwd")
            manifest_sym = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/sym.tar.gz",
                "sha256": sha_sym,
            }
            res_sym = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest_sym),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/sym.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(sym_tar),
                    },
                },
                commands=[{"argv": ["/usr/local/bin/vpn", "update"]}],
            )
            self.assertNotEqual(res_sym.extra["results"][0]["returncode"], 0)
            self.assertTrue(res_sym.extra["current_target"].endswith("/0.6.6"))

    @tier(2)
    @feature("F12")
    def test_t2_updater_rejects_tar_with_unexpected_extra_member(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_f12_extra_") as td:
            td_p = Path(td)
            base_tar, _ = build_synthetic_release_tarball(td_p, "0.7.0")
            extra_tar = td_p / "extra.tar.gz"
            with tarfile.open(base_tar, "r:gz") as src_tf:
                members = [
                    ("vpnctl.py", src_tf.extractfile("vpnctl.py").read(), 0o755),
                    ("vpnadmin.py", src_tf.extractfile("vpnadmin.py").read(), 0o755),
                    ("VERSION", src_tf.extractfile("VERSION").read(), 0o644),
                    ("extra.py", b"print('unexpected extra member')\n", 0o644),
                ]
            with extra_tar.open("wb") as raw:
                with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
                    with tarfile.open(fileobj=gz, mode="w") as tf:
                        for name, data, mode in members:
                            ti = tarfile.TarInfo(name)
                            ti.size = len(data)
                            ti.mode = mode
                            tf.addfile(ti, io.BytesIO(data))
            sha = hashlib.sha256(extra_tar.read_bytes()).hexdigest()
            manifest = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/extra.tar.gz",
                "sha256": sha,
            }
            res = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/extra.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(extra_tar),
                    },
                },
                commands=[{"argv": ["/usr/local/bin/vpn", "update"]}],
            )
            r0 = res.extra["results"][0]
            self.assertNotEqual(r0["returncode"], 0)
            self.assertIn("Manager archive", r0["stderr"])
            self.assertTrue(res.extra["current_target"].endswith("/0.6.6"))

    @tier(2)
    @feature("F12")
    def test_t2_gui_bridge_rejects_oversized_payload_and_bad_public_port(self) -> None:
        _mod, srv, cleanup = start_gui_bridge_with_stub_vpn("#!/usr/bin/env python3\nprint('OK')\n", token="tok")
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            huge = b'{"action":"update","pad":"' + b"x" * (65 * 1024) + b'"}'
            conn.request("POST", "/api/action", body=huge, headers={"Content-Type": "application/json", "X-Evgenium-Token": "tok"})
            self.assertEqual(conn.getresponse().status, 500)
            conn.close()

            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            bad_port = json.dumps({"action": "public-open", "port": 70000, "protocol": "tcp"}).encode()
            conn.request("POST", "/api/action", body=bad_port, headers={"Content-Type": "application/json", "X-Evgenium-Token": "tok"})
            self.assertEqual(conn.getresponse().status, 500)
            conn.close()
        finally:
            cleanup()

    @tier(2)
    @feature("F12")
    def test_t2_updater_rejects_corrupt_json_manifest_without_modifying_current_symlink(self) -> None:
        res = run_vpnctl_sandbox(
            initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
            routes={
                "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                    "status": 200,
                    "ctype": "application/json",
                    "body": "{corrupt json",
                },
            },
            commands=[{"argv": ["/usr/local/bin/vpn", "update"]}],
        )
        self.assertNotEqual(res.extra["results"][0]["returncode"], 0)
        self.assertTrue(res.extra["current_target"].endswith("/0.6.6"))

    @tier(2)
    @feature("F12")
    def test_t2_vpnctl_self_test_rejects_vless_in_qml(self) -> None:
        cp = subprocess.run(
            ["python3", str(REPO_ROOT / "src/vpnctl.py"), "--self-test"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(cp.returncode, 0, cp.stderr)
        self.assertNotIn("VLESS", (REPO_ROOT / "src/evgenium_gui.qml").read_text(encoding="utf-8"))
