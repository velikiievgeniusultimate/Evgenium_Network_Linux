"""Foreground Android telemetry only. No shell, persistent history or VPN token."""
import json
import re
import secrets
import time

PREFIX = b"Evgenium Android live v1\n"
PATH = "/evgenium/v1/live"
OPERATOR = "/evgenium/v1/live-operator"
TTL, HEARTBEAT, SKEW = 1800, 45, 180
FIELDS = {"running", "verified", "diagnosing", "network", "route", "mtu",
          "dns_servers", "validated", "rx", "tx"}


class Closed(Exception):
    pass


class Busy(Exception):
    pass


def sample(value):
    if (not isinstance(value, dict) or set(value) - FIELDS
            or not {"network", "route", "running", "verified", "diagnosing"} <= set(value)):
        raise ValueError("fields")
    for k, v in value.items():
        if k == "network":
            if v not in ("wifi", "cellular", "other", "unknown"):
                raise ValueError("network")
        elif k == "route":
            if v not in ("none", "ru-udp", "ee-tls", "ee-evgt", "ee-evgt-ru"):
                raise ValueError("route")
        elif k in ("mtu", "dns_servers", "rx", "tx"):
            limit = {"mtu": 65535, "dns_servers": 64}.get(k, 2**63 - 1)
            if type(v) is not int or not 0 <= v <= limit:
                raise ValueError("range")
        elif type(v) is not bool:
            raise ValueError("state")
    return value


class Tickets:
    """Single-threaded inbox. Monotonic deadlines are independent of client clocks."""
    def __init__(self, path=None):
        self.path = path
        self.active = {}
        self.recent = {}
        self.publish()

    def publish(self):
        if self.path:
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(self.rows()))
            temp.replace(self.path)

    def rows(self):
        return [dict(id=k, platform="android", seen=v["seen"], sample=v["sample"])
                for k, v in self.active.items()]

    def expire(self):
        now = time.monotonic()
        old = [k for k, v in self.active.items() if min(v["end"], v["pulse"]) <= now]
        for k in old:
            del self.active[k]
        if old:
            self.publish()
        self.recent = {k: v for k, v in self.recent.items() if v > now}

    def operator(self, body):
        self.expire()
        if body == {"action": "list"}:
            return {"tickets": self.rows()}
        if (isinstance(body, dict) and set(body) == {"action", "id"}
                and body["action"] == "close" and isinstance(body["id"], str)):
            if not self.active.pop(body["id"], None):
                raise Closed()
            self.publish()
            return {"closed": True}
        raise ValueError("operation")

    def handle(self, signer, body):
        self.expire()
        now, wall = time.monotonic(), int(time.time())
        if (not isinstance(body, dict) or type(body.get("at")) is not int
                or abs(wall - body["at"]) > SKEW):
            raise ValueError("time")
        action = body.get("action")
        if action == "open":
            if (set(body) != {"action", "at", "nonce", "consent"} or body["consent"] is not True
                    or not isinstance(body["nonce"], str)
                    or not re.fullmatch("[0-9a-f]{32}", body["nonce"])):
                raise ValueError("consent")
            key = (signer, body["nonce"])
            if (key in self.recent or len(self.active) >= 16 or len(self.recent) >= 512
                    or any(v["signer"] == signer for v in self.active.values())
                    or sum(k[0] == signer for k in self.recent) >= 12):
                raise Busy()
            self.recent[key] = now + 2*SKEW + 1
            ticket = "sf-" + secrets.token_hex(8)
            self.active[ticket] = dict(signer=signer, seq=0, end=now+TTL,
                                       pulse=now+HEARTBEAT, seen=wall, sample={})
            self.publish()
            return {"id": ticket, "ttl": TTL}
        fields = {"action", "at", "id", "seq"}
        if (action not in ("pulse", "close") or not isinstance(body.get("id"), str)
                or set(body) != (fields | {"sample"} if action == "pulse" else fields)):
            raise ValueError("operation")
        item = self.active.get(body["id"])
        if not item or item["signer"] != signer:
            raise Closed()
        if type(body["seq"]) is not int or not item["seq"] < body["seq"] <= 10000:
            raise ValueError("order")
        if action == "close":
            del self.active[body["id"]]
            self.publish()
            return {"closed": True}
        item.update(sample=sample(body["sample"]), seq=body["seq"],
                    pulse=now+HEARTBEAT, seen=wall)
        self.publish()
        return {"ok": True, "id": body["id"]}
