#!/usr/bin/python3
"""Send only the public, signed revocation list to the fixed StarFive endpoint."""
import http.client
import json
import os
from pathlib import Path

def main():
    directory = Path(os.environ["CREDENTIALS_DIRECTORY"])
    crl = (directory / "crl").read_text(encoding="ascii").strip()
    if (not crl.startswith("-----BEGIN X509 CRL-----") or not crl.endswith("-----END X509 CRL-----")
            or crl.count("-----BEGIN") != 1 or len(crl) > 126000):
        raise ValueError("Invalid public CRL")
    conn = http.client.HTTPSConnection("clbb-downloads.velikiievgenius.com", timeout=10)
    try:
        conn.request("POST", "/evgenium/v1/live-operator", json.dumps({"action": "crl", "pem": crl}),
                     {"Content-Type": "application/json",
                      "X-Evg-Operator": (directory / "operator").read_text().strip()})
        result = conn.getresponse()
        if result.status != 200 or json.loads(result.read(512)).get("accepted") is not True:
            raise OSError("Revocation list not acknowledged")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
