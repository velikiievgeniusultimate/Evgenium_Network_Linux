import contextlib
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import network_policy
import support_reports
import vpn_tunnel


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


vpnctl = _load("test_m3_vpnctl", ROOT / "src/vpnctl.py")
build_release = _load("test_m3_build_release", ROOT / "scripts/build_release.py")


class M3F6DistroAndTunnelTests(unittest.TestCase):
    def test_support_reports_maps_derivatives_and_accepts_prerelease_and_rust_paths(self):
        class _FakeTunnel:
            FULL_HOST = "nonexistent-if"
            NS = "nonexistent-ns"
            CANDIDATES = vpn_tunnel.CANDIDATES

            def __init__(self, root: Path):
                self.ROOT = root

            def full_state(self):
                return self.ROOT / "full-network.json"

            def saved(self):
                return {"active": False}

            def full_guard_active(self):
                return False

            def write(self, path: Path, text: str):
                path.write_text(text)

        cases = [
            ({"ID": "cachyos", "ID_LIKE": "arch"}, "arch"),
            ({"ID": "manjaro", "ID_LIKE": "arch"}, "arch"),
            ({"ID": "nobara", "ID_LIKE": "fedora"}, "fedora"),
            ({"ID": "linuxmint", "ID_LIKE": "ubuntu debian"}, "ubuntu"),
            ({"ID": "pop", "ID_LIKE": "ubuntu debian"}, "ubuntu"),
            ({"ID": "kali", "ID_LIKE": "debian"}, "debian"),
        ]
        with tempfile.TemporaryDirectory() as td:
            tun = _FakeTunnel(Path(td))
            for os_rel, expected_sys in cases:
                with self.subTest(os_rel=os_rel), patch.object(
                    support_reports.platform, "freedesktop_os_release", return_value=os_rel
                ), patch.object(support_reports.platform, "machine", return_value="x86_64"):
                    report = support_reports.prepare(tun, "0.7.1-rc.1")
                    self.assertEqual(report["system"], expected_sys)
                    self.assertEqual(report["manager"], "0.7.1-rc.1")

        bundle = {
            "schema": 1,
            "event": "support_bundle",
            "consent": True,
            "report_id": "b" * 32,
            "manager": "0.7.1-rc.1",
            "architecture": "x86_64",
            "system": "arch",
            "time": 1,
            "paths": {"ee-evgt-rs": {"score": 12.5}, "ee-evgt-ru-rs": {"score": 9.1}},
        }
        cleaned = support_reports.clean_bundle(bundle)
        self.assertIn("ee-evgt-rs", cleaned["paths"])
        self.assertIn("ee-evgt-ru-rs", cleaned["paths"])

    def test_install_sh_repair_preserves_custom_manifest_channel(self):
        shell = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("data.setdefault('manager_manifest_url', manifest)", shell)
        self.assertIn("if [[ -e /run/ostree-booted ]]", shell)
        data = {
            "owner_user": "alice",
            "owner_home": "/home/alice",
            "manager_manifest_url": "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/experimental.json",
        }
        manifest = "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json"
        data.update(xray_uid=100, xray_gid=100)
        data.setdefault("manager_manifest_url", manifest)
        self.assertTrue(data["manager_manifest_url"].endswith("/experimental.json"))

    def test_gatewayless_physical_route_supported_in_tunnel_and_policy(self):
        routes_json = json.dumps([{"dst": "default", "dev": "wwan0", "metric": 50}])
        with patch.object(
            vpn_tunnel,
            "command",
            return_value=subprocess.CompletedProcess([], 0, routes_json, ""),
        ):
            route = vpn_tunnel.physical_route()
        self.assertEqual(route["dev"], "wwan0")
        self.assertIsNone(route.get("gateway"))

        cmds = []

        def fake_cmd(args, **kwargs):
            cmds.append(list(args))
            if args[:2] == ["ip", "-j"] and "addr" in args:
                return subprocess.CompletedProcess(args, 0, "[]", "")
            if args[:2] == ["ip", "-j"] and "rule" in args:
                return subprocess.CompletedProcess(args, 0, "[]", "")
            if args[:2] == ["ip", "route"] and "show" in args:
                return subprocess.CompletedProcess(args, 0, "", "")
            if len(args) >= 2 and args[1] == "run":
                return subprocess.CompletedProcess(args, 0, "", "")
            return subprocess.CompletedProcess(args, 0, "", "")

        pol = vpnctl.policy
        tun = vpnctl.vpn_tunnel
        with tempfile.TemporaryDirectory() as td, contextlib.ExitStack() as stack:
            p = Path(td)
            stack.enter_context(patch.object(pol, "PATH", p / "policy.json"))
            stack.enter_context(patch.object(pol, "RUN", p / "run"))
            (p / "run").mkdir()
            pol.save(pol.defaults())
            stack.enter_context(patch.object(pol.api, "load_settings", return_value={"xray_uid": 100, "xray_gid": 100}))
            stack.enter_context(patch.object(pol.api, "ensure_runtime"))
            stack.enter_context(patch.object(tun, "ROOT", p))
            stack.enter_context(patch.object(tun, "physical_route", return_value={"dev": "ppp0"}))
            stack.enter_context(patch.object(tun, "full_guard_active", return_value=False))
            stack.enter_context(patch.object(tun, "command", side_effect=fake_cmd))
            stack.enter_context(patch.object(tun, "configure_system_dns"))
            stack.enter_context(patch.object(tun, "clear_dns_mappings"))
            stack.enter_context(patch.object(pol, "waydroid_network", return_value={"index": None, "networks": []}))
            stack.enter_context(patch.object(pol, "sync_waydroid_network"))
            stack.enter_context(patch.object(pol, "install"))
            stack.enter_context(patch.object(pol.os, "chown"))
            real_exists = Path.exists
            stack.enter_context(
                patch.object(
                    pol.Path,
                    "exists",
                    lambda path: True if str(path).startswith("/sys/class/net/") else real_exists(path),
                )
            )
            pol.apply()
        self.assertIn(
            ["ip", "route", "replace", "default", "dev", "ppp0", "metric", "10", "table", pol.PHYSICAL_TABLE],
            cmds,
        )

    def test_ensure_evgt_binary_retries_transient_errors_and_fails_on_ssl(self):
        blob = b"rust-or-go-binary"
        digest = hashlib.sha256(blob).hexdigest()
        with tempfile.TemporaryDirectory() as td, patch.object(vpn_tunnel, "ROOT", Path(td)), patch.object(
            vpn_tunnel.platform, "machine", return_value="x86_64"
        ), patch.object(vpn_tunnel, "EVGT_ASSETS", {"x86_64": ("amd64", digest)}), patch.object(
            vpn_tunnel.time, "sleep"
        ), patch.object(
            vpn_tunnel.urllib.request,
            "urlopen",
            side_effect=[
                urllib.error.URLError("temporary failure"),
                urllib.error.HTTPError("https://github.com/x", 503, "Service Unavailable", {}, None),
                io.BytesIO(blob),
            ],
        ) as fetch:
            path = vpn_tunnel.ensure_evgt_binary()
            self.assertEqual(path.read_bytes(), blob)
            self.assertEqual(fetch.call_count, 3)

        import ssl

        with tempfile.TemporaryDirectory() as td, patch.object(vpn_tunnel, "ROOT", Path(td)), patch.object(
            vpn_tunnel.platform, "machine", return_value="x86_64"
        ), patch.object(
            vpn_tunnel.urllib.request,
            "urlopen",
            side_effect=urllib.error.URLError(ssl.SSLCertVerificationError("bad cert")),
        ) as fetch_ssl:
            with self.assertRaises(urllib.error.URLError):
                vpn_tunnel.ensure_evgt_binary()
            self.assertEqual(fetch_ssl.call_count, 1)

    def test_evgt_rs_carrier_builder_and_graceful_fallback_when_absent(self):
        cand_ee = next(c for c in vpn_tunnel.CANDIDATES if c["id"] == "ee-evgt-rs")
        cand_ru = next(c for c in vpn_tunnel.CANDIDATES if c["id"] == "ee-evgt-ru-rs")
        self.assertEqual(cand_ee["address"], "38.180.164.67")
        self.assertEqual(cand_ee["identity"], "38.180.164.67")
        self.assertEqual(cand_ee.get("transport_address"), "38.180.164.67")
        self.assertEqual(cand_ru["address"], vpn_tunnel.SERVER)
        self.assertEqual(cand_ru["identity"], vpn_tunnel.SERVER)
        self.assertEqual(cand_ru.get("transport_address"), vpn_tunnel.SERVER)

        with tempfile.TemporaryDirectory() as td, patch.object(vpn_tunnel, "ROOT", Path(td)):
            cmd_ee = vpn_tunnel.build_evgt_rs_carrier(Path("/opt/vpn-manager/bin/evgenium-tunnel-rs"), cand_ee)
            self.assertEqual(
                cmd_ee,
                [
                    "/opt/vpn-manager/bin/evgenium-tunnel-rs",
                    "--mode",
                    "client",
                    "--listen",
                    "127.0.0.1:24573",
                    "--remote",
                    "38.180.164.67:24582",
                    "--cert",
                    str(Path(td) / "client.pem"),
                    "--key",
                    str(Path(td) / "client-key.pem"),
                    "--ca",
                    str(Path(td) / "ca.pem"),
                    "--server-name",
                    "38.180.164.67",
                ],
            )
            cmd_ru = vpn_tunnel.build_evgt_rs_carrier(Path("/opt/vpn-manager/bin/evgenium-tunnel-rs"), cand_ru)
            self.assertEqual(
                cmd_ru,
                [
                    "/opt/vpn-manager/bin/evgenium-tunnel-rs",
                    "--mode",
                    "client",
                    "--listen",
                    "127.0.0.1:24573",
                    "--remote",
                    f"{vpn_tunnel.SERVER}:24583",
                    "--cert",
                    str(Path(td) / "client.pem"),
                    "--key",
                    str(Path(td) / "client-key.pem"),
                    "--ca",
                    str(Path(td) / "ca.pem"),
                    "--server-name",
                    vpn_tunnel.SERVER,
                ],
            )
            with patch.object(vpn_tunnel, "find_evgt_rs_binary", return_value=None), patch.object(
                vpn_tunnel, "setup_network"
            ), patch.object(vpn_tunnel, "daemon_configs"):
                with self.assertRaisesRegex(RuntimeError, "^evgt_rs_unavailable$"):
                    vpn_tunnel.start_candidate(cand_ru, "device-test")

            for cand in (cand_ee, cand_ru):
                nft_payloads = []
                fake_proc = MagicMock()
                fake_proc.poll.return_value = None

                def fake_inside(args, check=True, data=None, **kwargs):
                    if args[:2] == ["ss", "-anu"]:
                        return subprocess.CompletedProcess(args, 0, "127.0.0.1:24573", "")
                    if args[:2] == ["nft", "-f"]:
                        nft_payloads.append(data)
                        return subprocess.CompletedProcess(args, 0, "", "")
                    return subprocess.CompletedProcess(args, 0, "", "")

                with self.subTest(cand_id=cand["id"]), patch.object(
                    vpn_tunnel, "find_evgt_rs_binary", return_value=Path("/opt/vpn-manager/bin/evgenium-tunnel-rs")
                ), patch.object(vpn_tunnel, "setup_network"), patch.object(
                    vpn_tunnel, "daemon_configs"
                ), patch.object(vpn_tunnel.subprocess, "Popen", return_value=fake_proc), patch.object(
                    vpn_tunnel, "inside", side_effect=fake_inside
                ), patch.object(vpn_tunnel, "start_daemon", return_value=MagicMock()), patch.object(
                    vpn_tunnel, "initiate_ike"
                ), patch.object(vpn_tunnel, "installed", return_value=True), patch.object(
                    vpn_tunnel, "prepare_data_plane"
                ), patch.object(vpn_tunnel, "egress_health", return_value=True):
                    vpn_tunnel.start_candidate(cand, "device-test")
                self.assertTrue(nft_payloads)
                self.assertIn(
                    f"ip daddr {cand['address']} udp dport {cand['port']} redirect to :24573",
                    nft_payloads[0],
                )

        rules = vpn_tunnel.full_firewall()
        self.assertIn("24582", rules)
        self.assertIn("24583", rules)


class M3F7UpdateChannelsAndGuardsTests(unittest.TestCase):
    def test_semver_comparison_handles_prereleases_and_build_metadata(self):
        self.assertGreater(vpnctl.compare_semver("0.7.1", "0.7.1-rc.1"), 0)
        self.assertGreater(vpnctl.compare_semver("0.7.1-rc.1", "0.7.0"), 0)
        self.assertLess(vpnctl.compare_semver("0.7.1-alpha.1", "0.7.1-alpha.beta"), 0)
        self.assertLess(vpnctl.compare_semver("0.7.1-1", "0.7.1-rc.1"), 0)
        self.assertEqual(vpnctl.compare_semver("0.7.0+build1", "0.7.0"), 0)
        with self.assertRaises(vpnctl.VPNError):
            vpnctl.parse_semver("not-a-semver")

    def test_resolve_manifest_url_preserves_sandbox_port_and_defaults(self):
        sandbox_settings = {
            "manager_manifest_url": "https://raw.githubusercontent.com:45678/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json"
        }
        self.assertEqual(vpnctl.resolve_manifest_url(sandbox_settings, None), sandbox_settings["manager_manifest_url"])
        self.assertEqual(
            vpnctl.resolve_manifest_url(sandbox_settings, "experimental"),
            "https://raw.githubusercontent.com:45678/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/experimental.json",
        )
        self.assertEqual(
            vpnctl.resolve_manifest_url({}, "experimental"),
            f"https://raw.githubusercontent.com/{vpnctl.REPO_SLUG}/main/update/experimental.json",
        )
        with self.assertRaises(vpnctl.VPNError):
            vpnctl.resolve_manifest_url({}, "bogus")

    def test_http_get_enforces_origin_allowlist_and_redirect_validation(self):
        for bad_url in (
            "http://raw.githubusercontent.com/a/b",
            "https://user:pass@raw.githubusercontent.com/a/b",
            "https://evil.example/update/stable.json",
            "https://github.com.evil.example/a/b",
        ):
            with self.subTest(bad_url=bad_url), self.assertRaises(vpnctl.VPNError):
                vpnctl.http_get(bad_url)

        handler = vpnctl._OriginCheckedRedirectHandler()
        req = vpnctl.urllib.request.Request("https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/v0.7.0/x")
        with self.assertRaises(vpnctl.VPNError):
            handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example/steal")

    def test_manager_update_manifest_blocks_downgrade_channel_mismatch_and_traversal(self):
        with patch.object(vpnctl, "MANAGER_VERSION", "0.7.0"):
            with patch.object(vpnctl, "http_get", return_value=json.dumps({"version": "0.6.6"}).encode()):
                with self.assertRaisesRegex(vpnctl.VPNError, "Откат версии заблокирован"):
                    vpnctl.manager_update_manifest({}, vpnctl.DEFAULT_MANIFEST_URL)

            with patch.object(vpnctl, "http_get", return_value=json.dumps({"version": "0.7.0-rc.1"}).encode()):
                with self.assertRaisesRegex(vpnctl.VPNError, "Откат версии заблокирован"):
                    vpnctl.manager_update_manifest({}, vpnctl.DEFAULT_MANIFEST_URL)

            wrong_channel = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.1",
                "url": f"https://raw.githubusercontent.com/{vpnctl.REPO_SLUG}/main/dist/vpn-manager-0.7.1.tar.gz",
                "sha256": "a" * 64,
            }
            with patch.object(vpnctl, "http_get", return_value=json.dumps(wrong_channel).encode()):
                with self.assertRaisesRegex(vpnctl.VPNError, "Канал в манифесте"):
                    vpnctl.manager_update_manifest({}, vpnctl.DEFAULT_MANIFEST_URL, expected_channel="experimental")

            for missing_version in ("0.7.1", "0.7.0"):
                missing_channel = {
                    "schema": 1,
                    "version": missing_version,
                    "url": f"https://raw.githubusercontent.com/{vpnctl.REPO_SLUG}/main/dist/vpn-manager-{missing_version}.tar.gz",
                    "sha256": "a" * 64,
                }
                with self.subTest(missing_version=missing_version), patch.object(
                    vpnctl, "http_get", return_value=json.dumps(missing_channel).encode()
                ):
                    with self.assertRaisesRegex(vpnctl.VPNError, "Канал в манифесте"):
                        vpnctl.manager_update_manifest({}, vpnctl.DEFAULT_MANIFEST_URL, expected_channel="stable")

            traversal = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.1",
                "url": f"https://raw.githubusercontent.com/{vpnctl.REPO_SLUG}/../other/repo/evil.tar.gz",
                "sha256": "a" * 64,
            }
            with patch.object(vpnctl, "http_get", return_value=json.dumps(traversal).encode()):
                with self.assertRaisesRegex(vpnctl.VPNError, "вне ожидаемого репозитория"):
                    vpnctl.manager_update_manifest({}, vpnctl.DEFAULT_MANIFEST_URL, expected_channel="stable")

    def test_install_sh_manifest_validator_honors_expected_channel(self):
        import re

        install_text = (ROOT / "install.sh").read_text(encoding="utf-8")
        m = re.search(
            r'readarray -t manifest < <\("\$PYTHON_BIN" - "\$\{tmp\}/stable\.json" "\$\{REPO\}" <<\'PY\'\n(.*?)\nPY\n\)',
            install_text,
            re.S,
        )
        self.assertIsNotNone(m, "install.sh manifest validator block must match sandbox.py regex")
        py_code = m.group(1)
        repo_slug = "velikiievgeniusultimate/Evgenium_Network_Linux"

        cases = [
            ("experimental", ROOT / "update/experimental.json", 0),
            ("testing", ROOT / "update/testing.json", 0),
            ("testing", ROOT / "update/experimental.json", 0),
            ("stable", ROOT / "update/experimental.json", 1),
            (None, ROOT / "update/stable.json", 0),
            (None, ROOT / "update/experimental.json", 1),
        ]
        for expected_channel, manifest_path, expected_rc in cases:
            env = {k: v for k, v in os.environ.items() if k != "EXPECTED_CHANNEL"}
            if expected_channel is not None:
                env["EXPECTED_CHANNEL"] = expected_channel
            with self.subTest(expected_channel=expected_channel, manifest=manifest_path.name):
                cp = subprocess.run(
                    [sys.executable, "-", str(manifest_path), repo_slug],
                    input=py_code,
                    text=True,
                    capture_output=True,
                    env=env,
                    check=False,
                )
                self.assertEqual(cp.returncode, expected_rc, cp.stderr)

    def test_cmd_ui_action_routes_update_channel_and_rejects_invalid_channel(self):
        import base64

        settings = {
            "manager_manifest_url": f"https://raw.githubusercontent.com/{vpnctl.REPO_SLUG}/main/update/stable.json"
        }
        payload = base64.urlsafe_b64encode(json.dumps({"action": "update", "channel": "experimental"}).encode()).decode()
        with patch.object(vpnctl, "manager_update_manifest") as upd:
            vpnctl.cmd_ui_action(settings, payload)
            upd.assert_called_once_with(
                settings,
                f"https://raw.githubusercontent.com/{vpnctl.REPO_SLUG}/main/update/experimental.json",
                expected_channel="experimental",
            )

        bad_payload = base64.urlsafe_b64encode(json.dumps({"action": "update", "channel": "evil"}).encode()).decode()
        with self.assertRaises(vpnctl.VPNError):
            vpnctl.cmd_ui_action(settings, bad_payload)

    def test_build_release_reuses_released_at_deterministically(self):
        with tempfile.TemporaryDirectory() as td:
            upd_dir = Path(td)
            url = "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz"
            (upd_dir / "stable.json").write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "channel": "stable",
                        "version": "0.7.0",
                        "url": url,
                        "sha256": "a" * 64,
                        "released_at": "2026-12-09T09:00:00Z",
                    }
                )
            )
            with patch.object(build_release, "UPDATE", upd_dir):
                self.assertEqual(
                    build_release.resolve_released_at("stable", "0.7.0", "a" * 64, url, "2026-12-09T12:00:00Z", None),
                    "2026-12-09T09:00:00Z",
                )
                self.assertEqual(
                    build_release.resolve_released_at("stable", "0.7.1", "b" * 64, url, "2026-12-09T12:00:00Z", None),
                    "2026-12-09T12:00:00Z",
                )


if __name__ == "__main__":
    unittest.main()
