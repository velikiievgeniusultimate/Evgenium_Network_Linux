"""Unit and contract tests for Windows EvgeniumVPN Billing UI & Client Sync (M10 / SM3)."""
from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

WIN_DIR = Path(__file__).resolve().parent


def _strip_cs_comments(text: str) -> str:
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S)


def _strip_cs_strings_and_comments(text: str) -> str:
    no_comments = _strip_cs_comments(text)
    return re.sub(r'@"(?:[^"]|"")*"|"(?:\\.|[^"\\])*"', '""', no_comments)


def _extract_get_new_closure_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    for m in re.finditer(r"\.GetNewClosure\(\)", text):
        end = m.start()
        i = end - 1
        while i >= 0 and text[i].isspace():
            i -= 1
        if i < 0 or text[i] != "}":
            continue
        depth = 0
        in_sq = False
        in_dq = False
        while i >= 0:
            ch = text[i]
            if in_sq:
                if ch == "'":
                    if i > 0 and text[i - 1] == "'":
                        i -= 2
                        continue
                    in_sq = False
            elif in_dq:
                if ch == '"' and (i == 0 or text[i - 1] != "`"):
                    in_dq = False
            else:
                if ch == "'":
                    in_sq = True
                elif ch == '"':
                    in_dq = True
                elif ch == "}":
                    depth += 1
                elif ch == "{":
                    depth -= 1
                    if depth == 0:
                        blocks.append(text[i : end])
                        break
            i -= 1
        else:
            raise AssertionError(f"Unbalanced brace before .GetNewClosure() at offset {end}")
    return blocks


def _extract_ps_function(text: str, name: str) -> str:
    lines = text.splitlines(keepends=True)
    start_idx = None
    in_here = False
    pat_start = re.compile(rf"^function\s+{re.escape(name)}\b")
    pat_any = re.compile(r"^function\s+[A-Za-z0-9_-]+\b")
    for i, line in enumerate(lines):
        if start_idx is None:
            if pat_start.match(line):
                start_idx = i
        else:
            if not in_here:
                if line.rstrip("\r\n").endswith("@'"):
                    in_here = True
                elif pat_any.match(line):
                    return "".join(lines[start_idx:i])
            else:
                if line.strip() == "'@":
                    in_here = False
    if start_idx is None:
        raise AssertionError(f"PowerShell function {name!r} not found")
    return "".join(lines[start_idx:])


class WindowsBillingTests(unittest.TestCase):
    def test_utf8_bom_and_strict_utf8_preserved(self) -> None:
        for fname in ("Evgenium.ps1", "Desktop.ps1", "Desktop.cs"):
            raw = (WIN_DIR / fname).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"{fname} missing UTF-8 BOM (0xEF 0xBB 0xBF)")
            decoded = raw.decode("utf-8-sig")
            self.assertGreater(len(decoded), 100)

    def test_desktop_cs_strict_csharp5_and_imports(self) -> None:
        dcs_path = WIN_DIR / "Desktop.cs"
        raw = dcs_path.read_text(encoding="utf-8-sig")
        self.assertIn("using System.Globalization;", raw)
        self.assertIn("using System.Windows.Controls.Primitives;", raw)
        self.assertIn("EvgeniumVPN", raw)
        self.assertNotIn("Evgenium Network", raw)

        code_only = _strip_cs_strings_and_comments(raw)
        self.assertNotRegex(code_only, r'\$@?""', "C# 6 string interpolation found in Desktop.cs")
        self.assertNotIn("?.", code_only, "C# 6 null-conditional ?. found in Desktop.cs")
        self.assertNotIn("?[", code_only, "C# 6 null-conditional ?[ found in Desktop.cs")
        self.assertNotIn("nameof(", code_only, "C# 6 nameof() found in Desktop.cs")
        self.assertNotRegex(code_only, r"\bout\s+var\b", "C# 7 out var found in Desktop.cs")
        self.assertNotRegex(
            code_only,
            r"(?m)^\s*(?:public|private|internal|protected|static|override|virtual|sealed)\b[^;{]*=>",
            "C# 6 expression-bodied member found in Desktop.cs",
        )

    def test_ps1_strictmode_and_billing_cache_contract(self) -> None:
        ps1 = (WIN_DIR / "Evgenium.ps1").read_text(encoding="utf-8-sig")
        self.assertIn("Set-StrictMode -Version 2", ps1)
        self.assertIn("$script:BillingPath = Join-Path $script:Data 'billing.json'", ps1)
        self.assertIn("function Get-EvgProp", ps1)
        self.assertIn(".PSObject.Properties[", ps1)

        save_fn = _extract_ps_function(ps1, "Save-BillingCache")
        self.assertIn("Protect-Directory $script:Data", save_fn)
        self.assertIn("Assert-NoReparse $script:BillingPath", save_fn)
        self.assertIn("ConvertTo-Json -Depth 10 -Compress", save_fn)
        self.assertIn("Move-Item -LiteralPath $temporary -Destination $script:BillingPath -Force", save_fn)
        self.assertIn("device", save_fn)

        cached_fn = _extract_ps_function(ps1, "Get-CachedBilling")
        self.assertIn("Clear-BillingCache", cached_fn)
        self.assertIn("$cachedDevice -cne $dev", cached_fn)

        set_tok_fn = _extract_ps_function(ps1, "Set-Token")
        self.assertIn("$tokenChanged", set_tok_fn)
        self.assertIn("Clear-BillingCache", set_tok_fn)

    def test_billing_fetch_and_enroll_403_vs_401_and_stream_dispose_order(self) -> None:
        ps1 = (WIN_DIR / "Evgenium.ps1").read_text(encoding="utf-8-sig")

        req_fn = _extract_ps_function(ps1, "Request-BillingStatus")
        self.assertIn("Get-EvgSessionCsrf", req_fn)
        self.assertIn("Invoke-EvgApiJson $session '/api/billing' 10 $csrf", req_fn)
        self.assertIn("token = $Token", req_fn)
        self.assertIn("device = $Device", req_fn)

        get_fn = _extract_ps_function(ps1, "Get-BillingStatus")
        self.assertIn("[switch]$Force", get_fn)
        self.assertIn("Save-BillingCache", get_fn)
        self.assertIn("Read-HttpErrorDetail", get_fn)

        err_fn = _extract_ps_function(ps1, "Read-HttpErrorDetail")
        read_pos = err_fn.find("GetResponseStream()")
        reader_pos = err_fn.find("StreamReader")
        dispose_pos = err_fn.rfind("$response.Dispose()")
        self.assertGreater(read_pos, 0)
        self.assertGreater(reader_pos, read_pos)
        self.assertGreater(dispose_pos, reader_pos, "Response must be read BEFORE Dispose()")
        self.assertRegex(
            err_fn,
            r"(?s)try\s*\{\s*\$stream\s*=\s*\$response\.GetResponseStream\(\).*?\$reader\.ReadToEnd\(\).*?\}\s*finally\s*\{\s*\$reader\.Dispose\(\)\s*\}\s*\}\s*\}\s*catch\s*\{\s*\}",
            "Evgenium.ps1 Read-HttpErrorDetail must guard GetResponseStream()/ReadToEnd() with try/catch while preserving finally Dispose()",
        )

        enroll_fn = _extract_ps_function(ps1, "Enroll")
        self.assertIn("Read-HttpErrorDetail $_.Exception", enroll_fn)
        self.assertIn("Save-BillingCache $State.device $replyBilling", enroll_fn)
        self.assertIn(
            "if ($detail.billing -and (Read-State).device -ceq $State.device) { Save-BillingCache $State.device $detail.billing }",
            enroll_fn,
            "Enroll must guard error billing cache write with (Read-State).device -ceq $State.device",
        )
        self.assertIn("$status -eq 401", enroll_fn)
        self.assertIn("$status -eq 403", enroll_fn)
        for code in (
            "billing_disabled",
            "disabled_by_admin",
            "access_disabled",
            "tariff_expired",
            "suspended_calendar",
            "suspended_unpaid",
            "billing_suspended",
            "request_rejected",
        ):
            self.assertIn(code, enroll_fn, f"Enroll missing 403 error distinction for {code}")
            self.assertIn(code, get_fn, f"Get-BillingStatus missing 403 error distinction for {code}")

        set_tok_fn = _extract_ps_function(ps1, "Set-Token")
        self.assertIn("if ($tokenChanged) { $state=[pscustomobject]@{schema=1;device=([Guid]::NewGuid().ToString('N'));name=$Name;token='';private_key='';profile=$null} }", set_tok_fn)
        self.assertIn("Enroll $state", set_tok_fn)
        self.assertLess(
            set_tok_fn.find("NewGuid"),
            set_tok_fn.find("Enroll $state"),
            "Set-Token must generate unsaved new device before Enroll so failed 403 billing_disabled does not overwrite existing billing cache",
        )

        rename_fn = _extract_ps_function(ps1, "Rename-Device")
        self.assertIn("Enroll $state", rename_fn, "Rename-Device must delegate to Enroll for 403 error differentiation")

    def test_desktop_ps1_cache_only_snapshot_and_nonblocking_mta_refresh(self) -> None:
        dps1 = (WIN_DIR / "Desktop.ps1").read_text(encoding="utf-8-sig")

        snap_fn = _extract_ps_function(dps1, "Snapshot-Desktop")
        self.assertIn("Get-CachedBilling $state", snap_fn)
        self.assertIn("billing=$billing", snap_fn)
        for forbidden in ("/api/billing", "Get-EvgSessionCsrf", "Invoke-EvgApiJson", "Request-BillingStatus", "Get-BillingStatus"):
            self.assertNotIn(forbidden, snap_fn, f"Snapshot-Desktop must be cache-only, found {forbidden}")

        gui_fn = _extract_ps_function(dps1, "Show-Gui")
        self.assertIn("@('refresh','running','token-edit','billing-refresh')", gui_fn)
        self.assertIn("[RunspaceFactory]::CreateRunspace()", gui_fn)
        self.assertIn("[Threading.ApartmentState]::MTA", gui_fn)
        self.assertIn("$ps.BeginInvoke()", gui_fn)
        self.assertIn("$job.Ps.EndInvoke($job.Handle)", gui_fn)
        self.assertIn("$billingPollTimer", gui_fn)
        self.assertIn("FromMilliseconds(150)", gui_fn)
        self.assertIn("Save-BillingCache", gui_fn)
        self.assertIn("$job.Runspace.Dispose()", gui_fn)
        self.assertIn("$billingState.Job.Runspace.Dispose()", gui_fn)
        self.assertIn("@('token-save','rename','toggle')", gui_fn)
        self.assertIn("$window.Visible", gui_fn)
        self.assertIn("$openEvent.WaitOne(0)", gui_fn)
        # Background worker script must pass $null for onWait so RequestJson uses its synchronous branch
        self.assertIn(",$null)", gui_fn)
        self.assertNotIn("Get-EvgPump", gui_fn)

    def test_desktop_ps1_ui_selftest_covers_missing_and_billing_states(self) -> None:
        dps1 = (WIN_DIR / "Desktop.ps1").read_text(encoding="utf-8-sig")
        test_fn = _extract_ps_function(dps1, "Test-Desktop")
        for status in ("grace_unpaid", "disabled_by_admin", "active_infinite"):
            self.assertIn(status, test_fn, f"Test-Desktop missing {status} fixture")
        self.assertIn("Текущий месяц не оплачен", test_fn)
        self.assertIn("860,580", test_fn)
        self.assertIn("1040,740", test_fn)
        self.assertIn("$sample.Remove('billing')", test_fn)
        self.assertIn("$window.ValidateLayout(1)", test_fn)

    def test_desktop_cs_safe_defaults_navigate_reset_and_layout_invariants(self) -> None:
        dcs = (WIN_DIR / "Desktop.cs").read_text(encoding="utf-8-sig")

        # Navigate() resets every new billing field to null
        nav_m = re.search(r"public void Navigate\(int index\)\{(.*?)\n }", dcs, re.S)
        self.assertIsNotNone(nav_m)
        nav_body = nav_m.group(1)
        for field in (
            "billingAlertBorder",
            "billingCardBorder",
            "billingAlertTitle",
            "billingAlertDetail",
            "billingTariff",
            "billingRemaining",
            "billingDates",
            "billingMonth",
            "billingWeekdays",
            "billingCalendar",
            "billingLegend",
            "billingRefresh",
        ):
            self.assertIn(f"{field}=null;", nav_body, f"Navigate() must reset {field} to null")
        self.assertIn("ShowElement(billingWeekdays,hasBilling);", dcs)
        self.assertIn("ShowElement(billingLegend,hasBilling);", dcs)

        # Safe defaults when billing is missing/null
        self.assertIn("bool hasBilling=billing.Count>0;", dcs)
        self.assertIn('BoolOr(billing,"access_enabled",true)', dcs)
        self.assertIn('BoolOr(billing,"vpn_allowed",true)', dcs)
        self.assertIn('BoolOr(billing,"unpaid_notice",false)', dcs)
        self.assertIn("toggle.IsEnabled=active||BoolOf(engine,\"protected\")||!hasBilling||vpnAllowed;", dcs)

        # Banners & calendar UI
        self.assertIn("Текущий месяц не оплачен", dcs)
        self.assertIn("Доступ к VPN отключён администратором", dcs)
        self.assertIn("Доступ приостановлен по тарифу", dcs)
        self.assertNotIn("period expired", dcs)
        self.assertIn("Льготный период оплаты завершился. Обратитесь к администратору для продления.", dcs)
        self.assertIn("Текущий день неактивен в календаре тарифа. Обратитесь к администратору для продления.", dcs)
        self.assertIn("Тариф и календарь", dcs)
        self.assertIn(r"\u221E", dcs)
        self.assertIn("Обновить статус", dcs)
        self.assertIn('Send("billing-refresh",null)', dcs)
        self.assertIn("Actions(billingRefresh)", dcs)

        # UniformGrid 7-col layout with <= 36px tiles
        self.assertIn("new UniformGrid{Columns=7", dcs)
        tile_sizes = re.findall(r"new Border\{Width=(\d+),Height=(\d+)", dcs)
        self.assertTrue(tile_sizes, "Expected fixed-size UniformGrid Border tiles in Desktop.cs")
        for w, h in tile_sizes:
            self.assertLessEqual(int(w), 36)
            self.assertLessEqual(int(h), 36)

    def test_sm1_billing_schema_parity(self) -> None:
        dps1 = (WIN_DIR / "Desktop.ps1").read_text(encoding="utf-8-sig")
        dcs = (WIN_DIR / "Desktop.cs").read_text(encoding="utf-8-sig")
        ps1 = (WIN_DIR / "Evgenium.ps1").read_text(encoding="utf-8-sig")

        self.assertIn("'/api/billing'", ps1)
        self.assertIn("'/api/billing'", dps1)

        # Verify all SCOPE.md § 4 billing schema fields are exercised across Desktop.ps1 / Desktop.cs
        scope_fields = (
            "schema",
            "timezone",
            "today",
            "tariff",
            "tariff_label",
            "access_enabled",
            "vpn_allowed",
            "status",
            "in_grace",
            "unpaid_notice",
            "unpaid_text",
            "remaining_days",
            "paid_until",
            "grace_until",
            "next_payment_date",
            "calendar",
            "year",
            "month",
            "days",
        )
        for field in scope_fields:
            self.assertIn(field, dps1, f"Test-Desktop fixture missing SCOPE §4 field {field!r}")
        for ui_field in (
            "today",
            "tariff",
            "tariff_label",
            "access_enabled",
            "vpn_allowed",
            "status",
            "unpaid_notice",
            "unpaid_text",
            "remaining_days",
            "paid_until",
            "grace_until",
            "next_payment_date",
            "calendar",
            "year",
            "month",
            "days",
        ):
            self.assertIn(f'"{ui_field}"', dcs, f"Desktop.cs missing SCOPE §4 field {ui_field!r}")

    def test_get_new_closure_blocks_have_no_script_scope_refs_and_start_refresh_guarded(self) -> None:
        total_closures = 0
        for fname in ("Evgenium.ps1", "Desktop.ps1"):
            text = (WIN_DIR / fname).read_text(encoding="utf-8-sig")
            blocks = _extract_get_new_closure_blocks(text)
            total_closures += len(blocks)
            self.assertGreater(len(blocks), 0, f"Expected .GetNewClosure() blocks in {fname}")
            for block in blocks:
                refs = re.findall(r"\$script:[A-Za-z0-9_]+", block)
                self.assertEqual(refs, [], f"{fname} .GetNewClosure() block must not reference $script:*: {refs}")
        self.assertGreaterEqual(total_closures, 5)

        dps1 = (WIN_DIR / "Desktop.ps1").read_text(encoding="utf-8-sig")
        gui_fn = _extract_ps_function(dps1, "Show-Gui")
        api_cap_pos = gui_fn.find("$apiUrl=[string]$script:Api")
        start_pos = gui_fn.find("$startBillingRefresh={")
        self.assertGreater(api_cap_pos, 0, "Show-Gui must capture $apiUrl=[string]$script:Api")
        self.assertGreater(start_pos, api_cap_pos, "$apiUrl must be captured BEFORE $startBillingRefresh closure")
        self.assertRegex(
            gui_fn[start_pos:],
            r"(?s)\$startBillingRefresh=\{\s*param\([^\)]*\).*?try\{.*?Read-State.*?Unseal \$state\.token.*?\[RunspaceFactory\]::CreateRunspace\(\).*?BeginInvoke\(\).*?\}catch\{.*?if\(\$Manual -and !\$window\.IsDisposed\)\{\$window\.SetError\(\$_\.Exception\.Message\)\}\s*\}",
            "$startBillingRefresh must wrap Read-State, Unseal, and Runspace setup in try/catch",
        )

    def test_desktop_ps1_worker_403_differentiation_and_stream_read_guard(self) -> None:
        dps1 = (WIN_DIR / "Desktop.ps1").read_text(encoding="utf-8-sig")
        gui_fn = _extract_ps_function(dps1, "Show-Gui")

        worker_m = re.search(r"\$billingWorkerScript=@'(.*?)'@", gui_fn, re.S)
        self.assertIsNotNone(worker_m)
        worker = worker_m.group(1)

        self.assertRegex(
            worker,
            r"(?s)try\{\s*\$stream=\$response\.GetResponseStream\(\).*?\$reader\.ReadToEnd\(\).*?\}finally\{\s*\$reader\.Dispose\(\)\s*\}\s*\}\s*\}catch\{\}",
            "Desktop.ps1 Read-HttpErrorDetail must guard GetResponseStream()/ReadToEnd() with try/catch while preserving finally Dispose()",
        )
        self.assertIn("$detail.status -eq 403", worker)
        for code in (
            "billing_disabled",
            "disabled_by_admin",
            "access_disabled",
            "tariff_expired",
            "suspended_calendar",
            "suspended_unpaid",
            "billing_suspended",
            "request_rejected",
        ):
            self.assertIn(code, worker, f"$billingWorkerScript missing 403 error distinction for {code}")

    def test_optional_powershell_syntax_if_installed(self) -> None:
        pwsh = shutil.which("pwsh")
        if not pwsh:
            self.skipTest("pwsh not installed on host")
        cmd = (
            "foreach($f in @('Evgenium.ps1','Desktop.ps1')){"
            "$t=$null;$e=$null;"
            "$null=[Management.Automation.Language.Parser]::ParseFile($f,[ref]$t,[ref]$e);"
            "if($e.Count){throw ($e|Out-String)}}"
        )
        proc = subprocess.run([pwsh, "-NoProfile", "-Command", cmd], cwd=str(WIN_DIR), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
