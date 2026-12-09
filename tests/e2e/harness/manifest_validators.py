"""Faithful cross-platform manifest and update-policy validators for E2E tests."""
from __future__ import annotations

import posixpath
import re
import urllib.parse
from typing import Any

GITHUB_ALLOWED_HOSTS = frozenset(
    {
        "raw.githubusercontent.com",
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
    }
)
REPO_SLUG = "velikiievgeniusultimate/Evgenium_Network_Linux"
ANDROID_PACKAGE = "com.evgenium.network"
ANDROID_RELEASE_SIGNER = "2cc051f3ec0950ac29a3e86772449e9d8492fed078e323768d25facb397f9aee"


class ManifestValidationError(ValueError):
    """Raised when a release manifest violates a platform or legacy contract."""


def validate_allowed_github_url(url: str) -> urllib.parse.SplitResult:
    if not isinstance(url, str) or not url:
        raise ManifestValidationError("empty url")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        raise ManifestValidationError(f"non-https url: {url}")
    if parsed.username is not None or parsed.password is not None:
        raise ManifestValidationError(f"url userinfo forbidden: {url}")
    if parsed.port not in (None, 443):
        raise ManifestValidationError(f"non-443 port forbidden: {url}")
    if parsed.hostname not in GITHUB_ALLOWED_HOSTS:
        raise ManifestValidationError(f"untrusted host: {parsed.hostname}")
    return parsed


def _has_safe_repo_path(path: str, expected_prefix: str, *, required_suffix: str = "") -> bool:
    decoded = urllib.parse.unquote(path)
    if "%" in decoded:
        decoded = urllib.parse.unquote(decoded)
    if "\\" in path or "\\" in decoded or "\x00" in decoded:
        return False
    if not path.startswith(expected_prefix) or not decoded.startswith(expected_prefix):
        return False
    if ".." in path.split("/") or ".." in decoded.split("/"):
        return False
    norm = posixpath.normpath(decoded)
    prefix_no_slash = expected_prefix.rstrip("/")
    if not (norm == prefix_no_slash or norm.startswith(prefix_no_slash + "/")):
        return False
    if required_suffix and not (path.endswith(required_suffix) and decoded.endswith(required_suffix)):
        return False
    return True


def parse_semver_tuple(version: str) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...]]:
    """Parse X.Y.Z or X.Y.Z-pre.1 for safe ordering (release > prerelease)."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?", str(version))
    if not m:
        raise ManifestValidationError(f"invalid semver: {version!r}")
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    pre_raw = m.group(4)
    if pre_raw is None:
        return (major, minor, patch, 1, ())
    parts: list[tuple[int, int | str]] = []
    for seg in pre_raw.split("."):
        if not seg:
            raise ManifestValidationError(f"empty prerelease segment in {version!r}")
        if seg.isdigit():
            parts.append((0, int(seg)))
        else:
            parts.append((1, seg))
    return (major, minor, patch, 0, tuple(parts))


def compare_semver(left: str, right: str) -> int:
    a = parse_semver_tuple(left)
    b = parse_semver_tuple(right)
    return (a > b) - (a < b)


def validate_linux_manifest(manifest: dict[str, Any], *, require_released_at: bool = True) -> None:
    if not isinstance(manifest, dict):
        raise ManifestValidationError("manifest must be dict")
    if manifest.get("schema") != 1:
        raise ManifestValidationError(f"unexpected schema: {manifest.get('schema')!r}")
    channel = manifest.get("channel")
    if channel not in ("stable", "experimental", "testing"):
        raise ManifestValidationError(f"invalid channel: {channel!r}")
    version = str(manifest.get("version", ""))
    if not re.fullmatch(r"[0-9A-Za-z._+-]+", version):
        raise ManifestValidationError(f"invalid version: {version!r}")
    sha256 = str(manifest.get("sha256", ""))
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ManifestValidationError(f"invalid sha256: {sha256!r}")
    url = str(manifest.get("url", ""))
    parsed = validate_allowed_github_url(url)
    if not _has_safe_repo_path(parsed.path, f"/{REPO_SLUG}/"):
        raise ManifestValidationError(f"url outside expected repo: {url}")
    if require_released_at:
        released_at = str(manifest.get("released_at", ""))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)", released_at):
            raise ManifestValidationError(f"invalid released_at UTC timestamp: {released_at!r}")


def validate_windows_0211_manifest(manifest: dict[str, Any]) -> None:
    """Exact replica of windows/Evgenium.ps1 (0.2.11) Validate-Manifest."""
    if not isinstance(manifest, dict):
        raise ManifestValidationError("manifest must be dict")
    if manifest.get("schema") != 2:
        raise ManifestValidationError("Некорректный манифест обновления.")
    version = str(manifest.get("version", ""))
    if not re.fullmatch(r"\d{1,3}\.\d{1,3}\.\d{1,3}", version):
        raise ManifestValidationError("Некорректный манифест обновления.")
    expected_url = (
        f"https://github.com/{REPO_SLUG}/releases/download/"
        f"windows-v{version}/Evgenium-Windows-{version}-x64-Setup.exe"
    )
    if manifest.get("installer_url") != expected_url:
        raise ManifestValidationError("Манифест не содержит проверенный установщик Evgenium.")
    sha = str(manifest.get("installer_sha256", ""))
    # PowerShell -notmatch is case-insensitive unless -cmatch, but 0.2.11 uses lower hex convention
    if not re.fullmatch(r"[a-f0-9]{64}", sha):
        raise ManifestValidationError("Манифест не содержит проверенный установщик Evgenium.")
    size = manifest.get("installer_size")
    if not isinstance(size, int) or isinstance(size, bool) or size < 100000 or size > 100 * 1024 * 1024:
        raise ManifestValidationError("Манифест не содержит проверенный установщик Evgenium.")


def validate_windows_channel_manifest(manifest: dict[str, Any], expected_channel: str) -> None:
    if not isinstance(manifest, dict) or manifest.get("schema") != 2:
        raise ManifestValidationError("invalid windows schema")
    if manifest.get("channel") != expected_channel:
        raise ManifestValidationError(f"expected channel {expected_channel!r}, got {manifest.get('channel')!r}")
    if expected_channel == "stable":
        validate_windows_0211_manifest(manifest)
    else:
        version = str(manifest.get("version", ""))
        parse_semver_tuple(version)
        url = str(manifest.get("installer_url", ""))
        parsed = validate_allowed_github_url(url)
        if not _has_safe_repo_path(parsed.path, f"/{REPO_SLUG}/releases/download/", required_suffix=".exe"):
            raise ManifestValidationError(f"invalid experimental installer_url: {url}")
        sha = str(manifest.get("installer_sha256", ""))
        if not re.fullmatch(r"[a-f0-9]{64}", sha):
            raise ManifestValidationError("invalid installer_sha256")
        size = manifest.get("installer_size")
        if not isinstance(size, int) or isinstance(size, bool) or size < 100000 or size > 100 * 1024 * 1024:
            raise ManifestValidationError("invalid installer_size")
        if not isinstance(manifest.get("prerelease"), bool):
            raise ManifestValidationError("missing prerelease boolean")


def validate_android_0211_manifest(
    manifest: dict[str, Any],
    *,
    installed_vc: int = 22,
    pkg: str = ANDROID_PACKAGE,
    signer: str = ANDROID_RELEASE_SIGNER,
    archive_vc: int | None = None,
) -> int:
    """Exact replica of 0.2.11-beta AppUpdates.java + UpdatePolicy.java validation."""
    if not isinstance(manifest, dict):
        raise ManifestValidationError("manifest must be dict")
    if pkg != ANDROID_PACKAGE:
        raise ManifestValidationError("Сначала установите релизную версию")
    offered = manifest.get("version_code")
    if not isinstance(offered, int) or isinstance(offered, bool):
        raise ManifestValidationError("missing version_code")
    if offered <= installed_vc:
        raise ManifestValidationError("Установлена актуальная версия")
    if signer != ANDROID_RELEASE_SIGNER:
        raise ManifestValidationError("installed_signer")
    size = manifest.get("size")
    digest = str(manifest.get("sha256", ""))
    if (
        not isinstance(size, int)
        or isinstance(size, bool)
        or size < 1000
        or size > 120 * 1024 * 1024
        or not re.fullmatch(r"[a-f0-9]{64}", digest)
    ):
        raise ManifestValidationError("update_manifest")
    url = str(manifest.get("url", ""))
    validate_allowed_github_url(url)
    check_archive_vc = offered if archive_vc is None else archive_vc
    if check_archive_vc != offered:
        raise ManifestValidationError("update_identity_or_version")
    return offered
