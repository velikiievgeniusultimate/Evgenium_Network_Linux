"""F11: Android Update Channel Selector & beta.json Compatibility (M5, R4, R5) — Tier 1 & Tier 2 E2E tests."""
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
    ANDROID_PACKAGE,
    ANDROID_RELEASE_SIGNER,
    ManifestValidationError,
    validate_allowed_github_url,
    validate_android_0211_manifest,
)
from harness.tags import feature, tier

ANDROID_OVERLAY = REPO_ROOT / "android/overlay/java/org/strongswan/android/evgenium"


class TestF11AndroidChannels(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F11")
    def test_t1_android_stable_experimental_beta_manifests_exist_and_valid(self) -> None:
        for fname in ("stable.json", "experimental.json", "beta.json"):
            p = REPO_ROOT / "releases/android" / fname
            self.assertTrue(p.is_file(), f"[AWAITING M5] Missing releases/android/{fname}")
            m = json.loads(p.read_text(encoding="utf-8"))
            validate_android_0211_manifest(m, installed_vc=22)

    @tier(1)
    @feature("F11")
    def test_t1_android_beta_json_points_to_new_stable_for_0211_beta_upgrade(self) -> None:
        beta = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        try:
            offered_vc = validate_android_0211_manifest(beta, installed_vc=22)
        except ManifestValidationError as exc:
            self.fail(f"[AWAITING M5/M6] 0.2.11-beta client cannot upgrade via releases/android/beta.json: {exc}")
        self.assertGreaterEqual(offered_vc, 23)

    @tier(1)
    @feature("F11")
    def test_t1_android_home_activity_and_app_updates_expose_channel_picker(self) -> None:
        home = (ANDROID_OVERLAY / "HomeActivity.java").read_text(encoding="utf-8")
        app_upd = (ANDROID_OVERLAY / "AppUpdates.java").read_text(encoding="utf-8")
        self.assertTrue(
            "experimental" in (home + app_upd).lower() and "stable" in (home + app_upd).lower(),
            "[AWAITING M5] Android HomeActivity/AppUpdates lacks stable vs experimental channel selector",
        )
        self.assertIn("stable.json", app_upd, "[AWAITING M5] AppUpdates.java lacks stable.json URL")
        self.assertIn("experimental.json", app_upd, "[AWAITING M5] AppUpdates.java lacks experimental.json URL")

    @tier(1)
    @feature("F11")
    def test_t1_android_update_policy_allows_github_https_origins(self) -> None:
        policy = (ANDROID_OVERLAY / "UpdatePolicy.java").read_text(encoding="utf-8")
        self.assertIn('"https".equals(u.getScheme())', policy)
        self.assertIn("u.getUserInfo() == null", policy)
        self.assertIn("u.getPort() == 443", policy)
        for host in (
            "raw.githubusercontent.com",
            "github.com",
            "objects.githubusercontent.com",
            "release-assets.githubusercontent.com",
        ):
            self.assertIn(f'"{host}"', policy)
            validate_allowed_github_url(f"https://{host}/velikiievgeniusultimate/Evgenium_Network_Linux/main/releases/android/stable.json")

    @tier(1)
    @feature("F11")
    def test_t1_android_update_policy_validates_package_signer_and_version_code(self) -> None:
        policy = (ANDROID_OVERLAY / "UpdatePolicy.java").read_text(encoding="utf-8")
        self.assertIn("PACKAGE.equals(pkg)", policy)
        self.assertIn("SIGNER.equals(signer)", policy)
        self.assertIn("offered <= installed", policy)
        self.assertIn("archive != offered", policy)
        sample = {
            "schema": 1,
            "version": "0.3.0",
            "version_code": 23,
            "size": 33000000,
            "sha256": "a" * 64,
            "url": "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/android-v0.3.0/Evgenium-Android-0.3.0.apk",
        }
        self.assertEqual(validate_android_0211_manifest(sample, installed_vc=22), 23)

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F11")
    def test_t2_android_update_policy_rejects_untrusted_origins_ports_and_userinfo(self) -> None:
        bad_urls = (
            "http://github.com/a.apk",
            "https://user:pass@github.com/a.apk",
            "https://github.com:8443/a.apk",
            "https://github.com.evil.example/a.apk",
            "https://evil.example/a.apk",
        )
        for url in bad_urls:
            with self.assertRaises(ManifestValidationError, msg=f"Should reject {url}"):
                validate_allowed_github_url(url)

    @tier(2)
    @feature("F11")
    def test_t2_android_rejects_equal_or_lower_version_code(self) -> None:
        beta = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        for vc in (22, 21, 0):
            with self.assertRaises(ManifestValidationError):
                validate_android_0211_manifest({**beta, "version_code": vc}, installed_vc=22)

    @tier(2)
    @feature("F11")
    def test_t2_android_rejects_wrong_signer_and_archive_version_mismatch(self) -> None:
        beta = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        with self.assertRaises(ManifestValidationError):
            validate_android_0211_manifest({**beta, "version_code": 23}, installed_vc=22, signer="f" * 64)
        with self.assertRaises(ManifestValidationError):
            validate_android_0211_manifest({**beta, "version_code": 23}, installed_vc=22, archive_vc=22)
        with self.assertRaises(ManifestValidationError):
            validate_android_0211_manifest({**beta, "version_code": 23}, installed_vc=22, pkg="com.evil.app")

    @tier(2)
    @feature("F11")
    def test_t2_android_rejects_missing_url_or_oversized_apk(self) -> None:
        beta = json.loads((REPO_ROOT / "releases/android/beta.json").read_text(encoding="utf-8"))
        for bad in (
            {**beta, "version_code": 23, "url": ""},
            {**beta, "version_code": 23, "size": 999},
            {**beta, "version_code": 23, "size": 121 * 1024 * 1024},
        ):
            with self.assertRaises(ManifestValidationError):
                validate_android_0211_manifest(bad, installed_vc=22)

    @tier(2)
    @feature("F11")
    def test_t2_android_app_updates_bounds_redirect_hops_and_manifest_bytes(self) -> None:
        app_upd = (ANDROID_OVERLAY / "AppUpdates.java").read_text(encoding="utf-8")
        self.assertIn("for (int i = 0; i < 5; i++)", app_upd)
        self.assertIn("Credentials.read(in, 16384)", app_upd)
        self.assertIn(ANDROID_PACKAGE, (ANDROID_OVERLAY / "UpdatePolicy.java").read_text(encoding="utf-8"))
        self.assertIn(ANDROID_RELEASE_SIGNER, (ANDROID_OVERLAY / "UpdatePolicy.java").read_text(encoding="utf-8"))
