"""F5: Server Portal, Panel & WireGuard Backend Updates (M2) — Tier 1 & Tier 2 E2E tests."""
from __future__ import annotations

import base64
import importlib.util
import sys
import unittest
from pathlib import Path

_E2E = str(Path(__file__).resolve().parent)
if _E2E not in sys.path:
    sys.path.insert(0, _E2E)

from harness import REPO_ROOT
from harness.tags import feature, tier


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


class TestF05PortalBackend(unittest.TestCase):
    # ---- Tier 1: Happy-Path Feature Coverage ----

    @tier(1)
    @feature("F5")
    def test_t1_connect_portal_rebranded_to_evgeniumvpn_and_no_stale_links(self) -> None:
        html = (REPO_ROOT / "server/connect/templates/index.html").read_text(encoding="utf-8")
        self.assertIn("EvgeniumVPN", html, "[AWAITING M2] server/connect/templates/index.html not rebranded to EvgeniumVPN")
        self.assertNotIn("Evgenium Network", html, "[AWAITING M2] Stale 'Evgenium Network' string in connect portal")
        self.assertNotIn("windows-v0.2.5", html, "[AWAITING M2] Stale windows-v0.2.5 link in connect portal")
        self.assertNotIn("Версия 0.2.3", html, "[AWAITING M2] Stale 0.2.3 version text in connect portal")

    @tier(1)
    @feature("F5")
    def test_t1_panel_rebranded_to_evgeniumvpn_and_totp_issuer_updated(self) -> None:
        html = (REPO_ROOT / "server/panel/templates/index.html").read_text(encoding="utf-8")
        panel_app = (REPO_ROOT / "server/panel/app.py").read_text(encoding="utf-8")
        self.assertIn("EvgeniumVPN", html, "[AWAITING M2] server/panel/templates/index.html not rebranded to EvgeniumVPN")
        self.assertNotIn("Evgenium Network", html, "[AWAITING M2] Stale 'Evgenium Network' in panel UI")
        self.assertIn("EvgeniumVPN", panel_app, "[AWAITING M2] panel TOTP issuer/title should use EvgeniumVPN")

    @tier(1)
    @feature("F5")
    def test_t1_connect_js_preserves_evg_conf_and_api_contract(self) -> None:
        js = (REPO_ROOT / "server/connect/static/connect.js").read_text(encoding="utf-8")
        self.assertIn("EVG-", js)
        self.assertIn("/api/session", js)
        self.assertIn("/api/enroll", js)
        self.assertIn("X-CSRF-Token", js)

    @tier(1)
    @feature("F5")
    def test_t1_connect_windows_reports_validates_clean_payload(self) -> None:
        wr = _load_module("evg_e2e_win_reports", "server/connect/windows_reports.py")
        payload = {
            "schema": 2,
            "event": "support_bundle",
            "system": "windows",
            "report_id": "a" * 32,
            "manager": "0.3.0",
            "time": 1733730000,
            "os_build": 26100,
            "network_status": "ok",
            "local": {
                "applications": {
                    "photoshop_installed": False,
                    "photoshop_running": False,
                    "photoshop_profile": False,
                    "telegram_installed": False,
                    "telegram_running": False,
                    "onedrive_configured": False,
                    "onedrive_running": False,
                }
            },
            "counters": {"tcp_sent": 100, "tcp_received": 200, "tcp_retransmitted": 1},
            "adapters": [],
            "checks": {
                "routes": [{"id": "ru-wg", "good": True, "download_mbps": 45.2, "rtt_ms": 22, "losses": 0}],
                "transfers": [],
                "packets": {},
                "services": [],
            },
        }
        cleaned = wr.clean_windows(payload)
        self.assertEqual(cleaned["manager"], "0.3.0")
        self.assertEqual(cleaned["checks"]["routes"][0]["id"], "ru-wg")

    @tier(1)
    @feature("F5")
    def test_t1_wireguard_backend_allocates_sequential_addresses(self) -> None:
        wg = _load_module("evg_e2e_wg_backend", "server/wireguard_backend.py")
        addr1 = wg.allocate_address({})
        self.assertEqual(addr1, "10.78.0.2/32")
        data = {"acc1": {"devices": {"d1": {"type": "wireguard", "address": "10.78.0.2/32"}}}}
        addr2 = wg.allocate_address(data)
        self.assertEqual(addr2, "10.78.0.3/32")

    # ---- Tier 2: Boundary, Corner & Negative Cases ----

    @tier(2)
    @feature("F5")
    def test_t2_wireguard_pool_exhaustion_is_handled_safely(self) -> None:
        wg = _load_module("evg_e2e_wg_exhaust", "server/wireguard_backend.py")
        # Fill 10.78.0.2..254 with disabled/revoked tombstones
        devices = {
            f"d{n}": {"type": "wireguard", "address": f"10.78.0.{n}/32", "disabled": True}
            for n in range(2, 255)
        }
        data = {"acc": {"enabled": False, "deleted": True, "devices": devices}}
        # M2 must either reclaim revoked/deleted tombstones safely or expand subnet, NOT silently fail a live pool!
        try:
            allocated = wg.allocate_address(data)
            self.assertRegex(allocated, r"^10\.78\.\d+\.\d+/32$")
            self.assertNotIn(allocated, {d["address"] for d in devices.values() if not d.get("disabled")})
        except PermissionError as exc:
            self.fail(f"[AWAITING M2] WireGuard /24 pool exhausted on 253 revoked tombstones: {exc}")

    @tier(2)
    @feature("F5")
    def test_t2_wireguard_public_key_rejects_zero_and_malformed_keys(self) -> None:
        wg = _load_module("evg_e2e_wg_key", "server/wireguard_backend.py")
        zero_key = base64.b64encode(bytes(32)).decode()
        for bad in ("", "short", zero_key, "A" * 44, base64.b64encode(bytes(31)).decode()):
            with self.assertRaises(ValueError):
                wg.public_key(bad)

    @tier(2)
    @feature("F5")
    def test_t2_windows_reports_rejects_bad_routes_and_nonfinite_metrics(self) -> None:
        wr = _load_module("evg_e2e_win_reports_neg", "server/connect/windows_reports.py")
        with self.assertRaises(ValueError):
            wr.number(float("nan"))
        with self.assertRaises(ValueError):
            wr.number(-1)
        with self.assertRaises(ValueError):
            wr.clean_windows({"schema": 2, "report_id": "a" * 32, "manager": "0.3.0", "time": 1, "route": "bad-route"})

    @tier(2)
    @feature("F5")
    def test_t2_connect_and_panel_preserve_internal_cookie_names(self) -> None:
        connect_app = (REPO_ROOT / "server/connect/app.py").read_text(encoding="utf-8")
        panel_app = (REPO_ROOT / "server/panel/app.py").read_text(encoding="utf-8")
        self.assertIn("__Host-evg_connect", connect_app)
        self.assertIn("evg_panel_session", panel_app)

    @tier(2)
    @feature("F5")
    def test_t2_connect_template_has_no_insecure_http_external_assets(self) -> None:
        for tpl in ("server/connect/templates/index.html", "server/panel/templates/index.html"):
            txt = (REPO_ROOT / tpl).read_text(encoding="utf-8")
            self.assertNotRegex(txt, r'src="http://', f"Insecure script src in {tpl}")
            self.assertNotRegex(txt, r'href="http://', f"Insecure link href in {tpl}")
