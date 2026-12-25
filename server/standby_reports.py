#!/usr/bin/env python3
"""Independent, consent-only Android report inbox. No VPN issuer or account secrets."""
import base64
import datetime as dt
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time

from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import ExtendedKeyUsageOID
from android_reports import clean_android
import standby_live as live

ROOT = Path(__file__).resolve().parent
DATABASE = Path("/var/lib/evg-report-inbox/reports.sqlite3")
MAX_REPORT = 131072
MAX_DAY = 32 * 1024 * 1024
PREFIX = b"Evgenium Android support v1\n"
PATH = "/evgenium/v1/report"


class Rejected(Exception):
    pass


class Limit(Exception):
    pass


def key_bytes(certificate):
    return certificate.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def check_device(cert, ca, crl, now):
    cert.verify_directly_issued_by(ca)
    usage = cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
    if (cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
            or ExtendedKeyUsageOID.CLIENT_AUTH not in usage
            or not cert.extensions.get_extension_for_class(x509.KeyUsage).value.digital_signature
            or not isinstance(cert.public_key(), rsa.RSAPublicKey)
            or cert.public_key().key_size not in (3072, 4096)
            or not re.fullmatch(r"CN=device-[0-9a-f]{24}", cert.subject.rfc4514_string())
            or cert.not_valid_before_utc > now
            or crl.get_revoked_certificate_by_serial_number(cert.serial_number) is not None):
        raise Rejected()


def crl_path(root):
    cached = DATABASE.parent / "devices.crl" if root == ROOT else root / "updated.crl"
    return cached if cached.exists() else root / "devices.crl"


def update_crl(body, root=ROOT):
    if (set(body) != {"action", "pem"} or not isinstance(body["pem"], str)
            or len(body["pem"]) > 126000):
        raise ValueError("crl")
    ca = x509.load_pem_x509_certificate((root / "evgenium-ca.pem").read_bytes())
    current = x509.load_pem_x509_crl(crl_path(root).read_bytes())
    new = x509.load_pem_x509_crl(body["pem"].encode("ascii"))
    now = dt.datetime.now(dt.timezone.utc)
    if (new.issuer != ca.subject or not new.is_signature_valid(ca.public_key())
            or not current.last_update_utc <= new.last_update_utc <= now < new.next_update_utc):
        raise Rejected()
    if current.fingerprint(hashes.SHA256()) == new.fingerprint(hashes.SHA256()):
        return
    if current.last_update_utc == new.last_update_utc and any(
            new.get_revoked_certificate_by_serial_number(entry.serial_number) is None for entry in current):
        raise Rejected()
    target = DATABASE.parent / "devices.crl" if root == ROOT else root / "updated.crl"
    tmp = target.with_suffix(".tmp")
    tmp.write_bytes(new.public_bytes(serialization.Encoding.PEM))
    tmp.replace(target)


def authenticate(raw, encoded, signed, root=ROOT, *, purpose=PREFIX):
    """Only proof of possession of the currently authorized device key permits a write."""
    try:
        now = dt.datetime.now(dt.timezone.utc)
        ca = x509.load_pem_x509_certificate((root / "evgenium-ca.pem").read_bytes())
        crl = x509.load_pem_x509_crl(crl_path(root).read_bytes())
        if not (ca.not_valid_before_utc <= now < ca.not_valid_after_utc
                and crl.issuer == ca.subject and crl.last_update_utc <= now < crl.next_update_utc
                and crl.is_signature_valid(ca.public_key())):
            raise Rejected()
        cert = x509.load_der_x509_certificate(base64.b64decode(encoded, validate=True))
        check_device(cert, ca, crl, now)
        cert.public_key().verify(base64.b64decode(signed, validate=True), purpose + raw,
                                 padding.PKCS1v15(), hashes.SHA256())
        key_id = hashlib.sha256(key_bytes(cert)).hexdigest()
        replacement = None
        if cert.not_valid_after_utc <= now:
            # No grace period. A valid *already issued* certificate for this same
            # identity and key must be available locally. Never sign new certificates.
            # systemd flattens LoadCredential=renewed:/directory to renewed_<filename>.
            copy = root / "renewed" / (key_id + ".pem")
            if root == ROOT and "CREDENTIALS_DIRECTORY" in os.environ:
                copy = Path(os.environ["CREDENTIALS_DIRECTORY"]) / ("renewed_" + key_id + ".pem")
            if not copy.exists():
                raise Rejected()
            current = x509.load_pem_x509_certificate(copy.read_bytes())
            check_device(current, ca, crl, now)
            if (current.subject != cert.subject or key_bytes(current) != key_bytes(cert)
                    or current.not_valid_after_utc <= now):
                raise Rejected()
            replacement = current.public_bytes(serialization.Encoding.PEM).decode("ascii")
        return key_id, replacement
    except (ValueError, TypeError, InvalidSignature, UnsupportedAlgorithm,
            x509.ExtensionNotFound, x509.DuplicateExtension) as exc:
        raise Rejected() from exc


def sanitize(raw):
    obj = json.loads(raw)
    if not isinstance(obj, dict) or type(obj.get("report_id")) is not str:
        raise ValueError("report")
    clean = clean_android(obj)
    status = obj.get("delivery", {})
    if not isinstance(status, dict):
        raise ValueError("delivery")
    clean["delivery"] = {}
    for key, allowed in (
        ("primary", {"timeout", "tls", "http", "network", "certificate", "other", "ack", "dns"}),
        ("certificate", {"expired", "not_yet_valid", "valid", "missing"}),
        ("renewal", {"none", "ok", "timeout", "tls", "http", "network", "certificate",
                     "other", "auth", "dns", "keystore", "profile", "storage"}),
        ("network", {"wifi", "cellular", "other", "unknown"}),
    ):
        if key in status:
            if status[key] not in allowed:
                raise ValueError("category")
            clean["delivery"][key] = status[key]
    return clean


def connect(path):
    db = sqlite3.connect(path, timeout=4)
    db.execute("PRAGMA secure_delete=ON")
    db.execute("CREATE TABLE IF NOT EXISTS reports (report_id TEXT PRIMARY KEY,"
               " received INTEGER, signer TEXT, payload BLOB)")
    db.execute("CREATE INDEX IF NOT EXISTS recent ON reports(received)")
    return db


def prune(db, now):
    db.execute("DELETE FROM reports WHERE received <= ?", (now - 7*86400,))


def save(db, signer, report, now):
    payload = json.dumps(report, separators=(",", ":"), allow_nan=False).encode()
    report_id = report["report_id"]
    with db:
        db.execute("BEGIN IMMEDIATE")
        prune(db, now)
        old = db.execute("SELECT signer FROM reports WHERE report_id=?", (report_id,)).fetchone()
        if old:
            if old[0] != signer:
                raise Rejected()
            return
        if db.execute("SELECT count(*) FROM reports WHERE signer=? AND received>?",
                      (signer, now-3600)).fetchone()[0] >= 6:
            raise Limit()
        if db.execute("SELECT coalesce(sum(length(payload)),0) FROM reports WHERE received>?",
                      (now-86400,)).fetchone()[0] + len(payload) > MAX_DAY:
            raise Limit()
        db.execute("INSERT INTO reports VALUES (?,?,?,?)", (report_id, now, signer, payload))


class Inbox(HTTPServer):
    def service_actions(self):
        self.tickets.expire()
        if time.monotonic() >= self.next_prune:
            with self.db:
                prune(self.db, int(time.time()))
            self.next_prune = time.monotonic() + 1800


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        self.request.settimeout(8)
        super().setup()

    def reply(self, code, body=None):
        data = json.dumps(body or {"accepted": False}, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path not in (PATH, live.PATH, live.OPERATOR):
            return self.reply(404)
        try:
            if (self.headers.get_content_type() != "application/json"
                    or self.headers.get("Transfer-Encoding")
                    or len(self.headers.get_all("Content-Length", [])) != 1):
                return self.reply(400)
            n = int(self.headers["Content-Length"])
            if not 0 < n <= (2048 if self.path == live.PATH else MAX_REPORT):
                return self.reply(413)
            raw = self.rfile.read(n)
            if len(raw) != n:
                return self.reply(400)
            if self.path == live.OPERATOR:
                credential = self.headers.get("X-Evg-Operator", "")
                if not self.server.operator or not secrets.compare_digest(self.server.operator, credential):
                    raise Rejected()
                body = json.loads(raw)
                if isinstance(body, dict) and body.get("action") == "crl":
                    update_crl(body)
                    return self.reply(200, {"accepted": True})
                return self.reply(200, self.server.tickets.operator(body))
            signer, replacement = authenticate(
                raw, self.headers.get("X-Evg-Device", ""), self.headers.get("X-Evg-Proof", ""),
                purpose=live.PREFIX if self.path == live.PATH else PREFIX)
            if self.path == live.PATH:
                return self.reply(200, self.server.tickets.handle(signer, json.loads(raw)))
            report = sanitize(raw)
            save(self.server.db, signer, report, int(time.time()))
            result = {"accepted": True, "report_id": report["report_id"]}
            if replacement:
                result["renewed_certificate"] = replacement
            return self.reply(200, result)
        except (Rejected, UnsupportedAlgorithm, InvalidSignature):
            return self.reply(403)
        except live.Closed:
            return self.reply(404)
        except live.Busy:
            return self.reply(409)
        except Limit:
            return self.reply(429)
        except (ValueError, KeyError, TypeError, OverflowError, AttributeError, RecursionError):
            return self.reply(400)
        except (sqlite3.Error, OSError):
            return self.reply(503)


if __name__ == "__main__":
    with Inbox(("127.0.0.1", 9632), Handler) as httpd:
        httpd.db = connect(DATABASE)
        key = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "operator"
        httpd.operator = key.read_text().strip()
        if not re.fullmatch("[a-f0-9]{64}", httpd.operator):
            raise RuntimeError("operator configuration")
        httpd.tickets = live.Tickets(Path("/run/evg-report-inbox/active.json"))
        httpd.next_prune = 0
        httpd.serve_forever()
