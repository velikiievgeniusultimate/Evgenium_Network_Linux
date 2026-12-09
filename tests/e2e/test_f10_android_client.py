"""F10: Android Client Rebrand, Timeout, Diagnostics & Enrollment Fallback (M5) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import hashlib
import re
import ssl
import sys
import urllib.request
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

import github_release_e2e as gh_e2e
from harness import REPO_ROOT
from harness.https_fixture import SlowChunkHttpsServer
from harness.manifest_validators import ANDROID_PACKAGE, ANDROID_RELEASE_SIGNER
from harness.tags import feature, tier

ANDROID_OVERLAY = REPO_ROOT / "android/overlay/java/org/strongswan/android/evgenium"


def _strip_java_comments(src: str) -> str:
    """Strip // and /* ... */ comments from Java source while preserving string/char literals."""
    pattern = re.compile(
        r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|//[^\n]*|/\*.*?\*/',
        re.S,
    )
    return pattern.sub(lambda m: m.group(1) if m.group(1) is not None else " ", src)


def _has_android_differentiated_errors(app_upd: str) -> tuple[bool, str]:
    clean_src = _strip_java_comments(app_upd)
    m_check = re.search(
        r"static\s+void\s+check\s*\([^)]*\)\s*\{(.*?)\n\s*static\s+void\s+install\s*\(",
        clean_src,
        re.S,
    )
    if not m_check:
        return False, "Could not locate AppUpdates.check() method"
    check_body = m_check.group(1)

    catch_types = re.findall(r"catch\s*\(\s*([A-Za-z0-9_.| ]+?)\s+\w+\s*\)", check_body)
    typed_catches = {
        t.strip()
        for raw in catch_types
        for t in raw.split("|")
        if t.strip() and t.strip() != "Exception"
    }
    instanceof_hits = re.findall(
        r"\binstanceof\s+(?:SocketTimeoutException|SecurityException|IOException|UnknownHostException|SSLException|JSONException)",
        clean_src,
    )
    diag_key_hits = sum(
        1
        for key in ("update_integrity", "update_http_", "update_origin", "update_apk", "update_manifest")
        if clean_src.count(key) >= 2
    )
    has_typed_dispatch = len(typed_catches) >= 2 or len(instanceof_hits) >= 2 or diag_key_hits >= 2

    has_bare_catch_all = bool(
        re.search(
            r'catch\s*\(\s*Exception\s+\w+\s*\)\s*\{\s*status\s*=\s*"Не удалось обновить\. Повторите позже\."\s*;\s*\}',
            check_body,
        )
    )
    if not has_typed_dispatch:
        if has_bare_catch_all:
            return False, "[AWAITING M5] AppUpdates.java still swallows all exceptions into a single generic failure string"
        return (
            False,
            f"[AWAITING M5] AppUpdates.java lacks differentiated failure handling (typed catches={sorted(typed_catches)})",
        )
    return True, ""


class TestF10AndroidClient(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F10")
    def test_t1_android_ui_and_prepare_rebranded_to_evgeniumvpn(self) -> None:
        for rel in (
            REPO_ROOT / "android/prepare.py",
            ANDROID_OVERLAY / "HomeActivity.java",
            ANDROID_OVERLAY / "Engine.java",
        ):
            txt = rel.read_text(encoding="utf-8")
            self.assertIn("EvgeniumVPN", txt, f"[AWAITING M5] {rel.name} not rebranded to EvgeniumVPN")
            self.assertNotIn("Evgenium Network", txt, f"[AWAITING M5] Stale 'Evgenium Network' in {rel.name}")
            self.assertNotIn("0.2.10 beta", txt, f"[AWAITING M5] Stale '0.2.10 beta' in {rel.name}")

    @tier(1)
    @feature("F10")
    def test_t1_android_preserves_package_id_and_release_signer_fingerprint(self) -> None:
        policy = (ANDROID_OVERLAY / "UpdatePolicy.java").read_text(encoding="utf-8")
        self.assertIn(f'PACKAGE = "{ANDROID_PACKAGE}"', policy)
        der_sha = hashlib.sha256((REPO_ROOT / "android/release-certificate.der").read_bytes()).hexdigest()
        self.assertEqual(der_sha, ANDROID_RELEASE_SIGNER)
        self.assertIn(f'SIGNER = "{der_sha}"', policy)

    @tier(1)
    @feature("F10")
    def test_t1_android_app_updates_uses_inactivity_timeout_and_progress(self) -> None:
        app_upd = (ANDROID_OVERLAY / "AppUpdates.java").read_text(encoding="utf-8")
        # Must NOT cap slow steady downloads with fixed wall-clock deadline = elapsedRealtime() + 180000
        self.assertNotIn(
            "deadline = android.os.SystemClock.elapsedRealtime() + 180000",
            app_upd,
            "[AWAITING M5] AppUpdates.java still uses fixed 180s wall-clock deadline instead of inactivity timeout",
        )
        self.assertTrue(
            "%" in app_upd or "progress" in app_upd.lower(),
            "[AWAITING M5] AppUpdates.java lacks download progress reporting",
        )

    @tier(1)
    @feature("F10")
    def test_t1_android_app_updates_reports_descriptive_errors(self) -> None:
        app_upd = (ANDROID_OVERLAY / "AppUpdates.java").read_text(encoding="utf-8")
        ok_err, msg = _has_android_differentiated_errors(app_upd)
        self.assertTrue(ok_err, msg)

    @tier(1)
    @feature("F10")
    def test_t1_android_enrollment_supports_https_portal_fallback(self) -> None:
        creds = (ANDROID_OVERLAY / "Credentials.java").read_text(encoding="utf-8")
        btls = (ANDROID_OVERLAY / "BootstrapTls.java").read_text(encoding="utf-8")
        combined = creds + "\n" + btls
        self.assertIn(
            "connect.velikiievgenius.com",
            combined,
            "[AWAITING M5] Android enrollment lacks HTTPS connect.velikiievgenius.com fallback when :8443 is unreachable",
        )

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F10")
    def test_t2_stalling_stream_hits_inactivity_timeout_while_steady_stream_completes(self) -> None:
        # Exercise real HTTPS chunk streaming behavior matching inactivity-timeout contract
        payload = b"PK\x03\x04" + b"A" * 4092
        with SlowChunkHttpsServer(payload, chunk_size=1024, chunk_delay=0.05) as steady:
            ctx = ssl.create_default_context(cafile=str(steady.cert_path))
            with urllib.request.urlopen(f"https://127.0.0.1:{steady.port}/app.apk", context=ctx, timeout=0.5) as r:
                got = b""
                while True:
                    chunk = r.read(1024)
                    if not chunk:
                        break
                    got += chunk
            self.assertEqual(len(got), len(payload))

        with SlowChunkHttpsServer(payload, chunk_size=1024, stall_after=1024) as stalled:
            ctx = ssl.create_default_context(cafile=str(stalled.cert_path))
            with urllib.request.urlopen(f"https://127.0.0.1:{stalled.port}/app.apk", context=ctx, timeout=0.35) as r:
                _ = r.read(1024)
                with self.assertRaises((TimeoutError, OSError)):
                    r.read(1024)

    @tier(2)
    @feature("F10")
    def test_t2_android_prepare_bumps_version_code_past_22(self) -> None:
        prep = (REPO_ROOT / "android/prepare.py").read_text(encoding="utf-8")
        vc, _vn = gh_e2e.parse_android_prepare_version()
        self.assertGreaterEqual(vc, 23, f"[AWAITING M5] android/prepare.py versionCode={vc} must be >= 23")
        self.assertIn("minSdkVersion 26", prep)

    @tier(2)
    @feature("F10")
    def test_t2_android_app_updates_cleans_temp_file_and_resets_busy_in_finally(self) -> None:
        app_upd = (ANDROID_OVERLAY / "AppUpdates.java").read_text(encoding="utf-8")
        self.assertIn("temporary.delete()", app_upd)
        self.assertIn("busy.set(false)", app_upd)

    @tier(2)
    @feature("F10")
    def test_t2_android_rejects_lab_package_from_self_update(self) -> None:
        prep = (REPO_ROOT / "android/prepare.py").read_text(encoding="utf-8")
        app_upd = (ANDROID_OVERLAY / "AppUpdates.java").read_text(encoding="utf-8")
        self.assertIn("com.evgenium.network.lab", prep)
        self.assertIn("UpdatePolicy.PACKAGE.equals(a.getPackageName())", app_upd)

    @tier(2)
    @feature("F10")
    def test_t2_android_tunnel_carrier_preserves_tls13_and_evgt_magic(self) -> None:
        tc = (ANDROID_OVERLAY / "TunnelCarrier.java").read_text(encoding="utf-8")
        self.assertIn("MAGIC = {69, 86, 71, 84, 0, 1, 0, 0}", tc)
        self.assertIn('"evgenium/1"', tc)
        self.assertIn('"TLSv1.3"', tc)
