"""Unprivileged bubblewrap (bwrap) sandbox runners for install.sh and vpnctl.py."""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from harness import REPO_ROOT


def build_synthetic_release_tarball(
    out_dir: Path,
    version: str,
    *,
    base_tarball: Path | None = None,
) -> tuple[Path, str]:
    """Build a valid vpn-manager-<version>.tar.gz from repo sources or a base tarball."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if base_tarball is not None:
        with tarfile.open(base_tarball, "r:gz") as tf:
            vpnctl_bytes = tf.extractfile("vpnctl.py").read()
            vpnadmin_bytes = tf.extractfile("vpnadmin.py").read()
    else:
        vpnctl_bytes = (REPO_ROOT / "src/vpnctl.py").read_bytes()
        vpnadmin_bytes = (REPO_ROOT / "src/vpnadmin.py").read_bytes()

    vpnctl_text = re.sub(
        r'^MANAGER_VERSION\s*=\s*"[^"]+"',
        f'MANAGER_VERSION = "{version}"',
        vpnctl_bytes.decode("utf-8"),
        count=1,
        flags=re.M,
    )
    out = out_dir / f"vpn-manager-{version}.tar.gz"
    files = (
        ("vpnctl.py", vpnctl_text.encode("utf-8"), 0o755),
        ("vpnadmin.py", vpnadmin_bytes, 0o755),
        ("VERSION", (version + "\n").encode("utf-8"), 0o644),
    )
    with out.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w") as tf:
                for name, data, mode in files:
                    ti = tarfile.TarInfo(name)
                    ti.size = len(data)
                    ti.mode = mode
                    ti.uid = 0
                    ti.gid = 0
                    ti.uname = "root"
                    ti.gname = "root"
                    ti.mtime = 0
                    tf.addfile(ti, io.BytesIO(data))
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    return out, digest


@dataclass
class SandboxResult:
    returncode: int
    stdout: str
    stderr: str
    extra: dict[str, Any]


def _bwrap_path() -> str:
    bwrap = shutil.which("bwrap")
    if not bwrap:
        raise RuntimeError("bubblewrap (bwrap) is required for E2E sandbox tests")
    return bwrap


def _base_bwrap_args(*, uid: int = 0, gid: int = 0) -> list[str]:
    args = [
        _bwrap_path(),
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--uid",
        str(uid),
        "--gid",
        str(gid),
        "--ro-bind",
        "/usr",
        "/usr",
        "--ro-bind",
        "/usr/bin",
        "/host-bin",
        "--tmpfs",
        "/usr/local",
        "--tmpfs",
        "/usr/bin",
        "--tmpfs",
        "/etc",
        "--tmpfs",
        "/opt",
        "--tmpfs",
        "/var",
        "--tmpfs",
        "/run",
        "--tmpfs",
        "/tmp",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--clearenv",
    ]
    for name in ("bin", "sbin", "lib", "lib64"):
        p = Path("/") / name
        if p.is_symlink():
            args += ["--symlink", os.readlink(p), str(p)]
        elif p.is_dir():
            args += ["--ro-bind", str(p), str(p)]
    return args


def extract_install_distro_block(install_sh_text: str) -> str:
    """Extract the real distro-detection + cli-only guard snippet from install.sh."""
    m = re.search(
        r'(DISTRO=""\s*\nif \[\[ -f /etc/arch-release \]\].*?\[\[ "\$DISTRO" != debian \|\| -n "\$CLI_ONLY" \]\] \|\| die [^\n]+)',
        install_sh_text,
        re.S,
    )
    if not m:
        raise AssertionError("Could not locate DISTRO detection block in install.sh")
    return m.group(1)


def run_install_distro_probe(
    os_release_text: str | None,
    *,
    arch_release: bool = False,
    cli_only: bool = False,
    timeout: int = 10,
) -> tuple[int, str, str, str]:
    """Execute install.sh's real distro detection block inside bwrap with isolated /etc."""
    install_text = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
    block = extract_install_distro_block(install_text)

    with tempfile.TemporaryDirectory(prefix="evg_bwrap_distro_") as td:
        td_path = Path(td)
        script = td_path / "probe.sh"
        setup_etc = []
        if arch_release:
            setup_etc.append(": > /etc/arch-release")
        if os_release_text is not None:
            os_rel_src = td_path / "os-release"
            os_rel_src.write_text(os_release_text, encoding="utf-8")
        else:
            os_rel_src = None

        script.write_text(
            "#!/host-bin/bash\n"
            "set -Eeuo pipefail\n"
            f"CLI_ONLY={'1' if cli_only else ''}\n"
            'die() { printf "ERROR: %s\\n" "$*" >&2; exit 1; }\n'
            + "\n".join(setup_etc)
            + "\n"
            + block
            + '\nprintf "DETECTED_DISTRO=%s\\n" "$DISTRO"\n',
            encoding="utf-8",
        )
        script.chmod(0o755)

        args = _base_bwrap_args(uid=1000, gid=1000)
        args += ["--ro-bind", str(script), "/tmp/probe.sh"]
        if os_rel_src is not None:
            args += ["--ro-bind", str(os_rel_src), "/etc/os-release"]
        args += [
            "--setenv",
            "PATH",
            "/host-bin:/usr/bin:/bin",
            "--setenv",
            "LANG",
            "C.UTF-8",
            "/host-bin/bash",
            "/tmp/probe.sh",
        ]
        cp = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)

    detected = ""
    for line in cp.stdout.splitlines():
        if line.startswith("DETECTED_DISTRO="):
            detected = line.split("=", 1)[1].strip()
    return cp.returncode, cp.stdout, cp.stderr, detected


def run_install_manifest_check(manifest_json: dict[str, Any], repo_slug: str) -> tuple[int, str, str]:
    """Execute install.sh's embedded Python manifest validator inside bwrap."""
    install_text = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
    m = re.search(
        r'readarray -t manifest < <\("\$PYTHON_BIN" - "\$\{tmp\}/stable\.json" "\$\{REPO\}" <<\'PY\'\n(.*?)\nPY\n\)',
        install_text,
        re.S,
    )
    if not m:
        raise AssertionError("Could not locate install.sh Python manifest validator block")
    py_code = m.group(1)

    with tempfile.TemporaryDirectory(prefix="evg_bwrap_manifest_") as td:
        td_path = Path(td)
        mf = td_path / "stable.json"
        mf.write_text(json.dumps(manifest_json), encoding="utf-8")
        pyf = td_path / "check.py"
        pyf.write_text(py_code, encoding="utf-8")

        args = _base_bwrap_args(uid=1000, gid=1000)
        args += [
            "--ro-bind",
            str(mf),
            "/tmp/stable.json",
            "--ro-bind",
            str(pyf),
            "/tmp/check.py",
            "--setenv",
            "PATH",
            "/host-bin",
            "/host-bin/python3",
            "-B",
            "/tmp/check.py",
            "/tmp/stable.json",
            repo_slug,
        ]
        cp = subprocess.run(args, capture_output=True, text=True, timeout=10, check=False)
        return cp.returncode, cp.stdout, cp.stderr


_INNER_RUNNER = r'''
import hashlib
import http.server
import json
import os
import pathlib
import shutil
import ssl
import subprocess
import sys
import tarfile
import threading
from pathlib import Path

CFG = json.loads(Path("/test-inputs/config.json").read_text())

MOCK_BIN = """#!/host-bin/python3 -B
import json, os, pathlib, sys
name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
trace = pathlib.Path("/run/e2e-fixture/calls.jsonl")
trace.parent.mkdir(parents=True, exist_ok=True)
with trace.open("a") as f:
    f.write(json.dumps({"cmd": name, "args": args}) + "\\n")
if name == "systemctl":
    verbs = {"start","restart","stop","enable","disable","show","is-active","is-enabled","daemon-reload","reset-failed"}
    verb = next((a for a in args if a in verbs), "")
    if verb in ("is-active",):
        if "--quiet" not in args:
            print("inactive")
        sys.exit(3)
    if verb in ("is-enabled",):
        if "--quiet" not in args:
            print("disabled")
        sys.exit(1)
    if verb == "show":
        print("ActiveState=inactive")
        print("SubState=dead")
        print("MainPID=0")
    sys.exit(0)
if name == "id":
    os.execv("/host-bin/id", ["id", *args])
if name == "getent":
    sys.exit(0)
if name == "sudo":
    if args and args[0] == "-n":
        args = args[1:]
    if args:
        os.execvp(args[0], args)
    sys.exit(0)
sys.exit(0)
"""

def setup_root():
    for d in ("/etc/vpn-manager/tunnel/private", "/etc/vpn-manager/starfive-tunnel",
              "/etc/systemd/system/multi-user.target.wants", "/opt/vpn-manager/releases",
              "/opt/vpn-manager/bin", "/var/lib/vpn-manager", "/run/e2e-fixture",
              "/usr/local/bin", "/usr/local/sbin", "/fixture-home"):
        Path(d).mkdir(parents=True, exist_ok=True)
    for tool in ("systemctl","nft","ip","ss","conntrack","journalctl","resolvectl","swanctl",
                 "runuser","sudo","useradd","groupadd","usermod","chown","chmod",
                 "pacman","dnf","apt-get","curl","kbuildsycoca6","update-desktop-database","gtk-update-icon-cache"):
        p = Path("/usr/bin") / tool
        p.write_text(MOCK_BIN)
        p.chmod(0o755)
    for passthrough in ("python3", "bash", "sh", "true", "false", "cat", "rm", "mkdir", "ln", "sleep", "id", "env"):
        hp = Path("/host-bin") / passthrough
        if hp.exists():
            os.symlink(str(hp), f"/usr/bin/{passthrough}")
    xray = Path("/opt/vpn-manager/bin/xray")
    xray.write_text("#!/host-bin/sh\necho Xray 26.7.28\n")
    xray.chmod(0o755)
    Path("/var/lib/vpn-manager/unified-migrated").write_text("1\n")
    # Minimal /etc/hosts for origin testing inside isolated netns
    hosts_lines = ["127.0.0.1 localhost"]
    for h in CFG.get("hosts_map", []):
        hosts_lines.append(f"127.0.0.1 {h}")
    Path("/etc/hosts").write_text("\n".join(hosts_lines) + "\n")
    Path("/etc/passwd").write_text("root:x:0:0:root:/root:/bin/bash\nfixture:x:0:0:fixture:/fixture-home:/bin/bash\nvpn-xray:x:999:999::/nonexistent:/usr/sbin/nologin\n")
    Path("/etc/group").write_text("root:x:0:\nfixture:x:0:\nvpn-xray:x:999:\n")

    # Install initial release tarball
    init_tar = Path("/test-inputs/initial.tar.gz")
    with tarfile.open(init_tar, "r:gz") as tf:
        v = tf.extractfile("VERSION").read().decode().strip()
        rel_dir = Path("/opt/vpn-manager/releases") / v
        rel_dir.mkdir(parents=True, exist_ok=True)
        for member in tf.getmembers():
            if member.isfile():
                dest = rel_dir / member.name
                dest.write_bytes(tf.extractfile(member).read())
                dest.chmod(0o755 if member.name.endswith(".py") else 0o644)
    os.symlink(str(rel_dir), "/opt/vpn-manager/current")
    os.symlink("/opt/vpn-manager/current/vpnctl.py", "/usr/local/sbin/vpnctl")
    os.symlink("/opt/vpn-manager/current/vpnadmin.py", "/usr/local/sbin/vpn-manager-admin")
    vpn_bin = Path("/usr/local/bin/vpn")
    vpn_bin.write_text("#!/host-bin/bash\nexec /host-bin/python3 -B /usr/local/sbin/vpnctl \"$@\"\n")
    vpn_bin.chmod(0o755)

    # Seed identity files
    for rel, content in CFG.get("identity_files", {}).items():
        fp = Path("/etc/vpn-manager/tunnel") / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content)
        fp.chmod(0o600)

    settings = {
        "owner_user": "fixture",
        "owner_home": "/fixture-home",
        "xray_uid": 0,
        "xray_gid": 0,
        "engine": "token-ipsec",
        "cli_only": True,
        "manager_manifest_url": CFG["manifest_url"],
    }
    settings.update(CFG.get("settings_extra", {}))
    Path("/etc/vpn-manager/settings.json").write_text(json.dumps(settings))

    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("init_vpnctl", str(rel_dir / "vpnctl.py"))
    _mod = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    _mod.policy.save(_mod.policy.defaults())

class _Serve(http.server.BaseHTTPRequestHandler):
    routes = {}
    def log_message(self, *a): pass
    def do_GET(self):
        entry = self.routes.get(self.path)
        if not entry:
            self.send_response(404); self.end_headers(); return
        status, ctype, raw = entry
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

def start_https():
    routes = {}
    for route, spec in CFG.get("routes", {}).items():
        if "file" in spec:
            data = Path(spec["file"]).read_bytes()
        else:
            data = spec["body"].encode()
        routes[route] = (spec.get("status", 200), spec.get("ctype", "application/json"), data)
    _Serve.routes = routes
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Serve)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("/test-inputs/server.crt", "/test-inputs/server.key")
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, port

setup_root()
srv, port = start_https()
results = []
try:
    # Rewrite {PORT} placeholder in settings and commands
    s_path = Path("/etc/vpn-manager/settings.json")
    s_data = json.loads(s_path.read_text())
    for k, v in list(s_data.items()):
        if isinstance(v, str):
            s_data[k] = v.replace("{PORT}", str(port))
    s_path.write_text(json.dumps(s_data))

    for route, spec in list(_Serve.routes.items()):
        st, ct, raw = spec
        if ct == "application/json":
            _Serve.routes[route] = (st, ct, raw.replace(b"{PORT}", str(port).encode()))

    for cmd_spec in CFG.get("commands", []):
        argv = [a.replace("{PORT}", str(port)) for a in cmd_spec["argv"]]
        stdin_text = cmd_spec.get("stdin")
        env = dict(os.environ)
        env["SSL_CERT_FILE"] = "/test-inputs/server.crt"
        env["REQUESTS_CA_BUNDLE"] = "/test-inputs/server.crt"
        cp = subprocess.run(argv, input=stdin_text, text=True, capture_output=True, timeout=30, env=env)
        results.append({
            "argv": argv,
            "returncode": cp.returncode,
            "stdout": cp.stdout,
            "stderr": cp.stderr,
        })
finally:
    srv.shutdown()
    srv.server_close()

snapshot = {
    "results": results,
    "current_target": os.path.realpath("/opt/vpn-manager/current"),
    "previous_target": os.path.realpath("/opt/vpn-manager/previous") if Path("/opt/vpn-manager/previous").exists() else None,
    "identity": {
        rel: (Path("/etc/vpn-manager/tunnel") / rel).read_text()
        for rel in CFG.get("identity_files", {})
        if (Path("/etc/vpn-manager/tunnel") / rel).exists()
    },
    "calls": [json.loads(line) for line in Path("/run/e2e-fixture/calls.jsonl").read_text().splitlines()] if Path("/run/e2e-fixture/calls.jsonl").exists() else [],
}
print("E2E_SANDBOX_JSON=" + json.dumps(snapshot))
'''


def run_vpnctl_sandbox(
    *,
    initial_tarball: Path,
    commands: list[dict[str, Any]],
    routes: dict[str, dict[str, Any]] | None = None,
    manifest_url: str = "https://raw.githubusercontent.com:{PORT}/velikiievgeniusultimate/Evgenium_Network_Linux/main/update/stable.json",
    hosts_map: tuple[str, ...] = (
        "raw.githubusercontent.com",
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
        "evil.example",
    ),
    identity_files: dict[str, str] | None = None,
    settings_extra: dict[str, Any] | None = None,
    timeout: int = 45,
) -> SandboxResult:
    """Run vpnctl.py inside an isolated bwrap rootfs with an in-sandbox HTTPS server."""
    from harness.https_fixture import create_tls_cert

    with tempfile.TemporaryDirectory(prefix="evg_bwrap_vpnctl_") as td:
        td_path = Path(td)
        cert_path, key_path = create_tls_cert(td_path / "tls", extra_dns=("localhost", *hosts_map))
        runner_path = td_path / "runner.py"
        runner_path.write_text(_INNER_RUNNER, encoding="utf-8")

        bind_files: list[tuple[Path, str]] = [
            (initial_tarball, "/test-inputs/initial.tar.gz"),
            (cert_path, "/test-inputs/server.crt"),
            (key_path, "/test-inputs/server.key"),
        ]
        prepared_routes: dict[str, dict[str, Any]] = {}
        idx = 0
        for route_path, spec in (routes or {}).items():
            copied = dict(spec)
            if "file_path" in copied:
                src = Path(copied.pop("file_path"))
                target = f"/test-inputs/asset_{idx}"
                idx += 1
                bind_files.append((src, target))
                copied["file"] = target
            prepared_routes[route_path] = copied

        cfg = {
            "manifest_url": manifest_url,
            "hosts_map": list(hosts_map),
            "identity_files": identity_files
            or {
                "token": "EVN1-" + "A" * 43,
                "device": "e2e-fixture-device",
                "private/client-key.pem": "PRIVATE KEY FIXTURE\n",
                "client.pem": "PUBLIC CERT FIXTURE\n",
                "selection.json": '{"route":"ee-tls"}',
            },
            "settings_extra": settings_extra or {},
            "routes": prepared_routes,
            "commands": commands,
        }
        cfg_path = td_path / "config.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        bind_files.append((cfg_path, "/test-inputs/config.json"))

        args = _base_bwrap_args(uid=0, gid=0)
        args += ["--dir", "/test-inputs", "--ro-bind", str(runner_path), "/runner.py"]
        for src, dst in bind_files:
            args += ["--ro-bind", str(src), dst]
        args += [
            "--setenv",
            "PATH",
            "/usr/local/bin:/usr/local/sbin:/usr/bin:/bin",
            "--setenv",
            "HOME",
            "/fixture-home",
            "--setenv",
            "LANG",
            "C.UTF-8",
            "--setenv",
            "PYTHONDONTWRITEBYTECODE",
            "1",
            "--chdir",
            "/tmp",
            "/host-bin/python3",
            "-B",
            "/runner.py",
        ]
        cp = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)

    extra: dict[str, Any] = {}
    for line in cp.stdout.splitlines():
        if line.startswith("E2E_SANDBOX_JSON="):
            extra = json.loads(line.split("=", 1)[1])
            break
    return SandboxResult(returncode=cp.returncode, stdout=cp.stdout, stderr=cp.stderr, extra=extra)
