"""Qt6 QML offscreen driver and real evgenium_gui.py HTTP bridge harness."""
from __future__ import annotations

import http.server
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from harness import REPO_ROOT


def find_qml6() -> str | None:
    return (
        shutil.which("qml6")
        or shutil.which("qml-qt6")
        or ("/usr/lib/qt6/bin/qml" if Path("/usr/lib/qt6/bin/qml").is_file() else None)
    )


def find_qmllint() -> str | None:
    for candidate in ("/usr/lib/qt6/bin/qmllint", "/usr/bin/qmllint", shutil.which("qmllint")):
        if candidate and Path(candidate).is_file():
            return str(candidate)
    return None


def run_qml_offscreen(
    checks_js: str,
    *,
    action_reply: dict[str, Any] | None = None,
    state_reply: dict[str, Any] | None = None,
    timeout: int = 8,
) -> tuple[subprocess.CompletedProcess[str], list[tuple[str, str, dict[str, Any]]]]:
    """Run src/evgenium_gui.qml under real qml6 offscreen against a local HTTP server."""
    qml_bin = find_qml6()
    if not qml_bin:
        raise RuntimeError("qml6 runtime not found")

    recorded: list[tuple[str, str, dict[str, Any]]] = []
    default_state = state_reply or {
        "ok": True,
        "state": {
            "connecting": False,
            "active": False,
            "guard": False,
            "manager_version": "0.7.0",
            "tunnel": {"has_token": True, "running": False, "routes": {"order": [], "choices": []}},
            "policy": {"apps": [], "domains": [], "ports": [], "dns": []},
        },
    }
    default_action = action_reply or {"ok": True, "output": "Обновление завершено"}

    class _Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, _fmt: str, *_args: object) -> None:
            return

        def _send(self, code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            try:
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self) -> None:
            recorded.append(("GET", self.path, {}))
            if self.path == "/api/running":
                self._send(200, {"ok": True, "running": {"applications": []}})
            else:
                self._send(200, default_state)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(length) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8") or "{}")
            recorded.append(("POST", self.path, body))
            status = 200 if default_action.get("ok", True) else 500
            self._send(status, default_action)

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    qml_text = (REPO_ROOT / "src/evgenium_gui.qml").read_text(encoding="utf-8")
    idx = qml_text.rfind("}")
    patched = qml_text[:idx] + "\n" + checks_js + "\n" + qml_text[idx:]

    try:
        with tempfile.TemporaryDirectory(prefix="evg_qml_") as td:
            qml_path = Path(td) / "e2e_test.qml"
            qml_path.write_text(patched, encoding="utf-8")
            env = {
                **os.environ,
                "QT_QPA_PLATFORM": "offscreen",
                "QT_QUICK_BACKEND": "software",
                "QML_DISABLE_DISK_CACHE": "1",
                "QT_FORCE_STDERR_LOGGING": "1",
            }
            cp = subprocess.run(
                [qml_bin, str(qml_path), "--", str(server.server_port), "e2e-token"],
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return cp, recorded
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1)


def load_gui_module():
    spec = importlib.util.spec_from_file_location("evgenium_gui_e2e", REPO_ROOT / "src/evgenium_gui.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def start_gui_bridge_with_stub_vpn(stub_vpn_script: str, token: str = "e2e-bridge-token"):
    """Launch real src/evgenium_gui.py ApiServer wired to a temporary vpn executable stub."""
    mod = load_gui_module()
    td = tempfile.TemporaryDirectory(prefix="evg_gui_bridge_")
    stub = Path(td.name) / "vpn"
    stub.write_text(stub_vpn_script, encoding="utf-8")
    stub.chmod(0o755)

    orig_vpn = mod.VPN
    mod.VPN = str(stub)
    srv = mod.ApiServer(("127.0.0.1", 0), mod.Handler, token)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()

    def cleanup() -> None:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=1)
        mod.VPN = orig_vpn
        td.cleanup()

    return mod, srv, cleanup
