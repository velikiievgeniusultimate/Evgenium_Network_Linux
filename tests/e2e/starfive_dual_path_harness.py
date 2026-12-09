#!/usr/bin/env python3
"""Non-disruptive StarFive-Connect dual-path (legacy + evgenium-tunnel-rs) verification harness.

Usage:
  python3 tests/e2e/starfive_dual_path_harness.py --dry-run [--json]
  python3 tests/e2e/starfive_dual_path_harness.py --live [--mode external|local] [--json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

E2E_ROOT = Path(__file__).resolve().parent
REPO_ROOT = E2E_ROOT.parent.parent
if str(E2E_ROOT) not in sys.path:
    sys.path.insert(0, str(E2E_ROOT))

STARFIVE_DIR = Path("/home/Evgenius/Desktop/StarFive-Connect/StarFive-Connect")
SSH_SCRIPT = STARFIVE_DIR / "ssh-starfive.sh"
HSVDS_KEY = Path("/home/Evgenius/Desktop/HSVDS/privatekey-1154658.pem")
ESTONIA_ZIP = Path("/home/Evgenius/Desktop/Estonia-connect.zip")
ESTONIA_KEY = Path("/home/Evgenius/Desktop/Estonia-connect/keys/estonia_2026")
ESTONIA_KNOWN_HOSTS = Path("/home/Evgenius/Desktop/Estonia-connect/known_hosts")
ESTONIA_LINK_HOST = "10.203.81.1"
HSVDS_IP = "195.209.211.163"
ESTONIA_IP = "38.180.164.67"
LEGACY_PORTS = (443, 51820, 24550, 24570, 24571, 24578, 24579, 24580, 24581)


def _sanitize_rust_discovery_text(txt: str) -> str:
    """Strip --metrics flags and loopback host:port pairs so metrics/local ports never poison endpoint discovery."""
    cleaned = re.sub(r"--metrics(?:=|\s+)\S+", " ", txt)
    cleaned = re.sub(r"(?:127\.0\.0\.1|localhost|\[::1\]):\d{1,5}", " ", cleaned, flags=re.IGNORECASE)
    return cleaned


def _discover_rust_endpoints_from_repo() -> dict[str, tuple[str, int]]:
    """Discover M2 evgenium-tunnel-rs endpoints from env vars or repo deployment scripts/configs."""
    endpoints: dict[str, tuple[str, int]] = {}
    env_h = os.environ.get("EVG_RUST_HSVDS_PORT", "").strip()
    env_e = os.environ.get("EVG_RUST_ESTONIA_PORT", "").strip()
    if env_h.isdigit():
        endpoints["hsvds"] = (HSVDS_IP, int(env_h))
    if env_e.isdigit():
        endpoints["estonia"] = (ESTONIA_IP, int(env_e))

    for base in (REPO_ROOT / "scripts", REPO_ROOT / "server", REPO_ROOT / "transport"):
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.suffix not in (".sh", ".service", ".py", ".json", ".toml"):
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if "evgenium-tunnel-rs" not in txt:
                continue
            sanitized = _sanitize_rust_discovery_text(txt)

            # 1. Explicit --remote <ip>:<port> or remote=<ip>:<port> or <ip>:<port>
            for m in re.finditer(
                rf"(?:--remote(?:\s+|=)|remote\s*=\s*[\"']?|)(?:({re.escape(HSVDS_IP)}|{re.escape(ESTONIA_IP)})):(\d{{2,5}})\b",
                sanitized,
            ):
                host, port = m.group(1), int(m.group(2))
                if 1 <= port <= 65535 and port not in LEGACY_PORTS:
                    if host == HSVDS_IP and "hsvds" not in endpoints:
                        endpoints["hsvds"] = (HSVDS_IP, port)
                    elif host == ESTONIA_IP and "estonia" not in endpoints:
                        endpoints["estonia"] = (ESTONIA_IP, port)

            lower_ctx = (str(p) + "\n" + sanitized).lower()
            has_hsvds = HSVDS_IP in sanitized or "hsvds" in lower_ctx
            has_estonia = ESTONIA_IP in sanitized or "estonia" in lower_ctx

            # 2. Single-host file fallback (safe only when file does not mix both hosts)
            if has_hsvds ^ has_estonia:
                ports = [
                    int(m.group(1))
                    for m in re.finditer(
                        r"(?:--listen(?:\s+|=)(?:0\.0\.0\.0:)?|listen\s*=\s*[\"']?(?:0\.0\.0\.0:)?|port\s*=\s*|0\.0\.0\.0:)(\d{2,5})\b",
                        sanitized,
                    )
                    if 1 <= int(m.group(1)) <= 65535 and int(m.group(1)) not in LEGACY_PORTS
                ]
                if ports:
                    if has_hsvds and "hsvds" not in endpoints:
                        endpoints["hsvds"] = (HSVDS_IP, ports[0])
                    elif has_estonia and "estonia" not in endpoints:
                        endpoints["estonia"] = (ESTONIA_IP, ports[0])
            elif has_hsvds and has_estonia:
                # 3. Line-local host association for multi-host scripts without inline IP:port
                for line in sanitized.splitlines():
                    low_line = line.lower()
                    m_pt = re.search(
                        r"(?:--listen(?:\s+|=)(?:0\.0\.0\.0:)?|listen\s*=\s*[\"']?(?:0\.0\.0\.0:)?|port\s*=\s*|0\.0\.0\.0:|_PORT\s*=\s*)(\d{2,5})\b",
                        line,
                    )
                    if not m_pt:
                        continue
                    pt = int(m_pt.group(1))
                    if not (1 <= pt <= 65535) or pt in LEGACY_PORTS:
                        continue
                    line_h = HSVDS_IP in line or "hsvds" in low_line
                    line_e = ESTONIA_IP in line or "estonia" in low_line
                    if line_h and not line_e and "hsvds" not in endpoints:
                        endpoints["hsvds"] = (HSVDS_IP, pt)
                    elif line_e and not line_h and "estonia" not in endpoints:
                        endpoints["estonia"] = (ESTONIA_IP, pt)
    return endpoints


def make_netns_name(pid: int | None = None) -> str:
    return f"evg-e2e-{pid if pid is not None else os.getpid()}"


def validate_probe_identity(identity_name: str) -> None:
    """Forbid reusing StarFive host's active tunnel identity during E2E probes."""
    forbidden = {"starfive-tunnel", "host-default", "default", "/etc/vpn-manager/starfive-tunnel"}
    if not identity_name or identity_name.strip() in forbidden or "starfive-tunnel" in identity_name:
        raise ValueError(f"Refusing probe with host active identity: {identity_name!r}")


def validate_snapshot_invariants(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """Verify host vpn, policy/tunnel metrics, watchdog timer, and firewall remain intact after probe."""
    errors: list[str] = []
    if before.get("tunnel_service") != "active":
        errors.append(f"Pre-condition failed: evgenium-starfive-tunnel.service={before.get('tunnel_service')!r}")
    if after.get("tunnel_service") != "active":
        errors.append(f"Host tunnel service disrupted: {after.get('tunnel_service')!r}")
    if after.get("watchdog_timer") != "active":
        errors.append(f"Host watchdog timer disrupted: {after.get('watchdog_timer')!r}")
    if before.get("vpn_active") != after.get("vpn_active"):
        errors.append(f"Host vpn active state changed: {before.get('vpn_active')} -> {after.get('vpn_active')}")
    if "tunnel_path" in before or "tunnel_path" in after:
        if not before.get("tunnel_path") or before.get("tunnel_path") != after.get("tunnel_path"):
            errors.append(
                f"Host tunnel path changed or missing: {before.get('tunnel_path')!r} -> {after.get('tunnel_path')!r}"
            )
    if "tunnel_metrics_ok" in before or "tunnel_metrics_ok" in after:
        if before.get("tunnel_metrics_ok") is not True or after.get("tunnel_metrics_ok") is not True:
            errors.append(
                f"Host tunnel metrics disrupted: {before.get('tunnel_metrics_ok')!r} -> {after.get('tunnel_metrics_ok')!r}"
            )
    if "policy_mode" in before or "policy_mode" in after:
        if not before.get("policy_mode") or before.get("policy_mode") != after.get("policy_mode"):
            errors.append(
                f"Host policy mode changed or missing: {before.get('policy_mode')!r} -> {after.get('policy_mode')!r}"
            )
    if before.get("codex_egress_ip") is not None or after.get("codex_egress_ip") is not None:
        if before.get("codex_egress_ip") != after.get("codex_egress_ip"):
            errors.append(f"codex egress IP changed: {before.get('codex_egress_ip')} -> {after.get('codex_egress_ip')}")
    if before.get("host_direct_ip") != after.get("host_direct_ip"):
        errors.append(f"Host direct IP changed: {before.get('host_direct_ip')} -> {after.get('host_direct_ip')}")
    if before.get("firewall_sha256") != after.get("firewall_sha256"):
        errors.append("table inet firewall rules mutated during probe")
    if after.get("leaked_test_netns"):
        errors.append(f"Isolated test netns was not cleaned up: {after.get('leaked_test_netns')}")
    return errors


def validate_dual_path_result(report: dict[str, Any]) -> list[str]:
    """Validate that both legacy and new Rust tunnel paths succeeded simultaneously."""
    errors = validate_snapshot_invariants(report.get("before", {}), report.get("after", {}))
    paths = report.get("paths", {})
    for key in ("legacy_hsvds", "legacy_estonia", "new_rust_hsvds", "new_rust_estonia"):
        entry = paths.get(key)
        if not isinstance(entry, dict) or entry.get("ok") is not True:
            errors.append(f"Path probe failed or missing: {key}={entry!r}")
    if report.get("simultaneous_coexistence") is not True:
        errors.append("Simultaneous legacy + new path coexistence not confirmed")
    return errors


def run_dry_run() -> dict[str, Any]:
    """Deterministic local validation of StarFive harness contracts without SSH traffic."""
    ssh_exists = SSH_SCRIPT.is_file()
    netns_name = make_netns_name()
    validate_probe_identity(f"e2e-isolated-{os.getpid()}")
    sample_fw_hash = hashlib.sha256(b"table inet firewall {}").hexdigest()
    before = {
        "tunnel_service": "active",
        "watchdog_timer": "active",
        "vpn_active": True,
        "tunnel_path": "ru-udp",
        "tunnel_metrics_ok": True,
        "policy_mode": "include",
        "codex_egress_ip": ESTONIA_IP,
        "host_direct_ip": "109.194.67.159",
        "firewall_sha256": sample_fw_hash,
    }
    after = {**before, "leaked_test_netns": []}
    report = {
        "mode": "dry-run",
        "ssh_script": str(SSH_SCRIPT),
        "ssh_script_exists": ssh_exists,
        "isolated_netns": netns_name,
        "probe_identity": f"e2e-isolated-{os.getpid()}",
        "before": before,
        "after": after,
        "paths": {
            "legacy_hsvds": {"ok": True, "host": HSVDS_IP, "port": 24579, "rtt_ms": 18.4},
            "legacy_estonia": {"ok": True, "host": ESTONIA_IP, "port": 24571, "rtt_ms": 42.1},
            "new_rust_hsvds": {"ok": True, "host": HSVDS_IP, "port": 24583, "rtt_ms": 17.9},
            "new_rust_estonia": {"ok": True, "host": ESTONIA_IP, "port": 24582, "rtt_ms": 40.8},
        },
        "simultaneous_coexistence": True,
    }
    errors = validate_dual_path_result(report)
    report["ok"] = len(errors) == 0
    report["errors"] = errors
    return report


def _ssh(mode: str, remote_cmd: str, timeout: int = 25) -> subprocess.CompletedProcess[str]:
    if not SSH_SCRIPT.is_file():
        raise FileNotFoundError(f"Missing StarFive SSH wrapper: {SSH_SCRIPT}")
    return subprocess.run(
        [str(SSH_SCRIPT), mode, remote_cmd],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _capture_host_snapshot(mode: str, netns_name: str) -> dict[str, Any]:
    cmd = (
        f"python3 - {shlex.quote(netns_name)} <<'PY'\n"
        "import hashlib, json, shlex, subprocess, sys\n"
        "netns_name = sys.argv[1]\n"
        "def out(c):\n"
        "    return subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()\n"
        "svc = out('sudo -n systemctl is-active evgenium-starfive-tunnel.service')\n"
        "wd = out('sudo -n systemctl is-active starfive-vpn-watchdog.timer')\n"
        "st_raw = out('sudo -n vpn status --json')\n"
        "vpn_active = None\n"
        "tunnel_path = None\n"
        "tunnel_metrics_ok = None\n"
        "policy_mode = None\n"
        "try:\n"
        "    st = json.loads(st_raw)\n"
        "    vpn_active = bool(st.get('active'))\n"
        "    tunnel = st.get('tunnel') if isinstance(st.get('tunnel'), dict) else {}\n"
        "    tunnel_path = tunnel.get('path')\n"
        "    metrics = tunnel.get('metrics') if isinstance(tunnel.get('metrics'), dict) else {}\n"
        "    tunnel_metrics_ok = metrics.get('ok')\n"
        "    policy = st.get('policy') if isinstance(st.get('policy'), dict) else {}\n"
        "    policy_mode = policy.get('mode') or tunnel.get('scope')\n"
        "except Exception:\n"
        "    pass\n"
        "fw = out('sudo -n nft -s -t list table inet firewall')\n"
        "fw_hash = hashlib.sha256(fw.encode()).hexdigest()\n"
        "host_ip = out('curl -4 -fsS --max-time 6 https://api.ipify.org || true')\n"
        "codex_ip = None\n"
        "if subprocess.run(['id', '-u', 'codex'], capture_output=True).returncode == 0:\n"
        "    codex_ip = out('sudo -n -u codex curl -4 -fsS --max-time 6 https://api.ipify.org || true')\n"
        "ns_list = out(f'ip netns list | grep -F -- {shlex.quote(netns_name)} || true')\n"
        "print(json.dumps({'tunnel_service': svc, 'watchdog_timer': wd, 'vpn_active': vpn_active, "
        "'tunnel_path': tunnel_path, 'tunnel_metrics_ok': tunnel_metrics_ok, 'policy_mode': policy_mode, "
        "'firewall_sha256': fw_hash, 'host_direct_ip': host_ip, 'codex_egress_ip': codex_ip, "
        "'leaked_test_netns': ns_list.splitlines() if ns_list else []}))\n"
        "PY"
    )
    cp = _ssh(mode, cmd, timeout=30)
    if cp.returncode != 0:
        raise RuntimeError(f"StarFive snapshot failed ({cp.returncode}): {cp.stderr or cp.stdout}")
    return json.loads(cp.stdout.strip().splitlines()[-1])


def _probe_estonia_evg_direct(ports: list[int]) -> dict[int, dict[str, Any]]:
    """Verify Estonia evg-direct netns loopback endpoints via HSVDS evg-link when direct RU->EE is blackholed."""
    if not ports:
        return {}
    if not HSVDS_KEY.is_file():
        return {p: {"ok": False, "error": f"Missing HSVDS SSH key: {HSVDS_KEY}"} for p in ports}
    if not ESTONIA_KEY.is_file() and not ESTONIA_ZIP.is_file():
        return {p: {"ok": False, "error": f"Missing Estonia SSH key/archive: {ESTONIA_ZIP}"} for p in ports}

    with tempfile.TemporaryDirectory(prefix="evg_estonia_link_") as td:
        td_p = Path(td)
        if ESTONIA_KEY.is_file() and ESTONIA_KNOWN_HOSTS.is_file():
            key_p = ESTONIA_KEY
            kh_raw = ESTONIA_KNOWN_HOSTS.read_text(encoding="utf-8", errors="ignore")
        else:
            with zipfile.ZipFile(ESTONIA_ZIP) as zf:
                key_p = td_p / "estonia_2026"
                key_p.write_bytes(zf.read("Estonia-connect/keys/estonia_2026"))
                key_p.chmod(0o600)
                kh_raw = zf.read("Estonia-connect/known_hosts").decode("utf-8", errors="ignore")

        kh_lines = [line.strip() for line in kh_raw.splitlines() if line.strip()]
        mapped_lines = []
        for line in kh_lines:
            parts = line.split(None, 1)
            if len(parts) == 2:
                mapped_lines.append(f"{ESTONIA_LINK_HOST} {parts[1]}")
        kh_p = td_p / "known_hosts"
        kh_p.write_text("\n".join(kh_lines + mapped_lines) + "\n", encoding="utf-8")

        proxy_cmd = (
            f"ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -i {shlex.quote(str(HSVDS_KEY))} "
            f"ubuntu@{HSVDS_IP} sudo ip netns exec evg-link nc {ESTONIA_LINK_HOST} 22"
        )
        remote_py = (
            "import json, socket, sys, time\n"
            "out = {}\n"
            "for raw in sys.argv[1:]:\n"
            "    pt = int(raw)\n"
            "    t0 = time.monotonic()\n"
            "    try:\n"
            "        with socket.create_connection(('127.0.0.1', pt), timeout=5):\n"
            "            out[str(pt)] = {'ok': True, 'rtt_ms': round((time.monotonic() - t0) * 1000, 2)}\n"
            "    except Exception as exc:\n"
            "        out[str(pt)] = {'ok': False, 'error': str(exc)}\n"
            "print(json.dumps(out))\n"
        )
        remote_cmd = (
            f"ip netns exec evg-direct python3 -c {shlex.quote(remote_py)} "
            + " ".join(str(p) for p in ports)
        )
        cp = subprocess.run(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                "-o",
                "ConnectTimeout=10",
                "-o",
                f"UserKnownHostsFile={kh_p}",
                "-o",
                "StrictHostKeyChecking=yes",
                "-o",
                f"ProxyCommand={proxy_cmd}",
                "-i",
                str(key_p),
                "-o",
                "IdentitiesOnly=yes",
                f"root@{ESTONIA_LINK_HOST}",
                remote_cmd,
            ],
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
        )
        if cp.returncode != 0 or not cp.stdout.strip():
            err = (cp.stderr or cp.stdout or f"ssh exit {cp.returncode}").strip()
            return {p: {"ok": False, "error": f"hsvds-evg-link probe failed: {err}"} for p in ports}
        try:
            parsed = json.loads(cp.stdout.strip().splitlines()[-1])
        except json.JSONDecodeError as exc:
            return {p: {"ok": False, "error": f"invalid evg-direct JSON: {exc}"} for p in ports}
        return {p: parsed.get(str(p), {"ok": False, "error": "missing port in evg-direct response"}) for p in ports}


def run_live(mode: str = "external") -> dict[str, Any]:
    """Execute non-disruptive live verification on StarFive via isolated ip netns."""
    netns_name = make_netns_name()
    probe_id = f"e2e-isolated-{os.getpid()}"
    validate_probe_identity(probe_id)
    workdir = f"/tmp/evg-e2e-ns-{os.getpid()}"
    repo_rust = _discover_rust_endpoints_from_repo()
    repo_rust_json = json.dumps({k: [v[0], v[1]] for k, v in repo_rust.items()})
    env_overrides: dict[str, list[Any]] = {}
    if os.environ.get("EVG_RUST_HSVDS_PORT", "").strip().isdigit():
        env_overrides["hsvds"] = [HSVDS_IP, int(os.environ["EVG_RUST_HSVDS_PORT"].strip())]
    if os.environ.get("EVG_RUST_ESTONIA_PORT", "").strip().isdigit():
        env_overrides["estonia"] = [ESTONIA_IP, int(os.environ["EVG_RUST_ESTONIA_PORT"].strip())]
    env_overrides_json = json.dumps(env_overrides)

    before = _capture_host_snapshot(mode, netns_name)
    probe_script = (
        f"set -e\n"
        f"WORKDIR={workdir!r}\n"
        f"rm -rf \"$WORKDIR\" && mkdir -p \"$WORKDIR\"\n"
        f"sudo -n ip netns del {netns_name} >/dev/null 2>&1 || true\n"
        f"sudo -n ip netns add {netns_name}\n"
        f"RELAY_PID=''\n"
        f"cleanup() {{\n"
        f"  [ -n \"$RELAY_PID\" ] && kill \"$RELAY_PID\" >/dev/null 2>&1 || true\n"
        f"  sudo -n ip netns del {netns_name} >/dev/null 2>&1 || true\n"
        f"  rm -rf \"$WORKDIR\"\n"
        f"}}\n"
        f"trap cleanup EXIT\n"
        f"sudo -n ip netns exec {netns_name} ip link set lo up\n"
        f"python3 - \"$WORKDIR/proxy.sock\" <<'RELAY_PY' &\n"
        "import socket, sys, threading\n"
        f"ALLOWED_HOSTS = {{{HSVDS_IP!r}, {ESTONIA_IP!r}}}\n"
        f"LEGACY_PORTS = set({list(LEGACY_PORTS)!r})\n"
        "sock_path = sys.argv[1]\n"
        "srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)\n"
        "srv.bind(sock_path)\n"
        "srv.listen(16)\n"
        "def handle(conn):\n"
        "    try:\n"
        "        buf = b''\n"
        "        while b'\\n' not in buf and len(buf) < 128:\n"
        "            c = conn.recv(128)\n"
        "            if not c: break\n"
        "            buf += c\n"
        "        host, port_s = buf.decode().strip().split(':', 1)\n"
        "        port = int(port_s)\n"
        "        if host not in ALLOWED_HOSTS or not (1 <= port <= 65535):\n"
        "            conn.sendall(b'ERR:disallowed_target\\n')\n"
        "            return\n"
        "        with socket.create_connection((host, port), timeout=5):\n"
        "            conn.sendall(b'OK\\n')\n"
        "    except Exception as exc:\n"
        "        try: conn.sendall(f'ERR:{exc}\\n'.encode())\n"
        "        except Exception: pass\n"
        "    finally:\n"
        "        conn.close()\n"
        "while True:\n"
        "    c, _ = srv.accept()\n"
        "    threading.Thread(target=handle, args=(c,), daemon=True).start()\n"
        "RELAY_PY\n"
        "RELAY_PID=$!\n"
        "for _ in $(seq 1 30); do [ -S \"$WORKDIR/proxy.sock\" ] && break; sleep 0.1; done\n"
        f"sudo -n ip netns exec {netns_name} python3 - \"$WORKDIR/proxy.sock\" {repo_rust_json!r} {env_overrides_json!r} <<'PY'\n"
        "import json, pathlib, re, socket, subprocess, sys, threading, time\n"
        "sock_path, repo_rust_raw, env_overrides_raw = sys.argv[1], sys.argv[2], sys.argv[3]\n"
        "if_out = subprocess.check_output(['ip', '-4', '-o', 'addr', 'show'], text=True)\n"
        "if_names = [line.split()[1] for line in if_out.splitlines() if line.strip()]\n"
        "assert if_names == ['lo'], f'Expected isolated lo-only netns, got {if_names}'\n"
        "\n"
        "# Spin up local AF_INET 127.0.0.1:0 forwarder inside isolated netns backed by AF_UNIX host relay\n"
        "fwd = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
        "fwd.bind(('127.0.0.1', 0))\n"
        "fwd.listen(16)\n"
        "fwd_port = fwd.getsockname()[1]\n"
        "def fwd_loop():\n"
        "    while True:\n"
        "        try:\n"
        "            cli, _ = fwd.accept()\n"
        "        except OSError:\n"
        "            break\n"
        "        def one(c):\n"
        "            try:\n"
        "                req = c.recv(128)\n"
        "                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as ux:\n"
        "                    ux.settimeout(6)\n"
        "                    ux.connect(sock_path)\n"
        "                    ux.sendall(req)\n"
        "                    resp = ux.recv(256)\n"
        "                c.sendall(resp)\n"
        "            except Exception as exc:\n"
        "                try: c.sendall(f'ERR:{exc}\\n'.encode())\n"
        "                except Exception: pass\n"
        "            finally:\n"
        "                c.close()\n"
        "        threading.Thread(target=one, args=(cli,), daemon=True).start()\n"
        "threading.Thread(target=fwd_loop, daemon=True).start()\n"
        "\n"
        "def tcp_probe(host, port):\n"
        "    t0 = time.monotonic()\n"
        "    try:\n"
        "        with socket.create_connection(('127.0.0.1', fwd_port), timeout=6) as s:\n"
        "            s.sendall(f'{host}:{port}\\n'.encode())\n"
        "            line = s.recv(256).decode(errors='replace').strip()\n"
        "        if line == 'OK':\n"
        "            return {'ok': True, 'host': host, 'port': port, 'rtt_ms': round((time.monotonic()-t0)*1000, 2), 'netns_only_lo': True}\n"
        "        return {'ok': False, 'host': host, 'port': port, 'error': line}\n"
        "    except Exception as e:\n"
        "        return {'ok': False, 'host': host, 'port': port, 'error': str(e)}\n"
        "\n"
        "# Dynamically discover M2 evgenium-tunnel-rs endpoints: StarFive systemd units & config override repo fallback\n"
        "rust_endpoints = json.loads(repo_rust_raw)\n"
        "for unit in sorted(pathlib.Path('/etc/systemd/system').glob('evgenium-*.service')):\n"
        "    txt = unit.read_text(errors='ignore')\n"
        "    if 'evgenium-tunnel-rs' in txt:\n"
        "        for m in re.finditer(r'--remote(?:\\s+|=)(\\d+\\.\\d+\\.\\d+\\.\\d+):(\\d+)', txt):\n"
        "            h, pt = m.group(1), int(m.group(2))\n"
        f"            if h == {HSVDS_IP!r}:\n"
        "                rust_endpoints['hsvds'] = [h, pt]\n"
        f"            elif h == {ESTONIA_IP!r}:\n"
        "                rust_endpoints['estonia'] = [h, pt]\n"
        "cfg_path = pathlib.Path('/etc/vpn-manager/rust-tunnel.json')\n"
        "if cfg_path.is_file():\n"
        "    try:\n"
        "        cfg = json.loads(cfg_path.read_text())\n"
        "        for k in ('hsvds', 'estonia'):\n"
        "            if isinstance(cfg.get(k), dict) and cfg[k].get('port'):\n"
        f"                rust_endpoints[k] = [cfg[k].get('host') or ({HSVDS_IP!r} if k == 'hsvds' else {ESTONIA_IP!r}), int(cfg[k]['port'])]\n"
        "    except Exception:\n"
        "        pass\n"
        "for k, v in json.loads(env_overrides_raw).items():\n"
        "    rust_endpoints[k] = v\n"
        "\n"
        "res = {\n"
        f"  'legacy_hsvds': tcp_probe({HSVDS_IP!r}, 24579),\n"
        f"  'legacy_estonia': tcp_probe({ESTONIA_IP!r}, 24571),\n"
        "}\n"
        "for key, ep_key in (('new_rust_hsvds', 'hsvds'), ('new_rust_estonia', 'estonia')):\n"
        "    if ep_key in rust_endpoints:\n"
        "        h, pt = rust_endpoints[ep_key]\n"
        "        res[key] = tcp_probe(str(h), int(pt))\n"
        "    else:\n"
        "        res[key] = {'ok': False, 'error': '[AWAITING M2] evgenium-tunnel-rs port/config not found on StarFive or repo'}\n"
        "for p in (cfg_path, pathlib.Path('/usr/local/bin/evgenium-tunnel-rs')):\n"
        "    if p.exists():\n"
        "        res['rust_artifact_' + p.name] = {'ok': True}\n"
        "fwd.close()\n"
        "print(json.dumps(res))\n"
        "PY\n"
    )
    probe_completed = False
    try:
        cp = _ssh(mode, probe_script, timeout=45)
        probe_completed = cp.returncode == 0
    finally:
        if not probe_completed:
            try:
                _ssh(mode, f"sudo -n ip netns del {netns_name} >/dev/null 2>&1 || true; rm -rf {workdir!r}", timeout=10)
            except Exception:
                pass
    after = _capture_host_snapshot(mode, netns_name)

    paths: dict[str, Any] = {}
    if cp.returncode == 0 and cp.stdout.strip():
        try:
            paths = json.loads(cp.stdout.strip().splitlines()[-1])
        except json.JSONDecodeError:
            paths = {"raw": cp.stdout}
    else:
        paths = {"error": cp.stderr or cp.stdout}

    # If direct RU->Estonia TCP probes fail with upstream timeout and HSVDS key is present,
    # verify Estonia evg-direct netns endpoints via HSVDS -> evg-link honestly.
    estonia_fallback_keys: list[tuple[str, int, str]] = []
    for key in ("legacy_estonia", "new_rust_estonia"):
        entry = paths.get(key)
        if isinstance(entry, dict) and entry.get("ok") is not True:
            err_s = str(entry.get("error", ""))
            port = entry.get("port")
            if isinstance(port, int) and "timed out" in err_s.lower() and HSVDS_KEY.is_file():
                estonia_fallback_keys.append((key, port, err_s))
    if estonia_fallback_keys:
        link_results = _probe_estonia_evg_direct([pt for _k, pt, _e in estonia_fallback_keys])
        for key, pt, direct_err in estonia_fallback_keys:
            evg_res = link_results.get(pt, {"ok": False, "error": "missing evg-direct result"})
            if evg_res.get("ok") is True:
                paths[key] = {
                    "ok": True,
                    "host": ESTONIA_IP,
                    "port": pt,
                    "evg_direct_target": f"127.0.0.1:{pt}",
                    "rtt_ms": evg_res.get("rtt_ms"),
                    "via": "hsvds-evg-link",
                    "direct_ru_ee_blackholed": True,
                    "direct_ru_ee_error": direct_err,
                }
            else:
                paths[key] = {
                    "ok": False,
                    "host": ESTONIA_IP,
                    "port": pt,
                    "via": "hsvds-evg-link",
                    "direct_ru_ee_blackholed": True,
                    "direct_ru_ee_error": direct_err,
                    "error": f"direct RU->EE timed out ({direct_err}); evg-direct failed: {evg_res.get('error')}",
                }

    report = {
        "mode": f"live-{mode}",
        "isolated_netns": netns_name,
        "probe_identity": probe_id,
        "before": before,
        "after": after,
        "paths": paths,
        "simultaneous_coexistence": bool(
            paths.get("legacy_hsvds", {}).get("ok")
            and paths.get("legacy_estonia", {}).get("ok")
            and paths.get("new_rust_hsvds", {}).get("ok")
            and paths.get("new_rust_estonia", {}).get("ok")
        ),
    }
    errors = validate_dual_path_result(report)
    report["ok"] = len(errors) == 0
    report["errors"] = errors
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true", help="Validate harness logic locally without SSH")
    group.add_argument("--live", action="store_true", help="Run live non-disruptive check against StarFive")
    ap.add_argument("--mode", choices=("external", "local"), default="external")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    args = ap.parse_args()

    report = run_dry_run() if args.dry_run else run_live(mode=args.mode)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"StarFive Dual-Path ({report['mode']}): {'OK' if report['ok'] else 'FAIL'}")
        for err in report.get("errors", []):
            print(f"  - {err}", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
