"""Contract & standalone JVM tests for Milestone M5 Android EvgeniumVPN 0.3.0."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ANDROID_ROOT = REPO_ROOT / "android"
OVERLAY_JAVA = ANDROID_ROOT / "overlay/java/org/strongswan/android/evgenium"
OVERLAY_RES = ANDROID_ROOT / "overlay/res"
RELEASES_ANDROID = REPO_ROOT / "releases/android"

JUNIT_TEST_SHIM = """\
package org.junit;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
@Retention(RetentionPolicy.RUNTIME)
public @interface Test {}
"""

JUNIT_ASSERT_SHIM = """\
package org.junit;
import java.util.Objects;
public final class Assert {
  public static void assertEquals(Object expected, Object actual) {
    if (!Objects.equals(expected, actual)) {
      throw new AssertionError("expected=" + expected + " actual=" + actual);
    }
  }
  public static void assertEquals(long expected, long actual) {
    if (expected != actual) {
      throw new AssertionError("expected=" + expected + " actual=" + actual);
    }
  }
  public static void assertTrue(boolean cond) {
    if (!cond) throw new AssertionError("expected true");
  }
  public static void assertTrue(String msg, boolean cond) {
    if (!cond) throw new AssertionError(msg);
  }
  public static void assertFalse(boolean cond) {
    if (cond) throw new AssertionError("expected false");
  }
  public static void assertFalse(String msg, boolean cond) {
    if (cond) throw new AssertionError(msg);
  }
  public static void fail() {
    throw new AssertionError("fail");
  }
  public static void fail(String msg) {
    throw new AssertionError(msg);
  }
}
"""

JUNIT_RUNNER_SHIM = """\
package org.strongswan.android.evgenium;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import org.junit.Test;
public final class StandaloneRunner {
  public static void main(String[] args) throws Exception {
    int count = 0;
    UpdateChannelAndErrorsTest instance = new UpdateChannelAndErrorsTest();
    for (Method m : UpdateChannelAndErrorsTest.class.getDeclaredMethods()) {
      if (m.isAnnotationPresent(Test.class)) {
        try {
          m.invoke(instance);
          count++;
        } catch (InvocationTargetException e) {
          Throwable cause = e.getCause();
          if (cause instanceof AssertionError) throw (AssertionError) cause;
          if (cause instanceof Exception) throw (Exception) cause;
          throw new RuntimeException(cause);
        }
      }
    }
    if (count < 5) {
      throw new AssertionError("Expected >= 5 @Test methods, ran " + count);
    }
    System.out.println("RAN_JAVA_TESTS=" + count);
  }
}
"""


class TestAndroidM5Contracts(unittest.TestCase):
    def test_update_policy_and_junit_suite_compile_and_pass_in_jvm(self) -> None:
        update_policy = OVERLAY_JAVA / "UpdatePolicy.java"
        unit_test = ANDROID_ROOT / "tests/org/strongswan/android/evgenium/UpdateChannelAndErrorsTest.java"
        policy_src = update_policy.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\bimport\s+android\.", policy_src))
        self.assertNotIn("android.os.", policy_src)
        self.assertNotIn("android.content.", policy_src)

        with tempfile.TemporaryDirectory(prefix="evg_m5_javac_") as tmp:
            tmp_path = Path(tmp)
            junit_dir = tmp_path / "src/org/junit"
            junit_dir.mkdir(parents=True)
            (junit_dir / "Test.java").write_text(JUNIT_TEST_SHIM, encoding="utf-8")
            (junit_dir / "Assert.java").write_text(JUNIT_ASSERT_SHIM, encoding="utf-8")
            runner_path = tmp_path / "src/org/strongswan/android/evgenium/StandaloneRunner.java"
            runner_path.parent.mkdir(parents=True)
            runner_path.write_text(JUNIT_RUNNER_SHIM, encoding="utf-8")

            classes_dir = tmp_path / "classes"
            classes_dir.mkdir()
            compile_cmd = [
                "javac",
                "-encoding",
                "UTF-8",
                "-d",
                str(classes_dir),
                str(junit_dir / "Test.java"),
                str(junit_dir / "Assert.java"),
                str(update_policy),
                str(unit_test),
                str(runner_path),
            ]
            cp_c = subprocess.run(compile_cmd, capture_output=True, text=True, check=False)
            self.assertEqual(cp_c.returncode, 0, f"javac failed:\n{cp_c.stderr}")

            run_cmd = [
                "java",
                "-cp",
                str(classes_dir),
                "org.strongswan.android.evgenium.StandaloneRunner",
            ]
            cp_r = subprocess.run(run_cmd, capture_output=True, text=True, check=False)
            self.assertEqual(cp_r.returncode, 0, f"java failed:\n{cp_r.stdout}\n{cp_r.stderr}")
            self.assertIn("RAN_JAVA_TESTS=", cp_r.stdout)

    def test_prepare_py_version_rebrand_and_carrier_cleanup(self) -> None:
        prep = (ANDROID_ROOT / "prepare.py").read_text(encoding="utf-8")
        self.assertIn(".replace('versionCode 96','versionCode 23')", prep)
        self.assertIn('.replace(\'versionName "2.6.2"\',\'versionName "0.3.0"\')', prep)
        self.assertIn("minSdkVersion 26", prep)
        self.assertIn("com.evgenium.network", prep)
        self.assertIn("com.evgenium.network.lab", prep)
        self.assertIn("Prepared EvgeniumVPN Android 0.3.0", prep)
        self.assertIn("evgeniumCarrier.close()", prep)
        self.assertNotIn("Evgenium Network", prep)
        self.assertNotIn("Evgenium VPN", prep)
        self.assertNotIn("0.2.10 beta", prep)

    def test_rebranding_across_java_and_widget_resources(self) -> None:
        files_to_check = [
            OVERLAY_JAVA / "HomeActivity.java",
            OVERLAY_JAVA / "Engine.java",
            OVERLAY_JAVA / "ExclusionPolicy.java",
            OVERLAY_JAVA / "QuickTile.java",
            OVERLAY_JAVA / "VpnWidgetState.java",
            ANDROID_ROOT / "tests/org/strongswan/android/evgenium/VpnWidgetStateTest.java",
            OVERLAY_RES / "values/evgenium-widget-strings.xml",
            OVERLAY_RES / "layout/evgenium_widget_compact.xml",
            OVERLAY_RES / "layout/evgenium_widget_wide.xml",
            OVERLAY_RES / "layout/evgenium_widget_large.xml",
        ]
        for path in files_to_check:
            txt = path.read_text(encoding="utf-8")
            self.assertIn("EvgeniumVPN", txt, f"{path.name} missing EvgeniumVPN")
            self.assertNotIn("Evgenium Network", txt, f"{path.name} has stale Evgenium Network")
            self.assertNotIn("Evgenium VPN", txt, f"{path.name} has stale Evgenium VPN")

        home = (OVERLAY_JAVA / "HomeActivity.java").read_text(encoding="utf-8")
        self.assertIn("FLAG_DEBUGGABLE", home)
        self.assertIn("Тестовая версия · ", home)
        engine = (OVERLAY_JAVA / "Engine.java").read_text(encoding="utf-8")
        self.assertIn('.setContentTitle("EvgeniumVPN")', engine)

    def test_app_updates_and_home_activity_channel_picker_and_errors(self) -> None:
        app_upd = (OVERLAY_JAVA / "AppUpdates.java").read_text(encoding="utf-8")
        self.assertIn("stable.json", app_upd)
        self.assertIn("experimental.json", app_upd)
        self.assertIn("static void check(Activity a, String channel)", app_upd)
        self.assertNotIn("elapsedRealtime() + 180000", app_upd)
        self.assertIn("1200000L", app_upd)
        self.assertIn("setReadTimeout(readTimeoutMs)", app_upd)
        self.assertIn("30000", app_upd)
        self.assertIn("Скачиваю обновление: ", app_upd)
        self.assertIn("%", app_upd)
        self.assertIn("pending_signing_key", app_upd)
        self.assertIn("Обновление скоро будет доступно", app_upd)
        self.assertIn("isDowngrade", app_upd)
        self.assertIn('"update-" + safeChannel + ".apk"', app_upd)
        self.assertIn("temporary.delete()", app_upd)
        self.assertIn("busy.set(false)", app_upd)
        self.assertIn("UpdatePolicy.PACKAGE.equals(a.getPackageName())", app_upd)
        for exc_type in (
            "SecurityException",
            "SocketTimeoutException",
            "UnknownHostException",
            "SSLException",
            "JSONException",
            "IOException",
        ):
            self.assertIn(exc_type, app_upd)

        home = (OVERLAY_JAVA / "HomeActivity.java").read_text(encoding="utf-8")
        self.assertIn("showUpdateChannelDialog", home)
        self.assertIn("AlertDialog", home)
        self.assertIn("CHANNEL_STABLE", home)
        self.assertIn("CHANNEL_EXPERIMENTAL", home)
        self.assertIn("AppUpdates.busy.get() ? 250 : 1000", home)
        self.assertIn("protected void onDestroy()", home)
        self.assertIn("ui.removeCallbacksAndMessages(null)", home)
        self.assertIn("describeEnrollError", home)

    def test_credentials_portal_fallback_and_tunnel_carrier_fixes(self) -> None:
        creds = (OVERLAY_JAVA / "Credentials.java").read_text(encoding="utf-8")
        self.assertIn('PORTAL = "connect.velikiievgenius.com"', creds)
        self.assertIn("/api/session", creds)
        self.assertIn("/api/ikev2/enroll", creds)
        self.assertIn("/api/ikev2/device", creds)
        self.assertIn("cert.verify(ca(c).getPublicKey())", creds)
        self.assertIn('RU.equals(p.getString("server"))', creds)
        self.assertIn("NetworkAccess.select(c)", creds)

        tc = (OVERLAY_JAVA / "TunnelCarrier.java").read_text(encoding="utf-8")
        self.assertIn("MAGIC = {69, 86, 71, 84, 0, 1, 0, 0}", tc)
        self.assertIn('"evgenium/1"', tc)
        self.assertIn('"TLSv1.3"', tc)
        self.assertIn("isLoopbackAddress()", tc)
        self.assertIn("carrier_udp_peer_updated", tc)
        self.assertIn("Math.min(5000L, backoffMs * 2L)", tc)
        self.assertIn("TunnelCarrier previous = active;", tc)

    def test_manifests_and_update_manifest_helper(self) -> None:
        cp = subprocess.run(
            ["python3", str(ANDROID_ROOT / "update-manifest.py"), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(cp.returncode, 0, cp.stderr)

        beta = json.loads((RELEASES_ANDROID / "beta.json").read_text(encoding="utf-8"))
        self.assertEqual(beta["version_code"], 22)
        self.assertEqual(beta["version"], "0.2.11-beta")
        self.assertEqual(beta["channel"], "stable")
        self.assertEqual(beta["min_sdk"], 26)
        self.assertRegex(beta["sha256"], r"^[a-f0-9]{64}$")

        for fname, channel in (("stable.json", "stable"), ("experimental.json", "experimental")):
            m = json.loads((RELEASES_ANDROID / fname).read_text(encoding="utf-8"))
            self.assertEqual(m["channel"], channel)
            self.assertEqual(m["version"], "0.3.0")
            self.assertEqual(m["version_code"], 23)
            self.assertEqual(m["min_sdk"], 26)
            self.assertIsNone(m["size"])
            self.assertIsNone(m["sha256"])
            self.assertTrue(m["pending_signing_key"])
            self.assertIn("Evgenium-Android-0.3.0.apk", m["url"])

        # Test update-manifest.py --apk mode in a temporary directory with a real byte payload
        spec = importlib.util.spec_from_file_location("update_manifest", ANDROID_ROOT / "update-manifest.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(prefix="evg_m5_man_") as tmp:
            tmp_path = Path(tmp)
            fake_apk = tmp_path / "Evgenium-Android-0.3.0.apk"
            payload = b"PK\x03\x04" + b"Z" * 2048
            fake_apk.write_bytes(payload)
            out_dir = tmp_path / "releases"
            mod.update_from_apk(
                apk_path=fake_apk,
                channel="stable",
                version="0.3.0",
                version_code=23,
                sync_beta=True,
                releases_dir=out_dir,
            )
            written_stable = json.loads((out_dir / "stable.json").read_text(encoding="utf-8"))
            written_beta = json.loads((out_dir / "beta.json").read_text(encoding="utf-8"))
            self.assertEqual(written_stable["size"], len(payload))
            self.assertEqual(written_stable["sha256"], hashlib.sha256(payload).hexdigest())
            self.assertNotIn("pending_signing_key", written_stable)
            self.assertEqual(written_beta, written_stable)

    def test_ci_workflow_and_build_script(self) -> None:
        wf = (REPO_ROOT / ".github/workflows/android-lab.yml").read_text(encoding="utf-8")
        self.assertIn("push:", wf)
        self.assertIn("test_android_m5_contracts.py", wf)
        build_sh = (ANDROID_ROOT / "build.sh").read_text(encoding="utf-8")
        self.assertIn("Evgenium-Android-${EVG_ANDROID_VERSION:-0.3.0}.apk", build_sh)
