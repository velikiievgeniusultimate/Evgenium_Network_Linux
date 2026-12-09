"""Unprivileged user+net namespace (unshare -Urn) and OpenSSL ephemeral mTLS PKI helpers."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


def has_unshare_netns() -> bool:
    return bool(shutil.which("unshare") and shutil.which("ip"))


def generate_ephemeral_pki(out_dir: Path) -> dict[str, Path]:
    """Create ephemeral CA, server cert, valid client cert, and rogue (untrusted) client cert."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ext_cfg = out_dir / "ext.cnf"
    ext_cfg.write_text(
        "[server_ext]\n"
        "basicConstraints=CA:FALSE\n"
        "keyUsage=critical,digitalSignature,keyEncipherment\n"
        "extendedKeyUsage=serverAuth\n"
        "subjectAltName=IP:127.0.0.1,DNS:localhost\n"
        "[client_ext]\n"
        "basicConstraints=CA:FALSE\n"
        "keyUsage=critical,digitalSignature\n"
        "extendedKeyUsage=clientAuth\n"
    )

    def _run(cmd: list[str]) -> None:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=False)
        if cp.returncode != 0:
            raise RuntimeError(f"openssl failed ({cmd}): {cp.stderr}")

    ca_key = out_dir / "ca.key"
    ca_crt = out_dir / "ca.pem"
    _run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(ca_key), "-out", str(ca_crt), "-days", "2", "-subj", "/CN=evg-e2e-ca"])

    srv_key = out_dir / "server.key"
    srv_csr = out_dir / "server.csr"
    srv_crt = out_dir / "server.pem"
    _run(["openssl", "req", "-newkey", "rsa:2048", "-nodes", "-keyout", str(srv_key), "-out", str(srv_csr), "-subj", "/CN=localhost"])
    _run(["openssl", "x509", "-req", "-in", str(srv_csr), "-CA", str(ca_crt), "-CAkey", str(ca_key), "-CAcreateserial", "-out", str(srv_crt), "-days", "2", "-extfile", str(ext_cfg), "-extensions", "server_ext"])

    cli_key = out_dir / "client.key"
    cli_csr = out_dir / "client.csr"
    cli_crt = out_dir / "client.pem"
    _run(["openssl", "req", "-newkey", "rsa:2048", "-nodes", "-keyout", str(cli_key), "-out", str(cli_csr), "-subj", "/CN=evg-e2e-client"])
    _run(["openssl", "x509", "-req", "-in", str(cli_csr), "-CA", str(ca_crt), "-CAkey", str(ca_key), "-CAcreateserial", "-out", str(cli_crt), "-days", "2", "-extfile", str(ext_cfg), "-extensions", "client_ext"])

    rogue_key = out_dir / "rogue.key"
    rogue_crt = out_dir / "rogue.pem"
    _run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(rogue_key), "-out", str(rogue_crt), "-days", "2", "-subj", "/CN=rogue-client"])

    return {
        "ca_cert": ca_crt,
        "ca_key": ca_key,
        "server_cert": srv_crt,
        "server_key": srv_key,
        "client_cert": cli_crt,
        "client_key": cli_key,
        "rogue_cert": rogue_crt,
        "rogue_key": rogue_key,
    }


def run_in_netns(python_code: str, *, env: dict[str, str] | None = None, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    """Run a Python script inside an isolated unprivileged user+network namespace with lo UP."""
    with tempfile.TemporaryDirectory(prefix="evg_netns_") as td:
        script = Path(td) / "netns_task.py"
        script.write_text(python_code, encoding="utf-8")
        cmd = [
            "unshare",
            "-Urn",
            "bash",
            "-ec",
            f"ip link set lo up && exec python3 -B {str(script)!r}",
        ]
        return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
