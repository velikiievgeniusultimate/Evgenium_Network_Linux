"""Independent test CA. No live credentials, devices or network required."""
import base64
import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import time
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import ExtendedKeyUsageOID
import standby_reports as srv


class InboxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.issuer = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        cls.device = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        cls.now = dt.datetime.now(dt.timezone.utc)
        cls.name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "test root")])
        cls.root = (x509.CertificateBuilder().subject_name(cls.name).issuer_name(cls.name)
                    .public_key(cls.issuer.public_key()).serial_number(42)
                    .not_valid_before(cls.now - dt.timedelta(days=90))
                    .not_valid_after(cls.now + dt.timedelta(days=90))
                    .add_extension(x509.BasicConstraints(True, None), True)
                    .sign(cls.issuer, hashes.SHA256()))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        (self.folder / "renewed").mkdir()
        (self.folder / "evgenium-ca.pem").write_bytes(self.root.public_bytes(ser.Encoding.PEM))
        self.crl()
        self.body = {"schema": 1, "event": "support_bundle", "manager": "0.3.2",
                     "report_id": "f"*32, "system": "android", "architecture": "aarch64",
                     "consent": True, "time": 0, "android": {"sdk": 35, "manufacturer": "test",
                     "model": "device", "outcome": "incomplete"},
                     "delivery": {"certificate":"expired","renewal":"timeout","network":"cellular"}}

    def crl(self, serial=None):
        builder = (x509.CertificateRevocationListBuilder().issuer_name(self.name)
                   .last_update(self.now-dt.timedelta(minutes=5))
                   .next_update(self.now+dt.timedelta(days=30)))
        if serial:
            builder = builder.add_revoked_certificate(x509.RevokedCertificateBuilder()
                       .serial_number(serial).revocation_date(self.now).build())
        (self.folder / "devices.crl").write_bytes(
            builder.sign(self.issuer,hashes.SHA256()).public_bytes(ser.Encoding.PEM))

    def cert(self, serial, days, label="1"):
        cn = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "device-"+label*24)])
        return (x509.CertificateBuilder().issuer_name(self.name).subject_name(cn)
                .serial_number(serial).not_valid_before(self.now-dt.timedelta(days=29))
                .not_valid_after(self.now+dt.timedelta(days=days)).public_key(self.device.public_key())
                .add_extension(x509.BasicConstraints(False,None),True)
                .add_extension(x509.KeyUsage(True,False,False,False,False,False,False,False,False),True)
                .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]),False)
                .sign(self.issuer,hashes.SHA256()))

    def authenticate(self, cert, tamper=False):
        data = json.dumps(self.body).encode()
        proof = self.device.sign(srv.PREFIX+data, padding.PKCS1v15(),hashes.SHA256())
        encoded = base64.b64encode(cert.public_bytes(ser.Encoding.DER))
        return srv.authenticate(data + (b" " if tamper else b""), encoded,
                                base64.b64encode(proof), self.folder)

    def test_signed_receipt_and_tamper(self):
        valid = self.cert(10, 5)
        self.assertIsNone(self.authenticate(valid)[1])
        with self.assertRaises(srv.Rejected):
            self.authenticate(valid, True)
        self.crl(10)
        with self.assertRaises(srv.Rejected):
            self.authenticate(valid)

    def test_renewal_must_already_exist_match_and_be_valid(self):
        expired = self.cert(11,-1)
        with self.assertRaises(srv.Rejected):
            self.authenticate(expired)
        path = self.folder/"renewed"/(hashlib.sha256(srv.key_bytes(expired)).hexdigest()+".pem")
        for cert in (self.cert(12,-1),self.cert(13,1,"2")):
            path.write_bytes(cert.public_bytes(ser.Encoding.PEM))
            with self.assertRaises(srv.Rejected):
                self.authenticate(expired)
        current = self.cert(14,20)
        path.write_bytes(current.public_bytes(ser.Encoding.PEM))
        self.assertEqual(self.authenticate(expired)[1],path.read_text())
        self.crl(14)
        with self.assertRaises(srv.Rejected):
            self.authenticate(expired)

    def test_allowlist_and_consent(self):
        self.body.update(token="secret", local_identity="secret")
        self.body["delivery"]["raw"]="secret"
        self.assertNotIn("secret",json.dumps(srv.sanitize(json.dumps(self.body))))
        self.body["consent"]=False
        with self.assertRaises(ValueError):
            srv.sanitize(json.dumps(self.body))

    def test_quota_idempotence_and_cleanup(self):
        db=srv.connect(":memory:")
        self.addCleanup(db.close)
        for i in range(6):
            self.body["report_id"]=str(i)*32
            srv.save(db,"one",self.body,10)
            srv.save(db,"one",self.body,10)
        with self.assertRaises(srv.Rejected):
            srv.save(db,"another",self.body,10)
        self.body["report_id"]="7"*32
        with self.assertRaises(srv.Limit):
            srv.save(db,"one",self.body,10)
        srv.prune(db,10+86400*7)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM reports").fetchone()[0],0)


    def test_reject_stale_crl_and_cross_purpose(self):
        valid = self.cert(10, 5)
        original = (self.folder/"devices.crl").read_text()
        data = b"{}"
        proof = self.device.sign(srv.PREFIX + data, padding.PKCS1v15(), hashes.SHA256())
        encoded = base64.b64encode(valid.public_bytes(ser.Encoding.DER))
        with self.assertRaises(srv.Rejected):
            srv.authenticate(data, encoded, base64.b64encode(proof), self.folder, purpose=srv.live.PREFIX)
        self.crl(10)
        revoked = (self.folder/"devices.crl").read_text()
        (self.folder/"devices.crl").write_text(original)
        srv.update_crl(dict(action="crl", pem=revoked), self.folder)
        with self.assertRaises(srv.Rejected):
            self.authenticate(valid)
        with self.assertRaises(srv.Rejected):
            srv.update_crl(dict(action="crl", pem=original), self.folder)


class TicketTest(unittest.TestCase):
    def setUp(self):
        self.open = dict(action="open", nonce="a"*32, consent=True, at=int(time.time()))
        self.cases = srv.live.Tickets()
        self.id = self.cases.handle("device", self.open)["id"]
        self.pulse = dict(action="pulse", id=self.id, seq=1, at=int(time.time()),
                          sample=dict(running=False, verified=False, diagnosing=False,
                                      network="wifi", route="none"))

    def test_consent_scope_and_replay(self):
        for bad in [dict(consent=False), dict(token="no"), dict(at=0)]:
            with self.assertRaises(ValueError):
                self.cases.handle("other", {**self.open, **bad})
        with self.assertRaises(srv.live.Closed):
            self.cases.handle("other", self.pulse)
        for k, v in [("network","arbitrary"),("raw","secret"),("rx",-1),("route","remote")]:
            with self.assertRaises(ValueError):
                self.cases.handle("device",{**self.pulse,"sample":{**self.pulse["sample"],k:v}})
        self.cases.handle("device",self.pulse)
        with self.assertRaises(ValueError):
            self.cases.handle("device",self.pulse)
        self.assertEqual(set(self.cases.rows()[0]), {"id","platform","sample","seen"})
        self.cases.handle("device", dict(action="close", id=self.id, seq=2, at=int(time.time())))
        self.assertFalse(self.cases.rows())
        with self.assertRaises(srv.live.Busy):
            self.cases.handle("device", self.open)

    def test_operator_and_timeout(self):
        with self.assertRaises(ValueError):
            self.cases.operator(dict(action="join",id=self.id))
        self.cases.operator(dict(action="close", id=self.id))
        with self.assertRaises(srv.live.Closed):
            self.cases.handle("device", self.pulse)
        self.cases.handle("device", {**self.open, "nonce":"b"*32})
        with patch("time.monotonic",return_value=time.monotonic()+46):
            self.assertFalse(self.cases.operator(dict(action="list"))["tickets"])

    def test_heartbeat_does_not_extend_consent(self):
        now = time.monotonic()
        for seq in range(1, 45):
            with patch("time.monotonic",return_value=now+40*seq):
                self.cases.handle("device", dict(self.pulse,seq=seq))
        with patch("time.monotonic",return_value=now+1801):
            self.assertFalse(self.cases.operator(dict(action="list"))["tickets"])


if __name__ == "__main__":
    unittest.main()
