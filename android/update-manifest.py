#!/usr/bin/env python3
"""Validate or populate Android release manifests from a real signed APK."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
RELEASES_DIR = REPO_ROOT / "releases/android"
DEFAULT_REPO = "velikiievgeniusultimate/Evgenium_Network_Linux"
ALLOWED_HOSTS = frozenset(
    {
        "raw.githubusercontent.com",
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
    }
)


def _validate_url(url: Any, label: str) -> None:
    if not isinstance(url, str) or not url:
        raise ValueError(f"{label}: empty url")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        raise ValueError(f"{label}: non-https url {url!r}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(f"{label}: userinfo forbidden in url {url!r}")
    if parsed.port not in (None, 443):
        raise ValueError(f"{label}: non-443 port forbidden in url {url!r}")
    if parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"{label}: untrusted host {parsed.hostname!r}")


def validate_manifest(data: dict[str, Any], name: str) -> None:
    if not isinstance(data, dict):
        raise ValueError(f"{name}: manifest must be JSON object")
    if data.get("schema") != 1:
        raise ValueError(f"{name}: expected schema=1, got {data.get('schema')!r}")
    channel = data.get("channel")
    if channel not in ("stable", "experimental"):
        raise ValueError(f"{name}: invalid channel {channel!r}")
    if name in ("stable.json", "experimental.json") and channel != name.removesuffix(".json"):
        raise ValueError(f"{name}: channel mismatch {channel!r}")
    version = data.get("version")
    version_name = data.get("version_name")
    if not isinstance(version, str) or not version or version != version_name:
        raise ValueError(f"{name}: version/version_name mismatch ({version!r} vs {version_name!r})")
    vc = data.get("version_code")
    if not isinstance(vc, int) or isinstance(vc, bool) or vc < 22:
        raise ValueError(f"{name}: invalid version_code {vc!r}")
    if data.get("min_sdk") != 26:
        raise ValueError(f"{name}: min_sdk must be 26, got {data.get('min_sdk')!r}")
    _validate_url(data.get("url"), f"{name}.url")
    _validate_url(data.get("sources"), f"{name}.sources")

    pending = bool(data.get("pending_signing_key", False))
    size = data.get("size")
    sha256 = data.get("sha256")
    if pending:
        if size is not None or sha256 is not None:
            raise ValueError(f"{name}: pending_signing_key=true requires size=null and sha256=null")
        if not isinstance(data.get("signing_note"), str) or not data["signing_note"].strip():
            raise ValueError(f"{name}: pending_signing_key=true requires signing_note")
    else:
        if not isinstance(size, int) or isinstance(size, bool) or not (1000 <= size <= 120 * 1024 * 1024):
            raise ValueError(f"{name}: invalid APK size {size!r}")
        if not isinstance(sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", sha256):
            raise ValueError(f"{name}: invalid sha256 {sha256!r}")


def check_all(releases_dir: Path = RELEASES_DIR) -> list[str]:
    required = ("beta.json", "stable.json", "experimental.json")
    checked: list[str] = []
    for fname in required:
        path = releases_dir / fname
        if not path.is_file():
            raise ValueError(f"missing manifest: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        validate_manifest(data, fname)
        checked.append(fname)
    return checked


def update_from_apk(
    *,
    apk_path: Path,
    channel: str,
    version: str,
    version_code: int,
    repo: str = DEFAULT_REPO,
    sync_beta: bool = False,
    releases_dir: Path = RELEASES_DIR,
) -> list[Path]:
    if channel not in ("stable", "experimental"):
        raise ValueError(f"channel must be stable or experimental, got {channel!r}")
    if not apk_path.is_file():
        raise FileNotFoundError(f"APK file not found: {apk_path}")
    raw = apk_path.read_bytes()
    size = len(raw)
    if not (1000 <= size <= 120 * 1024 * 1024):
        raise ValueError(f"APK size out of bounds: {size}")
    digest = hashlib.sha256(raw).hexdigest()
    tag = f"android-v{version}"
    manifest = {
        "schema": 1,
        "channel": channel,
        "version": version,
        "version_name": version,
        "version_code": version_code,
        "min_sdk": 26,
        "size": size,
        "sha256": digest,
        "url": f"https://github.com/{repo}/releases/download/{tag}/Evgenium-Android-{version}.apk",
        "sources": f"https://github.com/{repo}/releases/download/{tag}/Evgenium-Android-{version}-sources.tar.gz",
    }
    validate_manifest(manifest, f"{channel}.json")
    releases_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    target = releases_dir / f"{channel}.json"
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    written.append(target)
    if sync_beta and channel == "stable":
        beta_target = releases_dir / "beta.json"
        beta_target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        written.append(beta_target)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Validate releases/android/*.json manifests")
    mode.add_argument("--apk", type=Path, help="Compute real size & sha256 from a signed APK")
    parser.add_argument("--channel", choices=("stable", "experimental"), default="stable")
    parser.add_argument("--version", default="0.3.0")
    parser.add_argument("--version-code", type=int, default=23)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--sync-beta", action="store_true", help="Also sync beta.json when updating stable")
    parser.add_argument("--releases-dir", type=Path, default=RELEASES_DIR)
    args = parser.parse_args(argv)

    if args.check:
        checked = check_all(args.releases_dir)
        print("Validated Android manifests:", ", ".join(checked))
        return 0

    written = update_from_apk(
        apk_path=args.apk,
        channel=args.channel,
        version=args.version,
        version_code=args.version_code,
        repo=args.repo,
        sync_beta=args.sync_beta,
        releases_dir=args.releases_dir,
    )
    for path in written:
        print(f"Updated {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
