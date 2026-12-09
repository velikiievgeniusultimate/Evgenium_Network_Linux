import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

ROOT=Path(__file__).parents[1]
QML=shutil.which('qml6') or shutil.which('qml-qt6') or ('/usr/lib/qt6/bin/qml' if Path('/usr/lib/qt6/bin/qml').is_file() else None)

@unittest.skipUnless(QML, 'Qt QML runtime not installed')
class QmlStateTests(unittest.TestCase):
    def exercise(self, checks, shorten_watchdog=False, start_action=True):
        class Handler(http.server.BaseHTTPRequestHandler):
            posts=0
            def log_message(self,*args):pass
            def reply(self,payload):
                body=json.dumps(payload).encode()
                try:
                    self.send_response(500);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
                except (BrokenPipeError,ConnectionResetError):pass
            def do_GET(self):self.reply({'ok':False,'error':'poll failed'})
            def do_POST(self):
                type(self).posts+=1
                self.rfile.read(int(self.headers.get('Content-Length',0)))
                time.sleep(1)
                self.reply({'ok':False,'error':'expected action failure'})
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        text=(ROOT/'src/evgenium_gui.qml').read_text()
        if start_action:
            text=text.replace('    Component.onCompleted: {\n        refreshState()', '    Component.onCompleted: {\n        action({action:"test"})\n        refreshState()')
        if shorten_watchdog:text=text.replace('operation ? 780000 : 12000','operation ? 300 : 12000')
        i=text.rfind('}');text=text[:i]+checks+'\n'+text[i:]
        try:
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'test.qml';p.write_text(text)
                env={**os.environ,'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software','QML_DISABLE_DISK_CACHE':'1','QT_FORCE_STDERR_LOGGING':'1'}
                result=subprocess.run([QML,str(p),'--',str(server.server_port),'test-token'],env=env,capture_output=True,text=True,timeout=6)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertNotIn('Unable to assign [undefined] to bool', result.stderr)
                self.assertEqual(Handler.posts, int(start_action))
        finally:server.shutdown();server.server_close();thread.join(timeout=1)

    def test_connection_button_follows_available_state(self):
        self.exercise('''
    Timer { interval: 100; running: true; onTriggered: {
        function check(expected, label) {
            if (connectionButton.enabledButton !== expected || connectionButton.label !== label)
                throw new Error("Unexpected connection button: " + JSON.stringify(root.state))
        }
        try {
            check(false, "Подключить")
            root.state = {tunnel: {has_token: true}}
            check(true, "Подключить")
            root.state = {guard: true}
            check(true, "Отключить")
            root.state = {tunnel: {running: true}}
            check(true, "Отключить")
            root.busy = true
            check(false, "Отключить")
            Qt.exit(0)
        } catch (error) {
            console.error(error.message)
            Qt.exit(1)
        }
    }}
''', start_action=False)

    def test_failed_polls_do_not_unlock_action_or_erase_action_error(self):
        self.exercise('''
    Timer { interval: 200; running: true; onTriggered: {
        if (!root.busy) { console.error("poll unlocked action"); Qt.exit(1); return }
        root.action({action:"duplicate"})
    }}
    Timer { interval: 1400; running: true; onTriggered: {
        if (root.busy || root.errorText !== "expected action failure") { console.error("missing action failure", root.errorText); Qt.exit(1); return }
        root.refreshState()
    }}
    Timer { interval: 1800; running: true; onTriggered: {
        if (root.errorText !== "expected action failure") { console.error("poll erased action failure"); Qt.exit(1); return }
        Qt.exit(0)
    }}
''')

    def test_missing_action_reply_has_a_ui_deadline(self):
        self.exercise('''
    Timer { interval: 600; running: true; onTriggered: {
        if (root.busy || root.errorText.indexOf("Ответ операции не получен") < 0) { console.error("watchdog failed",root.busy,root.errorText); Qt.exit(1); return }
        Qt.exit(0)
    }}
''',shorten_watchdog=True)

    def test_caption_actions_and_resize_zones(self):
        self.exercise('''
    property bool closeRequested: false
    onClosing: function(event) { root.closeRequested = true; event.accepted = false }
    Timer { interval: 1200; running: true; onTriggered: {
        if (!(root.flags & Qt.FramelessWindowHint) || (root.flags & Qt.WindowMaximizeButtonHint)) {
            console.error("Unexpected native caption flags"); Qt.exit(1); return
        }
        if (minimizeWindow.x + minimizeWindow.width > closeWindow.x || closeWindow.width < 40) {
            console.error("Caption buttons overlap"); Qt.exit(1); return
        }
        root.width = 1200; root.height = 800
        minimizeWindow.clicked()
        if (root.visibility !== Window.Minimized) { console.error("Minimize failed"); Qt.exit(1); return }
        root.showNormal()
        closeWindow.clicked()
        if (!root.closeRequested) { console.error("Close not requested"); Qt.exit(1); return }
        Qt.exit(0)
    }}
''')

    def test_billing_banners_and_calendar_states(self):
        self.exercise('''
    Timer { interval: 100; running: true; onTriggered: {
        try {
            const decDays = []
            for (let d = 1; d <= 31; d++) {
                const ds = "2026-12-" + (d < 10 ? "0" + d : String(d))
                decDays.push({date: ds, state: d <= 8 ? "paid" : "grace"})
            }
            root.state = {
                tunnel: {has_token: true},
                billing: {
                    available: true, tariff: "infinite", tariff_label: "Бесконечный",
                    access_enabled: true, vpn_allowed: true, status: "active_infinite",
                    unpaid_notice: false, remaining_days: null, today: "2026-12-09",
                    calendar: {year: 2026, month: 12, days: [{date: "2026-12-09", state: "infinite"}]}
                }
            }
            if (!billingCard.visible || billingBlockedBanner.visible || billingUnpaidBanner.visible)
                throw new Error("Unexpected banner visibility for infinite")
            if (!connectionButton.enabledButton || connectionButton.label !== "Подключить")
                throw new Error("Connect should be enabled for infinite")

            root.state = {
                tunnel: {has_token: true},
                billing: {
                    available: true, tariff: "standard", tariff_label: "Стандартный",
                    access_enabled: true, vpn_allowed: true, status: "grace_unpaid",
                    unpaid_notice: true, unpaid_text: "Текущий месяц не оплачен",
                    remaining_days: 0, paid_until: "2026-12-08", grace_until: "2027-01-08",
                    today: "2026-12-09", calendar: {year: 2026, month: 12, days: decDays}
                }
            }
            if (!billingUnpaidBanner.visible || billingBlockedBanner.visible)
                throw new Error("Grace unpaid should show unpaid banner only")
            if (!connectionButton.enabledButton || !billingCalendarGrid.visible)
                throw new Error("Grace unpaid should allow VPN and show calendar")
            if (root.calendarCells(root.billing.calendar, "2026-12-09").length !== 32)
                throw new Error("December 2026 should have 1 Monday offset + 31 days")

            root.state = {
                tunnel: {has_token: true},
                billing: {
                    available: true, tariff: "standard", tariff_label: "Стандартный",
                    access_enabled: false, vpn_allowed: false, status: "disabled_by_admin",
                    unpaid_notice: false, remaining_days: 5
                }
            }
            if (!billingBlockedBanner.visible || billingUnpaidBanner.visible || connectionButton.enabledButton)
                throw new Error("disabled_by_admin should block connect")

            root.state = {
                guard: true,
                tunnel: {has_token: true, running: true},
                billing: {
                    available: true, tariff: "standard", tariff_label: "Стандартный",
                    access_enabled: false, vpn_allowed: false, status: "disabled_by_admin"
                }
            }
            if (!connectionButton.enabledButton || connectionButton.label !== "Отключить")
                throw new Error("Disconnect must stay enabled even when billingBlocked")

            for (const st of ["suspended_unpaid", "suspended_calendar"]) {
                root.state = {
                    tunnel: {has_token: true},
                    billing: {
                        available: true, tariff: "standard", tariff_label: "Стандартный",
                        access_enabled: true, vpn_allowed: false, status: st,
                        unpaid_notice: st === "suspended_unpaid", remaining_days: 0
                    }
                }
                if (!billingBlockedBanner.visible || billingUnpaidBanner.visible || connectionButton.enabledButton)
                    throw new Error("Suspended status should block connect and hide unpaid banner: " + st)
            }
            Qt.exit(0)
        } catch (error) {
            console.error(error.message)
            Qt.exit(1)
        }
    }}
''', start_action=False)

    def test_billing_refresh_button_dispatches_action(self):
        recorded = []
        state_box = {'current': {'tunnel': {'has_token': True}, 'billing': {}}}
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def send_json(self, code, payload):
                body = json.dumps(payload).encode()
                self.send_response(code); self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            def do_GET(self):
                if self.path == '/api/state':
                    self.send_json(200, {'ok': True, 'state': state_box['current']})
                else:
                    self.send_json(200, {'ok': True, 'running': {'applications': []}})
            def do_POST(self):
                length = int(self.headers.get('Content-Length', 0))
                data = json.loads(self.rfile.read(length).decode() or '{}')
                recorded.append((self.path, data))
                state_box['current'] = {
                    'tunnel': {'has_token': True},
                    'billing': {'available': True, 'tariff': 'infinite', 'tariff_label': 'Бесконечный', 'access_enabled': True, 'vpn_allowed': True, 'status': 'active_infinite', 'remaining_days': None}
                }
                self.send_json(200, {'ok': True, 'output': '{}', 'state': state_box['current']})
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        text = (ROOT / 'src/evgenium_gui.qml').read_text()
        checks = '''
    Timer { interval: 250; running: true; onTriggered: {
        if (!billingRefreshButton.enabledButton) { console.error("refresh button disabled"); Qt.exit(1); return }
        billingRefreshButton.clicked()
    }}
    Timer { interval: 700; running: true; onTriggered: {
        if (!root.hasBilling || root.billingStatus !== "active_infinite") { console.error("billing state not applied"); Qt.exit(1); return }
        Qt.exit(0)
    }}
'''
        i = text.rfind('}'); text = text[:i] + checks + '\n' + text[i:]
        try:
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / 'test.qml'; p.write_text(text)
                env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'QT_QUICK_BACKEND': 'software', 'QML_DISABLE_DISK_CACHE': '1', 'QT_FORCE_STDERR_LOGGING': '1'}
                result = subprocess.run([QML, str(p), '--', str(server.server_port), 'test-token'], env=env, capture_output=True, text=True, timeout=6)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn('Unable to assign [undefined] to bool', result.stderr)
                self.assertIn(('/api/action', {'action': 'billing-refresh'}), recorded)
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=1)

    def test_billing_refresh_errors_persist_and_clear_end_to_end_in_qml(self):
        import contextlib
        import importlib.util
        import io
        from unittest.mock import patch

        def load_mod(name, path):
            spec = importlib.util.spec_from_file_location(name, path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod

        vpnctl = load_mod('qml_e2e_vpnctl', ROOT / 'src/vpnctl.py')
        gui_bridge = load_mod('qml_e2e_gui', ROOT / 'src/evgenium_gui.py')

        token = 'EVN1-' + 'c' * 43
        mode_box = {'mode': 'reject'}
        sample_grace = {
            'schema': 1, 'timezone': 'Europe/Moscow', 'today': '2026-12-09',
            'tariff': 'standard', 'tariff_label': 'Стандартный',
            'access_enabled': True, 'vpn_allowed': True, 'status': 'grace_unpaid',
            'in_grace': True, 'unpaid_notice': True, 'unpaid_text': 'Текущий месяц не оплачен',
            'remaining_days': 0, 'paid_until': '2026-12-08', 'grace_until': '2027-01-08',
            'calendar': {'year': 2026, 'month': 12, 'days': [{'date': '2026-12-09', 'state': 'grace'}]},
        }
        sample_inf = {
            'schema': 1, 'timezone': 'Europe/Moscow', 'today': '2026-12-09',
            'tariff': 'infinite', 'tariff_label': 'Бесконечный',
            'access_enabled': True, 'vpn_allowed': True, 'status': 'active_infinite',
            'in_grace': False, 'unpaid_notice': False, 'remaining_days': None,
            'calendar': {'year': 2026, 'month': 12, 'days': [{'date': '2026-12-09', 'state': 'infinite'}]},
        }

        def fake_tls_request(*args, **kwargs):
            m = mode_box['mode']
            if m == 'reject':
                raise RuntimeError('request_rejected')
            if m == 'unavailable':
                raise OSError('timeout')
            if m == 'grace':
                return {'ok': True, 'billing': sample_grace}
            return {'ok': True, 'billing': sample_inf}

        def fake_portal_billing_request(*args, **kwargs):
            if mode_box['mode'] == 'unavailable':
                raise OSError('portal unavailable')
            raise AssertionError(f"Unexpected portal call in mode={mode_box['mode']!r}")

        class BridgeHandler(gui_bridge.Handler):
            def log_message(self, *args): pass
            def do_POST(self):
                if self.path == '/api/test-mode' and self._require_auth():
                    data = self._read_json()
                    mode_box['mode'] = data['mode']
                    self._json({'ok': True})
                    return
                super().do_POST()

        with tempfile.TemporaryDirectory() as td, \
                patch.object(vpnctl.vpn_tunnel, 'ROOT', Path(td)), \
                patch.object(vpnctl.vpn_tunnel, 'STATE', Path(td) / 'state.json'), \
                patch.object(vpnctl.policy, 'PATH', Path(td) / 'policy.json'), \
                patch.object(vpnctl.vpn_tunnel, 'command', return_value=subprocess.CompletedProcess([], 3, '', '')), \
                patch.object(vpnctl, 'service_active', return_value=False), \
                patch.object(vpnctl.vpn_tunnel, 'tls_request', side_effect=fake_tls_request), \
                patch.object(vpnctl.vpn_tunnel, '_portal_billing_request', side_effect=fake_portal_billing_request):
            vpnctl.vpn_tunnel.write(Path(td) / 'token', token)

            def real_run_vpn(args, secret_input=None):
                if args == ['ui', 'action', '-']:
                    buf = io.StringIO()
                    with patch.object(vpnctl.sys, 'stdin', io.StringIO(secret_input or '')), contextlib.redirect_stdout(buf):
                        vpnctl.cmd_ui_action({}, '-')
                    return buf.getvalue().strip()
                raise AssertionError(f'Unexpected run_vpn args: {args}')

            def real_run_vpn_json(args):
                if args == ['ui', 'state']:
                    return vpnctl.status_data()
                if args == ['ui', 'running']:
                    return {'applications': []}
                raise AssertionError(f'Unexpected run_vpn_json args: {args}')

            with patch.object(gui_bridge, 'run_vpn', side_effect=real_run_vpn), \
                    patch.object(gui_bridge, 'run_vpn_json', side_effect=real_run_vpn_json):
                server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), BridgeHandler)
                server.token = 'test-token'
                server.public_port = type('PP', (), {'status': lambda self: '', 'close': lambda self: None})()
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()

                text = (ROOT / 'src/evgenium_gui.qml').read_text()
                checks = '''
    property int phase: 0
    property bool modeSwitchPending: false
    Timer { interval: 120; running: true; repeat: true; onTriggered: {
        try {
            if (root.busy || root.statePending || modeSwitchPending) return
            if (phase === 0) {
                if (!root.tokenSaved || !billingRefreshButton.enabledButton) return
                phase = 1
                billingRefreshButton.clicked()
            } else if (phase === 1) {
                if (!root.billing || root.billing.sync_error !== "request_rejected" || !root.billing.stale)
                    throw new Error("Phase 1 missing request_rejected: " + JSON.stringify(root.billing))
                if (!billingEmptyLabel.visible || billingEmptyLabel.text.indexOf("сервер отклонил запрос обновления") < 0)
                    throw new Error("Phase 1 empty label hidden/wrong: " + billingEmptyLabel.text)
                phase = 2
                root.refreshState()
            } else if (phase === 2) {
                if (!root.billing || root.billing.sync_error !== "request_rejected" || !billingEmptyLabel.visible)
                    throw new Error("Phase 2 poll lost sync_error: " + JSON.stringify(root.billing))
                phase = 3
                modeSwitchPending = true
                root.api("POST", "/api/test-mode", {mode: "grace"}, function() {
                    modeSwitchPending = false
                    billingRefreshButton.clicked()
                }, false)
            } else if (phase === 3) {
                if (!root.hasBilling || root.billingStatus !== "grace_unpaid")
                    throw new Error("Phase 3 did not load grace billing: " + JSON.stringify(root.billing))
                if (billingStaleErrorLabel.visible || billingEmptyLabel.visible)
                    throw new Error("Phase 3 stale/empty labels should be hidden")
                phase = 4
                modeSwitchPending = true
                root.api("POST", "/api/test-mode", {mode: "unavailable"}, function() {
                    modeSwitchPending = false
                    billingRefreshButton.clicked()
                }, false)
            } else if (phase === 4) {
                if (!root.hasBilling || !root.billing.stale || root.billing.sync_error !== "unavailable")
                    throw new Error("Phase 4 missing unavailable error: " + JSON.stringify(root.billing))
                if (!billingStaleErrorLabel.visible || billingStaleErrorLabel.text.indexOf("сервер сейчас недоступен") < 0)
                    throw new Error("Phase 4 stale label hidden/wrong: " + billingStaleErrorLabel.text)
                phase = 5
                root.refreshState()
            } else if (phase === 5) {
                if (!root.billing.stale || root.billing.sync_error !== "unavailable" || !billingStaleErrorLabel.visible)
                    throw new Error("Phase 5 poll lost stale error: " + JSON.stringify(root.billing))
                phase = 6
                modeSwitchPending = true
                root.api("POST", "/api/test-mode", {mode: "infinite"}, function() {
                    modeSwitchPending = false
                    billingRefreshButton.clicked()
                }, false)
            } else if (phase === 6) {
                if (!root.hasBilling || root.billingStatus !== "active_infinite" || root.billing.stale || root.billing.sync_error)
                    throw new Error("Phase 6 did not clear stale/sync_error: " + JSON.stringify(root.billing))
                if (billingStaleErrorLabel.visible || billingEmptyLabel.visible)
                    throw new Error("Phase 6 error labels should be hidden")
                phase = 7
                root.refreshState()
            } else if (phase === 7) {
                if (root.billing.stale || root.billing.sync_error || billingStaleErrorLabel.visible)
                    throw new Error("Phase 7 poll re-introduced stale error: " + JSON.stringify(root.billing))
                Qt.exit(0)
            }
        } catch (error) {
            console.error(error.message)
            Qt.exit(1)
        }
    }}
'''
                i = text.rfind('}'); text = text[:i] + checks + '\n' + text[i:]
                try:
                    p = Path(td) / 'test_e2e.qml'; p.write_text(text)
                    env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'QT_QUICK_BACKEND': 'software', 'QML_DISABLE_DISK_CACHE': '1', 'QT_FORCE_STDERR_LOGGING': '1'}
                    result = subprocess.run([QML, str(p), '--', str(server.server_port), 'test-token'], env=env, capture_output=True, text=True, timeout=10)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertNotIn('Unable to assign [undefined] to bool', result.stderr)
                finally:
                    server.shutdown(); server.server_close(); thread.join(timeout=1)
