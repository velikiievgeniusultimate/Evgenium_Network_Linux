"""F13: GitHub Stable Release & Previous-Version Updater E2E (M6, R5) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

import github_release_e2e as gh_e2e
from harness import REPO_ROOT
from harness.manifest_validators import (
    ManifestValidationError,
    compare_semver,
    validate_android_0211_manifest,
    validate_windows_0211_manifest,
)
from harness.sandbox import run_vpnctl_sandbox
from harness.tags import feature, tier


class TestF13GitHubRelease(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F13")
    def test_t1_all_three_platforms_bumped_to_evgeniumvpn_stable_versions(self) -> None:
        linux_v = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        win_v = (REPO_ROOT / "windows/VERSION").read_text(encoding="utf-8").strip()
        and_vc, _and_vn = gh_e2e.parse_android_prepare_version()
        self.assertGreaterEqual(compare_semver(linux_v, "0.7.0"), 0, f"[AWAITING M3/M6] Linux VERSION={linux_v!r} < 0.7.0")
        self.assertGreaterEqual(compare_semver(win_v, "0.3.0"), 0, f"[AWAITING M4/M6] Windows VERSION={win_v!r} < 0.3.0")
        self.assertGreaterEqual(and_vc, 23, f"[AWAITING M5/M6] Android versionCode={and_vc} < 23")

    @tier(1)
    @feature("F13")
    def test_t1_linux_066_client_discovers_and_upgrades_from_repo_stable_manifest(self) -> None:
        stable_p = REPO_ROOT / "update/stable.json"
        stable = json.loads(stable_p.read_text(encoding="utf-8"))
        self.assertGreaterEqual(
            compare_semver(stable["version"], "0.7.0"),
            0,
            f"[AWAITING M3/M6] update/stable.json version={stable['version']!r} still < 0.7.0",
        )
        tar_name = Path(stable["url"]).name
        tar_path = REPO_ROOT / "dist" / tar_name
        self.assertTrue(tar_path.is_file(), f"Missing {tar_path}")

        local_manifest = {
            **stable,
            "url": f"https://raw.githubusercontent.com:{{PORT}}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/{tar_name}",
        }
        res = run_vpnctl_sandbox(
            initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
            routes={
                "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                    "status": 200,
                    "ctype": "application/json",
                    "body": json.dumps(local_manifest),
                },
                f"/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/{tar_name}": {
                    "status": 200,
                    "ctype": "application/octet-stream",
                    "file_path": str(tar_path),
                },
            },
            commands=[
                {"argv": ["/usr/local/bin/vpn", "update"]},
                {"argv": ["/usr/local/bin/vpn", "version"]},
            ],
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.extra["results"][0]["returncode"], 0, res.extra["results"][0]["stderr"])
        self.assertIn(stable["version"], res.extra["results"][1]["stdout"])

    @tier(1)
    @feature("F13")
    def test_t1_legacy_windows_0211_and_android_0211_beta_accept_repo_stable_manifests(self) -> None:
        win_stable = json.loads((REPO_ROOT / "releases/windows/stable.json").read_text(encoding="utf-8"))
        validate_windows_0211_manifest(win_stable)
        self.assertGreaterEqual(
            compare_semver(win_stable["version"], "0.3.0"),
            0,
            f"[AWAITING M4/M6] releases/windows/stable.json still at {win_stable['version']!r}",
        )
        and_beta = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        try:
            offered = validate_android_0211_manifest(and_beta, installed_vc=22)
        except ManifestValidationError as exc:
            self.fail(f"[AWAITING M5/M6] Android 0.2.11-beta cannot discover new stable via beta.json: {exc}")
        self.assertGreaterEqual(offered, 23)

    @tier(1)
    @feature("F13")
    def test_t1_github_release_e2e_dry_run_audits_all_manifests(self) -> None:
        report = gh_e2e.audit_local_manifests(require_target_versions=True)
        self.assertTrue(report["ok"], f"github_release_e2e audit errors: {report['errors']}")

    @tier(1)
    @feature("F13")
    def test_t1_linux_stable_manifest_matches_dist_tarball_sha256(self) -> None:
        stable = json.loads((REPO_ROOT / "update/stable.json").read_text(encoding="utf-8"))
        tar_path = REPO_ROOT / "dist" / Path(stable["url"]).name
        self.assertTrue(tar_path.is_file())
        self.assertEqual(hashlib.sha256(tar_path.read_bytes()).hexdigest(), stable["sha256"])

    @tier(1)
    @feature("F13")
    @unittest.skipUnless(os.environ.get("EVG_E2E_LIVE_GITHUB") == "1", "Live GitHub release check gated by EVG_E2E_LIVE_GITHUB=1")
    def test_t1_live_gh_release_view_and_asset_reachability(self) -> None:
        report = gh_e2e.verify_live_github_releases()
        self.assertTrue(report["ok"], f"Live GitHub release verification failed: {report['errors']}")

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F13")
    def test_t2_audit_rejects_draft_or_prerelease_on_stable_tag(self) -> None:
        fake_manifests = {
            "linux": {
                "url": "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz",
                "sha256": "a" * 64,
                "size": 111111,
            },
            "windows": {
                "installer_url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/windows-v0.3.0/Evgenium-Windows-0.3.0-x64-Setup.exe",
                "installer_sha256": "b" * 64,
                "installer_size": 222222,
            },
            "android": {
                "url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/android-v0.3.0/Evgenium-Android-0.3.0.apk",
                "sha256": "c" * 64,
                "size": 333333,
            },
        }
        fake_local = {
            "mode": "dry-run",
            "versions": {"linux": "0.7.0", "windows": "0.3.0", "android_vc": 23, "android_vn": "0.3.0"},
            "manifests": fake_manifests,
            "ok": True,
            "errors": [],
            "warnings": [],
        }

        def _payload(tag: str, asset_name: str, size: int, sha: str, *, is_draft: bool = False, is_pre: bool = False) -> str:
            return json.dumps({
                "tagName": tag,
                "isDraft": is_draft,
                "isPrerelease": is_pre,
                "assets": [{"name": asset_name, "size": size, "digest": f"sha256:{sha}"}],
            })

        def _make_gh_runner(overrides: dict[str, str]):
            def _run(cmd, **_kwargs):
                tag = cmd[3]
                defaults = {
                    "v0.7.0": _payload("v0.7.0", "vpn-manager-0.7.0.tar.gz", 111111, "a" * 64),
                    "windows-v0.3.0": _payload("windows-v0.3.0", "Evgenium-Windows-0.3.0-x64-Setup.exe", 222222, "b" * 64),
                    "android-v0.3.0": _payload("android-v0.3.0", "Evgenium-Android-0.3.0.apk", 333333, "c" * 64),
                }
                stdout = overrides.get(tag, defaults[tag])
                return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")
            return _run

        mock_resp = MagicMock()
        mock_resp.__enter__.return_value.status = 200
        mock_resp.__exit__.return_value = False

        with (
            patch.object(gh_e2e, "audit_local_manifests", return_value=fake_local),
            patch.object(gh_e2e.urllib.request, "urlopen", return_value=mock_resp),
        ):
            # 1. Draft release on v0.7.0 must fail
            with patch.object(
                gh_e2e.subprocess,
                "run",
                side_effect=_make_gh_runner({
                    "v0.7.0": _payload("v0.7.0", "vpn-manager-0.7.0.tar.gz", 111111, "a" * 64, is_draft=True)
                }),
            ):
                rep_draft = gh_e2e.verify_live_github_releases()
                self.assertFalse(rep_draft["ok"])
                self.assertIn("draft", "\n".join(rep_draft["errors"]).lower())

            # 2. Prerelease flag on windows-v0.3.0 must fail
            with patch.object(
                gh_e2e.subprocess,
                "run",
                side_effect=_make_gh_runner({
                    "windows-v0.3.0": _payload("windows-v0.3.0", "Evgenium-Windows-0.3.0-x64-Setup.exe", 222222, "b" * 64, is_pre=True)
                }),
            ):
                rep_pre = gh_e2e.verify_live_github_releases()
                self.assertFalse(rep_pre["ok"])
                self.assertIn("prerelease", "\n".join(rep_pre["errors"]).lower())

            # 3. Asset size mismatch on windows-v0.3.0 must fail
            with patch.object(
                gh_e2e.subprocess,
                "run",
                side_effect=_make_gh_runner({
                    "windows-v0.3.0": _payload("windows-v0.3.0", "Evgenium-Windows-0.3.0-x64-Setup.exe", 12345, "b" * 64)
                }),
            ):
                rep_size = gh_e2e.verify_live_github_releases()
                self.assertFalse(rep_size["ok"])
                self.assertIn("size", "\n".join(rep_size["errors"]).lower())

            # 4. Asset name / sha256 mismatch on android-v0.3.0 must fail
            with patch.object(
                gh_e2e.subprocess,
                "run",
                side_effect=_make_gh_runner({
                    "android-v0.3.0": _payload("android-v0.3.0", "WrongName.apk", 333333, "c" * 64)
                }),
            ):
                rep_name = gh_e2e.verify_live_github_releases()
                self.assertFalse(rep_name["ok"])
                self.assertIn("missing expected asset", "\n".join(rep_name["errors"]).lower())

            # 5. Positive control: all valid stable releases pass
            with patch.object(gh_e2e.subprocess, "run", side_effect=_make_gh_runner({})):
                rep_ok = gh_e2e.verify_live_github_releases()
                self.assertTrue(rep_ok["ok"], rep_ok["errors"])
                self.assertEqual(rep_ok["errors"], [])

    @tier(2)
    @feature("F13")
    def test_t2_audit_rejects_windows_manifest_missing_legacy_0211_keys(self) -> None:
        # If someone emits sha256/size instead of installer_sha256/installer_size, 0.2.11 fails!
        broken = {
            "schema": 2,
            "version": "0.3.0",
            "installer_url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/windows-v0.3.0/Evgenium-Windows-0.3.0-x64-Setup.exe",
            "sha256": "a" * 64,
            "size": 25000000,
        }
        with self.assertRaises(ManifestValidationError):
            validate_windows_0211_manifest(broken)

    @tier(2)
    @feature("F13")
    def test_t2_audit_rejects_android_manifest_missing_url_or_stale_vc(self) -> None:
        broken_no_url = {
            "schema": 1,
            "version": "0.3.0",
            "version_code": 23,
            "size": 33000000,
            "sha256": "a" * 64,
            "apk_url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/android-v0.3.0/Evgenium-Android-0.3.0.apk",
        }
        with self.assertRaises(ManifestValidationError):
            validate_android_0211_manifest(broken_no_url, installed_vc=22)

    @tier(2)
    @feature("F13")
    def test_t2_github_release_e2e_cli_returns_nonzero_when_versions_unreleased(self) -> None:
        cp = subprocess.run(
            ["python3", str(REPO_ROOT / "tests/e2e/github_release_e2e.py"), "--dry-run", "--json"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        data = json.loads(cp.stdout)
        # Dry-run exit code must strictly reflect data['ok']
        self.assertEqual(cp.returncode == 0, data["ok"])
        if not data["ok"]:
            self.assertGreater(len(data["errors"]), 0)

    @tier(2)
    @feature("F13")
    def test_t2_manifest_urls_never_reference_foreign_github_repo(self) -> None:
        for p in (
            REPO_ROOT / "update/stable.json",
            REPO_ROOT / "update/testing.json",
            REPO_ROOT / "releases/windows/stable.json",
            REPO_ROOT / "releases/android/beta.json",
        ):
            txt = p.read_text(encoding="utf-8")
            self.assertIn("velikiievgeniusultimate/Evgenium_Network_Linux", txt, f"Unexpected repo slug in {p}")
