"""F2: StarFive-Connect Baseline Benchmarks (M1) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

import starfive_dual_path_harness as sf_harness
from harness import REPO_ROOT, STARFIVE_DIR
from harness.tags import feature, tier

BENCHMARK_DOC = REPO_ROOT / "docs/BENCHMARKS_BASELINE.md"


def _read_benchmarks() -> str:
    if not BENCHMARK_DOC.is_file():
        raise AssertionError(f"[AWAITING M1] Missing baseline benchmark report: {BENCHMARK_DOC}")
    return BENCHMARK_DOC.read_text(encoding="utf-8")


class TestF02StarFiveBenchmarks(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F2")
    def test_t1_baseline_benchmarks_doc_exists_and_covers_both_servers(self) -> None:
        text = _read_benchmarks()
        self.assertIn("195.209.211.163", text, "[AWAITING M1] Baseline benchmarks missing HSVDS IP")
        self.assertIn("38.180.164.67", text, "[AWAITING M1] Baseline benchmarks missing Estonia IP")

    @tier(1)
    @feature("F2")
    def test_t1_baseline_benchmarks_document_isolated_netns_methodology(self) -> None:
        text = _read_benchmarks().lower()
        self.assertTrue("netns" in text or "namespace" in text, "[AWAITING M1] Missing isolated netns methodology")
        self.assertIn("starfive", text)

    @tier(1)
    @feature("F2")
    def test_t1_baseline_benchmarks_contain_throughput_and_latency_numbers(self) -> None:
        text = _read_benchmarks()
        self.assertRegex(text, r"(?i)(mbps|мбит|throughput)", "[AWAITING M1] Missing throughput measurements")
        self.assertRegex(text, r"(?i)(ms|мс|latency|rtt)", "[AWAITING M1] Missing latency/RTT measurements")

    @tier(1)
    @feature("F2")
    @unittest.skipUnless((STARFIVE_DIR / "ssh-starfive.sh").is_file(), "Requires local StarFive-Connect directory")
    def test_t1_starfive_connect_resources_present_and_executable(self) -> None:
        ssh_sh = STARFIVE_DIR / "ssh-starfive.sh"
        self.assertTrue(ssh_sh.is_file(), f"Missing {ssh_sh}")
        self.assertTrue(os.access(ssh_sh, os.X_OK), f"{ssh_sh} must be executable")
        self.assertTrue((STARFIVE_DIR / "known_hosts").is_file())
        self.assertTrue((STARFIVE_DIR / "starfive_ed25519").is_file())

    @tier(1)
    @feature("F2")
    def test_t1_starfive_harness_dry_run_emits_valid_json(self) -> None:
        cp = subprocess.run(
            ["python3", str(REPO_ROOT / "tests/e2e/starfive_dual_path_harness.py"), "--dry-run", "--json"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(cp.returncode, 0, cp.stderr)
        data = json.loads(cp.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["before"]["codex_egress_ip"], "38.180.164.67")

    @tier(1)
    @feature("F2")
    @unittest.skipUnless(os.environ.get("EVG_E2E_LIVE_STARFIVE") == "1", "Live StarFive test gated by EVG_E2E_LIVE_STARFIVE=1")
    def test_t1_live_starfive_host_baseline_intact(self) -> None:
        snap = sf_harness._capture_host_snapshot("external", sf_harness.make_netns_name())
        self.assertEqual(snap["tunnel_service"], "active")
        self.assertEqual(snap["watchdog_timer"], "active")
        self.assertTrue(snap["vpn_active"])

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F2")
    def test_t2_harness_rejects_host_active_identity_reuse(self) -> None:
        for forbidden in ("starfive-tunnel", "/etc/vpn-manager/starfive-tunnel", "default", ""):
            with self.assertRaises(ValueError):
                sf_harness.validate_probe_identity(forbidden)

    @tier(2)
    @feature("F2")
    def test_t2_harness_cli_rejects_invalid_ssh_mode(self) -> None:
        cp = subprocess.run(
            ["python3", str(REPO_ROOT / "tests/e2e/starfive_dual_path_harness.py"), "--dry-run", "--mode", "invalid"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertNotEqual(cp.returncode, 0)

    @tier(2)
    @feature("F2")
    def test_t2_netns_name_is_pid_scoped_and_safe(self) -> None:
        name1 = sf_harness.make_netns_name(1234)
        name2 = sf_harness.make_netns_name(5678)
        self.assertNotEqual(name1, name2)
        self.assertRegex(name1, r"^evg-e2e-\d+$")

    @tier(2)
    @feature("F2")
    @unittest.skipUnless((STARFIVE_DIR / "ssh-starfive.sh").is_file(), "Requires local StarFive-Connect directory")
    def test_t2_ssh_wrapper_rejects_unknown_mode_without_connecting(self) -> None:
        cp = subprocess.run(
            [str(STARFIVE_DIR / "ssh-starfive.sh"), "bogus-mode", "true"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(cp.returncode, 2)

    @tier(2)
    @feature("F2")
    def test_t2_baseline_benchmarks_contain_no_private_keys_or_tokens(self) -> None:
        text = _read_benchmarks()
        self.assertNotRegex(text, r"EVN1-[A-Za-z0-9_-]{43}")
        self.assertNotIn("PRIVATE KEY", text)
