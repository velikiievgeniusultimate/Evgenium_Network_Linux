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

MANAGER_VERSION = "0.7.0"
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
    'dXQiOiBvdXRwdXR9CiAgICAgICAgICAgICAgICBpZiBwYXlsb2FkLmdldCgiYWN0aW9uIikgPT0gInRva2VuLXNhdmUiOgog'
    'ICAgICAgICAgICAgICAgICAgIHJlcGx5WyJzdGF0ZSJdID0gcnVuX3Zwbl9qc29uKFsidWkiLCAic3RhdGUiXSkKICAgICAg'
    'ICAgICAgICAgIHNlbGYuX2pzb24ocmVwbHkpCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgaWYgc2VsZi5w'
    'YXRoID09ICIvYXBpL3RvZ2dsZSI6CiAgICAgICAgICAgICAgICBvdXRwdXQgPSBydW5fdnBuKFsidG9nZ2xlIl0pCiAgICAg'
    'ICAgICAgICAgICBzZWxmLl9qc29uKHsib2siOiBUcnVlLCAib3V0cHV0Ijogb3V0cHV0LCAic3RhdGUiOiBydW5fdnBuX2pz'
    'b24oWyJ1aSIsICJzdGF0ZSJdKX0pCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgc2VsZi5fanNvbih7Im9r'
    'IjogRmFsc2UsICJlcnJvciI6ICJub3QgZm91bmQifSwgNDA0KQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZXhjOgog'
    'ICAgICAgICAgICBzZWxmLl9qc29uKHsib2siOiBGYWxzZSwgImVycm9yIjogc3RyKGV4Yyl9LCA1MDApCgoKZGVmIHN0YXRl'
    'X2xvZ19wYXRoKCkgLT4gcGF0aGxpYi5QYXRoOgogICAgcm9vdCA9IHBhdGhsaWIuUGF0aChvcy5lbnZpcm9uLmdldCgiWERH'
    'X1NUQVRFX0hPTUUiLCBwYXRobGliLlBhdGguaG9tZSgpIC8gIi5sb2NhbCIgLyAic3RhdGUiKSkKICAgIHBhdGggPSByb290'
    'IC8gImV2Z2VuaXVtLW5ldHdvcmsiIC8gImd1aS5sb2ciCiAgICBwYXRoLnBhcmVudC5ta2RpcihwYXJlbnRzPVRydWUsIGV4'
    'aXN0X29rPVRydWUpCiAgICByZXR1cm4gcGF0aAoKCmRlZiBsYXVuY2hfZGV0YWNoZWQoKSAtPiBpbnQ6CiAgICBpZiBub3Qg'
    'UU1MX0ZJTEUuaXNfZmlsZSgpOgogICAgICAgIHByaW50KGYi0J3QtSDQvdCw0LnQtNC10L0g0LjQvdGC0LXRgNGE0LXQudGB'
    'OiB7UU1MX0ZJTEV9IiwgZmlsZT1zeXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCiAgICBpZiBub3QgZmluZF9xbWxfcnVu'
    'dGltZSgpOgogICAgICAgIHByaW50KCLQndC1INC90LDQudC00LXQvSBRdCA2IFFNTCBydW50aW1lIChBcmNoOiBxdDYtZGVj'
    'bGFyYXRpdmU7IEZlZG9yYTogcXQ2LXF0ZGVjbGFyYXRpdmUtZGV2ZWwpLiIsIGZpbGU9c3lzLnN0ZGVycikKICAgICAgICBy'
    'ZXR1cm4gMQogICAgbG9nX3BhdGggPSBzdGF0ZV9sb2dfcGF0aCgpCiAgICB3aXRoIGxvZ19wYXRoLm9wZW4oImFiIiwgYnVm'
    'ZmVyaW5nPTApIGFzIGxvZzoKICAgICAgICBzdWJwcm9jZXNzLlBvcGVuKAogICAgICAgICAgICBbc3lzLmV4ZWN1dGFibGUs'
    'IHN0cihwYXRobGliLlBhdGgoX19maWxlX18pLnJlc29sdmUoKSldLAogICAgICAgICAgICBzdGRpbj1zdWJwcm9jZXNzLkRF'
    'Vk5VTEwsCiAgICAgICAgICAgIHN0ZG91dD1sb2csCiAgICAgICAgICAgIHN0ZGVycj1sb2csCiAgICAgICAgICAgIHN0YXJ0'
    'X25ld19zZXNzaW9uPVRydWUsCiAgICAgICAgICAgIGNsb3NlX2Zkcz1UcnVlLAogICAgICAgICkKICAgIHJldHVybiAwCgoK'
    'ZGVmIHJ1bl9ndWkoKSAtPiBpbnQ6CiAgICBxbWwgPSBmaW5kX3FtbF9ydW50aW1lKCkKICAgIGlmIG5vdCBxbWw6CiAgICAg'
    'ICAgcHJpbnQoItCd0LUg0L3QsNC50LTQtdC9IFF0IDYgUU1MIHJ1bnRpbWUgKEFyY2g6IHF0Ni1kZWNsYXJhdGl2ZTsgRmVk'
    'b3JhOiBxdDYtcXRkZWNsYXJhdGl2ZS1kZXZlbCkuIiwgZmlsZT1zeXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCiAgICBp'
    'ZiBub3QgUU1MX0ZJTEUuaXNfZmlsZSgpOgogICAgICAgIHByaW50KGYi0J3QtSDQvdCw0LnQtNC10L0g0LjQvdGC0LXRgNGE'
    '0LXQudGBOiB7UU1MX0ZJTEV9IiwgZmlsZT1zeXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCgogICAgdG9rZW4gPSBzZWNy'
    'ZXRzLnRva2VuX3VybHNhZmUoMzIpCiAgICBzZXJ2ZXIgPSBBcGlTZXJ2ZXIoKCIxMjcuMC4wLjEiLCAwKSwgSGFuZGxlciwg'
    'dG9rZW4pCiAgICBwb3J0ID0gaW50KHNlcnZlci5zZXJ2ZXJfYWRkcmVzc1sxXSkKICAgIHRocmVhZCA9IHRocmVhZGluZy5U'
    'aHJlYWQodGFyZ2V0PXNlcnZlci5zZXJ2ZV9mb3JldmVyLCBuYW1lPSJldmdlbml1bS1ndWktYXBpIiwgZGFlbW9uPVRydWUp'
    'CiAgICB0aHJlYWQuc3RhcnQoKQoKICAgIGVudiA9IG9zLmVudmlyb24uY29weSgpCiAgICBlbnYuc2V0ZGVmYXVsdCgiUVRf'
    'UVVJQ0tfQ09OVFJPTFNfU1RZTEUiLCAiQmFzaWMiKQogICAgZW52LnNldGRlZmF1bHQoIlFNTF9ESVNBQkxFX0RJU0tfQ0FD'
    'SEUiLCAiMCIpCgogICAgdHJ5OgogICAgICAgIGNwID0gc3VicHJvY2Vzcy5ydW4oCiAgICAgICAgICAgIFtxbWwsIHN0cihR'
    'TUxfRklMRSksICItLSIsIHN0cihwb3J0KSwgdG9rZW5dLAogICAgICAgICAgICBlbnY9ZW52LAogICAgICAgICAgICBjaGVj'
    'az1GYWxzZSwKICAgICAgICApCiAgICAgICAgcmV0dXJuIGludChjcC5yZXR1cm5jb2RlKQogICAgZmluYWxseToKICAgICAg'
    'ICBzZXJ2ZXIucHVibGljX3BvcnQuY2xvc2UoKQogICAgICAgIHNlcnZlci5zaHV0ZG93bigpCiAgICAgICAgc2VydmVyLnNl'
    'cnZlcl9jbG9zZSgpCiAgICAgICAgdGhyZWFkLmpvaW4odGltZW91dD0yKQoKCmRlZiBzZWxmX3Rlc3QoKSAtPiBpbnQ6CiAg'
    'ICBzYW1wbGUgPSB7ImFjdGlvbiI6ICJhcHBfYWRkIiwgInRhcmdldCI6ICIvb3B0L2V4YW1wbGUvYmluL2FwcCJ9CiAgICB0'
    'b2tlbiA9IGVuY29kZV91aV9wYXlsb2FkKHNhbXBsZSkKICAgIGRlY29kZWQgPSB1cmxsaWIucGFyc2UudW5xdW90ZShiYXNl'
    'NjQuYjY0ZGVjb2RlKHRva2VuKS5kZWNvZGUoImFzY2lpIikpCiAgICBhc3NlcnQganNvbi5sb2FkcyhkZWNvZGVkKSA9PSBz'
    'YW1wbGUKICAgIGFzc2VydCBNQVhfQk9EWSA8PSAxMDI0ICogMTAyNAogICAgcW1sID0gSEVSRSAvICJldmdlbml1bV9ndWku'
    'cW1sIgogICAgaWYgcW1sLmV4aXN0cygpOgogICAgICAgIHRleHQgPSBxbWwucmVhZF90ZXh0KGVuY29kaW5nPSJ1dGYtOCIp'
    'CiAgICAgICAgYXNzZXJ0ICJFdmdlbml1bVZQTiIgaW4gdGV4dAogICAgICAgIGFzc2VydCAiL2FwaS9ydW5uaW5nIiBpbiB0'
    'ZXh0CiAgICAgICAgYXNzZXJ0ICIvYXBpL2FjdGlvbiIgaW4gdGV4dAogICAgcHJpbnQoImV2Z2VuaXVtLWd1aSBzZWxmLXRl'
    'c3QgT0siKQogICAgcmV0dXJuIDAKCgpkZWYgbWFpbigpIC0+IGludDoKICAgIGlmICItLXNlbGYtdGVzdCIgaW4gc3lzLmFy'
    'Z3Y6CiAgICAgICAgcmV0dXJuIHNlbGZfdGVzdCgpCiAgICBpZiAiLS1kZXRhY2giIGluIHN5cy5hcmd2OgogICAgICAgIHJl'
    'dHVybiBsYXVuY2hfZGV0YWNoZWQoKQogICAgcmV0dXJuIHJ1bl9ndWkoKQoKCmlmIF9fbmFtZV9fID09ICJfX21haW5fXyI6'
    'CiAgICByYWlzZSBTeXN0ZW1FeGl0KG1haW4oKSkK'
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
    'YWRvbmx5IHByb3BlcnR5IHN0cmluZyBjYXRlZ29yeTogWyIiLCAiYXBwbGljYXRpb25zIiwgIm5ldHdvcmtzIiwgInBvcnRz'
    'IiwgImRucyIsICIiLCAiIl1bcGFnZUluZGV4XQogICAgcHJvcGVydHkgYm9vbCBzaG93QmFzZTogZmFsc2UKCiAgICByZWFk'
    'b25seSBwcm9wZXJ0eSB2YXIgYXJnczogUXQuYXBwbGljYXRpb24uYXJndW1lbnRzCiAgICByZWFkb25seSBwcm9wZXJ0eSBz'
    'dHJpbmcgYXBpVG9rZW46IGFyZ3MubGVuZ3RoID49IDIgPyBTdHJpbmcoYXJnc1thcmdzLmxlbmd0aCAtIDFdKSA6ICIiCiAg'
    'ICByZWFkb25seSBwcm9wZXJ0eSBzdHJpbmcgYXBpUG9ydDogYXJncy5sZW5ndGggPj0gMyA/IFN0cmluZyhhcmdzW2FyZ3Mu'
    'bGVuZ3RoIC0gMl0pIDogIjAiCiAgICByZWFkb25seSBwcm9wZXJ0eSBzdHJpbmcgYXBpQmFzZTogImh0dHA6Ly8xMjcuMC4w'
    'LjE6IiArIGFwaVBvcnQKCiAgICBwcm9wZXJ0eSBib29sIHN0YXRlUGVuZGluZzogZmFsc2UKICAgIHByb3BlcnR5IGJvb2wg'
    'cnVubmluZ1BlbmRpbmc6IGZhbHNlCgogICAgZnVuY3Rpb24gYXBpKG1ldGhvZCwgcGF0aCwgYm9keSwgY2FsbGJhY2ssIG9w'
    'ZXJhdGlvbikgewogICAgICAgIGNvbnN0IHhociA9IG5ldyBYTUxIdHRwUmVxdWVzdCgpCiAgICAgICAgbGV0IGZpbmlzaGVk'
    'ID0gZmFsc2UKICAgICAgICBjb25zdCB0aW1lciA9IHJlcXVlc3RUaW1lci5jcmVhdGVPYmplY3Qocm9vdCkKICAgICAgICBm'
    'dW5jdGlvbiBmaW5pc2goZXJyb3IsIHBheWxvYWQpIHsKICAgICAgICAgICAgaWYgKGZpbmlzaGVkKQogICAgICAgICAgICAg'
    'ICAgcmV0dXJuCiAgICAgICAgICAgIGZpbmlzaGVkID0gdHJ1ZQogICAgICAgICAgICB0aW1lci5zdG9wKCkKICAgICAgICAg'
    'ICAgdGltZXIuZGVzdHJveSgpCiAgICAgICAgICAgIGlmIChwYXRoID09PSAiL2FwaS9zdGF0ZSIpIHJvb3Quc3RhdGVQZW5k'
    'aW5nID0gZmFsc2UKICAgICAgICAgICAgaWYgKHBhdGggPT09ICIvYXBpL3J1bm5pbmciKSByb290LnJ1bm5pbmdQZW5kaW5n'
    'ID0gZmFsc2UKICAgICAgICAgICAgaWYgKG9wZXJhdGlvbikgewogICAgICAgICAgICAgICAgcm9vdC5idXN5ID0gZmFsc2UK'
    'ICAgICAgICAgICAgICAgIHJvb3QuZXJyb3JUZXh0ID0gZXJyb3IgfHwgIiIKICAgICAgICAgICAgfSBlbHNlIHsKICAgICAg'
    'ICAgICAgICAgIHJvb3QucG9sbEVycm9yVGV4dCA9IGVycm9yIHx8ICIiCiAgICAgICAgICAgIH0KICAgICAgICAgICAgaWYg'
    'KCFlcnJvciAmJiBjYWxsYmFjaykgY2FsbGJhY2socGF5bG9hZCkKICAgICAgICB9CiAgICAgICAgdGltZXIuaW50ZXJ2YWwg'
    'PSBvcGVyYXRpb24gPyA3ODAwMDAgOiAxMjAwMAogICAgICAgIHRpbWVyLnRyaWdnZXJlZC5jb25uZWN0KGZ1bmN0aW9uKCkg'
    'ewogICAgICAgICAgICBmaW5pc2gob3BlcmF0aW9uID8gItCe0YLQstC10YIg0L7Qv9C10YDQsNGG0LjQuCDQvdC1INC/0L7Q'
    'u9GD0YfQtdC9LiDQn9GA0L7QstC10YDRjCB2cG4gc3RhdHVzINC/0LXRgNC10LQg0L/QvtCy0YLQvtGA0L3Ri9C8INC/0LXR'
    'gNC10LrQu9GO0YfQtdC90LjQtdC8LiIgOiAi0J7Qv9GA0L7RgSDRgdC+0YHRgtC+0Y/QvdC40Y8g0L3QtSDQt9Cw0LLQtdGA'
    '0YjQuNC70YHRjyIsIG51bGwpCiAgICAgICAgICAgIHhoci5hYm9ydCgpCiAgICAgICAgfSkKICAgICAgICB4aHIub3Blbiht'
    'ZXRob2QsIGFwaUJhc2UgKyBwYXRoLCB0cnVlKQogICAgICAgIHhoci5zZXRSZXF1ZXN0SGVhZGVyKCJYLUV2Z2VuaXVtLVRv'
    'a2VuIiwgYXBpVG9rZW4pCiAgICAgICAgaWYgKGJvZHkgIT09IG51bGwpCiAgICAgICAgICAgIHhoci5zZXRSZXF1ZXN0SGVh'
    'ZGVyKCJDb250ZW50LVR5cGUiLCAiYXBwbGljYXRpb24vanNvbjsgY2hhcnNldD11dGYtOCIpCiAgICAgICAgeGhyLm9ucmVh'
    'ZHlzdGF0ZWNoYW5nZSA9IGZ1bmN0aW9uKCkgewogICAgICAgICAgICBpZiAoeGhyLnJlYWR5U3RhdGUgIT09IFhNTEh0dHBS'
    'ZXF1ZXN0LkRPTkUgfHwgZmluaXNoZWQpCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgbGV0IHBheWxvYWQg'
    'PSBudWxsCiAgICAgICAgICAgIHRyeSB7IHBheWxvYWQgPSBKU09OLnBhcnNlKFN0cmluZyh4aHIucmVzcG9uc2VUZXh0IHx8'
    'ICJ7fSIpKSB9CiAgICAgICAgICAgIGNhdGNoIChlKSB7IGZpbmlzaCgi0J3QtSDRg9C00LDQu9C+0YHRjCDRgNCw0LfQvtCx'
    '0YDQsNGC0Ywg0L7RgtCy0LXRgiDQu9C+0LrQsNC70YzQvdC+0LPQviBBUEkiLCBudWxsKTsgcmV0dXJuIH0KICAgICAgICAg'
    'ICAgaWYgKHhoci5zdGF0dXMgPCAyMDAgfHwgeGhyLnN0YXR1cyA+PSAzMDAgfHwgIXBheWxvYWQub2spIHsKICAgICAgICAg'
    'ICAgICAgIGZpbmlzaChTdHJpbmcocGF5bG9hZC5lcnJvciB8fCAoIkhUVFAgIiArIHhoci5zdGF0dXMpKSwgbnVsbCkKICAg'
    'ICAgICAgICAgICAgIHJldHVybgogICAgICAgICAgICB9CiAgICAgICAgICAgIGZpbmlzaChudWxsLCBwYXlsb2FkKQogICAg'
    'ICAgIH0KICAgICAgICB0aW1lci5zdGFydCgpCiAgICAgICAgeGhyLnNlbmQoYm9keSA9PT0gbnVsbCA/IG51bGwgOiBKU09O'
    'LnN0cmluZ2lmeShib2R5KSkKICAgIH0KCiAgICBDb21wb25lbnQgewogICAgICAgIGlkOiByZXF1ZXN0VGltZXIKICAgICAg'
    'ICBUaW1lciB7IHJlcGVhdDogZmFsc2UgfQogICAgfQoKICAgIGZ1bmN0aW9uIHJlZnJlc2hTdGF0ZSgpIHsKICAgICAgICBp'
    'ZiAoc3RhdGVQZW5kaW5nKSByZXR1cm4KICAgICAgICBzdGF0ZVBlbmRpbmcgPSB0cnVlCiAgICAgICAgYXBpKCJHRVQiLCAi'
    'L2FwaS9zdGF0ZSIsIG51bGwsIGZ1bmN0aW9uKHBheWxvYWQpIHsKICAgICAgICAgICAgcm9vdC5zdGF0ZSA9IHBheWxvYWQu'
    'c3RhdGUgfHwgKHt9KQogICAgICAgIH0pCiAgICB9CgogICAgZnVuY3Rpb24gcmVmcmVzaFJ1bm5pbmcoKSB7CiAgICAgICAg'
    'aWYgKHJ1bm5pbmdQZW5kaW5nKSByZXR1cm4KICAgICAgICBydW5uaW5nUGVuZGluZyA9IHRydWUKICAgICAgICBhcGkoIkdF'
    'VCIsICIvYXBpL3J1bm5pbmciLCBudWxsLCBmdW5jdGlvbihwYXlsb2FkKSB7CiAgICAgICAgICAgIHJvb3QucnVubmluZ0Fw'
    'cHMgPSAocGF5bG9hZC5ydW5uaW5nICYmIHBheWxvYWQucnVubmluZy5hcHBsaWNhdGlvbnMpIHx8IFtdCiAgICAgICAgfSkK'
    'ICAgIH0KCiAgICBmdW5jdGlvbiBhY3Rpb24ocGF5bG9hZCwgb25TdWNjZXNzKSB7CiAgICAgICAgY29uc3QgcG9ydEFjdGlv'
    'biA9IHBheWxvYWQuYWN0aW9uID09PSAicHVibGljLW9wZW4iIHx8IHBheWxvYWQuYWN0aW9uID09PSAicHVibGljLWNsb3Nl'
    'IgogICAgICAgIGlmIChidXN5IHx8IChCb29sZWFuKHN0YXRlLmNvbm5lY3RpbmcpICYmIHBheWxvYWQuYWN0aW9uICE9PSAi'
    'ZGlzY29ubmVjdCIgJiYgIXBvcnRBY3Rpb24pKQogICAgICAgICAgICByZXR1cm4KICAgICAgICBidXN5ID0gdHJ1ZQogICAg'
    'ICAgIGFwaSgiUE9TVCIsICIvYXBpL2FjdGlvbiIsIHBheWxvYWQsIGZ1bmN0aW9uKF9yZXBseSkgewogICAgICAgICAgICBy'
    'b290LmJ1c3kgPSBmYWxzZQogICAgICAgICAgICBpZiAoX3JlcGx5LnN0YXRlKSByb290LnN0YXRlID0gX3JlcGx5LnN0YXRl'
    'CiAgICAgICAgICAgIGlmIChvblN1Y2Nlc3MpIG9uU3VjY2VzcyhfcmVwbHkpCiAgICAgICAgICAgIHJvb3QucmVmcmVzaFN0'
    'YXRlKCkKICAgICAgICAgICAgcm9vdC5yZWZyZXNoUnVubmluZygpCiAgICAgICAgfSwgdHJ1ZSkKICAgIH0KCiAgICBmdW5j'
    'dGlvbiB0b2dnbGVWcG4oKSB7CiAgICAgICAgaWYgKGJ1c3kgfHwgQm9vbGVhbihzdGF0ZS5jb25uZWN0aW5nKSkKICAgICAg'
    'ICAgICAgcmV0dXJuCiAgICAgICAgYnVzeSA9IHRydWUKICAgICAgICBhcGkoIlBPU1QiLCAiL2FwaS90b2dnbGUiLCB7fSwg'
    'ZnVuY3Rpb24ocGF5bG9hZCkgewogICAgICAgICAgICByb290LmJ1c3kgPSBmYWxzZQogICAgICAgICAgICByb290LnN0YXRl'
    'ID0gcGF5bG9hZC5zdGF0ZSB8fCAoe30pCiAgICAgICAgfSwgdHJ1ZSkKICAgIH0KCiAgICBmdW5jdGlvbiBmaWx0ZXJlZFJ1'
    'bm5pbmcoKSB7CiAgICAgICAgY29uc3QgbmVlZGxlID0gYXBwU2VhcmNoLnRleHQudHJpbSgpLnRvTG93ZXJDYXNlKCkKICAg'
    'ICAgICBpZiAoIW5lZWRsZS5sZW5ndGgpCiAgICAgICAgICAgIHJldHVybiBydW5uaW5nQXBwcwogICAgICAgIHJldHVybiBy'
    'dW5uaW5nQXBwcy5maWx0ZXIoZnVuY3Rpb24oYXBwKSB7CiAgICAgICAgICAgIHJldHVybiBTdHJpbmcoYXBwLm5hbWUgfHwg'
    'IiIpLnRvTG93ZXJDYXNlKCkuaW5jbHVkZXMobmVlZGxlKQogICAgICAgICAgICAgICAgfHwgU3RyaW5nKGFwcC5leGUgfHwg'
    'IiIpLnRvTG93ZXJDYXNlKCkuaW5jbHVkZXMobmVlZGxlKQogICAgICAgIH0pCiAgICB9CgogICAgQ29tcG9uZW50Lm9uQ29t'
    'cGxldGVkOiB7CiAgICAgICAgcmVmcmVzaFN0YXRlKCkKICAgICAgICByZWZyZXNoUnVubmluZygpCiAgICB9CgogICAgVGlt'
    'ZXIgewogICAgICAgIGludGVydmFsOiAyNTAwCiAgICAgICAgcmVwZWF0OiB0cnVlCiAgICAgICAgcnVubmluZzogdHJ1ZQog'
    'ICAgICAgIG9uVHJpZ2dlcmVkOiByb290LnJlZnJlc2hTdGF0ZSgpCiAgICB9CgogICAgQy5EaWFsb2cgewogICAgICAgIGlk'
    'OiBzdXBwb3J0RGlhbG9nCiAgICAgICAgdGl0bGU6ICLQntGC0YfRkdGCINC00LvRjyDQv9C+0LTQtNC10YDQttC60LgiCiAg'
    'ICAgICAgbW9kYWw6IHRydWUKICAgICAgICBhbmNob3JzLmNlbnRlckluOiBwYXJlbnQKICAgICAgICB3aWR0aDogTWF0aC5t'
    'aW4ocm9vdC53aWR0aC02MCw3NjApCiAgICAgICAgaGVpZ2h0OiBNYXRoLm1pbihyb290LmhlaWdodC01MCw2MjApCiAgICAg'
    'ICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgc3BhY2luZzog'
    'MTIKICAgICAgICAgICAgQy5MYWJlbCB7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IHRl'
    'eHQ6ICLQktC10YDRgdC40Y8sINGN0YLQsNC/0Ysg0L/QvtC00LrQu9GO0YfQtdC90LjRjywg0L7RiNC40LHQutC4INC4INC3'
    '0LDQvNC10YDRiy4g0JHQtdC3INGC0L7QutC10L3QvtCyLCDQutC70Y7Rh9C10LksINC40YHRgtC+0YDQuNC4INGB0LDQudGC'
    '0L7QsiDQuCDRgdC/0LjRgdC60LAg0L/RgNC40LvQvtC20LXQvdC40LkuINCe0YLQv9GA0LDQstC60LAg0LTQvtCx0YDQvtCy'
    '0L7Qu9GM0L3QsNGPOyDRgdC10YDQstC10YAg0YXRgNCw0L3QuNGCINC+0YLRh9GR0YIg0LTQviA3INC00L3QtdC5LiIgfQog'
    'ICAgICAgICAgICBDLlNjcm9sbFZpZXcgeyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBMYXlvdXQuZmlsbEhlaWdodDogdHJ1'
    'ZQogICAgICAgICAgICAgICAgQy5UZXh0QXJlYSB7IHRleHQ6IHJvb3QucmVwb3J0VGV4dDsgcmVhZE9ubHk6IHRydWU7IHNl'
    'bGVjdEJ5TW91c2U6IHRydWU7IHdyYXBNb2RlOiBUZXh0RWRpdC5XcmFwOyBmb250LmZhbWlseTogIm1vbm9zcGFjZSI7IGZv'
    'bnQucGl4ZWxTaXplOiAxMSB9CiAgICAgICAgICAgIH0KICAgICAgICAgICAgQy5DaGVja0JveCB7IGlkOiByZXBvcnRDb25z'
    'ZW50OyB0ZXh0OiAi0KDQsNC30YDQtdGI0LDRjiDQvtGC0L/RgNCw0LLQuNGC0Ywg0L/QvtC60LDQt9Cw0L3QvdGL0Lkg0L7R'
    'gtGH0ZHRgiDQstC70LDQtNC10LvRjNGG0YMgVlBOIiB9CiAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAg'
    'ICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQntGC0L/RgNCw0LLQuNGC0YwiOyBwcmltYXJ5OiB0cnVlOyBlbmFibGVkQnV0dG9u'
    'OiByZXBvcnRDb25zZW50LmNoZWNrZWQgJiYgIXJvb3QuYnVzeTsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiJy'
    'ZXBvcnQtc2VuZCIscmVwb3J0X2lkOnJvb3QucmVwb3J0SWQsY29uc2VudDp0cnVlfSxmdW5jdGlvbigpe3N1cHBvcnREaWFs'
    'b2cuY2xvc2UoKTtyb290LmVycm9yVGV4dD0i0J7RgtGH0ZHRgiDQvtGC0L/RgNCw0LLQu9C10L0uIElEOiAiK3Jvb3QucmVw'
    'b3J0SWR9KSB9CiAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQl9Cw0LrRgNGL0YLRjCI7IG9uQ2xpY2tl'
    'ZDogc3VwcG9ydERpYWxvZy5jbG9zZSgpIH0KICAgICAgICAgICAgfQogICAgICAgICAgICBDLkxhYmVsIHsgdmlzaWJsZTog'
    'IXJvb3Quc3RhdGUuYWN0aXZlOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyB0ZXh0OiAi'
    '0JXRgdC70Lgg0LfQsNGJ0LjRgtCwINCx0LvQvtC60LjRgNGD0LXRgiDRgdC10YLRjCwg0L7RgtGH0ZHRgiDQvtGB0YLQsNC9'
    '0LXRgtGB0Y8g0LvQvtC60LDQu9GM0L3QviDQtNC+INCy0L7RgdGB0YLQsNC90L7QstC70LXQvdC40Y8g0LjQu9C4INGP0LLQ'
    'vdC+0LPQviDQvtGC0LrQu9GO0YfQtdC90LjRjyBWUE4uIjsgY29sb3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAgICB9CiAg'
    'ICB9CgogICAgQy5EaWFsb2cgewogICAgICAgIGlkOiB1cGRhdGVEaWFsb2cKICAgICAgICB0aXRsZTogItCa0LDQvdCw0Lsg'
    '0L7QsdC90L7QstC70LXQvdC40LkiCiAgICAgICAgbW9kYWw6IHRydWUKICAgICAgICBhbmNob3JzLmNlbnRlckluOiBwYXJl'
    'bnQKICAgICAgICB3aWR0aDogTWF0aC5taW4ocm9vdC53aWR0aCAtIDYwLCA1MjApCiAgICAgICAgQ29sdW1uTGF5b3V0IHsK'
    'ICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgc3BhY2luZzogMTQKICAgICAgICAgICAgQy5M'
    'YWJlbCB7CiAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICB3cmFwTW9kZTog'
    'VGV4dC5XcmFwCiAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC50ZXh0TWFpbgogICAgICAgICAgICAgICAgdGV4dDogItCS'
    '0YvQsdC10YDQuNGC0LUg0LrQsNC90LDQuyDQvtCx0L3QvtCy0LvQtdC90LjQuSBFdmdlbml1bVZQTi4g0KHRgtCw0LHQuNC7'
    '0YzQvdCw0Y8g0LLQtdGA0YHQuNGPINGA0LXQutC+0LzQtdC90LTRg9C10YLRgdGPINC00LvRjyDQv9C+0LLRgdC10LTQvdC1'
    '0LLQvdC+0Lkg0YDQsNCx0L7RgtGLOyDRjdC60YHQv9C10YDQuNC80LXQvdGC0LDQu9GM0L3QsNGPINC/0L7Qu9GD0YfQsNC1'
    '0YIg0L3QvtCy0YvQtSDRhNGD0L3QutGG0LjQuCDRgNCw0L3RjNGI0LUuIgogICAgICAgICAgICB9CiAgICAgICAgICAgIFJv'
    'd0xheW91dCB7CiAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICBzcGFjaW5n'
    'OiAxMAogICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7CiAgICAgICAgICAgICAgICAgICAgbGFiZWw6ICLQodGC0LDQsdC4'
    '0LvRjNC90LDRjyDQstC10YDRgdC40Y8iCiAgICAgICAgICAgICAgICAgICAgcHJpbWFyeTogdHJ1ZQogICAgICAgICAgICAg'
    'ICAgICAgIGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3kKICAgICAgICAgICAgICAgICAgICBvbkNsaWNrZWQ6IHsKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgdXBkYXRlRGlhbG9nLmNsb3NlKCkKICAgICAgICAgICAgICAgICAgICAgICAgcm9vdC51cGRh'
    'dGVTdGF0dXNUZXh0ID0gIiIKICAgICAgICAgICAgICAgICAgICAgICAgcm9vdC5hY3Rpb24oe2FjdGlvbjogInVwZGF0ZSIs'
    'IGNoYW5uZWw6ICJzdGFibGUifSwgZnVuY3Rpb24ocmVwbHkpIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJvb3Qu'
    'dXBkYXRlU3RhdHVzVGV4dCA9IChyZXBseSAmJiByZXBseS5vdXRwdXQgPyBTdHJpbmcocmVwbHkub3V0cHV0KS50cmltKCkg'
    'OiAiIikgfHwgItCe0LHQvdC+0LLQu9C10L3QuNC1INC30LDQstC10YDRiNC10L3QviIKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgfSkKICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICBGbGF0QnV0dG9u'
    'IHsKICAgICAgICAgICAgICAgICAgICBsYWJlbDogItCt0LrRgdC/0LXRgNC40LzQtdC90YLQsNC70YzQvdCw0Y8g0LLQtdGA'
    '0YHQuNGPIgogICAgICAgICAgICAgICAgICAgIGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3kKICAgICAgICAgICAgICAgICAg'
    'ICBvbkNsaWNrZWQ6IHsKICAgICAgICAgICAgICAgICAgICAgICAgdXBkYXRlRGlhbG9nLmNsb3NlKCkKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgcm9vdC51cGRhdGVTdGF0dXNUZXh0ID0gIiIKICAgICAgICAgICAgICAgICAgICAgICAgcm9vdC5hY3Rp'
    'b24oe2FjdGlvbjogInVwZGF0ZSIsIGNoYW5uZWw6ICJleHBlcmltZW50YWwifSwgZnVuY3Rpb24ocmVwbHkpIHsKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIHJvb3QudXBkYXRlU3RhdHVzVGV4dCA9IChyZXBseSAmJiByZXBseS5vdXRwdXQgPyBT'
    'dHJpbmcocmVwbHkub3V0cHV0KS50cmltKCkgOiAiIikgfHwgItCe0LHQvdC+0LLQu9C10L3QuNC1INC30LDQstC10YDRiNC1'
    '0L3QviIKICAgICAgICAgICAgICAgICAgICAgICAgfSkKICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICB9'
    'CiAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsKICAgICAgICAgICAgICAgICAgICBsYWJlbDogItCe0YLQvNC10L3QsCIK'
    'ICAgICAgICAgICAgICAgICAgICBvbkNsaWNrZWQ6IHVwZGF0ZURpYWxvZy5jbG9zZSgpCiAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgIH0KICAgICAgICB9CiAgICB9CgogICAgY29tcG9uZW50IEZsYXRCdXR0b246IFJlY3RhbmdsZSB7CiAgICAg'
    'ICAgaWQ6IGZsYXRCdXR0b24KICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBzdHJpbmcgbGFiZWwKICAgICAgICBwcm9wZXJ0'
    'eSBib29sIHByaW1hcnk6IGZhbHNlCiAgICAgICAgcHJvcGVydHkgYm9vbCBkYW5nZXI6IGZhbHNlCiAgICAgICAgcHJvcGVy'
    'dHkgYm9vbCBlbmFibGVkQnV0dG9uOiB0cnVlCiAgICAgICAgc2lnbmFsIGNsaWNrZWQoKQogICAgICAgIGltcGxpY2l0SGVp'
    'Z2h0OiA0MgogICAgICAgIGltcGxpY2l0V2lkdGg6IE1hdGgubWF4KDkyLCBidXR0b25UZXh0LmltcGxpY2l0V2lkdGggKyAy'
    'OCkKICAgICAgICByYWRpdXM6IDUKICAgICAgICBjb2xvcjogIWVuYWJsZWRCdXR0b24gPyAiIzJjMjQyZiIKICAgICAgICAg'
    'ICAgICA6IGRhbmdlciA/IChidXR0b25Nb3VzZS5jb250YWluc01vdXNlID8gIiM1YjI5MzkiIDogIiMzYTIwMmQiKQogICAg'
    'ICAgICAgICAgIDogcHJpbWFyeSA/IChidXR0b25Nb3VzZS5jb250YWluc01vdXNlID8gIiNmZjdiODkiIDogcm9vdC5hY2Nl'
    'bnQpCiAgICAgICAgICAgICAgOiAoYnV0dG9uTW91c2UuY29udGFpbnNNb3VzZSA/ICIjMzgyNDMyIiA6ICIjMjkyMDJiIikK'
    'ICAgICAgICBib3JkZXIud2lkdGg6IHByaW1hcnkgPyAwIDogMQogICAgICAgIGJvcmRlci5jb2xvcjogZGFuZ2VyID8gIiM4'
    'NzU1NjgiIDogcm9vdC5ib3JkZXIKICAgICAgICBvcGFjaXR5OiBlbmFibGVkQnV0dG9uID8gMSA6IDAuNDUKICAgICAgICBh'
    'Y3RpdmVGb2N1c09uVGFiOiBlbmFibGVkQnV0dG9uCiAgICAgICAgQWNjZXNzaWJsZS5yb2xlOiBBY2Nlc3NpYmxlLkJ1dHRv'
    'bgogICAgICAgIEFjY2Vzc2libGUubmFtZTogbGFiZWwKICAgICAgICBBY2Nlc3NpYmxlLm9uUHJlc3NBY3Rpb246IGlmIChl'
    'bmFibGVkQnV0dG9uKSBjbGlja2VkKCkKICAgICAgICBLZXlzLm9uUmV0dXJuUHJlc3NlZDogaWYgKGVuYWJsZWRCdXR0b24p'
    'IGNsaWNrZWQoKQogICAgICAgIEtleXMub25TcGFjZVByZXNzZWQ6IGlmIChlbmFibGVkQnV0dG9uKSBjbGlja2VkKCkKICAg'
    'ICAgICBSZWN0YW5nbGUgeyBhbmNob3JzLmZpbGw6IHBhcmVudDsgYW5jaG9ycy5tYXJnaW5zOiAtMzsgcmFkaXVzOiA3OyBj'
    'b2xvcjogInRyYW5zcGFyZW50IjsgYm9yZGVyLmNvbG9yOiByb290LmFjY2VudDsgdmlzaWJsZTogZmxhdEJ1dHRvbi5hY3Rp'
    'dmVGb2N1cyB9CgogICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICBpZDogYnV0dG9uVGV4dAogICAgICAgICAgICBhbmNo'
    'b3JzLmNlbnRlckluOiBwYXJlbnQKICAgICAgICAgICAgdGV4dDogZmxhdEJ1dHRvbi5sYWJlbAogICAgICAgICAgICBjb2xv'
    'cjogIWZsYXRCdXR0b24uZW5hYmxlZEJ1dHRvbiA/IHJvb3QudGV4dE11dGVkIDogZmxhdEJ1dHRvbi5wcmltYXJ5ID8gIiMx'
    'ODBkMTMiIDogKGZsYXRCdXR0b24uZGFuZ2VyID8gcm9vdC5iYWQgOiByb290LnRleHRNYWluKQogICAgICAgICAgICBmb250'
    'LnBpeGVsU2l6ZTogMTMKICAgICAgICAgICAgZm9udC53ZWlnaHQ6IEZvbnQuRGVtaUJvbGQKICAgICAgICB9CiAgICAgICAg'
    'TW91c2VBcmVhIHsKICAgICAgICAgICAgaWQ6IGJ1dHRvbk1vdXNlCiAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50'
    'CiAgICAgICAgICAgIGVuYWJsZWQ6IGZsYXRCdXR0b24uZW5hYmxlZEJ1dHRvbgogICAgICAgICAgICBob3ZlckVuYWJsZWQ6'
    'IHRydWUKICAgICAgICAgICAgY3Vyc29yU2hhcGU6IGVuYWJsZWQgPyBRdC5Qb2ludGluZ0hhbmRDdXJzb3IgOiBRdC5BcnJv'
    'd0N1cnNvcgogICAgICAgICAgICBvbkNsaWNrZWQ6IGZsYXRCdXR0b24uY2xpY2tlZCgpCiAgICAgICAgfQogICAgfQoKICAg'
    'IGNvbXBvbmVudCBOYXZCdXR0b246IFJlY3RhbmdsZSB7CiAgICAgICAgaWQ6IG5hdgogICAgICAgIHJlcXVpcmVkIHByb3Bl'
    'cnR5IHN0cmluZyBsYWJlbAogICAgICAgIHJlcXVpcmVkIHByb3BlcnR5IGludCBpbmRleAogICAgICAgIHByb3BlcnR5IHN0'
    'cmluZyBzaG9ydExhYmVsOiAiIgogICAgICAgIHNpZ25hbCBjbGlja2VkKCkKICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0'
    'cnVlCiAgICAgICAgaW1wbGljaXRXaWR0aDogMTg2CiAgICAgICAgaGVpZ2h0OiA0OAogICAgICAgIHJhZGl1czogNAogICAg'
    'ICAgIGNvbG9yOiByb290LnBhZ2VJbmRleCA9PT0gaW5kZXggPyAiIzNhMjAyZCIgOiAobmF2TW91c2UuY29udGFpbnNNb3Vz'
    'ZSA/IHJvb3Quc2lkZWJhckhvdmVyIDogInRyYW5zcGFyZW50IikKCiAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAg'
    'YW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgYW5jaG9ycy5sZWZ0TWFyZ2luOiAxMgogICAgICAgICAgICBhbmNo'
    'b3JzLnJpZ2h0TWFyZ2luOiAxMgogICAgICAgICAgICBzcGFjaW5nOiAxMQogICAgICAgICAgICBSZWN0YW5nbGUgewogICAg'
    'ICAgICAgICAgICAgaW1wbGljaXRXaWR0aDogMjgKICAgICAgICAgICAgICAgIGltcGxpY2l0SGVpZ2h0OiAyOAogICAgICAg'
    'ICAgICAgICAgcmFkaXVzOiAzCiAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC5wYWdlSW5kZXggPT09IG5hdi5pbmRleCA/'
    'IHJvb3QuYWNjZW50IDogIiMzMDIzMzAiCiAgICAgICAgICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAgICAgICAgICBh'
    'bmNob3JzLmNlbnRlckluOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICB0ZXh0OiBuYXYuc2hvcnRMYWJlbAogICAgICAg'
    'ICAgICAgICAgICAgIGNvbG9yOiAid2hpdGUiCiAgICAgICAgICAgICAgICAgICAgZm9udC5waXhlbFNpemU6IDEwCiAgICAg'
    'ICAgICAgICAgICAgICAgZm9udC53ZWlnaHQ6IEZvbnQuQm9sZAogICAgICAgICAgICAgICAgfQogICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAg'
    'ICAgdGV4dDogbmF2LmxhYmVsCiAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC5wYWdlSW5kZXggPT09IG5hdi5pbmRleCA/'
    'ICJ3aGl0ZSIgOiAiI2JhYThhZiIKICAgICAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAxNAogICAgICAgICAgICAgICAg'
    'Zm9udC53ZWlnaHQ6IHJvb3QucGFnZUluZGV4ID09PSBuYXYuaW5kZXggPyBGb250LkRlbWlCb2xkIDogRm9udC5Ob3JtYWwK'
    'ICAgICAgICAgICAgfQogICAgICAgIH0KICAgICAgICBNb3VzZUFyZWEgewogICAgICAgICAgICBpZDogbmF2TW91c2UKICAg'
    'ICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgaG92ZXJFbmFibGVkOiB0cnVlCiAgICAgICAgICAg'
    'IGN1cnNvclNoYXBlOiBRdC5Qb2ludGluZ0hhbmRDdXJzb3IKICAgICAgICAgICAgb25DbGlja2VkOiB7CiAgICAgICAgICAg'
    'ICAgICByb290LnBhZ2VJbmRleCA9IG5hdi5pbmRleAogICAgICAgICAgICAgICAgbmF2LmNsaWNrZWQoKQogICAgICAgICAg'
    'ICB9CiAgICAgICAgfQogICAgfQoKICAgIGNvbXBvbmVudCBSaWJib25Td2l0Y2g6IEMuU3dpdGNoIHsKICAgICAgICBpZDog'
    'Y29udHJvbAogICAgICAgIGluZGljYXRvcjogUmVjdGFuZ2xlIHsKICAgICAgICAgICAgeDogY29udHJvbC5sZWZ0UGFkZGlu'
    'ZzsgeTogKGNvbnRyb2wuaGVpZ2h0IC0gaGVpZ2h0KSAvIDIKICAgICAgICAgICAgaW1wbGljaXRXaWR0aDogNDQ7IGltcGxp'
    'Y2l0SGVpZ2h0OiAyNDsgcmFkaXVzOiAxMgogICAgICAgICAgICBjb2xvcjogY29udHJvbC5jaGVja2VkID8gcm9vdC5hY2Nl'
    'bnQgOiAiIzQ4MzAzYyIKICAgICAgICAgICAgYm9yZGVyLmNvbG9yOiBjb250cm9sLmFjdGl2ZUZvY3VzID8gcm9vdC50ZXh0'
    'TWFpbiA6IHJvb3QuYm9yZGVyCiAgICAgICAgICAgIFJlY3RhbmdsZSB7CiAgICAgICAgICAgICAgICB3aWR0aDogMTg7IGhl'
    'aWdodDogMTg7IHJhZGl1czogOTsgeTogMwogICAgICAgICAgICAgICAgeDogY29udHJvbC5jaGVja2VkID8gcGFyZW50Lndp'
    'ZHRoIC0gd2lkdGggLSAzIDogMwogICAgICAgICAgICAgICAgY29sb3I6IGNvbnRyb2wuY2hlY2tlZCA/ICIjMTgwZDEzIiA6'
    'IHJvb3QudGV4dE1haW4KICAgICAgICAgICAgfQogICAgICAgIH0KICAgICAgICBjb250ZW50SXRlbTogQy5MYWJlbCB7CiAg'
    'ICAgICAgICAgIHRleHQ6IGNvbnRyb2wudGV4dDsgY29sb3I6IHJvb3QudGV4dE1haW4KICAgICAgICAgICAgbGVmdFBhZGRp'
    'bmc6IGNvbnRyb2wuaW5kaWNhdG9yLndpZHRoICsgY29udHJvbC5zcGFjaW5nCiAgICAgICAgICAgIHZlcnRpY2FsQWxpZ25t'
    'ZW50OiBUZXh0LkFsaWduVkNlbnRlcgogICAgICAgIH0KICAgIH0KCiAgICBjb21wb25lbnQgUmliYm9uTWFyazogQ2FudmFz'
    'IHsKICAgICAgICBvblBhaW50OiB7CiAgICAgICAgICAgIGNvbnN0IGN0eCA9IGdldENvbnRleHQoIjJkIikKICAgICAgICAg'
    'ICAgY3R4LnJlc2V0KCk7IGN0eC5zY2FsZSh3aWR0aCAvIDExMCwgaGVpZ2h0IC8gMTIwKQogICAgICAgICAgICBmb3IgKGxl'
    'dCBzaWRlID0gMDsgc2lkZSA8IDI7IHNpZGUrKykgewogICAgICAgICAgICAgICAgY3R4LnNhdmUoKQogICAgICAgICAgICAg'
    'ICAgaWYgKHNpZGUpIHsgY3R4LnRyYW5zbGF0ZSgxMTAsIDApOyBjdHguc2NhbGUoLTEsIDEpIH0KY3R4LmJlZ2luUGF0aCgp'
    'OwpjdHgubW92ZVRvKDEwLCA2KTsKY3R4LmJlemllckN1cnZlVG8oLTQsIDE3LCAxLCAyOSwgMTIsIDM4KTsKY3R4LmJlemll'
    'ckN1cnZlVG8oNCwgNTIsIDEzLCA2MywgMjIsIDcwKTsKY3R4LmJlemllckN1cnZlVG8oMTcsIDgyLCAyOCwgOTgsIDM0LCAx'
    'MTIpOwpjdHguYmV6aWVyQ3VydmVUbygzNywgOTUsIDQ0LCA4MiwgMzcsIDY4KTsKY3R4LmJlemllckN1cnZlVG8oNDgsIDU1'
    'LCA0OSwgNDYsIDQxLCAzNik7CmN0eC5iZXppZXJDdXJ2ZVRvKDU4LCAxMywgNDAsIC00LCAxMCwgNik7CmN0eC5jbG9zZVBh'
    'dGgoKTsKY3R4LmZpbGxTdHlsZSA9ICIjNzAyYTQwIjsgY3R4LmZpbGwoKTsKY3R4LmJlZ2luUGF0aCgpOwpjdHgubW92ZVRv'
    'KDQ0LCA3KTsKY3R4LmJlemllckN1cnZlVG8oMTAsIC00LCAtOCwgMTIsIDgsIDI3KTsKY3R4LmJlemllckN1cnZlVG8oMTUs'
    'IDM0LCAzMiwgMzgsIDQxLCA0Myk7CmN0eC5saW5lVG8oNDYsIDMxKTsKY3R4LmJlemllckN1cnZlVG8oMzMsIDI0LCAxMywg'
    'MjIsIDEyLCAxNSk7CmN0eC5iZXppZXJDdXJ2ZVRvKDE4LCA5LCAzMSwgOCwgNDQsIDcpOwpjdHguY2xvc2VQYXRoKCk7CmN0'
    'eC5maWxsU3R5bGUgPSByb290LmFjY2VudDsgY3R4LmZpbGwoKTsKY3R4LmJlZ2luUGF0aCgpOwpjdHgubW92ZVRvKDUsIDI2'
    'KTsKY3R4LmJlemllckN1cnZlVG8oLTMsIDQ0LCAxMywgNTMsIDM0LCA1OSk7CmN0eC5iZXppZXJDdXJ2ZVRvKDM4LCA2MSwg'
    'NDAsIDY0LCA0MSwgNjcpOwpjdHgubGluZVRvKDQ1LCA1Myk7CmN0eC5iZXppZXJDdXJ2ZVRvKDMxLCA0NCwgMTAsIDQyLCAx'
    'MSwgMzQpOwpjdHguY2xvc2VQYXRoKCk7CmN0eC5maWxsU3R5bGUgPSByb290LmFjY2VudDsgY3R4LmZpbGwoKTsKY3R4LmJl'
    'Z2luUGF0aCgpOwpjdHgubW92ZVRvKDEyLCA1MSk7CmN0eC5iZXppZXJDdXJ2ZVRvKDgsIDY3LCAyMSwgNzcsIDMzLCA4MCk7'
    'CmN0eC5saW5lVG8oMzgsIDkwKTsKY3R4LmxpbmVUbyg0MSwgNzUpOwpjdHguYmV6aWVyQ3VydmVUbygzMCwgNjYsIDE5LCA2'
    'MywgMTgsIDU4KTsKY3R4LmNsb3NlUGF0aCgpOwpjdHguZmlsbFN0eWxlID0gcm9vdC5hY2NlbnQ7IGN0eC5maWxsKCk7CmN0'
    'eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbygyMiwgNzYpOwpjdHguYmV6aWVyQ3VydmVUbygyMCwgODksIDMxLCAxMDEsIDM0'
    'LCAxMTIpOwpjdHgubGluZVRvKDM5LCA5Myk7CmN0eC5iZXppZXJDdXJ2ZVRvKDMxLCA4OCwgMjksIDgzLCAyOSwgODEpOwpj'
    'dHguY2xvc2VQYXRoKCk7CmN0eC5maWxsU3R5bGUgPSByb290LmFjY2VudDsgY3R4LmZpbGwoKTsKY3R4LmJlZ2luUGF0aCgp'
    'OwpjdHgubW92ZVRvKDM5LCA4KTsKY3R4LmJlemllckN1cnZlVG8oMjEsIDMsIDQsIDExLCA4LCAyMCk7CmN0eC5tb3ZlVG8o'
    'NywgMzQpOwpjdHguYmV6aWVyQ3VydmVUbyg3LCA0MywgMjMsIDQ4LCAzNCwgNTIpOwpjdHgubW92ZVRvKDE2LCA2MCk7CmN0'
    'eC5iZXppZXJDdXJ2ZVRvKDE3LCA2NywgMjcsIDcxLCAzMywgNzMpOwpjdHguc3Ryb2tlU3R5bGUgPSAiI2ZmYWNiOCI7IGN0'
    'eC5saW5lV2lkdGggPSAxLjI7IGN0eC5zdHJva2UoKTsKY3R4LnJlc3RvcmUoKQp9Cn0KfQoKICAgIGNvbXBvbmVudCBDYXJk'
    'OiBSZWN0YW5nbGUgewogICAgICAgIHJhZGl1czogNwogICAgICAgIGNvbG9yOiByb290LnN1cmZhY2UKICAgICAgICBib3Jk'
    'ZXIud2lkdGg6IDEKICAgICAgICBib3JkZXIuY29sb3I6IHJvb3QuYm9yZGVyCiAgICB9CgogICAgLy8gTmF0aXZlIHN5c3Rl'
    'bSBvcGVyYXRpb25zIHByZXNlcnZlIHNuYXBwaW5nLCBjb21wb3NpdG9yIHNjYWxpbmcgYW5kIHJlc2l6ZSBsaW1pdHMuCiAg'
    'ICBSZWN0YW5nbGUgewogICAgICAgIGlkOiB0aXRsZUJhcgogICAgICAgIG9iamVjdE5hbWU6ICJ3aW5kb3dUaXRsZUJhciIK'
    'ICAgICAgICBhbmNob3JzIHsgbGVmdDogcGFyZW50LmxlZnQ7IHJpZ2h0OiBwYXJlbnQucmlnaHQ7IHRvcDogcGFyZW50LnRv'
    'cCB9CiAgICAgICAgaGVpZ2h0OiAzOAogICAgICAgIGNvbG9yOiByb290LnNpZGViYXIKICAgICAgICBNb3VzZUFyZWEgewog'
    'ICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgICAgICBhY2NlcHRlZEJ1dHRvbnM6IFF0LkxlZnRCdXR0'
    'b24KICAgICAgICAgICAgb25QcmVzc2VkOiBmdW5jdGlvbihtb3VzZSkgeyByb290LnN0YXJ0U3lzdGVtTW92ZSgpIH0KICAg'
    'ICAgICAgICAgb25Eb3VibGVDbGlja2VkOiBmdW5jdGlvbihtb3VzZSkgeyBtb3VzZS5hY2NlcHRlZCA9IHRydWUgfQogICAg'
    'ICAgIH0KICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAgYW5jaG9ycyB7IGxlZnQ6IHBhcmVudC5sZWZ0OyBsZWZ0TWFy'
    'Z2luOiAxODsgdmVydGljYWxDZW50ZXI6IHBhcmVudC52ZXJ0aWNhbENlbnRlciB9CiAgICAgICAgICAgIHRleHQ6ICJFVkdF'
    'TklVTVZQTiIKICAgICAgICAgICAgY29sb3I6IHJvb3QudGV4dE11dGVkCiAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAx'
    'MAogICAgICAgICAgICBmb250LmxldHRlclNwYWNpbmc6IDEuNgogICAgICAgIH0KICAgICAgICBSb3cgewogICAgICAgICAg'
    'ICBhbmNob3JzIHsgcmlnaHQ6IHBhcmVudC5yaWdodDsgcmlnaHRNYXJnaW46IDc7IHRvcDogcGFyZW50LnRvcDsgYm90dG9t'
    'OiBwYXJlbnQuYm90dG9tIH0KICAgICAgICAgICAgQy5Ub29sQnV0dG9uIHsKICAgICAgICAgICAgICAgIGlkOiBtaW5pbWl6'
    'ZVdpbmRvdwogICAgICAgICAgICAgICAgb2JqZWN0TmFtZTogIm1pbmltaXplV2luZG93IgogICAgICAgICAgICAgICAgd2lk'
    'dGg6IDQ0OyBoZWlnaHQ6IHRpdGxlQmFyLmhlaWdodAogICAgICAgICAgICAgICAgQWNjZXNzaWJsZS5uYW1lOiAi0KHQstC1'
    '0YDQvdGD0YLRjCIKICAgICAgICAgICAgICAgIGhvdmVyRW5hYmxlZDogdHJ1ZQogICAgICAgICAgICAgICAgb25DbGlja2Vk'
    'OiByb290LnNob3dNaW5pbWl6ZWQoKQogICAgICAgICAgICAgICAgYmFja2dyb3VuZDogUmVjdGFuZ2xlIHsgY29sb3I6IG1p'
    'bmltaXplV2luZG93LmhvdmVyZWQgPyByb290LnNpZGViYXJIb3ZlciA6ICJ0cmFuc3BhcmVudCIgfQogICAgICAgICAgICAg'
    'ICAgY29udGVudEl0ZW06IEl0ZW0gewogICAgICAgICAgICAgICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMuY2VudGVySW46'
    'IHBhcmVudDsgd2lkdGg6IDEyOyBoZWlnaHQ6IDE7IGNvbG9yOiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgIH0K'
    'ICAgICAgICAgICAgICAgIEMuVG9vbFRpcC52aXNpYmxlOiBob3ZlcmVkCiAgICAgICAgICAgICAgICBDLlRvb2xUaXAudGV4'
    'dDogItCh0LLQtdGA0L3Rg9GC0YwiCiAgICAgICAgICAgIH0KICAgICAgICAgICAgQy5Ub29sQnV0dG9uIHsKICAgICAgICAg'
    'ICAgICAgIGlkOiBjbG9zZVdpbmRvdwogICAgICAgICAgICAgICAgb2JqZWN0TmFtZTogImNsb3NlV2luZG93IgogICAgICAg'
    'ICAgICAgICAgd2lkdGg6IDQ0OyBoZWlnaHQ6IHRpdGxlQmFyLmhlaWdodAogICAgICAgICAgICAgICAgQWNjZXNzaWJsZS5u'
    'YW1lOiAi0JfQsNC60YDRi9GC0YwiCiAgICAgICAgICAgICAgICBob3ZlckVuYWJsZWQ6IHRydWUKICAgICAgICAgICAgICAg'
    'IG9uQ2xpY2tlZDogcm9vdC5jbG9zZSgpCiAgICAgICAgICAgICAgICBiYWNrZ3JvdW5kOiBSZWN0YW5nbGUgeyBjb2xvcjog'
    'Y2xvc2VXaW5kb3cuaG92ZXJlZCA/IHJvb3QuYWNjZW50U29mdCA6ICJ0cmFuc3BhcmVudCIgfQogICAgICAgICAgICAgICAg'
    'Y29udGVudEl0ZW06IEl0ZW0gewogICAgICAgICAgICAgICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMuY2VudGVySW46IHBh'
    'cmVudDsgd2lkdGg6IDE0OyBoZWlnaHQ6IDE7IHJvdGF0aW9uOiA0NTsgY29sb3I6IGNsb3NlV2luZG93LmhvdmVyZWQgPyBy'
    'b290LmFjY2VudCA6IHJvb3QudGV4dE1haW4gfQogICAgICAgICAgICAgICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMuY2Vu'
    'dGVySW46IHBhcmVudDsgd2lkdGg6IDE0OyBoZWlnaHQ6IDE7IHJvdGF0aW9uOiAtNDU7IGNvbG9yOiBjbG9zZVdpbmRvdy5o'
    'b3ZlcmVkID8gcm9vdC5hY2NlbnQgOiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAg'
    'IEMuVG9vbFRpcC52aXNpYmxlOiBob3ZlcmVkCiAgICAgICAgICAgICAgICBDLlRvb2xUaXAudGV4dDogItCX0LDQutGA0YvR'
    'gtGMIgogICAgICAgICAgICB9CiAgICAgICAgfQogICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMgeyBsZWZ0OiBwYXJlbnQu'
    'bGVmdDsgcmlnaHQ6IHBhcmVudC5yaWdodDsgYm90dG9tOiBwYXJlbnQuYm90dG9tIH0gaGVpZ2h0OiAxOyBjb2xvcjogcm9v'
    'dC5ib3JkZXIgfQogICAgfQoKICAgIC8vIFNlcGFyYXRlIGNvcm5lciB6b25lcyBrZWVwIHJlc2l6aW5nIHVzYWJsZSB3aXRo'
    'b3V0IGNvdmVyaW5nIGNhcHRpb24gYnV0dG9ucy4KICAgIGNvbXBvbmVudCBSZXNpemVab25lOiBNb3VzZUFyZWEgewogICAg'
    'ICAgIHJlcXVpcmVkIHByb3BlcnR5IGludCBlZGdlcwogICAgICAgIHo6IDEwMAogICAgICAgIGFjY2VwdGVkQnV0dG9uczog'
    'UXQuTGVmdEJ1dHRvbgogICAgICAgIG9uUHJlc3NlZDogZnVuY3Rpb24obW91c2UpIHsgcm9vdC5zdGFydFN5c3RlbVJlc2l6'
    'ZShlZGdlcykgfQogICAgfQogICAgUmVzaXplWm9uZSB7IG9iamVjdE5hbWU6ICJyZXNpemVUb3BMZWZ0IjsgYW5jaG9ycyB7'
    'IHRvcDogcGFyZW50LnRvcDsgbGVmdDogcGFyZW50LmxlZnQgfSB3aWR0aDogMTA7IGhlaWdodDogMTA7IGVkZ2VzOiBRdC5U'
    'b3BFZGdlIHwgUXQuTGVmdEVkZ2U7IGN1cnNvclNoYXBlOiBRdC5TaXplRkRpYWdDdXJzb3IgfQogICAgUmVzaXplWm9uZSB7'
    'IG9iamVjdE5hbWU6ICJyZXNpemVUb3BSaWdodCI7IGFuY2hvcnMgeyB0b3A6IHBhcmVudC50b3A7IHJpZ2h0OiBwYXJlbnQu'
    'cmlnaHQgfSB3aWR0aDogMTA7IGhlaWdodDogMTA7IGVkZ2VzOiBRdC5Ub3BFZGdlIHwgUXQuUmlnaHRFZGdlOyBjdXJzb3JT'
    'aGFwZTogUXQuU2l6ZUJEaWFnQ3Vyc29yIH0KICAgIFJlc2l6ZVpvbmUgeyBvYmplY3ROYW1lOiAicmVzaXplQm90dG9tTGVm'
    'dCI7IGFuY2hvcnMgeyBib3R0b206IHBhcmVudC5ib3R0b207IGxlZnQ6IHBhcmVudC5sZWZ0IH0gd2lkdGg6IDEwOyBoZWln'
    'aHQ6IDEwOyBlZGdlczogUXQuQm90dG9tRWRnZSB8IFF0LkxlZnRFZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZUJEaWFnQ3Vy'
    'c29yIH0KICAgIFJlc2l6ZVpvbmUgeyBvYmplY3ROYW1lOiAicmVzaXplQm90dG9tUmlnaHQiOyBhbmNob3JzIHsgYm90dG9t'
    'OiBwYXJlbnQuYm90dG9tOyByaWdodDogcGFyZW50LnJpZ2h0IH0gd2lkdGg6IDEwOyBoZWlnaHQ6IDEwOyBlZGdlczogUXQu'
    'Qm90dG9tRWRnZSB8IFF0LlJpZ2h0RWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNpemVGRGlhZ0N1cnNvciB9CiAgICBSZXNpemVa'
    'b25lIHsgYW5jaG9ycyB7IHRvcDogcGFyZW50LnRvcDsgbGVmdDogcGFyZW50LmxlZnQ7IHJpZ2h0OiBwYXJlbnQucmlnaHQ7'
    'IGxlZnRNYXJnaW46IDEwOyByaWdodE1hcmdpbjogMTAgfSBoZWlnaHQ6IDU7IGVkZ2VzOiBRdC5Ub3BFZGdlOyBjdXJzb3JT'
    'aGFwZTogUXQuU2l6ZVZlckN1cnNvciB9CiAgICBSZXNpemVab25lIHsgYW5jaG9ycyB7IGJvdHRvbTogcGFyZW50LmJvdHRv'
    'bTsgbGVmdDogcGFyZW50LmxlZnQ7IHJpZ2h0OiBwYXJlbnQucmlnaHQ7IGxlZnRNYXJnaW46IDEwOyByaWdodE1hcmdpbjog'
    'MTAgfSBoZWlnaHQ6IDU7IGVkZ2VzOiBRdC5Cb3R0b21FZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZVZlckN1cnNvciB9CiAg'
    'ICBSZXNpemVab25lIHsgYW5jaG9ycyB7IHRvcDogcGFyZW50LnRvcDsgYm90dG9tOiBwYXJlbnQuYm90dG9tOyBsZWZ0OiBw'
    'YXJlbnQubGVmdDsgdG9wTWFyZ2luOiAxMDsgYm90dG9tTWFyZ2luOiAxMCB9IHdpZHRoOiA1OyBlZGdlczogUXQuTGVmdEVk'
    'Z2U7IGN1cnNvclNoYXBlOiBRdC5TaXplSG9yQ3Vyc29yIH0KICAgIFJlc2l6ZVpvbmUgeyBhbmNob3JzIHsgdG9wOiBwYXJl'
    'bnQudG9wOyBib3R0b206IHBhcmVudC5ib3R0b207IHJpZ2h0OiBwYXJlbnQucmlnaHQ7IHRvcE1hcmdpbjogMTA7IGJvdHRv'
    'bU1hcmdpbjogMTAgfSB3aWR0aDogNTsgZWRnZXM6IFF0LlJpZ2h0RWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNpemVIb3JDdXJz'
    'b3IgfQogICAgUmVjdGFuZ2xlIHsgYW5jaG9ycy5maWxsOiBwYXJlbnQ7IGNvbG9yOiAidHJhbnNwYXJlbnQiOyBib3JkZXIu'
    'Y29sb3I6IHJvb3QuYm9yZGVyOyB6OiA5OSB9CgogICAgUm93TGF5b3V0IHsKICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVu'
    'dAogICAgICAgIGFuY2hvcnMudG9wTWFyZ2luOiB0aXRsZUJhci5oZWlnaHQKICAgICAgICBhbmNob3JzLm1hcmdpbnM6IDEK'
    'ICAgICAgICBzcGFjaW5nOiAwCiAgICAgICAgUmVjdGFuZ2xlIHsKICAgICAgICAgICAgTGF5b3V0LnByZWZlcnJlZFdpZHRo'
    'OiAyMjIKICAgICAgICAgICAgTGF5b3V0LmZpbGxIZWlnaHQ6IHRydWUKICAgICAgICAgICAgY29sb3I6IHJvb3Quc2lkZWJh'
    'cgogICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAg'
    'ICAgICAgICAgIGFuY2hvcnMubWFyZ2luczogMTgKICAgICAgICAgICAgICAgIHNwYWNpbmc6IDgKICAgICAgICAgICAgICAg'
    'IFJpYmJvbk1hcmsgeyBMYXlvdXQucHJlZmVycmVkV2lkdGg6IDQyOyBMYXlvdXQucHJlZmVycmVkSGVpZ2h0OiA1MDsgTGF5'
    'b3V0LnRvcE1hcmdpbjogOCB9CiAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogIkVWR0VOSVVNIjsgY29sb3I6IHJv'
    'b3QudGV4dE1haW47IGZvbnQucGl4ZWxTaXplOiAyMTsgZm9udC5ib2xkOiB0cnVlOyBmb250LmxldHRlclNwYWNpbmc6IDEu'
    'NTsgTGF5b3V0LnRvcE1hcmdpbjogOCB9CiAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogIlYgUCBOIjsgY29sb3I6'
    'IHJvb3QudGV4dE11dGVkOyBmb250LnBpeGVsU2l6ZTogMTA7IExheW91dC5ib3R0b21NYXJnaW46IDI4IH0KICAgICAgICAg'
    'ICAgICAgIE5hdkJ1dHRvbiB7IGxhYmVsOiAiVlBOIjsgc2hvcnRMYWJlbDogIlZQTiI7IGluZGV4OiAwIH0KICAgICAgICAg'
    'ICAgICAgIE5hdkJ1dHRvbiB7IGxhYmVsOiAi0J/RgNC40LvQvtC20LXQvdC40Y8iOyBzaG9ydExhYmVsOiAiQVBQIjsgaW5k'
    'ZXg6IDE7IG9uQ2xpY2tlZDogcm9vdC5yZWZyZXNoUnVubmluZygpIH0KICAgICAgICAgICAgICAgIE5hdkJ1dHRvbiB7IGxh'
    'YmVsOiAi0KHQsNC50YLRiyDQuCBJUCI7IHNob3J0TGFiZWw6ICJORVQiOyBpbmRleDogMiB9CiAgICAgICAgICAgICAgICBO'
    'YXZCdXR0b24geyBsYWJlbDogItCf0L7RgNGC0YsiOyBzaG9ydExhYmVsOiAiUFJUIjsgaW5kZXg6IDMgfQogICAgICAgICAg'
    'ICAgICAgTmF2QnV0dG9uIHsgbGFiZWw6ICJETlMiOyBzaG9ydExhYmVsOiAiRE5TIjsgaW5kZXg6IDQgfQogICAgICAgICAg'
    'ICAgICAgTmF2QnV0dG9uIHsgbGFiZWw6ICJXYXlkcm9pZCI7IHNob3J0TGFiZWw6ICJXQVkiOyBpbmRleDogNSB9CiAgICAg'
    'ICAgICAgICAgICBOYXZCdXR0b24geyBsYWJlbDogItCe0YLQutGA0YvRgtGMINC/0L7RgNGCIjsgc2hvcnRMYWJlbDogIldB'
    'TiI7IGluZGV4OiA2IH0KICAgICAgICAgICAgICAgIEl0ZW0geyBMYXlvdXQuZmlsbEhlaWdodDogdHJ1ZSB9CiAgICAgICAg'
    'ICAgICAgICBDLkxhYmVsIHsgdGV4dDogcm9vdC5zdGF0ZS5hY3RpdmUgPyAi4pePINCf0L7QtNC60LvRjtGH0LXQvdC+IiA6'
    'IChyb290LnN0YXRlLmd1YXJkID8gIuKXjyDQl9Cw0YnQuNGC0LAg0LLQutC70Y7Rh9C10L3QsCIgOiAi4peLINCe0YLQutC7'
    '0Y7Rh9C10L3QviIpOyBjb2xvcjogcm9vdC5zdGF0ZS5hY3RpdmUgPyAiI2E2ZDhjMiIgOiAiI2JhYThhZiIgfQogICAgICAg'
    'ICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQktC10YDRgdC40Y8gIiArIChyb290LnN0YXRlLm1hbmFnZXJfdmVyc2lvbiB8'
    'fCAi4oCmIik7IGNvbG9yOiAiI2FkOTI5ZSI7IGZvbnQucGl4ZWxTaXplOiAxMiB9CiAgICAgICAgICAgIH0KICAgICAgICB9'
    'CiAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICBM'
    'YXlvdXQuZmlsbEhlaWdodDogdHJ1ZQogICAgICAgICAgICBMYXlvdXQubWFyZ2luczogMjgKICAgICAgICAgICAgc3BhY2lu'
    'ZzogMTYKICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICJFVkdFTklVTSAgLyAgIiArIChyb290LnBhZ2VJbmRleCA9PT0g'
    'MCA/ICLQn9Ce0JTQmtCb0K7Qp9CV0J3QmNCVIiA6IHJvb3QucGFnZUluZGV4ID09PSA2ID8gItCS0KXQntCU0K/QqdCY0JUg'
    '0J/QntCU0JrQm9Cu0KfQldCd0JjQryIgOiAi0JjQodCa0JvQrtCn0JXQndCY0K8iKTsgY29sb3I6IHJvb3QuYWNjZW50OyBm'
    'b250LnBpeGVsU2l6ZTogMTA7IGZvbnQubGV0dGVyU3BhY2luZzogMS40IH0KICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6'
    'IFsi0JLQsNGIIFZQTiIsICLQmNGB0LrQu9GO0YfQtdC90LjRjyDQv9GA0LjQu9C+0LbQtdC90LjQuSIsICLQodCw0LnRgtGL'
    'INC4IElQIiwgItCY0YHQutC70Y7Rh9C10L3QuNGPINC/0L7RgNGC0L7QsiIsICJETlMiLCAiV2F5ZHJvaWQiLCAi0J7RgtC6'
    '0YDRi9GC0Ywg0L/QvtGA0YIiXVtyb290LnBhZ2VJbmRleF07IGNvbG9yOiByb290LnRleHRNYWluOyBmb250LnBpeGVsU2l6'
    'ZTogMjc7IGZvbnQuYm9sZDogdHJ1ZSB9CiAgICAgICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICAgICAgTGF5b3V0LmZp'
    'bGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgdmlzaWJsZTogQm9vbGVhbihyb290LmVycm9yVGV4dCB8fCByb290LnBv'
    'bGxFcnJvclRleHQpCiAgICAgICAgICAgICAgICB0ZXh0OiByb290LmVycm9yVGV4dCB8fCByb290LnBvbGxFcnJvclRleHQK'
    'ICAgICAgICAgICAgICAgIGNvbG9yOiByb290LmJhZAogICAgICAgICAgICAgICAgd3JhcE1vZGU6IFRleHQuV3JhcAogICAg'
    'ICAgICAgICB9CiAgICAgICAgICAgIEMuQnVzeUluZGljYXRvciB7IHJ1bm5pbmc6IHJvb3QuYnVzeTsgdmlzaWJsZTogcnVu'
    'bmluZzsgTGF5b3V0LnByZWZlcnJlZEhlaWdodDogMjggfQogICAgICAgICAgICBDLlNjcm9sbFZpZXcgewogICAgICAgICAg'
    'ICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxIZWlnaHQ6IHRydWUKICAg'
    'ICAgICAgICAgICAgIGNsaXA6IHRydWUKICAgICAgICAgICAgICAgIGNvbnRlbnRXaWR0aDogYXZhaWxhYmxlV2lkdGgKICAg'
    'ICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgd2lkdGg6IHBhcmVudC53aWR0aAogICAg'
    'ICAgICAgICAgICAgICAgIHNwYWNpbmc6IDE4CiAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgdmlzaWJsZTogcm9vdC5wYWdlSW5kZXggPT09IDAKICAgICAgICAgICAgICAgICAgICAgICAgTGF5'
    'b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxOAogICAgICAgICAgICAgICAg'
    'ICAgICAgICBDYXJkIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6IHJvb3QudG9rZW5TYXZlZAogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgaW1wbGljaXRIZWlnaHQ6IGRldmljZUJvZHkuaW1wbGljaXRIZWlnaHQgKyAzMgogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogZGV2aWNlQm9keQogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50OyBhbmNob3JzLm1hcmdpbnM6IDE2CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVs'
    'IHsgdmlzaWJsZTogIXJvb3QuZGV2aWNlRWRpdGluZzsgdGV4dDogcm9vdC50dW5uZWwuZGV2aWNlX25hbWUgfHwgItCf0L7Q'
    'u9GD0YfQsNGOINC40LzRjyDRg9GB0YLRgNC+0LnRgdGC0LLQsOKApiI7IGZvbnQucGl4ZWxTaXplOiAxODsgZm9udC5ib2xk'
    'OiB0cnVlOyBjb2xvcjogcm9vdC50ZXh0TWFpbjsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgZWxpZGU6IFRleHQuRWxpZGVS'
    'aWdodCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuVGV4dEZpZWxkIHsgaWQ6IGRldmljZU5hbWVJ'
    'bnB1dDsgdmlzaWJsZTogcm9vdC5kZXZpY2VFZGl0aW5nOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBtYXhpbXVtTGVuZ3Ro'
    'OiA2NDsgcGxhY2Vob2xkZXJUZXh0OiAi0JjQvNGPINGD0YHRgtGA0L7QudGB0YLQstCwIjsgc2VsZWN0QnlNb3VzZTogdHJ1'
    'ZSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogcm9vdC5kZXZpY2VF'
    'ZGl0aW5nID8gItCh0L7RhdGA0LDQvdC40YLRjCIgOiAi0JjQt9C80LXQvdC40YLRjCDQuNC80Y8iOyBlbmFibGVkQnV0dG9u'
    'OiAhcm9vdC5idXN5ICYmICFyb290LnN0YXRlLmNvbm5lY3RpbmcgJiYgKCFyb290LmRldmljZUVkaXRpbmcgfHwgZGV2aWNl'
    'TmFtZUlucHV0LnRleHQudHJpbSgpLmxlbmd0aCA+IDApOyBvbkNsaWNrZWQ6IHsKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGlmICghcm9vdC5kZXZpY2VFZGl0aW5nKSB7IGRldmljZU5hbWVJbnB1dC50ZXh0PXJvb3QudHVu'
    'bmVsLmRldmljZV9uYW1lIHx8ICIiOyByb290LmRldmljZUVkaXRpbmc9dHJ1ZTsgZGV2aWNlTmFtZUlucHV0LmZvcmNlQWN0'
    'aXZlRm9jdXMoKSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBlbHNlIHJvb3QuYWN0aW9uKHth'
    'Y3Rpb246ImRldmljZS1uYW1lIixuYW1lOmRldmljZU5hbWVJbnB1dC50ZXh0LnRyaW0oKX0sZnVuY3Rpb24oKXtyb290LmRl'
    'dmljZUVkaXRpbmc9ZmFsc2V9KQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9IH0KICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IHZpc2libGU6IHJvb3QuZGV2aWNlRWRpdGluZzsgbGFiZWw6'
    'ICLQntGC0LzQtdC90LAiOyBvbkNsaWNrZWQ6IHJvb3QuZGV2aWNlRWRpdGluZz1mYWxzZSB9CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiByb290LnR1'
    'bm5lbC5kZXZpY2VfbmFtZV9wZW5kaW5nID8gItCY0LzRjyDRgdC+0YXRgNCw0L3QtdC90L4g0L3QsCDQutC+0LzQv9GM0Y7R'
    'gtC10YDQtSDQuCDQsdGD0LTQtdGCINC+0YLQv9GA0LDQstC70LXQvdC+INC/0YDQuCDQv9C+0LTQutC70Y7Rh9C10L3QuNC4'
    'LiIgOiAi0K3RgtC+INC40LzRjyDQstC40LTQvdC+INCyINCy0LXQsS3Qv9Cw0L3QtdC70Lgg0YHRgNC10LTQuCDQstCw0YjQ'
    'uNGFINC/0L7QtNC60LvRjtGH0LXQvdC40LkuIjsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3Jh'
    'cDsgY29sb3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAg'
    'ICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBDYXJkIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExh'
    'eW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxpY2l0SGVpZ2h0OiBNYXRoLm1h'
    'eCgyNDAsIGNvbm5lY3Rpb25Cb2R5LmltcGxpY2l0SGVpZ2h0ICsgNDgpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBS'
    'ZWN0YW5nbGUgeyBhbmNob3JzLmxlZnQ6IHBhcmVudC5sZWZ0OyBhbmNob3JzLnRvcDogcGFyZW50LnRvcDsgYW5jaG9ycy5s'
    'ZWZ0TWFyZ2luOiAyMDsgd2lkdGg6IDQ0OyBoZWlnaHQ6IDM7IGNvbG9yOiByb290LmFjY2VudCB9CiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICBSaWJib25NYXJrIHsgYW5jaG9ycy5yaWdodDogcGFyZW50LnJpZ2h0OyBhbmNob3JzLnZlcnRpY2Fs'
    'Q2VudGVyOiBwYXJlbnQudmVydGljYWxDZW50ZXI7IGFuY2hvcnMucmlnaHRNYXJnaW46IDIwOyB3aWR0aDogMTA1OyBoZWln'
    'aHQ6IDE1MDsgb3BhY2l0eTogMC44IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IGNvbm5lY3Rpb25Cb2R5CiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLm1hcmdp'
    'bnM6IDI0CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5yaWdodE1hcmdpbjogMTQ1CiAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxh'
    'YmVsIHsgdGV4dDogcm9vdC5zdGF0ZS5hY3RpdmUgPyAi0J/QvtC00LrQu9GO0YfQtdC90L4g0YfQtdGA0LXQtyDQrdGB0YLQ'
    'vtC90LjRjiIgOiAocm9vdC50dW5uZWwucnVubmluZyA/ICLQn9C+0LTQutC70Y7Rh9C10L3QuNC14oCmIiA6ICLQk9C+0YLQ'
    'vtCyINC6INC/0L7QtNC60LvRjtGH0LXQvdC40Y4iKTsgY29sb3I6IHJvb3Quc3RhdGUuYWN0aXZlID8gcm9vdC5nb29kIDog'
    'cm9vdC50ZXh0TWFpbjsgZm9udC5waXhlbFNpemU6IDIzOyBmb250LmJvbGQ6IHRydWU7IExheW91dC5maWxsV2lkdGg6IHRy'
    'dWU7IHdyYXBNb2RlOiBUZXh0LldyYXAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0'
    'OiByb290LnR1bm5lbC5tZXNzYWdlIHx8ICLQktCy0LXQtNC40YLQtSDRgtC+0LrQtdC9INC60LvQuNC10L3RgtCwIjsgTGF5'
    'b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsgY29sb3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICBDLlByb2dyZXNzQmFyIHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgdmlzaWJs'
    'ZTogQm9vbGVhbihyb290LnR1bm5lbC5ydW5uaW5nKSAmJiAhcm9vdC5zdGF0ZS5hY3RpdmU7IGZyb206IDA7IHRvOiAxMDA7'
    'IHZhbHVlOiBOdW1iZXIocm9vdC50dW5uZWwucHJvZ3Jlc3MgfHwgMCkgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24gewogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IGNvbm5lY3Rpb25CdXR0b24KICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIHJlYWRvbmx5IHByb3BlcnR5IGJvb2wgY2FuRGlzY29ubmVjdDogQm9vbGVhbihyb290'
    'LnR1bm5lbC5ydW5uaW5nIHx8IHJvb3Quc3RhdGUuZ3VhcmQpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBsYWJlbDogY2FuRGlzY29ubmVjdCA/ICLQntGC0LrQu9GO0YfQuNGC0YwiIDogItCf0L7QtNC60LvRjtGH0LjRgtGM'
    'IgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcHJpbWFyeTogdHJ1ZQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeSAmJiAocm9vdC50b2tlblNhdmVkIHx8'
    'IGNhbkRpc2Nvbm5lY3QpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBvbkNsaWNrZWQ6IHJvb3Qu'
    'YWN0aW9uKHthY3Rpb246IGNhbkRpc2Nvbm5lY3QgPyAiZGlzY29ubmVjdCIgOiAiY29ubmVjdCJ9KQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24g'
    'eyBsYWJlbDogItCS0L7RgdGB0YLQsNC90L7QstC40YLRjCI7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3kgJiYgIXJvb3Qu'
    'c3RhdGUuY29ubmVjdGluZyAmJiByb290LnRva2VuU2F2ZWQ7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogInJl'
    'cGFpciJ9KSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIEMuTGFiZWwgeyB0ZXh0OiAi0JLQtdGB0Ywg0YLRgNCw0YTQuNC6INC40LTRkdGCINGH0LXRgNC10LcgVlBOLCDQutGA'
    '0L7QvNC1INCy0LrQu9GO0YfRkdC90L3Ri9GFINC40YHQutC70Y7Rh9C10L3QuNC5LiDQn9GA0Lgg0L7QsdGA0YvQstC1INC3'
    '0LDRidC40YnRkdC90L3Ri9C1INC/0L7QtNC60LvRjtGH0LXQvdC40Y8g0LHQu9C+0LrQuNGA0YPRjtGC0YHRjy4iOyBMYXlv'
    'dXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'IENhcmQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgaW1wbGljaXRIZWlnaHQ6IHRva2VuQm9keS5pbXBsaWNpdEhlaWdodCArIDQwCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlkOiB0b2tl'
    'bkJvZHkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIGFuY2hvcnMubWFyZ2luczogMjAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBz'
    'cGFjaW5nOiAxMgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAi0KLQvtC60LXQvSDQ'
    'utC70LjQtdC90YLQsCI7IGZvbnQucGl4ZWxTaXplOiAxNzsgZm9udC5ib2xkOiB0cnVlOyBjb2xvcjogcm9vdC50ZXh0TWFp'
    'biB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHZpc2libGU6IHJvb3QudG9rZW5Mb2NrZWQ7'
    'IHRleHQ6IHJvb3QudHVubmVsLnRva2VuX2hpbnQgfHwgItCi0L7QutC10L0g0YHQvtGF0YDQsNC90ZHQvSI7IGNvbG9yOiBy'
    'b290LnRleHRNdXRlZCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICBDLlRleHRGaWVsZCB7IGlkOiB0b2tlbklucHV0OyB2aXNpYmxlOiAhcm9vdC50b2tlbkxvY2tlZDsgTGF5'
    'b3V0LmZpbGxXaWR0aDogdHJ1ZTsgcGxhY2Vob2xkZXJUZXh0OiAiRVZOMS3igKYiOyBlY2hvTW9kZTogVGV4dElucHV0LlBh'
    'c3N3b3JkOyBzZWxlY3RCeU1vdXNlOiB0cnVlOyBlbmFibGVkOiAhcm9vdC5idXN5ICYmICFyb290LnR1bm5lbC5ydW5uaW5n'
    'IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiByb290LnRva2VuTG9j'
    'a2VkID8gItCY0LfQvNC10L3QuNGC0YwiIDogItCf0L7QtNGC0LLQtdGA0LTQuNGC0YwiOyBlbmFibGVkQnV0dG9uOiAhcm9v'
    'dC5idXN5ICYmICFyb290LnR1bm5lbC5ydW5uaW5nICYmIChyb290LnRva2VuTG9ja2VkIHx8IC9eRVZOMS1bQS1aYS16MC05'
    'Xy1dezQzfSQvLnRlc3QodG9rZW5JbnB1dC50ZXh0LnRyaW0oKSkpOyBvbkNsaWNrZWQ6IHsKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIGlmIChyb290LnRva2VuTG9ja2VkKSByb290LnRva2VuRWRpdGluZyA9IHRydWUKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVsc2Ugcm9vdC5hY3Rpb24oe2FjdGlvbjogInRva2VuLXNh'
    'dmUiLCB0b2tlbjogdG9rZW5JbnB1dC50ZXh0LnRyaW0oKX0sIGZ1bmN0aW9uKCkgeyB0b2tlbklucHV0LmNsZWFyKCk7IHJv'
    'b3QudG9rZW5FZGl0aW5nID0gZmFsc2UgfSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfSB9CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyB2aXNpYmxlOiByb290LnRva2VuRWRpdGluZzsg'
    'bGFiZWw6ICLQntGC0LzQtdC90LAiOyBvbkNsaWNrZWQ6IHsgdG9rZW5JbnB1dC5jbGVhcigpOyByb290LnRva2VuRWRpdGlu'
    'ZyA9IGZhbHNlIH0gfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICBDLkxhYmVsIHsgdGV4dDogItCe0LTQuNC9INGC0L7QutC10L0g0L3QsCDRh9C10LvQvtCy0LXQutCwIOKAlCDQ'
    'tNC70Y8g0LLRgdC10YUg0LXQs9C+INGD0YHRgtGA0L7QudGB0YLQsi4iOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgIENhcmQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgaW1wbGljaXRIZWlnaHQ6IHJvdXRlQm9keS5pbXBsaWNpdEhlaWdodCArIDQwCiAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlkOiBy'
    'b3V0ZUJvZHkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMubWFyZ2luczogMjAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBzcGFjaW5nOiAxMgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAi0JzQsNGA0YjR'
    'gNGD0YIiOyBmb250LnBpeGVsU2l6ZTogMTc7IGZvbnQuYm9sZDogdHJ1ZTsgY29sb3I6IHJvb3QudGV4dE1haW4gfQogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuQ29tYm9Cb3ggewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBpZDogcm91dGVQaWNrZXIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0'
    'aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBlbmFibGVkOiAhcm9vdC5idXN5ICYmICFyb290'
    'LnN0YXRlLmNvbm5lY3RpbmcKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcHJvcGVydHkgdmFyIGNob2lj'
    'ZXM6IFt7aWQ6ImF1dG8iLGxhYmVsOiLQkNCy0YLQvtC80LDRgtC40YfQtdGB0LrQuCJ9XS5jb25jYXQoKHJvb3QudHVubmVs'
    'LnJvdXRlcyB8fCB7fSkuY2hvaWNlcyB8fCBbXSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbW9kZWw6'
    'IGNob2ljZXMKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dFJvbGU6ICJsYWJlbCIKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgY3VycmVudEluZGV4OiB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICB2YXIgc2VsZWN0ZWQgPSAocm9vdC50dW5uZWwucm91dGVzIHx8IHt9KS5zZWxlY3RlZCB8fCAiYXV0byIK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZvciAobGV0IGk9MDtpPGNob2ljZXMubGVuZ3RoO2kr'
    'KykgaWYgKGNob2ljZXNbaV0uaWQgPT09IHNlbGVjdGVkKSByZXR1cm4gaQogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgcmV0dXJuIDAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBvbkFjdGl2YXRlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjoicm91dGUiLHZhbHVlOmNo'
    'b2ljZXNbY3VycmVudEluZGV4XS5pZH0pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAi0JDQstGC0L7QvNCw0YLQuNGH0LXRgdC60Lg6INC+0LTQuNC9'
    'INC30LDQvNC10YAsINC30LDRgtC10Lwg0L/QvtC00LrQu9GO0YfQtdC90LjQtSDQv9C+INGB0L7RhdGA0LDQvdGR0L3QvdC+'
    '0LzRgyDQv9C+0YDRj9C00LrRgy4g0JrQsNC20LTRi9C5INC90L7QstGL0Lkg0LfQsNC/0YPRgdC6IOKAlCDRgSDQv9C10YDQ'
    'stC+0LPQviDQvNC10YHRgtCwLiDCq9CS0L7RgdGB0YLQsNC90L7QstC40YLRjMK7INC/0L7QstGC0L7RgNGP0LXRgiDQt9Cw'
    '0LzQtdGALiI7IHdyYXBNb2RlOiBUZXh0LldyYXA7IExheW91dC5maWxsV2lkdGg6IHRydWU7IGNvbG9yOiByb290LnRleHRN'
    'dXRlZCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgUmVwZWF0ZXIgewogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICBtb2RlbDogKHJvb3QudHVubmVsLnJvdXRlcyB8fCB7fSkub3JkZXIgfHwgW10KICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgZGVsZWdhdGU6IEMuTGFiZWwgewogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgcmVxdWlyZWQgcHJvcGVydHkgc3RyaW5nIG1vZGVsRGF0YQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgcmVxdWlyZWQgcHJvcGVydHkgaW50IGluZGV4CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICB0ZXh0OiB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdmFyIGNob2lj'
    'ZXMgPSAocm9vdC50dW5uZWwucm91dGVzIHx8IHt9KS5jaG9pY2VzIHx8IFtdCiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgdmFyIGxhYmVsID0gbW9kZWxEYXRhCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgZm9yIChsZXQgaT0wO2k8Y2hvaWNlcy5sZW5ndGg7aSsrKSBpZiAoY2hvaWNlc1tpXS5pZCA9PT0gbW9k'
    'ZWxEYXRhKSBsYWJlbD1jaG9pY2VzW2ldLmxhYmVsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgcmV0dXJuIChpbmRleCsxKSsiLiAiK2xhYmVsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4dC5XcmFwCiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC50ZXh0TXV0ZWQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQ'
    'ntGC0LrRgNGL0YLRjCDQttC40LLRg9GOINC30LDRj9Cy0LrRgyI7IGVuYWJsZWRCdXR0b246IHJvb3QudG9rZW5TYXZlZCAm'
    'JiAhcm9vdC5idXN5OyBvbkNsaWNrZWQ6IHJvb3QuYWN0aW9uKHthY3Rpb246ImxpdmUtc3VwcG9ydCJ9KSB9CiAgICAgICAg'
    'ICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCe0YLRh9GR0YIg0LTQu9GPINC/0L7QtNC00LXRgNC20LrQ'
    'uCI7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3kgJiYgIXJvb3Quc3RhdGUuY29ubmVjdGluZzsgb25DbGlja2VkOiByb290'
    'LmFjdGlvbih7YWN0aW9uOiJyZXBvcnQtcHJldmlldyJ9LGZ1bmN0aW9uKHJlcGx5KXsKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIHZhciByZXBvcnQ9SlNPTi5wYXJzZShyZXBseS5vdXRwdXQpO3Jvb3QucmVwb3J0SWQ9cmVwb3J0LnJlcG9ydF9p'
    'ZDtyb290LnJlcG9ydFRleHQ9SlNPTi5zdHJpbmdpZnkocmVwb3J0LG51bGwsMik7cmVwb3J0Q29uc2VudC5jaGVja2VkPWZh'
    'bHNlO3N1cHBvcnREaWFsb2cub3BlbigpCiAgICAgICAgICAgICAgICAgICAgICAgIH0pIH0KICAgICAgICAgICAgICAgICAg'
    'ICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0J/RgNC+0LLQtdGA0LjRgtGMINC+0LHQvdC+0LLQu9C10L3QuNGPIjsgZW5h'
    'YmxlZEJ1dHRvbjogIXJvb3QuYnVzeTsgb25DbGlja2VkOiB7IHJvb3QuZXJyb3JUZXh0ID0gIiI7IHVwZGF0ZURpYWxvZy5v'
    'cGVuKCkgfSB9CiAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'TGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogQm9vbGVhbihyb290'
    'LnVwZGF0ZVN0YXR1c1RleHQpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICB0ZXh0OiByb290LnVwZGF0ZVN0YXR1c1Rl'
    'eHQKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGNvbG9yOiByb290Lmdvb2QKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIHdyYXBNb2RlOiBUZXh0LldyYXAKICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgIH0K'
    'ICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiByb290'
    'LnBhZ2VJbmRleCA+PSAxICYmIHJvb3QucGFnZUluZGV4IDw9IDQKICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZp'
    'bGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxNgogICAgICAgICAgICAgICAgICAgICAg'
    'ICBDLkxhYmVsIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIHdyYXBNb2RlOiBUZXh0LldyYXAKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGNvbG9y'
    'OiByb290LnRleHRNdXRlZAogICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDogcm9vdC5wYWdlSW5kZXggPT09IDEg'
    'PyAi0JLRi9Cx0YDQsNC90L3Ri9C1INC/0YDQuNC70L7QttC10L3QuNGPINC/0L7QtNC60LvRjtGH0LDRjtGC0YHRjyDQvdCw'
    '0L/RgNGP0LzRg9GOLiDQntGB0YLQsNC70YzQvdGL0LUg0LjRgdC/0L7Qu9GM0LfRg9GO0YIgVlBOLiIgOiByb290LnBhZ2VJ'
    'bmRleCA9PT0gMiA/ICLQlNC+0LHQsNCy0YzRgtC1INC00L7QvNC10L0sINCw0LTRgNC10YEg0LjQu9C4INC/0L7QtNGB0LXR'
    'gtGMLiDQlNC+0LzQtdC90Ysg0LLQutC70Y7Rh9Cw0Y7RgiDQv9C+0LTQtNC+0LzQtdC90Ys7INC30L3QsNC6ID0g0LfQsNC0'
    '0LDRkdGCINGC0L7Rh9C90L7QtSDRgdC+0LLQv9Cw0LTQtdC90LjQtS4g0J/RgNC4INC+0LHRidC10LwgSVAg0LvRg9GH0YjQ'
    'tSDRg9C60LDQt9GL0LLQsNGC0Ywg0LTQvtC80LXQvS4iIDogcm9vdC5wYWdlSW5kZXggPT09IDMgPyAi0JjRgdGF0L7QtNGP'
    '0YnQuNC1IOKAlCDQv9C+0LTQutC70Y7Rh9C10L3QuNGPINC6INGD0LrQsNC30LDQvdC90L7QvNGDINC/0L7RgNGC0YMuINCS'
    '0YXQvtC00Y/RidC40LUg4oCUINC/0YDRj9C80YvQtSDQvtGC0LLQtdGC0Ysg0LLQsNGI0LXQs9C+INGB0LXRgNCy0LXRgNCw'
    'LiDQntCx0LAg4oCUINC+0LHQsCDQvdCw0L/RgNCw0LLQu9C10L3QuNGPLiIgOiAi0J7QsdGL0YfQvdGL0LkgRE5TINC+0YHR'
    'gtCw0ZHRgtGB0Y8g0LIgVlBOLiDQlNC+0LHQsNCy0LvQtdC90L3Ri9C1INC30LTQtdGB0YwgRE5TLdGB0LXRgNCy0LXRgNGL'
    'INC/0L7Qu9GD0YfQsNGO0YIg0LfQsNC/0YDQvtGB0Ysg0L3QsNC/0YDRj9C80YPRjiDQuCDQvNC+0LPRg9GCINCy0LjQtNC1'
    '0YLRjCDQt9Cw0L/RgNCw0YjQuNCy0LDQtdC80YvQtSDQuNC80LXQvdCwLiDQrdGC0L4g0L3QtSDRgdC/0LjRgdC+0Log0YHQ'
    'sNC50YLQvtCyLiIKICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQg'
    'ewogICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgQy5Db21ib0JveCB7IGlkOiBwb3J0UHJvdG9jb2w7IHZpc2libGU6IHJvb3QucGFnZUluZGV4ID09PSAzOyBt'
    'b2RlbDogWyJUQ1AiLCAiVURQIiwgIkJPVEgiXTsgTGF5b3V0LnByZWZlcnJlZFdpZHRoOiAxMDAgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgQy5UZXh0RmllbGQgeyBpZDogZXhjZXB0aW9uSW5wdXQ7IExheW91dC5maWxsV2lkdGg6IHRydWU7'
    'IHNlbGVjdEJ5TW91c2U6IHRydWU7IHBsYWNlaG9sZGVyVGV4dDogcm9vdC5wYWdlSW5kZXggPT09IDEgPyAi0JjQvNGPINC/'
    '0YDQvtGG0LXRgdGB0LAg0LjQu9C4IC/Qv9C+0LvQvdGL0Lkv0L/Rg9GC0YwiIDogcm9vdC5wYWdlSW5kZXggPT09IDIgPyAi'
    'ZXhhbXBsZS5jb20g0LjQu9C4IDE5Mi4xNjguMS4yMCIgOiByb290LnBhZ2VJbmRleCA9PT0gMyA/ICIyNTU2NSIgOiAi0JDQ'
    'tNGA0LXRgSBETlMsINC90LDQv9GA0LjQvNC10YAgMTkyLjE2OC4xLjEiIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IEMuQ29tYm9Cb3ggeyBpZDogcG9ydERpcmVjdGlvbjsgdmlzaWJsZTogcm9vdC5wYWdlSW5kZXggPT09IDM7IG1vZGVsOiBb'
    'ItCY0YHRhdC+0LTRj9GJ0LjQtSIsICLQktGF0L7QtNGP0YnQuNC1IiwgItCe0LHQsCJdOyBMYXlvdXQucHJlZmVycmVkV2lk'
    'dGg6IDE0MCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQlNC+0LHQsNCy0LjR'
    'gtGMIjsgcHJpbWFyeTogdHJ1ZTsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeSAmJiBleGNlcHRpb25JbnB1dC50ZXh0LnRy'
    'aW0oKS5sZW5ndGggPiAwOyBvbkNsaWNrZWQ6IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBjb25zdCB2YWx1'
    'ZSA9IHJvb3QucGFnZUluZGV4ID09PSAzID8gcG9ydFByb3RvY29sLmN1cnJlbnRUZXh0LnRvTG93ZXJDYXNlKCkgKyAiOiIg'
    'KyBleGNlcHRpb25JbnB1dC50ZXh0LnRyaW0oKSArICI6IiArIFsib3V0IiwgImluIiwgImJvdGgiXVtwb3J0RGlyZWN0aW9u'
    'LmN1cnJlbnRJbmRleF0gOiBleGNlcHRpb25JbnB1dC50ZXh0LnRyaW0oKQogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIHJvb3QuYWN0aW9uKHthY3Rpb246ICJhZGQiLCBjYXRlZ29yeTogcm9vdC5jYXRlZ29yeSwgdmFsdWU6IHZhbHVlfSwg'
    'ZnVuY3Rpb24oKSB7IGV4Y2VwdGlvbklucHV0LmNsZWFyKCkgfSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0gfQog'
    'ICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIFJlcGVhdGVyIHsKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIG1vZGVsOiByb290LnBvbGljeVtyb290LmNhdGVnb3J5XSB8fCBbXQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgZGVsZWdhdGU6IFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcmVxdWly'
    'ZWQgcHJvcGVydHkgc3RyaW5nIG1vZGVsRGF0YQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxs'
    'V2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogbW9kZWxEYXRhOyBM'
    'YXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwQW55d2hlcmU7IGNvbG9yOiByb290LnRleHRNYWlu'
    'IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQo9C00LDQu9C40YLRjCI7'
    'IGRhbmdlcjogdHJ1ZTsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeTsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9u'
    'OiAicmVtb3ZlIiwgY2F0ZWdvcnk6IHJvb3QuY2F0ZWdvcnksIHZhbHVlOiBtb2RlbERhdGF9KSB9CiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJl'
    'bCB7IHZpc2libGU6ICEocm9vdC5wb2xpY3lbcm9vdC5jYXRlZ29yeV0gfHwgW10pLmxlbmd0aDsgdGV4dDogItCS0LDRiNC4'
    '0YUg0LjRgdC60LvRjtGH0LXQvdC40Lkg0L/QvtC60LAg0L3QtdGCIjsgY29sb3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAg'
    'ICAgICAgICAgICAgICAgICAgUmliYm9uU3dpdGNoIHsgdGV4dDogItCe0YLQvtCx0YDQsNC30LjRgtGMINCx0LDQt9C+0LLR'
    'i9C1INC40YHQutC70Y7Rh9C10L3QuNGPIjsgY2hlY2tlZDogcm9vdC5zaG93QmFzZTsgb25Ub2dnbGVkOiByb290LnNob3dC'
    'YXNlID0gY2hlY2tlZCB9CiAgICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiBy'
    'b290LnNob3dCYXNlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBSZXBlYXRlciB7CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgbW9kZWw6IChyb290LnBvbGljeS5iYXNlIHx8IHt9KVtyb290LmNhdGVnb3J5XSB8fCBbXQogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIGRlbGVnYXRlOiBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSB2YXIgbW9kZWxEYXRhCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJl'
    'bCB7IHRleHQ6IG1vZGVsRGF0YS5sYWJlbDsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsg'
    'Y29sb3I6IHJvb3QudGV4dE1haW4gfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBSaWJib25Td2l0Y2gg'
    'eyBjaGVja2VkOiBCb29sZWFuKG1vZGVsRGF0YS5lbmFibGVkKTsgZW5hYmxlZDogIXJvb3QuYnVzeTsgb25Ub2dnbGVkOiBy'
    'b290LmFjdGlvbih7YWN0aW9uOiAiYmFzZSIsIGNhdGVnb3J5OiByb290LmNhdGVnb3J5LCB2YWx1ZTogbW9kZWxEYXRhLmlk'
    'LCBlbmFibGVkOiBjaGVja2VkfSkgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyBMYXlvdXQuZmlsbFdpZHRoOiB0'
    'cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQ7IHRleHQ6ICLQktGLINC80L7QttC10YLQ'
    'tSDQstGL0LrQu9GO0YfQuNGC0Ywg0LvRjtCx0L7QtSDQsdCw0LfQvtCy0L7QtSDQv9GA0LDQstC40LvQvi4g0KHQutGA0YvR'
    'gtC40LUg0YHQv9C40YHQutCwINC90LUg0LzQtdC90Y/QtdGCINC10LPQviDRgdC+0YHRgtC+0Y/QvdC40LUuIiB9CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIHZpc2libGU6IHJvb3QucGFnZUluZGV4ID09PSAxCiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogItCX'
    '0LDQv9GD0YnQtdC90Ysg0YHQtdC50YfQsNGBIjsgZm9udC5waXhlbFNpemU6IDE4OyBmb250LmJvbGQ6IHRydWU7IGNvbG9y'
    'OiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IEMuVGV4dEZpZWxkIHsgaWQ6IGFwcFNlYXJjaDsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgcGxhY2Vob2xkZXJUZXh0OiAi'
    '0J/QvtC40YHQuiDQv9GA0LjQu9C+0LbQtdC90LjRjyIgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRC'
    'dXR0b24geyBsYWJlbDogItCe0LHQvdC+0LLQuNGC0Ywg0YHQv9C40YHQvtC6IjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QucnVu'
    'bmluZ1BlbmRpbmc7IG9uQ2xpY2tlZDogcm9vdC5yZWZyZXNoUnVubmluZygpIH0KICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJlcGVhdGVyIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBtb2RlbDogcm9vdC5wYWdlSW5kZXggPT09IDEgPyByb290LmZpbHRlcmVkUnVubmluZygpIDogW10KICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBkZWxlZ2F0ZTogUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgcmVxdWlyZWQgcHJvcGVydHkgdmFyIG1vZGVsRGF0YQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxh'
    'eW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogbW9kZWxEYXRhLm5hbWU7IGNv'
    'bG9yOiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0'
    'ZXh0OiBtb2RlbERhdGEuZXhlOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBlbGlkZTogVGV4dC5FbGlkZU1pZGRsZTsgY29s'
    'b3I6IHJvb3QudGV4dE11dGVkOyBmb250LnBpeGVsU2l6ZTogMTEgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogbW9kZWxEYXRh'
    'LmV4Y2x1ZGVkID8gItCU0L7QsdCw0LLQu9C10L3QviIgOiAi0JIg0L7QsdGF0L7QtCI7IGVuYWJsZWRCdXR0b246ICFyb290'
    'LmJ1c3kgJiYgIW1vZGVsRGF0YS5leGNsdWRlZDsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiAiYWRkIiwgY2F0'
    'ZWdvcnk6ICJhcHBsaWNhdGlvbnMiLCB2YWx1ZTogU3RyaW5nKG1vZGVsRGF0YS5leGUgfHwgbW9kZWxEYXRhLm5hbWUgfHwg'
    'IiIpfSkgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICBDb2x1'
    'bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiByb290LnBhZ2VJbmRleCA9PT0gNgogICAgICAg'
    'ICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgIHNwYWNpbmc6'
    'IDEyCiAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTog'
    'VGV4dC5XcmFwOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQ7IHRleHQ6IHJvb3QudG9rZW5TYXZlZCA/ICLQl9Cw0L/Rg9GB0YLQ'
    'uNGC0LUg0LjQs9GA0YMg0LjQu9C4INGB0LXRgNCy0LXRgCDQvdCwINCf0JouINCb0Y7QsdC+0LksINC60L7QvNGDINC40LfQ'
    'stC10YHRgtC10L0g0L/Rg9Cx0LvQuNGH0L3Ri9C5INCw0LTRgNC10YEsINGB0LzQvtC20LXRgiDQv9C+0LTQutC70Y7Rh9C4'
    '0YLRjNGB0Y8g0Log0LLRi9Cx0YDQsNC90L3QvtC80YMg0L/QvtGA0YLRgywg0L/QvtC60LAg0L/RgNC40LvQvtC20LXQvdC4'
    '0LUg0L7RgtC60YDRi9GC0L4uIiA6ICLQodC90LDRh9Cw0LvQsCDQv9C+0LTRgtCy0LXRgNC00LjRgtC1INGC0L7QutC10L0g'
    '0LLQviDQstC60LvQsNC00LrQtSBWUE4uIiB9CiAgICAgICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBDLlRleHRGaWVsZCB7IGlkOiBwdWJsaWNMb2NhbDsgcGxhY2Vob2xkZXJUZXh0OiAi0JvQ'
    'vtC60LDQu9GM0L3Ri9C5INC/0L7RgNGCIjsgbWF4aW11bUxlbmd0aDogNTsgdmFsaWRhdG9yOiBJbnRWYWxpZGF0b3IgeyBi'
    'b3R0b206IDE7IHRvcDogNjU1MzUgfSBlbmFibGVkOiAhcm9vdC5zdGF0ZS5wdWJsaWNfcG9ydCB9CiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICBDLkNvbWJvQm94IHsgaWQ6IHB1YmxpY1Byb3RvOyBtb2RlbDogWyJUQ1AgKyBVRFAiLCAiVENQIiwg'
    'IlVEUCJdOyBlbmFibGVkOiAhcm9vdC5zdGF0ZS5wdWJsaWNfcG9ydCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBG'
    'bGF0QnV0dG9uIHsgbGFiZWw6ICLQntGC0LrRgNGL0YLRjCI7IHByaW1hcnk6IHRydWU7IGVuYWJsZWRCdXR0b246ICFyb290'
    'LmJ1c3kgJiYgcm9vdC50b2tlblNhdmVkICYmIHB1YmxpY0xvY2FsLmFjY2VwdGFibGVJbnB1dCAmJiAhcm9vdC5zdGF0ZS5w'
    'dWJsaWNfcG9ydDsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiJwdWJsaWMtb3BlbiIsIHBvcnQ6TnVtYmVyKHB1'
    'YmxpY0xvY2FsLnRleHQpLCBwcm90b2NvbDpbImJvdGgiLCJ0Y3AiLCJ1ZHAiXVtwdWJsaWNQcm90by5jdXJyZW50SW5kZXhd'
    'fSkgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiAhIXJvb3Quc3RhdGUucHVibGljX3BvcnQKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIEMuVGV4dEZpZWxkIHsgaWQ6IHB1YmxpY0FkZHJlc3M7IHJlYWRPbmx5OiB0cnVlOyBzZWxlY3RCeU1v'
    'dXNlOiB0cnVlOyB0ZXh0OiByb290LnN0YXRlLnB1YmxpY19wb3J0IHx8ICIiIH0KICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCh0LrQvtC/0LjRgNC+0LLQsNGC0YwiOyBvbkNsaWNrZWQ6IHsgcHVibGljQWRk'
    'cmVzcy5zZWxlY3RBbGwoKTsgcHVibGljQWRkcmVzcy5jb3B5KCkgfSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBG'
    'bGF0QnV0dG9uIHsgbGFiZWw6ICLQl9Cw0LrRgNGL0YLRjCDQv9C+0YDRgiI7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3k7'
    'IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjoicHVibGljLWNsb3NlIn0pIH0KICAgICAgICAgICAgICAgICAgICAg'
    'ICAgfQogICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAg'
    'ICAgICAgICAgICAgICB2aXNpYmxlOiByb290LnBhZ2VJbmRleCA9PT0gNQogICAgICAgICAgICAgICAgICAgICAgICBMYXlv'
    'dXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgIHNwYWNpbmc6IDE4CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgIEMuTGFiZWwgeyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyBjb2xvcjogcm9v'
    'dC50ZXh0TXV0ZWQ7IHRleHQ6ICJXYXlkcm9pZCDRg9C/0YDQsNCy0LvRj9C10YLRgdGPINC+0YLQtNC10LvRjNC90L4g0L7R'
    'giDQv9GA0LjQu9C+0LbQtdC90LjQuSDQutC+0LzQv9GM0Y7RgtC10YDQsC4g0J/QviDRg9C80L7Qu9GH0LDQvdC40Y4g0LLQ'
    'tdGB0Ywg0LXQs9C+INGC0YDQsNGE0LjQuiwg0LLQutC70Y7Rh9Cw0Y8gRE5TLCDQuNC00ZHRgiDQvdCw0L/RgNGP0LzRg9GO'
    'LiIgfQogICAgICAgICAgICAgICAgICAgICAgICBSaWJib25Td2l0Y2ggeyB0ZXh0OiAiV2F5ZHJvaWQg0LIg0L7QsdGF0L7Q'
    'tCBWUE4iOyBjaGVja2VkOiByb290LnBvbGljeS53YXlkcm9pZF9kaXJlY3QgIT09IGZhbHNlOyBlbmFibGVkOiAhcm9vdC5i'
    'dXN5OyBvblRvZ2dsZWQ6IHJvb3QuYWN0aW9uKHthY3Rpb246ICJ3YXlkcm9pZCIsIGVuYWJsZWQ6IGNoZWNrZWR9KSB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5X'
    'cmFwOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQ7IHRleHQ6IHJvb3QucG9saWN5LndheWRyb2lkX2RpcmVjdCAhPT0gZmFsc2Ug'
    'PyAi0J/RgNGP0LzQvtC1INC/0L7QtNC60LvRjtGH0LXQvdC40LU6IFdheWRyb2lkINC40YHQv9C+0LvRjNC30YPQtdGCINCw'
    '0LTRgNC10YEg0LLQsNGI0LXQs9C+INC/0YDQvtCy0LDQudC00LXRgNCwLiDQntCx0YnQuNC1INC40YHQutC70Y7Rh9C10L3Q'
    'uNGPINC90LUg0L7Qs9GA0LDQvdC40YfQuNCy0LDRjtGCINGN0YLQvtGCINGA0LXQttC40LwuIiA6ICJXYXlkcm9pZCDQuNGB'
    '0L/QvtC70YzQt9GD0LXRgiBWUE4uINCf0YDQuCDQvtCx0YDRi9Cy0LUg0YLRg9C90L3QtdC70Y8g0LXQs9C+INCy0L3QtdGI'
    '0L3QuNC1INC/0L7QtNC60LvRjtGH0LXQvdC40Y8g0LHQu9C+0LrQuNGA0YPRjtGC0YHRjy4iIH0KICAgICAgICAgICAgICAg'
    'ICAgICB9CiAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgIH0KICAgICAgICB9CiAgICB9Cn0K'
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
    'YSBlZ3Jlc3MuIiIiCmltcG9ydCBjb250ZXh0bGliCmltcG9ydCBlcnJubwppbXBvcnQgZmNudGwKaW1wb3J0IGhhc2hsaWIK'
    'aW1wb3J0IGh0dHAuY2xpZW50CmltcG9ydCBpcGFkZHJlc3MKaW1wb3J0IGpzb24KaW1wb3J0IG9zCmZyb20gcGF0aGxpYiBp'
    'bXBvcnQgUGF0aAppbXBvcnQgcmUKaW1wb3J0IHNlY3JldHMKaW1wb3J0IHNodXRpbAppbXBvcnQgc2lnbmFsCmltcG9ydCBz'
    'b2NrZXQKaW1wb3J0IHBsYXRmb3JtCmltcG9ydCB1cmxsaWIuZXJyb3IKaW1wb3J0IHVybGxpYi5wYXJzZQppbXBvcnQgdXJs'
    'bGliLnJlcXVlc3QKaW1wb3J0IHNzbAppbXBvcnQgc3RhdAppbXBvcnQgc3VicHJvY2VzcwppbXBvcnQgdGVtcGZpbGUKaW1w'
    'b3J0IHRpbWUKaW1wb3J0IHN5cwpmcm9tIHR5cGluZyBpbXBvcnQgTmFtZWRUdXBsZQoKY2xhc3MgTGF5b3V0KE5hbWVkVHVw'
    'bGUpOgogICAgcm9vdDogUGF0aAogICAgcnVudGltZTogUGF0aAogICAgc3RhdGU6IFBhdGgKICAgIHVuaXQ6IHN0cgogICAg'
    'cmVjb3Zlcnk6IHN0cgogICAgZ3VhcmQ6IHN0cgogICAgbmFtZXNwYWNlOiBzdHIKICAgIGhvc3Q6IHN0cgogICAgcGVlcjog'
    'c3RyCiAgICBob3N0X3RhYmxlOiBzdHIKICAgIG5hbWVzcGFjZV90YWJsZTogc3RyCiAgICBndWFyZF90YWJsZTogc3RyCiAg'
    'ICBjb21tYW5kX3ByZWZpeDogc3RyCiAgICBpa2U6IHN0cgoKCkNVUlJFTlQgPSBMYXlvdXQoUGF0aCgnL2V0Yy92cG4tbWFu'
    'YWdlci90dW5uZWwnKSwgUGF0aCgnL3J1bi9ldmdlbml1bS12cG4nKSwKICAgICAgICAgICAgICAgICBQYXRoKCcvdmFyL2xp'
    'Yi92cG4tbWFuYWdlci90dW5uZWwuanNvbicpLAogICAgICAgICAgICAgICAgICdldmdlbml1bS12cG4uc2VydmljZScsICdl'
    'dmdlbml1bS12cG4tcmVjb3Zlcnkuc2VydmljZScsICdldmdlbml1bS12cG4ta2lsbHN3aXRjaC5zZXJ2aWNlJywKICAgICAg'
    'ICAgICAgICAgICAnZXZuLXZwbicsICdldm4tdnBuLWhvc3QnLCAnZXZuLXZwbi1wZWVyJywgJ2V2Z2VuaXVtX3Zwbl9ob3N0'
    'JywKICAgICAgICAgICAgICAgICAnZXZnZW5pdW1fdnBuX25hbWVzcGFjZScsICdldmdlbml1bV92cG5fZ3VhcmQnLCAnaW50'
    'ZXJuYWwtdnBuJywgJ2V2Z2VuaXVtLXZwbicpCiMgVmVyc2lvbnMgdGhyb3VnaCAwLjUuOCB1c2VkIHRoZSBmb3JtZXIgaW5n'
    'cmVzcyBob3N0J3MgbmFtZSBmb3IgbG9jYWwgcmVzb3VyY2VzLgpMRUdBQ1kgPSBMYXlvdXQoUGF0aCgnL2V0Yy92cG4tbWFu'
    'YWdlci9zdGFyZml2ZS10dW5uZWwnKSwgUGF0aCgnL3J1bi9ldmdlbml1bS1zdGFyZml2ZS10dW5uZWwnKSwKICAgICAgICAg'
    'ICAgICAgIFBhdGgoJy92YXIvbGliL3Zwbi1tYW5hZ2VyL3N0YXJmaXZlLXR1bm5lbC5qc29uJyksCiAgICAgICAgICAgICAg'
    'ICAnZXZnZW5pdW0tc3RhcmZpdmUtdHVubmVsLnNlcnZpY2UnLCAnZXZnZW5pdW0tc3RhcmZpdmUtdHVubmVsLXJlY292ZXIu'
    'c2VydmljZScsCiAgICAgICAgICAgICAgICAnZXZnZW5pdW0tc3RhcmZpdmUtZnVsbC1ndWFyZC5zZXJ2aWNlJywgJ2V2bi1z'
    'dGFyZml2ZScsICdldm4tc2YtaG9zdCcsICdldm4tc2YtcGVlcicsCiAgICAgICAgICAgICAgICAnZXZnZW5pdW1fc3RhcmZp'
    'dmVfbGFiX2hvc3QnLCAnZXZuX3N0YXJmaXZlX2d1YXJkJywgJ2V2bl9zdGFyZml2ZV9mdWxsJywgJ2ludGVybmFsLXN0YXJm'
    'aXZlJywgJ3N0YXJmaXZlJykKVU5JVF9ESVIgPSBQYXRoKCcvZXRjL3N5c3RlbWQvc3lzdGVtJykKTEFZT1VUX1RSQU5TQUNU'
    'SU9OID0gUGF0aCgnL3Zhci9saWIvdnBuLW1hbmFnZXIvdHVubmVsLWxheW91dC10cmFuc2l0aW9uJykKCgpkZWYgdXNlX2xh'
    'eW91dChsYXlvdXQpOgogICAgZ2xvYmFsIExBWU9VVCwgUk9PVCwgUlVOVElNRSwgU1RBVEUsIFVOSVQsIFJFQ09WRVJZX1VO'
    'SVQsIEdVQVJEX1VOSVQsIE5TLCBIT1NULCBQRUVSLCBORlQsIE5BTUVTUEFDRV9HVUFSRCwgRlVMTF9HVUFSRAogICAgTEFZ'
    'T1VUID0gbGF5b3V0CiAgICBST09ULCBSVU5USU1FLCBTVEFURSA9IGxheW91dC5yb290LCBsYXlvdXQucnVudGltZSwgbGF5'
    'b3V0LnN0YXRlCiAgICBVTklULCBSRUNPVkVSWV9VTklULCBHVUFSRF9VTklUID0gbGF5b3V0LnVuaXQsIGxheW91dC5yZWNv'
    'dmVyeSwgbGF5b3V0Lmd1YXJkCiAgICBOUywgSE9TVCwgUEVFUiA9IGxheW91dC5uYW1lc3BhY2UsIGxheW91dC5ob3N0LCBs'
    'YXlvdXQucGVlcgogICAgTkZULCBOQU1FU1BBQ0VfR1VBUkQsIEZVTExfR1VBUkQgPSBsYXlvdXQuaG9zdF90YWJsZSwgbGF5'
    'b3V0Lm5hbWVzcGFjZV90YWJsZSwgbGF5b3V0Lmd1YXJkX3RhYmxlCgoKdXNlX2xheW91dChDVVJSRU5UKQpORVRXT1JLID0g'
    'JzE3Mi4yOS4yNDYuMC8zMCcKQ0xJRU5UID0gJzE3Mi4yOS4yNDYuMicKR0FURVdBWSA9ICcxNzIuMjkuMjQ2LjEnClRBQkxF'
    'ID0gNTE4MjQKUFJJT1JJVFkgPSA3NQpTRVJWRVIgPSAnMTk1LjIwOS4yMTEuMTYzJwpJS0VfUE9SVCA9IDI0NTUwCkVORFBP'
    'SU5UUyA9IChTRVJWRVIsICczOC4xODAuMTY0LjY3JykKQ0FORElEQVRFUyA9ICgKIHsnaWQnOidydS11ZHAnLCdhZGRyZXNz'
    'JzpTRVJWRVIsJ2lkZW50aXR5JzpTRVJWRVIsJ3BvcnQnOjI0NTUwLCd0bHMnOkZhbHNlLCdsYWJlbCc6J0hTVkRTIOKGkiDQ'
    'rdGB0YLQvtC90LjRjyd9LAogeydpZCc6J2VlLXRscycsJ2FkZHJlc3MnOiczOC4xODAuMTY0LjY3JywnaWRlbnRpdHknOicz'
    'OC4xODAuMTY0LjY3JywncG9ydCc6NDQzLCd0bHMnOlRydWUsJ2xhYmVsJzon0K3RgdGC0L7QvdC40Y8g0YfQtdGA0LXQtyBU'
    'TFMnfSwKIHsnaWQnOidlZS1ldmd0JywnYWRkcmVzcyc6JzM4LjE4MC4xNjQuNjcnLCdpZGVudGl0eSc6JzM4LjE4MC4xNjQu'
    'NjcnLCdwb3J0Jzo0NDMsJ3Rscyc6RmFsc2UsJ2V2Z3QnOlRydWUsJ2xhYmVsJzon0K3RgdGC0L7QvdC40Y8g0YfQtdGA0LXQ'
    'tyBFdmdlbml1bVR1bm5lbCd9LAogeydpZCc6J2VlLWV2Z3QtcnUnLCdhZGRyZXNzJzonMzguMTgwLjE2NC42NycsJ2lkZW50'
    'aXR5JzonMzguMTgwLjE2NC42NycsJ3BvcnQnOjQ0MywndGxzJzpGYWxzZSwnZXZndCc6VHJ1ZSwndHJhbnNwb3J0X2FkZHJl'
    'c3MnOlNFUlZFUiwndHJhbnNwb3J0X3BvcnQnOjI0NTc5LCdsYWJlbCc6J0V2Z2VuaXVtVHVubmVsIMK3IEhTVkRTIOKGkiDQ'
    'rdGB0YLQvtC90LjRjyd9LAogeydpZCc6J2VlLWV2Z3QtcnMnLCdhZGRyZXNzJzonMzguMTgwLjE2NC42NycsJ2lkZW50aXR5'
    'JzonMzguMTgwLjE2NC42NycsJ3BvcnQnOjQ0MywndGxzJzpGYWxzZSwnZXZndF9ycyc6VHJ1ZSwndHJhbnNwb3J0X2FkZHJl'
    'c3MnOiczOC4xODAuMTY0LjY3JywndHJhbnNwb3J0X3BvcnQnOjI0NTgyLCdsYWJlbCc6J0V2Z2VuaXVtVHVubmVsLVJTIMK3'
    'INCt0YHRgtC+0L3QuNGPJ30sCiB7J2lkJzonZWUtZXZndC1ydS1ycycsJ2FkZHJlc3MnOlNFUlZFUiwnaWRlbnRpdHknOlNF'
    'UlZFUiwncG9ydCc6NDQzLCd0bHMnOkZhbHNlLCdldmd0X3JzJzpUcnVlLCd0cmFuc3BvcnRfYWRkcmVzcyc6U0VSVkVSLCd0'
    'cmFuc3BvcnRfcG9ydCc6MjQ1ODMsJ2xhYmVsJzonRXZnZW5pdW1UdW5uZWwtUlMgwrcgSFNWRFMg4oaSINCt0YHRgtC+0L3Q'
    'uNGPJ30sCikKQUNUSVZFID0gQ0FORElEQVRFU1swXQpyYW5rX2FwaSA9IE5vbmUKc3VwcG9ydF9hcGkgPSBOb25lCnRsc19h'
    'cGkgPSBOb25lClRMU19QUk9DRVNTID0gTm9uZQojIEtlcHQgb25seSBmb3IgcmVtb3Zpbmcgcm91dGVzIGluc3RhbGxlZCBi'
    'eSBwcmUtbWlncmF0aW9uIHZlcnNpb25zLgpMRUdBQ1lfRU5EUE9JTlRTID0gKCcxMDkuMTk0LjY3LjE1OScsICcxOTIuMTY4'
    'LjAuMTYzJykKSEVBTFRIID0gJzEwLjc3LjAuMScKUkVRSUQgPSAxNzcKVE9LRU5fUEFUVEVSTiA9IHInRVZOMS1bQS1aYS16'
    'MC05Xy1dezQzfScKU1RPUCA9IEZhbHNlCkROU19QUk9DRVNTID0gTm9uZQpwb2xpY3kgPSBOb25lClBJTk5FRF9DQSA9ICct'
    'LS0tLUJFR0lOIENFUlRJRklDQVRFLS0tLS1cbk1JSUVPRENDQXFDZ0F3SUJBZ0lVYmtKKzhTYXFBZ3dZMVJEQWpaUlRqY3FR'
    'OWVNd0RRWUpLb1pJaHZjTkFRRUxcbkJRQXdJakVnTUI0R0ExVUVBd3dYUlhablpXNXBkVzBnY0hKcGRtRjBaU0JXVUU0Z1Ew'
    'RXdIaGNOTWpZeE1EQTNcbk1Ua3hNelF4V2hjTk16WXhNREEwTVRreE16UXhXakFpTVNBd0hnWURWUVFEREJkRmRtZGxibWwx'
    'YlNCd2NtbDJcbllYUmxJRlpRVGlCRFFUQ0NBYUl3RFFZSktvWklodmNOQVFFQkJRQURnZ0dQQURDQ0FZb0NnZ0dCQU9aK252'
    'aUVcbjJPckY3UGR0a2svWElhRlZJdkpsdkMxMVZaZjlybGpDQkl2QnlrYnNyQXJHcnlRSEdudXVYTE5hYVM4TnRMeFlcbk5l'
    'U0JESzZNZGdZSkFlanNQNHdJVHViM25NalNHMnVtSUlWVTZtRStHRG96R1BsTk1OSitiaGtLYVZoYVBqRkVcbnlZTFlyZFBl'
    'NVZBNHcrNXAwTlpPRDZDQkhEM3RFWFdCTlJJZVZTV2J0TUlUc09FUzFQZS9hQUw3djNvTklWa1ZcbjhuRHc5ajcrd0cyeTVk'
    'aGJwN0tVSkhickRCMDI0cjdjWXJRM2F4WUY2Z3lram16dHBLWHNia3hRdjI3QnZoU0JcbmUwRWt0Si9qQ1M2UjlJSW1ZZ0lR'
    'ckNyYVdabVZTY25HRi9BcTRUTncxSDRPekZDa1IrN0pVbFluU1lVdk1SaTFcbkx6S2VrVUMrMi8wV0ZtaG5Db0R0ZGpjb1li'
    'eHBMcEtEZWxHaVMzUnNOQ3Z4bnNsTWFQejVoQ2NGNjRZN1Jpalhcbmo2RHVDWXBGWVdscjEzQjIwcUFuUm9VYXMrQWpYN1BY'
    'Q2tSNHhPaEgra1c4L0htRkhpSGtvaFdFMHdsbElTQlhcblZCbzdLQk9aZDhTVmV3eWJkMnJCNHNvWG91VHRqWHMvalRnZStI'
    'V3hRREdQUDF1bWZ6OGNGTFIvdVFJREFRQUJcbm8yWXdaREFkQmdOVkhRNEVGZ1FVb1FmVGlmNzd4V3QwNmhhWGgzaGE4OTBx'
    'a1Q4d0h3WURWUjBqQkJnd0ZvQVVcbm9RZlRpZjc3eFd0MDZoYVhoM2hhODkwcWtUOHdFZ1lEVlIwVEFRSC9CQWd3QmdFQi93'
    'SUJBREFPQmdOVkhROEJcbkFmOEVCQU1DQVFZd0RRWUpLb1pJaHZjTkFRRUxCUUFEZ2dHQkFJN0dLbm1mSmp1TDFRdnlSdGx3'
    'K0hyNkFZL1pcbk94ZER2RUNlZm9GTDdRNDFWWmErTDdESTg3a01MWUh5Z1JIdXNoNjZvVXY4NzhUV010YXNuYnQvOHdZZzZq'
    'cndcbkF5Z3BnL0YzVkQyNHlUcm5KN09DZHlHaWI2TEd1dXN1VFA0clVHc2NjV2N6blFYWUZrelJWejFWZVlNWlVOK1BcbnRB'
    'VmlObDRFUlMxZmgrY0d6VDRPcVhRa0pEa1JlcUgvSENURThrVVFVVWdYYVNYcGhLakdhOHBSMkhWZUZ1a1hcbiswcHAxaVIr'
    'NmRpNGFDS2Fwa2FUaVZSM3I2MnRSQlV3YnhvRllSeXhOWHluVEs5RWhuTTI1V0Vwbi9xdTBsc0Rcbm9YckZWbWowQVFmQVVI'
    'Uk4vMnJQTC8vdzZSUEVwSGdVY3J0N3p1U2dvWEpaaDBEVDMwVkVJSzlOTmJ1S1NGZDlcbklpV3ZyeGJWUVM2bVFndEVaTjRM'
    'YzJIbTFwdlkrV3JJK0gwM3U4MDQyK2NwTElzQ254UG05V3ZpN2RNWHhxb2Jcbm8yL2FMMnhERzVHLzhXVlIvVzVFQWZ2S2R4'
    'ZHJrM0g2MDJvY2NvdjcrSmcxdm94aTAwSWJkTUV4b014ZDVhZWhcbmZYUmlKaFRFRm91SXBtRVNDRjR2Vk1sV0ZyM21xbFEz'
    'R0tTUFZBPT1cbi0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS1cbicKCgpGVUxMX0hPU1QgPSAnZXZuLWZ1bGwtaG9zdCcKRlVM'
    'TF9QRUVSID0gJ2V2bi1mdWxsLXBlZXInCkZVTExfTkVUID0gJzE3Mi4yOS4yNDcuMC8zMCcKRlVMTF9UQUJMRSA9ICc1MTgy'
    'OCcKQURNSU5fVEFCTEUgPSAnNTE4MjknCmRlZiBmdWxsX3N0YXRlKCk6CiAgICByZXR1cm4gUk9PVC8nZnVsbC1uZXR3b3Jr'
    'Lmpzb24nCgoKZGVmIGNoYXJvbl9iaW5hcnkoKToKICAgIGNhbmRpZGF0ZXMgPSAoJy91c3Ivc2Jpbi9jaGFyb24tc3lzdGVt'
    'ZCcsICcvdXNyL2Jpbi9jaGFyb24tc3lzdGVtZCcsCiAgICAgICAgICAgICAgICAgICcvdXNyL2xpYi9pcHNlYy9jaGFyb24t'
    'c3lzdGVtZCcsICcvdXNyL2xpYmV4ZWMvaXBzZWMvY2hhcm9uLXN5c3RlbWQnLAogICAgICAgICAgICAgICAgICAnL3Vzci9s'
    'aWIvc3Ryb25nc3dhbi9jaGFyb24tc3lzdGVtZCcsICcvdXNyL2xpYmV4ZWMvc3Ryb25nc3dhbi9jaGFyb24tc3lzdGVtZCcp'
    'CiAgICByZXR1cm4gbmV4dCgocCBmb3IgcCBpbiBjYW5kaWRhdGVzIGlmIFBhdGgocCkuaXNfZmlsZSgpKSwgTm9uZSkKCgpF'
    'VkdUX1ZFUlNJT04gPSAnMC4zLjAnCkVWR1RfQVNTRVRTID0gewogJ3g4Nl82NCc6ICgnYW1kNjQnLCdmZGNjOTRkNjVlYTZj'
    'M2RhNzY4ZjY2NjYwMDIxNzgzZGFhNDVjMzY1NmNjOTQ2YmFmZDUxMTFhODZiYjI4NWE2JyksCiAnYWFyY2g2NCc6ICgnYXJt'
    'NjQnLCc0MzMzYzFhNzRiYWRhYjYzODdlOGE1YmJmMmYxZTJmNGY0MDlkYTIwMzdlOTRiMzJlODQ2NmI3MDA2ODhjMDJkJyks'
    'CiAncmlzY3Y2NCc6ICgncmlzY3Y2NCcsJ2ZjMGMxNGMwZmI0YmQwYWVjMjJkNzcxYmFkMjEzMWY3YTVkZjA1OWQ2ZjdmYjUz'
    'N2M0NjVmMWYyYWUyNWEyMWYnKSwKfQoKX09GRklDSUFMX0FSQ0hfUkVQT1MgPSBmcm96ZW5zZXQoewogICAgJ2NvcmUnLCdl'
    'eHRyYScsJ211bHRpbGliJywnY29tbXVuaXR5JywKICAgICdjb3JlLXRlc3RpbmcnLCdleHRyYS10ZXN0aW5nJywnbXVsdGls'
    'aWItdGVzdGluZycsJ2NvbW11bml0eS10ZXN0aW5nJywKICAgICdjb3JlLXN0YWdpbmcnLCdleHRyYS1zdGFnaW5nJywnbXVs'
    'dGlsaWItc3RhZ2luZycsJ3Rlc3RpbmcnLCdzdGFnaW5nJywnYWxhcm0nLAp9KQoKCmRlZiBmaW5kX2V2Z3RfcnNfYmluYXJ5'
    'KCk6CiAgICBmb3IgY2FuZGlkYXRlIGluICgKICAgICAgICBQYXRoKCcvb3B0L3Zwbi1tYW5hZ2VyL2Jpbi9ldmdlbml1bS10'
    'dW5uZWwtcnMnKSwKICAgICAgICBQYXRoKCcvdXNyL2xvY2FsL2Jpbi9ldmdlbml1bS10dW5uZWwtcnMnKSwKICAgICAgICBS'
    'T09UIC8gJ2V2Z2VuaXVtLXR1bm5lbC1ycycsCiAgICApOgogICAgICAgIGlmIGNhbmRpZGF0ZS5pc19maWxlKCkgYW5kIG9z'
    'LmFjY2VzcyhjYW5kaWRhdGUsIG9zLlhfT0spOgogICAgICAgICAgICByZXR1cm4gY2FuZGlkYXRlCiAgICBmb3VuZCA9IHNo'
    'dXRpbC53aGljaCgnZXZnZW5pdW0tdHVubmVsLXJzJykKICAgIHJldHVybiBQYXRoKGZvdW5kKSBpZiBmb3VuZCBlbHNlIE5v'
    'bmUKCgpkZWYgYnVpbGRfZXZndF9yc19jYXJyaWVyKGJpbmFyeSwgY2FuZGlkYXRlKToKICAgIHJlbW90ZV9ob3N0ID0gY2Fu'
    'ZGlkYXRlLmdldCgndHJhbnNwb3J0X2FkZHJlc3MnLCBjYW5kaWRhdGVbJ2FkZHJlc3MnXSkKICAgIHJlbW90ZV9wb3J0ID0g'
    'Y2FuZGlkYXRlLmdldCgndHJhbnNwb3J0X3BvcnQnLCAyNDU4MikKICAgIHNlcnZlcl9uYW1lID0gY2FuZGlkYXRlLmdldCgn'
    'c2VydmVyX25hbWUnKSBvciBjYW5kaWRhdGUuZ2V0KCdpZGVudGl0eScpCiAgICBjbWQgPSBbCiAgICAgICAgc3RyKGJpbmFy'
    'eSksICctLW1vZGUnLCAnY2xpZW50JywKICAgICAgICAnLS1saXN0ZW4nLCAnMTI3LjAuMC4xOjI0NTczJywKICAgICAgICAn'
    'LS1yZW1vdGUnLCBmJ3tyZW1vdGVfaG9zdH06e3JlbW90ZV9wb3J0fScsCiAgICAgICAgJy0tY2VydCcsIHN0cihST09UIC8g'
    'J2NsaWVudC5wZW0nKSwKICAgICAgICAnLS1rZXknLCBzdHIoUk9PVCAvICdjbGllbnQta2V5LnBlbScpLAogICAgICAgICct'
    'LWNhJywgc3RyKFJPT1QgLyAnY2EucGVtJyksCiAgICBdCiAgICBpZiBzZXJ2ZXJfbmFtZToKICAgICAgICBjbWQuZXh0ZW5k'
    'KFsnLS1zZXJ2ZXItbmFtZScsIHNlcnZlcl9uYW1lXSkKICAgIHJldHVybiBjbWQKCgpkZWYgZW5zdXJlX2V2Z3RfYmluYXJ5'
    'KCk6CiAgICBhc3NldD1FVkdUX0FTU0VUUy5nZXQocGxhdGZvcm0ubWFjaGluZSgpKQogICAgaWYgYXNzZXQgaXMgTm9uZTpy'
    'YWlzZSBSdW50aW1lRXJyb3IoJ2V2Z3RfYXJjaF91bnN1cHBvcnRlZCcpCiAgICBhcmNoLGRpZ2VzdD1hc3NldAogICAgcGF0'
    'aD1ST09ULygnZXZnZW5pdW0tdHVubmVsLScrRVZHVF9WRVJTSU9OKQogICAgaWYgcGF0aC5pc19zeW1saW5rKCk6cmFpc2Ug'
    'UnVudGltZUVycm9yKCdldmd0X2JpbmFyeV9zeW1saW5rJykKICAgIGlmIHBhdGguaXNfZmlsZSgpIGFuZCBoYXNobGliLnNo'
    'YTI1NihwYXRoLnJlYWRfYnl0ZXMoKSkuaGV4ZGlnZXN0KCk9PWRpZ2VzdDoKICAgICAgICBwYXRoLmNobW9kKDBvNzAwKTty'
    'ZXR1cm4gcGF0aAogICAgUk9PVC5ta2Rpcihtb2RlPTBvNzAwLHBhcmVudHM9VHJ1ZSxleGlzdF9vaz1UcnVlKQogICAgdXJs'
    'PSdodHRwczovL2dpdGh1Yi5jb20vdmVsaWtpaWV2Z2VuaXVzdWx0aW1hdGUvRXZnZW5pdW1fTmV0d29ya19MaW51eC9yZWxl'
    'YXNlcy9kb3dubG9hZC9ldmdlbml1bS10dW5uZWwtdicrRVZHVF9WRVJTSU9OKycvZXZnZW5pdW0tdHVubmVsLWxpbnV4LScr'
    'YXJjaAogICAgcGFyc2VkPXVybGxpYi5wYXJzZS51cmxzcGxpdCh1cmwpCiAgICBpZiBwYXJzZWQuc2NoZW1lIT0naHR0cHMn'
    'IG9yIChwYXJzZWQuaG9zdG5hbWUgb3IgJycpLmxvd2VyKCkgbm90IGluIHsnZ2l0aHViLmNvbScsJ29iamVjdHMuZ2l0aHVi'
    'dXNlcmNvbnRlbnQuY29tJywncmVsZWFzZS1hc3NldHMuZ2l0aHVidXNlcmNvbnRlbnQuY29tJ306CiAgICAgICAgcmFpc2Ug'
    'UnVudGltZUVycm9yKCdldmd0X2JpbmFyeV91bnRydXN0ZWRfb3JpZ2luJykKICAgIGJsb2I9Tm9uZQogICAgbGFzdF9lcnJv'
    'cj1Ob25lCiAgICBmb3IgYXR0ZW1wdCBpbiByYW5nZSgxLDUpOgogICAgICAgIGlmIFNUT1A6cmFpc2UgUnVudGltZUVycm9y'
    'KCdjYW5jZWxsZWQnKQogICAgICAgIHRyeToKICAgICAgICAgICAgd2l0aCB1cmxsaWIucmVxdWVzdC51cmxvcGVuKHVybCx0'
    'aW1lb3V0PTMwKSBhcyByZXNwb25zZToKICAgICAgICAgICAgICAgIGJsb2I9cmVzcG9uc2UucmVhZCgxNioxMDI0KjEwMjQr'
    'MSkKICAgICAgICAgICAgYnJlYWsKICAgICAgICBleGNlcHQgdXJsbGliLmVycm9yLkhUVFBFcnJvciBhcyBleGM6CiAgICAg'
    'ICAgICAgIGxhc3RfZXJyb3I9ZXhjCiAgICAgICAgICAgIGlmIGludChleGMuY29kZSkgbm90IGluIHs0MDgsNDI1LDQyOSw1'
    'MDAsNTAyLDUwMyw1MDR9IG9yIGF0dGVtcHQ+PTQ6CiAgICAgICAgICAgICAgICByYWlzZQogICAgICAgIGV4Y2VwdCB1cmxs'
    'aWIuZXJyb3IuVVJMRXJyb3IgYXMgZXhjOgogICAgICAgICAgICBpZiBpc2luc3RhbmNlKGdldGF0dHIoZXhjLCdyZWFzb24n'
    'LE5vbmUpLHNzbC5TU0xDZXJ0VmVyaWZpY2F0aW9uRXJyb3IpIG9yIGF0dGVtcHQ+PTQ6CiAgICAgICAgICAgICAgICByYWlz'
    'ZQogICAgICAgICAgICBsYXN0X2Vycm9yPWV4YwogICAgICAgIGV4Y2VwdCAoVGltZW91dEVycm9yLHNvY2tldC50aW1lb3V0'
    'LENvbm5lY3Rpb25SZXNldEVycm9yLEJyb2tlblBpcGVFcnJvcixPU0Vycm9yKSBhcyBleGM6CiAgICAgICAgICAgIGxhc3Rf'
    'ZXJyb3I9ZXhjCiAgICAgICAgICAgIGlmIGF0dGVtcHQ+PTQ6CiAgICAgICAgICAgICAgICByYWlzZQogICAgICAgIGRlbGF5'
    'PW1pbig0LGF0dGVtcHQpCiAgICAgICAgZm9yIF8gaW4gcmFuZ2UoZGVsYXkqMTApOgogICAgICAgICAgICBpZiBTVE9QOnJh'
    'aXNlIFJ1bnRpbWVFcnJvcignY2FuY2VsbGVkJykKICAgICAgICAgICAgdGltZS5zbGVlcCguMSkKICAgIGlmIGJsb2IgaXMg'
    'Tm9uZToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2V2Z3RfYmluYXJ5X2Rvd25sb2FkX2ZhaWxlZCcpIGZyb20gbGFz'
    'dF9lcnJvcgogICAgaWYgbGVuKGJsb2IpPjE2KjEwMjQqMTAyNCBvciBoYXNobGliLnNoYTI1NihibG9iKS5oZXhkaWdlc3Qo'
    'KSE9ZGlnZXN0OgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZXZndF9iaW5hcnlfY2hlY2tzdW1fZmFpbGVkJykKICAg'
    'IHRtcD1wYXRoLndpdGhfbmFtZShwYXRoLm5hbWUrJy5uZXcnKQogICAgZmQ9b3Mub3Blbih0bXAsb3MuT19XUk9OTFl8b3Mu'
    'T19DUkVBVHxvcy5PX1RSVU5DfG9zLk9fTk9GT0xMT1csMG83MDApCiAgICB0cnk6CiAgICAgICAgd2l0aCBvcy5mZG9wZW4o'
    'ZmQsJ3diJykgYXMgb3V0cHV0Om91dHB1dC53cml0ZShibG9iKTtvdXRwdXQuZmx1c2goKTtvcy5mc3luYyhvdXRwdXQuZmls'
    'ZW5vKCkpCiAgICAgICAgb3MuY2htb2QodG1wLDBvNzAwKTtvcy5yZXBsYWNlKHRtcCxwYXRoKQogICAgZmluYWxseTp0bXAu'
    'dW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKICAgIHJldHVybiBwYXRoCgoKQGNvbnRleHRsaWIuY29udGV4dG1hbmFnZXIKZGVm'
    'IGFyY2hfcGFjbWFuX2FyZ3MocGFja2FnZXMpOgogICAgYmFzZT1bJ3BhY21hbicsJy1TJywnLS1uZWVkZWQnLCctLW5vY29u'
    'ZmlybScsKnBhY2thZ2VzXQogICAgaWYgbm90IHNodXRpbC53aGljaCgncGFjbWFuLWNvbmYnKSBvciBub3QgUGF0aCgnL3Zh'
    'ci9saWIvcGFjbWFuL3N5bmMnKS5pc19kaXIoKToKICAgICAgICB5aWVsZCBiYXNlCiAgICAgICAgcmV0dXJuCiAgICByZXNv'
    'bHZlZD1zdWJwcm9jZXNzLnJ1bihbJ3BhY21hbi1jb25mJ10sdGV4dD1UcnVlLGNhcHR1cmVfb3V0cHV0PVRydWUsY2hlY2s9'
    'RmFsc2UpCiAgICBkYl9jcD1zdWJwcm9jZXNzLnJ1bihbJ3BhY21hbi1jb25mJywnREJQYXRoJ10sdGV4dD1UcnVlLGNhcHR1'
    'cmVfb3V0cHV0PVRydWUsY2hlY2s9RmFsc2UpCiAgICBkYl9wYXRoPWRiX2NwLnN0ZG91dC5zdHJpcCgpCiAgICBpZiByZXNv'
    'bHZlZC5yZXR1cm5jb2RlIT0wIG9yIGRiX2NwLnJldHVybmNvZGUhPTAgb3Igbm90IGRiX3BhdGguc3RhcnRzd2l0aCgnLycp'
    'IG9yIG5vdCBQYXRoKGRiX3BhdGgpLmlzX2RpcigpOgogICAgICAgIHlpZWxkIGJhc2UKICAgICAgICByZXR1cm4KICAgIGZp'
    'bHRlcmVkX2xpbmVzPVtdCiAgICBrZWVwX3NlY3Rpb249VHJ1ZQogICAgc2tpcHBlZF9hbnk9RmFsc2UKICAgIGZvciBsaW5l'
    'IGluIHJlc29sdmVkLnN0ZG91dC5zcGxpdGxpbmVzKCk6CiAgICAgICAgbT1yZS5mdWxsbWF0Y2gocidcWyhbXl1dKylcXScs'
    'bGluZS5zdHJpcCgpKQogICAgICAgIGlmIG06CiAgICAgICAgICAgIHJlcG89bS5ncm91cCgxKQogICAgICAgICAgICBrZWVw'
    'X3NlY3Rpb249VHJ1ZQogICAgICAgICAgICBpZiByZXBvIT0nb3B0aW9ucycgYW5kIG5vdCAoUGF0aChkYl9wYXRoKS8nc3lu'
    'YycvKHJlcG8rJy5kYicpKS5pc19maWxlKCk6CiAgICAgICAgICAgICAgICBpZiByZXBvIGluIF9PRkZJQ0lBTF9BUkNIX1JF'
    'UE9TOgogICAgICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcihmJ9Cd0LXRgiDQsdCw0LfRiyDQvtGE0LjRhtC4'
    '0LDQu9GM0L3QvtCz0L4g0YDQtdC/0L7Qt9C40YLQvtGA0LjRjyB7cmVwb30uINCS0YvQv9C+0LvQvdC40YLQtSBzdWRvIHBh'
    'Y21hbiAtU3l1LicpCiAgICAgICAgICAgICAgICBrZWVwX3NlY3Rpb249RmFsc2UKICAgICAgICAgICAgICAgIHNraXBwZWRf'
    'YW55PVRydWUKICAgICAgICBpZiBrZWVwX3NlY3Rpb246CiAgICAgICAgICAgIGZpbHRlcmVkX2xpbmVzLmFwcGVuZChsaW5l'
    'KQogICAgaWYgbm90IHNraXBwZWRfYW55OgogICAgICAgIHlpZWxkIGJhc2UKICAgICAgICByZXR1cm4KICAgIHdpdGggdGVt'
    'cGZpbGUuVGVtcG9yYXJ5RGlyZWN0b3J5KHByZWZpeD0nZXZnLXBhY21hbi0nKSBhcyB0ZDoKICAgICAgICBjb25mPVBhdGgo'
    'dGQpLydwYWNtYW4uY29uZicKICAgICAgICBjb25mLndyaXRlX3RleHQoJ1xuJy5qb2luKGZpbHRlcmVkX2xpbmVzKSsnXG4n'
    'KQogICAgICAgIHlpZWxkIFsncGFjbWFuJywnLS1jb25maWcnLHN0cihjb25mKSwnLVMnLCctLW5lZWRlZCcsJy0tbm9jb25m'
    'aXJtJywqcGFja2FnZXNdCgoKZGVmIGVuc3VyZV9kZXBlbmRlbmNpZXMoKToKICAgIGlmIGNoYXJvbl9iaW5hcnkoKSBhbmQg'
    'YWxsKHNodXRpbC53aGljaChwKSBmb3IgcCBpbiAoJ3N3YW5jdGwnLCdpcCcsJ25mdCcsJ2N1cmwnLCdvcGVuc3NsJywnY29u'
    'bnRyYWNrJykpOgogICAgICAgIGVuc3VyZV9ldmd0X2JpbmFyeSgpCiAgICAgICAgcmV0dXJuCiAgICBzdGFnZSgnZGVwZW5k'
    'ZW5jaWVzJywgJ9Cj0YHRgtCw0L3QsNCy0LvQuNCy0LDRjiDQvdC10L7QsdGF0L7QtNC40LzRi9C1INGB0LjRgdGC0LXQvNC9'
    '0YvQtSDQutC+0LzQv9C+0L3QtdC90YLRiyBWUE4uJywgMywgYWN0aXZlPUZhbHNlKQogICAgaWYgc2h1dGlsLndoaWNoKCdw'
    'YWNtYW4nKToKICAgICAgICBwa2dzPVsnc3Ryb25nc3dhbicsJ2lwcm91dGUyJywnbmZ0YWJsZXMnLCdjdXJsJywnb3BlbnNz'
    'bCcsJ2NhLWNlcnRpZmljYXRlcycsJ2Nvbm50cmFjay10b29scyddCiAgICAgICAgd2l0aCBhcmNoX3BhY21hbl9hcmdzKHBr'
    'Z3MpIGFzIGFyZ3M6CiAgICAgICAgICAgIGNvbW1hbmQoYXJncywgdGltZW91dD0zMDApCiAgICBlbGlmIHNodXRpbC53aGlj'
    'aCgnZG5mJyk6CiAgICAgICAgYXJncyA9IFsnZG5mJywnaW5zdGFsbCcsJy15JywnLS1zZXRvcHQ9aW5zdGFsbF93ZWFrX2Rl'
    'cHM9RmFsc2UnLCdzdHJvbmdzd2FuJywnaXByb3V0ZScsJ25mdGFibGVzJywnY3VybCcsJ29wZW5zc2wnLCdjYS1jZXJ0aWZp'
    'Y2F0ZXMnLCdjb25udHJhY2stdG9vbHMnXQogICAgICAgIGNvbW1hbmQoYXJncywgdGltZW91dD0zMDApCiAgICBlbGlmIHNo'
    'dXRpbC53aGljaCgnYXB0LWdldCcpOgogICAgICAgIGNvbW1hbmQoWydhcHQtZ2V0JywndXBkYXRlJ10sdGltZW91dD0zMDAp'
    'CiAgICAgICAgYXJncyA9IFsnYXB0LWdldCcsJ2luc3RhbGwnLCcteScsJy0tbm8taW5zdGFsbC1yZWNvbW1lbmRzJywnY2hh'
    'cm9uLXN5c3RlbWQnLCdzdHJvbmdzd2FuLXN3YW5jdGwnLCdsaWJzdHJvbmdzd2FuLXN0YW5kYXJkLXBsdWdpbnMnLCdsaWJj'
    'aGFyb24tZXh0cmEtcGx1Z2lucycsJ2lwcm91dGUyJywnbmZ0YWJsZXMnLCdjdXJsJywnb3BlbnNzbCcsJ2NhLWNlcnRpZmlj'
    'YXRlcycsJ2Nvbm50cmFjayddCiAgICAgICAgY29tbWFuZChhcmdzLCB0aW1lb3V0PTMwMCkKICAgIGVsc2U6CiAgICAgICAg'
    'cmFpc2UgUnVudGltZUVycm9yKCfQkNCy0YLQvtC80LDRgtC40YfQtdGB0LrQsNGPINGD0YHRgtCw0L3QvtCy0LrQsCDQutC7'
    '0LjQtdC90YLQsCDQv9C+0LTQtNC10YDQttC40LLQsNC10YIgQXJjaCwgRmVkb3JhINC4IERlYmlhbi9VYnVudHUuJykKICAg'
    'IGlmIG5vdCBjaGFyb25fYmluYXJ5KCkgb3Igbm90IGFsbChzaHV0aWwud2hpY2gocCkgZm9yIHAgaW4gKCdzd2FuY3RsJywn'
    'Y29ubnRyYWNrJykpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0J/QsNC60LXRgiBzdHJvbmdTd2FuINC90LUg0L/R'
    'gNC10LTQvtGB0YLQsNCy0LjQuyDQvdC10L7QsdGF0L7QtNC40LzRi9C1INC/0YDQvtCz0YDQsNC80LzRiy4nKQogICAgZW5z'
    'dXJlX2V2Z3RfYmluYXJ5KCkKCgpkZWYgY2xlYXJfZG5zX21hcHBpbmdzKHByZXZpb3VzX3Zwbj1GYWxzZSk6CiAgICAiIiJG'
    'b3JnZXQgb25seSB0aGlzIG1hbmFnZXIncyBvYnNvbGV0ZSBETlMgTkFULCBuZXZlciBmbHVzaCBhbGwgY29ubmVjdGlvbnMu'
    'CgogICAgUmVtb3ZpbmcgYW4gbmZ0IE5BVCBjaGFpbiBkb2VzIG5vdCByZW1vdmUgZXhpc3RpbmcgY29ubnRyYWNrIHRyYW5z'
    'bGF0aW9ucy4KICAgIEEgcnVubmluZyByZXNvbHZlciBjYW4gcmV1c2UgaXRzIFVEUCBzb2NrZXQgaW5kZWZpbml0ZWx5IGFm'
    'dGVyIGEgVlBOIHN3aXRjaC4KICAgICIiIgogICAgZmlsdGVycyA9IChbJy0tcmVwbHktcG9ydC1zcmMnLCcxODU1MyddIGlm'
    'IHByZXZpb3VzX3ZwbiBlbHNlCiAgICAgICAgICAgICAgIFsnLS1yZXBseS1wb3J0LXNyYycsJzUzJywnLS1kc3QtbmF0Jywn'
    'MS4xLjEuMSddKQogICAgZm9yIHByb3RvY29sIGluICgndWRwJywndGNwJyk6CiAgICAgICAgcmVzdWx0ID0gY29tbWFuZChb'
    'J2Nvbm50cmFjaycsJy1EJywnLWYnLCdpcHY0JywnLXAnLHByb3RvY29sLAogICAgICAgICAgICAgICAgICAgICAgICAgICct'
    'LWRwb3J0JywnNTMnLCpmaWx0ZXJzXSwgY2hlY2s9RmFsc2UsCiAgICAgICAgICAgICAgICAgICAgICAgICBlbnY9eyoqb3Mu'
    'ZW52aXJvbiwnTENfQUxMJzonQyd9KQogICAgICAgIGVtcHR5ID0gcmVzdWx0LnJldHVybmNvZGUgPT0gMSBhbmQgJzAgZmxv'
    'dyBlbnRyaWVzIGhhdmUgYmVlbiBkZWxldGVkJyBpbiByZXN1bHQuc3RkZXJyCiAgICAgICAgaWYgcmVzdWx0LnJldHVybmNv'
    'ZGUgIT0gMCBhbmQgbm90IGVtcHR5OgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Ruc190cmFuc2l0aW9uX2Ns'
    'ZWFudXBfZmFpbGVkJykKCgpkZWYgZnVsbF9ndWFyZF9hY3RpdmUoKToKICAgIHJldHVybiBjb21tYW5kKFsnbmZ0JywnbGlz'
    'dCcsJ3RhYmxlJywnaW5ldCcsRlVMTF9HVUFSRF0sY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMAoKCmRlZiBmdWxsX2Zp'
    'cmV3YWxsKCk6CiAgICBpZiBwb2xpY3kgaXMgbm90IE5vbmU6CiAgICAgICAgc2V0dGluZ3M9cG9saWN5LmFwaS5sb2FkX3Nl'
    'dHRpbmdzKCkKICAgICAgICByZXR1cm4gcG9saWN5LmZpcmV3YWxsKHBvbGljeS5sb2FkKCkscG9saWN5LmxvY2FsX25ldHdv'
    'cmtzKHBoeXNpY2FsX3JvdXRlKCkpLGludChzZXR0aW5nc1sieHJheV91aWQiXSkpCiAgICAjIE1pbmltYWwgZ3VhcmQgdXNl'
    'ZCBieSBpc29sYXRlZCBwcm90b2NvbCB0ZXN0cy4KICAgICMgS2VlcCBsb2NhbCBzdHViIEROUyBvbiBsb29wYmFjay4gRE5B'
    'VCBvZiAxMjcvOCBvbnRvIGEgdmV0aCBmYWlscyBMaW51eCdzCiAgICAjIGxvb3BiYWNrIHJvdXRlIGNoZWNrczsgdXBzdHJl'
    'YW0gcmVzb2x2ZXIgdHJhZmZpYyBzdGlsbCBvYmV5cyB0aGUgZnVsbCBndWFyZC4KICAgIHJldHVybiBmJycndGFibGUgaW5l'
    'dCB7RlVMTF9HVUFSRH0ge3sKIGNoYWluIGRucyB7eyB0eXBlIG5hdCBob29rIG91dHB1dCBwcmlvcml0eSAtMTAxOyBwb2xp'
    'Y3kgYWNjZXB0OwogIGlwIGRhZGRyIDEyNy4wLjAuMC84IHJldHVybgogIGlwIGRhZGRyIHt7IDEuMS4xLjEsIDkuOS45Ljkg'
    'fX0gcmV0dXJuCiAgbWV0YSBuZnByb3RvIGlwdjQgbWV0YSBsNHByb3RvIHt7IHRjcCwgdWRwIH19IHRoIGRwb3J0IDUzIGRu'
    'YXQgaXAgdG8gMS4xLjEuMQogfX0KIGNoYWluIHNvdXJjZSB7eyB0eXBlIG5hdCBob29rIHBvc3Ryb3V0aW5nIHByaW9yaXR5'
    'IHNyY25hdDsgcG9saWN5IGFjY2VwdDsKICBtZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1lICJ7RlVMTF9IT1NUfSIgc25hdCBp'
    'cCB0byAxNzIuMjkuMjQ3LjEKIH19CiBjaGFpbiBvdXRwdXQge3sgdHlwZSBmaWx0ZXIgaG9vayBvdXRwdXQgcHJpb3JpdHkg'
    'LTMwOyBwb2xpY3kgZHJvcDsKICBvaWZuYW1lICJsbyIgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgb2lmbmFtZSAie0ZV'
    'TExfSE9TVH0iIGFjY2VwdAogIGlwIGRhZGRyIDI1NS4yNTUuMjU1LjI1NSB1ZHAgc3BvcnQgNjggdWRwIGRwb3J0IDY3IGFj'
    'Y2VwdAogfX0KIGNoYWluIGZvcndhcmQge3sgdHlwZSBmaWx0ZXIgaG9vayBmb3J3YXJkIHByaW9yaXR5IC0zMDsgcG9saWN5'
    'IGRyb3A7CiAgaWlmbmFtZSAie0hPU1R9IiBpcCBzYWRkciB7Q0xJRU5UfSBpcCBkYWRkciB7eyB7U0VSVkVSfSB9fSB1ZHAg'
    'ZHBvcnQge0lLRV9QT1JUfSBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0iIGlwIHNhZGRyIHtDTElFTlR9IGlwIGRhZGRyIDM4'
    'LjE4MC4xNjQuNjcgdWRwIGRwb3J0IDQ0MyBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0iIGlwIHNhZGRyIHtDTElFTlR9IGlw'
    'IGRhZGRyIDM4LjE4MC4xNjQuNjcgdGNwIGRwb3J0IHt7IDI0NTcxLCAyNDU3OCwgMjQ1ODIgfX0gYWNjZXB0CiAgaWlmbmFt'
    'ZSAie0hPU1R9IiBpcCBzYWRkciB7Q0xJRU5UfSBpcCBkYWRkciAxOTUuMjA5LjIxMS4xNjMgdGNwIGRwb3J0IHt7IDI0NTc5'
    'LCAyNDU4MyB9fSBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0iIGlwIHNhZGRyIHtDTElFTlR9IGlwIGRhZGRyIHt7IHtTRVJW'
    'RVJ9IH19IHRjcCBkcG9ydCA4NDQzIGFjY2VwdAogIG9pZm5hbWUgIntIT1NUfSIgaXAgZGFkZHIge0NMSUVOVH0gY3Qgc3Rh'
    'dGUgZXN0YWJsaXNoZWQscmVsYXRlZCBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1lICJ7RlVMTF9IT1NUfSIg'
    'YWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgaWlmbmFtZSAie0ZVTExfSE9TVH0iIGN0IHN0YXRlIGVzdGFibGlzaGVkLHJl'
    'bGF0ZWQgYWNjZXB0CiB9fQp9fScnJwoKCgpkZWYgcmVmcmVzaF9yZXRhaW5lZF9ndWFyZCgpOgogICAgIiIiTW92ZSBvbmx5'
    'IHRoZSBWUE4gdHJhbnNwb3J0IGV4Y2VwdGlvbiB3aGVuIGFuIGluZ3Jlc3MgZW5kcG9pbnQgY2hhbmdlcy4iIiIKICAgIGlm'
    'IG5vdCBmdWxsX2d1YXJkX2FjdGl2ZSgpOgogICAgICAgIHJldHVybgogICAgcnVsZXMgPSBmdWxsX2ZpcmV3YWxsKCkKICAg'
    'IHJlcGxhY2VtZW50ID0gJ2RlbGV0ZSB0YWJsZSBpbmV0ICcrRlVMTF9HVUFSRCsnXG4nK3J1bGVzCiAgICBjb21tYW5kKFsn'
    'bmZ0JywnLWMnLCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQogICAgIyBQZXJzaXN0IHRoZSBjbG9zZWQgZ3VhcmQgYmVm'
    'b3JlIGNoYW5naW5nIHRoZSBhY3RpdmUgZXhjZXB0aW9uOyBhIGNyYXNoIHN0YXlzIGNsb3NlZC4KICAgIHdyaXRlKFJPT1Qv'
    'J2Z1bGwtZ3VhcmQubmZ0JyxydWxlcykKICAgIGNvbW1hbmQoWyduZnQnLCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQoK'
    'CmRlZiB2aXJ0dWFsX2lwKCk6CiAgICBkYXRhID0ganNvbi5sb2FkcyhpbnNpZGUoWydpcCcsJy1qJywnLTQnLCdhZGRyJ10p'
    'LnN0ZG91dCkKICAgIGlwcyA9IFthWydsb2NhbCddIGZvciBsaW5rIGluIGRhdGEgZm9yIGEgaW4gbGluay5nZXQoJ2FkZHJf'
    'aW5mbycsIFtdKQogICAgICAgICAgIGlmIGlwYWRkcmVzcy5pcF9hZGRyZXNzKGFbJ2xvY2FsJ10pIGluIGlwYWRkcmVzcy5p'
    'cF9uZXR3b3JrKCcxMC43Ny4wLjAvMjQnKV0KICAgIGlmIGxlbihpcHMpICE9IDE6CiAgICAgICAgcmFpc2UgUnVudGltZUVy'
    'cm9yKCd2aXJ0dWFsX2lwX21pc3NpbmcnKQogICAgcmV0dXJuIGlwc1swXQoKCmRlZiBmdWxsX25hbWVzcGFjZShhZGRyZXNz'
    'KToKICAgIHZpcCA9IHZpcnR1YWxfaXAoKQogICAgaWYgbm90IFBhdGgoJy9zeXMvY2xhc3MvbmV0LycrRlVMTF9IT1NUKS5l'
    'eGlzdHMoKToKICAgICAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnYWRkJyxGVUxMX0hPU1QsJ3R5cGUnLCd2ZXRoJywncGVl'
    'cicsJ25hbWUnLEZVTExfUEVFUl0pCiAgICAgICAgY29tbWFuZChbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCduZXRu'
    'cycsTlNdKQogICAgY29tbWFuZChbJ2lwJywnYWRkcicsJ3JlcGxhY2UnLCcxNzIuMjkuMjQ3LjEvMzAnLCdkZXYnLEZVTExf'
    'SE9TVF0pCiAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnc2V0JyxGVUxMX0hPU1QsJ210dScsJzEyODAnLCd1cCddKQogICAg'
    'aW5zaWRlKFsnaXAnLCdhZGRyJywncmVwbGFjZScsJzE3Mi4yOS4yNDcuMi8zMCcsJ2RldicsRlVMTF9QRUVSXSkKICAgIGlu'
    'c2lkZShbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCdtdHUnLCcxMjgwJywndXAnXSkKICAgIGluc2lkZShbJ3N5c2N0'
    'bCcsJy1xdycsJ25ldC5pcHY0LmNvbmYuYWxsLmZvcndhcmRpbmc9MScsJ25ldC5pcHY0LmNvbmYuYWxsLnJwX2ZpbHRlcj0w'
    'J10pCiAgICAjIFN0cm9uZ1N3YW4ncyBjYXRjaC1hbGwgcm91dGUgbXVzdCBub3QgY2FwdHVyZSByZXBsaWVzIHRvIHRoZSBo'
    'b3N0LWZhY2luZyBpbnRlcmZhY2UuCiAgICBpbnNpZGUoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0eScsJzkwJywndG8n'
    'LEZVTExfTkVULCdsb29rdXAnLCdtYWluJ10sY2hlY2s9RmFsc2UpCiAgICBpbnNpZGUoWydpcCcsJ3J1bGUnLCdhZGQnLCdw'
    'cmlvcml0eScsJzkwJywndG8nLEZVTExfTkVULCdsb29rdXAnLCdtYWluJ10pCiAgICBkZWxldGlvbnMgPSAnJwogICAgZm9y'
    'IGZhbWlseSx0YWJsZSBpbiBbKCdpbmV0JywnZXZuX2Z1bGxfZm9yd2FyZCcpLCgnbmV0ZGV2JywnZXZuX2Z1bGxfd2lyZScp'
    'XToKICAgICAgICBpZiBpbnNpZGUoWyduZnQnLCdsaXN0JywndGFibGUnLGZhbWlseSx0YWJsZV0sY2hlY2s9RmFsc2UpLnJl'
    'dHVybmNvZGUgPT0gMDoKICAgICAgICAgICAgZGVsZXRpb25zICs9IGYnZGVsZXRlIHRhYmxlIHtmYW1pbHl9IHt0YWJsZX1c'
    'bicKICAgIHJ1bGVzID0gZGVsZXRpb25zICsgZicnJ3RhYmxlIGluZXQgZXZuX2Z1bGxfZm9yd2FyZCB7ewogY2hhaW4gZm9y'
    'd2FyZCB7eyB0eXBlIGZpbHRlciBob29rIGZvcndhcmQgcHJpb3JpdHkgLTU7IHBvbGljeSBkcm9wOwogIGlpZm5hbWUgIntG'
    'VUxMX1BFRVJ9IiBvaWZuYW1lICJ7UEVFUn0iIGlwIHNhZGRyIDE3Mi4yOS4yNDcuMSBhY2NlcHQKICBpaWZuYW1lIHt7ICJ7'
    'UEVFUn0iLCAibG8iIH19IG9pZm5hbWUgIntGVUxMX1BFRVJ9IiBpcCBkYWRkciAxNzIuMjkuMjQ3LjEgaXBzZWMgaW4gcmVx'
    'aWQge1JFUUlEfSBjdCBzdGF0ZSBlc3RhYmxpc2hlZCxyZWxhdGVkIGFjY2VwdAogfX0KIGNoYWluIG5hdCB7eyB0eXBlIG5h'
    'dCBob29rIHBvc3Ryb3V0aW5nIHByaW9yaXR5IHNyY25hdDsgcG9saWN5IGFjY2VwdDsKICBpcCBzYWRkciAxNzIuMjkuMjQ3'
    'LjEgb2lmbmFtZSAie1BFRVJ9IiBzbmF0IGlwIHRvIHt2aXB9CiB9fQp9fQp0YWJsZSBuZXRkZXYgZXZuX2Z1bGxfd2lyZSB7'
    'ewogY2hhaW4gZWdyZXNzIHt7IHR5cGUgZmlsdGVyIGhvb2sgZWdyZXNzIGRldmljZSAie1BFRVJ9IiBwcmlvcml0eSAwOyBw'
    'b2xpY3kgZHJvcDsKICBldGhlciB0eXBlIGFycCBhY2NlcHQKICBpcCBkYWRkciB7YWRkcmVzc30gdWRwIGRwb3J0IHtBQ1RJ'
    'VkVbJ3BvcnQnXX0gYWNjZXB0CiAgaXAgZGFkZHIgMzguMTgwLjE2NC42NyB0Y3AgZHBvcnQge3sgMjQ1NzEsIDI0NTc4LCAy'
    'NDU4MiB9fSBhY2NlcHQKICBpcCBkYWRkciAxOTUuMjA5LjIxMS4xNjMgdGNwIGRwb3J0IHt7IDI0NTc5LCAyNDU4MyB9fSBh'
    'Y2NlcHQKICBpcCBkYWRkciB7YWRkcmVzc30gdGNwIGRwb3J0IDg0NDMgYWNjZXB0CiB9fQp9fScnJwogICAgaW5zaWRlKFsn'
    'bmZ0JywnLWMnLCctZicsJy0nXSxkYXRhPXJ1bGVzKQogICAgaW5zaWRlKFsnbmZ0JywnLWYnLCctJ10sZGF0YT1ydWxlcykK'
    'ICAgICMgUmVwbGFjZSB0aGUgb3JpZ2luYWwgbGFiIGZvcndhcmQgZHJvcDsgaG9zdCBpbmdyZXNzIHJlbWFpbnMgY29uc3Ry'
    'YWluZWQgYnkgZnVsbF9mb3J3YXJkLgogICAgaW5zaWRlKFsnbmZ0JywnZmx1c2gnLCdjaGFpbicsJ2luZXQnLE5BTUVTUEFD'
    'RV9HVUFSRCwnZm9yd2FyZCddKQogICAgaW5zaWRlKFsnbmZ0JywnYWRkJywncnVsZScsJ2luZXQnLE5BTUVTUEFDRV9HVUFS'
    'RCwnZm9yd2FyZCcsJ2lpZm5hbWUnLEZVTExfUEVFUiwnbWV0YScsJ25mcHJvdG8nLCdpcHY0JywnYWNjZXB0J10pCiAgICBp'
    'bnNpZGUoWyduZnQnLCdhZGQnLCdydWxlJywnaW5ldCcsTkFNRVNQQUNFX0dVQVJELCdmb3J3YXJkJywnb2lmbmFtZScsRlVM'
    'TF9QRUVSLCdpcHNlYycsJ2luJywncmVxaWQnLHN0cihSRVFJRCksJ2N0Jywnc3RhdGUnLCdlc3RhYmxpc2hlZCxyZWxhdGVk'
    'JywnYWNjZXB0J10pCgoKX0VHUkVTU19QUk9CRVMgPSAoJ2h0dHBzOi8vMS4xLjEuMS9jZG4tY2dpL3RyYWNlJywgJ2h0dHBz'
    'Oi8vYXBpLmlwaWZ5Lm9yZycpCl9lZ3Jlc3NfcHJlZmVycmVkID0gMAoKCmRlZiBwYXJzZV9leGl0KGJvZHksIHRyYWNlKToK'
    'ICAgIHZhbHVlcyA9IFtsaW5lWzM6XSBmb3IgbGluZSBpbiBib2R5LnNwbGl0bGluZXMoKSBpZiBsaW5lLnN0YXJ0c3dpdGgo'
    'J2lwPScpXSBpZiB0cmFjZSBlbHNlIFtib2R5LnN0cmlwKCldCiAgICBpZiBsZW4odmFsdWVzKSAhPSAxOgogICAgICAgIHJl'
    'dHVybiBOb25lCiAgICB0cnk6CiAgICAgICAgcmV0dXJuIHN0cihpcGFkZHJlc3MuSVB2NEFkZHJlc3ModmFsdWVzWzBdKSkK'
    'ICAgIGV4Y2VwdCBpcGFkZHJlc3MuQWRkcmVzc1ZhbHVlRXJyb3I6CiAgICAgICAgcmV0dXJuIE5vbmUKCgpkZWYgcHJvYmVf'
    'ZWdyZXNzKHJ1biwgb3JkZXIsIHByb3h5X2FyZ3M9KCkpOgogICAgIiIiUmV0dXJuIHRoZSBmaXJzdCB2ZXJpZmllZCBJUCwg'
    'aW5jbHVkaW5nIGEgd3JvbmcgZXhpdCwgYW5kIGl0cyBwcm9iZSBpbmRleC4iIiIKICAgIGZvciBpbmRleCBpbiBvcmRlcjoK'
    'ICAgICAgICB1cmwgPSBfRUdSRVNTX1BST0JFU1tpbmRleF0KICAgICAgICB0cnk6CiAgICAgICAgICAgIHJlc3VsdCA9IHJ1'
    'bihbJ2N1cmwnLCctNCcsKnByb3h5X2FyZ3MsJy0tZmFpbCcsJy0tc2lsZW50JywnLS1zaG93LWVycm9yJywKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAnLS1jb25uZWN0LXRpbWVvdXQnLCczJywnLS1tYXgtdGltZScsJzUnLCctLW1heC1maWxlc2l6'
    'ZScsJzMyNzY4Jyx1cmxdLHRpbWVvdXQ9NyxjaGVjaz1GYWxzZSkKICAgICAgICBleGNlcHQgKE9TRXJyb3Isc3VicHJvY2Vz'
    'cy5UaW1lb3V0RXhwaXJlZCk6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgaWYgcmVzdWx0LnJldHVybmNvZGUgIT0g'
    'MDoKICAgICAgICAgICAgY29udGludWUKICAgICAgICBvYnNlcnZlZCA9IHBhcnNlX2V4aXQocmVzdWx0LnN0ZG91dCwgaW5k'
    'ZXggPT0gMCkKICAgICAgICBpZiBvYnNlcnZlZCBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmV0dXJuIG9ic2VydmVkLCBp'
    'bmRleAogICAgcmV0dXJuIE5vbmUsIE5vbmUKCgpkZWYgZWdyZXNzX2hlYWx0aCgpOgogICAgZ2xvYmFsIF9lZ3Jlc3NfcHJl'
    'ZmVycmVkCiAgICBvYnNlcnZlZCwgaW5kZXggPSBwcm9iZV9lZ3Jlc3MoaW5zaWRlLCAoX2VncmVzc19wcmVmZXJyZWQsIDEt'
    'X2VncmVzc19wcmVmZXJyZWQpLCAoJy0tbm9wcm94eScsJyonKSkKICAgIGlmIG9ic2VydmVkICE9ICczOC4xODAuMTY0LjY3'
    'JzoKICAgICAgICByZXR1cm4gRmFsc2UKICAgIF9lZ3Jlc3NfcHJlZmVycmVkID0gaW5kZXgKICAgIHJldHVybiBUcnVlCgoK'
    'ZGVmIHNlbGVjdGVkX2hvc3RfZWdyZXNzKCk6CiAgICAjIENoZWNrIHRoZSBob3N0IGNsYXNzaWZpZXIgYW5kIFZQTiByb3V0'
    'ZSB3aXRoIGEgbnVtZXJpYyBIVFRQUyBlbmRwb2ludCBmaXJzdC4KICAgICMgU09DS1MgcmVzb2x2ZXMgdGhlIGZhbGxiYWNr'
    'IGhvc3RuYW1lIGl0c2VsZiwgaW5kZXBlbmRlbnRseSBvZiByZXNvbHYuY29uZi4KICAgIG9ic2VydmVkLCBfID0gcHJvYmVf'
    'ZWdyZXNzKGNvbW1hbmQsICgwLCAxKSwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICgnLS1ub3Byb3h5JywnJywn'
    'LS1zb2NrczUtaG9zdG5hbWUnLCcxMjcuMC4wLjE6MTg1NTQnKSkKICAgIHJldHVybiBvYnNlcnZlZAoKCmRlZiBwYXRoX2hl'
    'YWx0aHkoZGFlbW9uLCBjaGVja19lZ3Jlc3M9VHJ1ZSk6CiAgICAjIFRoZSBwcml2YXRlIGRpYWdub3N0aWMgSFRUUCBjb2xs'
    'ZWN0b3IgaXMgbm90IHBhcnQgb2YgdGhlIFZQTiBkYXRhIHBsYW5lLgogICAgIyBJdHMgb3V0YWdlL3Jlc3RhcnQgbXVzdCBu'
    'b3QgZGlzY2FyZCBhIHdvcmtpbmcgcm91dGUncyB0aHJlZS1sb3NzIGJ1ZGdldC4KICAgIHJldHVybiAoZGFlbW9uLnBvbGwo'
    'KSBpcyBOb25lIGFuZCBpbnN0YWxsZWQoKQogICAgICAgICAgICBhbmQgKFRMU19QUk9DRVNTIGlzIE5vbmUgb3IgVExTX1BS'
    'T0NFU1MucG9sbCgpIGlzIE5vbmUpCiAgICAgICAgICAgIGFuZCAobm90IGNoZWNrX2VncmVzcyBvciBlZ3Jlc3NfaGVhbHRo'
    'KCkpKQoKCmRlZiByZXRpcmVfcHJldmlvdXNfY29ubmVjdGlvbnMoYWRkcmVzc2VzKToKICAgICMgVGhlIGZpcmV3YWxsIGFs'
    'cmVhZHkgYmxvY2tzIG9sZCBub24tZXhlbXB0IGZsb3dzLiBEbyBub3Qga2lsbCBhbGwgc29ja2V0cwogICAgIyBzaGFyaW5n'
    'IGEgcGh5c2ljYWwgc291cmNlIGFkZHJlc3M6IHRoYXQgZGVzdHJveXMgU1NILCBMQU4gYW5kIGFwcCBleGNsdXNpb25zLgog'
    'ICAgIyBPbmx5IHRoaXMgbWFuYWdlcidzIEROUyB0cmFuc2xhdGlvbnMgbmVlZCBleHBsaWNpdCByZXRpcmVtZW50IChoYW5k'
    'bGVkIGFib3ZlKS4KICAgIHJldHVybgoKCmRlZiBzeXN0ZW1fZG5zX2hlYWx0aChyZXNvbHZfY29uZj1QYXRoKCcvZXRjL3Jl'
    'c29sdi5jb25mJykpOgogICAgIyBnZXRhZGRyaW5mby9jdXJsIG1heSB1c2UgbnNzLXJlc29sdmUgb3ZlciBhIFVuaXggc29j'
    'a2V0IGFuZCBtaXNzIGEgYnJva2VuCiAgICAjIFVEUCBzdHViIHVzZWQgYnkgb3RoZXIgYXBwbGljYXRpb25zLiBFeGVyY2lz'
    'ZSByZXNvbHYuY29uZiBpbmRlcGVuZGVudGx5LgogICAgdHJ5OgogICAgICAgIGxpbmVzID0gcmVzb2x2X2NvbmYucmVhZF90'
    'ZXh0KCkuc3BsaXRsaW5lcygpCiAgICBleGNlcHQgKE9TRXJyb3IsIFVuaWNvZGVFcnJvcik6CiAgICAgICAgcmV0dXJuIEZh'
    'bHNlCiAgICBzZXJ2ZXJzID0gW2xpbmUuc3BsaXQoKVsxXSBmb3IgbGluZSBpbiBsaW5lcwogICAgICAgICAgICAgICBpZiBs'
    'aW5lLnNwbGl0KClbOjFdID09IFsnbmFtZXNlcnZlciddIGFuZCBsZW4obGluZS5zcGxpdCgpKSA+PSAyXVs6M10KICAgIGZv'
    'ciBzZXJ2ZXIgaW4gc2VydmVyczoKICAgICAgICB0cnk6CiAgICAgICAgICAgIGZhbWlseSA9IHNvY2tldC5BRl9JTkVUNiBp'
    'ZiBpcGFkZHJlc3MuaXBfYWRkcmVzcyhzZXJ2ZXIpLnZlcnNpb24gPT0gNiBlbHNlIHNvY2tldC5BRl9JTkVUCiAgICAgICAg'
    'ICAgIHRyYW5zYWN0aW9uID0gc2VjcmV0cy50b2tlbl9ieXRlcygyKQogICAgICAgICAgICBxdWVyeSA9IHRyYW5zYWN0aW9u'
    'K2InXHgwMVx4MDBceDAwXHgwMVx4MDBceDAwXHgwMFx4MDBceDAwXHgwMCcKICAgICAgICAgICAgcXVlcnkgKz0gYidceDAz'
    'YXBpXHgwNWlwaWZ5XHgwM29yZ1x4MDBceDAwXHgwMVx4MDBceDAxJwogICAgICAgICAgICB3aXRoIHNvY2tldC5zb2NrZXQo'
    'ZmFtaWx5LCBzb2NrZXQuU09DS19ER1JBTSkgYXMgcmVzb2x2ZXI6CiAgICAgICAgICAgICAgICByZXNvbHZlci5zZXR0aW1l'
    'b3V0KDIpCiAgICAgICAgICAgICAgICByZXNvbHZlci5jb25uZWN0KChzZXJ2ZXIsIDUzKSkKICAgICAgICAgICAgICAgIHJl'
    'c29sdmVyLnNlbmQocXVlcnkpCiAgICAgICAgICAgICAgICBhbnN3ZXIgPSByZXNvbHZlci5yZWN2KDQwOTYpCiAgICAgICAg'
    'ICAgIGlmIChsZW4oYW5zd2VyKSA+PSAxMiBhbmQgYW5zd2VyWzoyXSA9PSB0cmFuc2FjdGlvbiBhbmQKICAgICAgICAgICAg'
    'ICAgICAgICBhbnN3ZXJbMl0gJiAweDgwIGFuZCBhbnN3ZXJbM10gJiAxNSA9PSAwIGFuZAogICAgICAgICAgICAgICAgICAg'
    'IGludC5mcm9tX2J5dGVzKGFuc3dlcls2OjhdLCAnYmlnJykgPiAwKToKICAgICAgICAgICAgICAgIHJldHVybiBUcnVlCiAg'
    'ICAgICAgZXhjZXB0IChPU0Vycm9yLCBWYWx1ZUVycm9yKToKICAgICAgICAgICAgY29udGludWUKICAgIHJldHVybiBGYWxz'
    'ZQoKCmRlZiBzdGFydF9uYW1lc3BhY2VfZG5zKCk6CiAgICAiIiJBIHByaXZhdGUgRE5TIGVuZHBvaW50IHJlYWNoYWJsZSBv'
    'bmx5IG92ZXIgdGhlIGhvc3QvbmFtZXNwYWNlIHZldGguIiIiCiAgICBnbG9iYWwgRE5TX1BST0NFU1MKICAgIGlmIEROU19Q'
    'Uk9DRVNTIGlzIG5vdCBOb25lIGFuZCBETlNfUFJPQ0VTUy5wb2xsKCkgaXMgTm9uZTpyZXR1cm4KICAgIGNmZyA9IHsnbG9n'
    'Jzp7J2xvZ2xldmVsJzond2FybmluZycsJ2FjY2Vzcyc6J25vbmUnfSwKICAgICAgJ2luYm91bmRzJzpbeyd0YWcnOidkbnMt'
    'aW4nLCdsaXN0ZW4nOicxNzIuMjkuMjQ3LjInLCdwb3J0Jzo1MywncHJvdG9jb2wnOidkb2tvZGVtby1kb29yJywKICAgICAg'
    'ICAgICAgICAgICAgICdzZXR0aW5ncyc6eydhZGRyZXNzJzonMS4xLjEuMScsJ3BvcnQnOjUzLCduZXR3b3JrJzondGNwLHVk'
    'cCd9fV0sCiAgICAgICdkbnMnOnsnc2VydmVycyc6WycxLjEuMS4xJywndGNwOi8vOS45LjkuOScsJ2h0dHBzOi8vMS4wLjAu'
    'MS9kbnMtcXVlcnknXSwKICAgICAgICAgICAgICdxdWVyeVN0cmF0ZWd5JzonVXNlSVB2NCcsJ3RhZyc6J2Rucy1lbmdpbmUn'
    'LCdlbmFibGVQYXJhbGxlbFF1ZXJ5JzpUcnVlfSwKICAgICAgJ291dGJvdW5kcyc6W3sndGFnJzond2lyZScsJ3Byb3RvY29s'
    'JzonZnJlZWRvbSd9LAogICAgICAgICAgICAgICAgICAgeyd0YWcnOidkbnMnLCdwcm90b2NvbCc6J2RucycsJ3NldHRpbmdz'
    'Jzp7J3J1bGVzJzpbeydxVHlwZSc6JzEsMjgnLCdhY3Rpb24nOidoaWphY2snfSx7J2FjdGlvbic6J2RpcmVjdCd9XX19XSwK'
    'ICAgICAgJ3JvdXRpbmcnOnsncnVsZXMnOlt7J3R5cGUnOidmaWVsZCcsJ2luYm91bmRUYWcnOlsnZG5zLWluJ10sJ291dGJv'
    'dW5kVGFnJzonZG5zJ30sCiAgICAgICAgICAgICAgICAgICAgICAgICAgeyd0eXBlJzonZmllbGQnLCdpbmJvdW5kVGFnJzpb'
    'J2Rucy1lbmdpbmUnXSwnb3V0Ym91bmRUYWcnOid3aXJlJ31dfX0KICAgIHBhdGg9Uk9PVC8nbmFtZXNwYWNlLWRucy5qc29u'
    'Jzt3cml0ZShwYXRoLGpzb24uZHVtcHMoY2ZnKSkKICAgIGJpbmFyeT0nL29wdC92cG4tbWFuYWdlci9iaW4veHJheScKICAg'
    'IGluc2lkZShbYmluYXJ5LCdydW4nLCctdGVzdCcsJy1jb25maWcnLHBhdGhdKQogICAgRE5TX1BST0NFU1M9c3VicHJvY2Vz'
    'cy5Qb3BlbihbJ2lwJywnbmV0bnMnLCdleGVjJyxOUyxiaW5hcnksJ3J1bicsJy1jb25maWcnLHN0cihwYXRoKV0sCiAgICAg'
    'ICAgc3RkaW49c3VicHJvY2Vzcy5ERVZOVUxMLHN0ZG91dD1zdWJwcm9jZXNzLkRFVk5VTEwsc3RkZXJyPXN1YnByb2Nlc3Mu'
    'REVWTlVMTCkKICAgIGZvciBfIGluIHJhbmdlKDMwKToKICAgICAgICBpZiBETlNfUFJPQ0VTUy5wb2xsKCkgaXMgbm90IE5v'
    'bmU6cmFpc2UgUnVudGltZUVycm9yKCdwcml2YXRlX2Ruc19zdG9wcGVkJykKICAgICAgICBpZiAnMTcyLjI5LjI0Ny4yOjUz'
    'JyBpbiBpbnNpZGUoWydzcycsJy1sbnUnXSxjaGVjaz1GYWxzZSkuc3Rkb3V0OgogICAgICAgICAgICB3cml0ZShQYXRoKCcv'
    'ZXRjL25ldG5zJykvTlMvJ3Jlc29sdi5jb25mJywnbmFtZXNlcnZlciAxNzIuMjkuMjQ3LjJcbm9wdGlvbnMgdGltZW91dDoz'
    'IGF0dGVtcHRzOjJcbicpCiAgICAgICAgICAgIHJldHVybgogICAgICAgIHRpbWUuc2xlZXAoLjEpCiAgICByYWlzZSBSdW50'
    'aW1lRXJyb3IoJ3ByaXZhdGVfZG5zX25vdF9yZWFkeScpCgoKZGVmIHVzZV9yZXNvbHZlcl9maWxlKHBhdGg9UGF0aCgnL2V0'
    'Yy9yZXNvbHYuY29uZicpKToKICAgIGRhdGE9anNvbi5sb2FkcyhmdWxsX3N0YXRlKCkucmVhZF90ZXh0KCkpCiAgICB0YXJn'
    'ZXQ9Uk9PVC8ncmVzb2x2LXZwbi5jb25mJwogICAgaWYgJ3Jlc29sdmVyX29yaWdpbmFsJyBub3QgaW4gZGF0YToKICAgICAg'
    'ICBkYXRhWydyZXNvbHZlcl9vcmlnaW5hbCddPXsnbGluayc6b3MucmVhZGxpbmsocGF0aCkgaWYgcGF0aC5pc19zeW1saW5r'
    'KCkgZWxzZSBOb25lLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICd0ZXh0JzpwYXRoLnJlYWRfdGV4dCgp'
    'IGlmIHBhdGguZXhpc3RzKCkgZWxzZSAnJywKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAnZXhpc3RlZCc6'
    'cGF0aC5leGlzdHMoKSBvciBwYXRoLmlzX3N5bWxpbmsoKX0KICAgIGRhdGFbJ2Ruc19mYWxsYmFjayddPVRydWUKICAgIHdy'
    'aXRlKGZ1bGxfc3RhdGUoKSxqc29uLmR1bXBzKGRhdGEpKQogICAgd3JpdGUodGFyZ2V0LCduYW1lc2VydmVyIDE3Mi4yOS4y'
    'NDcuMlxub3B0aW9ucyB0aW1lb3V0OjMgYXR0ZW1wdHM6MlxuJykKICAgIHRhcmdldC5jaG1vZCgwbzY0NCkKICAgICMgVGhl'
    'IHBhcmVudCBtdXN0IGJlIHRyYXZlcnNhYmxlIGJ5IGFwcGxpY2F0aW9ucy4gU2VjcmV0cyByZW1haW4gcm9vdC1vbmx5Lgog'
    'ICAgIyBQdXQgb25seSB0aGlzIHB1YmxpYyByZXNvbHZlciBmaWxlIG91dHNpZGUgdGhlIGNyZWRlbnRpYWwgZGlyZWN0b3J5'
    'LgogICAgcHVibGljPVBhdGgoJy9ydW4vZXZnZW5pdW0tcmVzb2x2LmNvbmYnKQogICAgcHVibGljLnBhcmVudC5ta2Rpcihw'
    'YXJlbnRzPVRydWUsZXhpc3Rfb2s9VHJ1ZSkKICAgIHdyaXRlKHB1YmxpYyx0YXJnZXQucmVhZF90ZXh0KCksbW9kZT0wbzY0'
    'NCkKICAgIHRlbXBvcmFyeT1wYXRoLndpdGhfbmFtZSgnLmV2Z2VuaXVtLXJlc29sdi5uZXcnKQogICAgdGVtcG9yYXJ5LnVu'
    'bGluayhtaXNzaW5nX29rPVRydWUpO3RlbXBvcmFyeS5zeW1saW5rX3RvKHB1YmxpYykKICAgIG9zLnJlcGxhY2UodGVtcG9y'
    'YXJ5LHBhdGgpCgoKZGVmIHJlc3RvcmVfcmVzb2x2ZXJfZmlsZShkYXRhLHBhdGg9UGF0aCgnL2V0Yy9yZXNvbHYuY29uZicp'
    'KToKICAgIHNhdmVkPWRhdGEuZ2V0KCdyZXNvbHZlcl9vcmlnaW5hbCcpCiAgICBpZiBzYXZlZCBhbmQgcGF0aC5pc19zeW1s'
    'aW5rKCkgYW5kIG9zLnJlYWRsaW5rKHBhdGgpPT0nL3J1bi9ldmdlbml1bS1yZXNvbHYuY29uZic6CiAgICAgICAgdGVtcG9y'
    'YXJ5PXBhdGgud2l0aF9uYW1lKCcuZXZnZW5pdW0tcmVzb2x2LnJlc3RvcmUnKQogICAgICAgIHRlbXBvcmFyeS51bmxpbmso'
    'bWlzc2luZ19vaz1UcnVlKQogICAgICAgIGlmIHNhdmVkWydsaW5rJ10gaXMgbm90IE5vbmU6dGVtcG9yYXJ5LnN5bWxpbmtf'
    'dG8oc2F2ZWRbJ2xpbmsnXSkKICAgICAgICBlbHNlOnRlbXBvcmFyeS53cml0ZV90ZXh0KHNhdmVkWyd0ZXh0J10pO3RlbXBv'
    'cmFyeS5jaG1vZCgwbzY0NCkKICAgICAgICBpZiBzYXZlZC5nZXQoJ2V4aXN0ZWQnLFRydWUpOm9zLnJlcGxhY2UodGVtcG9y'
    'YXJ5LHBhdGgpCiAgICAgICAgZWxzZTpwYXRoLnVubGluaygpO3RlbXBvcmFyeS51bmxpbmsoKQogICAgZWxpZiBub3Qgc2F2'
    'ZWQgYW5kICdkbnNfYmFja3VwJyBpbiBkYXRhOgogICAgICAgIHBhdGgud3JpdGVfdGV4dChkYXRhWydkbnNfYmFja3VwJ10p'
    'CgoKZGVmIHJlY292ZXJfc3lzdGVtX2RucygpOgogICAgZm9yIF8gaW4gcmFuZ2UoMik6CiAgICAgICAgaWYgc3lzdGVtX2Ru'
    'c19oZWFsdGgoKTpyZXR1cm4gVHJ1ZQogICAgICAgIGlmIFNUT1A6cmV0dXJuIEZhbHNlCiAgICAgICAgdGltZS5zbGVlcCgu'
    'MykKICAgIGlmIG5vdCBmdWxsX3N0YXRlKCkuZXhpc3RzKCk6cmV0dXJuIEZhbHNlCiAgICBpZiBwb2xpY3kgaXMgbm90IE5v'
    'bmUgYW5kIHBvbGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSk6cmV0dXJuIEZhbHNlCiAgICAjIFN3aXRjaCBvbmx5IHRo'
    'ZSByZXNvbHZlciBmaWxlIHdlIG93bjsgbmV2ZXIgc3RvcCBhbm90aGVyIFZQTiBvciByZXNvbHZlci4KICAgIHN0YWdlKCdy'
    'ZXBhaXJpbmcnLCfQn9C10YDQtdC60LvRjtGH0LDRjiDQvdC10LjRgdC/0YDQsNCy0L3Ri9C5INGB0LjRgdGC0LXQvNC90YvQ'
    'uSBETlMg0L3QsCDQt9Cw0YnQuNGJ0ZHQvdC90YvQuSDRgNC10LfQtdGA0LIuJyw5MCxhY3RpdmU9RmFsc2UsZXJyb3JfY29k'
    'ZT0nc3lzdGVtX2Ruc19mYWlsZWQnKQogICAgdXNlX3Jlc29sdmVyX2ZpbGUoKQogICAgcmV0dXJuIHN5c3RlbV9kbnNfaGVh'
    'bHRoKCkKCgpkZWYgY2hlY2tfc3lzdGVtX2RucygpOgogICAgaWYgcG9saWN5IGlzIG5vdCBOb25lIGFuZCBwb2xpY3kuaW5j'
    'bHVzaXZlKHBvbGljeS5sb2FkKCkpOgogICAgICAgIGlmIG5vdCBzeXN0ZW1fZG5zX2hlYWx0aCgpOgogICAgICAgICAgICBy'
    'ZXR1cm4gJ9Ch0LjRgdGC0LXQvNC90YvQuSBETlMg0L3QtdC00L7RgdGC0YPQv9C10L0uINCf0YDQuNC70L7QttC10L3QuNGP'
    'INC80L7Qs9GD0YIg0L3QtSDQvtGC0LrRgNGL0LLQsNGC0Ywg0YHQsNC50YLRiyDQv9C+INC40LzQtdC90LguJwogICAgZWxp'
    'ZiBub3QgcmVjb3Zlcl9zeXN0ZW1fZG5zKCk6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdzeXN0ZW1fZG5zX2ZhaWxl'
    'ZCcpCiAgICByZXR1cm4gJycKCgpkZWYgY29ubmVjdGVkX21lc3NhZ2UobGFiZWwsIGRuc193YXJuaW5nKToKICAgIG1lc3Nh'
    'Z2UgPSAn0J/QvtC00LrQu9GO0YfQtdC90L46ICcrbGFiZWwrJy4nCiAgICByZXR1cm4gbWVzc2FnZSsnICcrZG5zX3dhcm5p'
    'bmcgaWYgZG5zX3dhcm5pbmcgZWxzZSBtZXNzYWdlCgoKVFVOTkVMX1NFUlZJQ0UgPSAnJydbVW5pdF0KRGVzY3JpcHRpb249'
    'RXZnZW5pdW0gZnVsbC1kZXZpY2UgRXN0b25pYSBWUE4KQWZ0ZXI9bmV0d29yay50YXJnZXQKU3RhcnRMaW1pdEludGVydmFs'
    'U2VjPTE4MApTdGFydExpbWl0QnVyc3Q9MwpbU2VydmljZV0KVHlwZT1zaW1wbGUKRXhlY1N0YXJ0PS91c3IvbG9jYWwvc2Jp'
    'bi92cG5jdGwge3ByZWZpeH0tdHVubmVsCkV4ZWNTdG9wUG9zdD0vdXNyL2xvY2FsL3NiaW4vdnBuY3RsIHtwcmVmaXh9LXR1'
    'bm5lbC1jbGVhbnVwClRpbWVvdXRTdG9wU2VjPTIwCktpbGxNb2RlPW1peGVkClVNYXNrPTAwNzcKTWVtb3J5TWF4PTI1Nk0K'
    'UmVzdGFydD1vbi1mYWlsdXJlClJlc3RhcnRTZWM9MwonJycKClJFQ09WRVJZX1NFUlZJQ0UgPSAnJydbVW5pdF0KRGVzY3Jp'
    'cHRpb249UmVjb3ZlciBpbnRlcnJ1cHRlZCBFdmdlbml1bSBWUE4gdHVubmVsIHJlc291cmNlcwpEZWZhdWx0RGVwZW5kZW5j'
    'aWVzPW5vCkFmdGVyPWxvY2FsLWZzLnRhcmdldApCZWZvcmU9bmV0d29yay1wcmUudGFyZ2V0IHZwbi14cmF5LnNlcnZpY2UK'
    'W1NlcnZpY2VdClR5cGU9b25lc2hvdApFeGVjU3RhcnQ9L3Vzci9sb2NhbC9zYmluL3ZwbmN0bCB7cHJlZml4fS10dW5uZWwt'
    'Y2xlYW51cApbSW5zdGFsbF0KV2FudGVkQnk9bXVsdGktdXNlci50YXJnZXQKJycnCgpHVUFSRF9TRVJWSUNFID0gJycnW1Vu'
    'aXRdCkRlc2NyaXB0aW9uPUV2Z2VuaXVtIGZ1bGwtZGV2aWNlIGtpbGwgc3dpdGNoCkRlZmF1bHREZXBlbmRlbmNpZXM9bm8K'
    'QWZ0ZXI9bG9jYWwtZnMudGFyZ2V0CkJlZm9yZT1uZXR3b3JrLXByZS50YXJnZXQKW1NlcnZpY2VdClR5cGU9b25lc2hvdApS'
    'ZW1haW5BZnRlckV4aXQ9eWVzCkV4ZWNTdGFydD17bmZ0fSAtZiB7cm9vdH0vZnVsbC1ndWFyZC5uZnQKW0luc3RhbGxdCldh'
    'bnRlZEJ5PW11bHRpLXVzZXIudGFyZ2V0CicnJwoKClVOSVRfVEVNUExBVEVTID0geyd1bml0JzogVFVOTkVMX1NFUlZJQ0Us'
    'ICdyZWNvdmVyeSc6IFJFQ09WRVJZX1NFUlZJQ0UsICdndWFyZCc6IEdVQVJEX1NFUlZJQ0V9CgoKQk9PVF9UQVJHRVQgPSAn'
    'W0luc3RhbGxdXG5XYW50ZWRCeT1tdWx0aS11c2VyLnRhcmdldFxuJwoKCmRlZiB1bml0X3RleHQobGF5b3V0LCByb2xlLCBu'
    'ZnQ9Jy91c3IvYmluL25mdCcsICosIHBhbmljPUZhbHNlKToKICAgIHRlbXBsYXRlID0gVU5JVF9URU1QTEFURVNbcm9sZV0K'
    'ICAgIGlmIGxheW91dCA9PSBMRUdBQ1kgYW5kIHJvbGUgPT0gJ3JlY292ZXJ5JzoKICAgICAgICB0ZW1wbGF0ZSA9IHRlbXBs'
    'YXRlLnJlcGxhY2UoJ2ludGVycnVwdGVkIEV2Z2VuaXVtIFZQTiB0dW5uZWwnLCAnb25seSBpbnRlcnJ1cHRlZCBFdmdlbml1'
    'bSB0dW5uZWwgdGVzdCcpCiAgICBpZiBwYW5pYyBhbmQgcm9sZSA9PSAndW5pdCc6CiAgICAgICAgdGVtcGxhdGUgPSAodGVt'
    'cGxhdGUucmVwbGFjZSgnU3RhcnRMaW1pdEludGVydmFsU2VjPTE4MCcsICdTdGFydExpbWl0SW50ZXJ2YWxTZWM9MCcpCiAg'
    'ICAgICAgICAgICAgICAgICAgLnJlcGxhY2UoJ1Jlc3RhcnQ9b24tZmFpbHVyZScsICdSZXN0YXJ0PWFsd2F5cycpCiAgICAg'
    'ICAgICAgICAgICAgICAgLnJlcGxhY2UoJ1Jlc3RhcnRTZWM9MycsICdSZXN0YXJ0U2VjPTUnKSArIEJPT1RfVEFSR0VUKQog'
    'ICAgcmV0dXJuIHRlbXBsYXRlLmZvcm1hdChwcmVmaXg9bGF5b3V0LmNvbW1hbmRfcHJlZml4LCByb290PWxheW91dC5yb290'
    'LCBuZnQ9bmZ0KQoKCmRlZiBrbm93bl91bml0KGxheW91dCwgcm9sZSwgZGF0YSk6CiAgICBpZiByb2xlID09ICd1bml0JzoK'
    'ICAgICAgICByZXR1cm4gZGF0YSBpbiAoCiAgICAgICAgICAgIHVuaXRfdGV4dChsYXlvdXQsIHJvbGUpLmVuY29kZSgpLAog'
    'ICAgICAgICAgICB1bml0X3RleHQobGF5b3V0LCByb2xlLCBwYW5pYz1UcnVlKS5lbmNvZGUoKSwKICAgICAgICAgICAgKHVu'
    'aXRfdGV4dChsYXlvdXQsIHJvbGUpICsgQk9PVF9UQVJHRVQpLmVuY29kZSgpLCAgIyAwLjYuMQogICAgICAgICkKICAgIGJp'
    'bmFyaWVzID0gKCcvdXNyL2Jpbi9uZnQnLCAnL3Vzci9zYmluL25mdCcsICcvc2Jpbi9uZnQnLCBzaHV0aWwud2hpY2goJ25m'
    'dCcpKQogICAgcmV0dXJuIGFueShkYXRhID09IHVuaXRfdGV4dChsYXlvdXQsIHJvbGUsIG5mdCkuZW5jb2RlKCkgZm9yIG5m'
    'dCBpbiBiaW5hcmllcyBpZiBuZnQpCgoKZGVmIGhhc19sYXlvdXQobGF5b3V0KToKICAgIHBhdGhzID0gKGxheW91dC5yb290'
    'LCBsYXlvdXQuc3RhdGUsIGxheW91dC5ydW50aW1lLCAqKFVOSVRfRElSIC8gZ2V0YXR0cihsYXlvdXQsIHJvbGUpIGZvciBy'
    'b2xlIGluIFVOSVRfVEVNUExBVEVTKSkKICAgIHJldHVybiBhbnkob3MucGF0aC5sZXhpc3RzKHBhdGgpIGZvciBwYXRoIGlu'
    'IHBhdGhzKQoKCmRlZiB0cmFuc2l0aW9uX2xheW91dHMoKToKICAgIHRyeToKICAgICAgICBkaXJlY3Rpb24gPSBMQVlPVVRf'
    'VFJBTlNBQ1RJT04ucmVhZF90ZXh0KCkuc3RyaXAoKQogICAgZXhjZXB0IEZpbGVOb3RGb3VuZEVycm9yOgogICAgICAgIHJl'
    'dHVybiBOb25lCiAgICBpZiBkaXJlY3Rpb24gPT0gJ3VwZ3JhZGUnOgogICAgICAgIHJldHVybiBMRUdBQ1ksIENVUlJFTlQK'
    'ICAgIGlmIGRpcmVjdGlvbiA9PSAncm9sbGJhY2snOgogICAgICAgIHJldHVybiBDVVJSRU5ULCBMRUdBQ1kKICAgIHJhaXNl'
    'IFJ1bnRpbWVFcnJvcign0J3QtdC60L7RgNGA0LXQutGC0L3QsNGPINC30LDQv9C40YHRjCDQviDQv9C10YDQtdC90L7RgdC1'
    'INGE0LDQudC70L7QsiBWUE4uJykKCgpkZWYgc2VsZWN0X2luc3RhbGxlZF9sYXlvdXQoKToKICAgICMgQWxzbyB3b3JrcyBi'
    'ZXR3ZWVuIHRoZSBvbGQgdXBkYXRlciBzd2FwcGluZyAiY3VycmVudCIgYW5kIHN0YXJ0aW5nIG91ciBmaW5hbGl6ZXIuCiAg'
    'ICBwZW5kaW5nID0gdHJhbnNpdGlvbl9sYXlvdXRzKCkKICAgIGlmIHBlbmRpbmc6CiAgICAgICAgc291cmNlLCB0YXJnZXQg'
    'PSBwZW5kaW5nCiAgICAgICAgdXNlX2xheW91dCh0YXJnZXQgaWYgdGFyZ2V0LnJvb3QuaXNfZGlyKCkgYW5kIG5vdCBzb3Vy'
    'Y2Uucm9vdC5leGlzdHMoKSBlbHNlIHNvdXJjZSkKICAgIGVsc2U6CiAgICAgICAgaWYgbm90IExFR0FDWS5yb290LmV4aXN0'
    'cygpIGFuZCBDVVJSRU5ULnJvb3QuaXNfZGlyKCk6CiAgICAgICAgICAgIHVzZV9sYXlvdXQoQ1VSUkVOVCkKICAgICAgICBl'
    'bHNlOgogICAgICAgICAgICB1c2VfbGF5b3V0KExFR0FDWSBpZiBoYXNfbGF5b3V0KExFR0FDWSkgZWxzZSBDVVJSRU5UKQoK'
    'CmRlZiB1bml0X2xpbmtzKG5hbWUpOgogICAgZm9yIGtpbmQgaW4gKCd3YW50cycsICdyZXF1aXJlcycsICd1cGhvbGRzJyk6'
    'CiAgICAgICAgeWllbGQgZnJvbSBVTklUX0RJUi5nbG9iKCcqLicgKyBraW5kICsgJy8nICsgbmFtZSkKCgpkZWYgbGF5b3V0'
    'X2luX3VzZShsYXlvdXQsICosIGNoZWNrX2Rlc3RpbmF0aW9uPUZhbHNlKToKICAgICIiIktlZXAgbGl2ZSB3b3JrZXJzIGFu'
    'ZCByZXRhaW5lZCBmYWlsLWNsb3NlZCBjb25maWd1cmF0aW9ucyB3aXRoIHRoZWlyIG9yaWdpbmFsIG5hbWVzLiIiIgogICAg'
    'aWYgKChsYXlvdXQucm9vdCAvICduZXR3b3JrLmpzb24nKS5leGlzdHMoKSBvciAobGF5b3V0LnJvb3QgLyAnZnVsbC1uZXR3'
    'b3JrLmpzb24nKS5leGlzdHMoKQogICAgICAgICAgICBvciAoUGF0aCgnL3J1bi9uZXRucycpIC8gbGF5b3V0Lm5hbWVzcGFj'
    'ZSkuZXhpc3RzKCkKICAgICAgICAgICAgb3IgKFBhdGgoJy9ldGMvbmV0bnMnKSAvIGxheW91dC5uYW1lc3BhY2UpLmV4aXN0'
    'cygpCiAgICAgICAgICAgIG9yIChQYXRoKCcvc3lzL2NsYXNzL25ldCcpIC8gbGF5b3V0Lmhvc3QpLmV4aXN0cygpCiAgICAg'
    'ICAgICAgIG9yIGFueSh1bml0X2xpbmtzKGxheW91dC5ndWFyZCkpIG9yIGFueSh1bml0X2xpbmtzKGxheW91dC51bml0KSkp'
    'OgogICAgICAgIHJldHVybiBUcnVlCiAgICBpZiBub3QgaGFzX2xheW91dChsYXlvdXQpIGFuZCBub3QgY2hlY2tfZGVzdGlu'
    'YXRpb246CiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBmb3IgbmFtZSBpbiAobGF5b3V0LnVuaXQsIGxheW91dC5ndWFyZCwg'
    'bGF5b3V0LnJlY292ZXJ5KToKICAgICAgICByZXN1bHQgPSBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ3Nob3cnLCAnLXAnLCAn'
    'QWN0aXZlU3RhdGUnLCAnLS12YWx1ZScsIG5hbWVdLCBjaGVjaz1GYWxzZSkKICAgICAgICBzdGF0ZSA9IHJlc3VsdC5zdGRv'
    'dXQuc3RyaXAoKQogICAgICAgIGlmIG5vdCBzdGF0ZToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCfQndC1INGD'
    '0LTQsNC70L7RgdGMINC+0L/RgNC10LTQtdC70LjRgtGMINGB0L7RgdGC0L7Rj9C90LjQtSDRgdC70YPQttCxIFZQTiDQtNC7'
    '0Y8g0L7QsdC90L7QstC70LXQvdC40Y8uINCf0L7QstGC0L7RgNC40YLQtSB2cG4gdXBkYXRlLicpCiAgICAgICAgaWYgc3Rh'
    'dGUgbm90IGluICgnaW5hY3RpdmUnLCAnZmFpbGVkJyk6CiAgICAgICAgICAgIHJldHVybiBUcnVlCiAgICBpZiBub3Qgc2h1'
    'dGlsLndoaWNoKCduZnQnKToKICAgICAgICByZXR1cm4gKFVOSVRfRElSIC8gbGF5b3V0Lmd1YXJkKS5leGlzdHMoKQogICAg'
    'cmVzdWx0ID0gY29tbWFuZChbJ25mdCcsICctaicsICdsaXN0JywgJ3RhYmxlcyddLCBjaGVjaz1GYWxzZSkKICAgIGlmIHJl'
    'c3VsdC5yZXR1cm5jb2RlOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0J3QtSDRg9C00LDQu9C+0YHRjCDQv9GA0L7Q'
    'stC10YDQuNGC0Ywg0YHQvtGF0YDQsNC90ZHQvdC90YvQtSDQv9GA0LDQstC40LvQsCBWUE4uINCf0L7QstGC0L7RgNC40YLQ'
    'tSB2cG4gdXBkYXRlLicpCiAgICB0cnk6CiAgICAgICAgdGFibGVzID0gW3JlY29yZFsndGFibGUnXSBmb3IgcmVjb3JkIGlu'
    'IGpzb24ubG9hZHMocmVzdWx0LnN0ZG91dCBvciAneyJuZnRhYmxlcyI6W119JylbJ25mdGFibGVzJ10gaWYgJ3RhYmxlJyBp'
    'biByZWNvcmRdCiAgICBleGNlcHQgKFZhbHVlRXJyb3IsIEtleUVycm9yLCBUeXBlRXJyb3IpIGFzIGVycm9yOgogICAgICAg'
    'IHJhaXNlIFJ1bnRpbWVFcnJvcign0J3QtSDRg9C00LDQu9C+0YHRjCDQv9GA0L7Rh9C40YLQsNGC0Ywg0YHQv9C40YHQvtC6'
    'INGC0LDQsdC70LjRhiBWUE4g0LTQu9GPINC+0LHQvdC+0LLQu9C10L3QuNGPLicpIGZyb20gZXJyb3IKICAgIHJldHVybiBh'
    'bnkodC5nZXQoJ2ZhbWlseScpID09ICdpbmV0JyBhbmQgdC5nZXQoJ25hbWUnKSBpbiAobGF5b3V0Lmd1YXJkX3RhYmxlLCBs'
    'YXlvdXQuaG9zdF90YWJsZSkgZm9yIHQgaW4gdGFibGVzKQoKCmRlZiBtYW5hZ2VkX3VuaXQocGF0aCwgbGF5b3V0LCByb2xl'
    'KToKICAgIGluZm8gPSBwYXRoLmxzdGF0KCkKICAgIHJldHVybiAoc3RhdC5TX0lTUkVHKGluZm8uc3RfbW9kZSkgYW5kIGlu'
    'Zm8uc3RfdWlkID09IG9zLmdldGV1aWQoKSBhbmQgaW5mby5zdF9ubGluayA9PSAxCiAgICAgICAgICAgIGFuZCBpbmZvLnN0'
    'X3NpemUgPCA0MDk2IGFuZCBrbm93bl91bml0KGxheW91dCwgcm9sZSwgcGF0aC5yZWFkX2J5dGVzKCkpKQoKCmRlZiBjYW5f'
    'bW92ZV9maWxlcyhzb3VyY2UsIHRhcmdldCwgcmVzdW1pbmcpOgogICAgZm9yIG9sZCwgbmV3IGluICgoc291cmNlLnJvb3Qs'
    'IHRhcmdldC5yb290KSwgKHNvdXJjZS5ydW50aW1lLCB0YXJnZXQucnVudGltZSksIChzb3VyY2Uuc3RhdGUsIHRhcmdldC5z'
    'dGF0ZSkpOgogICAgICAgIGlmIG9sZC5pc19zeW1saW5rKCkgb3IgbmV3LmlzX3N5bWxpbmsoKSBvciAob2xkLmV4aXN0cygp'
    'IGFuZCBuZXcuZXhpc3RzKCkpOgogICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgICAgICBpZiBuZXcuZXhpc3RzKCkgYW5k'
    'IG5vdCByZXN1bWluZzoKICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgZm9yIHBhdGggaW4gKG9sZCwgbmV3KToK'
    'ICAgICAgICAgICAgaWYgbm90IHBhdGguZXhpc3RzKCk6CiAgICAgICAgICAgICAgICBjb250aW51ZQogICAgICAgICAgICBp'
    'bmZvID0gcGF0aC5sc3RhdCgpCiAgICAgICAgICAgIGlmIGluZm8uc3RfdWlkICE9IG9zLmdldGV1aWQoKToKICAgICAgICAg'
    'ICAgICAgIHJldHVybiBGYWxzZQogICAgICAgICAgICBpZiBvbGQgPT0gc291cmNlLnN0YXRlOgogICAgICAgICAgICAgICAg'
    'aWYgbm90IHN0YXQuU19JU1JFRyhpbmZvLnN0X21vZGUpIG9yIGluZm8uc3RfbmxpbmsgIT0gMToKICAgICAgICAgICAgICAg'
    'ICAgICByZXR1cm4gRmFsc2UKICAgICAgICAgICAgZWxpZiBub3Qgc3RhdC5TX0lTRElSKGluZm8uc3RfbW9kZSk6CiAgICAg'
    'ICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgIGZvciByb2xlIGluIFVOSVRfVEVNUExBVEVTOgogICAgICAgIG9sZCA9IFVO'
    'SVRfRElSIC8gZ2V0YXR0cihzb3VyY2UsIHJvbGUpCiAgICAgICAgbmV3ID0gVU5JVF9ESVIgLyBnZXRhdHRyKHRhcmdldCwg'
    'cm9sZSkKICAgICAgICBpZiBhbnkob3MucGF0aC5sZXhpc3RzKHVuaXQud2l0aF9uYW1lKHVuaXQubmFtZSArICcuZCcpKSBm'
    'b3IgdW5pdCBpbiAob2xkLCBuZXcpKToKICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgaWYgb3MucGF0aC5sZXhp'
    'c3RzKG9sZCkgYW5kIG5vdCBtYW5hZ2VkX3VuaXQob2xkLCBzb3VyY2UsIHJvbGUpOgogICAgICAgICAgICByZXR1cm4gRmFs'
    'c2UKICAgICAgICBpZiBvcy5wYXRoLmxleGlzdHMobmV3KSBhbmQgbm90IChyZXN1bWluZyBhbmQgbWFuYWdlZF91bml0KG5l'
    'dywgdGFyZ2V0LCByb2xlKSk6CiAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgIGZvciBsaW5rIGluIHVuaXRfbGlu'
    'a3Mob2xkLm5hbWUpOgogICAgICAgICAgICByZXBsYWNlbWVudCA9IGxpbmsud2l0aF9uYW1lKG5ldy5uYW1lKQogICAgICAg'
    'ICAgICBpZiBub3QgbGluay5pc19zeW1saW5rKCkgb3IgbGluay5yZXNvbHZlKCkgIT0gb2xkOgogICAgICAgICAgICAgICAg'
    'cmV0dXJuIEZhbHNlCiAgICAgICAgICAgIGlmIG9zLnBhdGgubGV4aXN0cyhyZXBsYWNlbWVudCkgYW5kIG5vdCAocmVzdW1p'
    'bmcgYW5kIHJlcGxhY2VtZW50LmlzX3N5bWxpbmsoKSBhbmQgcmVwbGFjZW1lbnQucmVzb2x2ZSgpID09IG5ldyk6CiAgICAg'
    'ICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgICAgICBpZiBub3QgcmVzdW1pbmcgYW5kIGFueSh1bml0X2xpbmtzKG5ldy5u'
    'YW1lKSk6CiAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgcmV0dXJuIFRydWUKCgpkZWYgdXBkYXRlX2dlbmVyYXRlZF9w'
    'YXRocyhyb290LCBzb3VyY2UsIHRhcmdldCk6CiAgICAjIFRoZXNlIHRocmVlIHByaXZhdGUgZmlsZXMgYXJlIGdlbmVyYXRl'
    'ZCBieSB0aGlzIGNsaWVudC4gSWRlbnRpdHkgYW5kIGNyZWRlbnRpYWwgZmlsZXMgbW92ZSB1bmNoYW5nZWQuCiAgICByZXBs'
    'YWNlbWVudHMgPSB7CiAgICAgICAgJ3N0cm9uZ3N3YW4uY29uZic6IFsoc3RyKHNvdXJjZS5ydW50aW1lKSArICcvJywgc3Ry'
    'KHRhcmdldC5ydW50aW1lKSArICcvJyldLAogICAgICAgICdjb25uZWN0aW9uLmNvbmYnOiBbKHN0cihzb3VyY2Uucm9vdCkg'
    'KyAnLycsIHN0cih0YXJnZXQucm9vdCkgKyAnLycpLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgKCdcbiAnICsgc291'
    'cmNlLmlrZSArICcgeycsICdcbiAnICsgdGFyZ2V0LmlrZSArICcgeycpLAogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'KCdcbiAgICcgKyBzb3VyY2UuaWtlICsgJy1uZXQgeycsICdcbiAgICcgKyB0YXJnZXQuaWtlICsgJy1uZXQgeycpXSwKICAg'
    'ICAgICAnZnVsbC1ndWFyZC5uZnQnOiBbKCd0YWJsZSBpbmV0ICcgKyBzb3VyY2UuZ3VhcmRfdGFibGUgKyAnIHsnLCAndGFi'
    'bGUgaW5ldCAnICsgdGFyZ2V0Lmd1YXJkX3RhYmxlICsgJyB7JyksCiAgICAgICAgICAgICAgICAgICAgICAgICAgICgnIicg'
    'KyBzb3VyY2UuaG9zdCArICciJywgJyInICsgdGFyZ2V0Lmhvc3QgKyAnIicpXSwKICAgIH0KICAgIGZvciBuYW1lLCBjaGFu'
    'Z2VzIGluIHJlcGxhY2VtZW50cy5pdGVtcygpOgogICAgICAgIHBhdGggPSByb290IC8gbmFtZQogICAgICAgIGlmIHBhdGgu'
    'aXNfc3ltbGluaygpIG9yIG5vdCBwYXRoLmlzX2ZpbGUoKToKICAgICAgICAgICAgY29udGludWUKICAgICAgICBiZWZvcmUg'
    'PSBwYXRoLnJlYWRfdGV4dCgpCiAgICAgICAgYWZ0ZXIgPSBiZWZvcmUKICAgICAgICBmb3Igb2xkLCBuZXcgaW4gY2hhbmdl'
    'czoKICAgICAgICAgICAgYWZ0ZXIgPSBhZnRlci5yZXBsYWNlKG9sZCwgbmV3KQogICAgICAgIGlmIGFmdGVyICE9IGJlZm9y'
    'ZToKICAgICAgICAgICAgd3JpdGUocGF0aCwgYWZ0ZXIpCgoKZGVmIG1vdmVfaWRsZV9sYXlvdXQoc291cmNlLCB0YXJnZXQp'
    'OgogICAgIiIiQ2FsbGVkIHVuZGVyIHRoZSBDTEkgb3BlcmF0aW9uIGxvY2suIEVhY2ggZGlzayBzdGVwIGNhbiByZXN1bWUg'
    'YWZ0ZXIgaW50ZXJydXB0aW9uLiIiIgogICAgcGVuZGluZyA9IHRyYW5zaXRpb25fbGF5b3V0cygpCiAgICBpZiBwZW5kaW5n'
    'IGFuZCBwZW5kaW5nICE9IChzb3VyY2UsIHRhcmdldCk6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCfQo9C20LUg0LLR'
    'i9C/0L7Qu9C90Y/QtdGC0YHRjyDQtNGA0YPQs9C+0Lkg0L/QtdGA0LXQvdC+0YEg0YTQsNC50LvQvtCyIFZQTi4nKQogICAg'
    'aWYgbm90IHBlbmRpbmcgYW5kIG5vdCBoYXNfbGF5b3V0KHNvdXJjZSk6CiAgICAgICAgdXNlX2xheW91dCh0YXJnZXQpCiAg'
    'ICAgICAgcmV0dXJuIFRydWUKICAgIGlmIGxheW91dF9pbl91c2Uoc291cmNlKSBvciBsYXlvdXRfaW5fdXNlKHRhcmdldCwg'
    'Y2hlY2tfZGVzdGluYXRpb249VHJ1ZSk6CiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBpZiBub3QgY2FuX21vdmVfZmlsZXMo'
    'c291cmNlLCB0YXJnZXQsIGJvb2wocGVuZGluZykpOgogICAgICAgIGlmIHBlbmRpbmc6CiAgICAgICAgICAgIHJhaXNlIFJ1'
    'bnRpbWVFcnJvcign0J/QtdGA0LXQvdC+0YEg0L/RgNC40L7RgdGC0LDQvdC+0LLQu9C10L0g0LjQty3Qt9CwINC60L7QvdGE'
    '0LvQuNC60YLQsCDRhNCw0LnQu9C+0LIgVlBOLicpCiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBpZiBub3QgcGVuZGluZzoK'
    'ICAgICAgICB3cml0ZShMQVlPVVRfVFJBTlNBQ1RJT04sICd1cGdyYWRlJyBpZiB0YXJnZXQgPT0gQ1VSUkVOVCBlbHNlICdy'
    'b2xsYmFjaycpCgogICAgZm9yIHJvbGUgaW4gVU5JVF9URU1QTEFURVM6CiAgICAgICAgb2xkID0gVU5JVF9ESVIgLyBnZXRh'
    'dHRyKHNvdXJjZSwgcm9sZSkKICAgICAgICBuZXcgPSBVTklUX0RJUiAvIGdldGF0dHIodGFyZ2V0LCByb2xlKQogICAgICAg'
    'IGlmIG5vdCBvbGQuZXhpc3RzKCk6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgaWYgbm90IG5ldy5leGlzdHMoKToK'
    'ICAgICAgICAgICAgbmZ0ID0gc2h1dGlsLndoaWNoKCduZnQnKSBvciAnL3Vzci9zYmluL25mdCcKICAgICAgICAgICAgcGFu'
    'aWMgPSByb2xlID09ICd1bml0JyBhbmQgb2xkLnJlYWRfYnl0ZXMoKSA9PSB1bml0X3RleHQoc291cmNlLCByb2xlLCBwYW5p'
    'Yz1UcnVlKS5lbmNvZGUoKQogICAgICAgICAgICB3cml0ZShuZXcsIHVuaXRfdGV4dCh0YXJnZXQsIHJvbGUsIG5mdCwgcGFu'
    'aWM9cGFuaWMpLCBtb2RlPTBvNjQ0KQogICAgICAgIGZvciBsaW5rIGluIHVuaXRfbGlua3Mob2xkLm5hbWUpOgogICAgICAg'
    'ICAgICByZXBsYWNlbWVudCA9IGxpbmsud2l0aF9uYW1lKG5ldy5uYW1lKQogICAgICAgICAgICBpZiBub3QgcmVwbGFjZW1l'
    'bnQuaXNfc3ltbGluaygpOgogICAgICAgICAgICAgICAgcmVwbGFjZW1lbnQuc3ltbGlua190byhvcy5wYXRoLnJlbHBhdGgo'
    'bmV3LCBsaW5rLnBhcmVudCkpCiAgICAgICAgICAgIGxpbmsudW5saW5rKCkKICAgICAgICBvbGQudW5saW5rKCkKICAgIGZv'
    'ciBvbGQsIG5ldyBpbiAoKHNvdXJjZS5zdGF0ZSwgdGFyZ2V0LnN0YXRlKSwgKHNvdXJjZS5ydW50aW1lLCB0YXJnZXQucnVu'
    'dGltZSksIChzb3VyY2Uucm9vdCwgdGFyZ2V0LnJvb3QpKToKICAgICAgICBpZiBvbGQuZXhpc3RzKCk6CiAgICAgICAgICAg'
    'IG9sZC5yZW5hbWUobmV3KQogICAgdXBkYXRlX2dlbmVyYXRlZF9wYXRocyh0YXJnZXQucm9vdCwgc291cmNlLCB0YXJnZXQp'
    'CiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ2RhZW1vbi1yZWxvYWQnXSkKICAgIExBWU9VVF9UUkFOU0FDVElPTi51bmxp'
    'bmsoKQogICAgdXNlX2xheW91dCh0YXJnZXQpCiAgICByZXR1cm4gVHJ1ZQoKCmRlZiBmaW5pc2hfbmFtZV90cmFuc2l0aW9u'
    'KCk6CiAgICBwZW5kaW5nID0gdHJhbnNpdGlvbl9sYXlvdXRzKCkKICAgIGlmIHBlbmRpbmc6CiAgICAgICAgaWYgbm90IG1v'
    'dmVfaWRsZV9sYXlvdXQoKnBlbmRpbmcpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cf0LXRgNC10L3QvtGB'
    'INC40LzRkdC9IFZQTiDQtdGJ0ZEg0L3QtSDQt9Cw0LLQtdGA0YjRkdC9LicpCiAgICBlbGlmIExBWU9VVCA9PSBMRUdBQ1k6'
    'CiAgICAgICAgbW92ZV9pZGxlX2xheW91dChMRUdBQ1ksIENVUlJFTlQpCgoKZGVmIG1pZ3JhdGVfdW5pdF9tb2RlcygpOgog'
    'ICAgIiIiTWFrZSBlYXJsaWVyIGdlbmVyYXRlZCBzZXJ2aWNlIGRlc2NyaXB0aW9ucyByZWFkYWJsZSwgaW5jbHVkaW5nIG9u'
    'IGlkbGUgY2xpZW50cy4iIiIKICAgIGZvciByb2xlIGluIFVOSVRfVEVNUExBVEVTOgogICAgICAgIG5hbWUgPSBnZXRhdHRy'
    'KExBWU9VVCwgcm9sZSkKICAgICAgICB0cnk6CiAgICAgICAgICAgIGZkID0gb3Mub3BlbihVTklUX0RJUiAvIG5hbWUsIG9z'
    'Lk9fUkRPTkxZIHwgb3MuT19OT0ZPTExPVyB8IG9zLk9fTk9OQkxPQ0spCiAgICAgICAgZXhjZXB0IE9TRXJyb3IgYXMgZXJy'
    'b3I6CiAgICAgICAgICAgIGlmIGVycm9yLmVycm5vIGluIChlcnJuby5FTk9FTlQsIGVycm5vLkVMT09QKToKICAgICAgICAg'
    'ICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgIHJhaXNlCiAgICAgICAgdHJ5OgogICAgICAgICAgICBpbmZvID0gb3MuZnN0'
    'YXQoZmQpCiAgICAgICAgICAgIGlmIChub3Qgc3RhdC5TX0lTUkVHKGluZm8uc3RfbW9kZSkgb3IgaW5mby5zdF9ubGluayAh'
    'PSAxCiAgICAgICAgICAgICAgICAgICAgb3IgaW5mby5zdF91aWQgIT0gb3MuZ2V0ZXVpZCgpIG9yIHN0YXQuU19JTU9ERShp'
    'bmZvLnN0X21vZGUpICE9IDBvNjAwKToKICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgICMgQSBsb2NhbCBy'
    'ZXBsYWNlbWVudCBtYXkgY29udGFpbiBjcmVkZW50aWFscy4gT25seSBtaWdyYXRlIG91ciBvd24gdGVtcGxhdGVzLgogICAg'
    'ICAgICAgICBpZiBpbmZvLnN0X3NpemUgPCA0MDk2IGFuZCBrbm93bl91bml0KExBWU9VVCwgcm9sZSwgb3MucmVhZChmZCwg'
    'NDA5NikpOgogICAgICAgICAgICAgICAgb3MuZmNobW9kKGZkLCAwbzY0NCkKICAgICAgICBmaW5hbGx5OgogICAgICAgICAg'
    'ICBvcy5jbG9zZShmZCkKCgpkZWYgcGVyc2lzdF9ndWFyZChydWxlcyk6CiAgICAjIEd1YXJkIHBlcnNpc3RlbmNlIHByZWNl'
    'ZGVzIHN3aXRjaGluZy4gQ2xlYW51cCBhZnRlciBhIGNyYXNoIG5ldmVyIG9wZW5zIHRoZSBJbnRlcm5ldC4KICAgIG5mdCA9'
    'IHNodXRpbC53aGljaCgnbmZ0JykKICAgIGlmIG5vdCBuZnQ6CiAgICAgICAgcmFpc2UgRmlsZU5vdEZvdW5kRXJyb3IoJ25m'
    'dCcpCiAgICB3cml0ZShST09ULydmdWxsLWd1YXJkLm5mdCcscnVsZXMpCiAgICB3cml0ZShVTklUX0RJUiAvIEdVQVJEX1VO'
    'SVQsIHVuaXRfdGV4dChMQVlPVVQsICdndWFyZCcsIG5mdCksIG1vZGU9MG82NDQpCiAgICBjb21tYW5kKFsnc3lzdGVtY3Rs'
    'JywnZGFlbW9uLXJlbG9hZCddKQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2VuYWJsZScsR1VBUkRfVU5JVF0pCgoKZGVm'
    'IGNvbmZpZ3VyZV9zeXN0ZW1fZG5zKCk6CiAgICBpZiBub3QgZnVsbF9zdGF0ZSgpLmV4aXN0cygpOnJldHVybgogICAgZGF0'
    'YT1qc29uLmxvYWRzKGZ1bGxfc3RhdGUoKS5yZWFkX3RleHQoKSkKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgcG9s'
    'aWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKToKICAgICAgICByZXN0b3JlX3Jlc29sdmVyX2ZpbGUoZGF0YSkKICAgICAg'
    'ICBpZiBkYXRhLmdldCgnZG5zX21vZGUnKT09J3Jlc29sdmVkX2xpbmsnOgogICAgICAgICAgICBjb21tYW5kKFsncmVzb2x2'
    'ZWN0bCcsJ3JldmVydCcsRlVMTF9IT1NUXSxjaGVjaz1GYWxzZSkKICAgICAgICBkYXRhWydkbnNfbW9kZSddPSdkaXJlY3Qn'
    'CiAgICAgICAgd3JpdGUoZnVsbF9zdGF0ZSgpLGpzb24uZHVtcHMoZGF0YSkpCiAgICAgICAgcmV0dXJuCiAgICBpZiBzaHV0'
    'aWwud2hpY2goJ3Jlc29sdmVjdGwnKSBhbmQgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2lzLWFjdGl2ZScsJy0tcXVpZXQnLCdz'
    'eXN0ZW1kLXJlc29sdmVkJ10sY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMDoKICAgICAgICBkYXRhWydkbnNfbW9kZSdd'
    'PSdyZXNvbHZlZF9saW5rJwogICAgICAgIHdyaXRlKGZ1bGxfc3RhdGUoKSxqc29uLmR1bXBzKGRhdGEpKQogICAgICAgIGNv'
    'bW1hbmQoWydyZXNvbHZlY3RsJywnZG5zJyxGVUxMX0hPU1QsJzE3Mi4yOS4yNDcuMiddKQogICAgICAgIGNvbW1hbmQoWydy'
    'ZXNvbHZlY3RsJywnZG9tYWluJyxGVUxMX0hPU1QsJ34uJ10pCiAgICAgICAgY29tbWFuZChbJ3Jlc29sdmVjdGwnLCdkZWZh'
    'dWx0LXJvdXRlJyxGVUxMX0hPU1QsJ3llcyddKQogICAgICAgIGNvbW1hbmQoWydyZXNvbHZlY3RsJywnZmx1c2gtY2FjaGVz'
    'J10sY2hlY2s9RmFsc2UpCiAgICBlbHNlOgogICAgICAgIHVzZV9yZXNvbHZlcl9maWxlKCkKCgpkZWYgYWN0aXZhdGVfZnVs'
    'bChhZGRyZXNzKToKICAgIG9sZF9hZGRyZXNzZXMgPSBbYVsnbG9jYWwnXSBmb3IgbGluayBpbiBqc29uLmxvYWRzKGNvbW1h'
    'bmQoWydpcCcsJy1qJywnLTQnLCdhZGRyJywnc2hvdycsJ3Njb3BlJywnZ2xvYmFsJ10pLnN0ZG91dCkKICAgICAgICAgICAg'
    'ICAgICAgICAgaWYgbGluay5nZXQoJ2lmbmFtZScpIG5vdCBpbiAoSE9TVCxGVUxMX0hPU1QpCiAgICAgICAgICAgICAgICAg'
    'ICAgIGZvciBhIGluIGxpbmsuZ2V0KCdhZGRyX2luZm8nLFtdKSBpZiBhLmdldCgnc2NvcGUnKSA9PSAnZ2xvYmFsJ10KICAg'
    'IGlmIG5vdCBmdWxsX3N0YXRlKCkuZXhpc3RzKCk6CiAgICAgICAgaWYgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJytGVUxMX0hP'
    'U1QpLmV4aXN0cygpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Z1bGxfaW50ZXJmYWNlX2NvbGxpc2lvbicp'
    'CiAgICAgICAgaWYgY29tbWFuZChbJ2lwJywncm91dGUnLCdzaG93JywndGFibGUnLEZVTExfVEFCTEVdLGNoZWNrPUZhbHNl'
    'KS5zdGRvdXQuc3RyaXAoKToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdmdWxsX3RhYmxlX2NvbGxpc2lvbicp'
    'CiAgICAgICAgaWYgY29tbWFuZChbJ2lwJywncm91dGUnLCdzaG93JywndGFibGUnLEFETUlOX1RBQkxFXSxjaGVjaz1GYWxz'
    'ZSkuc3Rkb3V0LnN0cmlwKCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignYWRtaW5fdGFibGVfY29sbGlzaW9u'
    'JykKICAgICAgICBpZiBhbnkoci5nZXQoJ3ByaW9yaXR5JykgaW4gKDc5LDgwKSBmb3IgciBpbiBqc29uLmxvYWRzKGNvbW1h'
    'bmQoWydpcCcsJy1qJywnLTQnLCdydWxlJ10pLnN0ZG91dCkpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Z1'
    'bGxfcnVsZV9jb2xsaXNpb24nKQogICAgICAgIHdyaXRlKGZ1bGxfc3RhdGUoKSxqc29uLmR1bXBzKHsnYWN0aXZlJzpGYWxz'
    'ZX0pKQogICAgZnVsbF9uYW1lc3BhY2UoYWRkcmVzcykKICAgIHN0YXJ0X25hbWVzcGFjZV9kbnMoKQogICAgIyBWYWxpZGF0'
    'ZSB0aGUgZWdyZXNzIGZpbHRlciBiZWZvcmUgaW50ZXJydXB0aW5nIHRoZSBwcmV2aW91cyBWUE4uCiAgICBpZiBub3QgZWdy'
    'ZXNzX2hlYWx0aCgpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZXN0b25pYV9lZ3Jlc3NfZmFpbGVkJykKICAgIHJ1'
    'bGVzID0gZnVsbF9maXJld2FsbCgpCiAgICAjIFJlcGFpciBtYXkgaW5oZXJpdCBhIGd1YXJkIGZyb20gYW4gb2xkZXIgdmVy'
    'c2lvbi4gUmVwbGFjZSBvdXIgdGFibGUgaW4KICAgICMgb25lIG5mdCB0cmFuc2FjdGlvbiwgc28gZml4ZXMgYXBwbHkgd2l0'
    'aG91dCBvcGVuaW5nIGFuIHVuZ3VhcmRlZCB3aW5kb3cuCiAgICByZXBsYWNlbWVudCA9ICgnZGVsZXRlIHRhYmxlIGluZXQg'
    'JytGVUxMX0dVQVJEKydcbicgaWYgZnVsbF9ndWFyZF9hY3RpdmUoKSBlbHNlICcnKStydWxlcwogICAgY29tbWFuZChbJ25m'
    'dCcsJy1jJywnLWYnLCctJ10sZGF0YT1yZXBsYWNlbWVudCkKICAgIGNvbW1hbmQoWyduZnQnLCctZicsJy0nXSxkYXRhPXJl'
    'cGxhY2VtZW50KQogICAgcGVyc2lzdF9ndWFyZChydWxlcykKICAgICMgVGhpcyBjb21tYW5kIHN0b3BzIG9ubHkgdGhpcyBt'
    'YW5hZ2VyJ3MgcHJldmlvdXMgWHJheSBtb2RlIGFuZCByZW1vdmVzIGl0cyBndWFyZC4KICAgIGNvbW1hbmQoWycvdXNyL2xv'
    'Y2FsL3NiaW4vdnBuY3RsJyxMQVlPVVQuY29tbWFuZF9wcmVmaXgrJy1wYXVzZS1tYWluJ10sdGltZW91dD00MCkKICAgIGNv'
    'bW1hbmQoWydpcCcsJ3JvdXRlJywncmVwbGFjZScsJ3VucmVhY2hhYmxlJywnZGVmYXVsdCcsJ21ldHJpYycsJzMyNzYwJywn'
    'dGFibGUnLEZVTExfVEFCTEVdKQogICAgIyBJbmNsdXNpb24gbW9kZSBuZXZlciBpbnN0YWxscyBhbiBpbnRlcmltIGZ1bGwt'
    'ZGV2aWNlIFZQTiByb3V0ZSwgZXZlbgogICAgIyBkdXJpbmcgcmVjb25uZWN0LiBUaGUgY2xhc3NpZmllciByZXRhaW5zIGl0'
    'cyBUVU4gZGVmYXVsdCBvciBmYWlscyBjbG9zZWQuCiAgICBpZiBwb2xpY3kgaXMgTm9uZSBvciBub3QgcG9saWN5LmluY2x1'
    'c2l2ZShwb2xpY3kubG9hZCgpKToKICAgICAgICBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0Jywn'
    'dmlhJywnMTcyLjI5LjI0Ny4yJywnZGV2JyxGVUxMX0hPU1QsJ21ldHJpYycsJzEwJywndGFibGUnLEZVTExfVEFCTEVdKQog'
    'ICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnODAnLCdsb29rdXAnLEZVTExfVEFCTEVdLGNoZWNr'
    'PUZhbHNlKQogICAgZm9yIHJ1bGUgaW4gKFsncHJpb3JpdHknLCc3OScsJ3RvJyxDTElFTlQrJy8zMicsJ2xvb2t1cCcsJ21h'
    'aW4nXSwKICAgICAgICAgICAgICAgICBbJ3ByaW9yaXR5JywnNzknLCdpaWYnLEZVTExfSE9TVCwnbG9va3VwJywnbWFpbidd'
    'KToKICAgICAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywqcnVsZV0sY2hlY2s9RmFsc2UpCiAgICAgICAgY29tbWFu'
    'ZChbJ2lwJywncnVsZScsJ2FkZCcsKnJ1bGVdKQogICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2FkZCcsJ3ByaW9yaXR5Jywn'
    'ODAnLCdsb29rdXAnLEZVTExfVEFCTEVdKQogICAgY29uZmlndXJlX3N5c3RlbV9kbnMoKQogICAgY2xlYXJfZG5zX21hcHBp'
    'bmdzKHByZXZpb3VzX3Zwbj1UcnVlKQogICAgcmV0aXJlX3ByZXZpb3VzX2Nvbm5lY3Rpb25zKG9sZF9hZGRyZXNzZXMpCiAg'
    'ICBpZiBwb2xpY3kgaXMgbm90IE5vbmU6CiAgICAgICAgcG9saWN5LmFwcGx5KCkKICAgIGRuc193YXJuaW5nID0gY2hlY2tf'
    'c3lzdGVtX2RucygpCiAgICAjIFRlc3QgdGhlIGFjdHVhbCBob3N0IHBhdGggYXMgd2VsbCBhcyBuYW1lc3BhY2UgcHJvYmVz'
    'IGJlZm9yZSBhbm5vdW5jaW5nIGNvbm5lY3RlZC4KICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgcG9saWN5LmluY2x1'
    'c2l2ZShwb2xpY3kubG9hZCgpKToKICAgICAgICBvYnNlcnZlZCA9IHNlbGVjdGVkX2hvc3RfZWdyZXNzKCkKICAgIGVsc2U6'
    'CiAgICAgICAgY2hlY2sgPSBjb21tYW5kKFsnY3VybCcsJy00JywnLS1ub3Byb3h5JywnJyBpZiBwb2xpY3kgaXMgbm90IE5v'
    'bmUgZWxzZSAnKicsJy0tZmFpbCcsJy0tc2lsZW50JywnLS1tYXgtdGltZScsJzEwJywqKFsnLS1zb2NrczUtaG9zdG5hbWUn'
    'LCcxMjcuMC4wLjE6MTg1NTQnXSBpZiBwb2xpY3kgaXMgbm90IE5vbmUgZWxzZSBbXSksJ2h0dHBzOi8vYXBpLmlwaWZ5Lm9y'
    'ZyddLHRpbWVvdXQ9MTIpCiAgICAgICAgb2JzZXJ2ZWQgPSBjaGVjay5zdGRvdXQuc3RyaXAoKQogICAgaWYgb2JzZXJ2ZWQg'
    'IT0gJzM4LjE4MC4xNjQuNjcnOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignaG9zdF9lZ3Jlc3NfZmFpbGVkJykKICAg'
    'IGRhdGE9anNvbi5sb2FkcyhmdWxsX3N0YXRlKCkucmVhZF90ZXh0KCkpCiAgICBkYXRhWydhY3RpdmUnXT1UcnVlCiAgICB3'
    'cml0ZShmdWxsX3N0YXRlKCksanNvbi5kdW1wcyhkYXRhKSkKICAgIHJldHVybiBkbnNfd2FybmluZwoKCmRlZiBjbGVhbnVw'
    'X2Z1bGwocmVsZWFzZT1GYWxzZSk6CiAgICBnbG9iYWwgRE5TX1BST0NFU1MKICAgIGlmIEROU19QUk9DRVNTIGlzIG5vdCBO'
    'b25lIGFuZCBETlNfUFJPQ0VTUy5wb2xsKCkgaXMgTm9uZToKICAgICAgICBETlNfUFJPQ0VTUy50ZXJtaW5hdGUoKQogICAg'
    'ICAgIHRyeTpETlNfUFJPQ0VTUy53YWl0KHRpbWVvdXQ9MykKICAgICAgICBleGNlcHQgc3VicHJvY2Vzcy5UaW1lb3V0RXhw'
    'aXJlZDpETlNfUFJPQ0VTUy5raWxsKCk7RE5TX1BST0NFU1Mud2FpdCgpCiAgICBETlNfUFJPQ0VTUz1Ob25lCiAgICBrZWVw'
    'X2RpcmVjdCA9IG5vdCByZWxlYXNlIGFuZCBwb2xpY3kgaXMgbm90IE5vbmUgYW5kIHBvbGljeS5pbmNsdXNpdmUocG9saWN5'
    'LmxvYWQoKSkKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgbm90IGtlZXBfZGlyZWN0OgogICAgICAgIHBvbGljeS5z'
    'dG9wKHJlbGVhc2U9cmVsZWFzZSkKICAgIGlmIG5vdCBmdWxsX3N0YXRlKCkuZXhpc3RzKCk6CiAgICAgICAgcmV0dXJuCiAg'
    'ICBkYXRhPWpzb24ubG9hZHMoZnVsbF9zdGF0ZSgpLnJlYWRfdGV4dCgpKQogICAgaWYgbm90IGtlZXBfZGlyZWN0OmNvbW1h'
    'bmQoWydpcCcsJ3JvdXRlJywnZGVsJywnZGVmYXVsdCcsJ21ldHJpYycsJzEwJywndGFibGUnLEZVTExfVEFCTEVdLGNoZWNr'
    'PUZhbHNlKQogICAgY29tbWFuZChbJ2lwJywnbGluaycsJ2RlbCcsRlVMTF9IT1NUXSxjaGVjaz1GYWxzZSkKICAgICMgT24g'
    'ZmFpbHVyZTogcmV0YWluIHJvdXRpbmcsIEROUyBhbmQgdGhlIHBlcnNpc3RlbnQgZ3VhcmQgdW50aWwgZXhwbGljaXQgZGlz'
    'Y29ubmVjdC4KICAgIGlmIG5vdCByZWxlYXNlOgogICAgICAgIHJldHVybgogICAgcmVzdG9yZV9yZXNvbHZlcl9maWxlKGRh'
    'dGEpCiAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywncHJpb3JpdHknLCc4MCcsJ2xvb2t1cCcsRlVMTF9UQUJMRV0s'
    'Y2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywncHJpb3JpdHknLCc3OScsJ3RvJyxDTElFTlQr'
    'Jy8zMicsJ2xvb2t1cCcsJ21haW4nXSxjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlv'
    'cml0eScsJzc5JywnaWlmJyxGVUxMX0hPU1QsJ2xvb2t1cCcsJ21haW4nXSxjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydp'
    'cCcsJ3JvdXRlJywnZmx1c2gnLCd0YWJsZScsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpCiAgICBmb3Igc2VydmVyIGluICgn'
    'MTkyLjE2OC4wLjE2MycsICczOC4xODAuMTY0LjY3Jyk6CiAgICAgICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3By'
    'aW9yaXR5JywnNzknLCd0bycsc2VydmVyLCdpcHByb3RvJywndGNwJywnZHBvcnQnLCcyMicsJ2xvb2t1cCcsQURNSU5fVEFC'
    'TEVdLGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2Rpc2FibGUnLCctLW5vdycsR1VBUkRfVU5JVF0s'
    'Y2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnbmZ0JywnZGVsZXRlJywndGFibGUnLCdpbmV0JyxGVUxMX0dVQVJEXSxjaGVj'
    'az1GYWxzZSkKICAgIGNsZWFyX2Ruc19tYXBwaW5ncygpCiAgICBjbGVhcl9kbnNfbWFwcGluZ3MocHJldmlvdXNfdnBuPVRy'
    'dWUpCiAgICBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ2ZsdXNoJywndGFibGUnLEFETUlOX1RBQkxFXSxjaGVjaz1GYWxzZSkK'
    'ICAgIGZ1bGxfc3RhdGUoKS51bmxpbmsoKQogICAgY29tbWFuZChbJ3Jlc29sdmVjdGwnLCdmbHVzaC1jYWNoZXMnXSxjaGVj'
    'az1GYWxzZSkgaWYgc2h1dGlsLndoaWNoKCdyZXNvbHZlY3RsJykgZWxzZSBOb25lCgoKZGVmIGNvbW1hbmQoYXJncywgY2hl'
    'Y2s9VHJ1ZSwgdGltZW91dD0yMCwgZGF0YT1Ob25lLCBlbnY9Tm9uZSk6CiAgICBjcCA9IHN1YnByb2Nlc3MucnVuKFtzdHIo'
    'eCkgZm9yIHggaW4gYXJnc10sIGlucHV0PWRhdGEsIHRleHQ9VHJ1ZSwgY2FwdHVyZV9vdXRwdXQ9VHJ1ZSwKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgdGltZW91dD10aW1lb3V0LCBlbnY9ZW52LCBjaGVjaz1GYWxzZSkKICAgIGlmIGNoZWNrIGFuZCBj'
    'cC5yZXR1cm5jb2RlOgogICAgICAgICMgQXJndW1lbnRzIG1heSBjb250YWluIGEgQ1NSIHBhdGg7IGRvIG5vdCBwcm9wYWdh'
    'dGUgcHJvY2VzcyBvdXRwdXQgdG8gR1VJL2xvZ3MuCiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdjb21tYW5kX2ZhaWxl'
    'ZCcpCiAgICByZXR1cm4gY3AKCgpkZWYgaW5zaWRlKGFyZ3MsICoqa3dhcmdzKToKICAgIHJldHVybiBjb21tYW5kKFsnaXAn'
    'LCAnbmV0bnMnLCAnZXhlYycsIE5TLCAqYXJnc10sICoqa3dhcmdzKQoKCmRlZiB3cml0ZShwYXRoLCB2YWx1ZSwgKiwgbW9k'
    'ZT0wbzYwMCk6CiAgICBwYXRoLnBhcmVudC5ta2RpcihwYXJlbnRzPVRydWUsIG1vZGU9MG83MDAsIGV4aXN0X29rPVRydWUp'
    'CiAgICBmZCwgdGVtcG9yYXJ5ID0gdGVtcGZpbGUubWtzdGVtcChwcmVmaXg9Jy4nICsgcGF0aC5uYW1lICsgJy4nLCBkaXI9'
    'cGF0aC5wYXJlbnQpCiAgICB0cnk6CiAgICAgICAgd2l0aCBvcy5mZG9wZW4oZmQsICd3JykgYXMgc3RyZWFtOgogICAgICAg'
    'ICAgICBzdHJlYW0ud3JpdGUodmFsdWUpCiAgICAgICAgICAgIHN0cmVhbS5mbHVzaCgpCiAgICAgICAgICAgIG9zLmZjaG1v'
    'ZChmZCwgbW9kZSkKICAgICAgICBvcy5yZXBsYWNlKHRlbXBvcmFyeSwgcGF0aCkKICAgIGZpbmFsbHk6CiAgICAgICAgUGF0'
    'aCh0ZW1wb3JhcnkpLnVubGluayhtaXNzaW5nX29rPVRydWUpCgoKZGVmIHNhdmVkKCk6CiAgICB0cnk6CiAgICAgICAgcmV0'
    'dXJuIGpzb24ubG9hZHMoU1RBVEUucmVhZF90ZXh0KCkpCiAgICBleGNlcHQgKE9TRXJyb3IsIFZhbHVlRXJyb3IpOgogICAg'
    'ICAgIHJldHVybiB7fQoKCmRlZiBzdGFnZShwaGFzZSwgbWVzc2FnZSwgcHJvZ3Jlc3MsICoqZmllbGRzKToKICAgIGRhdGEg'
    'PSB7KipzYXZlZCgpLCAncGhhc2UnOiBwaGFzZSwgJ21lc3NhZ2UnOiBtZXNzYWdlLCAncHJvZ3Jlc3MnOiBwcm9ncmVzcywK'
    'ICAgICAgICAgICAgJ3VwZGF0ZWQnOiBpbnQodGltZS50aW1lKCkpLCAnaGVhcnRiZWF0JzogdGltZS5tb25vdG9uaWMoKSwg'
    'KipmaWVsZHN9CiAgICB3cml0ZShTVEFURSwganNvbi5kdW1wcyhkYXRhLCBlbnN1cmVfYXNjaWk9RmFsc2UpKQogICAgaWYg'
    'c3VwcG9ydF9hcGkgaXMgbm90IE5vbmU6CiAgICAgICAgdHJ5OnN1cHBvcnRfYXBpLnJlY29yZChST09ULHdyaXRlLGRhdGEp'
    'CiAgICAgICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsVHlwZUVycm9yKTpwYXNzCgoKZGVmIHNlbGVjdGVkX3JvdXRl'
    'KCk6CiAgICB0cnk6dmFsdWU9anNvbi5sb2FkcygoUk9PVC8nc2VsZWN0aW9uLmpzb24nKS5yZWFkX3RleHQoKSkuZ2V0KCdy'
    'b3V0ZScsJ2F1dG8nKQogICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsQXR0cmlidXRlRXJyb3IpOnZhbHVlPSdhdXRv'
    'JwogICAgcmV0dXJuIHZhbHVlIGlmIHZhbHVlIGluIHsnYXV0bycsKihjWydpZCddIGZvciBjIGluIENBTkRJREFURVMpfSBl'
    'bHNlICdhdXRvJwoKCmRlZiBzZWxlY3Rfcm91dGUodmFsdWUpOgogICAgaWYgdmFsdWUgbm90IGluIHsnYXV0bycsKihjWydp'
    'ZCddIGZvciBjIGluIENBTkRJREFURVMpfTpyYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3Ri9C5INC80LDR'
    'gNGI0YDRg9GCLicpCiAgICB3cml0ZShST09ULydzZWxlY3Rpb24uanNvbicsanNvbi5kdW1wcyh7J3JvdXRlJzp2YWx1ZX0p'
    'KQoKCmRlZiByb3V0ZV9jaG9pY2VzKCk6CiAgICByYW5raW5nPXJhbmtfYXBpLlJhbmtpbmcoUk9PVC8ncmFua2luZy5qc29u'
    'JyxbY1snaWQnXSBmb3IgYyBpbiBDQU5ESURBVEVTXSkgaWYgcmFua19hcGkgZWxzZSBOb25lCiAgICBvcmRlcj1yYW5raW5n'
    'LmNhbmRpZGF0ZXMoKSBpZiByYW5raW5nIGFuZCByYW5raW5nLmxvYWQoKSBlbHNlIFtdCiAgICByZXR1cm4geydzZWxlY3Rl'
    'ZCc6c2VsZWN0ZWRfcm91dGUoKSwnY2hvaWNlcyc6W3snaWQnOmNbJ2lkJ10sJ2xhYmVsJzpjWydsYWJlbCddfSBmb3IgYyBp'
    'biBDQU5ESURBVEVTXSwKICAgICAgICAgICAgJ29yZGVyJzpvcmRlciwnZW50cmllcyc6cmFua2luZy5kYXRhWydlbnRyaWVz'
    'J10gaWYgb3JkZXIgZWxzZSB7fX0KCgpkZWYgc3RhdHVzKCk6CiAgICBkYXRhID0gc2F2ZWQoKQogICAgcnVubmluZyA9IGNv'
    'bW1hbmQoWydzeXN0ZW1jdGwnLCAnaXMtYWN0aXZlJywgJy0tcXVpZXQnLCBVTklUXSwgY2hlY2s9RmFsc2UsIHRpbWVvdXQ9'
    'MikucmV0dXJuY29kZSA9PSAwCiAgICBpZiBkYXRhLmdldCgncGhhc2UnKSA9PSAnY29ubmVjdGVkJyBhbmQgKG5vdCBydW5u'
    'aW5nIG9yIHRpbWUubW9ub3RvbmljKCktZGF0YS5nZXQoJ2hlYXJ0YmVhdCcsIDApID4gOTApOgogICAgICAgIGRhdGEudXBk'
    'YXRlKHBoYXNlPSdpbnRlcnJ1cHRlZCcsIG1lc3NhZ2U9J9Ch0L7QtdC00LjQvdC10L3QuNC1INC+0YHRgtCw0L3QvtCy0LjQ'
    'u9C+0YHRjC4g0J/RgNC+0LLQtdGA0YzRgtC1INGB0L7RgdGC0L7Rj9C90LjQtSDQt9Cw0YnQuNGC0Ysg0Lgg0L3QsNC20LzQ'
    'uNGC0LUgwqvQn9C+0YfQuNC90LjRgtGMwrsuJywgYWN0aXZlPUZhbHNlKQogICAgcHVibGljID0ge2tleTogZGF0YVtrZXld'
    'IGZvciBrZXkgaW4gKCdwaGFzZScsICdtZXNzYWdlJywgJ3Byb2dyZXNzJywgJ2FjdGl2ZScsICd1cGRhdGVkJywgJ21ldHJp'
    'Y3MnLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgJ3Njb3BlJywgJ3NpbmNlJywgJ3JldHJ5Jywg'
    'J2Vycm9yX2NvZGUnLCAncGF0aCcpIGlmIGtleSBpbiBkYXRhfQogICAgdG9rZW5faW5mbyA9IHRva2VuX3N0YXR1cygpCiAg'
    'ICByZXR1cm4geydwaGFzZSc6ICdvZmYnLCAnbWVzc2FnZSc6ICgn0KLQvtC60LXQvSDRgdC+0YXRgNCw0L3RkdC9LiDQndCw'
    '0LbQvNC40YLQtSDCq9Cf0L7QtNC60LvRjtGH0LjRgtGMwrsuJyBpZiB0b2tlbl9pbmZvWydoYXNfdG9rZW4nXSBlbHNlICfQ'
    'ktCy0LXQtNC40YLQtSDQuCDQv9C+0LTRgtCy0LXRgNC00LjRgtC1INGC0L7QutC10L0g0LrQu9C40LXQvdGC0LAuJyksCiAg'
    'ICAgICAgICAgICdwcm9ncmVzcyc6IDAsICdhY3RpdmUnOiBGYWxzZSwgKipwdWJsaWMsICdydW5uaW5nJzogcnVubmluZywg'
    'J3BhbmljJzpwYW5pY19lbmFibGVkKCksCiAgICAgICAgICAgICoqdG9rZW5faW5mbywgKipkZXZpY2Vfc3RhdHVzKCksICdy'
    'b3V0ZXMnOnJvdXRlX2Nob2ljZXMoKSwgJ2lzb2xhdGVkJzogRmFsc2UsICdmdWxsX2RldmljZSc6IHBvbGljeSBpcyBOb25l'
    'IG9yIG5vdCBwb2xpY3kuaW5jbHVzaXZlKHBvbGljeS5sb2FkKCkpLCAnZ3VhcmQnOiBmdWxsX2d1YXJkX2FjdGl2ZSgpLCAn'
    'cHJvdG9jb2wnOiAnSUtFdjIg4oaSINCt0YHRgtC+0L3QuNGPJ30KCgpAY29udGV4dGxpYi5jb250ZXh0bWFuYWdlcgpkZWYg'
    'bmFtZXNwYWNlKCk6CiAgICBiZWZvcmUgPSBvcy5vcGVuKCcvcHJvYy9zZWxmL25zL25ldCcsIG9zLk9fUkRPTkxZKQogICAg'
    'dGFyZ2V0ID0gb3Mub3BlbignL3J1bi9uZXRucy8nK05TLCBvcy5PX1JET05MWSkKICAgIHRyeToKICAgICAgICBvcy5zZXRu'
    'cyh0YXJnZXQsIG9zLkNMT05FX05FV05FVCkKICAgICAgICB5aWVsZAogICAgZmluYWxseToKICAgICAgICBvcy5zZXRucyhi'
    'ZWZvcmUsIG9zLkNMT05FX05FV05FVCkKICAgICAgICBvcy5jbG9zZSh0YXJnZXQpCiAgICAgICAgb3MuY2xvc2UoYmVmb3Jl'
    'KQoKCmRlZiBwaHlzaWNhbF9yb3V0ZSgpOgogICAgcm91dGVzID0ganNvbi5sb2Fkcyhjb21tYW5kKFsnaXAnLCAnLWonLCAn'
    'LTQnLCAncm91dGUnLCAnc2hvdycsICd0YWJsZScsICdtYWluJywgJ2RlZmF1bHQnXSkuc3Rkb3V0KQogICAgY2FuZGlkYXRl'
    'cyA9IFtyIGZvciByIGluIHJvdXRlcyBpZiByLmdldCgnZGV2JykgYW5kCiAgICAgICAgICAgICAgICAgIG5vdCByWydkZXYn'
    'XS5zdGFydHN3aXRoKCgndHVuJywgJ3hyYXknLCAnd2cnLCAnZXZuLScpKV0KICAgIGlmIG5vdCBjYW5kaWRhdGVzOgogICAg'
    'ICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignbm9fcGh5c2ljYWxfcm91dGUnKQogICAgcm91dGUgPSBtaW4oY2FuZGlkYXRlcywg'
    'a2V5PWxhbWJkYSByOiAoMCBpZiByLmdldCgnZ2F0ZXdheScpIGVsc2UgMSwgci5nZXQoJ21ldHJpYycsIDApKSkKICAgIGlm'
    'IG5vdCByZS5mdWxsbWF0Y2gocidbQS1aYS16MC05Xy46LV17MSwxNX0nLCByb3V0ZVsnZGV2J10pOgogICAgICAgIHJhaXNl'
    'IFJ1bnRpbWVFcnJvcignaW52YWxpZF9pbnRlcmZhY2UnKQogICAgaWYgcm91dGUuZ2V0KCdnYXRld2F5Jyk6CiAgICAgICAg'
    'aXBhZGRyZXNzLklQdjRBZGRyZXNzKHJvdXRlWydnYXRld2F5J10pCiAgICByZXR1cm4gcm91dGUKCgpkZWYgaG9zdF9ydWxl'
    'cyhpZmFjZSwgcHJldmlvdXNfZm9yd2FyZD1UcnVlKToKICAgICMgU2NvcGUgZXZlcnkgbmV3IGZvcndhcmRpbmcvTkFUIHJ1'
    'bGUgdG8gb3VyIG9uZSBpbnRlcmZhY2UgYW5kIHRoZSBjb25maWd1cmVkIGluZ3Jlc3MgYWRkcmVzcy4KICAgIHByZXNlcnZl'
    'X2Rpc2FibGVkID0gJycgaWYgcHJldmlvdXNfZm9yd2FyZCBlbHNlICcnJyAgaWlmbmFtZSAid2F5ZHJvaWQwIiBtZXRhIG5m'
    'cHJvdG8gaXB2NCBhY2NlcHQKICBvaWZuYW1lICJ3YXlkcm9pZDAiIG1ldGEgbmZwcm90byBpcHY0IGN0IHN0YXRlIGVzdGFi'
    'bGlzaGVkLHJlbGF0ZWQgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgZHJvcCcnJwogICAgcmV0dXJuIGYnJyd0YWJsZSBp'
    'bmV0IHtORlR9IHt7CiBjaGFpbiBmb3J3YXJkIHt7CiAgdHlwZSBmaWx0ZXIgaG9vayBmb3J3YXJkIHByaW9yaXR5IC0yMDsg'
    'cG9saWN5IGFjY2VwdDsKICBpaWZuYW1lICJ7SE9TVH0iIGlwIGRhZGRyIHt7IHtTRVJWRVJ9IH19IHVkcCBkcG9ydCB7SUtF'
    'X1BPUlR9IGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzguMTgwLjE2NC42'
    'NyB1ZHAgZHBvcnQgNDQzIGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzgu'
    'MTgwLjE2NC42NyB0Y3AgZHBvcnQge3sgMjQ1NzEsIDI0NTc4LCAyNDU4MiB9fSBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0i'
    'IGlwIHNhZGRyIHtDTElFTlR9IGlwIGRhZGRyIDE5NS4yMDkuMjExLjE2MyB0Y3AgZHBvcnQge3sgMjQ1NzksIDI0NTgzIH19'
    'IGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgZGFkZHIge3sge1NFUlZFUn0gfX0gdGNwIGRwb3J0IDg0NDMgYWNjZXB0'
    'CiAgaWlmbmFtZSAie0hPU1R9IiBkcm9wCiAgb2lmbmFtZSAie0hPU1R9IiBpcCBzYWRkciB7eyB7U0VSVkVSfSwgMzguMTgw'
    'LjE2NC42NyB9fSBjdCBzdGF0ZSBlc3RhYmxpc2hlZCxyZWxhdGVkIGFjY2VwdAogIG9pZm5hbWUgIntIT1NUfSIgZHJvcAp7'
    'cHJlc2VydmVfZGlzYWJsZWR9CiB9fQogY2hhaW4gbmF0IHt7CiAgdHlwZSBuYXQgaG9vayBwb3N0cm91dGluZyBwcmlvcml0'
    'eSBzcmNuYXQ7IHBvbGljeSBhY2NlcHQ7CiAgaXAgc2FkZHIge0NMSUVOVH0gb2lmbmFtZSAie2lmYWNlfSIgbWFzcXVlcmFk'
    'ZQogfX0KfX0nJycKCgpkZWYgc2V0dXBfbmV0d29yaygpOgogICAgcm91dGUgPSBwaHlzaWNhbF9yb3V0ZSgpCiAgICAjIFJl'
    'ZnVzZSBuYW1lL2FkZHJlc3MgY29sbGlzaW9ucyByYXRoZXIgdGhhbiByZXB1cnBvc2luZyBhbm90aGVyIGFwcGxpY2F0aW9u'
    'J3MgcmVzb3VyY2VzLgogICAgaWYgUGF0aCgnL3J1bi9uZXRucy8nK05TKS5leGlzdHMoKSBvciBQYXRoKCcvc3lzL2NsYXNz'
    'L25ldC8nK0hPU1QpLmV4aXN0cygpIG9yIChQYXRoKCcvZXRjL25ldG5zJykvTlMpLmV4aXN0cygpOgogICAgICAgIHJhaXNl'
    'IFJ1bnRpbWVFcnJvcigndGVzdF9uYW1lc3BhY2VfZXhpc3RzJykKICAgIGlmIGNvbW1hbmQoWydpcCcsICctNCcsICdyb3V0'
    'ZScsICdzaG93JywgJ3RhYmxlJywgc3RyKFRBQkxFKV0sIGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKToKICAgICAgICBy'
    'YWlzZSBSdW50aW1lRXJyb3IoJ3Rlc3RfdGFibGVfaW5fdXNlJykKICAgIGlmIGFueShORVRXT1JLIGluIGxpbmUgZm9yIGxp'
    'bmUgaW4gY29tbWFuZChbJ2lwJywgJy00JywgJ3JvdXRlJywgJ3Nob3cnLCAndGFibGUnLCAnYWxsJ10pLnN0ZG91dC5zcGxp'
    'dGxpbmVzKCkpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigndGVzdF9uZXR3b3JrX2luX3VzZScpCiAgICBvbGRfZm9y'
    'd2FyZCA9IFBhdGgoJy9wcm9jL3N5cy9uZXQvaXB2NC9pcF9mb3J3YXJkJykucmVhZF90ZXh0KCkuc3RyaXAoKQogICAgIyBS'
    'ZWNvcmQgb3duZXJzaGlwIGJlZm9yZSBjcmVhdGluZyBhbnl0aGluZzogY2xlYW51cCBpcyB2YWxpZCBhZnRlciBldmVyeSBw'
    'YXJ0aWFsIHN0ZXAuCiAgICB1cGxpbmsgPSBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvY29uZicpL3JvdXRlWydkZXYnXS8n'
    'Zm9yd2FyZGluZycKICAgIHdyaXRlKFJPT1QvJ25ldHdvcmsuanNvbicsIGpzb24uZHVtcHMoeydmb3J3YXJkJzogb2xkX2Zv'
    'cndhcmQsICdpbnRlcmZhY2UnOiByb3V0ZVsnZGV2J10sICd1cGxpbmtfZm9yd2FyZCc6IHVwbGluay5yZWFkX3RleHQoKS5z'
    'dHJpcCgpfSkpCiAgICBjb21tYW5kKFsnaXAnLCAnbmV0bnMnLCAnYWRkJywgTlNdKQogICAgd3JpdGUoUGF0aCgnL2V0Yy9u'
    'ZXRucycpL05TLydyZXNvbHYuY29uZicsICduYW1lc2VydmVyIDEuMS4xLjFcbm5hbWVzZXJ2ZXIgOS45LjkuOVxub3B0aW9u'
    'cyB0aW1lb3V0OjIgYXR0ZW1wdHM6MlxuJykKICAgICMgbnNzLXJlc29sdmUgdGFsa3MgdG8gdGhlIGhvc3QgZGFlbW9uIG92'
    'ZXIgYSBVbml4IHNvY2tldCBldmVuIGluc2lkZSBuZXRucy4KICAgIG5zcz1QYXRoKCcvZXRjL25zc3dpdGNoLmNvbmYnKS5y'
    'ZWFkX3RleHQoKQogICAgbnNzPXJlLnN1YihyJ15ob3N0czouKiQnLCAnaG9zdHM6IGZpbGVzIGRucycsIG5zcywgZmxhZ3M9'
    'cmUuTSkKICAgIHdyaXRlKFBhdGgoJy9ldGMvbmV0bnMnKS9OUy8nbnNzd2l0Y2guY29uZicsIG5zcykKICAgIGNvbW1hbmQo'
    'WydpcCcsICdsaW5rJywgJ2FkZCcsIEhPU1QsICd0eXBlJywgJ3ZldGgnLCAncGVlcicsICduYW1lJywgUEVFUl0pCiAgICBj'
    'b21tYW5kKFsnaXAnLCAnbGluaycsICdzZXQnLCBQRUVSLCAnbmV0bnMnLCBOU10pCiAgICBjb21tYW5kKFsnaXAnLCAnYWRk'
    'cicsICdhZGQnLCBHQVRFV0FZKycvMzAnLCAnZGV2JywgSE9TVF0pCiAgICBjb21tYW5kKFsnaXAnLCAnbGluaycsICdzZXQn'
    'LCBIT1NULCAndXAnXSkKICAgIGluc2lkZShbJ2lwJywgJ2FkZHInLCAnYWRkJywgQ0xJRU5UKycvMzAnLCAnZGV2JywgUEVF'
    'Ul0pCiAgICBpbnNpZGUoWydpcCcsICdsaW5rJywgJ3NldCcsIFBFRVIsICd1cCddKQogICAgaW5zaWRlKFsnaXAnLCAnbGlu'
    'aycsICdzZXQnLCAnbG8nLCAndXAnXSkKICAgIGluc2lkZShbJ2lwJywgJ3JvdXRlJywgJ2FkZCcsICdkZWZhdWx0JywgJ3Zp'
    'YScsIEdBVEVXQVldKQogICAgIyBBIHJlY29ubmVjdCBjcmVhdGVzIGEgTkVXIFRDUCBzb2NrZXQgYWZ0ZXIgSUtFIGluc3Rh'
    'bGxzIGl0cyBkZWZhdWx0IHJvdXRlLgogICAgIyBLZWVwIHRoZSByZWxheSBzb2NrZXQgb24gdGhlIG5hbWVzcGFjZSB1cGxp'
    'bmsgd2l0aCB0aGUgcGh5c2ljYWwgdmV0aCBzb3VyY2U7CiAgICAjIG90aGVyd2lzZSBzb3VyY2Ugc2VsZWN0aW9uIGdpdmVz'
    'IGl0IHRoZSBWUE4gVklQIGFuZCB0dW5uZWxzIGl0IGludG8gaXRzZWxmLgogICAgaWYgQUNUSVZFLmdldCgndHJhbnNwb3J0'
    'X2FkZHJlc3MnKToKICAgICAgICBpbnNpZGUoWydpcCcsJ3J1bGUnLCdhZGQnLCdwcmlvcml0eScsJzg5JywndG8nLEFDVElW'
    'RVsndHJhbnNwb3J0X2FkZHJlc3MnXSsnLzMyJywKICAgICAgICAgICAgICAgICdpcHByb3RvJywndGNwJywnZHBvcnQnLHN0'
    'cihBQ1RJVkVbJ3RyYW5zcG9ydF9wb3J0J10pLCdsb29rdXAnLCdtYWluJ10pCiAgICB2aWFfYXJncyA9IFsndmlhJywgcm91'
    'dGVbJ2dhdGV3YXknXV0gaWYgcm91dGUuZ2V0KCdnYXRld2F5JykgZWxzZSBbXQogICAgY29tbWFuZChbJ2lwJywgJ3JvdXRl'
    'JywgJ2FkZCcsICd0YWJsZScsIHN0cihUQUJMRSksICdkZWZhdWx0JywgKnZpYV9hcmdzLCAnZGV2Jywgcm91dGVbJ2Rldidd'
    'XSkKICAgIGZvciBhZGRyZXNzIGluIEVORFBPSU5UUzoKICAgICAgICBjb21tYW5kKFsnaXAnLCAncnVsZScsICdhZGQnLCAn'
    'cHJpb3JpdHknLCBzdHIoUFJJT1JJVFkpLCAnZnJvbScsIENMSUVOVCsnLzMyJywKICAgICAgICAgICAgICAgICAndG8nLCBh'
    'ZGRyZXNzKycvMzInLCAnbG9va3VwJywgc3RyKFRBQkxFKV0pCiAgICBydWxlcyA9IGhvc3RfcnVsZXMocm91dGVbJ2Rldidd'
    'LCBwcmV2aW91c19mb3J3YXJkPW9sZF9mb3J3YXJkID09ICcxJykKICAgIGNvbW1hbmQoWyduZnQnLCAnLWMnLCAnLWYnLCAn'
    'LSddLCBkYXRhPXJ1bGVzKQogICAgY29tbWFuZChbJ25mdCcsICctZicsICctJ10sIGRhdGE9cnVsZXMpCiAgICAjIFBlci1p'
    'bnRlcmZhY2UgZm9yd2FyZGluZyBhdm9pZHMgaXBfZm9yd2FyZCdzIGdsb2JhbCBkZWZhdWx0cyByZXNldC4KICAgIChQYXRo'
    'KCcvcHJvYy9zeXMvbmV0L2lwdjQvY29uZicpL0hPU1QvJ2ZvcndhcmRpbmcnKS53cml0ZV90ZXh0KCcxXG4nKQogICAgdXBs'
    'aW5rLndyaXRlX3RleHQoJzFcbicpCgoKZGVmIGNsZWFudXAoKToKICAgIGNsZWFudXBfZnVsbCgpCiAgICAjIEFuIHVub3du'
    'ZWQgbmFtZXNwYWNlL3RhYmxlIG11c3QgbmV2ZXIgYmUgZGVsZXRlZCBieSBhIGdlbmVyaWMgY2xlYW51cCBjYWxsLgogICAg'
    'aWYgbm90IChST09ULyduZXR3b3JrLmpzb24nKS5leGlzdHMoKToKICAgICAgICByZXR1cm4KICAgIGRhdGEgPSBqc29uLmxv'
    'YWRzKChST09ULyduZXR3b3JrLmpzb24nKS5yZWFkX3RleHQoKSkKICAgIGNvbW1hbmQoWyduZnQnLCAnZGVsZXRlJywgJ3Rh'
    'YmxlJywgJ2luZXQnLCBORlRdLCBjaGVjaz1GYWxzZSkKICAgIGZvciBhZGRyZXNzIGluICgqRU5EUE9JTlRTLCAqTEVHQUNZ'
    'X0VORFBPSU5UUyk6CiAgICAgICAgY29tbWFuZChbJ2lwJywgJ3J1bGUnLCAnZGVsJywgJ3ByaW9yaXR5Jywgc3RyKFBSSU9S'
    'SVRZKSwgJ2Zyb20nLCBDTElFTlQrJy8zMicsCiAgICAgICAgICAgICAgICAgJ3RvJywgYWRkcmVzcysnLzMyJywgJ2xvb2t1'
    'cCcsIHN0cihUQUJMRSldLCBjaGVjaz1GYWxzZSkKICAgIGZvciBhZGRyZXNzIGluIGRhdGEuZ2V0KCdtZWFzdXJlbWVudF9p'
    'cHMnLCBbXSk6CiAgICAgICAgaWYgaXBhZGRyZXNzLmlwX2FkZHJlc3MoYWRkcmVzcykuaXNfZ2xvYmFsOgogICAgICAgICAg'
    'ICBjb21tYW5kKFsnaXAnLCAncnVsZScsICdkZWwnLCAncHJpb3JpdHknLCAnMTExJywgJ2Zyb20nLCBDTElFTlQrJy8zMics'
    'ICd0bycsIGFkZHJlc3MrJy8zMicsICdsb29rdXAnLCBzdHIoVEFCTEUpXSwgY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsn'
    'aXAnLCAncm91dGUnLCAnZmx1c2gnLCAndGFibGUnLCBzdHIoVEFCTEUpXSwgY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsn'
    'aXAnLCAnbmV0bnMnLCAnZGVsJywgTlNdLCBjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsICdsaW5rJywgJ2RlbCcs'
    'IEhPU1RdLCBjaGVjaz1GYWxzZSkKICAgIGlmICd1cGxpbmtfZm9yd2FyZCcgaW4gZGF0YToKICAgICAgICBwYXRoID0gUGF0'
    'aCgnL3Byb2Mvc3lzL25ldC9pcHY0L2NvbmYnKS9kYXRhWydpbnRlcmZhY2UnXS8nZm9yd2FyZGluZycKICAgICAgICBpZiBw'
    'YXRoLmV4aXN0cygpOgogICAgICAgICAgICBwYXRoLndyaXRlX3RleHQoZGF0YVsndXBsaW5rX2ZvcndhcmQnXSsnXG4nKQog'
    'ICAgZWxpZiBkYXRhLmdldCgnZm9yd2FyZCcpID09ICcwJyBhbmQgUGF0aCgnL3Byb2Mvc3lzL25ldC9pcHY0L2lwX2Zvcndh'
    'cmQnKS5yZWFkX3RleHQoKS5zdHJpcCgpID09ICcxJzoKICAgICAgICBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvaXBfZm9y'
    'd2FyZCcpLndyaXRlX3RleHQoJzBcbicpCiAgICAoUGF0aCgnL2V0Yy9uZXRucycpL05TLydyZXNvbHYuY29uZicpLnVubGlu'
    'ayhtaXNzaW5nX29rPVRydWUpCiAgICAoUGF0aCgnL2V0Yy9uZXRucycpL05TLyduc3N3aXRjaC5jb25mJykudW5saW5rKG1p'
    'c3Npbmdfb2s9VHJ1ZSkKICAgIHdpdGggY29udGV4dGxpYi5zdXBwcmVzcyhPU0Vycm9yKToKICAgICAgICAoUGF0aCgnL2V0'
    'Yy9uZXRucycpL05TKS5ybWRpcigpCiAgICAoUk9PVC8nbmV0d29yay5qc29uJykudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkK'
    'CgoKCmRlZiB0bHNfcmVxdWVzdChhZGRyZXNzLCBwYXRoLCBib2R5PU5vbmUsIGNsaWVudD1GYWxzZSwgdGltZW91dD04LCBp'
    'ZGVudGl0eT1TRVJWRVIpOgogICAgY29udGV4dCA9IHNzbC5jcmVhdGVfZGVmYXVsdF9jb250ZXh0KGNhZGF0YT1QSU5ORURf'
    'Q0EpCiAgICBpZiBjbGllbnQ6CiAgICAgICAgY29udGV4dC5sb2FkX2NlcnRfY2hhaW4oc3RyKFJPT1QvJ2NsaWVudC5wZW0n'
    'KSwgc3RyKFJPT1QvJ2NsaWVudC1rZXkucGVtJykpCiAgICBzb2NrID0gc29ja2V0LmNyZWF0ZV9jb25uZWN0aW9uKChhZGRy'
    'ZXNzLCA4NDQzKSwgdGltZW91dD10aW1lb3V0KQogICAgdHJ5OgogICAgICAgIHRscyA9IGNvbnRleHQud3JhcF9zb2NrZXQo'
    'c29jaywgc2VydmVyX2hvc3RuYW1lPWlkZW50aXR5KQogICAgZXhjZXB0IEJhc2VFeGNlcHRpb246CiAgICAgICAgc29jay5j'
    'bG9zZSgpCiAgICAgICAgcmFpc2UKICAgIGNvbm5lY3Rpb24gPSBodHRwLmNsaWVudC5IVFRQQ29ubmVjdGlvbihhZGRyZXNz'
    'LCA4NDQzLCB0aW1lb3V0PXRpbWVvdXQpCiAgICBjb25uZWN0aW9uLnNvY2sgPSB0bHMKICAgIGVuY29kZWQgPSBqc29uLmR1'
    'bXBzKGJvZHksIHNlcGFyYXRvcnM9KCcsJywgJzonKSkuZW5jb2RlKCkgaWYgYm9keSBpcyBub3QgTm9uZSBlbHNlIE5vbmUK'
    'ICAgIHRyeToKICAgICAgICBjb25uZWN0aW9uLnJlcXVlc3QoJ1BPU1QnIGlmIGJvZHkgaXMgbm90IE5vbmUgZWxzZSAnR0VU'
    'JywgcGF0aCwgYm9keT1lbmNvZGVkLAogICAgICAgICAgICAgICAgICAgICAgICAgICBoZWFkZXJzPXsnQ29udGVudC1UeXBl'
    'JzogJ2FwcGxpY2F0aW9uL2pzb24nLCAnQ29ubmVjdGlvbic6ICdjbG9zZSd9KQogICAgICAgIHJlc3BvbnNlID0gY29ubmVj'
    'dGlvbi5nZXRyZXNwb25zZSgpCiAgICAgICAgcmF3ID0gcmVzcG9uc2UucmVhZCgyMDAwMSkKICAgICAgICBpZiByZXNwb25z'
    'ZS5zdGF0dXMgIT0gMjAwIG9yIGxlbihyYXcpID4gMjAwMDA6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigncmVx'
    'dWVzdF9yZWplY3RlZCcpCiAgICAgICAgcmV0dXJuIGpzb24ubG9hZHMocmF3KQogICAgZmluYWxseToKICAgICAgICBjb25u'
    'ZWN0aW9uLmNsb3NlKCkKCgpkZWYgZW5yb2xsKCk6CiAgICB0b2tlbiA9IChST09ULyd0b2tlbicpLnJlYWRfdGV4dCgpLnN0'
    'cmlwKCkKICAgIGlmIG5vdCByZS5mdWxsbWF0Y2goVE9LRU5fUEFUVEVSTiwgdG9rZW4pOgogICAgICAgIHJhaXNlIFJ1bnRp'
    'bWVFcnJvcignaW52YWxpZF90b2tlbicpCiAgICB0cnk6CiAgICAgICAgY2FjaGVkID0ganNvbi5sb2FkcygoUk9PVC8ncHJv'
    'ZmlsZS5qc29uJykucmVhZF90ZXh0KCkpCiAgICAgICAgaWYgKGNhY2hlZC5nZXQoJ2NhJykgPT0gUElOTkVEX0NBIGFuZCBj'
    'YWNoZWQuZ2V0KCdzZXJ2ZXInKSA9PSBTRVJWRVIgYW5kCiAgICAgICAgICAgIHJlLmZ1bGxtYXRjaChyJ2RldmljZS1bYS1m'
    'MC05XXsyNH0nLCBjYWNoZWQuZ2V0KCdpZGVudGl0eScsICcnKSkgYW5kCiAgICAgICAgICAgIGNhY2hlZC5nZXQoJ2VuZHBv'
    'aW50JykgaW4gRU5EUE9JTlRTIGFuZCBjYWNoZWQuZ2V0KCdwaHlzaWNhbF9uZXR3b3JrJykgYW5kCiAgICAgICAgICAgIGNv'
    'bW1hbmQoWydvcGVuc3NsJywgJ3g1MDknLCAnLWluJywgUk9PVC8nY2xpZW50LnBlbScsICctY2hlY2tlbmQnLCBzdHIoNyo4'
    'NjQwMCksICctbm9vdXQnXSwgY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMCk6CiAgICAgICAgICAgIGNvbnRleHQgPSBz'
    'c2wuU1NMQ29udGV4dChzc2wuUFJPVE9DT0xfVExTX0NMSUVOVCkKICAgICAgICAgICAgY29udGV4dC5sb2FkX2NlcnRfY2hh'
    'aW4oc3RyKFJPT1QvJ2NsaWVudC5wZW0nKSwgc3RyKFJPT1QvJ2NsaWVudC1rZXkucGVtJykpCiAgICAgICAgICAgIHJvdXRl'
    'ID0gcGh5c2ljYWxfcm91dGUoKQogICAgICAgICAgICBjdXJyZW50ID0gaGFzaGxpYi5zaGEyNTYoanNvbi5kdW1wcyh7a2V5'
    'OiByb3V0ZS5nZXQoa2V5KSBmb3Iga2V5IGluICgnZGV2JywgJ2dhdGV3YXknLCAncHJlZnNyYycpfSwgc29ydF9rZXlzPVRy'
    'dWUpLmVuY29kZSgpKS5oZXhkaWdlc3QoKQogICAgICAgICAgICBhZGRyZXNzID0gY2FjaGVkWydlbmRwb2ludCddIGlmIGNh'
    'Y2hlZC5nZXQoJ3BoeXNpY2FsX25ldHdvcmsnKSA9PSBjdXJyZW50IGVsc2UgU0VSVkVSCiAgICAgICAgICAgIHJldHVybiBj'
    'YWNoZWRbJ2lkZW50aXR5J10sIGFkZHJlc3MKICAgIGV4Y2VwdCAoT1NFcnJvciwgVmFsdWVFcnJvciwgc3NsLlNTTEVycm9y'
    'KToKICAgICAgICBwYXNzCiAgICBzdGFnZSgndG9rZW4nLCAn0J/QvtC70YPRh9Cw0Y4g0YHQtdGA0YLQuNGE0LjQutCw0YIg'
    '0LTQu9GPINGN0YLQvtCz0L4g0YPRgdGC0YDQvtC50YHRgtCy0LAuJywgMjUpCiAgICBpZiBub3QgKFJPT1QvJ2NsaWVudC1r'
    'ZXkucGVtJykuZXhpc3RzKCk6CiAgICAgICAgY29tbWFuZChbJ29wZW5zc2wnLCAnZ2VucGtleScsICctYWxnb3JpdGhtJywg'
    'J1JTQScsICctcGtleW9wdCcsICdyc2Ffa2V5Z2VuX2JpdHM6MzA3MicsCiAgICAgICAgICAgICAgICAgJy1vdXQnLCBST09U'
    'LydjbGllbnQta2V5LnBlbSddLCB0aW1lb3V0PTMwKQogICAgICAgIChST09ULydjbGllbnQta2V5LnBlbScpLmNobW9kKDBv'
    'NjAwKQogICAgaWYgbm90IChST09ULydkZXZpY2UnKS5leGlzdHMoKToKICAgICAgICB3cml0ZShST09ULydkZXZpY2UnLCBz'
    'ZWNyZXRzLnRva2VuX2hleCgxNikpCiAgICBjb21tYW5kKFsnb3BlbnNzbCcsICdyZXEnLCAnLW5ldycsICcta2V5JywgUk9P'
    'VC8nY2xpZW50LWtleS5wZW0nLCAnLXN1YmonLCAnL0NOPWV2Z2VuaXVtLWRldmljZScsCiAgICAgICAgICAgICAnLW91dCcs'
    'IFJPT1QvJ3JlcXVlc3QucGVtJ10pCiAgICBwYXlsb2FkID0geyd0b2tlbic6IHRva2VuLCAnZGV2aWNlJzogKFJPT1QvJ2Rl'
    'dmljZScpLnJlYWRfdGV4dCgpLnN0cmlwKCksICdjc3InOiAoUk9PVC8ncmVxdWVzdC5wZW0nKS5yZWFkX3RleHQoKX0KICAg'
    'IGxhc3QgPSBOb25lCiAgICBmb3IgYWRkcmVzcyBpbiAoU0VSVkVSLCk6CiAgICAgICAgdHJ5OgogICAgICAgICAgICB3aXRo'
    'IG5hbWVzcGFjZSgpOgogICAgICAgICAgICAgICAgcmVwbHkgPSB0bHNfcmVxdWVzdChhZGRyZXNzLCAnL2Vucm9sbCcsIHBh'
    'eWxvYWQsIHRpbWVvdXQ9NikKICAgICAgICAgICAgcHJvZmlsZSA9IHJlcGx5LmdldCgncHJvZmlsZScsIHt9KQogICAgICAg'
    'ICAgICBpZiByZXBseS5nZXQoJ29rJykgaXMgbm90IFRydWUgb3IgcHJvZmlsZS5nZXQoJ2NhJykgIT0gUElOTkVEX0NBIG9y'
    'IHByb2ZpbGUuZ2V0KCdzZXJ2ZXInKSAhPSBTRVJWRVI6CiAgICAgICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2lu'
    'dmFsaWRfcHJvZmlsZScpCiAgICAgICAgICAgIGlmIG5vdCByZS5mdWxsbWF0Y2gocidkZXZpY2UtW2EtZjAtOV17MjR9Jywg'
    'cHJvZmlsZS5nZXQoJ2lkZW50aXR5JywgJycpKToKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignaW52YWxp'
    'ZF9pZGVudGl0eScpCiAgICAgICAgICAgIHdyaXRlKFJPT1QvJ2NsaWVudC5wZW0nLCBwcm9maWxlWydjZXJ0aWZpY2F0ZSdd'
    'KQogICAgICAgICAgICB3cml0ZShST09ULydjYS5wZW0nLCBQSU5ORURfQ0EpCiAgICAgICAgICAgIHdyaXRlKFJPT1QvJ3g1'
    'MDknLydjbGllbnQucGVtJywgcHJvZmlsZVsnY2VydGlmaWNhdGUnXSkKICAgICAgICAgICAgd3JpdGUoUk9PVC8neDUwOWNh'
    'Jy8nY2EucGVtJywgUElOTkVEX0NBKQogICAgICAgICAgICB3cml0ZShST09ULydwcml2YXRlJy8nY2xpZW50LWtleS5wZW0n'
    'LCAoUk9PVC8nY2xpZW50LWtleS5wZW0nKS5yZWFkX3RleHQoKSkKICAgICAgICAgICAgY29tbWFuZChbJ29wZW5zc2wnLCAn'
    'dmVyaWZ5JywgJy1wdXJwb3NlJywgJ3NzbGNsaWVudCcsICctQ0FmaWxlJywgUk9PVC8nY2EucGVtJywgUk9PVC8nY2xpZW50'
    'LnBlbSddKQogICAgICAgICAgICBjdHggPSBzc2wuU1NMQ29udGV4dChzc2wuUFJPVE9DT0xfVExTX0NMSUVOVCkKICAgICAg'
    'ICAgICAgY3R4LmxvYWRfY2VydF9jaGFpbihzdHIoUk9PVC8nY2xpZW50LnBlbScpLCBzdHIoUk9PVC8nY2xpZW50LWtleS5w'
    'ZW0nKSkKICAgICAgICAgICAgcm91dGUgPSBwaHlzaWNhbF9yb3V0ZSgpCiAgICAgICAgICAgIGZpbmdlcnByaW50ID0gaGFz'
    'aGxpYi5zaGEyNTYoanNvbi5kdW1wcyh7a2V5OiByb3V0ZS5nZXQoa2V5KSBmb3Iga2V5IGluICgnZGV2JywgJ2dhdGV3YXkn'
    'LCAncHJlZnNyYycpfSwgc29ydF9rZXlzPVRydWUpLmVuY29kZSgpKS5oZXhkaWdlc3QoKQogICAgICAgICAgICB3cml0ZShS'
    'T09ULydwcm9maWxlLmpzb24nLCBqc29uLmR1bXBzKHsqKnByb2ZpbGUsICdlbmRwb2ludCc6IGFkZHJlc3MsICdwaHlzaWNh'
    'bF9uZXR3b3JrJzogZmluZ2VycHJpbnR9KSkKICAgICAgICAgICAgcmV0dXJuIHByb2ZpbGVbJ2lkZW50aXR5J10sIGFkZHJl'
    'c3MKICAgICAgICBleGNlcHQgKE9TRXJyb3IsIHNzbC5TU0xFcnJvciwgUnVudGltZUVycm9yKSBhcyBleGM6CiAgICAgICAg'
    'ICAgIGxhc3QgPSBleGMKICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZW5yb2xsbWVudF91bmF2YWlsYWJsZScpIGZyb20gbGFz'
    'dAoKCmRlZiBkYWVtb25fY29uZmlncyhpZGVudGl0eSwgYWRkcmVzcyk6CiAgICBSVU5USU1FLm1rZGlyKG1vZGU9MG83MDAs'
    'IHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIGluY2x1ZGVzID0gJ1xuJy5qb2luKCdpbmNsdWRlICcrc3RyKHAp'
    'IGZvciBwYXR0ZXJuIGluICgnL2V0Yy9zdHJvbmdzd2FuLmQvY2hhcm9uLyouY29uZicsICcvZXRjL3N0cm9uZ3N3YW4vc3Ry'
    'b25nc3dhbi5kL2NoYXJvbi8qLmNvbmYnKQogICAgICAgICAgICAgICAgICAgICAgICAgZm9yIHAgaW4gUGF0aCgnLycpLmds'
    'b2IocGF0dGVybi5sc3RyaXAoJy8nKSkpCiAgICB3cml0ZShST09ULydzdHJvbmdzd2FuLmNvbmYnLCBmJycnY2hhcm9uIHt7'
    'CiBsb2FkX21vZHVsYXIgPSB5ZXMKIGluc3RhbGxfcm91dGVzID0geWVzCiByb3V0aW5nX3RhYmxlID0gNTE4MjIKIHJvdXRp'
    'bmdfdGFibGVfcHJpbyA9IDEwMAogcGx1Z2lucyB7ewp7aW5jbHVkZXN9CiAgdmljaSB7eyBzb2NrZXQgPSB1bml4Oi8ve1JV'
    'TlRJTUV9L2NoYXJvbi52aWNpIH19CiAgcmVzb2x2ZSB7eyBsb2FkID0gbm8gfX0KICBrZXJuZWwtbGliaXBzZWMge3sgbG9h'
    'ZCA9IG5vIH19CiB9fQp9fQpjaGFyb24tc3lzdGVtZCB7eyBqb3VybmFsIHt7IGRlZmF1bHQgPSAwOyBpa2UgPSAxIH19IH19'
    'CicnJykKICAgICMgQWJzb2x1dGUgY3JlZGVudGlhbHMgYXJlIGxvY2FsIHRvIHRoaXMgZGV2aWNlLCBub3Qgc2hhcmVkIGJ5'
    'IHRoZSBhY2NvdW50IHRva2VuLgogICAgd3JpdGUoUk9PVC8nY29ubmVjdGlvbi5jb25mJywgZicnJ2Nvbm5lY3Rpb25zIHt7'
    'CiB7TEFZT1VULmlrZX0ge3sKICB2ZXJzaW9uID0gMgogIHJlbW90ZV9hZGRycyA9IHthZGRyZXNzfQogIHJlbW90ZV9wb3J0'
    'ID0ge0FDVElWRVsncG9ydCddfQogIGxvY2FsX3BvcnQgPSA0NTAwCiAgdmlwcyA9IDAuMC4wLjAKICBwcm9wb3NhbHMgPSBh'
    'ZXMyNTZnY20xNi1wcmZzaGEzODQtZWNwMzg0CiAgZW5jYXAgPSB5ZXMKICBmcmFnbWVudGF0aW9uID0geWVzCiAgbW9iaWtl'
    'ID0geWVzCiAgZHBkX2RlbGF5ID0gMTVzCiAgbG9jYWwge3sgYXV0aCA9IGVhcC10bHM7IGlkID0ge2lkZW50aXR5fTsgZWFw'
    'X2lkID0ge2lkZW50aXR5fTsgY2VydHMgPSB7Uk9PVH0vY2xpZW50LnBlbSB9fQogIHJlbW90ZSB7eyBhdXRoID0gcHVia2V5'
    'OyBpZCA9IHtBQ1RJVkVbJ2lkZW50aXR5J119OyBjYWNlcnRzID0ge1JPT1R9L2NhLnBlbSB9fQogIGNoaWxkcmVuIHt7CiAg'
    'IHtMQVlPVVQuaWtlfS1uZXQge3sKICAgIGxvY2FsX3RzID0gZHluYW1pYwogICAgcmVtb3RlX3RzID0gMC4wLjAuMC8wCiAg'
    'ICByZXFpZCA9IHtSRVFJRH0KICAgIGVzcF9wcm9wb3NhbHMgPSBjaGFjaGEyMHBvbHkxMzA1CiAgICBkcGRfYWN0aW9uID0g'
    'Y2xlYXIKICAgIHN0YXJ0X2FjdGlvbiA9IG5vbmUKICAgfX0KICB9fQogfX0KfX0Kc2VjcmV0cyB7eyBwcml2YXRlLWNsaWVu'
    'dCB7eyBmaWxlID0ge1JPT1R9L2NsaWVudC1rZXkucGVtIH19IH19CicnJykKICAgICMgU3Ryb25nU3dhbiBjb25maWcgdXNl'
    'cyBuZXdsaW5lcywgbm90IHNlbWljb2xvbiBzZXBhcmF0b3JzIChub3JtYWxpemUgY29tcGFjdCBibG9ja3MpLgogICAgZm9y'
    'IG5hbWUgaW4gKCdzdHJvbmdzd2FuLmNvbmYnLCAnY29ubmVjdGlvbi5jb25mJyk6CiAgICAgICAgcGF0aCA9IFJPT1QvbmFt'
    'ZQogICAgICAgIHBhdGgud3JpdGVfdGV4dChwYXRoLnJlYWRfdGV4dCgpLnJlcGxhY2UoJzsgJywgJ1xuJykucmVwbGFjZSgn'
    'eyAnLCAne1xuJykucmVwbGFjZSgnIH0nLCAnXG59JykpCiAgICBydWxlcyA9IGYnJyd0YWJsZSBpbmV0IHtOQU1FU1BBQ0Vf'
    'R1VBUkR9IHt7CiBjaGFpbiBvdXRwdXQge3sKICB0eXBlIGZpbHRlciBob29rIG91dHB1dCBwcmlvcml0eSAtMTA7IHBvbGlj'
    'eSBkcm9wOwogIG9pZm5hbWUgImxvIiBhY2NlcHQKICBpcCBkYWRkciAxMjcuMC4wLjEgdWRwIGRwb3J0IDI0NTczIGFjY2Vw'
    'dAogIG9pZm5hbWUgIntGVUxMX1BFRVJ9IiBpcCBkYWRkciAxNzIuMjkuMjQ3LjEgbWV0YSBsNHByb3RvIHt7IHRjcCwgdWRw'
    'IH19IHRoIHNwb3J0IDUzIGFjY2VwdAogIGlwIGRhZGRyIHthZGRyZXNzfSB1ZHAgZHBvcnQge0FDVElWRVsncG9ydCddfSBh'
    'Y2NlcHQKICBpcCBkYWRkciAzOC4xODAuMTY0LjY3IHRjcCBkcG9ydCB7eyAyNDU3MSwgMjQ1NzgsIDI0NTgyIH19IGFjY2Vw'
    'dAogIGlwIGRhZGRyIDE5NS4yMDkuMjExLjE2MyB0Y3AgZHBvcnQge3sgMjQ1NzksIDI0NTgzIH19IGFjY2VwdAogIG1ldGEg'
    'c2t1aWQgMCBpcCBkYWRkciB7YWRkcmVzc30gdGNwIGRwb3J0IDg0NDMgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgaXBz'
    'ZWMgb3V0IHJlcWlkIHtSRVFJRH0gYWNjZXB0CiB9fQogY2hhaW4gZm9yd2FyZCB7eyB0eXBlIGZpbHRlciBob29rIGZvcndh'
    'cmQgcHJpb3JpdHkgLTEwOyBwb2xpY3kgZHJvcDsgfX0KfX0nJycKICAgIGluc2lkZShbJ25mdCcsICctYycsICctZicsICct'
    'J10sIGRhdGE9cnVsZXMpCiAgICBpbnNpZGUoWyduZnQnLCAnLWYnLCAnLSddLCBkYXRhPXJ1bGVzKQoKCmRlZiBzd2FuX2Nv'
    'bW1hbmQoKmFyZ3MpOgogICAgcmV0dXJuIFsnaXAnLCAnbmV0bnMnLCAnZXhlYycsIE5TLCAnc3dhbmN0bCcsICphcmdzLCAn'
    'LS11cmknLCAndW5peDovLycgKyBzdHIoUlVOVElNRSAvICdjaGFyb24udmljaScpXQoKCmRlZiBzd2FuKCphcmdzLCB0aW1l'
    'b3V0PTE1LCBjaGVjaz1UcnVlKToKICAgIHJldHVybiBjb21tYW5kKHN3YW5fY29tbWFuZCgqYXJncyksIHRpbWVvdXQ9dGlt'
    'ZW91dCwgY2hlY2s9Y2hlY2spCgoKZGVmIGluaXRpYXRlX2lrZSh0aW1lb3V0PTM1KToKICAgICMgS2lsbE1vZGU9bWl4ZWQg'
    'ZGVsaXZlcnMgU0lHVEVSTSB0byB0aGlzIHdvcmtlciBmaXJzdC4gRG8gbm90IHNwZW5kIHRoZQogICAgIyBlbnRpcmUgaGFu'
    'ZHNoYWtlIGRlYWRsaW5lIGluIHN3YW5jdGwgYWZ0ZXIgdGhlIHdvcmtlciBoYXMgYmVlbiBzdG9wcGVkLgogICAgaWYgU1RP'
    'UDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2NhbmNlbGxlZCcpCiAgICBhcmdzID0gc3dhbl9jb21tYW5kKCctLWlu'
    'aXRpYXRlJywgJy0tY2hpbGQnLCBMQVlPVVQuaWtlICsgJy1uZXQnKQogICAgZGVhZGxpbmUgPSB0aW1lLm1vbm90b25pYygp'
    'ICsgdGltZW91dAogICAgcmVxdWVzdCA9IHN1YnByb2Nlc3MuUG9wZW4oYXJncywgc3RkaW49c3VicHJvY2Vzcy5ERVZOVUxM'
    'LCBzdGRvdXQ9c3VicHJvY2Vzcy5ERVZOVUxMLCBzdGRlcnI9c3VicHJvY2Vzcy5ERVZOVUxMKQogICAgdHJ5OgogICAgICAg'
    'IHdoaWxlIG5vdCBTVE9QOgogICAgICAgICAgICByZW1haW5pbmcgPSBkZWFkbGluZSAtIHRpbWUubW9ub3RvbmljKCkKICAg'
    'ICAgICAgICAgaWYgcmVtYWluaW5nIDw9IDA6CiAgICAgICAgICAgICAgICByYWlzZSBzdWJwcm9jZXNzLlRpbWVvdXRFeHBp'
    'cmVkKGFyZ3MsIHRpbWVvdXQpCiAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgIHJlc3VsdCA9IHJlcXVlc3Qud2Fp'
    'dCh0aW1lb3V0PW1pbihyZW1haW5pbmcsIDAuMikpCiAgICAgICAgICAgIGV4Y2VwdCBzdWJwcm9jZXNzLlRpbWVvdXRFeHBp'
    'cmVkOgogICAgICAgICAgICAgICAgY29udGludWUKICAgICAgICAgICAgaWYgU1RPUDoKICAgICAgICAgICAgICAgIGJyZWFr'
    'CiAgICAgICAgICAgIGlmIHJlc3VsdDoKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignY29tbWFuZF9mYWls'
    'ZWQnKQogICAgICAgICAgICByZXR1cm4KICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2NhbmNlbGxlZCcpCiAgICBmaW5h'
    'bGx5OgogICAgICAgICMgT25seSB0aGUgc3luY2hyb25vdXMgcmVxdWVzdCBpcyBvd25lZCBoZXJlLiBzdGFydF9jYW5kaWRh'
    'dGUoKQogICAgICAgICMgb3ducyBjaGFyb24sIGFuZCB0aGUgd29ya2VyIHJldGFpbnMgdGhlIGd1YXJkIGR1cmluZyBpdHMg'
    'Y2xlYW51cC4KICAgICAgICBzdG9wX3Byb2Nlc3MocmVxdWVzdCwgZ3JhY2U9MSkKCgpkZWYgaW5zdGFsbGVkKCk6CiAgICB0'
    'cnk6CiAgICAgICAgcmVzdWx0ID0gc3dhbignLS1saXN0LXNhcycsICctLXJhdycsIHRpbWVvdXQ9MywgY2hlY2s9RmFsc2Up'
    'CiAgICAgICAgcmV0dXJuIHJlc3VsdC5yZXR1cm5jb2RlID09IDAgYW5kICdzdGF0ZT1FU1RBQkxJU0hFRCcgaW4gcmVzdWx0'
    'LnN0ZG91dCBhbmQgJ3N0YXRlPUlOU1RBTExFRCcgaW4gcmVzdWx0LnN0ZG91dAogICAgZXhjZXB0IChPU0Vycm9yLCBzdWJw'
    'cm9jZXNzLlRpbWVvdXRFeHBpcmVkKToKICAgICAgICByZXR1cm4gRmFsc2UKCgpkZWYgaGVhbHRoKCk6CiAgICB3aXRoIG5h'
    'bWVzcGFjZSgpOgogICAgICAgIHJldHVybiB0bHNfcmVxdWVzdChIRUFMVEgsICcvaGVhbHRoJywgY2xpZW50PVRydWUsIGlk'
    'ZW50aXR5PUFDVElWRVsnaWRlbnRpdHknXSwgdGltZW91dD0zKS5nZXQoJ3NlcnZpY2UnKSBpbiAoJ2V2Z2VuaXVtLXZwbics'
    'ICdldmdlbml1bS1zdGFyZml2ZScpCgoKZGVmIGRvd25sb2FkKHNpemU9MTA0ODU3Nik6CiAgICAjIEEgYm91bmRlZCBpbnRl'
    'Z3JpdHkgY2hlY2ssIG5vdCBhIGNsYWltIHRvIGhhdmUgbWVhc3VyZWQgdGhlIElTUCdzIG1heGltdW0gcmF0ZS4KICAgICMg'
    'UHJvdG9jb2wgdjEgdXNlcyB0aGlzIGZpeGVkIHNlZWQgb24gZGVwbG95ZWQgY29sbGVjdG9ycyBhbmQgZWFybGllciBjbGll'
    'bnRzLgogICAgYmxvY2sgPSBoYXNobGliLnNoYWtlXzI1NihiJ2V2Z2VuaXVtLXN0YXJmaXZlLWludGVncml0eS12MScpLmRp'
    'Z2VzdCg2NTUzNikKICAgIGV4cGVjdGVkID0gaGFzaGxpYi5zaGEyNTYoKGJsb2NrKihzaXplLy9sZW4oYmxvY2spKzEpKVs6'
    'c2l6ZV0pLmhleGRpZ2VzdCgpCiAgICBjb250ZXh0ID0gc3NsLmNyZWF0ZV9kZWZhdWx0X2NvbnRleHQoY2FkYXRhPVBJTk5F'
    'RF9DQSkKICAgIGNvbnRleHQubG9hZF9jZXJ0X2NoYWluKHN0cihST09ULydjbGllbnQucGVtJyksIHN0cihST09ULydjbGll'
    'bnQta2V5LnBlbScpKQogICAgd2l0aCBuYW1lc3BhY2UoKToKICAgICAgICBzb2NrID0gc29ja2V0LmNyZWF0ZV9jb25uZWN0'
    'aW9uKChIRUFMVEgsIDg0NDMpLCB0aW1lb3V0PTEwKQogICAgICAgIHRscyA9IGNvbnRleHQud3JhcF9zb2NrZXQoc29jaywg'
    'c2VydmVyX2hvc3RuYW1lPUFDVElWRVsnaWRlbnRpdHknXSkKICAgICAgICBjb25uZWN0aW9uID0gaHR0cC5jbGllbnQuSFRU'
    'UENvbm5lY3Rpb24oSEVBTFRILCA4NDQzLCB0aW1lb3V0PTEwKTsgY29ubmVjdGlvbi5zb2NrID0gdGxzCiAgICAgICAgdHJ5'
    'OgogICAgICAgICAgICBzdGFydCA9IHRpbWUubW9ub3RvbmljKCkKICAgICAgICAgICAgY29ubmVjdGlvbi5yZXF1ZXN0KCdH'
    'RVQnLCAnL2Jsb2I/c2l6ZT0nK3N0cihzaXplKSkKICAgICAgICAgICAgcmVzcG9uc2UgPSBjb25uZWN0aW9uLmdldHJlc3Bv'
    'bnNlKCkKICAgICAgICAgICAgaWYgcmVzcG9uc2Uuc3RhdHVzICE9IDIwMDoKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRp'
    'bWVFcnJvcigndHJhbnNmZXJfaHR0cCcpCiAgICAgICAgICAgIGRpZ2VzdCA9IGhhc2hsaWIuc2hhMjU2KCk7IHJlY2VpdmVk'
    'ID0gMAogICAgICAgICAgICB3aGlsZSByZWNlaXZlZCA8IHNpemU6CiAgICAgICAgICAgICAgICBkYXRhID0gcmVzcG9uc2Uu'
    'cmVhZChtaW4oNjU1MzYsIHNpemUtcmVjZWl2ZWQpKQogICAgICAgICAgICAgICAgaWYgbm90IGRhdGE6CiAgICAgICAgICAg'
    'ICAgICAgICAgYnJlYWsKICAgICAgICAgICAgICAgIGRpZ2VzdC51cGRhdGUoZGF0YSk7IHJlY2VpdmVkICs9IGxlbihkYXRh'
    'KQogICAgICAgICAgICBlbGFwc2VkID0gdGltZS5tb25vdG9uaWMoKS1zdGFydAogICAgICAgIGZpbmFsbHk6CiAgICAgICAg'
    'ICAgIGNvbm5lY3Rpb24uY2xvc2UoKQogICAgaWYgcmVjZWl2ZWQgIT0gc2l6ZSBvciBkaWdlc3QuaGV4ZGlnZXN0KCkgIT0g'
    'ZXhwZWN0ZWQ6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnRlZ3JpdHlfZmFpbGVkJykKICAgIHJldHVybiB7J2J5'
    'dGVzJzogcmVjZWl2ZWQsICdkb3dubG9hZF9tYnBzJzogcm91bmQocmVjZWl2ZWQqOC9lbGFwc2VkLzFlNiwgMiksCiAgICAg'
    'ICAgICAgICdlbGFwc2VkX21zJzogcm91bmQoZWxhcHNlZCoxMDAwKSwgJ2ludGVncml0eSc6IFRydWUsICdsaW1pdGVkX3Nh'
    'bXBsZSc6IFRydWV9CgoKZGVmIGRldmljZV9zdGF0dXMoKToKICAgIHRyeToKICAgICAgICBpbmZvPWpzb24ubG9hZHMoKFJP'
    'T1QvJ2RldmljZS1pbmZvLmpzb24nKS5yZWFkX3RleHQoKSkKICAgICAgICByZXR1cm4geydkZXZpY2VfbmFtZSc6aW5mby5n'
    'ZXQoJ25hbWUnLCcnKSwnZGV2aWNlX251bWJlcic6aW5mby5nZXQoJ251bWJlcicpLAogICAgICAgICAgICAgICAgJ2Rldmlj'
    'ZV9uYW1lX3BlbmRpbmcnOmJvb2woaW5mby5nZXQoJ3BlbmRpbmcnKSBvciBpbmZvLmdldCgnc3luY19lcnJvcicpKX0KICAg'
    'IGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yKTpyZXR1cm4geydkZXZpY2VfbmFtZSc6JycsJ2RldmljZV9udW1iZXInOk5v'
    'bmUsJ2RldmljZV9uYW1lX3BlbmRpbmcnOkZhbHNlfQoKCmRlZiBzeW5jX2RldmljZV9uYW1lKG5hbWU9Tm9uZSk6CiAgICBp'
    'bXBvcnQgdW5pY29kZWRhdGEKICAgIGlmIG5vdCB0b2tlbl9zdGF0dXMoKVsnaGFzX3Rva2VuJ106cmFpc2UgVmFsdWVFcnJv'
    'cign0KHQvdCw0YfQsNC70LAg0L/QvtC00YLQstC10YDQtNC40YLQtSDRgtC+0LrQtdC9INC60LvQuNC10L3RgtCwLicpCiAg'
    'ICBpZiBuYW1lIGlzIG5vdCBOb25lOgogICAgICAgIG5hbWU9dW5pY29kZWRhdGEubm9ybWFsaXplKCdORkMnLHN0cihuYW1l'
    'KSkuc3RyaXAoKQogICAgICAgIGlmIG5vdCAxPD1sZW4obmFtZSk8PTY0IG9yIGFueSh1bmljb2RlZGF0YS5jYXRlZ29yeShj'
    'KS5zdGFydHN3aXRoKCdDJykgZm9yIGMgaW4gbmFtZSk6CiAgICAgICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ9CY0LzRjyDQ'
    'tNC+0LvQttC90L4g0YHQvtC00LXRgNC20LDRgtGMINC+0YIgMSDQtNC+IDY0INC+0LHRi9GH0L3Ri9GFINGB0LjQvNCy0L7Q'
    'u9C+0LIuJykKICAgIGlmIG5vdCAoUk9PVC8nZGV2aWNlJykuZXhpc3RzKCk6d3JpdGUoUk9PVC8nZGV2aWNlJyxzZWNyZXRz'
    'LnRva2VuX2hleCgxNikpCiAgICB0cnk6aW5mbz1qc29uLmxvYWRzKChST09ULydkZXZpY2UtaW5mby5qc29uJykucmVhZF90'
    'ZXh0KCkpCiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcik6aW5mbz17fQogICAgaWYgbmFtZSBpcyBub3QgTm9uZTpp'
    'bmZvLnVwZGF0ZShuYW1lPW5hbWUscGVuZGluZz1UcnVlKQogICAgcGF5bG9hZD17J3Rva2VuJzooUk9PVC8ndG9rZW4nKS5y'
    'ZWFkX3RleHQoKS5zdHJpcCgpLCdkZXZpY2UnOihST09ULydkZXZpY2UnKS5yZWFkX3RleHQoKS5zdHJpcCgpfQogICAgaWYg'
    'aW5mby5nZXQoJ3BlbmRpbmcnKTpwYXlsb2FkWyduYW1lJ109aW5mb1snbmFtZSddCiAgICB0cnk6CiAgICAgICAgd2l0aCBu'
    'YW1lc3BhY2UoKSBpZiBQYXRoKCcvcnVuL25ldG5zLycrTlMpLmV4aXN0cygpIGVsc2UgY29udGV4dGxpYi5udWxsY29udGV4'
    'dCgpOgogICAgICAgICAgICByZXBseT10bHNfcmVxdWVzdChTRVJWRVIsJy9kZXZpY2UnLHBheWxvYWQsdGltZW91dD01KQog'
    'ICAgICAgIHZhbHVlPXJlcGx5WydkZXZpY2UnXTtudW1iZXI9aW50KHZhbHVlWydudW1iZXInXSkKICAgICAgICBpZiBub3Qg'
    'aXNpbnN0YW5jZSh2YWx1ZVsnbmFtZSddLHN0cikgb3Igbm90IDE8PWxlbih2YWx1ZVsnbmFtZSddKTw9NjQgb3IgbnVtYmVy'
    'PDE6cmFpc2UgVmFsdWVFcnJvcignaW52YWxpZF9kZXZpY2VfbWV0YWRhdGEnKQogICAgICAgIGluZm89eyduYW1lJzp2YWx1'
    'ZVsnbmFtZSddLCdudW1iZXInOm51bWJlciwncGVuZGluZyc6RmFsc2UsJ3N5bmNfZXJyb3InOkZhbHNlfQogICAgZXhjZXB0'
    'IChPU0Vycm9yLFJ1bnRpbWVFcnJvcixWYWx1ZUVycm9yLEtleUVycm9yLGh0dHAuY2xpZW50LkhUVFBFeGNlcHRpb24pOgog'
    'ICAgICAgIGluZm9bJ3N5bmNfZXJyb3InXT1UcnVlCiAgICB3cml0ZShST09ULydkZXZpY2UtaW5mby5qc29uJyxqc29uLmR1'
    'bXBzKGluZm8sZW5zdXJlX2FzY2lpPUZhbHNlKSkKICAgIHJldHVybiBkZXZpY2Vfc3RhdHVzKCkKCgpkZWYgdG9rZW5fc3Rh'
    'dHVzKCk6CiAgICB0cnk6CiAgICAgICAgdG9rZW4gPSAoUk9PVC8ndG9rZW4nKS5yZWFkX3RleHQoKS5zdHJpcCgpCiAgICBl'
    'eGNlcHQgRmlsZU5vdEZvdW5kRXJyb3I6CiAgICAgICAgdG9rZW4gPSAnJwogICAgdmFsaWQgPSByZS5mdWxsbWF0Y2goVE9L'
    'RU5fUEFUVEVSTiwgdG9rZW4pIGlzIG5vdCBOb25lCiAgICByZXR1cm4geydoYXNfdG9rZW4nOiB2YWxpZCwKICAgICAgICAg'
    'ICAgJ3Rva2VuX2hpbnQnOiAnRVZOMS3igKLigKLigKLigKIgwrcgSUQgJyArIGhhc2hsaWIuc2hhMjU2KHRva2VuLmVuY29k'
    'ZSgpKS5oZXhkaWdlc3QoKVs6OF0gaWYgdmFsaWQgZWxzZSAnJ30KCgpkZWYgc2F2ZV90b2tlbih0b2tlbik6CiAgICB0b2tl'
    'biA9IHRva2VuLnN0cmlwKCkKICAgIGlmIG5vdCByZS5mdWxsbWF0Y2goVE9LRU5fUEFUVEVSTiwgdG9rZW4pOgogICAgICAg'
    'IHJhaXNlIFZhbHVlRXJyb3IoJ9Cd0YPQttC10L0g0YLQvtC60LXQvSDQutC70LjQtdC90YLQsCDRhNC+0YDQvNCw0YLQsCBF'
    'Vk4xLeKApicpCiAgICBST09ULm1rZGlyKG1vZGU9MG83MDAsIHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIG9s'
    'ZCA9IChST09ULyd0b2tlbicpLnJlYWRfdGV4dCgpLnN0cmlwKCkgaWYgKFJPT1QvJ3Rva2VuJykuZXhpc3RzKCkgZWxzZSAn'
    'JwogICAgaWYgb2xkID09IHRva2VuOgogICAgICAgIHN5bmNfZGV2aWNlX25hbWUoKTtyZXR1cm4KICAgIGlmIGNvbW1hbmQo'
    'WydzeXN0ZW1jdGwnLCAnaXMtYWN0aXZlJywgJy0tcXVpZXQnLCBVTklUXSwgY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0g'
    'MDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Ch0L3QsNGH0LDQu9CwINC+0YLQutC70Y7Rh9C40YLQtSBWUE4t0YLR'
    'g9C90L3QtdC70Ywg0L/QtdGA0LXQtCDRgdC80LXQvdC+0Lkg0YLQvtC60LXQvdCwLicpCiAgICAjIEEgZGlmZmVyZW50IGFj'
    'Y291bnQgbmVlZHMgaXRzIG93biBkZXZpY2UgY3JlZGVudGlhbHMuIE5ldmVyIHJldXNlIGl0cyBjZXJ0aWZpY2F0ZS4KICAg'
    'IGZvciBuYW1lIGluICgnZGV2aWNlLWluZm8uanNvbicsICdkZXZpY2UnLCAnY2xpZW50LWtleS5wZW0nLCAnY2xpZW50LnBl'
    'bScsICdwcm9maWxlLmpzb24nLCAncmVxdWVzdC5wZW0nLAogICAgICAgICAgICAgICAgICdwcml2YXRlL2NsaWVudC1rZXku'
    'cGVtJywgJ3g1MDkvY2xpZW50LnBlbScsICdyYW5raW5nLmpzb24nLCAncmVjYWxpYnJhdGUnLCAnZXZlbnRzLmpzb24nLCAn'
    'c3VwcG9ydC1wcmV2aWV3Lmpzb24nKToKICAgICAgICAoUk9PVC9uYW1lKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQogICAg'
    'd3JpdGUoUk9PVC8ndG9rZW4nLCB0b2tlbikKICAgIHN5bmNfZGV2aWNlX25hbWUoKQogICAgc3RhZ2UoJ29mZicsICfQotC+'
    '0LrQtdC9INGB0L7RhdGA0LDQvdGR0L0uINCd0LDQttC80LjRgtC1IMKr0J/QvtC00LrQu9GO0YfQuNGC0YzCuy4nLCAwLCBh'
    'Y3RpdmU9RmFsc2UsIG1ldHJpY3M9e30pCgoKZGVmIHBhbmljX2VuYWJsZWQoKToKICAgIHRyeTpyZXR1cm4ganNvbi5sb2Fk'
    'cygoUk9PVC8ncGFuaWMuanNvbicpLnJlYWRfdGV4dCgpKS5nZXQoJ2VuYWJsZWQnKSBpcyBUcnVlCiAgICBleGNlcHQgKE9T'
    'RXJyb3IsVmFsdWVFcnJvcixBdHRyaWJ1dGVFcnJvcik6cmV0dXJuIEZhbHNlCgoKZGVmIHNldF9wYW5pYyhlbmFibGVkKToK'
    'ICAgIGlmIHR5cGUoZW5hYmxlZCkgaXMgbm90IGJvb2w6cmFpc2UgVmFsdWVFcnJvcigncGFuaWMgZXhwZWN0cyBhIGJvb2xl'
    'YW4nKQogICAgd3JpdGUoUk9PVC8ncGFuaWMuanNvbicsanNvbi5kdW1wcyh7J2VuYWJsZWQnOmVuYWJsZWR9KSkKICAgIGlm'
    'IGVuYWJsZWQ6CiAgICAgICAgY29ubmVjdChyZXN0YXJ0PVRydWUpCiAgICBlbHNlOgogICAgICAgIGNvbW1hbmQoWydzeXN0'
    'ZW1jdGwnLCdkaXNhYmxlJyxVTklUXSxjaGVjaz1GYWxzZSkKICAgICAgICBpZiBjb21tYW5kKFsnc3lzdGVtY3RsJywnaXMt'
    'YWN0aXZlJywnLS1xdWlldCcsVU5JVF0sY2hlY2s9RmFsc2UpLnJldHVybmNvZGU9PTA6CiAgICAgICAgICAgIGNvbm5lY3Qo'
    'cmVzdGFydD1UcnVlKQoKCmRlZiByZWNvdmVyeV9wYXVzZShzZWNvbmRzKToKICAgICMgS2VlcCBTSUdURVJNIHJlc3BvbnNp'
    'dmUgZXZlbiBkdXJpbmcgYW4gaW5kZWZpbml0ZWx5IGxvbmcgb3V0YWdlLgogICAgZm9yIF8gaW4gcmFuZ2UoaW50KHNlY29u'
    'ZHMqMTApKToKICAgICAgICBpZiBTVE9QOnJldHVybgogICAgICAgIHRpbWUuc2xlZXAoLjEpCgoKZGVmIHJlY292ZXJ5X3Jv'
    'dXRlKHJhbmssY3VycmVudCxzZWxlY3RlZCxwYW5pYz1GYWxzZSk6CiAgICBpZiBwYW5pYyBvciBzZWxlY3RlZD09J2F1dG8n'
    'OgogICAgICAgIHJldHVybiByYW5rLm5leHRfYWZ0ZXIoY3VycmVudCkgb3IgbmV4dChpdGVyKHJhbmsuY2FuZGlkYXRlcygp'
    'KSxOb25lKQogICAgcmV0dXJuIGN1cnJlbnQKCgpkZWYgY29ubmVjdCh0b2tlbj0nJywgcmVwYWlyPUZhbHNlLCByZXN0YXJ0'
    'PUZhbHNlKToKICAgIFJPT1QubWtkaXIobW9kZT0wbzcwMCwgcGFyZW50cz1UcnVlLCBleGlzdF9vaz1UcnVlKQogICAgaWYg'
    'dG9rZW46CiAgICAgICAgc2F2ZV90b2tlbih0b2tlbikKICAgIGlmIG5vdCB0b2tlbl9zdGF0dXMoKVsnaGFzX3Rva2VuJ106'
    'CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcign0JLQstC10LTQuNGC0LUg0Lgg0L/QvtC00YLQstC10YDQtNC40YLQtSDRgtC+'
    '0LrQtdC9INC60LvQuNC10L3RgtCwLicpCiAgICBlbnN1cmVfZGVwZW5kZW5jaWVzKCkKICAgIGlmIHJlcGFpcjoKICAgICAg'
    'ICB3cml0ZShST09ULydyZWNhbGlicmF0ZScsICcxJykKICAgIHBhbmljID0gcGFuaWNfZW5hYmxlZCgpCiAgICB3cml0ZShV'
    'TklUX0RJUiAvIFVOSVQsIHVuaXRfdGV4dChMQVlPVVQsICd1bml0JywgcGFuaWM9cGFuaWMpLCBtb2RlPTBvNjQ0KQogICAg'
    'd3JpdGUoVU5JVF9ESVIgLyBSRUNPVkVSWV9VTklULCB1bml0X3RleHQoTEFZT1VULCAncmVjb3ZlcnknKSwgbW9kZT0wbzY0'
    'NCkKICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnZGFlbW9uLXJlbG9hZCddKQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcs'
    'ICdlbmFibGUnLCBSRUNPVkVSWV9VTklUXSkKICAgIGlmIHBhbmljOgogICAgICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAn'
    'ZW5hYmxlJywgVU5JVF0pCiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywncmVzZXQtZmFpbGVkJyxVTklUXSxjaGVjaz1GYWxz'
    'ZSkKICAgIHN0YWdlKCdzdGFydGluZycgLCAn0JPQvtGC0L7QstC70Y4g0L/QvtC00LrQu9GO0YfQtdC90LjQtSDQsiDQrdGB'
    '0YLQvtC90LjRji4nLCAyLCBhY3RpdmU9RmFsc2UsIHJldHJ5PTAsIGVycm9yX2NvZGU9JycpCiAgICBjb21tYW5kKFsnc3lz'
    'dGVtY3RsJywgJ3Jlc3RhcnQnIGlmIHJlcGFpciBvciByZXN0YXJ0IGVsc2UgJ3N0YXJ0JywgVU5JVF0pCiAgICBwcmludCgn'
    'VlBOINC30LDQv9GD0YHQutCw0LXRgtGB0Y8uJyxmbHVzaD1UcnVlKQoKCmRlZiBkaXNjb25uZWN0KCk6CiAgICBjb21tYW5k'
    'KFsnc3lzdGVtY3RsJywnZGlzYWJsZScsVU5JVF0sY2hlY2s9RmFsc2UpCiAgICBzdG9wcGVkID0gY29tbWFuZChbJ3N5c3Rl'
    'bWN0bCcsICdzdG9wJywgVU5JVF0sIGNoZWNrPUZhbHNlLCB0aW1lb3V0PTI1KQogICAgaWYgc3RvcHBlZC5yZXR1cm5jb2Rl'
    'OgogICAgICAgICMgQSBmaXJzdCBvciByZXBlYXRlZCBleHBsaWNpdCBkaXNjb25uZWN0IG1heSBoYXZlIG5vIHR1bm5lbCB1'
    'bml0LgogICAgICAgICMgQSBmYWlsZWQgc3RvcCBvZiBhbiBpbnN0YWxsZWQgd29ya2VyIG11c3QgcmV0YWluIGl0cyBndWFy'
    'ZC4KICAgICAgICBzdGF0ZSA9IGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnc2hvdycsICctcCcsICdMb2FkU3RhdGUnLCAnLXAn'
    'LCAnQWN0aXZlU3RhdGUnLCBVTklUXSwgY2hlY2s9RmFsc2UsIHRpbWVvdXQ9MykKICAgICAgICBpZiBzdGF0ZS5yZXR1cm5j'
    'b2RlIG5vdCBpbiAoMCwgNCkgb3Igc2V0KHN0YXRlLnN0ZG91dC5zcGxpdGxpbmVzKCkpICE9IHsnTG9hZFN0YXRlPW5vdC1m'
    'b3VuZCcsICdBY3RpdmVTdGF0ZT1pbmFjdGl2ZSd9OgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQ'
    'tNCw0LvQvtGB0Ywg0L7RgdGC0LDQvdC+0LLQuNGC0Ywg0YHQu9GD0LbQsdGDIFZQTi4g0JfQsNGJ0LjRgtCwINGB0L7RhdGA'
    '0LDQvdC10L3QsC4nKQogICAgY2xlYW51cCgpCiAgICBjbGVhbnVwX2Z1bGwocmVsZWFzZT1UcnVlKQogICAgc3RhZ2UoJ29m'
    'ZicsICdWUE4g0LLRi9C60LvRjtGH0LXQvS4nLCAwLCBhY3RpdmU9RmFsc2UpCiAgICBwcmludCgnVlBOINCy0YvQutC70Y7R'
    'h9C10L0uJykKCgpkZWYgc3RhcnRfZGFlbW9uKGVudik6CiAgICAoUlVOVElNRS8nY2hhcm9uLnZpY2knKS51bmxpbmsobWlz'
    'c2luZ19vaz1UcnVlKQogICAgbG9nID0gKFJPT1QvJ2NoYXJvbi5sb2cnKS5vcGVuKCd3JykKICAgIGRhZW1vbiA9IHN1YnBy'
    'b2Nlc3MuUG9wZW4oWydpcCcsICduZXRucycsICdleGVjJywgTlMsIGNoYXJvbl9iaW5hcnkoKV0sCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGVudj1lbnYsIHN0ZGluPXN1YnByb2Nlc3MuREVWTlVMTCwgc3Rkb3V0PWxvZywgc3RkZXJyPWxv'
    'ZykKICAgIGxvZy5jbG9zZSgpCiAgICB0cnk6CiAgICAgICAgZm9yIF8gaW4gcmFuZ2UoNjApOgogICAgICAgICAgICBpZiBT'
    'VE9QIG9yIGRhZW1vbi5wb2xsKCkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Rh'
    'ZW1vbl9zdG9wcGVkJykKICAgICAgICAgICAgaWYgKFJVTlRJTUUvJ2NoYXJvbi52aWNpJykuZXhpc3RzKCkgYW5kIHN3YW4o'
    'Jy0tc3RhdHMnLCBjaGVjaz1GYWxzZSwgdGltZW91dD0xKS5yZXR1cm5jb2RlID09IDA6CiAgICAgICAgICAgICAgICBicmVh'
    'awogICAgICAgICAgICB0aW1lLnNsZWVwKC4xKQogICAgICAgIHN3YW4oJy0tbG9hZC1jcmVkcycsICctLW5vcHJvbXB0Jywg'
    'Jy0tZmlsZScsIFJPT1QvJ2Nvbm5lY3Rpb24uY29uZicpCiAgICAgICAgc3dhbignLS1sb2FkLWNvbm5zJywgJy0tZmlsZScs'
    'IFJPT1QvJ2Nvbm5lY3Rpb24uY29uZicpCiAgICAgICAgcmV0dXJuIGRhZW1vbgogICAgZXhjZXB0IEJhc2VFeGNlcHRpb246'
    'CiAgICAgICAgc3RvcF9wcm9jZXNzKGRhZW1vbikKICAgICAgICByYWlzZQoKCmRlZiBzdG9wX3Byb2Nlc3MocHJvY2Vzcywg'
    'Z3JhY2U9NSk6CiAgICBpZiBwcm9jZXNzIGlzIG5vdCBOb25lIGFuZCBwcm9jZXNzLnBvbGwoKSBpcyBOb25lOgogICAgICAg'
    'IHByb2Nlc3MudGVybWluYXRlKCkKICAgICAgICB0cnk6cHJvY2Vzcy53YWl0KHRpbWVvdXQ9Z3JhY2UpCiAgICAgICAgZXhj'
    'ZXB0IHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQ6cHJvY2Vzcy5raWxsKCk7cHJvY2Vzcy53YWl0KHRpbWVvdXQ9MykKCgpk'
    'ZWYgc3RvcF9jYW5kaWRhdGUoZGFlbW9uPU5vbmUpOgogICAgZ2xvYmFsIFRMU19QUk9DRVNTCiAgICBzdG9wX3Byb2Nlc3Mo'
    'ZGFlbW9uKQogICAgc3RvcF9wcm9jZXNzKFRMU19QUk9DRVNTKTtUTFNfUFJPQ0VTUz1Ob25lCiAgICBjbGVhbnVwKCkKCgpk'
    'ZWYgcHJlcGFyZV9kYXRhX3BsYW5lKGFkZHJlc3MpOgogICAgaWYgbm90IGZ1bGxfc3RhdGUoKS5leGlzdHMoKToKICAgICAg'
    'ICBpZiBQYXRoKCcvc3lzL2NsYXNzL25ldC8nK0ZVTExfSE9TVCkuZXhpc3RzKCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRp'
    'bWVFcnJvcignZnVsbF9pbnRlcmZhY2VfY29sbGlzaW9uJykKICAgICAgICBpZiBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3No'
    'b3cnLCd0YWJsZScsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpLnN0ZG91dC5zdHJpcCgpOgogICAgICAgICAgICByYWlzZSBS'
    'dW50aW1lRXJyb3IoJ2Z1bGxfdGFibGVfY29sbGlzaW9uJykKICAgICAgICBpZiBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3No'
    'b3cnLCd0YWJsZScsQURNSU5fVEFCTEVdLGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKToKICAgICAgICAgICAgcmFpc2Ug'
    'UnVudGltZUVycm9yKCdhZG1pbl90YWJsZV9jb2xsaXNpb24nKQogICAgICAgIGlmIGFueShyLmdldCgncHJpb3JpdHknKSBp'
    'biAoNzksODApIGZvciByIGluIGpzb24ubG9hZHMoY29tbWFuZChbJ2lwJywnLWonLCctNCcsJ3J1bGUnXSkuc3Rkb3V0KSk6'
    'CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZnVsbF9ydWxlX2NvbGxpc2lvbicpCiAgICAgICAgd3JpdGUoZnVs'
    'bF9zdGF0ZSgpLGpzb24uZHVtcHMoeydhY3RpdmUnOkZhbHNlLCdtZWFzdXJlbWVudF9vbmx5JzpUcnVlfSkpCiAgICBmdWxs'
    'X25hbWVzcGFjZShhZGRyZXNzKQogICAgc3RhcnRfbmFtZXNwYWNlX2RucygpCgoKZGVmIHN0YXJ0X2NhbmRpZGF0ZShjYW5k'
    'aWRhdGUsaWRlbnRpdHkpOgogICAgZ2xvYmFsIEFDVElWRSxUTFNfUFJPQ0VTUwogICAgQUNUSVZFPWNhbmRpZGF0ZQogICAg'
    'd3JpdGUoUk9PVC8nYWN0aXZlLXBhdGguanNvbicsanNvbi5kdW1wcyh7J2lkJzpjYW5kaWRhdGVbJ2lkJ119KSkKICAgIHNl'
    'dHVwX25ldHdvcmsoKQogICAgZGFlbW9uX2NvbmZpZ3MoaWRlbnRpdHksY2FuZGlkYXRlWydhZGRyZXNzJ10pCiAgICBpZiBj'
    'YW5kaWRhdGVbJ3RscyddIG9yIGNhbmRpZGF0ZS5nZXQoJ2V2Z3QnKSBvciBjYW5kaWRhdGUuZ2V0KCdldmd0X3JzJyk6CiAg'
    'ICAgICAgaWYgY2FuZGlkYXRlLmdldCgnZXZndF9ycycpOgogICAgICAgICAgICBiaW5hcnk9ZmluZF9ldmd0X3JzX2JpbmFy'
    'eSgpCiAgICAgICAgICAgIGlmIGJpbmFyeSBpcyBOb25lOnJhaXNlIFJ1bnRpbWVFcnJvcignZXZndF9yc191bmF2YWlsYWJs'
    'ZScpCiAgICAgICAgICAgIGNhcnJpZXI9YnVpbGRfZXZndF9yc19jYXJyaWVyKGJpbmFyeSxjYW5kaWRhdGUpCiAgICAgICAg'
    'ZWxpZiBjYW5kaWRhdGUuZ2V0KCdldmd0Jyk6CiAgICAgICAgICAgIGJpbmFyeT1lbnN1cmVfZXZndF9iaW5hcnkoKQogICAg'
    'ICAgICAgICBjYXJyaWVyPVtzdHIoYmluYXJ5KSwnLW1vZGUnLCdjbGllbnQnLCctc2VydmVyJyxjYW5kaWRhdGUuZ2V0KCd0'
    'cmFuc3BvcnRfYWRkcmVzcycsY2FuZGlkYXRlWydhZGRyZXNzJ10pKyc6JytzdHIoY2FuZGlkYXRlLmdldCgndHJhbnNwb3J0'
    'X3BvcnQnLDI0NTc4KSksJy1zZXJ2ZXItbmFtZScsY2FuZGlkYXRlWydpZGVudGl0eSddLAogICAgICAgICAgICAgICAgICAg'
    'ICAnLXVkcC1saXN0ZW4nLCcxMjcuMC4wLjE6MjQ1NzMnLCctdWRwLXBlZXInLENMSUVOVCsnOjQ1MDAnLAogICAgICAgICAg'
    'ICAgICAgICAgICAnLWNhJyxzdHIoUk9PVC8nY2EucGVtJyksJy1jZXJ0JyxzdHIoUk9PVC8nY2xpZW50LnBlbScpLCcta2V5'
    'JyxzdHIoUk9PVC8nY2xpZW50LWtleS5wZW0nKV0KICAgICAgICBlbHNlOmNhcnJpZXI9WycvdXNyL2xvY2FsL3NiaW4vdnBu'
    'Y3RsJywnaW50ZXJuYWwtdGxzLWNsaWVudCddCiAgICAgICAgVExTX1BST0NFU1M9c3VicHJvY2Vzcy5Qb3BlbihbJ2lwJywn'
    'bmV0bnMnLCdleGVjJyxOUywqY2Fycmllcl0sCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBzdGRpbj1z'
    'dWJwcm9jZXNzLkRFVk5VTEwsc3Rkb3V0PXN1YnByb2Nlc3MuREVWTlVMTCwKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIHN0ZGVycj1Ob25lIGlmIChjYW5kaWRhdGUuZ2V0KCdldmd0Jykgb3IgY2FuZGlkYXRlLmdldCgnZXZndF9y'
    'cycpKSBlbHNlIHN1YnByb2Nlc3MuREVWTlVMTCkKICAgICAgICBmb3IgXyBpbiByYW5nZSg1MCk6CiAgICAgICAgICAgIGlm'
    'IFNUT1A6cmFpc2UgUnVudGltZUVycm9yKCdjYW5jZWxsZWQnKQogICAgICAgICAgICBpZiBUTFNfUFJPQ0VTUy5wb2xsKCkg'
    'aXMgbm90IE5vbmU6cmFpc2UgUnVudGltZUVycm9yKCd0bHNfY2Fycmllcl9zdG9wcGVkJykKICAgICAgICAgICAgaWYgJzEy'
    'Ny4wLjAuMToyNDU3MycgaW4gaW5zaWRlKFsnc3MnLCctYW51J10sY2hlY2s9RmFsc2UpLnN0ZG91dDpicmVhawogICAgICAg'
    'ICAgICB0aW1lLnNsZWVwKC4xKQogICAgICAgIGVsc2U6cmFpc2UgUnVudGltZUVycm9yKCd0bHNfY2Fycmllcl9ub3RfcmVh'
    'ZHknKQogICAgICAgIGluc2lkZShbJ25mdCcsJy1mJywnLSddLGRhdGE9ZiJ0YWJsZSBpcCBldm5fdGxzX2NhcnJpZXIge3tc'
    'biBjaGFpbiBvdXRwdXQge3tcbiB0eXBlIG5hdCBob29rIG91dHB1dCBwcmlvcml0eSBkc3RuYXQ7IHBvbGljeSBhY2NlcHQ7'
    'XG4gaXAgZGFkZHIge2NhbmRpZGF0ZVsnYWRkcmVzcyddfSB1ZHAgZHBvcnQge2NhbmRpZGF0ZVsncG9ydCddfSByZWRpcmVj'
    'dCB0byA6MjQ1NzNcbiB9fVxufX1cbiIpCiAgICBlbnY9eyoqb3MuZW52aXJvbiwnU1RST05HU1dBTl9DT05GJzpzdHIoUk9P'
    'VC8nc3Ryb25nc3dhbi5jb25mJyl9O2Vudi5wb3AoJ05PVElGWV9TT0NLRVQnLE5vbmUpCiAgICBkYWVtb249c3RhcnRfZGFl'
    'bW9uKGVudikKICAgIHRyeToKICAgICAgICBpbml0aWF0ZV9pa2UoKQogICAgICAgIGlmIFNUT1A6cmFpc2UgUnVudGltZUVy'
    'cm9yKCdjYW5jZWxsZWQnKQogICAgICAgIGlmIG5vdCBpbnN0YWxsZWQoKTpyYWlzZSBSdW50aW1lRXJyb3IoJ2hhbmRzaGFr'
    'ZV9mYWlsZWQnKQogICAgICAgIHByZXBhcmVfZGF0YV9wbGFuZShjYW5kaWRhdGVbJ2FkZHJlc3MnXSkKICAgICAgICBpZiBu'
    'b3QgZWdyZXNzX2hlYWx0aCgpOnJhaXNlIFJ1bnRpbWVFcnJvcignZXN0b25pYV9lZ3Jlc3NfZmFpbGVkJykKICAgICAgICBy'
    'ZXR1cm4gZGFlbW9uCiAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICBzdG9wX3Byb2Nlc3MoZGFlbW9uKTtyYWlz'
    'ZQoKCmRlZiBzcGVlZF9zYW1wbGUoc2l6ZT0yMDk3MTUyKToKICAgICIiIkJvdW5kZWQgc3ludGhldGljIGJpZGlyZWN0aW9u'
    'YWwgcHJvYmU7IG5ldmVyIHJlYWRzIHVzZXIgZmlsZXMuIiIiCiAgICBwYXlsb2FkPVJPT1QvJ3NwZWVkLXBheWxvYWQuYmlu'
    'JwogICAgaWYgbm90IHBheWxvYWQuZXhpc3RzKCkgb3IgcGF5bG9hZC5zdGF0KCkuc3Rfc2l6ZSE9c2l6ZToKICAgICAgICB3'
    'aXRoIHBheWxvYWQub3Blbignd2InKSBhcyBmOgogICAgICAgICAgICBmb3IgXyBpbiByYW5nZShzaXplLy82NTUzNik6Zi53'
    'cml0ZShzZWNyZXRzLnRva2VuX2J5dGVzKDY1NTM2KSkKICAgICAgICBwYXlsb2FkLmNobW9kKDBvNjAwKQogICAgYmFzZT1b'
    'J2N1cmwnLCctNCcsJy0tbm9wcm94eScsJyonLCctLWZhaWwnLCctLXNpbGVudCcsJy0tc2hvdy1lcnJvcicsJy0tY29ubmVj'
    'dC10aW1lb3V0JywnMycsJy0tbWF4LXRpbWUnLCcxMicsCiAgICAgICAgICAnLS1vdXRwdXQnLCcvZGV2L251bGwnLCctLXdy'
    'aXRlLW91dCcsJyV7aHR0cF9jb2RlfSAle3NpemVfZG93bmxvYWR9ICV7c2l6ZV91cGxvYWR9ICV7dGltZV90b3RhbH0gJXt0'
    'aW1lX2Nvbm5lY3R9J10KICAgIHJlc3VsdHM9W10KICAgIGZvciBkaXJlY3Rpb24gaW4gKCdkb3duJywndXAnKToKICAgICAg'
    'ICBpZiBTVE9QOnJhaXNlIFJ1bnRpbWVFcnJvcignY2FuY2VsbGVkJykKICAgICAgICBleHRyYT1bJ2h0dHBzOi8vc3BlZWQu'
    'Y2xvdWRmbGFyZS5jb20vX19kb3duP2J5dGVzPScrc3RyKHNpemUpXSBpZiBkaXJlY3Rpb249PSdkb3duJyBlbHNlIFsnLS1k'
    'YXRhLWJpbmFyeScsJ0AnK3N0cihwYXlsb2FkKSwnaHR0cHM6Ly9zcGVlZC5jbG91ZGZsYXJlLmNvbS9fX3VwJ10KICAgICAg'
    'ICByPWluc2lkZShiYXNlK2V4dHJhLHRpbWVvdXQ9MTQsY2hlY2s9RmFsc2UpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBj'
    'b2RlLGRvd24sdXAsZWxhcHNlZCxsYXRlbmN5PXIuc3Rkb3V0LnNwbGl0KCkKICAgICAgICAgICAgY291bnQ9ZmxvYXQoZG93'
    'biBpZiBkaXJlY3Rpb249PSdkb3duJyBlbHNlIHVwKQogICAgICAgICAgICBpZiByLnJldHVybmNvZGUgb3IgY29kZSE9JzIw'
    'MCcgb3IgY291bnQ8c2l6ZTpyYWlzZSBWYWx1ZUVycm9yKCkKICAgICAgICAgICAgcmVzdWx0cy5hcHBlbmQoKGNvdW50Kjgv'
    'bWF4KC4wMDEsZmxvYXQoZWxhcHNlZCkpLzFlNixmbG9hdChsYXRlbmN5KSoxMDAwKSkKICAgICAgICBleGNlcHQgKFZhbHVl'
    'RXJyb3IsVHlwZUVycm9yKTpyZXR1cm4geydhdmFpbGFibGUnOkZhbHNlfQogICAgcmV0dXJuIHsnYXZhaWxhYmxlJzpUcnVl'
    'LCdkb3dubG9hZF9tYnBzJzpyb3VuZChyZXN1bHRzWzBdWzBdLDIpLCd1cGxvYWRfbWJwcyc6cm91bmQocmVzdWx0c1sxXVsw'
    'XSwyKSwKICAgICAgICAgICAgJ2xhdGVuY3lfbXMnOnJvdW5kKG1heCh4WzFdIGZvciB4IGluIHJlc3VsdHMpLDEpLCdzYW1w'
    'bGVfYnl0ZXMnOnNpemV9CgoKZGVmIHRyYWZmaWNfdG90YWwoKToKICAgIHRyeToKICAgICAgICBzdGF0cz1QYXRoKCcvc3lz'
    'L2NsYXNzL25ldCcpL0ZVTExfSE9TVC8nc3RhdGlzdGljcycKICAgICAgICByZXR1cm4gc3VtKGludCgoc3RhdHMvbmFtZSku'
    'cmVhZF90ZXh0KCkpIGZvciBuYW1lIGluICgncnhfYnl0ZXMnLCd0eF9ieXRlcycpKQogICAgZXhjZXB0IChPU0Vycm9yLFZh'
    'bHVlRXJyb3IpOnJldHVybiAwCgoKZGVmIHNwZWVkX2RlZ3JhZGVkKHNhbXBsZSxiYXNlbGluZSk6CiAgICAjIFJlcXVpcmUg'
    'dXNhYmxlIHNhbXBsZXMgYW5kIGEgbWVhbmluZ2Z1bCBiYXNlbGluZSBpbiB0aGUgYWZmZWN0ZWQgZGlyZWN0aW9uLgogICAg'
    'cmV0dXJuIGJvb2woc2FtcGxlLmdldCgnYXZhaWxhYmxlJykgYW5kIGFueSgKICAgICAgICBiYXNlbGluZS5nZXQoaywwKT49'
    'MiBhbmQgc2FtcGxlLmdldChrLDApPGJhc2VsaW5lW2tdKi4yCiAgICAgICAgZm9yIGsgaW4gKCdkb3dubG9hZF9tYnBzJywn'
    'dXBsb2FkX21icHMnKSkpCgoKZGVmIHdvcmtlcigpOgogICAgZ2xvYmFsIFNUT1AKICAgIFNUT1A9RmFsc2UKICAgIHNpZ25h'
    'bC5zaWduYWwoc2lnbmFsLlNJR1RFUk0sbGFtYmRhICpfOmdsb2JhbHMoKS5fX3NldGl0ZW1fXygnU1RPUCcsVHJ1ZSkpCiAg'
    'ICBzaWduYWwuc2lnbmFsKHNpZ25hbC5TSUdJTlQsbGFtYmRhICpfOmdsb2JhbHMoKS5fX3NldGl0ZW1fXygnU1RPUCcsVHJ1'
    'ZSkpCiAgICBhdHRlbXB0cz0wCiAgICB3aGlsZSBub3QgU1RPUDoKICAgICAgICB3b3JrZXJfb25jZSgpCiAgICAgICAgaWYg'
    'U1RPUCBvciBub3QgcGFuaWNfZW5hYmxlZCgpOnJldHVybgogICAgICAgIGF0dGVtcHRzKz0xCiAgICAgICAgc3RhZ2UoJ3Jl'
    'cGFpcmluZycsJ9Cf0LDQvdC40YfQtdGB0LrQuNC5INC/0L7QuNGB0Lo6INC/0L7QstGC0L7RgNGP0Y4g0L/QvtC00LPQvtGC'
    '0L7QstC60YMgVlBOLicsNSwKICAgICAgICAgICAgICBhY3RpdmU9RmFsc2UscmV0cnk9YXR0ZW1wdHMpCiAgICAgICAgcmVj'
    'b3ZlcnlfcGF1c2UobWluKDMwLDUqYXR0ZW1wdHMpKQoKCmRlZiB3b3JrZXJfb25jZSgpOgogICAgZGFlbW9uPU5vbmUKICAg'
    'IHJhbms9cmFua19hcGkuUmFua2luZyhST09ULydyYW5raW5nLmpzb24nLFt4WydpZCddIGZvciB4IGluIENBTkRJREFURVNd'
    'KQogICAgdHJ5OgogICAgICAgIGNsZWFudXAoKTtyZWZyZXNoX3JldGFpbmVkX2d1YXJkKCkKICAgICAgICBzdGFnZSgncHJl'
    'cGFyZScsJ9CT0L7RgtC+0LLQu9GOINC30LDRidC40YnRkdC90L3Ri9C1INC80LDRgNGI0YDRg9GC0YsuJyw1LGFjdGl2ZT1G'
    'YWxzZSxtZXRyaWNzPXt9LGVycm9yX2NvZGU9Jycsc2NvcGU9J3NlbGVjdGVkJyBpZiBwb2xpY3kgaXMgbm90IE5vbmUgYW5k'
    'IHBvbGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSkgZWxzZSAnZnVsbC1kZXZpY2UnLHJvdXRpbmdfd29ya2VyX3BpZD1v'
    'cy5nZXRwaWQoKSkKICAgICAgICBzZXR1cF9uZXR3b3JrKCkKICAgICAgICBpZGVudGl0eSxfPWVucm9sbCgpCiAgICAgICAg'
    'c3luY19kZXZpY2VfbmFtZSgpCiAgICAgICAgY2xlYW51cCgpCiAgICAgICAgbG9hZGVkPXJhbmsubG9hZCgpCiAgICAgICAg'
    'c2VsZWN0ZWQ9c2VsZWN0ZWRfcm91dGUoKQogICAgICAgIHJlYnVpbGQ9KFJPT1QvJ3JlY2FsaWJyYXRlJykuZXhpc3RzKCkg'
    'b3IgKHNlbGVjdGVkPT0nYXV0bycgYW5kIG5vdCBsb2FkZWQpCiAgICAgICAgaWYgbm90IGxvYWRlZDpyYW5rLmJvb3RzdHJh'
    'cCgpCiAgICAgICAgaWYgcmVidWlsZCBhbmQgbm90IHBhbmljX2VuYWJsZWQoKToKICAgICAgICAgICAgbWVhc3VyZW1lbnRz'
    'PXt9CiAgICAgICAgICAgIGZvciBpLGNhbmRpZGF0ZSBpbiBlbnVtZXJhdGUoQ0FORElEQVRFUyk6CiAgICAgICAgICAgICAg'
    'ICBpZiBTVE9QOnJldHVybgogICAgICAgICAgICAgICAgc3RhZ2UoJ3JhbmtpbmcnLCfQn9GA0L7QstC10YDRj9GOINC80LDR'
    'gNGI0YDRg9GCOiAnK2NhbmRpZGF0ZVsnbGFiZWwnXSwxMCtpbnQoaSo2MC9sZW4oQ0FORElEQVRFUykpLGFjdGl2ZT1GYWxz'
    'ZSxwYXRoPWNhbmRpZGF0ZVsnaWQnXSkKICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICBkYWVtb249'
    'c3RhcnRfY2FuZGlkYXRlKGNhbmRpZGF0ZSxpZGVudGl0eSkKICAgICAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAg'
    'ICAgICAgICAgICAgIGludGVncml0eT1kb3dubG9hZCgxMDQ4NTc2KVsnaW50ZWdyaXR5J10KICAgICAgICAgICAgICAgICAg'
    'ICBleGNlcHQgUnVudGltZUVycm9yIGFzIGVycm9yOgogICAgICAgICAgICAgICAgICAgICAgICBpZiBzdHIoZXJyb3IpPT0n'
    'aW50ZWdyaXR5X2ZhaWxlZCc6cmFpc2UKICAgICAgICAgICAgICAgICAgICAgICAgaW50ZWdyaXR5PU5vbmUKICAgICAgICAg'
    'ICAgICAgICAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKToKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgaW50ZWdyaXR5PU5vbmUKICAgICAgICAgICAgICAgICAgICBtZWFzdXJlbWVudHNbY2FuZGlk'
    'YXRlWydpZCddXT17J29rJzpUcnVlLCoqc3BlZWRfc2FtcGxlKDIwOTcxNTIgaWYgaW50ZWdyaXR5IGlzIFRydWUgZWxzZSAx'
    'MDQ4NTc2KSwnaW50ZWdyaXR5JzppbnRlZ3JpdHl9CiAgICAgICAgICAgICAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJv'
    'cixSdW50aW1lRXJyb3Isc3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZCk6CiAgICAgICAgICAgICAgICAgICAgaWYgU1RPUDpy'
    'ZXR1cm4KICAgICAgICAgICAgICAgICAgICBtZWFzdXJlbWVudHNbY2FuZGlkYXRlWydpZCddXT17J29rJzpGYWxzZX0KICAg'
    'ICAgICAgICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgICAgICAgICAgc3RvcF9jYW5kaWRhdGUoZGFlbW9uKTtkYWVtb249'
    'Tm9uZQogICAgICAgICAgICByYW5rLmJ1aWxkKG1lYXN1cmVtZW50cykKICAgICAgICAgICAgKFJPT1QvJ3JlY2FsaWJyYXRl'
    'JykudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKICAgICAgICBjYW5kaWRhdGVzPXt4WydpZCddOnggZm9yIHggaW4gQ0FORElE'
    'QVRFU30KICAgICAgICBjdXJyZW50PXNlbGVjdGVkIGlmIHNlbGVjdGVkIT0nYXV0bycgZWxzZSBuZXh0KGl0ZXIocmFuay5j'
    'YW5kaWRhdGVzKCkpLE5vbmUpCiAgICAgICAgd2hpbGUgY3VycmVudCBhbmQgbm90IFNUT1A6CiAgICAgICAgICAgIGNhbmRp'
    'ZGF0ZT1jYW5kaWRhdGVzW2N1cnJlbnRdCiAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgIHN0YWdlKCdoYW5kc2hh'
    'a2UnLCfQn9C+0LTQutC70Y7Rh9Cw0Y46ICcrY2FuZGlkYXRlWydsYWJlbCddLDc1LGFjdGl2ZT1GYWxzZSxwYXRoPWN1cnJl'
    'bnQpCiAgICAgICAgICAgICAgICBkYWVtb249c3RhcnRfY2FuZGlkYXRlKGNhbmRpZGF0ZSxpZGVudGl0eSkKICAgICAgICAg'
    'ICAgICAgIHN0YWdlKCdyb3V0aW5nJywn0J/QvtC00LrQu9GO0YfQsNGOINGC0YDQsNGE0LjQuiDQuiDQv9GA0L7QstC10YDQ'
    'tdC90L3QvtC80YMg0LzQsNGA0YjRgNGD0YLRgy4nLDkyKQogICAgICAgICAgICAgICAgZG5zX3dhcm5pbmcgPSBhY3RpdmF0'
    'ZV9mdWxsKGNhbmRpZGF0ZVsnYWRkcmVzcyddKQogICAgICAgICAgICAgICAgc3RhZ2UoJ2Nvbm5lY3RlZCcsY29ubmVjdGVk'
    'X21lc3NhZ2UoY2FuZGlkYXRlWydsYWJlbCddLCBkbnNfd2FybmluZyksMTAwLGFjdGl2ZT1UcnVlLHBhdGg9Y3VycmVudCwK'
    'ICAgICAgICAgICAgICAgICAgICAgIG1ldHJpY3M9cmFuay5kYXRhWydlbnRyaWVzJ11bY3VycmVudF0sc2luY2U9aW50KHRp'
    'bWUudGltZSgpKSxlcnJvcl9jb2RlPScnKQogICAgICAgICAgICAgICAgZmFpbHVyZXM9MDtzbG93PTA7bGFzdF90cmFmZmlj'
    'PXRyYWZmaWNfdG90YWwoKTtuZXh0X3NwZWVkPXRpbWUubW9ub3RvbmljKCkrNjAwK3NlY3JldHMucmFuZGJlbG93KDYwKTtu'
    'ZXh0X2VncmVzcz10aW1lLm1vbm90b25pYygpKzIwCiAgICAgICAgICAgICAgICB3aGlsZSBub3QgU1RPUDoKICAgICAgICAg'
    'ICAgICAgICAgICBmb3IgXyBpbiByYW5nZSgyMCBpZiBwYW5pY19lbmFibGVkKCkgZWxzZSA1MCk6CiAgICAgICAgICAgICAg'
    'ICAgICAgICAgIGlmIFNUT1A6YnJlYWsKICAgICAgICAgICAgICAgICAgICAgICAgdGltZS5zbGVlcCguMSkKICAgICAgICAg'
    'ICAgICAgICAgICBpZiBTVE9QOmJyZWFrCiAgICAgICAgICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgICAgICAg'
    'ICBpZiBwb2xpY3kgaXMgbm90IE5vbmU6cG9saWN5LmVuc3VyZV9yb3V0ZSgpCiAgICAgICAgICAgICAgICAgICAgICAgIGlm'
    'IEROU19QUk9DRVNTIGlzIE5vbmUgb3IgRE5TX1BST0NFU1MucG9sbCgpIGlzIG5vdCBOb25lOgogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgc3RhZ2UoJ3JlcGFpcmluZycsJ9Cf0LXRgNC10LfQsNC/0YPRgdC60LDRjiDQt9Cw0YnQuNGJ0ZHQvdC9'
    '0YvQuSBETlMuJyw5MCxhY3RpdmU9RmFsc2UsZXJyb3JfY29kZT0ncHJpdmF0ZV9kbnNfc3RvcHBlZCcpCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBzdGFydF9uYW1lc3BhY2VfZG5zKCkKICAgICAgICAgICAgICAgICAgICAgICAgbm93PXRpbWUu'
    'bW9ub3RvbmljKCkKICAgICAgICAgICAgICAgICAgICAgICAgY2hlY2tfZWdyZXNzPWJvb2woZmFpbHVyZXMgb3Igbm93Pj1u'
    'ZXh0X2VncmVzcykKICAgICAgICAgICAgICAgICAgICAgICAgaGVhbHRoeT1wYXRoX2hlYWx0aHkoZGFlbW9uLGNoZWNrX2Vn'
    'cmVzcz1jaGVja19lZ3Jlc3MpCiAgICAgICAgICAgICAgICAgICAgICAgIGlmIGhlYWx0aHkgYW5kIGNoZWNrX2VncmVzczoK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIG5leHRfZWdyZXNzPW5vdysyMAogICAgICAgICAgICAgICAgICAgICAgICBp'
    'ZiBoZWFsdGh5OgogICAgICAgICAgICAgICAgICAgICAgICAgICAgZG5zX3dhcm5pbmcgPSBjaGVja19zeXN0ZW1fZG5zKCkK'
    'ICAgICAgICAgICAgICAgICAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixSdW50aW1lRXJyb3Isc3VicHJvY2Vzcy5U'
    'aW1lb3V0RXhwaXJlZCk6aGVhbHRoeT1GYWxzZQogICAgICAgICAgICAgICAgICAgIGZhaWx1cmVzPTAgaWYgaGVhbHRoeSBl'
    'bHNlIGZhaWx1cmVzKzEKICAgICAgICAgICAgICAgICAgICBpZiBmYWlsdXJlcz49MzpyYWlzZSBSdW50aW1lRXJyb3IoJ3Bh'
    'dGhfaGVhbHRoX2ZhaWxlZCcpCiAgICAgICAgICAgICAgICAgICAgaWYgbm90IGhlYWx0aHk6CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgIHN0YWdlKCdjaGVja2luZycsJ9Ce0YLQstC10YIg0LfQsNC00LXRgNC20LjQstCw0LXRgtGB0Y8uINCf0YDQvtCy'
    '0LXRgNGP0Y4g0YLQtdC60YPRidC40Lkg0LzQsNGA0YjRgNGD0YIuJyw5MCxhY3RpdmU9RmFsc2UpCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgICAgICAgICAgaWYgdGltZS5tb25vdG9uaWMoKT49bmV4dF9zcGVlZDoK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgdHJhZmZpYz10cmFmZmljX3RvdGFsKCkKICAgICAgICAgICAgICAgICAgICAgICAg'
    'aWYgbm90IHNsb3cgYW5kIHRyYWZmaWMtbGFzdF90cmFmZmljPDQxOTQzMDQ6CiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBsYXN0X3RyYWZmaWM9dHJhZmZpYztuZXh0X3NwZWVkPXRpbWUubW9ub3RvbmljKCkrNjAwK3NlY3JldHMucmFuZGJlbG93'
    'KDYwKQogICAgICAgICAgICAgICAgICAgICAgICBlbHNlOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgbGFzdF90cmFm'
    'ZmljPXRyYWZmaWMKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNhbXBsZT1zcGVlZF9zYW1wbGUoMjA5NzE1Mik7YmFz'
    'ZWxpbmU9cmFuay5kYXRhWydlbnRyaWVzJ11bY3VycmVudF0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRlZ3JhZGVk'
    'PXNwZWVkX2RlZ3JhZGVkKHNhbXBsZSxiYXNlbGluZSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNsb3c9c2xvdysx'
    'IGlmIGRlZ3JhZGVkIGVsc2UgMAogICAgICAgICAgICAgICAgICAgICAgICAgICAgbmV4dF9zcGVlZD10aW1lLm1vbm90b25p'
    'YygpKygyMCBpZiBzbG93IGVsc2UgNjAwK3NlY3JldHMucmFuZGJlbG93KDYwKSkKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIGlmIHNsb3c+PTM6cmFpc2UgUnVudGltZUVycm9yKCdjb25maXJtZWRfc3BlZWRfZHJvcCcpCiAgICAgICAgICAgICAg'
    'ICAgICAgc3RhZ2UoJ2Nvbm5lY3RlZCcsY29ubmVjdGVkX21lc3NhZ2UoY2FuZGlkYXRlWydsYWJlbCddLCBkbnNfd2Fybmlu'
    'ZyksMTAwLGFjdGl2ZT1UcnVlLHBhdGg9Y3VycmVudCxlcnJvcl9jb2RlPScnKQogICAgICAgICAgICBleGNlcHQgKE9TRXJy'
    'b3IsVmFsdWVFcnJvcixSdW50aW1lRXJyb3Isc3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZCkgYXMgZXhjOgogICAgICAgICAg'
    'ICAgICAgaWYgU1RPUDpicmVhawogICAgICAgICAgICAgICAgcmVhc29uPXN0cihleGMpIGlmIHJlLmZ1bGxtYXRjaCgnW2Et'
    'el9dezEsNjR9JyxzdHIoZXhjKSkgZWxzZSAnY29ubmVjdGlvbl9mYWlsZWQnCiAgICAgICAgICAgICAgICAjIEEgbWlzc2lu'
    'ZyBwaHlzaWNhbCBpbnRlcmZhY2UgaXMgbm90IGEgdHJhbnNwb3J0J3MgZGVmZWF0LgogICAgICAgICAgICAgICAgdHJ5Ogog'
    'ICAgICAgICAgICAgICAgICAgIHJvdXRlPXBoeXNpY2FsX3JvdXRlKCk7Y2Fycmllcj1QYXRoKCcvc3lzL2NsYXNzL25ldCcp'
    'L3JvdXRlWydkZXYnXS8nY2FycmllcicKICAgICAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICAgICAgICAg'
    'IG9mZmxpbmU9Y2Fycmllci5leGlzdHMoKSBhbmQgY2Fycmllci5yZWFkX3RleHQoKS5zdHJpcCgpPT0nMCcKICAgICAgICAg'
    'ICAgICAgICAgICBleGNlcHQgT1NFcnJvcjoKICAgICAgICAgICAgICAgICAgICAgICAgb3BlcnN0YXRlPVBhdGgoJy9zeXMv'
    'Y2xhc3MvbmV0Jykvcm91dGVbJ2RldiddLydvcGVyc3RhdGUnCiAgICAgICAgICAgICAgICAgICAgICAgIHRyeTpvZmZsaW5l'
    'PW9wZXJzdGF0ZS5leGlzdHMoKSBhbmQgb3BlcnN0YXRlLnJlYWRfdGV4dCgpLnN0cmlwKCk9PSdkb3duJwogICAgICAgICAg'
    'ICAgICAgICAgICAgICBleGNlcHQgT1NFcnJvcjpvZmZsaW5lPUZhbHNlCiAgICAgICAgICAgICAgICBleGNlcHQgKE9TRXJy'
    'b3IsUnVudGltZUVycm9yKTpvZmZsaW5lPVRydWUKICAgICAgICAgICAgICAgIGlmIG5vdCBvZmZsaW5lOgogICAgICAgICAg'
    'ICAgICAgICAgIGN1cnJlbnQ9cmVjb3Zlcnlfcm91dGUocmFuayxjdXJyZW50LHNlbGVjdGVkLHBhbmljX2VuYWJsZWQoKSkK'
    'ICAgICAgICAgICAgICAgIHN0YWdlKCdyZXBhaXJpbmcnLCfQodCy0Y/Qt9GMINC/0L7RgtC10YDRj9C90LAuINCf0LXRgNC1'
    '0LrQu9GO0YfQsNGOINC30LDRidC40YnRkdC90L3Ri9C5INC80LDRgNGI0YDRg9GCLicgaWYgbm90IG9mZmxpbmUgZWxzZSAn'
    '0J7QttC40LTQsNGOINCy0L7RgdGB0YLQsNC90L7QstC70LXQvdC40Y8g0YTQuNC30LjRh9C10YHQutC+0Lkg0YHQtdGC0Lgu'
    'Jyw2NSwKICAgICAgICAgICAgICAgICAgICAgIGFjdGl2ZT1GYWxzZSxlcnJvcl9jb2RlPXJlYXNvbikKICAgICAgICAgICAg'
    'ICAgIHJlY292ZXJ5X3BhdXNlKCgxIGlmIG5vdCBvZmZsaW5lIGVsc2UgMykgaWYgcGFuaWNfZW5hYmxlZCgpIGVsc2UgKDMg'
    'aWYgbm90IG9mZmxpbmUgZWxzZSAxMCkpCiAgICAgICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgICAgICBzdG9wX2NhbmRp'
    'ZGF0ZShkYWVtb24pO2RhZW1vbj1Ob25lCiAgICAgICAgaWYgbm90IFNUT1A6CiAgICAgICAgICAgIHN0YWdlKCdmYWlsZWQn'
    'LCfQndC10YIg0L3QsNGB0YLRgNC+0LXQvdC90YvRhSDQvNCw0YDRiNGA0YPRgtC+0LIuJywwLAogICAgICAgICAgICAgICAg'
    'ICBhY3RpdmU9RmFsc2UsZXJyb3JfY29kZT0ncmFua2luZ19leGhhdXN0ZWQnKQogICAgZXhjZXB0IChPU0Vycm9yLFZhbHVl'
    'RXJyb3IsUnVudGltZUVycm9yLHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpIGFzIGV4YzoKICAgICAgICBpZiBub3QgU1RP'
    'UDoKICAgICAgICAgICAgY29kZT1zdHIoZXhjKSBpZiByZS5mdWxsbWF0Y2goJ1thLXpfXXsxLDY0fScsc3RyKGV4YykpIGVs'
    'c2UgJ2Nvbm5lY3Rpb25fZmFpbGVkJwogICAgICAgICAgICBzdGFnZSgnZmFpbGVkJywn0J3QtSDRg9C00LDQu9C+0YHRjCDQ'
    'v9C+0LTQs9C+0YLQvtCy0LjRgtGMIFZQTi4g0J3QsNC20LzQuNGC0LUgwqvQktC+0YHRgdGC0LDQvdC+0LLQuNGC0YzCuy4n'
    'LDAsYWN0aXZlPUZhbHNlLGVycm9yX2NvZGU9Y29kZSkKICAgIGZpbmFsbHk6CiAgICAgICAgc3RvcF9jYW5kaWRhdGUoZGFl'
    'bW9uKQogICAgICAgIGlmIFNUT1A6c3RhZ2UoJ29mZicsJ1ZQTiDQstGL0LrQu9GO0YfQtdC9LicsMCxhY3RpdmU9RmFsc2Up'
    'Cg=='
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
    'Oid0dW4nLCdwcm90b2NvbCc6J3R1bicsJ3NldHRpbmdzJzp7J25hbWUnOlRVTiwnbXR1JzoxMjgwLCdnYXRld2F5JzpbJzE5'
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
    'ZHIgMzguMTgwLjE2NC42NyB0Y3AgZHBvcnQge3sgMjQ1NzEsIDI0NTc4LCAyNDU4MiB9fSBhY2NlcHQKICBpaWZuYW1lICJ7'
    'dHVubmVsLkhPU1R9IiBpcCBzYWRkciB7dHVubmVsLkNMSUVOVH0gaXAgZGFkZHIge3R1bm5lbC5TRVJWRVJ9IHRjcCBkcG9y'
    'dCAyNDU3OSBhY2NlcHQKICBpaWZuYW1lICJ7dHVubmVsLkhPU1R9IiBpcCBzYWRkciB7dHVubmVsLkNMSUVOVH0gaXAgZGFk'
    'ZHIge3R1bm5lbC5TRVJWRVJ9IHRjcCBkcG9ydCAyNDU4MyBhY2NlcHQKICBpaWZuYW1lICJ7dHVubmVsLkhPU1R9IiBpcCBz'
    'YWRkciB7dHVubmVsLkNMSUVOVH0gaXAgZGFkZHIge3R1bm5lbC5TRVJWRVJ9IHRjcCBkcG9ydCA4NDQzIGFjY2VwdAogIG9p'
    'Zm5hbWUgInt0dW5uZWwuSE9TVH0iIGlwIGRhZGRyIHt0dW5uZWwuQ0xJRU5UfSBjdCBzdGF0ZSBlc3RhYmxpc2hlZCxyZWxh'
    'dGVkIGFjY2VwdAogIGlpZm5hbWUgIndheWRyb2lkMCIgbWV0YSBuZnByb3RvIGlwdjQgbWV0YSBtYXJrIHtESVJFQ1R9IGFj'
    'Y2VwdAogIG9pZm5hbWUgIndheWRyb2lkMCIgbWV0YSBuZnByb3RvIGlwdjQgY3Qgc3RhdGUgZXN0YWJsaXNoZWQscmVsYXRl'
    'ZCBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1lICJ7VFVOfSIgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQg'
    'aWlmbmFtZSAie1RVTn0iIGN0IHN0YXRlIGVzdGFibGlzaGVkLHJlbGF0ZWQgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQg'
    'b2lmbmFtZSAie3R1bm5lbC5GVUxMX0hPU1R9IiBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBpaWZuYW1lICJ7dHVubmVs'
    'LkZVTExfSE9TVH0iIGN0IHN0YXRlIGVzdGFibGlzaGVkLHJlbGF0ZWQgYWNjZXB0CiB9fQp9fScnJwoKVU5JVD0nJydbVW5p'
    'dF0KRGVzY3JpcHRpb249RXZnZW5pdW0gbG9jYWwgYXBwbGljYXRpb24gYW5kIGRvbWFpbiByb3V0aW5nCkFmdGVyPW5ldHdv'
    'cmsudGFyZ2V0CldhbnRzPWV2Z2VuaXVtLXdheWRyb2lkLW5ldHdvcmsuc2VydmljZQpbU2VydmljZV0KVXNlcj12cG4teHJh'
    'eQpHcm91cD12cG4teHJheQpFeGVjU3RhcnQ9L29wdC92cG4tbWFuYWdlci9iaW4veHJheSBydW4gLWNvbmZpZyAvcnVuL3Zw'
    'bi1tYW5hZ2VyL3BvbGljeS5qc29uClJlc3RhcnQ9b24tZmFpbHVyZQpSZXN0YXJ0U2VjPTIKQW1iaWVudENhcGFiaWxpdGll'
    'cz1DQVBfTkVUX0FETUlOIENBUF9ORVRfUkFXIENBUF9TWVNfUFRSQUNFIENBUF9EQUNfUkVBRF9TRUFSQ0gKQ2FwYWJpbGl0'
    'eUJvdW5kaW5nU2V0PUNBUF9ORVRfQURNSU4gQ0FQX05FVF9SQVcgQ0FQX1NZU19QVFJBQ0UgQ0FQX0RBQ19SRUFEX1NFQVJD'
    'SApOb05ld1ByaXZpbGVnZXM9dHJ1ZQpQcm90ZWN0U3lzdGVtPXN0cmljdApQcm90ZWN0SG9tZT10cnVlClByaXZhdGVUbXA9'
    'dHJ1ZQpEZXZpY2VBbGxvdz0vZGV2L25ldC90dW4gcncKVU1hc2s9MDA3NwonJycKCldBWURST0lEX1VOSVQ9JycnW1VuaXRd'
    'CkRlc2NyaXB0aW9uPUV2Z2VuaXVtIFdheWRyb2lkIG5ldHdvcmsgbGlmZWN5Y2xlCkFmdGVyPWV2Z2VuaXVtLXBvbGljeS5z'
    'ZXJ2aWNlClBhcnRPZj1ldmdlbml1bS1wb2xpY3kuc2VydmljZQpbU2VydmljZV0KRXhlY1N0YXJ0PS91c3IvbG9jYWwvc2Jp'
    'bi92cG5jdGwgaW50ZXJuYWwtd2F5ZHJvaWQtd2F0Y2gKUmVzdGFydD1vbi1mYWlsdXJlClJlc3RhcnRTZWM9MgpVTWFzaz0w'
    'MDc3CicnJwoKZGVmIHdheWRyb2lkX25ldHdvcmsoKToKIHJlc3VsdD10dW5uZWwuY29tbWFuZChbJ2lwJywnLWonLCctNCcs'
    'J2FkZHInLCdzaG93JywnZGV2Jywnd2F5ZHJvaWQwJ10sY2hlY2s9RmFsc2UpCiBpZiByZXN1bHQucmV0dXJuY29kZTpyZXR1'
    'cm4geydpbmRleCc6Tm9uZSwnbmV0d29ya3MnOltdfQogbGlua3M9anNvbi5sb2FkcyhyZXN1bHQuc3Rkb3V0KQogbmV0d29y'
    'a3M9c29ydGVkKHtzdHIoaXBhZGRyZXNzLmlwX25ldHdvcmsoZiJ7YVsnbG9jYWwnXX0ve2FbJ3ByZWZpeGxlbiddfSIsc3Ry'
    'aWN0PUZhbHNlKSkgZm9yIGxpbmsgaW4gbGlua3MgaWYgJ1VQJyBpbiBsaW5rLmdldCgnZmxhZ3MnLFtdKSBmb3IgYSBpbiBs'
    'aW5rLmdldCgnYWRkcl9pbmZvJyxbXSkgaWYgYS5nZXQoJ3Njb3BlJyk9PSdnbG9iYWwnfSkKIHJldHVybiB7J2luZGV4Jzps'
    'aW5rc1swXS5nZXQoJ2lmaW5kZXgnKSBpZiBsaW5rcyBlbHNlIE5vbmUsJ25ldHdvcmtzJzpuZXR3b3Jrc30KCmRlZiBzeW5j'
    'X3dheWRyb2lkX25ldHdvcmsoZm9yY2U9RmFsc2UpOgogIyBDYWxsZXIgaG9sZHMgb3BlcmF0aW9uLmxvY2suIE9ubHkgdGhp'
    'cyBWUE4ncyBzZXQvdGFibGUgYXJlIG1vZGlmaWVkLgogc3RhdGU9d2F5ZHJvaWRfbmV0d29yaygpO2NhY2hlPVJVTi8nd2F5'
    'ZHJvaWQtbmV0d29yay5qc29uJwogdHJ5OnByZXZpb3VzPWpzb24ubG9hZHMoY2FjaGUucmVhZF90ZXh0KCkpCiBleGNlcHQg'
    'KE9TRXJyb3IsVmFsdWVFcnJvcik6cHJldmlvdXM9Tm9uZQogaWYgbm90IGZvcmNlIGFuZCBzdGF0ZT09cHJldmlvdXM6cmV0'
    'dXJuCiByb3V0ZXM9anNvbi5sb2Fkcyh0dW5uZWwuY29tbWFuZChbJ2lwJywnLWonLCctNCcsJ3JvdXRlJywnc2hvdycsJ3Rh'
    'YmxlJyxQSFlTSUNBTF9UQUJMRV0pLnN0ZG91dCkKIHN0YWxlPXtyWydkc3QnXSBmb3IgciBpbiByb3V0ZXMgaWYgci5nZXQo'
    'J2RldicpPT0nd2F5ZHJvaWQwJyBhbmQgci5nZXQoJ2RzdCcpIG5vdCBpbiBzdGF0ZVsnbmV0d29ya3MnXX0KIGZvciBuZXR3'
    'b3JrIGluIHN0YXRlWyduZXR3b3JrcyddOgogIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLG5ldHdv'
    'cmssJ2RldicsJ3dheWRyb2lkMCcsJ3Njb3BlJywnbGluaycsJ3RhYmxlJyxQSFlTSUNBTF9UQUJMRV0pCiBydWxlcz0nZmx1'
    'c2ggc2V0IGluZXQgJyt0dW5uZWwuRlVMTF9HVUFSRCsnIHdheWRyb2lkX25ldHdvcmtzXG4nCiBpZiBzdGF0ZVsnbmV0d29y'
    'a3MnXTpydWxlcys9J2FkZCBlbGVtZW50IGluZXQgJyt0dW5uZWwuRlVMTF9HVUFSRCsnIHdheWRyb2lkX25ldHdvcmtzICcr'
    'bmZ0X3NldChzdGF0ZVsnbmV0d29ya3MnXSkrJ1xuJwogdHVubmVsLmNvbW1hbmQoWyduZnQnLCctZicsJy0nXSxkYXRhPXJ1'
    'bGVzKQogZm9yIG5ldHdvcmsgaW4gc3RhbGU6dHVubmVsLmNvbW1hbmQoWydpcCcsJ3JvdXRlJywnZGVsJyxuZXR3b3JrLCdk'
    'ZXYnLCd3YXlkcm9pZDAnLCd0YWJsZScsUEhZU0lDQUxfVEFCTEVdLGNoZWNrPUZhbHNlKQogY2FjaGUud3JpdGVfdGV4dChq'
    'c29uLmR1bXBzKHN0YXRlKSk7Y2FjaGUuY2htb2QoMG82MDApCgpkZWYgd2F0Y2hfd2F5ZHJvaWQoKToKIGltcG9ydCBzeXMK'
    'IGxhc3RfZXJyb3I9Tm9uZQogd2hpbGUgVHJ1ZToKICB0cnk6CiAgIFJVTi5ta2RpcihwYXJlbnRzPVRydWUsZXhpc3Rfb2s9'
    'VHJ1ZSkKICAgd2l0aCAoUlVOLydvcGVyYXRpb24ubG9jaycpLm9wZW4oJ2ErJykgYXMgbG9jazoKICAgIHRyeTpmY250bC5m'
    'bG9jayhsb2NrLGZjbnRsLkxPQ0tfRVh8ZmNudGwuTE9DS19OQikKICAgIGV4Y2VwdCBCbG9ja2luZ0lPRXJyb3I6cGFzcwog'
    'ICAgZWxzZToKICAgICBpZiB0dW5uZWwuZnVsbF9ndWFyZF9hY3RpdmUoKSBhbmQgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJytU'
    'VU4pLmV4aXN0cygpOnN5bmNfd2F5ZHJvaWRfbmV0d29yaygpCiAgIGxhc3RfZXJyb3I9Tm9uZQogIGV4Y2VwdCBFeGNlcHRp'
    'b24gYXMgZXhjOgogICBtZXNzYWdlPXN0cihleGMpCiAgIGlmIG1lc3NhZ2UhPWxhc3RfZXJyb3I6cHJpbnQoJ1dheWRyb2lk'
    'IG5ldHdvcmsgc3luYzogJyttZXNzYWdlLGZpbGU9c3lzLnN0ZGVycixmbHVzaD1UcnVlKQogICBsYXN0X2Vycm9yPW1lc3Nh'
    'Z2UKICB0aW1lLnNsZWVwKDEpCgpkZWYgaW5zdGFsbCgpOgogUGF0aCgnL2V0Yy9zeXN0ZW1kL3N5c3RlbS8nK1NFUlZJQ0Up'
    'LndyaXRlX3RleHQoVU5JVCkKIFBhdGgoJy9ldGMvc3lzdGVtZC9zeXN0ZW0vJytXQVlEUk9JRF9TRVJWSUNFKS53cml0ZV90'
    'ZXh0KFdBWURST0lEX1VOSVQpCiB0dW5uZWwuY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2RhZW1vbi1yZWxvYWQnXSkKCmRlZiBh'
    'cHBseSgpOgogcD1sb2FkKCk7c2V0dGluZ3M9YXBpLmxvYWRfc2V0dGluZ3MoKTtyb3V0ZT10dW5uZWwucGh5c2ljYWxfcm91'
    'dGUoKTtsYW49bG9jYWxfbmV0d29ya3Mocm91dGUpCiBhcGkuZW5zdXJlX3J1bnRpbWUoc2V0dGluZ3MpCiBjZmc9UlVOLydw'
    'b2xpY3kuanNvbic7dG1wPVJVTi8ncG9saWN5Lm5ldy5qc29uJwogdG1wLndyaXRlX3RleHQoanNvbi5kdW1wcyhjb25maWco'
    'cCkpKTtvcy5jaG1vZCh0bXAsMG82NDApO29zLmNob3duKHRtcCwwLGludChzZXR0aW5nc1sneHJheV9naWQnXSkpCiBjaGVj'
    'az10dW5uZWwuY29tbWFuZChbYXBpLlhSQVksJ3J1bicsJy10ZXN0JywnLWNvbmZpZycsdG1wXSxjaGVjaz1GYWxzZSkKIGlm'
    'IGNoZWNrLnJldHVybmNvZGU6cmFpc2UgUnVudGltZUVycm9yKCfQntCx0YDQsNCx0L7RgtGH0LjQuiDQuNGB0LrQu9GO0YfQ'
    'tdC90LjQuSDQvdC1INC/0YDQuNC90Y/QuyDQvdCw0YHRgtGA0L7QudC60LguJykKIHJ1bGVzPWZpcmV3YWxsKHAsbGFuLGlu'
    'dChzZXR0aW5nc1sneHJheV91aWQnXSkpCiByZXBsYWNlbWVudD0oJ2RlbGV0ZSB0YWJsZSBpbmV0ICcrdHVubmVsLkZVTExf'
    'R1VBUkQrJ1xuJyBpZiB0dW5uZWwuZnVsbF9ndWFyZF9hY3RpdmUoKSBlbHNlICcnKStydWxlcwogdHVubmVsLmNvbW1hbmQo'
    'WyduZnQnLCctYycsJy1mJywnLSddLGRhdGE9cmVwbGFjZW1lbnQpCiBvd25lcnNoaXA9UEFUSC53aXRoX25hbWUoJ3BvbGlj'
    'eS1uZXR3b3JrLmpzb24nKQogaWYgbm90IG93bmVyc2hpcC5leGlzdHMoKToKICBmb3IgdGFibGUgaW4gKFBIWVNJQ0FMX1RB'
    'QkxFLFZQTl9UQUJMRSk6CiAgIGlmIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3Nob3cnLCd0YWJsZScsdGFibGVd'
    'LGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKTpyYWlzZSBSdW50aW1lRXJyb3IoJ9Ci0LDQsdC70LjRhtCwINC80LDRgNGI'
    '0YDRg9GC0LjQt9Cw0YbQuNC4INC40YHQutC70Y7Rh9C10L3QuNC5INC30LDQvdGP0YLQsCDQtNGA0YPQs9C+0Lkg0L/RgNC+'
    '0LPRgNCw0LzQvNC+0LkuJykKICBleGlzdGluZz1qc29uLmxvYWRzKHR1bm5lbC5jb21tYW5kKFsnaXAnLCctaicsJy00Jywn'
    'cnVsZSddKS5zdGRvdXQpCiAgaWYgYW55KHIuZ2V0KCdwcmlvcml0eScpIGluICg3Niw3Nyw3OCkgZm9yIHIgaW4gZXhpc3Rp'
    'bmcpOnJhaXNlIFJ1bnRpbWVFcnJvcign0J/RgNC40L7RgNC40YLQtdGC0Ysg0LzQsNGA0YjRgNGD0YLQuNC30LDRhtC40Lgg'
    '0LjRgdC60LvRjtGH0LXQvdC40Lkg0LfQsNC90Y/RgtGLINC00YDRg9Cz0L7QuSDQv9GA0L7Qs9GA0LDQvNC80L7QuS4nKQog'
    'IHR1bm5lbC53cml0ZShvd25lcnNoaXAsanNvbi5kdW1wcyh7J3RhYmxlcyc6W1BIWVNJQ0FMX1RBQkxFLFZQTl9UQUJMRV19'
    'KSkKICMgQnVpbGQgcGh5c2ljYWwgYW5kIFZQTi1vbmx5IHRhYmxlcyBiZWZvcmUgYWxsb3dpbmcgYW55IG5ldyBtYXJrcy4K'
    'IGZvciB0YWJsZSBpbiAoUEhZU0lDQUxfVEFCTEUsVlBOX1RBQkxFKToKICB0dW5uZWwuY29tbWFuZChbJ2lwJywncm91dGUn'
    'LCdyZXBsYWNlJywndW5yZWFjaGFibGUnLCdkZWZhdWx0JywnbWV0cmljJywnMzI3NjAnLCd0YWJsZScsdGFibGVdKQogZm9y'
    'IG5ldHdvcmsgaW4gbGFuK1snMTY5LjI1NC4wLjAvMTYnLCcyMjQuMC4wLjAvNCddOgogIHR1bm5lbC5jb21tYW5kKFsnaXAn'
    'LCdyb3V0ZScsJ3JlcGxhY2UnLG5ldHdvcmssJ2Rldicscm91dGVbJ2RldiddLCdzY29wZScsJ2xpbmsnLCd0YWJsZScsUEhZ'
    'U0lDQUxfVEFCTEVdKQogdmlhX2FyZ3M9Wyd2aWEnLHJvdXRlWydnYXRld2F5J11dIGlmIHJvdXRlLmdldCgnZ2F0ZXdheScp'
    'IGVsc2UgW10KIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0JywqdmlhX2FyZ3MsJ2Rl'
    'dicscm91dGVbJ2RldiddLCdtZXRyaWMnLCcxMCcsJ3RhYmxlJyxQSFlTSUNBTF9UQUJMRV0pCiB0dW5uZWwuY29tbWFuZChb'
    'J2lwJywncm91dGUnLCdyZXBsYWNlJywnZGVmYXVsdCcsJ3ZpYScsJzE3Mi4yOS4yNDcuMicsJ2RldicsdHVubmVsLkZVTExf'
    'SE9TVCwnbWV0cmljJywnMTAnLCd0YWJsZScsVlBOX1RBQkxFXSkKIGZvciBwcmlvcml0eSxtYXJrLHRhYmxlIGluIFsoNzYs'
    'RElSRUNULFBIWVNJQ0FMX1RBQkxFKSwoNzcsVlBOLFZQTl9UQUJMRSldOgogIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdydWxl'
    'JywnZGVsJywncHJpb3JpdHknLHByaW9yaXR5LCdmd21hcmsnLHN0cihtYXJrKSwnbG9va3VwJyx0YWJsZV0sY2hlY2s9RmFs'
    'c2UpCiAgdHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdhZGQnLCdwcmlvcml0eScscHJpb3JpdHksJ2Z3bWFyaycsc3Ry'
    'KG1hcmspLCdsb29rdXAnLHRhYmxlXSkKICMgUmVwbGllcyB0byBhIGZvcndhcmRlZCBjb250YWluZXIgcmV0dXJuIHRocm91'
    'Z2ggaXRzIGNvbm5lY3RlZCBtYWluIHJvdXRlLgogdHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0'
    'eScsJzc4JywnaWlmJyxUVU4sJ2xvb2t1cCcsJ21haW4nXSxjaGVjaz1GYWxzZSkKIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdy'
    'dWxlJywnYWRkJywncHJpb3JpdHknLCc3OCcsJ2lpZicsVFVOLCdsb29rdXAnLCdtYWluJ10pCiAjIEEgdGVtcG9yYXJ5IGNs'
    'b3NlZCBzdGF0ZSBpcyBhY2NlcHRhYmxlOyBhbiB1bmd1YXJkZWQgc3RhdGUgaXMgbm90Lgogb3MucmVwbGFjZSh0bXAsY2Zn'
    'KQogdHVubmVsLndyaXRlKHR1bm5lbC5ST09ULydmdWxsLWd1YXJkLm5mdCcscnVsZXMpCiB0dW5uZWwuY29tbWFuZChbJ25m'
    'dCcsJy1mJywnLSddLGRhdGE9cmVwbGFjZW1lbnQpCiBzeW5jX3dheWRyb2lkX25ldHdvcmsoZm9yY2U9VHJ1ZSkKIGluc3Rh'
    'bGwoKQogdHVubmVsLmNvbW1hbmQoWydzeXN0ZW1jdGwnLCdyZXN0YXJ0JyxTRVJWSUNFXSkKIGZvciBfIGluIHJhbmdlKDgw'
    'KToKICBpZiBQYXRoKCcvc3lzL2NsYXNzL25ldC8nK1RVTikuZXhpc3RzKCk6YnJlYWsKICB0aW1lLnNsZWVwKC4xKQogZWxz'
    'ZTpyYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQtNCw0LvQvtGB0Ywg0LfQsNC/0YPRgdGC0LjRgtGMINC+0LHRgNCw0LHQ'
    'vtGC0YfQuNC6INC40YHQutC70Y7Rh9C10L3QuNC5LicpCiB0dW5uZWwuY29tbWFuZChbJ2lwJywncm91dGUnLCdyZXBsYWNl'
    'JywnZGVmYXVsdCcsJ2RldicsVFVOLCdtZXRyaWMnLCcxMCcsJ3RhYmxlJyx0dW5uZWwuRlVMTF9UQUJMRV0pCiB0dW5uZWwu'
    'Y29uZmlndXJlX3N5c3RlbV9kbnMoKQogdHVubmVsLmNsZWFyX2Ruc19tYXBwaW5ncygpCiAjIEV4cGxpY2l0bHkgcmVxdWVz'
    'dGVkIEROUyBleGNlcHRpb25zIG5lZWQgc3RhbGUgcG9ydC01MyBtYXBwaW5ncyByZW1vdmVkIHRvby4KIGZvciBwcm90byBp'
    'biAoJ3VkcCcsJ3RjcCcpOgogIHR1bm5lbC5jb21tYW5kKFsnY29ubnRyYWNrJywnLUQnLCctZicsJ2lwdjQnLCctcCcscHJv'
    'dG8sJy0tZHBvcnQnLCc1MycsJy0tcmVwbHktcG9ydC1zcmMnLHN0cihETlNfUE9SVCldLGNoZWNrPUZhbHNlKQoKCmRlZiBz'
    'dG9wKHJlbGVhc2U9RmFsc2UpOgogdHVubmVsLmNvbW1hbmQoWydzeXN0ZW1jdGwnLCdzdG9wJyxTRVJWSUNFXSxjaGVjaz1G'
    'YWxzZSkKIGlmIHJlbGVhc2UgYW5kIFBBVEgud2l0aF9uYW1lKCdwb2xpY3ktbmV0d29yay5qc29uJykuZXhpc3RzKCk6CiAg'
    'dHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0eScsJzc4JywnaWlmJyxUVU4sJ2xvb2t1cCcsJ21h'
    'aW4nXSxjaGVjaz1GYWxzZSkKICBmb3IgcHJpb3JpdHksbWFyayx0YWJsZSBpbiBbKDc2LERJUkVDVCxQSFlTSUNBTF9UQUJM'
    'RSksKDc3LFZQTixWUE5fVEFCTEUpXToKICAgdHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0eScs'
    'cHJpb3JpdHksJ2Z3bWFyaycsc3RyKG1hcmspLCdsb29rdXAnLHRhYmxlXSxjaGVjaz1GYWxzZSkKICAgdHVubmVsLmNvbW1h'
    'bmQoWydpcCcsJ3JvdXRlJywnZmx1c2gnLCd0YWJsZScsdGFibGVdLGNoZWNrPUZhbHNlKQogIFBBVEgud2l0aF9uYW1lKCdw'
    'b2xpY3ktbmV0d29yay5qc29uJykudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKCgpkZWYgY2hhbmdlKGFjdGlvbixjYXRlZ29y'
    'eT0nJyx2YWx1ZT0nJyxzdGF0ZT1Ob25lKToKIG9sZD1sb2FkKCk7cD1qc29uLmxvYWRzKGpzb24uZHVtcHMob2xkKSkKIGlm'
    'IGFjdGlvbj09J21vZGUnOgogIGlmIHZhbHVlIG5vdCBpbiAoJ2FsbCcsJ2luY2x1ZGUnKTpyYWlzZSBWYWx1ZUVycm9yKCfQ'
    'oNC10LbQuNC8OiBhbGwg0LjQu9C4IGluY2x1ZGUuJykKICBwWydtb2RlJ109dmFsdWUKIGVsaWYgYWN0aW9uLnN0YXJ0c3dp'
    'dGgoJ2luY2x1ZGUtJyk6CiAgaWYgYWN0aW9uIG5vdCBpbiAoJ2luY2x1ZGUtYWRkJywnaW5jbHVkZS1yZW1vdmUnKSBvciBj'
    'YXRlZ29yeSBub3QgaW4gQ0FURUdPUklFUzpyYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3QvtC1INC00LXQ'
    'udGB0YLQstC40LUg0YHQv9C40YHQutCwIFZQTi4nKQogIGlmIGNhdGVnb3J5PT0ncG9ydHMnIGFuZCBzdHIodmFsdWUpLmNv'
    'dW50KCc6Jyk9PTE6dmFsdWU9c3RyKHZhbHVlKSsnOm91dCcKICB2YWx1ZT1ub3JtYWxpemUoY2F0ZWdvcnksdmFsdWUpCiAg'
    'aWYgY2F0ZWdvcnk9PSdwb3J0cycgYW5kIG5vdCB2YWx1ZS5lbmRzd2l0aCgnOm91dCcpOnJhaXNlIFZhbHVlRXJyb3IoJ9CS'
    'INGB0L/QuNGB0LrQtSBWUE4g0LLRi9Cx0LjRgNCw0Y7RgtGB0Y8g0LjRgdGF0L7QtNGP0YnQuNC1INC/0L7RgNGC0YsgKDpv'
    'dXQpOyDQvtGC0LLQtdGC0Ysg0YHQtdGA0LLQtdGA0L7QsiDQvtGB0YLQsNGO0YLRgdGPIERJUkVDVC4nKQogIGlmIGFjdGlv'
    'bj09J2luY2x1ZGUtYWRkJyBhbmQgdmFsdWUgbm90IGluIHBbJ2luY2x1ZGUnXVtjYXRlZ29yeV06cFsnaW5jbHVkZSddW2Nh'
    'dGVnb3J5XS5hcHBlbmQodmFsdWUpCiAgaWYgYWN0aW9uPT0naW5jbHVkZS1yZW1vdmUnOnBbJ2luY2x1ZGUnXVtjYXRlZ29y'
    'eV09W3ggZm9yIHggaW4gcFsnaW5jbHVkZSddW2NhdGVnb3J5XSBpZiB4IT12YWx1ZV0KIGVsaWYgYWN0aW9uPT0nd2F5ZHJv'
    'aWQnOnBbJ3dheWRyb2lkX2RpcmVjdCddPWJvb2woc3RhdGUpCiBlbGlmIGFjdGlvbj09J2Jhc2UnOgogIGlmIGNhdGVnb3J5'
    'IG5vdCBpbiBCQVNFIG9yIHZhbHVlIG5vdCBpbiB7ZVsnaWQnXSBmb3IgZSBpbiBCQVNFW2NhdGVnb3J5XX06cmFpc2UgVmFs'
    'dWVFcnJvcign0J3QtdC40LfQstC10YHRgtC90L7QtSDQsdCw0LfQvtCy0L7QtSDQv9GA0LDQstC40LvQvi4nKQogIGtleT1j'
    'YXRlZ29yeSsnOicrdmFsdWUKICBwWydkaXNhYmxlZF9iYXNlJ109W3ggZm9yIHggaW4gcFsnZGlzYWJsZWRfYmFzZSddIGlm'
    'IHghPWtleV0KICBpZiBub3Qgc3RhdGU6cFsnZGlzYWJsZWRfYmFzZSddLmFwcGVuZChrZXkpCiBlbGlmIGFjdGlvbiBpbiAo'
    'J2FkZCcsJ3JlbW92ZScpOgogIGlmIGNhdGVnb3J5IG5vdCBpbiBDQVRFR09SSUVTOnJhaXNlIFZhbHVlRXJyb3IoJ9Cd0LXQ'
    'uNC30LLQtdGB0YLQvdCw0Y8g0LrQsNGC0LXQs9C+0YDQuNGPLicpCiAgdmFsdWU9bm9ybWFsaXplKGNhdGVnb3J5LHZhbHVl'
    'KQogIGlmIGFjdGlvbj09J2FkZCcgYW5kIHZhbHVlIG5vdCBpbiBwW2NhdGVnb3J5XTpwW2NhdGVnb3J5XS5hcHBlbmQodmFs'
    'dWUpCiAgaWYgYWN0aW9uPT0ncmVtb3ZlJzpwW2NhdGVnb3J5XT1beCBmb3IgeCBpbiBwW2NhdGVnb3J5XSBpZiB4IT12YWx1'
    'ZV0KIGVsc2U6cmFpc2UgVmFsdWVFcnJvcign0J3QtdC40LfQstC10YHRgtC90L7QtSDQtNC10LnRgdGC0LLQuNC1LicpCiBp'
    'ZiBwPT1vbGQ6cmV0dXJuIHB1YmxpYygpCiBpZiB0dW5uZWwuZnVsbF9ndWFyZF9hY3RpdmUoKSBhbmQgbm90IFBhdGgoJy9z'
    'eXMvY2xhc3MvbmV0LycrdHVubmVsLkZVTExfSE9TVCkuZXhpc3RzKCk6CiAgcmFpc2UgUnVudGltZUVycm9yKCdWUE4g0LLQ'
    'vtGB0YHRgtCw0L3QsNCy0LvQuNCy0LDQtdGC0YHRjy4g0J/QvtCy0YLQvtGA0LjRgtC1INC40LfQvNC10L3QtdC90LjQtSDQ'
    'v9GA0LDQstC40Lsg0L/QvtGB0LvQtSDQv9C+0LTQutC70Y7Rh9C10L3QuNGPOyDQv9GA0LXQttC90LjQtSDQv9GA0LDQstC4'
    '0LvQsCDRgdC+0YXRgNCw0L3QtdC90YsuJykKIGlmIGFjdGlvbj09J21vZGUnOgogICMgQW4gdXBkYXRlIGNhbiBsZWF2ZSB0'
    'aGUgb2xkIHdvcmtlciBydW5uaW5nIHRvIHByZXNlcnZlIGEgbGl2ZSB0dW5uZWwuIEEKICAjIHdvcmtlciBmcm9tIGJlZm9y'
    'ZSBpbmNsdWRlIG1vZGUgd291bGQgcmVhcHBseSBmdWxsIG1vZGUgb24gaXRzIG5leHQgcmV0cnkuCiAgbWFpbl9waWQ9dHVu'
    'bmVsLmNvbW1hbmQoWydzeXN0ZW1jdGwnLCdzaG93JywnLXAnLCdNYWluUElEJywnLS12YWx1ZScsdHVubmVsLlVOSVRdLGNo'
    'ZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKQogIGlmIG1haW5fcGlkLmlzZGVjaW1hbCgpIGFuZCBtYWluX3BpZCE9JzAnIGFu'
    'ZCBtYWluX3BpZCE9c3RyKHR1bm5lbC5zYXZlZCgpLmdldCgncm91dGluZ193b3JrZXJfcGlkJykpOgogICByYWlzZSBSdW50'
    'aW1lRXJyb3IoJ9Cg0LDQsdC+0YLQsNC10YIg0YLRg9C90L3QtdC70YwsINC30LDQv9GD0YnQtdC90L3Ri9C5INC00L4g0L7Q'
    'sdC90L7QstC70LXQvdC40Y8uINCS0YvQv9C+0LvQvdC40YLQtSB2cG4gcmVwYWlyLCDQt9Cw0YLQtdC8INC/0L7QstGC0L7R'
    'gNC40YLQtSDRgdC80LXQvdGDINGA0LXQttC40LzQsC4nKQogc2F2ZShwKQogaWYgdHVubmVsLmZ1bGxfZ3VhcmRfYWN0aXZl'
    'KCkgYW5kIFBhdGgoJy9zeXMvY2xhc3MvbmV0LycrdHVubmVsLkZVTExfSE9TVCkuZXhpc3RzKCk6CiAgdHJ5OmFwcGx5KCkK'
    'ICBleGNlcHQgRXhjZXB0aW9uOgogICBzYXZlKG9sZCkKICAgdHJ5OmFwcGx5KCkKICAgZXhjZXB0IEV4Y2VwdGlvbjpwYXNz'
    'CiAgIHJhaXNlCiByZXR1cm4gcHVibGljKCkKCmRlZiBlbnN1cmVfcm91dGUoKToKIGlmIFBhdGgoJy9zeXMvY2xhc3MvbmV0'
    'LycrVFVOKS5leGlzdHMoKToKICB0dW5uZWwuY29tbWFuZChbJ2lwJywncm91dGUnLCdyZXBsYWNlJywnZGVmYXVsdCcsJ2Rl'
    'dicsVFVOLCdtZXRyaWMnLCcxMCcsJ3RhYmxlJyx0dW5uZWwuRlVMTF9UQUJMRV0pCiBlbHNlOnJhaXNlIFJ1bnRpbWVFcnJv'
    'cigncG9saWN5X2VuZ2luZV91bmF2YWlsYWJsZScpCg=='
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
    'b3V0ZS4iIiIKaW1wb3J0IGpzb24sbWF0aCxvcyx0aW1lCmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aApjbGFzcyBSYW5raW5n'
    'OgogZGVmIF9faW5pdF9fKHNlbGYscGF0aCxpZHMpOnNlbGYucGF0aD1QYXRoKHBhdGgpO3NlbGYuaWRzPXR1cGxlKGlkcyk7'
    'c2VsZi5kYXRhPU5vbmUKIGRlZiBsb2FkKHNlbGYpOgogIHRyeToKICAgdmFsdWU9anNvbi5sb2FkcyhzZWxmLnBhdGgucmVh'
    'ZF90ZXh0KCkpCiAgIGlmIG5vdCBpc2luc3RhbmNlKHZhbHVlLGRpY3QpOnJldHVybiBGYWxzZQogICBpZiB2YWx1ZS5nZXQo'
    'J3NjaGVtYScpIT0yIG9yIHNldCh2YWx1ZS5nZXQoJ2VudHJpZXMnLHt9KSkhPXNldChzZWxmLmlkcyk6cmV0dXJuIEZhbHNl'
    'CiAgIGlmIHNvcnRlZCh2YWx1ZS5nZXQoJ29yZGVyJyxbXSkpIT1zb3J0ZWQoc2VsZi5pZHMpOnJldHVybiBGYWxzZQogICBm'
    'b3IgZSBpbiB2YWx1ZVsnZW50cmllcyddLnZhbHVlcygpOgogICAgaWYgbm90IGlzaW5zdGFuY2UoZSxkaWN0KTpyZXR1cm4g'
    'RmFsc2UKICAgIGZvciBrZXkgaW4gKCdzY29yZScsJ2Rvd25sb2FkX21icHMnLCd1cGxvYWRfbWJwcycsJ2xhdGVuY3lfbXMn'
    'KToKICAgICB2PWUuZ2V0KGtleSwwKQogICAgIGlmIHR5cGUodikgbm90IGluIChpbnQsZmxvYXQpIG9yIG5vdCBtYXRoLmlz'
    'ZmluaXRlKHYpIG9yIHY8MDpyZXR1cm4gRmFsc2UKICAgc2VsZi5kYXRhPXZhbHVlO3JldHVybiBUcnVlCiAgZXhjZXB0IChP'
    'U0Vycm9yLFZhbHVlRXJyb3IsVHlwZUVycm9yLEF0dHJpYnV0ZUVycm9yKTpyZXR1cm4gRmFsc2UKIGRlZiBzYXZlKHNlbGYp'
    'OgogIHNlbGYucGF0aC5wYXJlbnQubWtkaXIocGFyZW50cz1UcnVlLGV4aXN0X29rPVRydWUpCiAgdG1wPXNlbGYucGF0aC53'
    'aXRoX3N1ZmZpeCgnLm5ldycpO2ZkPW9zLm9wZW4odG1wLG9zLk9fV1JPTkxZfG9zLk9fQ1JFQVR8b3MuT19UUlVOQ3xvcy5P'
    'X05PRk9MTE9XLDBvNjAwKQogIHdpdGggb3MuZmRvcGVuKGZkLCd3JykgYXMgZjpqc29uLmR1bXAoc2VsZi5kYXRhLGYsc2Vw'
    'YXJhdG9ycz0oJywnLCc6JykpCiAgb3MucmVwbGFjZSh0bXAsc2VsZi5wYXRoKQogZGVmIGJ1aWxkKHNlbGYsbWVhc3VyZW1l'
    'bnRzKToKICBlbnRyaWVzPXt9CiAgZm9yIGlkZW50aXR5IGluIHNlbGYuaWRzOgogICBtPW1lYXN1cmVtZW50c1tpZGVudGl0'
    'eV07b2s9bS5nZXQoJ29rJyxGYWxzZSkKICAgZG93bj1tYXgoMCxmbG9hdChtLmdldCgnZG93bmxvYWRfbWJwcycsMCkpKTt1'
    'cD1tYXgoMCxmbG9hdChtLmdldCgndXBsb2FkX21icHMnLDApKSkKICAgc2NvcmU9KDIqZG93bip1cC8oZG93bit1cCkgaWYg'
    'ZG93bit1cCBlbHNlIDEpLygxK21heCgwLGZsb2F0KG0uZ2V0KCdsYXRlbmN5X21zJywwKSkpLzIwMCkgaWYgb2sgZWxzZSAw'
    'CiAgIGVudHJpZXNbaWRlbnRpdHldPXtrOnYgZm9yIGssdiBpbiBtLml0ZW1zKCkgaWYgayBub3QgaW4gKCdsb3NzZXMnLCdy'
    'ZWFzb24nLCdsYXN0X2ZhaWx1cmUnKX0KICAgZW50cmllc1tpZGVudGl0eV1bJ3Njb3JlJ109cm91bmQoc2NvcmUsMykKICBz'
    'ZWxmLmRhdGE9eydzY2hlbWEnOjIsJ2NyZWF0ZWQnOmludCh0aW1lLnRpbWUoKSksJ2VudHJpZXMnOmVudHJpZXMsCiAgICAg'
    'ICAgICAgICAnb3JkZXInOnNvcnRlZChzZWxmLmlkcyxrZXk9bGFtYmRhIHg6ZW50cmllc1t4XVsnc2NvcmUnXSxyZXZlcnNl'
    'PVRydWUpfQogIHNlbGYuc2F2ZSgpCiBkZWYgY2FuZGlkYXRlcyhzZWxmKTpyZXR1cm4gbGlzdChzZWxmLmRhdGFbJ29yZGVy'
    'J10pCiBkZWYgYm9vdHN0cmFwKHNlbGYpOgogIHNlbGYuZGF0YT17J3NjaGVtYSc6MiwnY3JlYXRlZCc6MCwnZW50cmllcyc6'
    'e2lkZW50aXR5Onsnc2NvcmUnOjB9IGZvciBpZGVudGl0eSBpbiBzZWxmLmlkc30sJ29yZGVyJzpsaXN0KHNlbGYuaWRzKX0K'
    'IGRlZiBuZXh0X2FmdGVyKHNlbGYsaWRlbnRpdHkpOgogIG9yZGVyPXNlbGYuZGF0YVsnb3JkZXInXTtwb3M9b3JkZXIuaW5k'
    'ZXgoaWRlbnRpdHkpKzEKICByZXR1cm4gb3JkZXJbcG9zXSBpZiBwb3M8bGVuKG9yZGVyKSBlbHNlIE5vbmUK'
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
 return {'connecting':connecting,'active':active,'guard':st['guard'],'manager_version':MANAGER_VERSION,'tunnel':st,'policy':policy.public(),'backend':'Evgenium','active_profile':'Evgenium' if active else None}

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
 return args.cmd not in (None,'status','version','logs','rules','watch','live-support','internal-live-support','internal-public-port','internal-waydroid-watch','internal-vpn-tunnel','internal-vpn-tunnel-cleanup','internal-tls-client','internal-vpn-pause-main') and not (args.cmd=='ui' and args.ui_cmd in ('state','running'))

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
   if cmd is None:print('\nКоманды: vpn on | off | repair | status --ip | watch | rules | update\nНастройки: vpn mode | include | app | direct | port | dns | base | waydroid | token\nПодробно: vpn --help')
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
