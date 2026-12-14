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
  public static void assertNotEquals(Object unexpected, Object actual) {
    if (Objects.equals(unexpected, actual)) {
      throw new AssertionError("expected not equal to " + unexpected);
    }
  }
  public static void assertNull(Object actual) {
    if (actual != null) {
      throw new AssertionError("expected null, got " + actual);
    }
  }
  public static void assertNotNull(Object actual) {
    if (actual == null) {
      throw new AssertionError("expected non-null");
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
        self.assertIn(".replace('versionCode 96','versionCode 24')", prep)
        self.assertIn('.replace(\'versionName "2.6.2"\',\'versionName "0.3.1"\')', prep)
        self.assertIn("minSdkVersion 26", prep)
        self.assertIn("com.evgenium.network", prep)
        self.assertIn("com.evgenium.network.lab", prep)
        self.assertIn("Prepared EvgeniumVPN Android 0.3.1", prep)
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
        self.assertEqual(beta["version_code"], 24)
        self.assertEqual(beta["version"], "0.3.1")
        self.assertEqual(beta["version_name"], "0.3.1")
        self.assertEqual(beta["channel"], "stable")
        self.assertEqual(beta["min_sdk"], 26)
        self.assertIsInstance(beta["size"], int)
        self.assertGreater(beta["size"], 0)
        self.assertRegex(beta["sha256"], r"^[a-f0-9]{64}$")
        self.assertNotIn("pending_signing_key", beta)
        self.assertIn("Evgenium-Android-0.3.1.apk", beta["url"])

        for fname, channel in (("stable.json", "stable"), ("experimental.json", "experimental")):
            m = json.loads((RELEASES_ANDROID / fname).read_text(encoding="utf-8"))
            self.assertEqual(m["channel"], channel)
            self.assertEqual(m["version"], "0.3.1")
            self.assertEqual(m["version_name"], "0.3.1")
            self.assertEqual(m["version_code"], 24)
            self.assertEqual(m["min_sdk"], 26)
            self.assertIsInstance(m["size"], int)
            self.assertGreater(m["size"], 0)
            self.assertRegex(m["sha256"], r"^[a-f0-9]{64}$")
            self.assertNotIn("pending_signing_key", m)
            self.assertIn("Evgenium-Android-0.3.1.apk", m["url"])

        # Test update-manifest.py --apk mode in a temporary directory with a real byte payload
        spec = importlib.util.spec_from_file_location("update_manifest", ANDROID_ROOT / "update-manifest.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory(prefix="evg_m5_man_") as tmp:
            tmp_path = Path(tmp)
            fake_apk = tmp_path / "Evgenium-Android-0.3.1.apk"
            payload = b"PK\x03\x04" + b"Z" * 2048
            fake_apk.write_bytes(payload)
            out_dir = tmp_path / "releases"
            mod.update_from_apk(
                apk_path=fake_apk,
                channel="stable",
                version="0.3.1",
                version_code=24,
                sync_beta=True,
                releases_dir=out_dir,
            )
            written_stable = json.loads((out_dir / "stable.json").read_text(encoding="utf-8"))
            written_beta = json.loads((out_dir / "beta.json").read_text(encoding="utf-8"))
            self.assertEqual(written_stable["version"], "0.3.1")
            self.assertEqual(written_stable["version_code"], 24)
            self.assertEqual(written_stable["size"], len(payload))
            self.assertEqual(written_stable["sha256"], hashlib.sha256(payload).hexdigest())
            self.assertNotIn("pending_signing_key", written_stable)
            self.assertEqual(written_beta, written_stable)

    def test_ci_workflow_and_build_script(self) -> None:
        wf = (REPO_ROOT / ".github/workflows/android-lab.yml").read_text(encoding="utf-8")
        self.assertIn("push:", wf)
        self.assertIn("test_android_m5_contracts.py", wf)
        build_sh = (ANDROID_ROOT / "build.sh").read_text(encoding="utf-8")
        self.assertIn("Evgenium-Android-${EVG_ANDROID_VERSION:-0.3.1}.apk", build_sh)

    def test_engine_and_network_access_hardening_and_jvm(self) -> None:
        engine_src = (OVERLAY_JAVA / "Engine.java").read_text(encoding="utf-8")
        self.assertIn('"ee-evgt-ru"', engine_src)
        self.assertNotIn("if(!hasRanking()) { rank(); return; }", engine_src)
        no_routes_match = re.search(r"private void noRoutes\(\)\s*\{.*?\n\s*\}", engine_src, re.S)
        self.assertIsNotNone(no_routes_match)
        self.assertIn("CharonVpnService.DISCONNECT_ACTION", no_routes_match.group(0))
        candidates_match = re.search(r"private int\[\] candidates\(\)\s*throws Exception\s*\{.*?\n\s*\}", engine_src, re.S)
        self.assertIsNotNone(candidates_match)
        self.assertIn("new int[] {0, 3, 1, 2}", candidates_match.group(0))

        # Compile NetworkAccess.java with minimal Android stubs and verify setUnderlyingNetworks deduplication.
        from android.tests.test_android_billing import ANDROID_STUBS, ORG_JSON_STUBS

        stubs = dict(ORG_JSON_STUBS)
        stubs.update({
            k: ANDROID_STUBS[k]
            for k in (
                "android/content/Context.java",
                "android/content/Intent.java",
                "android/content/SharedPreferences.java",
                "android/content/pm/ApplicationInfo.java",
                "android/content/pm/ActivityInfo.java",
                "android/content/pm/PackageInfo.java",
                "android/content/pm/PackageManager.java",
                "android/content/pm/ResolveInfo.java",
                "android/content/res/AssetManager.java",
                "android/content/res/Configuration.java",
                "android/content/res/Resources.java",
                "android/graphics/Typeface.java" if "android/graphics/Typeface.java" in ANDROID_STUBS else "",
                "android/net/Uri.java",
                "android/util/AtomicFile.java",
                "android/util/DisplayMetrics.java",
                "android/util/Log.java",
            )
            if k
        })
        stubs["android/graphics/drawable/Drawable.java"] = "package android.graphics.drawable;\npublic class Drawable {}\n"
        stubs["android/os/ParcelFileDescriptor.java"] = """\
package android.os;
import java.io.FileDescriptor;
import java.io.IOException;
public class ParcelFileDescriptor implements AutoCloseable {
  private final FileDescriptor fd = new FileDescriptor();
  public static ParcelFileDescriptor fromFd(int fd) throws IOException { return new ParcelFileDescriptor(); }
  public FileDescriptor getFileDescriptor() { return fd; }
  public void close() {}
}
"""
        stubs["android/net/Network.java"] = """\
package android.net;
import java.io.FileDescriptor;
import java.io.IOException;
public class Network {
  public final String id;
  public Network(String id) { this.id = id; }
  public void bindSocket(FileDescriptor fd) throws IOException {}
  @Override public boolean equals(Object o) { return o instanceof Network && id.equals(((Network) o).id); }
  @Override public int hashCode() { return id.hashCode(); }
}
"""
        stubs["android/net/NetworkCapabilities.java"] = """\
package android.net;
public class NetworkCapabilities {
  public static final int TRANSPORT_VPN = 4, TRANSPORT_WIFI = 1, TRANSPORT_CELLULAR = 0, TRANSPORT_ETHERNET = 3;
  public static final int NET_CAPABILITY_INTERNET = 12, NET_CAPABILITY_NOT_RESTRICTED = 13, NET_CAPABILITY_VALIDATED = 16;
  private final int transport;
  public NetworkCapabilities(int transport) { this.transport = transport; }
  public boolean hasTransport(int t) { return t == transport; }
  public boolean hasCapability(int c) { return c == NET_CAPABILITY_INTERNET || c == NET_CAPABILITY_NOT_RESTRICTED || c == NET_CAPABILITY_VALIDATED; }
}
"""
        stubs["android/net/LinkAddress.java"] = """\
package android.net;
import java.net.InetAddress;
public class LinkAddress {
  public InetAddress getAddress() { return null; }
  public int getPrefixLength() { return 0; }
}
"""
        stubs["android/net/LinkProperties.java"] = """\
package android.net;
import java.util.*;
public class LinkProperties {
  public List<LinkAddress> getLinkAddresses() { return Collections.emptyList(); }
}
"""
        stubs["android/net/ConnectivityManager.java"] = """\
package android.net;
public class ConnectivityManager {
  public Network active;
  public Network[] networks = new Network[0];
  public java.util.Map<Network, NetworkCapabilities> caps = new java.util.HashMap<>();
  public Network getActiveNetwork() { return active; }
  public Network[] getAllNetworks() { return networks; }
  public NetworkCapabilities getNetworkCapabilities(Network n) { return caps.get(n); }
  public LinkProperties getLinkProperties(Network n) { return null; }
}
"""
        stubs["android/net/VpnService.java"] = """\
package android.net;
import android.content.Context;
public class VpnService extends Context {
  public int setUnderlyingCalls;
  public Network[] lastNetworks;
  public ConnectivityManager cm;
  @Override public <T> T getSystemService(Class<T> c) {
    if (c == ConnectivityManager.class) return c.cast(cm);
    return null;
  }
  public boolean setUnderlyingNetworks(Network[] networks) {
    setUnderlyingCalls++;
    lastNetworks = networks;
    return true;
  }
}
"""
        driver = """\
package org.strongswan.android.evgenium;
import android.net.*;
public final class NetworkAccessDriver {
  public static void main(String[] args) {
    ConnectivityManager cm = new ConnectivityManager();
    Network wifi = new Network("wifi1");
    Network cell = new Network("cell1");
    cm.active = wifi;
    cm.networks = new Network[] {wifi};
    cm.caps.put(wifi, new NetworkCapabilities(NetworkCapabilities.TRANSPORT_WIFI));

    VpnService svc1 = new VpnService();
    svc1.cm = cm;
    for (int i = 0; i < 10; i++) {
      if (!NetworkAccess.bind(svc1, 10 + i)) throw new AssertionError("bind failed");
    }
    if (svc1.setUnderlyingCalls != 1) {
      throw new AssertionError("expected 1 setUnderlyingNetworks call, got " + svc1.setUnderlyingCalls);
    }

    cm.active = cell;
    cm.networks = new Network[] {cell};
    cm.caps.put(cell, new NetworkCapabilities(NetworkCapabilities.TRANSPORT_CELLULAR));
    if (!NetworkAccess.bind(svc1, 20)) throw new AssertionError("bind cell failed");
    if (svc1.setUnderlyingCalls != 2) {
      throw new AssertionError("expected 2nd call on network change, got " + svc1.setUnderlyingCalls);
    }

    VpnService svc2 = new VpnService();
    svc2.cm = cm;
    if (!NetworkAccess.bind(svc2, 21)) throw new AssertionError("bind svc2 failed");
    if (svc2.setUnderlyingCalls != 1) {
      throw new AssertionError("expected 1 call on new VpnService, got " + svc2.setUnderlyingCalls);
    }
    System.out.println("NETWORK_ACCESS_OK");
  }
}
"""
        with tempfile.TemporaryDirectory(prefix="evg_net_javac_") as tmp:
            tmp_path = Path(tmp)
            src_root = tmp_path / "src"
            java_files = []
            for rel, content in stubs.items():
                p = src_root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
                java_files.append(str(p))
            drv = src_root / "org/strongswan/android/evgenium/NetworkAccessDriver.java"
            drv.parent.mkdir(parents=True, exist_ok=True)
            drv.write_text(driver, encoding="utf-8")
            java_files.append(str(drv))
            creds_stub = src_root / "org/strongswan/android/evgenium/Credentials.java"
            creds_stub.write_text(
                "package org.strongswan.android.evgenium;\nimport java.io.*;\npublic final class Credentials {\n  public static byte[] read(InputStream in, int max) throws IOException { return in.readAllBytes(); }\n}\n",
                encoding="utf-8",
            )
            java_files.append(str(creds_stub))
            java_files.append(str(OVERLAY_JAVA / "UpdatePolicy.java"))
            java_files.append(str(OVERLAY_JAVA / "ExclusionPolicy.java"))
            java_files.append(str(OVERLAY_JAVA / "NetworkAccess.java"))
            classes = tmp_path / "classes"
            classes.mkdir()
            cp_c = subprocess.run(
                ["javac", "-encoding", "UTF-8", "-d", str(classes), *java_files],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cp_c.returncode, 0, f"javac failed:\n{cp_c.stderr}")
            cp_r = subprocess.run(
                ["java", "-cp", str(classes), "org.strongswan.android.evgenium.NetworkAccessDriver"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cp_r.returncode, 0, f"java failed:\n{cp_r.stdout}\n{cp_r.stderr}")
            self.assertIn("NETWORK_ACCESS_OK", cp_r.stdout)

    def test_per_app_proxy_ui_and_policy_contracts(self) -> None:
        home = (OVERLAY_JAVA / "HomeActivity.java").read_text(encoding="utf-8")
        for required in (
            '"Настройки прокси."',
            '"EXTRA"',
            '"Через основной ВПН."',
            '"Напрямую (в обход VPN)"',
            '"Что бы добавить новый прокси зайдите в настройки"',
            '"+ Добавить прокси"',
            '"Шифровать соединение с прокси (TLS)"',
            '"Прокси используется в приложениях ("',
            "proxiesSettings(",
            "showProxyDialog(",
            "confirmDeleteProxy(",
            "showAppRouteDialog(",
            "combinedExclusionsFingerprint(",
            "ProxyVault.cached(",
            "ProxyVault.load(",
            "ProxyVault.save(",
            "ProxyPolicy.",
            "IMPORTANT_FOR_AUTOFILL_NO",
            "setSaveEnabled(false)",
            '"proxies".equals(page)',
            '"proxies".equals(state.getString("page"))',
        ):
            self.assertIn(required, home, f"HomeActivity.java missing {required}")
        self.assertNotIn("Evgenium Network", home)
        self.assertNotIn("Evgenium VPN", home)

        proxy_policy_src = (OVERLAY_JAVA / "ProxyPolicy.java").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\bimport\s+android\.", proxy_policy_src))

        excl_src = (OVERLAY_JAVA / "ExclusionPolicy.java").read_text(encoding="utf-8")
        self.assertNotIn("org.json", excl_src)
        self.assertNotIn("ProxyPolicy", excl_src)
        self.assertNotIn("ProxyVault", excl_src)
        for forbidden_import in ("android.widget", "android.app", "android.security"):
            self.assertNotIn(forbidden_import, excl_src)

        for report_file in ("DiagnosticReports.java", "LiveSupport.java"):
            src = (OVERLAY_JAVA / report_file).read_text(encoding="utf-8")
            self.assertNotIn("ProxyVault", src)
            self.assertNotIn("ProxyPolicy", src)
            self.assertNotIn("proxies.json", src)

        # Compile and run ProxyPolicyTest and ExclusionPolicyTest in JVM
        from android.tests.test_android_billing import ANDROID_STUBS

        with tempfile.TemporaryDirectory(prefix="evg_proxy_policy_javac_") as tmp:
            tmp_path = Path(tmp)
            src_root = tmp_path / "src"
            junit_dir = src_root / "org/junit"
            junit_dir.mkdir(parents=True)
            (junit_dir / "Test.java").write_text(JUNIT_TEST_SHIM, encoding="utf-8")
            (junit_dir / "Assert.java").write_text(JUNIT_ASSERT_SHIM, encoding="utf-8")

            java_files = [
                str(junit_dir / "Test.java"),
                str(junit_dir / "Assert.java"),
            ]
            for rel in (
                "android/content/Context.java",
                "android/content/Intent.java",
                "android/content/SharedPreferences.java",
                "android/content/pm/ApplicationInfo.java",
                "android/content/pm/PackageInfo.java",
                "android/content/pm/PackageManager.java",
                "android/content/pm/ActivityInfo.java",
                "android/content/pm/ResolveInfo.java",
                "android/content/res/AssetManager.java",
                "android/content/res/Configuration.java",
                "android/content/res/Resources.java",
                "android/graphics/drawable/Drawable.java",
                "android/net/Uri.java",
                "android/util/AtomicFile.java",
                "android/util/DisplayMetrics.java",
            ):
                p = src_root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(ANDROID_STUBS[rel], encoding="utf-8")
                java_files.append(str(p))

            creds_stub = src_root / "org/strongswan/android/evgenium/Credentials.java"
            creds_stub.parent.mkdir(parents=True, exist_ok=True)
            creds_stub.write_text(
                "package org.strongswan.android.evgenium;\nimport java.io.*;\npublic final class Credentials {\n  public static byte[] read(InputStream in, int max) throws IOException { return in.readAllBytes(); }\n}\n",
                encoding="utf-8",
            )
            java_files.append(str(creds_stub))

            runner = src_root / "org/strongswan/android/evgenium/ProxyAndExclusionRunner.java"
            runner.write_text(
                """\
package org.strongswan.android.evgenium;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import org.junit.Test;
public final class ProxyAndExclusionRunner {
  public static void main(String[] args) throws Exception {
    int count = 0;
    for (Class<?> cls : new Class<?>[] {ProxyPolicyTest.class, ExclusionPolicyTest.class}) {
      Object inst = cls.getDeclaredConstructor().newInstance();
      for (Method m : cls.getDeclaredMethods()) {
        if (m.isAnnotationPresent(Test.class)) {
          try {
            m.invoke(inst);
            count++;
          } catch (InvocationTargetException e) {
            Throwable cause = e.getCause();
            if (cause instanceof AssertionError) throw (AssertionError) cause;
            if (cause instanceof Exception) throw (Exception) cause;
            throw new RuntimeException(cause);
          }
        }
      }
    }
    if (count < 8) {
      throw new AssertionError("Expected >= 8 @Test methods, ran " + count);
    }
    System.out.println("RAN_PROXY_EXCLUSION_TESTS=" + count);
  }
}
""",
                encoding="utf-8",
            )
            java_files.extend([
                str(runner),
                str(OVERLAY_JAVA / "UpdatePolicy.java"),
                str(OVERLAY_JAVA / "ProxyPolicy.java"),
                str(OVERLAY_JAVA / "ExclusionPolicy.java"),
                str(ANDROID_ROOT / "tests/org/strongswan/android/evgenium/ProxyPolicyTest.java"),
                str(ANDROID_ROOT / "tests/org/strongswan/android/evgenium/ExclusionPolicyTest.java"),
            ])

            classes = tmp_path / "classes"
            classes.mkdir()
            cp_c = subprocess.run(
                ["javac", "-encoding", "UTF-8", "-d", str(classes), *java_files],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cp_c.returncode, 0, f"javac failed:\n{cp_c.stderr}")
            cp_r = subprocess.run(
                ["java", "-cp", str(classes), "org.strongswan.android.evgenium.ProxyAndExclusionRunner"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(cp_r.returncode, 0, f"java failed:\n{cp_r.stdout}\n{cp_r.stderr}")
            self.assertIn("RAN_PROXY_EXCLUSION_TESTS=", cp_r.stdout)
