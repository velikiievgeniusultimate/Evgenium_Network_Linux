#!/usr/bin/env python3
"""Reproducible GitHub release & cross-platform updater contract verifier.

Usage:
  python3 tests/e2e/github_release_e2e.py --dry-run [--json]
  python3 tests/e2e/github_release_e2e.py --live [--json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

E2E_ROOT = Path(__file__).resolve().parent
REPO_ROOT = E2E_ROOT.parent.parent
if str(E2E_ROOT) not in sys.path:
    sys.path.insert(0, str(E2E_ROOT))

from harness.manifest_validators import (
    REPO_SLUG,
    ManifestValidationError,
    compare_semver,
    validate_android_0211_manifest,
    validate_linux_manifest,
    validate_windows_0211_manifest,
    validate_windows_channel_manifest,
)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_android_prepare_version() -> tuple[int, str]:
    text = (REPO_ROOT / "android/prepare.py").read_text(encoding="utf-8")
    vc_m = re.search(
        r"""\.replace\(\s*['"]versionCode\s+\d+['"]\s*,\s*['"]versionCode\s+(\d+)['"]\s*\)""",
        text,
    )
    vn_m = re.search(
        r"""\.replace\(\s*['"]versionName\s+"[^"]+"['"]\s*,\s*['"]versionName\s+"([^"]+)"['"]\s*\)""",
        text,
    )
    if not vc_m or not vn_m:
        raise RuntimeError("Could not parse replacement versionCode/versionName from android/prepare.py")
    return int(vc_m.group(1)), vn_m.group(1)


def audit_local_manifests(*, require_target_versions: bool = True) -> dict[str, Any]:
    """Validate repo manifests, artifact parity, and backward-compat updater rules."""
    errors: list[str] = []
    warnings: list[str] = []

    linux_ver = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    win_ver = (REPO_ROOT / "windows/VERSION").read_text(encoding="utf-8").strip()
    and_vc, and_vn = parse_android_prepare_version()

    # Linux manifests
    linux_stable_path = REPO_ROOT / "update/stable.json"
    linux_exp_path = REPO_ROOT / "update/experimental.json"
    linux_test_path = REPO_ROOT / "update/testing.json"

    linux_stable = _read_json(linux_stable_path) if linux_stable_path.is_file() else {}
    try:
        validate_linux_manifest(linux_stable, require_released_at=require_target_versions)
    except ManifestValidationError as exc:
        errors.append(f"update/stable.json invalid: {exc}")

    tar_name = Path(str(linux_stable.get("url", ""))).name
    tar_path = REPO_ROOT / "dist" / tar_name
    if not tar_path.is_file():
        errors.append(f"Missing Linux release archive: {tar_path}")
    elif _sha256_file(tar_path) != str(linux_stable.get("sha256", "")).lower():
        errors.append(f"SHA-256 mismatch between {tar_path.name} and update/stable.json")

    if not linux_exp_path.is_file():
        errors.append("[AWAITING M3] Missing update/experimental.json")
    else:
        try:
            exp = _read_json(linux_exp_path)
            validate_linux_manifest(exp, require_released_at=require_target_versions)
            if exp.get("channel") != "experimental":
                errors.append(f"update/experimental.json channel={exp.get('channel')!r} != 'experimental'")
            if linux_test_path.is_file() and _read_json(linux_test_path).get("version") != exp.get("version"):
                warnings.append("update/testing.json version differs from update/experimental.json")
        except ManifestValidationError as exc:
            errors.append(f"update/experimental.json invalid: {exc}")

    # Windows manifests
    win_stable_path = REPO_ROOT / "releases/windows/stable.json"
    win_exp_path = REPO_ROOT / "releases/windows/experimental.json"
    win_stable = _read_json(win_stable_path) if win_stable_path.is_file() else {}
    try:
        validate_windows_0211_manifest(win_stable)
    except ManifestValidationError as exc:
        errors.append(f"releases/windows/stable.json fails 0.2.11 Validate-Manifest: {exc}")
    if require_target_versions:
        try:
            validate_windows_channel_manifest(win_stable, "stable")
        except ManifestValidationError as exc:
            errors.append(f"[AWAITING M4] releases/windows/stable.json channel contract: {exc}")
    if not win_exp_path.is_file():
        errors.append("[AWAITING M4] Missing releases/windows/experimental.json")
    else:
        try:
            validate_windows_channel_manifest(_read_json(win_exp_path), "experimental")
        except ManifestValidationError as exc:
            errors.append(f"releases/windows/experimental.json invalid: {exc}")

    # Android manifests
    and_stable_path = REPO_ROOT / "releases/android/stable.json"
    and_exp_path = REPO_ROOT / "releases/android/experimental.json"
    and_beta_path = REPO_ROOT / "releases/android/beta.json"
    and_stable: dict[str, Any] = {}
    and_beta: dict[str, Any] = {}

    if not and_stable_path.is_file():
        errors.append("[AWAITING M5] Missing releases/android/stable.json")
    else:
        try:
            and_stable = _read_json(and_stable_path)
            and_stable_norm = {**and_stable, "url": and_stable.get("url") or and_stable.get("apk_url", "")}
            validate_android_0211_manifest(and_stable_norm, installed_vc=22)
        except (ManifestValidationError, json.JSONDecodeError) as exc:
            errors.append(f"releases/android/stable.json invalid: {exc}")

    if not and_exp_path.is_file():
        errors.append("[AWAITING M5] Missing releases/android/experimental.json")
    else:
        try:
            and_exp = _read_json(and_exp_path)
            and_exp_norm = {**and_exp, "url": and_exp.get("url") or and_exp.get("apk_url", "")}
            validate_android_0211_manifest(and_exp_norm, installed_vc=22)
        except (ManifestValidationError, json.JSONDecodeError) as exc:
            errors.append(f"releases/android/experimental.json invalid: {exc}")

    if and_beta_path.is_file():
        and_beta = _read_json(and_beta_path)
        try:
            validate_android_0211_manifest(and_beta, installed_vc=22)
        except ManifestValidationError as exc:
            if require_target_versions:
                errors.append(f"[AWAITING M5/M6] releases/android/beta.json not upgraded past vc 22: {exc}")
            else:
                warnings.append(f"beta.json currently vc={and_beta.get('version_code')}")
    else:
        errors.append("Missing releases/android/beta.json")

    if require_target_versions:
        if compare_semver(linux_ver, "0.7.0") < 0:
            errors.append(f"[AWAITING M3/M6] Linux VERSION={linux_ver!r} < 0.7.0")
        if compare_semver(win_ver, "0.3.0") < 0:
            errors.append(f"[AWAITING M4/M6] Windows VERSION={win_ver!r} < 0.3.0")
        if and_vc < 23:
            errors.append(f"[AWAITING M5/M6] Android versionCode={and_vc} < 23")

    return {
        "mode": "dry-run",
        "versions": {"linux": linux_ver, "windows": win_ver, "android_vc": and_vc, "android_vn": and_vn},
        "manifests": {
            "linux": {**linux_stable, "size": tar_path.stat().st_size if tar_path.is_file() else None},
            "windows": win_stable,
            "android": and_stable if and_stable else and_beta,
        },
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_gh_release_metadata(
    tag: str,
    data: dict[str, Any],
    expected_manifest: dict[str, Any] | None = None,
) -> list[str]:
    """Validate gh release view JSON for stable tag flags and asset filename/size/sha256 parity."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"Release {tag} metadata must be a JSON object"]
    if data.get("tagName") is not None and data.get("tagName") != tag:
        errors.append(f"Release {tag} tagName mismatch: {data.get('tagName')!r}")
    if data.get("isDraft") is not False:
        errors.append(f"Release {tag} must not be draft (isDraft={data.get('isDraft')!r})")
    if data.get("isPrerelease") is not False:
        errors.append(
            f"Stable release {tag} must not be marked prerelease (isPrerelease={data.get('isPrerelease')!r})"
        )

    if expected_manifest is not None:
        assets = data.get("assets")
        if not isinstance(assets, list):
            errors.append(f"Release {tag} missing assets list")
            return errors
        by_name = {
            a.get("name"): a for a in assets if isinstance(a, dict) and isinstance(a.get("name"), str)
        }
        exp_url = (
            expected_manifest.get("installer_url")
            or expected_manifest.get("url")
            or expected_manifest.get("apk_url")
            or ""
        )
        exp_name = expected_manifest.get("asset_name") or (
            Path(urllib.parse.urlsplit(str(exp_url)).path).name if exp_url else ""
        )
        exp_size = (
            expected_manifest.get("installer_size")
            if "installer_size" in expected_manifest
            else expected_manifest.get("size")
        )
        exp_sha = expected_manifest.get("installer_sha256") or expected_manifest.get("sha256")
        if exp_name:
            asset = by_name.get(exp_name)
            if asset is None:
                errors.append(
                    f"Release {tag} missing expected asset {exp_name!r} (found {sorted(by_name)})"
                )
            else:
                if exp_size is not None and asset.get("size") != exp_size:
                    errors.append(
                        f"Release {tag} asset {exp_name!r} size {asset.get('size')!r} != manifest size {exp_size!r}"
                    )
                digest = asset.get("digest")
                if exp_sha and isinstance(digest, str) and digest.startswith("sha256:"):
                    if digest.split(":", 1)[1].lower() != str(exp_sha).lower():
                        errors.append(
                            f"Release {tag} asset {exp_name!r} digest {digest!r} != manifest sha256 {exp_sha!r}"
                        )
    return errors


def verify_live_github_releases() -> dict[str, Any]:
    """Query live GitHub releases with gh CLI and verify asset hashes and HTTP reachability."""
    local = audit_local_manifests(require_target_versions=True)
    errors = list(local["errors"])
    vers = local["versions"]
    expected_manifests = dict(local.get("manifests") or {})
    if "linux" not in expected_manifests and (REPO_ROOT / "update/stable.json").is_file():
        expected_manifests["linux"] = _read_json(REPO_ROOT / "update/stable.json")
    if "windows" not in expected_manifests and (REPO_ROOT / "releases/windows/stable.json").is_file():
        expected_manifests["windows"] = _read_json(REPO_ROOT / "releases/windows/stable.json")
    if "android" not in expected_manifests:
        if (REPO_ROOT / "releases/android/stable.json").is_file():
            expected_manifests["android"] = _read_json(REPO_ROOT / "releases/android/stable.json")
        elif (REPO_ROOT / "releases/android/beta.json").is_file():
            expected_manifests["android"] = _read_json(REPO_ROOT / "releases/android/beta.json")

    tags = {
        "linux": f"v{vers['linux']}",
        "windows": f"windows-v{vers['windows']}",
        "android": f"android-v{vers['android_vn']}",
    }
    gh_releases: dict[str, Any] = {}
    for platform_name, tag in tags.items():
        cp = subprocess.run(
            ["gh", "release", "view", tag, "--repo", REPO_SLUG, "--json", "tagName,isDraft,isPrerelease,assets"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        if cp.returncode != 0:
            errors.append(f"gh release view {tag} failed: {(cp.stderr or cp.stdout).strip()}")
            continue
        data = json.loads(cp.stdout)
        gh_releases[platform_name] = data
        errors.extend(
            validate_gh_release_metadata(
                tag,
                data,
                expected_manifest=expected_manifests.get(platform_name),
            )
        )

    # Verify HTTP HEAD reachability of manifest asset URLs
    candidate_urls = [
        expected_manifests.get("linux", {}).get("url", ""),
        expected_manifests.get("windows", {}).get("installer_url", ""),
        expected_manifests.get("android", {}).get("url", "") or expected_manifests.get("android", {}).get("apk_url", ""),
        _read_json(REPO_ROOT / "releases/android/beta.json").get("url", "")
        if (REPO_ROOT / "releases/android/beta.json").is_file()
        else "",
    ]
    seen_urls: set[str] = set()
    for url in candidate_urls:
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "EvgeniumVPN-E2E/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status not in (200, 302):
                    errors.append(f"Unexpected HTTP {resp.status} for {url}")
        except Exception as exc:
            errors.append(f"URL unreachable ({url}): {exc}")

    return {
        "mode": "live",
        "tags": tags,
        "gh_releases": gh_releases,
        "ok": len(errors) == 0,
        "errors": errors,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true", help="Audit repo manifests & artifact parity offline")
    group.add_argument("--live", action="store_true", help="Verify live GitHub releases via gh CLI + HTTP HEAD")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    args = ap.parse_args()

    report = audit_local_manifests(require_target_versions=True) if args.dry_run else verify_live_github_releases()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"GitHub Release E2E ({report['mode']}): {'OK' if report['ok'] else 'FAIL'}")
        for err in report.get("errors", []):
            print(f"  - {err}", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
