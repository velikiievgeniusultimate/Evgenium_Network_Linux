#!/usr/bin/env python3
from __future__ import annotations

import argparse

import fcntl

import base64

import concurrent.futures

import contextlib

import hashlib

import ipaddress

import json

import os

import pwd

import pathlib

import random

import signal

import struct

import re

import shutil

import socket

import ssl
import stat

import subprocess

import sys

import tarfile

import tempfile

import time

import urllib.error

import urllib.parse

import urllib.request

import zipfile

from typing import NoReturn

MANAGER_VERSION = "0.7.3"
PUBLIC_PORT_PY_B64 = (
    'IiIiRXZnZW5pdW0gcHVibGljIHBvcnQgY2xpZW50LiBUaGUgcGFyZW50IG93bnMgdGhlIGNvbnRyb2wgY2hhbm5lbCB2aWEg'
    'c3RkaW4uIiIiCmltcG9ydCBhc3luY2lvCmltcG9ydCBjb250ZXh0bGliCmltcG9ydCBqc29uCmltcG9ydCBvcwppbXBvcnQg'
    'c29ja2V0CmltcG9ydCBzc2wKaW1wb3J0IHN0cnVjdAppbXBvcnQgc3lzCmltcG9ydCB0aHJlYWRpbmcKCkhPU1QgPSAnY29u'
    'bmVjdC52ZWxpa2lpZXZnZW5pdXMuY29tJwpQVUJMSUNfSVAgPSAnMTk1LjIwOS4yMTEuMTYzJwpQQVRIID0gJy9hcGkvcHVi'
    'bGljLXBvcnQvdHVubmVsJwpVUEdSQURFID0gJ2V2Z2VuaXVtLXBvcnQtdjEnCgoKYXN5bmMgZGVmIHNlbmQod3JpdGVyLCBk'
    'YXRhKToKICAgIHdyaXRlci53cml0ZShkYXRhKQogICAgYXdhaXQgd3JpdGVyLmRyYWluKCkKCgphc3luYyBkZWYgbWVzc2Fn'
    'ZSh3cml0ZXIsIHZhbHVlKToKICAgIGF3YWl0IHNlbmQod3JpdGVyLCBqc29uLmR1bXBzKHZhbHVlLCBzZXBhcmF0b3JzPSgn'
    'LCcsICc6JykpLmVuY29kZSgpICsgYidcbicpCgoKYXN5bmMgZGVmIHJlY2VpdmUocmVhZGVyKToKICAgIGxpbmUgPSBhd2Fp'
    'dCByZWFkZXIucmVhZGxpbmUoKQogICAgaWYgbm90IGxpbmUgb3IgbGVuKGxpbmUpID4gMTAyNDoKICAgICAgICByYWlzZSBD'
    'b25uZWN0aW9uRXJyb3IoJ2NvbnRyb2wgY2hhbm5lbCBjbG9zZWQnKQogICAgcmV0dXJuIGpzb24ubG9hZHMobGluZSkKCgph'
    'c3luYyBkZWYgZnJhbWUod3JpdGVyLCBwYXlsb2FkKToKICAgIGF3YWl0IHNlbmQod3JpdGVyLCBzdHJ1Y3QucGFjaygnIUgn'
    'LCBsZW4ocGF5bG9hZCkpICsgcGF5bG9hZCkKCgphc3luYyBkZWYgcmVhZF9mcmFtZShyZWFkZXIpOgogICAgbGVuZ3RoLCA9'
    'IHN0cnVjdC51bnBhY2soJyFIJywgYXdhaXQgcmVhZGVyLnJlYWRleGFjdGx5KDIpKQogICAgcmV0dXJuIGF3YWl0IHJlYWRl'
    'ci5yZWFkZXhhY3RseShsZW5ndGgpCgoKYXN5bmMgZGVmIHRjcF9icmlkZ2UocmF3X3JlYWRlciwgcmF3X3dyaXRlciwgdHVu'
    'bmVsX3JlYWRlciwgdHVubmVsX3dyaXRlcik6CiAgICBhc3luYyBkZWYgdXBsb2FkKCk6CiAgICAgICAgd2hpbGUgVHJ1ZToK'
    'ICAgICAgICAgICAgYmxvY2sgPSBhd2FpdCByYXdfcmVhZGVyLnJlYWQoMzI3NjgpCiAgICAgICAgICAgIGF3YWl0IGZyYW1l'
    'KHR1bm5lbF93cml0ZXIsIGJsb2NrKQogICAgICAgICAgICBpZiBub3QgYmxvY2s6CiAgICAgICAgICAgICAgICByZXR1cm4K'
    'CiAgICBhc3luYyBkZWYgZG93bmxvYWQoKToKICAgICAgICB3aGlsZSBUcnVlOgogICAgICAgICAgICBibG9jayA9IGF3YWl0'
    'IHJlYWRfZnJhbWUodHVubmVsX3JlYWRlcikKICAgICAgICAgICAgaWYgbm90IGJsb2NrOgogICAgICAgICAgICAgICAgcmF3'
    'X3dyaXRlci53cml0ZV9lb2YoKQogICAgICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgICAgIGF3YWl0IHNlbmQocmF3X3dy'
    'aXRlciwgYmxvY2spCgogICAgdGFza3MgPSBbYXN5bmNpby5jcmVhdGVfdGFzayhmKCkpIGZvciBmIGluICh1cGxvYWQsIGRv'
    'd25sb2FkKV0KICAgIHRyeToKICAgICAgICBhd2FpdCBhc3luY2lvLmdhdGhlcigqdGFza3MpCiAgICBmaW5hbGx5OgogICAg'
    'ICAgIGZvciB0YXNrIGluIHRhc2tzOgogICAgICAgICAgICB0YXNrLmNhbmNlbCgpCiAgICAgICAgcmF3X3dyaXRlci5jbG9z'
    'ZSgpCiAgICAgICAgdHVubmVsX3dyaXRlci5jbG9zZSgpCiAgICAgICAgYXdhaXQgYXN5bmNpby5nYXRoZXIoKnRhc2tzLCBy'
    'ZXR1cm5fZXhjZXB0aW9ucz1UcnVlKQoKCmFzeW5jIGRlZiBjaGFubmVsKGN0eCwgcmVxdWVzdCk6CiAgICByZWFkZXIsIHdy'
    'aXRlciA9IGF3YWl0IGFzeW5jaW8ub3Blbl9jb25uZWN0aW9uKEhPU1QsIDQ0Mywgc3NsPWN0eCwgc2VydmVyX2hvc3RuYW1l'
    'PUhPU1QsIGxpbWl0PTgxOTIpCiAgICB0cnk6CiAgICAgICAgaGVhZGVycyA9IGYnR0VUIHtQQVRIfSBIVFRQLzEuMVxyXG5I'
    'b3N0OiB7SE9TVH1cclxuQ29ubmVjdGlvbjogVXBncmFkZVxyXG5VcGdyYWRlOiB7VVBHUkFERX1cclxuXHJcbicKICAgICAg'
    'ICBhd2FpdCBzZW5kKHdyaXRlciwgaGVhZGVycy5lbmNvZGUoJ2FzY2lpJykpCiAgICAgICAgcmVwbHkgPSBhd2FpdCByZWFk'
    'ZXIucmVhZHVudGlsKGInXHJcblxyXG4nKQogICAgICAgIGlmIHJlcGx5LnNwbGl0KGInICcsIDIpWzFdICE9IGInMTAxJzoK'
    'ICAgICAgICAgICAgcmFpc2UgQ29ubmVjdGlvbkVycm9yKCfQodC10YDQstC40YEg0L7RgtC60YDRi9GC0LjRjyDQv9C+0YDR'
    'gtC+0LIg0L3QtdC00L7RgdGC0YPQv9C10L0uJykKICAgICAgICBhd2FpdCBtZXNzYWdlKHdyaXRlciwgcmVxdWVzdCkKICAg'
    'ICAgICByZXR1cm4gcmVhZGVyLCB3cml0ZXIKICAgIGV4Y2VwdCBCYXNlRXhjZXB0aW9uOgogICAgICAgIHdyaXRlci5jbG9z'
    'ZSgpCiAgICAgICAgcmFpc2UKCgphc3luYyBkZWYgc2VydmVfcGVlcihjdHgsIGluc3RydWN0aW9uLCBsb2NhbCk6CiAgICBy'
    'ZWFkZXIsIHdyaXRlciA9IGF3YWl0IGFzeW5jaW8ud2FpdF9mb3IoY2hhbm5lbChjdHgsIHsnam9pbic6IGluc3RydWN0aW9u'
    'Wydqb2luJ119KSwgOCkKICAgIHRyeToKICAgICAgICBpZiBpbnN0cnVjdGlvblsncHJvdG9jb2wnXSA9PSAndGNwJzoKICAg'
    'ICAgICAgICAgbG9jYWxfcmVhZGVyLCBsb2NhbF93cml0ZXIgPSBhd2FpdCBhc3luY2lvLndhaXRfZm9yKGFzeW5jaW8ub3Bl'
    'bl9jb25uZWN0aW9uKCcxMjcuMC4wLjEnLCBsb2NhbCksIDUpCiAgICAgICAgICAgIGF3YWl0IHRjcF9icmlkZ2UobG9jYWxf'
    'cmVhZGVyLCBsb2NhbF93cml0ZXIsIHJlYWRlciwgd3JpdGVyKQogICAgICAgIGVsc2U6CiAgICAgICAgICAgIGxvb3AgPSBh'
    'c3luY2lvLmdldF9ydW5uaW5nX2xvb3AoKQogICAgICAgICAgICB3aXRoIHNvY2tldC5zb2NrZXQoc29ja2V0LkFGX0lORVQs'
    'IHNvY2tldC5TT0NLX0RHUkFNKSBhcyB1ZHA6CiAgICAgICAgICAgICAgICB1ZHAuY29ubmVjdCgoJzEyNy4wLjAuMScsIGxv'
    'Y2FsKSkKICAgICAgICAgICAgICAgIHVkcC5zZXRibG9ja2luZyhGYWxzZSkKCiAgICAgICAgICAgICAgICBhc3luYyBkZWYg'
    'cmVzcG9uc2VzKCk6CiAgICAgICAgICAgICAgICAgICAgd2hpbGUgVHJ1ZToKICAgICAgICAgICAgICAgICAgICAgICAgYXdh'
    'aXQgZnJhbWUod3JpdGVyLCBhd2FpdCBsb29wLnNvY2tfcmVjdih1ZHAsIDY1NTM1KSkKCiAgICAgICAgICAgICAgICByZXNw'
    'b25kZXIgPSBhc3luY2lvLmNyZWF0ZV90YXNrKHJlc3BvbnNlcygpKQogICAgICAgICAgICAgICAgdHJ5OgogICAgICAgICAg'
    'ICAgICAgICAgIHdoaWxlIFRydWU6CiAgICAgICAgICAgICAgICAgICAgICAgIGF3YWl0IGxvb3Auc29ja19zZW5kYWxsKHVk'
    'cCwgYXdhaXQgcmVhZF9mcmFtZShyZWFkZXIpKQogICAgICAgICAgICAgICAgZmluYWxseToKICAgICAgICAgICAgICAgICAg'
    'ICByZXNwb25kZXIuY2FuY2VsKCkKICAgICAgICAgICAgICAgICAgICBhd2FpdCBhc3luY2lvLmdhdGhlcihyZXNwb25kZXIs'
    'IHJldHVybl9leGNlcHRpb25zPVRydWUpCiAgICBmaW5hbGx5OgogICAgICAgIHdyaXRlci5jbG9zZSgpCgoKYXN5bmMgZGVm'
    'IG9wZW5fcG9ydCh0b2tlbiwgZGV2aWNlLCBsb2NhbCwgcHJvdG9jb2wsIHJlYWR5KToKICAgIGlmIHR5cGUobG9jYWwpIGlz'
    'IG5vdCBpbnQgb3Igbm90IDEgPD0gbG9jYWwgPD0gNjU1MzUgb3IgcHJvdG9jb2wgbm90IGluICgndGNwJywndWRwJywnYm90'
    'aCcpOgogICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ9Cj0LrQsNC20LjRgtC1INC70L7QutCw0LvRjNC90YvQuSDQv9C+0YDR'
    'giDQvtGCIDEg0LTQviA2NTUzNS4nKQogICAgY3R4ID0gc3NsLmNyZWF0ZV9kZWZhdWx0X2NvbnRleHQoKQogICAgcmVhZGVy'
    'LCB3cml0ZXIgPSBhd2FpdCBhc3luY2lvLndhaXRfZm9yKGNoYW5uZWwoY3R4LCBkaWN0KHRva2VuPXRva2VuLCBkZXZpY2U9'
    'ZGV2aWNlLCBwcm90b2NvbD1wcm90b2NvbCkpLCAxMikKICAgIHBlZXJzID0gc2V0KCkKCiAgICBhc3luYyBkZWYgcmVsYXko'
    'aW5zdHJ1Y3Rpb24pOgogICAgICAgIHdpdGggY29udGV4dGxpYi5zdXBwcmVzcyhPU0Vycm9yLCBFT0ZFcnJvciwgVmFsdWVF'
    'cnJvciwgYXN5bmNpby5UaW1lb3V0RXJyb3IpOgogICAgICAgICAgICBhd2FpdCBzZXJ2ZV9wZWVyKGN0eCwgaW5zdHJ1Y3Rp'
    'b24sIGxvY2FsKQoKICAgIHRyeToKICAgICAgICByZXBseSA9IGF3YWl0IGFzeW5jaW8ud2FpdF9mb3IocmVjZWl2ZShyZWFk'
    'ZXIpLCAxMCkKICAgICAgICBwb3J0ID0gcmVwbHkuZ2V0KCdwb3J0JykKICAgICAgICBpZiB0eXBlKHBvcnQpIGlzIG5vdCBp'
    'bnQgb3Igbm90IDMyMDAwIDw9IHBvcnQgPD0gMzIxOTk6CiAgICAgICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoeydkZW5pZWQn'
    'OifQotC+0LrQtdC9INC40LvQuCDRg9GB0YLRgNC+0LnRgdGC0LLQviDQvdC1INC/0L7QtNGC0LLQtdGA0LbQtNC10L3Riy4n'
    'LCAnYnVzeSc6J9CU0LvRjyDRg9GB0YLRgNC+0LnRgdGC0LLQsCDRg9C20LUg0L7RgtC60YDRi9GCINC/0L7RgNGCINC40LvQ'
    'uCDQtNC+0YHRgtC40LPQvdGD0YIg0LvQuNC80LjRgi4nfS5nZXQocmVwbHkuZ2V0KCdlcnJvcicpLCAnSFNWRFMg0L3QtSDR'
    'gdC80L7QsyDQvtGC0LrRgNGL0YLRjCDQv9C+0YDRgi4nKSkKICAgICAgICByZWFkeShmJ3tQVUJMSUNfSVB9Ontwb3J0fScp'
    'CiAgICAgICAgd2hpbGUgVHJ1ZToKICAgICAgICAgICAgaXRlbSA9IGF3YWl0IGFzeW5jaW8ud2FpdF9mb3IocmVjZWl2ZShy'
    'ZWFkZXIpLCA0NSkKICAgICAgICAgICAgaWYgaXRlbS5nZXQoJ3BpbmcnKToKICAgICAgICAgICAgICAgIGF3YWl0IG1lc3Nh'
    'Z2Uod3JpdGVyLCB7J3BvbmcnOiBUcnVlfSkKICAgICAgICAgICAgZWxpZiBsZW4ocGVlcnMpIDwgNjQ6CiAgICAgICAgICAg'
    'ICAgICB0YXNrID0gYXN5bmNpby5jcmVhdGVfdGFzayhyZWxheShpdGVtKSkKICAgICAgICAgICAgICAgIHBlZXJzLmFkZCh0'
    'YXNrKQogICAgICAgICAgICAgICAgdGFzay5hZGRfZG9uZV9jYWxsYmFjayhwZWVycy5kaXNjYXJkKQogICAgZmluYWxseToK'
    'ICAgICAgICB3cml0ZXIuY2xvc2UoKQogICAgICAgIGZvciB0YXNrIGluIHBlZXJzOgogICAgICAgICAgICB0YXNrLmNhbmNl'
    'bCgpCiAgICAgICAgYXdhaXQgYXN5bmNpby5nYXRoZXIoKnBlZXJzLCByZXR1cm5fZXhjZXB0aW9ucz1UcnVlKQoKCmRlZiBy'
    'dW5fb3duZWQodG9rZW4sIGRldmljZSwgcG9ydCwgcHJvdG9jb2wpOgogICAgZGVmIHdhdGNoX3BhcmVudCgpOgogICAgICAg'
    'IHN5cy5zdGRpbi5idWZmZXIucmVhZCgxKQogICAgICAgIG9zLl9leGl0KDApCgogICAgdGhyZWFkaW5nLlRocmVhZCh0YXJn'
    'ZXQ9d2F0Y2hfcGFyZW50LCBkYWVtb249VHJ1ZSkuc3RhcnQoKQogICAgYXN5bmNpby5ydW4ob3Blbl9wb3J0KHRva2VuLCBk'
    'ZXZpY2UsIHBvcnQsIHByb3RvY29sLCBsYW1iZGEgYWRkcmVzczogcHJpbnQoYWRkcmVzcywgZmx1c2g9VHJ1ZSkpKQoKCmlm'
    'IF9fbmFtZV9fID09ICdfX21haW5fXyc6CiAgICB0cnk6CiAgICAgICAgdmFsdWUgPSBqc29uLmxvYWRzKHN5cy5zdGRpbi5i'
    'dWZmZXIucmVhZGxpbmUoMjA0OCkpCiAgICAgICAgcnVuX293bmVkKHZhbHVlWyd0b2tlbiddLCB2YWx1ZVsnZGV2aWNlJ10s'
    'IHZhbHVlWydwb3J0J10sIHZhbHVlWydwcm90b2NvbCddKQogICAgZXhjZXB0IChWYWx1ZUVycm9yLCBLZXlFcnJvciwgT1NF'
    'cnJvciwgRU9GRXJyb3IsIGFzeW5jaW8uVGltZW91dEVycm9yKSBhcyBlcnJvcjoKICAgICAgICBwcmludChzdHIoZXJyb3Ip'
    'IGlmIGlzaW5zdGFuY2UoZXJyb3IsIFZhbHVlRXJyb3IpIGVsc2UgJ9Ch0LLRj9C30Ywg0YEgSFNWRFMg0L/RgNC10YDQstCw'
    '0L3QsC4nLCBmaWxlPXN5cy5zdGRlcnIsIGZsdXNoPVRydWUpCiAgICAgICAgc3lzLmV4aXQoMSkK'
)

SAFE_XRAY_VERSION = "26.7.28"

SETTINGS = pathlib.Path("/etc/vpn-manager/settings.json")

STATE = pathlib.Path("/var/lib/vpn-manager/state.json")

RUNTIME_DIR = pathlib.Path("/run/vpn-manager")

RUNTIME_CONFIG = RUNTIME_DIR / "policy.json"

XRAY = pathlib.Path("/opt/vpn-manager/bin/xray")

XRAY_PREVIOUS = pathlib.Path("/opt/vpn-manager/bin/xray.previous")

SERVICE = "evgenium-policy.service"

PLASMOID_ID = "com.evgenium.network"

APP_ICON_SVG = r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><title>EvgeniumVPN</title><rect x="8" y="8" width="496" height="496" rx="96" fill="#19151c"/><g transform="translate(80 64) scale(3.2)" color="#ff586d"><g><path d="M10 6 C-4 17 1 29 12 38 C4 52 13 63 22 70 C17 82 28 98 34 112 C37 95 44 82 37 68 C48 55 49 46 41 36 C58 13 40 -4 10 6 Z" fill="#702a40"/><path d="M44 7 C10 -4 -8 12 8 27 C15 34 32 38 41 43 L46 31 C33 24 13 22 12 15 C18 9 31 8 44 7 Z" fill="currentColor"/><path d="M5 26 C-3 44 13 53 34 59 C38 61 40 64 41 67 L45 53 C31 44 10 42 11 34 Z" fill="currentColor"/><path d="M12 51 C8 67 21 77 33 80 L38 90 L41 75 C30 66 19 63 18 58 Z" fill="currentColor"/><path d="M22 76 C20 89 31 101 34 112 L39 93 C31 88 29 83 29 81 Z" fill="currentColor"/><path d="M39 8 C21 3 4 11 8 20 M7 34 C7 43 23 48 34 52 M16 60 C17 67 27 71 33 73" fill="none" stroke="#ffacb8" stroke-width="1.2" stroke-linecap="round"/></g><g transform="translate(110 0) scale(-1 1)"><path d="M10 6 C-4 17 1 29 12 38 C4 52 13 63 22 70 C17 82 28 98 34 112 C37 95 44 82 37 68 C48 55 49 46 41 36 C58 13 40 -4 10 6 Z" fill="#702a40"/><path d="M44 7 C10 -4 -8 12 8 27 C15 34 32 38 41 43 L46 31 C33 24 13 22 12 15 C18 9 31 8 44 7 Z" fill="currentColor"/><path d="M5 26 C-3 44 13 53 34 59 C38 61 40 64 41 67 L45 53 C31 44 10 42 11 34 Z" fill="currentColor"/><path d="M12 51 C8 67 21 77 33 80 L38 90 L41 75 C30 66 19 63 18 58 Z" fill="currentColor"/><path d="M22 76 C20 89 31 101 34 112 L39 93 C31 88 29 83 29 81 Z" fill="currentColor"/><path d="M39 8 C21 3 4 11 8 20 M7 34 C7 43 23 48 34 52 M16 60 C17 67 27 71 33 73" fill="none" stroke="#ffacb8" stroke-width="1.2" stroke-linecap="round"/></g></g></svg>'''

PLASMOID_METADATA = r'''{
  "KPlugin": {
    "Authors": [
      {
        "Name": "Evgenium"
      }
    ],
    "Category": "System Information",
    "Description": "Quick VPN switch for EvgeniumVPN Linux",
    "Icon": "evgenium-network",
    "Id": "com.evgenium.network",
    "Name": "EvgeniumVPN",
    "Version": "1.6"
  },
  "X-Plasma-API-Minimum-Version": "6.0",
  "KPackageStructure": "Plasma/Applet"
}
'''

PLASMOID_MAIN_QML = r'''import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Plasma5Support

PlasmoidItem {
    id: root

    property bool vpnActive: false
    property bool busy: false
    property bool settingsBusy: false
    property bool statusPending: false
    property bool operationBusy: false
    property string lastProfile: ""
    property string errorText: ""
    property string statusErrorText: ""

    readonly property string statusCommand: "/usr/local/bin/vpn status --json"
    readonly property string toggleCommand: "/usr/local/bin/vpn toggle"
    readonly property string settingsCommand: "/usr/local/bin/evgenium-network --detach"

    Plasmoid.icon: "evgenium-network"
    toolTipMainText: "EvgeniumVPN"
    toolTipSubText: errorText.length > 0
        ? errorText
        : statusErrorText.length > 0 ? statusErrorText
        : ((busy || operationBusy) ? "Выполняется операция VPN…" : ((vpnActive ? "VPN включён" : "VPN выключен") + (lastProfile.length ? " · " + lastProfile : "")))
    preferredRepresentation: fullRepresentation

    width: Kirigami.Units.gridUnit * 9
    height: Kirigami.Units.gridUnit * 2.7

    function requestStatus() {
        if (statusPending)
            return
        statusPending = true
        statusSource.connectSource(statusCommand)
    }

    function toggleVpn() {
        if (busy || operationBusy)
            return
        busy = true
        errorText = ""
        actionWatchdog.restart()
        actionSource.connectSource(toggleCommand)
    }

    function openSettings() {
        if (settingsBusy)
            return
        settingsBusy = true
        errorText = ""
        settingsSource.connectSource(settingsCommand)
    }

    Component.onCompleted: requestStatus()

    Timer {
        interval: 1500
        repeat: true
        running: true
        onTriggered: root.requestStatus()
    }

    Timer {
        id: actionWatchdog
        interval: 780000
        onTriggered: {
            root.busy = false
            root.errorText = "Операция не завершилась за ожидаемое время. Проверь vpn status; повторное переключение не запущено."
            actionSource.disconnectSource(root.toggleCommand)
            root.requestStatus()
        }
    }

    Plasma5Support.DataSource {
        id: statusSource
        engine: "executable"

        onNewData: function(sourceName, data) {
            if (sourceName !== root.statusCommand)
                return
            const output = String(data["stdout"] || "").trim()
            if (Number(data["exit code"] || 0) !== 0)
                root.statusErrorText = String(data["stderr"] || output || "Не удалось получить состояние VPN")
            if (output.length > 0) {
                try {
                    const state = JSON.parse(output)
                    root.vpnActive = Boolean(state.active)
                    root.operationBusy = Boolean(state.connecting)
                    root.lastProfile = String(state.last_profile || "")
                    root.statusErrorText = ""
                } catch (error) {
                    root.statusErrorText = "Не удалось прочитать состояние VPN"
                }
            }
            root.statusPending = false
            statusSource.disconnectSource(sourceName)
        }
    }

    Plasma5Support.DataSource {
        id: actionSource
        engine: "executable"

        onNewData: function(sourceName, data) {
            const exitCode = Number(data["exit code"] === undefined ? 0 : data["exit code"])
            const stderrText = String(data["stderr"] || "").trim()
            const stdoutText = String(data["stdout"] || "").trim()
            if (exitCode !== 0)
                root.errorText = stderrText.length > 0 ? stderrText : stdoutText
            actionWatchdog.stop()
            root.busy = false
            actionSource.disconnectSource(sourceName)
            root.requestStatus()
        }
    }

    Plasma5Support.DataSource {
        id: settingsSource
        engine: "executable"

        onNewData: function(sourceName, data) {
            if (sourceName !== root.settingsCommand)
                return
            const exitCode = Number(data["exit code"] === undefined ? 0 : data["exit code"])
            const stderrText = String(data["stderr"] || "").trim()
            const stdoutText = String(data["stdout"] || "").trim()
            if (exitCode !== 0)
                root.errorText = stderrText.length > 0 ? stderrText : (stdoutText.length > 0 ? stdoutText : "Не удалось открыть EvgeniumVPN")
            root.settingsBusy = false
            settingsSource.disconnectSource(sourceName)
        }
    }

    fullRepresentation: Item {
        Layout.minimumWidth: Kirigami.Units.gridUnit * 8
        Layout.preferredWidth: Kirigami.Units.gridUnit * 9
        Layout.minimumHeight: Kirigami.Units.gridUnit * 2.4
        Layout.preferredHeight: Kirigami.Units.gridUnit * 2.7

        RowLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.smallSpacing * 2
            spacing: Kirigami.Units.smallSpacing

            PlasmaComponents3.Label {
                text: "E-VPN"
                font.bold: true
                Layout.fillWidth: true
            }

            Item {
                id: switchControl
                Layout.preferredWidth: 44
                Layout.preferredHeight: 24
                opacity: root.busy ? 0.55 : 1.0

                Rectangle {
                    anchors.fill: parent
                    radius: height / 2
                    color: root.vpnActive
                        ? Kirigami.Theme.highlightColor
                        : Kirigami.Theme.disabledTextColor
                    opacity: root.vpnActive ? 0.95 : 0.45
                }

                Rectangle {
                    width: 18
                    height: 18
                    radius: 9
                    y: 3
                    x: root.vpnActive ? switchControl.width - width - 3 : 3
                    color: Kirigami.Theme.backgroundColor

                    Behavior on x {
                        NumberAnimation { duration: 120 }
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    enabled: !root.busy && !root.operationBusy
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.toggleVpn()
                }
            }

            PlasmaComponents3.ToolButton {
                Layout.preferredWidth: 30
                Layout.preferredHeight: 30
                icon.name: "configure"
                text: ""
                enabled: !root.settingsBusy
                onClicked: root.openSettings()
            }
        }
    }
}
'''

GUI_DESKTOP_ENTRY = r'''[Desktop Entry]
Type=Application
Name=EvgeniumVPN
Comment=EvgeniumVPN control and exclusions
Exec=/usr/local/bin/evgenium-network
Icon=evgenium-network
Terminal=false
Categories=Network;Settings;
StartupNotify=true
'''

LIVE_SUPPORT_PY_B64 = (
    'IiIiQXR0ZW5kZWQgc3VwcG9ydC4gUnVuIG9ubHkgaW5zaWRlIGEgdmlzaWJsZSwgb3JkaW5hcnkgdXNlcidzIHRlcm1pbmFs'
    'LiIiIgppbXBvcnQgYmFzZTY0CmltcG9ydCBjdHlwZXMKaW1wb3J0IGhhc2hsaWIKaW1wb3J0IGh0dHAuY29va2llamFyCmlt'
    'cG9ydCBqc29uCmltcG9ydCBvcwpmcm9tIHBhdGhsaWIgaW1wb3J0IFBhdGgKaW1wb3J0IHBsYXRmb3JtCmltcG9ydCByZQpp'
    'bXBvcnQgc2VjcmV0cwppbXBvcnQgc2VsZWN0CmltcG9ydCBzaHV0aWwKaW1wb3J0IHNvY2tldAppbXBvcnQgc29ja2V0c2Vy'
    'dmVyCmltcG9ydCBzaWduYWwKaW1wb3J0IHN1YnByb2Nlc3MKaW1wb3J0IHN5cwppbXBvcnQgdGFyZmlsZQppbXBvcnQgdGVt'
    'cGZpbGUKaW1wb3J0IHRocmVhZGluZwppbXBvcnQgdGltZQppbXBvcnQgdXJsbGliLmVycm9yCmltcG9ydCB1cmxsaWIucmVx'
    'dWVzdAoKSE9TVCA9ICdjb25uZWN0LnZlbGlraWlldmdlbml1cy5jb20nCkJBU0UgPSAnaHR0cHM6Ly8nICsgSE9TVApSRUxF'
    'QVNFID0gJ3YwLjQxLjEnClBBQ0tBR0VTID0gewogICAgKCdsaW51eCcsJ3g4Nl82NCcpOiAoJ2xpbnV4X2FtZDY0JywnMzAw'
    'N2Q0Y2UwOWU5ZjcwYTM5MGUxYjUyZTVhMGI1OTFmYzlmYTQ3MzE5NmNhNzZkOGY3MmI1ZjFjZDcyM2IzMScpLAogICAgKCds'
    'aW51eCcsJ3Jpc2N2NjQnKTogKCdsaW51eF9yaXNjdjY0JywnYmI2N2IzNjRlYTY3ZTExNTZiZWE4NmJiYzA3Y2Q5MmFjZjIy'
    'NDUzNmJlNDMzOWIyODI2ZDFmODc4ZDI2ZWM4NCcpLAogICAgKCdsaW51eCcsJ2FhcmNoNjQnKTogKCdsaW51eF9hcm02NCcs'
    'JzI1MzUzZmQ1MjUzOGFjYjliMmE1Yzk1ZjJkOWQzY2FhNmRmMTRmNTA0MTNjMmE1NmYzM2NkZWQ4M2I5YmMxZTknKSwKICAg'
    'ICgnd2luZG93cycsJ2FtZDY0Jyk6ICgnd2luZG93c19hbWQ2NCcsJzdkNTBhZmVkYjgxYWE5MWNlZGFkZjc3NGVjMmE5Y2Fk'
    'OTQ5ZDEwODFmM2E4MzgzYzJiYjQ3YmU0YWIxMWFmYzYnKSwKfQoKCmNsYXNzIFdpbmRvd0Nvbm5lY3Rpb24oc29ja2V0c2Vy'
    'dmVyLlRocmVhZGluZ1RDUFNlcnZlcik6CiAgICAiIiJUaGUgZm9yZWdyb3VuZCBwcm9jZXNzIG93bnMgZXZlcnkgcmVsYXkg'
    'c29ja2V0LiBPUyBjbG9zZSBhbHNvIGNvdmVycyBhIGNyYXNoLiIiIgogICAgZGFlbW9uX3RocmVhZHMgPSBUcnVlCgogICAg'
    'ZGVmIF9faW5pdF9fKHNlbGYpOgogICAgICAgIHNlbGYucGFzc3dvcmQgPSBzZWNyZXRzLnRva2VuX2hleCgyNCkKICAgICAg'
    'ICBzZWxmLmV4cGVjdGVkID0gYidCYXNpYyAnK2Jhc2U2NC5iNjRlbmNvZGUoKCd0aWNrZXQ6JytzZWxmLnBhc3N3b3JkKS5l'
    'bmNvZGUoKSkKICAgICAgICBzZWxmLnBlZXJzID0gdGhyZWFkaW5nLkJvdW5kZWRTZW1hcGhvcmUoMykKICAgICAgICBzZWxm'
    'LmxvY2sgPSB0aHJlYWRpbmcuTG9jaygpCiAgICAgICAgc2VsZi5jbGllbnRzID0gc2V0KCkKICAgICAgICBzZWxmLmNsb3Nl'
    'ZCA9IEZhbHNlCiAgICAgICAgc3VwZXIoKS5fX2luaXRfXygoJzEyNy4wLjAuMScsMCksUmVsYXlDb25uZWN0aW9uKQogICAg'
    'ICAgIHNlbGYudGhyZWFkID0gdGhyZWFkaW5nLlRocmVhZCh0YXJnZXQ9c2VsZi5zZXJ2ZV9mb3JldmVyLGRhZW1vbj1UcnVl'
    'KQogICAgICAgIHNlbGYudGhyZWFkLnN0YXJ0KCkKCiAgICBkZWYgZGlzY29ubmVjdChzZWxmKToKICAgICAgICB3aXRoIHNl'
    'bGYubG9jazoKICAgICAgICAgICAgc2VsZi5jbG9zZWQgPSBUcnVlCiAgICAgICAgICAgIGZvciBjbGllbnQgaW4gdHVwbGUo'
    'c2VsZi5jbGllbnRzKToKICAgICAgICAgICAgICAgIHRyeTogY2xpZW50LnNodXRkb3duKHNvY2tldC5TSFVUX1JEV1IpCiAg'
    'ICAgICAgICAgICAgICBleGNlcHQgT1NFcnJvcjogcGFzcwogICAgICAgIHNlbGYuc2h1dGRvd24oKQogICAgICAgIHNlbGYu'
    'c2VydmVyX2Nsb3NlKCkKCiAgICBAcHJvcGVydHkKICAgIGRlZiB1cmwoc2VsZik6CiAgICAgICAgcmV0dXJuIGYnaHR0cDov'
    'L3RpY2tldDp7c2VsZi5wYXNzd29yZH1AMTI3LjAuMC4xOntzZWxmLnNlcnZlcl9hZGRyZXNzWzFdfScKCgpjbGFzcyBSZWxh'
    'eUNvbm5lY3Rpb24oc29ja2V0c2VydmVyLlN0cmVhbVJlcXVlc3RIYW5kbGVyKToKICAgIGRlZiBoYW5kbGUoc2VsZik6CiAg'
    'ICAgICAgaWYgbm90IHNlbGYuc2VydmVyLnBlZXJzLmFjcXVpcmUoYmxvY2tpbmc9RmFsc2UpOiByZXR1cm4KICAgICAgICB0'
    'cnk6CiAgICAgICAgICAgIHdpdGggc2VsZi5zZXJ2ZXIubG9jazoKICAgICAgICAgICAgICAgIGlmIHNlbGYuc2VydmVyLmNs'
    'b3NlZDogcmV0dXJuCiAgICAgICAgICAgICAgICBzZWxmLnNlcnZlci5jbGllbnRzLmFkZChzZWxmLnJlcXVlc3QpCiAgICAg'
    'ICAgICAgIHNlbGYucmVxdWVzdC5zZXR0aW1lb3V0KDQpCiAgICAgICAgICAgIGlmIHNlbGYucmZpbGUucmVhZGxpbmUoNTEy'
    'KS5zdHJpcCgpIG5vdCBpbiAoCiAgICAgICAgICAgICAgICBmJ0NPTk5FQ1Qge0hPU1R9OjQ0MyBIVFRQLzEuMScuZW5jb2Rl'
    'KCksZidDT05ORUNUIHtIT1NUfTo0NDMgSFRUUC8xLjAnLmVuY29kZSgpKToKICAgICAgICAgICAgICAgIHJldHVybgogICAg'
    'ICAgICAgICBhdXRoID0gYicnCiAgICAgICAgICAgIGZvciBfIGluIHJhbmdlKDE2KToKICAgICAgICAgICAgICAgIGxpbmUg'
    'PSBzZWxmLnJmaWxlLnJlYWRsaW5lKDEwMjQpCiAgICAgICAgICAgICAgICBpZiBsaW5lID09IGInXHJcbic6IGJyZWFrCiAg'
    'ICAgICAgICAgICAgICBrZXksc2VwLHZhbHVlID0gbGluZS5wYXJ0aXRpb24oYic6JykKICAgICAgICAgICAgICAgIGlmIG5v'
    'dCBzZXAgb3Igbm90IGxpbmUuZW5kc3dpdGgoYidcbicpOiByZXR1cm4KICAgICAgICAgICAgICAgIGlmIGtleS5sb3dlcigp'
    'ID09IGIncHJveHktYXV0aG9yaXphdGlvbic6IGF1dGggPSB2YWx1ZS5zdHJpcCgpCiAgICAgICAgICAgIGVsc2U6IHJldHVy'
    'bgogICAgICAgICAgICBpZiBub3Qgc2VjcmV0cy5jb21wYXJlX2RpZ2VzdChhdXRoLHNlbGYuc2VydmVyLmV4cGVjdGVkKTog'
    'cmV0dXJuCiAgICAgICAgICAgIHdpdGggc29ja2V0LmNyZWF0ZV9jb25uZWN0aW9uKChIT1NULDQ0MyksdGltZW91dD03KSBh'
    'cyByZW1vdGU6CiAgICAgICAgICAgICAgICBzZWxmLndmaWxlLndyaXRlKGInSFRUUC8xLjEgMjAwIENvbm5lY3Rpb24gZXN0'
    'YWJsaXNoZWRcclxuXHJcbicpCiAgICAgICAgICAgICAgICBzZWxmLnJlcXVlc3Quc2V0dGltZW91dCgxMikKICAgICAgICAg'
    'ICAgICAgIHJlbW90ZS5zZXR0aW1lb3V0KDEyKQogICAgICAgICAgICAgICAgd2hpbGUgVHJ1ZToKICAgICAgICAgICAgICAg'
    'ICAgICByZWFkeSxfLF8gPSBzZWxlY3Quc2VsZWN0KFtzZWxmLnJlcXVlc3QscmVtb3RlXSxbXSxbXSwyMCkKICAgICAgICAg'
    'ICAgICAgICAgICBmb3Igc291cmNlIGluIHJlYWR5OgogICAgICAgICAgICAgICAgICAgICAgICBkYXRhPXNvdXJjZS5yZWN2'
    'KDMyNzY4KQogICAgICAgICAgICAgICAgICAgICAgICBpZiBub3QgZGF0YTogcmV0dXJuCiAgICAgICAgICAgICAgICAgICAg'
    'ICAgIChyZW1vdGUgaWYgc291cmNlIGlzIHNlbGYucmVxdWVzdCBlbHNlIHNlbGYucmVxdWVzdCkuc2VuZGFsbChkYXRhKQog'
    'ICAgICAgIGV4Y2VwdCBPU0Vycm9yOgogICAgICAgICAgICByZXR1cm4KICAgICAgICBmaW5hbGx5OgogICAgICAgICAgICB3'
    'aXRoIHNlbGYuc2VydmVyLmxvY2s6CiAgICAgICAgICAgICAgICBzZWxmLnNlcnZlci5jbGllbnRzLmRpc2NhcmQoc2VsZi5y'
    'ZXF1ZXN0KQogICAgICAgICAgICBzZWxmLnNlcnZlci5wZWVycy5yZWxlYXNlKCkKCgpjbGFzcyBOb1JlZGlyZWN0KHVybGxp'
    'Yi5yZXF1ZXN0LkhUVFBSZWRpcmVjdEhhbmRsZXIpOgogICAgZGVmIHJlZGlyZWN0X3JlcXVlc3Qoc2VsZiwgKmFyZ3MpOgog'
    'ICAgICAgIHJldHVybiBOb25lCgoKY2xhc3MgUG9ydGFsOgogICAgZGVmIF9faW5pdF9fKHNlbGYpOgogICAgICAgIHNlbGYu'
    'aHR0cCA9IHVybGxpYi5yZXF1ZXN0LmJ1aWxkX29wZW5lcihOb1JlZGlyZWN0KCksIHVybGxpYi5yZXF1ZXN0LkhUVFBDb29r'
    'aWVQcm9jZXNzb3IoaHR0cC5jb29raWVqYXIuQ29va2llSmFyKCkpKQogICAgICAgIHdpdGggc2VsZi5odHRwLm9wZW4oQkFT'
    'RSsnL2FwaS9zZXNzaW9uJywgdGltZW91dD03KSBhcyByZXBseToKICAgICAgICAgICAgc2VsZi5jc3JmID0ganNvbi5sb2Fk'
    'KHJlcGx5KVsnY3NyZiddCgogICAgZGVmIHBvc3Qoc2VsZiwgYWN0aW9uLCBib2R5KToKICAgICAgICByZXEgPSB1cmxsaWIu'
    'cmVxdWVzdC5SZXF1ZXN0KEJBU0UrJy9hcGkvbGl2ZS8nK2FjdGlvbiwganNvbi5kdW1wcyhib2R5KS5lbmNvZGUoKSwKICAg'
    'ICAgICAgICAgaGVhZGVycz17J0NvbnRlbnQtVHlwZSc6J2FwcGxpY2F0aW9uL2pzb24nLCdYLUNTUkYtVG9rZW4nOnNlbGYu'
    'Y3NyZn0pCiAgICAgICAgd2l0aCBzZWxmLmh0dHAub3BlbihyZXEsIHRpbWVvdXQ9NykgYXMgcmVwbHk6CiAgICAgICAgICAg'
    'IHJldHVybiBqc29uLmxvYWQocmVwbHkpCgoKZGVmIGluc3RhbGxfdG9vbChmb2xkZXIsIHN5c3RlbSk6CiAgICBzcGVjID0g'
    'UEFDS0FHRVMuZ2V0KChzeXN0ZW0scGxhdGZvcm0ubWFjaGluZSgpLmxvd2VyKCkpKQogICAgaWYgc3BlYyBpcyBOb25lOgog'
    'ICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0JTQu9GPINGN0YLQvtC5INCw0YDRhdC40YLQtdC60YLRg9GA0Ysg0L/QvtC6'
    '0LAg0L3QtdGCINC/0YDQvtCy0LXRgNC10L3QvdC+0Lkg0YHQsdC+0YDQutC4INGB0L7QstC80LXRgdGC0L3QvtCz0L4g0YLQ'
    'tdGA0LzQuNC90LDQu9CwLicpCiAgICBhcmNoaXZlX25hbWUsIGRpZ2VzdCA9IHNwZWMKICAgIGFyY2hpdmUgPSBmb2xkZXIv'
    'J3VwdGVybS50YXIuZ3onCiAgICAjIFRoZSBtaXJyb3IgaXMgb24gSFNWRFMgc28gaW5zdGFsbGF0aW9uIGFsc28gd29ya3Mg'
    'd2l0aG91dCBhIHJvdXRlIHRvIEdpdEh1Yi4KICAgIHVybCA9IEJBU0UrJy9zdGF0aWMvbGl2ZS1zdXBwb3J0LycrUkVMRUFT'
    'RSsnL3VwdGVybV8nK2FyY2hpdmVfbmFtZSsnLnRhci5neicKICAgIGhhc2hlciA9IGhhc2hsaWIuc2hhMjU2KCkKICAgIHdp'
    'dGggdXJsbGliLnJlcXVlc3QudXJsb3Blbih1cmwsdGltZW91dD0xMikgYXMgcmVzcG9uc2UsIGFyY2hpdmUub3Blbignd2In'
    'KSBhcyBkZXN0OgogICAgICAgIHNpemUgPSAwCiAgICAgICAgd2hpbGUgYmxvY2sgOj0gcmVzcG9uc2UucmVhZCg2NTUzNik6'
    'CiAgICAgICAgICAgIHNpemUgKz0gbGVuKGJsb2NrKQogICAgICAgICAgICBpZiBzaXplID4gMjAwMDAwMDA6IHJhaXNlIFZh'
    'bHVlRXJyb3IoJ9Ch0LvQuNGI0LrQvtC8INCx0L7Qu9GM0YjQvtC5INCw0YDRhdC40LIg0YLQtdGA0LzQuNC90LDQu9CwLicp'
    'CiAgICAgICAgICAgIGRlc3Qud3JpdGUoYmxvY2spCiAgICAgICAgICAgIGhhc2hlci51cGRhdGUoYmxvY2spCiAgICBpZiBo'
    'YXNoZXIuaGV4ZGlnZXN0KCkgIT0gZGlnZXN0OiByYWlzZSBWYWx1ZUVycm9yKCfQmtC+0L3RgtGA0L7Qu9GM0L3QsNGPINGB'
    '0YPQvNC80LAg0YLQtdGA0LzQuNC90LDQu9CwINC90LUg0YHQvtCy0L/QsNC70LAuJykKICAgIG5hbWUgPSAndXB0ZXJtLmV4'
    'ZScgaWYgc3lzdGVtID09ICd3aW5kb3dzJyBlbHNlICd1cHRlcm0nCiAgICB3aXRoIHRhcmZpbGUub3BlbihhcmNoaXZlLCAn'
    'cjpneicpIGFzIHBhY2thZ2U6CiAgICAgICAgbWVtYmVyID0gcGFja2FnZS5nZXRtZW1iZXIobmFtZSkKICAgICAgICBpZiBu'
    'b3QgbWVtYmVyLmlzZmlsZSgpIG9yIG1lbWJlci5zaXplID4gNjAwMDAwMDA6IHJhaXNlIFZhbHVlRXJyb3IoJ9Cf0L7QstGA'
    '0LXQttC00ZHQvSDQsNGA0YXQuNCyINGC0LXRgNC80LjQvdCw0LvQsC4nKQogICAgICAgIHdpdGggcGFja2FnZS5leHRyYWN0'
    'ZmlsZShtZW1iZXIpIGFzIHNvdXJjZSwgKGZvbGRlci9uYW1lKS5vcGVuKCd4YicpIGFzIGRlc3Q6CiAgICAgICAgICAgIHNo'
    'dXRpbC5jb3B5ZmlsZW9iaihzb3VyY2UsZGVzdCkKICAgIChmb2xkZXIvbmFtZSkuY2htb2QoMG83MDApCiAgICByZXR1cm4g'
    'Zm9sZGVyL25hbWUKCgojIFVwdGVybSB1c2VzIGEgcGVyLXNlc3Npb24gZGFlbW9uIGV2ZW4gZm9yIGZvcmVncm91bmQgaG9z'
    'dHMuIEEgcGlwZSBoZWxkCiMgZXhjbHVzaXZlbHkgYnkgdGhlIHdpbmRvdyBvd25lciBhbHNvIGNsb3NlcyBvbiBTSUdLSUxM'
    'IC8gVGVybWluYXRlUHJvY2Vzcy4KIyBUaGUgY2xlYW51cCBjaGlsZCBoYXMgbm8gbmV0d29yayByb2xlIGFuZCBvbmx5IHN0'
    'b3BzIHRoaXMgdGVtcG9yYXJ5IHNlc3Npb24uCkNMRUFOVVAgPSByIiIiCmltcG9ydCBvcywgc2h1dGlsLCBzdWJwcm9jZXNz'
    'LCBzeXMsIHRpbWUKc3lzLnN0ZGluLmJ1ZmZlci5yZWFkKCkKdG9vbCwgbmFtZSwgZGlyZWN0b3J5ID0gc3lzLmFyZ3ZbMTpd'
    'CmZvciBhdHRlbXB0IGluIHJhbmdlKDEwKToKICAgIHRyeToKICAgICAgICBleGl0Y29kZSA9IHN1YnByb2Nlc3MucnVuKFt0'
    'b29sLCAnc2Vzc2lvbicsICdzdG9wJywgbmFtZV0sIHN0ZGluPXN1YnByb2Nlc3MuREVWTlVMTCwKICAgICAgICAgICAgc3Rk'
    'b3V0PXN1YnByb2Nlc3MuREVWTlVMTCwgc3RkZXJyPXN1YnByb2Nlc3MuREVWTlVMTCwgdGltZW91dD00KS5yZXR1cm5jb2Rl'
    'CiAgICAgICAgaWYgZXhpdGNvZGUgPT0gMDogYnJlYWsKICAgIGV4Y2VwdCAoT1NFcnJvciwgc3VicHJvY2Vzcy5UaW1lb3V0'
    'RXhwaXJlZCk6IHBhc3MKICAgIHRpbWUuc2xlZXAoLjIpCmZvciBhdHRlbXB0IGluIHJhbmdlKDEwKToKICAgIHRyeToKICAg'
    'ICAgICBzaHV0aWwucm10cmVlKGRpcmVjdG9yeSkKICAgICAgICBicmVhawogICAgZXhjZXB0IEZpbGVOb3RGb3VuZEVycm9y'
    'OiBicmVhawogICAgZXhjZXB0IE9TRXJyb3I6IHRpbWUuc2xlZXAoLjIpCiIiIgoKCmRlZiBydW5fb3duZWQodG9rZW4sIGRl'
    'dmljZSk6CiAgICBzeXN0ZW0gPSAnd2luZG93cycgaWYgb3MubmFtZSA9PSAnbnQnIGVsc2UgJ2xpbnV4JwogICAgaWYgKHN5'
    'c3RlbSA9PSAnd2luZG93cycgYW5kIGN0eXBlcy53aW5kbGwuc2hlbGwzMi5Jc1VzZXJBbkFkbWluKCkpIG9yIChzeXN0ZW0g'
    'PT0gJ2xpbnV4JyBhbmQgb3MuZ2V0ZXVpZCgpID09IDApOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0J7RgtC60YDQ'
    'vtC50YLQtSDQt9Cw0Y/QstC60YMg0L7RgiDQvtCx0YvRh9C90L7Qs9C+INC/0L7Qu9GM0LfQvtCy0LDRgtC10LvRjy4nKQog'
    'ICAgaWYgbm90IHN5cy5zdGRpbi5pc2F0dHkoKSBvciBub3Qgc3lzLnN0ZG91dC5pc2F0dHkoKToKICAgICAgICByYWlzZSBS'
    'dW50aW1lRXJyb3IoJ9CU0LvRjyDRgdC+0LLQvNC10YHRgtC90L7QuSDRgNCw0LHQvtGC0Ysg0L3Rg9C20L3QviDQstC40LTQ'
    'uNC80L7QtSDQvtC60L3QviDRgtC10YDQvNC40L3QsNC70LAuJykKICAgIHByaW50KCfQltC40LLQsNGPINC30LDRj9Cy0LrQ'
    'sCBFdmdlbml1bVxu0KDQsNC30YDQsNCx0L7RgtGH0LjQuiDRgdC80L7QttC10YIg0YDQsNCx0L7RgtCw0YLRjCDQsiDRjdGC'
    '0L7QvCDRgtC10YDQvNC40L3QsNC70LUg0YEg0L/RgNCw0LLQsNC80Lgg0LLQsNGI0LXQuSDRg9GH0ZHRgtC90L7QuSDQt9Cw'
    '0L/QuNGB0LguICcKICAgICAgICAgICfQktGLINGD0LLQuNC00LjRgtC1INCy0LLQvtC0INC4INGA0LXQt9GD0LvRjNGC0LDR'
    'gi4g0JfQsNC60YDQvtC50YLQtSDRjdGC0L4g0L7QutC90L4g0LIg0LvRjtCx0L7QuSDQvNC+0LzQtdC90YIsINGH0YLQvtCx'
    '0Ysg0L7RgtC60LvRjtGH0LjRgtGMINC00L7RgdGC0YPQvy4gJwogICAgICAgICAgJ9CX0LDRj9Cy0LrQsCDQtNC10LnRgdGC'
    '0LLRg9C10YIg0LTQviAzMCDQvNC40L3Rg9GCLlxuJykKICAgIGlmIGlucHV0KCfQndCw0LbQvNC40YLQtSBFbnRlciwg0YfR'
    'gtC+0LHRiyDRgNCw0LfRgNC10YjQuNGC0Ywg0LTQvtGB0YLRg9C/LCDQuNC70Lgg0LfQsNC60YDQvtC50YLQtSDQvtC60L3Q'
    'viDQtNC70Y8g0L7RgtC80LXQvdGLLiAnKS5zdHJpcCgpOgogICAgICAgIHJldHVybgogICAgZ2VuZXJhdGUgPSBzaHV0aWwu'
    'd2hpY2goJ3NzaC1rZXlnZW4nKQogICAgaWYgc3lzdGVtICE9ICd3aW5kb3dzJyBhbmQgbm90IGdlbmVyYXRlOgogICAgICAg'
    'IHJhaXNlIFJ1bnRpbWVFcnJvcign0KLRgNC10LHRg9C10YLRgdGPINC60L7QvNC/0L7QvdC10L3RgiDCq9Ca0LvQuNC10L3R'
    'giBPcGVuU1NIwrsg0YEg0L/RgNC+0LPRgNCw0LzQvNC+0Lkgc3NoLWtleWdlbi4nKQogICAgd2l0aCB0ZW1wZmlsZS5UZW1w'
    'b3JhcnlEaXJlY3RvcnkocHJlZml4PSdldmctbGl2ZS0nKSBhcyB0bXA6CiAgICAgICAgZm9sZGVyID0gUGF0aCh0bXApCiAg'
    'ICAgICAgcHJpbnQoJ9CX0LDQs9GA0YPQttCw0Y4g0Lgg0L/RgNC+0LLQtdGA0Y/RjiDRgtC10YDQvNC40L3QsNC7INGBIEhT'
    'VkRT4oCmJywgZmx1c2g9VHJ1ZSkKICAgICAgICB0b29sID0gaW5zdGFsbF90b29sKGZvbGRlcixzeXN0ZW0pCiAgICAgICAg'
    'a2V5ID0gZm9sZGVyLydpZGVudGl0eScKICAgICAgICBpZiBzeXN0ZW0gPT0gJ3dpbmRvd3MnOgogICAgICAgICAgICBlbmdp'
    'bmUgPSBQYXRoKF9fZmlsZV9fKS5yZXNvbHZlKCkud2l0aF9uYW1lKCdFdmdlbml1bUVuZ2luZS5leGUnKQogICAgICAgICAg'
    'ICBwYWlyID0ganNvbi5sb2FkcyhzdWJwcm9jZXNzLmNoZWNrX291dHB1dChbc3RyKGVuZ2luZSksJ3N1cHBvcnQta2V5Z2Vu'
    'J10sdGltZW91dD04KSkKICAgICAgICAgICAga2V5LndyaXRlX2J5dGVzKHBhaXIucG9wKCdwcml2YXRlJykuZW5jb2RlKCdh'
    'c2NpaScpKQogICAgICAgICAgICBwdWIgPSBwYWlyWydwdWJsaWMnXQogICAgICAgIGVsc2U6CiAgICAgICAgICAgIHN1YnBy'
    'b2Nlc3MucnVuKFtnZW5lcmF0ZSwnLXEnLCctdCcsJ2VkMjU1MTknLCctTicsJycsJy1mJyxzdHIoa2V5KV0sY2hlY2s9VHJ1'
    'ZSx0aW1lb3V0PTEyKQogICAgICAgICAgICBwdWIgPSAnICcuam9pbigoZm9sZGVyLydpZGVudGl0eS5wdWInKS5yZWFkX3Rl'
    'eHQoKS5zcGxpdCgpWzoyXSkKICAgICAgICBwb3J0YWwgPSBQb3J0YWwoKQogICAgICAgIGNhc2UgPSBwb3J0YWwucG9zdCgn'
    'b3BlbicsZGljdCh0b2tlbj10b2tlbixkZXZpY2U9ZGV2aWNlLHBsYXRmb3JtPXN5c3RlbSxrZXk9cHViLGNvbnNlbnQ9VHJ1'
    'ZSkpCiAgICAgICAgYXV0aCA9IHtrOiBjYXNlW2tdIGZvciBrIGluICgnaWQnLCdzZWNyZXQnKX0KICAgICAgICBwcm9jID0g'
    'Y29ubmVjdGlvbiA9IGNsZWFudXAgPSBOb25lCiAgICAgICAgdHJ5OgogICAgICAgICAgICBzbG90ID0gaW50KGNhc2VbJ3Ns'
    'b3QnXSkKICAgICAgICAgICAgaWYgc2xvdCBub3QgaW4gcmFuZ2UoNCkgb3Igbm90IHJlLmZ1bGxtYXRjaCgnW2EtZjAtOV17'
    'MTZ9JyxjYXNlWydpZCddKTogcmFpc2UgVmFsdWVFcnJvcign0J3QtdC60L7RgNGA0LXQutGC0L3QsNGPINC30LDRj9Cy0LrQ'
    'sC4nKQogICAgICAgICAgICBmb3IgayBpbiAoJ3JlbGF5Jywnb3BlcmF0b3InKToKICAgICAgICAgICAgICAgIGlmIG5vdCBy'
    'ZS5mdWxsbWF0Y2goJ3NzaC1lZDI1NTE5IFtBLVphLXowLTkrL117Njh9JyxjYXNlW2tdKTogcmFpc2UgVmFsdWVFcnJvcign'
    '0J3QtdC60L7RgNGA0LXQutGC0L3Ri9C5INC60LvRjtGHINC30LDRj9Cy0LrQuC4nKQogICAgICAgICAgICBrbm93biA9IGZv'
    'bGRlci8na25vd25faG9zdHMnCiAgICAgICAgICAgIGtub3duLndyaXRlX3RleHQoZidbe0hPU1R9XTo0NDMge2Nhc2VbInJl'
    'bGF5Il19XG4nLGVuY29kaW5nPSdhc2NpaScpCiAgICAgICAgICAgIGFsbG93ZWQgPSBmb2xkZXIvJ29wZXJhdG9yLnB1YicK'
    'ICAgICAgICAgICAgYWxsb3dlZC53cml0ZV90ZXh0KGNhc2VbJ29wZXJhdG9yJ10rJ1xuJyxlbmNvZGluZz0nYXNjaWknKQog'
    'ICAgICAgICAgICBuYW1lID0gJ2V2Zy0nK2Nhc2VbJ2lkJ11bOjEwXQogICAgICAgICAgICBlbnYgPSBvcy5lbnZpcm9uLmNv'
    'cHkoKQogICAgICAgICAgICBlbnYucG9wKCdTU0hfQVVUSF9TT0NLJyxOb25lKQogICAgICAgICAgICBmb3IgbmFtZSBpbiAo'
    'J0NPTkZJRycsJ0RBVEEnLCdTVEFURScsJ0NBQ0hFJywnUlVOVElNRScpOgogICAgICAgICAgICAgICAgZGlyZWN0b3J5ID0g'
    'Zm9sZGVyL25hbWUubG93ZXIoKQogICAgICAgICAgICAgICAgZGlyZWN0b3J5Lm1rZGlyKG1vZGU9MG83MDApCiAgICAgICAg'
    'ICAgICAgICBlbnZbJ1hER18nK25hbWUrKCdfRElSJyBpZiBuYW1lPT0nUlVOVElNRScgZWxzZSAnX0hPTUUnKV0gPSBzdHIo'
    'ZGlyZWN0b3J5KQogICAgICAgICAgICBmb3IgdmFyIGluIGxpc3QoZW52KToKICAgICAgICAgICAgICAgIGlmIHZhci5zdGFy'
    'dHN3aXRoKCdVUFRFUk1fJyk6IGRlbCBlbnZbdmFyXQogICAgICAgICAgICBwcmludCgn0JfQsNGP0LLQutCwICcrY2FzZVsn'
    'aWQnXSsnIMK3INCX0LDQutGA0L7QudGC0LUg0L7QutC90L4sINGH0YLQvtCx0Ysg0LfQsNCy0LXRgNGI0LjRgtGMINGB0LXQ'
    'sNC90YEuJyxmbHVzaD1UcnVlKQogICAgICAgICAgICBpZiBub3QgcmUuZnVsbG1hdGNoKCdbQS1aYS16MC05Xy1dezQzfScs'
    'Y2FzZVsnd2lyZSddKTogcmFpc2UgVmFsdWVFcnJvcign0J3QtdC60L7RgNGA0LXQutGC0L3Ri9C5INCw0LTRgNC10YEg0LfQ'
    'sNGP0LLQutC4LicpCiAgICAgICAgICAgIGNvbm5lY3Rpb24gPSBXaW5kb3dDb25uZWN0aW9uKCkKICAgICAgICAgICAgZW52'
    'LnBvcCgnTk9fUFJPWFknLE5vbmUpCiAgICAgICAgICAgIGVudi5wb3AoJ25vX3Byb3h5JyxOb25lKQogICAgICAgICAgICBp'
    'ZiBzeXN0ZW0gPT0gJ3dpbmRvd3MnOgogICAgICAgICAgICAgICAgc2hhcmVkID0gW29zLnBhdGguam9pbihvcy5lbnZpcm9u'
    'WydTeXN0ZW1Sb290J10sJ1N5c3RlbTMyJywnV2luZG93c1Bvd2VyU2hlbGwnLCd2MS4wJywncG93ZXJzaGVsbC5leGUnKV0K'
    'ICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgICMgVGhlIHJlbGF5IGtlZXBzIHByaXZhdGUgWERHIHN0YXRlOyB0'
    'aGUgc2hhcmVkIHNoZWxsIG5lZWRzIHRoZSByZWFsIGRlc2t0b3AgYnVzIGFuZCB1c2VyIHNlcnZpY2VzLgogICAgICAgICAg'
    'ICAgICAgc2hhcmVkID0gWycvdXNyL2Jpbi9lbnYnXQogICAgICAgICAgICAgICAgeGRnID0gW2sgZm9yIGsgaW4gZW52IGlm'
    'IGsuc3RhcnRzd2l0aCgnWERHXycpIGFuZCBlbnZba10uc3RhcnRzd2l0aChzdHIoZm9sZGVyKSsnLycpXQogICAgICAgICAg'
    'ICAgICAgZm9yIGsgaW4geGRnOgogICAgICAgICAgICAgICAgICAgIHNoYXJlZC5leHRlbmQoWyctdScsa10pCiAgICAgICAg'
    'ICAgICAgICBzaGFyZWQuZXh0ZW5kKGsrJz0nK29zLmVudmlyb25ba10gZm9yIGsgaW4geGRnIGlmIGsgaW4gb3MuZW52aXJv'
    'bikKICAgICAgICAgICAgICAgIHNoYXJlZC5hcHBlbmQob3MuZW52aXJvbi5nZXQoJ1NIRUxMJywnL2Jpbi9zaCcpKQogICAg'
    'ICAgICAgICBhcmdzID0gW3N0cih0b29sKSwnaG9zdCcsJy0tcHJveHknLGNvbm5lY3Rpb24udXJsLCctLW5hbWUnLG5hbWUs'
    'Jy0tc2VydmVyJyxmJ3dzczovL3tIT1NUfS9hcGkvbGl2ZS93cy97Y2FzZVsid2lyZSJdfScsCiAgICAgICAgICAgICAgICAg'
    'ICAgJy0tYXV0aG9yaXplZC1rZXlzJyxzdHIoYWxsb3dlZCksJy0ta25vd24taG9zdHMnLHN0cihrbm93biksJy0tcHJpdmF0'
    'ZS1rZXknLHN0cihrZXkpLAogICAgICAgICAgICAgICAgICAgICctLW5vLXNmdHAnLCctLW5vLWZvcndhcmRpbmcnLCctLW5v'
    'LWV4ZWMnLCctLWFjY2VwdCcsJy0tam9pbi10aW1lb3V0JywnMTBtJywnLS0nLCpzaGFyZWRdCiAgICAgICAgICAgIGNsZWFu'
    'dXAgPSBzdWJwcm9jZXNzLlBvcGVuKFtzeXMuZXhlY3V0YWJsZSwnLUknLCctYycsQ0xFQU5VUCxzdHIodG9vbCksbmFtZSxz'
    'dHIoZm9sZGVyKV0sCiAgICAgICAgICAgICAgICBlbnY9ZW52LHN0ZGluPXN1YnByb2Nlc3MuUElQRSxzdGRvdXQ9c3VicHJv'
    'Y2Vzcy5ERVZOVUxMLHN0ZGVycj1zdWJwcm9jZXNzLkRFVk5VTEwsCiAgICAgICAgICAgICAgICBzdGFydF9uZXdfc2Vzc2lv'
    'bj1zeXN0ZW09PSdsaW51eCcsY3JlYXRpb25mbGFncz1zdWJwcm9jZXNzLkNSRUFURV9OT19XSU5ET1cgaWYgc3lzdGVtPT0n'
    'd2luZG93cycgZWxzZSAwKQogICAgICAgICAgICBwcm9jID0gc3VicHJvY2Vzcy5Qb3BlbihhcmdzLGVudj1lbnYpCiAgICAg'
    'ICAgICAgIGVuZCA9IHRpbWUubW9ub3RvbmljKCkrbWluKDE4MDAsY2FzZVsndHRsJ10pCiAgICAgICAgICAgIGFja25vd2xl'
    'ZGdlZCA9IHRpbWUubW9ub3RvbmljKCkKICAgICAgICAgICAgc2Vzc2lvbiA9ICcnCiAgICAgICAgICAgIHdoaWxlIHByb2Mu'
    'cG9sbCgpIGlzIE5vbmUgYW5kIHRpbWUubW9ub3RvbmljKCk8ZW5kOgogICAgICAgICAgICAgICAgaWYgbm90IHNlc3Npb246'
    'CiAgICAgICAgICAgICAgICAgICAgaW5mbyA9IHN1YnByb2Nlc3MucnVuKFtzdHIodG9vbCksJ3Nlc3Npb24nLCdpbmZvJyxu'
    'YW1lLCctbycsJ2pzb24nXSxlbnY9ZW52LAogICAgICAgICAgICAgICAgICAgICAgICBzdGRpbj1zdWJwcm9jZXNzLkRFVk5V'
    'TEwsY2FwdHVyZV9vdXRwdXQ9VHJ1ZSx0aW1lb3V0PTUpCiAgICAgICAgICAgICAgICAgICAgaWYgaW5mby5yZXR1cm5jb2Rl'
    'ID09IDA6CiAgICAgICAgICAgICAgICAgICAgICAgIHNlc3Npb24gPSBqc29uLmxvYWRzKGluZm8uc3Rkb3V0KS5nZXQoJ3Nl'
    'c3Npb25JZCcsJycpCiAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICAgICAgcG9ydGFsLnBvc3QoJ3B1bHNl'
    'JyxkaWN0KGF1dGgsc2Vzc2lvbj1zZXNzaW9uKSkKICAgICAgICAgICAgICAgICAgICBhY2tub3dsZWRnZWQgPSB0aW1lLm1v'
    'bm90b25pYygpCiAgICAgICAgICAgICAgICBleGNlcHQgdXJsbGliLmVycm9yLkhUVFBFcnJvciBhcyBlcnJvcjoKICAgICAg'
    'ICAgICAgICAgICAgICBpZiBlcnJvci5jb2RlIGluICg0MDMsNDA0KTogYnJlYWsKICAgICAgICAgICAgICAgIGV4Y2VwdCBP'
    'U0Vycm9yOgogICAgICAgICAgICAgICAgICAgIHBhc3MKICAgICAgICAgICAgICAgIGlmIHRpbWUubW9ub3RvbmljKCktYWNr'
    'bm93bGVkZ2VkID49IDI1OiBicmVhawogICAgICAgICAgICAgICAgdHJ5OiBwcm9jLndhaXQodGltZW91dD0zKQogICAgICAg'
    'ICAgICAgICAgZXhjZXB0IHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQ6IHBhc3MKICAgICAgICAgICAgaWYgcHJvYy5wb2xs'
    'KCkgbm90IGluICgwLE5vbmUpOgogICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCfQotC10YDQvNC40L3QsNC7'
    'INC30LDQstC10YDRiNC40LvRgdGPINC00L4g0L/QvtC00LrQu9GO0YfQtdC90LjRjy4g0KHQvtC+0LHRidC10L3QuNC1INC/'
    '0YDQuNGH0LjQvdGLINGD0LrQsNC30LDQvdC+INCy0YvRiNC1LicpCiAgICAgICAgZmluYWxseToKICAgICAgICAgICAgaWYg'
    'Y29ubmVjdGlvbjoKICAgICAgICAgICAgICAgIGNvbm5lY3Rpb24uZGlzY29ubmVjdCgpCiAgICAgICAgICAgIGlmIGNsZWFu'
    'dXA6CiAgICAgICAgICAgICAgICBjbGVhbnVwLnN0ZGluLmNsb3NlKCkKICAgICAgICAgICAgICAgIHRyeTogY2xlYW51cC53'
    'YWl0KHRpbWVvdXQ9MTApCiAgICAgICAgICAgICAgICBleGNlcHQgc3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZDogcGFzcwog'
    'ICAgICAgICAgICBpZiBwcm9jIGFuZCBwcm9jLnBvbGwoKSBpcyBOb25lOgogICAgICAgICAgICAgICAgcHJvYy50ZXJtaW5h'
    'dGUoKQogICAgICAgICAgICAgICAgdHJ5OiBwcm9jLndhaXQodGltZW91dD0zKQogICAgICAgICAgICAgICAgZXhjZXB0IHN1'
    'YnByb2Nlc3MuVGltZW91dEV4cGlyZWQ6CiAgICAgICAgICAgICAgICAgICAgcHJvYy5raWxsKCkKICAgICAgICAgICAgICAg'
    'ICAgICBwcm9jLndhaXQoKQogICAgICAgICAgICB0cnk6IHBvcnRhbC5wb3N0KCdjbG9zZScsYXV0aCkKICAgICAgICAgICAg'
    'ZXhjZXB0IE9TRXJyb3I6IHBhc3MKCgpkZWYgaW50ZXJhY3RpdmUodG9rZW4sZGV2aWNlKToKICAgIGRlZiBoYW5ndXAoKl8p'
    'OgogICAgICAgIHJhaXNlIEtleWJvYXJkSW50ZXJydXB0CiAgICBpZiBvcy5uYW1lID09ICdwb3NpeCc6CiAgICAgICAgc2ln'
    'bmFsLnNpZ25hbChzaWduYWwuU0lHSFVQLGhhbmd1cCkKICAgICAgICBzaWduYWwuc2lnbmFsKHNpZ25hbC5TSUdURVJNLGhh'
    'bmd1cCkKICAgIHRyeToKICAgICAgICBydW5fb3duZWQodG9rZW4sZGV2aWNlKQogICAgZXhjZXB0IEtleWJvYXJkSW50ZXJy'
    'dXB0OgogICAgICAgIHJldHVybgogICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsUnVudGltZUVycm9yLHN1YnByb2Nl'
    'c3MuU3VicHJvY2Vzc0Vycm9yKSBhcyBlcnI6CiAgICAgICAgaWYgaXNpbnN0YW5jZShlcnIsdXJsbGliLmVycm9yLkhUVFBF'
    'cnJvcik6CiAgICAgICAgICAgIHdoeT17NDAxOifQn9GA0L7QstC10YDRjNGC0LUg0YLQvtC60LXQvSDRg9GB0YLRgNC+0LnR'
    'gdGC0LLQsC4nLDQwOTon0KPQttC1INC+0YLQutGA0YvRgtCwINC30LDRj9Cy0LrQsCDQuNC70Lgg0LLRgdC1INC80LXRgdGC'
    '0LAg0LfQsNC90Y/RgtGLLicsNTAzOifQodC10YDQstC40YEg0L/QvtC00LTQtdGA0LbQutC4INCy0YDQtdC80LXQvdC90L4g'
    '0L3QtdC00L7RgdGC0YPQv9C10L0uJ30uZ2V0KGVyci5jb2RlLCfQodC10YDQstC40YEg0LLQtdGA0L3Rg9C7IEhUVFAgJytz'
    'dHIoZXJyLmNvZGUpKQogICAgICAgIGVsc2U6CiAgICAgICAgICAgIHdoeT1zdHIoZXJyKQogICAgICAgIHByaW50KCfQltC4'
    '0LLQsNGPINC30LDRj9Cy0LrQsCDQt9Cw0LLQtdGA0YjQtdC90LAuICcrd2h5LGZsdXNoPVRydWUpCiAgICAgICAgaWYgc3lz'
    'LnN0ZGluLmlzYXR0eSgpOgogICAgICAgICAgICB0cnk6IGlucHV0KCfQndCw0LbQvNC40YLQtSBFbnRlciwg0YfRgtC+0LHR'
    'iyDQt9Cw0LrRgNGL0YLRjCDQvtC60L3Qvi4nKQogICAgICAgICAgICBleGNlcHQgRU9GRXJyb3I6IHBhc3MKCgpkZWYgd2lu'
    'ZG93c19pZGVudGl0eSgpOgogICAgZnJvbSBjdHlwZXMgaW1wb3J0IHdpbnR5cGVzCgogICAgY2xhc3MgQmxvYihjdHlwZXMu'
    'U3RydWN0dXJlKToKICAgICAgICBfZmllbGRzXyA9IFsoJ3NpemUnLHdpbnR5cGVzLkRXT1JEKSwoJ2RhdGEnLGN0eXBlcy5j'
    'X3ZvaWRfcCldCgogICAgc3RhdGUgPSBqc29uLmxvYWRzKChQYXRoKG9zLmVudmlyb25bJ0xPQ0FMQVBQREFUQSddKS8nRXZn'
    'ZW5pdW1OZXR3b3JrL3ByaXZhdGUvc3RhdGUuanNvbicpLnJlYWRfdGV4dCgndXRmLTgtc2lnJykpCiAgICBlbmNyeXB0ZWQg'
    'PSBiYXNlNjQuYjY0ZGVjb2RlKHN0YXRlWyd0b2tlbiddLHZhbGlkYXRlPVRydWUpCiAgICBidWYgPSBjdHlwZXMuY3JlYXRl'
    'X3N0cmluZ19idWZmZXIoZW5jcnlwdGVkKQogICAgc291cmNlID0gQmxvYihsZW4oZW5jcnlwdGVkKSxjdHlwZXMuY2FzdChi'
    'dWYsY3R5cGVzLmNfdm9pZF9wKSkKICAgIHZhbHVlID0gQmxvYigpCiAgICBvayA9IGN0eXBlcy53aW5kbGwuY3J5cHQzMi5D'
    'cnlwdFVucHJvdGVjdERhdGEoY3R5cGVzLmJ5cmVmKHNvdXJjZSksTm9uZSxOb25lLE5vbmUsTm9uZSwxLGN0eXBlcy5ieXJl'
    'Zih2YWx1ZSkpCiAgICBpZiBub3Qgb2s6IHJhaXNlIE9TRXJyb3IoJ1dpbmRvd3Mg0L3QtSDQvtGC0LrRgNGL0LvQsCDRgtC+'
    '0LrQtdC9INGN0YLQvtC5INGD0YfRkdGC0L3QvtC5INC30LDQv9C40YHQuC4nKQogICAgdHJ5OgogICAgICAgIHJldHVybiBj'
    'dHlwZXMuc3RyaW5nX2F0KHZhbHVlLmRhdGEsdmFsdWUuc2l6ZSkuZGVjb2RlKCd1dGYtOCcpLCBzdGF0ZVsnZGV2aWNlJ10K'
    'ICAgIGZpbmFsbHk6CiAgICAgICAgY3R5cGVzLm1lbXNldCh2YWx1ZS5kYXRhLDAsdmFsdWUuc2l6ZSkKICAgICAgICBjdHlw'
    'ZXMud2luZGxsLmtlcm5lbDMyLkxvY2FsRnJlZShjdHlwZXMuY192b2lkX3AodmFsdWUuZGF0YSkpCgoKaWYgX19uYW1lX18g'
    'PT0gJ19fbWFpbl9fJyBhbmQgb3MubmFtZSA9PSAnbnQnOgogICAgdHJ5OgogICAgICAgIGludGVyYWN0aXZlKCp3aW5kb3dz'
    'X2lkZW50aXR5KCkpCiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixUeXBlRXJyb3IsS2V5RXJyb3IpOgogICAgICAg'
    'IHByaW50KCfQndC1INGD0LTQsNC70L7RgdGMINC+0YLQutGA0YvRgtGMINGB0L7RhdGA0LDQvdGR0L3QvdGL0Lkg0YLQvtC6'
    '0LXQvS4g0J/QvtC00YLQstC10YDQtNC40YLQtSDQtdCz0L4g0LIg0L/RgNC40LvQvtC20LXQvdC40LguJykKICAgICAgICBp'
    'ZiBzeXMuc3RkaW4uaXNhdHR5KCk6IGlucHV0KCfQndCw0LbQvNC40YLQtSBFbnRlciwg0YfRgtC+0LHRiyDQt9Cw0LrRgNGL'
    '0YLRjCDQvtC60L3Qvi4nKQo='
)
STANDALONE_GUI_PY_B64 = (
    'IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwpmcm9tIF9fZnV0dXJlX18gaW1wb3J0IGFubm90YXRpb25zCgppbXBvcnQgYmFzZTY0'
    'CmltcG9ydCBodHRwLnNlcnZlcgppbXBvcnQganNvbgppbXBvcnQgb3MKaW1wb3J0IHBhdGhsaWIKaW1wb3J0IHJlCmltcG9y'
    'dCBzZWxlY3QKaW1wb3J0IHNlY3JldHMKaW1wb3J0IHNodXRpbAppbXBvcnQgc3VicHJvY2VzcwppbXBvcnQgc3lzCmltcG9y'
    'dCB0aHJlYWRpbmcKaW1wb3J0IHVybGxpYi5wYXJzZQoKQVBQX05BTUUgPSAiRXZnZW5pdW1WUE4iClZQTiA9ICIvdXNyL2xv'
    'Y2FsL2Jpbi92cG4iCkhFUkUgPSBwYXRobGliLlBhdGgoX19maWxlX18pLnJlc29sdmUoKS5wYXJlbnQKUU1MX0ZJTEUgPSBI'
    'RVJFIC8gImV2Z2VuaXVtX2d1aS5xbWwiCk1BWF9CT0RZID0gNjQgKiAxMDI0CgoKZGVmIGZpbmRfcW1sX3J1bnRpbWUoKSAt'
    'PiBzdHIgfCBOb25lOgogICAgZm9yIGNhbmRpZGF0ZSBpbiAoCiAgICAgICAgIi91c3IvYmluL3FtbDYiLAogICAgICAgICIv'
    'dXNyL2Jpbi9xbWwtcXQ2IiwKICAgICAgICAiL3Vzci9saWIvcXQ2L2Jpbi9xbWwiLAogICAgICAgICIvdXNyL2xpYjY0L3F0'
    'Ni9iaW4vcW1sIiwKICAgICAgICAiL3Vzci9iaW4vcW1sIiwKICAgICk6CiAgICAgICAgaWYgcGF0aGxpYi5QYXRoKGNhbmRp'
    'ZGF0ZSkuaXNfZmlsZSgpIGFuZCBvcy5hY2Nlc3MoY2FuZGlkYXRlLCBvcy5YX09LKToKICAgICAgICAgICAgcmV0dXJuIGNh'
    'bmRpZGF0ZQogICAgcmV0dXJuIHNodXRpbC53aGljaCgicW1sNiIpIG9yIHNodXRpbC53aGljaCgicW1sLXF0NiIpIG9yIHNo'
    'dXRpbC53aGljaCgicW1sIikKCgpkZWYgcnVuX3ZwbihhcmdzOiBsaXN0W3N0cl0sIHRpbWVvdXQ6IGludCA9IDc1MCwgc2Vj'
    'cmV0X2lucHV0OiBzdHIgfCBOb25lID0gTm9uZSkgLT4gc3RyOgogICAgc3RkaW5fb3B0aW9ucyA9IHsiaW5wdXQiOiBzZWNy'
    'ZXRfaW5wdXR9IGlmIHNlY3JldF9pbnB1dCBpcyBub3QgTm9uZSBlbHNlIHsic3RkaW4iOiBzdWJwcm9jZXNzLkRFVk5VTEx9'
    'CiAgICBjcCA9IHN1YnByb2Nlc3MucnVuKAogICAgICAgIFtWUE4sICphcmdzXSwKICAgICAgICB0ZXh0PVRydWUsCiAgICAg'
    'ICAgc3Rkb3V0PXN1YnByb2Nlc3MuUElQRSwKICAgICAgICBzdGRlcnI9c3VicHJvY2Vzcy5QSVBFLAogICAgICAgIHRpbWVv'
    'dXQ9dGltZW91dCwKICAgICAgICAqKnN0ZGluX29wdGlvbnMsCiAgICAgICAgY2hlY2s9RmFsc2UsCiAgICApCiAgICBpZiBj'
    'cC5yZXR1cm5jb2RlICE9IDA6CiAgICAgICAgZGV0YWlsID0gKGNwLnN0ZGVyciBvciBjcC5zdGRvdXQgb3IgZiJleGl0IHtj'
    'cC5yZXR1cm5jb2RlfSIpLnN0cmlwKCkKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoZGV0YWlsKQogICAgcmV0dXJuIChj'
    'cC5zdGRvdXQgb3IgIiIpLnN0cmlwKCkKCgpkZWYgcnVuX3Zwbl9qc29uKGFyZ3M6IGxpc3Rbc3RyXSkgLT4gZGljdDoKICAg'
    'IHJhdyA9IHJ1bl92cG4oYXJncywgdGltZW91dD0xMCkKICAgIHRyeToKICAgICAgICBkYXRhID0ganNvbi5sb2FkcyhyYXcp'
    'CiAgICBleGNlcHQganNvbi5KU09ORGVjb2RlRXJyb3IgYXMgZXhjOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcihmIlZQ'
    'TiBNYW5hZ2VyINCy0LXRgNC90YPQuyDQvdC10LrQvtGA0YDQtdC60YLQvdGL0LkgSlNPTjoge2V4Y30iKSBmcm9tIGV4Ywog'
    'ICAgaWYgbm90IGlzaW5zdGFuY2UoZGF0YSwgZGljdCk6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCJWUE4gTWFuYWdl'
    'ciDQstC10YDQvdGD0Lsg0L3QtdC+0LbQuNC00LDQvdC90YvQuSDQvtGC0LLQtdGCLiIpCiAgICByZXR1cm4gZGF0YQoKCmRl'
    'ZiBlbmNvZGVfdWlfcGF5bG9hZChwYXlsb2FkOiBkaWN0KSAtPiBzdHI6CiAgICByYXcgPSBqc29uLmR1bXBzKHBheWxvYWQs'
    'IGVuc3VyZV9hc2NpaT1GYWxzZSwgc2VwYXJhdG9ycz0oIiwiLCAiOiIpKQogICAgcXVvdGVkID0gdXJsbGliLnBhcnNlLnF1'
    'b3RlKHJhdywgc2FmZT0iIikKICAgIHJldHVybiBiYXNlNjQuYjY0ZW5jb2RlKHF1b3RlZC5lbmNvZGUoImFzY2lpIikpLmRl'
    'Y29kZSgiYXNjaWkiKQoKCmNsYXNzIFB1YmxpY1BvcnQ6CiAgICBkZWYgX19pbml0X18oc2VsZik6CiAgICAgICAgc2VsZi5s'
    'b2NrID0gdGhyZWFkaW5nLkxvY2soKQogICAgICAgIHNlbGYucHJvY2VzcyA9IE5vbmUKICAgICAgICBzZWxmLmFkZHJlc3Mg'
    'PSAiIgoKICAgIGRlZiBzdGF0dXMoc2VsZik6CiAgICAgICAgd2l0aCBzZWxmLmxvY2s6CiAgICAgICAgICAgIGlmIHNlbGYu'
    'cHJvY2VzcyBhbmQgc2VsZi5wcm9jZXNzLnBvbGwoKSBpcyBub3QgTm9uZToKICAgICAgICAgICAgICAgIHNlbGYuX2Nsb3Nl'
    'KCkKICAgICAgICAgICAgcmV0dXJuIHNlbGYuYWRkcmVzcwoKICAgIGRlZiBfY2xvc2Uoc2VsZik6CiAgICAgICAgaWYgc2Vs'
    'Zi5wcm9jZXNzOgogICAgICAgICAgICBzZWxmLnByb2Nlc3Muc3RkaW4uY2xvc2UoKQogICAgICAgICAgICBzZWxmLnByb2Nl'
    'c3Mud2FpdCh0aW1lb3V0PTUpCiAgICAgICAgICAgIHNlbGYucHJvY2Vzcy5zdGRvdXQuY2xvc2UoKQogICAgICAgICAgICBz'
    'ZWxmLnByb2Nlc3Muc3RkZXJyLmNsb3NlKCkKICAgICAgICAgICAgc2VsZi5wcm9jZXNzID0gTm9uZQogICAgICAgIHNlbGYu'
    'YWRkcmVzcyA9ICIiCgogICAgZGVmIGNsb3NlKHNlbGYpOgogICAgICAgIHdpdGggc2VsZi5sb2NrOgogICAgICAgICAgICBz'
    'ZWxmLl9jbG9zZSgpCgogICAgZGVmIG9wZW4oc2VsZiwgcG9ydCwgcHJvdG9jb2wpOgogICAgICAgIGlmIHR5cGUocG9ydCkg'
    'aXMgbm90IGludCBvciBub3QgMSA8PSBwb3J0IDw9IDY1NTM1IG9yIHByb3RvY29sIG5vdCBpbiAoInRjcCIsInVkcCIsImJv'
    'dGgiKToKICAgICAgICAgICAgcmFpc2UgVmFsdWVFcnJvcigi0JLQstC10LTQuNGC0LUg0LvQvtC60LDQu9GM0L3Ri9C5INC/'
    '0L7RgNGCINC+0YIgMSDQtNC+IDY1NTM1LiIpCiAgICAgICAgd2l0aCBzZWxmLmxvY2s6CiAgICAgICAgICAgIHNlbGYuX2Ns'
    'b3NlKCkKICAgICAgICAgICAgY2hpbGQgPSBzdWJwcm9jZXNzLlBvcGVuKAogICAgICAgICAgICAgICAgWyIvdXNyL2Jpbi9z'
    'dWRvIiwiLW4iLCIvdXNyL2xvY2FsL3NiaW4vdnBuY3RsIiwiaW50ZXJuYWwtcHVibGljLXBvcnQiLHN0cihwb3J0KSxwcm90'
    'b2NvbF0sCiAgICAgICAgICAgICAgICBzdGRpbj1zdWJwcm9jZXNzLlBJUEUsIHN0ZG91dD1zdWJwcm9jZXNzLlBJUEUsIHN0'
    'ZGVycj1zdWJwcm9jZXNzLlBJUEUsIHRleHQ9VHJ1ZSkKICAgICAgICAgICAgc2VsZi5wcm9jZXNzID0gY2hpbGQKICAgICAg'
    'ICAgICAgdHJ5OgogICAgICAgICAgICAgICAgcmVhZGFibGUsIF8sIF8gPSBzZWxlY3Quc2VsZWN0KFtjaGlsZC5zdGRvdXRd'
    'LCBbXSwgW10sIDI1KQogICAgICAgICAgICAgICAgYWRkcmVzcyA9IGNoaWxkLnN0ZG91dC5yZWFkbGluZSgpLnN0cmlwKCkg'
    'aWYgcmVhZGFibGUgZWxzZSAiIgogICAgICAgICAgICAgICAgaWYgbm90IHJlLmZ1bGxtYXRjaChyIjE5NVwuMjA5XC4yMTFc'
    'LjE2MzozMlswMV1bMC05XXsyfSIsIGFkZHJlc3MpOgogICAgICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigi'
    'SFNWRFMg0L3QtSDQvtGC0LrRgNGL0Lsg0L/QvtGA0YIuINCf0YDQvtCy0LXRgNGM0YLQtSDRgtC+0LrQtdC9INC4INGB0LLR'
    'j9C30Ywg0YEg0YHQtdGA0LLQtdGA0L7QvC4iKQogICAgICAgICAgICAgICAgc2VsZi5hZGRyZXNzID0gYWRkcmVzcwogICAg'
    'ICAgICAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICAgICAgICAgIHNlbGYuX2Nsb3NlKCkKICAgICAgICAgICAg'
    'ICAgIHJhaXNlCgoKY2xhc3MgQXBpU2VydmVyKGh0dHAuc2VydmVyLlRocmVhZGluZ0hUVFBTZXJ2ZXIpOgogICAgZGFlbW9u'
    'X3RocmVhZHMgPSBUcnVlCiAgICBhbGxvd19yZXVzZV9hZGRyZXNzID0gRmFsc2UKCiAgICBkZWYgX19pbml0X18oc2VsZiwg'
    'YWRkcmVzcywgaGFuZGxlciwgdG9rZW46IHN0cik6CiAgICAgICAgc3VwZXIoKS5fX2luaXRfXyhhZGRyZXNzLCBoYW5kbGVy'
    'KQogICAgICAgIHNlbGYudG9rZW4gPSB0b2tlbgogICAgICAgIHNlbGYucHVibGljX3BvcnQgPSBQdWJsaWNQb3J0KCkKCgpj'
    'bGFzcyBIYW5kbGVyKGh0dHAuc2VydmVyLkJhc2VIVFRQUmVxdWVzdEhhbmRsZXIpOgogICAgc2VydmVyOiBBcGlTZXJ2ZXIK'
    'CiAgICBkZWYgbG9nX21lc3NhZ2Uoc2VsZiwgX2Zvcm1hdDogc3RyLCAqX2FyZ3MpIC0+IE5vbmU6CiAgICAgICAgcmV0dXJu'
    'CgogICAgZGVmIF9oZWFkZXJzKHNlbGYsIHN0YXR1czogaW50ID0gMjAwLCBjb250ZW50X3R5cGU6IHN0ciA9ICJhcHBsaWNh'
    'dGlvbi9qc29uOyBjaGFyc2V0PXV0Zi04IikgLT4gTm9uZToKICAgICAgICBzZWxmLnNlbmRfcmVzcG9uc2Uoc3RhdHVzKQog'
    'ICAgICAgIHNlbGYuc2VuZF9oZWFkZXIoIkNvbnRlbnQtVHlwZSIsIGNvbnRlbnRfdHlwZSkKICAgICAgICBzZWxmLnNlbmRf'
    'aGVhZGVyKCJDYWNoZS1Db250cm9sIiwgIm5vLXN0b3JlIikKICAgICAgICBzZWxmLnNlbmRfaGVhZGVyKCJBY2Nlc3MtQ29u'
    'dHJvbC1BbGxvdy1PcmlnaW4iLCAiKiIpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigiQWNjZXNzLUNvbnRyb2wtQWxsb3ct'
    'SGVhZGVycyIsICJDb250ZW50LVR5cGUsIFgtRXZnZW5pdW0tVG9rZW4iKQogICAgICAgIHNlbGYuc2VuZF9oZWFkZXIoIkFj'
    'Y2Vzcy1Db250cm9sLUFsbG93LU1ldGhvZHMiLCAiR0VULCBQT1NULCBPUFRJT05TIikKICAgICAgICBzZWxmLmVuZF9oZWFk'
    'ZXJzKCkKCiAgICBkZWYgX2pzb24oc2VsZiwgcGF5bG9hZDogZGljdCwgc3RhdHVzOiBpbnQgPSAyMDApIC0+IE5vbmU6CiAg'
    'ICAgICAgZGF0YSA9IGpzb24uZHVtcHMocGF5bG9hZCwgZW5zdXJlX2FzY2lpPUZhbHNlLCBzZXBhcmF0b3JzPSgiLCIsICI6'
    'IikpLmVuY29kZSgidXRmLTgiKQogICAgICAgIHNlbGYuc2VuZF9yZXNwb25zZShzdGF0dXMpCiAgICAgICAgc2VsZi5zZW5k'
    'X2hlYWRlcigiQ29udGVudC1UeXBlIiwgImFwcGxpY2F0aW9uL2pzb247IGNoYXJzZXQ9dXRmLTgiKQogICAgICAgIHNlbGYu'
    'c2VuZF9oZWFkZXIoIkNvbnRlbnQtTGVuZ3RoIiwgc3RyKGxlbihkYXRhKSkpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigi'
    'Q2FjaGUtQ29udHJvbCIsICJuby1zdG9yZSIpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigiQWNjZXNzLUNvbnRyb2wtQWxs'
    'b3ctT3JpZ2luIiwgIioiKQogICAgICAgIHNlbGYuc2VuZF9oZWFkZXIoIkFjY2Vzcy1Db250cm9sLUFsbG93LUhlYWRlcnMi'
    'LCAiQ29udGVudC1UeXBlLCBYLUV2Z2VuaXVtLVRva2VuIikKICAgICAgICBzZWxmLnNlbmRfaGVhZGVyKCJBY2Nlc3MtQ29u'
    'dHJvbC1BbGxvdy1NZXRob2RzIiwgIkdFVCwgUE9TVCwgT1BUSU9OUyIpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBzZWxm'
    'LmVuZF9oZWFkZXJzKCkKICAgICAgICAgICAgc2VsZi53ZmlsZS53cml0ZShkYXRhKQogICAgICAgIGV4Y2VwdCAoQnJva2Vu'
    'UGlwZUVycm9yLCBDb25uZWN0aW9uUmVzZXRFcnJvcik6CiAgICAgICAgICAgICMgVGhlIFVJIG1heSBoYXZlIGNsb3NlZCBv'
    'ciBjYW5jZWxlZCBhIHBvbGwuIERvIG5vdCBlbWl0IGEgc2Vjb25kIHJlc3BvbnNlLgogICAgICAgICAgICByZXR1cm4KCiAg'
    'ICBkZWYgX2F1dGhvcml6ZWQoc2VsZikgLT4gYm9vbDoKICAgICAgICByZXR1cm4gc2VjcmV0cy5jb21wYXJlX2RpZ2VzdCgK'
    'ICAgICAgICAgICAgc2VsZi5oZWFkZXJzLmdldCgiWC1Fdmdlbml1bS1Ub2tlbiIsICIiKSwKICAgICAgICAgICAgc2VsZi5z'
    'ZXJ2ZXIudG9rZW4sCiAgICAgICAgKQoKICAgIGRlZiBfcmVxdWlyZV9hdXRoKHNlbGYpIC0+IGJvb2w6CiAgICAgICAgaWYg'
    'c2VsZi5fYXV0aG9yaXplZCgpOgogICAgICAgICAgICByZXR1cm4gVHJ1ZQogICAgICAgIHNlbGYuX2pzb24oeyJvayI6IEZh'
    'bHNlLCAiZXJyb3IiOiAidW5hdXRob3JpemVkIn0sIDQwMykKICAgICAgICByZXR1cm4gRmFsc2UKCiAgICBkZWYgX3JlYWRf'
    'anNvbihzZWxmKSAtPiBkaWN0OgogICAgICAgIHRyeToKICAgICAgICAgICAgbGVuZ3RoID0gaW50KHNlbGYuaGVhZGVycy5n'
    'ZXQoIkNvbnRlbnQtTGVuZ3RoIiwgIjAiKSkKICAgICAgICBleGNlcHQgVmFsdWVFcnJvciBhcyBleGM6CiAgICAgICAgICAg'
    'IHJhaXNlIFJ1bnRpbWVFcnJvcigi0J3QtdC60L7RgNGA0LXQutGC0L3Ri9C5IENvbnRlbnQtTGVuZ3RoLiIpIGZyb20gZXhj'
    'CiAgICAgICAgaWYgbGVuZ3RoIDwgMCBvciBsZW5ndGggPiBNQVhfQk9EWToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVy'
    'cm9yKCLQodC70LjRiNC60L7QvCDQsdC+0LvRjNGI0L7QuSDQt9Cw0L/RgNC+0YEuIikKICAgICAgICByYXcgPSBzZWxmLnJm'
    'aWxlLnJlYWQobGVuZ3RoKQogICAgICAgIHRyeToKICAgICAgICAgICAgcGF5bG9hZCA9IGpzb24ubG9hZHMocmF3LmRlY29k'
    'ZSgidXRmLTgiKSBpZiByYXcgZWxzZSAie30iKQogICAgICAgIGV4Y2VwdCAoVW5pY29kZURlY29kZUVycm9yLCBqc29uLkpT'
    'T05EZWNvZGVFcnJvcikgYXMgZXhjOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoZiLQndC10LrQvtGA0YDQtdC6'
    '0YLQvdGL0LkgSlNPTjoge2V4Y30iKSBmcm9tIGV4YwogICAgICAgIGlmIG5vdCBpc2luc3RhbmNlKHBheWxvYWQsIGRpY3Qp'
    'OgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoItCe0LbQuNC00LDQu9GB0Y8gSlNPTiBvYmplY3QuIikKICAgICAg'
    'ICByZXR1cm4gcGF5bG9hZAoKICAgIGRlZiBkb19PUFRJT05TKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgc2VsZi5faGVhZGVy'
    'cygyMDQpCgogICAgZGVmIGRvX0dFVChzZWxmKSAtPiBOb25lOgogICAgICAgIGlmIG5vdCBzZWxmLl9yZXF1aXJlX2F1dGgo'
    'KToKICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgdHJ5OgogICAgICAgICAgICBpZiBzZWxmLnBhdGggPT0gIi9hcGkvc3Rh'
    'dGUiOgogICAgICAgICAgICAgICAgc3RhdGUgPSBydW5fdnBuX2pzb24oWyJ1aSIsICJzdGF0ZSJdKQogICAgICAgICAgICAg'
    'ICAgc3RhdGVbInB1YmxpY19wb3J0Il0gPSBzZWxmLnNlcnZlci5wdWJsaWNfcG9ydC5zdGF0dXMoKQogICAgICAgICAgICAg'
    'ICAgc2VsZi5fanNvbih7Im9rIjogVHJ1ZSwgInN0YXRlIjogc3RhdGV9KQogICAgICAgICAgICAgICAgcmV0dXJuCiAgICAg'
    'ICAgICAgIGlmIHNlbGYucGF0aCA9PSAiL2FwaS9ydW5uaW5nIjoKICAgICAgICAgICAgICAgIHNlbGYuX2pzb24oeyJvayI6'
    'IFRydWUsICJydW5uaW5nIjogcnVuX3Zwbl9qc29uKFsidWkiLCAicnVubmluZyJdKX0pCiAgICAgICAgICAgICAgICByZXR1'
    'cm4KICAgICAgICAgICAgaWYgc2VsZi5wYXRoID09ICIvYXBpL2hlYWx0aCI6CiAgICAgICAgICAgICAgICBzZWxmLl9qc29u'
    'KHsib2siOiBUcnVlLCAiYXBwIjogQVBQX05BTUV9KQogICAgICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgICAgIHNlbGYu'
    'X2pzb24oeyJvayI6IEZhbHNlLCAiZXJyb3IiOiAibm90IGZvdW5kIn0sIDQwNCkKICAgICAgICBleGNlcHQgRXhjZXB0aW9u'
    'IGFzIGV4YzoKICAgICAgICAgICAgc2VsZi5fanNvbih7Im9rIjogRmFsc2UsICJlcnJvciI6IHN0cihleGMpfSwgNTAwKQoK'
    'ICAgIGRlZiBkb19QT1NUKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgaWYgbm90IHNlbGYuX3JlcXVpcmVfYXV0aCgpOgogICAg'
    'ICAgICAgICByZXR1cm4KICAgICAgICB0cnk6CiAgICAgICAgICAgIHBheWxvYWQgPSBzZWxmLl9yZWFkX2pzb24oKQogICAg'
    'ICAgICAgICBpZiBzZWxmLnBhdGggPT0gIi9hcGkvYWN0aW9uIjoKICAgICAgICAgICAgICAgIGFjdGlvbiA9IHBheWxvYWQu'
    'Z2V0KCJhY3Rpb24iKQogICAgICAgICAgICAgICAgaWYgYWN0aW9uID09ICJsaXZlLXN1cHBvcnQiOgogICAgICAgICAgICAg'
    'ICAgICAgIGNvbW1hbmQgPSBbIi91c3IvYmluL3N1ZG8iLCItbiIsIi91c3IvbG9jYWwvc2Jpbi92cG5jdGwiLCJpbnRlcm5h'
    'bC1saXZlLXN1cHBvcnQiXQogICAgICAgICAgICAgICAgICAgIGZvciBuYW1lLCBmbGFnIGluICgKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgKCJ4LXRlcm1pbmFsLWVtdWxhdG9yIiwgIi1lIiksCiAgICAgICAgICAgICAgICAgICAgICAgICgicHR5eGlz'
    'IiwgIi0tIiksCiAgICAgICAgICAgICAgICAgICAgICAgICgia2d4IiwgIi0tIiksCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICgia29uc29sZSIsICItZSIpLAogICAgICAgICAgICAgICAgICAgICAgICAoImdub21lLXRlcm1pbmFsIiwgIi0tIiksCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICgieGZjZTQtdGVybWluYWwiLCAiLXgiKSwKICAgICAgICAgICAgICAgICAgICAgICAg'
    'KCJraXR0eSIsICItLSIpLAogICAgICAgICAgICAgICAgICAgICAgICAoImFsYWNyaXR0eSIsICItZSIpLAogICAgICAgICAg'
    'ICAgICAgICAgICAgICAoImZvb3QiLCAiLWUiKSwKICAgICAgICAgICAgICAgICAgICAgICAgKCJ3ZXp0ZXJtIiwgInN0YXJ0'
    'IiwgIi0tIiksCiAgICAgICAgICAgICAgICAgICAgICAgICgieHRlcm0iLCAiLWUiKSwKICAgICAgICAgICAgICAgICAgICAp'
    'OgogICAgICAgICAgICAgICAgICAgICAgICBleGVjdXRhYmxlID0gc2h1dGlsLndoaWNoKG5hbWUpCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgIGlmIGV4ZWN1dGFibGU6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzdWJwcm9jZXNzLlBvcGVuKFtl'
    'eGVjdXRhYmxlLGZsYWcsKmNvbW1hbmRdLHN0YXJ0X25ld19zZXNzaW9uPVRydWUpCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBzZWxmLl9qc29uKHsib2siOiBUcnVlLCAib3V0cHV0IjogIiJ9KQogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'cmV0dXJuCiAgICAgICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCLQntGC0LrRgNC+0LnRgtC1INGC0LXRgNC8'
    '0LjQvdCw0Lsg0Lgg0LLRi9C/0L7Qu9C90LjRgtC1IHZwbiBsaXZlLXN1cHBvcnQuIikKICAgICAgICAgICAgICAgIGlmIGFj'
    'dGlvbiBpbiAoInB1YmxpYy1vcGVuIiwicHVibGljLWNsb3NlIik6CiAgICAgICAgICAgICAgICAgICAgaWYgYWN0aW9uID09'
    'ICJwdWJsaWMtb3BlbiI6CiAgICAgICAgICAgICAgICAgICAgICAgIHNlbGYuc2VydmVyLnB1YmxpY19wb3J0Lm9wZW4ocGF5'
    'bG9hZC5nZXQoInBvcnQiKSxwYXlsb2FkLmdldCgicHJvdG9jb2wiKSkKICAgICAgICAgICAgICAgICAgICBlbHNlOgogICAg'
    'ICAgICAgICAgICAgICAgICAgICBzZWxmLnNlcnZlci5wdWJsaWNfcG9ydC5jbG9zZSgpCiAgICAgICAgICAgICAgICAgICAg'
    'c2VsZi5fanNvbih7Im9rIjogVHJ1ZSwgIm91dHB1dCI6IHNlbGYuc2VydmVyLnB1YmxpY19wb3J0LnN0YXR1cygpfSkKICAg'
    'ICAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgICAgIGlmIGFjdGlvbiA9PSAidG9rZW4tc2F2ZSI6CiAgICAg'
    'ICAgICAgICAgICAgICAgc2VsZi5zZXJ2ZXIucHVibGljX3BvcnQuY2xvc2UoKQogICAgICAgICAgICAgICAgdG9rZW4gPSBl'
    'bmNvZGVfdWlfcGF5bG9hZChwYXlsb2FkKQogICAgICAgICAgICAgICAgb3V0cHV0ID0gcnVuX3ZwbihbInVpIiwgImFjdGlv'
    'biIsICItIl0sIHNlY3JldF9pbnB1dD10b2tlbikKICAgICAgICAgICAgICAgIHJlcGx5ID0geyJvayI6IFRydWUsICJvdXRw'
    'dXQiOiBvdXRwdXR9CiAgICAgICAgICAgICAgICBpZiBwYXlsb2FkLmdldCgiYWN0aW9uIikgaW4gKCJ0b2tlbi1zYXZlIiwg'
    'ImJpbGxpbmctcmVmcmVzaCIpOgogICAgICAgICAgICAgICAgICAgIHN0YXRlID0gcnVuX3Zwbl9qc29uKFsidWkiLCAic3Rh'
    'dGUiXSkKICAgICAgICAgICAgICAgICAgICBzdGF0ZVsicHVibGljX3BvcnQiXSA9IHNlbGYuc2VydmVyLnB1YmxpY19wb3J0'
    'LnN0YXR1cygpCiAgICAgICAgICAgICAgICAgICAgcmVwbHlbInN0YXRlIl0gPSBzdGF0ZQogICAgICAgICAgICAgICAgc2Vs'
    'Zi5fanNvbihyZXBseSkKICAgICAgICAgICAgICAgIHJldHVybgogICAgICAgICAgICBpZiBzZWxmLnBhdGggPT0gIi9hcGkv'
    'dG9nZ2xlIjoKICAgICAgICAgICAgICAgIG91dHB1dCA9IHJ1bl92cG4oWyJ0b2dnbGUiXSkKICAgICAgICAgICAgICAgIHNl'
    'bGYuX2pzb24oeyJvayI6IFRydWUsICJvdXRwdXQiOiBvdXRwdXQsICJzdGF0ZSI6IHJ1bl92cG5fanNvbihbInVpIiwgInN0'
    'YXRlIl0pfSkKICAgICAgICAgICAgICAgIHJldHVybgogICAgICAgICAgICBzZWxmLl9qc29uKHsib2siOiBGYWxzZSwgImVy'
    'cm9yIjogIm5vdCBmb3VuZCJ9LCA0MDQpCiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbiBhcyBleGM6CiAgICAgICAgICAgIHNl'
    'bGYuX2pzb24oeyJvayI6IEZhbHNlLCAiZXJyb3IiOiBzdHIoZXhjKX0sIDUwMCkKCgpkZWYgc3RhdGVfbG9nX3BhdGgoKSAt'
    'PiBwYXRobGliLlBhdGg6CiAgICByb290ID0gcGF0aGxpYi5QYXRoKG9zLmVudmlyb24uZ2V0KCJYREdfU1RBVEVfSE9NRSIs'
    'IHBhdGhsaWIuUGF0aC5ob21lKCkgLyAiLmxvY2FsIiAvICJzdGF0ZSIpKQogICAgcGF0aCA9IHJvb3QgLyAiZXZnZW5pdW0t'
    'bmV0d29yayIgLyAiZ3VpLmxvZyIKICAgIHBhdGgucGFyZW50Lm1rZGlyKHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkK'
    'ICAgIHJldHVybiBwYXRoCgoKZGVmIGxhdW5jaF9kZXRhY2hlZCgpIC0+IGludDoKICAgIGlmIG5vdCBRTUxfRklMRS5pc19m'
    'aWxlKCk6CiAgICAgICAgcHJpbnQoZiLQndC1INC90LDQudC00LXQvSDQuNC90YLQtdGA0YTQtdC50YE6IHtRTUxfRklMRX0i'
    'LCBmaWxlPXN5cy5zdGRlcnIpCiAgICAgICAgcmV0dXJuIDEKICAgIGlmIG5vdCBmaW5kX3FtbF9ydW50aW1lKCk6CiAgICAg'
    'ICAgcHJpbnQoItCd0LUg0L3QsNC50LTQtdC9IFF0IDYgUU1MIHJ1bnRpbWUgKEFyY2g6IHF0Ni1kZWNsYXJhdGl2ZTsgRmVk'
    'b3JhOiBxdDYtcXRkZWNsYXJhdGl2ZS1kZXZlbCkuIiwgZmlsZT1zeXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCiAgICBs'
    'b2dfcGF0aCA9IHN0YXRlX2xvZ19wYXRoKCkKICAgIHdpdGggbG9nX3BhdGgub3BlbigiYWIiLCBidWZmZXJpbmc9MCkgYXMg'
    'bG9nOgogICAgICAgIHN1YnByb2Nlc3MuUG9wZW4oCiAgICAgICAgICAgIFtzeXMuZXhlY3V0YWJsZSwgc3RyKHBhdGhsaWIu'
    'UGF0aChfX2ZpbGVfXykucmVzb2x2ZSgpKV0sCiAgICAgICAgICAgIHN0ZGluPXN1YnByb2Nlc3MuREVWTlVMTCwKICAgICAg'
    'ICAgICAgc3Rkb3V0PWxvZywKICAgICAgICAgICAgc3RkZXJyPWxvZywKICAgICAgICAgICAgc3RhcnRfbmV3X3Nlc3Npb249'
    'VHJ1ZSwKICAgICAgICAgICAgY2xvc2VfZmRzPVRydWUsCiAgICAgICAgKQogICAgcmV0dXJuIDAKCgpkZWYgcnVuX2d1aSgp'
    'IC0+IGludDoKICAgIHFtbCA9IGZpbmRfcW1sX3J1bnRpbWUoKQogICAgaWYgbm90IHFtbDoKICAgICAgICBwcmludCgi0J3Q'
    'tSDQvdCw0LnQtNC10L0gUXQgNiBRTUwgcnVudGltZSAoQXJjaDogcXQ2LWRlY2xhcmF0aXZlOyBGZWRvcmE6IHF0Ni1xdGRl'
    'Y2xhcmF0aXZlLWRldmVsKS4iLCBmaWxlPXN5cy5zdGRlcnIpCiAgICAgICAgcmV0dXJuIDEKICAgIGlmIG5vdCBRTUxfRklM'
    'RS5pc19maWxlKCk6CiAgICAgICAgcHJpbnQoZiLQndC1INC90LDQudC00LXQvSDQuNC90YLQtdGA0YTQtdC50YE6IHtRTUxf'
    'RklMRX0iLCBmaWxlPXN5cy5zdGRlcnIpCiAgICAgICAgcmV0dXJuIDEKCiAgICB0b2tlbiA9IHNlY3JldHMudG9rZW5fdXJs'
    'c2FmZSgzMikKICAgIHNlcnZlciA9IEFwaVNlcnZlcigoIjEyNy4wLjAuMSIsIDApLCBIYW5kbGVyLCB0b2tlbikKICAgIHBv'
    'cnQgPSBpbnQoc2VydmVyLnNlcnZlcl9hZGRyZXNzWzFdKQogICAgdGhyZWFkID0gdGhyZWFkaW5nLlRocmVhZCh0YXJnZXQ9'
    'c2VydmVyLnNlcnZlX2ZvcmV2ZXIsIG5hbWU9ImV2Z2VuaXVtLWd1aS1hcGkiLCBkYWVtb249VHJ1ZSkKICAgIHRocmVhZC5z'
    'dGFydCgpCgogICAgZW52ID0gb3MuZW52aXJvbi5jb3B5KCkKICAgIGVudi5zZXRkZWZhdWx0KCJRVF9RVUlDS19DT05UUk9M'
    'U19TVFlMRSIsICJCYXNpYyIpCiAgICBlbnYuc2V0ZGVmYXVsdCgiUU1MX0RJU0FCTEVfRElTS19DQUNIRSIsICIwIikKCiAg'
    'ICB0cnk6CiAgICAgICAgY3AgPSBzdWJwcm9jZXNzLnJ1bigKICAgICAgICAgICAgW3FtbCwgc3RyKFFNTF9GSUxFKSwgIi0t'
    'Iiwgc3RyKHBvcnQpLCB0b2tlbl0sCiAgICAgICAgICAgIGVudj1lbnYsCiAgICAgICAgICAgIGNoZWNrPUZhbHNlLAogICAg'
    'ICAgICkKICAgICAgICByZXR1cm4gaW50KGNwLnJldHVybmNvZGUpCiAgICBmaW5hbGx5OgogICAgICAgIHNlcnZlci5wdWJs'
    'aWNfcG9ydC5jbG9zZSgpCiAgICAgICAgc2VydmVyLnNodXRkb3duKCkKICAgICAgICBzZXJ2ZXIuc2VydmVyX2Nsb3NlKCkK'
    'ICAgICAgICB0aHJlYWQuam9pbih0aW1lb3V0PTIpCgoKZGVmIHNlbGZfdGVzdCgpIC0+IGludDoKICAgIHNhbXBsZSA9IHsi'
    'YWN0aW9uIjogImFwcF9hZGQiLCAidGFyZ2V0IjogIi9vcHQvZXhhbXBsZS9iaW4vYXBwIn0KICAgIHRva2VuID0gZW5jb2Rl'
    'X3VpX3BheWxvYWQoc2FtcGxlKQogICAgZGVjb2RlZCA9IHVybGxpYi5wYXJzZS51bnF1b3RlKGJhc2U2NC5iNjRkZWNvZGUo'
    'dG9rZW4pLmRlY29kZSgiYXNjaWkiKSkKICAgIGFzc2VydCBqc29uLmxvYWRzKGRlY29kZWQpID09IHNhbXBsZQogICAgYXNz'
    'ZXJ0IE1BWF9CT0RZIDw9IDEwMjQgKiAxMDI0CiAgICBxbWwgPSBIRVJFIC8gImV2Z2VuaXVtX2d1aS5xbWwiCiAgICBpZiBx'
    'bWwuZXhpc3RzKCk6CiAgICAgICAgdGV4dCA9IHFtbC5yZWFkX3RleHQoZW5jb2Rpbmc9InV0Zi04IikKICAgICAgICBhc3Nl'
    'cnQgIkV2Z2VuaXVtVlBOIiBpbiB0ZXh0CiAgICAgICAgYXNzZXJ0ICIvYXBpL3J1bm5pbmciIGluIHRleHQKICAgICAgICBh'
    'c3NlcnQgIi9hcGkvYWN0aW9uIiBpbiB0ZXh0CiAgICBwcmludCgiZXZnZW5pdW0tZ3VpIHNlbGYtdGVzdCBPSyIpCiAgICBy'
    'ZXR1cm4gMAoKCmRlZiBtYWluKCkgLT4gaW50OgogICAgaWYgIi0tc2VsZi10ZXN0IiBpbiBzeXMuYXJndjoKICAgICAgICBy'
    'ZXR1cm4gc2VsZl90ZXN0KCkKICAgIGlmICItLWRldGFjaCIgaW4gc3lzLmFyZ3Y6CiAgICAgICAgcmV0dXJuIGxhdW5jaF9k'
    'ZXRhY2hlZCgpCiAgICByZXR1cm4gcnVuX2d1aSgpCgoKaWYgX19uYW1lX18gPT0gIl9fbWFpbl9fIjoKICAgIHJhaXNlIFN5'
    'c3RlbUV4aXQobWFpbigpKQo='
)

STANDALONE_GUI_QML_B64 = (
    'aW1wb3J0IFF0UXVpY2sKaW1wb3J0IFF0UW1sCmltcG9ydCBRdFF1aWNrLkNvbnRyb2xzIGFzIEMKaW1wb3J0IFF0UXVpY2su'
    'TGF5b3V0cwoKQy5BcHBsaWNhdGlvbldpbmRvdyB7CiAgICBpZDogcm9vdAogICAgd2lkdGg6IDEwNDAKICAgIGhlaWdodDog'
    'NzAwCiAgICBtaW5pbXVtV2lkdGg6IDg2MAogICAgbWluaW11bUhlaWdodDogNTgwCiAgICB2aXNpYmxlOiB0cnVlCiAgICB0'
    'aXRsZTogIkV2Z2VuaXVtVlBOIgogICAgY29sb3I6ICIjMTQxMjE3IgogICAgZmxhZ3M6IFF0LldpbmRvdyB8IFF0LkZyYW1l'
    'bGVzc1dpbmRvd0hpbnQgfCBRdC5XaW5kb3dTeXN0ZW1NZW51SGludCB8IFF0LldpbmRvd01pbmltaXplQnV0dG9uSGludAoK'
    'ICAgIHJlYWRvbmx5IHByb3BlcnR5IGNvbG9yIGJnOiAiIzE0MTIxNyIKICAgIHJlYWRvbmx5IHByb3BlcnR5IGNvbG9yIHN1'
    'cmZhY2U6ICIjMjExYzI0IgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29sb3Igc2lkZWJhcjogIiMxOTE1MWMiCiAgICByZWFk'
    'b25seSBwcm9wZXJ0eSBjb2xvciBzaWRlYmFySG92ZXI6ICIjMmIyMDJhIgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29sb3Ig'
    'YWNjZW50OiAiI2ZmNTg2ZCIKICAgIHJlYWRvbmx5IHByb3BlcnR5IGNvbG9yIGFjY2VudFNvZnQ6ICIjM2EyMDJkIgogICAg'
    'cmVhZG9ubHkgcHJvcGVydHkgY29sb3IgdGV4dE1haW46ICIjZmZmMWU5IgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29sb3Ig'
    'dGV4dE11dGVkOiAiI2JhYThhZiIKICAgIHJlYWRvbmx5IHByb3BlcnR5IGNvbG9yIGJvcmRlcjogIiM0ODMwM2MiCiAgICBy'
    'ZWFkb25seSBwcm9wZXJ0eSBjb2xvciBnb29kOiAiI2E2ZDhjMiIKICAgIHJlYWRvbmx5IHByb3BlcnR5IGNvbG9yIGJhZDog'
    'IiNmZmFkOWUiCgogICAgZm9udC5mYW1pbHk6ICJOb3RvIFNhbnMiCiAgICBwYWxldHRlLndpbmRvdzogYmcKICAgIHBhbGV0'
    'dGUud2luZG93VGV4dDogdGV4dE1haW4KICAgIHBhbGV0dGUuYmFzZTogIiMxODEzMWIiCiAgICBwYWxldHRlLmFsdGVybmF0'
    'ZUJhc2U6IHN1cmZhY2UKICAgIHBhbGV0dGUudGV4dDogdGV4dE1haW4KICAgIHBhbGV0dGUuYnV0dG9uOiAiIzI5MjAyYiIK'
    'ICAgIHBhbGV0dGUuYnV0dG9uVGV4dDogdGV4dE1haW4KICAgIHBhbGV0dGUuaGlnaGxpZ2h0OiBhY2NlbnQKICAgIHBhbGV0'
    'dGUuaGlnaGxpZ2h0ZWRUZXh0OiAiIzE4MGQxMyIKICAgIHBhbGV0dGUucGxhY2Vob2xkZXJUZXh0OiB0ZXh0TXV0ZWQKICAg'
    'IHBhbGV0dGUubWlkOiBib3JkZXIKICAgIHBhbGV0dGUubGlnaHQ6IGJvcmRlcgogICAgcGFsZXR0ZS5kYXJrOiB0ZXh0TXV0'
    'ZWQKCiAgICBwcm9wZXJ0eSBzdHJpbmcgcmVwb3J0VGV4dDogIiIKICAgIHByb3BlcnR5IHN0cmluZyByZXBvcnRJZDogIiIK'
    'ICAgIHByb3BlcnR5IGludCBwYWdlSW5kZXg6IDAKICAgIHByb3BlcnR5IGJvb2wgYnVzeTogZmFsc2UKICAgIHByb3BlcnR5'
    'IHN0cmluZyBlcnJvclRleHQ6ICIiCiAgICBwcm9wZXJ0eSBzdHJpbmcgcG9sbEVycm9yVGV4dDogIiIKICAgIHByb3BlcnR5'
    'IHN0cmluZyB1cGRhdGVTdGF0dXNUZXh0OiAiIgogICAgcHJvcGVydHkgdmFyIHN0YXRlOiAoe30pCiAgICBwcm9wZXJ0eSB2'
    'YXIgcnVubmluZ0FwcHM6IFtdCiAgICBwcm9wZXJ0eSBib29sIHRva2VuRWRpdGluZzogZmFsc2UKICAgIHByb3BlcnR5IGJv'
    'b2wgZGV2aWNlRWRpdGluZzogZmFsc2UKICAgIHJlYWRvbmx5IHByb3BlcnR5IGJvb2wgdG9rZW5TYXZlZDogQm9vbGVhbihy'
    'b290LnR1bm5lbC5oYXNfdG9rZW4pCiAgICByZWFkb25seSBwcm9wZXJ0eSBib29sIHRva2VuTG9ja2VkOiB0b2tlblNhdmVk'
    'ICYmICF0b2tlbkVkaXRpbmcKICAgIHJlYWRvbmx5IHByb3BlcnR5IHZhciB0dW5uZWw6IHJvb3Quc3RhdGUudHVubmVsIHx8'
    'ICh7fSkKICAgIHJlYWRvbmx5IHByb3BlcnR5IHZhciBwb2xpY3k6IHJvb3Quc3RhdGUucG9saWN5IHx8ICh7fSkKICAgIHJl'
    'YWRvbmx5IHByb3BlcnR5IHZhciBiaWxsaW5nOiByb290LnN0YXRlLmJpbGxpbmcgfHwgcm9vdC50dW5uZWwuYmlsbGluZyB8'
    'fCAoe30pCiAgICByZWFkb25seSBwcm9wZXJ0eSBib29sIGhhc0JpbGxpbmc6IEJvb2xlYW4ocm9vdC5iaWxsaW5nICYmIHJv'
    'b3QuYmlsbGluZy50YXJpZmYpCiAgICByZWFkb25seSBwcm9wZXJ0eSBib29sIGJpbGxpbmdBY2Nlc3NFbmFibGVkOiByb290'
    'LmJpbGxpbmcuYWNjZXNzX2VuYWJsZWQgIT09IGZhbHNlCiAgICByZWFkb25seSBwcm9wZXJ0eSBib29sIGJpbGxpbmdWcG5B'
    'bGxvd2VkOiByb290LmJpbGxpbmcudnBuX2FsbG93ZWQgIT09IGZhbHNlCiAgICByZWFkb25seSBwcm9wZXJ0eSBib29sIGJp'
    'bGxpbmdCbG9ja2VkOiByb290Lmhhc0JpbGxpbmcgJiYgKCFyb290LmJpbGxpbmdBY2Nlc3NFbmFibGVkIHx8ICFyb290LmJp'
    'bGxpbmdWcG5BbGxvd2VkKQogICAgcmVhZG9ubHkgcHJvcGVydHkgYm9vbCBiaWxsaW5nVW5wYWlkTm90aWNlOiBCb29sZWFu'
    'KHJvb3QuYmlsbGluZy51bnBhaWRfbm90aWNlKQogICAgcmVhZG9ubHkgcHJvcGVydHkgc3RyaW5nIGJpbGxpbmdTdGF0dXM6'
    'IFN0cmluZyhyb290LmJpbGxpbmcuc3RhdHVzIHx8ICIiKQogICAgcmVhZG9ubHkgcHJvcGVydHkgc3RyaW5nIGNhdGVnb3J5'
    'OiBbIiIsICJhcHBsaWNhdGlvbnMiLCAibmV0d29ya3MiLCAicG9ydHMiLCAiZG5zIiwgIiIsICIiXVtwYWdlSW5kZXhdCiAg'
    'ICBwcm9wZXJ0eSBib29sIHNob3dCYXNlOiBmYWxzZQoKICAgIHJlYWRvbmx5IHByb3BlcnR5IHZhciBhcmdzOiBRdC5hcHBs'
    'aWNhdGlvbi5hcmd1bWVudHMKICAgIHJlYWRvbmx5IHByb3BlcnR5IHN0cmluZyBhcGlUb2tlbjogYXJncy5sZW5ndGggPj0g'
    'MiA/IFN0cmluZyhhcmdzW2FyZ3MubGVuZ3RoIC0gMV0pIDogIiIKICAgIHJlYWRvbmx5IHByb3BlcnR5IHN0cmluZyBhcGlQ'
    'b3J0OiBhcmdzLmxlbmd0aCA+PSAzID8gU3RyaW5nKGFyZ3NbYXJncy5sZW5ndGggLSAyXSkgOiAiMCIKICAgIHJlYWRvbmx5'
    'IHByb3BlcnR5IHN0cmluZyBhcGlCYXNlOiAiaHR0cDovLzEyNy4wLjAuMToiICsgYXBpUG9ydAoKICAgIHByb3BlcnR5IGJv'
    'b2wgc3RhdGVQZW5kaW5nOiBmYWxzZQogICAgcHJvcGVydHkgYm9vbCBydW5uaW5nUGVuZGluZzogZmFsc2UKCiAgICBmdW5j'
    'dGlvbiBhcGkobWV0aG9kLCBwYXRoLCBib2R5LCBjYWxsYmFjaywgb3BlcmF0aW9uKSB7CiAgICAgICAgY29uc3QgeGhyID0g'
    'bmV3IFhNTEh0dHBSZXF1ZXN0KCkKICAgICAgICBsZXQgZmluaXNoZWQgPSBmYWxzZQogICAgICAgIGNvbnN0IHRpbWVyID0g'
    'cmVxdWVzdFRpbWVyLmNyZWF0ZU9iamVjdChyb290KQogICAgICAgIGZ1bmN0aW9uIGZpbmlzaChlcnJvciwgcGF5bG9hZCkg'
    'ewogICAgICAgICAgICBpZiAoZmluaXNoZWQpCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgZmluaXNoZWQg'
    'PSB0cnVlCiAgICAgICAgICAgIHRpbWVyLnN0b3AoKQogICAgICAgICAgICB0aW1lci5kZXN0cm95KCkKICAgICAgICAgICAg'
    'aWYgKHBhdGggPT09ICIvYXBpL3N0YXRlIikgcm9vdC5zdGF0ZVBlbmRpbmcgPSBmYWxzZQogICAgICAgICAgICBpZiAocGF0'
    'aCA9PT0gIi9hcGkvcnVubmluZyIpIHJvb3QucnVubmluZ1BlbmRpbmcgPSBmYWxzZQogICAgICAgICAgICBpZiAob3BlcmF0'
    'aW9uKSB7CiAgICAgICAgICAgICAgICByb290LmJ1c3kgPSBmYWxzZQogICAgICAgICAgICAgICAgcm9vdC5lcnJvclRleHQg'
    'PSBlcnJvciB8fCAiIgogICAgICAgICAgICB9IGVsc2UgewogICAgICAgICAgICAgICAgcm9vdC5wb2xsRXJyb3JUZXh0ID0g'
    'ZXJyb3IgfHwgIiIKICAgICAgICAgICAgfQogICAgICAgICAgICBpZiAoIWVycm9yICYmIGNhbGxiYWNrKSBjYWxsYmFjayhw'
    'YXlsb2FkKQogICAgICAgIH0KICAgICAgICB0aW1lci5pbnRlcnZhbCA9IG9wZXJhdGlvbiA/IDc4MDAwMCA6IDEyMDAwCiAg'
    'ICAgICAgdGltZXIudHJpZ2dlcmVkLmNvbm5lY3QoZnVuY3Rpb24oKSB7CiAgICAgICAgICAgIGZpbmlzaChvcGVyYXRpb24g'
    'PyAi0J7RgtCy0LXRgiDQvtC/0LXRgNCw0YbQuNC4INC90LUg0L/QvtC70YPRh9C10L0uINCf0YDQvtCy0LXRgNGMIHZwbiBz'
    'dGF0dXMg0L/QtdGA0LXQtCDQv9C+0LLRgtC+0YDQvdGL0Lwg0L/QtdGA0LXQutC70Y7Rh9C10L3QuNC10LwuIiA6ICLQntC/'
    '0YDQvtGBINGB0L7RgdGC0L7Rj9C90LjRjyDQvdC1INC30LDQstC10YDRiNC40LvRgdGPIiwgbnVsbCkKICAgICAgICAgICAg'
    'eGhyLmFib3J0KCkKICAgICAgICB9KQogICAgICAgIHhoci5vcGVuKG1ldGhvZCwgYXBpQmFzZSArIHBhdGgsIHRydWUpCiAg'
    'ICAgICAgeGhyLnNldFJlcXVlc3RIZWFkZXIoIlgtRXZnZW5pdW0tVG9rZW4iLCBhcGlUb2tlbikKICAgICAgICBpZiAoYm9k'
    'eSAhPT0gbnVsbCkKICAgICAgICAgICAgeGhyLnNldFJlcXVlc3RIZWFkZXIoIkNvbnRlbnQtVHlwZSIsICJhcHBsaWNhdGlv'
    'bi9qc29uOyBjaGFyc2V0PXV0Zi04IikKICAgICAgICB4aHIub25yZWFkeXN0YXRlY2hhbmdlID0gZnVuY3Rpb24oKSB7CiAg'
    'ICAgICAgICAgIGlmICh4aHIucmVhZHlTdGF0ZSAhPT0gWE1MSHR0cFJlcXVlc3QuRE9ORSB8fCBmaW5pc2hlZCkKICAgICAg'
    'ICAgICAgICAgIHJldHVybgogICAgICAgICAgICBsZXQgcGF5bG9hZCA9IG51bGwKICAgICAgICAgICAgdHJ5IHsgcGF5bG9h'
    'ZCA9IEpTT04ucGFyc2UoU3RyaW5nKHhoci5yZXNwb25zZVRleHQgfHwgInt9IikpIH0KICAgICAgICAgICAgY2F0Y2ggKGUp'
    'IHsgZmluaXNoKCLQndC1INGD0LTQsNC70L7RgdGMINGA0LDQt9C+0LHRgNCw0YLRjCDQvtGC0LLQtdGCINC70L7QutCw0LvR'
    'jNC90L7Qs9C+IEFQSSIsIG51bGwpOyByZXR1cm4gfQogICAgICAgICAgICBpZiAoeGhyLnN0YXR1cyA8IDIwMCB8fCB4aHIu'
    'c3RhdHVzID49IDMwMCB8fCAhcGF5bG9hZC5vaykgewogICAgICAgICAgICAgICAgZmluaXNoKFN0cmluZyhwYXlsb2FkLmVy'
    'cm9yIHx8ICgiSFRUUCAiICsgeGhyLnN0YXR1cykpLCBudWxsKQogICAgICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgICAg'
    'IH0KICAgICAgICAgICAgZmluaXNoKG51bGwsIHBheWxvYWQpCiAgICAgICAgfQogICAgICAgIHRpbWVyLnN0YXJ0KCkKICAg'
    'ICAgICB4aHIuc2VuZChib2R5ID09PSBudWxsID8gbnVsbCA6IEpTT04uc3RyaW5naWZ5KGJvZHkpKQogICAgfQoKICAgIENv'
    'bXBvbmVudCB7CiAgICAgICAgaWQ6IHJlcXVlc3RUaW1lcgogICAgICAgIFRpbWVyIHsgcmVwZWF0OiBmYWxzZSB9CiAgICB9'
    'CgogICAgZnVuY3Rpb24gcmVmcmVzaFN0YXRlKCkgewogICAgICAgIGlmIChzdGF0ZVBlbmRpbmcpIHJldHVybgogICAgICAg'
    'IHN0YXRlUGVuZGluZyA9IHRydWUKICAgICAgICBhcGkoIkdFVCIsICIvYXBpL3N0YXRlIiwgbnVsbCwgZnVuY3Rpb24ocGF5'
    'bG9hZCkgewogICAgICAgICAgICByb290LnN0YXRlID0gcGF5bG9hZC5zdGF0ZSB8fCAoe30pCiAgICAgICAgfSkKICAgIH0K'
    'CiAgICBmdW5jdGlvbiByZWZyZXNoUnVubmluZygpIHsKICAgICAgICBpZiAocnVubmluZ1BlbmRpbmcpIHJldHVybgogICAg'
    'ICAgIHJ1bm5pbmdQZW5kaW5nID0gdHJ1ZQogICAgICAgIGFwaSgiR0VUIiwgIi9hcGkvcnVubmluZyIsIG51bGwsIGZ1bmN0'
    'aW9uKHBheWxvYWQpIHsKICAgICAgICAgICAgcm9vdC5ydW5uaW5nQXBwcyA9IChwYXlsb2FkLnJ1bm5pbmcgJiYgcGF5bG9h'
    'ZC5ydW5uaW5nLmFwcGxpY2F0aW9ucykgfHwgW10KICAgICAgICB9KQogICAgfQoKICAgIGZ1bmN0aW9uIGFjdGlvbihwYXls'
    'b2FkLCBvblN1Y2Nlc3MpIHsKICAgICAgICBjb25zdCBwb3J0QWN0aW9uID0gcGF5bG9hZC5hY3Rpb24gPT09ICJwdWJsaWMt'
    'b3BlbiIgfHwgcGF5bG9hZC5hY3Rpb24gPT09ICJwdWJsaWMtY2xvc2UiCiAgICAgICAgaWYgKGJ1c3kgfHwgKEJvb2xlYW4o'
    'c3RhdGUuY29ubmVjdGluZykgJiYgcGF5bG9hZC5hY3Rpb24gIT09ICJkaXNjb25uZWN0IiAmJiAhcG9ydEFjdGlvbikpCiAg'
    'ICAgICAgICAgIHJldHVybgogICAgICAgIGJ1c3kgPSB0cnVlCiAgICAgICAgYXBpKCJQT1NUIiwgIi9hcGkvYWN0aW9uIiwg'
    'cGF5bG9hZCwgZnVuY3Rpb24oX3JlcGx5KSB7CiAgICAgICAgICAgIHJvb3QuYnVzeSA9IGZhbHNlCiAgICAgICAgICAgIGlm'
    'IChfcmVwbHkuc3RhdGUpIHJvb3Quc3RhdGUgPSBfcmVwbHkuc3RhdGUKICAgICAgICAgICAgaWYgKG9uU3VjY2Vzcykgb25T'
    'dWNjZXNzKF9yZXBseSkKICAgICAgICAgICAgcm9vdC5yZWZyZXNoU3RhdGUoKQogICAgICAgICAgICByb290LnJlZnJlc2hS'
    'dW5uaW5nKCkKICAgICAgICB9LCB0cnVlKQogICAgfQoKICAgIGZ1bmN0aW9uIHRvZ2dsZVZwbigpIHsKICAgICAgICBpZiAo'
    'YnVzeSB8fCBCb29sZWFuKHN0YXRlLmNvbm5lY3RpbmcpKQogICAgICAgICAgICByZXR1cm4KICAgICAgICBidXN5ID0gdHJ1'
    'ZQogICAgICAgIGFwaSgiUE9TVCIsICIvYXBpL3RvZ2dsZSIsIHt9LCBmdW5jdGlvbihwYXlsb2FkKSB7CiAgICAgICAgICAg'
    'IHJvb3QuYnVzeSA9IGZhbHNlCiAgICAgICAgICAgIHJvb3Quc3RhdGUgPSBwYXlsb2FkLnN0YXRlIHx8ICh7fSkKICAgICAg'
    'ICB9LCB0cnVlKQogICAgfQoKICAgIGZ1bmN0aW9uIGZpbHRlcmVkUnVubmluZygpIHsKICAgICAgICBjb25zdCBuZWVkbGUg'
    'PSBhcHBTZWFyY2gudGV4dC50cmltKCkudG9Mb3dlckNhc2UoKQogICAgICAgIGlmICghbmVlZGxlLmxlbmd0aCkKICAgICAg'
    'ICAgICAgcmV0dXJuIHJ1bm5pbmdBcHBzCiAgICAgICAgcmV0dXJuIHJ1bm5pbmdBcHBzLmZpbHRlcihmdW5jdGlvbihhcHAp'
    'IHsKICAgICAgICAgICAgcmV0dXJuIFN0cmluZyhhcHAubmFtZSB8fCAiIikudG9Mb3dlckNhc2UoKS5pbmNsdWRlcyhuZWVk'
    'bGUpCiAgICAgICAgICAgICAgICB8fCBTdHJpbmcoYXBwLmV4ZSB8fCAiIikudG9Mb3dlckNhc2UoKS5pbmNsdWRlcyhuZWVk'
    'bGUpCiAgICAgICAgfSkKICAgIH0KCiAgICBmdW5jdGlvbiBmb3JtYXRCaWxsaW5nTW9udGgoY2FsKSB7CiAgICAgICAgaWYg'
    'KCFjYWwgfHwgIWNhbC55ZWFyIHx8ICFjYWwubW9udGgpCiAgICAgICAgICAgIHJldHVybiAiIgogICAgICAgIGNvbnN0IG5h'
    'bWVzID0gWyLQr9C90LLQsNGA0YwiLCAi0KTQtdCy0YDQsNC70YwiLCAi0JzQsNGA0YIiLCAi0JDQv9GA0LXQu9GMIiwgItCc'
    '0LDQuSIsICLQmNGO0L3RjCIsCiAgICAgICAgICAgICAgICAgICAgICAgItCY0Y7Qu9GMIiwgItCQ0LLQs9GD0YHRgiIsICLQ'
    'odC10L3RgtGP0LHRgNGMIiwgItCe0LrRgtGP0LHRgNGMIiwgItCd0L7Rj9Cx0YDRjCIsICLQlNC10LrQsNCx0YDRjCJdCiAg'
    'ICAgICAgY29uc3QgaWR4ID0gTnVtYmVyKGNhbC5tb250aCkgLSAxCiAgICAgICAgY29uc3QgbmFtZSA9IChpZHggPj0gMCAm'
    'JiBpZHggPCBuYW1lcy5sZW5ndGgpID8gbmFtZXNbaWR4XSA6IFN0cmluZyhjYWwubW9udGgpCiAgICAgICAgcmV0dXJuIG5h'
    'bWUgKyAiICIgKyBTdHJpbmcoY2FsLnllYXIpCiAgICB9CgogICAgZnVuY3Rpb24gY2FsZW5kYXJDZWxscyhjYWwsIHRvZGF5'
    'U3RyKSB7CiAgICAgICAgaWYgKCFjYWwgfHwgIWNhbC55ZWFyIHx8ICFjYWwubW9udGggfHwgIWNhbC5kYXlzKQogICAgICAg'
    'ICAgICByZXR1cm4gW10KICAgICAgICBjb25zdCBvZmZzZXQgPSAobmV3IERhdGUoRGF0ZS5VVEMoTnVtYmVyKGNhbC55ZWFy'
    'KSwgTnVtYmVyKGNhbC5tb250aCkgLSAxLCAxKSkuZ2V0VVRDRGF5KCkgKyA2KSAlIDcKICAgICAgICBjb25zdCBjZWxscyA9'
    'IFtdCiAgICAgICAgZm9yIChsZXQgaSA9IDA7IGkgPCBvZmZzZXQ7IGkrKykKICAgICAgICAgICAgY2VsbHMucHVzaCh7ZW1w'
    'dHk6IHRydWUsIGRheTogIiIsIHN0YXRlOiAiIiwgaXNUb2RheTogZmFsc2V9KQogICAgICAgIGZvciAobGV0IGkgPSAwOyBp'
    'IDwgY2FsLmRheXMubGVuZ3RoOyBpKyspIHsKICAgICAgICAgICAgY29uc3QgaXRlbSA9IGNhbC5kYXlzW2ldIHx8ICh7fSkK'
    'ICAgICAgICAgICAgY29uc3QgZGF0ZVN0ciA9IFN0cmluZyhpdGVtLmRhdGUgfHwgIiIpCiAgICAgICAgICAgIGNvbnN0IHBh'
    'cnRzID0gZGF0ZVN0ci5zcGxpdCgiLSIpCiAgICAgICAgICAgIGNvbnN0IGRheU51bSA9IHBhcnRzLmxlbmd0aCA9PT0gMyA/'
    'IFN0cmluZyhOdW1iZXIocGFydHNbMl0pKSA6IFN0cmluZyhpICsgMSkKICAgICAgICAgICAgY2VsbHMucHVzaCh7CiAgICAg'
    'ICAgICAgICAgICBlbXB0eTogZmFsc2UsCiAgICAgICAgICAgICAgICBkYXk6IGRheU51bSwKICAgICAgICAgICAgICAgIHN0'
    'YXRlOiBTdHJpbmcoaXRlbS5zdGF0ZSB8fCAib2ZmIiksCiAgICAgICAgICAgICAgICBpc1RvZGF5OiBCb29sZWFuKHRvZGF5'
    'U3RyICYmIGRhdGVTdHIgPT09IHRvZGF5U3RyKQogICAgICAgICAgICB9KQogICAgICAgIH0KICAgICAgICByZXR1cm4gY2Vs'
    'bHMKICAgIH0KCiAgICBmdW5jdGlvbiByZW1haW5pbmdEYXlzVGV4dChiKSB7CiAgICAgICAgaWYgKCFiIHx8ICFiLnRhcmlm'
    'ZikKICAgICAgICAgICAgcmV0dXJuICLigJQiCiAgICAgICAgaWYgKGIudGFyaWZmID09PSAiaW5maW5pdGUiIHx8IGIucmVt'
    'YWluaW5nX2RheXMgPT09IG51bGwgfHwgYi5yZW1haW5pbmdfZGF5cyA9PT0gdW5kZWZpbmVkKQogICAgICAgICAgICByZXR1'
    'cm4gIuKIniAo0LHQtdC3INC+0LPRgNCw0L3QuNGH0LXQvdC40LkpIgogICAgICAgIHJldHVybiBTdHJpbmcoTnVtYmVyKGIu'
    'cmVtYWluaW5nX2RheXMpKQogICAgfQoKICAgIGZ1bmN0aW9uIGJpbGxpbmdEYXRlc1RleHQoYikgewogICAgICAgIGlmICgh'
    'YikKICAgICAgICAgICAgcmV0dXJuICIiCiAgICAgICAgY29uc3QgcGFydHMgPSBbXQogICAgICAgIGlmIChiLnBhaWRfdW50'
    'aWwpIHBhcnRzLnB1c2goItCe0L/Qu9Cw0YfQtdC90L4g0L/QvjogIiArIFN0cmluZyhiLnBhaWRfdW50aWwpKQogICAgICAg'
    'IGlmIChiLmdyYWNlX3VudGlsKSBwYXJ0cy5wdXNoKCLQn9GA0L7RgdGA0L7Rh9C60LAg0LTQvjogIiArIFN0cmluZyhiLmdy'
    'YWNlX3VudGlsKSkKICAgICAgICBpZiAoYi5uZXh0X3BheW1lbnRfZGF0ZSkgcGFydHMucHVzaCgi0KHQu9C10LTRg9GO0YnQ'
    'sNGPINC+0L/Qu9Cw0YLQsDogIiArIFN0cmluZyhiLm5leHRfcGF5bWVudF9kYXRlKSkKICAgICAgICByZXR1cm4gcGFydHMu'
    'am9pbigiICDCtyAgIikKICAgIH0KCiAgICBmdW5jdGlvbiBzeW5jRXJyb3JUZXh0KGVycikgewogICAgICAgIGlmICghZXJy'
    'KQogICAgICAgICAgICByZXR1cm4gIiIKICAgICAgICBpZiAoZXJyID09PSAicmVxdWVzdF9yZWplY3RlZCIpCiAgICAgICAg'
    'ICAgIHJldHVybiAi0J/QvtC60LDQt9Cw0L3RiyDRgdC+0YXRgNCw0L3RkdC90L3Ri9C1INC00LDQvdC90YvQtTog0YHQtdGA'
    '0LLQtdGAINC+0YLQutC70L7QvdC40Lsg0LfQsNC/0YDQvtGBINC+0LHQvdC+0LLQu9C10L3QuNGPLiIKICAgICAgICByZXR1'
    'cm4gItCf0L7QutCw0LfQsNC90Ysg0YHQvtGF0YDQsNC90ZHQvdC90YvQtSDQtNCw0L3QvdGL0LU6INGB0LXRgNCy0LXRgCDR'
    'gdC10LnRh9Cw0YEg0L3QtdC00L7RgdGC0YPQv9C10L0uIgogICAgfQoKICAgIENvbXBvbmVudC5vbkNvbXBsZXRlZDogewog'
    'ICAgICAgIHJlZnJlc2hTdGF0ZSgpCiAgICAgICAgcmVmcmVzaFJ1bm5pbmcoKQogICAgfQoKICAgIFRpbWVyIHsKICAgICAg'
    'ICBpbnRlcnZhbDogMjUwMAogICAgICAgIHJlcGVhdDogdHJ1ZQogICAgICAgIHJ1bm5pbmc6IHRydWUKICAgICAgICBvblRy'
    'aWdnZXJlZDogcm9vdC5yZWZyZXNoU3RhdGUoKQogICAgfQoKICAgIEMuRGlhbG9nIHsKICAgICAgICBpZDogc3VwcG9ydERp'
    'YWxvZwogICAgICAgIHRpdGxlOiAi0J7RgtGH0ZHRgiDQtNC70Y8g0L/QvtC00LTQtdGA0LbQutC4IgogICAgICAgIG1vZGFs'
    'OiB0cnVlCiAgICAgICAgYW5jaG9ycy5jZW50ZXJJbjogcGFyZW50CiAgICAgICAgd2lkdGg6IE1hdGgubWluKHJvb3Qud2lk'
    'dGgtNjAsNzYwKQogICAgICAgIGhlaWdodDogTWF0aC5taW4ocm9vdC5oZWlnaHQtNTAsNjIwKQogICAgICAgIENvbHVtbkxh'
    'eW91dCB7CiAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgIHNwYWNpbmc6IDEyCiAgICAgICAg'
    'ICAgIEMuTGFiZWwgeyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyB0ZXh0OiAi0JLQtdGA'
    '0YHQuNGPLCDRjdGC0LDQv9GLINC/0L7QtNC60LvRjtGH0LXQvdC40Y8sINC+0YjQuNCx0LrQuCDQuCDQt9Cw0LzQtdGA0Ysu'
    'INCR0LXQtyDRgtC+0LrQtdC90L7Qsiwg0LrQu9GO0YfQtdC5LCDQuNGB0YLQvtGA0LjQuCDRgdCw0LnRgtC+0LIg0Lgg0YHQ'
    'v9C40YHQutCwINC/0YDQuNC70L7QttC10L3QuNC5LiDQntGC0L/RgNCw0LLQutCwINC00L7QsdGA0L7QstC+0LvRjNC90LDR'
    'jzsg0YHQtdGA0LLQtdGAINGF0YDQsNC90LjRgiDQvtGC0YfRkdGCINC00L4gNyDQtNC90LXQuS4iIH0KICAgICAgICAgICAg'
    'Qy5TY3JvbGxWaWV3IHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgTGF5b3V0LmZpbGxIZWlnaHQ6IHRydWUKICAgICAgICAg'
    'ICAgICAgIEMuVGV4dEFyZWEgeyB0ZXh0OiByb290LnJlcG9ydFRleHQ7IHJlYWRPbmx5OiB0cnVlOyBzZWxlY3RCeU1vdXNl'
    'OiB0cnVlOyB3cmFwTW9kZTogVGV4dEVkaXQuV3JhcDsgZm9udC5mYW1pbHk6ICJtb25vc3BhY2UiOyBmb250LnBpeGVsU2l6'
    'ZTogMTEgfQogICAgICAgICAgICB9CiAgICAgICAgICAgIEMuQ2hlY2tCb3ggeyBpZDogcmVwb3J0Q29uc2VudDsgdGV4dDog'
    'ItCg0LDQt9GA0LXRiNCw0Y4g0L7RgtC/0YDQsNCy0LjRgtGMINC/0L7QutCw0LfQsNC90L3Ri9C5INC+0YLRh9GR0YIg0LLQ'
    'u9Cw0LTQtdC70YzRhtGDIFZQTiIgfQogICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgRmxhdEJ1dHRv'
    'biB7IGxhYmVsOiAi0J7RgtC/0YDQsNCy0LjRgtGMIjsgcHJpbWFyeTogdHJ1ZTsgZW5hYmxlZEJ1dHRvbjogcmVwb3J0Q29u'
    'c2VudC5jaGVja2VkICYmICFyb290LmJ1c3k7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjoicmVwb3J0LXNlbmQi'
    'LHJlcG9ydF9pZDpyb290LnJlcG9ydElkLGNvbnNlbnQ6dHJ1ZX0sZnVuY3Rpb24oKXtzdXBwb3J0RGlhbG9nLmNsb3NlKCk7'
    'cm9vdC5lcnJvclRleHQ9ItCe0YLRh9GR0YIg0L7RgtC/0YDQsNCy0LvQtdC9LiBJRDogIityb290LnJlcG9ydElkfSkgfQog'
    'ICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0JfQsNC60YDRi9GC0YwiOyBvbkNsaWNrZWQ6IHN1cHBvcnRE'
    'aWFsb2cuY2xvc2UoKSB9CiAgICAgICAgICAgIH0KICAgICAgICAgICAgQy5MYWJlbCB7IHZpc2libGU6ICFyb290LnN0YXRl'
    'LmFjdGl2ZTsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsgdGV4dDogItCV0YHQu9C4INC3'
    '0LDRidC40YLQsCDQsdC70L7QutC40YDRg9C10YIg0YHQtdGC0YwsINC+0YLRh9GR0YIg0L7RgdGC0LDQvdC10YLRgdGPINC7'
    '0L7QutCw0LvRjNC90L4g0LTQviDQstC+0YHRgdGC0LDQvdC+0LLQu9C10L3QuNGPINC40LvQuCDRj9Cy0L3QvtCz0L4g0L7R'
    'gtC60LvRjtGH0LXQvdC40Y8gVlBOLiI7IGNvbG9yOiByb290LnRleHRNdXRlZCB9CiAgICAgICAgfQogICAgfQoKICAgIEMu'
    'RGlhbG9nIHsKICAgICAgICBpZDogdXBkYXRlRGlhbG9nCiAgICAgICAgdGl0bGU6ICLQmtCw0L3QsNC7INC+0LHQvdC+0LLQ'
    'u9C10L3QuNC5IgogICAgICAgIG1vZGFsOiB0cnVlCiAgICAgICAgYW5jaG9ycy5jZW50ZXJJbjogcGFyZW50CiAgICAgICAg'
    'd2lkdGg6IE1hdGgubWluKHJvb3Qud2lkdGggLSA2MCwgNTIwKQogICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAg'
    'IGFuY2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgIHNwYWNpbmc6IDE0CiAgICAgICAgICAgIEMuTGFiZWwgewogICAg'
    'ICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgd3JhcE1vZGU6IFRleHQuV3JhcAog'
    'ICAgICAgICAgICAgICAgY29sb3I6IHJvb3QudGV4dE1haW4KICAgICAgICAgICAgICAgIHRleHQ6ICLQktGL0LHQtdGA0LjR'
    'gtC1INC60LDQvdCw0Lsg0L7QsdC90L7QstC70LXQvdC40LkgRXZnZW5pdW1WUE4uINCh0YLQsNCx0LjQu9GM0L3QsNGPINCy'
    '0LXRgNGB0LjRjyDRgNC10LrQvtC80LXQvdC00YPQtdGC0YHRjyDQtNC70Y8g0L/QvtCy0YHQtdC00L3QtdCy0L3QvtC5INGA'
    '0LDQsdC+0YLRizsg0Y3QutGB0L/QtdGA0LjQvNC10L3RgtCw0LvRjNC90LDRjyDQv9C+0LvRg9GH0LDQtdGCINC90L7QstGL'
    '0LUg0YTRg9C90LrRhtC40Lgg0YDQsNC90YzRiNC1LiIKICAgICAgICAgICAgfQogICAgICAgICAgICBSb3dMYXlvdXQgewog'
    'ICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgc3BhY2luZzogMTAKICAgICAg'
    'ICAgICAgICAgIEZsYXRCdXR0b24gewogICAgICAgICAgICAgICAgICAgIGxhYmVsOiAi0KHRgtCw0LHQuNC70YzQvdCw0Y8g'
    '0LLQtdGA0YHQuNGPIgogICAgICAgICAgICAgICAgICAgIHByaW1hcnk6IHRydWUKICAgICAgICAgICAgICAgICAgICBlbmFi'
    'bGVkQnV0dG9uOiAhcm9vdC5idXN5CiAgICAgICAgICAgICAgICAgICAgb25DbGlja2VkOiB7CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgIHVwZGF0ZURpYWxvZy5jbG9zZSgpCiAgICAgICAgICAgICAgICAgICAgICAgIHJvb3QudXBkYXRlU3RhdHVzVGV4'
    'dCA9ICIiCiAgICAgICAgICAgICAgICAgICAgICAgIHJvb3QuYWN0aW9uKHthY3Rpb246ICJ1cGRhdGUiLCBjaGFubmVsOiAi'
    'c3RhYmxlIn0sIGZ1bmN0aW9uKHJlcGx5KSB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICByb290LnVwZGF0ZVN0YXR1'
    'c1RleHQgPSAocmVwbHkgJiYgcmVwbHkub3V0cHV0ID8gU3RyaW5nKHJlcGx5Lm91dHB1dCkudHJpbSgpIDogIiIpIHx8ICLQ'
    'ntCx0L3QvtCy0LvQtdC90LjQtSDQt9Cw0LLQtdGA0YjQtdC90L4iCiAgICAgICAgICAgICAgICAgICAgICAgIH0pCiAgICAg'
    'ICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7CiAgICAgICAg'
    'ICAgICAgICAgICAgbGFiZWw6ICLQrdC60YHQv9C10YDQuNC80LXQvdGC0LDQu9GM0L3QsNGPINCy0LXRgNGB0LjRjyIKICAg'
    'ICAgICAgICAgICAgICAgICBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5CiAgICAgICAgICAgICAgICAgICAgb25DbGlja2Vk'
    'OiB7CiAgICAgICAgICAgICAgICAgICAgICAgIHVwZGF0ZURpYWxvZy5jbG9zZSgpCiAgICAgICAgICAgICAgICAgICAgICAg'
    'IHJvb3QudXBkYXRlU3RhdHVzVGV4dCA9ICIiCiAgICAgICAgICAgICAgICAgICAgICAgIHJvb3QuYWN0aW9uKHthY3Rpb246'
    'ICJ1cGRhdGUiLCBjaGFubmVsOiAiZXhwZXJpbWVudGFsIn0sIGZ1bmN0aW9uKHJlcGx5KSB7CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICByb290LnVwZGF0ZVN0YXR1c1RleHQgPSAocmVwbHkgJiYgcmVwbHkub3V0cHV0ID8gU3RyaW5nKHJlcGx5'
    'Lm91dHB1dCkudHJpbSgpIDogIiIpIHx8ICLQntCx0L3QvtCy0LvQtdC90LjQtSDQt9Cw0LLQtdGA0YjQtdC90L4iCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgIH0pCiAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgfQogICAgICAgICAg'
    'ICAgICAgRmxhdEJ1dHRvbiB7CiAgICAgICAgICAgICAgICAgICAgbGFiZWw6ICLQntGC0LzQtdC90LAiCiAgICAgICAgICAg'
    'ICAgICAgICAgb25DbGlja2VkOiB1cGRhdGVEaWFsb2cuY2xvc2UoKQogICAgICAgICAgICAgICAgfQogICAgICAgICAgICB9'
    'CiAgICAgICAgfQogICAgfQoKICAgIGNvbXBvbmVudCBGbGF0QnV0dG9uOiBSZWN0YW5nbGUgewogICAgICAgIGlkOiBmbGF0'
    'QnV0dG9uCiAgICAgICAgcmVxdWlyZWQgcHJvcGVydHkgc3RyaW5nIGxhYmVsCiAgICAgICAgcHJvcGVydHkgYm9vbCBwcmlt'
    'YXJ5OiBmYWxzZQogICAgICAgIHByb3BlcnR5IGJvb2wgZGFuZ2VyOiBmYWxzZQogICAgICAgIHByb3BlcnR5IGJvb2wgZW5h'
    'YmxlZEJ1dHRvbjogdHJ1ZQogICAgICAgIHNpZ25hbCBjbGlja2VkKCkKICAgICAgICBpbXBsaWNpdEhlaWdodDogNDIKICAg'
    'ICAgICBpbXBsaWNpdFdpZHRoOiBNYXRoLm1heCg5MiwgYnV0dG9uVGV4dC5pbXBsaWNpdFdpZHRoICsgMjgpCiAgICAgICAg'
    'cmFkaXVzOiA1CiAgICAgICAgY29sb3I6ICFlbmFibGVkQnV0dG9uID8gIiMyYzI0MmYiCiAgICAgICAgICAgICAgOiBkYW5n'
    'ZXIgPyAoYnV0dG9uTW91c2UuY29udGFpbnNNb3VzZSA/ICIjNWIyOTM5IiA6ICIjM2EyMDJkIikKICAgICAgICAgICAgICA6'
    'IHByaW1hcnkgPyAoYnV0dG9uTW91c2UuY29udGFpbnNNb3VzZSA/ICIjZmY3Yjg5IiA6IHJvb3QuYWNjZW50KQogICAgICAg'
    'ICAgICAgIDogKGJ1dHRvbk1vdXNlLmNvbnRhaW5zTW91c2UgPyAiIzM4MjQzMiIgOiAiIzI5MjAyYiIpCiAgICAgICAgYm9y'
    'ZGVyLndpZHRoOiBwcmltYXJ5ID8gMCA6IDEKICAgICAgICBib3JkZXIuY29sb3I6IGRhbmdlciA/ICIjODc1NTY4IiA6IHJv'
    'b3QuYm9yZGVyCiAgICAgICAgb3BhY2l0eTogZW5hYmxlZEJ1dHRvbiA/IDEgOiAwLjQ1CiAgICAgICAgYWN0aXZlRm9jdXNP'
    'blRhYjogZW5hYmxlZEJ1dHRvbgogICAgICAgIEFjY2Vzc2libGUucm9sZTogQWNjZXNzaWJsZS5CdXR0b24KICAgICAgICBB'
    'Y2Nlc3NpYmxlLm5hbWU6IGxhYmVsCiAgICAgICAgQWNjZXNzaWJsZS5vblByZXNzQWN0aW9uOiBpZiAoZW5hYmxlZEJ1dHRv'
    'bikgY2xpY2tlZCgpCiAgICAgICAgS2V5cy5vblJldHVyblByZXNzZWQ6IGlmIChlbmFibGVkQnV0dG9uKSBjbGlja2VkKCkK'
    'ICAgICAgICBLZXlzLm9uU3BhY2VQcmVzc2VkOiBpZiAoZW5hYmxlZEJ1dHRvbikgY2xpY2tlZCgpCiAgICAgICAgUmVjdGFu'
    'Z2xlIHsgYW5jaG9ycy5maWxsOiBwYXJlbnQ7IGFuY2hvcnMubWFyZ2luczogLTM7IHJhZGl1czogNzsgY29sb3I6ICJ0cmFu'
    'c3BhcmVudCI7IGJvcmRlci5jb2xvcjogcm9vdC5hY2NlbnQ7IHZpc2libGU6IGZsYXRCdXR0b24uYWN0aXZlRm9jdXMgfQoK'
    'ICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAgaWQ6IGJ1dHRvblRleHQKICAgICAgICAgICAgYW5jaG9ycy5jZW50ZXJJ'
    'bjogcGFyZW50CiAgICAgICAgICAgIHRleHQ6IGZsYXRCdXR0b24ubGFiZWwKICAgICAgICAgICAgY29sb3I6ICFmbGF0QnV0'
    'dG9uLmVuYWJsZWRCdXR0b24gPyByb290LnRleHRNdXRlZCA6IGZsYXRCdXR0b24ucHJpbWFyeSA/ICIjMTgwZDEzIiA6IChm'
    'bGF0QnV0dG9uLmRhbmdlciA/IHJvb3QuYmFkIDogcm9vdC50ZXh0TWFpbikKICAgICAgICAgICAgZm9udC5waXhlbFNpemU6'
    'IDEzCiAgICAgICAgICAgIGZvbnQud2VpZ2h0OiBGb250LkRlbWlCb2xkCiAgICAgICAgfQogICAgICAgIE1vdXNlQXJlYSB7'
    'CiAgICAgICAgICAgIGlkOiBidXR0b25Nb3VzZQogICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgICAg'
    'ICBlbmFibGVkOiBmbGF0QnV0dG9uLmVuYWJsZWRCdXR0b24KICAgICAgICAgICAgaG92ZXJFbmFibGVkOiB0cnVlCiAgICAg'
    'ICAgICAgIGN1cnNvclNoYXBlOiBlbmFibGVkID8gUXQuUG9pbnRpbmdIYW5kQ3Vyc29yIDogUXQuQXJyb3dDdXJzb3IKICAg'
    'ICAgICAgICAgb25DbGlja2VkOiBmbGF0QnV0dG9uLmNsaWNrZWQoKQogICAgICAgIH0KICAgIH0KCiAgICBjb21wb25lbnQg'
    'TmF2QnV0dG9uOiBSZWN0YW5nbGUgewogICAgICAgIGlkOiBuYXYKICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBzdHJpbmcg'
    'bGFiZWwKICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBpbnQgaW5kZXgKICAgICAgICBwcm9wZXJ0eSBzdHJpbmcgc2hvcnRM'
    'YWJlbDogIiIKICAgICAgICBzaWduYWwgY2xpY2tlZCgpCiAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAg'
    'IGltcGxpY2l0V2lkdGg6IDE4NgogICAgICAgIGhlaWdodDogNDgKICAgICAgICByYWRpdXM6IDQKICAgICAgICBjb2xvcjog'
    'cm9vdC5wYWdlSW5kZXggPT09IGluZGV4ID8gIiMzYTIwMmQiIDogKG5hdk1vdXNlLmNvbnRhaW5zTW91c2UgPyByb290LnNp'
    'ZGViYXJIb3ZlciA6ICJ0cmFuc3BhcmVudCIpCgogICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgIGFuY2hvcnMuZmls'
    'bDogcGFyZW50CiAgICAgICAgICAgIGFuY2hvcnMubGVmdE1hcmdpbjogMTIKICAgICAgICAgICAgYW5jaG9ycy5yaWdodE1h'
    'cmdpbjogMTIKICAgICAgICAgICAgc3BhY2luZzogMTEKICAgICAgICAgICAgUmVjdGFuZ2xlIHsKICAgICAgICAgICAgICAg'
    'IGltcGxpY2l0V2lkdGg6IDI4CiAgICAgICAgICAgICAgICBpbXBsaWNpdEhlaWdodDogMjgKICAgICAgICAgICAgICAgIHJh'
    'ZGl1czogMwogICAgICAgICAgICAgICAgY29sb3I6IHJvb3QucGFnZUluZGV4ID09PSBuYXYuaW5kZXggPyByb290LmFjY2Vu'
    'dCA6ICIjMzAyMzMwIgogICAgICAgICAgICAgICAgQy5MYWJlbCB7CiAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5jZW50'
    'ZXJJbjogcGFyZW50CiAgICAgICAgICAgICAgICAgICAgdGV4dDogbmF2LnNob3J0TGFiZWwKICAgICAgICAgICAgICAgICAg'
    'ICBjb2xvcjogIndoaXRlIgogICAgICAgICAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAxMAogICAgICAgICAgICAgICAg'
    'ICAgIGZvbnQud2VpZ2h0OiBGb250LkJvbGQKICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgfQogICAgICAgICAgICBD'
    'LkxhYmVsIHsKICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgIHRleHQ6IG5h'
    'di5sYWJlbAogICAgICAgICAgICAgICAgY29sb3I6IHJvb3QucGFnZUluZGV4ID09PSBuYXYuaW5kZXggPyAid2hpdGUiIDog'
    'IiNiYWE4YWYiCiAgICAgICAgICAgICAgICBmb250LnBpeGVsU2l6ZTogMTQKICAgICAgICAgICAgICAgIGZvbnQud2VpZ2h0'
    'OiByb290LnBhZ2VJbmRleCA9PT0gbmF2LmluZGV4ID8gRm9udC5EZW1pQm9sZCA6IEZvbnQuTm9ybWFsCiAgICAgICAgICAg'
    'IH0KICAgICAgICB9CiAgICAgICAgTW91c2VBcmVhIHsKICAgICAgICAgICAgaWQ6IG5hdk1vdXNlCiAgICAgICAgICAgIGFu'
    'Y2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgIGhvdmVyRW5hYmxlZDogdHJ1ZQogICAgICAgICAgICBjdXJzb3JTaGFw'
    'ZTogUXQuUG9pbnRpbmdIYW5kQ3Vyc29yCiAgICAgICAgICAgIG9uQ2xpY2tlZDogewogICAgICAgICAgICAgICAgcm9vdC5w'
    'YWdlSW5kZXggPSBuYXYuaW5kZXgKICAgICAgICAgICAgICAgIG5hdi5jbGlja2VkKCkKICAgICAgICAgICAgfQogICAgICAg'
    'IH0KICAgIH0KCiAgICBjb21wb25lbnQgUmliYm9uU3dpdGNoOiBDLlN3aXRjaCB7CiAgICAgICAgaWQ6IGNvbnRyb2wKICAg'
    'ICAgICBpbmRpY2F0b3I6IFJlY3RhbmdsZSB7CiAgICAgICAgICAgIHg6IGNvbnRyb2wubGVmdFBhZGRpbmc7IHk6IChjb250'
    'cm9sLmhlaWdodCAtIGhlaWdodCkgLyAyCiAgICAgICAgICAgIGltcGxpY2l0V2lkdGg6IDQ0OyBpbXBsaWNpdEhlaWdodDog'
    'MjQ7IHJhZGl1czogMTIKICAgICAgICAgICAgY29sb3I6IGNvbnRyb2wuY2hlY2tlZCA/IHJvb3QuYWNjZW50IDogIiM0ODMw'
    'M2MiCiAgICAgICAgICAgIGJvcmRlci5jb2xvcjogY29udHJvbC5hY3RpdmVGb2N1cyA/IHJvb3QudGV4dE1haW4gOiByb290'
    'LmJvcmRlcgogICAgICAgICAgICBSZWN0YW5nbGUgewogICAgICAgICAgICAgICAgd2lkdGg6IDE4OyBoZWlnaHQ6IDE4OyBy'
    'YWRpdXM6IDk7IHk6IDMKICAgICAgICAgICAgICAgIHg6IGNvbnRyb2wuY2hlY2tlZCA/IHBhcmVudC53aWR0aCAtIHdpZHRo'
    'IC0gMyA6IDMKICAgICAgICAgICAgICAgIGNvbG9yOiBjb250cm9sLmNoZWNrZWQgPyAiIzE4MGQxMyIgOiByb290LnRleHRN'
    'YWluCiAgICAgICAgICAgIH0KICAgICAgICB9CiAgICAgICAgY29udGVudEl0ZW06IEMuTGFiZWwgewogICAgICAgICAgICB0'
    'ZXh0OiBjb250cm9sLnRleHQ7IGNvbG9yOiByb290LnRleHRNYWluCiAgICAgICAgICAgIGxlZnRQYWRkaW5nOiBjb250cm9s'
    'LmluZGljYXRvci53aWR0aCArIGNvbnRyb2wuc3BhY2luZwogICAgICAgICAgICB2ZXJ0aWNhbEFsaWdubWVudDogVGV4dC5B'
    'bGlnblZDZW50ZXIKICAgICAgICB9CiAgICB9CgogICAgY29tcG9uZW50IFJpYmJvbk1hcms6IENhbnZhcyB7CiAgICAgICAg'
    'b25QYWludDogewogICAgICAgICAgICBjb25zdCBjdHggPSBnZXRDb250ZXh0KCIyZCIpCiAgICAgICAgICAgIGN0eC5yZXNl'
    'dCgpOyBjdHguc2NhbGUod2lkdGggLyAxMTAsIGhlaWdodCAvIDEyMCkKICAgICAgICAgICAgZm9yIChsZXQgc2lkZSA9IDA7'
    'IHNpZGUgPCAyOyBzaWRlKyspIHsKICAgICAgICAgICAgICAgIGN0eC5zYXZlKCkKICAgICAgICAgICAgICAgIGlmIChzaWRl'
    'KSB7IGN0eC50cmFuc2xhdGUoMTEwLCAwKTsgY3R4LnNjYWxlKC0xLCAxKSB9CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVU'
    'bygxMCwgNik7CmN0eC5iZXppZXJDdXJ2ZVRvKC00LCAxNywgMSwgMjksIDEyLCAzOCk7CmN0eC5iZXppZXJDdXJ2ZVRvKDQs'
    'IDUyLCAxMywgNjMsIDIyLCA3MCk7CmN0eC5iZXppZXJDdXJ2ZVRvKDE3LCA4MiwgMjgsIDk4LCAzNCwgMTEyKTsKY3R4LmJl'
    'emllckN1cnZlVG8oMzcsIDk1LCA0NCwgODIsIDM3LCA2OCk7CmN0eC5iZXppZXJDdXJ2ZVRvKDQ4LCA1NSwgNDksIDQ2LCA0'
    'MSwgMzYpOwpjdHguYmV6aWVyQ3VydmVUbyg1OCwgMTMsIDQwLCAtNCwgMTAsIDYpOwpjdHguY2xvc2VQYXRoKCk7CmN0eC5m'
    'aWxsU3R5bGUgPSAiIzcwMmE0MCI7IGN0eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbyg0NCwgNyk7CmN0'
    'eC5iZXppZXJDdXJ2ZVRvKDEwLCAtNCwgLTgsIDEyLCA4LCAyNyk7CmN0eC5iZXppZXJDdXJ2ZVRvKDE1LCAzNCwgMzIsIDM4'
    'LCA0MSwgNDMpOwpjdHgubGluZVRvKDQ2LCAzMSk7CmN0eC5iZXppZXJDdXJ2ZVRvKDMzLCAyNCwgMTMsIDIyLCAxMiwgMTUp'
    'OwpjdHguYmV6aWVyQ3VydmVUbygxOCwgOSwgMzEsIDgsIDQ0LCA3KTsKY3R4LmNsb3NlUGF0aCgpOwpjdHguZmlsbFN0eWxl'
    'ID0gcm9vdC5hY2NlbnQ7IGN0eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbyg1LCAyNik7CmN0eC5iZXpp'
    'ZXJDdXJ2ZVRvKC0zLCA0NCwgMTMsIDUzLCAzNCwgNTkpOwpjdHguYmV6aWVyQ3VydmVUbygzOCwgNjEsIDQwLCA2NCwgNDEs'
    'IDY3KTsKY3R4LmxpbmVUbyg0NSwgNTMpOwpjdHguYmV6aWVyQ3VydmVUbygzMSwgNDQsIDEwLCA0MiwgMTEsIDM0KTsKY3R4'
    'LmNsb3NlUGF0aCgpOwpjdHguZmlsbFN0eWxlID0gcm9vdC5hY2NlbnQ7IGN0eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsK'
    'Y3R4Lm1vdmVUbygxMiwgNTEpOwpjdHguYmV6aWVyQ3VydmVUbyg4LCA2NywgMjEsIDc3LCAzMywgODApOwpjdHgubGluZVRv'
    'KDM4LCA5MCk7CmN0eC5saW5lVG8oNDEsIDc1KTsKY3R4LmJlemllckN1cnZlVG8oMzAsIDY2LCAxOSwgNjMsIDE4LCA1OCk7'
    'CmN0eC5jbG9zZVBhdGgoKTsKY3R4LmZpbGxTdHlsZSA9IHJvb3QuYWNjZW50OyBjdHguZmlsbCgpOwpjdHguYmVnaW5QYXRo'
    'KCk7CmN0eC5tb3ZlVG8oMjIsIDc2KTsKY3R4LmJlemllckN1cnZlVG8oMjAsIDg5LCAzMSwgMTAxLCAzNCwgMTEyKTsKY3R4'
    'LmxpbmVUbygzOSwgOTMpOwpjdHguYmV6aWVyQ3VydmVUbygzMSwgODgsIDI5LCA4MywgMjksIDgxKTsKY3R4LmNsb3NlUGF0'
    'aCgpOwpjdHguZmlsbFN0eWxlID0gcm9vdC5hY2NlbnQ7IGN0eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVU'
    'bygzOSwgOCk7CmN0eC5iZXppZXJDdXJ2ZVRvKDIxLCAzLCA0LCAxMSwgOCwgMjApOwpjdHgubW92ZVRvKDcsIDM0KTsKY3R4'
    'LmJlemllckN1cnZlVG8oNywgNDMsIDIzLCA0OCwgMzQsIDUyKTsKY3R4Lm1vdmVUbygxNiwgNjApOwpjdHguYmV6aWVyQ3Vy'
    'dmVUbygxNywgNjcsIDI3LCA3MSwgMzMsIDczKTsKY3R4LnN0cm9rZVN0eWxlID0gIiNmZmFjYjgiOyBjdHgubGluZVdpZHRo'
    'ID0gMS4yOyBjdHguc3Ryb2tlKCk7CmN0eC5yZXN0b3JlKCkKfQp9Cn0KCiAgICBjb21wb25lbnQgQ2FyZDogUmVjdGFuZ2xl'
    'IHsKICAgICAgICByYWRpdXM6IDcKICAgICAgICBjb2xvcjogcm9vdC5zdXJmYWNlCiAgICAgICAgYm9yZGVyLndpZHRoOiAx'
    'CiAgICAgICAgYm9yZGVyLmNvbG9yOiByb290LmJvcmRlcgogICAgfQoKICAgIC8vIE5hdGl2ZSBzeXN0ZW0gb3BlcmF0aW9u'
    'cyBwcmVzZXJ2ZSBzbmFwcGluZywgY29tcG9zaXRvciBzY2FsaW5nIGFuZCByZXNpemUgbGltaXRzLgogICAgUmVjdGFuZ2xl'
    'IHsKICAgICAgICBpZDogdGl0bGVCYXIKICAgICAgICBvYmplY3ROYW1lOiAid2luZG93VGl0bGVCYXIiCiAgICAgICAgYW5j'
    'aG9ycyB7IGxlZnQ6IHBhcmVudC5sZWZ0OyByaWdodDogcGFyZW50LnJpZ2h0OyB0b3A6IHBhcmVudC50b3AgfQogICAgICAg'
    'IGhlaWdodDogMzgKICAgICAgICBjb2xvcjogcm9vdC5zaWRlYmFyCiAgICAgICAgTW91c2VBcmVhIHsKICAgICAgICAgICAg'
    'YW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgYWNjZXB0ZWRCdXR0b25zOiBRdC5MZWZ0QnV0dG9uCiAgICAgICAg'
    'ICAgIG9uUHJlc3NlZDogZnVuY3Rpb24obW91c2UpIHsgcm9vdC5zdGFydFN5c3RlbU1vdmUoKSB9CiAgICAgICAgICAgIG9u'
    'RG91YmxlQ2xpY2tlZDogZnVuY3Rpb24obW91c2UpIHsgbW91c2UuYWNjZXB0ZWQgPSB0cnVlIH0KICAgICAgICB9CiAgICAg'
    'ICAgQy5MYWJlbCB7CiAgICAgICAgICAgIGFuY2hvcnMgeyBsZWZ0OiBwYXJlbnQubGVmdDsgbGVmdE1hcmdpbjogMTg7IHZl'
    'cnRpY2FsQ2VudGVyOiBwYXJlbnQudmVydGljYWxDZW50ZXIgfQogICAgICAgICAgICB0ZXh0OiAiRVZHRU5JVU1WUE4iCiAg'
    'ICAgICAgICAgIGNvbG9yOiByb290LnRleHRNdXRlZAogICAgICAgICAgICBmb250LnBpeGVsU2l6ZTogMTAKICAgICAgICAg'
    'ICAgZm9udC5sZXR0ZXJTcGFjaW5nOiAxLjYKICAgICAgICB9CiAgICAgICAgUm93IHsKICAgICAgICAgICAgYW5jaG9ycyB7'
    'IHJpZ2h0OiBwYXJlbnQucmlnaHQ7IHJpZ2h0TWFyZ2luOiA3OyB0b3A6IHBhcmVudC50b3A7IGJvdHRvbTogcGFyZW50LmJv'
    'dHRvbSB9CiAgICAgICAgICAgIEMuVG9vbEJ1dHRvbiB7CiAgICAgICAgICAgICAgICBpZDogbWluaW1pemVXaW5kb3cKICAg'
    'ICAgICAgICAgICAgIG9iamVjdE5hbWU6ICJtaW5pbWl6ZVdpbmRvdyIKICAgICAgICAgICAgICAgIHdpZHRoOiA0NDsgaGVp'
    'Z2h0OiB0aXRsZUJhci5oZWlnaHQKICAgICAgICAgICAgICAgIEFjY2Vzc2libGUubmFtZTogItCh0LLQtdGA0L3Rg9GC0Ywi'
    'CiAgICAgICAgICAgICAgICBob3ZlckVuYWJsZWQ6IHRydWUKICAgICAgICAgICAgICAgIG9uQ2xpY2tlZDogcm9vdC5zaG93'
    'TWluaW1pemVkKCkKICAgICAgICAgICAgICAgIGJhY2tncm91bmQ6IFJlY3RhbmdsZSB7IGNvbG9yOiBtaW5pbWl6ZVdpbmRv'
    'dy5ob3ZlcmVkID8gcm9vdC5zaWRlYmFySG92ZXIgOiAidHJhbnNwYXJlbnQiIH0KICAgICAgICAgICAgICAgIGNvbnRlbnRJ'
    'dGVtOiBJdGVtIHsKICAgICAgICAgICAgICAgICAgICBSZWN0YW5nbGUgeyBhbmNob3JzLmNlbnRlckluOiBwYXJlbnQ7IHdp'
    'ZHRoOiAxMjsgaGVpZ2h0OiAxOyBjb2xvcjogcm9vdC50ZXh0TWFpbiB9CiAgICAgICAgICAgICAgICB9CiAgICAgICAgICAg'
    'ICAgICBDLlRvb2xUaXAudmlzaWJsZTogaG92ZXJlZAogICAgICAgICAgICAgICAgQy5Ub29sVGlwLnRleHQ6ICLQodCy0LXR'
    'gNC90YPRgtGMIgogICAgICAgICAgICB9CiAgICAgICAgICAgIEMuVG9vbEJ1dHRvbiB7CiAgICAgICAgICAgICAgICBpZDog'
    'Y2xvc2VXaW5kb3cKICAgICAgICAgICAgICAgIG9iamVjdE5hbWU6ICJjbG9zZVdpbmRvdyIKICAgICAgICAgICAgICAgIHdp'
    'ZHRoOiA0NDsgaGVpZ2h0OiB0aXRsZUJhci5oZWlnaHQKICAgICAgICAgICAgICAgIEFjY2Vzc2libGUubmFtZTogItCX0LDQ'
    'utGA0YvRgtGMIgogICAgICAgICAgICAgICAgaG92ZXJFbmFibGVkOiB0cnVlCiAgICAgICAgICAgICAgICBvbkNsaWNrZWQ6'
    'IHJvb3QuY2xvc2UoKQogICAgICAgICAgICAgICAgYmFja2dyb3VuZDogUmVjdGFuZ2xlIHsgY29sb3I6IGNsb3NlV2luZG93'
    'LmhvdmVyZWQgPyByb290LmFjY2VudFNvZnQgOiAidHJhbnNwYXJlbnQiIH0KICAgICAgICAgICAgICAgIGNvbnRlbnRJdGVt'
    'OiBJdGVtIHsKICAgICAgICAgICAgICAgICAgICBSZWN0YW5nbGUgeyBhbmNob3JzLmNlbnRlckluOiBwYXJlbnQ7IHdpZHRo'
    'OiAxNDsgaGVpZ2h0OiAxOyByb3RhdGlvbjogNDU7IGNvbG9yOiBjbG9zZVdpbmRvdy5ob3ZlcmVkID8gcm9vdC5hY2NlbnQg'
    'OiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgICAgICBSZWN0YW5nbGUgeyBhbmNob3JzLmNlbnRlckluOiBwYXJl'
    'bnQ7IHdpZHRoOiAxNDsgaGVpZ2h0OiAxOyByb3RhdGlvbjogLTQ1OyBjb2xvcjogY2xvc2VXaW5kb3cuaG92ZXJlZCA/IHJv'
    'b3QuYWNjZW50IDogcm9vdC50ZXh0TWFpbiB9CiAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICBDLlRvb2xUaXAu'
    'dmlzaWJsZTogaG92ZXJlZAogICAgICAgICAgICAgICAgQy5Ub29sVGlwLnRleHQ6ICLQl9Cw0LrRgNGL0YLRjCIKICAgICAg'
    'ICAgICAgfQogICAgICAgIH0KICAgICAgICBSZWN0YW5nbGUgeyBhbmNob3JzIHsgbGVmdDogcGFyZW50LmxlZnQ7IHJpZ2h0'
    'OiBwYXJlbnQucmlnaHQ7IGJvdHRvbTogcGFyZW50LmJvdHRvbSB9IGhlaWdodDogMTsgY29sb3I6IHJvb3QuYm9yZGVyIH0K'
    'ICAgIH0KCiAgICAvLyBTZXBhcmF0ZSBjb3JuZXIgem9uZXMga2VlcCByZXNpemluZyB1c2FibGUgd2l0aG91dCBjb3Zlcmlu'
    'ZyBjYXB0aW9uIGJ1dHRvbnMuCiAgICBjb21wb25lbnQgUmVzaXplWm9uZTogTW91c2VBcmVhIHsKICAgICAgICByZXF1aXJl'
    'ZCBwcm9wZXJ0eSBpbnQgZWRnZXMKICAgICAgICB6OiAxMDAKICAgICAgICBhY2NlcHRlZEJ1dHRvbnM6IFF0LkxlZnRCdXR0'
    'b24KICAgICAgICBvblByZXNzZWQ6IGZ1bmN0aW9uKG1vdXNlKSB7IHJvb3Quc3RhcnRTeXN0ZW1SZXNpemUoZWRnZXMpIH0K'
    'ICAgIH0KICAgIFJlc2l6ZVpvbmUgeyBvYmplY3ROYW1lOiAicmVzaXplVG9wTGVmdCI7IGFuY2hvcnMgeyB0b3A6IHBhcmVu'
    'dC50b3A7IGxlZnQ6IHBhcmVudC5sZWZ0IH0gd2lkdGg6IDEwOyBoZWlnaHQ6IDEwOyBlZGdlczogUXQuVG9wRWRnZSB8IFF0'
    'LkxlZnRFZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZUZEaWFnQ3Vyc29yIH0KICAgIFJlc2l6ZVpvbmUgeyBvYmplY3ROYW1l'
    'OiAicmVzaXplVG9wUmlnaHQiOyBhbmNob3JzIHsgdG9wOiBwYXJlbnQudG9wOyByaWdodDogcGFyZW50LnJpZ2h0IH0gd2lk'
    'dGg6IDEwOyBoZWlnaHQ6IDEwOyBlZGdlczogUXQuVG9wRWRnZSB8IFF0LlJpZ2h0RWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNp'
    'emVCRGlhZ0N1cnNvciB9CiAgICBSZXNpemVab25lIHsgb2JqZWN0TmFtZTogInJlc2l6ZUJvdHRvbUxlZnQiOyBhbmNob3Jz'
    'IHsgYm90dG9tOiBwYXJlbnQuYm90dG9tOyBsZWZ0OiBwYXJlbnQubGVmdCB9IHdpZHRoOiAxMDsgaGVpZ2h0OiAxMDsgZWRn'
    'ZXM6IFF0LkJvdHRvbUVkZ2UgfCBRdC5MZWZ0RWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNpemVCRGlhZ0N1cnNvciB9CiAgICBS'
    'ZXNpemVab25lIHsgb2JqZWN0TmFtZTogInJlc2l6ZUJvdHRvbVJpZ2h0IjsgYW5jaG9ycyB7IGJvdHRvbTogcGFyZW50LmJv'
    'dHRvbTsgcmlnaHQ6IHBhcmVudC5yaWdodCB9IHdpZHRoOiAxMDsgaGVpZ2h0OiAxMDsgZWRnZXM6IFF0LkJvdHRvbUVkZ2Ug'
    'fCBRdC5SaWdodEVkZ2U7IGN1cnNvclNoYXBlOiBRdC5TaXplRkRpYWdDdXJzb3IgfQogICAgUmVzaXplWm9uZSB7IGFuY2hv'
    'cnMgeyB0b3A6IHBhcmVudC50b3A7IGxlZnQ6IHBhcmVudC5sZWZ0OyByaWdodDogcGFyZW50LnJpZ2h0OyBsZWZ0TWFyZ2lu'
    'OiAxMDsgcmlnaHRNYXJnaW46IDEwIH0gaGVpZ2h0OiA1OyBlZGdlczogUXQuVG9wRWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNp'
    'emVWZXJDdXJzb3IgfQogICAgUmVzaXplWm9uZSB7IGFuY2hvcnMgeyBib3R0b206IHBhcmVudC5ib3R0b207IGxlZnQ6IHBh'
    'cmVudC5sZWZ0OyByaWdodDogcGFyZW50LnJpZ2h0OyBsZWZ0TWFyZ2luOiAxMDsgcmlnaHRNYXJnaW46IDEwIH0gaGVpZ2h0'
    'OiA1OyBlZGdlczogUXQuQm90dG9tRWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNpemVWZXJDdXJzb3IgfQogICAgUmVzaXplWm9u'
    'ZSB7IGFuY2hvcnMgeyB0b3A6IHBhcmVudC50b3A7IGJvdHRvbTogcGFyZW50LmJvdHRvbTsgbGVmdDogcGFyZW50LmxlZnQ7'
    'IHRvcE1hcmdpbjogMTA7IGJvdHRvbU1hcmdpbjogMTAgfSB3aWR0aDogNTsgZWRnZXM6IFF0LkxlZnRFZGdlOyBjdXJzb3JT'
    'aGFwZTogUXQuU2l6ZUhvckN1cnNvciB9CiAgICBSZXNpemVab25lIHsgYW5jaG9ycyB7IHRvcDogcGFyZW50LnRvcDsgYm90'
    'dG9tOiBwYXJlbnQuYm90dG9tOyByaWdodDogcGFyZW50LnJpZ2h0OyB0b3BNYXJnaW46IDEwOyBib3R0b21NYXJnaW46IDEw'
    'IH0gd2lkdGg6IDU7IGVkZ2VzOiBRdC5SaWdodEVkZ2U7IGN1cnNvclNoYXBlOiBRdC5TaXplSG9yQ3Vyc29yIH0KICAgIFJl'
    'Y3RhbmdsZSB7IGFuY2hvcnMuZmlsbDogcGFyZW50OyBjb2xvcjogInRyYW5zcGFyZW50IjsgYm9yZGVyLmNvbG9yOiByb290'
    'LmJvcmRlcjsgejogOTkgfQoKICAgIFJvd0xheW91dCB7CiAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICBh'
    'bmNob3JzLnRvcE1hcmdpbjogdGl0bGVCYXIuaGVpZ2h0CiAgICAgICAgYW5jaG9ycy5tYXJnaW5zOiAxCiAgICAgICAgc3Bh'
    'Y2luZzogMAogICAgICAgIFJlY3RhbmdsZSB7CiAgICAgICAgICAgIExheW91dC5wcmVmZXJyZWRXaWR0aDogMjIyCiAgICAg'
    'ICAgICAgIExheW91dC5maWxsSGVpZ2h0OiB0cnVlCiAgICAgICAgICAgIGNvbG9yOiByb290LnNpZGViYXIKICAgICAgICAg'
    'ICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgICAgICBh'
    'bmNob3JzLm1hcmdpbnM6IDE4CiAgICAgICAgICAgICAgICBzcGFjaW5nOiA4CiAgICAgICAgICAgICAgICBSaWJib25NYXJr'
    'IHsgTGF5b3V0LnByZWZlcnJlZFdpZHRoOiA0MjsgTGF5b3V0LnByZWZlcnJlZEhlaWdodDogNTA7IExheW91dC50b3BNYXJn'
    'aW46IDggfQogICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICJFVkdFTklVTSI7IGNvbG9yOiByb290LnRleHRNYWlu'
    'OyBmb250LnBpeGVsU2l6ZTogMjE7IGZvbnQuYm9sZDogdHJ1ZTsgZm9udC5sZXR0ZXJTcGFjaW5nOiAxLjU7IExheW91dC50'
    'b3BNYXJnaW46IDggfQogICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICJWIFAgTiI7IGNvbG9yOiByb290LnRleHRN'
    'dXRlZDsgZm9udC5waXhlbFNpemU6IDEwOyBMYXlvdXQuYm90dG9tTWFyZ2luOiAyOCB9CiAgICAgICAgICAgICAgICBOYXZC'
    'dXR0b24geyBsYWJlbDogIlZQTiI7IHNob3J0TGFiZWw6ICJWUE4iOyBpbmRleDogMCB9CiAgICAgICAgICAgICAgICBOYXZC'
    'dXR0b24geyBsYWJlbDogItCf0YDQuNC70L7QttC10L3QuNGPIjsgc2hvcnRMYWJlbDogIkFQUCI7IGluZGV4OiAxOyBvbkNs'
    'aWNrZWQ6IHJvb3QucmVmcmVzaFJ1bm5pbmcoKSB9CiAgICAgICAgICAgICAgICBOYXZCdXR0b24geyBsYWJlbDogItCh0LDQ'
    'udGC0Ysg0LggSVAiOyBzaG9ydExhYmVsOiAiTkVUIjsgaW5kZXg6IDIgfQogICAgICAgICAgICAgICAgTmF2QnV0dG9uIHsg'
    'bGFiZWw6ICLQn9C+0YDRgtGLIjsgc2hvcnRMYWJlbDogIlBSVCI7IGluZGV4OiAzIH0KICAgICAgICAgICAgICAgIE5hdkJ1'
    'dHRvbiB7IGxhYmVsOiAiRE5TIjsgc2hvcnRMYWJlbDogIkROUyI7IGluZGV4OiA0IH0KICAgICAgICAgICAgICAgIE5hdkJ1'
    'dHRvbiB7IGxhYmVsOiAiV2F5ZHJvaWQiOyBzaG9ydExhYmVsOiAiV0FZIjsgaW5kZXg6IDUgfQogICAgICAgICAgICAgICAg'
    'TmF2QnV0dG9uIHsgbGFiZWw6ICLQntGC0LrRgNGL0YLRjCDQv9C+0YDRgiI7IHNob3J0TGFiZWw6ICJXQU4iOyBpbmRleDog'
    'NiB9CiAgICAgICAgICAgICAgICBJdGVtIHsgTGF5b3V0LmZpbGxIZWlnaHQ6IHRydWUgfQogICAgICAgICAgICAgICAgQy5M'
    'YWJlbCB7IHRleHQ6IHJvb3Quc3RhdGUuYWN0aXZlID8gIuKXjyDQn9C+0LTQutC70Y7Rh9C10L3QviIgOiAocm9vdC5zdGF0'
    'ZS5ndWFyZCA/ICLil48g0JfQsNGJ0LjRgtCwINCy0LrQu9GO0YfQtdC90LAiIDogIuKXiyDQntGC0LrQu9GO0YfQtdC90L4i'
    'KTsgY29sb3I6IHJvb3Quc3RhdGUuYWN0aXZlID8gIiNhNmQ4YzIiIDogIiNiYWE4YWYiIH0KICAgICAgICAgICAgICAgIEMu'
    'TGFiZWwgeyB0ZXh0OiAi0JLQtdGA0YHQuNGPICIgKyAocm9vdC5zdGF0ZS5tYW5hZ2VyX3ZlcnNpb24gfHwgIuKApiIpOyBj'
    'b2xvcjogIiNhZDkyOWUiOyBmb250LnBpeGVsU2l6ZTogMTIgfQogICAgICAgICAgICB9CiAgICAgICAgfQogICAgICAgIENv'
    'bHVtbkxheW91dCB7CiAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgTGF5b3V0LmZpbGxI'
    'ZWlnaHQ6IHRydWUKICAgICAgICAgICAgTGF5b3V0Lm1hcmdpbnM6IDI4CiAgICAgICAgICAgIHNwYWNpbmc6IDE2CiAgICAg'
    'ICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAiRVZHRU5JVU0gIC8gICIgKyAocm9vdC5wYWdlSW5kZXggPT09IDAgPyAi0J/QntCU'
    '0JrQm9Cu0KfQldCd0JjQlSIgOiByb290LnBhZ2VJbmRleCA9PT0gNiA/ICLQktCl0J7QlNCv0KnQmNCVINCf0J7QlNCa0JvQ'
    'rtCn0JXQndCY0K8iIDogItCY0KHQmtCb0K7Qp9CV0J3QmNCvIik7IGNvbG9yOiByb290LmFjY2VudDsgZm9udC5waXhlbFNp'
    'emU6IDEwOyBmb250LmxldHRlclNwYWNpbmc6IDEuNCB9CiAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiBbItCS0LDRiCBW'
    'UE4iLCAi0JjRgdC60LvRjtGH0LXQvdC40Y8g0L/RgNC40LvQvtC20LXQvdC40LkiLCAi0KHQsNC50YLRiyDQuCBJUCIsICLQ'
    'mNGB0LrQu9GO0YfQtdC90LjRjyDQv9C+0YDRgtC+0LIiLCAiRE5TIiwgIldheWRyb2lkIiwgItCe0YLQutGA0YvRgtGMINC/'
    '0L7RgNGCIl1bcm9vdC5wYWdlSW5kZXhdOyBjb2xvcjogcm9vdC50ZXh0TWFpbjsgZm9udC5waXhlbFNpemU6IDI3OyBmb250'
    'LmJvbGQ6IHRydWUgfQogICAgICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRy'
    'dWUKICAgICAgICAgICAgICAgIHZpc2libGU6IEJvb2xlYW4ocm9vdC5lcnJvclRleHQgfHwgcm9vdC5wb2xsRXJyb3JUZXh0'
    'KQogICAgICAgICAgICAgICAgdGV4dDogcm9vdC5lcnJvclRleHQgfHwgcm9vdC5wb2xsRXJyb3JUZXh0CiAgICAgICAgICAg'
    'ICAgICBjb2xvcjogcm9vdC5iYWQKICAgICAgICAgICAgICAgIHdyYXBNb2RlOiBUZXh0LldyYXAKICAgICAgICAgICAgfQog'
    'ICAgICAgICAgICBDLkJ1c3lJbmRpY2F0b3IgeyBydW5uaW5nOiByb290LmJ1c3k7IHZpc2libGU6IHJ1bm5pbmc7IExheW91'
    'dC5wcmVmZXJyZWRIZWlnaHQ6IDI4IH0KICAgICAgICAgICAgQy5TY3JvbGxWaWV3IHsKICAgICAgICAgICAgICAgIExheW91'
    'dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgIExheW91dC5maWxsSGVpZ2h0OiB0cnVlCiAgICAgICAgICAgICAg'
    'ICBjbGlwOiB0cnVlCiAgICAgICAgICAgICAgICBjb250ZW50V2lkdGg6IGF2YWlsYWJsZVdpZHRoCiAgICAgICAgICAgICAg'
    'ICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgIHdpZHRoOiBwYXJlbnQud2lkdGgKICAgICAgICAgICAgICAg'
    'ICAgICBzcGFjaW5nOiAxOAogICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgIHZpc2libGU6IHJvb3QucGFnZUluZGV4ID09PSAwCiAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lk'
    'dGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTgKICAgICAgICAgICAgICAgICAgICAgICAgQ2Fy'
    'ZCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiByb290LnRva2VuU2F2ZWQKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxpY2l0'
    'SGVpZ2h0OiBkZXZpY2VCb2R5LmltcGxpY2l0SGVpZ2h0ICsgMzIKICAgICAgICAgICAgICAgICAgICAgICAgICAgIENvbHVt'
    'bkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IGRldmljZUJvZHkKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudDsgYW5jaG9ycy5tYXJnaW5zOiAxNgogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91'
    'dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHZpc2libGU6'
    'ICFyb290LmRldmljZUVkaXRpbmc7IHRleHQ6IHJvb3QudHVubmVsLmRldmljZV9uYW1lIHx8ICLQn9C+0LvRg9GH0LDRjiDQ'
    'uNC80Y8g0YPRgdGC0YDQvtC50YHRgtCy0LDigKYiOyBmb250LnBpeGVsU2l6ZTogMTg7IGZvbnQuYm9sZDogdHJ1ZTsgY29s'
    'b3I6IHJvb3QudGV4dE1haW47IExheW91dC5maWxsV2lkdGg6IHRydWU7IGVsaWRlOiBUZXh0LkVsaWRlUmlnaHQgfQogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLlRleHRGaWVsZCB7IGlkOiBkZXZpY2VOYW1lSW5wdXQ7IHZpc2li'
    'bGU6IHJvb3QuZGV2aWNlRWRpdGluZzsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgbWF4aW11bUxlbmd0aDogNjQ7IHBsYWNl'
    'aG9sZGVyVGV4dDogItCY0LzRjyDRg9GB0YLRgNC+0LnRgdGC0LLQsCI7IHNlbGVjdEJ5TW91c2U6IHRydWUgfQogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6IHJvb3QuZGV2aWNlRWRpdGluZyA/ICLQ'
    'odC+0YXRgNCw0L3QuNGC0YwiIDogItCY0LfQvNC10L3QuNGC0Ywg0LjQvNGPIjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVz'
    'eSAmJiAhcm9vdC5zdGF0ZS5jb25uZWN0aW5nICYmICghcm9vdC5kZXZpY2VFZGl0aW5nIHx8IGRldmljZU5hbWVJbnB1dC50'
    'ZXh0LnRyaW0oKS5sZW5ndGggPiAwKTsgb25DbGlja2VkOiB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBpZiAoIXJvb3QuZGV2aWNlRWRpdGluZykgeyBkZXZpY2VOYW1lSW5wdXQudGV4dD1yb290LnR1bm5lbC5kZXZpY2Vf'
    'bmFtZSB8fCAiIjsgcm9vdC5kZXZpY2VFZGl0aW5nPXRydWU7IGRldmljZU5hbWVJbnB1dC5mb3JjZUFjdGl2ZUZvY3VzKCkg'
    'fQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZWxzZSByb290LmFjdGlvbih7YWN0aW9uOiJkZXZp'
    'Y2UtbmFtZSIsbmFtZTpkZXZpY2VOYW1lSW5wdXQudGV4dC50cmltKCl9LGZ1bmN0aW9uKCl7cm9vdC5kZXZpY2VFZGl0aW5n'
    'PWZhbHNlfSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfSB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIEZsYXRCdXR0b24geyB2aXNpYmxlOiByb290LmRldmljZUVkaXRpbmc7IGxhYmVsOiAi0J7RgtC80LXQ'
    'vdCwIjsgb25DbGlja2VkOiByb290LmRldmljZUVkaXRpbmc9ZmFsc2UgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogcm9vdC50dW5uZWwuZGV2aWNl'
    'X25hbWVfcGVuZGluZyA/ICLQmNC80Y8g0YHQvtGF0YDQsNC90LXQvdC+INC90LAg0LrQvtC80L/RjNGO0YLQtdGA0LUg0Lgg'
    '0LHRg9C00LXRgiDQvtGC0L/RgNCw0LLQu9C10L3QviDQv9GA0Lgg0L/QvtC00LrQu9GO0YfQtdC90LjQuC4iIDogItCt0YLQ'
    'viDQuNC80Y8g0LLQuNC00L3QviDQsiDQstC10LEt0L/QsNC90LXQu9C4INGB0YDQtdC00Lgg0LLQsNGI0LjRhSDQv9C+0LTQ'
    'utC70Y7Rh9C10L3QuNC5LiI7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiBy'
    'b290LnRleHRNdXRlZCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgQ2FyZCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogYmlsbGluZ0Js'
    'b2NrZWRCYW5uZXIKICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9iamVjdE5hbWU6ICJiaWxsaW5nQmxvY2tlZEJhbm5l'
    'ciIKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6IHJvb3QuYmlsbGluZ0Jsb2NrZWQKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxp'
    'Y2l0SGVpZ2h0OiBibG9ja2VkQm9keS5pbXBsaWNpdEhlaWdodCArIDI4CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBj'
    'b2xvcjogcm9vdC5hY2NlbnRTb2Z0CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBib3JkZXIuY29sb3I6IHJvb3QuYWNj'
    'ZW50CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIGlkOiBibG9ja2VkQm9keQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFy'
    'ZW50CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5tYXJnaW5zOiAxNAogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIHNwYWNpbmc6IDYKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4dC5XcmFwCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIGNvbG9yOiByb290LmJhZAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBmb250LnBpeGVsU2l6ZTog'
    'MTYKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZm9udC5ib2xkOiB0cnVlCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIHRleHQ6ICghcm9vdC5iaWxsaW5nQWNjZXNzRW5hYmxlZCB8fCByb290LmJpbGxpbmdTdGF0'
    'dXMgPT09ICJkaXNhYmxlZF9ieV9hZG1pbiIpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgID8g'
    'ItCU0L7RgdGC0YPQvyDQvtGC0LrQu9GO0YfRkdC9INCw0LTQvNC40L3QuNGB0YLRgNCw0YLQvtGA0L7QvCIKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgOiByb290LmJpbGxpbmdTdGF0dXMgPT09ICJzdXNwZW5kZWRfdW5w'
    'YWlkIgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgID8gItCU0L7RgdGC0YPQvyDQv9GA0LjQ'
    'vtGB0YLQsNC90L7QstC70LXQvSDQuNC3LdC30LAg0L3QtdC+0L/Qu9Cw0YLRiyIKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICA6IHJvb3QuYmlsbGluZ1N0YXR1cyA9PT0gInN1c3BlbmRlZF9jYWxlbmRhciIKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgID8gItCU0L7RgdGC0YPQvyDQv9GA0LjQvtGB0YLQsNC9'
    '0L7QstC70LXQvSDQv9C+INC60LDQu9C10L3QtNCw0YDRjiDRgtCw0YDQuNGE0LAiCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICA6ICLQlNC+0YHRgtGD0L8g0LogVlBOINC/0YDQuNC+0YHRgtCw0L3QvtCy0LvQtdC9'
    'IgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxh'
    'YmVsIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4dC5XcmFwCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIGNvbG9yOiByb290LnRleHRNYWluCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHRl'
    'eHQ6ICghcm9vdC5iaWxsaW5nQWNjZXNzRW5hYmxlZCB8fCByb290LmJpbGxpbmdTdGF0dXMgPT09ICJkaXNhYmxlZF9ieV9h'
    'ZG1pbiIpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgID8gItCS0LvQsNC00LXQu9C10YYg0L/Q'
    'sNC90LXQu9C4INCy0YDQtdC80LXQvdC90L4g0L7RgtC60LvRjtGH0LjQuyDQtNC+0YHRgtGD0L8g0LTQu9GPINGN0YLQvtC5'
    'INGD0YfRkdGC0L3QvtC5INC30LDQv9C40YHQuC4iCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IDogcm9vdC5iaWxsaW5nU3RhdHVzID09PSAic3VzcGVuZGVkX3VucGFpZCIKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICA/ICLQodGA0L7QuiDQu9GM0LPQvtGC0L3QvtCz0L4g0LzQtdGB0Y/RhtCwINC/0YDQvtGB0YDQ'
    'vtGH0LrQuCDQuNGB0YLRkdC6LiDQn9C+0YHQu9C1INC/0L7QtNGC0LLQtdGA0LbQtNC10L3QuNGPINC+0L/Qu9Cw0YLRiyDQ'
    'tNC+0YHRgtGD0L8g0LLQvtGB0YHRgtCw0L3QvtCy0LjRgtGB0Y8uIgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIDogItCd0LAg0YHQtdCz0L7QtNC90Y/RiNC90Y7RjiDQtNCw0YLRgyDQtNC+0YHRgtGD0L8g0L7RgtC6'
    '0LvRjtGH0ZHQvSDQsiDQutCw0LvQtdC90LTQsNGA0LUg0YLQsNGA0LjRhNCwLiIKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAg'
    'ICAgICAgICAgICAgICAgICAgQ2FyZCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogYmlsbGluZ1VucGFpZEJh'
    'bm5lcgogICAgICAgICAgICAgICAgICAgICAgICAgICAgb2JqZWN0TmFtZTogImJpbGxpbmdVbnBhaWRCYW5uZXIiCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiByb290LmJpbGxpbmdVbnBhaWROb3RpY2UgJiYgIXJvb3QuYmlsbGlu'
    'Z0Jsb2NrZWQKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGltcGxpY2l0SGVpZ2h0OiB1bnBhaWRCb2R5LmltcGxpY2l0SGVpZ2h0ICsgMjgKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIGNvbG9yOiAiIzJmMjQxOSIKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGJvcmRlci5j'
    'b2xvcjogIiNjOThhM2IiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIGlkOiB1bnBhaWRCb2R5CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9y'
    'cy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLm1hcmdpbnM6IDE0CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogNgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMu'
    'TGFiZWwgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHdyYXBNb2RlOiBUZXh0LldyYXAKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgY29sb3I6ICIjZmZkODliIgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBmb250'
    'LnBpeGVsU2l6ZTogMTYKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZm9udC5ib2xkOiB0cnVlCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHRleHQ6IFN0cmluZyhyb290LmJpbGxpbmcudW5wYWlkX3RleHQgfHwg'
    'ItCi0LXQutGD0YnQuNC5INC80LXRgdGP0YYg0L3QtSDQvtC/0LvQsNGH0LXQvSIpCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIHdyYXBNb2RlOiBUZXh0LldyYXAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY29sb3I6IHJvb3Qu'
    'dGV4dE1haW4KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDogIlZQTiDQv9GA0L7QtNC+0LvQttCw'
    '0LXRgiDRgNCw0LHQvtGC0LDRgtGMINCyINGC0LXRh9C10L3QuNC1INC70YzQs9C+0YLQvdC+0LPQviDQvNC10YHRj9GG0LAg'
    '0L/RgNC+0YHRgNC+0YfQutC4LiIgKyAocm9vdC5iaWxsaW5nLmdyYWNlX3VudGlsID8gKCIg0J7Qv9C70LDRgtC40YLQtSDQ'
    'tNC+ICIgKyBTdHJpbmcocm9vdC5iaWxsaW5nLmdyYWNlX3VudGlsKSArICIuIikgOiAiIikKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgQ2FyZCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdp'
    'ZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBpbXBsaWNpdEhlaWdodDogTWF0aC5tYXgoMjQwLCBjb25u'
    'ZWN0aW9uQm9keS5pbXBsaWNpdEhlaWdodCArIDQ4KQogICAgICAgICAgICAgICAgICAgICAgICAgICAgUmVjdGFuZ2xlIHsg'
    'YW5jaG9ycy5sZWZ0OiBwYXJlbnQubGVmdDsgYW5jaG9ycy50b3A6IHBhcmVudC50b3A7IGFuY2hvcnMubGVmdE1hcmdpbjog'
    'MjA7IHdpZHRoOiA0NDsgaGVpZ2h0OiAzOyBjb2xvcjogcm9vdC5hY2NlbnQgfQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgUmliYm9uTWFyayB7IGFuY2hvcnMucmlnaHQ6IHBhcmVudC5yaWdodDsgYW5jaG9ycy52ZXJ0aWNhbENlbnRlcjogcGFy'
    'ZW50LnZlcnRpY2FsQ2VudGVyOyBhbmNob3JzLnJpZ2h0TWFyZ2luOiAyMDsgd2lkdGg6IDEwNTsgaGVpZ2h0OiAxNTA7IG9w'
    'YWNpdHk6IDAuOCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGlkOiBjb25uZWN0aW9uQm9keQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hv'
    'cnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5tYXJnaW5zOiAyNAogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMucmlnaHRNYXJnaW46IDE0NQogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIHNwYWNpbmc6IDE1CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6'
    'IHJvb3Quc3RhdGUuYWN0aXZlID8gItCf0L7QtNC60LvRjtGH0LXQvdC+INGH0LXRgNC10Lcg0K3RgdGC0L7QvdC40Y4iIDog'
    'KHJvb3QudHVubmVsLnJ1bm5pbmcgPyAi0J/QvtC00LrQu9GO0YfQtdC90LjQteKApiIgOiAi0JPQvtGC0L7QsiDQuiDQv9C+'
    '0LTQutC70Y7Rh9C10L3QuNGOIik7IGNvbG9yOiByb290LnN0YXRlLmFjdGl2ZSA/IHJvb3QuZ29vZCA6IHJvb3QudGV4dE1h'
    'aW47IGZvbnQucGl4ZWxTaXplOiAyMzsgZm9udC5ib2xkOiB0cnVlOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9k'
    'ZTogVGV4dC5XcmFwIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogcm9vdC50dW5u'
    'ZWwubWVzc2FnZSB8fCAi0JLQstC10LTQuNGC0LUg0YLQvtC60LXQvSDQutC70LjQtdC90YLQsCI7IExheW91dC5maWxsV2lk'
    'dGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiByb290LnRleHRNdXRlZCB9CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgQy5Qcm9ncmVzc0JhciB7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHZpc2libGU6IEJvb2xlYW4o'
    'cm9vdC50dW5uZWwucnVubmluZykgJiYgIXJvb3Quc3RhdGUuYWN0aXZlOyBmcm9tOiAwOyB0bzogMTAwOyB2YWx1ZTogTnVt'
    'YmVyKHJvb3QudHVubmVsLnByb2dyZXNzIHx8IDApIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlv'
    'dXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIGlkOiBjb25uZWN0aW9uQnV0dG9uCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICByZWFkb25seSBwcm9wZXJ0eSBib29sIGNhbkRpc2Nvbm5lY3Q6IEJvb2xlYW4ocm9vdC50dW5uZWwucnVu'
    'bmluZyB8fCByb290LnN0YXRlLmd1YXJkKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbGFiZWw6'
    'IGNhbkRpc2Nvbm5lY3QgPyAi0J7RgtC60LvRjtGH0LjRgtGMIiA6ICLQn9C+0LTQutC70Y7Rh9C40YLRjCIKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHByaW1hcnk6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3kgJiYgKGNhbkRpc2Nvbm5lY3QgfHwgKHJvb3QudG9rZW5T'
    'YXZlZCAmJiAhcm9vdC5iaWxsaW5nQmxvY2tlZCkpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBv'
    'bkNsaWNrZWQ6IHJvb3QuYWN0aW9uKHthY3Rpb246IGNhbkRpc2Nvbm5lY3QgPyAiZGlzY29ubmVjdCIgOiAiY29ubmVjdCJ9'
    'KQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCS0L7RgdGB0YLQsNC90L7QstC40YLRjCI7IGVuYWJsZWRCdXR0b246ICFyb290'
    'LmJ1c3kgJiYgIXJvb3Quc3RhdGUuY29ubmVjdGluZyAmJiByb290LnRva2VuU2F2ZWQgJiYgIXJvb3QuYmlsbGluZ0Jsb2Nr'
    'ZWQ7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogInJlcGFpciJ9KSB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAi0JLQtdGB0Ywg0YLR'
    'gNCw0YTQuNC6INC40LTRkdGCINGH0LXRgNC10LcgVlBOLCDQutGA0L7QvNC1INCy0LrQu9GO0YfRkdC90L3Ri9GFINC40YHQ'
    'utC70Y7Rh9C10L3QuNC5LiDQn9GA0Lgg0L7QsdGA0YvQstC1INC30LDRidC40YnRkdC90L3Ri9C1INC/0L7QtNC60LvRjtGH'
    '0LXQvdC40Y8g0LHQu9C+0LrQuNGA0YPRjtGC0YHRjy4iOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4'
    'dC5XcmFwOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAg'
    'ICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIENhcmQgewogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgaWQ6IGJpbGxpbmdDYXJkCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBvYmplY3ROYW1lOiAiYmlsbGluZ0NhcmQi'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiByb290LnRva2VuU2F2ZWQKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxpY2l0SGVp'
    'Z2h0OiBiaWxsaW5nQm9keS5pbXBsaWNpdEhlaWdodCArIDM2CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5M'
    'YXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlkOiBiaWxsaW5nQm9keQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5j'
    'aG9ycy5tYXJnaW5zOiAxOAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNwYWNpbmc6IDEyCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5'
    'b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIGVsaWRlOiBUZXh0LkVsaWRlUmlnaHQKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAxNwogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgZm9udC5ib2xkOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC50'
    'ZXh0TWFpbgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDogcm9vdC5oYXNCaWxsaW5nID8g'
    'KCLQotCw0YDQuNGEOiAiICsgU3RyaW5nKHJvb3QuYmlsbGluZy50YXJpZmZfbGFiZWwgfHwgcm9vdC5iaWxsaW5nLnRhcmlm'
    'ZikpIDogItCi0LDRgNC40YQg0Lgg0LrQsNC70LXQvdC00LDRgNGMIgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24gewogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IGJpbGxpbmdSZWZyZXNoQnV0dG9uCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBvYmplY3ROYW1lOiAiYmlsbGluZ1JlZnJlc2hCdXR0b24iCiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBsYWJlbDogItCe0LHQvdC+0LLQuNGC0YwiCiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5ICYmICFyb290LnN0YXRlLmNvbm5lY3RpbmcgJiYgcm9v'
    'dC50b2tlblNhdmVkCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBvbkNsaWNrZWQ6IHJvb3QuYWN0'
    'aW9uKHthY3Rpb246ICJiaWxsaW5nLXJlZnJlc2gifSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5M'
    'YXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiByb290Lmhhc0JpbGxpbmcKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiA4CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFi'
    'ZWwgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgd3JhcE1vZGU6IFRleHQuV3JhcAogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgY29sb3I6IHJvb3QudGV4dE1haW4KICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIHRleHQ6ICLQntGB0YLQsNC70L7RgdGMINC00L3QtdC5OiAiICsgcm9vdC5yZW1haW5pbmdEYXlzVGV4'
    'dChyb290LmJpbGxpbmcpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlv'
    'dXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4'
    'dC5XcmFwCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiBCb29sZWFuKHJvb3QuYmls'
    'bGluZy5wYWlkX3VudGlsIHx8IHJvb3QuYmlsbGluZy5ncmFjZV91bnRpbCB8fCByb290LmJpbGxpbmcubmV4dF9wYXltZW50'
    'X2RhdGUpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC50ZXh0TXV0ZWQKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHRleHQ6IHJvb3QuYmlsbGluZ0RhdGVzVGV4dChyb290LmJp'
    'bGxpbmcpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgQy5MYWJlbCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogYmlsbGluZ1N0'
    'YWxlRXJyb3JMYWJlbAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgb2JqZWN0TmFtZTogImJpbGxp'
    'bmdTdGFsZUVycm9yTGFiZWwiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdp'
    'ZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4dC5XcmFwCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiBCb29sZWFuKHJvb3QuYmlsbGluZy5zdGFs'
    'ZSAmJiByb290LmJpbGxpbmcuc3luY19lcnJvcikKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGNv'
    'bG9yOiAiI2ZmZDg5YiIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHRleHQ6IHJvb3Quc3luY0Vy'
    'cm9yVGV4dChTdHJpbmcocm9vdC5iaWxsaW5nLnN5bmNfZXJyb3IgfHwgIiIpKQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgdmlzaWJsZTogQm9vbGVhbihyb290LmJpbGxpbmcuY2FsZW5kYXIgJiYgcm9vdC5iaWxsaW5n'
    'LmNhbGVuZGFyLmRheXMgJiYgcm9vdC5iaWxsaW5nLmNhbGVuZGFyLmRheXMubGVuZ3RoKQogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgY29sb3I6IHJvb3QudGV4dE1haW4KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIGZvbnQuYm9sZDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDog'
    'cm9vdC5mb3JtYXRCaWxsaW5nTW9udGgocm9vdC5iaWxsaW5nLmNhbGVuZGFyKQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEdyaWQgewogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IGJpbGxpbmdDYWxlbmRhckdyaWQKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIG9iamVjdE5hbWU6ICJiaWxsaW5nQ2FsZW5kYXJHcmlkIgogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgdmlzaWJsZTogQm9vbGVhbihyb290LmJpbGxpbmcuY2FsZW5kYXIgJiYgcm9vdC5iaWxsaW5n'
    'LmNhbGVuZGFyLmRheXMgJiYgcm9vdC5iaWxsaW5nLmNhbGVuZGFyLmRheXMubGVuZ3RoKQogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgY29sdW1uczogNwogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'Y29sdW1uU3BhY2luZzogNAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcm93U3BhY2luZzogNAog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgUmVwZWF0ZXIgewogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIG1vZGVsOiBbItCf0L0iLCAi0JLRgiIsICLQodGAIiwgItCn0YIiLCAi0J/RgiIsICLQ'
    'odCxIiwgItCS0YEiXQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRlbGVnYXRlOiBDLkxh'
    'YmVsIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IHdlZWtIZWFkZXIKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcmVxdWlyZWQgcHJvcGVydHkgc3RyaW5nIG1v'
    'ZGVsRGF0YQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB3aWR0aDogMzgKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaG9yaXpvbnRhbEFsaWdubWVudDogVGV4dC5BbGln'
    'bkhDZW50ZXIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDogd2Vla0hlYWRl'
    'ci5tb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY29sb3I6IHJvb3Qu'
    'dGV4dE11dGVkCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZvbnQucGl4ZWxTaXpl'
    'OiAxMQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJlcGVhdGVyIHsK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBtb2RlbDogcm9vdC5jYWxlbmRhckNlbGxzKHJv'
    'b3QuYmlsbGluZy5jYWxlbmRhciwgU3RyaW5nKHJvb3QuYmlsbGluZy50b2RheSB8fCAiIikpCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgZGVsZWdhdGU6IFJlY3RhbmdsZSB7CiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIGlkOiBkYXlUaWxlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIHJlcXVpcmVkIHByb3BlcnR5IHZhciBtb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgd2lkdGg6IDM4CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIGhlaWdodDogMzAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcmFkaXVz'
    'OiA0CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGNvbG9yOiBkYXlUaWxlLm1vZGVs'
    'RGF0YS5lbXB0eSA/ICJ0cmFuc3BhcmVudCIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICA6IChkYXlUaWxlLm1vZGVsRGF0YS5zdGF0ZSA9PT0gInBhaWQiIHx8IGRheVRpbGUubW9kZWxEYXRhLnN0YXRl'
    'ID09PSAiaW5maW5pdGUiKSA/ICIjMWYzYTJmIgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIDogZGF5VGlsZS5tb2RlbERhdGEuc3RhdGUgPT09ICJncmFjZSIgPyAiIzRhMzUxOSIKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICA6ICIjMWIxNjFlIgogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICBib3JkZXIud2lkdGg6IGRheVRpbGUubW9kZWxEYXRhLmVtcHR5ID8gMCA6'
    'IChkYXlUaWxlLm1vZGVsRGF0YS5pc1RvZGF5ID8gMiA6IDEpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIGJvcmRlci5jb2xvcjogZGF5VGlsZS5tb2RlbERhdGEuZW1wdHkgPyAidHJhbnNwYXJlbnQiCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIDogZGF5VGlsZS5tb2RlbERh'
    'dGEuaXNUb2RheSA/IChkYXlUaWxlLm1vZGVsRGF0YS5zdGF0ZSA9PT0gIm9mZiIgPyByb290LmFjY2VudCA6IHJvb3QudGV4'
    'dE1haW4pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIDogKGRh'
    'eVRpbGUubW9kZWxEYXRhLnN0YXRlID09PSAicGFpZCIgfHwgZGF5VGlsZS5tb2RlbERhdGEuc3RhdGUgPT09ICJpbmZpbml0'
    'ZSIpID8gIiM0Yzk2NzgiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIDogZGF5VGlsZS5tb2RlbERhdGEuc3RhdGUgPT09ICJncmFjZSIgPyAiI2M5OGEzYiIKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgOiByb290LmJvcmRlcgogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMuY2VudGVySW46IHBhcmVudAogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogIWRheVRpbGUubW9kZWxEYXRhLmVtcHR5CiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB0ZXh0OiBkYXlUaWxlLm1vZGVsRGF0YS5kYXkKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAxMgogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZm9udC5ib2xkOiBCb29sZWFuKGRheVRp'
    'bGUubW9kZWxEYXRhLmlzVG9kYXkpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBjb2xvcjogKGRheVRpbGUubW9kZWxEYXRhLnN0YXRlID09PSAicGFpZCIgfHwgZGF5VGlsZS5tb2RlbERhdGEuc3RhdGUg'
    'PT09ICJpbmZpbml0ZSIpID8gcm9vdC5nb29kCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIDogZGF5VGlsZS5tb2RlbERhdGEuc3RhdGUgPT09ICJncmFjZSIgPyAiI2ZmZDg5YiIKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgOiByb290LnRleHRNdXRlZAogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiBCb29sZWFuKHJvb3QuYmlsbGluZy5j'
    'YWxlbmRhciAmJiByb290LmJpbGxpbmcuY2FsZW5kYXIuZGF5cyAmJiByb290LmJpbGxpbmcuY2FsZW5kYXIuZGF5cy5sZW5n'
    'dGgpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxNAogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBz'
    'cGFjaW5nOiA1CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgUmVjdGFuZ2xlIHsgTGF5b3V0'
    'LnByZWZlcnJlZFdpZHRoOiAxMDsgTGF5b3V0LnByZWZlcnJlZEhlaWdodDogMTA7IHJhZGl1czogMjsgY29sb3I6ICIjMWYz'
    'YTJmIjsgYm9yZGVyLndpZHRoOiAxOyBib3JkZXIuY29sb3I6ICIjNGM5Njc4IiB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQntC/0LvQsNGH0LXQvdC+IC8g0LDQutGC0LjQstC10L0i'
    'OyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQ7IGZvbnQucGl4ZWxTaXplOiAxMSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNwYWNpbmc6IDUKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBSZWN0YW5nbGUgeyBMYXlvdXQucHJlZmVycmVkV2lkdGg6IDEwOyBMYXlvdXQucHJl'
    'ZmVycmVkSGVpZ2h0OiAxMDsgcmFkaXVzOiAyOyBjb2xvcjogIiM0YTM1MTkiOyBib3JkZXIud2lkdGg6IDE7IGJvcmRlci5j'
    'b2xvcjogIiNjOThhM2IiIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsg'
    'dGV4dDogItCf0YDQvtGB0YDQvtGH0LrQsCI7IGNvbG9yOiByb290LnRleHRNdXRlZDsgZm9udC5waXhlbFNpemU6IDExIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2lu'
    'ZzogNQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJlY3RhbmdsZSB7IExheW91dC5wcmVm'
    'ZXJyZWRXaWR0aDogMTA7IExheW91dC5wcmVmZXJyZWRIZWlnaHQ6IDEwOyByYWRpdXM6IDI7IGNvbG9yOiAiIzFiMTYxZSI7'
    'IGJvcmRlci53aWR0aDogMTsgYm9yZGVyLmNvbG9yOiByb290LmJvcmRlciB9CiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQntGC0LrQu9GO0YfQtdC90L4iOyBjb2xvcjogcm9vdC50ZXh0'
    'TXV0ZWQ7IGZvbnQucGl4ZWxTaXplOiAxMSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIGlkOiBiaWxsaW5nRW1wdHlMYWJlbAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBvYmplY3ROYW1l'
    'OiAiYmlsbGluZ0VtcHR5TGFiZWwiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6ICFyb290'
    'Lmhhc0JpbGxpbmcKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4dC5XcmFwCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIGNvbG9yOiByb290LmJpbGxpbmcgJiYgcm9vdC5iaWxsaW5nLnN5bmNfZXJyb3IgPyAiI2Zm'
    'ZDg5YiIgOiByb290LnRleHRNdXRlZAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB0ZXh0OiAocm9vdC5i'
    'aWxsaW5nICYmIHJvb3QuYmlsbGluZy5zeW5jX2Vycm9yKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICA/IHJvb3Quc3luY0Vycm9yVGV4dChTdHJpbmcocm9vdC5iaWxsaW5nLnN5bmNfZXJyb3IpKQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICA6ICLQndCw0LbQvNC40YLQtSDCq9Ce0LHQvdC+0LLQuNGC0YzCuywg0YfR'
    'gtC+0LHRiyDQt9Cw0LPRgNGD0LfQuNGC0Ywg0LTQsNC90L3Ri9C1INC+INGC0LDRgNC40YTQtSDQuCDQutCw0LvQtdC90LTQ'
    'sNGA0LUuIgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBDYXJkIHsKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxpY2l0'
    'SGVpZ2h0OiB0b2tlbkJvZHkuaW1wbGljaXRIZWlnaHQgKyA0MAogICAgICAgICAgICAgICAgICAgICAgICAgICAgQ29sdW1u'
    'TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogdG9rZW5Cb2R5CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNo'
    'b3JzLm1hcmdpbnM6IDIwCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTIKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogItCi0L7QutC10L0g0LrQu9C40LXQvdGC0LAiOyBmb250LnBp'
    'eGVsU2l6ZTogMTc7IGZvbnQuYm9sZDogdHJ1ZTsgY29sb3I6IHJvb3QudGV4dE1haW4gfQogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIEMuTGFiZWwgeyB2aXNpYmxlOiByb290LnRva2VuTG9ja2VkOyB0ZXh0OiByb290LnR1bm5lbC50b2tl'
    'bl9oaW50IHx8ICLQotC+0LrQtdC9INGB0L7RhdGA0LDQvdGR0L0iOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5UZXh0RmllbGQg'
    'eyBpZDogdG9rZW5JbnB1dDsgdmlzaWJsZTogIXJvb3QudG9rZW5Mb2NrZWQ7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHBs'
    'YWNlaG9sZGVyVGV4dDogIkVWTjEt4oCmIjsgZWNob01vZGU6IFRleHRJbnB1dC5QYXNzd29yZDsgc2VsZWN0QnlNb3VzZTog'
    'dHJ1ZTsgZW5hYmxlZDogIXJvb3QuYnVzeSAmJiAhcm9vdC50dW5uZWwucnVubmluZyB9CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogcm9vdC50b2tlbkxvY2tlZCA/ICLQmNC30LzQtdC90LjRgtGM'
    'IiA6ICLQn9C+0LTRgtCy0LXRgNC00LjRgtGMIjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeSAmJiAhcm9vdC50dW5uZWwu'
    'cnVubmluZyAmJiAocm9vdC50b2tlbkxvY2tlZCB8fCAvXkVWTjEtW0EtWmEtejAtOV8tXXs0M30kLy50ZXN0KHRva2VuSW5w'
    'dXQudGV4dC50cmltKCkpKTsgb25DbGlja2VkOiB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBp'
    'ZiAocm9vdC50b2tlbkxvY2tlZCkgcm9vdC50b2tlbkVkaXRpbmcgPSB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICBlbHNlIHJvb3QuYWN0aW9uKHthY3Rpb246ICJ0b2tlbi1zYXZlIiwgdG9rZW46IHRva2VuSW5wdXQu'
    'dGV4dC50cmltKCl9LCBmdW5jdGlvbigpIHsgdG9rZW5JbnB1dC5jbGVhcigpOyByb290LnRva2VuRWRpdGluZyA9IGZhbHNl'
    'IH0pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0gfQogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICBGbGF0QnV0dG9uIHsgdmlzaWJsZTogcm9vdC50b2tlbkVkaXRpbmc7IGxhYmVsOiAi0J7RgtC80LXQvdCwIjsg'
    'b25DbGlja2VkOiB7IHRva2VuSW5wdXQuY2xlYXIoKTsgcm9vdC50b2tlbkVkaXRpbmcgPSBmYWxzZSB9IH0KICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6'
    'ICLQntC00LjQvSDRgtC+0LrQtdC9INC90LAg0YfQtdC70L7QstC10LrQsCDigJQg0LTQu9GPINCy0YHQtdGFINC10LPQviDR'
    'g9GB0YLRgNC+0LnRgdGC0LIuIjsgY29sb3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IH0KICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBDYXJkIHsKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxp'
    'Y2l0SGVpZ2h0OiByb3V0ZUJvZHkuaW1wbGljaXRIZWlnaHQgKyA0MAogICAgICAgICAgICAgICAgICAgICAgICAgICAgQ29s'
    'dW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogcm91dGVCb2R5CiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBh'
    'bmNob3JzLm1hcmdpbnM6IDIwCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTIKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogItCc0LDRgNGI0YDRg9GCIjsgZm9udC5waXhlbFNpemU6'
    'IDE3OyBmb250LmJvbGQ6IHRydWU7IGNvbG9yOiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBDLkNvbWJvQm94IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IHJvdXRlUGlja2VyCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgZW5hYmxlZDogIXJvb3QuYnVzeSAmJiAhcm9vdC5zdGF0ZS5jb25uZWN0aW5nCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHByb3BlcnR5IHZhciBjaG9pY2VzOiBbe2lkOiJhdXRvIixsYWJlbDoi'
    '0JDQstGC0L7QvNCw0YLQuNGH0LXRgdC60LgifV0uY29uY2F0KChyb290LnR1bm5lbC5yb3V0ZXMgfHwge30pLmNob2ljZXMg'
    'fHwgW10pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIG1vZGVsOiBjaG9pY2VzCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIHRleHRSb2xlOiAibGFiZWwiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIGN1cnJlbnRJbmRleDogewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdmFyIHNlbGVjdGVk'
    'ID0gKHJvb3QudHVubmVsLnJvdXRlcyB8fCB7fSkuc2VsZWN0ZWQgfHwgImF1dG8iCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBmb3IgKGxldCBpPTA7aTxjaG9pY2VzLmxlbmd0aDtpKyspIGlmIChjaG9pY2VzW2ldLmlkID09'
    'PSBzZWxlY3RlZCkgcmV0dXJuIGkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJldHVybiAwCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'b25BY3RpdmF0ZWQ6IHJvb3QuYWN0aW9uKHthY3Rpb246InJvdXRlIix2YWx1ZTpjaG9pY2VzW2N1cnJlbnRJbmRleF0uaWR9'
    'KQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxh'
    'YmVsIHsgdGV4dDogItCQ0LLRgtC+0LzQsNGC0LjRh9C10YHQutC4OiDQvtC00LjQvSDQt9Cw0LzQtdGALCDQt9Cw0YLQtdC8'
    'INC/0L7QtNC60LvRjtGH0LXQvdC40LUg0L/QviDRgdC+0YXRgNCw0L3RkdC90L3QvtC80YMg0L/QvtGA0Y/QtNC60YMuINCa'
    '0LDQttC00YvQuSDQvdC+0LLRi9C5INC30LDQv9GD0YHQuiDigJQg0YEg0L/QtdGA0LLQvtCz0L4g0LzQtdGB0YLQsC4gwqvQ'
    'ktC+0YHRgdGC0LDQvdC+0LLQuNGC0YzCuyDQv9C+0LLRgtC+0YDRj9C10YIg0LfQsNC80LXRgC4iOyB3cmFwTW9kZTogVGV4'
    'dC5XcmFwOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIFJlcGVhdGVyIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbW9kZWw6IChy'
    'b290LnR1bm5lbC5yb3V0ZXMgfHwge30pLm9yZGVyIHx8IFtdCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IGRlbGVnYXRlOiBDLkxhYmVsIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVkIHBy'
    'b3BlcnR5IHN0cmluZyBtb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVk'
    'IHByb3BlcnR5IGludCBpbmRleAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDogewogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZhciBjaG9pY2VzID0gKHJvb3QudHVubmVsLnJvdXRl'
    'cyB8fCB7fSkuY2hvaWNlcyB8fCBbXQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZhciBs'
    'YWJlbCA9IG1vZGVsRGF0YQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZvciAobGV0IGk9'
    'MDtpPGNob2ljZXMubGVuZ3RoO2krKykgaWYgKGNob2ljZXNbaV0uaWQgPT09IG1vZGVsRGF0YSkgbGFiZWw9Y2hvaWNlc1tp'
    'XS5sYWJlbAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJldHVybiAoaW5kZXgrMSkrIi4g'
    'IitsYWJlbAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgd3JhcE1vZGU6IFRleHQuV3JhcAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY29s'
    'b3I6IHJvb3QudGV4dE11dGVkCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'IH0KICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0J7RgtC60YDRi9GC0Ywg0LbQuNCy0YPR'
    'jiDQt9Cw0Y/QstC60YMiOyBlbmFibGVkQnV0dG9uOiByb290LnRva2VuU2F2ZWQgJiYgIXJvb3QuYnVzeTsgb25DbGlja2Vk'
    'OiByb290LmFjdGlvbih7YWN0aW9uOiJsaXZlLXN1cHBvcnQifSkgfQogICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0'
    'dG9uIHsgbGFiZWw6ICLQntGC0YfRkdGCINC00LvRjyDQv9C+0LTQtNC10YDQttC60LgiOyBlbmFibGVkQnV0dG9uOiAhcm9v'
    'dC5idXN5ICYmICFyb290LnN0YXRlLmNvbm5lY3Rpbmc7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjoicmVwb3J0'
    'LXByZXZpZXcifSxmdW5jdGlvbihyZXBseSl7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB2YXIgcmVwb3J0PUpTT04u'
    'cGFyc2UocmVwbHkub3V0cHV0KTtyb290LnJlcG9ydElkPXJlcG9ydC5yZXBvcnRfaWQ7cm9vdC5yZXBvcnRUZXh0PUpTT04u'
    'c3RyaW5naWZ5KHJlcG9ydCxudWxsLDIpO3JlcG9ydENvbnNlbnQuY2hlY2tlZD1mYWxzZTtzdXBwb3J0RGlhbG9nLm9wZW4o'
    'KQogICAgICAgICAgICAgICAgICAgICAgICB9KSB9CiAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJl'
    'bDogItCf0YDQvtCy0LXRgNC40YLRjCDQvtCx0L3QvtCy0LvQtdC90LjRjyI7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3k7'
    'IG9uQ2xpY2tlZDogeyByb290LmVycm9yVGV4dCA9ICIiOyB1cGRhdGVEaWFsb2cub3BlbigpIH0gfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6IEJvb2xlYW4ocm9vdC51cGRhdGVTdGF0dXNUZXh0KQogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDogcm9vdC51cGRhdGVTdGF0dXNUZXh0CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICBjb2xvcjogcm9vdC5nb29kCiAgICAgICAgICAgICAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4dC5XcmFw'
    'CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgQ29s'
    'dW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogcm9vdC5wYWdlSW5kZXggPj0gMSAmJiByb290'
    'LnBhZ2VJbmRleCA8PSA0CiAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgc3BhY2luZzogMTYKICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7CiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICB3cmFw'
    'TW9kZTogVGV4dC5XcmFwCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC50ZXh0TXV0ZWQKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIHRleHQ6IHJvb3QucGFnZUluZGV4ID09PSAxID8gItCS0YvQsdGA0LDQvdC90YvQtSDQ'
    'v9GA0LjQu9C+0LbQtdC90LjRjyDQv9C+0LTQutC70Y7Rh9Cw0Y7RgtGB0Y8g0L3QsNC/0YDRj9C80YPRji4g0J7RgdGC0LDQ'
    'u9GM0L3Ri9C1INC40YHQv9C+0LvRjNC30YPRjtGCIFZQTi4iIDogcm9vdC5wYWdlSW5kZXggPT09IDIgPyAi0JTQvtCx0LDQ'
    'stGM0YLQtSDQtNC+0LzQtdC9LCDQsNC00YDQtdGBINC40LvQuCDQv9C+0LTRgdC10YLRjC4g0JTQvtC80LXQvdGLINCy0LrQ'
    'u9GO0YfQsNGO0YIg0L/QvtC00LTQvtC80LXQvdGLOyDQt9C90LDQuiA9INC30LDQtNCw0ZHRgiDRgtC+0YfQvdC+0LUg0YHQ'
    'vtCy0L/QsNC00LXQvdC40LUuINCf0YDQuCDQvtCx0YnQtdC8IElQINC70YPRh9GI0LUg0YPQutCw0LfRi9Cy0LDRgtGMINC0'
    '0L7QvNC10L0uIiA6IHJvb3QucGFnZUluZGV4ID09PSAzID8gItCY0YHRhdC+0LTRj9GJ0LjQtSDigJQg0L/QvtC00LrQu9GO'
    '0YfQtdC90LjRjyDQuiDRg9C60LDQt9Cw0L3QvdC+0LzRgyDQv9C+0YDRgtGDLiDQktGF0L7QtNGP0YnQuNC1IOKAlCDQv9GA'
    '0Y/QvNGL0LUg0L7RgtCy0LXRgtGLINCy0LDRiNC10LPQviDRgdC10YDQstC10YDQsC4g0J7QsdCwIOKAlCDQvtCx0LAg0L3Q'
    'sNC/0YDQsNCy0LvQtdC90LjRjy4iIDogItCe0LHRi9GH0L3Ri9C5IEROUyDQvtGB0YLQsNGR0YLRgdGPINCyIFZQTi4g0JTQ'
    'vtCx0LDQstC70LXQvdC90YvQtSDQt9C00LXRgdGMIEROUy3RgdC10YDQstC10YDRiyDQv9C+0LvRg9GH0LDRjtGCINC30LDQ'
    'v9GA0L7RgdGLINC90LDQv9GA0Y/QvNGD0Y4g0Lgg0LzQvtCz0YPRgiDQstC40LTQtdGC0Ywg0LfQsNC/0YDQsNGI0LjQstCw'
    '0LXQvNGL0LUg0LjQvNC10L3QsC4g0K3RgtC+INC90LUg0YHQv9C40YHQvtC6INGB0LDQudGC0L7Qsi4iCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuQ29tYm9Cb3ggeyBp'
    'ZDogcG9ydFByb3RvY29sOyB2aXNpYmxlOiByb290LnBhZ2VJbmRleCA9PT0gMzsgbW9kZWw6IFsiVENQIiwgIlVEUCIsICJC'
    'T1RIIl07IExheW91dC5wcmVmZXJyZWRXaWR0aDogMTAwIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuVGV4dEZp'
    'ZWxkIHsgaWQ6IGV4Y2VwdGlvbklucHV0OyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBzZWxlY3RCeU1vdXNlOiB0cnVlOyBw'
    'bGFjZWhvbGRlclRleHQ6IHJvb3QucGFnZUluZGV4ID09PSAxID8gItCY0LzRjyDQv9GA0L7RhtC10YHRgdCwINC40LvQuCAv'
    '0L/QvtC70L3Ri9C5L9C/0YPRgtGMIiA6IHJvb3QucGFnZUluZGV4ID09PSAyID8gImV4YW1wbGUuY29tINC40LvQuCAxOTIu'
    'MTY4LjEuMjAiIDogcm9vdC5wYWdlSW5kZXggPT09IDMgPyAiMjU1NjUiIDogItCQ0LTRgNC10YEgRE5TLCDQvdCw0L/RgNC4'
    '0LzQtdGAIDE5Mi4xNjguMS4xIiB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkNvbWJvQm94IHsgaWQ6IHBvcnRE'
    'aXJlY3Rpb247IHZpc2libGU6IHJvb3QucGFnZUluZGV4ID09PSAzOyBtb2RlbDogWyLQmNGB0YXQvtC00Y/RidC40LUiLCAi'
    '0JLRhdC+0LTRj9GJ0LjQtSIsICLQntCx0LAiXTsgTGF5b3V0LnByZWZlcnJlZFdpZHRoOiAxNDAgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0JTQvtCx0LDQstC40YLRjCI7IHByaW1hcnk6IHRydWU7IGVu'
    'YWJsZWRCdXR0b246ICFyb290LmJ1c3kgJiYgZXhjZXB0aW9uSW5wdXQudGV4dC50cmltKCkubGVuZ3RoID4gMDsgb25DbGlj'
    'a2VkOiB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY29uc3QgdmFsdWUgPSByb290LnBhZ2VJbmRleCA9PT0g'
    'MyA/IHBvcnRQcm90b2NvbC5jdXJyZW50VGV4dC50b0xvd2VyQ2FzZSgpICsgIjoiICsgZXhjZXB0aW9uSW5wdXQudGV4dC50'
    'cmltKCkgKyAiOiIgKyBbIm91dCIsICJpbiIsICJib3RoIl1bcG9ydERpcmVjdGlvbi5jdXJyZW50SW5kZXhdIDogZXhjZXB0'
    'aW9uSW5wdXQudGV4dC50cmltKCkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICByb290LmFjdGlvbih7YWN0aW9u'
    'OiAiYWRkIiwgY2F0ZWdvcnk6IHJvb3QuY2F0ZWdvcnksIHZhbHVlOiB2YWx1ZX0sIGZ1bmN0aW9uKCkgeyBleGNlcHRpb25J'
    'bnB1dC5jbGVhcigpIH0pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9IH0KICAgICAgICAgICAgICAgICAgICAgICAg'
    'fQogICAgICAgICAgICAgICAgICAgICAgICBSZXBlYXRlciB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBtb2RlbDog'
    'cm9vdC5wb2xpY3lbcm9vdC5jYXRlZ29yeV0gfHwgW10KICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRlbGVnYXRlOiBS'
    'b3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVkIHByb3BlcnR5IHN0cmluZyBtb2Rl'
    'bERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6IG1vZGVsRGF0YTsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsg'
    'd3JhcE1vZGU6IFRleHQuV3JhcEFueXdoZXJlOyBjb2xvcjogcm9vdC50ZXh0TWFpbiB9CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0KPQtNCw0LvQuNGC0YwiOyBkYW5nZXI6IHRydWU7IGVuYWJsZWRC'
    'dXR0b246ICFyb290LmJ1c3k7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogInJlbW92ZSIsIGNhdGVnb3J5OiBy'
    'b290LmNhdGVnb3J5LCB2YWx1ZTogbW9kZWxEYXRhfSkgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAg'
    'ICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB2aXNpYmxlOiAhKHJvb3QucG9s'
    'aWN5W3Jvb3QuY2F0ZWdvcnldIHx8IFtdKS5sZW5ndGg7IHRleHQ6ICLQktCw0YjQuNGFINC40YHQutC70Y7Rh9C10L3QuNC5'
    'INC/0L7QutCwINC90LXRgiI7IGNvbG9yOiByb290LnRleHRNdXRlZCB9CiAgICAgICAgICAgICAgICAgICAgICAgIFJpYmJv'
    'blN3aXRjaCB7IHRleHQ6ICLQntGC0L7QsdGA0LDQt9C40YLRjCDQsdCw0LfQvtCy0YvQtSDQuNGB0LrQu9GO0YfQtdC90LjR'
    'jyI7IGNoZWNrZWQ6IHJvb3Quc2hvd0Jhc2U7IG9uVG9nZ2xlZDogcm9vdC5zaG93QmFzZSA9IGNoZWNrZWQgfQogICAgICAg'
    'ICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxX'
    'aWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogcm9vdC5zaG93QmFzZQogICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgUmVwZWF0ZXIgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIG1vZGVsOiAocm9v'
    'dC5wb2xpY3kuYmFzZSB8fCB7fSlbcm9vdC5jYXRlZ29yeV0gfHwgW10KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBkZWxlZ2F0ZTogUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcmVxdWlyZWQgcHJv'
    'cGVydHkgdmFyIG1vZGVsRGF0YQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRo'
    'OiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiBtb2RlbERhdGEubGFi'
    'ZWw7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiByb290LnRleHRNYWluIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgUmliYm9uU3dpdGNoIHsgY2hlY2tlZDogQm9vbGVhbihtb2Rl'
    'bERhdGEuZW5hYmxlZCk7IGVuYWJsZWQ6ICFyb290LmJ1c3k7IG9uVG9nZ2xlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogImJh'
    'c2UiLCBjYXRlZ29yeTogcm9vdC5jYXRlZ29yeSwgdmFsdWU6IG1vZGVsRGF0YS5pZCwgZW5hYmxlZDogY2hlY2tlZH0pIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3Jh'
    'cDsgY29sb3I6IHJvb3QudGV4dE11dGVkOyB0ZXh0OiAi0JLRiyDQvNC+0LbQtdGC0LUg0LLRi9C60LvRjtGH0LjRgtGMINC7'
    '0Y7QsdC+0LUg0LHQsNC30L7QstC+0LUg0L/RgNCw0LLQuNC70L4uINCh0LrRgNGL0YLQuNC1INGB0L/QuNGB0LrQsCDQvdC1'
    'INC80LXQvdGP0LXRgiDQtdCz0L4g0YHQvtGB0YLQvtGP0L3QuNC1LiIgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxl'
    'OiByb290LnBhZ2VJbmRleCA9PT0gMQogICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1'
    'ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQl9Cw0L/Rg9GJ0LXQvdGLINGB0LXQudGH'
    '0LDRgSI7IGZvbnQucGl4ZWxTaXplOiAxODsgZm9udC5ib2xkOiB0cnVlOyBjb2xvcjogcm9vdC50ZXh0TWFpbiB9CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91'
    'dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLlRleHRGaWVsZCB7IGlkOiBhcHBT'
    'ZWFyY2g7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHBsYWNlaG9sZGVyVGV4dDogItCf0L7QuNGB0Log0L/RgNC40LvQvtC2'
    '0LXQvdC40Y8iIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQntCx0L3Q'
    'vtCy0LjRgtGMINGB0L/QuNGB0L7QuiI7IGVuYWJsZWRCdXR0b246ICFyb290LnJ1bm5pbmdQZW5kaW5nOyBvbkNsaWNrZWQ6'
    'IHJvb3QucmVmcmVzaFJ1bm5pbmcoKSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICBSZXBlYXRlciB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbW9kZWw6IHJvb3QucGFnZUlu'
    'ZGV4ID09PSAxID8gcm9vdC5maWx0ZXJlZFJ1bm5pbmcoKSA6IFtdCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ZGVsZWdhdGU6IFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVkIHByb3Bl'
    'cnR5IHZhciBtb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDog'
    'dHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6IG1vZGVsRGF0YS5uYW1lOyBjb2xvcjogcm9vdC50ZXh0TWFpbiB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogbW9kZWxEYXRhLmV4ZTsgTGF5'
    'b3V0LmZpbGxXaWR0aDogdHJ1ZTsgZWxpZGU6IFRleHQuRWxpZGVNaWRkbGU7IGNvbG9yOiByb290LnRleHRNdXRlZDsgZm9u'
    'dC5waXhlbFNpemU6IDExIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6IG1vZGVsRGF0YS5leGNsdWRlZCA/ICLQlNC+0LHQsNCy'
    '0LvQtdC90L4iIDogItCSINC+0LHRhdC+0LQiOyBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5ICYmICFtb2RlbERhdGEuZXhj'
    'bHVkZWQ7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogImFkZCIsIGNhdGVnb3J5OiAiYXBwbGljYXRpb25zIiwg'
    'dmFsdWU6IFN0cmluZyhtb2RlbERhdGEuZXhlIHx8IG1vZGVsRGF0YS5uYW1lIHx8ICIiKX0pIH0KICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'IH0KICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgdmlzaWJsZTogcm9vdC5wYWdlSW5kZXggPT09IDYKICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0'
    'LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxMgogICAgICAgICAgICAgICAgICAg'
    'ICAgICBDLkxhYmVsIHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsgY29sb3I6IHJvb3Qu'
    'dGV4dE11dGVkOyB0ZXh0OiByb290LnRva2VuU2F2ZWQgPyAi0JfQsNC/0YPRgdGC0LjRgtC1INC40LPRgNGDINC40LvQuCDR'
    'gdC10YDQstC10YAg0L3QsCDQn9CaLiDQm9GO0LHQvtC5LCDQutC+0LzRgyDQuNC30LLQtdGB0YLQtdC9INC/0YPQsdC70LjR'
    'h9C90YvQuSDQsNC00YDQtdGBLCDRgdC80L7QttC10YIg0L/QvtC00LrQu9GO0YfQuNGC0YzRgdGPINC6INCy0YvQsdGA0LDQ'
    'vdC90L7QvNGDINC/0L7RgNGC0YMsINC/0L7QutCwINC/0YDQuNC70L7QttC10L3QuNC1INC+0YLQutGA0YvRgtC+LiIgOiAi'
    '0KHQvdCw0YfQsNC70LAg0L/QvtC00YLQstC10YDQtNC40YLQtSDRgtC+0LrQtdC9INCy0L4g0LLQutC70LDQtNC60LUgVlBO'
    'LiIgfQogICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5U'
    'ZXh0RmllbGQgeyBpZDogcHVibGljTG9jYWw7IHBsYWNlaG9sZGVyVGV4dDogItCb0L7QutCw0LvRjNC90YvQuSDQv9C+0YDR'
    'giI7IG1heGltdW1MZW5ndGg6IDU7IHZhbGlkYXRvcjogSW50VmFsaWRhdG9yIHsgYm90dG9tOiAxOyB0b3A6IDY1NTM1IH0g'
    'ZW5hYmxlZDogIXJvb3Quc3RhdGUucHVibGljX3BvcnQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5Db21ib0Jv'
    'eCB7IGlkOiBwdWJsaWNQcm90bzsgbW9kZWw6IFsiVENQICsgVURQIiwgIlRDUCIsICJVRFAiXTsgZW5hYmxlZDogIXJvb3Qu'
    'c3RhdGUucHVibGljX3BvcnQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0J7R'
    'gtC60YDRi9GC0YwiOyBwcmltYXJ5OiB0cnVlOyBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5ICYmIHJvb3QudG9rZW5TYXZl'
    'ZCAmJiBwdWJsaWNMb2NhbC5hY2NlcHRhYmxlSW5wdXQgJiYgIXJvb3Quc3RhdGUucHVibGljX3BvcnQ7IG9uQ2xpY2tlZDog'
    'cm9vdC5hY3Rpb24oe2FjdGlvbjoicHVibGljLW9wZW4iLCBwb3J0Ok51bWJlcihwdWJsaWNMb2NhbC50ZXh0KSwgcHJvdG9j'
    'b2w6WyJib3RoIiwidGNwIiwidWRwIl1bcHVibGljUHJvdG8uY3VycmVudEluZGV4XX0pIH0KICAgICAgICAgICAgICAgICAg'
    'ICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'dmlzaWJsZTogISFyb290LnN0YXRlLnB1YmxpY19wb3J0CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLlRleHRGaWVs'
    'ZCB7IGlkOiBwdWJsaWNBZGRyZXNzOyByZWFkT25seTogdHJ1ZTsgc2VsZWN0QnlNb3VzZTogdHJ1ZTsgdGV4dDogcm9vdC5z'
    'dGF0ZS5wdWJsaWNfcG9ydCB8fCAiIiB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6'
    'ICLQodC60L7Qv9C40YDQvtCy0LDRgtGMIjsgb25DbGlja2VkOiB7IHB1YmxpY0FkZHJlc3Muc2VsZWN0QWxsKCk7IHB1Ymxp'
    'Y0FkZHJlc3MuY29weSgpIH0gfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0JfQ'
    'sNC60YDRi9GC0Ywg0L/QvtGA0YIiOyBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5OyBvbkNsaWNrZWQ6IHJvb3QuYWN0aW9u'
    'KHthY3Rpb246InB1YmxpYy1jbG9zZSJ9KSB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAg'
    'ICB9CiAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTog'
    'cm9vdC5wYWdlSW5kZXggPT09IDUKICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAg'
    'ICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxOAogICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgTGF5b3V0'
    'LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsgY29sb3I6IHJvb3QudGV4dE11dGVkOyB0ZXh0OiAiV2F5'
    'ZHJvaWQg0YPQv9GA0LDQstC70Y/QtdGC0YHRjyDQvtGC0LTQtdC70YzQvdC+INC+0YIg0L/RgNC40LvQvtC20LXQvdC40Lkg'
    '0LrQvtC80L/RjNGO0YLQtdGA0LAuINCf0L4g0YPQvNC+0LvRh9Cw0L3QuNGOINCy0LXRgdGMINC10LPQviDRgtGA0LDRhNC4'
    '0LosINCy0LrQu9GO0YfQsNGPIEROUywg0LjQtNGR0YIg0L3QsNC/0YDRj9C80YPRji4iIH0KICAgICAgICAgICAgICAgICAg'
    'ICAgICAgUmliYm9uU3dpdGNoIHsgdGV4dDogIldheWRyb2lkINCyINC+0LHRhdC+0LQgVlBOIjsgY2hlY2tlZDogcm9vdC5w'
    'b2xpY3kud2F5ZHJvaWRfZGlyZWN0ICE9PSBmYWxzZTsgZW5hYmxlZDogIXJvb3QuYnVzeTsgb25Ub2dnbGVkOiByb290LmFj'
    'dGlvbih7YWN0aW9uOiAid2F5ZHJvaWQiLCBlbmFibGVkOiBjaGVja2VkfSkgfQogICAgICAgICAgICAgICAgICAgICAgICBD'
    'LkxhYmVsIHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsgY29sb3I6IHJvb3QudGV4dE11'
    'dGVkOyB0ZXh0OiByb290LnBvbGljeS53YXlkcm9pZF9kaXJlY3QgIT09IGZhbHNlID8gItCf0YDRj9C80L7QtSDQv9C+0LTQ'
    'utC70Y7Rh9C10L3QuNC1OiBXYXlkcm9pZCDQuNGB0L/QvtC70YzQt9GD0LXRgiDQsNC00YDQtdGBINCy0LDRiNC10LPQviDQ'
    'v9GA0L7QstCw0LnQtNC10YDQsC4g0J7QsdGJ0LjQtSDQuNGB0LrQu9GO0YfQtdC90LjRjyDQvdC1INC+0LPRgNCw0L3QuNGH'
    '0LjQstCw0Y7RgiDRjdGC0L7RgiDRgNC10LbQuNC8LiIgOiAiV2F5ZHJvaWQg0LjRgdC/0L7Qu9GM0LfRg9C10YIgVlBOLiDQ'
    'n9GA0Lgg0L7QsdGA0YvQstC1INGC0YPQvdC90LXQu9GPINC10LPQviDQstC90LXRiNC90LjQtSDQv9C+0LTQutC70Y7Rh9C1'
    '0L3QuNGPINCx0LvQvtC60LjRgNGD0Y7RgtGB0Y8uIiB9CiAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAg'
    'fQogICAgICAgICAgICB9CiAgICAgICAgfQogICAgfQp9Cg=='
)

RELEASES = pathlib.Path("/opt/vpn-manager/releases")

CURRENT = pathlib.Path("/opt/vpn-manager/current")

PREVIOUS = pathlib.Path("/opt/vpn-manager/previous")

MAX_DOWNLOAD_BYTES = 150 * 1024 * 1024

XRAY_RELEASE_API = (
    "https://api.github.com/repos/XTLS/Xray-core/releases/tags/v"
    + SAFE_XRAY_VERSION
)



WRAPPER_TEXT = r"""#!/usr/bin/env bash
set -e
if [[ ${1:-} == run-direct ]]; then
  shift
  if [[ ${1:-} == -- ]]; then shift; fi
  if (( $# == 0 || EUID == 0 )); then
    echo 'Использование от обычного пользователя: vpn run-direct -- ПРОГРАММА [АРГУМЕНТЫ]' >&2
    exit 2
  fi
  exec /usr/bin/systemd-run --user --scope --quiet --slice=app-evgeniumdirect.slice /usr/bin/bash -c '
    /usr/bin/sudo -n /usr/local/sbin/vpnctl internal-direct-scope || exit $?
    exec "$@"
  ' evgenium-direct "$@"
fi
exec /usr/bin/sudo -n /usr/local/sbin/vpnctl "$@"
"""

GUI_WRAPPER_TEXT = r'''#!/usr/bin/env bash
set -e
GUI="$HOME/.local/share/evgenium-network/evgenium_gui.py"
if [[ ! -f "$GUI" ]]; then
  echo "EvgeniumVPN GUI is not installed. Run: vpn gui install" >&2
  exit 1
fi
PYTHON="$(command -v python3 || echo /usr/bin/python3)"
exec "$PYTHON" "$GUI" "$@"
'''

class VPNError(RuntimeError):
    pass

def color(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if sys.stdout.isatty() else text

def info(msg: str) -> None:
    print(color("==>", "1;36"), msg)

def ok(msg: str) -> None:
    print(color("✓", "1;32"), msg)

def warn(msg: str) -> None:
    print(color("!", "1;33"), msg, file=sys.stderr)

def fail(msg: str) -> NoReturn:
    raise VPNError(msg)

def run(args, *, check=True, capture=False, input_text=None, timeout=None, user=None):
    cmd = [str(x) for x in args]
    if user:
        cmd = ["/usr/bin/runuser", "-u", user, "--"] + cmd
    default_timeout = timeout is None
    if default_timeout:
        timeout = 60
    try:
        return subprocess.run(
            cmd, check=check, text=True,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
            input=input_text, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        if not default_timeout:
            raise
        fail(f"Команда {pathlib.Path(str(args[0])).name} не завершилась за {timeout} с. "
             "Операция прервана; повтори команду или проверь vpn status.")

def ensure_root() -> None:
    if os.geteuid() != 0:
        fail("vpnctl должен запускаться через команду vpn.")

def save_settings(data: dict) -> None:
    tmp = SETTINGS.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, SETTINGS)

def ensure_runtime(settings: dict) -> None:
    RUNTIME_DIR.mkdir(mode=0o750, parents=True, exist_ok=True)
    os.chown(RUNTIME_DIR, 0, int(settings["xray_gid"]))
    os.chmod(RUNTIME_DIR, 0o750)

GITHUB_ALLOWED_HOSTS = frozenset({
    "raw.githubusercontent.com",
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "api.github.com",
})
REPO_SLUG = "velikiievgeniusultimate/Evgenium_Network_Linux"
DEFAULT_MANIFEST_URL = f"https://raw.githubusercontent.com/{REPO_SLUG}/main/update/stable.json"


def _validate_https_origin(url: str) -> urllib.parse.SplitResult:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        fail("Разрешены только HTTPS URL.")
    if parsed.username is not None or parsed.password is not None:
        fail("URL не должен содержать учётные данные.")
    host = (parsed.hostname or "").lower()
    if host not in GITHUB_ALLOWED_HOSTS:
        fail(f"Недоверенный хост обновления: {host or url}")
    return parsed


class _OriginCheckedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        _validate_https_origin(target)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_get(url: str, max_bytes: int = MAX_DOWNLOAD_BYTES) -> bytes:
    _validate_https_origin(url)

    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        _OriginCheckedRedirectHandler(),
    )
    retryable_http = {408, 425, 429, 500, 502, 503, 504}
    attempts = 4
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": f"EvgeniumVPN/{MANAGER_VERSION}",
                "Accept": "application/vnd.github+json, application/json, text/plain, */*",
            },
        )
        retryable = False
        try:
            with opener.open(req, timeout=40) as r:
                out = bytearray()
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    out += chunk
                    if len(out) > max_bytes:
                        fail(f"Загрузка превысила лимит {max_bytes} bytes.")
                return bytes(out)
        except VPNError:
            raise
        except urllib.error.HTTPError as exc:
            last_error = exc
            retryable = int(exc.code) in retryable_http
        except urllib.error.URLError as exc:
            # Certificate verification failures are not transient and must never
            # be worked around by retries or weaker TLS settings.
            if isinstance(getattr(exc, "reason", None), ssl.SSLCertVerificationError):
                fail(f"HTTPS certificate verification failed: {exc}")
            last_error = exc
            retryable = True
        except (TimeoutError, socket.timeout, ConnectionResetError, BrokenPipeError) as exc:
            last_error = exc
            retryable = True
        except ssl.SSLCertVerificationError as exc:
            fail(f"HTTPS certificate verification failed: {exc}")
        except Exception as exc:
            fail(f"HTTPS download failed: {exc}")

        if not retryable or attempt >= attempts:
            fail(f"HTTPS download failed after {attempt} attempt(s): {last_error}")

        delay = min(8, 2 ** (attempt - 1))
        warn(
            f"Временная ошибка HTTPS ({last_error}); "
            f"повтор {attempt + 1}/{attempts} через {delay} с."
        )
        time.sleep(delay)

    fail(f"HTTPS download failed: {last_error}")

def _normalize_direct_app_target(target: str) -> str:
    value = target.strip()
    if not value or value.startswith("#"):
        fail("Пустое имя процесса.")
    if len(value) > 4096 or any(ord(ch) < 32 for ch in value):
        fail("Некорректное имя/путь процесса.")

    if "/" not in value:
        if value in {".", ".."}:
            fail("Некорректное имя процесса.")
        return value

    if not value.startswith("/"):
        fail("Путь процесса должен быть абсолютным.")
    is_directory = value.endswith("/")
    path = pathlib.PurePosixPath(value)
    if value == "/" or ".." in path.parts:
        fail("Слишком широкий или небезопасный путь процесса.")
    normalized = str(path)
    return normalized + "/" if is_directory else normalized

def read_direct_apps(settings: dict) -> list[str]:
    raw_path = settings.get("direct_apps")
    if not raw_path:
        return []
    p = pathlib.Path(str(raw_path))
    if not p.exists():
        return []
    out: list[str] = []
    for raw in p.read_text(errors="strict").splitlines():
        value = raw.strip()
        if not value or value.startswith("#"):
            continue
        normalized = _normalize_direct_app_target(value)
        if normalized not in out:
            out.append(normalized)
    return out

def _owner_ids(settings: dict) -> tuple[int, int]:
    try:
        pw = pwd.getpwnam(str(settings["owner_user"]))
    except KeyError:
        fail(f"Не найден пользователь {settings['owner_user']!r}.")
    return pw.pw_uid, pw.pw_gid

def _server_ports_path(settings: dict) -> pathlib.Path:
    p = pathlib.Path(settings["owner_home"]) / "Vpn" / "SERVER ports.txt"
    if p.is_symlink():
        fail(f"Отказываюсь изменять symlink: {p}")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p

def _parse_server_port_entry(raw: str) -> tuple[str, int] | None:
    s = raw.strip()
    if not s or s.startswith("#"):
        return None
    parts = s.split()
    if len(parts) != 2:
        fail(f"Некорректная SERVER port запись: {raw!r}; ожидается `tcp 25565`.")
    proto = parts[0].lower()
    if proto not in {"tcp", "udp"}:
        fail(f"Некорректный протокол SERVER port: {proto!r}.")
    try:
        port = int(parts[1])
    except ValueError:
        fail(f"Некорректный SERVER port: {parts[1]!r}.")
    if not 1 <= port <= 65535:
        fail(f"SERVER port вне диапазона 1..65535: {port}.")
    return proto, port

def read_server_ports(settings: dict) -> set[tuple[str, int]]:
    p = _server_ports_path(settings)
    if not p.exists():
        return set()
    entries: set[tuple[str, int]] = set()
    for raw in p.read_text(errors="strict").splitlines():
        parsed = _parse_server_port_entry(raw)
        if parsed is not None:
            entries.add(parsed)
    return entries

def test_config(path: pathlib.Path = RUNTIME_CONFIG,
                binary: pathlib.Path = XRAY) -> None:
    if not binary.exists():
        fail("Xray core не установлен. Выполни: vpn core-update")
    cp = run(
        [binary, "run", "-test", "-config", path],
        check=False, capture=True, timeout=20
    )
    if cp.returncode != 0:
        msg = ((cp.stderr or "") + "\n" + (cp.stdout or "")).strip()
        fail("Xray отклонил конфиг:\n" + msg[-5000:])

def _direct_app_rule_matches(rule: str, process_name: str, executable: str) -> bool:
    if "/" not in rule:
        return rule == process_name
    if rule.endswith("/"):
        return executable.startswith(rule)
    return executable == rule

def _running_user_applications(settings: dict) -> list[dict]:
    uid, _gid = _owner_ids(settings)
    rules = policy.load()['applications']
    grouped: dict[tuple[str, str], dict] = {}

    try:
        proc_entries = list(os.scandir("/proc"))
    except OSError:
        return []

    for entry in proc_entries:
        if not entry.name.isdigit():
            continue
        proc_dir = pathlib.Path("/proc") / entry.name
        try:
            if proc_dir.stat().st_uid != uid:
                continue
            name = (proc_dir / "comm").read_text(errors="replace").strip()
            executable = os.readlink(proc_dir / "exe")
        except (OSError, PermissionError):
            continue

        if executable.endswith(" (deleted)"):
            executable = executable[:-10]
        if not name or not executable.startswith("/"):
            continue

        key = (name, executable)
        item = grouped.setdefault(
            key,
            {"name": name, "exe": executable, "count": 0, "excluded": False},
        )
        item["count"] += 1

    out = []
    for item in grouped.values():
        item["excluded"] = any(
            _direct_app_rule_matches(rule, str(item["name"]), str(item["exe"]))
            for rule in rules
        )
        out.append(item)

    return sorted(
        out,
        key=lambda item: (
            0 if item["excluded"] else 1,
            str(item["name"]).lower(),
            str(item["exe"]).lower(),
        ),
    )

def cmd_ui_running(settings: dict) -> None:
    print(
        json.dumps(
            {"applications": _running_user_applications(settings)},
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )

def _widget_package_dir(settings: dict) -> pathlib.Path:
    home = pathlib.Path(str(settings["owner_home"]))
    return home / ".local" / "share" / "plasma" / "plasmoids" / PLASMOID_ID

def _widget_target_safe(settings: dict, package: pathlib.Path) -> None:
    home = pathlib.Path(str(settings["owner_home"])).resolve()
    try:
        package.resolve(strict=False).relative_to(home)
    except ValueError:
        fail("Некорректный путь установки Plasma-виджета.")
    for candidate in (
        package,
        package / "contents",
        package / "contents" / "ui",
        package / "contents" / "config",
    ):
        if candidate.is_symlink():
            fail(f"Отказываюсь изменять symlink Plasma-виджета: {candidate}")
        if candidate.exists() and not candidate.is_dir():
            fail(f"Ожидалась папка Plasma-виджета: {candidate}")

def _write_owner_text(path: pathlib.Path, text: str, uid: int, gid: int, mode=0o644) -> None:
    fd, tmpname = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fchown(f.fileno(), uid, gid)
            os.fchmod(f.fileno(), mode)
            os.fsync(f.fileno())
        os.replace(tmpname, path)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmpname)

def _registration_matches(home: pathlib.Path, path: pathlib.Path, expected: bytes, uid: int, gid: int) -> bool:
    # The owner's home is a configured destination. Below it, never follow links
    # while comparing these small user-controlled files with packaged metadata.
    relative = path.relative_to(home)
    dir_flags = os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC
    try:
        with contextlib.ExitStack() as opened:
            directory = os.open(home, dir_flags)
            opened.callback(os.close, directory)
            for name in relative.parts[:-1]:
                directory = os.open(name, dir_flags | os.O_NOFOLLOW, dir_fd=directory)
                opened.callback(os.close, directory)
            fd = os.open(relative.name, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory)
            opened.callback(os.close, fd)
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_size != len(expected) or
                    info.st_uid != uid or info.st_gid != gid or info.st_nlink != 1 or
                    stat.S_IMODE(info.st_mode) != 0o644):
                return False
            # Reopen the pinned regular inode, not the user-controlled pathname.
            with open(f"/proc/self/fd/{fd}", "rb", buffering=0) as current:
                if current.read(len(expected) + 1) != expected:
                    return False
            after = os.stat(relative.name, dir_fd=directory, follow_symlinks=False)
            return os.path.samestat(info, after) and info.st_ctime_ns == after.st_ctime_ns
    except OSError:
        return False

def _install_registration(settings: dict, path: pathlib.Path, text: str, uid: int, gid: int) -> bool:
    if _registration_matches(pathlib.Path(settings["owner_home"]), path, text.encode("utf-8"), uid, gid):
        return False
    _write_owner_text(path, text, uid, gid)
    return True

def _gui_package_dir(settings: dict) -> pathlib.Path:
    return pathlib.Path(str(settings["owner_home"])) / ".local" / "share" / "evgenium-network"

def _gui_desktop_path(settings: dict) -> pathlib.Path:
    return pathlib.Path(str(settings["owner_home"])) / ".local" / "share" / "applications" / "evgenium-network.desktop"

def _gui_icon_path(settings: dict) -> pathlib.Path:
    return pathlib.Path(str(settings["owner_home"])) / ".local" / "share" / "icons" / "hicolor" / "scalable" / "apps" / "evgenium-network.svg"

def _gui_target_safe(settings: dict, target: pathlib.Path) -> None:
    home = pathlib.Path(str(settings["owner_home"])).resolve()
    try:
        target.resolve(strict=False).relative_to(home)
    except ValueError:
        fail(f"GUI path выходит за пределы home: {target}")
    if target.is_symlink():
        fail(f"Отказываюсь изменять symlink GUI: {target}")

def _install_gui_files(settings: dict) -> bool:
    package = _gui_package_dir(settings)
    desktop = _gui_desktop_path(settings)
    icon = _gui_icon_path(settings)
    _gui_target_safe(settings, package)
    _gui_target_safe(settings, desktop)
    _gui_target_safe(settings, icon)
    uid, gid = _owner_ids(settings)

    package.mkdir(parents=True, exist_ok=True)
    desktop.parent.mkdir(parents=True, exist_ok=True)
    icon.parent.mkdir(parents=True, exist_ok=True)
    for directory in (package, desktop.parent, icon.parent):
        os.chown(directory, uid, gid)
        os.chmod(directory, 0o755)

    gui_py = base64.b64decode(STANDALONE_GUI_PY_B64).decode("utf-8")
    gui_qml = base64.b64decode(STANDALONE_GUI_QML_B64).decode("utf-8")
    _write_owner_text(package / "evgenium_gui.py", gui_py, uid, gid, mode=0o755)
    _write_owner_text(package / "evgenium_gui.qml", gui_qml, uid, gid)
    _write_owner_text(icon, APP_ICON_SVG, uid, gid)
    changed = _install_registration(settings, desktop, GUI_DESKTOP_ENTRY, uid, gid)
    ok(f"EvgeniumVPN GUI установлен: {package}")
    return changed

def _install_desktop_integration(settings: dict, *, widget: bool, force_cache: bool) -> None:
    changed = _install_gui_files(settings)
    try:
        if widget:
            widget_changed = _install_widget_files(settings)
            changed = changed or widget_changed
    finally:
        # A widget install can fail after the desktop entry was already published.
        if force_cache or changed:
            kbuild = shutil.which("kbuildsycoca6")
            if kbuild:
                run([kbuild], check=False, capture=True, user=str(settings["owner_user"]))

def cmd_gui_install(settings: dict) -> None:
    _install_desktop_integration(settings, widget=False, force_cache=True)

def cmd_gui_remove(settings: dict) -> None:
    package = _gui_package_dir(settings)
    desktop = _gui_desktop_path(settings)
    _gui_target_safe(settings, package)
    _gui_target_safe(settings, desktop)
    if package.exists():
        shutil.rmtree(package)
    desktop.unlink(missing_ok=True)
    kbuild = shutil.which("kbuildsycoca6")
    if kbuild:
        run([kbuild], check=False, capture=True, user=str(settings["owner_user"]))
    ok("EvgeniumVPN GUI удалён из профиля пользователя.")

def _install_widget_files(settings: dict) -> bool:
    package = _widget_package_dir(settings)
    _widget_target_safe(settings, package)
    uid, gid = _owner_ids(settings)
    ui = package / "contents" / "ui"
    ui.mkdir(parents=True, exist_ok=True)
    for directory in (package, package / "contents", ui):
        os.chown(directory, uid, gid)
        os.chmod(directory, 0o755)

    stale_config = package / "contents" / "config"
    if stale_config.exists():
        if stale_config.is_symlink():
            fail(f"Отказываюсь удалять symlink Plasma config: {stale_config}")
        shutil.rmtree(stale_config)
    for stale in (
        "VpnBackend.qml", "configApplications.qml", "configNetwork.qml",
        "configPorts.qml", "configGeneral.qml",
    ):
        candidate = ui / stale
        if candidate.is_symlink():
            fail(f"Отказываюсь удалять symlink Plasma UI: {candidate}")
        candidate.unlink(missing_ok=True)

    _write_owner_text(ui / "main.qml", PLASMOID_MAIN_QML, uid, gid)
    changed = _install_registration(settings, package / "metadata.json", PLASMOID_METADATA, uid, gid)
    ok(f"Plasma 6 виджет установлен: {package}")
    print("Шестерёнка E-VPN открывает отдельное приложение EvgeniumVPN.")
    return changed

def cmd_widget_install(settings: dict) -> None:
    _install_desktop_integration(settings, widget=True, force_cache=True)

def cmd_widget_remove(settings: dict) -> None:
    package = _widget_package_dir(settings)
    _widget_target_safe(settings, package)
    if package.exists():
        shutil.rmtree(package)
        kbuild = shutil.which("kbuildsycoca6")
        if kbuild:
            run([kbuild], check=False, capture=True, user=str(settings["owner_user"]))
        ok("Plasma-виджет EvgeniumVPN удалён.")
    else:
        ok("Plasma-виджет не установлен.")

def github_xray_asset() -> tuple[str, str, str | None, str | None]:
    data = json.loads(http_get(XRAY_RELEASE_API, 5 * 1024 * 1024))
    tag = str(data.get("tag_name") or "")
    if tag != "v" + SAFE_XRAY_VERSION:
        fail(f"GitHub tag mismatch: {tag}")

    machine = os.uname().machine
    if machine in {"x86_64", "amd64"}:
        asset_name = "Xray-linux-64.zip"
    elif machine in {"aarch64", "arm64"}:
        asset_name = "Xray-linux-arm64-v8a.zip"
    elif machine == "riscv64":
        asset_name = "Xray-linux-riscv64.zip"
    else:
        fail(f"Автоустановка Xray пока не поддерживает {machine}.")

    assets = data.get("assets") or []
    asset = next((a for a in assets if a.get("name") == asset_name), None)
    if not asset:
        fail(f"В Xray release нет {asset_name}")

    digest = str(asset.get("digest") or "")
    expected = digest.split(":", 1)[1] if digest.startswith("sha256:") else None

    dgst_asset = next(
        (a for a in assets if a.get("name") in {
            asset_name + ".dgst",
            asset_name + ".sha256",
        }),
        None,
    )
    dgst_url = str(dgst_asset.get("browser_download_url")) if dgst_asset else None
    return asset_name, str(asset["browser_download_url"]), expected, dgst_url

def parse_checksum_text(raw: bytes) -> str | None:
    text = raw.decode("utf-8", errors="ignore")
    m = re.search(r"\b([0-9a-fA-F]{64})\b", text)
    return m.group(1).lower() if m else None

def core_update(settings: dict) -> bool:
    info(f"Проверяю совместимый Xray core v{SAFE_XRAY_VERSION}...")
    if XRAY.exists():
        cp = run([XRAY, "version"], check=False, capture=True)
        current = (cp.stdout or cp.stderr or "")
        if SAFE_XRAY_VERSION in current:
            ok(f"Xray уже на совместимой версии {SAFE_XRAY_VERSION}")
            return False

    asset_name, url, expected, dgst_url = github_xray_asset()
    blob = http_get(url, MAX_DOWNLOAD_BYTES)

    if expected is None and dgst_url:
        expected = parse_checksum_text(http_get(dgst_url, 1024 * 1024))
    if expected is None:
        fail(
            "GitHub release не дал SHA-256 ни через digest, ни через .dgst. "
            "Установка отменена."
        )

    got = hashlib.sha256(blob).hexdigest()
    if got != expected:
        fail(
            f"SHA-256 Xray НЕ СОВПАЛ.\nExpected: {expected}\nGot: {got}"
        )
    ok(f"SHA-256 официального {asset_name} подтверждён.")

    with tempfile.TemporaryDirectory() as td:
        zpath = pathlib.Path(td) / "xray.zip"
        zpath.write_bytes(blob)
        try:
            with zipfile.ZipFile(zpath) as zf:
                names = zf.namelist()
                if "xray" not in names:
                    fail("В официальном Xray zip нет файла xray.")
                extracted = pathlib.Path(td) / "xray"
                with zf.open("xray") as src, extracted.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        except zipfile.BadZipFile:
            fail("Скачанный Xray asset не является корректным ZIP.")

        os.chmod(extracted, 0o755)
        cp = run([extracted, "version"], check=False, capture=True)
        if cp.returncode != 0 or SAFE_XRAY_VERSION not in (
            (cp.stdout or "") + (cp.stderr or "")
        ):
            fail("Распакованный Xray binary не прошёл version check.")

        if RUNTIME_CONFIG.exists():
            test_config(RUNTIME_CONFIG, extracted)

        tmp_target = pathlib.Path("/opt/vpn-manager/bin/.xray.new")
        shutil.copy2(extracted, tmp_target)
        os.chmod(tmp_target, 0o755)

    active = service_active()
    if XRAY.exists():
        shutil.copy2(XRAY, XRAY_PREVIOUS)
        os.chmod(XRAY_PREVIOUS, 0o755)
    os.replace(tmp_target, XRAY)

    if active:
        info("Перезапускаю Xray; kill switch остаётся...")
        run(["/usr/bin/systemctl", "restart", SERVICE], check=False)
        if not wait_service():
            warn("Новый Xray не поднялся; откатываю binary.")
            if XRAY_PREVIOUS.exists():
                shutil.copy2(XRAY_PREVIOUS, XRAY)
                os.chmod(XRAY, 0o755)
                run(["/usr/bin/systemctl", "restart", SERVICE], check=False)
            fail("Xray core update откатился.")

    ok(f"Xray core установлен: {SAFE_XRAY_VERSION}")
    return True

def safe_extract_manager(tar_path: pathlib.Path, dest: pathlib.Path) -> str:
    allowed = {"vpnctl.py", "vpnadmin.py", "VERSION"}
    with tarfile.open(tar_path, "r:gz") as tf:
        members = tf.getmembers()
        names = {m.name for m in members}
        if names != allowed or len(members) != len(allowed):
            fail(f"Manager archive: ожидались {sorted(allowed)}, получено {sorted(names)}")
        for m in members:
            pp = pathlib.PurePosixPath(m.name)
            if not m.isfile() or pp.is_absolute() or ".." in pp.parts:
                fail("Небезопасный manager archive.")
        tf.extractall(dest)
    version = (dest / "VERSION").read_text().strip()
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._+-]*", version):
        fail("Некорректный VERSION.")
    os.chmod(dest / "vpnctl.py", 0o755)
    os.chmod(dest / "vpnadmin.py", 0o755)
    return version

def uses_legacy_tunnel_layout(release):
    with (release / "vpnctl.py").open("rb") as program:
        return any(line.startswith(b"STARFIVE_TUNNEL_PY_B64 =") for line in program)

def install_manager_release(unpack, version):
    """Activate a verified bundle while holding operation.lock. Keep installed releases intact."""
    if uses_legacy_tunnel_layout(unpack):
        vpn_tunnel.select_installed_layout()
        pending = vpn_tunnel.transition_layouts()
        if pending and not vpn_tunnel.move_idle_layout(*pending):
            fail("Для установки предыдущей версии сначала отключите VPN.")
        if vpn_tunnel.layout_in_use(vpn_tunnel.LAYOUT):
            fail("Для установки предыдущей версии отключите VPN или используйте vpn-manager-admin rollback.")
        if vpn_tunnel.LAYOUT == vpn_tunnel.CURRENT and not vpn_tunnel.move_idle_layout(vpn_tunnel.CURRENT, vpn_tunnel.LEGACY):
            fail("Предыдущая версия не может прочитать текущие файлы служб VPN. Установка сохранена.")

    dest = RELEASES / version
    if dest.exists():
        # A local reinstall can have the same version but different contents.
        # Never replace the files of the running manager or the rollback copy.
        if not all((dest / name).is_file() and (dest / name).read_bytes() == (unpack / name).read_bytes()
                   for name in ("vpnctl.py", "vpnadmin.py", "VERSION")):
            dest = pathlib.Path(tempfile.mkdtemp(prefix=version + "-install-", dir=RELEASES))
            unpack.replace(dest)
    else:
        unpack.rename(dest)

    old = CURRENT.resolve() if CURRENT.exists() else None
    if old and old != dest:
        link = PREVIOUS.with_name(".previous.new")
        link.unlink(missing_ok=True)
        link.symlink_to(old)
        os.replace(link, PREVIOUS)
    for path, target in ((CURRENT, dest), (pathlib.Path("/usr/local/sbin/vpnctl"), CURRENT / "vpnctl.py"),
                         (pathlib.Path("/usr/local/sbin/vpn-manager-admin"), CURRENT / "vpnadmin.py")):
        link = path.with_name(path.name + ".new")
        link.unlink(missing_ok=True)
        link.symlink_to(target)
        os.replace(link, path)

def parse_semver(version: str) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...]]:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?", str(version or "").strip())
    if not m:
        fail(f"Некорректная version в manager manifest: {version!r}")
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    pre_raw = m.group(4)
    if pre_raw is None:
        return (major, minor, patch, 1, ())
    parts: list[tuple[int, int | str]] = []
    for seg in pre_raw.split("."):
        if not seg:
            fail(f"Некорректная version в manager manifest: {version!r}")
        if seg.isdigit():
            parts.append((0, int(seg)))
        else:
            parts.append((1, seg))
    return (major, minor, patch, 0, tuple(parts))


def compare_semver(left: str, right: str) -> int:
    a = parse_semver(left)
    b = parse_semver(right)
    return (a > b) - (a < b)


def resolve_manifest_url(settings: dict, channel: str | None = None) -> str:
    configured = str(settings.get("manager_manifest_url") or DEFAULT_MANIFEST_URL).strip()
    if channel is None:
        return configured
    if channel not in ("stable", "experimental", "testing"):
        fail(f"Неизвестный канал обновлений: {channel!r}")
    rewritten, count = re.subn(r"/(?:stable|experimental|testing)\.json$", f"/{channel}.json", configured)
    if count == 1:
        return rewritten
    return f"https://raw.githubusercontent.com/{REPO_SLUG}/main/update/{channel}.json"


def manager_update_manifest(settings: dict, manifest_url: str, expected_channel: str | None = None) -> bool:
    info("Проверяю обновление EvgeniumVPN...")
    manifest = json.loads(http_get(manifest_url, 1024 * 1024))
    if not isinstance(manifest, dict):
        fail("Некорректный формат manager manifest.")
    version = str(manifest.get("version") or "").strip()
    url = str(manifest.get("url") or "")
    expected = str(manifest.get("sha256") or "").lower()

    parse_semver(version)
    manifest_channel = manifest.get("channel")
    if expected_channel is not None:
        allowed_channels = {expected_channel}
        if expected_channel == "testing":
            allowed_channels.add("experimental")
        if not isinstance(manifest_channel, str) or not manifest_channel.strip() or manifest_channel not in allowed_channels:
            fail(
                f"Канал в манифесте ({manifest_channel or 'отсутствует'}) "
                f"не соответствует запрошенному ({expected_channel})."
            )
    cmp = compare_semver(version, MANAGER_VERSION)
    if cmp == 0:
        info(f"EvgeniumVPN {MANAGER_VERSION}: проверяю завершение установки CLI и GUI...")
        finish_installation(settings, reconnect=False)
        print(f"Установлена актуальная версия EvgeniumVPN {MANAGER_VERSION}.")
        return False
    if cmp < 0:
        fail(
            f"Откат версии заблокирован: установлена {MANAGER_VERSION}, предложена {version}. "
            "Для отката используйте vpn manager-rollback."
        )
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        fail("Некорректный sha256 в manager manifest.")
    parsed_url = _validate_https_origin(url)
    if (parsed_url.hostname or "").lower() in {"raw.githubusercontent.com", "github.com"}:
        decoded_path = urllib.parse.unquote(parsed_url.path)
        if ".." in parsed_url.path.split("/") or ".." in decoded_path.split("/") or not decoded_path.startswith(f"/{REPO_SLUG}/"):
            fail("URL обновления указывает вне ожидаемого репозитория.")

    blob = http_get(url, 20 * 1024 * 1024)
    if hashlib.sha256(blob).hexdigest() != expected:
        fail("SHA-256 VPN Manager release НЕ СОВПАЛ.")

    with tempfile.TemporaryDirectory(dir="/opt/vpn-manager/releases") as td:
        tdpath = pathlib.Path(td)
        tarpath = tdpath / "release.tar.gz"
        tarpath.write_bytes(blob)
        unpack = tdpath / "unpack"
        unpack.mkdir()
        actual_version = safe_extract_manager(tarpath, unpack)
        if actual_version != version:
            fail("VERSION внутри manager archive не совпал с manifest.")

        cp = run(
            [sys.executable, str(unpack / "vpnctl.py"), "--self-test"],
            check=False, capture=True
        )
        if cp.returncode != 0:
            fail("Self-test новой версии manager не прошёл.")

        install_manager_release(unpack, version)

    info(f"Файлы VPN Manager {version} получены. Завершаю установку...")
    os.execv(
        "/usr/local/sbin/vpnctl",
        ["/usr/local/sbin/vpnctl", "internal-after-update"]
    )

def manager_rollback() -> None:
    if not PREVIOUS.exists():
        fail("Нет previous manager release.")
    target = pathlib.Path(os.path.realpath(PREVIOUS))
    if target.parent != RELEASES.resolve():
        fail("Предыдущая версия должна находиться в каталоге установленных выпусков.")
    cp = run(
        [sys.executable, str(target / "vpnctl.py"), "--self-test"],
        check=False, capture=True
    )
    if cp.returncode != 0:
        fail("Previous manager не проходит self-test.")
    # Older token clients can only read the original installation layout.
    if uses_legacy_tunnel_layout(target):
        pending = vpn_tunnel.transition_layouts()
        if pending and not vpn_tunnel.move_idle_layout(*pending):
            fail("Для завершения переноса и отката сначала отключите VPN.")
        if vpn_tunnel.LAYOUT == vpn_tunnel.CURRENT:
            if vpn_tunnel.layout_in_use(vpn_tunnel.CURRENT):
                vpn_tunnel.write(ROLLBACK_PENDING, str(target))
                info("Откат сохранён и завершится при обычном отключении VPN.")
                return
            if not vpn_tunnel.move_idle_layout(vpn_tunnel.CURRENT, vpn_tunnel.LEGACY):
                fail("Конфликт локальных файлов служб VPN. Текущая установка сохранена.")
    newlink = pathlib.Path("/opt/vpn-manager/.current.new")
    newlink.unlink(missing_ok=True)
    newlink.symlink_to(target)
    os.replace(newlink, CURRENT)
    pathlib.Path("/usr/local/sbin/vpnctl.new").unlink(missing_ok=True)
    os.symlink(CURRENT / "vpnctl.py", "/usr/local/sbin/vpnctl.new")
    os.replace("/usr/local/sbin/vpnctl.new", "/usr/local/sbin/vpnctl")
    ROLLBACK_PENDING.unlink(missing_ok=True)
    ok("Manager rollback выполнен.")

@contextlib.contextmanager
def operation_guard(args, settings, *, wait_seconds=15, deadline_seconds=600):
    if not operation_requires_lock(args):
        yield
        return
    ensure_runtime(settings)
    # Never unlink a flock file: that would let two operations lock different inodes.
    with open(RUNTIME_DIR / "operation.lock", "a+") as lock:
        until = time.monotonic() + wait_seconds
        announced = False
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not announced:
                    info("Жду завершения другой операции VPN (до 15 с)...")
                    announced = True
                if time.monotonic() >= until:
                    lock.seek(0)
                    owner = lock.read(512).strip()
                    fail("Другая операция VPN ещё выполняется. "
                         f"Владелец: {owner or 'старая версия, PID неизвестен'}. "
                         "Повтори позже. Если старая версия зависла, перезагрузи ноутбук "
                         "и выполни vpn update. Блокировка не удалена.")
                time.sleep(0.1)
        lock.seek(0)
        lock.truncate()
        lock.write(json.dumps({"pid": os.getpid(), "command": args.cmd,
                               "started": int(time.time())}))
        lock.flush()
        def expired(signum, frame):
            fail("Операция VPN превысила лимит 10 минут и прервана. "
                 "Проверь vpn status и повтори команду.")
        old_handler = signal.signal(signal.SIGALRM, expired)
        signal.alarm(deadline_seconds)
        try:
            yield
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old_handler)
            lock.seek(0)
            lock.truncate()
            fcntl.flock(lock, fcntl.LOCK_UN)

import types


VPN_TUNNEL_PY_B64 = (
    'IiIiVG9rZW4gSUtFdjIgY2xpZW50OiBpc29sYXRlZCB0cmFuc3BvcnQgYW5kIGd1YXJkZWQgZnVsbC1kZXZpY2UgRXN0b25p'
    'YSBlZ3Jlc3MuIiIiCmltcG9ydCBjb25jdXJyZW50LmZ1dHVyZXMKaW1wb3J0IGNvbnRleHRsaWIKaW1wb3J0IGVycm5vCmlt'
    'cG9ydCBmY250bAppbXBvcnQgaGFzaGxpYgppbXBvcnQgaHR0cC5jbGllbnQKaW1wb3J0IGlwYWRkcmVzcwppbXBvcnQganNv'
    'bgppbXBvcnQgb3MKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCmltcG9ydCByZQppbXBvcnQgc2VjcmV0cwppbXBvcnQgc2h1'
    'dGlsCmltcG9ydCBzaWduYWwKaW1wb3J0IHNvY2tldAppbXBvcnQgcGxhdGZvcm0KaW1wb3J0IHVybGxpYi5lcnJvcgppbXBv'
    'cnQgdXJsbGliLnBhcnNlCmltcG9ydCB1cmxsaWIucmVxdWVzdAppbXBvcnQgc3NsCmltcG9ydCBzdGF0CmltcG9ydCBzdWJw'
    'cm9jZXNzCmltcG9ydCB0ZW1wZmlsZQppbXBvcnQgdGltZQppbXBvcnQgc3lzCmZyb20gdHlwaW5nIGltcG9ydCBOYW1lZFR1'
    'cGxlCgpjbGFzcyBMYXlvdXQoTmFtZWRUdXBsZSk6CiAgICByb290OiBQYXRoCiAgICBydW50aW1lOiBQYXRoCiAgICBzdGF0'
    'ZTogUGF0aAogICAgdW5pdDogc3RyCiAgICByZWNvdmVyeTogc3RyCiAgICBndWFyZDogc3RyCiAgICBuYW1lc3BhY2U6IHN0'
    'cgogICAgaG9zdDogc3RyCiAgICBwZWVyOiBzdHIKICAgIGhvc3RfdGFibGU6IHN0cgogICAgbmFtZXNwYWNlX3RhYmxlOiBz'
    'dHIKICAgIGd1YXJkX3RhYmxlOiBzdHIKICAgIGNvbW1hbmRfcHJlZml4OiBzdHIKICAgIGlrZTogc3RyCgoKQ1VSUkVOVCA9'
    'IExheW91dChQYXRoKCcvZXRjL3Zwbi1tYW5hZ2VyL3R1bm5lbCcpLCBQYXRoKCcvcnVuL2V2Z2VuaXVtLXZwbicpLAogICAg'
    'ICAgICAgICAgICAgIFBhdGgoJy92YXIvbGliL3Zwbi1tYW5hZ2VyL3R1bm5lbC5qc29uJyksCiAgICAgICAgICAgICAgICAg'
    'J2V2Z2VuaXVtLXZwbi5zZXJ2aWNlJywgJ2V2Z2VuaXVtLXZwbi1yZWNvdmVyeS5zZXJ2aWNlJywgJ2V2Z2VuaXVtLXZwbi1r'
    'aWxsc3dpdGNoLnNlcnZpY2UnLAogICAgICAgICAgICAgICAgICdldm4tdnBuJywgJ2V2bi12cG4taG9zdCcsICdldm4tdnBu'
    'LXBlZXInLCAnZXZnZW5pdW1fdnBuX2hvc3QnLAogICAgICAgICAgICAgICAgICdldmdlbml1bV92cG5fbmFtZXNwYWNlJywg'
    'J2V2Z2VuaXVtX3Zwbl9ndWFyZCcsICdpbnRlcm5hbC12cG4nLCAnZXZnZW5pdW0tdnBuJykKIyBWZXJzaW9ucyB0aHJvdWdo'
    'IDAuNS44IHVzZWQgdGhlIGZvcm1lciBpbmdyZXNzIGhvc3QncyBuYW1lIGZvciBsb2NhbCByZXNvdXJjZXMuCkxFR0FDWSA9'
    'IExheW91dChQYXRoKCcvZXRjL3Zwbi1tYW5hZ2VyL3N0YXJmaXZlLXR1bm5lbCcpLCBQYXRoKCcvcnVuL2V2Z2VuaXVtLXN0'
    'YXJmaXZlLXR1bm5lbCcpLAogICAgICAgICAgICAgICAgUGF0aCgnL3Zhci9saWIvdnBuLW1hbmFnZXIvc3RhcmZpdmUtdHVu'
    'bmVsLmpzb24nKSwKICAgICAgICAgICAgICAgICdldmdlbml1bS1zdGFyZml2ZS10dW5uZWwuc2VydmljZScsICdldmdlbml1'
    'bS1zdGFyZml2ZS10dW5uZWwtcmVjb3Zlci5zZXJ2aWNlJywKICAgICAgICAgICAgICAgICdldmdlbml1bS1zdGFyZml2ZS1m'
    'dWxsLWd1YXJkLnNlcnZpY2UnLCAnZXZuLXN0YXJmaXZlJywgJ2V2bi1zZi1ob3N0JywgJ2V2bi1zZi1wZWVyJywKICAgICAg'
    'ICAgICAgICAgICdldmdlbml1bV9zdGFyZml2ZV9sYWJfaG9zdCcsICdldm5fc3RhcmZpdmVfZ3VhcmQnLCAnZXZuX3N0YXJm'
    'aXZlX2Z1bGwnLCAnaW50ZXJuYWwtc3RhcmZpdmUnLCAnc3RhcmZpdmUnKQpVTklUX0RJUiA9IFBhdGgoJy9ldGMvc3lzdGVt'
    'ZC9zeXN0ZW0nKQpMQVlPVVRfVFJBTlNBQ1RJT04gPSBQYXRoKCcvdmFyL2xpYi92cG4tbWFuYWdlci90dW5uZWwtbGF5b3V0'
    'LXRyYW5zaXRpb24nKQoKCmRlZiB1c2VfbGF5b3V0KGxheW91dCk6CiAgICBnbG9iYWwgTEFZT1VULCBST09ULCBSVU5USU1F'
    'LCBTVEFURSwgVU5JVCwgUkVDT1ZFUllfVU5JVCwgR1VBUkRfVU5JVCwgTlMsIEhPU1QsIFBFRVIsIE5GVCwgTkFNRVNQQUNF'
    'X0dVQVJELCBGVUxMX0dVQVJECiAgICBMQVlPVVQgPSBsYXlvdXQKICAgIFJPT1QsIFJVTlRJTUUsIFNUQVRFID0gbGF5b3V0'
    'LnJvb3QsIGxheW91dC5ydW50aW1lLCBsYXlvdXQuc3RhdGUKICAgIFVOSVQsIFJFQ09WRVJZX1VOSVQsIEdVQVJEX1VOSVQg'
    'PSBsYXlvdXQudW5pdCwgbGF5b3V0LnJlY292ZXJ5LCBsYXlvdXQuZ3VhcmQKICAgIE5TLCBIT1NULCBQRUVSID0gbGF5b3V0'
    'Lm5hbWVzcGFjZSwgbGF5b3V0Lmhvc3QsIGxheW91dC5wZWVyCiAgICBORlQsIE5BTUVTUEFDRV9HVUFSRCwgRlVMTF9HVUFS'
    'RCA9IGxheW91dC5ob3N0X3RhYmxlLCBsYXlvdXQubmFtZXNwYWNlX3RhYmxlLCBsYXlvdXQuZ3VhcmRfdGFibGUKCgp1c2Vf'
    'bGF5b3V0KENVUlJFTlQpCk5FVFdPUksgPSAnMTcyLjI5LjI0Ni4wLzMwJwpDTElFTlQgPSAnMTcyLjI5LjI0Ni4yJwpHQVRF'
    'V0FZID0gJzE3Mi4yOS4yNDYuMScKVEFCTEUgPSA1MTgyNApQUklPUklUWSA9IDc1ClNFUlZFUiA9ICcxOTUuMjA5LjIxMS4x'
    'NjMnCklLRV9QT1JUID0gMjQ1NTAKRU5EUE9JTlRTID0gKFNFUlZFUiwgJzM4LjE4MC4xNjQuNjcnKQpDQU5ESURBVEVTID0g'
    'KAogeydpZCc6J3J1LXVkcCcsJ2FkZHJlc3MnOlNFUlZFUiwnaWRlbnRpdHknOlNFUlZFUiwncG9ydCc6MjQ1NTAsJ3Rscyc6'
    'RmFsc2UsJ2xhYmVsJzonSFNWRFMg4oaSINCt0YHRgtC+0L3QuNGPJ30sCiB7J2lkJzonZWUtdGxzJywnYWRkcmVzcyc6JzM4'
    'LjE4MC4xNjQuNjcnLCdpZGVudGl0eSc6JzM4LjE4MC4xNjQuNjcnLCdwb3J0Jzo0NDMsJ3Rscyc6VHJ1ZSwnbGFiZWwnOifQ'
    'rdGB0YLQvtC90LjRjyDRh9C10YDQtdC3IFRMUyd9LAogeydpZCc6J2VlLWV2Z3QnLCdhZGRyZXNzJzonMzguMTgwLjE2NC42'
    'NycsJ2lkZW50aXR5JzonMzguMTgwLjE2NC42NycsJ3BvcnQnOjQ0MywndGxzJzpGYWxzZSwnZXZndCc6VHJ1ZSwnbGFiZWwn'
    'OifQrdGB0YLQvtC90LjRjyDRh9C10YDQtdC3IEV2Z2VuaXVtVHVubmVsJ30sCiB7J2lkJzonZWUtZXZndC1ydScsJ2FkZHJl'
    'c3MnOiczOC4xODAuMTY0LjY3JywnaWRlbnRpdHknOiczOC4xODAuMTY0LjY3JywncG9ydCc6NDQzLCd0bHMnOkZhbHNlLCdl'
    'dmd0JzpUcnVlLCd0cmFuc3BvcnRfYWRkcmVzcyc6U0VSVkVSLCd0cmFuc3BvcnRfcG9ydCc6MjQ1NzksJ2xhYmVsJzonRXZn'
    'ZW5pdW1UdW5uZWwgwrcgSFNWRFMg4oaSINCt0YHRgtC+0L3QuNGPJ30sCikKQUNUSVZFID0gQ0FORElEQVRFU1swXQpyYW5r'
    'X2FwaSA9IE5vbmUKc3VwcG9ydF9hcGkgPSBOb25lCnRsc19hcGkgPSBOb25lClRMU19QUk9DRVNTID0gTm9uZQojIEtlcHQg'
    'b25seSBmb3IgcmVtb3Zpbmcgcm91dGVzIGluc3RhbGxlZCBieSBwcmUtbWlncmF0aW9uIHZlcnNpb25zLgpMRUdBQ1lfRU5E'
    'UE9JTlRTID0gKCcxMDkuMTk0LjY3LjE1OScsICcxOTIuMTY4LjAuMTYzJykKSEVBTFRIID0gJzEwLjc3LjAuMScKUkVRSUQg'
    'PSAxNzcKVE9LRU5fUEFUVEVSTiA9IHInRVZOMS1bQS1aYS16MC05Xy1dezQzfScKU1RPUCA9IEZhbHNlCkROU19QUk9DRVNT'
    'ID0gTm9uZQpwb2xpY3kgPSBOb25lClBJTk5FRF9DQSA9ICctLS0tLUJFR0lOIENFUlRJRklDQVRFLS0tLS1cbk1JSUVPREND'
    'QXFDZ0F3SUJBZ0lVYmtKKzhTYXFBZ3dZMVJEQWpaUlRqY3FROWVNd0RRWUpLb1pJaHZjTkFRRUxcbkJRQXdJakVnTUI0R0Ex'
    'VUVBd3dYUlhablpXNXBkVzBnY0hKcGRtRjBaU0JXVUU0Z1EwRXdIaGNOTWpZeE1EQTNcbk1Ua3hNelF4V2hjTk16WXhNREEw'
    'TVRreE16UXhXakFpTVNBd0hnWURWUVFEREJkRmRtZGxibWwxYlNCd2NtbDJcbllYUmxJRlpRVGlCRFFUQ0NBYUl3RFFZSktv'
    'WklodmNOQVFFQkJRQURnZ0dQQURDQ0FZb0NnZ0dCQU9aK252aUVcbjJPckY3UGR0a2svWElhRlZJdkpsdkMxMVZaZjlybGpD'
    'Qkl2QnlrYnNyQXJHcnlRSEdudXVYTE5hYVM4TnRMeFlcbk5lU0JESzZNZGdZSkFlanNQNHdJVHViM25NalNHMnVtSUlWVTZt'
    'RStHRG96R1BsTk1OSitiaGtLYVZoYVBqRkVcbnlZTFlyZFBlNVZBNHcrNXAwTlpPRDZDQkhEM3RFWFdCTlJJZVZTV2J0TUlU'
    'c09FUzFQZS9hQUw3djNvTklWa1ZcbjhuRHc5ajcrd0cyeTVkaGJwN0tVSkhickRCMDI0cjdjWXJRM2F4WUY2Z3lram16dHBL'
    'WHNia3hRdjI3QnZoU0JcbmUwRWt0Si9qQ1M2UjlJSW1ZZ0lRckNyYVdabVZTY25HRi9BcTRUTncxSDRPekZDa1IrN0pVbFlu'
    'U1lVdk1SaTFcbkx6S2VrVUMrMi8wV0ZtaG5Db0R0ZGpjb1lieHBMcEtEZWxHaVMzUnNOQ3Z4bnNsTWFQejVoQ2NGNjRZN1Jp'
    'alhcbmo2RHVDWXBGWVdscjEzQjIwcUFuUm9VYXMrQWpYN1BYQ2tSNHhPaEgra1c4L0htRkhpSGtvaFdFMHdsbElTQlhcblZC'
    'bzdLQk9aZDhTVmV3eWJkMnJCNHNvWG91VHRqWHMvalRnZStIV3hRREdQUDF1bWZ6OGNGTFIvdVFJREFRQUJcbm8yWXdaREFk'
    'QmdOVkhRNEVGZ1FVb1FmVGlmNzd4V3QwNmhhWGgzaGE4OTBxa1Q4d0h3WURWUjBqQkJnd0ZvQVVcbm9RZlRpZjc3eFd0MDZo'
    'YVhoM2hhODkwcWtUOHdFZ1lEVlIwVEFRSC9CQWd3QmdFQi93SUJBREFPQmdOVkhROEJcbkFmOEVCQU1DQVFZd0RRWUpLb1pJ'
    'aHZjTkFRRUxCUUFEZ2dHQkFJN0dLbm1mSmp1TDFRdnlSdGx3K0hyNkFZL1pcbk94ZER2RUNlZm9GTDdRNDFWWmErTDdESTg3'
    'a01MWUh5Z1JIdXNoNjZvVXY4NzhUV010YXNuYnQvOHdZZzZqcndcbkF5Z3BnL0YzVkQyNHlUcm5KN09DZHlHaWI2TEd1dXN1'
    'VFA0clVHc2NjV2N6blFYWUZrelJWejFWZVlNWlVOK1BcbnRBVmlObDRFUlMxZmgrY0d6VDRPcVhRa0pEa1JlcUgvSENURThr'
    'VVFVVWdYYVNYcGhLakdhOHBSMkhWZUZ1a1hcbiswcHAxaVIrNmRpNGFDS2Fwa2FUaVZSM3I2MnRSQlV3YnhvRllSeXhOWHlu'
    'VEs5RWhuTTI1V0Vwbi9xdTBsc0Rcbm9YckZWbWowQVFmQVVIUk4vMnJQTC8vdzZSUEVwSGdVY3J0N3p1U2dvWEpaaDBEVDMw'
    'VkVJSzlOTmJ1S1NGZDlcbklpV3ZyeGJWUVM2bVFndEVaTjRMYzJIbTFwdlkrV3JJK0gwM3U4MDQyK2NwTElzQ254UG05V3Zp'
    'N2RNWHhxb2Jcbm8yL2FMMnhERzVHLzhXVlIvVzVFQWZ2S2R4ZHJrM0g2MDJvY2NvdjcrSmcxdm94aTAwSWJkTUV4b014ZDVh'
    'ZWhcbmZYUmlKaFRFRm91SXBtRVNDRjR2Vk1sV0ZyM21xbFEzR0tTUFZBPT1cbi0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS1c'
    'bicKCgpGVUxMX0hPU1QgPSAnZXZuLWZ1bGwtaG9zdCcKRlVMTF9QRUVSID0gJ2V2bi1mdWxsLXBlZXInCkZVTExfTkVUID0g'
    'JzE3Mi4yOS4yNDcuMC8zMCcKRlVMTF9UQUJMRSA9ICc1MTgyOCcKQURNSU5fVEFCTEUgPSAnNTE4MjknCmRlZiBmdWxsX3N0'
    'YXRlKCk6CiAgICByZXR1cm4gUk9PVC8nZnVsbC1uZXR3b3JrLmpzb24nCgoKZGVmIGNoYXJvbl9iaW5hcnkoKToKICAgIGNh'
    'bmRpZGF0ZXMgPSAoJy91c3Ivc2Jpbi9jaGFyb24tc3lzdGVtZCcsICcvdXNyL2Jpbi9jaGFyb24tc3lzdGVtZCcsCiAgICAg'
    'ICAgICAgICAgICAgICcvdXNyL2xpYi9pcHNlYy9jaGFyb24tc3lzdGVtZCcsICcvdXNyL2xpYmV4ZWMvaXBzZWMvY2hhcm9u'
    'LXN5c3RlbWQnLAogICAgICAgICAgICAgICAgICAnL3Vzci9saWIvc3Ryb25nc3dhbi9jaGFyb24tc3lzdGVtZCcsICcvdXNy'
    'L2xpYmV4ZWMvc3Ryb25nc3dhbi9jaGFyb24tc3lzdGVtZCcpCiAgICByZXR1cm4gbmV4dCgocCBmb3IgcCBpbiBjYW5kaWRh'
    'dGVzIGlmIFBhdGgocCkuaXNfZmlsZSgpKSwgTm9uZSkKCgpFVkdUX1ZFUlNJT04gPSAnMC4zLjAnCkVWR1RfQVNTRVRTID0g'
    'ewogJ3g4Nl82NCc6ICgnYW1kNjQnLCdmZGNjOTRkNjVlYTZjM2RhNzY4ZjY2NjYwMDIxNzgzZGFhNDVjMzY1NmNjOTQ2YmFm'
    'ZDUxMTFhODZiYjI4NWE2JyksCiAnYWFyY2g2NCc6ICgnYXJtNjQnLCc0MzMzYzFhNzRiYWRhYjYzODdlOGE1YmJmMmYxZTJm'
    'NGY0MDlkYTIwMzdlOTRiMzJlODQ2NmI3MDA2ODhjMDJkJyksCiAncmlzY3Y2NCc6ICgncmlzY3Y2NCcsJ2ZjMGMxNGMwZmI0'
    'YmQwYWVjMjJkNzcxYmFkMjEzMWY3YTVkZjA1OWQ2ZjdmYjUzN2M0NjVmMWYyYWUyNWEyMWYnKSwKfQoKX09GRklDSUFMX0FS'
    'Q0hfUkVQT1MgPSBmcm96ZW5zZXQoewogICAgJ2NvcmUnLCdleHRyYScsJ211bHRpbGliJywnY29tbXVuaXR5JywKICAgICdj'
    'b3JlLXRlc3RpbmcnLCdleHRyYS10ZXN0aW5nJywnbXVsdGlsaWItdGVzdGluZycsJ2NvbW11bml0eS10ZXN0aW5nJywKICAg'
    'ICdjb3JlLXN0YWdpbmcnLCdleHRyYS1zdGFnaW5nJywnbXVsdGlsaWItc3RhZ2luZycsJ3Rlc3RpbmcnLCdzdGFnaW5nJywn'
    'YWxhcm0nLAp9KQoKCmRlZiBlbnN1cmVfZXZndF9iaW5hcnkoKToKICAgIGFzc2V0PUVWR1RfQVNTRVRTLmdldChwbGF0Zm9y'
    'bS5tYWNoaW5lKCkpCiAgICBpZiBhc3NldCBpcyBOb25lOnJhaXNlIFJ1bnRpbWVFcnJvcignZXZndF9hcmNoX3Vuc3VwcG9y'
    'dGVkJykKICAgIGFyY2gsZGlnZXN0PWFzc2V0CiAgICBwYXRoPVJPT1QvKCdldmdlbml1bS10dW5uZWwtJytFVkdUX1ZFUlNJ'
    'T04pCiAgICBpZiBwYXRoLmlzX3N5bWxpbmsoKTpyYWlzZSBSdW50aW1lRXJyb3IoJ2V2Z3RfYmluYXJ5X3N5bWxpbmsnKQog'
    'ICAgaWYgcGF0aC5pc19maWxlKCkgYW5kIGhhc2hsaWIuc2hhMjU2KHBhdGgucmVhZF9ieXRlcygpKS5oZXhkaWdlc3QoKT09'
    'ZGlnZXN0OgogICAgICAgIHBhdGguY2htb2QoMG83MDApO3JldHVybiBwYXRoCiAgICBST09ULm1rZGlyKG1vZGU9MG83MDAs'
    'cGFyZW50cz1UcnVlLGV4aXN0X29rPVRydWUpCiAgICB1cmw9J2h0dHBzOi8vZ2l0aHViLmNvbS92ZWxpa2lpZXZnZW5pdXN1'
    'bHRpbWF0ZS9Fdmdlbml1bV9OZXR3b3JrX0xpbnV4L3JlbGVhc2VzL2Rvd25sb2FkL2V2Z2VuaXVtLXR1bm5lbC12JytFVkdU'
    'X1ZFUlNJT04rJy9ldmdlbml1bS10dW5uZWwtbGludXgtJythcmNoCiAgICBwYXJzZWQ9dXJsbGliLnBhcnNlLnVybHNwbGl0'
    'KHVybCkKICAgIGlmIHBhcnNlZC5zY2hlbWUhPSdodHRwcycgb3IgKHBhcnNlZC5ob3N0bmFtZSBvciAnJykubG93ZXIoKSBu'
    'b3QgaW4geydnaXRodWIuY29tJywnb2JqZWN0cy5naXRodWJ1c2VyY29udGVudC5jb20nLCdyZWxlYXNlLWFzc2V0cy5naXRo'
    'dWJ1c2VyY29udGVudC5jb20nfToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2V2Z3RfYmluYXJ5X3VudHJ1c3RlZF9v'
    'cmlnaW4nKQogICAgYmxvYj1Ob25lCiAgICBsYXN0X2Vycm9yPU5vbmUKICAgIGZvciBhdHRlbXB0IGluIHJhbmdlKDEsNSk6'
    'CiAgICAgICAgaWYgU1RPUDpyYWlzZSBSdW50aW1lRXJyb3IoJ2NhbmNlbGxlZCcpCiAgICAgICAgdHJ5OgogICAgICAgICAg'
    'ICB3aXRoIHVybGxpYi5yZXF1ZXN0LnVybG9wZW4odXJsLHRpbWVvdXQ9MzApIGFzIHJlc3BvbnNlOgogICAgICAgICAgICAg'
    'ICAgYmxvYj1yZXNwb25zZS5yZWFkKDE2KjEwMjQqMTAyNCsxKQogICAgICAgICAgICBicmVhawogICAgICAgIGV4Y2VwdCB1'
    'cmxsaWIuZXJyb3IuSFRUUEVycm9yIGFzIGV4YzoKICAgICAgICAgICAgbGFzdF9lcnJvcj1leGMKICAgICAgICAgICAgaWYg'
    'aW50KGV4Yy5jb2RlKSBub3QgaW4gezQwOCw0MjUsNDI5LDUwMCw1MDIsNTAzLDUwNH0gb3IgYXR0ZW1wdD49NDoKICAgICAg'
    'ICAgICAgICAgIHJhaXNlCiAgICAgICAgZXhjZXB0IHVybGxpYi5lcnJvci5VUkxFcnJvciBhcyBleGM6CiAgICAgICAgICAg'
    'IGlmIGlzaW5zdGFuY2UoZ2V0YXR0cihleGMsJ3JlYXNvbicsTm9uZSksc3NsLlNTTENlcnRWZXJpZmljYXRpb25FcnJvcikg'
    'b3IgYXR0ZW1wdD49NDoKICAgICAgICAgICAgICAgIHJhaXNlCiAgICAgICAgICAgIGxhc3RfZXJyb3I9ZXhjCiAgICAgICAg'
    'ZXhjZXB0IChUaW1lb3V0RXJyb3Isc29ja2V0LnRpbWVvdXQsQ29ubmVjdGlvblJlc2V0RXJyb3IsQnJva2VuUGlwZUVycm9y'
    'LE9TRXJyb3IpIGFzIGV4YzoKICAgICAgICAgICAgbGFzdF9lcnJvcj1leGMKICAgICAgICAgICAgaWYgYXR0ZW1wdD49NDoK'
    'ICAgICAgICAgICAgICAgIHJhaXNlCiAgICAgICAgZGVsYXk9bWluKDQsYXR0ZW1wdCkKICAgICAgICBmb3IgXyBpbiByYW5n'
    'ZShkZWxheSoxMCk6CiAgICAgICAgICAgIGlmIFNUT1A6cmFpc2UgUnVudGltZUVycm9yKCdjYW5jZWxsZWQnKQogICAgICAg'
    'ICAgICB0aW1lLnNsZWVwKC4xKQogICAgaWYgYmxvYiBpcyBOb25lOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZXZn'
    'dF9iaW5hcnlfZG93bmxvYWRfZmFpbGVkJykgZnJvbSBsYXN0X2Vycm9yCiAgICBpZiBsZW4oYmxvYik+MTYqMTAyNCoxMDI0'
    'IG9yIGhhc2hsaWIuc2hhMjU2KGJsb2IpLmhleGRpZ2VzdCgpIT1kaWdlc3Q6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9y'
    'KCdldmd0X2JpbmFyeV9jaGVja3N1bV9mYWlsZWQnKQogICAgdG1wPXBhdGgud2l0aF9uYW1lKHBhdGgubmFtZSsnLm5ldycp'
    'CiAgICBmZD1vcy5vcGVuKHRtcCxvcy5PX1dST05MWXxvcy5PX0NSRUFUfG9zLk9fVFJVTkN8b3MuT19OT0ZPTExPVywwbzcw'
    'MCkKICAgIHRyeToKICAgICAgICB3aXRoIG9zLmZkb3BlbihmZCwnd2InKSBhcyBvdXRwdXQ6b3V0cHV0LndyaXRlKGJsb2Ip'
    'O291dHB1dC5mbHVzaCgpO29zLmZzeW5jKG91dHB1dC5maWxlbm8oKSkKICAgICAgICBvcy5jaG1vZCh0bXAsMG83MDApO29z'
    'LnJlcGxhY2UodG1wLHBhdGgpCiAgICBmaW5hbGx5OnRtcC51bmxpbmsobWlzc2luZ19vaz1UcnVlKQogICAgcmV0dXJuIHBh'
    'dGgKCgpAY29udGV4dGxpYi5jb250ZXh0bWFuYWdlcgpkZWYgYXJjaF9wYWNtYW5fYXJncyhwYWNrYWdlcyk6CiAgICBiYXNl'
    'PVsncGFjbWFuJywnLVMnLCctLW5lZWRlZCcsJy0tbm9jb25maXJtJywqcGFja2FnZXNdCiAgICBpZiBub3Qgc2h1dGlsLndo'
    'aWNoKCdwYWNtYW4tY29uZicpIG9yIG5vdCBQYXRoKCcvdmFyL2xpYi9wYWNtYW4vc3luYycpLmlzX2RpcigpOgogICAgICAg'
    'IHlpZWxkIGJhc2UKICAgICAgICByZXR1cm4KICAgIHJlc29sdmVkPXN1YnByb2Nlc3MucnVuKFsncGFjbWFuLWNvbmYnXSx0'
    'ZXh0PVRydWUsY2FwdHVyZV9vdXRwdXQ9VHJ1ZSxjaGVjaz1GYWxzZSkKICAgIGRiX2NwPXN1YnByb2Nlc3MucnVuKFsncGFj'
    'bWFuLWNvbmYnLCdEQlBhdGgnXSx0ZXh0PVRydWUsY2FwdHVyZV9vdXRwdXQ9VHJ1ZSxjaGVjaz1GYWxzZSkKICAgIGRiX3Bh'
    'dGg9ZGJfY3Auc3Rkb3V0LnN0cmlwKCkKICAgIGlmIHJlc29sdmVkLnJldHVybmNvZGUhPTAgb3IgZGJfY3AucmV0dXJuY29k'
    'ZSE9MCBvciBub3QgZGJfcGF0aC5zdGFydHN3aXRoKCcvJykgb3Igbm90IFBhdGgoZGJfcGF0aCkuaXNfZGlyKCk6CiAgICAg'
    'ICAgeWllbGQgYmFzZQogICAgICAgIHJldHVybgogICAgZmlsdGVyZWRfbGluZXM9W10KICAgIGtlZXBfc2VjdGlvbj1UcnVl'
    'CiAgICBza2lwcGVkX2FueT1GYWxzZQogICAgZm9yIGxpbmUgaW4gcmVzb2x2ZWQuc3Rkb3V0LnNwbGl0bGluZXMoKToKICAg'
    'ICAgICBtPXJlLmZ1bGxtYXRjaChyJ1xbKFteXV0rKVxdJyxsaW5lLnN0cmlwKCkpCiAgICAgICAgaWYgbToKICAgICAgICAg'
    'ICAgcmVwbz1tLmdyb3VwKDEpCiAgICAgICAgICAgIGtlZXBfc2VjdGlvbj1UcnVlCiAgICAgICAgICAgIGlmIHJlcG8hPSdv'
    'cHRpb25zJyBhbmQgbm90IChQYXRoKGRiX3BhdGgpLydzeW5jJy8ocmVwbysnLmRiJykpLmlzX2ZpbGUoKToKICAgICAgICAg'
    'ICAgICAgIGlmIHJlcG8gaW4gX09GRklDSUFMX0FSQ0hfUkVQT1M6CiAgICAgICAgICAgICAgICAgICAgcmFpc2UgUnVudGlt'
    'ZUVycm9yKGYn0J3QtdGCINCx0LDQt9GLINC+0YTQuNGG0LjQsNC70YzQvdC+0LPQviDRgNC10L/QvtC30LjRgtC+0YDQuNGP'
    'IHtyZXBvfS4g0JLRi9C/0L7Qu9C90LjRgtC1IHN1ZG8gcGFjbWFuIC1TeXUuJykKICAgICAgICAgICAgICAgIGtlZXBfc2Vj'
    'dGlvbj1GYWxzZQogICAgICAgICAgICAgICAgc2tpcHBlZF9hbnk9VHJ1ZQogICAgICAgIGlmIGtlZXBfc2VjdGlvbjoKICAg'
    'ICAgICAgICAgZmlsdGVyZWRfbGluZXMuYXBwZW5kKGxpbmUpCiAgICBpZiBub3Qgc2tpcHBlZF9hbnk6CiAgICAgICAgeWll'
    'bGQgYmFzZQogICAgICAgIHJldHVybgogICAgd2l0aCB0ZW1wZmlsZS5UZW1wb3JhcnlEaXJlY3RvcnkocHJlZml4PSdldmct'
    'cGFjbWFuLScpIGFzIHRkOgogICAgICAgIGNvbmY9UGF0aCh0ZCkvJ3BhY21hbi5jb25mJwogICAgICAgIGNvbmYud3JpdGVf'
    'dGV4dCgnXG4nLmpvaW4oZmlsdGVyZWRfbGluZXMpKydcbicpCiAgICAgICAgeWllbGQgWydwYWNtYW4nLCctLWNvbmZpZycs'
    'c3RyKGNvbmYpLCctUycsJy0tbmVlZGVkJywnLS1ub2NvbmZpcm0nLCpwYWNrYWdlc10KCgpkZWYgZW5zdXJlX2RlcGVuZGVu'
    'Y2llcygpOgogICAgaWYgY2hhcm9uX2JpbmFyeSgpIGFuZCBhbGwoc2h1dGlsLndoaWNoKHApIGZvciBwIGluICgnc3dhbmN0'
    'bCcsJ2lwJywnbmZ0JywnY3VybCcsJ29wZW5zc2wnLCdjb25udHJhY2snKSk6CiAgICAgICAgZW5zdXJlX2V2Z3RfYmluYXJ5'
    'KCkKICAgICAgICByZXR1cm4KICAgIHN0YWdlKCdkZXBlbmRlbmNpZXMnLCAn0KPRgdGC0LDQvdCw0LLQu9C40LLQsNGOINC9'
    '0LXQvtCx0YXQvtC00LjQvNGL0LUg0YHQuNGB0YLQtdC80L3Ri9C1INC60L7QvNC/0L7QvdC10L3RgtGLIFZQTi4nLCAzLCBh'
    'Y3RpdmU9RmFsc2UpCiAgICBpZiBzaHV0aWwud2hpY2goJ3BhY21hbicpOgogICAgICAgIHBrZ3M9WydzdHJvbmdzd2FuJywn'
    'aXByb3V0ZTInLCduZnRhYmxlcycsJ2N1cmwnLCdvcGVuc3NsJywnY2EtY2VydGlmaWNhdGVzJywnY29ubnRyYWNrLXRvb2xz'
    'J10KICAgICAgICB3aXRoIGFyY2hfcGFjbWFuX2FyZ3MocGtncykgYXMgYXJnczoKICAgICAgICAgICAgY29tbWFuZChhcmdz'
    'LCB0aW1lb3V0PTMwMCkKICAgIGVsaWYgc2h1dGlsLndoaWNoKCdkbmYnKToKICAgICAgICBhcmdzID0gWydkbmYnLCdpbnN0'
    'YWxsJywnLXknLCctLXNldG9wdD1pbnN0YWxsX3dlYWtfZGVwcz1GYWxzZScsJ3N0cm9uZ3N3YW4nLCdpcHJvdXRlJywnbmZ0'
    'YWJsZXMnLCdjdXJsJywnb3BlbnNzbCcsJ2NhLWNlcnRpZmljYXRlcycsJ2Nvbm50cmFjay10b29scyddCiAgICAgICAgY29t'
    'bWFuZChhcmdzLCB0aW1lb3V0PTMwMCkKICAgIGVsaWYgc2h1dGlsLndoaWNoKCdhcHQtZ2V0Jyk6CiAgICAgICAgY29tbWFu'
    'ZChbJ2FwdC1nZXQnLCd1cGRhdGUnXSx0aW1lb3V0PTMwMCkKICAgICAgICBhcmdzID0gWydhcHQtZ2V0JywnaW5zdGFsbCcs'
    'Jy15JywnLS1uby1pbnN0YWxsLXJlY29tbWVuZHMnLCdjaGFyb24tc3lzdGVtZCcsJ3N0cm9uZ3N3YW4tc3dhbmN0bCcsJ2xp'
    'YnN0cm9uZ3N3YW4tc3RhbmRhcmQtcGx1Z2lucycsJ2xpYmNoYXJvbi1leHRyYS1wbHVnaW5zJywnaXByb3V0ZTInLCduZnRh'
    'YmxlcycsJ2N1cmwnLCdvcGVuc3NsJywnY2EtY2VydGlmaWNhdGVzJywnY29ubnRyYWNrJ10KICAgICAgICBjb21tYW5kKGFy'
    'Z3MsIHRpbWVvdXQ9MzAwKQogICAgZWxzZToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9CQ0LLRgtC+0LzQsNGC0LjR'
    'h9C10YHQutCw0Y8g0YPRgdGC0LDQvdC+0LLQutCwINC60LvQuNC10L3RgtCwINC/0L7QtNC00LXRgNC20LjQstCw0LXRgiBB'
    'cmNoLCBGZWRvcmEg0LggRGViaWFuL1VidW50dS4nKQogICAgaWYgbm90IGNoYXJvbl9iaW5hcnkoKSBvciBub3QgYWxsKHNo'
    'dXRpbC53aGljaChwKSBmb3IgcCBpbiAoJ3N3YW5jdGwnLCdjb25udHJhY2snKSk6CiAgICAgICAgcmFpc2UgUnVudGltZUVy'
    'cm9yKCfQn9Cw0LrQtdGCIHN0cm9uZ1N3YW4g0L3QtSDQv9GA0LXQtNC+0YHRgtCw0LLQuNC7INC90LXQvtCx0YXQvtC00LjQ'
    'vNGL0LUg0L/RgNC+0LPRgNCw0LzQvNGLLicpCiAgICBlbnN1cmVfZXZndF9iaW5hcnkoKQoKCmRlZiBjbGVhcl9kbnNfbWFw'
    'cGluZ3MocHJldmlvdXNfdnBuPUZhbHNlKToKICAgICIiIkZvcmdldCBvbmx5IHRoaXMgbWFuYWdlcidzIG9ic29sZXRlIERO'
    'UyBOQVQsIG5ldmVyIGZsdXNoIGFsbCBjb25uZWN0aW9ucy4KCiAgICBSZW1vdmluZyBhbiBuZnQgTkFUIGNoYWluIGRvZXMg'
    'bm90IHJlbW92ZSBleGlzdGluZyBjb25udHJhY2sgdHJhbnNsYXRpb25zLgogICAgQSBydW5uaW5nIHJlc29sdmVyIGNhbiBy'
    'ZXVzZSBpdHMgVURQIHNvY2tldCBpbmRlZmluaXRlbHkgYWZ0ZXIgYSBWUE4gc3dpdGNoLgogICAgIiIiCiAgICBmaWx0ZXJz'
    'ID0gKFsnLS1yZXBseS1wb3J0LXNyYycsJzE4NTUzJ10gaWYgcHJldmlvdXNfdnBuIGVsc2UKICAgICAgICAgICAgICAgWyct'
    'LXJlcGx5LXBvcnQtc3JjJywnNTMnLCctLWRzdC1uYXQnLCcxLjEuMS4xJ10pCiAgICBmb3IgcHJvdG9jb2wgaW4gKCd1ZHAn'
    'LCd0Y3AnKToKICAgICAgICByZXN1bHQgPSBjb21tYW5kKFsnY29ubnRyYWNrJywnLUQnLCctZicsJ2lwdjQnLCctcCcscHJv'
    'dG9jb2wsCiAgICAgICAgICAgICAgICAgICAgICAgICAgJy0tZHBvcnQnLCc1MycsKmZpbHRlcnNdLCBjaGVjaz1GYWxzZSwK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIGVudj17Kipvcy5lbnZpcm9uLCdMQ19BTEwnOidDJ30pCiAgICAgICAgZW1wdHkg'
    'PSByZXN1bHQucmV0dXJuY29kZSA9PSAxIGFuZCAnMCBmbG93IGVudHJpZXMgaGF2ZSBiZWVuIGRlbGV0ZWQnIGluIHJlc3Vs'
    'dC5zdGRlcnIKICAgICAgICBpZiByZXN1bHQucmV0dXJuY29kZSAhPSAwIGFuZCBub3QgZW1wdHk6CiAgICAgICAgICAgIHJh'
    'aXNlIFJ1bnRpbWVFcnJvcignZG5zX3RyYW5zaXRpb25fY2xlYW51cF9mYWlsZWQnKQoKCmRlZiBmdWxsX2d1YXJkX2FjdGl2'
    'ZSgpOgogICAgcmV0dXJuIGNvbW1hbmQoWyduZnQnLCdsaXN0JywndGFibGUnLCdpbmV0JyxGVUxMX0dVQVJEXSxjaGVjaz1G'
    'YWxzZSkucmV0dXJuY29kZSA9PSAwCgoKZGVmIGZ1bGxfZmlyZXdhbGwoKToKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZToK'
    'ICAgICAgICBzZXR0aW5ncz1wb2xpY3kuYXBpLmxvYWRfc2V0dGluZ3MoKQogICAgICAgIHJldHVybiBwb2xpY3kuZmlyZXdh'
    'bGwocG9saWN5LmxvYWQoKSxwb2xpY3kubG9jYWxfbmV0d29ya3MocGh5c2ljYWxfcm91dGUoKSksaW50KHNldHRpbmdzWyJ4'
    'cmF5X3VpZCJdKSkKICAgICMgTWluaW1hbCBndWFyZCB1c2VkIGJ5IGlzb2xhdGVkIHByb3RvY29sIHRlc3RzLgogICAgIyBL'
    'ZWVwIGxvY2FsIHN0dWIgRE5TIG9uIGxvb3BiYWNrLiBETkFUIG9mIDEyNy84IG9udG8gYSB2ZXRoIGZhaWxzIExpbnV4J3MK'
    'ICAgICMgbG9vcGJhY2sgcm91dGUgY2hlY2tzOyB1cHN0cmVhbSByZXNvbHZlciB0cmFmZmljIHN0aWxsIG9iZXlzIHRoZSBm'
    'dWxsIGd1YXJkLgogICAgcmV0dXJuIGYnJyd0YWJsZSBpbmV0IHtGVUxMX0dVQVJEfSB7ewogY2hhaW4gZG5zIHt7IHR5cGUg'
    'bmF0IGhvb2sgb3V0cHV0IHByaW9yaXR5IC0xMDE7IHBvbGljeSBhY2NlcHQ7CiAgaXAgZGFkZHIgMTI3LjAuMC4wLzggcmV0'
    'dXJuCiAgaXAgZGFkZHIge3sgMS4xLjEuMSwgOS45LjkuOSB9fSByZXR1cm4KICBtZXRhIG5mcHJvdG8gaXB2NCBtZXRhIGw0'
    'cHJvdG8ge3sgdGNwLCB1ZHAgfX0gdGggZHBvcnQgNTMgZG5hdCBpcCB0byAxLjEuMS4xCiB9fQogY2hhaW4gc291cmNlIHt7'
    'IHR5cGUgbmF0IGhvb2sgcG9zdHJvdXRpbmcgcHJpb3JpdHkgc3JjbmF0OyBwb2xpY3kgYWNjZXB0OwogIG1ldGEgbmZwcm90'
    'byBpcHY0IG9pZm5hbWUgIntGVUxMX0hPU1R9IiBzbmF0IGlwIHRvIDE3Mi4yOS4yNDcuMQogfX0KIGNoYWluIG91dHB1dCB7'
    'eyB0eXBlIGZpbHRlciBob29rIG91dHB1dCBwcmlvcml0eSAtMzA7IHBvbGljeSBkcm9wOwogIG9pZm5hbWUgImxvIiBhY2Nl'
    'cHQKICBtZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1lICJ7RlVMTF9IT1NUfSIgYWNjZXB0CiAgaXAgZGFkZHIgMjU1LjI1NS4y'
    'NTUuMjU1IHVkcCBzcG9ydCA2OCB1ZHAgZHBvcnQgNjcgYWNjZXB0CiB9fQogY2hhaW4gZm9yd2FyZCB7eyB0eXBlIGZpbHRl'
    'ciBob29rIGZvcndhcmQgcHJpb3JpdHkgLTMwOyBwb2xpY3kgZHJvcDsKICBpaWZuYW1lICJ7SE9TVH0iIGlwIHNhZGRyIHtD'
    'TElFTlR9IGlwIGRhZGRyIHt7IHtTRVJWRVJ9IH19IHVkcCBkcG9ydCB7SUtFX1BPUlR9IGFjY2VwdAogIGlpZm5hbWUgIntI'
    'T1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzguMTgwLjE2NC42NyB1ZHAgZHBvcnQgNDQzIGFjY2VwdAogIGlp'
    'Zm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzguMTgwLjE2NC42NyB0Y3AgZHBvcnQge3sgMjQ1'
    'NzEsIDI0NTc4IH19IGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMTk1LjIw'
    'OS4yMTEuMTYzIHRjcCBkcG9ydCAyNDU3OSBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0iIGlwIHNhZGRyIHtDTElFTlR9IGlw'
    'IGRhZGRyIHt7IHtTRVJWRVJ9IH19IHRjcCBkcG9ydCA4NDQzIGFjY2VwdAogIG9pZm5hbWUgIntIT1NUfSIgaXAgZGFkZHIg'
    'e0NMSUVOVH0gY3Qgc3RhdGUgZXN0YWJsaXNoZWQscmVsYXRlZCBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1l'
    'ICJ7RlVMTF9IT1NUfSIgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgaWlmbmFtZSAie0ZVTExfSE9TVH0iIGN0IHN0YXRl'
    'IGVzdGFibGlzaGVkLHJlbGF0ZWQgYWNjZXB0CiB9fQp9fScnJwoKCgpkZWYgcmVmcmVzaF9yZXRhaW5lZF9ndWFyZCgpOgog'
    'ICAgIiIiTW92ZSBvbmx5IHRoZSBWUE4gdHJhbnNwb3J0IGV4Y2VwdGlvbiB3aGVuIGFuIGluZ3Jlc3MgZW5kcG9pbnQgY2hh'
    'bmdlcy4iIiIKICAgIGlmIG5vdCBmdWxsX2d1YXJkX2FjdGl2ZSgpOgogICAgICAgIHJldHVybgogICAgcnVsZXMgPSBmdWxs'
    'X2ZpcmV3YWxsKCkKICAgIHJlcGxhY2VtZW50ID0gJ2RlbGV0ZSB0YWJsZSBpbmV0ICcrRlVMTF9HVUFSRCsnXG4nK3J1bGVz'
    'CiAgICBjb21tYW5kKFsnbmZ0JywnLWMnLCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQogICAgIyBQZXJzaXN0IHRoZSBj'
    'bG9zZWQgZ3VhcmQgYmVmb3JlIGNoYW5naW5nIHRoZSBhY3RpdmUgZXhjZXB0aW9uOyBhIGNyYXNoIHN0YXlzIGNsb3NlZC4K'
    'ICAgIHdyaXRlKFJPT1QvJ2Z1bGwtZ3VhcmQubmZ0JyxydWxlcykKICAgIGNvbW1hbmQoWyduZnQnLCctZicsJy0nXSxkYXRh'
    'PXJlcGxhY2VtZW50KQoKCmRlZiB2aXJ0dWFsX2lwKCk6CiAgICBkYXRhID0ganNvbi5sb2FkcyhpbnNpZGUoWydpcCcsJy1q'
    'JywnLTQnLCdhZGRyJ10pLnN0ZG91dCkKICAgIGlwcyA9IFthWydsb2NhbCddIGZvciBsaW5rIGluIGRhdGEgZm9yIGEgaW4g'
    'bGluay5nZXQoJ2FkZHJfaW5mbycsIFtdKQogICAgICAgICAgIGlmIGlwYWRkcmVzcy5pcF9hZGRyZXNzKGFbJ2xvY2FsJ10p'
    'IGluIGlwYWRkcmVzcy5pcF9uZXR3b3JrKCcxMC43Ny4wLjAvMjQnKV0KICAgIGlmIGxlbihpcHMpICE9IDE6CiAgICAgICAg'
    'cmFpc2UgUnVudGltZUVycm9yKCd2aXJ0dWFsX2lwX21pc3NpbmcnKQogICAgcmV0dXJuIGlwc1swXQoKCmRlZiBmdWxsX25h'
    'bWVzcGFjZShhZGRyZXNzKToKICAgIHZpcCA9IHZpcnR1YWxfaXAoKQogICAgaWYgbm90IFBhdGgoJy9zeXMvY2xhc3MvbmV0'
    'LycrRlVMTF9IT1NUKS5leGlzdHMoKToKICAgICAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnYWRkJyxGVUxMX0hPU1QsJ3R5'
    'cGUnLCd2ZXRoJywncGVlcicsJ25hbWUnLEZVTExfUEVFUl0pCiAgICAgICAgY29tbWFuZChbJ2lwJywnbGluaycsJ3NldCcs'
    'RlVMTF9QRUVSLCduZXRucycsTlNdKQogICAgY29tbWFuZChbJ2lwJywnYWRkcicsJ3JlcGxhY2UnLCcxNzIuMjkuMjQ3LjEv'
    'MzAnLCdkZXYnLEZVTExfSE9TVF0pCiAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnc2V0JyxGVUxMX0hPU1QsJ210dScsJzE0'
    'MDAnLCd1cCddKQogICAgY29tbWFuZChbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9IT1NULCd0eHF1ZXVlbGVuJywnNDA5Nidd'
    'LGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChbJ3RjJywncWRpc2MnLCdyZXBsYWNlJywnZGV2JyxGVUxMX0hPU1QsJ3Jvb3Qn'
    'LCdmcSddLGNoZWNrPUZhbHNlKQogICAgaW5zaWRlKFsnaXAnLCdhZGRyJywncmVwbGFjZScsJzE3Mi4yOS4yNDcuMi8zMCcs'
    'J2RldicsRlVMTF9QRUVSXSkKICAgIGluc2lkZShbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCdtdHUnLCcxNDAwJywn'
    'dXAnXSkKICAgIGluc2lkZShbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCd0eHF1ZXVlbGVuJywnNDA5NiddLGNoZWNr'
    'PUZhbHNlKQogICAgaW5zaWRlKFsndGMnLCdxZGlzYycsJ3JlcGxhY2UnLCdkZXYnLEZVTExfUEVFUiwncm9vdCcsJ2ZxJ10s'
    'Y2hlY2s9RmFsc2UpCiAgICBpbnNpZGUoWydzeXNjdGwnLCctcXcnLCduZXQuaXB2NC5jb25mLmFsbC5mb3J3YXJkaW5nPTEn'
    'LCduZXQuaXB2NC5jb25mLmFsbC5ycF9maWx0ZXI9MCddKQogICAgIyBTdHJvbmdTd2FuJ3MgY2F0Y2gtYWxsIHJvdXRlIG11'
    'c3Qgbm90IGNhcHR1cmUgcmVwbGllcyB0byB0aGUgaG9zdC1mYWNpbmcgaW50ZXJmYWNlLgogICAgaW5zaWRlKFsnaXAnLCdy'
    'dWxlJywnZGVsJywncHJpb3JpdHknLCc5MCcsJ3RvJyxGVUxMX05FVCwnbG9va3VwJywnbWFpbiddLGNoZWNrPUZhbHNlKQog'
    'ICAgaW5zaWRlKFsnaXAnLCdydWxlJywnYWRkJywncHJpb3JpdHknLCc5MCcsJ3RvJyxGVUxMX05FVCwnbG9va3VwJywnbWFp'
    'biddKQogICAgZGVsZXRpb25zID0gJycKICAgIGZvciBmYW1pbHksdGFibGUgaW4gWygnaW5ldCcsJ2V2bl9mdWxsX2Zvcndh'
    'cmQnKSwoJ25ldGRldicsJ2V2bl9mdWxsX3dpcmUnKV06CiAgICAgICAgaWYgaW5zaWRlKFsnbmZ0JywnbGlzdCcsJ3RhYmxl'
    'JyxmYW1pbHksdGFibGVdLGNoZWNrPUZhbHNlKS5yZXR1cm5jb2RlID09IDA6CiAgICAgICAgICAgIGRlbGV0aW9ucyArPSBm'
    'J2RlbGV0ZSB0YWJsZSB7ZmFtaWx5fSB7dGFibGV9XG4nCiAgICBydWxlcyA9IGRlbGV0aW9ucyArIGYnJyd0YWJsZSBpbmV0'
    'IGV2bl9mdWxsX2ZvcndhcmQge3sKIGNoYWluIGZvcndhcmQge3sgdHlwZSBmaWx0ZXIgaG9vayBmb3J3YXJkIHByaW9yaXR5'
    'IC01OyBwb2xpY3kgZHJvcDsKICBpaWZuYW1lICJ7RlVMTF9QRUVSfSIgb2lmbmFtZSAie1BFRVJ9IiBpcCBzYWRkciAxNzIu'
    'MjkuMjQ3LjEgYWNjZXB0CiAgaWlmbmFtZSB7eyAie1BFRVJ9IiwgImxvIiB9fSBvaWZuYW1lICJ7RlVMTF9QRUVSfSIgaXAg'
    'ZGFkZHIgMTcyLjI5LjI0Ny4xIGlwc2VjIGluIHJlcWlkIHtSRVFJRH0gY3Qgc3RhdGUgZXN0YWJsaXNoZWQscmVsYXRlZCBh'
    'Y2NlcHQKIH19CiBjaGFpbiBuYXQge3sgdHlwZSBuYXQgaG9vayBwb3N0cm91dGluZyBwcmlvcml0eSBzcmNuYXQ7IHBvbGlj'
    'eSBhY2NlcHQ7CiAgaXAgc2FkZHIgMTcyLjI5LjI0Ny4xIG9pZm5hbWUgIntQRUVSfSIgc25hdCBpcCB0byB7dmlwfQogfX0K'
    'fX0KdGFibGUgbmV0ZGV2IGV2bl9mdWxsX3dpcmUge3sKIGNoYWluIGVncmVzcyB7eyB0eXBlIGZpbHRlciBob29rIGVncmVz'
    'cyBkZXZpY2UgIntQRUVSfSIgcHJpb3JpdHkgMDsgcG9saWN5IGRyb3A7CiAgZXRoZXIgdHlwZSBhcnAgYWNjZXB0CiAgaXAg'
    'ZGFkZHIge2FkZHJlc3N9IHVkcCBkcG9ydCB7QUNUSVZFWydwb3J0J119IGFjY2VwdAogIGlwIGRhZGRyIDM4LjE4MC4xNjQu'
    'NjcgdGNwIGRwb3J0IHt7IDI0NTcxLCAyNDU3OCB9fSBhY2NlcHQKICBpcCBkYWRkciAxOTUuMjA5LjIxMS4xNjMgdGNwIGRw'
    'b3J0IDI0NTc5IGFjY2VwdAogIGlwIGRhZGRyIHt7IHsnLCAnLmpvaW4oZGljdC5mcm9ta2V5cygoU0VSVkVSLCBhZGRyZXNz'
    'KSkpfSB9fSB0Y3AgZHBvcnQgODQ0MyBhY2NlcHQKIH19Cn19JycnCiAgICBpbnNpZGUoWyduZnQnLCctYycsJy1mJywnLSdd'
    'LGRhdGE9cnVsZXMpCiAgICBpbnNpZGUoWyduZnQnLCctZicsJy0nXSxkYXRhPXJ1bGVzKQogICAgIyBSZXBsYWNlIHRoZSBv'
    'cmlnaW5hbCBsYWIgZm9yd2FyZCBkcm9wOyBob3N0IGluZ3Jlc3MgcmVtYWlucyBjb25zdHJhaW5lZCBieSBmdWxsX2Zvcndh'
    'cmQuCiAgICBpbnNpZGUoWyduZnQnLCdmbHVzaCcsJ2NoYWluJywnaW5ldCcsTkFNRVNQQUNFX0dVQVJELCdmb3J3YXJkJ10p'
    'CiAgICBpbnNpZGUoWyduZnQnLCdhZGQnLCdydWxlJywnaW5ldCcsTkFNRVNQQUNFX0dVQVJELCdmb3J3YXJkJywnaWlmbmFt'
    'ZScsRlVMTF9QRUVSLCdtZXRhJywnbmZwcm90bycsJ2lwdjQnLCdhY2NlcHQnXSkKICAgIGluc2lkZShbJ25mdCcsJ2FkZCcs'
    'J3J1bGUnLCdpbmV0JyxOQU1FU1BBQ0VfR1VBUkQsJ2ZvcndhcmQnLCdvaWZuYW1lJyxGVUxMX1BFRVIsJ2lwc2VjJywnaW4n'
    'LCdyZXFpZCcsc3RyKFJFUUlEKSwnY3QnLCdzdGF0ZScsJ2VzdGFibGlzaGVkLHJlbGF0ZWQnLCdhY2NlcHQnXSkKCgpfRUdS'
    'RVNTX1BST0JFUyA9ICgnaHR0cHM6Ly8xLjEuMS4xL2Nkbi1jZ2kvdHJhY2UnLCAnaHR0cHM6Ly9hcGkuaXBpZnkub3JnJykK'
    'X2VncmVzc19wcmVmZXJyZWQgPSAwCgoKZGVmIHBhcnNlX2V4aXQoYm9keSwgdHJhY2UpOgogICAgdmFsdWVzID0gW2xpbmVb'
    'MzpdIGZvciBsaW5lIGluIGJvZHkuc3BsaXRsaW5lcygpIGlmIGxpbmUuc3RhcnRzd2l0aCgnaXA9JyldIGlmIHRyYWNlIGVs'
    'c2UgW2JvZHkuc3RyaXAoKV0KICAgIGlmIGxlbih2YWx1ZXMpICE9IDE6CiAgICAgICAgcmV0dXJuIE5vbmUKICAgIHRyeToK'
    'ICAgICAgICByZXR1cm4gc3RyKGlwYWRkcmVzcy5JUHY0QWRkcmVzcyh2YWx1ZXNbMF0pKQogICAgZXhjZXB0IGlwYWRkcmVz'
    'cy5BZGRyZXNzVmFsdWVFcnJvcjoKICAgICAgICByZXR1cm4gTm9uZQoKCmRlZiBwcm9iZV9lZ3Jlc3MocnVuLCBvcmRlciwg'
    'cHJveHlfYXJncz0oKSk6CiAgICAiIiJSZXR1cm4gdGhlIGZpcnN0IHZlcmlmaWVkIElQLCBpbmNsdWRpbmcgYSB3cm9uZyBl'
    'eGl0LCBhbmQgaXRzIHByb2JlIGluZGV4LiIiIgogICAgZGVmIGxvb2t1cChpbmRleCk6CiAgICAgICAgdXJsID0gX0VHUkVT'
    'U19QUk9CRVNbaW5kZXhdCiAgICAgICAgdHJ5OgogICAgICAgICAgICByZXN1bHQgPSBydW4oWydjdXJsJywnLTQnLCpwcm94'
    'eV9hcmdzLCctLWZhaWwnLCctLXNpbGVudCcsJy0tc2hvdy1lcnJvcicsCiAgICAgICAgICAgICAgICAgICAgICAgICAgJy0t'
    'Y29ubmVjdC10aW1lb3V0JywnMycsJy0tbWF4LXRpbWUnLCc1JywnLS1tYXgtZmlsZXNpemUnLCczMjc2OCcsdXJsXSx0aW1l'
    'b3V0PTcsY2hlY2s9RmFsc2UpCiAgICAgICAgZXhjZXB0IChPU0Vycm9yLHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpOgog'
    'ICAgICAgICAgICByZXR1cm4gTm9uZSwgTm9uZQogICAgICAgIGlmIHJlc3VsdC5yZXR1cm5jb2RlICE9IDA6CiAgICAgICAg'
    'ICAgIHJldHVybiBOb25lLCBOb25lCiAgICAgICAgb2JzZXJ2ZWQgPSBwYXJzZV9leGl0KHJlc3VsdC5zdGRvdXQsIGluZGV4'
    'ID09IDApCiAgICAgICAgcmV0dXJuIChvYnNlcnZlZCwgaW5kZXgpIGlmIG9ic2VydmVkIGlzIG5vdCBOb25lIGVsc2UgKE5v'
    'bmUsIE5vbmUpCgogICAgIyBLZWVwIGJvdGggcmVxdWVzdHMgaW5zaWRlIHRoZSBzYW1lIGd1YXJkZWQgcm91dGUuIEpvaW4g'
    'YmVmb3JlIG5hbWVzcGFjZQogICAgIyBjbGVhbnVwIGFuZCByZWplY3QgY29uZmxpY3RpbmcgcmVzdWx0cywgZXZlbiBpZiB0'
    'aGUgZXhwZWN0ZWQgSVAgd29uLgogICAgd2l0aCBjb25jdXJyZW50LmZ1dHVyZXMuVGhyZWFkUG9vbEV4ZWN1dG9yKG1heF93'
    'b3JrZXJzPTIpIGFzIHBvb2w6CiAgICAgICAgcHJpbWFyeSA9IHBvb2wuc3VibWl0KGxvb2t1cCwgb3JkZXJbMF0pCiAgICAg'
    'ICAgY29uY3VycmVudC5mdXR1cmVzLndhaXQoW3ByaW1hcnldLCB0aW1lb3V0PS4zNSkKICAgICAgICBpZiBwcmltYXJ5LmRv'
    'bmUoKSBhbmQgcHJpbWFyeS5yZXN1bHQoKVswXSBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmV0dXJuIHByaW1hcnkucmVz'
    'dWx0KCkKICAgICAgICBzZWNvbmQgPSBwb29sLnN1Ym1pdChsb29rdXAsIG9yZGVyWzFdKQogICAgICAgIHZlcmlmaWVkID0g'
    'Tm9uZQogICAgICAgIGZvciByZXN1bHQgaW4gY29uY3VycmVudC5mdXR1cmVzLmFzX2NvbXBsZXRlZChbcHJpbWFyeSwgc2Vj'
    'b25kXSk6CiAgICAgICAgICAgIGFkZHJlc3MsIGluZGV4ID0gcmVzdWx0LnJlc3VsdCgpCiAgICAgICAgICAgIGlmIGFkZHJl'
    'c3MgaXMgbm90IE5vbmU6CiAgICAgICAgICAgICAgICBpZiBhZGRyZXNzICE9ICczOC4xODAuMTY0LjY3JzoKICAgICAgICAg'
    'ICAgICAgICAgICByZXR1cm4gYWRkcmVzcywgaW5kZXgKICAgICAgICAgICAgICAgIGlmIHZlcmlmaWVkIGlzIE5vbmU6CiAg'
    'ICAgICAgICAgICAgICAgICAgdmVyaWZpZWQgPSBhZGRyZXNzLCBpbmRleAogICAgICAgIGlmIHZlcmlmaWVkOgogICAgICAg'
    'ICAgICByZXR1cm4gdmVyaWZpZWQKICAgIHJldHVybiBOb25lLCBOb25lCgoKZGVmIGVncmVzc19oZWFsdGgoKToKICAgIGds'
    'b2JhbCBfZWdyZXNzX3ByZWZlcnJlZAogICAgb2JzZXJ2ZWQsIGluZGV4ID0gcHJvYmVfZWdyZXNzKGluc2lkZSwgKF9lZ3Jl'
    'c3NfcHJlZmVycmVkLCAxLV9lZ3Jlc3NfcHJlZmVycmVkKSwgKCctLW5vcHJveHknLCcqJykpCiAgICBpZiBvYnNlcnZlZCAh'
    'PSAnMzguMTgwLjE2NC42Nyc6CiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBfZWdyZXNzX3ByZWZlcnJlZCA9IGluZGV4CiAg'
    'ICByZXR1cm4gVHJ1ZQoKCmRlZiBzZWxlY3RlZF9ob3N0X2VncmVzcygpOgogICAgIyBDaGVjayB0aGUgaG9zdCBjbGFzc2lm'
    'aWVyIGFuZCBWUE4gcm91dGUgd2l0aCBhIG51bWVyaWMgSFRUUFMgZW5kcG9pbnQgZmlyc3QuCiAgICAjIFNPQ0tTIHJlc29s'
    'dmVzIHRoZSBmYWxsYmFjayBob3N0bmFtZSBpdHNlbGYsIGluZGVwZW5kZW50bHkgb2YgcmVzb2x2LmNvbmYuCiAgICBvYnNl'
    'cnZlZCwgXyA9IHByb2JlX2VncmVzcyhjb21tYW5kLCAoMCwgMSksCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAo'
    'Jy0tbm9wcm94eScsJycsJy0tc29ja3M1LWhvc3RuYW1lJywnMTI3LjAuMC4xOjE4NTU0JykpCiAgICByZXR1cm4gb2JzZXJ2'
    'ZWQKCgpkZWYgcGF0aF9oZWFsdGh5KGRhZW1vbiwgY2hlY2tfZWdyZXNzPVRydWUpOgogICAgIyBUaGUgcHJpdmF0ZSBkaWFn'
    'bm9zdGljIEhUVFAgY29sbGVjdG9yIGlzIG5vdCBwYXJ0IG9mIHRoZSBWUE4gZGF0YSBwbGFuZS4KICAgICMgSXRzIG91dGFn'
    'ZS9yZXN0YXJ0IG11c3Qgbm90IGRpc2NhcmQgYSB3b3JraW5nIHJvdXRlJ3MgdGhyZWUtbG9zcyBidWRnZXQuCiAgICByZXR1'
    'cm4gKGRhZW1vbi5wb2xsKCkgaXMgTm9uZSBhbmQgaW5zdGFsbGVkKCkKICAgICAgICAgICAgYW5kIChUTFNfUFJPQ0VTUyBp'
    'cyBOb25lIG9yIFRMU19QUk9DRVNTLnBvbGwoKSBpcyBOb25lKQogICAgICAgICAgICBhbmQgKG5vdCBjaGVja19lZ3Jlc3Mg'
    'b3IgZWdyZXNzX2hlYWx0aCgpKSkKCgpkZWYgcmV0aXJlX3ByZXZpb3VzX2Nvbm5lY3Rpb25zKGFkZHJlc3Nlcyk6CiAgICAj'
    'IFRoZSBmaXJld2FsbCBhbHJlYWR5IGJsb2NrcyBvbGQgbm9uLWV4ZW1wdCBmbG93cy4gRG8gbm90IGtpbGwgYWxsIHNvY2tl'
    'dHMKICAgICMgc2hhcmluZyBhIHBoeXNpY2FsIHNvdXJjZSBhZGRyZXNzOiB0aGF0IGRlc3Ryb3lzIFNTSCwgTEFOIGFuZCBh'
    'cHAgZXhjbHVzaW9ucy4KICAgICMgT25seSB0aGlzIG1hbmFnZXIncyBETlMgdHJhbnNsYXRpb25zIG5lZWQgZXhwbGljaXQg'
    'cmV0aXJlbWVudCAoaGFuZGxlZCBhYm92ZSkuCiAgICByZXR1cm4KCgpkZWYgc3lzdGVtX2Ruc19oZWFsdGgocmVzb2x2X2Nv'
    'bmY9UGF0aCgnL2V0Yy9yZXNvbHYuY29uZicpKToKICAgICMgZ2V0YWRkcmluZm8vY3VybCBtYXkgdXNlIG5zcy1yZXNvbHZl'
    'IG92ZXIgYSBVbml4IHNvY2tldCBhbmQgbWlzcyBhIGJyb2tlbgogICAgIyBVRFAgc3R1YiB1c2VkIGJ5IG90aGVyIGFwcGxp'
    'Y2F0aW9ucy4gRXhlcmNpc2UgcmVzb2x2LmNvbmYgaW5kZXBlbmRlbnRseS4KICAgIHRyeToKICAgICAgICBsaW5lcyA9IHJl'
    'c29sdl9jb25mLnJlYWRfdGV4dCgpLnNwbGl0bGluZXMoKQogICAgZXhjZXB0IChPU0Vycm9yLCBVbmljb2RlRXJyb3IpOgog'
    'ICAgICAgIHJldHVybiBGYWxzZQogICAgc2VydmVycyA9IFtsaW5lLnNwbGl0KClbMV0gZm9yIGxpbmUgaW4gbGluZXMKICAg'
    'ICAgICAgICAgICAgaWYgbGluZS5zcGxpdCgpWzoxXSA9PSBbJ25hbWVzZXJ2ZXInXSBhbmQgbGVuKGxpbmUuc3BsaXQoKSkg'
    'Pj0gMl1bOjNdCiAgICBmb3Igc2VydmVyIGluIHNlcnZlcnM6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBmYW1pbHkgPSBz'
    'b2NrZXQuQUZfSU5FVDYgaWYgaXBhZGRyZXNzLmlwX2FkZHJlc3Moc2VydmVyKS52ZXJzaW9uID09IDYgZWxzZSBzb2NrZXQu'
    'QUZfSU5FVAogICAgICAgICAgICB0cmFuc2FjdGlvbiA9IHNlY3JldHMudG9rZW5fYnl0ZXMoMikKICAgICAgICAgICAgcXVl'
    'cnkgPSB0cmFuc2FjdGlvbitiJ1x4MDFceDAwXHgwMFx4MDFceDAwXHgwMFx4MDBceDAwXHgwMFx4MDAnCiAgICAgICAgICAg'
    'IHF1ZXJ5ICs9IGInXHgwM2FwaVx4MDVpcGlmeVx4MDNvcmdceDAwXHgwMFx4MDFceDAwXHgwMScKICAgICAgICAgICAgd2l0'
    'aCBzb2NrZXQuc29ja2V0KGZhbWlseSwgc29ja2V0LlNPQ0tfREdSQU0pIGFzIHJlc29sdmVyOgogICAgICAgICAgICAgICAg'
    'cmVzb2x2ZXIuc2V0dGltZW91dCgyKQogICAgICAgICAgICAgICAgcmVzb2x2ZXIuY29ubmVjdCgoc2VydmVyLCA1MykpCiAg'
    'ICAgICAgICAgICAgICByZXNvbHZlci5zZW5kKHF1ZXJ5KQogICAgICAgICAgICAgICAgYW5zd2VyID0gcmVzb2x2ZXIucmVj'
    'dig0MDk2KQogICAgICAgICAgICBpZiAobGVuKGFuc3dlcikgPj0gMTIgYW5kIGFuc3dlcls6Ml0gPT0gdHJhbnNhY3Rpb24g'
    'YW5kCiAgICAgICAgICAgICAgICAgICAgYW5zd2VyWzJdICYgMHg4MCBhbmQgYW5zd2VyWzNdICYgMTUgPT0gMCBhbmQKICAg'
    'ICAgICAgICAgICAgICAgICBpbnQuZnJvbV9ieXRlcyhhbnN3ZXJbNjo4XSwgJ2JpZycpID4gMCk6CiAgICAgICAgICAgICAg'
    'ICByZXR1cm4gVHJ1ZQogICAgICAgIGV4Y2VwdCAoT1NFcnJvciwgVmFsdWVFcnJvcik6CiAgICAgICAgICAgIGNvbnRpbnVl'
    'CiAgICByZXR1cm4gRmFsc2UKCgpkZWYgc3RhcnRfbmFtZXNwYWNlX2RucygpOgogICAgIiIiQSBwcml2YXRlIEROUyBlbmRw'
    'b2ludCByZWFjaGFibGUgb25seSBvdmVyIHRoZSBob3N0L25hbWVzcGFjZSB2ZXRoLiIiIgogICAgZ2xvYmFsIEROU19QUk9D'
    'RVNTCiAgICBpZiBETlNfUFJPQ0VTUyBpcyBub3QgTm9uZSBhbmQgRE5TX1BST0NFU1MucG9sbCgpIGlzIE5vbmU6cmV0dXJu'
    'CiAgICBjZmcgPSB7J2xvZyc6eydsb2dsZXZlbCc6J3dhcm5pbmcnLCdhY2Nlc3MnOidub25lJ30sCiAgICAgICdpbmJvdW5k'
    'cyc6W3sndGFnJzonZG5zLWluJywnbGlzdGVuJzonMTcyLjI5LjI0Ny4yJywncG9ydCc6NTMsJ3Byb3RvY29sJzonZG9rb2Rl'
    'bW8tZG9vcicsCiAgICAgICAgICAgICAgICAgICAnc2V0dGluZ3MnOnsnYWRkcmVzcyc6JzEuMS4xLjEnLCdwb3J0Jzo1Mywn'
    'bmV0d29yayc6J3RjcCx1ZHAnfX1dLAogICAgICAnZG5zJzp7J3NlcnZlcnMnOlsnMS4xLjEuMScsJ3RjcDovLzkuOS45Ljkn'
    'LCdodHRwczovLzEuMC4wLjEvZG5zLXF1ZXJ5J10sCiAgICAgICAgICAgICAncXVlcnlTdHJhdGVneSc6J1VzZUlQdjQnLCd0'
    'YWcnOidkbnMtZW5naW5lJywnZW5hYmxlUGFyYWxsZWxRdWVyeSc6VHJ1ZX0sCiAgICAgICdvdXRib3VuZHMnOlt7J3RhZyc6'
    'J3dpcmUnLCdwcm90b2NvbCc6J2ZyZWVkb20nfSwKICAgICAgICAgICAgICAgICAgIHsndGFnJzonZG5zJywncHJvdG9jb2wn'
    'OidkbnMnLCdzZXR0aW5ncyc6eydydWxlcyc6W3sncVR5cGUnOicxLDI4JywnYWN0aW9uJzonaGlqYWNrJ30seydhY3Rpb24n'
    'OidkaXJlY3QnfV19fV0sCiAgICAgICdyb3V0aW5nJzp7J3J1bGVzJzpbeyd0eXBlJzonZmllbGQnLCdpbmJvdW5kVGFnJzpb'
    'J2Rucy1pbiddLCdvdXRib3VuZFRhZyc6J2Rucyd9LAogICAgICAgICAgICAgICAgICAgICAgICAgIHsndHlwZSc6J2ZpZWxk'
    'JywnaW5ib3VuZFRhZyc6WydkbnMtZW5naW5lJ10sJ291dGJvdW5kVGFnJzond2lyZSd9XX19CiAgICBwYXRoPVJPT1QvJ25h'
    'bWVzcGFjZS1kbnMuanNvbic7d3JpdGUocGF0aCxqc29uLmR1bXBzKGNmZykpCiAgICBiaW5hcnk9Jy9vcHQvdnBuLW1hbmFn'
    'ZXIvYmluL3hyYXknCiAgICBpbnNpZGUoW2JpbmFyeSwncnVuJywnLXRlc3QnLCctY29uZmlnJyxwYXRoXSkKICAgIEROU19Q'
    'Uk9DRVNTPXN1YnByb2Nlc3MuUG9wZW4oWydpcCcsJ25ldG5zJywnZXhlYycsTlMsYmluYXJ5LCdydW4nLCctY29uZmlnJyxz'
    'dHIocGF0aCldLAogICAgICAgIHN0ZGluPXN1YnByb2Nlc3MuREVWTlVMTCxzdGRvdXQ9c3VicHJvY2Vzcy5ERVZOVUxMLHN0'
    'ZGVycj1zdWJwcm9jZXNzLkRFVk5VTEwpCiAgICBmb3IgXyBpbiByYW5nZSgzMCk6CiAgICAgICAgaWYgRE5TX1BST0NFU1Mu'
    'cG9sbCgpIGlzIG5vdCBOb25lOnJhaXNlIFJ1bnRpbWVFcnJvcigncHJpdmF0ZV9kbnNfc3RvcHBlZCcpCiAgICAgICAgaWYg'
    'JzE3Mi4yOS4yNDcuMjo1MycgaW4gaW5zaWRlKFsnc3MnLCctbG51J10sY2hlY2s9RmFsc2UpLnN0ZG91dDoKICAgICAgICAg'
    'ICAgd3JpdGUoUGF0aCgnL2V0Yy9uZXRucycpL05TLydyZXNvbHYuY29uZicsJ25hbWVzZXJ2ZXIgMTcyLjI5LjI0Ny4yXG5v'
    'cHRpb25zIHRpbWVvdXQ6MyBhdHRlbXB0czoyXG4nKQogICAgICAgICAgICByZXR1cm4KICAgICAgICB0aW1lLnNsZWVwKC4x'
    'KQogICAgcmFpc2UgUnVudGltZUVycm9yKCdwcml2YXRlX2Ruc19ub3RfcmVhZHknKQoKCmRlZiB1c2VfcmVzb2x2ZXJfZmls'
    'ZShwYXRoPVBhdGgoJy9ldGMvcmVzb2x2LmNvbmYnKSk6CiAgICBkYXRhPWpzb24ubG9hZHMoZnVsbF9zdGF0ZSgpLnJlYWRf'
    'dGV4dCgpKQogICAgdGFyZ2V0PVJPT1QvJ3Jlc29sdi12cG4uY29uZicKICAgIGlmICdyZXNvbHZlcl9vcmlnaW5hbCcgbm90'
    'IGluIGRhdGE6CiAgICAgICAgZGF0YVsncmVzb2x2ZXJfb3JpZ2luYWwnXT17J2xpbmsnOm9zLnJlYWRsaW5rKHBhdGgpIGlm'
    'IHBhdGguaXNfc3ltbGluaygpIGVsc2UgTm9uZSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAndGV4dCc6'
    'cGF0aC5yZWFkX3RleHQoKSBpZiBwYXRoLmV4aXN0cygpIGVsc2UgJycsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgJ2V4aXN0ZWQnOnBhdGguZXhpc3RzKCkgb3IgcGF0aC5pc19zeW1saW5rKCl9CiAgICBkYXRhWydkbnNfZmFsbGJh'
    'Y2snXT1UcnVlCiAgICB3cml0ZShmdWxsX3N0YXRlKCksanNvbi5kdW1wcyhkYXRhKSkKICAgIHdyaXRlKHRhcmdldCwnbmFt'
    'ZXNlcnZlciAxNzIuMjkuMjQ3LjJcbm9wdGlvbnMgdGltZW91dDozIGF0dGVtcHRzOjJcbicpCiAgICB0YXJnZXQuY2htb2Qo'
    'MG82NDQpCiAgICAjIFRoZSBwYXJlbnQgbXVzdCBiZSB0cmF2ZXJzYWJsZSBieSBhcHBsaWNhdGlvbnMuIFNlY3JldHMgcmVt'
    'YWluIHJvb3Qtb25seS4KICAgICMgUHV0IG9ubHkgdGhpcyBwdWJsaWMgcmVzb2x2ZXIgZmlsZSBvdXRzaWRlIHRoZSBjcmVk'
    'ZW50aWFsIGRpcmVjdG9yeS4KICAgIHB1YmxpYz1QYXRoKCcvcnVuL2V2Z2VuaXVtLXJlc29sdi5jb25mJykKICAgIHB1Ymxp'
    'Yy5wYXJlbnQubWtkaXIocGFyZW50cz1UcnVlLGV4aXN0X29rPVRydWUpCiAgICB3cml0ZShwdWJsaWMsdGFyZ2V0LnJlYWRf'
    'dGV4dCgpLG1vZGU9MG82NDQpCiAgICB0ZW1wb3Jhcnk9cGF0aC53aXRoX25hbWUoJy5ldmdlbml1bS1yZXNvbHYubmV3JykK'
    'ICAgIHRlbXBvcmFyeS51bmxpbmsobWlzc2luZ19vaz1UcnVlKTt0ZW1wb3Jhcnkuc3ltbGlua190byhwdWJsaWMpCiAgICBv'
    'cy5yZXBsYWNlKHRlbXBvcmFyeSxwYXRoKQoKCmRlZiByZXN0b3JlX3Jlc29sdmVyX2ZpbGUoZGF0YSxwYXRoPVBhdGgoJy9l'
    'dGMvcmVzb2x2LmNvbmYnKSk6CiAgICBzYXZlZD1kYXRhLmdldCgncmVzb2x2ZXJfb3JpZ2luYWwnKQogICAgaWYgc2F2ZWQg'
    'YW5kIHBhdGguaXNfc3ltbGluaygpIGFuZCBvcy5yZWFkbGluayhwYXRoKT09Jy9ydW4vZXZnZW5pdW0tcmVzb2x2LmNvbmYn'
    'OgogICAgICAgIHRlbXBvcmFyeT1wYXRoLndpdGhfbmFtZSgnLmV2Z2VuaXVtLXJlc29sdi5yZXN0b3JlJykKICAgICAgICB0'
    'ZW1wb3JhcnkudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKICAgICAgICBpZiBzYXZlZFsnbGluayddIGlzIG5vdCBOb25lOnRl'
    'bXBvcmFyeS5zeW1saW5rX3RvKHNhdmVkWydsaW5rJ10pCiAgICAgICAgZWxzZTp0ZW1wb3Jhcnkud3JpdGVfdGV4dChzYXZl'
    'ZFsndGV4dCddKTt0ZW1wb3JhcnkuY2htb2QoMG82NDQpCiAgICAgICAgaWYgc2F2ZWQuZ2V0KCdleGlzdGVkJyxUcnVlKTpv'
    'cy5yZXBsYWNlKHRlbXBvcmFyeSxwYXRoKQogICAgICAgIGVsc2U6cGF0aC51bmxpbmsoKTt0ZW1wb3JhcnkudW5saW5rKCkK'
    'ICAgIGVsaWYgbm90IHNhdmVkIGFuZCAnZG5zX2JhY2t1cCcgaW4gZGF0YToKICAgICAgICBwYXRoLndyaXRlX3RleHQoZGF0'
    'YVsnZG5zX2JhY2t1cCddKQoKCmRlZiByZWNvdmVyX3N5c3RlbV9kbnMoKToKICAgIGZvciBfIGluIHJhbmdlKDIpOgogICAg'
    'ICAgIGlmIHN5c3RlbV9kbnNfaGVhbHRoKCk6cmV0dXJuIFRydWUKICAgICAgICBpZiBTVE9QOnJldHVybiBGYWxzZQogICAg'
    'ICAgIHRpbWUuc2xlZXAoLjMpCiAgICBpZiBub3QgZnVsbF9zdGF0ZSgpLmV4aXN0cygpOnJldHVybiBGYWxzZQogICAgaWYg'
    'cG9saWN5IGlzIG5vdCBOb25lIGFuZCBwb2xpY3kuaW5jbHVzaXZlKHBvbGljeS5sb2FkKCkpOnJldHVybiBGYWxzZQogICAg'
    'IyBTd2l0Y2ggb25seSB0aGUgcmVzb2x2ZXIgZmlsZSB3ZSBvd247IG5ldmVyIHN0b3AgYW5vdGhlciBWUE4gb3IgcmVzb2x2'
    'ZXIuCiAgICBzdGFnZSgncmVwYWlyaW5nJywn0J/QtdGA0LXQutC70Y7Rh9Cw0Y4g0L3QtdC40YHQv9GA0LDQstC90YvQuSDR'
    'gdC40YHRgtC10LzQvdGL0LkgRE5TINC90LAg0LfQsNGJ0LjRidGR0L3QvdGL0Lkg0YDQtdC30LXRgNCyLicsOTAsYWN0aXZl'
    'PUZhbHNlLGVycm9yX2NvZGU9J3N5c3RlbV9kbnNfZmFpbGVkJykKICAgIHVzZV9yZXNvbHZlcl9maWxlKCkKICAgIHJldHVy'
    'biBzeXN0ZW1fZG5zX2hlYWx0aCgpCgoKZGVmIGNoZWNrX3N5c3RlbV9kbnMoKToKICAgIGlmIHBvbGljeSBpcyBub3QgTm9u'
    'ZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKToKICAgICAgICBpZiBub3Qgc3lzdGVtX2Ruc19oZWFsdGgo'
    'KToKICAgICAgICAgICAgcmV0dXJuICfQodC40YHRgtC10LzQvdGL0LkgRE5TINC90LXQtNC+0YHRgtGD0L/QtdC9LiDQn9GA'
    '0LjQu9C+0LbQtdC90LjRjyDQvNC+0LPRg9GCINC90LUg0L7RgtC60YDRi9Cy0LDRgtGMINGB0LDQudGC0Ysg0L/QviDQuNC8'
    '0LXQvdC4LicKICAgIGVsaWYgbm90IHJlY292ZXJfc3lzdGVtX2RucygpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign'
    'c3lzdGVtX2Ruc19mYWlsZWQnKQogICAgcmV0dXJuICcnCgoKZGVmIGNvbm5lY3RlZF9tZXNzYWdlKGxhYmVsLCBkbnNfd2Fy'
    'bmluZyk6CiAgICBtZXNzYWdlID0gJ9Cf0L7QtNC60LvRjtGH0LXQvdC+OiAnK2xhYmVsKycuJwogICAgcmV0dXJuIG1lc3Nh'
    'Z2UrJyAnK2Ruc193YXJuaW5nIGlmIGRuc193YXJuaW5nIGVsc2UgbWVzc2FnZQoKClRVTk5FTF9TRVJWSUNFID0gJycnW1Vu'
    'aXRdCkRlc2NyaXB0aW9uPUV2Z2VuaXVtIGZ1bGwtZGV2aWNlIEVzdG9uaWEgVlBOCkFmdGVyPW5ldHdvcmsudGFyZ2V0ClN0'
    'YXJ0TGltaXRJbnRlcnZhbFNlYz0xODAKU3RhcnRMaW1pdEJ1cnN0PTMKW1NlcnZpY2VdClR5cGU9c2ltcGxlCkV4ZWNTdGFy'
    'dD0vdXNyL2xvY2FsL3NiaW4vdnBuY3RsIHtwcmVmaXh9LXR1bm5lbApFeGVjU3RvcFBvc3Q9L3Vzci9sb2NhbC9zYmluL3Zw'
    'bmN0bCB7cHJlZml4fS10dW5uZWwtY2xlYW51cApUaW1lb3V0U3RvcFNlYz0yMApLaWxsTW9kZT1taXhlZApVTWFzaz0wMDc3'
    'Ck1lbW9yeU1heD01MTJNClJlc3RhcnQ9b24tZmFpbHVyZQpSZXN0YXJ0U2VjPTMKJycnCgpSRUNPVkVSWV9TRVJWSUNFID0g'
    'JycnW1VuaXRdCkRlc2NyaXB0aW9uPVJlY292ZXIgaW50ZXJydXB0ZWQgRXZnZW5pdW0gVlBOIHR1bm5lbCByZXNvdXJjZXMK'
    'RGVmYXVsdERlcGVuZGVuY2llcz1ubwpBZnRlcj1sb2NhbC1mcy50YXJnZXQKQmVmb3JlPW5ldHdvcmstcHJlLnRhcmdldCB2'
    'cG4teHJheS5zZXJ2aWNlCltTZXJ2aWNlXQpUeXBlPW9uZXNob3QKRXhlY1N0YXJ0PS91c3IvbG9jYWwvc2Jpbi92cG5jdGwg'
    'e3ByZWZpeH0tdHVubmVsLWNsZWFudXAKW0luc3RhbGxdCldhbnRlZEJ5PW11bHRpLXVzZXIudGFyZ2V0CicnJwoKR1VBUkRf'
    'U0VSVklDRSA9ICcnJ1tVbml0XQpEZXNjcmlwdGlvbj1Fdmdlbml1bSBmdWxsLWRldmljZSBraWxsIHN3aXRjaApEZWZhdWx0'
    'RGVwZW5kZW5jaWVzPW5vCkFmdGVyPWxvY2FsLWZzLnRhcmdldApCZWZvcmU9bmV0d29yay1wcmUudGFyZ2V0CltTZXJ2aWNl'
    'XQpUeXBlPW9uZXNob3QKUmVtYWluQWZ0ZXJFeGl0PXllcwpFeGVjU3RhcnQ9e25mdH0gLWYge3Jvb3R9L2Z1bGwtZ3VhcmQu'
    'bmZ0CltJbnN0YWxsXQpXYW50ZWRCeT1tdWx0aS11c2VyLnRhcmdldAonJycKCgpVTklUX1RFTVBMQVRFUyA9IHsndW5pdCc6'
    'IFRVTk5FTF9TRVJWSUNFLCAncmVjb3ZlcnknOiBSRUNPVkVSWV9TRVJWSUNFLCAnZ3VhcmQnOiBHVUFSRF9TRVJWSUNFfQoK'
    'CkJPT1RfVEFSR0VUID0gJ1tJbnN0YWxsXVxuV2FudGVkQnk9bXVsdGktdXNlci50YXJnZXRcbicKCgpkZWYgdW5pdF90ZXh0'
    'KGxheW91dCwgcm9sZSwgbmZ0PScvdXNyL2Jpbi9uZnQnLCAqLCBwYW5pYz1GYWxzZSk6CiAgICB0ZW1wbGF0ZSA9IFVOSVRf'
    'VEVNUExBVEVTW3JvbGVdCiAgICBpZiBsYXlvdXQgPT0gTEVHQUNZIGFuZCByb2xlID09ICdyZWNvdmVyeSc6CiAgICAgICAg'
    'dGVtcGxhdGUgPSB0ZW1wbGF0ZS5yZXBsYWNlKCdpbnRlcnJ1cHRlZCBFdmdlbml1bSBWUE4gdHVubmVsJywgJ29ubHkgaW50'
    'ZXJydXB0ZWQgRXZnZW5pdW0gdHVubmVsIHRlc3QnKQogICAgaWYgcGFuaWMgYW5kIHJvbGUgPT0gJ3VuaXQnOgogICAgICAg'
    'IHRlbXBsYXRlID0gKHRlbXBsYXRlLnJlcGxhY2UoJ1N0YXJ0TGltaXRJbnRlcnZhbFNlYz0xODAnLCAnU3RhcnRMaW1pdElu'
    'dGVydmFsU2VjPTAnKQogICAgICAgICAgICAgICAgICAgIC5yZXBsYWNlKCdSZXN0YXJ0PW9uLWZhaWx1cmUnLCAnUmVzdGFy'
    'dD1hbHdheXMnKQogICAgICAgICAgICAgICAgICAgIC5yZXBsYWNlKCdSZXN0YXJ0U2VjPTMnLCAnUmVzdGFydFNlYz01Jykg'
    'KyBCT09UX1RBUkdFVCkKICAgIHJldHVybiB0ZW1wbGF0ZS5mb3JtYXQocHJlZml4PWxheW91dC5jb21tYW5kX3ByZWZpeCwg'
    'cm9vdD1sYXlvdXQucm9vdCwgbmZ0PW5mdCkKCgpkZWYga25vd25fdW5pdChsYXlvdXQsIHJvbGUsIGRhdGEpOgogICAgaWYg'
    'cm9sZSA9PSAndW5pdCc6CiAgICAgICAgY3VycmVudCA9IHVuaXRfdGV4dChsYXlvdXQsIHJvbGUpCiAgICAgICAgY3VycmVu'
    'dF9wYW5pYyA9IHVuaXRfdGV4dChsYXlvdXQsIHJvbGUsIHBhbmljPVRydWUpCiAgICAgICAgbGVnYWN5ID0gY3VycmVudC5y'
    'ZXBsYWNlKCdNZW1vcnlNYXg9NTEyTScsICdNZW1vcnlNYXg9MjU2TScpCiAgICAgICAgbGVnYWN5X3BhbmljID0gY3VycmVu'
    'dF9wYW5pYy5yZXBsYWNlKCdNZW1vcnlNYXg9NTEyTScsICdNZW1vcnlNYXg9MjU2TScpCiAgICAgICAgcmV0dXJuIGRhdGEg'
    'aW4gKAogICAgICAgICAgICBjdXJyZW50LmVuY29kZSgpLAogICAgICAgICAgICBjdXJyZW50X3BhbmljLmVuY29kZSgpLAog'
    'ICAgICAgICAgICAoY3VycmVudCArIEJPT1RfVEFSR0VUKS5lbmNvZGUoKSwKICAgICAgICAgICAgbGVnYWN5LmVuY29kZSgp'
    'LAogICAgICAgICAgICBsZWdhY3lfcGFuaWMuZW5jb2RlKCksCiAgICAgICAgICAgIChsZWdhY3kgKyBCT09UX1RBUkdFVCku'
    'ZW5jb2RlKCksICAjIDAuNi4xIC8gMC41LjgKICAgICAgICApCiAgICBiaW5hcmllcyA9ICgnL3Vzci9iaW4vbmZ0JywgJy91'
    'c3Ivc2Jpbi9uZnQnLCAnL3NiaW4vbmZ0Jywgc2h1dGlsLndoaWNoKCduZnQnKSkKICAgIHJldHVybiBhbnkoZGF0YSA9PSB1'
    'bml0X3RleHQobGF5b3V0LCByb2xlLCBuZnQpLmVuY29kZSgpIGZvciBuZnQgaW4gYmluYXJpZXMgaWYgbmZ0KQoKCmRlZiBo'
    'YXNfbGF5b3V0KGxheW91dCk6CiAgICBwYXRocyA9IChsYXlvdXQucm9vdCwgbGF5b3V0LnN0YXRlLCBsYXlvdXQucnVudGlt'
    'ZSwgKihVTklUX0RJUiAvIGdldGF0dHIobGF5b3V0LCByb2xlKSBmb3Igcm9sZSBpbiBVTklUX1RFTVBMQVRFUykpCiAgICBy'
    'ZXR1cm4gYW55KG9zLnBhdGgubGV4aXN0cyhwYXRoKSBmb3IgcGF0aCBpbiBwYXRocykKCgpkZWYgdHJhbnNpdGlvbl9sYXlv'
    'dXRzKCk6CiAgICB0cnk6CiAgICAgICAgZGlyZWN0aW9uID0gTEFZT1VUX1RSQU5TQUNUSU9OLnJlYWRfdGV4dCgpLnN0cmlw'
    'KCkKICAgIGV4Y2VwdCBGaWxlTm90Rm91bmRFcnJvcjoKICAgICAgICByZXR1cm4gTm9uZQogICAgaWYgZGlyZWN0aW9uID09'
    'ICd1cGdyYWRlJzoKICAgICAgICByZXR1cm4gTEVHQUNZLCBDVVJSRU5UCiAgICBpZiBkaXJlY3Rpb24gPT0gJ3JvbGxiYWNr'
    'JzoKICAgICAgICByZXR1cm4gQ1VSUkVOVCwgTEVHQUNZCiAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LXQutC+0YDRgNC1'
    '0LrRgtC90LDRjyDQt9Cw0L/QuNGB0Ywg0L4g0L/QtdGA0LXQvdC+0YHQtSDRhNCw0LnQu9C+0LIgVlBOLicpCgoKZGVmIHNl'
    'bGVjdF9pbnN0YWxsZWRfbGF5b3V0KCk6CiAgICAjIEFsc28gd29ya3MgYmV0d2VlbiB0aGUgb2xkIHVwZGF0ZXIgc3dhcHBp'
    'bmcgImN1cnJlbnQiIGFuZCBzdGFydGluZyBvdXIgZmluYWxpemVyLgogICAgcGVuZGluZyA9IHRyYW5zaXRpb25fbGF5b3V0'
    'cygpCiAgICBpZiBwZW5kaW5nOgogICAgICAgIHNvdXJjZSwgdGFyZ2V0ID0gcGVuZGluZwogICAgICAgIHVzZV9sYXlvdXQo'
    'dGFyZ2V0IGlmIHRhcmdldC5yb290LmlzX2RpcigpIGFuZCBub3Qgc291cmNlLnJvb3QuZXhpc3RzKCkgZWxzZSBzb3VyY2Up'
    'CiAgICBlbHNlOgogICAgICAgIGlmIG5vdCBMRUdBQ1kucm9vdC5leGlzdHMoKSBhbmQgQ1VSUkVOVC5yb290LmlzX2Rpcigp'
    'OgogICAgICAgICAgICB1c2VfbGF5b3V0KENVUlJFTlQpCiAgICAgICAgZWxzZToKICAgICAgICAgICAgdXNlX2xheW91dChM'
    'RUdBQ1kgaWYgaGFzX2xheW91dChMRUdBQ1kpIGVsc2UgQ1VSUkVOVCkKCgpkZWYgdW5pdF9saW5rcyhuYW1lKToKICAgIGZv'
    'ciBraW5kIGluICgnd2FudHMnLCAncmVxdWlyZXMnLCAndXBob2xkcycpOgogICAgICAgIHlpZWxkIGZyb20gVU5JVF9ESVIu'
    'Z2xvYignKi4nICsga2luZCArICcvJyArIG5hbWUpCgoKZGVmIGxheW91dF9pbl91c2UobGF5b3V0LCAqLCBjaGVja19kZXN0'
    'aW5hdGlvbj1GYWxzZSk6CiAgICAiIiJLZWVwIGxpdmUgd29ya2VycyBhbmQgcmV0YWluZWQgZmFpbC1jbG9zZWQgY29uZmln'
    'dXJhdGlvbnMgd2l0aCB0aGVpciBvcmlnaW5hbCBuYW1lcy4iIiIKICAgIGlmICgobGF5b3V0LnJvb3QgLyAnbmV0d29yay5q'
    'c29uJykuZXhpc3RzKCkgb3IgKGxheW91dC5yb290IC8gJ2Z1bGwtbmV0d29yay5qc29uJykuZXhpc3RzKCkKICAgICAgICAg'
    'ICAgb3IgKFBhdGgoJy9ydW4vbmV0bnMnKSAvIGxheW91dC5uYW1lc3BhY2UpLmV4aXN0cygpCiAgICAgICAgICAgIG9yIChQ'
    'YXRoKCcvZXRjL25ldG5zJykgLyBsYXlvdXQubmFtZXNwYWNlKS5leGlzdHMoKQogICAgICAgICAgICBvciAoUGF0aCgnL3N5'
    'cy9jbGFzcy9uZXQnKSAvIGxheW91dC5ob3N0KS5leGlzdHMoKQogICAgICAgICAgICBvciBhbnkodW5pdF9saW5rcyhsYXlv'
    'dXQuZ3VhcmQpKSBvciBhbnkodW5pdF9saW5rcyhsYXlvdXQudW5pdCkpKToKICAgICAgICByZXR1cm4gVHJ1ZQogICAgaWYg'
    'bm90IGhhc19sYXlvdXQobGF5b3V0KSBhbmQgbm90IGNoZWNrX2Rlc3RpbmF0aW9uOgogICAgICAgIHJldHVybiBGYWxzZQog'
    'ICAgZm9yIG5hbWUgaW4gKGxheW91dC51bml0LCBsYXlvdXQuZ3VhcmQsIGxheW91dC5yZWNvdmVyeSk6CiAgICAgICAgcmVz'
    'dWx0ID0gY29tbWFuZChbJ3N5c3RlbWN0bCcsICdzaG93JywgJy1wJywgJ0FjdGl2ZVN0YXRlJywgJy0tdmFsdWUnLCBuYW1l'
    'XSwgY2hlY2s9RmFsc2UpCiAgICAgICAgc3RhdGUgPSByZXN1bHQuc3Rkb3V0LnN0cmlwKCkKICAgICAgICBpZiBub3Qgc3Rh'
    'dGU6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0J3QtSDRg9C00LDQu9C+0YHRjCDQvtC/0YDQtdC00LXQu9C4'
    '0YLRjCDRgdC+0YHRgtC+0Y/QvdC40LUg0YHQu9GD0LbQsSBWUE4g0LTQu9GPINC+0LHQvdC+0LLQu9C10L3QuNGPLiDQn9C+'
    '0LLRgtC+0YDQuNGC0LUgdnBuIHVwZGF0ZS4nKQogICAgICAgIGlmIHN0YXRlIG5vdCBpbiAoJ2luYWN0aXZlJywgJ2ZhaWxl'
    'ZCcpOgogICAgICAgICAgICByZXR1cm4gVHJ1ZQogICAgaWYgbm90IHNodXRpbC53aGljaCgnbmZ0Jyk6CiAgICAgICAgcmV0'
    'dXJuIChVTklUX0RJUiAvIGxheW91dC5ndWFyZCkuZXhpc3RzKCkKICAgIHJlc3VsdCA9IGNvbW1hbmQoWyduZnQnLCAnLWon'
    'LCAnbGlzdCcsICd0YWJsZXMnXSwgY2hlY2s9RmFsc2UpCiAgICBpZiByZXN1bHQucmV0dXJuY29kZToKICAgICAgICByYWlz'
    'ZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQtNCw0LvQvtGB0Ywg0L/RgNC+0LLQtdGA0LjRgtGMINGB0L7RhdGA0LDQvdGR0L3Q'
    'vdGL0LUg0L/RgNCw0LLQuNC70LAgVlBOLiDQn9C+0LLRgtC+0YDQuNGC0LUgdnBuIHVwZGF0ZS4nKQogICAgdHJ5OgogICAg'
    'ICAgIHRhYmxlcyA9IFtyZWNvcmRbJ3RhYmxlJ10gZm9yIHJlY29yZCBpbiBqc29uLmxvYWRzKHJlc3VsdC5zdGRvdXQgb3Ig'
    'J3sibmZ0YWJsZXMiOltdfScpWyduZnRhYmxlcyddIGlmICd0YWJsZScgaW4gcmVjb3JkXQogICAgZXhjZXB0IChWYWx1ZUVy'
    'cm9yLCBLZXlFcnJvciwgVHlwZUVycm9yKSBhcyBlcnJvcjoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQ'
    'tNCw0LvQvtGB0Ywg0L/RgNC+0YfQuNGC0LDRgtGMINGB0L/QuNGB0L7QuiDRgtCw0LHQu9C40YYgVlBOINC00LvRjyDQvtCx'
    '0L3QvtCy0LvQtdC90LjRjy4nKSBmcm9tIGVycm9yCiAgICByZXR1cm4gYW55KHQuZ2V0KCdmYW1pbHknKSA9PSAnaW5ldCcg'
    'YW5kIHQuZ2V0KCduYW1lJykgaW4gKGxheW91dC5ndWFyZF90YWJsZSwgbGF5b3V0Lmhvc3RfdGFibGUpIGZvciB0IGluIHRh'
    'YmxlcykKCgpkZWYgbWFuYWdlZF91bml0KHBhdGgsIGxheW91dCwgcm9sZSk6CiAgICBpbmZvID0gcGF0aC5sc3RhdCgpCiAg'
    'ICByZXR1cm4gKHN0YXQuU19JU1JFRyhpbmZvLnN0X21vZGUpIGFuZCBpbmZvLnN0X3VpZCA9PSBvcy5nZXRldWlkKCkgYW5k'
    'IGluZm8uc3RfbmxpbmsgPT0gMQogICAgICAgICAgICBhbmQgaW5mby5zdF9zaXplIDwgNDA5NiBhbmQga25vd25fdW5pdChs'
    'YXlvdXQsIHJvbGUsIHBhdGgucmVhZF9ieXRlcygpKSkKCgpkZWYgY2FuX21vdmVfZmlsZXMoc291cmNlLCB0YXJnZXQsIHJl'
    'c3VtaW5nKToKICAgIGZvciBvbGQsIG5ldyBpbiAoKHNvdXJjZS5yb290LCB0YXJnZXQucm9vdCksIChzb3VyY2UucnVudGlt'
    'ZSwgdGFyZ2V0LnJ1bnRpbWUpLCAoc291cmNlLnN0YXRlLCB0YXJnZXQuc3RhdGUpKToKICAgICAgICBpZiBvbGQuaXNfc3lt'
    'bGluaygpIG9yIG5ldy5pc19zeW1saW5rKCkgb3IgKG9sZC5leGlzdHMoKSBhbmQgbmV3LmV4aXN0cygpKToKICAgICAgICAg'
    'ICAgcmV0dXJuIEZhbHNlCiAgICAgICAgaWYgbmV3LmV4aXN0cygpIGFuZCBub3QgcmVzdW1pbmc6CiAgICAgICAgICAgIHJl'
    'dHVybiBGYWxzZQogICAgICAgIGZvciBwYXRoIGluIChvbGQsIG5ldyk6CiAgICAgICAgICAgIGlmIG5vdCBwYXRoLmV4aXN0'
    'cygpOgogICAgICAgICAgICAgICAgY29udGludWUKICAgICAgICAgICAgaW5mbyA9IHBhdGgubHN0YXQoKQogICAgICAgICAg'
    'ICBpZiBpbmZvLnN0X3VpZCAhPSBvcy5nZXRldWlkKCk6CiAgICAgICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgICAgICAg'
    'ICAgaWYgb2xkID09IHNvdXJjZS5zdGF0ZToKICAgICAgICAgICAgICAgIGlmIG5vdCBzdGF0LlNfSVNSRUcoaW5mby5zdF9t'
    'b2RlKSBvciBpbmZvLnN0X25saW5rICE9IDE6CiAgICAgICAgICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgICAg'
    'IGVsaWYgbm90IHN0YXQuU19JU0RJUihpbmZvLnN0X21vZGUpOgogICAgICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBm'
    'b3Igcm9sZSBpbiBVTklUX1RFTVBMQVRFUzoKICAgICAgICBvbGQgPSBVTklUX0RJUiAvIGdldGF0dHIoc291cmNlLCByb2xl'
    'KQogICAgICAgIG5ldyA9IFVOSVRfRElSIC8gZ2V0YXR0cih0YXJnZXQsIHJvbGUpCiAgICAgICAgaWYgYW55KG9zLnBhdGgu'
    'bGV4aXN0cyh1bml0LndpdGhfbmFtZSh1bml0Lm5hbWUgKyAnLmQnKSkgZm9yIHVuaXQgaW4gKG9sZCwgbmV3KSk6CiAgICAg'
    'ICAgICAgIHJldHVybiBGYWxzZQogICAgICAgIGlmIG9zLnBhdGgubGV4aXN0cyhvbGQpIGFuZCBub3QgbWFuYWdlZF91bml0'
    'KG9sZCwgc291cmNlLCByb2xlKToKICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgaWYgb3MucGF0aC5sZXhpc3Rz'
    'KG5ldykgYW5kIG5vdCAocmVzdW1pbmcgYW5kIG1hbmFnZWRfdW5pdChuZXcsIHRhcmdldCwgcm9sZSkpOgogICAgICAgICAg'
    'ICByZXR1cm4gRmFsc2UKICAgICAgICBmb3IgbGluayBpbiB1bml0X2xpbmtzKG9sZC5uYW1lKToKICAgICAgICAgICAgcmVw'
    'bGFjZW1lbnQgPSBsaW5rLndpdGhfbmFtZShuZXcubmFtZSkKICAgICAgICAgICAgaWYgbm90IGxpbmsuaXNfc3ltbGluaygp'
    'IG9yIGxpbmsucmVzb2x2ZSgpICE9IG9sZDoKICAgICAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgICAgICBpZiBv'
    'cy5wYXRoLmxleGlzdHMocmVwbGFjZW1lbnQpIGFuZCBub3QgKHJlc3VtaW5nIGFuZCByZXBsYWNlbWVudC5pc19zeW1saW5r'
    'KCkgYW5kIHJlcGxhY2VtZW50LnJlc29sdmUoKSA9PSBuZXcpOgogICAgICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAg'
    'ICAgaWYgbm90IHJlc3VtaW5nIGFuZCBhbnkodW5pdF9saW5rcyhuZXcubmFtZSkpOgogICAgICAgICAgICByZXR1cm4gRmFs'
    'c2UKICAgIHJldHVybiBUcnVlCgoKZGVmIHVwZGF0ZV9nZW5lcmF0ZWRfcGF0aHMocm9vdCwgc291cmNlLCB0YXJnZXQpOgog'
    'ICAgIyBUaGVzZSB0aHJlZSBwcml2YXRlIGZpbGVzIGFyZSBnZW5lcmF0ZWQgYnkgdGhpcyBjbGllbnQuIElkZW50aXR5IGFu'
    'ZCBjcmVkZW50aWFsIGZpbGVzIG1vdmUgdW5jaGFuZ2VkLgogICAgcmVwbGFjZW1lbnRzID0gewogICAgICAgICdzdHJvbmdz'
    'd2FuLmNvbmYnOiBbKHN0cihzb3VyY2UucnVudGltZSkgKyAnLycsIHN0cih0YXJnZXQucnVudGltZSkgKyAnLycpXSwKICAg'
    'ICAgICAnY29ubmVjdGlvbi5jb25mJzogWyhzdHIoc291cmNlLnJvb3QpICsgJy8nLCBzdHIodGFyZ2V0LnJvb3QpICsgJy8n'
    'KSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICgnXG4gJyArIHNvdXJjZS5pa2UgKyAnIHsnLCAnXG4gJyArIHRhcmdl'
    'dC5pa2UgKyAnIHsnKSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICgnXG4gICAnICsgc291cmNlLmlrZSArICctbmV0'
    'IHsnLCAnXG4gICAnICsgdGFyZ2V0LmlrZSArICctbmV0IHsnKV0sCiAgICAgICAgJ2Z1bGwtZ3VhcmQubmZ0JzogWygndGFi'
    'bGUgaW5ldCAnICsgc291cmNlLmd1YXJkX3RhYmxlICsgJyB7JywgJ3RhYmxlIGluZXQgJyArIHRhcmdldC5ndWFyZF90YWJs'
    'ZSArICcgeycpLAogICAgICAgICAgICAgICAgICAgICAgICAgICAoJyInICsgc291cmNlLmhvc3QgKyAnIicsICciJyArIHRh'
    'cmdldC5ob3N0ICsgJyInKV0sCiAgICB9CiAgICBmb3IgbmFtZSwgY2hhbmdlcyBpbiByZXBsYWNlbWVudHMuaXRlbXMoKToK'
    'ICAgICAgICBwYXRoID0gcm9vdCAvIG5hbWUKICAgICAgICBpZiBwYXRoLmlzX3N5bWxpbmsoKSBvciBub3QgcGF0aC5pc19m'
    'aWxlKCk6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgYmVmb3JlID0gcGF0aC5yZWFkX3RleHQoKQogICAgICAgIGFm'
    'dGVyID0gYmVmb3JlCiAgICAgICAgZm9yIG9sZCwgbmV3IGluIGNoYW5nZXM6CiAgICAgICAgICAgIGFmdGVyID0gYWZ0ZXIu'
    'cmVwbGFjZShvbGQsIG5ldykKICAgICAgICBpZiBhZnRlciAhPSBiZWZvcmU6CiAgICAgICAgICAgIHdyaXRlKHBhdGgsIGFm'
    'dGVyKQoKCmRlZiBtb3ZlX2lkbGVfbGF5b3V0KHNvdXJjZSwgdGFyZ2V0KToKICAgICIiIkNhbGxlZCB1bmRlciB0aGUgQ0xJ'
    'IG9wZXJhdGlvbiBsb2NrLiBFYWNoIGRpc2sgc3RlcCBjYW4gcmVzdW1lIGFmdGVyIGludGVycnVwdGlvbi4iIiIKICAgIHBl'
    'bmRpbmcgPSB0cmFuc2l0aW9uX2xheW91dHMoKQogICAgaWYgcGVuZGluZyBhbmQgcGVuZGluZyAhPSAoc291cmNlLCB0YXJn'
    'ZXQpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0KPQttC1INCy0YvQv9C+0LvQvdGP0LXRgtGB0Y8g0LTRgNGD0LPQ'
    'vtC5INC/0LXRgNC10L3QvtGBINGE0LDQudC70L7QsiBWUE4uJykKICAgIGlmIG5vdCBwZW5kaW5nIGFuZCBub3QgaGFzX2xh'
    'eW91dChzb3VyY2UpOgogICAgICAgIHVzZV9sYXlvdXQodGFyZ2V0KQogICAgICAgIHJldHVybiBUcnVlCiAgICBpZiBsYXlv'
    'dXRfaW5fdXNlKHNvdXJjZSkgb3IgbGF5b3V0X2luX3VzZSh0YXJnZXQsIGNoZWNrX2Rlc3RpbmF0aW9uPVRydWUpOgogICAg'
    'ICAgIHJldHVybiBGYWxzZQogICAgaWYgbm90IGNhbl9tb3ZlX2ZpbGVzKHNvdXJjZSwgdGFyZ2V0LCBib29sKHBlbmRpbmcp'
    'KToKICAgICAgICBpZiBwZW5kaW5nOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cf0LXRgNC10L3QvtGBINC/'
    '0YDQuNC+0YHRgtCw0L3QvtCy0LvQtdC9INC40Lct0LfQsCDQutC+0L3RhNC70LjQutGC0LAg0YTQsNC50LvQvtCyIFZQTi4n'
    'KQogICAgICAgIHJldHVybiBGYWxzZQogICAgaWYgbm90IHBlbmRpbmc6CiAgICAgICAgd3JpdGUoTEFZT1VUX1RSQU5TQUNU'
    'SU9OLCAndXBncmFkZScgaWYgdGFyZ2V0ID09IENVUlJFTlQgZWxzZSAncm9sbGJhY2snKQoKICAgIGZvciByb2xlIGluIFVO'
    'SVRfVEVNUExBVEVTOgogICAgICAgIG9sZCA9IFVOSVRfRElSIC8gZ2V0YXR0cihzb3VyY2UsIHJvbGUpCiAgICAgICAgbmV3'
    'ID0gVU5JVF9ESVIgLyBnZXRhdHRyKHRhcmdldCwgcm9sZSkKICAgICAgICBpZiBub3Qgb2xkLmV4aXN0cygpOgogICAgICAg'
    'ICAgICBjb250aW51ZQogICAgICAgIGlmIG5vdCBuZXcuZXhpc3RzKCk6CiAgICAgICAgICAgIG5mdCA9IHNodXRpbC53aGlj'
    'aCgnbmZ0Jykgb3IgJy91c3Ivc2Jpbi9uZnQnCiAgICAgICAgICAgIGN1cnJlbnRfcGFuaWMgPSB1bml0X3RleHQoc291cmNl'
    'LCByb2xlLCBwYW5pYz1UcnVlKQogICAgICAgICAgICBsZWdhY3lfcGFuaWMgPSBjdXJyZW50X3BhbmljLnJlcGxhY2UoJ01l'
    'bW9yeU1heD01MTJNJywgJ01lbW9yeU1heD0yNTZNJykKICAgICAgICAgICAgcGFuaWMgPSByb2xlID09ICd1bml0JyBhbmQg'
    'b2xkLnJlYWRfYnl0ZXMoKSBpbiAoY3VycmVudF9wYW5pYy5lbmNvZGUoKSwgbGVnYWN5X3BhbmljLmVuY29kZSgpKQogICAg'
    'ICAgICAgICB3cml0ZShuZXcsIHVuaXRfdGV4dCh0YXJnZXQsIHJvbGUsIG5mdCwgcGFuaWM9cGFuaWMpLCBtb2RlPTBvNjQ0'
    'KQogICAgICAgIGZvciBsaW5rIGluIHVuaXRfbGlua3Mob2xkLm5hbWUpOgogICAgICAgICAgICByZXBsYWNlbWVudCA9IGxp'
    'bmsud2l0aF9uYW1lKG5ldy5uYW1lKQogICAgICAgICAgICBpZiBub3QgcmVwbGFjZW1lbnQuaXNfc3ltbGluaygpOgogICAg'
    'ICAgICAgICAgICAgcmVwbGFjZW1lbnQuc3ltbGlua190byhvcy5wYXRoLnJlbHBhdGgobmV3LCBsaW5rLnBhcmVudCkpCiAg'
    'ICAgICAgICAgIGxpbmsudW5saW5rKCkKICAgICAgICBvbGQudW5saW5rKCkKICAgIGZvciBvbGQsIG5ldyBpbiAoKHNvdXJj'
    'ZS5zdGF0ZSwgdGFyZ2V0LnN0YXRlKSwgKHNvdXJjZS5ydW50aW1lLCB0YXJnZXQucnVudGltZSksIChzb3VyY2Uucm9vdCwg'
    'dGFyZ2V0LnJvb3QpKToKICAgICAgICBpZiBvbGQuZXhpc3RzKCk6CiAgICAgICAgICAgIG9sZC5yZW5hbWUobmV3KQogICAg'
    'dXBkYXRlX2dlbmVyYXRlZF9wYXRocyh0YXJnZXQucm9vdCwgc291cmNlLCB0YXJnZXQpCiAgICBjb21tYW5kKFsnc3lzdGVt'
    'Y3RsJywgJ2RhZW1vbi1yZWxvYWQnXSkKICAgIExBWU9VVF9UUkFOU0FDVElPTi51bmxpbmsoKQogICAgdXNlX2xheW91dCh0'
    'YXJnZXQpCiAgICByZXR1cm4gVHJ1ZQoKCmRlZiBmaW5pc2hfbmFtZV90cmFuc2l0aW9uKCk6CiAgICBwZW5kaW5nID0gdHJh'
    'bnNpdGlvbl9sYXlvdXRzKCkKICAgIGlmIHBlbmRpbmc6CiAgICAgICAgaWYgbm90IG1vdmVfaWRsZV9sYXlvdXQoKnBlbmRp'
    'bmcpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cf0LXRgNC10L3QvtGBINC40LzRkdC9IFZQTiDQtdGJ0ZEg'
    '0L3QtSDQt9Cw0LLQtdGA0YjRkdC9LicpCiAgICBlbGlmIExBWU9VVCA9PSBMRUdBQ1k6CiAgICAgICAgbW92ZV9pZGxlX2xh'
    'eW91dChMRUdBQ1ksIENVUlJFTlQpCgoKZGVmIG1pZ3JhdGVfdW5pdF9tb2RlcygpOgogICAgIiIiTWFrZSBlYXJsaWVyIGdl'
    'bmVyYXRlZCBzZXJ2aWNlIGRlc2NyaXB0aW9ucyByZWFkYWJsZSwgaW5jbHVkaW5nIG9uIGlkbGUgY2xpZW50cy4iIiIKICAg'
    'IGZvciByb2xlIGluIFVOSVRfVEVNUExBVEVTOgogICAgICAgIG5hbWUgPSBnZXRhdHRyKExBWU9VVCwgcm9sZSkKICAgICAg'
    'ICB0cnk6CiAgICAgICAgICAgIGZkID0gb3Mub3BlbihVTklUX0RJUiAvIG5hbWUsIG9zLk9fUkRPTkxZIHwgb3MuT19OT0ZP'
    'TExPVyB8IG9zLk9fTk9OQkxPQ0spCiAgICAgICAgZXhjZXB0IE9TRXJyb3IgYXMgZXJyb3I6CiAgICAgICAgICAgIGlmIGVy'
    'cm9yLmVycm5vIGluIChlcnJuby5FTk9FTlQsIGVycm5vLkVMT09QKToKICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAg'
    'ICAgICAgIHJhaXNlCiAgICAgICAgdHJ5OgogICAgICAgICAgICBpbmZvID0gb3MuZnN0YXQoZmQpCiAgICAgICAgICAgIGlm'
    'IChub3Qgc3RhdC5TX0lTUkVHKGluZm8uc3RfbW9kZSkgb3IgaW5mby5zdF9ubGluayAhPSAxCiAgICAgICAgICAgICAgICAg'
    'ICAgb3IgaW5mby5zdF91aWQgIT0gb3MuZ2V0ZXVpZCgpIG9yIHN0YXQuU19JTU9ERShpbmZvLnN0X21vZGUpICE9IDBvNjAw'
    'KToKICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgICMgQSBsb2NhbCByZXBsYWNlbWVudCBtYXkgY29udGFp'
    'biBjcmVkZW50aWFscy4gT25seSBtaWdyYXRlIG91ciBvd24gdGVtcGxhdGVzLgogICAgICAgICAgICBpZiBpbmZvLnN0X3Np'
    'emUgPCA0MDk2IGFuZCBrbm93bl91bml0KExBWU9VVCwgcm9sZSwgb3MucmVhZChmZCwgNDA5NikpOgogICAgICAgICAgICAg'
    'ICAgb3MuZmNobW9kKGZkLCAwbzY0NCkKICAgICAgICBmaW5hbGx5OgogICAgICAgICAgICBvcy5jbG9zZShmZCkKCgpkZWYg'
    'cGVyc2lzdF9ndWFyZChydWxlcyk6CiAgICAjIEd1YXJkIHBlcnNpc3RlbmNlIHByZWNlZGVzIHN3aXRjaGluZy4gQ2xlYW51'
    'cCBhZnRlciBhIGNyYXNoIG5ldmVyIG9wZW5zIHRoZSBJbnRlcm5ldC4KICAgIG5mdCA9IHNodXRpbC53aGljaCgnbmZ0JykK'
    'ICAgIGlmIG5vdCBuZnQ6CiAgICAgICAgcmFpc2UgRmlsZU5vdEZvdW5kRXJyb3IoJ25mdCcpCiAgICB3cml0ZShST09ULydm'
    'dWxsLWd1YXJkLm5mdCcscnVsZXMpCiAgICB3cml0ZShVTklUX0RJUiAvIEdVQVJEX1VOSVQsIHVuaXRfdGV4dChMQVlPVVQs'
    'ICdndWFyZCcsIG5mdCksIG1vZGU9MG82NDQpCiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywnZGFlbW9uLXJlbG9hZCddKQog'
    'ICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2VuYWJsZScsR1VBUkRfVU5JVF0pCgoKZGVmIGNvbmZpZ3VyZV9zeXN0ZW1fZG5z'
    'KCk6CiAgICBpZiBub3QgZnVsbF9zdGF0ZSgpLmV4aXN0cygpOnJldHVybgogICAgZGF0YT1qc29uLmxvYWRzKGZ1bGxfc3Rh'
    'dGUoKS5yZWFkX3RleHQoKSkKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3ku'
    'bG9hZCgpKToKICAgICAgICByZXN0b3JlX3Jlc29sdmVyX2ZpbGUoZGF0YSkKICAgICAgICBpZiBkYXRhLmdldCgnZG5zX21v'
    'ZGUnKT09J3Jlc29sdmVkX2xpbmsnOgogICAgICAgICAgICBjb21tYW5kKFsncmVzb2x2ZWN0bCcsJ3JldmVydCcsRlVMTF9I'
    'T1NUXSxjaGVjaz1GYWxzZSkKICAgICAgICBkYXRhWydkbnNfbW9kZSddPSdkaXJlY3QnCiAgICAgICAgd3JpdGUoZnVsbF9z'
    'dGF0ZSgpLGpzb24uZHVtcHMoZGF0YSkpCiAgICAgICAgcmV0dXJuCiAgICBpZiBzaHV0aWwud2hpY2goJ3Jlc29sdmVjdGwn'
    'KSBhbmQgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2lzLWFjdGl2ZScsJy0tcXVpZXQnLCdzeXN0ZW1kLXJlc29sdmVkJ10sY2hl'
    'Y2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMDoKICAgICAgICBkYXRhWydkbnNfbW9kZSddPSdyZXNvbHZlZF9saW5rJwogICAg'
    'ICAgIHdyaXRlKGZ1bGxfc3RhdGUoKSxqc29uLmR1bXBzKGRhdGEpKQogICAgICAgIGNvbW1hbmQoWydyZXNvbHZlY3RsJywn'
    'ZG5zJyxGVUxMX0hPU1QsJzE3Mi4yOS4yNDcuMiddKQogICAgICAgIGNvbW1hbmQoWydyZXNvbHZlY3RsJywnZG9tYWluJyxG'
    'VUxMX0hPU1QsJ34uJ10pCiAgICAgICAgY29tbWFuZChbJ3Jlc29sdmVjdGwnLCdkZWZhdWx0LXJvdXRlJyxGVUxMX0hPU1Qs'
    'J3llcyddKQogICAgICAgIGNvbW1hbmQoWydyZXNvbHZlY3RsJywnZmx1c2gtY2FjaGVzJ10sY2hlY2s9RmFsc2UpCiAgICBl'
    'bHNlOgogICAgICAgIHVzZV9yZXNvbHZlcl9maWxlKCkKCgpkZWYgYWN0aXZhdGVfZnVsbChhZGRyZXNzKToKICAgIG9sZF9h'
    'ZGRyZXNzZXMgPSBbYVsnbG9jYWwnXSBmb3IgbGluayBpbiBqc29uLmxvYWRzKGNvbW1hbmQoWydpcCcsJy1qJywnLTQnLCdh'
    'ZGRyJywnc2hvdycsJ3Njb3BlJywnZ2xvYmFsJ10pLnN0ZG91dCkKICAgICAgICAgICAgICAgICAgICAgaWYgbGluay5nZXQo'
    'J2lmbmFtZScpIG5vdCBpbiAoSE9TVCxGVUxMX0hPU1QpCiAgICAgICAgICAgICAgICAgICAgIGZvciBhIGluIGxpbmsuZ2V0'
    'KCdhZGRyX2luZm8nLFtdKSBpZiBhLmdldCgnc2NvcGUnKSA9PSAnZ2xvYmFsJ10KICAgIGlmIG5vdCBmdWxsX3N0YXRlKCku'
    'ZXhpc3RzKCk6CiAgICAgICAgaWYgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJytGVUxMX0hPU1QpLmV4aXN0cygpOgogICAgICAg'
    'ICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Z1bGxfaW50ZXJmYWNlX2NvbGxpc2lvbicpCiAgICAgICAgaWYgY29tbWFuZChb'
    'J2lwJywncm91dGUnLCdzaG93JywndGFibGUnLEZVTExfVEFCTEVdLGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKToKICAg'
    'ICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdmdWxsX3RhYmxlX2NvbGxpc2lvbicpCiAgICAgICAgaWYgY29tbWFuZChb'
    'J2lwJywncm91dGUnLCdzaG93JywndGFibGUnLEFETUlOX1RBQkxFXSxjaGVjaz1GYWxzZSkuc3Rkb3V0LnN0cmlwKCk6CiAg'
    'ICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignYWRtaW5fdGFibGVfY29sbGlzaW9uJykKICAgICAgICBpZiBhbnkoci5n'
    'ZXQoJ3ByaW9yaXR5JykgaW4gKDc5LDgwKSBmb3IgciBpbiBqc29uLmxvYWRzKGNvbW1hbmQoWydpcCcsJy1qJywnLTQnLCdy'
    'dWxlJ10pLnN0ZG91dCkpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Z1bGxfcnVsZV9jb2xsaXNpb24nKQog'
    'ICAgICAgIHdyaXRlKGZ1bGxfc3RhdGUoKSxqc29uLmR1bXBzKHsnYWN0aXZlJzpGYWxzZX0pKQogICAgZnVsbF9uYW1lc3Bh'
    'Y2UoYWRkcmVzcykKICAgIHN0YXJ0X25hbWVzcGFjZV9kbnMoKQogICAgIyBWYWxpZGF0ZSB0aGUgZWdyZXNzIGZpbHRlciBi'
    'ZWZvcmUgaW50ZXJydXB0aW5nIHRoZSBwcmV2aW91cyBWUE4uCiAgICBpZiBub3QgZWdyZXNzX2hlYWx0aCgpOgogICAgICAg'
    'IHJhaXNlIFJ1bnRpbWVFcnJvcignZXN0b25pYV9lZ3Jlc3NfZmFpbGVkJykKICAgIHJ1bGVzID0gZnVsbF9maXJld2FsbCgp'
    'CiAgICAjIFJlcGFpciBtYXkgaW5oZXJpdCBhIGd1YXJkIGZyb20gYW4gb2xkZXIgdmVyc2lvbi4gUmVwbGFjZSBvdXIgdGFi'
    'bGUgaW4KICAgICMgb25lIG5mdCB0cmFuc2FjdGlvbiwgc28gZml4ZXMgYXBwbHkgd2l0aG91dCBvcGVuaW5nIGFuIHVuZ3Vh'
    'cmRlZCB3aW5kb3cuCiAgICByZXBsYWNlbWVudCA9ICgnZGVsZXRlIHRhYmxlIGluZXQgJytGVUxMX0dVQVJEKydcbicgaWYg'
    'ZnVsbF9ndWFyZF9hY3RpdmUoKSBlbHNlICcnKStydWxlcwogICAgY29tbWFuZChbJ25mdCcsJy1jJywnLWYnLCctJ10sZGF0'
    'YT1yZXBsYWNlbWVudCkKICAgIGNvbW1hbmQoWyduZnQnLCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQogICAgcGVyc2lz'
    'dF9ndWFyZChydWxlcykKICAgICMgVGhpcyBjb21tYW5kIHN0b3BzIG9ubHkgdGhpcyBtYW5hZ2VyJ3MgcHJldmlvdXMgWHJh'
    'eSBtb2RlIGFuZCByZW1vdmVzIGl0cyBndWFyZC4KICAgIGNvbW1hbmQoWycvdXNyL2xvY2FsL3NiaW4vdnBuY3RsJyxMQVlP'
    'VVQuY29tbWFuZF9wcmVmaXgrJy1wYXVzZS1tYWluJ10sdGltZW91dD00MCkKICAgIGNvbW1hbmQoWydpcCcsJ3JvdXRlJywn'
    'cmVwbGFjZScsJ3VucmVhY2hhYmxlJywnZGVmYXVsdCcsJ21ldHJpYycsJzMyNzYwJywndGFibGUnLEZVTExfVEFCTEVdKQog'
    'ICAgIyBJbmNsdXNpb24gbW9kZSBuZXZlciBpbnN0YWxscyBhbiBpbnRlcmltIGZ1bGwtZGV2aWNlIFZQTiByb3V0ZSwgZXZl'
    'bgogICAgIyBkdXJpbmcgcmVjb25uZWN0LiBUaGUgY2xhc3NpZmllciByZXRhaW5zIGl0cyBUVU4gZGVmYXVsdCBvciBmYWls'
    'cyBjbG9zZWQuCiAgICBpZiBwb2xpY3kgaXMgTm9uZSBvciBub3QgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKToK'
    'ICAgICAgICBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0JywndmlhJywnMTcyLjI5LjI0Ny4yJywn'
    'ZGV2JyxGVUxMX0hPU1QsJ21ldHJpYycsJzEwJywndGFibGUnLEZVTExfVEFCTEVdKQogICAgY29tbWFuZChbJ2lwJywncnVs'
    'ZScsJ2RlbCcsJ3ByaW9yaXR5JywnODAnLCdsb29rdXAnLEZVTExfVEFCTEVdLGNoZWNrPUZhbHNlKQogICAgZm9yIHJ1bGUg'
    'aW4gKFsncHJpb3JpdHknLCc3OScsJ3RvJyxDTElFTlQrJy8zMicsJ2xvb2t1cCcsJ21haW4nXSwKICAgICAgICAgICAgICAg'
    'ICBbJ3ByaW9yaXR5JywnNzknLCdpaWYnLEZVTExfSE9TVCwnbG9va3VwJywnbWFpbiddKToKICAgICAgICBjb21tYW5kKFsn'
    'aXAnLCdydWxlJywnZGVsJywqcnVsZV0sY2hlY2s9RmFsc2UpCiAgICAgICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2FkZCcs'
    'KnJ1bGVdKQogICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2FkZCcsJ3ByaW9yaXR5JywnODAnLCdsb29rdXAnLEZVTExfVEFC'
    'TEVdKQogICAgY29uZmlndXJlX3N5c3RlbV9kbnMoKQogICAgY2xlYXJfZG5zX21hcHBpbmdzKHByZXZpb3VzX3Zwbj1UcnVl'
    'KQogICAgcmV0aXJlX3ByZXZpb3VzX2Nvbm5lY3Rpb25zKG9sZF9hZGRyZXNzZXMpCiAgICBpZiBwb2xpY3kgaXMgbm90IE5v'
    'bmU6CiAgICAgICAgcG9saWN5LmFwcGx5KCkKICAgIGRuc193YXJuaW5nID0gY2hlY2tfc3lzdGVtX2RucygpCiAgICAjIFRl'
    'c3QgdGhlIGFjdHVhbCBob3N0IHBhdGggYXMgd2VsbCBhcyBuYW1lc3BhY2UgcHJvYmVzIGJlZm9yZSBhbm5vdW5jaW5nIGNv'
    'bm5lY3RlZC4KICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKToK'
    'ICAgICAgICBvYnNlcnZlZCA9IHNlbGVjdGVkX2hvc3RfZWdyZXNzKCkKICAgIGVsc2U6CiAgICAgICAgY2hlY2sgPSBjb21t'
    'YW5kKFsnY3VybCcsJy00JywnLS1ub3Byb3h5JywnJyBpZiBwb2xpY3kgaXMgbm90IE5vbmUgZWxzZSAnKicsJy0tZmFpbCcs'
    'Jy0tc2lsZW50JywnLS1tYXgtdGltZScsJzEwJywqKFsnLS1zb2NrczUtaG9zdG5hbWUnLCcxMjcuMC4wLjE6MTg1NTQnXSBp'
    'ZiBwb2xpY3kgaXMgbm90IE5vbmUgZWxzZSBbXSksJ2h0dHBzOi8vYXBpLmlwaWZ5Lm9yZyddLHRpbWVvdXQ9MTIpCiAgICAg'
    'ICAgb2JzZXJ2ZWQgPSBjaGVjay5zdGRvdXQuc3RyaXAoKQogICAgaWYgb2JzZXJ2ZWQgIT0gJzM4LjE4MC4xNjQuNjcnOgog'
    'ICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignaG9zdF9lZ3Jlc3NfZmFpbGVkJykKICAgIGRhdGE9anNvbi5sb2FkcyhmdWxs'
    'X3N0YXRlKCkucmVhZF90ZXh0KCkpCiAgICBkYXRhWydhY3RpdmUnXT1UcnVlCiAgICB3cml0ZShmdWxsX3N0YXRlKCksanNv'
    'bi5kdW1wcyhkYXRhKSkKICAgIHJldHVybiBkbnNfd2FybmluZwoKCmRlZiBjbGVhbnVwX2Z1bGwocmVsZWFzZT1GYWxzZSk6'
    'CiAgICBnbG9iYWwgRE5TX1BST0NFU1MKICAgIGlmIEROU19QUk9DRVNTIGlzIG5vdCBOb25lIGFuZCBETlNfUFJPQ0VTUy5w'
    'b2xsKCkgaXMgTm9uZToKICAgICAgICBETlNfUFJPQ0VTUy50ZXJtaW5hdGUoKQogICAgICAgIHRyeTpETlNfUFJPQ0VTUy53'
    'YWl0KHRpbWVvdXQ9MykKICAgICAgICBleGNlcHQgc3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZDpETlNfUFJPQ0VTUy5raWxs'
    'KCk7RE5TX1BST0NFU1Mud2FpdCgpCiAgICBETlNfUFJPQ0VTUz1Ob25lCiAgICBrZWVwX2RpcmVjdCA9IG5vdCByZWxlYXNl'
    'IGFuZCBwb2xpY3kgaXMgbm90IE5vbmUgYW5kIHBvbGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSkKICAgIGlmIHBvbGlj'
    'eSBpcyBub3QgTm9uZSBhbmQgbm90IGtlZXBfZGlyZWN0OgogICAgICAgIHBvbGljeS5zdG9wKHJlbGVhc2U9cmVsZWFzZSkK'
    'ICAgIGlmIG5vdCBmdWxsX3N0YXRlKCkuZXhpc3RzKCk6CiAgICAgICAgcmV0dXJuCiAgICBkYXRhPWpzb24ubG9hZHMoZnVs'
    'bF9zdGF0ZSgpLnJlYWRfdGV4dCgpKQogICAgaWYgbm90IGtlZXBfZGlyZWN0OmNvbW1hbmQoWydpcCcsJ3JvdXRlJywnZGVs'
    'JywnZGVmYXVsdCcsJ21ldHJpYycsJzEwJywndGFibGUnLEZVTExfVEFCTEVdLGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChb'
    'J2lwJywnbGluaycsJ2RlbCcsRlVMTF9IT1NUXSxjaGVjaz1GYWxzZSkKICAgICMgT24gZmFpbHVyZTogcmV0YWluIHJvdXRp'
    'bmcsIEROUyBhbmQgdGhlIHBlcnNpc3RlbnQgZ3VhcmQgdW50aWwgZXhwbGljaXQgZGlzY29ubmVjdC4KICAgIGlmIG5vdCBy'
    'ZWxlYXNlOgogICAgICAgIHJldHVybgogICAgcmVzdG9yZV9yZXNvbHZlcl9maWxlKGRhdGEpCiAgICBjb21tYW5kKFsnaXAn'
    'LCdydWxlJywnZGVsJywncHJpb3JpdHknLCc4MCcsJ2xvb2t1cCcsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpCiAgICBjb21t'
    'YW5kKFsnaXAnLCdydWxlJywnZGVsJywncHJpb3JpdHknLCc3OScsJ3RvJyxDTElFTlQrJy8zMicsJ2xvb2t1cCcsJ21haW4n'
    'XSxjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0eScsJzc5JywnaWlmJyxGVUxM'
    'X0hPU1QsJ2xvb2t1cCcsJ21haW4nXSxjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsJ3JvdXRlJywnZmx1c2gnLCd0'
    'YWJsZScsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpCiAgICBmb3Igc2VydmVyIGluICgnMTkyLjE2OC4wLjE2MycsICczOC4x'
    'ODAuMTY0LjY3Jyk6CiAgICAgICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnNzknLCd0bycsc2Vy'
    'dmVyLCdpcHByb3RvJywndGNwJywnZHBvcnQnLCcyMicsJ2xvb2t1cCcsQURNSU5fVEFCTEVdLGNoZWNrPUZhbHNlKQogICAg'
    'Y29tbWFuZChbJ3N5c3RlbWN0bCcsJ2Rpc2FibGUnLCctLW5vdycsR1VBUkRfVU5JVF0sY2hlY2s9RmFsc2UpCiAgICBjb21t'
    'YW5kKFsnbmZ0JywnZGVsZXRlJywndGFibGUnLCdpbmV0JyxGVUxMX0dVQVJEXSxjaGVjaz1GYWxzZSkKICAgIGNsZWFyX2Ru'
    'c19tYXBwaW5ncygpCiAgICBjbGVhcl9kbnNfbWFwcGluZ3MocHJldmlvdXNfdnBuPVRydWUpCiAgICBjb21tYW5kKFsnaXAn'
    'LCdyb3V0ZScsJ2ZsdXNoJywndGFibGUnLEFETUlOX1RBQkxFXSxjaGVjaz1GYWxzZSkKICAgIGZ1bGxfc3RhdGUoKS51bmxp'
    'bmsoKQogICAgY29tbWFuZChbJ3Jlc29sdmVjdGwnLCdmbHVzaC1jYWNoZXMnXSxjaGVjaz1GYWxzZSkgaWYgc2h1dGlsLndo'
    'aWNoKCdyZXNvbHZlY3RsJykgZWxzZSBOb25lCgoKZGVmIGNvbW1hbmQoYXJncywgY2hlY2s9VHJ1ZSwgdGltZW91dD0yMCwg'
    'ZGF0YT1Ob25lLCBlbnY9Tm9uZSk6CiAgICBjcCA9IHN1YnByb2Nlc3MucnVuKFtzdHIoeCkgZm9yIHggaW4gYXJnc10sIGlu'
    'cHV0PWRhdGEsIHRleHQ9VHJ1ZSwgY2FwdHVyZV9vdXRwdXQ9VHJ1ZSwKICAgICAgICAgICAgICAgICAgICAgICAgdGltZW91'
    'dD10aW1lb3V0LCBlbnY9ZW52LCBjaGVjaz1GYWxzZSkKICAgIGlmIGNoZWNrIGFuZCBjcC5yZXR1cm5jb2RlOgogICAgICAg'
    'ICMgQXJndW1lbnRzIG1heSBjb250YWluIGEgQ1NSIHBhdGg7IGRvIG5vdCBwcm9wYWdhdGUgcHJvY2VzcyBvdXRwdXQgdG8g'
    'R1VJL2xvZ3MuCiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdjb21tYW5kX2ZhaWxlZCcpCiAgICByZXR1cm4gY3AKCgpk'
    'ZWYgaW5zaWRlKGFyZ3MsICoqa3dhcmdzKToKICAgIHJldHVybiBjb21tYW5kKFsnaXAnLCAnbmV0bnMnLCAnZXhlYycsIE5T'
    'LCAqYXJnc10sICoqa3dhcmdzKQoKCmRlZiB3cml0ZShwYXRoLCB2YWx1ZSwgKiwgbW9kZT0wbzYwMCk6CiAgICBwYXRoLnBh'
    'cmVudC5ta2RpcihwYXJlbnRzPVRydWUsIG1vZGU9MG83MDAsIGV4aXN0X29rPVRydWUpCiAgICBmZCwgdGVtcG9yYXJ5ID0g'
    'dGVtcGZpbGUubWtzdGVtcChwcmVmaXg9Jy4nICsgcGF0aC5uYW1lICsgJy4nLCBkaXI9cGF0aC5wYXJlbnQpCiAgICB0cnk6'
    'CiAgICAgICAgd2l0aCBvcy5mZG9wZW4oZmQsICd3JykgYXMgc3RyZWFtOgogICAgICAgICAgICBzdHJlYW0ud3JpdGUodmFs'
    'dWUpCiAgICAgICAgICAgIHN0cmVhbS5mbHVzaCgpCiAgICAgICAgICAgIG9zLmZjaG1vZChmZCwgbW9kZSkKICAgICAgICBv'
    'cy5yZXBsYWNlKHRlbXBvcmFyeSwgcGF0aCkKICAgIGZpbmFsbHk6CiAgICAgICAgUGF0aCh0ZW1wb3JhcnkpLnVubGluayht'
    'aXNzaW5nX29rPVRydWUpCgoKZGVmIHNhdmVkKCk6CiAgICB0cnk6CiAgICAgICAgcmV0dXJuIGpzb24ubG9hZHMoU1RBVEUu'
    'cmVhZF90ZXh0KCkpCiAgICBleGNlcHQgKE9TRXJyb3IsIFZhbHVlRXJyb3IpOgogICAgICAgIHJldHVybiB7fQoKCmRlZiBz'
    'dGFnZShwaGFzZSwgbWVzc2FnZSwgcHJvZ3Jlc3MsICoqZmllbGRzKToKICAgIGRhdGEgPSB7KipzYXZlZCgpLCAncGhhc2Un'
    'OiBwaGFzZSwgJ21lc3NhZ2UnOiBtZXNzYWdlLCAncHJvZ3Jlc3MnOiBwcm9ncmVzcywKICAgICAgICAgICAgJ3VwZGF0ZWQn'
    'OiBpbnQodGltZS50aW1lKCkpLCAnaGVhcnRiZWF0JzogdGltZS5tb25vdG9uaWMoKSwgKipmaWVsZHN9CiAgICB3cml0ZShT'
    'VEFURSwganNvbi5kdW1wcyhkYXRhLCBlbnN1cmVfYXNjaWk9RmFsc2UpKQogICAgaWYgc3VwcG9ydF9hcGkgaXMgbm90IE5v'
    'bmU6CiAgICAgICAgdHJ5OnN1cHBvcnRfYXBpLnJlY29yZChST09ULHdyaXRlLGRhdGEpCiAgICAgICAgZXhjZXB0IChPU0Vy'
    'cm9yLFZhbHVlRXJyb3IsVHlwZUVycm9yKTpwYXNzCgoKZGVmIHNlbGVjdGVkX3JvdXRlKCk6CiAgICB0cnk6dmFsdWU9anNv'
    'bi5sb2FkcygoUk9PVC8nc2VsZWN0aW9uLmpzb24nKS5yZWFkX3RleHQoKSkuZ2V0KCdyb3V0ZScsJ2F1dG8nKQogICAgZXhj'
    'ZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsQXR0cmlidXRlRXJyb3IpOnZhbHVlPSdhdXRvJwogICAgcmV0dXJuIHZhbHVlIGlm'
    'IHZhbHVlIGluIHsnYXV0bycsKihjWydpZCddIGZvciBjIGluIENBTkRJREFURVMpfSBlbHNlICdhdXRvJwoKCmRlZiBzZWxl'
    'Y3Rfcm91dGUodmFsdWUpOgogICAgaWYgdmFsdWUgbm90IGluIHsnYXV0bycsKihjWydpZCddIGZvciBjIGluIENBTkRJREFU'
    'RVMpfTpyYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3Ri9C5INC80LDRgNGI0YDRg9GCLicpCiAgICB3cml0'
    'ZShST09ULydzZWxlY3Rpb24uanNvbicsanNvbi5kdW1wcyh7J3JvdXRlJzp2YWx1ZX0pKQoKCmRlZiByb3V0ZV9jaG9pY2Vz'
    'KCk6CiAgICByYW5raW5nPXJhbmtfYXBpLlJhbmtpbmcoUk9PVC8ncmFua2luZy5qc29uJyxbY1snaWQnXSBmb3IgYyBpbiBD'
    'QU5ESURBVEVTXSkgaWYgcmFua19hcGkgZWxzZSBOb25lCiAgICBvcmRlcj1yYW5raW5nLmNhbmRpZGF0ZXMoKSBpZiByYW5r'
    'aW5nIGFuZCByYW5raW5nLmxvYWQoKSBlbHNlIFtdCiAgICByZXR1cm4geydzZWxlY3RlZCc6c2VsZWN0ZWRfcm91dGUoKSwn'
    'Y2hvaWNlcyc6W3snaWQnOmNbJ2lkJ10sJ2xhYmVsJzpjWydsYWJlbCddfSBmb3IgYyBpbiBDQU5ESURBVEVTXSwKICAgICAg'
    'ICAgICAgJ29yZGVyJzpvcmRlciwnZW50cmllcyc6cmFua2luZy5kYXRhWydlbnRyaWVzJ10gaWYgb3JkZXIgZWxzZSB7fX0K'
    'CgpkZWYgc3RhdHVzKCk6CiAgICBkYXRhID0gc2F2ZWQoKQogICAgcnVubmluZyA9IGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAn'
    'aXMtYWN0aXZlJywgJy0tcXVpZXQnLCBVTklUXSwgY2hlY2s9RmFsc2UsIHRpbWVvdXQ9MikucmV0dXJuY29kZSA9PSAwCiAg'
    'ICBpZiBkYXRhLmdldCgncGhhc2UnKSA9PSAnY29ubmVjdGVkJyBhbmQgKG5vdCBydW5uaW5nIG9yIHRpbWUubW9ub3Rvbmlj'
    'KCktZGF0YS5nZXQoJ2hlYXJ0YmVhdCcsIDApID4gOTApOgogICAgICAgIGRhdGEudXBkYXRlKHBoYXNlPSdpbnRlcnJ1cHRl'
    'ZCcsIG1lc3NhZ2U9J9Ch0L7QtdC00LjQvdC10L3QuNC1INC+0YHRgtCw0L3QvtCy0LjQu9C+0YHRjC4g0J/RgNC+0LLQtdGA'
    '0YzRgtC1INGB0L7RgdGC0L7Rj9C90LjQtSDQt9Cw0YnQuNGC0Ysg0Lgg0L3QsNC20LzQuNGC0LUgwqvQn9C+0YfQuNC90LjR'
    'gtGMwrsuJywgYWN0aXZlPUZhbHNlKQogICAgcHVibGljID0ge2tleTogZGF0YVtrZXldIGZvciBrZXkgaW4gKCdwaGFzZScs'
    'ICdtZXNzYWdlJywgJ3Byb2dyZXNzJywgJ2FjdGl2ZScsICd1cGRhdGVkJywgJ21ldHJpY3MnLAogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgJ3Njb3BlJywgJ3NpbmNlJywgJ3JldHJ5JywgJ2Vycm9yX2NvZGUnLCAncGF0aCcp'
    'IGlmIGtleSBpbiBkYXRhfQogICAgdG9rZW5faW5mbyA9IHRva2VuX3N0YXR1cygpCiAgICByZXR1cm4geydwaGFzZSc6ICdv'
    'ZmYnLCAnbWVzc2FnZSc6ICgn0KLQvtC60LXQvSDRgdC+0YXRgNCw0L3RkdC9LiDQndCw0LbQvNC40YLQtSDCq9Cf0L7QtNC6'
    '0LvRjtGH0LjRgtGMwrsuJyBpZiB0b2tlbl9pbmZvWydoYXNfdG9rZW4nXSBlbHNlICfQktCy0LXQtNC40YLQtSDQuCDQv9C+'
    '0LTRgtCy0LXRgNC00LjRgtC1INGC0L7QutC10L0g0LrQu9C40LXQvdGC0LAuJyksCiAgICAgICAgICAgICdwcm9ncmVzcyc6'
    'IDAsICdhY3RpdmUnOiBGYWxzZSwgKipwdWJsaWMsICdydW5uaW5nJzogcnVubmluZywgJ3BhbmljJzpwYW5pY19lbmFibGVk'
    'KCksCiAgICAgICAgICAgICoqdG9rZW5faW5mbywgKipkZXZpY2Vfc3RhdHVzKCksICdiaWxsaW5nJzogYmlsbGluZ19zdGF0'
    'dXMoKSwgJ3JvdXRlcyc6cm91dGVfY2hvaWNlcygpLCAnaXNvbGF0ZWQnOiBGYWxzZSwgJ2Z1bGxfZGV2aWNlJzogcG9saWN5'
    'IGlzIE5vbmUgb3Igbm90IHBvbGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSksICdndWFyZCc6IGZ1bGxfZ3VhcmRfYWN0'
    'aXZlKCksICdwcm90b2NvbCc6ICdJS0V2MiDihpIg0K3RgdGC0L7QvdC40Y8nfQoKCkBjb250ZXh0bGliLmNvbnRleHRtYW5h'
    'Z2VyCmRlZiBuYW1lc3BhY2UoKToKICAgIGJlZm9yZSA9IG9zLm9wZW4oJy9wcm9jL3NlbGYvbnMvbmV0Jywgb3MuT19SRE9O'
    'TFkpCiAgICB0YXJnZXQgPSBvcy5vcGVuKCcvcnVuL25ldG5zLycrTlMsIG9zLk9fUkRPTkxZKQogICAgdHJ5OgogICAgICAg'
    'IG9zLnNldG5zKHRhcmdldCwgb3MuQ0xPTkVfTkVXTkVUKQogICAgICAgIHlpZWxkCiAgICBmaW5hbGx5OgogICAgICAgIG9z'
    'LnNldG5zKGJlZm9yZSwgb3MuQ0xPTkVfTkVXTkVUKQogICAgICAgIG9zLmNsb3NlKHRhcmdldCkKICAgICAgICBvcy5jbG9z'
    'ZShiZWZvcmUpCgoKZGVmIHBoeXNpY2FsX3JvdXRlKCk6CiAgICByb3V0ZXMgPSBqc29uLmxvYWRzKGNvbW1hbmQoWydpcCcs'
    'ICctaicsICctNCcsICdyb3V0ZScsICdzaG93JywgJ3RhYmxlJywgJ21haW4nLCAnZGVmYXVsdCddKS5zdGRvdXQpCiAgICBj'
    'YW5kaWRhdGVzID0gW3IgZm9yIHIgaW4gcm91dGVzIGlmIHIuZ2V0KCdkZXYnKSBhbmQKICAgICAgICAgICAgICAgICAgbm90'
    'IHJbJ2RldiddLnN0YXJ0c3dpdGgoKCd0dW4nLCAneHJheScsICd3ZycsICdldm4tJykpXQogICAgaWYgbm90IGNhbmRpZGF0'
    'ZXM6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdub19waHlzaWNhbF9yb3V0ZScpCiAgICByb3V0ZSA9IG1pbihjYW5k'
    'aWRhdGVzLCBrZXk9bGFtYmRhIHI6ICgwIGlmIHIuZ2V0KCdnYXRld2F5JykgZWxzZSAxLCByLmdldCgnbWV0cmljJywgMCkp'
    'KQogICAgaWYgbm90IHJlLmZ1bGxtYXRjaChyJ1tBLVphLXowLTlfLjotXXsxLDE1fScsIHJvdXRlWydkZXYnXSk6CiAgICAg'
    'ICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnZhbGlkX2ludGVyZmFjZScpCiAgICBpZiByb3V0ZS5nZXQoJ2dhdGV3YXknKToK'
    'ICAgICAgICBpcGFkZHJlc3MuSVB2NEFkZHJlc3Mocm91dGVbJ2dhdGV3YXknXSkKICAgIHJldHVybiByb3V0ZQoKCmRlZiBo'
    'b3N0X3J1bGVzKGlmYWNlLCBwcmV2aW91c19mb3J3YXJkPVRydWUpOgogICAgIyBTY29wZSBldmVyeSBuZXcgZm9yd2FyZGlu'
    'Zy9OQVQgcnVsZSB0byBvdXIgb25lIGludGVyZmFjZSBhbmQgdGhlIGNvbmZpZ3VyZWQgaW5ncmVzcyBhZGRyZXNzLgogICAg'
    'cHJlc2VydmVfZGlzYWJsZWQgPSAnJyBpZiBwcmV2aW91c19mb3J3YXJkIGVsc2UgJycnICBpaWZuYW1lICJ3YXlkcm9pZDAi'
    'IG1ldGEgbmZwcm90byBpcHY0IGFjY2VwdAogIG9pZm5hbWUgIndheWRyb2lkMCIgbWV0YSBuZnByb3RvIGlwdjQgY3Qgc3Rh'
    'dGUgZXN0YWJsaXNoZWQscmVsYXRlZCBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBkcm9wJycnCiAgICByZXR1cm4gZicn'
    'J3RhYmxlIGluZXQge05GVH0ge3sKIGNoYWluIGZvcndhcmQge3sKICB0eXBlIGZpbHRlciBob29rIGZvcndhcmQgcHJpb3Jp'
    'dHkgLTIwOyBwb2xpY3kgYWNjZXB0OwogIGlpZm5hbWUgIntIT1NUfSIgaXAgZGFkZHIge3sge1NFUlZFUn0gfX0gdWRwIGRw'
    'b3J0IHtJS0VfUE9SVH0gYWNjZXB0CiAgaWlmbmFtZSAie0hPU1R9IiBpcCBzYWRkciB7Q0xJRU5UfSBpcCBkYWRkciAzOC4x'
    'ODAuMTY0LjY3IHVkcCBkcG9ydCA0NDMgYWNjZXB0CiAgaWlmbmFtZSAie0hPU1R9IiBpcCBzYWRkciB7Q0xJRU5UfSBpcCBk'
    'YWRkciAzOC4xODAuMTY0LjY3IHRjcCBkcG9ydCB7eyAyNDU3MSwgMjQ1NzggfX0gYWNjZXB0CiAgaWlmbmFtZSAie0hPU1R9'
    'IiBpcCBzYWRkciB7Q0xJRU5UfSBpcCBkYWRkciAxOTUuMjA5LjIxMS4xNjMgdGNwIGRwb3J0IDI0NTc5IGFjY2VwdAogIGlp'
    'Zm5hbWUgIntIT1NUfSIgaXAgZGFkZHIge3sge1NFUlZFUn0gfX0gdGNwIGRwb3J0IDg0NDMgYWNjZXB0CiAgaWlmbmFtZSAi'
    'e0hPU1R9IiBkcm9wCiAgb2lmbmFtZSAie0hPU1R9IiBpcCBzYWRkciB7eyB7U0VSVkVSfSwgMzguMTgwLjE2NC42NyB9fSBj'
    'dCBzdGF0ZSBlc3RhYmxpc2hlZCxyZWxhdGVkIGFjY2VwdAogIG9pZm5hbWUgIntIT1NUfSIgZHJvcAp7cHJlc2VydmVfZGlz'
    'YWJsZWR9CiB9fQogY2hhaW4gbmF0IHt7CiAgdHlwZSBuYXQgaG9vayBwb3N0cm91dGluZyBwcmlvcml0eSBzcmNuYXQ7IHBv'
    'bGljeSBhY2NlcHQ7CiAgaXAgc2FkZHIge0NMSUVOVH0gb2lmbmFtZSAie2lmYWNlfSIgbWFzcXVlcmFkZQogfX0KfX0nJycK'
    'CgpkZWYgc2V0dXBfbmV0d29yaygpOgogICAgcm91dGUgPSBwaHlzaWNhbF9yb3V0ZSgpCiAgICAjIFJlZnVzZSBuYW1lL2Fk'
    'ZHJlc3MgY29sbGlzaW9ucyByYXRoZXIgdGhhbiByZXB1cnBvc2luZyBhbm90aGVyIGFwcGxpY2F0aW9uJ3MgcmVzb3VyY2Vz'
    'LgogICAgaWYgUGF0aCgnL3J1bi9uZXRucy8nK05TKS5leGlzdHMoKSBvciBQYXRoKCcvc3lzL2NsYXNzL25ldC8nK0hPU1Qp'
    'LmV4aXN0cygpIG9yIChQYXRoKCcvZXRjL25ldG5zJykvTlMpLmV4aXN0cygpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJv'
    'cigndGVzdF9uYW1lc3BhY2VfZXhpc3RzJykKICAgIGlmIGNvbW1hbmQoWydpcCcsICctNCcsICdyb3V0ZScsICdzaG93Jywg'
    'J3RhYmxlJywgc3RyKFRBQkxFKV0sIGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKToKICAgICAgICByYWlzZSBSdW50aW1l'
    'RXJyb3IoJ3Rlc3RfdGFibGVfaW5fdXNlJykKICAgIGlmIGFueShORVRXT1JLIGluIGxpbmUgZm9yIGxpbmUgaW4gY29tbWFu'
    'ZChbJ2lwJywgJy00JywgJ3JvdXRlJywgJ3Nob3cnLCAndGFibGUnLCAnYWxsJ10pLnN0ZG91dC5zcGxpdGxpbmVzKCkpOgog'
    'ICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigndGVzdF9uZXR3b3JrX2luX3VzZScpCiAgICBvbGRfZm9yd2FyZCA9IFBhdGgo'
    'Jy9wcm9jL3N5cy9uZXQvaXB2NC9pcF9mb3J3YXJkJykucmVhZF90ZXh0KCkuc3RyaXAoKQogICAgIyBSZWNvcmQgb3duZXJz'
    'aGlwIGJlZm9yZSBjcmVhdGluZyBhbnl0aGluZzogY2xlYW51cCBpcyB2YWxpZCBhZnRlciBldmVyeSBwYXJ0aWFsIHN0ZXAu'
    'CiAgICB1cGxpbmsgPSBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvY29uZicpL3JvdXRlWydkZXYnXS8nZm9yd2FyZGluZycK'
    'ICAgIHdyaXRlKFJPT1QvJ25ldHdvcmsuanNvbicsIGpzb24uZHVtcHMoeydmb3J3YXJkJzogb2xkX2ZvcndhcmQsICdpbnRl'
    'cmZhY2UnOiByb3V0ZVsnZGV2J10sICd1cGxpbmtfZm9yd2FyZCc6IHVwbGluay5yZWFkX3RleHQoKS5zdHJpcCgpfSkpCiAg'
    'ICBjb21tYW5kKFsnaXAnLCAnbmV0bnMnLCAnYWRkJywgTlNdKQogICAgd3JpdGUoUGF0aCgnL2V0Yy9uZXRucycpL05TLydy'
    'ZXNvbHYuY29uZicsICduYW1lc2VydmVyIDEuMS4xLjFcbm5hbWVzZXJ2ZXIgOS45LjkuOVxub3B0aW9ucyB0aW1lb3V0OjIg'
    'YXR0ZW1wdHM6MlxuJykKICAgICMgbnNzLXJlc29sdmUgdGFsa3MgdG8gdGhlIGhvc3QgZGFlbW9uIG92ZXIgYSBVbml4IHNv'
    'Y2tldCBldmVuIGluc2lkZSBuZXRucy4KICAgIG5zcz1QYXRoKCcvZXRjL25zc3dpdGNoLmNvbmYnKS5yZWFkX3RleHQoKQog'
    'ICAgbnNzPXJlLnN1YihyJ15ob3N0czouKiQnLCAnaG9zdHM6IGZpbGVzIGRucycsIG5zcywgZmxhZ3M9cmUuTSkKICAgIHdy'
    'aXRlKFBhdGgoJy9ldGMvbmV0bnMnKS9OUy8nbnNzd2l0Y2guY29uZicsIG5zcykKICAgIGNvbW1hbmQoWydpcCcsICdsaW5r'
    'JywgJ2FkZCcsIEhPU1QsICd0eXBlJywgJ3ZldGgnLCAncGVlcicsICduYW1lJywgUEVFUl0pCiAgICBjb21tYW5kKFsnaXAn'
    'LCAnbGluaycsICdzZXQnLCBQRUVSLCAnbmV0bnMnLCBOU10pCiAgICBjb21tYW5kKFsnaXAnLCAnYWRkcicsICdhZGQnLCBH'
    'QVRFV0FZKycvMzAnLCAnZGV2JywgSE9TVF0pCiAgICBjb21tYW5kKFsnaXAnLCAnbGluaycsICdzZXQnLCBIT1NULCAndXAn'
    'XSkKICAgIGluc2lkZShbJ2lwJywgJ2FkZHInLCAnYWRkJywgQ0xJRU5UKycvMzAnLCAnZGV2JywgUEVFUl0pCiAgICBpbnNp'
    'ZGUoWydpcCcsICdsaW5rJywgJ3NldCcsIFBFRVIsICd1cCddKQogICAgaW5zaWRlKFsnaXAnLCAnbGluaycsICdzZXQnLCAn'
    'bG8nLCAndXAnXSkKICAgIGluc2lkZShbJ2lwJywgJ3JvdXRlJywgJ2FkZCcsICdkZWZhdWx0JywgJ3ZpYScsIEdBVEVXQVld'
    'KQogICAgIyBBIHJlY29ubmVjdCBjcmVhdGVzIGEgTkVXIFRDUCBzb2NrZXQgYWZ0ZXIgSUtFIGluc3RhbGxzIGl0cyBkZWZh'
    'dWx0IHJvdXRlLgogICAgIyBLZWVwIHRoZSByZWxheSBzb2NrZXQgb24gdGhlIG5hbWVzcGFjZSB1cGxpbmsgd2l0aCB0aGUg'
    'cGh5c2ljYWwgdmV0aCBzb3VyY2U7CiAgICAjIG90aGVyd2lzZSBzb3VyY2Ugc2VsZWN0aW9uIGdpdmVzIGl0IHRoZSBWUE4g'
    'VklQIGFuZCB0dW5uZWxzIGl0IGludG8gaXRzZWxmLgogICAgaWYgQUNUSVZFLmdldCgndHJhbnNwb3J0X2FkZHJlc3MnKToK'
    'ICAgICAgICBpbnNpZGUoWydpcCcsJ3J1bGUnLCdhZGQnLCdwcmlvcml0eScsJzg5JywndG8nLEFDVElWRVsndHJhbnNwb3J0'
    'X2FkZHJlc3MnXSsnLzMyJywKICAgICAgICAgICAgICAgICdpcHByb3RvJywndGNwJywnZHBvcnQnLHN0cihBQ1RJVkVbJ3Ry'
    'YW5zcG9ydF9wb3J0J10pLCdsb29rdXAnLCdtYWluJ10pCiAgICB2aWFfYXJncyA9IFsndmlhJywgcm91dGVbJ2dhdGV3YXkn'
    'XV0gaWYgcm91dGUuZ2V0KCdnYXRld2F5JykgZWxzZSBbXQogICAgY29tbWFuZChbJ2lwJywgJ3JvdXRlJywgJ2FkZCcsICd0'
    'YWJsZScsIHN0cihUQUJMRSksICdkZWZhdWx0JywgKnZpYV9hcmdzLCAnZGV2Jywgcm91dGVbJ2RldiddXSkKICAgIGZvciBh'
    'ZGRyZXNzIGluIEVORFBPSU5UUzoKICAgICAgICBjb21tYW5kKFsnaXAnLCAncnVsZScsICdhZGQnLCAncHJpb3JpdHknLCBz'
    'dHIoUFJJT1JJVFkpLCAnZnJvbScsIENMSUVOVCsnLzMyJywKICAgICAgICAgICAgICAgICAndG8nLCBhZGRyZXNzKycvMzIn'
    'LCAnbG9va3VwJywgc3RyKFRBQkxFKV0pCiAgICBydWxlcyA9IGhvc3RfcnVsZXMocm91dGVbJ2RldiddLCBwcmV2aW91c19m'
    'b3J3YXJkPW9sZF9mb3J3YXJkID09ICcxJykKICAgIGNvbW1hbmQoWyduZnQnLCAnLWMnLCAnLWYnLCAnLSddLCBkYXRhPXJ1'
    'bGVzKQogICAgY29tbWFuZChbJ25mdCcsICctZicsICctJ10sIGRhdGE9cnVsZXMpCiAgICAjIFBlci1pbnRlcmZhY2UgZm9y'
    'd2FyZGluZyBhdm9pZHMgaXBfZm9yd2FyZCdzIGdsb2JhbCBkZWZhdWx0cyByZXNldC4KICAgIChQYXRoKCcvcHJvYy9zeXMv'
    'bmV0L2lwdjQvY29uZicpL0hPU1QvJ2ZvcndhcmRpbmcnKS53cml0ZV90ZXh0KCcxXG4nKQogICAgdXBsaW5rLndyaXRlX3Rl'
    'eHQoJzFcbicpCiAgICBhdmFpbCA9IFBhdGgoJy9wcm9jL3N5cy9uZXQvaXB2NC90Y3BfYXZhaWxhYmxlX2Nvbmdlc3Rpb25f'
    'Y29udHJvbCcpCiAgICBpZiBhdmFpbC5pc19maWxlKCkgYW5kICdiYnInIGluIGF2YWlsLnJlYWRfdGV4dCgpLnNwbGl0KCk6'
    'CiAgICAgICAgaW5zaWRlKFsnc3lzY3RsJywnLXF3JywnbmV0LmlwdjQudGNwX2Nvbmdlc3Rpb25fY29udHJvbD1iYnInXSxj'
    'aGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsJ2xpbmsnLCdzZXQnLEhPU1QsJ3R4cXVldWVsZW4nLCc0MDk2J10sY2hl'
    'Y2s9RmFsc2UpCiAgICBpbnNpZGUoWydpcCcsJ2xpbmsnLCdzZXQnLFBFRVIsJ3R4cXVldWVsZW4nLCc0MDk2J10sY2hlY2s9'
    'RmFsc2UpCiAgICBpbnNpZGUoWyd0YycsJ3FkaXNjJywncmVwbGFjZScsJ2RldicsUEVFUiwncm9vdCcsJ2ZxJ10sY2hlY2s9'
    'RmFsc2UpCgoKZGVmIGNsZWFudXAoKToKICAgIGNsZWFudXBfZnVsbCgpCiAgICAjIEFuIHVub3duZWQgbmFtZXNwYWNlL3Rh'
    'YmxlIG11c3QgbmV2ZXIgYmUgZGVsZXRlZCBieSBhIGdlbmVyaWMgY2xlYW51cCBjYWxsLgogICAgaWYgbm90IChST09ULydu'
    'ZXR3b3JrLmpzb24nKS5leGlzdHMoKToKICAgICAgICByZXR1cm4KICAgIGRhdGEgPSBqc29uLmxvYWRzKChST09ULyduZXR3'
    'b3JrLmpzb24nKS5yZWFkX3RleHQoKSkKICAgIGNvbW1hbmQoWyduZnQnLCAnZGVsZXRlJywgJ3RhYmxlJywgJ2luZXQnLCBO'
    'RlRdLCBjaGVjaz1GYWxzZSkKICAgIGZvciBhZGRyZXNzIGluICgqRU5EUE9JTlRTLCAqTEVHQUNZX0VORFBPSU5UUyk6CiAg'
    'ICAgICAgY29tbWFuZChbJ2lwJywgJ3J1bGUnLCAnZGVsJywgJ3ByaW9yaXR5Jywgc3RyKFBSSU9SSVRZKSwgJ2Zyb20nLCBD'
    'TElFTlQrJy8zMicsCiAgICAgICAgICAgICAgICAgJ3RvJywgYWRkcmVzcysnLzMyJywgJ2xvb2t1cCcsIHN0cihUQUJMRSld'
    'LCBjaGVjaz1GYWxzZSkKICAgIGZvciBhZGRyZXNzIGluIGRhdGEuZ2V0KCdtZWFzdXJlbWVudF9pcHMnLCBbXSk6CiAgICAg'
    'ICAgaWYgaXBhZGRyZXNzLmlwX2FkZHJlc3MoYWRkcmVzcykuaXNfZ2xvYmFsOgogICAgICAgICAgICBjb21tYW5kKFsnaXAn'
    'LCAncnVsZScsICdkZWwnLCAncHJpb3JpdHknLCAnMTExJywgJ2Zyb20nLCBDTElFTlQrJy8zMicsICd0bycsIGFkZHJlc3Mr'
    'Jy8zMicsICdsb29rdXAnLCBzdHIoVEFCTEUpXSwgY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnaXAnLCAncm91dGUnLCAn'
    'Zmx1c2gnLCAndGFibGUnLCBzdHIoVEFCTEUpXSwgY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnaXAnLCAnbmV0bnMnLCAn'
    'ZGVsJywgTlNdLCBjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsICdsaW5rJywgJ2RlbCcsIEhPU1RdLCBjaGVjaz1G'
    'YWxzZSkKICAgIGlmICd1cGxpbmtfZm9yd2FyZCcgaW4gZGF0YToKICAgICAgICBwYXRoID0gUGF0aCgnL3Byb2Mvc3lzL25l'
    'dC9pcHY0L2NvbmYnKS9kYXRhWydpbnRlcmZhY2UnXS8nZm9yd2FyZGluZycKICAgICAgICBpZiBwYXRoLmV4aXN0cygpOgog'
    'ICAgICAgICAgICBwYXRoLndyaXRlX3RleHQoZGF0YVsndXBsaW5rX2ZvcndhcmQnXSsnXG4nKQogICAgZWxpZiBkYXRhLmdl'
    'dCgnZm9yd2FyZCcpID09ICcwJyBhbmQgUGF0aCgnL3Byb2Mvc3lzL25ldC9pcHY0L2lwX2ZvcndhcmQnKS5yZWFkX3RleHQo'
    'KS5zdHJpcCgpID09ICcxJzoKICAgICAgICBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvaXBfZm9yd2FyZCcpLndyaXRlX3Rl'
    'eHQoJzBcbicpCiAgICAoUGF0aCgnL2V0Yy9uZXRucycpL05TLydyZXNvbHYuY29uZicpLnVubGluayhtaXNzaW5nX29rPVRy'
    'dWUpCiAgICAoUGF0aCgnL2V0Yy9uZXRucycpL05TLyduc3N3aXRjaC5jb25mJykudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkK'
    'ICAgIHdpdGggY29udGV4dGxpYi5zdXBwcmVzcyhPU0Vycm9yKToKICAgICAgICAoUGF0aCgnL2V0Yy9uZXRucycpL05TKS5y'
    'bWRpcigpCiAgICAoUk9PVC8nbmV0d29yay5qc29uJykudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKCgoKCmRlZiB0bHNfcmVx'
    'dWVzdChhZGRyZXNzLCBwYXRoLCBib2R5PU5vbmUsIGNsaWVudD1GYWxzZSwgdGltZW91dD04LCBpZGVudGl0eT1TRVJWRVIp'
    'OgogICAgY29udGV4dCA9IHNzbC5jcmVhdGVfZGVmYXVsdF9jb250ZXh0KGNhZGF0YT1QSU5ORURfQ0EpCiAgICBpZiBjbGll'
    'bnQ6CiAgICAgICAgY29udGV4dC5sb2FkX2NlcnRfY2hhaW4oc3RyKFJPT1QvJ2NsaWVudC5wZW0nKSwgc3RyKFJPT1QvJ2Ns'
    'aWVudC1rZXkucGVtJykpCiAgICBzb2NrID0gc29ja2V0LmNyZWF0ZV9jb25uZWN0aW9uKChhZGRyZXNzLCA4NDQzKSwgdGlt'
    'ZW91dD10aW1lb3V0KQogICAgdHJ5OgogICAgICAgIHRscyA9IGNvbnRleHQud3JhcF9zb2NrZXQoc29jaywgc2VydmVyX2hv'
    'c3RuYW1lPWlkZW50aXR5KQogICAgZXhjZXB0IEJhc2VFeGNlcHRpb246CiAgICAgICAgc29jay5jbG9zZSgpCiAgICAgICAg'
    'cmFpc2UKICAgIGNvbm5lY3Rpb24gPSBodHRwLmNsaWVudC5IVFRQQ29ubmVjdGlvbihhZGRyZXNzLCA4NDQzLCB0aW1lb3V0'
    'PXRpbWVvdXQpCiAgICBjb25uZWN0aW9uLnNvY2sgPSB0bHMKICAgIGVuY29kZWQgPSBqc29uLmR1bXBzKGJvZHksIHNlcGFy'
    'YXRvcnM9KCcsJywgJzonKSkuZW5jb2RlKCkgaWYgYm9keSBpcyBub3QgTm9uZSBlbHNlIE5vbmUKICAgIHRyeToKICAgICAg'
    'ICBjb25uZWN0aW9uLnJlcXVlc3QoJ1BPU1QnIGlmIGJvZHkgaXMgbm90IE5vbmUgZWxzZSAnR0VUJywgcGF0aCwgYm9keT1l'
    'bmNvZGVkLAogICAgICAgICAgICAgICAgICAgICAgICAgICBoZWFkZXJzPXsnQ29udGVudC1UeXBlJzogJ2FwcGxpY2F0aW9u'
    'L2pzb24nLCAnQ29ubmVjdGlvbic6ICdjbG9zZSd9KQogICAgICAgIHJlc3BvbnNlID0gY29ubmVjdGlvbi5nZXRyZXNwb25z'
    'ZSgpCiAgICAgICAgcmF3ID0gcmVzcG9uc2UucmVhZCgyMDAwMSkKICAgICAgICBpZiA1MDAgPD0gcmVzcG9uc2Uuc3RhdHVz'
    'IDwgNjAwOgogICAgICAgICAgICByYWlzZSBodHRwLmNsaWVudC5IVFRQRXhjZXB0aW9uKGYnaHR0cF97cmVzcG9uc2Uuc3Rh'
    'dHVzfScpCiAgICAgICAgaWYgcmVzcG9uc2Uuc3RhdHVzICE9IDIwMCBvciBsZW4ocmF3KSA+IDIwMDAwOgogICAgICAgICAg'
    'ICByYWlzZSBSdW50aW1lRXJyb3IoJ3JlcXVlc3RfcmVqZWN0ZWQnKQogICAgICAgIHJldHVybiBqc29uLmxvYWRzKHJhdykK'
    'ICAgIGZpbmFsbHk6CiAgICAgICAgY29ubmVjdGlvbi5jbG9zZSgpCgoKUE9SVEFMX0hPU1QgPSAnY29ubmVjdC52ZWxpa2lp'
    'ZXZnZW5pdXMuY29tJwoKCmRlZiBfcG9ydGFsX2JpbGxpbmdfcmVxdWVzdChwYXlsb2FkLCB0aW1lb3V0PTUpOgogICAgY29u'
    'dGV4dCA9IHNzbC5jcmVhdGVfZGVmYXVsdF9jb250ZXh0KCkKICAgIHNlc3Npb25fY29ubiA9IGh0dHAuY2xpZW50LkhUVFBT'
    'Q29ubmVjdGlvbihQT1JUQUxfSE9TVCwgNDQzLCB0aW1lb3V0PXRpbWVvdXQsIGNvbnRleHQ9Y29udGV4dCkKICAgIHRyeToK'
    'ICAgICAgICBzZXNzaW9uX2Nvbm4ucmVxdWVzdCgnR0VUJywgJy9hcGkvc2Vzc2lvbicsIGhlYWRlcnM9eydBY2NlcHQnOiAn'
    'YXBwbGljYXRpb24vanNvbicsICdDb25uZWN0aW9uJzogJ2Nsb3NlJ30pCiAgICAgICAgc2Vzc2lvbl9yZXNwID0gc2Vzc2lv'
    'bl9jb25uLmdldHJlc3BvbnNlKCkKICAgICAgICBzZXNzaW9uX3JhdyA9IHNlc3Npb25fcmVzcC5yZWFkKDIwMDAxKQogICAg'
    'ICAgIGlmIHNlc3Npb25fcmVzcC5zdGF0dXMgIT0gMjAwIG9yIGxlbihzZXNzaW9uX3JhdykgPiAyMDAwMDoKICAgICAgICAg'
    'ICAgcmFpc2UgaHR0cC5jbGllbnQuSFRUUEV4Y2VwdGlvbihmJ2h0dHBfe3Nlc3Npb25fcmVzcC5zdGF0dXN9JykKICAgICAg'
    'ICBzaWQgPSAnJwogICAgICAgIGZvciBoZWFkZXIgaW4gc2Vzc2lvbl9yZXNwLmhlYWRlcnMuZ2V0X2FsbCgnU2V0LUNvb2tp'
    'ZScpIG9yICgpOgogICAgICAgICAgICBwYWlyID0gaGVhZGVyLnNwbGl0KCc7JywgMSlbMF0uc3RyaXAoKQogICAgICAgICAg'
    'ICBuYW1lLCBzZXAsIHZhbHVlID0gcGFpci5wYXJ0aXRpb24oJz0nKQogICAgICAgICAgICBpZiBzZXAgYW5kIG5hbWUuc3Ry'
    'aXAoKSA9PSAnX19Ib3N0LWV2Z19jb25uZWN0JzoKICAgICAgICAgICAgICAgIHNpZCA9IHZhbHVlLnN0cmlwKCkuc3RyaXAo'
    'JyInKQogICAgICAgICAgICAgICAgYnJlYWsKICAgICAgICBzZXNzaW9uX2RhdGEgPSBqc29uLmxvYWRzKHNlc3Npb25fcmF3'
    'KQogICAgICAgIGNzcmYgPSBzZXNzaW9uX2RhdGEuZ2V0KCdjc3JmJykgaWYgaXNpbnN0YW5jZShzZXNzaW9uX2RhdGEsIGRp'
    'Y3QpIGVsc2UgTm9uZQogICAgICAgIGlmIG5vdCBzaWQgb3Igbm90IGlzaW5zdGFuY2UoY3NyZiwgc3RyKSBvciBub3QgY3Ny'
    'ZjoKICAgICAgICAgICAgcmFpc2UgVmFsdWVFcnJvcignaW52YWxpZF9wb3J0YWxfc2Vzc2lvbicpCiAgICBmaW5hbGx5Ogog'
    'ICAgICAgIHNlc3Npb25fY29ubi5jbG9zZSgpCgogICAgYm9keSA9IGpzb24uZHVtcHMocGF5bG9hZCwgc2VwYXJhdG9ycz0o'
    'JywnLCAnOicpKS5lbmNvZGUoKQogICAgYmlsbGluZ19jb25uID0gaHR0cC5jbGllbnQuSFRUUFNDb25uZWN0aW9uKFBPUlRB'
    'TF9IT1NULCA0NDMsIHRpbWVvdXQ9dGltZW91dCwgY29udGV4dD1jb250ZXh0KQogICAgdHJ5OgogICAgICAgIGJpbGxpbmdf'
    'Y29ubi5yZXF1ZXN0KAogICAgICAgICAgICAnUE9TVCcsCiAgICAgICAgICAgICcvYXBpL2JpbGxpbmcnLAogICAgICAgICAg'
    'ICBib2R5PWJvZHksCiAgICAgICAgICAgIGhlYWRlcnM9ewogICAgICAgICAgICAgICAgJ0NvbnRlbnQtVHlwZSc6ICdhcHBs'
    'aWNhdGlvbi9qc29uJywKICAgICAgICAgICAgICAgICdDb29raWUnOiBmJ19fSG9zdC1ldmdfY29ubmVjdD17c2lkfScsCiAg'
    'ICAgICAgICAgICAgICAnWC1DU1JGLVRva2VuJzogY3NyZiwKICAgICAgICAgICAgICAgICdDb25uZWN0aW9uJzogJ2Nsb3Nl'
    'JywKICAgICAgICAgICAgfSwKICAgICAgICApCiAgICAgICAgYmlsbGluZ19yZXNwID0gYmlsbGluZ19jb25uLmdldHJlc3Bv'
    'bnNlKCkKICAgICAgICBiaWxsaW5nX3JhdyA9IGJpbGxpbmdfcmVzcC5yZWFkKDIwMDAxKQogICAgICAgIGlmIGJpbGxpbmdf'
    'cmVzcC5zdGF0dXMgaW4gKDQwMSwgNDAzKToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdyZXF1ZXN0X3JlamVj'
    'dGVkJykKICAgICAgICBpZiBiaWxsaW5nX3Jlc3Auc3RhdHVzICE9IDIwMCBvciBsZW4oYmlsbGluZ19yYXcpID4gMjAwMDA6'
    'CiAgICAgICAgICAgIHJhaXNlIGh0dHAuY2xpZW50LkhUVFBFeGNlcHRpb24oZidodHRwX3tiaWxsaW5nX3Jlc3Auc3RhdHVz'
    'fScpCiAgICAgICAgZGF0YSA9IGpzb24ubG9hZHMoYmlsbGluZ19yYXcpCiAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UoZGF0'
    'YSwgZGljdCk6CiAgICAgICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ2ludmFsaWRfcG9ydGFsX3Jlc3BvbnNlJykKICAgICAg'
    'ICByZXR1cm4gZGF0YQogICAgZmluYWxseToKICAgICAgICBiaWxsaW5nX2Nvbm4uY2xvc2UoKQoKCmRlZiBlbnJvbGwoKToK'
    'ICAgIHRva2VuID0gKFJPT1QvJ3Rva2VuJykucmVhZF90ZXh0KCkuc3RyaXAoKQogICAgaWYgbm90IHJlLmZ1bGxtYXRjaChU'
    'T0tFTl9QQVRURVJOLCB0b2tlbik6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnZhbGlkX3Rva2VuJykKICAgIHRy'
    'eToKICAgICAgICBjYWNoZWQgPSBqc29uLmxvYWRzKChST09ULydwcm9maWxlLmpzb24nKS5yZWFkX3RleHQoKSkKICAgICAg'
    'ICBpZiAoY2FjaGVkLmdldCgnY2EnKSA9PSBQSU5ORURfQ0EgYW5kIGNhY2hlZC5nZXQoJ3NlcnZlcicpID09IFNFUlZFUiBh'
    'bmQKICAgICAgICAgICAgcmUuZnVsbG1hdGNoKHInZGV2aWNlLVthLWYwLTldezI0fScsIGNhY2hlZC5nZXQoJ2lkZW50aXR5'
    'JywgJycpKSBhbmQKICAgICAgICAgICAgY2FjaGVkLmdldCgnZW5kcG9pbnQnKSBpbiBFTkRQT0lOVFMgYW5kIGNhY2hlZC5n'
    'ZXQoJ3BoeXNpY2FsX25ldHdvcmsnKSBhbmQKICAgICAgICAgICAgY29tbWFuZChbJ29wZW5zc2wnLCAneDUwOScsICctaW4n'
    'LCBST09ULydjbGllbnQucGVtJywgJy1jaGVja2VuZCcsIHN0cig3Kjg2NDAwKSwgJy1ub291dCddLCBjaGVjaz1GYWxzZSku'
    'cmV0dXJuY29kZSA9PSAwKToKICAgICAgICAgICAgY29udGV4dCA9IHNzbC5TU0xDb250ZXh0KHNzbC5QUk9UT0NPTF9UTFNf'
    'Q0xJRU5UKQogICAgICAgICAgICBjb250ZXh0LmxvYWRfY2VydF9jaGFpbihzdHIoUk9PVC8nY2xpZW50LnBlbScpLCBzdHIo'
    'Uk9PVC8nY2xpZW50LWtleS5wZW0nKSkKICAgICAgICAgICAgcm91dGUgPSBwaHlzaWNhbF9yb3V0ZSgpCiAgICAgICAgICAg'
    'IGN1cnJlbnQgPSBoYXNobGliLnNoYTI1Nihqc29uLmR1bXBzKHtrZXk6IHJvdXRlLmdldChrZXkpIGZvciBrZXkgaW4gKCdk'
    'ZXYnLCAnZ2F0ZXdheScsICdwcmVmc3JjJyl9LCBzb3J0X2tleXM9VHJ1ZSkuZW5jb2RlKCkpLmhleGRpZ2VzdCgpCiAgICAg'
    'ICAgICAgIGFkZHJlc3MgPSBjYWNoZWRbJ2VuZHBvaW50J10gaWYgY2FjaGVkLmdldCgncGh5c2ljYWxfbmV0d29yaycpID09'
    'IGN1cnJlbnQgZWxzZSBTRVJWRVIKICAgICAgICAgICAgcmV0dXJuIGNhY2hlZFsnaWRlbnRpdHknXSwgYWRkcmVzcwogICAg'
    'ZXhjZXB0IChPU0Vycm9yLCBWYWx1ZUVycm9yLCBzc2wuU1NMRXJyb3IpOgogICAgICAgIHBhc3MKICAgIHN0YWdlKCd0b2tl'
    'bicsICfQn9C+0LvRg9GH0LDRjiDRgdC10YDRgtC40YTQuNC60LDRgiDQtNC70Y8g0Y3RgtC+0LPQviDRg9GB0YLRgNC+0LnR'
    'gdGC0LLQsC4nLCAyNSkKICAgIGlmIG5vdCAoUk9PVC8nY2xpZW50LWtleS5wZW0nKS5leGlzdHMoKToKICAgICAgICBjb21t'
    'YW5kKFsnb3BlbnNzbCcsICdnZW5wa2V5JywgJy1hbGdvcml0aG0nLCAnUlNBJywgJy1wa2V5b3B0JywgJ3JzYV9rZXlnZW5f'
    'Yml0czozMDcyJywKICAgICAgICAgICAgICAgICAnLW91dCcsIFJPT1QvJ2NsaWVudC1rZXkucGVtJ10sIHRpbWVvdXQ9MzAp'
    'CiAgICAgICAgKFJPT1QvJ2NsaWVudC1rZXkucGVtJykuY2htb2QoMG82MDApCiAgICBpZiBub3QgKFJPT1QvJ2RldmljZScp'
    'LmV4aXN0cygpOgogICAgICAgIHdyaXRlKFJPT1QvJ2RldmljZScsIHNlY3JldHMudG9rZW5faGV4KDE2KSkKICAgIGNvbW1h'
    'bmQoWydvcGVuc3NsJywgJ3JlcScsICctbmV3JywgJy1rZXknLCBST09ULydjbGllbnQta2V5LnBlbScsICctc3ViaicsICcv'
    'Q049ZXZnZW5pdW0tZGV2aWNlJywKICAgICAgICAgICAgICctb3V0JywgUk9PVC8ncmVxdWVzdC5wZW0nXSkKICAgIHBheWxv'
    'YWQgPSB7J3Rva2VuJzogdG9rZW4sICdkZXZpY2UnOiAoUk9PVC8nZGV2aWNlJykucmVhZF90ZXh0KCkuc3RyaXAoKSwgJ2Nz'
    'cic6IChST09ULydyZXF1ZXN0LnBlbScpLnJlYWRfdGV4dCgpfQogICAgbGFzdCA9IE5vbmUKICAgIGZvciBhZGRyZXNzIGlu'
    'IChTRVJWRVIsKToKICAgICAgICB0cnk6CiAgICAgICAgICAgIHdpdGggbmFtZXNwYWNlKCk6CiAgICAgICAgICAgICAgICBy'
    'ZXBseSA9IHRsc19yZXF1ZXN0KGFkZHJlc3MsICcvZW5yb2xsJywgcGF5bG9hZCwgdGltZW91dD02KQogICAgICAgICAgICBw'
    'cm9maWxlID0gcmVwbHkuZ2V0KCdwcm9maWxlJywge30pCiAgICAgICAgICAgIGlmIHJlcGx5LmdldCgnb2snKSBpcyBub3Qg'
    'VHJ1ZSBvciBwcm9maWxlLmdldCgnY2EnKSAhPSBQSU5ORURfQ0Egb3IgcHJvZmlsZS5nZXQoJ3NlcnZlcicpICE9IFNFUlZF'
    'UjoKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignaW52YWxpZF9wcm9maWxlJykKICAgICAgICAgICAgaWYg'
    'bm90IHJlLmZ1bGxtYXRjaChyJ2RldmljZS1bYS1mMC05XXsyNH0nLCBwcm9maWxlLmdldCgnaWRlbnRpdHknLCAnJykpOgog'
    'ICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnZhbGlkX2lkZW50aXR5JykKICAgICAgICAgICAgd3JpdGUo'
    'Uk9PVC8nY2xpZW50LnBlbScsIHByb2ZpbGVbJ2NlcnRpZmljYXRlJ10pCiAgICAgICAgICAgIHdyaXRlKFJPT1QvJ2NhLnBl'
    'bScsIFBJTk5FRF9DQSkKICAgICAgICAgICAgd3JpdGUoUk9PVC8neDUwOScvJ2NsaWVudC5wZW0nLCBwcm9maWxlWydjZXJ0'
    'aWZpY2F0ZSddKQogICAgICAgICAgICB3cml0ZShST09ULyd4NTA5Y2EnLydjYS5wZW0nLCBQSU5ORURfQ0EpCiAgICAgICAg'
    'ICAgIHdyaXRlKFJPT1QvJ3ByaXZhdGUnLydjbGllbnQta2V5LnBlbScsIChST09ULydjbGllbnQta2V5LnBlbScpLnJlYWRf'
    'dGV4dCgpKQogICAgICAgICAgICBjb21tYW5kKFsnb3BlbnNzbCcsICd2ZXJpZnknLCAnLXB1cnBvc2UnLCAnc3NsY2xpZW50'
    'JywgJy1DQWZpbGUnLCBST09ULydjYS5wZW0nLCBST09ULydjbGllbnQucGVtJ10pCiAgICAgICAgICAgIGN0eCA9IHNzbC5T'
    'U0xDb250ZXh0KHNzbC5QUk9UT0NPTF9UTFNfQ0xJRU5UKQogICAgICAgICAgICBjdHgubG9hZF9jZXJ0X2NoYWluKHN0cihS'
    'T09ULydjbGllbnQucGVtJyksIHN0cihST09ULydjbGllbnQta2V5LnBlbScpKQogICAgICAgICAgICBiaWxsaW5nX2RhdGEg'
    'PSByZXBseS5nZXQoJ2JpbGxpbmcnKSBpZiBpc2luc3RhbmNlKHJlcGx5LmdldCgnYmlsbGluZycpLCBkaWN0KSBlbHNlIHBy'
    'b2ZpbGUuZ2V0KCdiaWxsaW5nJykKICAgICAgICAgICAgaWYgaXNpbnN0YW5jZShiaWxsaW5nX2RhdGEsIGRpY3QpOgogICAg'
    'ICAgICAgICAgICAgd2l0aCBjb250ZXh0bGliLnN1cHByZXNzKE9TRXJyb3IsIFZhbHVlRXJyb3IsIFR5cGVFcnJvcik6CiAg'
    'ICAgICAgICAgICAgICAgICAgX2NhY2hlX2JpbGxpbmcoYmlsbGluZ19kYXRhKQogICAgICAgICAgICByb3V0ZSA9IHBoeXNp'
    'Y2FsX3JvdXRlKCkKICAgICAgICAgICAgZmluZ2VycHJpbnQgPSBoYXNobGliLnNoYTI1Nihqc29uLmR1bXBzKHtrZXk6IHJv'
    'dXRlLmdldChrZXkpIGZvciBrZXkgaW4gKCdkZXYnLCAnZ2F0ZXdheScsICdwcmVmc3JjJyl9LCBzb3J0X2tleXM9VHJ1ZSku'
    'ZW5jb2RlKCkpLmhleGRpZ2VzdCgpCiAgICAgICAgICAgIHdyaXRlKFJPT1QvJ3Byb2ZpbGUuanNvbicsIGpzb24uZHVtcHMo'
    'eyoqcHJvZmlsZSwgJ2VuZHBvaW50JzogYWRkcmVzcywgJ3BoeXNpY2FsX25ldHdvcmsnOiBmaW5nZXJwcmludH0pKQogICAg'
    'ICAgICAgICByZXR1cm4gcHJvZmlsZVsnaWRlbnRpdHknXSwgYWRkcmVzcwogICAgICAgIGV4Y2VwdCAoT1NFcnJvciwgc3Ns'
    'LlNTTEVycm9yLCBSdW50aW1lRXJyb3IsIGh0dHAuY2xpZW50LkhUVFBFeGNlcHRpb24pIGFzIGV4YzoKICAgICAgICAgICAg'
    'bGFzdCA9IGV4YwogICAgcmFpc2UgUnVudGltZUVycm9yKCdlbnJvbGxtZW50X3VuYXZhaWxhYmxlJykgZnJvbSBsYXN0CgoK'
    'ZGVmIGRhZW1vbl9jb25maWdzKGlkZW50aXR5LCBhZGRyZXNzKToKICAgIFJVTlRJTUUubWtkaXIobW9kZT0wbzcwMCwgcGFy'
    'ZW50cz1UcnVlLCBleGlzdF9vaz1UcnVlKQogICAgaW5jbHVkZXMgPSAnXG4nLmpvaW4oJ2luY2x1ZGUgJytzdHIocCkgZm9y'
    'IHBhdHRlcm4gaW4gKCcvZXRjL3N0cm9uZ3N3YW4uZC9jaGFyb24vKi5jb25mJywgJy9ldGMvc3Ryb25nc3dhbi9zdHJvbmdz'
    'd2FuLmQvY2hhcm9uLyouY29uZicpCiAgICAgICAgICAgICAgICAgICAgICAgICBmb3IgcCBpbiBQYXRoKCcvJykuZ2xvYihw'
    'YXR0ZXJuLmxzdHJpcCgnLycpKSkKICAgIHdyaXRlKFJPT1QvJ3N0cm9uZ3N3YW4uY29uZicsIGYnJydjaGFyb24ge3sKIGxv'
    'YWRfbW9kdWxhciA9IHllcwogaW5zdGFsbF9yb3V0ZXMgPSB5ZXMKIHJvdXRpbmdfdGFibGUgPSA1MTgyMgogcm91dGluZ190'
    'YWJsZV9wcmlvID0gMTAwCiBwbHVnaW5zIHt7CntpbmNsdWRlc30KICB2aWNpIHt7IHNvY2tldCA9IHVuaXg6Ly97UlVOVElN'
    'RX0vY2hhcm9uLnZpY2kgfX0KICByZXNvbHZlIHt7IGxvYWQgPSBubyB9fQogIGtlcm5lbC1saWJpcHNlYyB7eyBsb2FkID0g'
    'bm8gfX0KIH19Cn19CmNoYXJvbi1zeXN0ZW1kIHt7IGpvdXJuYWwge3sgZGVmYXVsdCA9IDA7IGlrZSA9IDEgfX0gfX0KJycn'
    'KQogICAgZXNwX3Byb3Bvc2FscyA9ICdhZXMyNTZnY20xNixjaGFjaGEyMHBvbHkxMzA1JyBpZiBwbGF0Zm9ybS5tYWNoaW5l'
    'KCkubG93ZXIoKSBpbiAoJ3g4Nl82NCcsICdhbWQ2NCcpIGVsc2UgJ2NoYWNoYTIwcG9seTEzMDUnCiAgICAjIEFic29sdXRl'
    'IGNyZWRlbnRpYWxzIGFyZSBsb2NhbCB0byB0aGlzIGRldmljZSwgbm90IHNoYXJlZCBieSB0aGUgYWNjb3VudCB0b2tlbi4K'
    'ICAgIHdyaXRlKFJPT1QvJ2Nvbm5lY3Rpb24uY29uZicsIGYnJydjb25uZWN0aW9ucyB7ewoge0xBWU9VVC5pa2V9IHt7CiAg'
    'dmVyc2lvbiA9IDIKICByZW1vdGVfYWRkcnMgPSB7YWRkcmVzc30KICByZW1vdGVfcG9ydCA9IHtBQ1RJVkVbJ3BvcnQnXX0K'
    'ICBsb2NhbF9wb3J0ID0gNDUwMAogIHZpcHMgPSAwLjAuMC4wCiAgcHJvcG9zYWxzID0gYWVzMjU2Z2NtMTYtcHJmc2hhMzg0'
    'LWVjcDM4NAogIGVuY2FwID0geWVzCiAgZnJhZ21lbnRhdGlvbiA9IHllcwogIG1vYmlrZSA9IHllcwogIGRwZF9kZWxheSA9'
    'IDE1cwogIGxvY2FsIHt7IGF1dGggPSBlYXAtdGxzOyBpZCA9IHtpZGVudGl0eX07IGVhcF9pZCA9IHtpZGVudGl0eX07IGNl'
    'cnRzID0ge1JPT1R9L2NsaWVudC5wZW0gfX0KICByZW1vdGUge3sgYXV0aCA9IHB1YmtleTsgaWQgPSB7QUNUSVZFWydpZGVu'
    'dGl0eSddfTsgY2FjZXJ0cyA9IHtST09UfS9jYS5wZW0gfX0KICBjaGlsZHJlbiB7ewogICB7TEFZT1VULmlrZX0tbmV0IHt7'
    'CiAgICBsb2NhbF90cyA9IGR5bmFtaWMKICAgIHJlbW90ZV90cyA9IDAuMC4wLjAvMAogICAgcmVxaWQgPSB7UkVRSUR9CiAg'
    'ICBlc3BfcHJvcG9zYWxzID0ge2VzcF9wcm9wb3NhbHN9CiAgICByZXBsYXlfd2luZG93ID0gMTAyNAogICAgZHBkX2FjdGlv'
    'biA9IGNsZWFyCiAgICBzdGFydF9hY3Rpb24gPSBub25lCiAgIH19CiAgfX0KIH19Cn19CnNlY3JldHMge3sgcHJpdmF0ZS1j'
    'bGllbnQge3sgZmlsZSA9IHtST09UfS9jbGllbnQta2V5LnBlbSB9fSB9fQonJycpCiAgICAjIFN0cm9uZ1N3YW4gY29uZmln'
    'IHVzZXMgbmV3bGluZXMsIG5vdCBzZW1pY29sb24gc2VwYXJhdG9ycyAobm9ybWFsaXplIGNvbXBhY3QgYmxvY2tzKS4KICAg'
    'IGZvciBuYW1lIGluICgnc3Ryb25nc3dhbi5jb25mJywgJ2Nvbm5lY3Rpb24uY29uZicpOgogICAgICAgIHBhdGggPSBST09U'
    'L25hbWUKICAgICAgICBwYXRoLndyaXRlX3RleHQocGF0aC5yZWFkX3RleHQoKS5yZXBsYWNlKCc7ICcsICdcbicpLnJlcGxh'
    'Y2UoJ3sgJywgJ3tcbicpLnJlcGxhY2UoJyB9JywgJ1xufScpKQogICAgcnVsZXMgPSBmJycndGFibGUgaW5ldCB7TkFNRVNQ'
    'QUNFX0dVQVJEfSB7ewogY2hhaW4gb3V0cHV0IHt7CiAgdHlwZSBmaWx0ZXIgaG9vayBvdXRwdXQgcHJpb3JpdHkgLTEwOyBw'
    'b2xpY3kgZHJvcDsKICBvaWZuYW1lICJsbyIgYWNjZXB0CiAgaXAgZGFkZHIgMTI3LjAuMC4xIHVkcCBkcG9ydCAyNDU3MyBh'
    'Y2NlcHQKICBvaWZuYW1lICJ7RlVMTF9QRUVSfSIgaXAgZGFkZHIgMTcyLjI5LjI0Ny4xIG1ldGEgbDRwcm90byB7eyB0Y3As'
    'IHVkcCB9fSB0aCBzcG9ydCA1MyBhY2NlcHQKICBpcCBkYWRkciB7YWRkcmVzc30gdWRwIGRwb3J0IHtBQ1RJVkVbJ3BvcnQn'
    'XX0gYWNjZXB0CiAgaXAgZGFkZHIgMzguMTgwLjE2NC42NyB0Y3AgZHBvcnQge3sgMjQ1NzEsIDI0NTc4IH19IGFjY2VwdAog'
    'IGlwIGRhZGRyIDE5NS4yMDkuMjExLjE2MyB0Y3AgZHBvcnQgMjQ1NzkgYWNjZXB0CiAgbWV0YSBza3VpZCAwIGlwIGRhZGRy'
    'IHt7IHsnLCAnLmpvaW4oZGljdC5mcm9ta2V5cygoU0VSVkVSLCBhZGRyZXNzKSkpfSB9fSB0Y3AgZHBvcnQgODQ0MyBhY2Nl'
    'cHQKICBtZXRhIG5mcHJvdG8gaXB2NCBpcHNlYyBvdXQgcmVxaWQge1JFUUlEfSBhY2NlcHQKIH19CiBjaGFpbiBmb3J3YXJk'
    'IHt7IHR5cGUgZmlsdGVyIGhvb2sgZm9yd2FyZCBwcmlvcml0eSAtMTA7IHBvbGljeSBkcm9wOyB9fQp9fScnJwogICAgaW5z'
    'aWRlKFsnbmZ0JywgJy1jJywgJy1mJywgJy0nXSwgZGF0YT1ydWxlcykKICAgIGluc2lkZShbJ25mdCcsICctZicsICctJ10s'
    'IGRhdGE9cnVsZXMpCgoKZGVmIHN3YW5fY29tbWFuZCgqYXJncyk6CiAgICByZXR1cm4gWydpcCcsICduZXRucycsICdleGVj'
    'JywgTlMsICdzd2FuY3RsJywgKmFyZ3MsICctLXVyaScsICd1bml4Oi8vJyArIHN0cihSVU5USU1FIC8gJ2NoYXJvbi52aWNp'
    'JyldCgoKZGVmIHN3YW4oKmFyZ3MsIHRpbWVvdXQ9MTUsIGNoZWNrPVRydWUpOgogICAgcmV0dXJuIGNvbW1hbmQoc3dhbl9j'
    'b21tYW5kKCphcmdzKSwgdGltZW91dD10aW1lb3V0LCBjaGVjaz1jaGVjaykKCgpkZWYgaW5pdGlhdGVfaWtlKHRpbWVvdXQ9'
    'MzUpOgogICAgIyBLaWxsTW9kZT1taXhlZCBkZWxpdmVycyBTSUdURVJNIHRvIHRoaXMgd29ya2VyIGZpcnN0LiBEbyBub3Qg'
    'c3BlbmQgdGhlCiAgICAjIGVudGlyZSBoYW5kc2hha2UgZGVhZGxpbmUgaW4gc3dhbmN0bCBhZnRlciB0aGUgd29ya2VyIGhh'
    'cyBiZWVuIHN0b3BwZWQuCiAgICBpZiBTVE9QOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignY2FuY2VsbGVkJykKICAg'
    'IGFyZ3MgPSBzd2FuX2NvbW1hbmQoJy0taW5pdGlhdGUnLCAnLS1jaGlsZCcsIExBWU9VVC5pa2UgKyAnLW5ldCcpCiAgICBk'
    'ZWFkbGluZSA9IHRpbWUubW9ub3RvbmljKCkgKyB0aW1lb3V0CiAgICByZXF1ZXN0ID0gc3VicHJvY2Vzcy5Qb3Blbihhcmdz'
    'LCBzdGRpbj1zdWJwcm9jZXNzLkRFVk5VTEwsIHN0ZG91dD1zdWJwcm9jZXNzLkRFVk5VTEwsIHN0ZGVycj1zdWJwcm9jZXNz'
    'LkRFVk5VTEwpCiAgICB0cnk6CiAgICAgICAgd2hpbGUgbm90IFNUT1A6CiAgICAgICAgICAgIHJlbWFpbmluZyA9IGRlYWRs'
    'aW5lIC0gdGltZS5tb25vdG9uaWMoKQogICAgICAgICAgICBpZiByZW1haW5pbmcgPD0gMDoKICAgICAgICAgICAgICAgIHJh'
    'aXNlIHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQoYXJncywgdGltZW91dCkKICAgICAgICAgICAgdHJ5OgogICAgICAgICAg'
    'ICAgICAgcmVzdWx0ID0gcmVxdWVzdC53YWl0KHRpbWVvdXQ9bWluKHJlbWFpbmluZywgMC4yKSkKICAgICAgICAgICAgZXhj'
    'ZXB0IHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQ6CiAgICAgICAgICAgICAgICBjb250aW51ZQogICAgICAgICAgICBpZiBT'
    'VE9QOgogICAgICAgICAgICAgICAgYnJlYWsKICAgICAgICAgICAgaWYgcmVzdWx0OgogICAgICAgICAgICAgICAgcmFpc2Ug'
    'UnVudGltZUVycm9yKCdjb21tYW5kX2ZhaWxlZCcpCiAgICAgICAgICAgIHJldHVybgogICAgICAgIHJhaXNlIFJ1bnRpbWVF'
    'cnJvcignY2FuY2VsbGVkJykKICAgIGZpbmFsbHk6CiAgICAgICAgIyBPbmx5IHRoZSBzeW5jaHJvbm91cyByZXF1ZXN0IGlz'
    'IG93bmVkIGhlcmUuIHN0YXJ0X2NhbmRpZGF0ZSgpCiAgICAgICAgIyBvd25zIGNoYXJvbiwgYW5kIHRoZSB3b3JrZXIgcmV0'
    'YWlucyB0aGUgZ3VhcmQgZHVyaW5nIGl0cyBjbGVhbnVwLgogICAgICAgIHN0b3BfcHJvY2VzcyhyZXF1ZXN0LCBncmFjZT0x'
    'KQoKCmRlZiBpbnN0YWxsZWQoKToKICAgIHRyeToKICAgICAgICByZXN1bHQgPSBzd2FuKCctLWxpc3Qtc2FzJywgJy0tcmF3'
    'JywgdGltZW91dD0zLCBjaGVjaz1GYWxzZSkKICAgICAgICByZXR1cm4gcmVzdWx0LnJldHVybmNvZGUgPT0gMCBhbmQgJ3N0'
    'YXRlPUVTVEFCTElTSEVEJyBpbiByZXN1bHQuc3Rkb3V0IGFuZCAnc3RhdGU9SU5TVEFMTEVEJyBpbiByZXN1bHQuc3Rkb3V0'
    'CiAgICBleGNlcHQgKE9TRXJyb3IsIHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpOgogICAgICAgIHJldHVybiBGYWxzZQoK'
    'CmRlZiBoZWFsdGgoKToKICAgIHdpdGggbmFtZXNwYWNlKCk6CiAgICAgICAgcmV0dXJuIHRsc19yZXF1ZXN0KEhFQUxUSCwg'
    'Jy9oZWFsdGgnLCBjbGllbnQ9VHJ1ZSwgaWRlbnRpdHk9QUNUSVZFWydpZGVudGl0eSddLCB0aW1lb3V0PTMpLmdldCgnc2Vy'
    'dmljZScpIGluICgnZXZnZW5pdW0tdnBuJywgJ2V2Z2VuaXVtLXN0YXJmaXZlJykKCgpkZWYgZG93bmxvYWQoc2l6ZT0xMDQ4'
    'NTc2KToKICAgICMgQSBib3VuZGVkIGludGVncml0eSBjaGVjaywgbm90IGEgY2xhaW0gdG8gaGF2ZSBtZWFzdXJlZCB0aGUg'
    'SVNQJ3MgbWF4aW11bSByYXRlLgogICAgIyBQcm90b2NvbCB2MSB1c2VzIHRoaXMgZml4ZWQgc2VlZCBvbiBkZXBsb3llZCBj'
    'b2xsZWN0b3JzIGFuZCBlYXJsaWVyIGNsaWVudHMuCiAgICBibG9jayA9IGhhc2hsaWIuc2hha2VfMjU2KGInZXZnZW5pdW0t'
    'c3RhcmZpdmUtaW50ZWdyaXR5LXYxJykuZGlnZXN0KDY1NTM2KQogICAgZXhwZWN0ZWQgPSBoYXNobGliLnNoYTI1NigoYmxv'
    'Y2sqKHNpemUvL2xlbihibG9jaykrMSkpWzpzaXplXSkuaGV4ZGlnZXN0KCkKICAgIGNvbnRleHQgPSBzc2wuY3JlYXRlX2Rl'
    'ZmF1bHRfY29udGV4dChjYWRhdGE9UElOTkVEX0NBKQogICAgY29udGV4dC5sb2FkX2NlcnRfY2hhaW4oc3RyKFJPT1QvJ2Ns'
    'aWVudC5wZW0nKSwgc3RyKFJPT1QvJ2NsaWVudC1rZXkucGVtJykpCiAgICB3aXRoIG5hbWVzcGFjZSgpOgogICAgICAgIHNv'
    'Y2sgPSBzb2NrZXQuY3JlYXRlX2Nvbm5lY3Rpb24oKEhFQUxUSCwgODQ0MyksIHRpbWVvdXQ9MTApCiAgICAgICAgdGxzID0g'
    'Y29udGV4dC53cmFwX3NvY2tldChzb2NrLCBzZXJ2ZXJfaG9zdG5hbWU9QUNUSVZFWydpZGVudGl0eSddKQogICAgICAgIGNv'
    'bm5lY3Rpb24gPSBodHRwLmNsaWVudC5IVFRQQ29ubmVjdGlvbihIRUFMVEgsIDg0NDMsIHRpbWVvdXQ9MTApOyBjb25uZWN0'
    'aW9uLnNvY2sgPSB0bHMKICAgICAgICB0cnk6CiAgICAgICAgICAgIHN0YXJ0ID0gdGltZS5tb25vdG9uaWMoKQogICAgICAg'
    'ICAgICBjb25uZWN0aW9uLnJlcXVlc3QoJ0dFVCcsICcvYmxvYj9zaXplPScrc3RyKHNpemUpKQogICAgICAgICAgICByZXNw'
    'b25zZSA9IGNvbm5lY3Rpb24uZ2V0cmVzcG9uc2UoKQogICAgICAgICAgICBpZiByZXNwb25zZS5zdGF0dXMgIT0gMjAwOgog'
    'ICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCd0cmFuc2Zlcl9odHRwJykKICAgICAgICAgICAgZGlnZXN0ID0g'
    'aGFzaGxpYi5zaGEyNTYoKTsgcmVjZWl2ZWQgPSAwCiAgICAgICAgICAgIHdoaWxlIHJlY2VpdmVkIDwgc2l6ZToKICAgICAg'
    'ICAgICAgICAgIGRhdGEgPSByZXNwb25zZS5yZWFkKG1pbig2NTUzNiwgc2l6ZS1yZWNlaXZlZCkpCiAgICAgICAgICAgICAg'
    'ICBpZiBub3QgZGF0YToKICAgICAgICAgICAgICAgICAgICBicmVhawogICAgICAgICAgICAgICAgZGlnZXN0LnVwZGF0ZShk'
    'YXRhKTsgcmVjZWl2ZWQgKz0gbGVuKGRhdGEpCiAgICAgICAgICAgIGVsYXBzZWQgPSB0aW1lLm1vbm90b25pYygpLXN0YXJ0'
    'CiAgICAgICAgZmluYWxseToKICAgICAgICAgICAgY29ubmVjdGlvbi5jbG9zZSgpCiAgICBpZiByZWNlaXZlZCAhPSBzaXpl'
    'IG9yIGRpZ2VzdC5oZXhkaWdlc3QoKSAhPSBleHBlY3RlZDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2ludGVncml0'
    'eV9mYWlsZWQnKQogICAgcmV0dXJuIHsnYnl0ZXMnOiByZWNlaXZlZCwgJ2Rvd25sb2FkX21icHMnOiByb3VuZChyZWNlaXZl'
    'ZCo4L2VsYXBzZWQvMWU2LCAyKSwKICAgICAgICAgICAgJ2VsYXBzZWRfbXMnOiByb3VuZChlbGFwc2VkKjEwMDApLCAnaW50'
    'ZWdyaXR5JzogVHJ1ZSwgJ2xpbWl0ZWRfc2FtcGxlJzogVHJ1ZX0KCgpkZWYgX2JpbGxpbmdfY2FjaGVfcGF0aCgpOgogICAg'
    'cmV0dXJuIFJPT1QgLyAnYmlsbGluZy5qc29uJwoKCmRlZiBfcmVhZF9iaWxsaW5nX2NhY2hlKCk6CiAgICBwYXRoID0gX2Jp'
    'bGxpbmdfY2FjaGVfcGF0aCgpCiAgICBpZiBwYXRoLmlzX3N5bWxpbmsoKSBvciBub3QgdG9rZW5fc3RhdHVzKClbJ2hhc190'
    'b2tlbiddOgogICAgICAgIHJldHVybiB7fQogICAgdHJ5OgogICAgICAgIGRhdGEgPSBqc29uLmxvYWRzKHBhdGgucmVhZF90'
    'ZXh0KCkpCiAgICBleGNlcHQgKE9TRXJyb3IsIFZhbHVlRXJyb3IpOgogICAgICAgIHJldHVybiB7fQogICAgaWYgbm90IGlz'
    'aW5zdGFuY2UoZGF0YSwgZGljdCk6CiAgICAgICAgcmV0dXJuIHt9CiAgICBpZiAndGFyaWZmJyBpbiBkYXRhIG9yICd2cG5f'
    'YWxsb3dlZCcgaW4gZGF0YToKICAgICAgICBjbGVhbiA9IHtrOiB2IGZvciBrLCB2IGluIGRhdGEuaXRlbXMoKSBpZiBrIG5v'
    'dCBpbiAoJ3Rva2VuJywgJ2F2YWlsYWJsZScsICdjYWNoZWQnKX0KICAgICAgICBzeW5jX2Vycm9yID0gc3RyKGRhdGEuZ2V0'
    'KCdzeW5jX2Vycm9yJykgb3IgJycpCiAgICAgICAgc3RhbGUgPSBib29sKGRhdGEuZ2V0KCdzdGFsZScpIG9yIHN5bmNfZXJy'
    'b3IpCiAgICAgICAgcmV0dXJuIHsqKmNsZWFuLCAnYXZhaWxhYmxlJzogVHJ1ZSwgJ2NhY2hlZCc6IFRydWUsICdzdGFsZSc6'
    'IHN0YWxlLCAnc3luY19lcnJvcic6IHN5bmNfZXJyb3J9CiAgICBzeW5jX2Vycm9yID0gZGF0YS5nZXQoJ3N5bmNfZXJyb3In'
    'KQogICAgaWYgaXNpbnN0YW5jZShzeW5jX2Vycm9yLCBzdHIpIGFuZCBzeW5jX2Vycm9yOgogICAgICAgIHJldHVybiB7J2F2'
    'YWlsYWJsZSc6IEZhbHNlLCAnY2FjaGVkJzogRmFsc2UsICdzdGFsZSc6IFRydWUsICdzeW5jX2Vycm9yJzogc3luY19lcnJv'
    'cn0KICAgIHJldHVybiB7fQoKCmRlZiBfY2FjaGVfYmlsbGluZyhiaWxsaW5nKToKICAgIGlmIG5vdCBpc2luc3RhbmNlKGJp'
    'bGxpbmcsIGRpY3QpIG9yICgndGFyaWZmJyBub3QgaW4gYmlsbGluZyBhbmQgJ3Zwbl9hbGxvd2VkJyBub3QgaW4gYmlsbGlu'
    'Zyk6CiAgICAgICAgcmV0dXJuIE5vbmUKICAgIHJlY29yZCA9IHtrOiB2IGZvciBrLCB2IGluIGJpbGxpbmcuaXRlbXMoKSBp'
    'ZiBrIG5vdCBpbiAoJ3Rva2VuJywgJ3N0YWxlJywgJ3N5bmNfZXJyb3InLCAnYXZhaWxhYmxlJywgJ2NhY2hlZCcpfQogICAg'
    'cmVjb3JkWydmZXRjaGVkX2F0J10gPSBpbnQodGltZS50aW1lKCkpCiAgICB3cml0ZShfYmlsbGluZ19jYWNoZV9wYXRoKCks'
    'IGpzb24uZHVtcHMocmVjb3JkLCBlbnN1cmVfYXNjaWk9RmFsc2UpKQogICAgcmV0dXJuIHsqKnJlY29yZCwgJ2F2YWlsYWJs'
    'ZSc6IFRydWUsICdjYWNoZWQnOiBGYWxzZSwgJ3N0YWxlJzogRmFsc2UsICdzeW5jX2Vycm9yJzogJyd9CgoKZGVmIGJpbGxp'
    'bmdfc3RhdHVzKHJlZnJlc2g9RmFsc2UpOgogICAgaWYgbm90IHJlZnJlc2g6CiAgICAgICAgcmV0dXJuIF9yZWFkX2JpbGxp'
    'bmdfY2FjaGUoKQogICAgaWYgbm90IHRva2VuX3N0YXR1cygpWydoYXNfdG9rZW4nXToKICAgICAgICByYWlzZSBWYWx1ZUVy'
    'cm9yKCfQodC90LDRh9Cw0LvQsCDQv9C+0LTRgtCy0LXRgNC00LjRgtC1INGC0L7QutC10L0g0LrQu9C40LXQvdGC0LAuJykK'
    'ICAgIGlmIG5vdCAoUk9PVCAvICdkZXZpY2UnKS5leGlzdHMoKToKICAgICAgICB3cml0ZShST09UIC8gJ2RldmljZScsIHNl'
    'Y3JldHMudG9rZW5faGV4KDE2KSkKICAgIHBheWxvYWQgPSB7J3Rva2VuJzogKFJPT1QgLyAndG9rZW4nKS5yZWFkX3RleHQo'
    'KS5zdHJpcCgpLCAnZGV2aWNlJzogKFJPT1QgLyAnZGV2aWNlJykucmVhZF90ZXh0KCkuc3RyaXAoKX0KICAgIHJlcGx5ID0g'
    'Tm9uZQogICAgcHJpbWFyeV9leGMgPSBOb25lCiAgICB0cnk6CiAgICAgICAgd2l0aCBuYW1lc3BhY2UoKSBpZiBQYXRoKCcv'
    'cnVuL25ldG5zLycgKyBOUykuZXhpc3RzKCkgZWxzZSBjb250ZXh0bGliLm51bGxjb250ZXh0KCk6CiAgICAgICAgICAgIHJl'
    'cGx5ID0gdGxzX3JlcXVlc3QoU0VSVkVSLCAnL2JpbGxpbmcnLCBwYXlsb2FkLCB0aW1lb3V0PTUpCiAgICBleGNlcHQgUnVu'
    'dGltZUVycm9yIGFzIGV4YzoKICAgICAgICBwcmltYXJ5X2V4YyA9IGV4YwogICAgZXhjZXB0IChPU0Vycm9yLCBzc2wuU1NM'
    'RXJyb3IsIFZhbHVlRXJyb3IsIEtleUVycm9yLCBodHRwLmNsaWVudC5IVFRQRXhjZXB0aW9uKSBhcyBleGM6CiAgICAgICAg'
    'cHJpbWFyeV9leGMgPSBleGMKICAgIGlmIHByaW1hcnlfZXhjIGlzIE5vbmU6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBp'
    'ZiBub3QgaXNpbnN0YW5jZShyZXBseSwgZGljdCkgb3IgcmVwbHkuZ2V0KCdvaycpIGlzIG5vdCBUcnVlIG9yIG5vdCBpc2lu'
    'c3RhbmNlKHJlcGx5LmdldCgnYmlsbGluZycpLCBkaWN0KToKICAgICAgICAgICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ2lu'
    'dmFsaWRfYmlsbGluZycpCiAgICAgICAgICAgIGNhY2hlZCA9IF9jYWNoZV9iaWxsaW5nKHJlcGx5WydiaWxsaW5nJ10pCiAg'
    'ICAgICAgICAgIGlmIGNhY2hlZCBpcyBOb25lOgogICAgICAgICAgICAgICAgcmFpc2UgVmFsdWVFcnJvcignaW52YWxpZF9i'
    'aWxsaW5nJykKICAgICAgICAgICAgcmV0dXJuIGNhY2hlZAogICAgICAgIGV4Y2VwdCAoT1NFcnJvciwgVmFsdWVFcnJvciwg'
    'S2V5RXJyb3IsIFR5cGVFcnJvcikgYXMgZXhjOgogICAgICAgICAgICBwcmltYXJ5X2V4YyA9IGV4YwogICAgaWYgaXNpbnN0'
    'YW5jZShwcmltYXJ5X2V4YywgUnVudGltZUVycm9yKToKICAgICAgICBzeW5jX2Vycm9yID0gJ3JlcXVlc3RfcmVqZWN0ZWQn'
    'CiAgICBlbHNlOgogICAgICAgIHRyeToKICAgICAgICAgICAgcG9ydGFsX3JlcGx5ID0gX3BvcnRhbF9iaWxsaW5nX3JlcXVl'
    'c3QocGF5bG9hZCwgdGltZW91dD01KQogICAgICAgICAgICBpZiBub3QgaXNpbnN0YW5jZShwb3J0YWxfcmVwbHksIGRpY3Qp'
    'IG9yIHBvcnRhbF9yZXBseS5nZXQoJ29rJykgaXMgbm90IFRydWUgb3Igbm90IGlzaW5zdGFuY2UocG9ydGFsX3JlcGx5Lmdl'
    'dCgnYmlsbGluZycpLCBkaWN0KToKICAgICAgICAgICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ2ludmFsaWRfYmlsbGluZycp'
    'CiAgICAgICAgICAgIGNhY2hlZCA9IF9jYWNoZV9iaWxsaW5nKHBvcnRhbF9yZXBseVsnYmlsbGluZyddKQogICAgICAgICAg'
    'ICBpZiBjYWNoZWQgaXMgTm9uZToKICAgICAgICAgICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ2ludmFsaWRfYmlsbGluZycp'
    'CiAgICAgICAgICAgIHJldHVybiBjYWNoZWQKICAgICAgICBleGNlcHQgUnVudGltZUVycm9yOgogICAgICAgICAgICBzeW5j'
    'X2Vycm9yID0gJ3JlcXVlc3RfcmVqZWN0ZWQnCiAgICAgICAgZXhjZXB0IChPU0Vycm9yLCBzc2wuU1NMRXJyb3IsIFZhbHVl'
    'RXJyb3IsIEtleUVycm9yLCBUeXBlRXJyb3IsIGh0dHAuY2xpZW50LkhUVFBFeGNlcHRpb24sIHVybGxpYi5lcnJvci5VUkxF'
    'cnJvcik6CiAgICAgICAgICAgIHN5bmNfZXJyb3IgPSAndW5hdmFpbGFibGUnCiAgICBleGlzdGluZyA9IF9yZWFkX2JpbGxp'
    'bmdfY2FjaGUoKQogICAgaWYgZXhpc3RpbmcuZ2V0KCdhdmFpbGFibGUnKSBvciAndGFyaWZmJyBpbiBleGlzdGluZyBvciAn'
    'dnBuX2FsbG93ZWQnIGluIGV4aXN0aW5nOgogICAgICAgIGNsZWFuID0ge2s6IHYgZm9yIGssIHYgaW4gZXhpc3RpbmcuaXRl'
    'bXMoKSBpZiBrIG5vdCBpbiAoJ2F2YWlsYWJsZScsICdjYWNoZWQnLCAndG9rZW4nKX0KICAgICAgICByZWNvcmQgPSB7Kipj'
    'bGVhbiwgJ3N0YWxlJzogVHJ1ZSwgJ3N5bmNfZXJyb3InOiBzeW5jX2Vycm9yfQogICAgICAgIHdyaXRlKF9iaWxsaW5nX2Nh'
    'Y2hlX3BhdGgoKSwganNvbi5kdW1wcyhyZWNvcmQsIGVuc3VyZV9hc2NpaT1GYWxzZSkpCiAgICAgICAgcmV0dXJuIHsqKmNs'
    'ZWFuLCAnYXZhaWxhYmxlJzogVHJ1ZSwgJ2NhY2hlZCc6IFRydWUsICdzdGFsZSc6IFRydWUsICdzeW5jX2Vycm9yJzogc3lu'
    'Y19lcnJvcn0KICAgIHdyaXRlKF9iaWxsaW5nX2NhY2hlX3BhdGgoKSwganNvbi5kdW1wcyh7J3N0YWxlJzogVHJ1ZSwgJ3N5'
    'bmNfZXJyb3InOiBzeW5jX2Vycm9yLCAnZmV0Y2hlZF9hdCc6IGludCh0aW1lLnRpbWUoKSl9LCBlbnN1cmVfYXNjaWk9RmFs'
    'c2UpKQogICAgcmV0dXJuIHsnYXZhaWxhYmxlJzogRmFsc2UsICdjYWNoZWQnOiBGYWxzZSwgJ3N0YWxlJzogVHJ1ZSwgJ3N5'
    'bmNfZXJyb3InOiBzeW5jX2Vycm9yfQoKCmRlZiBkZXZpY2Vfc3RhdHVzKCk6CiAgICB0cnk6CiAgICAgICAgaW5mbz1qc29u'
    'LmxvYWRzKChST09ULydkZXZpY2UtaW5mby5qc29uJykucmVhZF90ZXh0KCkpCiAgICAgICAgcmV0dXJuIHsnZGV2aWNlX25h'
    'bWUnOmluZm8uZ2V0KCduYW1lJywnJyksJ2RldmljZV9udW1iZXInOmluZm8uZ2V0KCdudW1iZXInKSwKICAgICAgICAgICAg'
    'ICAgICdkZXZpY2VfbmFtZV9wZW5kaW5nJzpib29sKGluZm8uZ2V0KCdwZW5kaW5nJykgb3IgaW5mby5nZXQoJ3N5bmNfZXJy'
    'b3InKSl9CiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcik6cmV0dXJuIHsnZGV2aWNlX25hbWUnOicnLCdkZXZpY2Vf'
    'bnVtYmVyJzpOb25lLCdkZXZpY2VfbmFtZV9wZW5kaW5nJzpGYWxzZX0KCgpkZWYgc3luY19kZXZpY2VfbmFtZShuYW1lPU5v'
    'bmUpOgogICAgaW1wb3J0IHVuaWNvZGVkYXRhCiAgICBpZiBub3QgdG9rZW5fc3RhdHVzKClbJ2hhc190b2tlbiddOnJhaXNl'
    'IFZhbHVlRXJyb3IoJ9Ch0L3QsNGH0LDQu9CwINC/0L7QtNGC0LLQtdGA0LTQuNGC0LUg0YLQvtC60LXQvSDQutC70LjQtdC9'
    '0YLQsC4nKQogICAgaWYgbmFtZSBpcyBub3QgTm9uZToKICAgICAgICBuYW1lPXVuaWNvZGVkYXRhLm5vcm1hbGl6ZSgnTkZD'
    'JyxzdHIobmFtZSkpLnN0cmlwKCkKICAgICAgICBpZiBub3QgMTw9bGVuKG5hbWUpPD02NCBvciBhbnkodW5pY29kZWRhdGEu'
    'Y2F0ZWdvcnkoYykuc3RhcnRzd2l0aCgnQycpIGZvciBjIGluIG5hbWUpOgogICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9y'
    'KCfQmNC80Y8g0LTQvtC70LbQvdC+INGB0L7QtNC10YDQttCw0YLRjCDQvtGCIDEg0LTQviA2NCDQvtCx0YvRh9C90YvRhSDR'
    'gdC40LzQstC+0LvQvtCyLicpCiAgICBpZiBub3QgKFJPT1QvJ2RldmljZScpLmV4aXN0cygpOndyaXRlKFJPT1QvJ2Rldmlj'
    'ZScsc2VjcmV0cy50b2tlbl9oZXgoMTYpKQogICAgdHJ5OmluZm89anNvbi5sb2FkcygoUk9PVC8nZGV2aWNlLWluZm8uanNv'
    'bicpLnJlYWRfdGV4dCgpKQogICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IpOmluZm89e30KICAgIGlmIG5hbWUgaXMg'
    'bm90IE5vbmU6aW5mby51cGRhdGUobmFtZT1uYW1lLHBlbmRpbmc9VHJ1ZSkKICAgIHBheWxvYWQ9eyd0b2tlbic6KFJPT1Qv'
    'J3Rva2VuJykucmVhZF90ZXh0KCkuc3RyaXAoKSwnZGV2aWNlJzooUk9PVC8nZGV2aWNlJykucmVhZF90ZXh0KCkuc3RyaXAo'
    'KX0KICAgIGlmIGluZm8uZ2V0KCdwZW5kaW5nJyk6cGF5bG9hZFsnbmFtZSddPWluZm9bJ25hbWUnXQogICAgdHJ5OgogICAg'
    'ICAgIHdpdGggbmFtZXNwYWNlKCkgaWYgUGF0aCgnL3J1bi9uZXRucy8nK05TKS5leGlzdHMoKSBlbHNlIGNvbnRleHRsaWIu'
    'bnVsbGNvbnRleHQoKToKICAgICAgICAgICAgcmVwbHk9dGxzX3JlcXVlc3QoU0VSVkVSLCcvZGV2aWNlJyxwYXlsb2FkLHRp'
    'bWVvdXQ9NSkKICAgICAgICBpZiBpc2luc3RhbmNlKHJlcGx5LGRpY3QpIGFuZCBpc2luc3RhbmNlKHJlcGx5LmdldCgnYmls'
    'bGluZycpLGRpY3QpOgogICAgICAgICAgICB3aXRoIGNvbnRleHRsaWIuc3VwcHJlc3MoT1NFcnJvcixWYWx1ZUVycm9yLFR5'
    'cGVFcnJvcik6CiAgICAgICAgICAgICAgICBfY2FjaGVfYmlsbGluZyhyZXBseVsnYmlsbGluZyddKQogICAgICAgIHZhbHVl'
    'PXJlcGx5WydkZXZpY2UnXTtudW1iZXI9aW50KHZhbHVlWydudW1iZXInXSkKICAgICAgICBpZiBub3QgaXNpbnN0YW5jZSh2'
    'YWx1ZVsnbmFtZSddLHN0cikgb3Igbm90IDE8PWxlbih2YWx1ZVsnbmFtZSddKTw9NjQgb3IgbnVtYmVyPDE6cmFpc2UgVmFs'
    'dWVFcnJvcignaW52YWxpZF9kZXZpY2VfbWV0YWRhdGEnKQogICAgICAgIGluZm89eyduYW1lJzp2YWx1ZVsnbmFtZSddLCdu'
    'dW1iZXInOm51bWJlciwncGVuZGluZyc6RmFsc2UsJ3N5bmNfZXJyb3InOkZhbHNlfQogICAgICAgIGlmIGlzaW5zdGFuY2Uo'
    'dmFsdWUsZGljdCkgYW5kIGlzaW5zdGFuY2UodmFsdWUuZ2V0KCdiaWxsaW5nJyksZGljdCkgYW5kIG5vdCAoaXNpbnN0YW5j'
    'ZShyZXBseSxkaWN0KSBhbmQgaXNpbnN0YW5jZShyZXBseS5nZXQoJ2JpbGxpbmcnKSxkaWN0KSk6CiAgICAgICAgICAgIHdp'
    'dGggY29udGV4dGxpYi5zdXBwcmVzcyhPU0Vycm9yLFZhbHVlRXJyb3IsVHlwZUVycm9yKToKICAgICAgICAgICAgICAgIF9j'
    'YWNoZV9iaWxsaW5nKHZhbHVlWydiaWxsaW5nJ10pCiAgICBleGNlcHQgKE9TRXJyb3IsUnVudGltZUVycm9yLFZhbHVlRXJy'
    'b3IsS2V5RXJyb3IsaHR0cC5jbGllbnQuSFRUUEV4Y2VwdGlvbik6CiAgICAgICAgaW5mb1snc3luY19lcnJvciddPVRydWUK'
    'ICAgIHdyaXRlKFJPT1QvJ2RldmljZS1pbmZvLmpzb24nLGpzb24uZHVtcHMoaW5mbyxlbnN1cmVfYXNjaWk9RmFsc2UpKQog'
    'ICAgcmV0dXJuIGRldmljZV9zdGF0dXMoKQoKCmRlZiB0b2tlbl9zdGF0dXMoKToKICAgIHRyeToKICAgICAgICB0b2tlbiA9'
    'IChST09ULyd0b2tlbicpLnJlYWRfdGV4dCgpLnN0cmlwKCkKICAgIGV4Y2VwdCBGaWxlTm90Rm91bmRFcnJvcjoKICAgICAg'
    'ICB0b2tlbiA9ICcnCiAgICB2YWxpZCA9IHJlLmZ1bGxtYXRjaChUT0tFTl9QQVRURVJOLCB0b2tlbikgaXMgbm90IE5vbmUK'
    'ICAgIHJldHVybiB7J2hhc190b2tlbic6IHZhbGlkLAogICAgICAgICAgICAndG9rZW5faGludCc6ICdFVk4xLeKAouKAouKA'
    'ouKAoiDCtyBJRCAnICsgaGFzaGxpYi5zaGEyNTYodG9rZW4uZW5jb2RlKCkpLmhleGRpZ2VzdCgpWzo4XSBpZiB2YWxpZCBl'
    'bHNlICcnfQoKCmRlZiBzYXZlX3Rva2VuKHRva2VuKToKICAgIHRva2VuID0gdG9rZW4uc3RyaXAoKQogICAgaWYgbm90IHJl'
    'LmZ1bGxtYXRjaChUT0tFTl9QQVRURVJOLCB0b2tlbik6CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcign0J3Rg9C20LXQvSDR'
    'gtC+0LrQtdC9INC60LvQuNC10L3RgtCwINGE0L7RgNC80LDRgtCwIEVWTjEt4oCmJykKICAgIFJPT1QubWtkaXIobW9kZT0w'
    'bzcwMCwgcGFyZW50cz1UcnVlLCBleGlzdF9vaz1UcnVlKQogICAgb2xkID0gKFJPT1QvJ3Rva2VuJykucmVhZF90ZXh0KCku'
    'c3RyaXAoKSBpZiAoUk9PVC8ndG9rZW4nKS5leGlzdHMoKSBlbHNlICcnCiAgICBpZiBvbGQgPT0gdG9rZW46CiAgICAgICAg'
    'c3luY19kZXZpY2VfbmFtZSgpO3JldHVybgogICAgaWYgY29tbWFuZChbJ3N5c3RlbWN0bCcsICdpcy1hY3RpdmUnLCAnLS1x'
    'dWlldCcsIFVOSVRdLCBjaGVjaz1GYWxzZSkucmV0dXJuY29kZSA9PSAwOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign'
    '0KHQvdCw0YfQsNC70LAg0L7RgtC60LvRjtGH0LjRgtC1IFZQTi3RgtGD0L3QvdC10LvRjCDQv9C10YDQtdC0INGB0LzQtdC9'
    '0L7QuSDRgtC+0LrQtdC90LAuJykKICAgICMgQSBkaWZmZXJlbnQgYWNjb3VudCBuZWVkcyBpdHMgb3duIGRldmljZSBjcmVk'
    'ZW50aWFscy4gTmV2ZXIgcmV1c2UgaXRzIGNlcnRpZmljYXRlLgogICAgZm9yIG5hbWUgaW4gKCdkZXZpY2UtaW5mby5qc29u'
    'JywgJ2RldmljZScsICdiaWxsaW5nLmpzb24nLCAnY2xpZW50LWtleS5wZW0nLCAnY2xpZW50LnBlbScsICdwcm9maWxlLmpz'
    'b24nLCAncmVxdWVzdC5wZW0nLAogICAgICAgICAgICAgICAgICdwcml2YXRlL2NsaWVudC1rZXkucGVtJywgJ3g1MDkvY2xp'
    'ZW50LnBlbScsICdyYW5raW5nLmpzb24nLCAncmVjYWxpYnJhdGUnLCAnZXZlbnRzLmpzb24nLCAnc3VwcG9ydC1wcmV2aWV3'
    'Lmpzb24nKToKICAgICAgICAoUk9PVC9uYW1lKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQogICAgd3JpdGUoUk9PVC8ndG9r'
    'ZW4nLCB0b2tlbikKICAgIHN5bmNfZGV2aWNlX25hbWUoKQogICAgc3RhZ2UoJ29mZicsICfQotC+0LrQtdC9INGB0L7RhdGA'
    '0LDQvdGR0L0uINCd0LDQttC80LjRgtC1IMKr0J/QvtC00LrQu9GO0YfQuNGC0YzCuy4nLCAwLCBhY3RpdmU9RmFsc2UsIG1l'
    'dHJpY3M9e30pCgoKZGVmIHBhbmljX2VuYWJsZWQoKToKICAgIHRyeTpyZXR1cm4ganNvbi5sb2FkcygoUk9PVC8ncGFuaWMu'
    'anNvbicpLnJlYWRfdGV4dCgpKS5nZXQoJ2VuYWJsZWQnKSBpcyBUcnVlCiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJv'
    'cixBdHRyaWJ1dGVFcnJvcik6cmV0dXJuIEZhbHNlCgoKZGVmIHNldF9wYW5pYyhlbmFibGVkKToKICAgIGlmIHR5cGUoZW5h'
    'YmxlZCkgaXMgbm90IGJvb2w6cmFpc2UgVmFsdWVFcnJvcigncGFuaWMgZXhwZWN0cyBhIGJvb2xlYW4nKQogICAgd3JpdGUo'
    'Uk9PVC8ncGFuaWMuanNvbicsanNvbi5kdW1wcyh7J2VuYWJsZWQnOmVuYWJsZWR9KSkKICAgIGlmIGVuYWJsZWQ6CiAgICAg'
    'ICAgY29ubmVjdChyZXN0YXJ0PVRydWUpCiAgICBlbHNlOgogICAgICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCdkaXNhYmxl'
    'JyxVTklUXSxjaGVjaz1GYWxzZSkKICAgICAgICBpZiBjb21tYW5kKFsnc3lzdGVtY3RsJywnaXMtYWN0aXZlJywnLS1xdWll'
    'dCcsVU5JVF0sY2hlY2s9RmFsc2UpLnJldHVybmNvZGU9PTA6CiAgICAgICAgICAgIGNvbm5lY3QocmVzdGFydD1UcnVlKQoK'
    'CmRlZiByZWNvdmVyeV9wYXVzZShzZWNvbmRzKToKICAgICMgS2VlcCBTSUdURVJNIHJlc3BvbnNpdmUgZXZlbiBkdXJpbmcg'
    'YW4gaW5kZWZpbml0ZWx5IGxvbmcgb3V0YWdlLgogICAgZm9yIF8gaW4gcmFuZ2UoaW50KHNlY29uZHMqMTApKToKICAgICAg'
    'ICBpZiBTVE9QOnJldHVybgogICAgICAgIHRpbWUuc2xlZXAoLjEpCgoKZGVmIHJlY292ZXJ5X3JvdXRlKHJhbmssY3VycmVu'
    'dCxzZWxlY3RlZCxwYW5pYz1GYWxzZSk6CiAgICBpZiBwYW5pYyBvciBzZWxlY3RlZD09J2F1dG8nOgogICAgICAgIHJldHVy'
    'biByYW5rLm5leHRfYWZ0ZXIoY3VycmVudCkgb3IgbmV4dChpdGVyKHJhbmsuY2FuZGlkYXRlcygpKSxOb25lKQogICAgcmV0'
    'dXJuIGN1cnJlbnQKCgojIFJ1bnMgYXMgYW4gaXNvbGF0ZWQgaW50ZXJwcmV0ZXIgaW4gdGhlIGV4aXN0aW5nIG5ldHdvcmsg'
    'bmFtZXNwYWNlLiBPbmx5IHRoZQojIGZpeGVkIFZQTiBpbmdyZXNzIHNvY2tldHMgYXJlIG9wZW5lZC4gTm8gaWRlbnRpdHks'
    'IHBheWxvYWQgb3IgdXNlciBETlMuCl9DSEVDS19JTkdSRVNTID0gIiIiCmltcG9ydCBjb25jdXJyZW50LmZ1dHVyZXMsIGpz'
    'b24sIHNvY2tldCwgc3lzCmRlZiByZWFkeShlbmRwb2ludCk6CiAgICBuYW1lLCBob3N0LCBwb3J0ID0gZW5kcG9pbnQKICAg'
    'IHRyeToKICAgICAgICB3aXRoIHNvY2tldC5jcmVhdGVfY29ubmVjdGlvbigoaG9zdCwgcG9ydCksIHRpbWVvdXQ9LjY1KToK'
    'ICAgICAgICAgICAgcmV0dXJuIG5hbWUKICAgIGV4Y2VwdCBPU0Vycm9yOgogICAgICAgIHJldHVybiBOb25lCndpdGggY29u'
    'Y3VycmVudC5mdXR1cmVzLlRocmVhZFBvb2xFeGVjdXRvcihtYXhfd29ya2Vycz0zKSBhcyBwb29sOgogICAgcHJpbnQoanNv'
    'bi5kdW1wcyhsaXN0KHBvb2wubWFwKHJlYWR5LCBqc29uLmxvYWQoc3lzLnN0ZGluKSkpKSkKIiIiCgoKZGVmIHJlY292ZXJ5'
    'X29yZGVyKHJhbmssIGN1cnJlbnQpOgogICAgIiIiT25lIHRlbXBvcmFyeSByb3RhdGlvbi4gVW5hbnN3ZXJlZCBwcm9iZXMg'
    'bmV2ZXIgZXhjbHVkZSBhIHJvdXRlLiIiIgogICAgc2F2ZWQgPSByYW5rLmNhbmRpZGF0ZXMoKQogICAgc3RhcnQgPSBzYXZl'
    'ZC5pbmRleChjdXJyZW50KSsxCiAgICBvdGhlcnMgPSBzYXZlZFtzdGFydDpdICsgc2F2ZWRbOnN0YXJ0LTFdCiAgICBlbmRw'
    'b2ludHMgPSBbKGNbJ2lkJ10sIGMuZ2V0KCd0cmFuc3BvcnRfYWRkcmVzcycsIGNbJ2FkZHJlc3MnXSksCiAgICAgICAgICAg'
    'ICAgICAgIGMuZ2V0KCd0cmFuc3BvcnRfcG9ydCcsIDI0NTcxIGlmIGNbJ3RscyddIGVsc2UgMjQ1NzgpKQogICAgICAgICAg'
    'ICAgICAgIGZvciBjIGluIENBTkRJREFURVMgaWYgY1snaWQnXSBpbiBvdGhlcnMgYW5kIChjWyd0bHMnXSBvciBjLmdldCgn'
    'ZXZndCcpKV0KICAgIGlmIGxlbihvdGhlcnMpID4gMSBhbmQgZW5kcG9pbnRzIGFuZCBub3QgU1RPUDoKICAgICAgICB0cnk6'
    'CiAgICAgICAgICAgIHJlcGx5ID0gaW5zaWRlKFtzeXMuZXhlY3V0YWJsZSwgJy1JJywgJy1jJywgX0NIRUNLX0lOR1JFU1Nd'
    'LAogICAgICAgICAgICAgICAgICAgICAgICAgICBkYXRhPWpzb24uZHVtcHMoZW5kcG9pbnRzKSwgdGltZW91dD0xLjIpCiAg'
    'ICAgICAgICAgIHJlYWR5ID0gc2V0KGpzb24ubG9hZHMocmVwbHkuc3Rkb3V0KSkKICAgICAgICAgICAgIyBOYXRpdmUgVURQ'
    'IGNhbm5vdCBiZSBhc3Nlc3NlZCBieSBhIFRDUCBoYW5kc2hha2UuCiAgICAgICAgICAgIGlmIHJlYWR5IC0ge05vbmV9Ogog'
    'ICAgICAgICAgICAgICAgb3RoZXJzLnNvcnQoa2V5PWxhbWJkYSBpOiBpICE9ICdydS11ZHAnIGFuZCBpIG5vdCBpbiByZWFk'
    'eSkKICAgICAgICBleGNlcHQgKE9TRXJyb3IsIFZhbHVlRXJyb3IsIFJ1bnRpbWVFcnJvciwgVHlwZUVycm9yLCBzdWJwcm9j'
    'ZXNzLlRpbWVvdXRFeHBpcmVkKToKICAgICAgICAgICAgcGFzcwogICAgcmV0dXJuIG90aGVycyArIFtjdXJyZW50XQoKCmRl'
    'ZiBjb25uZWN0KHRva2VuPScnLCByZXBhaXI9RmFsc2UsIHJlc3RhcnQ9RmFsc2UpOgogICAgUk9PVC5ta2Rpcihtb2RlPTBv'
    'NzAwLCBwYXJlbnRzPVRydWUsIGV4aXN0X29rPVRydWUpCiAgICBpZiB0b2tlbjoKICAgICAgICBzYXZlX3Rva2VuKHRva2Vu'
    'KQogICAgaWYgbm90IHRva2VuX3N0YXR1cygpWydoYXNfdG9rZW4nXToKICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCfQktCy'
    '0LXQtNC40YLQtSDQuCDQv9C+0LTRgtCy0LXRgNC00LjRgtC1INGC0L7QutC10L0g0LrQu9C40LXQvdGC0LAuJykKICAgIGVu'
    'c3VyZV9kZXBlbmRlbmNpZXMoKQogICAgaWYgcmVwYWlyOgogICAgICAgIHdyaXRlKFJPT1QvJ3JlY2FsaWJyYXRlJywgJzEn'
    'KQogICAgcGFuaWMgPSBwYW5pY19lbmFibGVkKCkKICAgIHdyaXRlKFVOSVRfRElSIC8gVU5JVCwgdW5pdF90ZXh0KExBWU9V'
    'VCwgJ3VuaXQnLCBwYW5pYz1wYW5pYyksIG1vZGU9MG82NDQpCiAgICB3cml0ZShVTklUX0RJUiAvIFJFQ09WRVJZX1VOSVQs'
    'IHVuaXRfdGV4dChMQVlPVVQsICdyZWNvdmVyeScpLCBtb2RlPTBvNjQ0KQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsICdk'
    'YWVtb24tcmVsb2FkJ10pCiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ2VuYWJsZScsIFJFQ09WRVJZX1VOSVRdKQogICAg'
    'aWYgcGFuaWM6CiAgICAgICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsICdlbmFibGUnLCBVTklUXSkKICAgIGNvbW1hbmQoWydz'
    'eXN0ZW1jdGwnLCdyZXNldC1mYWlsZWQnLFVOSVRdLGNoZWNrPUZhbHNlKQogICAgc3RhZ2UoJ3N0YXJ0aW5nJyAsICfQk9C+'
    '0YLQvtCy0LvRjiDQv9C+0LTQutC70Y7Rh9C10L3QuNC1INCyINCt0YHRgtC+0L3QuNGOLicsIDIsIGFjdGl2ZT1GYWxzZSwg'
    'cmV0cnk9MCwgZXJyb3JfY29kZT0nJykKICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAncmVzdGFydCcgaWYgcmVwYWlyIG9y'
    'IHJlc3RhcnQgZWxzZSAnc3RhcnQnLCBVTklUXSkKICAgIHByaW50KCdWUE4g0LfQsNC/0YPRgdC60LDQtdGC0YHRjy4nLGZs'
    'dXNoPVRydWUpCgoKZGVmIGRpc2Nvbm5lY3QoKToKICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCdkaXNhYmxlJyxVTklUXSxj'
    'aGVjaz1GYWxzZSkKICAgIHN0b3BwZWQgPSBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ3N0b3AnLCBVTklUXSwgY2hlY2s9RmFs'
    'c2UsIHRpbWVvdXQ9MjUpCiAgICBpZiBzdG9wcGVkLnJldHVybmNvZGU6CiAgICAgICAgIyBBIGZpcnN0IG9yIHJlcGVhdGVk'
    'IGV4cGxpY2l0IGRpc2Nvbm5lY3QgbWF5IGhhdmUgbm8gdHVubmVsIHVuaXQuCiAgICAgICAgIyBBIGZhaWxlZCBzdG9wIG9m'
    'IGFuIGluc3RhbGxlZCB3b3JrZXIgbXVzdCByZXRhaW4gaXRzIGd1YXJkLgogICAgICAgIHN0YXRlID0gY29tbWFuZChbJ3N5'
    'c3RlbWN0bCcsICdzaG93JywgJy1wJywgJ0xvYWRTdGF0ZScsICctcCcsICdBY3RpdmVTdGF0ZScsIFVOSVRdLCBjaGVjaz1G'
    'YWxzZSwgdGltZW91dD0zKQogICAgICAgIGlmIHN0YXRlLnJldHVybmNvZGUgbm90IGluICgwLCA0KSBvciBzZXQoc3RhdGUu'
    'c3Rkb3V0LnNwbGl0bGluZXMoKSkgIT0geydMb2FkU3RhdGU9bm90LWZvdW5kJywgJ0FjdGl2ZVN0YXRlPWluYWN0aXZlJ306'
    'CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0J3QtSDRg9C00LDQu9C+0YHRjCDQvtGB0YLQsNC90L7QstC40YLR'
    'jCDRgdC70YPQttCx0YMgVlBOLiDQl9Cw0YnQuNGC0LAg0YHQvtGF0YDQsNC90LXQvdCwLicpCiAgICBjbGVhbnVwKCkKICAg'
    'IGNsZWFudXBfZnVsbChyZWxlYXNlPVRydWUpCiAgICBzdGFnZSgnb2ZmJywgJ1ZQTiDQstGL0LrQu9GO0YfQtdC9LicsIDAs'
    'IGFjdGl2ZT1GYWxzZSkKICAgIHByaW50KCdWUE4g0LLRi9C60LvRjtGH0LXQvS4nKQoKCmRlZiBzdGFydF9kYWVtb24oZW52'
    'KToKICAgIChSVU5USU1FLydjaGFyb24udmljaScpLnVubGluayhtaXNzaW5nX29rPVRydWUpCiAgICBsb2cgPSAoUk9PVC8n'
    'Y2hhcm9uLmxvZycpLm9wZW4oJ3cnKQogICAgZGFlbW9uID0gc3VicHJvY2Vzcy5Qb3BlbihbJ2lwJywgJ25ldG5zJywgJ2V4'
    'ZWMnLCBOUywgY2hhcm9uX2JpbmFyeSgpXSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZW52PWVudiwgc3RkaW49'
    'c3VicHJvY2Vzcy5ERVZOVUxMLCBzdGRvdXQ9bG9nLCBzdGRlcnI9bG9nKQogICAgbG9nLmNsb3NlKCkKICAgIHRyeToKICAg'
    'ICAgICBmb3IgXyBpbiByYW5nZSg2MCk6CiAgICAgICAgICAgIGlmIFNUT1Agb3IgZGFlbW9uLnBvbGwoKSBpcyBub3QgTm9u'
    'ZToKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZGFlbW9uX3N0b3BwZWQnKQogICAgICAgICAgICBpZiAo'
    'UlVOVElNRS8nY2hhcm9uLnZpY2knKS5leGlzdHMoKSBhbmQgc3dhbignLS1zdGF0cycsIGNoZWNrPUZhbHNlLCB0aW1lb3V0'
    'PTEpLnJldHVybmNvZGUgPT0gMDoKICAgICAgICAgICAgICAgIGJyZWFrCiAgICAgICAgICAgIHRpbWUuc2xlZXAoLjEpCiAg'
    'ICAgICAgc3dhbignLS1sb2FkLWNyZWRzJywgJy0tbm9wcm9tcHQnLCAnLS1maWxlJywgUk9PVC8nY29ubmVjdGlvbi5jb25m'
    'JykKICAgICAgICBzd2FuKCctLWxvYWQtY29ubnMnLCAnLS1maWxlJywgUk9PVC8nY29ubmVjdGlvbi5jb25mJykKICAgICAg'
    'ICByZXR1cm4gZGFlbW9uCiAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICBzdG9wX3Byb2Nlc3MoZGFlbW9uKQog'
    'ICAgICAgIHJhaXNlCgoKZGVmIHN0b3BfcHJvY2Vzcyhwcm9jZXNzLCBncmFjZT01KToKICAgIGlmIHByb2Nlc3MgaXMgbm90'
    'IE5vbmUgYW5kIHByb2Nlc3MucG9sbCgpIGlzIE5vbmU6CiAgICAgICAgcHJvY2Vzcy50ZXJtaW5hdGUoKQogICAgICAgIHRy'
    'eTpwcm9jZXNzLndhaXQodGltZW91dD1ncmFjZSkKICAgICAgICBleGNlcHQgc3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZDpw'
    'cm9jZXNzLmtpbGwoKTtwcm9jZXNzLndhaXQodGltZW91dD0zKQoKCmRlZiBzdG9wX2NhbmRpZGF0ZShkYWVtb249Tm9uZSk6'
    'CiAgICBnbG9iYWwgVExTX1BST0NFU1MKICAgIHN0b3BfcHJvY2VzcyhkYWVtb24pCiAgICBzdG9wX3Byb2Nlc3MoVExTX1BS'
    'T0NFU1MpO1RMU19QUk9DRVNTPU5vbmUKICAgIGNsZWFudXAoKQoKCmRlZiBwcmVwYXJlX2RhdGFfcGxhbmUoYWRkcmVzcyk6'
    'CiAgICBpZiBub3QgZnVsbF9zdGF0ZSgpLmV4aXN0cygpOgogICAgICAgIGlmIFBhdGgoJy9zeXMvY2xhc3MvbmV0LycrRlVM'
    'TF9IT1NUKS5leGlzdHMoKToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdmdWxsX2ludGVyZmFjZV9jb2xsaXNp'
    'b24nKQogICAgICAgIGlmIGNvbW1hbmQoWydpcCcsJ3JvdXRlJywnc2hvdycsJ3RhYmxlJyxGVUxMX1RBQkxFXSxjaGVjaz1G'
    'YWxzZSkuc3Rkb3V0LnN0cmlwKCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZnVsbF90YWJsZV9jb2xsaXNp'
    'b24nKQogICAgICAgIGlmIGNvbW1hbmQoWydpcCcsJ3JvdXRlJywnc2hvdycsJ3RhYmxlJyxBRE1JTl9UQUJMRV0sY2hlY2s9'
    'RmFsc2UpLnN0ZG91dC5zdHJpcCgpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2FkbWluX3RhYmxlX2NvbGxp'
    'c2lvbicpCiAgICAgICAgaWYgYW55KHIuZ2V0KCdwcmlvcml0eScpIGluICg3OSw4MCkgZm9yIHIgaW4ganNvbi5sb2Fkcyhj'
    'b21tYW5kKFsnaXAnLCctaicsJy00JywncnVsZSddKS5zdGRvdXQpKToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9y'
    'KCdmdWxsX3J1bGVfY29sbGlzaW9uJykKICAgICAgICB3cml0ZShmdWxsX3N0YXRlKCksanNvbi5kdW1wcyh7J2FjdGl2ZSc6'
    'RmFsc2UsJ21lYXN1cmVtZW50X29ubHknOlRydWV9KSkKICAgIGZ1bGxfbmFtZXNwYWNlKGFkZHJlc3MpCiAgICBzdGFydF9u'
    'YW1lc3BhY2VfZG5zKCkKCgpkZWYgc3RhcnRfY2FuZGlkYXRlKGNhbmRpZGF0ZSxpZGVudGl0eSwqLGhhbmRzaGFrZV90aW1l'
    'b3V0PTM1KToKICAgIGdsb2JhbCBBQ1RJVkUsVExTX1BST0NFU1MKICAgIEFDVElWRT1jYW5kaWRhdGUKICAgIHdyaXRlKFJP'
    'T1QvJ2FjdGl2ZS1wYXRoLmpzb24nLGpzb24uZHVtcHMoeydpZCc6Y2FuZGlkYXRlWydpZCddfSkpCiAgICBzZXR1cF9uZXR3'
    'b3JrKCkKICAgIGRhZW1vbl9jb25maWdzKGlkZW50aXR5LGNhbmRpZGF0ZVsnYWRkcmVzcyddKQogICAgaWYgY2FuZGlkYXRl'
    'Wyd0bHMnXSBvciBjYW5kaWRhdGUuZ2V0KCdldmd0Jyk6CiAgICAgICAgaWYgY2FuZGlkYXRlLmdldCgnZXZndCcpOgogICAg'
    'ICAgICAgICBiaW5hcnk9ZW5zdXJlX2V2Z3RfYmluYXJ5KCkKICAgICAgICAgICAgY2Fycmllcj1bc3RyKGJpbmFyeSksJy1t'
    'b2RlJywnY2xpZW50JywnLXNlcnZlcicsY2FuZGlkYXRlLmdldCgndHJhbnNwb3J0X2FkZHJlc3MnLGNhbmRpZGF0ZVsnYWRk'
    'cmVzcyddKSsnOicrc3RyKGNhbmRpZGF0ZS5nZXQoJ3RyYW5zcG9ydF9wb3J0JywyNDU3OCkpLCctc2VydmVyLW5hbWUnLGNh'
    'bmRpZGF0ZVsnaWRlbnRpdHknXSwKICAgICAgICAgICAgICAgICAgICAgJy11ZHAtbGlzdGVuJywnMTI3LjAuMC4xOjI0NTcz'
    'JywnLXVkcC1wZWVyJyxDTElFTlQrJzo0NTAwJywKICAgICAgICAgICAgICAgICAgICAgJy1jYScsc3RyKFJPT1QvJ2NhLnBl'
    'bScpLCctY2VydCcsc3RyKFJPT1QvJ2NsaWVudC5wZW0nKSwnLWtleScsc3RyKFJPT1QvJ2NsaWVudC1rZXkucGVtJyldCiAg'
    'ICAgICAgZWxzZTpjYXJyaWVyPVsnL3Vzci9sb2NhbC9zYmluL3ZwbmN0bCcsJ2ludGVybmFsLXRscy1jbGllbnQnXQogICAg'
    'ICAgIFRMU19QUk9DRVNTPXN1YnByb2Nlc3MuUG9wZW4oWydpcCcsJ25ldG5zJywnZXhlYycsTlMsKmNhcnJpZXJdLAogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgc3RkaW49c3VicHJvY2Vzcy5ERVZOVUxMLHN0ZG91dD1zdWJwcm9j'
    'ZXNzLkRFVk5VTEwsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBzdGRlcnI9Tm9uZSBpZiBjYW5kaWRh'
    'dGUuZ2V0KCdldmd0JykgZWxzZSBzdWJwcm9jZXNzLkRFVk5VTEwpCiAgICAgICAgZm9yIF8gaW4gcmFuZ2UoNTApOgogICAg'
    'ICAgICAgICBpZiBTVE9QOnJhaXNlIFJ1bnRpbWVFcnJvcignY2FuY2VsbGVkJykKICAgICAgICAgICAgaWYgVExTX1BST0NF'
    'U1MucG9sbCgpIGlzIG5vdCBOb25lOnJhaXNlIFJ1bnRpbWVFcnJvcigndGxzX2NhcnJpZXJfc3RvcHBlZCcpCiAgICAgICAg'
    'ICAgIGlmICcxMjcuMC4wLjE6MjQ1NzMnIGluIGluc2lkZShbJ3NzJywnLWFudSddLGNoZWNrPUZhbHNlKS5zdGRvdXQ6YnJl'
    'YWsKICAgICAgICAgICAgdGltZS5zbGVlcCguMSkKICAgICAgICBlbHNlOnJhaXNlIFJ1bnRpbWVFcnJvcigndGxzX2NhcnJp'
    'ZXJfbm90X3JlYWR5JykKICAgICAgICBpbnNpZGUoWyduZnQnLCctZicsJy0nXSxkYXRhPWYidGFibGUgaXAgZXZuX3Rsc19j'
    'YXJyaWVyIHt7XG4gY2hhaW4gb3V0cHV0IHt7XG4gdHlwZSBuYXQgaG9vayBvdXRwdXQgcHJpb3JpdHkgZHN0bmF0OyBwb2xp'
    'Y3kgYWNjZXB0O1xuIGlwIGRhZGRyIHtjYW5kaWRhdGVbJ2FkZHJlc3MnXX0gdWRwIGRwb3J0IHtjYW5kaWRhdGVbJ3BvcnQn'
    'XX0gcmVkaXJlY3QgdG8gOjI0NTczXG4gfX1cbn19XG4iKQogICAgZW52PXsqKm9zLmVudmlyb24sJ1NUUk9OR1NXQU5fQ09O'
    'Ric6c3RyKFJPT1QvJ3N0cm9uZ3N3YW4uY29uZicpfTtlbnYucG9wKCdOT1RJRllfU09DS0VUJyxOb25lKQogICAgZGFlbW9u'
    'PXN0YXJ0X2RhZW1vbihlbnYpCiAgICB0cnk6CiAgICAgICAgaW5pdGlhdGVfaWtlKHRpbWVvdXQ9aGFuZHNoYWtlX3RpbWVv'
    'dXQpCiAgICAgICAgaWYgU1RPUDpyYWlzZSBSdW50aW1lRXJyb3IoJ2NhbmNlbGxlZCcpCiAgICAgICAgaWYgbm90IGluc3Rh'
    'bGxlZCgpOnJhaXNlIFJ1bnRpbWVFcnJvcignaGFuZHNoYWtlX2ZhaWxlZCcpCiAgICAgICAgcHJlcGFyZV9kYXRhX3BsYW5l'
    'KGNhbmRpZGF0ZVsnYWRkcmVzcyddKQogICAgICAgIGlmIG5vdCBlZ3Jlc3NfaGVhbHRoKCk6cmFpc2UgUnVudGltZUVycm9y'
    'KCdlc3RvbmlhX2VncmVzc19mYWlsZWQnKQogICAgICAgIHJldHVybiBkYWVtb24KICAgIGV4Y2VwdCBCYXNlRXhjZXB0aW9u'
    'OgogICAgICAgIHN0b3BfcHJvY2VzcyhkYWVtb24pO3JhaXNlCgoKZGVmIHNwZWVkX3NhbXBsZShzaXplPTIwOTcxNTIpOgog'
    'ICAgIiIiQm91bmRlZCBzeW50aGV0aWMgYmlkaXJlY3Rpb25hbCBwcm9iZTsgbmV2ZXIgcmVhZHMgdXNlciBmaWxlcy4iIiIK'
    'ICAgIHBheWxvYWQ9Uk9PVC8nc3BlZWQtcGF5bG9hZC5iaW4nCiAgICBpZiBub3QgcGF5bG9hZC5leGlzdHMoKSBvciBwYXls'
    'b2FkLnN0YXQoKS5zdF9zaXplIT1zaXplOgogICAgICAgIHdpdGggcGF5bG9hZC5vcGVuKCd3YicpIGFzIGY6CiAgICAgICAg'
    'ICAgIGZvciBfIGluIHJhbmdlKHNpemUvLzY1NTM2KTpmLndyaXRlKHNlY3JldHMudG9rZW5fYnl0ZXMoNjU1MzYpKQogICAg'
    'ICAgIHBheWxvYWQuY2htb2QoMG82MDApCiAgICBiYXNlPVsnY3VybCcsJy00JywnLS1ub3Byb3h5JywnKicsJy0tZmFpbCcs'
    'Jy0tc2lsZW50JywnLS1zaG93LWVycm9yJywnLS1jb25uZWN0LXRpbWVvdXQnLCczJywnLS1tYXgtdGltZScsJzEyJywKICAg'
    'ICAgICAgICctLW91dHB1dCcsJy9kZXYvbnVsbCcsJy0td3JpdGUtb3V0JywnJXtodHRwX2NvZGV9ICV7c2l6ZV9kb3dubG9h'
    'ZH0gJXtzaXplX3VwbG9hZH0gJXt0aW1lX3RvdGFsfSAle3RpbWVfY29ubmVjdH0nXQogICAgcmVzdWx0cz1bXQogICAgZm9y'
    'IGRpcmVjdGlvbiBpbiAoJ2Rvd24nLCd1cCcpOgogICAgICAgIGlmIFNUT1A6cmFpc2UgUnVudGltZUVycm9yKCdjYW5jZWxs'
    'ZWQnKQogICAgICAgIGV4dHJhPVsnaHR0cHM6Ly9zcGVlZC5jbG91ZGZsYXJlLmNvbS9fX2Rvd24/Ynl0ZXM9JytzdHIoc2l6'
    'ZSldIGlmIGRpcmVjdGlvbj09J2Rvd24nIGVsc2UgWyctLWRhdGEtYmluYXJ5JywnQCcrc3RyKHBheWxvYWQpLCdodHRwczov'
    'L3NwZWVkLmNsb3VkZmxhcmUuY29tL19fdXAnXQogICAgICAgIHI9aW5zaWRlKGJhc2UrZXh0cmEsdGltZW91dD0xNCxjaGVj'
    'az1GYWxzZSkKICAgICAgICB0cnk6CiAgICAgICAgICAgIGNvZGUsZG93bix1cCxlbGFwc2VkLGxhdGVuY3k9ci5zdGRvdXQu'
    'c3BsaXQoKQogICAgICAgICAgICBjb3VudD1mbG9hdChkb3duIGlmIGRpcmVjdGlvbj09J2Rvd24nIGVsc2UgdXApCiAgICAg'
    'ICAgICAgIGlmIHIucmV0dXJuY29kZSBvciBjb2RlIT0nMjAwJyBvciBjb3VudDxzaXplOnJhaXNlIFZhbHVlRXJyb3IoKQog'
    'ICAgICAgICAgICByZXN1bHRzLmFwcGVuZCgoY291bnQqOC9tYXgoLjAwMSxmbG9hdChlbGFwc2VkKSkvMWU2LGZsb2F0KGxh'
    'dGVuY3kpKjEwMDApKQogICAgICAgIGV4Y2VwdCAoVmFsdWVFcnJvcixUeXBlRXJyb3IpOnJldHVybiB7J2F2YWlsYWJsZSc6'
    'RmFsc2V9CiAgICByZXR1cm4geydhdmFpbGFibGUnOlRydWUsJ2Rvd25sb2FkX21icHMnOnJvdW5kKHJlc3VsdHNbMF1bMF0s'
    'MiksJ3VwbG9hZF9tYnBzJzpyb3VuZChyZXN1bHRzWzFdWzBdLDIpLAogICAgICAgICAgICAnbGF0ZW5jeV9tcyc6cm91bmQo'
    'bWF4KHhbMV0gZm9yIHggaW4gcmVzdWx0cyksMSksJ3NhbXBsZV9ieXRlcyc6c2l6ZX0KCgpkZWYgdHJhZmZpY190b3RhbCgp'
    'OgogICAgdHJ5OgogICAgICAgIHN0YXRzPVBhdGgoJy9zeXMvY2xhc3MvbmV0JykvRlVMTF9IT1NULydzdGF0aXN0aWNzJwog'
    'ICAgICAgIHJldHVybiBzdW0oaW50KChzdGF0cy9uYW1lKS5yZWFkX3RleHQoKSkgZm9yIG5hbWUgaW4gKCdyeF9ieXRlcycs'
    'J3R4X2J5dGVzJykpCiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcik6cmV0dXJuIDAKCgpkZWYgc3BlZWRfZGVncmFk'
    'ZWQoc2FtcGxlLGJhc2VsaW5lKToKICAgICMgUmVxdWlyZSB1c2FibGUgc2FtcGxlcyBhbmQgYSBtZWFuaW5nZnVsIGJhc2Vs'
    'aW5lIGluIHRoZSBhZmZlY3RlZCBkaXJlY3Rpb24uCiAgICByZXR1cm4gYm9vbChzYW1wbGUuZ2V0KCdhdmFpbGFibGUnKSBh'
    'bmQgYW55KAogICAgICAgIGJhc2VsaW5lLmdldChrLDApPj0yIGFuZCBzYW1wbGUuZ2V0KGssMCk8YmFzZWxpbmVba10qLjIK'
    'ICAgICAgICBmb3IgayBpbiAoJ2Rvd25sb2FkX21icHMnLCd1cGxvYWRfbWJwcycpKSkKCgpkZWYgd29ya2VyKCk6CiAgICBn'
    'bG9iYWwgU1RPUAogICAgU1RPUD1GYWxzZQogICAgc2lnbmFsLnNpZ25hbChzaWduYWwuU0lHVEVSTSxsYW1iZGEgKl86Z2xv'
    'YmFscygpLl9fc2V0aXRlbV9fKCdTVE9QJyxUcnVlKSkKICAgIHNpZ25hbC5zaWduYWwoc2lnbmFsLlNJR0lOVCxsYW1iZGEg'
    'Kl86Z2xvYmFscygpLl9fc2V0aXRlbV9fKCdTVE9QJyxUcnVlKSkKICAgIGF0dGVtcHRzPTAKICAgIHdoaWxlIG5vdCBTVE9Q'
    'OgogICAgICAgIHdvcmtlcl9vbmNlKCkKICAgICAgICBpZiBTVE9QIG9yIG5vdCBwYW5pY19lbmFibGVkKCk6cmV0dXJuCiAg'
    'ICAgICAgYXR0ZW1wdHMrPTEKICAgICAgICBzdGFnZSgncmVwYWlyaW5nJywn0J/QsNC90LjRh9C10YHQutC40Lkg0L/QvtC4'
    '0YHQujog0L/QvtCy0YLQvtGA0Y/RjiDQv9C+0LTQs9C+0YLQvtCy0LrRgyBWUE4uJyw1LAogICAgICAgICAgICAgIGFjdGl2'
    'ZT1GYWxzZSxyZXRyeT1hdHRlbXB0cykKICAgICAgICByZWNvdmVyeV9wYXVzZShtaW4oMzAsNSphdHRlbXB0cykpCgoKZGVm'
    'IHdvcmtlcl9vbmNlKCk6CiAgICBkYWVtb249Tm9uZQogICAgcmFuaz1yYW5rX2FwaS5SYW5raW5nKFJPT1QvJ3Jhbmtpbmcu'
    'anNvbicsW3hbJ2lkJ10gZm9yIHggaW4gQ0FORElEQVRFU10pCiAgICB0cnk6CiAgICAgICAgY2xlYW51cCgpO3JlZnJlc2hf'
    'cmV0YWluZWRfZ3VhcmQoKQogICAgICAgIHN0YWdlKCdwcmVwYXJlJywn0JPQvtGC0L7QstC70Y4g0LfQsNGJ0LjRidGR0L3Q'
    'vdGL0LUg0LzQsNGA0YjRgNGD0YLRiy4nLDUsYWN0aXZlPUZhbHNlLG1ldHJpY3M9e30sZXJyb3JfY29kZT0nJyxzY29wZT0n'
    'c2VsZWN0ZWQnIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKSBlbHNl'
    'ICdmdWxsLWRldmljZScscm91dGluZ193b3JrZXJfcGlkPW9zLmdldHBpZCgpKQogICAgICAgIHNldHVwX25ldHdvcmsoKQog'
    'ICAgICAgIGlkZW50aXR5LF89ZW5yb2xsKCkKICAgICAgICBzeW5jX2RldmljZV9uYW1lKCkKICAgICAgICBjbGVhbnVwKCkK'
    'ICAgICAgICBsb2FkZWQ9cmFuay5sb2FkKCkKICAgICAgICBpZiBsb2FkZWQgYW5kIHJhbmsubWlncmF0ZWQ6CiAgICAgICAg'
    'ICAgIHJhbmsuc2F2ZSgpCiAgICAgICAgc2VsZWN0ZWQ9c2VsZWN0ZWRfcm91dGUoKQogICAgICAgIHJlYnVpbGQ9KFJPT1Qv'
    'J3JlY2FsaWJyYXRlJykuZXhpc3RzKCkgb3IgKHNlbGVjdGVkPT0nYXV0bycgYW5kIG5vdCBsb2FkZWQpCiAgICAgICAgaWYg'
    'bm90IGxvYWRlZDpyYW5rLmJvb3RzdHJhcCgpCiAgICAgICAgaWYgcmVidWlsZCBhbmQgbm90IHBhbmljX2VuYWJsZWQoKToK'
    'ICAgICAgICAgICAgbWVhc3VyZW1lbnRzPXt9CiAgICAgICAgICAgIGZvciBpLGNhbmRpZGF0ZSBpbiBlbnVtZXJhdGUoQ0FO'
    'RElEQVRFUyk6CiAgICAgICAgICAgICAgICBpZiBTVE9QOnJldHVybgogICAgICAgICAgICAgICAgc3RhZ2UoJ3Jhbmtpbmcn'
    'LCfQn9GA0L7QstC10YDRj9GOINC80LDRgNGI0YDRg9GCOiAnK2NhbmRpZGF0ZVsnbGFiZWwnXSwxMCtpbnQoaSo2MC9sZW4o'
    'Q0FORElEQVRFUykpLGFjdGl2ZT1GYWxzZSxwYXRoPWNhbmRpZGF0ZVsnaWQnXSkKICAgICAgICAgICAgICAgIHRyeToKICAg'
    'ICAgICAgICAgICAgICAgICBkYWVtb249c3RhcnRfY2FuZGlkYXRlKGNhbmRpZGF0ZSxpZGVudGl0eSxoYW5kc2hha2VfdGlt'
    'ZW91dD04KQogICAgICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICAgICAgaW50ZWdyaXR5PWRvd25s'
    'b2FkKDEwNDg1NzYpWydpbnRlZ3JpdHknXQogICAgICAgICAgICAgICAgICAgIGV4Y2VwdCBSdW50aW1lRXJyb3IgYXMgZXJy'
    'b3I6CiAgICAgICAgICAgICAgICAgICAgICAgIGlmIHN0cihlcnJvcik9PSdpbnRlZ3JpdHlfZmFpbGVkJzpyYWlzZQogICAg'
    'ICAgICAgICAgICAgICAgICAgICBpbnRlZ3JpdHk9Tm9uZQogICAgICAgICAgICAgICAgICAgIGV4Y2VwdCAoT1NFcnJvcixW'
    'YWx1ZUVycm9yLHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpOgogICAgICAgICAgICAgICAgICAgICAgICBpbnRlZ3JpdHk9'
    'Tm9uZQogICAgICAgICAgICAgICAgICAgIG1lYXN1cmVtZW50c1tjYW5kaWRhdGVbJ2lkJ11dPXsnb2snOlRydWUsKipzcGVl'
    'ZF9zYW1wbGUoMjA5NzE1MiBpZiBpbnRlZ3JpdHkgaXMgVHJ1ZSBlbHNlIDEwNDg1NzYpLCdpbnRlZ3JpdHknOmludGVncml0'
    'eX0KICAgICAgICAgICAgICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLFJ1bnRpbWVFcnJvcixzdWJwcm9jZXNzLlRp'
    'bWVvdXRFeHBpcmVkKToKICAgICAgICAgICAgICAgICAgICBpZiBTVE9QOnJldHVybgogICAgICAgICAgICAgICAgICAgIG1l'
    'YXN1cmVtZW50c1tjYW5kaWRhdGVbJ2lkJ11dPXsnb2snOkZhbHNlfQogICAgICAgICAgICAgICAgZmluYWxseToKICAgICAg'
    'ICAgICAgICAgICAgICBzdG9wX2NhbmRpZGF0ZShkYWVtb24pO2RhZW1vbj1Ob25lCiAgICAgICAgICAgIHJhbmsuYnVpbGQo'
    'bWVhc3VyZW1lbnRzKQogICAgICAgICAgICAoUk9PVC8ncmVjYWxpYnJhdGUnKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQog'
    'ICAgICAgIGNhbmRpZGF0ZXM9e3hbJ2lkJ106eCBmb3IgeCBpbiBDQU5ESURBVEVTfQogICAgICAgIGN1cnJlbnQ9c2VsZWN0'
    'ZWQgaWYgc2VsZWN0ZWQhPSdhdXRvJyBlbHNlIG5leHQoaXRlcihyYW5rLmNhbmRpZGF0ZXMoKSksTm9uZSkKICAgICAgICBw'
    'ZW5kaW5nPVtdCiAgICAgICAgbWlzc2VkPTAKICAgICAgICB3aGlsZSBjdXJyZW50IGFuZCBub3QgU1RPUDoKICAgICAgICAg'
    'ICAgY2FuZGlkYXRlPWNhbmRpZGF0ZXNbY3VycmVudF0KICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgc3RhZ2Uo'
    'J2hhbmRzaGFrZScsJ9Cf0L7QtNC60LvRjtGH0LDRjjogJytjYW5kaWRhdGVbJ2xhYmVsJ10sNzUsYWN0aXZlPUZhbHNlLHBh'
    'dGg9Y3VycmVudCkKICAgICAgICAgICAgICAgIHF1aWNrPShzZWxlY3RlZD09J2F1dG8nIG9yIHBhbmljX2VuYWJsZWQoKSkg'
    'YW5kIGxlbihjYW5kaWRhdGVzKT4xIGFuZCBtaXNzZWQ8bGVuKGNhbmRpZGF0ZXMpCiAgICAgICAgICAgICAgICBkYWVtb249'
    'c3RhcnRfY2FuZGlkYXRlKGNhbmRpZGF0ZSxpZGVudGl0eSxoYW5kc2hha2VfdGltZW91dD03IGlmIHF1aWNrIGVsc2UgMzUp'
    'CiAgICAgICAgICAgICAgICBzdGFnZSgncm91dGluZycsJ9Cf0L7QtNC60LvRjtGH0LDRjiDRgtGA0LDRhNC40Log0Log0L/R'
    'gNC+0LLQtdGA0LXQvdC90L7QvNGDINC80LDRgNGI0YDRg9GC0YMuJyw5MikKICAgICAgICAgICAgICAgIGRuc193YXJuaW5n'
    'ID0gYWN0aXZhdGVfZnVsbChjYW5kaWRhdGVbJ2FkZHJlc3MnXSkKICAgICAgICAgICAgICAgIHN0YWdlKCdjb25uZWN0ZWQn'
    'LGNvbm5lY3RlZF9tZXNzYWdlKGNhbmRpZGF0ZVsnbGFiZWwnXSwgZG5zX3dhcm5pbmcpLDEwMCxhY3RpdmU9VHJ1ZSxwYXRo'
    'PWN1cnJlbnQsCiAgICAgICAgICAgICAgICAgICAgICBtZXRyaWNzPXJhbmsuZGF0YVsnZW50cmllcyddW2N1cnJlbnRdLHNp'
    'bmNlPWludCh0aW1lLnRpbWUoKSksZXJyb3JfY29kZT0nJykKICAgICAgICAgICAgICAgIHBlbmRpbmcuY2xlYXIoKQogICAg'
    'ICAgICAgICAgICAgbWlzc2VkPTAKICAgICAgICAgICAgICAgIGZhaWx1cmVzPTA7c2xvdz0wO2xhc3RfdHJhZmZpYz10cmFm'
    'ZmljX3RvdGFsKCk7bmV4dF9zcGVlZD10aW1lLm1vbm90b25pYygpKzYwMCtzZWNyZXRzLnJhbmRiZWxvdyg2MCk7bmV4dF9l'
    'Z3Jlc3M9dGltZS5tb25vdG9uaWMoKSsxMAogICAgICAgICAgICAgICAgd2hpbGUgbm90IFNUT1A6CiAgICAgICAgICAgICAg'
    'ICAgICAgZm9yIF8gaW4gcmFuZ2UoMyBpZiBmYWlsdXJlcyBlbHNlICgyMCBpZiBwYW5pY19lbmFibGVkKCkgZWxzZSAzMCkp'
    'OgogICAgICAgICAgICAgICAgICAgICAgICBpZiBTVE9QOmJyZWFrCiAgICAgICAgICAgICAgICAgICAgICAgIGlmIGRhZW1v'
    'bi5wb2xsKCkgaXMgbm90IE5vbmUgb3IgKFRMU19QUk9DRVNTIGlzIG5vdCBOb25lIGFuZCBUTFNfUFJPQ0VTUy5wb2xsKCkg'
    'aXMgbm90IE5vbmUpOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdjYXJyaWVyX3N0'
    'b3BwZWQnKQogICAgICAgICAgICAgICAgICAgICAgICB0aW1lLnNsZWVwKC4xKQogICAgICAgICAgICAgICAgICAgIGlmIFNU'
    'T1A6YnJlYWsKICAgICAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICAgICAgICAgIGlmIHBvbGljeSBpcyBu'
    'b3QgTm9uZTpwb2xpY3kuZW5zdXJlX3JvdXRlKCkKICAgICAgICAgICAgICAgICAgICAgICAgaWYgRE5TX1BST0NFU1MgaXMg'
    'Tm9uZSBvciBETlNfUFJPQ0VTUy5wb2xsKCkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzdGFn'
    'ZSgncmVwYWlyaW5nJywn0J/QtdGA0LXQt9Cw0L/Rg9GB0LrQsNGOINC30LDRidC40YnRkdC90L3Ri9C5IEROUy4nLDkwLGFj'
    'dGl2ZT1GYWxzZSxlcnJvcl9jb2RlPSdwcml2YXRlX2Ruc19zdG9wcGVkJykKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IHN0YXJ0X25hbWVzcGFjZV9kbnMoKQogICAgICAgICAgICAgICAgICAgICAgICBub3c9dGltZS5tb25vdG9uaWMoKQogICAg'
    'ICAgICAgICAgICAgICAgICAgICBjaGVja19lZ3Jlc3M9Ym9vbChmYWlsdXJlcyBvciBub3c+PW5leHRfZWdyZXNzKQogICAg'
    'ICAgICAgICAgICAgICAgICAgICBoZWFsdGh5PXBhdGhfaGVhbHRoeShkYWVtb24sY2hlY2tfZWdyZXNzPWNoZWNrX2VncmVz'
    'cykKICAgICAgICAgICAgICAgICAgICAgICAgaWYgaGVhbHRoeSBhbmQgY2hlY2tfZWdyZXNzOgogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgbmV4dF9lZ3Jlc3M9bm93KzEwCiAgICAgICAgICAgICAgICAgICAgICAgIGlmIGhlYWx0aHk6CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBkbnNfd2FybmluZyA9IGNoZWNrX3N5c3RlbV9kbnMoKQogICAgICAgICAgICAgICAg'
    'ICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLFJ1bnRpbWVFcnJvcixzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKTpo'
    'ZWFsdGh5PUZhbHNlCiAgICAgICAgICAgICAgICAgICAgZmFpbHVyZXM9MCBpZiBoZWFsdGh5IGVsc2UgZmFpbHVyZXMrMQog'
    'ICAgICAgICAgICAgICAgICAgIGlmIGZhaWx1cmVzPj0yOnJhaXNlIFJ1bnRpbWVFcnJvcigncGF0aF9oZWFsdGhfZmFpbGVk'
    'JykKICAgICAgICAgICAgICAgICAgICBpZiBub3QgaGVhbHRoeToKICAgICAgICAgICAgICAgICAgICAgICAgc3RhZ2UoJ2No'
    'ZWNraW5nJywn0J7RgtCy0LXRgiDQt9Cw0LTQtdGA0LbQuNCy0LDQtdGC0YHRjy4g0J/RgNC+0LLQtdGA0Y/RjiDRgtC10LrR'
    'g9GJ0LjQuSDQvNCw0YDRiNGA0YPRgi4nLDkwLGFjdGl2ZT1GYWxzZSkKICAgICAgICAgICAgICAgICAgICAgICAgY29udGlu'
    'dWUKICAgICAgICAgICAgICAgICAgICBpZiB0aW1lLm1vbm90b25pYygpPj1uZXh0X3NwZWVkOgogICAgICAgICAgICAgICAg'
    'ICAgICAgICB0cmFmZmljPXRyYWZmaWNfdG90YWwoKQogICAgICAgICAgICAgICAgICAgICAgICBpZiBub3Qgc2xvdyBhbmQg'
    'dHJhZmZpYy1sYXN0X3RyYWZmaWM8NDE5NDMwNDoKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGxhc3RfdHJhZmZpYz10'
    'cmFmZmljO25leHRfc3BlZWQ9dGltZS5tb25vdG9uaWMoKSs2MDArc2VjcmV0cy5yYW5kYmVsb3coNjApCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBsYXN0X3RyYWZmaWM9dHJhZmZpYwogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgc2FtcGxlPXNwZWVkX3NhbXBsZSgyMDk3MTUyKTtiYXNlbGluZT1yYW5rLmRhdGFb'
    'J2VudHJpZXMnXVtjdXJyZW50XQogICAgICAgICAgICAgICAgICAgICAgICAgICAgZGVncmFkZWQ9c3BlZWRfZGVncmFkZWQo'
    'c2FtcGxlLGJhc2VsaW5lKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgc2xvdz1zbG93KzEgaWYgZGVncmFkZWQgZWxz'
    'ZSAwCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBuZXh0X3NwZWVkPXRpbWUubW9ub3RvbmljKCkrKDIwIGlmIHNsb3cg'
    'ZWxzZSA2MDArc2VjcmV0cy5yYW5kYmVsb3coNjApKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgaWYgc2xvdz49Mzpy'
    'YWlzZSBSdW50aW1lRXJyb3IoJ2NvbmZpcm1lZF9zcGVlZF9kcm9wJykKICAgICAgICAgICAgICAgICAgICBzdGFnZSgnY29u'
    'bmVjdGVkJyxjb25uZWN0ZWRfbWVzc2FnZShjYW5kaWRhdGVbJ2xhYmVsJ10sIGRuc193YXJuaW5nKSwxMDAsYWN0aXZlPVRy'
    'dWUscGF0aD1jdXJyZW50LGVycm9yX2NvZGU9JycpCiAgICAgICAgICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLFJ1'
    'bnRpbWVFcnJvcixzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKSBhcyBleGM6CiAgICAgICAgICAgICAgICBpZiBTVE9QOmJy'
    'ZWFrCiAgICAgICAgICAgICAgICByZWFzb249c3RyKGV4YykgaWYgcmUuZnVsbG1hdGNoKCdbYS16X117MSw2NH0nLHN0cihl'
    'eGMpKSBlbHNlICdjb25uZWN0aW9uX2ZhaWxlZCcKICAgICAgICAgICAgICAgICMgQSBtaXNzaW5nIHBoeXNpY2FsIGludGVy'
    'ZmFjZSBpcyBub3QgYSB0cmFuc3BvcnQncyBkZWZlYXQuCiAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICAg'
    'ICAgcm91dGU9cGh5c2ljYWxfcm91dGUoKTtjYXJyaWVyPVBhdGgoJy9zeXMvY2xhc3MvbmV0Jykvcm91dGVbJ2RldiddLydj'
    'YXJyaWVyJwogICAgICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICAgICAgb2ZmbGluZT1jYXJyaWVy'
    'LmV4aXN0cygpIGFuZCBjYXJyaWVyLnJlYWRfdGV4dCgpLnN0cmlwKCk9PScwJwogICAgICAgICAgICAgICAgICAgIGV4Y2Vw'
    'dCBPU0Vycm9yOgogICAgICAgICAgICAgICAgICAgICAgICBvcGVyc3RhdGU9UGF0aCgnL3N5cy9jbGFzcy9uZXQnKS9yb3V0'
    'ZVsnZGV2J10vJ29wZXJzdGF0ZScKICAgICAgICAgICAgICAgICAgICAgICAgdHJ5Om9mZmxpbmU9b3BlcnN0YXRlLmV4aXN0'
    'cygpIGFuZCBvcGVyc3RhdGUucmVhZF90ZXh0KCkuc3RyaXAoKT09J2Rvd24nCiAgICAgICAgICAgICAgICAgICAgICAgIGV4'
    'Y2VwdCBPU0Vycm9yOm9mZmxpbmU9RmFsc2UKICAgICAgICAgICAgICAgIGV4Y2VwdCAoT1NFcnJvcixSdW50aW1lRXJyb3Ip'
    'Om9mZmxpbmU9VHJ1ZQogICAgICAgICAgICAgICAgcm90YXRpbmc9c2VsZWN0ZWQ9PSdhdXRvJyBvciBwYW5pY19lbmFibGVk'
    'KCkKICAgICAgICAgICAgICAgIGlmIG9mZmxpbmU6CiAgICAgICAgICAgICAgICAgICAgcGVuZGluZy5jbGVhcigpCiAgICAg'
    'ICAgICAgICAgICAgICAgbWlzc2VkPTAKICAgICAgICAgICAgICAgIGVsaWYgcm90YXRpbmc6CiAgICAgICAgICAgICAgICAg'
    'ICAgaWYgbm90IHBlbmRpbmc6CiAgICAgICAgICAgICAgICAgICAgICAgIHBlbmRpbmc9cmVjb3Zlcnlfb3JkZXIocmFuayxj'
    'dXJyZW50KQogICAgICAgICAgICAgICAgICAgIGN1cnJlbnQ9cGVuZGluZy5wb3AoMCkKICAgICAgICAgICAgICAgICAgICBt'
    'aXNzZWQrPTEKICAgICAgICAgICAgICAgIHN0YWdlKCdyZXBhaXJpbmcnLCfQodCy0Y/Qt9GMINC/0L7RgtC10YDRj9C90LAu'
    'INCf0LXRgNC10LrQu9GO0YfQsNGOINC30LDRidC40YnRkdC90L3Ri9C5INC80LDRgNGI0YDRg9GCLicgaWYgbm90IG9mZmxp'
    'bmUgZWxzZSAn0J7QttC40LTQsNGOINCy0L7RgdGB0YLQsNC90L7QstC70LXQvdC40Y8g0YTQuNC30LjRh9C10YHQutC+0Lkg'
    '0YHQtdGC0LguJyw2NSwKICAgICAgICAgICAgICAgICAgICAgIGFjdGl2ZT1GYWxzZSxlcnJvcl9jb2RlPXJlYXNvbikKICAg'
    'ICAgICAgICAgICAgIHJlY292ZXJ5X3BhdXNlKDIgaWYgb2ZmbGluZSBlbHNlICguMiBpZiByb3RhdGluZyBhbmQgcGVuZGlu'
    'ZyBlbHNlIDMpKQogICAgICAgICAgICBmaW5hbGx5OgogICAgICAgICAgICAgICAgc3RvcF9jYW5kaWRhdGUoZGFlbW9uKTtk'
    'YWVtb249Tm9uZQogICAgICAgIGlmIG5vdCBTVE9QOgogICAgICAgICAgICBzdGFnZSgnZmFpbGVkJywn0J3QtdGCINC90LDR'
    'gdGC0YDQvtC10L3QvdGL0YUg0LzQsNGA0YjRgNGD0YLQvtCyLicsMCwKICAgICAgICAgICAgICAgICAgYWN0aXZlPUZhbHNl'
    'LGVycm9yX2NvZGU9J3JhbmtpbmdfZXhoYXVzdGVkJykKICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLFJ1bnRpbWVF'
    'cnJvcixzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKSBhcyBleGM6CiAgICAgICAgaWYgbm90IFNUT1A6CiAgICAgICAgICAg'
    'IGNvZGU9c3RyKGV4YykgaWYgcmUuZnVsbG1hdGNoKCdbYS16X117MSw2NH0nLHN0cihleGMpKSBlbHNlICdjb25uZWN0aW9u'
    'X2ZhaWxlZCcKICAgICAgICAgICAgc3RhZ2UoJ2ZhaWxlZCcsJ9Cd0LUg0YPQtNCw0LvQvtGB0Ywg0L/QvtC00LPQvtGC0L7Q'
    'stC40YLRjCBWUE4uINCd0LDQttC80LjRgtC1IMKr0JLQvtGB0YHRgtCw0L3QvtCy0LjRgtGMwrsuJywwLGFjdGl2ZT1GYWxz'
    'ZSxlcnJvcl9jb2RlPWNvZGUpCiAgICBmaW5hbGx5OgogICAgICAgIHN0b3BfY2FuZGlkYXRlKGRhZW1vbikKICAgICAgICBp'
    'ZiBTVE9QOnN0YWdlKCdvZmYnLCdWUE4g0LLRi9C60LvRjtGH0LXQvS4nLDAsYWN0aXZlPUZhbHNlKQo='
)
NETWORK_POLICY_PY_B64 = (
    'IiIiTG9jYWwgdHJhZmZpYyBzZWxlY3Rpb24gZm9yIHRoZSB0b2tlbiB0dW5uZWwuIE5vIHJlbW90ZSBwcm94eSBwcm90b2Nv'
    'bC4iIiIKaW1wb3J0IGZjbnRsCmltcG9ydCBpcGFkZHJlc3MKaW1wb3J0IGpzb24KaW1wb3J0IG9zCmZyb20gcGF0aGxpYiBp'
    'bXBvcnQgUGF0aAppbXBvcnQgcmUKaW1wb3J0IHNodXRpbAppbXBvcnQgdGltZQoKYXBpID0gTm9uZQp0dW5uZWwgPSBOb25l'
    'ClBBVEggPSBQYXRoKCcvZXRjL3Zwbi1tYW5hZ2VyL3BvbGljeS5qc29uJykKUlVOID0gUGF0aCgnL3J1bi92cG4tbWFuYWdl'
    'cicpClNFUlZJQ0UgPSAnZXZnZW5pdW0tcG9saWN5LnNlcnZpY2UnCldBWURST0lEX1NFUlZJQ0UgPSAnZXZnZW5pdW0td2F5'
    'ZHJvaWQtbmV0d29yay5zZXJ2aWNlJwpUVU4gPSAnZXZuLXBvbGljeScKRElSRUNUID0gMHg0NTU2NEUzMQpWUE4gPSAweDQ1'
    'NTY0RTMyCkRJUkVDVF9TQ09QRSA9IDB4NDU1NjRFMzMKRElSRUNUX1NDT1BFX1RBQkxFID0gJ2V2Z2VuaXVtX2RpcmVjdF9z'
    'Y29wZScKRElSRUNUX1NMSUNFID0gJ2FwcC1ldmdlbml1bWRpcmVjdC5zbGljZScKUEhZU0lDQUxfVEFCTEUgPSAnNTE4MzAn'
    'ClZQTl9UQUJMRSA9ICc1MTgzMScKRE5TX1BPUlQgPSAxODU1MwpDSEVDS19QT1JUID0gMTg1NTQKIyBTbmFwc2hvdCBvZiBW'
    'YWx2ZSBHZXRTRFJDb25maWcgZm9yIGFwcCAxNDIyNDUwLCBzeW5jaHJvbml6ZWQgZHVyaW5nIHJlbGVhc2UgYnVpbGRzLgpE'
    'RUFETE9DS19TRFIgPSB7J3JldmlzaW9uJzogMTc5NDI2ODQzMywgJ2dyb3Vwcyc6IFt7J2ZpcnN0JzogMjcwMTUsICdsYXN0'
    'JzogMjcwNjAsICdhZGRyZXNzZXMnOiBbJzQ1LjEyMS4xODQuNScsICc0NS4xMjEuMTg0LjYnLCAnNDUuMTIxLjE4NC4yNCcs'
    'ICc0NS4xMjEuMTg0LjI1JywgJzQ1LjEyMS4xODQuMjYnLCAnNDUuMTIxLjE4NC4yNycsICc4OS4yMjIuMTA4LjE2MScsICc4'
    'OS4yMjIuMTA4LjE2MicsICc4OS4yMjIuMTE3LjE5NCcsICc4OS4yMjIuMTE3LjIwMCcsICcxMDMuMTAuMTI0LjExNicsICcx'
    'MDMuMTAuMTI0LjExNycsICcxMDMuMTAuMTI0LjExOCcsICcxMDMuMTAuMTI0LjExOScsICcxMDMuMTAuMTI0LjEyMCcsICcx'
    'MDMuMTAuMTI0LjEyMScsICcxMDMuMjguNTQuMTYzJywgJzEwMy4yOC41NC4xNjQnLCAnMTAzLjI4LjU0LjE2NycsICcxMDMu'
    'MjguNTQuMTcyJywgJzEwMy4yOC41NC4xNzQnLCAnMTAzLjI4LjU0LjE3OScsICcxMDMuMjguNTQuMTgwJywgJzEwMy4yOC41'
    'NC4xODMnLCAnMTAzLjI4LjU0LjE4OCcsICcxMDMuMjguNTQuMTg5JywgJzE0Ni42Ni4xNTIuMzYnLCAnMTQ2LjY2LjE1Mi4z'
    'NycsICcxNDYuNjYuMTUyLjQxJywgJzE0Ni42Ni4xNTIuNDInLCAnMTQ2LjY2LjE1NS42NicsICcxNDYuNjYuMTU1LjY3Jywg'
    'JzE0Ni42Ni4xNTUuNjgnLCAnMTQ2LjY2LjE1NS42OScsICcxNDYuNjYuMTU1LjcyJywgJzE0Ni42Ni4xNTUuNzMnLCAnMTUy'
    'LjIzMy41Mi45NycsICcxNTIuMjMzLjUyLjk4JywgJzE1NS4xMzMuMjI0LjIwJywgJzE1NS4xMzMuMjI0LjIxJywgJzE1NS4x'
    'MzMuMjI3LjM1JywgJzE1NS4xMzMuMjI3LjQwJywgJzE1NS4xMzMuMjI3LjQxJywgJzE1NS4xMzMuMjI3LjUxJywgJzE1NS4x'
    'MzMuMjI3LjU2JywgJzE1NS4xMzMuMjI3LjU3JywgJzE1NS4xMzMuMjM4LjE3OCcsICcxNTUuMTMzLjIzOC4xOTQnLCAnMTU1'
    'LjEzMy4yNDQuMzUnLCAnMTU1LjEzMy4yNDQuMzYnLCAnMTU1LjEzMy4yNDQuNTEnLCAnMTU1LjEzMy4yNDQuNTInLCAnMTU1'
    'LjEzMy4yNDYuMzQnLCAnMTU1LjEzMy4yNDYuMzknLCAnMTU1LjEzMy4yNDYuNDAnLCAnMTU1LjEzMy4yNDYuNTAnLCAnMTU1'
    'LjEzMy4yNDguMzYnLCAnMTU1LjEzMy4yNDguMzcnLCAnMTU1LjEzMy4yNDguNDAnLCAnMTU1LjEzMy4yNDguNDEnLCAnMTU1'
    'LjEzMy4yNDkuMTYzJywgJzE1NS4xMzMuMjQ5LjE3OScsICcxNTUuMTMzLjI1Mi4zNycsICcxNTUuMTMzLjI1Mi4zOCcsICcx'
    'NTUuMTMzLjI1Mi41MicsICcxNTUuMTMzLjI1Mi41MycsICcxNTUuMTMzLjI1Mi44NCcsICcxNTUuMTMzLjI1Mi44NScsICcx'
    'NTUuMTMzLjI1Mi44NicsICcxNTUuMTMzLjI1Mi44NycsICcxNTUuMTMzLjI1Mi44OCcsICcxNTUuMTMzLjI1Mi44OScsICcx'
    'NTUuMTMzLjI1NS45OCcsICcxNTUuMTMzLjI1NS45OScsICcxNTUuMTMzLjI1NS4xNjInLCAnMTU1LjEzMy4yNTUuMTYzJywg'
    'JzE2Mi4yNTQuMTk2LjY2JywgJzE2Mi4yNTQuMTk2LjcwJywgJzE2Mi4yNTQuMTk2LjgyJywgJzE2Mi4yNTQuMTk2Ljg1Jywg'
    'JzE2Mi4yNTQuMTk4LjQxJywgJzE2Mi4yNTQuMTk4LjQyJywgJzE2Mi4yNTQuMTk4LjQzJywgJzE2Mi4yNTQuMTk4LjQ3Jywg'
    'JzE2Mi4yNTQuMTk4LjQ5JywgJzE2Mi4yNTQuMTk4LjUwJywgJzE2Mi4yNTQuMTk4LjUxJywgJzE2Mi4yNTQuMTk4LjEwMScs'
    'ICcxNjIuMjU0LjE5OC4xMDInLCAnMTYyLjI1NC4xOTguMTAzJywgJzE4NS4yNS4xODAuMTgnLCAnMTg1LjI1LjE4MC4xOScs'
    'ICcxODUuMjUuMTgyLjE4JywgJzE4NS4yNS4xODIuMTknLCAnMTg1LjI1LjE4Mi41MCcsICcxODUuMjUuMTgyLjUxJywgJzE4'
    'NS4yNS4xODMuMTYzJywgJzE4NS4yNS4xODMuMTc5JywgJzIxMi4xMDIuNjMuMTM5JywgJzIxMi4xMDIuNjMuMTQwJ119LCB7'
    'J2ZpcnN0JzogMjcwMTUsICdsYXN0JzogMjcwNzgsICdhZGRyZXNzZXMnOiBbJzE1NS4xMzMuMjI1LjE4JywgJzE1NS4xMzMu'
    'MjI1LjE5J119LCB7J2ZpcnN0JzogMjcwMTUsICdsYXN0JzogMjcxNDAsICdhZGRyZXNzZXMnOiBbJzEwMy4xMC4xMjUuMjAn'
    'LCAnMTAzLjEwLjEyNS4yMScsICcxMDMuMTAuMTI1LjQwJywgJzEwMy4xMC4xMjUuNDEnLCAnMTU1LjEzMy4yMjYuNjgnLCAn'
    'MTU1LjEzMy4yMjYuNzAnLCAnMTU1LjEzMy4yMjYuNzInLCAnMTU1LjEzMy4yMjYuNzcnLCAnMTU1LjEzMy4yMjYuODQnLCAn'
    'MTU1LjEzMy4yMjYuODUnLCAnMTU1LjEzMy4yMjYuODYnLCAnMTU1LjEzMy4yMjYuODcnLCAnMTU1LjEzMy4yMzAuMTAwJywg'
    'JzE1NS4xMzMuMjMwLjEwMScsICcxNTUuMTMzLjIzMC4xMDInLCAnMTU1LjEzMy4yMzAuMTE3JywgJzE1NS4xMzMuMjMwLjEx'
    'OScsICcxNTUuMTMzLjIzMC4xMjEnLCAnMTYyLjI1NC4xOTIuODgnLCAnMTYyLjI1NC4xOTIuODknLCAnMTYyLjI1NC4xOTIu'
    'MTAyJywgJzE2Mi4yNTQuMTkyLjEwMycsICcxNjIuMjU0LjE5My43MScsICcxNjIuMjU0LjE5My43MycsICcxNjIuMjU0LjE5'
    'My45OCcsICcxNjIuMjU0LjE5My45OScsICcxNjIuMjU0LjE5NC4zNycsICcxNjIuMjU0LjE5NC4zOCcsICcxNjIuMjU0LjE5'
    'NC41MycsICcxNjIuMjU0LjE5NC41NCcsICcxNjIuMjU0LjE5NS41MicsICcxNjIuMjU0LjE5NS41MycsICcxNjIuMjU0LjE5'
    'NS43MCcsICcxNjIuMjU0LjE5NS43MicsICcxNjIuMjU0LjE5Ny4zNicsICcxNjIuMjU0LjE5Ny4zNycsICcxNjIuMjU0LjE5'
    'Ny40MycsICcxNjIuMjU0LjE5Ny40NScsICcxNjIuMjU0LjE5Ny41MicsICcxNjIuMjU0LjE5Ny41MycsICcxNjIuMjU0LjE5'
    'Ny41NScsICcxNjIuMjU0LjE5Ny41NicsICcxNjIuMjU0LjE5OC4xNTYnLCAnMTYyLjI1NC4xOTkuMTcwJywgJzE2Mi4yNTQu'
    'MTk5LjE3MycsICcxNjIuMjU0LjE5OS4xNzgnLCAnMTYyLjI1NC4xOTkuMTgwJywgJzIwNS4xOTYuNi4xMzUnLCAnMjA1LjE5'
    'Ni42LjE0OSddfV19CkNBVEVHT1JJRVMgPSAoJ2FwcGxpY2F0aW9ucycsJ25ldHdvcmtzJywncG9ydHMnLCdkbnMnKQpCQVNF'
    'ID0gewogJ2FwcGxpY2F0aW9ucyc6IFt7J2lkJzonbWFwcGVyJywndmFsdWUnOidldmdlbml1bS13YXlkcm9pZC1tYXBwZXIn'
    'LCdsYWJlbCc6J1dheWRyb2lkIE1hcHBlcid9XSwKICduZXR3b3Jrcyc6IFt7J2lkJzonbGFuJywndmFsdWUnOidjb25uZWN0'
    'ZWQnLCdsYWJlbCc6J9Cj0YHRgtGA0L7QudGB0YLQstCwINGC0LXQutGD0YnQtdC5INC70L7QutCw0LvRjNC90L7QuSDRgdC1'
    '0YLQuCd9LAogICAgICAgICAgICAgIHsnaWQnOidsaW5rbG9jYWwnLCd2YWx1ZSc6JzE2OS4yNTQuMC4wLzE2JywnbGFiZWwn'
    'OifQo9GB0YLRgNC+0LnRgdGC0LLQsCDRgSDQsNCy0YLQvtC80LDRgtC40YfQtdGB0LrQuNC8INC70L7QutCw0LvRjNC90YvQ'
    'vCDQsNC00YDQtdGB0L7QvCd9LAogICAgICAgICAgICAgIHsnaWQnOidkZWFkbG9jay1zZHInLCd2YWx1ZSc6J1VEUCcsJ2xh'
    'YmVsJzonRGVhZGxvY2s6INGB0LXRgNCy0LXRgNGLIFN0ZWFtIERhdGFncmFtIFJlbGF5J31dLAogJ3BvcnRzJzogW3snaWQn'
    'OidkaXNjb3ZlcnknLCd2YWx1ZSc6J2Rpc2NvdmVyeScsJ2xhYmVsJzon0J7QsdC90LDRgNGD0LbQtdC90LjQtSDRg9GB0YLR'
    'gNC+0LnRgdGC0LI6IG1ETlMsIFNTRFAsIExMTU5SICjRgtC+0LvRjNC60L4g0LvQvtC60LDQu9GM0L3QsNGPINGB0LXRgtGM'
    'KSd9XSwKICdkbnMnOiBbeydpZCc6J3N0dWInLCd2YWx1ZSc6JzEyNy4wLjAuMC84JywnbGFiZWwnOifQodC40YHRgtC10LzQ'
    'vdGL0LkgRE5TINCy0L3Rg9GC0YDQuCDQutC+0LzQv9GM0Y7RgtC10YDQsCd9XQp9CgpkZWYgZGVmYXVsdHMoKToKIHJldHVy'
    'biB7J3NjaGVtYSc6MSwnbW9kZSc6J2FsbCcsJ2luY2x1ZGUnOntjOltdIGZvciBjIGluIENBVEVHT1JJRVN9LCd3YXlkcm9p'
    'ZF9kaXJlY3QnOlRydWUsJ2Rpc2FibGVkX2Jhc2UnOltdLCAnYXBwbGljYXRpb25zJzpbXSwgJ25ldHdvcmtzJzpbXSwgJ3Bv'
    'cnRzJzpbXSwgJ2Rucyc6W119CgpkZWYgbG9hZCgpOgogaWYgbm90IFBBVEguZXhpc3RzKCk6cmV0dXJuIGRlZmF1bHRzKCkK'
    'IHZhbHVlPWpzb24ubG9hZHMoUEFUSC5yZWFkX3RleHQoKSkKIGlmIHZhbHVlLmdldCgnc2NoZW1hJykhPTE6cmFpc2UgUnVu'
    'dGltZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3QsNGPINCy0LXRgNGB0LjRjyDQv9GA0LDQstC40Lsg0LjRgdC60LvRjtGH'
    '0LXQvdC40LkuJykKIHJlc3VsdD17KipkZWZhdWx0cygpLCoqdmFsdWV9CiBpZiByZXN1bHRbJ21vZGUnXSBub3QgaW4gKCdh'
    'bGwnLCdpbmNsdWRlJyk6cmFpc2UgUnVudGltZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3Ri9C5INGA0LXQttC40Lwg0LzQ'
    'sNGA0YjRgNGD0YLQuNC30LDRhtC40LguJykKIHJlc3VsdFsnaW5jbHVkZSddPXsqKmRlZmF1bHRzKClbJ2luY2x1ZGUnXSwq'
    'KnJlc3VsdFsnaW5jbHVkZSddfQogcmV0dXJuIHJlc3VsdAoKZGVmIGluY2x1c2l2ZShwKTpyZXR1cm4gcC5nZXQoJ21vZGUn'
    'LCdhbGwnKT09J2luY2x1ZGUnCgpkZWYgc2F2ZSh2YWx1ZSk6CiBQQVRILnBhcmVudC5ta2RpcihwYXJlbnRzPVRydWUsZXhp'
    'c3Rfb2s9VHJ1ZSkKIHRtcD1QQVRILndpdGhfc3VmZml4KCcubmV3JykKIGZkPW9zLm9wZW4odG1wLG9zLk9fV1JPTkxZfG9z'
    'Lk9fQ1JFQVR8b3MuT19UUlVOQ3xvcy5PX05PRk9MTE9XLDBvNjAwKQogd2l0aCBvcy5mZG9wZW4oZmQsJ3cnKSBhcyBmOmpz'
    'b24uZHVtcCh2YWx1ZSxmLGVuc3VyZV9hc2NpaT1GYWxzZSxpbmRlbnQ9MikKIG9zLnJlcGxhY2UodG1wLFBBVEgpCgpkZWYg'
    'ZW5hYmxlZChwLGNhdCxrZXkpOnJldHVybiBjYXQrJzonK2tleSBub3QgaW4gcFsnZGlzYWJsZWRfYmFzZSddCgpkZWYgbm9y'
    'bWFsaXplKGNhdGVnb3J5LHZhbHVlKToKIHZhbHVlPXN0cih2YWx1ZSkuc3RyaXAoKQogaWYgbm90IHZhbHVlIG9yIGxlbih2'
    'YWx1ZSk+NTEyIG9yIGFueShvcmQoYyk8MzIgZm9yIGMgaW4gdmFsdWUpOnJhaXNlIFZhbHVlRXJyb3IoJ9Cd0LXQutC+0YDR'
    'gNC10LrRgtC90L7QtSDQuNGB0LrQu9GO0YfQtdC90LjQtS4nKQogaWYgY2F0ZWdvcnk9PSdhcHBsaWNhdGlvbnMnOgogIGlm'
    'IG5vdCByZS5mdWxsbWF0Y2gocidbXHcuLyArQCgpXC1dKycsdmFsdWUpOnJhaXNlIFZhbHVlRXJyb3IoJ9Cj0LrQsNC20LjR'
    'gtC1INC40LzRjyDQv9GA0L7RhtC10YHRgdCwINC40LvQuCDQv9C+0LvQvdGL0Lkg0L/Rg9GC0YwuJykKICBpZiAnLycgaW4g'
    'dmFsdWUgYW5kIG5vdCB2YWx1ZS5zdGFydHN3aXRoKCcvJyk6cmFpc2UgVmFsdWVFcnJvcign0J/Rg9GC0Ywg0LTQvtC70LbQ'
    'tdC9INCx0YvRgtGMINCw0LHRgdC+0LvRjtGC0L3Ri9C8LicpCiAgcmV0dXJuIHZhbHVlCiBpZiBjYXRlZ29yeT09J25ldHdv'
    'cmtzJzoKICB0cnk6CiAgIG5ldD1pcGFkZHJlc3MuaXBfbmV0d29yayh2YWx1ZSxzdHJpY3Q9RmFsc2UpCiAgIGlmIG5ldC52'
    'ZXJzaW9uIT00OnJhaXNlIFZhbHVlRXJyb3IoJ9Cf0L7QtNC00LXRgNC20LjQstCw0Y7RgtGB0Y8g0LDQtNGA0LXRgdCwINCy'
    '0LjQtNCwIDE5Mi4xNjguMS4xMC4nKQogICAjIEFkZHJlc3NlcyBvd25lZCBieSBvdXIgdHVubmVscyBjYW5ub3QgYmUgcm91'
    'dGVkIHBoeXNpY2FsbHkuCiAgIHJlc2VydmVkPVsnMTAuNzcuMC4wLzI0Jyx0dW5uZWwuTkVUV09SSyx0dW5uZWwuRlVMTF9O'
    'RVQsJzE5OC4xOC4yNTQuMC8zMCddIGlmIHR1bm5lbCBlbHNlIFsnMTAuNzcuMC4wLzI0JywnMTcyLjI5LjI0Ni4wLzMwJywn'
    'MTcyLjI5LjI0Ny4wLzMwJywnMTk4LjE4LjI1NC4wLzMwJ10KICAgaWYgYW55KG5ldC5vdmVybGFwcyhpcGFkZHJlc3MuaXBf'
    'bmV0d29yayhuKSkgZm9yIG4gaW4gcmVzZXJ2ZWQpOnJhaXNlIFZhbHVlRXJyb3IoJ9CU0LjQsNC/0LDQt9C+0L0g0L/QtdGA'
    '0LXRgdC10LrQsNC10YLRgdGPINGB0L4g0YHQu9GD0LbQtdCx0L3QvtC5INGB0LXRgtGM0Y4gVlBOLiDQlNC+0LHQsNCy0YzR'
    'gtC1INCx0L7Qu9C10LUg0YPQt9C60YPRjiDRgdC10YLRjC4nKQogICByZXR1cm4gc3RyKG5ldCkKICBleGNlcHQgVmFsdWVF'
    'cnJvciBhcyBleGM6CiAgIGlmICcvJyBpbiB2YWx1ZSBvciByZS5mdWxsbWF0Y2gocidbXGQuXSsnLHZhbHVlKTpyYWlzZSBl'
    'eGMKICBleGFjdD12YWx1ZS5zdGFydHN3aXRoKCc9Jyk7dmFsdWU9dmFsdWUubHN0cmlwKCc9JykubG93ZXIoKS5yc3RyaXAo'
    'Jy4nKQogIHRyeTp2YWx1ZT12YWx1ZS5lbmNvZGUoJ2lkbmEnKS5kZWNvZGUoJ2FzY2lpJykKICBleGNlcHQgVW5pY29kZUVy'
    'cm9yOnJhaXNlIFZhbHVlRXJyb3IoJ9Cd0LXQutC+0YDRgNC10LrRgtC90YvQuSDQtNC+0LzQtdC9LicpCiAgaWYgbGVuKHZh'
    'bHVlKT4yNTMgb3Igbm90IGFsbChyZS5mdWxsbWF0Y2gocidbYS16MC05XSg/OlthLXowLTktXXswLDYxfVthLXowLTldKT8n'
    'LHgpIGZvciB4IGluIHZhbHVlLnNwbGl0KCcuJykpOnJhaXNlIFZhbHVlRXJyb3IoJ9CS0LLQtdC00LjRgtC1INC00L7QvNC1'
    '0L0g0LHQtdC3IGh0dHBzOi8vINC4INC/0YPRgtC4LicpCiAgcmV0dXJuICgnPScgaWYgZXhhY3QgZWxzZSAnJykrdmFsdWUK'
    'IGlmIGNhdGVnb3J5PT0nZG5zJzoKICBhZGRyPWlwYWRkcmVzcy5pcF9hZGRyZXNzKHZhbHVlKQogIGlmIGFkZHIudmVyc2lv'
    'biE9NCBvciBhZGRyLmlzX3Vuc3BlY2lmaWVkIG9yIGFkZHIuaXNfbXVsdGljYXN0IG9yIGFkZHIuaXNfbG9vcGJhY2s6cmFp'
    'c2UgVmFsdWVFcnJvcign0KPQutCw0LbQuNGC0LUg0LDQtNGA0LXRgSDQstC90LXRiNC90LXQs9C+INC40LvQuCDQtNC+0LzQ'
    'sNGI0L3QtdCz0L4gRE5TLdGB0LXRgNCy0LXRgNCwOyDQu9C+0LrQsNC70YzQvdGL0LkgRE5TINC90LDRhdC+0LTQuNGC0YHR'
    'jyDQsiDQsdCw0LfQvtCy0YvRhSDQv9GA0LDQstC40LvQsNGFLicpCiAgcmV0dXJuIHN0cihhZGRyKQogaWYgY2F0ZWdvcnk9'
    'PSdwb3J0cyc6CiAgbWF0Y2g9cmUuZnVsbG1hdGNoKHInKHRjcHx1ZHB8Ym90aCk6KFxkezEsNX0pKD86OihvdXR8aW58Ym90'
    'aCkpPycsdmFsdWUubG93ZXIoKSkKICBpZiBub3QgbWF0Y2ggb3Igbm90IDE8PWludChtYXRjaFsyXSk8PTY1NTM1OnJhaXNl'
    'IFZhbHVlRXJyb3IoJ9Ck0L7RgNC80LDRgjogdGNwOjQ0MzpvdXQsIHVkcDoyNTU2NTppbiDQuNC70LggYm90aDoyNTU2NTpi'
    'b3RoLicpCiAgaWYgaW50KG1hdGNoWzJdKT09NTM6cmFpc2UgVmFsdWVFcnJvcignRE5TINC90LDRgdGC0YDQsNC40LLQsNC1'
    '0YLRgdGPINCy0L4g0LLQutC70LDQtNC60LUgRE5TLicpCiAgcmV0dXJuIGYne21hdGNoWzFdfTp7aW50KG1hdGNoWzJdKX06'
    'e21hdGNoWzNdIG9yICJib3RoIn0nCiByYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3QsNGPINC60LDRgtC1'
    '0LPQvtGA0LjRjy4nKQoKZGVmIG1pZ3JhdGlvbihzZXR0aW5ncyk6CiBpZiBQQVRILmV4aXN0cygpOnJldHVybgogcD1kZWZh'
    'dWx0cygpOyByZWplY3RlZD1bXQogaWYgc2V0dGluZ3MuZ2V0KCdjbGlfb25seScsRmFsc2UpOnBbJ21vZGUnXT0naW5jbHVk'
    'ZScKIHNvdXJjZXM9eydhcHBsaWNhdGlvbnMnOnNldHRpbmdzLmdldCgnZGlyZWN0X2FwcHMnKSwnbmV0d29ya3MnOnNldHRp'
    'bmdzLmdldCgnZGlyZWN0X25ldHdvcmtzJyl9CiBmb3IgY2F0ZWdvcnksa2V5IGluIHNvdXJjZXMuaXRlbXMoKToKICBpZiBr'
    'ZXkgYW5kIFBhdGgoa2V5KS5pc19maWxlKCk6CiAgIGZvciBsaW5lIGluIFBhdGgoa2V5KS5yZWFkX3RleHQoKS5zcGxpdGxp'
    'bmVzKCk6CiAgICBzPWxpbmUuc3RyaXAoKQogICAgaWYgbm90IHMgb3Igcy5zdGFydHN3aXRoKCcjJyk6Y29udGludWUKICAg'
    'IHRyeTpwW2NhdGVnb3J5XS5hcHBlbmQobm9ybWFsaXplKGNhdGVnb3J5LHMpKQogICAgZXhjZXB0IFZhbHVlRXJyb3I6cmVq'
    'ZWN0ZWQuYXBwZW5kKHsnY2F0ZWdvcnknOmNhdGVnb3J5LCd2YWx1ZSc6c30pCiBrZXk9c2V0dGluZ3MuZ2V0KCdkaXJlY3Rf'
    'c2l0ZXMnKQogaWYga2V5IGFuZCBQYXRoKGtleSkuaXNfZmlsZSgpOgogIGZvciBsaW5lIGluIFBhdGgoa2V5KS5yZWFkX3Rl'
    'eHQoKS5zcGxpdGxpbmVzKCk6CiAgIHM9bGluZS5zdHJpcCgpCiAgIGlmIG5vdCBzIG9yIHMuc3RhcnRzd2l0aCgnIycpOmNv'
    'bnRpbnVlCiAgIHM9cy5yZXBsYWNlKCdmdWxsOicsJz0nLDEpLnJlbW92ZXByZWZpeCgnZG9tYWluOicpCiAgIHRyeTpwWydu'
    'ZXR3b3JrcyddLmFwcGVuZChub3JtYWxpemUoJ25ldHdvcmtzJyxzKSkKICAgZXhjZXB0IFZhbHVlRXJyb3I6cmVqZWN0ZWQu'
    'YXBwZW5kKHsnY2F0ZWdvcnknOiduZXR3b3JrcycsJ3ZhbHVlJzpzfSkKIGZvciBwcm90byxwb3J0IGluIGFwaS5yZWFkX3Nl'
    'cnZlcl9wb3J0cyhzZXR0aW5ncyk6cFsncG9ydHMnXS5hcHBlbmQoZid7cHJvdG99Ontwb3J0fTppbicpCiBmb3IgYyBpbiBD'
    'QVRFR09SSUVTOnBbY109bGlzdChkaWN0LmZyb21rZXlzKHBbY10pKQogcFsnbWlncmF0aW9uX3NraXBwZWQnXT1yZWplY3Rl'
    'ZAogc2F2ZShwKQoKZGVmIHB1YmxpYygpOgogcD1sb2FkKCk7YmFzZT17fQogZm9yIGMsZW50cmllcyBpbiBCQVNFLml0ZW1z'
    'KCk6YmFzZVtjXT1beyoqZSwnZW5hYmxlZCc6ZW5hYmxlZChwLGMsZVsnaWQnXSl9IGZvciBlIGluIGVudHJpZXNdCiByZXR1'
    'cm4geyoqcCwnYmFzZSc6YmFzZX0KCmRlZiBwb3J0cyhwLGRpcmVjdGlvbik6CiByZXN1bHQ9eyd0Y3AnOnNldCgpLCd1ZHAn'
    'OnNldCgpfQogZm9yIHZhbHVlIGluIHBbJ3BvcnRzJ106CiAgcHJvdG8sbnVtYmVyLHNpZGU9dmFsdWUuc3BsaXQoJzonKQog'
    'IGlmIHNpZGUgbm90IGluIChkaXJlY3Rpb24sJ2JvdGgnKTpjb250aW51ZQogIGZvciBwcm90b2NvbCBpbiAoJ3RjcCcsJ3Vk'
    'cCcpIGlmIHByb3RvPT0nYm90aCcgZWxzZSAocHJvdG8sKTpyZXN1bHRbcHJvdG9jb2xdLmFkZChpbnQobnVtYmVyKSkKIHJl'
    'dHVybiByZXN1bHQKCmRlZiBsb2NhbF9uZXR3b3Jrcyhyb3V0ZSk6CiBkYXRhPWpzb24ubG9hZHModHVubmVsLmNvbW1hbmQo'
    'WydpcCcsJy1qJywnLTQnLCdhZGRyJywnc2hvdycsJ2Rldicscm91dGVbJ2RldiddXSkuc3Rkb3V0KQogcmV0dXJuIHNvcnRl'
    'ZCh7c3RyKGlwYWRkcmVzcy5pcF9uZXR3b3JrKGYie2FbJ2xvY2FsJ119L3thWydwcmVmaXhsZW4nXX0iLHN0cmljdD1GYWxz'
    'ZSkpIGZvciBsaW5rIGluIGRhdGEgZm9yIGEgaW4gbGluay5nZXQoJ2FkZHJfaW5mbycsW10pIGlmIGEuZ2V0KCdzY29wZScp'
    'PT0nZ2xvYmFsJ30pCgpkZWYgZGlyZWN0X25ldHdvcmtzKHAsbGFuKToKIHZhbHVlcz1bXQogZm9yIHZhbHVlIGluIHBbJ25l'
    'dHdvcmtzJ106CiAgdHJ5OnZhbHVlcy5hcHBlbmQoc3RyKGlwYWRkcmVzcy5pcF9uZXR3b3JrKHZhbHVlKSkpCiAgZXhjZXB0'
    'IFZhbHVlRXJyb3I6cGFzcwogaWYgZW5hYmxlZChwLCduZXR3b3JrcycsJ2xhbicpOgogIGZvciBpdGVtIGluIGxhbjoKICAg'
    'cmVtYWluaW5nPVtpcGFkZHJlc3MuaXBfbmV0d29yayhpdGVtKV0KICAgZm9yIHJlc2VydmVkIGluIFsnMTAuNzcuMC4wLzI0'
    'JywnMTcyLjI5LjI0Ni4wLzMwJywnMTcyLjI5LjI0Ny4wLzMwJywnMTk4LjE4LjI1NC4wLzMwJ106CiAgICBibG9jaz1pcGFk'
    'ZHJlc3MuaXBfbmV0d29yayhyZXNlcnZlZCk7dXBkYXRlZD1bXQogICAgZm9yIG5ldCBpbiByZW1haW5pbmc6CiAgICAgaWYg'
    'bm90IG5ldC5vdmVybGFwcyhibG9jayk6dXBkYXRlZC5hcHBlbmQobmV0KQogICAgIGVsaWYgYmxvY2suc3VibmV0X29mKG5l'
    'dCk6dXBkYXRlZC5leHRlbmQobmV0LmFkZHJlc3NfZXhjbHVkZShibG9jaykpCiAgICByZW1haW5pbmc9dXBkYXRlZAogICB2'
    'YWx1ZXMgKz0gW3N0cihuKSBmb3IgbiBpbiByZW1haW5pbmddCiBpZiBlbmFibGVkKHAsJ25ldHdvcmtzJywnbGlua2xvY2Fs'
    'Jyk6dmFsdWVzKz1bJzE2OS4yNTQuMC4wLzE2J10KIHJldHVybiBzb3J0ZWQoc2V0KHZhbHVlcykpCgpkZWYgY29uZmlnKHAp'
    'OgogcnVsZXM9W3sndHlwZSc6J2ZpZWxkJywnaW5ib3VuZFRhZyc6WydjaGVjayddLCdvdXRib3VuZFRhZyc6J3Zwbid9LAog'
    'ICAgICAgIHsndHlwZSc6J2ZpZWxkJywnaW5ib3VuZFRhZyc6WydkbnMtaW4nXSwnb3V0Ym91bmRUYWcnOidkbnMnfV0KIGFw'
    'cHM9bGlzdChwWydhcHBsaWNhdGlvbnMnXSkKIGlmIGVuYWJsZWQocCwnYXBwbGljYXRpb25zJywnbWFwcGVyJyk6YXBwcys9'
    'Wydldmdlbml1bS13YXlkcm9pZC1tYXBwZXInXQogaWYgYXBwczpydWxlcy5hcHBlbmQoeyd0eXBlJzonZmllbGQnLCdwcm9j'
    'ZXNzJzphcHBzLCdpbmJvdW5kVGFnJzpbJ3R1biddLCdvdXRib3VuZFRhZyc6J2RpcmVjdCd9KQogZG9tYWlucz1bXQogZm9y'
    'IHZhbHVlIGluIHBbJ25ldHdvcmtzJ106CiAgdHJ5OmlwYWRkcmVzcy5pcF9uZXR3b3JrKHZhbHVlKQogIGV4Y2VwdCBWYWx1'
    'ZUVycm9yOmRvbWFpbnMuYXBwZW5kKCgnZnVsbDonK3ZhbHVlWzE6XSkgaWYgdmFsdWUuc3RhcnRzd2l0aCgnPScpIGVsc2Ug'
    'J2RvbWFpbjonK3ZhbHVlKQogaWYgZG9tYWluczpydWxlcy5hcHBlbmQoeyd0eXBlJzonZmllbGQnLCdkb21haW4nOmRvbWFp'
    'bnMsJ2luYm91bmRUYWcnOlsndHVuJ10sJ291dGJvdW5kVGFnJzonZGlyZWN0J30pCiAjIEluY2x1c2lvbiBsaXN0cyBhcmUg'
    'aW5kZXBlbmRlbnQgb2YgdGhlIHNhdmVkIERJUkVDVCBleGNlcHRpb25zLgogaWYgaW5jbHVzaXZlKHApOgogIGNob3Nlbj1w'
    'WydpbmNsdWRlJ10KICBmb3IgZmllbGQsdmFsdWVzIGluIFsoJ3Byb2Nlc3MnLGNob3NlblsnYXBwbGljYXRpb25zJ10pLAog'
    'ICAgICAgICAgICAgICAgICAgICAgICgnaXAnLFt2IGZvciB2IGluIGNob3NlblsnbmV0d29ya3MnXSBpZiAnLycgaW4gdl0p'
    'LAogICAgICAgICAgICAgICAgICAgICAgICgnZG9tYWluJyxbKCdmdWxsOicrdlsxOl0pIGlmIHYuc3RhcnRzd2l0aCgnPScp'
    'IGVsc2UgJ2RvbWFpbjonK3YgZm9yIHYgaW4gY2hvc2VuWyduZXR3b3JrcyddIGlmICcvJyBub3QgaW4gdl0pXToKICAgaWYg'
    'dmFsdWVzOnJ1bGVzLmFwcGVuZCh7J3R5cGUnOidmaWVsZCcsZmllbGQ6dmFsdWVzLCdpbmJvdW5kVGFnJzpbJ3R1biddLCdv'
    'dXRib3VuZFRhZyc6J3Zwbid9KQogIGZvciBwcm90byx2YWx1ZXMgaW4gcG9ydHMoY2hvc2VuLCdvdXQnKS5pdGVtcygpOgog'
    'ICBpZiB2YWx1ZXM6cnVsZXMuYXBwZW5kKHsndHlwZSc6J2ZpZWxkJywnbmV0d29yayc6cHJvdG8sJ3BvcnQnOicsJy5qb2lu'
    'KHN0cih2KSBmb3IgdiBpbiBzb3J0ZWQodmFsdWVzKSksJ2luYm91bmRUYWcnOlsndHVuJ10sJ291dGJvdW5kVGFnJzondnBu'
    'J30pCiBmYWxsYmFjaz0nZGlyZWN0JyBpZiBpbmNsdXNpdmUocCkgZWxzZSAndnBuJwogIyBJbiBpbmNsdXNpb24gbW9kZSBz'
    'eXN0ZW0gRE5TIGlzIERJUkVDVCB1bmxlc3MgYSBETlMgc2VydmVyIGlzIGV4cGxpY2l0bHkgc2VsZWN0ZWQuCiBydWxlcys9'
    'W3sndHlwZSc6J2ZpZWxkJywnaW5ib3VuZFRhZyc6WydkbnMtZW5naW5lJ10sJ291dGJvdW5kVGFnJzpmYWxsYmFja30sCiAg'
    'ICAgICAgIHsndHlwZSc6J2ZpZWxkJywnaW5ib3VuZFRhZyc6Wyd0dW4nXSwnb3V0Ym91bmRUYWcnOmZhbGxiYWNrfV0KIHJl'
    'dHVybiB7J2xvZyc6eydsb2dsZXZlbCc6J3dhcm5pbmcnLCdhY2Nlc3MnOidub25lJ30sCiAgJ2luYm91bmRzJzpbeyd0YWcn'
    'Oid0dW4nLCdwcm90b2NvbCc6J3R1bicsJ3NldHRpbmdzJzp7J25hbWUnOlRVTiwnbXR1JzoxNDAwLCdnYXRld2F5JzpbJzE5'
    'OC4xOC4yNTQuMS8zMCddfSwKICAgICAgICAgICAgICAgJ3NuaWZmaW5nJzp7J2VuYWJsZWQnOlRydWUsJ2Rlc3RPdmVycmlk'
    'ZSc6WydodHRwJywndGxzJywncXVpYyddLCdyb3V0ZU9ubHknOlRydWV9fSwKICAgICAgICAgICAgICB7J3RhZyc6J2Rucy1p'
    'bicsJ2xpc3Rlbic6JzEyNy4wLjAuMScsJ3BvcnQnOkROU19QT1JULCdwcm90b2NvbCc6J2Rva29kZW1vLWRvb3InLCdzZXR0'
    'aW5ncyc6eydhZGRyZXNzJzonMS4xLjEuMScsJ3BvcnQnOjUzLCduZXR3b3JrJzondGNwLHVkcCd9fSwKICAgICAgICAgICAg'
    'ICB7J3RhZyc6J2NoZWNrJywnbGlzdGVuJzonMTI3LjAuMC4xJywncG9ydCc6Q0hFQ0tfUE9SVCwncHJvdG9jb2wnOidzb2Nr'
    'cycsJ3NldHRpbmdzJzp7J2F1dGgnOidub2F1dGgnLCd1ZHAnOkZhbHNlfX1dLAogICdkbnMnOnsnc2VydmVycyc6WycxLjEu'
    'MS4xJywnOS45LjkuOSddLCdxdWVyeVN0cmF0ZWd5JzonVXNlSVB2NCcsJ3RhZyc6J2Rucy1lbmdpbmUnLCdkaXNhYmxlRmFs'
    'bGJhY2snOkZhbHNlfSwKICAnb3V0Ym91bmRzJzpbeyd0YWcnOnRhZywncHJvdG9jb2wnOidmcmVlZG9tJywnc2V0dGluZ3Mn'
    'OnsnZG9tYWluU3RyYXRlZ3knOidVc2VJUHY0J30sJ3N0cmVhbVNldHRpbmdzJzp7J3NvY2tvcHQnOnsnbWFyayc6bWFya319'
    'fSBmb3IgdGFnLG1hcmsgaW4gWygndnBuJyxWUE4pLCgnZGlyZWN0JyxESVJFQ1QpXV0rCiAgICAgICAgICAgICAgIFt7J3Rh'
    'Zyc6J2RucycsJ3Byb3RvY29sJzonZG5zJywnc2V0dGluZ3MnOnsncnVsZXMnOlt7J3FUeXBlJzonMSwyOCcsJ2FjdGlvbic6'
    'J2hpamFjayd9LHsnYWN0aW9uJzonZGlyZWN0J31dfSwnc3RyZWFtU2V0dGluZ3MnOnsnc29ja29wdCc6eydtYXJrJzpESVJF'
    'Q1QgaWYgaW5jbHVzaXZlKHApIGVsc2UgVlBOfX19XSwKICAncm91dGluZyc6eydkb21haW5TdHJhdGVneSc6J0FzSXMnLCdy'
    'dWxlcyc6cnVsZXN9fQoKZGVmIG5mdF9zZXQoaXRlbXMpOnJldHVybiAneyAnKycsICcuam9pbihzdHIoeCkgZm9yIHggaW4g'
    'c29ydGVkKGl0ZW1zKSkrJyB9JwoKZGVmIGRpcmVjdF9zY29wZV9ydWxlcyhncm91cCwgaW50ZXJmYWNlLCByZXNvbHZlcik6'
    'CiBzY29wZSA9IGYnc29ja2V0IGNncm91cHYyIGxldmVsIHtncm91cC5jb3VudCgiLyIpICsgMX0gIntncm91cH0iJwogcmV0'
    'dXJuIGYnJyd0YWJsZSBpbmV0IHtESVJFQ1RfU0NPUEVfVEFCTEV9IHt7CiAgY2hhaW4gcm91dGVfc2NvcGUge3sKICAgdHlw'
    'ZSByb3V0ZSBob29rIG91dHB1dCBwcmlvcml0eSAtMTQ5OyBwb2xpY3kgYWNjZXB0OwogICBtZXRhIG5mcHJvdG8gaXB2NCB7'
    'c2NvcGV9IGNvdW50ZXIgY3QgbWFyayBzZXQge0RJUkVDVF9TQ09QRTojeH0gbWV0YSBtYXJrIHNldCB7RElSRUNUOiN4fQog'
    'IH19CiAgY2hhaW4gZG5zX3Njb3BlIHt7CiAgIHR5cGUgbmF0IGhvb2sgb3V0cHV0IHByaW9yaXR5IC0xMDI7IHBvbGljeSBh'
    'Y2NlcHQ7CiAgIG1ldGEgbmZwcm90byBpcHY0IHtzY29wZX0gbWV0YSBsNHByb3RvIHt7IHRjcCwgdWRwIH19IHRoIGRwb3J0'
    'IDUzIGNvdW50ZXIgZG5hdCBpcCB0byB7cmVzb2x2ZXJ9CiAgfX0KICBjaGFpbiBpcHY2X3Njb3BlIHt7CiAgIHR5cGUgZmls'
    'dGVyIGhvb2sgb3V0cHV0IHByaW9yaXR5IC0yOTsgcG9saWN5IGFjY2VwdDsKICAgbWV0YSBuZnByb3RvIGlwdjYge3Njb3Bl'
    'fSBvaWZuYW1lICE9ICJsbyIgY291bnRlciBkcm9wCiAgfX0KICBjaGFpbiBlZ3Jlc3Nfc2NvcGUge3sKICAgdHlwZSBmaWx0'
    'ZXIgaG9vayBwb3N0cm91dGluZyBwcmlvcml0eSA5MDsgcG9saWN5IGFjY2VwdDsKICAgY3QgbWFyayB7RElSRUNUX1NDT1BF'
    'OiN4fSBvaWZuYW1lICJ7aW50ZXJmYWNlfSIgbWV0YSBsNHByb3RvIHRjcCBjb3VudGVyCiAgIGN0IG1hcmsge0RJUkVDVF9T'
    'Q09QRTojeH0gb2lmbmFtZSAie2ludGVyZmFjZX0iIG1ldGEgbDRwcm90byB1ZHAgY291bnRlcgogICBjdCBtYXJrIHtESVJF'
    'Q1RfU0NPUEU6I3h9IG9pZm5hbWUgIT0ge3sgImxvIiwgIntpbnRlcmZhY2V9IiB9fSBjb3VudGVyIGRyb3AKICB9fQogfX0n'
    'JycKCmRlZiBkaXJlY3Rfc2NvcGVfZ3JvdXAodWlkLCBjZ3JvdXBzKToKIGdyb3VwID0gZid1c2VyLnNsaWNlL3VzZXIte3Vp'
    'ZH0uc2xpY2UvdXNlckB7dWlkfS5zZXJ2aWNlL2FwcC5zbGljZS97RElSRUNUX1NMSUNFfScKIGZvciBsaW5lIGluIGNncm91'
    'cHMuc3BsaXRsaW5lcygpOgogIGlmIGxpbmUuc3RhcnRzd2l0aCgnMDo6LycrZ3JvdXArJy8nKToKICAgcmV0dXJuIGdyb3Vw'
    'CiByYWlzZSBWYWx1ZUVycm9yKCfQl9Cw0L/Rg9GB0YLQuNGC0LUg0L/RgNC40LvQvtC20LXQvdC40LUg0YfQtdGA0LXQtyB2'
    'cG4gcnVuLWRpcmVjdCDQsiDQv9C+0LvRjNC30L7QstCw0YLQtdC70YzRgdC60L7QvCBzeXN0ZW1kLicpCgpkZWYgZGlyZWN0'
    'X3Njb3BlX2RucyhpbnRlcmZhY2UpOgogaWYgc2h1dGlsLndoaWNoKCdubWNsaScpOgogIHJlc3VsdCA9IHR1bm5lbC5jb21t'
    'YW5kKFsnbm1jbGknLCAnLWcnLCAnSVA0LkROUycsICdkZXZpY2UnLCAnc2hvdycsIGludGVyZmFjZV0sIGNoZWNrPUZhbHNl'
    'KQogIGZvciBsaW5lIGluIHJlc3VsdC5zdGRvdXQuc3BsaXRsaW5lcygpOgogICB0cnk6YWRkcmVzcyA9IGlwYWRkcmVzcy5J'
    'UHY0QWRkcmVzcyhub3JtYWxpemUoJ2RucycsIGxpbmUpKQogICBleGNlcHQgVmFsdWVFcnJvcjpjb250aW51ZQogICBpZiBu'
    'b3QgYW55KGFkZHJlc3MgaW4gaXBhZGRyZXNzLklQdjROZXR3b3JrKG5ldCkgZm9yIG5ldCBpbiAoJzE3Mi4yOS4yNDYuMC8z'
    'MCcsICcxNzIuMjkuMjQ3LjAvMzAnLCAnMTk4LjE4LjI1NC4wLzMwJykpOgogICAgcmV0dXJuIHN0cihhZGRyZXNzKQogcmV0'
    'dXJuICcxLjEuMS4xJwoKZGVmIHJlZ2lzdGVyX2RpcmVjdF9zY29wZSh1aWQpOgogZ3JvdXAgPSBkaXJlY3Rfc2NvcGVfZ3Jv'
    'dXAodWlkLCBQYXRoKCcvcHJvYy9zZWxmL2Nncm91cCcpLnJlYWRfdGV4dCgpKQogcm91dGUgPSB0dW5uZWwucGh5c2ljYWxf'
    'cm91dGUoKQogaW50ZXJmYWNlID0gcm91dGVbJ2RldiddCiByZXNvbHZlciA9IGRpcmVjdF9zY29wZV9kbnMoaW50ZXJmYWNl'
    'KQogZXhpc3RzID0gdHVubmVsLmNvbW1hbmQoWyduZnQnLCAnbGlzdCcsICd0YWJsZScsICdpbmV0JywgRElSRUNUX1NDT1BF'
    'X1RBQkxFXSwgY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMAogcmVwbGFjZW1lbnQgPSBmJ2RlbGV0ZSB0YWJsZSBpbmV0'
    'IHtESVJFQ1RfU0NPUEVfVEFCTEV9XG4nIGlmIGV4aXN0cyBlbHNlICcnCiB0dW5uZWwuY29tbWFuZChbJ25mdCcsICctZics'
    'ICctJ10sIGRhdGE9cmVwbGFjZW1lbnQgKyBkaXJlY3Rfc2NvcGVfcnVsZXMoZ3JvdXAsIGludGVyZmFjZSwgcmVzb2x2ZXIp'
    'KQoKZGVmIGZpcmV3YWxsKHAsbGFuLHVpZCk6CiAjIFJvdXRlIG1hcmtzIGFyZSBzZXQgb25seSBieSB0aGlzIHByaXZpbGVn'
    'ZWQgY2xhc3NpZmllciBvciBleHBsaWNpdCBrZXJuZWwgcnVsZXMuCiBtYXJrPVsnY3QgZGlyZWN0aW9uIHJlcGx5IG1ldGEg'
    'bWFyayBzZXQgJytzdHIoRElSRUNUKSsnIHJldHVybiddIGlmIGluY2x1c2l2ZShwKSBlbHNlIFtdCiBkbnM9W107Zm9yd2Fy'
    'ZD1bXTtuYXQ9WydtZXRhIG5mcHJvdG8gaXB2NCBtZXRhIG1hcmsgJytzdHIoRElSRUNUKSsnIG9pZm5hbWUgIT0gImxvIiBt'
    'YXNxdWVyYWRlJ10KIGlmIGVuYWJsZWQocCwnZG5zJywnc3R1YicpOmRucy5hcHBlbmQoJ2lwIGRhZGRyIDEyNy4wLjAuMC84'
    'IHJldHVybicpCiBpZiBwWydkbnMnXToKICBkbnMuYXBwZW5kKGYnaXAgZGFkZHIge25mdF9zZXQocFsiZG5zIl0pfSByZXR1'
    'cm4nKQogIG1hcmsuYXBwZW5kKGYnaXAgZGFkZHIge25mdF9zZXQocFsiZG5zIl0pfSBtZXRhIGw0cHJvdG8ge3sgdGNwLCB1'
    'ZHAgfX0gdGggZHBvcnQgNTMgbWV0YSBtYXJrIHNldCB7RElSRUNUfSByZXR1cm4nKQogIyBJbnRlcmZhY2UtYm91bmQgc3lz'
    'dGVtIHJlc29sdmVycyBtdXN0IGtlZXAgRE5TIG9uIHRoZSB0dW5uZWwgaW50ZXJmYWNlLgogIyBSZWRpcmVjdGluZyB0aGVp'
    'ciB1cHN0cmVhbSBzb2NrZXQgdG8gbG9vcGJhY2sgYnJlYWtzIFNPX0JJTkRUT0RFVklDRS4KICMgT25seSBhbiBleHBsaWNp'
    'dGx5IGRpc2FibGVkIGxvb3BiYWNrLXN0dWIgcnVsZSB1c2VzIHRoZSBsb2NhbCBETlMgbGlzdGVuZXIuCiBkbnMrPVsnaXAg'
    'ZGFkZHIgMTI3LjAuMC4wLzggbWV0YSBsNHByb3RvIHsgdGNwLCB1ZHAgfSB0aCBkcG9ydCA1MyByZWRpcmVjdCB0byA6Jytz'
    'dHIoRE5TX1BPUlQpLAogICAgICAgJ21ldGEgbmZwcm90byBpcHY0IG1ldGEgbDRwcm90byB7IHRjcCwgdWRwIH0gdGggZHBv'
    'cnQgNTMgZG5hdCBpcCB0byAxNzIuMjkuMjQ3LjInXQogaWYgaW5jbHVzaXZlKHApOgogICMgS2VlcCB0aGUgc3lzdGVtIHJl'
    'c29sdmVyIGNvbmZpZ3VyYXRpb24gYW5kIHJvdXRlIGl0cyBvcmRpbmFyeSBxdWVyaWVzIERJUkVDVC4KICAjIFRoZSBvcmln'
    'aW5hbCBkZXN0aW5hdGlvbiBzdGF5cyBpbnRhY3QgKGluY2x1ZGluZyBTT19CSU5EVE9ERVZJQ0UgcmVzb2x2ZXJzKS4KICBk'
    'bnM9W10KICBpZiBwWydpbmNsdWRlJ11bJ2RucyddOgogICBzZWxlY3RlZD1uZnRfc2V0KHBbJ2luY2x1ZGUnXVsnZG5zJ10p'
    'CiAgIGRucy5pbnNlcnQoMCxmJ2lwIGRhZGRyIHtzZWxlY3RlZH0gcmV0dXJuJykKICAgbWFyay5hcHBlbmQoZidpcCBkYWRk'
    'ciB7c2VsZWN0ZWR9IG1ldGEgbDRwcm90byB7eyB0Y3AsIHVkcCB9fSB0aCBkcG9ydCA1MyBtZXRhIG1hcmsgc2V0IHtWUE59'
    'IHJldHVybicpCiBtYXJrKz1bJ21ldGEgbDRwcm90byB7IHRjcCwgdWRwIH0gdGggZHBvcnQgNTMgbWV0YSBtYXJrIHNldCAn'
    'K3N0cihESVJFQ1QgaWYgaW5jbHVzaXZlKHApIGVsc2UgVlBOKSsnIHJldHVybiddCiB3YXluZXRzPXdheWRyb2lkX25ldHdv'
    'cmsoKVsnbmV0d29ya3MnXQogbWFyay5hcHBlbmQoZidpcCBkYWRkciBAd2F5ZHJvaWRfbmV0d29ya3MgbWV0YSBtYXJrIHNl'
    'dCB7RElSRUNUfSByZXR1cm4nKQogbWFyay5hcHBlbmQoZidvaWZuYW1lICJ3YXlkcm9pZDAiIHVkcCBzcG9ydCA2NyB1ZHAg'
    'ZHBvcnQgNjggbWV0YSBtYXJrIHNldCB7RElSRUNUfSByZXR1cm4nKQogaWYgZW5hYmxlZChwLCduZXR3b3JrcycsJ2RlYWRs'
    'b2NrLXNkcicpOgogIGZvciBncm91cCBpbiBERUFETE9DS19TRFJbJ2dyb3VwcyddOgogICBhZGRyZXNzZXM9bmZ0X3NldChn'
    'cm91cFsnYWRkcmVzc2VzJ10pCiAgIG1hcmsuYXBwZW5kKGYiaXAgZGFkZHIge2FkZHJlc3Nlc30gdWRwIGRwb3J0IHtncm91'
    'cFsnZmlyc3QnXX0te2dyb3VwWydsYXN0J119IG1ldGEgbWFyayBzZXQge0RJUkVDVH0gcmV0dXJuIikKIG5ldHM9ZGlyZWN0'
    'X25ldHdvcmtzKHAsbGFuKQogaWYgbmV0czptYXJrLmFwcGVuZChmJ2lwIGRhZGRyIHtuZnRfc2V0KG5ldHMpfSBtZXRhIG1h'
    'cmsgc2V0IHtESVJFQ1R9IHJldHVybicpCiBpZiBlbmFibGVkKHAsJ3BvcnRzJywnZGlzY292ZXJ5Jyk6CiAgbWFyays9Wydp'
    'cCBkYWRkciB7IDIyNC4wLjAuMjUxLCAyMjQuMC4wLjI1MiwgMjM5LjI1NS4yNTUuMjUwIH0gdWRwIGRwb3J0IHsgNTM1Mywg'
    'NTM1NSwgMTkwMCB9IG1ldGEgbWFyayBzZXQgJytzdHIoRElSRUNUKSsnIHJldHVybiddCiBmb3IgZGlyZWN0aW9uIGluICgn'
    'b3V0JywnaW4nKToKICBmb3IgcHJvdG8sdmFsdWVzIGluIHBvcnRzKHAsZGlyZWN0aW9uKS5pdGVtcygpOgogICBpZiB2YWx1'
    'ZXM6bWFyay5hcHBlbmQoKCdjdCBkaXJlY3Rpb24gcmVwbHkgJyBpZiBkaXJlY3Rpb249PSdpbicgZWxzZSAnJykrZid7cHJv'
    'dG99IHsic3BvcnQiIGlmIGRpcmVjdGlvbj09ImluIiBlbHNlICJkcG9ydCJ9IHtuZnRfc2V0KHZhbHVlcyl9IG1ldGEgbWFy'
    'ayBzZXQge0RJUkVDVH0gcmV0dXJuJykKIGlmIHBbJ3dheWRyb2lkX2RpcmVjdCddOgogIGZvcndhcmQ9WydpaWZuYW1lICJ3'
    'YXlkcm9pZDAiIG1ldGEgbmZwcm90byBpcHY0IG1ldGEgbWFyayBzZXQgJytzdHIoRElSRUNUKSsnIGN0IG1hcmsgc2V0ICcr'
    'c3RyKERJUkVDVCksICdjdCBkaXJlY3Rpb24gcmVwbHkgY3QgbWFyayAnK3N0cihESVJFQ1QpKycgbWV0YSBtYXJrIHNldCAn'
    'K3N0cihESVJFQ1QpXQoKIGRlZiBsaW5lcyhpdGVtcyk6cmV0dXJuICdcbicuam9pbignICAnK3ggZm9yIHggaW4gaXRlbXMp'
    'CiByZXR1cm4gZicnJ3RhYmxlIGluZXQge3R1bm5lbC5GVUxMX0dVQVJEfSB7ewogc2V0IHdheWRyb2lkX25ldHdvcmtzIHt7'
    'IHR5cGUgaXB2NF9hZGRyOyBmbGFncyBpbnRlcnZhbDsgeygnZWxlbWVudHMgPSAnK25mdF9zZXQod2F5bmV0cykrJzsnKSBp'
    'ZiB3YXluZXRzIGVsc2UgJyd9IH19CiBjaGFpbiByb3V0ZSB7eyB0eXBlIHJvdXRlIGhvb2sgb3V0cHV0IHByaW9yaXR5IC0x'
    'NTA7IHBvbGljeSBhY2NlcHQ7CiAgbWV0YSBza3VpZCB7dWlkfSByZXR1cm4KICBtZXRhIG1hcmsgc2V0IDAKICBpcCBkYWRk'
    'ciAxMjcuMC4wLjAvOCByZXR1cm4Ke2xpbmVzKG1hcmspfQogfX0KIGNoYWluIGRucyB7eyB0eXBlIG5hdCBob29rIG91dHB1'
    'dCBwcmlvcml0eSAtMTAxOyBwb2xpY3kgYWNjZXB0OwogIG1ldGEgc2t1aWQge3VpZH0gcmV0dXJuCntsaW5lcyhkbnMpfQog'
    'fX0KIGNoYWluIHByZXJvdXRlIHt7IHR5cGUgZmlsdGVyIGhvb2sgcHJlcm91dGluZyBwcmlvcml0eSAtMTUwOyBwb2xpY3kg'
    'YWNjZXB0Owp7bGluZXMoZm9yd2FyZCl9CiB9fQogY2hhaW4gd2F5ZHJvaWRfZG5zIHt7IHR5cGUgbmF0IGhvb2sgcHJlcm91'
    'dGluZyBwcmlvcml0eSAtMTAxOyBwb2xpY3kgYWNjZXB0OwogIGlpZm5hbWUgIndheWRyb2lkMCIgbWV0YSBuZnByb3RvIGlw'
    'djQgbWV0YSBsNHByb3RvIHt7IHRjcCwgdWRwIH19IHRoIGRwb3J0IDUzIGRuYXQgaXAgdG8gMS4xLjEuMQogfX0KIGNoYWlu'
    'IHNvdXJjZSB7eyB0eXBlIG5hdCBob29rIHBvc3Ryb3V0aW5nIHByaW9yaXR5IHNyY25hdDsgcG9saWN5IGFjY2VwdDsKICBt'
    'ZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1lICJ7dHVubmVsLkZVTExfSE9TVH0iIHNuYXQgaXAgdG8gMTcyLjI5LjI0Ny4xCnts'
    'aW5lcyhuYXQpfQogfX0KIGNoYWluIG91dHB1dCB7eyB0eXBlIGZpbHRlciBob29rIG91dHB1dCBwcmlvcml0eSAtMzA7IHBv'
    'bGljeSBkcm9wOwogIG9pZm5hbWUgImxvIiBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBtZXRhIG1hcmsge0RJUkVDVH0g'
    'YWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgbWV0YSBtYXJrIHtWUE59IG1ldGEgbDRwcm90byB7eyB0Y3AsIHVkcCB9fSB0'
    'aCBkcG9ydCA1MyBvaWZuYW1lICJ7dHVubmVsLkZVTExfSE9TVH0iIGFjY2VwdAogIG1ldGEgbmZwcm90byBpcHY0IG1ldGEg'
    'c2t1aWQge3VpZH0gbWV0YSBtYXJrIHtWUE59IG9pZm5hbWUgInt0dW5uZWwuRlVMTF9IT1NUfSIgYWNjZXB0CiAgbWV0YSBu'
    'ZnByb3RvIGlwdjQgb2lmbmFtZSAie1RVTn0iIGFjY2VwdAogIGlwIGRhZGRyIDI1NS4yNTUuMjU1LjI1NSB1ZHAgc3BvcnQg'
    'NjggdWRwIGRwb3J0IDY3IGFjY2VwdAogfX0KIGNoYWluIGZvcndhcmQge3sgdHlwZSBmaWx0ZXIgaG9vayBmb3J3YXJkIHBy'
    'aW9yaXR5IC0zMDsgcG9saWN5IGRyb3A7CiAgaWlmbmFtZSAie3R1bm5lbC5IT1NUfSIgaXAgc2FkZHIge3R1bm5lbC5DTElF'
    'TlR9IGlwIGRhZGRyIHt0dW5uZWwuU0VSVkVSfSB1ZHAgZHBvcnQge3R1bm5lbC5JS0VfUE9SVH0gYWNjZXB0CiAgaWlmbmFt'
    'ZSAie3R1bm5lbC5IT1NUfSIgaXAgc2FkZHIge3R1bm5lbC5DTElFTlR9IGlwIGRhZGRyIDM4LjE4MC4xNjQuNjcgdWRwIGRw'
    'b3J0IDQ0MyBhY2NlcHQKICBpaWZuYW1lICJ7dHVubmVsLkhPU1R9IiBpcCBzYWRkciB7dHVubmVsLkNMSUVOVH0gaXAgZGFk'
    'ZHIgMzguMTgwLjE2NC42NyB0Y3AgZHBvcnQge3sgMjQ1NzEsIDI0NTc4IH19IGFjY2VwdAogIGlpZm5hbWUgInt0dW5uZWwu'
    'SE9TVH0iIGlwIHNhZGRyIHt0dW5uZWwuQ0xJRU5UfSBpcCBkYWRkciB7dHVubmVsLlNFUlZFUn0gdGNwIGRwb3J0IDI0NTc5'
    'IGFjY2VwdAogIGlpZm5hbWUgInt0dW5uZWwuSE9TVH0iIGlwIHNhZGRyIHt0dW5uZWwuQ0xJRU5UfSBpcCBkYWRkciB7dHVu'
    'bmVsLlNFUlZFUn0gdGNwIGRwb3J0IDg0NDMgYWNjZXB0CiAgb2lmbmFtZSAie3R1bm5lbC5IT1NUfSIgaXAgZGFkZHIge3R1'
    'bm5lbC5DTElFTlR9IGN0IHN0YXRlIGVzdGFibGlzaGVkLHJlbGF0ZWQgYWNjZXB0CiAgaWlmbmFtZSAid2F5ZHJvaWQwIiBt'
    'ZXRhIG5mcHJvdG8gaXB2NCBtZXRhIG1hcmsge0RJUkVDVH0gYWNjZXB0CiAgb2lmbmFtZSAid2F5ZHJvaWQwIiBtZXRhIG5m'
    'cHJvdG8gaXB2NCBjdCBzdGF0ZSBlc3RhYmxpc2hlZCxyZWxhdGVkIGFjY2VwdAogIG1ldGEgbmZwcm90byBpcHY0IG9pZm5h'
    'bWUgIntUVU59IiBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBpaWZuYW1lICJ7VFVOfSIgY3Qgc3RhdGUgZXN0YWJsaXNo'
    'ZWQscmVsYXRlZCBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1lICJ7dHVubmVsLkZVTExfSE9TVH0iIGFjY2Vw'
    'dAogIG1ldGEgbmZwcm90byBpcHY0IGlpZm5hbWUgInt0dW5uZWwuRlVMTF9IT1NUfSIgY3Qgc3RhdGUgZXN0YWJsaXNoZWQs'
    'cmVsYXRlZCBhY2NlcHQKIH19Cn19JycnCgpVTklUPScnJ1tVbml0XQpEZXNjcmlwdGlvbj1Fdmdlbml1bSBsb2NhbCBhcHBs'
    'aWNhdGlvbiBhbmQgZG9tYWluIHJvdXRpbmcKQWZ0ZXI9bmV0d29yay50YXJnZXQKV2FudHM9ZXZnZW5pdW0td2F5ZHJvaWQt'
    'bmV0d29yay5zZXJ2aWNlCltTZXJ2aWNlXQpVc2VyPXZwbi14cmF5Ckdyb3VwPXZwbi14cmF5CkV4ZWNTdGFydD0vb3B0L3Zw'
    'bi1tYW5hZ2VyL2Jpbi94cmF5IHJ1biAtY29uZmlnIC9ydW4vdnBuLW1hbmFnZXIvcG9saWN5Lmpzb24KUmVzdGFydD1vbi1m'
    'YWlsdXJlClJlc3RhcnRTZWM9MgpBbWJpZW50Q2FwYWJpbGl0aWVzPUNBUF9ORVRfQURNSU4gQ0FQX05FVF9SQVcgQ0FQX1NZ'
    'U19QVFJBQ0UgQ0FQX0RBQ19SRUFEX1NFQVJDSApDYXBhYmlsaXR5Qm91bmRpbmdTZXQ9Q0FQX05FVF9BRE1JTiBDQVBfTkVU'
    'X1JBVyBDQVBfU1lTX1BUUkFDRSBDQVBfREFDX1JFQURfU0VBUkNICk5vTmV3UHJpdmlsZWdlcz10cnVlClByb3RlY3RTeXN0'
    'ZW09c3RyaWN0ClByb3RlY3RIb21lPXRydWUKUHJpdmF0ZVRtcD10cnVlCkRldmljZUFsbG93PS9kZXYvbmV0L3R1biBydwpV'
    'TWFzaz0wMDc3CicnJwoKV0FZRFJPSURfVU5JVD0nJydbVW5pdF0KRGVzY3JpcHRpb249RXZnZW5pdW0gV2F5ZHJvaWQgbmV0'
    'd29yayBsaWZlY3ljbGUKQWZ0ZXI9ZXZnZW5pdW0tcG9saWN5LnNlcnZpY2UKUGFydE9mPWV2Z2VuaXVtLXBvbGljeS5zZXJ2'
    'aWNlCltTZXJ2aWNlXQpFeGVjU3RhcnQ9L3Vzci9sb2NhbC9zYmluL3ZwbmN0bCBpbnRlcm5hbC13YXlkcm9pZC13YXRjaApS'
    'ZXN0YXJ0PW9uLWZhaWx1cmUKUmVzdGFydFNlYz0yClVNYXNrPTAwNzcKJycnCgpkZWYgd2F5ZHJvaWRfbmV0d29yaygpOgog'
    'cmVzdWx0PXR1bm5lbC5jb21tYW5kKFsnaXAnLCctaicsJy00JywnYWRkcicsJ3Nob3cnLCdkZXYnLCd3YXlkcm9pZDAnXSxj'
    'aGVjaz1GYWxzZSkKIGlmIHJlc3VsdC5yZXR1cm5jb2RlOnJldHVybiB7J2luZGV4JzpOb25lLCduZXR3b3Jrcyc6W119CiBs'
    'aW5rcz1qc29uLmxvYWRzKHJlc3VsdC5zdGRvdXQpCiBuZXR3b3Jrcz1zb3J0ZWQoe3N0cihpcGFkZHJlc3MuaXBfbmV0d29y'
    'ayhmInthWydsb2NhbCddfS97YVsncHJlZml4bGVuJ119IixzdHJpY3Q9RmFsc2UpKSBmb3IgbGluayBpbiBsaW5rcyBpZiAn'
    'VVAnIGluIGxpbmsuZ2V0KCdmbGFncycsW10pIGZvciBhIGluIGxpbmsuZ2V0KCdhZGRyX2luZm8nLFtdKSBpZiBhLmdldCgn'
    'c2NvcGUnKT09J2dsb2JhbCd9KQogcmV0dXJuIHsnaW5kZXgnOmxpbmtzWzBdLmdldCgnaWZpbmRleCcpIGlmIGxpbmtzIGVs'
    'c2UgTm9uZSwnbmV0d29ya3MnOm5ldHdvcmtzfQoKZGVmIHN5bmNfd2F5ZHJvaWRfbmV0d29yayhmb3JjZT1GYWxzZSk6CiAj'
    'IENhbGxlciBob2xkcyBvcGVyYXRpb24ubG9jay4gT25seSB0aGlzIFZQTidzIHNldC90YWJsZSBhcmUgbW9kaWZpZWQuCiBz'
    'dGF0ZT13YXlkcm9pZF9uZXR3b3JrKCk7Y2FjaGU9UlVOLyd3YXlkcm9pZC1uZXR3b3JrLmpzb24nCiB0cnk6cHJldmlvdXM9'
    'anNvbi5sb2FkcyhjYWNoZS5yZWFkX3RleHQoKSkKIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yKTpwcmV2aW91cz1Ob25l'
    'CiBpZiBub3QgZm9yY2UgYW5kIHN0YXRlPT1wcmV2aW91czpyZXR1cm4KIHJvdXRlcz1qc29uLmxvYWRzKHR1bm5lbC5jb21t'
    'YW5kKFsnaXAnLCctaicsJy00Jywncm91dGUnLCdzaG93JywndGFibGUnLFBIWVNJQ0FMX1RBQkxFXSkuc3Rkb3V0KQogc3Rh'
    'bGU9e3JbJ2RzdCddIGZvciByIGluIHJvdXRlcyBpZiByLmdldCgnZGV2Jyk9PSd3YXlkcm9pZDAnIGFuZCByLmdldCgnZHN0'
    'Jykgbm90IGluIHN0YXRlWyduZXR3b3JrcyddfQogZm9yIG5ldHdvcmsgaW4gc3RhdGVbJ25ldHdvcmtzJ106CiAgdHVubmVs'
    'LmNvbW1hbmQoWydpcCcsJ3JvdXRlJywncmVwbGFjZScsbmV0d29yaywnZGV2Jywnd2F5ZHJvaWQwJywnc2NvcGUnLCdsaW5r'
    'JywndGFibGUnLFBIWVNJQ0FMX1RBQkxFXSkKIHJ1bGVzPSdmbHVzaCBzZXQgaW5ldCAnK3R1bm5lbC5GVUxMX0dVQVJEKycg'
    'd2F5ZHJvaWRfbmV0d29ya3NcbicKIGlmIHN0YXRlWyduZXR3b3JrcyddOnJ1bGVzKz0nYWRkIGVsZW1lbnQgaW5ldCAnK3R1'
    'bm5lbC5GVUxMX0dVQVJEKycgd2F5ZHJvaWRfbmV0d29ya3MgJytuZnRfc2V0KHN0YXRlWyduZXR3b3JrcyddKSsnXG4nCiB0'
    'dW5uZWwuY29tbWFuZChbJ25mdCcsJy1mJywnLSddLGRhdGE9cnVsZXMpCiBmb3IgbmV0d29yayBpbiBzdGFsZTp0dW5uZWwu'
    'Y29tbWFuZChbJ2lwJywncm91dGUnLCdkZWwnLG5ldHdvcmssJ2RldicsJ3dheWRyb2lkMCcsJ3RhYmxlJyxQSFlTSUNBTF9U'
    'QUJMRV0sY2hlY2s9RmFsc2UpCiBjYWNoZS53cml0ZV90ZXh0KGpzb24uZHVtcHMoc3RhdGUpKTtjYWNoZS5jaG1vZCgwbzYw'
    'MCkKCmRlZiB3YXRjaF93YXlkcm9pZCgpOgogaW1wb3J0IHN5cwogbGFzdF9lcnJvcj1Ob25lCiB3aGlsZSBUcnVlOgogIHRy'
    'eToKICAgUlVOLm1rZGlyKHBhcmVudHM9VHJ1ZSxleGlzdF9vaz1UcnVlKQogICB3aXRoIChSVU4vJ29wZXJhdGlvbi5sb2Nr'
    'Jykub3BlbignYSsnKSBhcyBsb2NrOgogICAgdHJ5OmZjbnRsLmZsb2NrKGxvY2ssZmNudGwuTE9DS19FWHxmY250bC5MT0NL'
    'X05CKQogICAgZXhjZXB0IEJsb2NraW5nSU9FcnJvcjpwYXNzCiAgICBlbHNlOgogICAgIGlmIHR1bm5lbC5mdWxsX2d1YXJk'
    'X2FjdGl2ZSgpIGFuZCBQYXRoKCcvc3lzL2NsYXNzL25ldC8nK1RVTikuZXhpc3RzKCk6c3luY193YXlkcm9pZF9uZXR3b3Jr'
    'KCkKICAgbGFzdF9lcnJvcj1Ob25lCiAgZXhjZXB0IEV4Y2VwdGlvbiBhcyBleGM6CiAgIG1lc3NhZ2U9c3RyKGV4YykKICAg'
    'aWYgbWVzc2FnZSE9bGFzdF9lcnJvcjpwcmludCgnV2F5ZHJvaWQgbmV0d29yayBzeW5jOiAnK21lc3NhZ2UsZmlsZT1zeXMu'
    'c3RkZXJyLGZsdXNoPVRydWUpCiAgIGxhc3RfZXJyb3I9bWVzc2FnZQogIHRpbWUuc2xlZXAoMSkKCmRlZiBpbnN0YWxsKCk6'
    'CiBQYXRoKCcvZXRjL3N5c3RlbWQvc3lzdGVtLycrU0VSVklDRSkud3JpdGVfdGV4dChVTklUKQogUGF0aCgnL2V0Yy9zeXN0'
    'ZW1kL3N5c3RlbS8nK1dBWURST0lEX1NFUlZJQ0UpLndyaXRlX3RleHQoV0FZRFJPSURfVU5JVCkKIHR1bm5lbC5jb21tYW5k'
    'KFsnc3lzdGVtY3RsJywnZGFlbW9uLXJlbG9hZCddKQoKZGVmIGFwcGx5KCk6CiBwPWxvYWQoKTtzZXR0aW5ncz1hcGkubG9h'
    'ZF9zZXR0aW5ncygpO3JvdXRlPXR1bm5lbC5waHlzaWNhbF9yb3V0ZSgpO2xhbj1sb2NhbF9uZXR3b3Jrcyhyb3V0ZSkKIGFw'
    'aS5lbnN1cmVfcnVudGltZShzZXR0aW5ncykKIGNmZz1SVU4vJ3BvbGljeS5qc29uJzt0bXA9UlVOLydwb2xpY3kubmV3Lmpz'
    'b24nCiB0bXAud3JpdGVfdGV4dChqc29uLmR1bXBzKGNvbmZpZyhwKSkpO29zLmNobW9kKHRtcCwwbzY0MCk7b3MuY2hvd24o'
    'dG1wLDAsaW50KHNldHRpbmdzWyd4cmF5X2dpZCddKSkKIGNoZWNrPXR1bm5lbC5jb21tYW5kKFthcGkuWFJBWSwncnVuJywn'
    'LXRlc3QnLCctY29uZmlnJyx0bXBdLGNoZWNrPUZhbHNlKQogaWYgY2hlY2sucmV0dXJuY29kZTpyYWlzZSBSdW50aW1lRXJy'
    'b3IoJ9Ce0LHRgNCw0LHQvtGC0YfQuNC6INC40YHQutC70Y7Rh9C10L3QuNC5INC90LUg0L/RgNC40L3Rj9C7INC90LDRgdGC'
    '0YDQvtC50LrQuC4nKQogcnVsZXM9ZmlyZXdhbGwocCxsYW4saW50KHNldHRpbmdzWyd4cmF5X3VpZCddKSkKIHJlcGxhY2Vt'
    'ZW50PSgnZGVsZXRlIHRhYmxlIGluZXQgJyt0dW5uZWwuRlVMTF9HVUFSRCsnXG4nIGlmIHR1bm5lbC5mdWxsX2d1YXJkX2Fj'
    'dGl2ZSgpIGVsc2UgJycpK3J1bGVzCiB0dW5uZWwuY29tbWFuZChbJ25mdCcsJy1jJywnLWYnLCctJ10sZGF0YT1yZXBsYWNl'
    'bWVudCkKIG93bmVyc2hpcD1QQVRILndpdGhfbmFtZSgncG9saWN5LW5ldHdvcmsuanNvbicpCiBpZiBub3Qgb3duZXJzaGlw'
    'LmV4aXN0cygpOgogIGZvciB0YWJsZSBpbiAoUEhZU0lDQUxfVEFCTEUsVlBOX1RBQkxFKToKICAgaWYgdHVubmVsLmNvbW1h'
    'bmQoWydpcCcsJ3JvdXRlJywnc2hvdycsJ3RhYmxlJyx0YWJsZV0sY2hlY2s9RmFsc2UpLnN0ZG91dC5zdHJpcCgpOnJhaXNl'
    'IFJ1bnRpbWVFcnJvcign0KLQsNCx0LvQuNGG0LAg0LzQsNGA0YjRgNGD0YLQuNC30LDRhtC40Lgg0LjRgdC60LvRjtGH0LXQ'
    'vdC40Lkg0LfQsNC90Y/RgtCwINC00YDRg9Cz0L7QuSDQv9GA0L7Qs9GA0LDQvNC80L7QuS4nKQogIGV4aXN0aW5nPWpzb24u'
    'bG9hZHModHVubmVsLmNvbW1hbmQoWydpcCcsJy1qJywnLTQnLCdydWxlJ10pLnN0ZG91dCkKICBpZiBhbnkoci5nZXQoJ3By'
    'aW9yaXR5JykgaW4gKDc2LDc3LDc4KSBmb3IgciBpbiBleGlzdGluZyk6cmFpc2UgUnVudGltZUVycm9yKCfQn9GA0LjQvtGA'
    '0LjRgtC10YLRiyDQvNCw0YDRiNGA0YPRgtC40LfQsNGG0LjQuCDQuNGB0LrQu9GO0YfQtdC90LjQuSDQt9Cw0L3Rj9GC0Ysg'
    '0LTRgNGD0LPQvtC5INC/0YDQvtCz0YDQsNC80LzQvtC5LicpCiAgdHVubmVsLndyaXRlKG93bmVyc2hpcCxqc29uLmR1bXBz'
    'KHsndGFibGVzJzpbUEhZU0lDQUxfVEFCTEUsVlBOX1RBQkxFXX0pKQogIyBCdWlsZCBwaHlzaWNhbCBhbmQgVlBOLW9ubHkg'
    'dGFibGVzIGJlZm9yZSBhbGxvd2luZyBhbnkgbmV3IG1hcmtzLgogZm9yIHRhYmxlIGluIChQSFlTSUNBTF9UQUJMRSxWUE5f'
    'VEFCTEUpOgogIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCd1bnJlYWNoYWJsZScsJ2RlZmF1bHQn'
    'LCdtZXRyaWMnLCczMjc2MCcsJ3RhYmxlJyx0YWJsZV0pCiBmb3IgbmV0d29yayBpbiBsYW4rWycxNjkuMjU0LjAuMC8xNics'
    'JzIyNC4wLjAuMC80J106CiAgdHVubmVsLmNvbW1hbmQoWydpcCcsJ3JvdXRlJywncmVwbGFjZScsbmV0d29yaywnZGV2Jyxy'
    'b3V0ZVsnZGV2J10sJ3Njb3BlJywnbGluaycsJ3RhYmxlJyxQSFlTSUNBTF9UQUJMRV0pCiB2aWFfYXJncz1bJ3ZpYScscm91'
    'dGVbJ2dhdGV3YXknXV0gaWYgcm91dGUuZ2V0KCdnYXRld2F5JykgZWxzZSBbXQogdHVubmVsLmNvbW1hbmQoWydpcCcsJ3Jv'
    'dXRlJywncmVwbGFjZScsJ2RlZmF1bHQnLCp2aWFfYXJncywnZGV2Jyxyb3V0ZVsnZGV2J10sJ21ldHJpYycsJzEwJywndGFi'
    'bGUnLFBIWVNJQ0FMX1RBQkxFXSkKIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0Jywn'
    'dmlhJywnMTcyLjI5LjI0Ny4yJywnZGV2Jyx0dW5uZWwuRlVMTF9IT1NULCdtZXRyaWMnLCcxMCcsJ3RhYmxlJyxWUE5fVEFC'
    'TEVdKQogZm9yIHByaW9yaXR5LG1hcmssdGFibGUgaW4gWyg3NixESVJFQ1QsUEhZU0lDQUxfVEFCTEUpLCg3NyxWUE4sVlBO'
    'X1RBQkxFKV06CiAgdHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0eScscHJpb3JpdHksJ2Z3bWFy'
    'aycsc3RyKG1hcmspLCdsb29rdXAnLHRhYmxlXSxjaGVjaz1GYWxzZSkKICB0dW5uZWwuY29tbWFuZChbJ2lwJywncnVsZScs'
    'J2FkZCcsJ3ByaW9yaXR5Jyxwcmlvcml0eSwnZndtYXJrJyxzdHIobWFyayksJ2xvb2t1cCcsdGFibGVdKQogIyBSZXBsaWVz'
    'IHRvIGEgZm9yd2FyZGVkIGNvbnRhaW5lciByZXR1cm4gdGhyb3VnaCBpdHMgY29ubmVjdGVkIG1haW4gcm91dGUuCiB0dW5u'
    'ZWwuY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnNzgnLCdpaWYnLFRVTiwnbG9va3VwJywnbWFpbidd'
    'LGNoZWNrPUZhbHNlKQogdHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdhZGQnLCdwcmlvcml0eScsJzc4JywnaWlmJyxU'
    'VU4sJ2xvb2t1cCcsJ21haW4nXSkKICMgQSB0ZW1wb3JhcnkgY2xvc2VkIHN0YXRlIGlzIGFjY2VwdGFibGU7IGFuIHVuZ3Vh'
    'cmRlZCBzdGF0ZSBpcyBub3QuCiBvcy5yZXBsYWNlKHRtcCxjZmcpCiB0dW5uZWwud3JpdGUodHVubmVsLlJPT1QvJ2Z1bGwt'
    'Z3VhcmQubmZ0JyxydWxlcykKIHR1bm5lbC5jb21tYW5kKFsnbmZ0JywnLWYnLCctJ10sZGF0YT1yZXBsYWNlbWVudCkKIHN5'
    'bmNfd2F5ZHJvaWRfbmV0d29yayhmb3JjZT1UcnVlKQogaW5zdGFsbCgpCiB0dW5uZWwuY29tbWFuZChbJ3N5c3RlbWN0bCcs'
    'J3Jlc3RhcnQnLFNFUlZJQ0VdKQogZm9yIF8gaW4gcmFuZ2UoODApOgogIGlmIFBhdGgoJy9zeXMvY2xhc3MvbmV0LycrVFVO'
    'KS5leGlzdHMoKTpicmVhawogIHRpbWUuc2xlZXAoLjEpCiBlbHNlOnJhaXNlIFJ1bnRpbWVFcnJvcign0J3QtSDRg9C00LDQ'
    'u9C+0YHRjCDQt9Cw0L/Rg9GB0YLQuNGC0Ywg0L7QsdGA0LDQsdC+0YLRh9C40Log0LjRgdC60LvRjtGH0LXQvdC40LkuJykK'
    'IHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0JywnZGV2JyxUVU4sJ21ldHJpYycsJzEw'
    'JywndGFibGUnLHR1bm5lbC5GVUxMX1RBQkxFXSkKIHR1bm5lbC5jb25maWd1cmVfc3lzdGVtX2RucygpCiB0dW5uZWwuY2xl'
    'YXJfZG5zX21hcHBpbmdzKCkKICMgRXhwbGljaXRseSByZXF1ZXN0ZWQgRE5TIGV4Y2VwdGlvbnMgbmVlZCBzdGFsZSBwb3J0'
    'LTUzIG1hcHBpbmdzIHJlbW92ZWQgdG9vLgogZm9yIHByb3RvIGluICgndWRwJywndGNwJyk6CiAgdHVubmVsLmNvbW1hbmQo'
    'Wydjb25udHJhY2snLCctRCcsJy1mJywnaXB2NCcsJy1wJyxwcm90bywnLS1kcG9ydCcsJzUzJywnLS1yZXBseS1wb3J0LXNy'
    'Yycsc3RyKEROU19QT1JUKV0sY2hlY2s9RmFsc2UpCgoKZGVmIHN0b3AocmVsZWFzZT1GYWxzZSk6CiB0dW5uZWwuY29tbWFu'
    'ZChbJ3N5c3RlbWN0bCcsJ3N0b3AnLFNFUlZJQ0VdLGNoZWNrPUZhbHNlKQogaWYgcmVsZWFzZSBhbmQgUEFUSC53aXRoX25h'
    'bWUoJ3BvbGljeS1uZXR3b3JrLmpzb24nKS5leGlzdHMoKToKICB0dW5uZWwuY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcs'
    'J3ByaW9yaXR5JywnNzgnLCdpaWYnLFRVTiwnbG9va3VwJywnbWFpbiddLGNoZWNrPUZhbHNlKQogIGZvciBwcmlvcml0eSxt'
    'YXJrLHRhYmxlIGluIFsoNzYsRElSRUNULFBIWVNJQ0FMX1RBQkxFKSwoNzcsVlBOLFZQTl9UQUJMRSldOgogICB0dW5uZWwu'
    'Y29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5Jyxwcmlvcml0eSwnZndtYXJrJyxzdHIobWFyayksJ2xvb2t1'
    'cCcsdGFibGVdLGNoZWNrPUZhbHNlKQogICB0dW5uZWwuY29tbWFuZChbJ2lwJywncm91dGUnLCdmbHVzaCcsJ3RhYmxlJyx0'
    'YWJsZV0sY2hlY2s9RmFsc2UpCiAgUEFUSC53aXRoX25hbWUoJ3BvbGljeS1uZXR3b3JrLmpzb24nKS51bmxpbmsobWlzc2lu'
    'Z19vaz1UcnVlKQoKCmRlZiBjaGFuZ2UoYWN0aW9uLGNhdGVnb3J5PScnLHZhbHVlPScnLHN0YXRlPU5vbmUpOgogb2xkPWxv'
    'YWQoKTtwPWpzb24ubG9hZHMoanNvbi5kdW1wcyhvbGQpKQogaWYgYWN0aW9uPT0nbW9kZSc6CiAgaWYgdmFsdWUgbm90IGlu'
    'ICgnYWxsJywnaW5jbHVkZScpOnJhaXNlIFZhbHVlRXJyb3IoJ9Cg0LXQttC40Lw6IGFsbCDQuNC70LggaW5jbHVkZS4nKQog'
    'IHBbJ21vZGUnXT12YWx1ZQogZWxpZiBhY3Rpb24uc3RhcnRzd2l0aCgnaW5jbHVkZS0nKToKICBpZiBhY3Rpb24gbm90IGlu'
    'ICgnaW5jbHVkZS1hZGQnLCdpbmNsdWRlLXJlbW92ZScpIG9yIGNhdGVnb3J5IG5vdCBpbiBDQVRFR09SSUVTOnJhaXNlIFZh'
    'bHVlRXJyb3IoJ9Cd0LXQuNC30LLQtdGB0YLQvdC+0LUg0LTQtdC50YHRgtCy0LjQtSDRgdC/0LjRgdC60LAgVlBOLicpCiAg'
    'aWYgY2F0ZWdvcnk9PSdwb3J0cycgYW5kIHN0cih2YWx1ZSkuY291bnQoJzonKT09MTp2YWx1ZT1zdHIodmFsdWUpKyc6b3V0'
    'JwogIHZhbHVlPW5vcm1hbGl6ZShjYXRlZ29yeSx2YWx1ZSkKICBpZiBjYXRlZ29yeT09J3BvcnRzJyBhbmQgbm90IHZhbHVl'
    'LmVuZHN3aXRoKCc6b3V0Jyk6cmFpc2UgVmFsdWVFcnJvcign0JIg0YHQv9C40YHQutC1IFZQTiDQstGL0LHQuNGA0LDRjtGC'
    '0YHRjyDQuNGB0YXQvtC00Y/RidC40LUg0L/QvtGA0YLRiyAoOm91dCk7INC+0YLQstC10YLRiyDRgdC10YDQstC10YDQvtCy'
    'INC+0YHRgtCw0Y7RgtGB0Y8gRElSRUNULicpCiAgaWYgYWN0aW9uPT0naW5jbHVkZS1hZGQnIGFuZCB2YWx1ZSBub3QgaW4g'
    'cFsnaW5jbHVkZSddW2NhdGVnb3J5XTpwWydpbmNsdWRlJ11bY2F0ZWdvcnldLmFwcGVuZCh2YWx1ZSkKICBpZiBhY3Rpb249'
    'PSdpbmNsdWRlLXJlbW92ZSc6cFsnaW5jbHVkZSddW2NhdGVnb3J5XT1beCBmb3IgeCBpbiBwWydpbmNsdWRlJ11bY2F0ZWdv'
    'cnldIGlmIHghPXZhbHVlXQogZWxpZiBhY3Rpb249PSd3YXlkcm9pZCc6cFsnd2F5ZHJvaWRfZGlyZWN0J109Ym9vbChzdGF0'
    'ZSkKIGVsaWYgYWN0aW9uPT0nYmFzZSc6CiAgaWYgY2F0ZWdvcnkgbm90IGluIEJBU0Ugb3IgdmFsdWUgbm90IGluIHtlWydp'
    'ZCddIGZvciBlIGluIEJBU0VbY2F0ZWdvcnldfTpyYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3QvtC1INCx'
    '0LDQt9C+0LLQvtC1INC/0YDQsNCy0LjQu9C+LicpCiAga2V5PWNhdGVnb3J5Kyc6Jyt2YWx1ZQogIHBbJ2Rpc2FibGVkX2Jh'
    'c2UnXT1beCBmb3IgeCBpbiBwWydkaXNhYmxlZF9iYXNlJ10gaWYgeCE9a2V5XQogIGlmIG5vdCBzdGF0ZTpwWydkaXNhYmxl'
    'ZF9iYXNlJ10uYXBwZW5kKGtleSkKIGVsaWYgYWN0aW9uIGluICgnYWRkJywncmVtb3ZlJyk6CiAgaWYgY2F0ZWdvcnkgbm90'
    'IGluIENBVEVHT1JJRVM6cmFpc2UgVmFsdWVFcnJvcign0J3QtdC40LfQstC10YHRgtC90LDRjyDQutCw0YLQtdCz0L7RgNC4'
    '0Y8uJykKICB2YWx1ZT1ub3JtYWxpemUoY2F0ZWdvcnksdmFsdWUpCiAgaWYgYWN0aW9uPT0nYWRkJyBhbmQgdmFsdWUgbm90'
    'IGluIHBbY2F0ZWdvcnldOnBbY2F0ZWdvcnldLmFwcGVuZCh2YWx1ZSkKICBpZiBhY3Rpb249PSdyZW1vdmUnOnBbY2F0ZWdv'
    'cnldPVt4IGZvciB4IGluIHBbY2F0ZWdvcnldIGlmIHghPXZhbHVlXQogZWxzZTpyYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQ'
    't9Cy0LXRgdGC0L3QvtC1INC00LXQudGB0YLQstC40LUuJykKIGlmIHA9PW9sZDpyZXR1cm4gcHVibGljKCkKIGlmIHR1bm5l'
    'bC5mdWxsX2d1YXJkX2FjdGl2ZSgpIGFuZCBub3QgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJyt0dW5uZWwuRlVMTF9IT1NUKS5l'
    'eGlzdHMoKToKICByYWlzZSBSdW50aW1lRXJyb3IoJ1ZQTiDQstC+0YHRgdGC0LDQvdCw0LLQu9C40LLQsNC10YLRgdGPLiDQ'
    'n9C+0LLRgtC+0YDQuNGC0LUg0LjQt9C80LXQvdC10L3QuNC1INC/0YDQsNCy0LjQuyDQv9C+0YHQu9C1INC/0L7QtNC60LvR'
    'jtGH0LXQvdC40Y87INC/0YDQtdC20L3QuNC1INC/0YDQsNCy0LjQu9CwINGB0L7RhdGA0LDQvdC10L3Riy4nKQogaWYgYWN0'
    'aW9uPT0nbW9kZSc6CiAgIyBBbiB1cGRhdGUgY2FuIGxlYXZlIHRoZSBvbGQgd29ya2VyIHJ1bm5pbmcgdG8gcHJlc2VydmUg'
    'YSBsaXZlIHR1bm5lbC4gQQogICMgd29ya2VyIGZyb20gYmVmb3JlIGluY2x1ZGUgbW9kZSB3b3VsZCByZWFwcGx5IGZ1bGwg'
    'bW9kZSBvbiBpdHMgbmV4dCByZXRyeS4KICBtYWluX3BpZD10dW5uZWwuY29tbWFuZChbJ3N5c3RlbWN0bCcsJ3Nob3cnLCct'
    'cCcsJ01haW5QSUQnLCctLXZhbHVlJyx0dW5uZWwuVU5JVF0sY2hlY2s9RmFsc2UpLnN0ZG91dC5zdHJpcCgpCiAgaWYgbWFp'
    'bl9waWQuaXNkZWNpbWFsKCkgYW5kIG1haW5fcGlkIT0nMCcgYW5kIG1haW5fcGlkIT1zdHIodHVubmVsLnNhdmVkKCkuZ2V0'
    'KCdyb3V0aW5nX3dvcmtlcl9waWQnKSk6CiAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0KDQsNCx0L7RgtCw0LXRgiDRgtGD0L3Q'
    'vdC10LvRjCwg0LfQsNC/0YPRidC10L3QvdGL0Lkg0LTQviDQvtCx0L3QvtCy0LvQtdC90LjRjy4g0JLRi9C/0L7Qu9C90LjR'
    'gtC1IHZwbiByZXBhaXIsINC30LDRgtC10Lwg0L/QvtCy0YLQvtGA0LjRgtC1INGB0LzQtdC90YMg0YDQtdC20LjQvNCwLicp'
    'CiBzYXZlKHApCiBpZiB0dW5uZWwuZnVsbF9ndWFyZF9hY3RpdmUoKSBhbmQgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJyt0dW5u'
    'ZWwuRlVMTF9IT1NUKS5leGlzdHMoKToKICB0cnk6YXBwbHkoKQogIGV4Y2VwdCBFeGNlcHRpb246CiAgIHNhdmUob2xkKQog'
    'ICB0cnk6YXBwbHkoKQogICBleGNlcHQgRXhjZXB0aW9uOnBhc3MKICAgcmFpc2UKIHJldHVybiBwdWJsaWMoKQoKZGVmIGVu'
    'c3VyZV9yb3V0ZSgpOgogaWYgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJytUVU4pLmV4aXN0cygpOgogIHR1bm5lbC5jb21tYW5k'
    'KFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0JywnZGV2JyxUVU4sJ21ldHJpYycsJzEwJywndGFibGUnLHR1bm5l'
    'bC5GVUxMX1RBQkxFXSkKIGVsc2U6cmFpc2UgUnVudGltZUVycm9yKCdwb2xpY3lfZW5naW5lX3VuYXZhaWxhYmxlJykK'
)

import types

def embedded(name,source):
 module=types.ModuleType(name)
 exec(compile(base64.b64decode(source),name+'.py','exec'),module.__dict__)
 return module

SUPPORT_REPORTS_PY_B64 = (
    'IiIiT3B0LWluIGRpYWdub3N0aWMgcmVwb3J0czogc3RyaWN0IGFsbG93bGlzdCwgbm8gcmF3IGxvZ3MsIGlkZW50aXRpZXMg'
    'b3Igc2VjcmV0cy4iIiIKaW1wb3J0IGpzb24sbWF0aCxwbGF0Zm9ybSxyZSxzZWNyZXRzLHRpbWUsc3VicHJvY2Vzcwpmcm9t'
    'IHBhdGhsaWIgaW1wb3J0IFBhdGgKUEhBU0VTPXsnb2ZmJywncHJlcGFyZScsJ3Rva2VuJywnZGFlbW9uJywnaGFuZHNoYWtl'
    'JywnaGVhbHRoJywnbWVhc3VyZScsJ3JvdXRpbmcnLCdjb25uZWN0ZWQnLCdjaGVja2luZycsJ3JlcGFpcmluZycsJ2ZhaWxl'
    'ZCcsJ3JhbmtpbmcnLCdyZWZlcmVuY2UnLCdzdGFydGluZycsJ2ludGVycnVwdGVkJywnZWdyZXNzX3dhaXQnfQpDT0RFUz17'
    'JycsJ25vbmUnLCdvdGhlcicsJ2Nvbm5lY3Rpb25fZmFpbGVkJywncGF0aF9oZWFsdGhfZmFpbGVkJywnY29uZmlybWVkX3Nw'
    'ZWVkX2Ryb3AnLCdyYW5raW5nX2V4aGF1c3RlZCcsJ3N5c3RlbV9kbnNfZmFpbGVkJywncHJpdmF0ZV9kbnNfc3RvcHBlZCcs'
    'J3ByaXZhdGVfZG5zX25vdF9yZWFkeScsJ2hhbmRzaGFrZV9mYWlsZWQnLCdlc3RvbmlhX2VncmVzc19mYWlsZWQnLCdob3N0'
    'X2VncmVzc19mYWlsZWQnLCdlbnJvbGxtZW50X3VuYXZhaWxhYmxlJywnaW50ZWdyaXR5X2ZhaWxlZCcsJ3NhX25vdF9pbnN0'
    'YWxsZWQnLCdoZWFsdGhfZmFpbGVkJywnY29tbWFuZF9mYWlsZWQnLCd0bHNfY2Fycmllcl9zdG9wcGVkJywndGxzX2NhcnJp'
    'ZXJfbm90X3JlYWR5J30KUEFUSFM9eydydS11ZHAnLCdlZS11ZHAnLCdlZS10bHMnLCdlZS1ldmd0JywnZWUtZXZndC1ydScs'
    'J2VlLWV2Z3QtcnMnLCdlZS1ldmd0LXJ1LXJzJywnJ30KWEZSTT17J1hmcm1JbkVycm9yJywnWGZybUluTm9TdGF0ZXMnLCdY'
    'ZnJtSW5TdGF0ZVByb3RvRXJyb3InLCdYZnJtSW5TdGF0ZVNlcUVycm9yJywnWGZybUluU3RhdGVFeHBpcmVkJywnWGZybUlu'
    'U3RhdGVNaXNtYXRjaCcsJ1hmcm1JblRtcGxNaXNtYXRjaCcsJ1hmcm1Jbk5vUG9scycsJ1hmcm1JblBvbEJsb2NrJywnWGZy'
    'bU91dEVycm9yJywnWGZybU91dE5vU3RhdGVzJywnWGZybU91dFN0YXRlRXhwaXJlZCcsJ1hmcm1PdXRQb2xCbG9jayd9Ck5V'
    'TUJFUlM9WEZSTXx7J2Rvd25sb2FkX21icHMnLCd1cGxvYWRfbWJwcycsJ2xhdGVuY3lfbXMnLCdzY29yZScsJ2xvc3Nlcycs'
    'J3NhbXBsZV9ieXRlcycsJ3J4X2J5dGVzJywndHhfYnl0ZXMnLCdyeF9wYWNrZXRzJywndHhfcGFja2V0cycsJ3J4X2Vycm9y'
    'cycsJ3R4X2Vycm9ycycsJ3J4X2Ryb3BwZWQnLCd0eF9kcm9wcGVkJ30KZGVmIG51bWJlcih2KToKIGlmIHR5cGUodikgbm90'
    'IGluIChpbnQsZmxvYXQpIG9yIG5vdCBtYXRoLmlzZmluaXRlKHYpIG9yIG5vdCAwPD12PD0yKio2MzpyYWlzZSBWYWx1ZUVy'
    'cm9yKCdtZXRyaWMnKQogcmV0dXJuIHJvdW5kKHYsMykgaWYgaXNpbnN0YW5jZSh2LGZsb2F0KSBlbHNlIHYKCmRlZiBjbGVh'
    'bl9idW5kbGUoYm9keSk6CiBpZiBub3QgaXNpbnN0YW5jZShib2R5LGRpY3QpIG9yIGJvZHkuZ2V0KCdzY2hlbWEnKSE9MSBv'
    'ciBib2R5LmdldCgnZXZlbnQnKSE9J3N1cHBvcnRfYnVuZGxlJyBvciBib2R5LmdldCgnY29uc2VudCcpIGlzIG5vdCBUcnVl'
    'OnJhaXNlIFZhbHVlRXJyb3IoJ2NvbnNlbnQnKQogaWYgbm90IHJlLmZ1bGxtYXRjaCgnW2EtZjAtOV17MzJ9JyxzdHIoYm9k'
    'eS5nZXQoJ3JlcG9ydF9pZCcsJycpKSk6cmFpc2UgVmFsdWVFcnJvcigncmVwb3J0X2lkJykKIHZlcnNpb249Ym9keS5nZXQo'
    'J21hbmFnZXInLCcnKQogaWYgbm90IGlzaW5zdGFuY2UodmVyc2lvbixzdHIpIG9yIG5vdCByZS5mdWxsbWF0Y2gocidcZCtc'
    'LlxkK1wuXGQrKD86LVswLTlBLVphLXouLV0rKT8oPzpcK1swLTlBLVphLXouLV0rKT8nLHZlcnNpb24pOnJhaXNlIFZhbHVl'
    'RXJyb3IoJ3ZlcnNpb24nKQogaWYgYm9keS5nZXQoJ2FyY2hpdGVjdHVyZScpIG5vdCBpbiB7J3g4Nl82NCcsJ2FhcmNoNjQn'
    'LCdyaXNjdjY0Jywnb3RoZXInfTpyYWlzZSBWYWx1ZUVycm9yKCdhcmNoaXRlY3R1cmUnKQogaWYgYm9keS5nZXQoJ3N5c3Rl'
    'bScpIG5vdCBpbiB7J2FyY2gnLCdlbmRlYXZvdXJvcycsJ2NhY2h5b3MnLCdtYW5qYXJvJywnZ2FydWRhJywnYXJ0aXgnLCdm'
    'ZWRvcmEnLCdub2JhcmEnLCdiYXp6aXRlJywnc3RlYW1vcycsJ2RlYmlhbicsJ3VidW50dScsJ2xpbnV4bWludCcsJ3BvcCcs'
    'J2thbGknLCdyYXNwYmlhbicsJ2VsZW1lbnRhcnknLCd6b3JpbicsJ2xtZGUnLCdvdGhlcid9OnJhaXNlIFZhbHVlRXJyb3Io'
    'J3N5c3RlbScpCiByZXN1bHQ9e2s6Ym9keVtrXSBmb3IgayBpbiAoJ3NjaGVtYScsJ2V2ZW50JywnY29uc2VudCcsJ3JlcG9y'
    'dF9pZCcsJ21hbmFnZXInLCdhcmNoaXRlY3R1cmUnLCdzeXN0ZW0nKX0KIHJlc3VsdFsndGltZSddPW51bWJlcihib2R5Lmdl'
    'dCgndGltZScsMCkpCiBldmVudHM9Ym9keS5nZXQoJ2V2ZW50cycsW10pCiBpZiBub3QgaXNpbnN0YW5jZShldmVudHMsbGlz'
    'dCkgb3IgbGVuKGV2ZW50cyk+MTI4OnJhaXNlIFZhbHVlRXJyb3IoJ2V2ZW50cycpCiByZXN1bHRbJ2V2ZW50cyddPVtdCiBm'
    'b3IgaXRlbSBpbiBldmVudHM6CiAgaWYgbm90IGlzaW5zdGFuY2UoaXRlbSxkaWN0KSBvciBpdGVtLmdldCgncGhhc2UnKSBu'
    'b3QgaW4gUEhBU0VTIG9yIGl0ZW0uZ2V0KCdjb2RlJywnJykgbm90IGluIENPREVTIG9yIGl0ZW0uZ2V0KCdwYXRoJywnJykg'
    'bm90IGluIFBBVEhTOnJhaXNlIFZhbHVlRXJyb3IoJ2V2ZW50JykKICByZXN1bHRbJ2V2ZW50cyddLmFwcGVuZCh7J3RpbWUn'
    'Om51bWJlcihpdGVtWyd0aW1lJ10pLCdwaGFzZSc6aXRlbVsncGhhc2UnXSwnY29kZSc6aXRlbS5nZXQoJ2NvZGUnLCcnKSwn'
    'cGF0aCc6aXRlbS5nZXQoJ3BhdGgnLCcnKSwnYWN0aXZlJzppdGVtLmdldCgnYWN0aXZlJykgaXMgVHJ1ZX0pCiBzdGF0ZT1i'
    'b2R5LmdldCgnc3RhdGUnLHt9KQogaWYgbm90IGlzaW5zdGFuY2Uoc3RhdGUsZGljdCk6cmFpc2UgVmFsdWVFcnJvcignc3Rh'
    'dGUnKQogcmVzdWx0WydzdGF0ZSddPXtrOnN0YXRlLmdldChrKSBpcyBUcnVlIGZvciBrIGluICgnYWN0aXZlJywnZ3VhcmQn'
    'LCduYW1lc3BhY2UnLCdkbnNfZmFsbGJhY2snKX0KIHJlc3VsdFsncGF0aHMnXT17fQogcGF0aHM9Ym9keS5nZXQoJ3BhdGhz'
    'Jyx7fSkKIGlmIG5vdCBpc2luc3RhbmNlKHBhdGhzLGRpY3QpIG9yIGxlbihwYXRocyk+bGVuKFBBVEhTKS0xOnJhaXNlIFZh'
    'bHVlRXJyb3IoJ3BhdGhzJykKIGZvciBuYW1lLHZhbHVlcyBpbiBwYXRocy5pdGVtcygpOgogIGlmIG5hbWUgbm90IGluIFBB'
    'VEhTLXsnJ306cmFpc2UgVmFsdWVFcnJvcigncGF0aCcpCiAgaWYgbm90IGlzaW5zdGFuY2UodmFsdWVzLGRpY3QpOnJhaXNl'
    'IFZhbHVlRXJyb3IoJ3BhdGgnKQogIHJlc3VsdFsncGF0aHMnXVtuYW1lXT17azpudW1iZXIodikgZm9yIGssdiBpbiB2YWx1'
    'ZXMuaXRlbXMoKSBpZiBrIGluIE5VTUJFUlN9CiBjb3VudGVycz1ib2R5LmdldCgnY291bnRlcnMnLHt9KQogaWYgbm90IGlz'
    'aW5zdGFuY2UoY291bnRlcnMsZGljdCk6cmFpc2UgVmFsdWVFcnJvcignY291bnRlcnMnKQogcmVzdWx0Wydjb3VudGVycydd'
    'PXtrOm51bWJlcih2KSBmb3Igayx2IGluIGNvdW50ZXJzLml0ZW1zKCkgaWYgayBpbiBOVU1CRVJTfQogcmV0dXJuIHJlc3Vs'
    'dAoKZGVmIHJlY29yZChyb290LHdyaXRlLGRhdGEpOgogZXZlbnQ9eyd0aW1lJzppbnQodGltZS50aW1lKCkpLCdwaGFzZSc6'
    'ZGF0YS5nZXQoJ3BoYXNlJykgaWYgZGF0YS5nZXQoJ3BoYXNlJykgaW4gUEhBU0VTIGVsc2UgJ2ZhaWxlZCcsCiAgICAgICAg'
    'J2NvZGUnOmRhdGEuZ2V0KCdlcnJvcl9jb2RlJywnJykgaWYgZGF0YS5nZXQoJ2Vycm9yX2NvZGUnLCcnKSBpbiBDT0RFUyBl'
    'bHNlICdvdGhlcicsCiAgICAgICAgJ3BhdGgnOmRhdGEuZ2V0KCdwYXRoJywnJykgaWYgZGF0YS5nZXQoJ3BhdGgnLCcnKSBp'
    'biBQQVRIUyBlbHNlICcnLCAnYWN0aXZlJzpkYXRhLmdldCgnYWN0aXZlJykgaXMgVHJ1ZX0KIHBhdGg9cm9vdC8nZXZlbnRz'
    'Lmpzb24nCiB0cnk6ZXZlbnRzPWpzb24ubG9hZHMocGF0aC5yZWFkX3RleHQoKSkKIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVy'
    'cm9yKTpldmVudHM9W10KIGlmIG5vdCBldmVudHMgb3IgYW55KGV2ZW50c1stMV0uZ2V0KGspIT1ldmVudFtrXSBmb3IgayBp'
    'biAoJ3BoYXNlJywnY29kZScsJ3BhdGgnLCdhY3RpdmUnKSk6CiAgd3JpdGUocGF0aCxqc29uLmR1bXBzKChldmVudHMrW2V2'
    'ZW50XSlbLTEyODpdKSkKCmRlZiBwcmVwYXJlKHR1bm5lbCx2ZXJzaW9uKToKIHRyeTpldmVudHM9anNvbi5sb2FkcygodHVu'
    'bmVsLlJPT1QvJ2V2ZW50cy5qc29uJykucmVhZF90ZXh0KCkpCiBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcik6ZXZlbnRz'
    'PVtdCiB0cnk6cGF0aHM9anNvbi5sb2FkcygodHVubmVsLlJPT1QvJ3JhbmtpbmcuanNvbicpLnJlYWRfdGV4dCgpKVsnZW50'
    'cmllcyddCiBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixLZXlFcnJvcik6cGF0aHM9e30KIHRyeTpuZXR3b3JrPWpzb24u'
    'bG9hZHModHVubmVsLmZ1bGxfc3RhdGUoKS5yZWFkX3RleHQoKSkKIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yKTpuZXR3'
    'b3JrPXt9CiB0cnk6b3NfcmVsPXBsYXRmb3JtLmZyZWVkZXNrdG9wX29zX3JlbGVhc2UoKQogZXhjZXB0IE9TRXJyb3I6b3Nf'
    'cmVsPXt9CiBkaXN0cm9faWQ9c3RyKG9zX3JlbC5nZXQoJ0lEJywnJykpLmxvd2VyKCkuc3RyaXAoKQogaWRfbGlrZT1zdHIo'
    'b3NfcmVsLmdldCgnSURfTElLRScsJycpKS5sb3dlcigpLnNwbGl0KCkKIGlmIGRpc3Ryb19pZCBpbiB7J2FyY2gnLCdlbmRl'
    'YXZvdXJvcycsJ2ZlZG9yYScsJ3N0ZWFtb3MnLCdkZWJpYW4nLCd1YnVudHUnfTpzeXN0ZW09ZGlzdHJvX2lkCiBlbGlmIGRp'
    'c3Ryb19pZCBpbiB7J2NhY2h5b3MnLCdtYW5qYXJvJywnZ2FydWRhJywnYXJ0aXgnfSBvciAnYXJjaCcgaW4gaWRfbGlrZTpz'
    'eXN0ZW09J2FyY2gnCiBlbGlmIGRpc3Ryb19pZCBpbiB7J25vYmFyYScsJ2JhenppdGUnLCd1bHRyYW1hcmluZScsJ3JoZWwn'
    'LCdjZW50b3MnLCdyb2NreScsJ2FsbWFsaW51eCd9IG9yICdmZWRvcmEnIGluIGlkX2xpa2Ugb3IgJ3JoZWwnIGluIGlkX2xp'
    'a2U6c3lzdGVtPSdmZWRvcmEnCiBlbGlmIGRpc3Ryb19pZCBpbiB7J2xpbnV4bWludCcsJ3BvcCcsJ2VsZW1lbnRhcnknLCd6'
    'b3Jpbid9IG9yICd1YnVudHUnIGluIGlkX2xpa2U6c3lzdGVtPSd1YnVudHUnCiBlbGlmIGRpc3Ryb19pZCBpbiB7J2thbGkn'
    'LCdyYXNwYmlhbicsJ2xtZGUnfSBvciAnZGViaWFuJyBpbiBpZF9saWtlOnN5c3RlbT0nZGViaWFuJwogZWxzZTpzeXN0ZW09'
    'J290aGVyJwogYXJjaD1wbGF0Zm9ybS5tYWNoaW5lKCk7YXJjaD1hcmNoIGlmIGFyY2ggaW4geyd4ODZfNjQnLCdhYXJjaDY0'
    'JywncmlzY3Y2NCd9IGVsc2UgJ290aGVyJwogY291bnRlcnM9e30KICMgT25seSB0aGUgVlBOJ3Mgb3duIGludGVyZmFjZSwg'
    'bm8gcHJvY2VzcyBsaXN0IG9yIHJlbW90ZSBhZGRyZXNzZXMuCiBzdGF0cz1QYXRoKCcvc3lzL2NsYXNzL25ldCcpL3R1bm5l'
    'bC5GVUxMX0hPU1QvJ3N0YXRpc3RpY3MnCiBmb3Iga2V5IGluICgncnhfYnl0ZXMnLCd0eF9ieXRlcycsJ3J4X3BhY2tldHMn'
    'LCd0eF9wYWNrZXRzJywncnhfZXJyb3JzJywndHhfZXJyb3JzJywncnhfZHJvcHBlZCcsJ3R4X2Ryb3BwZWQnKToKICB0cnk6'
    'Y291bnRlcnNba2V5XT1pbnQoKHN0YXRzL2tleSkucmVhZF90ZXh0KCkpCiAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3Ip'
    'OnBhc3MKIGlmIFBhdGgoJy9ydW4vbmV0bnMnLHR1bm5lbC5OUykuZXhpc3RzKCk6CiAgdHJ5OgogICByZXN1bHQ9dHVubmVs'
    'Lmluc2lkZShbJ2NhdCcsJy9wcm9jL25ldC94ZnJtX3N0YXQnXSxjaGVjaz1GYWxzZSx0aW1lb3V0PTIpCiAgIGZvciBsaW5l'
    'IGluIHJlc3VsdC5zdGRvdXQuc3BsaXRsaW5lcygpOgogICAga2V5LHZhbHVlPWxpbmUuc3BsaXQoKQogICAgaWYga2V5IGlu'
    'IFhGUk06Y291bnRlcnNba2V5XT1pbnQodmFsdWUpCiAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsUnVudGltZUVycm9y'
    'LHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpOnBhc3MKIHJlcG9ydD1jbGVhbl9idW5kbGUoeydzY2hlbWEnOjEsJ2V2ZW50'
    'Jzonc3VwcG9ydF9idW5kbGUnLCdjb25zZW50JzpUcnVlLCdyZXBvcnRfaWQnOnNlY3JldHMudG9rZW5faGV4KDE2KSwKICAg'
    'J21hbmFnZXInOnZlcnNpb24sJ3RpbWUnOmludCh0aW1lLnRpbWUoKSksJ2FyY2hpdGVjdHVyZSc6YXJjaCwnc3lzdGVtJzpz'
    'eXN0ZW0sJ2V2ZW50cyc6ZXZlbnRzLAogICAncGF0aHMnOnBhdGhzLCdjb3VudGVycyc6Y291bnRlcnMsJ3N0YXRlJzp7J2Fj'
    'dGl2ZSc6dHVubmVsLnNhdmVkKCkuZ2V0KCdhY3RpdmUnLEZhbHNlKSwKICAgICdndWFyZCc6dHVubmVsLmZ1bGxfZ3VhcmRf'
    'YWN0aXZlKCksJ25hbWVzcGFjZSc6UGF0aCgnL3J1bi9uZXRucycsdHVubmVsLk5TKS5leGlzdHMoKSwnZG5zX2ZhbGxiYWNr'
    'JzpuZXR3b3JrLmdldCgnZG5zX2ZhbGxiYWNrJyxGYWxzZSl9fSkKICMgUHJlcGFyaW5nIGEgcHJldmlldyBpcyBuZXZlciBw'
    'ZXJtaXNzaW9uIHRvIHRyYW5zbWl0IGl0LgogcmVwb3J0Wydjb25zZW50J109RmFsc2UKIHR1bm5lbC53cml0ZSh0dW5uZWwu'
    'Uk9PVC8nc3VwcG9ydC1wcmV2aWV3Lmpzb24nLGpzb24uZHVtcHMocmVwb3J0LGVuc3VyZV9hc2NpaT1GYWxzZSxpbmRlbnQ9'
    'MikpCiByZXR1cm4gcmVwb3J0CgpkZWYgc2VuZCh0dW5uZWwscmVwb3J0X2lkLGNvbnNlbnQpOgogaWYgY29uc2VudCBpcyBu'
    'b3QgVHJ1ZTpyYWlzZSBWYWx1ZUVycm9yKCfQlNC70Y8g0L7RgtC/0YDQsNCy0LrQuCDRgtGA0LXQsdGD0LXRgtGB0Y8g0Y/Q'
    'stC90L7QtSDRgdC+0LPQu9Cw0YHQuNC1LicpCiByZXBvcnQ9anNvbi5sb2FkcygodHVubmVsLlJPT1QvJ3N1cHBvcnQtcHJl'
    'dmlldy5qc29uJykucmVhZF90ZXh0KCkpCiBpZiByZXBvcnQuZ2V0KCdyZXBvcnRfaWQnKSE9cmVwb3J0X2lkIG9yIHRpbWUu'
    'dGltZSgpLXJlcG9ydC5nZXQoJ3RpbWUnLDApPjg2NDAwOnJhaXNlIFZhbHVlRXJyb3IoJ9Ch0L3QsNGH0LDQu9CwINC/0L7Q'
    'tNCz0L7RgtC+0LLRjNGC0LUg0L3QvtCy0YvQuSDQvtGC0YfRkdGCLicpCiByZXBvcnRbJ2NvbnNlbnQnXT1UcnVlO3JlcG9y'
    'dD1jbGVhbl9idW5kbGUocmVwb3J0KQogIyBOZXZlciBpbnN0YWxsIGEgYnlwYXNzIGFyb3VuZCBhbiBhY3RpdmUga2lsbCBz'
    'd2l0Y2ggdG8gdXBsb2FkIGEgcmVwb3J0LgogaWYgUGF0aCgnL3J1bi9uZXRucycsdHVubmVsLk5TKS5leGlzdHMoKSBhbmQg'
    'dHVubmVsLmluc3RhbGxlZCgpOgogIHRyeTpzZWxlY3RlZD1qc29uLmxvYWRzKCh0dW5uZWwuUk9PVC8nYWN0aXZlLXBhdGgu'
    'anNvbicpLnJlYWRfdGV4dCgpKVsnaWQnXQogIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLEtleUVycm9yKTpzZWxlY3Rl'
    'ZD0ncnUtdWRwJwogIGNhbmRpZGF0ZT1uZXh0KHggZm9yIHggaW4gdHVubmVsLkNBTkRJREFURVMgaWYgeFsnaWQnXT09c2Vs'
    'ZWN0ZWQpCiAgd2l0aCB0dW5uZWwubmFtZXNwYWNlKCk6cmVwbHk9dHVubmVsLnRsc19yZXF1ZXN0KHR1bm5lbC5IRUFMVEgs'
    'Jy9yZXBvcnQnLHJlcG9ydCxjbGllbnQ9VHJ1ZSxpZGVudGl0eT1jYW5kaWRhdGVbJ2lkZW50aXR5J10pCiBlbGlmIG5vdCB0'
    'dW5uZWwuZnVsbF9ndWFyZF9hY3RpdmUoKToKICByZXBseT10dW5uZWwudGxzX3JlcXVlc3QodHVubmVsLlNFUlZFUiwnL3Jl'
    'cG9ydCcscmVwb3J0LGNsaWVudD1UcnVlKQogZWxzZTpyYWlzZSBSdW50aW1lRXJyb3IoJ9CX0LDRidC40YLQsCDQsdC70L7Q'
    'utC40YDRg9C10YIg0YHQtdGC0YwuINCe0YLRh9GR0YIg0YHQvtGF0YDQsNC90ZHQvTsg0L7RgtC/0YDQsNCy0YzRgtC1INC/'
    '0L7RgdC70LUg0LLQvtGB0YHRgtCw0L3QvtCy0LvQtdC90LjRjyDQuNC70Lgg0Y/QstC90L7Qs9C+INC+0YLQutC70Y7Rh9C1'
    '0L3QuNGPIFZQTi4nKQogaWYgcmVwbHkuZ2V0KCdhY2NlcHRlZCcpIGlzIG5vdCBUcnVlIG9yIHJlcGx5LmdldCgncmVwb3J0'
    'X2lkJykhPXJlcG9ydF9pZDpyYWlzZSBSdW50aW1lRXJyb3IoJ9Ch0LXRgNCy0LXRgCDQvdC1INC/0L7QtNGC0LLQtdGA0LTQ'
    'uNC7INC/0L7Qu9GD0YfQtdC90LjQtSDQvtGC0YfRkdGC0LAuJykKIHJldHVybiByZXBvcnRfaWQK'
)
PATH_RANKING_PY_B64 = (
    'IiIiQSBtZWFzdXJlZCwgcGVyc2lzdGVudCBvcmRlcjsgdHJhbnNpZW50IGZhaWx1cmVzIG5ldmVyIGRpc3F1YWxpZnkgYSBy'
    'b3V0ZS4iIiIKaW1wb3J0IGpzb24sbWF0aCxvcyx0aW1lCmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aApSRVRJUkVEX1JPVVRF'
    'Uz1mcm96ZW5zZXQoKCdlZS1ldmd0LXJzJywnZWUtZXZndC1ydS1ycycpKQpjbGFzcyBSYW5raW5nOgogZGVmIF9faW5pdF9f'
    'KHNlbGYscGF0aCxpZHMpOnNlbGYucGF0aD1QYXRoKHBhdGgpO3NlbGYuaWRzPXR1cGxlKGlkcyk7c2VsZi5kYXRhPU5vbmUK'
    'IGRlZiBsb2FkKHNlbGYpOgogIHRyeToKICAgdmFsdWU9anNvbi5sb2FkcyhzZWxmLnBhdGgucmVhZF90ZXh0KCkpCiAgIGlm'
    'IG5vdCBpc2luc3RhbmNlKHZhbHVlLGRpY3QpOnJldHVybiBGYWxzZQogICBpZiB2YWx1ZS5nZXQoJ3NjaGVtYScpIT0yIG9y'
    'IG5vdCBpc2luc3RhbmNlKHZhbHVlLmdldCgnZW50cmllcycpLGRpY3QpOnJldHVybiBGYWxzZQogICBwcmV2aW91cz1zZXQo'
    'dmFsdWVbJ2VudHJpZXMnXSkKICAgaWYgbm90IGlzaW5zdGFuY2UodmFsdWUuZ2V0KCdvcmRlcicpLGxpc3QpIG9yIHNvcnRl'
    'ZCh2YWx1ZVsnb3JkZXInXSkhPXNvcnRlZChwcmV2aW91cyk6cmV0dXJuIEZhbHNlCiAgIHJlbW92ZWQ9cHJldmlvdXMtc2V0'
    'KHNlbGYuaWRzKQogICBpZiBub3Qgc2V0KHNlbGYuaWRzKTw9cHJldmlvdXMgb3Igbm90IHJlbW92ZWQ8PVJFVElSRURfUk9V'
    'VEVTOnJldHVybiBGYWxzZQogICBpZiByZW1vdmVkOgogICAgdmFsdWVbJ29yZGVyJ109W2kgZm9yIGkgaW4gdmFsdWVbJ29y'
    'ZGVyJ10gaWYgaSBub3QgaW4gcmVtb3ZlZF0KICAgIHZhbHVlWydlbnRyaWVzJ109e2k6dmFsdWVbJ2VudHJpZXMnXVtpXSBm'
    'b3IgaSBpbiB2YWx1ZVsnb3JkZXInXX0KICAgZm9yIGUgaW4gdmFsdWVbJ2VudHJpZXMnXS52YWx1ZXMoKToKICAgIGlmIG5v'
    'dCBpc2luc3RhbmNlKGUsZGljdCk6cmV0dXJuIEZhbHNlCiAgICBmb3Iga2V5IGluICgnc2NvcmUnLCdkb3dubG9hZF9tYnBz'
    'JywndXBsb2FkX21icHMnLCdsYXRlbmN5X21zJyk6CiAgICAgdj1lLmdldChrZXksMCkKICAgICBpZiB0eXBlKHYpIG5vdCBp'
    'biAoaW50LGZsb2F0KSBvciBub3QgbWF0aC5pc2Zpbml0ZSh2KSBvciB2PDA6cmV0dXJuIEZhbHNlCiAgIHNlbGYuZGF0YT12'
    'YWx1ZTtzZWxmLm1pZ3JhdGVkPWJvb2wocmVtb3ZlZCk7cmV0dXJuIFRydWUKICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJv'
    'cixUeXBlRXJyb3IsQXR0cmlidXRlRXJyb3IpOnJldHVybiBGYWxzZQogZGVmIHNhdmUoc2VsZik6CiAgc2VsZi5wYXRoLnBh'
    'cmVudC5ta2RpcihwYXJlbnRzPVRydWUsZXhpc3Rfb2s9VHJ1ZSkKICB0bXA9c2VsZi5wYXRoLndpdGhfc3VmZml4KCcubmV3'
    'Jyk7ZmQ9b3Mub3Blbih0bXAsb3MuT19XUk9OTFl8b3MuT19DUkVBVHxvcy5PX1RSVU5DfG9zLk9fTk9GT0xMT1csMG82MDAp'
    'CiAgd2l0aCBvcy5mZG9wZW4oZmQsJ3cnKSBhcyBmOmpzb24uZHVtcChzZWxmLmRhdGEsZixzZXBhcmF0b3JzPSgnLCcsJzon'
    'KSkKICBvcy5yZXBsYWNlKHRtcCxzZWxmLnBhdGgpCiBkZWYgYnVpbGQoc2VsZixtZWFzdXJlbWVudHMpOgogIGVudHJpZXM9'
    'e30KICBmb3IgaWRlbnRpdHkgaW4gc2VsZi5pZHM6CiAgIG09bWVhc3VyZW1lbnRzW2lkZW50aXR5XTtvaz1tLmdldCgnb2sn'
    'LEZhbHNlKQogICBkb3duPW1heCgwLGZsb2F0KG0uZ2V0KCdkb3dubG9hZF9tYnBzJywwKSkpO3VwPW1heCgwLGZsb2F0KG0u'
    'Z2V0KCd1cGxvYWRfbWJwcycsMCkpKQogICBzY29yZT0oMipkb3duKnVwLyhkb3duK3VwKSBpZiBkb3duK3VwIGVsc2UgMSkv'
    'KDErbWF4KDAsZmxvYXQobS5nZXQoJ2xhdGVuY3lfbXMnLDApKSkvMjAwKSBpZiBvayBlbHNlIDAKICAgZW50cmllc1tpZGVu'
    'dGl0eV09e2s6diBmb3Igayx2IGluIG0uaXRlbXMoKSBpZiBrIG5vdCBpbiAoJ2xvc3NlcycsJ3JlYXNvbicsJ2xhc3RfZmFp'
    'bHVyZScpfQogICBlbnRyaWVzW2lkZW50aXR5XVsnc2NvcmUnXT1yb3VuZChzY29yZSwzKQogIHNlbGYuZGF0YT17J3NjaGVt'
    'YSc6MiwnY3JlYXRlZCc6aW50KHRpbWUudGltZSgpKSwnZW50cmllcyc6ZW50cmllcywKICAgICAgICAgICAgICdvcmRlcic6'
    'c29ydGVkKHNlbGYuaWRzLGtleT1sYW1iZGEgeDplbnRyaWVzW3hdWydzY29yZSddLHJldmVyc2U9VHJ1ZSl9CiAgc2VsZi5z'
    'YXZlKCkKIGRlZiBjYW5kaWRhdGVzKHNlbGYpOnJldHVybiBsaXN0KHNlbGYuZGF0YVsnb3JkZXInXSkKIGRlZiBib290c3Ry'
    'YXAoc2VsZik6CiAgc2VsZi5kYXRhPXsnc2NoZW1hJzoyLCdjcmVhdGVkJzowLCdlbnRyaWVzJzp7aWRlbnRpdHk6eydzY29y'
    'ZSc6MH0gZm9yIGlkZW50aXR5IGluIHNlbGYuaWRzfSwnb3JkZXInOmxpc3Qoc2VsZi5pZHMpfQogZGVmIG5leHRfYWZ0ZXIo'
    'c2VsZixpZGVudGl0eSk6CiAgb3JkZXI9c2VsZi5kYXRhWydvcmRlciddO3Bvcz1vcmRlci5pbmRleChpZGVudGl0eSkrMQog'
    'IHJldHVybiBvcmRlcltwb3NdIGlmIHBvczxsZW4ob3JkZXIpIGVsc2UgTm9uZQo='
)
TLS_TRANSPORT_PY_B64 = (
    'IiIiQm91bmRlZCBkYXRhZ3JhbSBmcmFtaW5nIG92ZXIgYXV0aGVudGljYXRlZCBUTFM7IElLRS9JUHNlYyBzdGF5cyBlbmQt'
    'dG8tZW5kLiIiIgppbXBvcnQgYXN5bmNpbyxjb250ZXh0bGliLGhhc2hsaWIsanNvbixzc2wsc3RydWN0LHRpbWUKZnJvbSBw'
    'YXRobGliIGltcG9ydCBQYXRoCk1BWF9QQUNLRVQ9NjU1MDcKY2xhc3MgRGF0YWdyYW1zKGFzeW5jaW8uRGF0YWdyYW1Qcm90'
    'b2NvbCk6CiBkZWYgX19pbml0X18oc2VsZik6c2VsZi5xdWV1ZT1hc3luY2lvLlF1ZXVlKDMyKTtzZWxmLnRyYW5zcG9ydD1O'
    'b25lO3NlbGYucGVlcj1Ob25lCiBkZWYgY29ubmVjdGlvbl9tYWRlKHNlbGYsdCk6c2VsZi50cmFuc3BvcnQ9dAogZGVmIGRh'
    'dGFncmFtX3JlY2VpdmVkKHNlbGYsZGF0YSxwZWVyKToKICBpZiBsZW4oZGF0YSk+TUFYX1BBQ0tFVDpyZXR1cm4KICBpZiBz'
    'ZWxmLnBlZXIgaXMgTm9uZTpzZWxmLnBlZXI9cGVlcgogIGlmIHNlbGYucGVlciE9cGVlcjpyZXR1cm4KICB0cnk6c2VsZi5x'
    'dWV1ZS5wdXRfbm93YWl0KGRhdGEpCiAgZXhjZXB0IGFzeW5jaW8uUXVldWVGdWxsOnBhc3MKIGRlZiBlcnJvcl9yZWNlaXZl'
    'ZChzZWxmLGVycm9yKTpwYXNzCgphc3luYyBkZWYgdHJhbnNmZXIocmVhZGVyLHdyaXRlcix1ZHAscmVtb3RlPU5vbmUpOgog'
    'YXN5bmMgZGVmIHRvX3RscygpOgogIHdoaWxlIFRydWU6CiAgIHRyeTpkYXRhPWF3YWl0IGFzeW5jaW8ud2FpdF9mb3IodWRw'
    'LnF1ZXVlLmdldCgpLDEwKQogICBleGNlcHQgYXN5bmNpby5UaW1lb3V0RXJyb3I6ZGF0YT1iJycKICAgd3JpdGVyLndyaXRl'
    'KHN0cnVjdC5wYWNrKCchSCcsbGVuKGRhdGEpKStkYXRhKTthd2FpdCB3cml0ZXIuZHJhaW4oKQogYXN5bmMgZGVmIGZyb21f'
    'dGxzKCk6CiAgd2hpbGUgVHJ1ZToKICAgc2l6ZT1zdHJ1Y3QudW5wYWNrKCchSCcsYXdhaXQgYXN5bmNpby53YWl0X2Zvcihy'
    'ZWFkZXIucmVhZGV4YWN0bHkoMiksMzApKVswXQogICBpZiBzaXplPk1BWF9QQUNLRVQ6cmFpc2UgVmFsdWVFcnJvcignb3Zl'
    'cnNpemVkX2ZyYW1lJykKICAgaWYgbm90IHNpemU6Y29udGludWUKICAgcGFja2V0PWF3YWl0IGFzeW5jaW8ud2FpdF9mb3Io'
    'cmVhZGVyLnJlYWRleGFjdGx5KHNpemUpLDEwKQogICBkZXN0aW5hdGlvbj1yZW1vdGUgb3IgdWRwLnBlZXIKICAgaWYgZGVz'
    'dGluYXRpb24gaXMgbm90IE5vbmU6dWRwLnRyYW5zcG9ydC5zZW5kdG8ocGFja2V0LGRlc3RpbmF0aW9uIGlmIHJlbW90ZSBp'
    'cyBOb25lIGVsc2UgTm9uZSkKIHRhc2tzPVthc3luY2lvLmNyZWF0ZV90YXNrKHRvX3RscygpKSxhc3luY2lvLmNyZWF0ZV90'
    'YXNrKGZyb21fdGxzKCkpXQogdHJ5OgogIGRvbmUsXz1hd2FpdCBhc3luY2lvLndhaXQodGFza3MscmV0dXJuX3doZW49YXN5'
    'bmNpby5GSVJTVF9DT01QTEVURUQpCiAgZm9yIHRhc2sgaW4gZG9uZTp0YXNrLnJlc3VsdCgpCiBmaW5hbGx5OgogIGZvciB0'
    'YXNrIGluIHRhc2tzOnRhc2suY2FuY2VsKCkKICBhd2FpdCBhc3luY2lvLmdhdGhlcigqdGFza3MscmV0dXJuX2V4Y2VwdGlv'
    'bnM9VHJ1ZSkKICB3cml0ZXIuY2xvc2UoKQogIHdpdGggY29udGV4dGxpYi5zdXBwcmVzcyhFeGNlcHRpb24pOmF3YWl0IGFz'
    'eW5jaW8ud2FpdF9mb3Iod3JpdGVyLndhaXRfY2xvc2VkKCksMikKCmFzeW5jIGRlZiBjbGllbnRfYXN5bmMocm9vdCxhZGRy'
    'ZXNzLGlkZW50aXR5LHBvcnQ9MjQ1NzEpOgogY3R4PXNzbC5jcmVhdGVfZGVmYXVsdF9jb250ZXh0KGNhZmlsZT1zdHIocm9v'
    'dC8nY2EucGVtJykpO2N0eC5taW5pbXVtX3ZlcnNpb249c3NsLlRMU1ZlcnNpb24uVExTdjFfMwogY3R4LmxvYWRfY2VydF9j'
    'aGFpbihzdHIocm9vdC8nY2xpZW50LnBlbScpLHN0cihyb290LydjbGllbnQta2V5LnBlbScpKQogbG9vcD1hc3luY2lvLmdl'
    'dF9ydW5uaW5nX2xvb3AoKTt1ZHA9RGF0YWdyYW1zKCkKIHRyYW5zcG9ydCxfPWF3YWl0IGxvb3AuY3JlYXRlX2RhdGFncmFt'
    'X2VuZHBvaW50KGxhbWJkYTp1ZHAsbG9jYWxfYWRkcj0oJzEyNy4wLjAuMScsMjQ1NzMpKQogdHJ5OgogIHdoaWxlIFRydWU6'
    'CiAgIHRyeToKICAgIHJlYWRlcix3cml0ZXI9YXdhaXQgYXN5bmNpby53YWl0X2Zvcihhc3luY2lvLm9wZW5fY29ubmVjdGlv'
    'bihhZGRyZXNzLHBvcnQsc3NsPWN0eCxzZXJ2ZXJfaG9zdG5hbWU9aWRlbnRpdHksc3NsX2hhbmRzaGFrZV90aW1lb3V0PTYp'
    'LDgpCiAgICBhd2FpdCB0cmFuc2ZlcihyZWFkZXIsd3JpdGVyLHVkcCkKICAgZXhjZXB0IChPU0Vycm9yLFRpbWVvdXRFcnJv'
    'cixFT0ZFcnJvcixWYWx1ZUVycm9yLGFzeW5jaW8uSW5jb21wbGV0ZVJlYWRFcnJvcik6CiAgICB3aGlsZSBub3QgdWRwLnF1'
    'ZXVlLmVtcHR5KCk6dWRwLnF1ZXVlLmdldF9ub3dhaXQoKQogICAgYXdhaXQgYXN5bmNpby5zbGVlcCgxKQogZmluYWxseTp0'
    'cmFuc3BvcnQuY2xvc2UoKQoKZGVmIGNsaWVudChyb290LGFkZHJlc3MsaWRlbnRpdHkscG9ydD0yNDU3MSk6YXN5bmNpby5y'
    'dW4oY2xpZW50X2FzeW5jKFBhdGgocm9vdCksYWRkcmVzcyxpZGVudGl0eSxwb3J0KSkKCmFzeW5jIGRlZiBzZXJ2ZXJfYXN5'
    'bmMocm9vdCk6CiBjdHg9c3NsLlNTTENvbnRleHQoc3NsLlBST1RPQ09MX1RMU19TRVJWRVIpO2N0eC5taW5pbXVtX3ZlcnNp'
    'b249c3NsLlRMU1ZlcnNpb24uVExTdjFfMwogY3R4LmxvYWRfY2VydF9jaGFpbihzdHIocm9vdC8nc2VydmVyLnBlbScpLHN0'
    'cihyb290LydzZXJ2ZXIta2V5LnBlbScpKQogY3R4LmxvYWRfdmVyaWZ5X2xvY2F0aW9ucyhzdHIocm9vdC8nY2EucGVtJykp'
    'O2N0eC5sb2FkX3ZlcmlmeV9sb2NhdGlvbnMoc3RyKHJvb3QvJ2RldmljZXMucGVtJykpCiBjdHgudmVyaWZ5X21vZGU9c3Ns'
    'LkNFUlRfUkVRVUlSRUQ7Y3R4LnZlcmlmeV9mbGFnc3w9c3NsLlZFUklGWV9DUkxfQ0hFQ0tfTEVBRgogYWN0aXZlPXt9O3Rv'
    'dGFsPTAKIGFzeW5jIGRlZiBoYW5kbGUocmVhZGVyLHdyaXRlcik6CiAgbm9ubG9jYWwgdG90YWwKICBjZXJ0PXdyaXRlci5n'
    'ZXRfZXh0cmFfaW5mbygnc3NsX29iamVjdCcpLmdldHBlZXJjZXJ0KGJpbmFyeV9mb3JtPVRydWUpCiAga2V5PWhhc2hsaWIu'
    'c2hhMjU2KGNlcnQpLmRpZ2VzdCgpCiAgaWYgdG90YWw+PTY0IG9yIGFjdGl2ZS5nZXQoa2V5LDApPj0yOndyaXRlci5jbG9z'
    'ZSgpO3JldHVybgogIHRvdGFsKz0xO2FjdGl2ZVtrZXldPWFjdGl2ZS5nZXQoa2V5LDApKzE7dHJhbnNwb3J0PU5vbmUKICB0'
    'cnk6CiAgIHVkcD1EYXRhZ3JhbXMoKTt1ZHAucGVlcj0oJzEyNy4wLjAuMScsNDUwMCkKICAgdHJhbnNwb3J0LF89YXdhaXQg'
    'YXN5bmNpby5nZXRfcnVubmluZ19sb29wKCkuY3JlYXRlX2RhdGFncmFtX2VuZHBvaW50KGxhbWJkYTp1ZHAscmVtb3RlX2Fk'
    'ZHI9KCcxMjcuMC4wLjEnLDQ1MDApKQogICBhd2FpdCB0cmFuc2ZlcihyZWFkZXIsd3JpdGVyLHVkcCxyZW1vdGU9KCcxMjcu'
    'MC4wLjEnLDQ1MDApKQogIGV4Y2VwdCAoT1NFcnJvcixUaW1lb3V0RXJyb3IsRU9GRXJyb3IsVmFsdWVFcnJvcixhc3luY2lv'
    'LkluY29tcGxldGVSZWFkRXJyb3IpOnBhc3MKICBmaW5hbGx5OgogICBpZiB0cmFuc3BvcnQ6dHJhbnNwb3J0LmNsb3NlKCkK'
    'ICAgd3JpdGVyLmNsb3NlKCk7dG90YWwtPTE7YWN0aXZlW2tleV0tPTEKICAgaWYgbm90IGFjdGl2ZVtrZXldOmRlbCBhY3Rp'
    'dmVba2V5XQogc2VydmVyPWF3YWl0IGFzeW5jaW8uc3RhcnRfc2VydmVyKGhhbmRsZSwnMC4wLjAuMCcsMjQ1NzEsc3NsPWN0'
    'eCxzc2xfaGFuZHNoYWtlX3RpbWVvdXQ9NixsaW1pdD0xMzEwNzIpCiBhc3luYyB3aXRoIHNlcnZlcjphd2FpdCBzZXJ2ZXIu'
    'c2VydmVfZm9yZXZlcigpCgppZiBfX25hbWVfXz09J19fbWFpbl9fJzphc3luY2lvLnJ1bihzZXJ2ZXJfYXN5bmMoUGF0aCgn'
    'L2V0Yy9ldmdlbml1bS1kaXJlY3QnKSkpCg=='
)

vpn_tunnel=embedded('vpn_tunnel',VPN_TUNNEL_PY_B64)
policy=embedded('network_policy',NETWORK_POLICY_PY_B64)
class ManagerAPI:
 def __getattr__(self,name):return globals()[name]
policy.api=ManagerAPI()
policy.tunnel=vpn_tunnel
vpn_tunnel.policy=policy
vpn_tunnel.support_api=embedded('support_reports',SUPPORT_REPORTS_PY_B64)
vpn_tunnel.rank_api=embedded('path_ranking',PATH_RANKING_PY_B64)
vpn_tunnel.tls_api=embedded('tls_transport',TLS_TRANSPORT_PY_B64)

def load_settings():
 data=json.loads(SETTINGS.read_text())
 for key in ('owner_user','owner_home','xray_uid','xray_gid'):
  if key not in data:fail('Не найдена настройка '+key)
 data.setdefault('direct_apps',str(pathlib.Path(data['owner_home'])/'Vpn/DIRECT apps.txt'))
 return data


def service_active():return run(['systemctl','is-active','--quiet',SERVICE],check=False,capture=True).returncode==0

def wait_service(timeout=12):
 until=time.monotonic()+timeout
 while time.monotonic()<until:
  if service_active():return True
  time.sleep(.2)
 return False

def sync_system_files(*, install_policy=True):
 pathlib.Path('/var/lib/vpn-manager').mkdir(parents=True,exist_ok=True)
 os.chown('/var/lib/vpn-manager',0,0);os.chmod('/var/lib/vpn-manager',0o755)
 for filename,value in [('/usr/local/bin/vpn',WRAPPER_TEXT),('/usr/local/bin/evgenium-network',GUI_WRAPPER_TEXT)]:
  pathlib.Path(filename).write_text(value);os.chmod(filename,0o755)
 admin=pathlib.Path('/usr/local/sbin/vpn-manager-admin')
 temp=admin.with_name(admin.name+'.new');temp.unlink(missing_ok=True)
 temp.symlink_to(CURRENT/'vpnadmin.py');os.replace(temp,admin)
 vpn_tunnel.migrate_unit_modes()
 if install_policy:policy.install()

def ensure_gui_dependencies():
 """Older CLI-only installs never installed the Qt runner."""
 candidates=('/usr/bin/qml6','/usr/bin/qml-qt6','/usr/lib/qt6/bin/qml','/usr/lib64/qt6/bin/qml')
 if any(os.access(p,os.X_OK) for p in candidates):return
 if shutil.which('pacman'):
  with vpn_tunnel.arch_pacman_args(['qt6-declarative']) as args:
   run(args,timeout=300)
 elif shutil.which('dnf'):
  result=run(['rpm','-q','--qf','%{VERSION}-%{RELEASE}.%{ARCH}','qt6-qtdeclarative'],check=False,capture=True)
  if result.returncode:fail('Не найден Qt 6. Установите Fedora KDE или Qt 6, затем повторите установщик с --repair.')
  package='qt6-qtdeclarative-devel-'+result.stdout.strip()
  run(['dnf','install','-y','--no-best','--setopt=install_weak_deps=False',package],timeout=300)
 else:fail('Автоустановка Qt поддерживает Arch и Fedora.')
 if not any(os.access(p,os.X_OK) for p in candidates):fail('Qt QML runner не появился. Повторите установщик с --repair.')

INSTALL_PENDING=pathlib.Path('/var/lib/vpn-manager/install-pending')
INSTALL_COMPLETE=pathlib.Path('/var/lib/vpn-manager/install-complete.json')
ROLLBACK_PENDING=pathlib.Path('/var/lib/vpn-manager/rollback-on-disconnect')

def disconnect_vpn():
 vpn_tunnel.disconnect()
 if ROLLBACK_PENDING.is_file():
  requested=ROLLBACK_PENDING.read_text()
  if PREVIOUS.exists() and str(PREVIOUS.resolve())==requested:
   manager_rollback()
   return
  # A newer update changed the rollback target. Do not select a different release.
  ROLLBACK_PENDING.unlink()
 vpn_tunnel.finish_name_transition()

def finish_installation(settings, *, reconnect=True):
 """Repeatable finalization, including entry from an unmodified 0.2.x updater.

 Refresh entrypoints first: a failed dependency download must not strand users
 with the previous shell wrapper and GUI pointing at a newer backend.
 """
 pending=INSTALL_PENDING.exists()
 INSTALL_PENDING.parent.mkdir(parents=True,exist_ok=True)
 INSTALL_PENDING.write_text(MANAGER_VERSION+'\n');INSTALL_PENDING.chmod(0o600)
 try:
  vpn_tunnel.finish_name_transition()
  live=vpn_tunnel.layout_in_use(vpn_tunnel.LAYOUT)
  if live:sync_system_files(install_policy=False)
  else:sync_system_files()
  if not settings.get('cli_only',False):
   _install_desktop_integration(settings, widget=_widget_package_dir(settings).exists(), force_cache=False)
  if live:
   # The worker may still be running the previous release. Keep its credentials,
   # firewall, policy process and resolver intact, including a retained kill switch.
   has_token=vpn_tunnel.token_status()['has_token']
  else:
   policy.migration(settings)
   vpn_tunnel.ensure_dependencies()
   if not settings.get('cli_only',False):ensure_gui_dependencies()
   core_update(settings)
   was_active=run(['systemctl','is-active','--quiet','vpn-xray.service'],check=False,capture=True).returncode==0
   retire_legacy(settings)
   has_token=vpn_tunnel.token_status()['has_token']
   if has_token:vpn_tunnel.sync_device_name()
   if was_active and has_token and (reconnect or pending):vpn_tunnel.connect(repair=True)
  INSTALL_COMPLETE.write_text(json.dumps({'version':MANAGER_VERSION,'completed':int(time.time())})+'\n')
  INSTALL_COMPLETE.chmod(0o600);INSTALL_PENDING.unlink()
 except Exception:
  warn('Установка не завершена. Токен и настройки сохранены. Повторите vpn update; если CLI не запускается — установщик с --repair из README.')
  raise
 print(('CLI обновлён до ' if settings.get('cli_only',False) else 'CLI и GUI обновлены до ')+MANAGER_VERSION+'.')
 if not has_token:print('Для нового VPN нужен клиентский токен: откройте EvgeniumVPN или выполните vpn token save.')

def retire_legacy(settings):
 """One-time retirement, preserving user lists and a private rollback snapshot."""
 marker=pathlib.Path('/var/lib/vpn-manager/unified-migrated')
 if marker.exists():return
 old_active=run(['systemctl','is-active','--quiet','vpn-xray.service'],check=False,capture=True).returncode==0
 if old_active and not vpn_tunnel.full_guard_active():
  # An active legacy installation must not acquire a direct window during migration.
  vpn_tunnel.write(vpn_tunnel.full_state(),json.dumps({'active':False,'migration_only':True}))
  rules=vpn_tunnel.full_firewall()
  run(['nft','-c','-f','-'],input_text=rules,capture=True)
  vpn_tunnel.persist_guard(rules)
  run(['nft','-f','-'],input_text=rules,capture=True)
  vpn_tunnel.stage('off','Для подключения нужен клиентский токен. Защита сохранена; отключение VPN вернёт обычную сеть.',0,active=False)
 backup=pathlib.Path('/var/lib/vpn-manager/legacy-before-0.4.0.tar.gz')
 paths=[pathlib.Path('/etc/systemd/system/vpn-xray.service'),pathlib.Path('/run/vpn-manager/config.json'),pathlib.Path('/var/lib/vpn-manager/state.json')]
 config_dir=pathlib.Path(settings.get('config_dir','/nonexistent'))
 # Only the configured VPN profile directory is retired; other user directories are untouched.
 if config_dir.is_dir() and config_dir.resolve().is_relative_to(pathlib.Path(settings['owner_home']).resolve()) and config_dir.name=='VPN configs':paths.append(config_dir)
 with tarfile.open(backup,'w:gz') as tar:
  for p in paths:
   if p.exists():tar.add(p,arcname=str(p).lstrip('/'))
 os.chmod(backup,0o600)
 for unit in ('vpn-xray.service','vpn-diagnostic.service','evgenium-ikev2-diagnostic.service','evgenium-ikev2-delivery.service'):
  run(['systemctl','disable','--now',unit],check=False,capture=True)
  pathlib.Path('/etc/systemd/system',unit).unlink(missing_ok=True)
 for p in paths:
  if p.is_dir():shutil.rmtree(p)
  else:p.unlink(missing_ok=True)
 run(['nft','delete','table','inet','vpn_guard'],check=False,capture=True)
 # Remove only exact old mark/table pairs, retaining unrelated routing rules.
 for family in ('-4','-6'):
  for pref,mark,table in [('50','0x45564e01/0xffffffff','51820'),('51','0x45564e02/0xffffffff','51821')]:
   for target in (table,'main'):
    while run(['ip',family,'rule','del','pref',pref,'fwmark',mark,'lookup',target],check=False,capture=True).returncode==0:pass
   run(['ip',family,'route','flush','table',table],check=False,capture=True)
 settings['engine']='token-ipsec';save_settings(settings)
 marker.write_text(MANAGER_VERSION);os.chmod(marker,0o600)
 run(['systemctl','daemon-reload'],capture=True)

def status_data():
 st=vpn_tunnel.status()
 active=bool(st.get('active')) and service_active()
 if st.get('active') and not active:st.update(active=False,message='Обработчик правил остановился. Нажмите «Восстановить».')
 connecting=bool(st.get('running')) and not active and st.get('phase') not in ('failed','off','interrupted')
 return {'connecting':connecting,'active':active,'guard':st['guard'],'manager_version':MANAGER_VERSION,'tunnel':st,'policy':policy.public(),'backend':'Evgenium','active_profile':'Evgenium' if active else None,'billing':st.get('billing') or {}}

def cmd_ui_state(settings):print(json.dumps(status_data(),ensure_ascii=False))

def cmd_ui_action(settings,payload):
 if payload=='-':payload=sys.stdin.read(65537).strip()
 if len(payload)>65536:fail('Слишком большой запрос.')
 try:
  raw=base64.b64decode(payload+'='*(-len(payload)%4),altchars=b'-_',validate=True).decode('utf-8')
  data=json.loads(urllib.parse.unquote(raw) if raw.startswith('%') else raw)
 except Exception:fail('Некорректный запрос.')
 if not isinstance(data,dict):fail('Некорректный запрос.')
 action=data.get('action')
 if action=='token-save':vpn_tunnel.save_token(str(data.get('token','')))
 elif action=='report-preview':print(json.dumps(vpn_tunnel.support_api.prepare(vpn_tunnel,MANAGER_VERSION),ensure_ascii=False))
 elif action=='report-send':print('Отчёт принят: '+vpn_tunnel.support_api.send(vpn_tunnel,data.get('report_id'),data.get('consent')))
 elif action=='device-name':vpn_tunnel.sync_device_name(str(data.get('name','')))
 elif action=='billing-refresh':
  try:print(json.dumps(vpn_tunnel.billing_status(refresh=True),ensure_ascii=False))
  except ValueError as exc:fail(str(exc))
 elif action in ('connect','repair'):vpn_tunnel.connect(repair=action=='repair')
 elif action=='route':
  vpn_tunnel.select_route(str(data.get('value','auto')))
  if vpn_tunnel.status().get('running'):vpn_tunnel.connect(restart=True)
 elif action=='disconnect':disconnect_vpn()
 elif action=='update':
  ch=data.get('channel')
  if ch is not None and ch not in ('stable','experimental','testing'):fail('Неизвестный канал обновлений.')
  manager_update_manifest(settings,resolve_manifest_url(settings,ch),expected_channel=ch)
 elif action in ('add','remove','base','waydroid'):
  if action in ('base','waydroid') and not isinstance(data.get('enabled'),bool):fail('Ожидался переключатель.')
  policy.change(action,str(data.get('category','')),str(data.get('value','')),data.get('enabled'))
 else:fail('Неизвестное действие.')

def operation_requires_lock(args):
 return args.cmd not in (None,'status','version','logs','rules','watch','live-support','internal-live-support','internal-public-port','internal-waydroid-watch','internal-vpn-tunnel','internal-vpn-tunnel-cleanup','internal-tls-client','internal-vpn-pause-main') and not (args.cmd=='ui' and args.ui_cmd in ('state','running')) and not (args.cmd=='billing' and not getattr(args,'refresh',False))

def self_test():
 assert re.fullmatch(r'\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?',MANAGER_VERSION)
 assert policy.config(policy.defaults())['outbounds'][0]['protocol']=='freedom'
 for source in (STANDALONE_GUI_PY_B64,VPN_TUNNEL_PY_B64,NETWORK_POLICY_PY_B64,SUPPORT_REPORTS_PY_B64,PATH_RANKING_PY_B64,TLS_TRANSPORT_PY_B64):compile(base64.b64decode(source),'embedded','exec')
 assert 'VLESS' not in base64.b64decode(STANDALONE_GUI_QML_B64).decode()
 print('EvgeniumVPN token VPN self-test OK')

def terminal_status(st=None,check_ip=False):
 st=st or status_data();t=st['tunnel'];p=st['policy']
 print('EvgeniumVPN '+MANAGER_VERSION)
 print('Состояние: '+('ПОДКЛЮЧЕНО' if st['active'] else 'ЗАБЛОКИРОВАНО' if st['guard'] else 'ВЫКЛЮЧЕНО'))
 print('Маршрут: '+next((x['label'] for x in vpn_tunnel.CANDIDATES if x['id']==st['tunnel'].get('path')), 'автоматический выбор → Эстония'))
 print('Панический поиск: '+('ВКЛЮЧЁН; восстановление без лимита попыток' if t.get('panic') else 'выключен'))
 print('Этап: '+str(t.get('progress',0))+'% — '+t.get('message',''))
 print('Защита при обрыве: '+('включена; разрешённые DIRECT-исключения сохраняются' if st['guard'] else 'выключена, обычная сеть'))
 print('Токен: '+('сохранён ('+str(t.get('token_hint',''))+')' if t.get('has_token') else 'не задан; vpn token save'))
 if st['active'] and t.get('since'):
  seconds=max(0,int(time.time()-t['since']));print(f'Подключено: {seconds//3600} ч {(seconds//60)%60} мин {seconds%60} с')
 if t.get('device_name'):print('Устройство: '+t['device_name']+(' (ожидает отправки на сервер)' if t.get('device_name_pending') else ''))
 b=st.get('billing') or t.get('billing') or {}
 if b.get('available') or b.get('tariff'):
  label=b.get('tariff_label') or b.get('tariff') or '—'
  rem=b.get('remaining_days')
  days_text='∞' if b.get('tariff')=='infinite' or rem is None else f'{rem} дн.'
  print(f'Тариф: {label} (осталось дней: {days_text})')
  if b.get('access_enabled') is False:
   print('Доступ по тарифу: ДОСТУП ОТКЛЮЧЁН администратором')
  elif b.get('vpn_allowed') is False:
   reason='приостановлен из-за неоплаты' if b.get('status')=='suspended_unpaid' else 'приостановлен по календарю' if b.get('status')=='suspended_calendar' else 'приостановлен'
   print(f'Доступ по тарифу: ДОСТУП ОТКЛЮЧЁН ({reason})')
  elif b.get('unpaid_notice'):
   print('Оплата: '+str(b.get('unpaid_text') or 'Текущий месяц не оплачен')+' (VPN работает)')
 print('Режим: '+('только выбранное через VPN; остальное DIRECT' if policy.inclusive(p) else 'весь трафик через VPN с DIRECT-исключениями'))
 print('Исключения: приложения {applications}, сайты/IP {networks}, порты {ports}, DNS {dns}'.format(**{c:len(p[c]) for c in policy.CATEGORIES}))
 print('Базовые исключения: '+str(sum(len(x) for x in policy.BASE.values())-len(p['disabled_base']))+' включено; vpn base list')
 print('Waydroid: '+('напрямую' if p['waydroid_direct'] else 'через VPN'))
 if t.get('error_code'):print('Причина последнего сбоя: '+t['error_code'])
 if check_ip:
  if not st['active']:print('Проверка IP: VPN не подключён.');return
  if policy.inclusive(p):
   address=vpn_tunnel.selected_host_egress()
  else:
   cp=run(['curl','-4','--noproxy','','--socks5-hostname','127.0.0.1:18554','-fsS','--max-time','10','https://api.ipify.org'],check=False,capture=True)
   address=cp.stdout.strip() if cp.returncode==0 else None
  print('Проверенный IP через VPN: '+(address or 'проверка не удалась'))
  if address!='38.180.164.67':raise VPNError('Ожидаемый выход в Эстонии не подтверждён.')


def terminal_wait(timeout=600):
 until=time.monotonic()+timeout;previous=None
 while time.monotonic()<until:
  st=status_data();t=st['tunnel'];step=(t.get('phase'),t.get('message'))
  if step!=previous:print(f"[{t.get('progress',0):3}%] {t.get('message','')}",flush=True);previous=step
  if st['active']:
   terminal_status(st,check_ip=True);return 0
  if t.get('phase') in ('failed','off','interrupted'):
   terminal_status(st);print('Повторить: vpn repair. Вернуть обычную сеть: vpn off. Журнал: vpn logs.');return 1
  time.sleep(.5)
 print('Ожидание завершилось, но служба ещё работает. Проверить: vpn status; остановить: vpn off.');return 1


def terminal_billing(b):
 if not b or (not b.get('available') and not b.get('tariff')):
  if b and b.get('sync_error'):
   print('Биллинг: данные не получены (ошибка синхронизации: '+str(b['sync_error'])+').')
  elif not vpn_tunnel.token_status()['has_token']:
   print('Токен не задан; vpn token save')
  else:
   print('Данные о тарифе ещё не загружены. Выполните: vpn billing --refresh')
  return
 label=b.get('tariff_label') or b.get('tariff') or '—'
 rem=b.get('remaining_days')
 days_text='∞' if b.get('tariff')=='infinite' or rem is None else str(rem)
 print('Тариф: '+str(label))
 print('Осталось дней: '+days_text)
 if b.get('access_enabled') is False:
  print('Доступ: ДОСТУП ОТКЛЮЧЁН администратором')
 elif b.get('vpn_allowed') is False:
  reason='приостановлен из-за неоплаты' if b.get('status')=='suspended_unpaid' else 'приостановлен по календарю' if b.get('status')=='suspended_calendar' else 'приостановлен'
  print('Доступ: ДОСТУП ОТКЛЮЧЁН ('+reason+')')
 else:
  print('Доступ: разрешён')
 if b.get('unpaid_notice'):
  print('Уведомление: '+str(b.get('unpaid_text') or 'Текущий месяц не оплачен'))
 if b.get('paid_until'):print('Оплачено по: '+str(b['paid_until']))
 if b.get('grace_until'):print('Просрочка до: '+str(b['grace_until']))
 if b.get('next_payment_date'):print('Следующая оплата: '+str(b['next_payment_date']))
 cal=b.get('calendar')
 if not isinstance(cal,dict):cal={}
 days=cal.get('days')
 if not isinstance(days,list):days=[]
 raw_year=cal.get('year');raw_month=cal.get('month')
 if raw_year and raw_month and days and not isinstance(raw_year,bool) and not isinstance(raw_month,bool):
  try:
   year=int(raw_year);month=int(raw_month)
  except (TypeError,ValueError):
   year=month=None
  if year is not None and month is not None and 1<=year<=9999 and 1<=month<=12:
   counts={};total=0
   for d in days:
    if not isinstance(d,dict):continue
    total+=1;s=d.get('state','off')
    if not isinstance(s,str):s='off'
    counts[s]=counts.get(s,0)+1
   if total:
    active_days=counts.get('paid',0)+counts.get('infinite',0)
    print(f"Календарь {year:04d}-{month:02d}: всего {total} дн. (оплачено/активно: {active_days}, просрочка: {counts.get('grace',0)}, отключено: {counts.get('off',0)})")
 if b.get('stale') or b.get('sync_error'):
  print('Примечание: показаны сохранённые данные (ошибка обновления: '+str(b.get('sync_error') or 'unavailable')+')')


def terminal_rules():
 p=policy.public()
 print('Режим: '+('только выбранное через VPN, остальное DIRECT' if policy.inclusive(p) else 'всё через VPN, кроме DIRECT-исключений'))
 for cat in policy.CATEGORIES:
  for value in p['include'][cat]:print('  VPN  '+cat+'  '+value)
 for category,label in [('applications','Приложения'),('networks','Сайты и IP'),('ports','Порты'),('dns','DNS')]:
  print(label+':')
  for v in p[category]:print('  DIRECT  '+v)
  if not p[category]:print('  Пользовательских исключений нет')
  for b in p['base'][category]:print('  База '+('ВКЛ' if b['enabled'] else 'ВЫКЛ')+'  '+category+':'+b['id']+' — '+b['label'])
 print('Waydroid: '+('DIRECT' if p['waydroid_direct'] else 'VPN'))


def main(argv=None):
 argv=list(sys.argv[1:] if argv is None else argv)
 # A running worker or an existing systemd unit may invoke its original command
 # during an upgrade. Only the matching installation can service these callbacks.
 callbacks={vpn_tunnel.LEGACY.command_prefix+suffix:'internal-vpn'+suffix for suffix in ('-tunnel','-tunnel-cleanup','-pause-main')}
 legacy_callback=bool(argv and argv[0] in callbacks)
 if legacy_callback:argv[0]=callbacks[argv[0]]
 p=argparse.ArgumentParser(prog='vpn',description='EvgeniumVPN: VPN для всего трафика или только выбранных приложений и адресов')
 p.add_argument('--self-test',action='store_true')
 sub=p.add_subparsers(dest='cmd')
 for name in ('on','repair','toggle'):
  a=sub.add_parser(name,help={'on':'Подключить и показать этапы','repair':'Восстановить соединение','toggle':'Переключить VPN'}[name]);a.add_argument('--no-wait',action='store_true',help='Запустить в фоне')
 for name in ('off','rules','watch','version','internal-sync','internal-after-update','internal-waydroid-watch','internal-vpn-tunnel','internal-vpn-tunnel-cleanup','internal-tls-client','internal-vpn-pause-main','manager-rollback'):sub.add_parser(name)
 upd=sub.add_parser('update',help='Проверить и установить обновление EvgeniumVPN (stable или experimental)')
 upd.add_argument('--channel',choices=['stable','experimental','testing'],default=None,help='Канал обновлений: stable (стабильная) или experimental (экспериментальная)')
 sub.add_parser('internal-live-support',help=argparse.SUPPRESS)
 sub.add_parser('live-support',help='Открыть живую заявку в этом терминале')
 pub=sub.add_parser('internal-public-port',help=argparse.SUPPRESS);pub.add_argument('local',type=int);pub.add_argument('protocol',choices=['tcp','udp','both'])
 pst=sub.add_parser('status',help='Состояние, защита и исключения');pst.add_argument('--json',action='store_true');pst.add_argument('--ip',action='store_true',help='Проверить внешний IP именно через VPN')
 bil=sub.add_parser('billing',help='Тариф, оставшиеся дни и календарь оплаты');bil.add_argument('--refresh',action='store_true',help='Запросить актуальный статус с сервера');bil.add_argument('--json',action='store_true',help='Вывести в формате JSON')
 panic=sub.add_parser('panic',help='Бесконечное восстановление VPN и автозапуск');panic.add_argument('value',choices=['on','off','status'],nargs='?',default='status')
 mode=sub.add_parser('mode',help='all: весь трафик; include: через VPN только выбранное');mode.add_argument('value',choices=['all','include'],nargs='?')
 inc=sub.add_parser('include',help='Отдельный список VPN для режима include')
 inc.add_argument('category',choices=['app','site','port','dns'])
 inc.add_argument('operation',choices=['list','add','remove'])
 inc.add_argument('value',nargs='?')
 route=sub.add_parser('route',help='Выбор туннеля: auto или идентификатор');route.add_argument('value',nargs='?',default='list')
 device=sub.add_parser('device',help='Имя устройства в веб-панели');device.add_argument('operation',choices=['show','name','sync']);device.add_argument('name',nargs='?')
 rep=sub.add_parser('report',help='Просмотреть и добровольно отправить отчёт');rep.add_argument('operation',choices=['preview','send']);rep.add_argument('--consent',action='store_true');rep.add_argument('--id')
 tok=sub.add_parser('token');tok.add_argument('token_cmd',choices=['save'])
 base=sub.add_parser('base',help='Управление базовыми исключениями');base.add_argument('operation',choices=['list','enable','disable']);base.add_argument('category',choices=policy.CATEGORIES,nargs='?');base.add_argument('rule',nargs='?')
 way=sub.add_parser('waydroid');way.add_argument('mode',choices=['status','direct','vpn'])
 sub.add_parser('run-direct',help='Запустить приложение и его дочерние процессы напрямую, включая DNS').add_argument('program',nargs=argparse.REMAINDER)
 sub.add_parser('internal-direct-scope',help=argparse.SUPPRESS)
 ui=sub.add_parser('ui');uis=ui.add_subparsers(dest='ui_cmd');uis.add_parser('state');uis.add_parser('running');uis.add_parser('action').add_argument('payload')
 for name in ('gui','widget'):
  x=sub.add_parser(name);x.add_argument('operation',choices=['install','remove'])
 logs=sub.add_parser('logs');logs.add_argument('-n',type=int,default=100)
 for name in ('app','direct','port','dns'):
  x=sub.add_parser(name);x.add_argument('operation',choices=['list','add','remove']);x.add_argument('value',nargs='?')
 args=p.parse_args(argv)
 if args.self_test:self_test();return 0
 if args.cmd=='run-direct':raise ValueError('Запустите /usr/local/bin/vpn run-direct от обычного пользователя.')
 ensure_root();settings=load_settings();wait=False
 with operation_guard(args,settings):
  cmd=args.cmd
  vpn_tunnel.select_installed_layout()
  if cmd in callbacks.values() and (vpn_tunnel.transition_layouts() or legacy_callback!=(vpn_tunnel.LAYOUT==vpn_tunnel.LEGACY)):return 0
  if cmd in ('on','repair','token') or (cmd=='ui' and args.ui_cmd=='action') or cmd=='toggle':
   if not ROLLBACK_PENDING.exists():vpn_tunnel.finish_name_transition()
  if cmd=='internal-direct-scope':
   owner_uid=pwd.getpwnam(settings['owner_user']).pw_uid
   if os.environ.get('SUDO_UID')!=str(owner_uid):raise ValueError('Прямой запуск доступен владельцу настройки VPN.')
   policy.register_direct_scope(owner_uid)
  elif cmd in ('live-support','internal-live-support'):
   owner_uid,owner_gid=_owner_ids(settings)
   if not owner_uid:raise ValueError('Требуется обычная учётная запись.')
   token=(vpn_tunnel.ROOT/'token').read_text().strip()
   device=(vpn_tunnel.ROOT/'device').read_text().strip()
   owner=pwd.getpwuid(owner_uid)
   os.initgroups(owner.pw_name,owner_gid);os.setgid(owner_gid);os.setuid(owner_uid)
   os.chdir(owner.pw_dir)
   os.environ.clear()
   os.environ.update(HOME=owner.pw_dir,USER=owner.pw_name,LOGNAME=owner.pw_name,SHELL=owner.pw_shell,
                     PATH='/usr/local/bin:/usr/bin:/bin',LANG='C.UTF-8',TERM='xterm-256color')
   runtime=pathlib.Path('/run/user')/str(owner_uid)
   if runtime.is_dir() and runtime.stat().st_uid==owner_uid:
    os.environ['XDG_RUNTIME_DIR']=str(runtime)
    if (runtime/'bus').is_socket():os.environ['DBUS_SESSION_BUS_ADDRESS']='unix:path='+str(runtime/'bus')
   embedded('live_support',LIVE_SUPPORT_PY_B64).interactive(token,device)
  elif cmd=='internal-public-port':
   owner_uid,owner_gid=_owner_ids(settings)
   if not owner_uid:raise ValueError('Требуется обычная учётная запись.')
   token=(vpn_tunnel.ROOT/'token').read_text().strip()
   device=(vpn_tunnel.ROOT/'device').read_text().strip()
   os.setgroups([]);os.setgid(owner_gid);os.setuid(owner_uid)
   embedded('public_port', PUBLIC_PORT_PY_B64).run_owned(token,device,args.local,args.protocol)
  elif cmd=='internal-waydroid-watch':policy.watch_waydroid()
  elif cmd=='internal-vpn-tunnel':vpn_tunnel.worker()
  elif cmd=='internal-vpn-tunnel-cleanup':vpn_tunnel.cleanup()
  elif cmd=='internal-tls-client':
   selected=json.loads((vpn_tunnel.ROOT/'active-path.json').read_text())
   candidate=next(x for x in vpn_tunnel.CANDIDATES if x['id']==selected['id'])
   vpn_tunnel.tls_api.client(vpn_tunnel.ROOT,candidate['address'],candidate['identity'])
  elif cmd=='internal-vpn-pause-main':retire_legacy(settings)
  elif cmd in ('on','repair'):
   if cmd=='repair' or not status_data()['active']:vpn_tunnel.connect(repair=cmd=='repair')
   wait=not args.no_wait
  elif cmd=='off':disconnect_vpn()
  elif cmd=='toggle':
   if vpn_tunnel.status().get('running'):disconnect_vpn()
   else:vpn_tunnel.connect();wait=not args.no_wait
  elif cmd=='panic':
   if args.value!='status':vpn_tunnel.set_panic(args.value=='on')
   print('Панический поиск: '+('ВКЛЮЧЁН' if vpn_tunnel.panic_enabled() else 'выключен'))
  elif cmd=='mode':
   if args.value:policy.change('mode',value=args.value)
   print(policy.load()['mode'])
  elif cmd=='include':
   cat={'app':'applications','site':'networks','port':'ports','dns':'dns'}[args.category]
   if args.operation!='list':
    if args.value is None:raise ValueError('Укажите правило для списка VPN.')
    policy.change('include-'+args.operation,cat,args.value)
   print('\n'.join('VPN  '+v for v in policy.load()['include'][cat]) or 'Список VPN пуст.')
  elif cmd=='route':
   if args.value!='list':
    vpn_tunnel.select_route(args.value)
    if vpn_tunnel.status().get('running'):vpn_tunnel.connect(restart=True)
   routes=vpn_tunnel.route_choices()
   print('Выбран: '+routes['selected']);print('auto  Автоматически · сохранённый порядок')
   for c in routes['choices']:print(c['id']+'  '+c['label'])
  elif cmd=='device':
   if args.operation=='name' and not args.name:raise ValueError('Укажите имя: vpn device name \"Мой ноутбук\"')
   d=vpn_tunnel.device_status() if args.operation=='show' else vpn_tunnel.sync_device_name(args.name if args.operation=='name' else None)
   print('Устройство: '+(d['device_name'] or 'имя ещё не получено с сервера')+(' · ожидает синхронизации' if d['device_name_pending'] else ''))
  elif cmd=='report':
   if args.operation=='preview':print(json.dumps(vpn_tunnel.support_api.prepare(vpn_tunnel,MANAGER_VERSION),ensure_ascii=False,indent=2))
   else:print('Отчёт принят: '+vpn_tunnel.support_api.send(vpn_tunnel,args.id,args.consent))
  elif cmd=='token':
   if sys.stdin.isatty():
    import getpass
    token=getpass.getpass('Токен клиента (ввод скрыт): ')
   else:token=sys.stdin.read(1024).strip()
   vpn_tunnel.save_token(token);print('Токен сохранён. Подключить: vpn on')
  elif cmd in ('status',None):
   st=status_data()
   if cmd and args.json:print(json.dumps(st,ensure_ascii=False))
   else:terminal_status(st,check_ip=bool(cmd and args.ip))
   if cmd is None:print('\nКоманды: vpn on | off | repair | status --ip | billing | watch | rules | update\nНастройки: vpn mode | include | app | direct | port | dns | base | waydroid | token\nПодробно: vpn --help')
  elif cmd=='billing':
   b=vpn_tunnel.billing_status(refresh=args.refresh)
   if args.json:print(json.dumps(b,ensure_ascii=False))
   else:terminal_billing(b)
  elif cmd=='rules':terminal_rules()
  elif cmd=='watch':pass
  elif cmd=='base':
   if args.operation=='list':terminal_rules()
   else:policy.change('base',args.category or '',args.rule or '',args.operation=='enable');terminal_rules()
  elif cmd=='waydroid':
   if args.mode!='status':policy.change('waydroid',state=args.mode=='direct')
   print('Waydroid: '+('напрямую' if policy.load()['waydroid_direct'] else 'через VPN'))
  elif cmd=='ui':
   if args.ui_cmd=='running':cmd_ui_running(settings)
   elif args.ui_cmd=='action':cmd_ui_action(settings,args.payload)
   else:cmd_ui_state(settings)
  elif cmd in ('app','direct','port','dns'):
   cat={'app':'applications','direct':'networks','port':'ports','dns':'dns'}[cmd]
   if args.operation!='list':
    if args.value is None:raise ValueError('Укажите правило для '+cmd+' '+args.operation)
    policy.change(args.operation,cat,args.value)
   values=policy.public()[cat]
   print('\n'.join('DIRECT  '+v for v in values) if values else 'Пользовательских исключений нет. Базовые: vpn base list')
  elif cmd=='update':manager_update_manifest(settings,resolve_manifest_url(settings,args.channel),expected_channel=args.channel)
  elif cmd in ('internal-sync','internal-after-update'):finish_installation(settings)
  elif cmd=='manager-rollback':manager_rollback()
  elif cmd=='gui':(cmd_gui_install if args.operation=='install' else cmd_gui_remove)(settings)
  elif cmd=='widget':(cmd_widget_install if args.operation=='install' else cmd_widget_remove)(settings)
  elif cmd=='logs':print(run(['journalctl','-u',vpn_tunnel.UNIT,'-u',policy.SERVICE,'-n',str(max(1,min(args.n,500))),'--no-pager'],capture=True).stdout)
  elif cmd=='version':print('EvgeniumVPN '+MANAGER_VERSION)
 if wait:return terminal_wait()
 if args.cmd=='watch':
  previous=None
  try:
   while True:
    st=status_data();key=(st['active'],st['guard'],st['tunnel'].get('phase'),st['tunnel'].get('message'),st['policy'])
    if key!=previous:print('\n'+time.strftime('%H:%M:%S'));terminal_status(st);previous=key
    time.sleep(2)
  except KeyboardInterrupt:print('\nНаблюдение остановлено; состояние VPN не изменено.')
 return 0

if __name__=='__main__':
 try:raise SystemExit(main())
 except KeyboardInterrupt:print('\nОжидание прервано. Проверить VPN: vpn status; отключить: vpn off.');raise SystemExit(130)
 except (VPNError,ValueError,RuntimeError,OSError) as exc:
  print('Ошибка:',str(exc),file=sys.stderr);raise SystemExit(1)
