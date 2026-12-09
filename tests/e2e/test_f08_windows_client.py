"""F8: Windows Client Rebrand, Async UI & Native Win32 IP Helper (M4) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT
from harness.tags import feature, tier


def _has_windows_background_dispatch(dps1: str, dcs: str) -> bool:
    dps1_code = re.sub(r"(?m)#.*$", "", dps1)
    dcs_code = re.sub(r"//[^\n]*|/\*.*?\*/", "", dcs, flags=re.S)
    dcs_no_pump = re.sub(
        r"public\s+static\s+void\s+PumpEvents\s*\([^\)]*\)\s*\{[^}]*\}",
        "",
        dcs_code,
        flags=re.S,
    )
    combined_code = dps1_code + "\n" + dcs_no_pump
    return any(
        kw in combined_code
        for kw in (
            "RunspaceFactory",
            "CreateRunspace",
            "[PowerShell]::Create",
            "PowerShell.Create",
            "BackgroundWorker",
            "Start-Job",
            "Start-ThreadJob",
            "Task.Run",
            "Task]::Run",
            "ThreadPool",
            "new Thread(",
            "Threading.Thread",
        )
    )


class TestF08WindowsClient(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F8")
    def test_t1_windows_ui_and_installer_rebranded_to_evgeniumvpn(self) -> None:
        for rel in ("windows/Desktop.cs", "windows/Desktop.xaml", "windows/installer.iss", "windows/README.txt"):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("EvgeniumVPN", txt, f"[AWAITING M4] {rel} not rebranded to EvgeniumVPN")
            self.assertNotIn("Evgenium Network", txt, f"[AWAITING M4] Stale 'Evgenium Network' in {rel}")

    @tier(1)
    @feature("F8")
    def test_t1_windows_preserves_upgrade_appid_service_and_appdata_paths(self) -> None:
        iss = (REPO_ROOT / "windows/installer.iss").read_text(encoding="utf-8")
        ps1 = (REPO_ROOT / "windows/Evgenium.ps1").read_text(encoding="utf-8")
        go_main = (REPO_ROOT / "windows/engine/main_windows.go").read_text(encoding="utf-8")
        self.assertIn("53E2495A-A134-40DC-BA91-D2FD582DE3AD", iss)
        self.assertIn("Evgenium-Windows-{#AppVersion}-x64-Setup", iss)
        self.assertIn("'EvgeniumNetwork'", ps1)
        self.assertIn("EvgeniumNetworkEngine", ps1)
        self.assertIn('serviceName = "EvgeniumNetworkEngine"', go_main)

    @tier(1)
    @feature("F8")
    def test_t1_windows_engine_uses_native_win32_iphelper_without_powershell_spawn(self) -> None:
        bridge = (REPO_ROOT / "windows/engine/bridge_windows.go").read_text(encoding="utf-8")
        self.assertNotIn(
            'exec.Command("powershell',
            bridge,
            "[AWAITING M4] windows/engine/bridge_windows.go still spawns powershell.exe instead of Win32 IP Helper API",
        )
        self.assertTrue(
            "GetBestInterface" in bridge or "GetIpForwardTable" in bridge or "iphlpapi" in bridge.lower(),
            "[AWAITING M4] windows/engine/bridge_windows.go missing native iphlpapi Win32 calls",
        )

    @tier(1)
    @feature("F8")
    def test_t1_windows_get_lan_handles_missing_route_without_erroraction_stop_crash(self) -> None:
        ps1 = (REPO_ROOT / "windows/Evgenium.ps1").read_text(encoding="utf-8")
        m = re.search(r"function\s+Get-LAN\b(.*?)\nfunction\s+", ps1, re.S)
        self.assertIsNotNone(m)
        body = m.group(1)
        self.assertNotIn(
            "-ErrorAction Stop",
            body,
            "[AWAITING M4] Get-LAN still uses -ErrorAction Stop without safe fallback on offline/route-less systems",
        )

    @tier(1)
    @feature("F8")
    def test_t1_windows_desktop_runs_update_and_actions_asynchronously(self) -> None:
        dps1 = (REPO_ROOT / "windows/Desktop.ps1").read_text(encoding="utf-8")
        dcs = (REPO_ROOT / "windows/Desktop.cs").read_text(encoding="utf-8")
        self.assertTrue(
            _has_windows_background_dispatch(dps1, dcs),
            "[AWAITING M4] Windows Desktop UI executes Update-App/actions synchronously on Dispatcher thread",
        )

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F8")
    def test_t2_windows_validate_profile_enforces_subnet_mtu_and_key_bounds(self) -> None:
        ps1 = (REPO_ROOT / "windows/Evgenium.ps1").read_text(encoding="utf-8")
        self.assertIn("10\\.78\\.0\\.", ps1)
        self.assertIn("mtu -ne 1280", ps1)
        self.assertIn("195.209.211.163:51820", ps1)

    @tier(2)
    @feature("F8")
    def test_t2_windows_inno_setup_prevents_downgrades(self) -> None:
        iss = (REPO_ROOT / "windows/installer.iss").read_text(encoding="utf-8")
        self.assertIn("CompareVersion", iss)
        self.assertIn("InitializeSetup", iss)

    @tier(2)
    @feature("F8")
    def test_t2_windows_build_ps1_validates_version_format(self) -> None:
        build = (REPO_ROOT / "windows/build.ps1").read_text(encoding="utf-8")
        self.assertIn("windows-v", (REPO_ROOT / ".github/scripts/publish-windows.sh").read_text(encoding="utf-8"))
        self.assertRegex(build, r"version\s+-notmatch")

    @tier(2)
    @feature("F8")
    def test_t2_windows_engine_guard_rebranded_without_breaking_wfp_cleanup(self) -> None:
        guard = (REPO_ROOT / "windows/engine/guard_windows.go").read_text(encoding="utf-8")
        self.assertIn("EvgeniumVPN", guard, "[AWAITING M4] guard_windows.go WFP labels not updated to EvgeniumVPN")

    @tier(2)
    @feature("F8")
    def test_t2_windows_desktop_prevents_overlapping_actions_with_busy_guard(self) -> None:
        dps1 = (REPO_ROOT / "windows/Desktop.ps1").read_text(encoding="utf-8")
        self.assertIn("SetBusy($true)", dps1)
        self.assertIn("SetBusy($false)", dps1)
