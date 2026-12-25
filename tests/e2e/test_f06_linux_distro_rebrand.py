"""F6: Linux Client Rebrand, 10-Distro Universality & Tunnel Fixes (M3) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT
from harness.os_release import NEGATIVE_DISTROS, POSITIVE_DISTROS
from harness.qml_driver import find_qmllint
from harness.sandbox import run_install_distro_probe
from harness.tags import feature, tier


def _load_support_reports():
    spec = importlib.util.spec_from_file_location("evg_e2e_support_reports", REPO_ROOT / "src/support_reports.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


class _FakeTunnel:
    FULL_HOST = "nonexistent-if-e2e"
    NS = "nonexistent-ns-e2e"
    CANDIDATES = []

    def __init__(self, root: Path) -> None:
        self.ROOT = root

    def full_state(self) -> Path:
        return self.ROOT / "full-network.json"

    def saved(self) -> dict:
        return {"active": False}

    def full_guard_active(self) -> bool:
        return False

    def write(self, path: Path, text: str) -> None:
        path.write_text(text, encoding="utf-8")


class TestF06LinuxDistroRebrand(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F6")
    def test_t1_linux_client_and_docs_rebranded_to_evgeniumvpn(self) -> None:
        targets = (
            REPO_ROOT / "src/evgenium_gui.py",
            REPO_ROOT / "src/evgenium_gui.qml",
            REPO_ROOT / "install.sh",
            REPO_ROOT / "README.md",
        )
        for path in targets:
            txt = path.read_text(encoding="utf-8")
            self.assertIn("EvgeniumVPN", txt, f"[AWAITING M3] {path.name} not rebranded to EvgeniumVPN")
            self.assertNotIn("Evgenium Network", txt, f"[AWAITING M3] Stale 'Evgenium Network' in {path.name}")
        # Also verify VERSION >= 0.7.0 for EvgeniumVPN Linux release
        ver = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        parts = tuple(int(x) for x in ver.split(".")[:3])
        self.assertGreaterEqual(parts, (0, 7, 0), f"[AWAITING M3] Linux VERSION={ver!r} < 0.7.0")

    @tier(1)
    @feature("F6")
    def test_t1_install_sh_detects_all_10_distros_inside_bwrap(self) -> None:
        failures = []
        for fx in POSITIVE_DISTROS:
            rc, _out, err, detected = run_install_distro_probe(
                fx.os_release_text,
                arch_release=fx.has_arch_release,
                cli_only=fx.requires_cli_only,
            )
            if rc != 0 or detected != fx.expected_install_distro:
                failures.append(f"{fx.name} ({fx.distro_id}): rc={rc} detected={detected!r} err={err.strip()!r}")
        self.assertEqual(
            failures,
            [],
            f"[AWAITING M3] install.sh distro detection failed for: {failures}",
        )

    @tier(1)
    @feature("F6")
    def test_t1_support_reports_maps_all_10_distros_without_other_collapse(self) -> None:
        sr = _load_support_reports()
        collapsed = []
        with tempfile.TemporaryDirectory(prefix="evg_f06_sr_") as td:
            tunnel = _FakeTunnel(Path(td))
            for fx in POSITIVE_DISTROS:
                os_rel = {"ID": fx.distro_id}
                if fx.id_like:
                    os_rel["ID_LIKE"] = fx.id_like
                with patch.object(sr.platform, "freedesktop_os_release", return_value=os_rel), patch.object(
                    sr.platform, "machine", return_value="x86_64"
                ):
                    report = sr.prepare(tunnel, "0.7.0")
                    if report["system"] == "other":
                        collapsed.append(fx.distro_id)
        self.assertEqual(
            collapsed,
            [],
            f"[AWAITING M3] support_reports.py collapsed recognized distros to 'other': {collapsed}",
        )

    @tier(1)
    @feature("F6")
    def test_t1_linux_preserves_backward_compatible_repo_and_paths(self) -> None:
        install_txt = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
        vpnctl_txt = (REPO_ROOT / "src/vpnctl.py").read_text(encoding="utf-8")
        vpn_tunnel_txt = (REPO_ROOT / "src/vpn_tunnel.py").read_text(encoding="utf-8")
        self.assertIn("velikiievgeniusultimate/Evgenium_Network_Linux", install_txt)
        self.assertIn("/etc/vpn-manager", vpnctl_txt)
        self.assertIn("evgenium-vpn.service", vpn_tunnel_txt)

    @tier(1)
    @feature("F6")
    def test_t1_linux_routes_retire_rs_and_retain_both_evgt_entries(self) -> None:
        import runpy
        tunnel = runpy.run_path(str(REPO_ROOT / "src/vpn_tunnel.py"))
        choices = {c["id"]: c for c in tunnel["CANDIDATES"]}
        self.assertEqual(set(choices), {"ru-udp", "ee-tls", "ee-evgt", "ee-evgt-ru"})
        self.assertTrue(choices["ee-evgt"]["evgt"])
        self.assertEqual(choices["ee-evgt-ru"]["transport_port"], 24579)
        self.assertNotIn("find_evgt_rs_binary", tunnel)
        for port in ("24582", "24583"):
            self.assertNotIn(port, tunnel["full_firewall"]())

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F6")
    def test_t2_install_sh_rejects_unknown_and_empty_os_release_in_bwrap(self) -> None:
        for name, content in NEGATIVE_DISTROS:
            with self.subTest(os_case=name):
                rc, _out, _err, _det = run_install_distro_probe(content, arch_release=False, cli_only=True)
                self.assertNotEqual(rc, 0, f"install.sh unexpectedly accepted {name}")

    @tier(2)
    @feature("F6")
    def test_t2_install_sh_requires_cli_only_on_debian_derivatives(self) -> None:
        debian = next(d for d in POSITIVE_DISTROS if d.distro_id == "debian")
        rc, _out, err, _det = run_install_distro_probe(debian.os_release_text, arch_release=False, cli_only=False)
        self.assertNotEqual(rc, 0)
        self.assertIn("--cli-only", err)

    @tier(2)
    @feature("F6")
    def test_t2_install_sh_refuses_root_execution(self) -> None:
        install_txt = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("if [[ ${EUID} -eq 0 ]]", install_txt)

    @tier(2)
    @feature("F6")
    def test_t2_support_reports_rejects_invalid_schema_and_arch(self) -> None:
        sr = _load_support_reports()
        bad = {"schema": 1, "event": "support_bundle", "consent": True, "report_id": "a" * 32,
               "manager": "0.7.0", "architecture": "mips64", "system": "arch"}
        with self.assertRaises(ValueError):
            sr.clean_bundle(bad)
        with self.assertRaises(ValueError):
            sr.clean_bundle({**bad, "architecture": "x86_64", "consent": False})

    @tier(2)
    @feature("F6")
    def test_t2_linux_syntax_self_tests_and_qmllint_pass(self) -> None:
        self.assertEqual(subprocess.run(["bash", "-n", str(REPO_ROOT / "install.sh")], check=False).returncode, 0)
        self.assertEqual(subprocess.run(["python3", str(REPO_ROOT / "src/vpnctl.py"), "--self-test"], capture_output=True, check=False).returncode, 0)
        self.assertEqual(subprocess.run(["python3", str(REPO_ROOT / "src/evgenium_gui.py"), "--self-test"], capture_output=True, check=False).returncode, 0)
        qmllint = find_qmllint()
        self.assertIsNotNone(qmllint)
        cp = subprocess.run([qmllint, "--unqualified", "info", str(REPO_ROOT / "src/evgenium_gui.qml")], capture_output=True, text=True, check=False)
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
