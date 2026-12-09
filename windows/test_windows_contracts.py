"""Cross-platform contract and structural regression tests for Windows EvgeniumVPN (M4)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

WIN_DIR = Path(__file__).resolve().parent
REPO_ROOT = WIN_DIR.parent
REPO_SLUG = "velikiievgeniusultimate/Evgenium_Network_Linux"


def _strip_cs_comments(text: str) -> str:
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S)


def _strip_cs_strings_and_comments(text: str) -> str:
    no_comments = _strip_cs_comments(text)
    return re.sub(r'@"(?:[^"]|"")*"|"(?:\\.|[^"\\])*"', '""', no_comments)


class WindowsContractsTest(unittest.TestCase):
    def test_version_and_evgenium_ps1_match_030(self) -> None:
        version = (WIN_DIR / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+(?:-[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*)?$")
        self.assertEqual(version, "0.3.0")
        ps1 = (WIN_DIR / "Evgenium.ps1").read_text(encoding="utf-8")
        self.assertIn(f"$script:Version = '{version}'", ps1)

    def test_release_manifests_schema_and_0211_compatibility(self) -> None:
        stable_path = REPO_ROOT / "releases/windows/stable.json"
        exp_path = REPO_ROOT / "releases/windows/experimental.json"
        self.assertTrue(stable_path.is_file(), "Missing releases/windows/stable.json")
        self.assertTrue(exp_path.is_file(), "Missing releases/windows/experimental.json")

        stable = json.loads(stable_path.read_text(encoding="utf-8"))
        exp = json.loads(exp_path.read_text(encoding="utf-8"))

        for channel, manifest in (("stable", stable), ("experimental", exp)):
            self.assertEqual(manifest.get("schema"), 2)
            self.assertEqual(manifest.get("channel"), channel)
            ver = str(manifest.get("version", ""))
            if channel == "stable":
                # Must stay compatible with legacy 0.2.11 Validate-Manifest regex.
                self.assertRegex(ver, r"^\d{1,3}\.\d{1,3}\.\d{1,3}$")
                self.assertFalse(bool(manifest.get("prerelease", False)))
            else:
                self.assertIsInstance(manifest.get("prerelease"), bool)
                self.assertRegex(ver, r"^\d{1,3}\.\d{1,3}\.\d{1,3}(?:-[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*)?$")
            expected_url = (
                f"https://github.com/{REPO_SLUG}/releases/download/"
                f"windows-v{ver}/Evgenium-Windows-{ver}-x64-Setup.exe"
            )
            self.assertEqual(manifest.get("installer_url"), expected_url)
            self.assertRegex(str(manifest.get("installer_sha256", "")), r"^[a-f0-9]{64}$")
            size = manifest.get("installer_size")
            self.assertIsInstance(size, int)
            self.assertGreaterEqual(size, 100000)
            self.assertLessEqual(size, 100 * 1024 * 1024)

    def test_w4_bridge_uses_native_iphelper_without_powershell(self) -> None:
        bridge = (WIN_DIR / "engine/bridge_windows.go").read_text(encoding="utf-8")
        self.assertNotIn("powershell.exe", bridge.lower())
        self.assertNotIn("os/exec", bridge)
        self.assertNotIn("Get-NetRoute", bridge)
        for token in ("GetIpForwardTable2", "FreeMibTable", "GetAdaptersAddresses", "selectPhysicalIndex"):
            self.assertIn(token, bridge)

        route_select = (WIN_DIR / "engine/route_select.go").read_text(encoding="utf-8")
        self.assertIn("EvgeniumTunnel", route_select)
        self.assertIn("physical_route_missing", route_select)
        self.assertTrue((WIN_DIR / "engine/route_select_test.go").is_file())
        self.assertTrue((WIN_DIR / "engine/bridge_windows_test.go").is_file())

    def test_w5_wireguard_slash16_across_ps1_and_go_engine(self) -> None:
        ps1 = (WIN_DIR / "Evgenium.ps1").read_text(encoding="utf-8")
        self.assertIn(r"^10\.78\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})/32$", ps1)
        self.assertIn("10.78.255.255/32", ps1)

        policy = (WIN_DIR / "engine/policy.go").read_text(encoding="utf-8")
        guard = (WIN_DIR / "engine/guard_windows.go").read_text(encoding="utf-8")
        bridge = (WIN_DIR / "engine/bridge_windows.go").read_text(encoding="utf-8")
        for name, txt in (("policy.go", policy), ("guard_windows.go", guard), ("bridge_windows.go", bridge)):
            self.assertNotIn("10.78.0.0/24", txt, f"Legacy /24 restriction left in {name}")
        self.assertIn("10.78.0.0/16", policy)
        self.assertIn('"10.78.0.1"', policy)
        self.assertIn("overlapsReservedVPN", guard)
        self.assertIn("overlapsReservedVPN", bridge)

    def test_w1_w2_w6_and_channel_ui_contracts(self) -> None:
        web = (WIN_DIR / "WebTransfer.cs").read_text(encoding="utf-8")
        self.assertIn("class EvgeniumHttp", web)
        self.assertIn("DownloadFile", web)
        self.assertIn("RequestJson", web)

        build = (WIN_DIR / "build.ps1").read_text(encoding="utf-8")
        self.assertIn("WebTransfer.cs", build)
        self.assertIn("AssemblyInformationalVersion", build)
        self.assertIn('AssemblyTitle("EvgeniumVPN")', build)

        ps1 = (WIN_DIR / "Evgenium.ps1").read_text(encoding="utf-8")
        self.assertIn("[EvgeniumHttp]::GetString", ps1)
        self.assertIn("[EvgeniumHttp]::DownloadFile", ps1)
        self.assertIn("(Get-EvgPump)", ps1)
        self.assertIn("Compare-SemVer", ps1)
        self.assertIn("releases/windows/experimental.json", ps1)

        m_lan = re.search(r"function\s+Get-LAN\b(.*?)\nfunction\s+", ps1, re.S)
        self.assertIsNotNone(m_lan)
        self.assertNotIn("-ErrorAction Stop", m_lan.group(1))
        self.assertIn("-ErrorAction SilentlyContinue", m_lan.group(1))

        rec = (WIN_DIR / "NetworkRecovery.ps1").read_text(encoding="utf-8")
        self.assertIn("[EvgeniumHttp]::RequestJson", rec)
        self.assertIn("while(!$item.task.Wait(50))", rec)

        dcs = (WIN_DIR / "Desktop.cs").read_text(encoding="utf-8")
        self.assertIn("ChooseUpdateChannel", dcs)
        self.assertIn("Стабильная версия", dcs)
        self.assertIn("Экспериментальная версия", dcs)
        self.assertIn("SetUpdateStatus", dcs)
        self.assertIn("RunWithPump", dcs)
        self.assertIn("AssemblyInformationalVersionAttribute", dcs)

        host = (WIN_DIR / "Host.cs").read_text(encoding="utf-8")
        self.assertIn("ps.InvocationStateInfo.Reason", host)
        self.assertIn("ps.Streams.Error", host)
        self.assertIn("Console.Error.WriteLine", host)

        wn = (WIN_DIR / "WindowsNetwork.cs").read_text(encoding="utf-8")
        self.assertIn("https://api.ipify.org", wn)

    def test_csharp5_syntax_compliance_for_net4_compiler(self) -> None:
        cs_files = sorted(WIN_DIR.glob("*.cs"))
        self.assertGreaterEqual(len(cs_files), 6)
        for path in cs_files:
            raw = path.read_text(encoding="utf-8")
            code_only = _strip_cs_strings_and_comments(raw)
            self.assertNotRegex(code_only, r'\$@?""', f"C# 6 string interpolation in {path.name}")
            self.assertNotIn("?.", code_only, f"C# 6 null-conditional ?. in {path.name}")
            self.assertNotIn("?[", code_only, f"C# 6 null-conditional ?[ in {path.name}")
            self.assertNotIn("nameof(", code_only, f"C# 6 nameof() in {path.name}")
            self.assertNotRegex(code_only, r"\bout\s+var\b", f"C# 7 out var in {path.name}")
            self.assertNotRegex(
                code_only,
                r"(?m)^\s*(?:public|private|internal|protected|static|override|virtual|sealed)\b[^;{]*=>",
                f"C# 6 expression-bodied member in {path.name}",
            )

    def test_rebrand_and_upgrade_compatibility_preserved(self) -> None:
        for rel in (
            "windows/Desktop.cs",
            "windows/Desktop.xaml",
            "windows/Host.cs",
            "windows/Entry.ps1",
            "windows/installer.iss",
            "windows/README.txt",
            "windows/engine/main_windows.go",
            "windows/engine/guard_windows.go",
        ):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("EvgeniumVPN", txt, f"Missing EvgeniumVPN branding in {rel}")
            self.assertNotIn("Evgenium Network", txt, f"Stale 'Evgenium Network' in {rel}")

        iss = (WIN_DIR / "installer.iss").read_text(encoding="utf-8")
        self.assertIn("AppId={{53E2495A-A134-40DC-BA91-D2FD582DE3AD}", iss)
        self.assertIn(r"DefaultDirName={autopf}\EvgeniumNetwork", iss)
        self.assertIn(r"SetupMutex=Global\EvgeniumNetwork.Setup", iss)
        self.assertIn("DeleteFile(ExpandConstant('{commonprograms}\\')+LegacyShortcut)", iss)
        self.assertIn("DeleteFile(ExpandConstant('{commondesktop}\\')+LegacyShortcut)", iss)
        self.assertIn(r"{commonprograms}\EvgeniumVPN", iss)
        self.assertIn(r"{commondesktop}\EvgeniumVPN", iss)
        self.assertIn("SplitSemVer", iss)

        policy_ps1 = (WIN_DIR / "Policy.ps1").read_text(encoding="utf-8")
        self.assertIn("'EvgeniumVPN.lnk'", policy_ps1)
        self.assertIn("'Evgenium Network.lnk'", policy_ps1)

        inst_test = (WIN_DIR / "installer-test.ps1").read_text(encoding="utf-8")
        self.assertIn("'EvgeniumVPN.lnk'", inst_test)
        self.assertIn("($version -split '-')[0]", inst_test)

        guard = (WIN_DIR / "engine/guard_windows.go").read_text(encoding="utf-8")
        self.assertIn("0x1ed82050", guard)
        self.assertIn('"EvgeniumNetwork/"', guard)

        main_go = (WIN_DIR / "engine/main_windows.go").read_text(encoding="utf-8")
        self.assertIn('const serviceName = "EvgeniumNetworkEngine"', main_go)

    def test_publish_script_and_workflow_contracts(self) -> None:
        pub_path = REPO_ROOT / ".github/scripts/publish-windows.sh"
        pub = pub_path.read_text(encoding="utf-8")
        self.assertIn("--channel", pub)
        self.assertIn("--prerelease", pub)
        self.assertIn("EvgeniumVPN Windows $version", pub)
        self.assertIn("releases/windows/experimental.json", pub)
        self.assertIn("releases/windows/stable.json", pub)

        bash = shutil.which("bash")
        if bash:
            proc = subprocess.run([bash, "-n", str(pub_path)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)

        wf = (REPO_ROOT / ".github/workflows/windows.yml").read_text(encoding="utf-8")
        self.assertIn("test_windows_contracts.py", wf)
        self.assertIn("github.event.before", wf)
        self.assertIn("--channel", wf)


if __name__ == "__main__":
    unittest.main()
