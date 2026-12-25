"""Android 0.3.x falls back to these two operations when the direct TLS path fails."""
import tempfile
import unittest
from unittest.mock import patch

from server.connect.app import create_app

HOST = "https://connect.test"
CSR = "-----BEGIN CERTIFICATE REQUEST-----\n" + "A"*1250 + "\n-----END CERTIFICATE REQUEST-----\n"
CERT = "-----BEGIN CERTIFICATE-----\nYWJj\n-----END CERTIFICATE-----\n"


class AndroidBootstrap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app = create_app(dict(state_dir=tmp.name, allowed_hosts=["connect.test"]))
        self.client = app.test_client()
        self.csrf = self.client.get('/api/session', base_url=HOST).json["csrf"]
        self.body = dict(token="EVN1-"+"t"*43, device="a"*32, csr=CSR)
        self.profile = dict(schema=1, server="195.209.211.163", identity="device-"+"a"*24,
                            account="f"*24, device_name="Устройство-1", device_number=1,
                            certificate=CERT, ca=CERT)

    def post(self, action="enroll", body=None, **headers):
        return self.client.post("/api/ikev2/"+action, base_url=HOST, json=body or self.body,
                                headers={"X-CSRF-Token": self.csrf, **headers})

    @patch("server.connect.app.ikev2_request")
    def test_scoped_profile(self, issuer):
        issuer.return_value = dict(ok=True, profile=dict(self.profile, secret="hidden"))
        result = self.post()
        issuer.assert_called_once_with("enroll",self.body)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json, dict(ok=True,profile=self.profile))
        self.assertIn("no-store", result.headers["Cache-Control"])

    @patch("server.connect.app.ikev2_request")
    def test_validate_before_forwarding(self, issuer):
        for body in [dict(token="bad"), dict(operation="other"), dict(csr=""),dict(device=None)]:
            self.assertEqual(self.post(body={**self.body,**body}).status_code,400)
        self.assertEqual(self.post("unsupported").status_code,404)
        self.assertEqual(self.post(**{"X-CSRF-Token":""}).status_code,403)
        self.assertEqual(self.post(Origin="https://other.test").status_code,403)
        self.assertEqual(self.post("device",dict(self.body)).status_code,400)
        issuer.assert_not_called()

    @patch("server.connect.app.ikev2_request")
    def test_rename_and_refusal(self, issuer):
        body = dict(token=self.body["token"],device=self.body["device"],name="Мой телефон")
        issuer.return_value = dict(ok=True,device=dict(number=1, name=body["name"],secret="hidden"))
        self.assertEqual(self.post("device",body).json,dict(ok=True,device=dict(number=1,name=body["name"])))
        issuer.assert_called_once_with("device",body)
        issuer.side_effect = PermissionError()
        self.assertEqual(self.post().status_code,403)
        issuer.side_effect = OSError()
        self.assertEqual(self.post().status_code,503)

    @patch("server.connect.app.ikev2_request")
    def test_wrong_issuer_output_is_not_returned(self, issuer):
        for change in (dict(server="untrusted"),dict(certificate=None),dict(ca="invalid")):
            issuer.return_value = dict(ok=True,profile={**self.profile,**change})
            self.assertEqual(self.post().status_code,503)
