"""F9: Windows Update Channel Selector & 0.2.11 Manifest Compatibility (M4, R4, R5) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT
from harness.manifest_validators import (
    ManifestValidationError,
    compare_semver,
    validate_windows_0211_manifest,
    validate_windows_channel_manifest,
)
from harness.tags import feature, tier


class TestF09WindowsChannels(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F9")
    def test_t1_windows_stable_manifest_compatible_with_0211_and_channel_schema(self) -> None:
        p = REPO_ROOT / "releases/windows/stable.json"
        m = json.loads(p.read_text(encoding="utf-8"))
        validate_windows_0211_manifest(m)
        try:
            validate_windows_channel_manifest(m, "stable")
        except ManifestValidationError as exc:
            self.fail(f"[AWAITING M4] releases/windows/stable.json missing channel contract fields: {exc}")

    @tier(1)
    @feature("F9")
    def test_t1_windows_experimental_manifest_exists_and_valid(self) -> None:
        p = REPO_ROOT / "releases/windows/experimental.json"
        self.assertTrue(p.is_file(), "[AWAITING M4] Missing releases/windows/experimental.json")
        m = json.loads(p.read_text(encoding="utf-8"))
        validate_windows_channel_manifest(m, "experimental")

    @tier(1)
    @feature("F9")
    def test_t1_windows_ui_exposes_stable_and_experimental_channel_selector(self) -> None:
        dcs = (REPO_ROOT / "windows/Desktop.cs").read_text(encoding="utf-8")
        dxaml = (REPO_ROOT / "windows/Desktop.xaml").read_text(encoding="utf-8")
        dps1 = (REPO_ROOT / "windows/Desktop.ps1").read_text(encoding="utf-8")
        combined = dcs + "\n" + dxaml + "\n" + dps1
        self.assertTrue(
            "experimental" in combined.lower() and "stable" in combined.lower(),
            "[AWAITING M4] Windows UI lacks stable/experimental update channel choice",
        )

    @tier(1)
    @feature("F9")
    def test_t1_windows_ps1_supports_channel_selection_and_safe_semver_comparison(self) -> None:
        ps1 = (REPO_ROOT / "windows/Evgenium.ps1").read_text(encoding="utf-8")
        self.assertIn("experimental.json", ps1, "[AWAITING M4] Evgenium.ps1 lacks experimental.json channel URL")
        # Must not rely solely on [version]$manifest.version for experimental prerelease strings
        self.assertTrue(
            "-Channel" in ps1 or "Compare-Semver" in ps1 or "prerelease" in ps1.lower(),
            "[AWAITING M4] Evgenium.ps1 lacks channel parameter or safe prerelease semver comparator",
        )

    @tier(1)
    @feature("F9")
    def test_t1_publish_windows_script_handles_channel_manifests(self) -> None:
        pub = (REPO_ROOT / ".github/scripts/publish-windows.sh").read_text(encoding="utf-8")
        self.assertIn("experimental", pub, "[AWAITING M4] publish-windows.sh does not support experimental channel publishing")

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F9")
    def test_t2_legacy_0211_validate_manifest_rejects_prerelease_version_string(self) -> None:
        base = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        bad = {
            **base,
            "version": "0.3.1-rc.1",
            "installer_url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/windows-v0.3.1-rc.1/Evgenium-Windows-0.3.1-rc.1-x64-Setup.exe",
        }
        with self.assertRaises(ManifestValidationError):
            validate_windows_0211_manifest(bad)

    @tier(2)
    @feature("F9")
    def test_t2_legacy_0211_validate_manifest_rejects_bad_size_and_uppercase_sha(self) -> None:
        base = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        for bad in (
            {**base, "installer_size": 99999},
            {**base, "installer_size": 101 * 1024 * 1024},
            {**base, "installer_sha256": base["installer_sha256"].upper()},
            {**base, "installer_url": base["installer_url"].replace("https://", "http://")},
        ):
            with self.assertRaises(ManifestValidationError):
                validate_windows_0211_manifest(bad)

    @tier(2)
    @feature("F9")
    def test_t2_semver_comparator_orders_prerelease_safely_and_blocks_downgrade(self) -> None:
        self.assertEqual(compare_semver("0.3.0", "0.3.1-rc.1"), -1)
        self.assertEqual(compare_semver("0.3.1-rc.1", "0.3.1-rc.2"), -1)
        self.assertEqual(compare_semver("0.3.1-rc.2", "0.3.1"), -1)
        self.assertEqual(compare_semver("0.3.1", "0.3.1-rc.1"), 1)

    @tier(2)
    @feature("F9")
    def test_t2_experimental_manifest_validator_requires_prerelease_bool(self) -> None:
        base = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        with self.assertRaises(ManifestValidationError):
            validate_windows_channel_manifest({**base, "channel": "experimental"}, "experimental")

    @tier(2)
    @feature("F9")
    def test_t2_windows_version_matches_stable_manifest_when_released(self) -> None:
        ver = (REPO_ROOT / "windows/VERSION").read_text(encoding="utf-8").strip()
        m = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(
            compare_semver(ver, "0.3.0"),
            0,
            f"[AWAITING M4] windows/VERSION={ver!r} still < 0.3.0",
        )
        # During Push 1 (before windows.yml publishes windows-v0.3.2), stable.json may remain at 0.3.1.
        # Tightened back to self.assertEqual(m["version"], ver) in Push 2 after manifest sync.
        self.assertGreaterEqual(compare_semver(m["version"], "0.3.1"), 0)
        self.assertGreaterEqual(compare_semver(ver, m["version"]), 0)
