"""F1: Stage 1 Audit Report (M1) — Tier 1 & Tier 2 opaque-box E2E tests."""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT
from harness.tags import feature, tier

AUDIT_DOC = REPO_ROOT / "docs/AUDIT_REPORT.md"


def _read_audit() -> str:
    if not AUDIT_DOC.is_file():
        raise AssertionError(f"[AWAITING M1] Missing required audit deliverable: {AUDIT_DOC}")
    return AUDIT_DOC.read_text(encoding="utf-8")


class TestF01AuditDocs(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F1")
    def test_t1_audit_report_exists_and_non_empty(self) -> None:
        text = _read_audit()
        self.assertGreater(len(text.strip()), 1500, "[AWAITING M1] Audit report is missing substantive content")

    @tier(1)
    @feature("F1")
    def test_t1_audit_covers_all_project_platforms(self) -> None:
        text = _read_audit().lower()
        for platform_kw in ("linux", "windows", "android", "server", "wireguard"):
            self.assertIn(platform_kw, text, f"[AWAITING M1] Audit report omits platform/subsystem {platform_kw!r}")

    @tier(1)
    @feature("F1")
    def test_t1_audit_documents_key_bugs_with_file_evidence(self) -> None:
        text = _read_audit()
        expected_refs = ("vpnctl.py", "install.sh", "Evgenium.ps1", "AppUpdates.java", "wireguard_backend.py")
        found = [ref for ref in expected_refs if ref in text]
        self.assertGreaterEqual(len(found), 4, f"[AWAITING M1] Expected concrete file citations in audit, found {found}")

    @tier(1)
    @feature("F1")
    def test_t1_audit_includes_bold_architectural_proposals(self) -> None:
        text = _read_audit().lower()
        self.assertIn("rust", text, "[AWAITING M1] Audit report must include Rust tunnel architectural proposal")
        has_multipath_or_quic = ("quic" in text) or ("multipath" in text) or ("evgenium-tunnel-rs" in text)
        self.assertTrue(has_multipath_or_quic, "[AWAITING M1] Audit report must include bold transport/multipath architecture proposals")

    @tier(1)
    @feature("F1")
    def test_t1_audit_references_baseline_benchmarks(self) -> None:
        text = _read_audit()
        self.assertTrue(
            "BENCHMARKS_BASELINE.md" in text or "StarFive" in text,
            "[AWAITING M1] Audit report should reference StarFive-Connect baseline benchmarks",
        )

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F1")
    def test_t2_audit_contains_no_leaked_secrets_or_tokens(self) -> None:
        text = _read_audit()
        self.assertIsNone(re.search(r"EVN1-[A-Za-z0-9_-]{43}", text), "Real client token leaked into audit doc")
        self.assertNotIn("-----BEGIN RSA PRIVATE KEY-----", text)
        self.assertNotIn("-----BEGIN OPENSSH PRIVATE KEY-----", text)

    @tier(2)
    @feature("F1")
    def test_t2_audit_has_severity_classification(self) -> None:
        text = _read_audit().lower()
        self.assertTrue(
            any(lvl in text for lvl in ("critical", "high", "medium", "критич", "высок")),
            "[AWAITING M1] Audit report lacks bug severity classification",
        )

    @tier(2)
    @feature("F1")
    def test_t2_audit_cited_repo_paths_actually_exist(self) -> None:
        text = _read_audit()
        cited = re.findall(r"`((?:src|windows|android|server)/[A-Za-z0-9_./-]+\.[A-Za-z0-9]+)`", text)
        self.assertGreater(len(cited), 0, "[AWAITING M1] No backticked source file paths found in audit report")
        missing = [p for p in set(cited) if not (REPO_ROOT / p).exists() and "evgenium-tunnel-rs" not in p]
        self.assertEqual(missing, [], f"Audit report cites non-existent paths: {missing}")

    @tier(2)
    @feature("F1")
    def test_t2_audit_valid_utf8_and_no_placeholder_markers(self) -> None:
        text = _read_audit()
        for bad in ("TODO: fill", "TBD", "PLACEHOLDER", "Lorem ipsum"):
            self.assertNotIn(bad, text, f"Unfinished marker {bad!r} in audit report")

    @tier(2)
    @feature("F1")
    def test_t2_audit_lists_known_pool_and_updater_risks(self) -> None:
        text = _read_audit()
        self.assertTrue(
            ("10.78.0" in text or "/24" in text) and ("Queue(32)" in text or "Validate-Manifest" in text or "inactivity" in text.lower()),
            "[AWAITING M1] Audit report omits critical WG /24 pool or transport/updater findings",
        )
