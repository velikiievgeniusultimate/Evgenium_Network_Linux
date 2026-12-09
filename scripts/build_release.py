#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DIST = ROOT / "dist"
UPDATE = ROOT / "update"
REPO_RAW = "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main"
SAFE_XRAY_VERSION = "26.7.28"


def version() -> str:
    v = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"[0-9A-Za-z._+-]+", v):
        raise SystemExit("bad VERSION")
    text = (SRC / "vpnctl.py").read_text()
    m = re.search(r'^MANAGER_VERSION\s*=\s*"([^"]+)"', text, re.M)
    if not m or m.group(1) != v:
        raise SystemExit(f"VERSION mismatch: file={v!r}, vpnctl={m.group(1) if m else None!r}")
    return v


def add_bytes(tf: tarfile.TarFile, name: str, data: bytes, mode: int) -> None:
    ti = tarfile.TarInfo(name)
    ti.size = len(data)
    ti.mode = mode
    ti.uid = 0
    ti.gid = 0
    ti.uname = "root"
    ti.gname = "root"
    ti.mtime = 0
    tf.addfile(ti, io.BytesIO(data))


def build_archive(v: str) -> tuple[Path, str]:
    DIST.mkdir(parents=True, exist_ok=True)
    out = DIST / f"vpn-manager-{v}.tar.gz"
    # Deterministic gzip/tar metadata so a rebuild of identical source has identical SHA-256.
    import gzip
    with out.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w") as tf:
                add_bytes(tf, "vpnctl.py", (SRC / "vpnctl.py").read_bytes(), 0o755)
                add_bytes(tf, "vpnadmin.py", (SRC / "vpnadmin.py").read_bytes(), 0o755)
                add_bytes(tf, "VERSION", (ROOT / "VERSION").read_bytes(), 0o644)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (DIST / f"vpn-manager-{v}.tar.gz.sha256").write_text(f"{digest}  {out.name}\n")
    return out, digest


ISO_UTC_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)")


def default_released_at() -> str:
    raw_epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if raw_epoch:
        return datetime.fromtimestamp(int(raw_epoch), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_released_at(channel: str, v: str, digest: str, url: str, fallback: str, override: str | None) -> str:
    if override is not None:
        if not ISO_UTC_RE.fullmatch(override):
            raise SystemExit(f"invalid --released-at UTC timestamp: {override!r}")
        return override
    existing_path = UPDATE / f"{channel}.json"
    if existing_path.is_file():
        try:
            existing = json.loads(existing_path.read_text())
            if (
                existing.get("channel") == channel
                and existing.get("version") == v
                and existing.get("sha256") == digest
                and existing.get("url") == url
                and isinstance(existing.get("released_at"), str)
                and ISO_UTC_RE.fullmatch(existing["released_at"])
            ):
                return existing["released_at"]
        except (OSError, ValueError):
            pass
    return fallback


def manifest(v: str, digest: str, channel: str, released_at: str) -> dict:
    return {
        "schema": 1,
        "channel": channel,
        "version": v,
        "url": f"{REPO_RAW}/dist/vpn-manager-{v}.tar.gz",
        "sha256": digest,
        "released_at": released_at,
        "min_updater_version": "0.2.0",
        "xray_version": SAFE_XRAY_VERSION,
    }


def sync_embedded_sources() -> None:
    import base64
    policy = SRC / "network_policy.py"
    relays = json.loads((ROOT / "windows/engine/deadlock_sdr.json").read_text())
    # The Linux updater bundles Python sources inside vpnctl.py.
    updated_policy, count = re.subn(
        r"^DEADLOCK_SDR = .*?$",
        lambda _: "DEADLOCK_SDR = " + repr(relays),
        policy.read_text(),
        flags=re.M,
    )
    if count != 1:
        raise SystemExit("missing embedded Deadlock relay list")
    policy.write_text(updated_policy)
    p = SRC / "vpnctl.py"
    text = p.read_text()
    for constant, filename in (("LIVE_SUPPORT_PY_B64", "live_support.py"), ("PUBLIC_PORT_PY_B64", "public_port.py"), ("SUPPORT_REPORTS_PY_B64", "support_reports.py"), ("PATH_RANKING_PY_B64", "path_ranking.py"), ("TLS_TRANSPORT_PY_B64", "tls_transport.py"), ("VPN_TUNNEL_PY_B64", "vpn_tunnel.py"), ("STANDALONE_GUI_PY_B64", "evgenium_gui.py"), ("STANDALONE_GUI_QML_B64", "evgenium_gui.qml"), ("NETWORK_POLICY_PY_B64", "network_policy.py")):
        value = base64.b64encode((SRC / filename).read_bytes()).decode()
        replacement = constant + " = (\n" + "".join("    " + repr(value[i:i+96]) + "\n" for i in range(0, len(value), 96)) + ")\n"
        text, count = re.subn(r"^" + constant + r" = (?:\(.*?\)|[^\n]+)\n", lambda _: replacement, text, count=1, flags=re.M | re.S)
        if count != 1:
            raise SystemExit("missing embedded asset " + constant)
    p.write_text(text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--channels",
        nargs="+",
        default=["stable", "experimental", "testing"],
        choices=["stable", "experimental", "testing"],
    )
    ap.add_argument("--released-at", default=None)
    args = ap.parse_args()
    sync_embedded_sources()
    v = version()
    archive, digest = build_archive(v)
    url = f"{REPO_RAW}/dist/vpn-manager-{v}.tar.gz"
    fallback_ts = default_released_at()
    UPDATE.mkdir(parents=True, exist_ok=True)
    for channel in args.channels:
        released_at = resolve_released_at(channel, v, digest, url, fallback_ts, args.released_at)
        (UPDATE / f"{channel}.json").write_text(
            json.dumps(manifest(v, digest, channel, released_at), indent=2) + "\n"
        )
    print(archive)
    print(digest)


if __name__ == "__main__":
    main()
