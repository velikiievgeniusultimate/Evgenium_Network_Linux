"""F7: Linux Update Channel Selector & Hardened Self-Update (M3, R4) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT
from harness.manifest_validators import ManifestValidationError, validate_linux_manifest
from harness.qml_driver import run_qml_offscreen, start_gui_bridge_with_stub_vpn
from harness.sandbox import build_synthetic_release_tarball, run_vpnctl_sandbox
from harness.tags import feature, tier


def _extract_balanced(text: str, open_idx: int, open_ch: str, close_ch: str) -> str | None:
    """Return substring from open_idx through matching close_ch (inclusive), respecting JS strings."""
    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != open_ch:
        return None
    depth = 0
    i = open_idx
    n = len(text)
    quote: str | None = None
    while i < n:
        ch = text[i]
        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        else:
            if ch in ("'", '"', "`"):
                quote = ch
            elif ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return text[open_idx : i + 1]
        i += 1
    return None


def _has_qml_update_output_wiring(qml_code: str) -> bool:
    for m in re.finditer(r"\baction\s*\(", qml_code):
        call_str = _extract_balanced(qml_code, m.end() - 1, "(", ")")
        if not call_str:
            continue
        if not re.search(r"""action\s*:\s*["']update["']""", call_str):
            continue
        m_cb = re.search(r"""function\s*\(\s*(\w+)\s*\)\s*\{""", call_str)
        if not m_cb:
            continue
        cb_body = _extract_balanced(call_str, m_cb.end() - 1, "{", "}")
        if cb_body and re.search(rf"""\b{re.escape(m_cb.group(1))}\.output\b""", cb_body):
            return True

    m_fn = re.search(r"""function\s+action\s*\([^)]*\)\s*\{""", qml_code)
    if m_fn:
        fn_body = _extract_balanced(qml_code, m_fn.end() - 1, "{", "}")
        if fn_body and re.search(r"""payload\.action\s*===\s*["']update["'][\s\S]*?\.output\b""", fn_body):
            return True
    return False


class TestF07LinuxUpdateChannels(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F7")
    def test_t1_update_manifests_stable_experimental_testing_exist_and_valid(self) -> None:
        stable_p = REPO_ROOT / "update/stable.json"
        exp_p = REPO_ROOT / "update/experimental.json"
        test_p = REPO_ROOT / "update/testing.json"
        self.assertTrue(stable_p.is_file())
        self.assertTrue(exp_p.is_file(), "[AWAITING M3] Missing update/experimental.json")
        self.assertTrue(test_p.is_file())

        stable = json.loads(stable_p.read_text(encoding="utf-8"))
        exp = json.loads(exp_p.read_text(encoding="utf-8"))
        testing = json.loads(test_p.read_text(encoding="utf-8"))
        try:
            validate_linux_manifest(stable, require_released_at=True)
            validate_linux_manifest(exp, require_released_at=True)
        except ManifestValidationError as exc:
            self.fail(f"[AWAITING M3] Linux channel manifest schema invalid: {exc}")
        self.assertEqual(exp["channel"], "experimental")
        self.assertEqual(testing["version"], exp["version"])
        self.assertEqual(testing["sha256"], exp["sha256"])

    @tier(1)
    @feature("F7")
    def test_t1_cli_vpn_update_supports_channel_stable_and_experimental(self) -> None:
        import subprocess
        cp = subprocess.run(
            ["python3", str(REPO_ROOT / "src/vpnctl.py"), "update", "--help"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(cp.returncode, 0, cp.stderr)
        self.assertIn("--channel", cp.stdout, "[AWAITING M3] `vpn update` lacks --channel flag")
        self.assertIn("stable", cp.stdout)
        self.assertIn("experimental", cp.stdout)

    @tier(1)
    @feature("F7")
    def test_t1_qml_gui_has_channel_selector_and_displays_update_output(self) -> None:
        qml_txt = (REPO_ROOT / "src/evgenium_gui.qml").read_text(encoding="utf-8")
        qml_code = re.sub(
            r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|//[^\n]*|/\*.*?\*/',
            lambda m: m.group(1) if m.group(1) is not None else " ",
            qml_txt,
            flags=re.S,
        )
        self.assertRegex(qml_code, r"""["']stable["']""", "[AWAITING M3] src/evgenium_gui.qml lacks 'stable' channel literal")
        self.assertRegex(qml_code, r"""["']experimental["']""", "[AWAITING M3] src/evgenium_gui.qml lacks 'experimental' channel literal")
        self.assertRegex(
            qml_code,
            r"""\{[^{}]*action\s*:\s*["']update["'][^{}]*channel\s*:|\{[^{}]*channel\s*:[^{}]*action\s*:\s*["']update["'][^{}]*\}""",
            "[AWAITING M3] src/evgenium_gui.qml update action does not pass channel",
        )
        self.assertTrue(
            _has_qml_update_output_wiring(qml_code),
            "[AWAITING M3] src/evgenium_gui.qml does not surface update reply.output",
        )

        # Verify in offscreen qml6 item tree that UI channel controls trigger experimental update and render output
        cp, recorded = run_qml_offscreen(
            """
            function _walkItems(node, fn, seen) {
                if (!node) return
                if (!seen) seen = []
                if (seen.indexOf(node) !== -1) return
                seen.push(node)
                fn(node)
                var ch = node.children || []
                for (var i = 0; i < ch.length; i++) _walkItems(ch[i], fn, seen)
                if (node.contentItem && node.contentItem !== node) _walkItems(node.contentItem, fn, seen)
                if (node.header && node.header !== node) _walkItems(node.header, fn, seen)
                if (node.footer && node.footer !== node) _walkItems(node.footer, fn, seen)
            }
            function _textMatchesExp(s) {
                var low = String(s || "").toLowerCase()
                return low.indexOf("experimental") !== -1 || low.indexOf("экспериментальн") !== -1
            }
            function _isConfirmUpdateLabel(s) {
                var low = String(s || "").toLowerCase()
                if (low.indexOf("список") !== -1 || low.indexOf("отмен") !== -1 || low.indexOf("закры") !== -1 || low.indexOf("cancel") !== -1) return false
                return low.indexOf("проверить обновления") !== -1
                    || low.indexOf("обновить") !== -1
                    || low.indexOf("установить") !== -1
                    || low.indexOf("подтверд") !== -1
                    || low.indexOf("примен") !== -1
                    || low.indexOf("продолж") !== -1
                    || low === "ok" || low === "ок"
                    || low === "update" || low === "install"
            }
            function _scanRoots(roots) {
                var selectedChannel = false
                var selectedDirectBtn = false
                var exactUpdateBtn = null
                var fallbackUpdateBtn = null
                var confirmBtn = null
                var seen = []
                for (var r = 0; r < roots.length; r++) {
                    _walkItems(roots[r], function(item) {
                        if (item.visible === false) return
                        if (item.model !== undefined && item.count !== undefined && item.currentIndex !== undefined) {
                            for (var j = 0; j < item.count; j++) {
                                var entry = item.textAt ? item.textAt(j) : (item.model[j] ? (item.model[j].label || item.model[j].id || item.model[j]) : "")
                                if (_textMatchesExp(entry)) {
                                    item.currentIndex = j
                                    if (item.activated) item.activated(j)
                                    selectedChannel = true
                                }
                            }
                        }
                        var label = String(item.label || item.text || "")
                        if (!selectedChannel && _textMatchesExp(label) && item.clicked) {
                            if (item.checked !== undefined) {
                                item.checked = true
                                if (item.toggled) item.toggled()
                            } else {
                                selectedDirectBtn = true
                            }
                            item.clicked()
                            selectedChannel = true
                        }
                        if (item.clicked && label.indexOf("список") === -1) {
                            if (label.indexOf("Проверить обновления") !== -1) {
                                if (!exactUpdateBtn) exactUpdateBtn = item
                            } else if (!fallbackUpdateBtn && label.indexOf("Обновить") !== -1) {
                                fallbackUpdateBtn = item
                            }
                        }
                        if (item.clicked && !_textMatchesExp(label) && _isConfirmUpdateLabel(label)) {
                            if (!confirmBtn) confirmBtn = item
                        }
                    }, seen)
                }
                return {
                    selectedChannel: selectedChannel,
                    selectedDirectBtn: selectedDirectBtn,
                    updateBtn: exactUpdateBtn || fallbackUpdateBtn,
                    confirmBtn: confirmBtn
                }
            }
            function _overlayRoot() {
                return root.C.Overlay.overlay || (root.contentItem ? root.contentItem.C.Overlay.overlay : null)
            }
            function _triggerChannelAndUpdate() {
                var res = _scanRoots([root.contentItem, _overlayRoot()])
                if (res.selectedChannel) {
                    if (res.updateBtn && !root.busy && !res.selectedDirectBtn) {
                        res.updateBtn.clicked()
                    }
                    verifyTimer.start()
                    return
                }
                if (!res.updateBtn) {
                    console.error("[AWAITING M3] No channel selector control found in rendered QML tree")
                    Qt.exit(2)
                    return
                }
                res.updateBtn.clicked()
                dialogTimer.start()
            }
            function _hasRenderedText(needle) {
                var found = false
                var keys = ["errorText", "updateStatusText", "updateOutput", "statusText", "updateStatus", "statusMessage"]
                for (var k = 0; k < keys.length; k++) {
                    if (String(root[keys[k]] || "").indexOf(needle) !== -1) found = true
                }
                var roots = [root.contentItem, _overlayRoot()]
                var seen = []
                for (var r = 0; r < roots.length; r++) {
                    _walkItems(roots[r], function(item) {
                        if (item.text !== undefined && String(item.text).indexOf(needle) !== -1) found = true
                    }, seen)
                }
                return found
            }
            Timer {
                id: dialogTimer
                interval: 150; running: false; repeat: false
                onTriggered: {
                    var overlay = _overlayRoot()
                    var overlayRes = _scanRoots([overlay])
                    var foundSel = overlayRes.selectedChannel
                    var directBtn = overlayRes.selectedDirectBtn
                    if (!foundSel) {
                        var rootRes = _scanRoots([root.contentItem])
                        foundSel = rootRes.selectedChannel
                        directBtn = rootRes.selectedDirectBtn
                    }
                    if (!foundSel) {
                        console.error("[AWAITING M3] No channel selector control found in rendered QML tree")
                        Qt.exit(2)
                        return
                    }
                    if (!directBtn && !root.busy && overlayRes.confirmBtn) {
                        overlayRes.confirmBtn.clicked()
                    }
                    verifyTimer.start()
                }
            }
            Timer {
                id: verifyTimer
                interval: 500; running: false; repeat: false
                onTriggered: {
                    if (root.busy) { console.error("still busy"); Qt.exit(1); return }
                    if (!_hasRenderedText("E2E_UPDATE_VISIBLE_STATUS")) {
                        console.error("[AWAITING M3] E2E_UPDATE_VISIBLE_STATUS not rendered in QML UI")
                        Qt.exit(3)
                        return
                    }
                    Qt.exit(0)
                }
            }
            Timer {
                interval: 120; running: true; repeat: false
                onTriggered: { _triggerChannelAndUpdate() }
            }
            """,
            action_reply={"ok": True, "output": "E2E_UPDATE_VISIBLE_STATUS"},
        )
        self.assertEqual(cp.returncode, 0, f"[AWAITING M3] QML offscreen check failed: {cp.stdout}\n{cp.stderr}")
        posts = [b for m, p, b in recorded if m == "POST" and p == "/api/action"]
        self.assertTrue(
            any(p.get("action") == "update" and p.get("channel") == "experimental" for p in posts),
            f"[AWAITING M3] QML UI did not post action=update channel=experimental: {posts}",
        )

    @tier(1)
    @feature("F7")
    def test_t1_bwrap_sandbox_upgrade_from_066_preserves_identity(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_f07_upg_") as td:
            tar_070, sha_070 = build_synthetic_release_tarball(Path(td), "0.7.0")
            manifest = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz",
                "sha256": sha_070,
                "min_updater_version": "0.2.0",
                "xray_version": "26.7.28",
            }
            res = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_070),
                    },
                },
                commands=[
                    {"argv": ["/usr/local/bin/vpn", "update"]},
                    {"argv": ["/usr/local/bin/vpn", "version"]},
                ],
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            r0, r1 = res.extra["results"]
            self.assertEqual(r0["returncode"], 0, r0["stderr"] + r0["stdout"])
            self.assertEqual(r1["returncode"], 0, r1["stderr"])
            self.assertIn("0.7.0", r1["stdout"])
            self.assertEqual(res.extra["identity"]["token"], "EVN1-" + "A" * 43)
            self.assertEqual(res.extra["identity"]["device"], "e2e-fixture-device")

    @tier(1)
    @feature("F7")
    def test_t1_gui_bridge_forwards_channel_to_vpn_ui_action(self) -> None:
        stub = (
            "#!/usr/bin/env python3\n"
            "import base64, json, sys, urllib.parse\n"
            "raw = base64.b64decode(sys.stdin.read().strip(), altchars=b'-_').decode()\n"
            "data = json.loads(urllib.parse.unquote(raw))\n"
            "print('CHANNEL=' + str(data.get('channel')))\n"
        )
        _mod, srv, cleanup = start_gui_bridge_with_stub_vpn(stub, token="f7-tok")
        try:
            import http.client
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
            conn.request(
                "POST",
                "/api/action",
                body=json.dumps({"action": "update", "channel": "experimental"}).encode(),
                headers={"Content-Type": "application/json", "X-Evgenium-Token": "f7-tok"},
            )
            resp = conn.getresponse()
            payload = json.loads(resp.read().decode())
            conn.close()
            self.assertEqual(resp.status, 200)
            self.assertEqual(payload["output"], "CHANNEL=experimental")
        finally:
            cleanup()

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F7")
    def test_t2_http_get_rejects_untrusted_https_origin(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_f07_orig_") as td:
            tar_070, sha_070 = build_synthetic_release_tarball(Path(td), "0.7.0")
            # Manifest points to an untrusted host evil.example instead of GitHub allowlist
            manifest = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://evil.example:{PORT}/vpn-manager-0.7.0.tar.gz",
                "sha256": sha_070,
            }
            # Run using repo src/vpnctl.py packaged into tarball to verify M3 http_get origin allowlist
            tar_src, _ = build_synthetic_release_tarball(Path(td), "0.6.99")
            res = run_vpnctl_sandbox(
                initial_tarball=tar_src,
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest),
                    },
                    "/vpn-manager-0.7.0.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_070),
                    },
                },
                commands=[{"argv": ["/usr/local/bin/vpn", "update"]}],
            )
            r0 = res.extra["results"][0]
            self.assertNotEqual(
                r0["returncode"],
                0,
                "[AWAITING M3] http_get accepted untrusted HTTPS host evil.example instead of enforcing GitHub origin allowlist",
            )

    @tier(2)
    @feature("F7")
    def test_t2_updater_prevents_version_downgrade(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_f07_down_") as td:
            tar_070, _ = build_synthetic_release_tarball(Path(td), "0.7.0")
            tar_066 = REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz"
            sha_066 = hashlib.sha256(tar_066.read_bytes()).hexdigest()
            manifest = {
                "schema": 1,
                "channel": "stable",
                "version": "0.6.6",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.6.6.tar.gz",
                "sha256": sha_066,
            }
            res = run_vpnctl_sandbox(
                initial_tarball=tar_070,
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.6.6.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_066),
                    },
                },
                commands=[
                    {"argv": ["/usr/local/bin/vpn", "update"]},
                    {"argv": ["/usr/local/bin/vpn", "version"]},
                ],
            )
            r0, r1 = res.extra["results"]
            self.assertIn(
                "0.7.0",
                r1["stdout"],
                f"[AWAITING M3] Updater downgraded 0.7.0 -> 0.6.6! update rc={r0['returncode']} stdout={r0['stdout']!r}",
            )

    @tier(2)
    @feature("F7")
    def test_t2_updater_rejects_sha256_mismatch(self) -> None:
        with tempfile.TemporaryDirectory(prefix="evg_f07_sha_") as td:
            tar_070, _ = build_synthetic_release_tarball(Path(td), "0.7.0")
            manifest = {
                "schema": 1,
                "channel": "stable",
                "version": "0.7.0",
                "url": "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz",
                "sha256": "0" * 64,
            }
            res = run_vpnctl_sandbox(
                initial_tarball=REPO_ROOT / "dist/vpn-manager-0.6.6.tar.gz",
                routes={
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json": {
                        "status": 200,
                        "ctype": "application/json",
                        "body": json.dumps(manifest),
                    },
                    "/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz": {
                        "status": 200,
                        "ctype": "application/octet-stream",
                        "file_path": str(tar_070),
                    },
                },
                commands=[{"argv": ["/usr/local/bin/vpn", "update"]}],
            )
            self.assertNotEqual(res.extra["results"][0]["returncode"], 0)
            self.assertTrue(res.extra["current_target"].endswith("/0.6.6"))

    @tier(2)
    @feature("F7")
    def test_t2_cli_rejects_unknown_update_channel(self) -> None:
        import subprocess
        cp = subprocess.run(
            ["python3", str(REPO_ROOT / "src/vpnctl.py"), "update", "--channel", "bogus"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertNotEqual(cp.returncode, 0)

    @tier(2)
    @feature("F7")
    def test_t2_qml_surfaces_update_error_and_clears_busy(self) -> None:
        cp, _recorded = run_qml_offscreen(
            """
            Timer {
                interval: 150; running: true
                onTriggered: { root.action({action: "update"}) }
            }
            Timer {
                interval: 550; running: true
                onTriggered: {
                    if (root.busy || root.errorText !== "update failed test") {
                        console.error("Error not surfaced:", root.busy, root.errorText)
                        Qt.exit(1); return
                    }
                    Qt.exit(0)
                }
            }
            """,
            action_reply={"ok": False, "error": "update failed test"},
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
