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

MANAGER_VERSION = "0.7.2"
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
    'SE9TVF0pCiAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnc2V0JyxGVUxMX0hPU1QsJ210dScsJzE0MDAnLCd1cCddKQogICAg'
    'Y29tbWFuZChbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9IT1NULCd0eHF1ZXVlbGVuJywnNDA5NiddLGNoZWNrPUZhbHNlKQog'
    'ICAgY29tbWFuZChbJ3RjJywncWRpc2MnLCdyZXBsYWNlJywnZGV2JyxGVUxMX0hPU1QsJ3Jvb3QnLCdmcSddLGNoZWNrPUZh'
    'bHNlKQogICAgaW5zaWRlKFsnaXAnLCdhZGRyJywncmVwbGFjZScsJzE3Mi4yOS4yNDcuMi8zMCcsJ2RldicsRlVMTF9QRUVS'
    'XSkKICAgIGluc2lkZShbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCdtdHUnLCcxNDAwJywndXAnXSkKICAgIGluc2lk'
    'ZShbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCd0eHF1ZXVlbGVuJywnNDA5NiddLGNoZWNrPUZhbHNlKQogICAgaW5z'
    'aWRlKFsndGMnLCdxZGlzYycsJ3JlcGxhY2UnLCdkZXYnLEZVTExfUEVFUiwncm9vdCcsJ2ZxJ10sY2hlY2s9RmFsc2UpCiAg'
    'ICBpbnNpZGUoWydzeXNjdGwnLCctcXcnLCduZXQuaXB2NC5jb25mLmFsbC5mb3J3YXJkaW5nPTEnLCduZXQuaXB2NC5jb25m'
    'LmFsbC5ycF9maWx0ZXI9MCddKQogICAgIyBTdHJvbmdTd2FuJ3MgY2F0Y2gtYWxsIHJvdXRlIG11c3Qgbm90IGNhcHR1cmUg'
    'cmVwbGllcyB0byB0aGUgaG9zdC1mYWNpbmcgaW50ZXJmYWNlLgogICAgaW5zaWRlKFsnaXAnLCdydWxlJywnZGVsJywncHJp'
    'b3JpdHknLCc5MCcsJ3RvJyxGVUxMX05FVCwnbG9va3VwJywnbWFpbiddLGNoZWNrPUZhbHNlKQogICAgaW5zaWRlKFsnaXAn'
    'LCdydWxlJywnYWRkJywncHJpb3JpdHknLCc5MCcsJ3RvJyxGVUxMX05FVCwnbG9va3VwJywnbWFpbiddKQogICAgZGVsZXRp'
    'b25zID0gJycKICAgIGZvciBmYW1pbHksdGFibGUgaW4gWygnaW5ldCcsJ2V2bl9mdWxsX2ZvcndhcmQnKSwoJ25ldGRldics'
    'J2V2bl9mdWxsX3dpcmUnKV06CiAgICAgICAgaWYgaW5zaWRlKFsnbmZ0JywnbGlzdCcsJ3RhYmxlJyxmYW1pbHksdGFibGVd'
    'LGNoZWNrPUZhbHNlKS5yZXR1cm5jb2RlID09IDA6CiAgICAgICAgICAgIGRlbGV0aW9ucyArPSBmJ2RlbGV0ZSB0YWJsZSB7'
    'ZmFtaWx5fSB7dGFibGV9XG4nCiAgICBydWxlcyA9IGRlbGV0aW9ucyArIGYnJyd0YWJsZSBpbmV0IGV2bl9mdWxsX2Zvcndh'
    'cmQge3sKIGNoYWluIGZvcndhcmQge3sgdHlwZSBmaWx0ZXIgaG9vayBmb3J3YXJkIHByaW9yaXR5IC01OyBwb2xpY3kgZHJv'
    'cDsKICBpaWZuYW1lICJ7RlVMTF9QRUVSfSIgb2lmbmFtZSAie1BFRVJ9IiBpcCBzYWRkciAxNzIuMjkuMjQ3LjEgYWNjZXB0'
    'CiAgaWlmbmFtZSB7eyAie1BFRVJ9IiwgImxvIiB9fSBvaWZuYW1lICJ7RlVMTF9QRUVSfSIgaXAgZGFkZHIgMTcyLjI5LjI0'
    'Ny4xIGlwc2VjIGluIHJlcWlkIHtSRVFJRH0gY3Qgc3RhdGUgZXN0YWJsaXNoZWQscmVsYXRlZCBhY2NlcHQKIH19CiBjaGFp'
    'biBuYXQge3sgdHlwZSBuYXQgaG9vayBwb3N0cm91dGluZyBwcmlvcml0eSBzcmNuYXQ7IHBvbGljeSBhY2NlcHQ7CiAgaXAg'
    'c2FkZHIgMTcyLjI5LjI0Ny4xIG9pZm5hbWUgIntQRUVSfSIgc25hdCBpcCB0byB7dmlwfQogfX0KfX0KdGFibGUgbmV0ZGV2'
    'IGV2bl9mdWxsX3dpcmUge3sKIGNoYWluIGVncmVzcyB7eyB0eXBlIGZpbHRlciBob29rIGVncmVzcyBkZXZpY2UgIntQRUVS'
    'fSIgcHJpb3JpdHkgMDsgcG9saWN5IGRyb3A7CiAgZXRoZXIgdHlwZSBhcnAgYWNjZXB0CiAgaXAgZGFkZHIge2FkZHJlc3N9'
    'IHVkcCBkcG9ydCB7QUNUSVZFWydwb3J0J119IGFjY2VwdAogIGlwIGRhZGRyIDM4LjE4MC4xNjQuNjcgdGNwIGRwb3J0IHt7'
    'IDI0NTcxLCAyNDU3OCwgMjQ1ODIgfX0gYWNjZXB0CiAgaXAgZGFkZHIgMTk1LjIwOS4yMTEuMTYzIHRjcCBkcG9ydCB7eyAy'
    'NDU3OSwgMjQ1ODMgfX0gYWNjZXB0CiAgaXAgZGFkZHIge3sgeycsICcuam9pbihkaWN0LmZyb21rZXlzKChTRVJWRVIsIGFk'
    'ZHJlc3MpKSl9IH19IHRjcCBkcG9ydCA4NDQzIGFjY2VwdAogfX0KfX0nJycKICAgIGluc2lkZShbJ25mdCcsJy1jJywnLWYn'
    'LCctJ10sZGF0YT1ydWxlcykKICAgIGluc2lkZShbJ25mdCcsJy1mJywnLSddLGRhdGE9cnVsZXMpCiAgICAjIFJlcGxhY2Ug'
    'dGhlIG9yaWdpbmFsIGxhYiBmb3J3YXJkIGRyb3A7IGhvc3QgaW5ncmVzcyByZW1haW5zIGNvbnN0cmFpbmVkIGJ5IGZ1bGxf'
    'Zm9yd2FyZC4KICAgIGluc2lkZShbJ25mdCcsJ2ZsdXNoJywnY2hhaW4nLCdpbmV0JyxOQU1FU1BBQ0VfR1VBUkQsJ2Zvcndh'
    'cmQnXSkKICAgIGluc2lkZShbJ25mdCcsJ2FkZCcsJ3J1bGUnLCdpbmV0JyxOQU1FU1BBQ0VfR1VBUkQsJ2ZvcndhcmQnLCdp'
    'aWZuYW1lJyxGVUxMX1BFRVIsJ21ldGEnLCduZnByb3RvJywnaXB2NCcsJ2FjY2VwdCddKQogICAgaW5zaWRlKFsnbmZ0Jywn'
    'YWRkJywncnVsZScsJ2luZXQnLE5BTUVTUEFDRV9HVUFSRCwnZm9yd2FyZCcsJ29pZm5hbWUnLEZVTExfUEVFUiwnaXBzZWMn'
    'LCdpbicsJ3JlcWlkJyxzdHIoUkVRSUQpLCdjdCcsJ3N0YXRlJywnZXN0YWJsaXNoZWQscmVsYXRlZCcsJ2FjY2VwdCddKQoK'
    'Cl9FR1JFU1NfUFJPQkVTID0gKCdodHRwczovLzEuMS4xLjEvY2RuLWNnaS90cmFjZScsICdodHRwczovL2FwaS5pcGlmeS5v'
    'cmcnKQpfZWdyZXNzX3ByZWZlcnJlZCA9IDAKCgpkZWYgcGFyc2VfZXhpdChib2R5LCB0cmFjZSk6CiAgICB2YWx1ZXMgPSBb'
    'bGluZVszOl0gZm9yIGxpbmUgaW4gYm9keS5zcGxpdGxpbmVzKCkgaWYgbGluZS5zdGFydHN3aXRoKCdpcD0nKV0gaWYgdHJh'
    'Y2UgZWxzZSBbYm9keS5zdHJpcCgpXQogICAgaWYgbGVuKHZhbHVlcykgIT0gMToKICAgICAgICByZXR1cm4gTm9uZQogICAg'
    'dHJ5OgogICAgICAgIHJldHVybiBzdHIoaXBhZGRyZXNzLklQdjRBZGRyZXNzKHZhbHVlc1swXSkpCiAgICBleGNlcHQgaXBh'
    'ZGRyZXNzLkFkZHJlc3NWYWx1ZUVycm9yOgogICAgICAgIHJldHVybiBOb25lCgoKZGVmIHByb2JlX2VncmVzcyhydW4sIG9y'
    'ZGVyLCBwcm94eV9hcmdzPSgpKToKICAgICIiIlJldHVybiB0aGUgZmlyc3QgdmVyaWZpZWQgSVAsIGluY2x1ZGluZyBhIHdy'
    'b25nIGV4aXQsIGFuZCBpdHMgcHJvYmUgaW5kZXguIiIiCiAgICBmb3IgaW5kZXggaW4gb3JkZXI6CiAgICAgICAgdXJsID0g'
    'X0VHUkVTU19QUk9CRVNbaW5kZXhdCiAgICAgICAgdHJ5OgogICAgICAgICAgICByZXN1bHQgPSBydW4oWydjdXJsJywnLTQn'
    'LCpwcm94eV9hcmdzLCctLWZhaWwnLCctLXNpbGVudCcsJy0tc2hvdy1lcnJvcicsCiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgJy0tY29ubmVjdC10aW1lb3V0JywnMycsJy0tbWF4LXRpbWUnLCc1JywnLS1tYXgtZmlsZXNpemUnLCczMjc2OCcsdXJs'
    'XSx0aW1lb3V0PTcsY2hlY2s9RmFsc2UpCiAgICAgICAgZXhjZXB0IChPU0Vycm9yLHN1YnByb2Nlc3MuVGltZW91dEV4cGly'
    'ZWQpOgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIGlmIHJlc3VsdC5yZXR1cm5jb2RlICE9IDA6CiAgICAgICAgICAg'
    'IGNvbnRpbnVlCiAgICAgICAgb2JzZXJ2ZWQgPSBwYXJzZV9leGl0KHJlc3VsdC5zdGRvdXQsIGluZGV4ID09IDApCiAgICAg'
    'ICAgaWYgb2JzZXJ2ZWQgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBvYnNlcnZlZCwgaW5kZXgKICAgIHJldHVy'
    'biBOb25lLCBOb25lCgoKZGVmIGVncmVzc19oZWFsdGgoKToKICAgIGdsb2JhbCBfZWdyZXNzX3ByZWZlcnJlZAogICAgb2Jz'
    'ZXJ2ZWQsIGluZGV4ID0gcHJvYmVfZWdyZXNzKGluc2lkZSwgKF9lZ3Jlc3NfcHJlZmVycmVkLCAxLV9lZ3Jlc3NfcHJlZmVy'
    'cmVkKSwgKCctLW5vcHJveHknLCcqJykpCiAgICBpZiBvYnNlcnZlZCAhPSAnMzguMTgwLjE2NC42Nyc6CiAgICAgICAgcmV0'
    'dXJuIEZhbHNlCiAgICBfZWdyZXNzX3ByZWZlcnJlZCA9IGluZGV4CiAgICByZXR1cm4gVHJ1ZQoKCmRlZiBzZWxlY3RlZF9o'
    'b3N0X2VncmVzcygpOgogICAgIyBDaGVjayB0aGUgaG9zdCBjbGFzc2lmaWVyIGFuZCBWUE4gcm91dGUgd2l0aCBhIG51bWVy'
    'aWMgSFRUUFMgZW5kcG9pbnQgZmlyc3QuCiAgICAjIFNPQ0tTIHJlc29sdmVzIHRoZSBmYWxsYmFjayBob3N0bmFtZSBpdHNl'
    'bGYsIGluZGVwZW5kZW50bHkgb2YgcmVzb2x2LmNvbmYuCiAgICBvYnNlcnZlZCwgXyA9IHByb2JlX2VncmVzcyhjb21tYW5k'
    'LCAoMCwgMSksCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAoJy0tbm9wcm94eScsJycsJy0tc29ja3M1LWhvc3Ru'
    'YW1lJywnMTI3LjAuMC4xOjE4NTU0JykpCiAgICByZXR1cm4gb2JzZXJ2ZWQKCgpkZWYgcGF0aF9oZWFsdGh5KGRhZW1vbiwg'
    'Y2hlY2tfZWdyZXNzPVRydWUpOgogICAgIyBUaGUgcHJpdmF0ZSBkaWFnbm9zdGljIEhUVFAgY29sbGVjdG9yIGlzIG5vdCBw'
    'YXJ0IG9mIHRoZSBWUE4gZGF0YSBwbGFuZS4KICAgICMgSXRzIG91dGFnZS9yZXN0YXJ0IG11c3Qgbm90IGRpc2NhcmQgYSB3'
    'b3JraW5nIHJvdXRlJ3MgdGhyZWUtbG9zcyBidWRnZXQuCiAgICByZXR1cm4gKGRhZW1vbi5wb2xsKCkgaXMgTm9uZSBhbmQg'
    'aW5zdGFsbGVkKCkKICAgICAgICAgICAgYW5kIChUTFNfUFJPQ0VTUyBpcyBOb25lIG9yIFRMU19QUk9DRVNTLnBvbGwoKSBp'
    'cyBOb25lKQogICAgICAgICAgICBhbmQgKG5vdCBjaGVja19lZ3Jlc3Mgb3IgZWdyZXNzX2hlYWx0aCgpKSkKCgpkZWYgcmV0'
    'aXJlX3ByZXZpb3VzX2Nvbm5lY3Rpb25zKGFkZHJlc3Nlcyk6CiAgICAjIFRoZSBmaXJld2FsbCBhbHJlYWR5IGJsb2NrcyBv'
    'bGQgbm9uLWV4ZW1wdCBmbG93cy4gRG8gbm90IGtpbGwgYWxsIHNvY2tldHMKICAgICMgc2hhcmluZyBhIHBoeXNpY2FsIHNv'
    'dXJjZSBhZGRyZXNzOiB0aGF0IGRlc3Ryb3lzIFNTSCwgTEFOIGFuZCBhcHAgZXhjbHVzaW9ucy4KICAgICMgT25seSB0aGlz'
    'IG1hbmFnZXIncyBETlMgdHJhbnNsYXRpb25zIG5lZWQgZXhwbGljaXQgcmV0aXJlbWVudCAoaGFuZGxlZCBhYm92ZSkuCiAg'
    'ICByZXR1cm4KCgpkZWYgc3lzdGVtX2Ruc19oZWFsdGgocmVzb2x2X2NvbmY9UGF0aCgnL2V0Yy9yZXNvbHYuY29uZicpKToK'
    'ICAgICMgZ2V0YWRkcmluZm8vY3VybCBtYXkgdXNlIG5zcy1yZXNvbHZlIG92ZXIgYSBVbml4IHNvY2tldCBhbmQgbWlzcyBh'
    'IGJyb2tlbgogICAgIyBVRFAgc3R1YiB1c2VkIGJ5IG90aGVyIGFwcGxpY2F0aW9ucy4gRXhlcmNpc2UgcmVzb2x2LmNvbmYg'
    'aW5kZXBlbmRlbnRseS4KICAgIHRyeToKICAgICAgICBsaW5lcyA9IHJlc29sdl9jb25mLnJlYWRfdGV4dCgpLnNwbGl0bGlu'
    'ZXMoKQogICAgZXhjZXB0IChPU0Vycm9yLCBVbmljb2RlRXJyb3IpOgogICAgICAgIHJldHVybiBGYWxzZQogICAgc2VydmVy'
    'cyA9IFtsaW5lLnNwbGl0KClbMV0gZm9yIGxpbmUgaW4gbGluZXMKICAgICAgICAgICAgICAgaWYgbGluZS5zcGxpdCgpWzox'
    'XSA9PSBbJ25hbWVzZXJ2ZXInXSBhbmQgbGVuKGxpbmUuc3BsaXQoKSkgPj0gMl1bOjNdCiAgICBmb3Igc2VydmVyIGluIHNl'
    'cnZlcnM6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBmYW1pbHkgPSBzb2NrZXQuQUZfSU5FVDYgaWYgaXBhZGRyZXNzLmlw'
    'X2FkZHJlc3Moc2VydmVyKS52ZXJzaW9uID09IDYgZWxzZSBzb2NrZXQuQUZfSU5FVAogICAgICAgICAgICB0cmFuc2FjdGlv'
    'biA9IHNlY3JldHMudG9rZW5fYnl0ZXMoMikKICAgICAgICAgICAgcXVlcnkgPSB0cmFuc2FjdGlvbitiJ1x4MDFceDAwXHgw'
    'MFx4MDFceDAwXHgwMFx4MDBceDAwXHgwMFx4MDAnCiAgICAgICAgICAgIHF1ZXJ5ICs9IGInXHgwM2FwaVx4MDVpcGlmeVx4'
    'MDNvcmdceDAwXHgwMFx4MDFceDAwXHgwMScKICAgICAgICAgICAgd2l0aCBzb2NrZXQuc29ja2V0KGZhbWlseSwgc29ja2V0'
    'LlNPQ0tfREdSQU0pIGFzIHJlc29sdmVyOgogICAgICAgICAgICAgICAgcmVzb2x2ZXIuc2V0dGltZW91dCgyKQogICAgICAg'
    'ICAgICAgICAgcmVzb2x2ZXIuY29ubmVjdCgoc2VydmVyLCA1MykpCiAgICAgICAgICAgICAgICByZXNvbHZlci5zZW5kKHF1'
    'ZXJ5KQogICAgICAgICAgICAgICAgYW5zd2VyID0gcmVzb2x2ZXIucmVjdig0MDk2KQogICAgICAgICAgICBpZiAobGVuKGFu'
    'c3dlcikgPj0gMTIgYW5kIGFuc3dlcls6Ml0gPT0gdHJhbnNhY3Rpb24gYW5kCiAgICAgICAgICAgICAgICAgICAgYW5zd2Vy'
    'WzJdICYgMHg4MCBhbmQgYW5zd2VyWzNdICYgMTUgPT0gMCBhbmQKICAgICAgICAgICAgICAgICAgICBpbnQuZnJvbV9ieXRl'
    'cyhhbnN3ZXJbNjo4XSwgJ2JpZycpID4gMCk6CiAgICAgICAgICAgICAgICByZXR1cm4gVHJ1ZQogICAgICAgIGV4Y2VwdCAo'
    'T1NFcnJvciwgVmFsdWVFcnJvcik6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICByZXR1cm4gRmFsc2UKCgpkZWYgc3RhcnRf'
    'bmFtZXNwYWNlX2RucygpOgogICAgIiIiQSBwcml2YXRlIEROUyBlbmRwb2ludCByZWFjaGFibGUgb25seSBvdmVyIHRoZSBo'
    'b3N0L25hbWVzcGFjZSB2ZXRoLiIiIgogICAgZ2xvYmFsIEROU19QUk9DRVNTCiAgICBpZiBETlNfUFJPQ0VTUyBpcyBub3Qg'
    'Tm9uZSBhbmQgRE5TX1BST0NFU1MucG9sbCgpIGlzIE5vbmU6cmV0dXJuCiAgICBjZmcgPSB7J2xvZyc6eydsb2dsZXZlbCc6'
    'J3dhcm5pbmcnLCdhY2Nlc3MnOidub25lJ30sCiAgICAgICdpbmJvdW5kcyc6W3sndGFnJzonZG5zLWluJywnbGlzdGVuJzon'
    'MTcyLjI5LjI0Ny4yJywncG9ydCc6NTMsJ3Byb3RvY29sJzonZG9rb2RlbW8tZG9vcicsCiAgICAgICAgICAgICAgICAgICAn'
    'c2V0dGluZ3MnOnsnYWRkcmVzcyc6JzEuMS4xLjEnLCdwb3J0Jzo1MywnbmV0d29yayc6J3RjcCx1ZHAnfX1dLAogICAgICAn'
    'ZG5zJzp7J3NlcnZlcnMnOlsnMS4xLjEuMScsJ3RjcDovLzkuOS45LjknLCdodHRwczovLzEuMC4wLjEvZG5zLXF1ZXJ5J10s'
    'CiAgICAgICAgICAgICAncXVlcnlTdHJhdGVneSc6J1VzZUlQdjQnLCd0YWcnOidkbnMtZW5naW5lJywnZW5hYmxlUGFyYWxs'
    'ZWxRdWVyeSc6VHJ1ZX0sCiAgICAgICdvdXRib3VuZHMnOlt7J3RhZyc6J3dpcmUnLCdwcm90b2NvbCc6J2ZyZWVkb20nfSwK'
    'ICAgICAgICAgICAgICAgICAgIHsndGFnJzonZG5zJywncHJvdG9jb2wnOidkbnMnLCdzZXR0aW5ncyc6eydydWxlcyc6W3sn'
    'cVR5cGUnOicxLDI4JywnYWN0aW9uJzonaGlqYWNrJ30seydhY3Rpb24nOidkaXJlY3QnfV19fV0sCiAgICAgICdyb3V0aW5n'
    'Jzp7J3J1bGVzJzpbeyd0eXBlJzonZmllbGQnLCdpbmJvdW5kVGFnJzpbJ2Rucy1pbiddLCdvdXRib3VuZFRhZyc6J2Rucyd9'
    'LAogICAgICAgICAgICAgICAgICAgICAgICAgIHsndHlwZSc6J2ZpZWxkJywnaW5ib3VuZFRhZyc6WydkbnMtZW5naW5lJ10s'
    'J291dGJvdW5kVGFnJzond2lyZSd9XX19CiAgICBwYXRoPVJPT1QvJ25hbWVzcGFjZS1kbnMuanNvbic7d3JpdGUocGF0aCxq'
    'c29uLmR1bXBzKGNmZykpCiAgICBiaW5hcnk9Jy9vcHQvdnBuLW1hbmFnZXIvYmluL3hyYXknCiAgICBpbnNpZGUoW2JpbmFy'
    'eSwncnVuJywnLXRlc3QnLCctY29uZmlnJyxwYXRoXSkKICAgIEROU19QUk9DRVNTPXN1YnByb2Nlc3MuUG9wZW4oWydpcCcs'
    'J25ldG5zJywnZXhlYycsTlMsYmluYXJ5LCdydW4nLCctY29uZmlnJyxzdHIocGF0aCldLAogICAgICAgIHN0ZGluPXN1YnBy'
    'b2Nlc3MuREVWTlVMTCxzdGRvdXQ9c3VicHJvY2Vzcy5ERVZOVUxMLHN0ZGVycj1zdWJwcm9jZXNzLkRFVk5VTEwpCiAgICBm'
    'b3IgXyBpbiByYW5nZSgzMCk6CiAgICAgICAgaWYgRE5TX1BST0NFU1MucG9sbCgpIGlzIG5vdCBOb25lOnJhaXNlIFJ1bnRp'
    'bWVFcnJvcigncHJpdmF0ZV9kbnNfc3RvcHBlZCcpCiAgICAgICAgaWYgJzE3Mi4yOS4yNDcuMjo1MycgaW4gaW5zaWRlKFsn'
    'c3MnLCctbG51J10sY2hlY2s9RmFsc2UpLnN0ZG91dDoKICAgICAgICAgICAgd3JpdGUoUGF0aCgnL2V0Yy9uZXRucycpL05T'
    'LydyZXNvbHYuY29uZicsJ25hbWVzZXJ2ZXIgMTcyLjI5LjI0Ny4yXG5vcHRpb25zIHRpbWVvdXQ6MyBhdHRlbXB0czoyXG4n'
    'KQogICAgICAgICAgICByZXR1cm4KICAgICAgICB0aW1lLnNsZWVwKC4xKQogICAgcmFpc2UgUnVudGltZUVycm9yKCdwcml2'
    'YXRlX2Ruc19ub3RfcmVhZHknKQoKCmRlZiB1c2VfcmVzb2x2ZXJfZmlsZShwYXRoPVBhdGgoJy9ldGMvcmVzb2x2LmNvbmYn'
    'KSk6CiAgICBkYXRhPWpzb24ubG9hZHMoZnVsbF9zdGF0ZSgpLnJlYWRfdGV4dCgpKQogICAgdGFyZ2V0PVJPT1QvJ3Jlc29s'
    'di12cG4uY29uZicKICAgIGlmICdyZXNvbHZlcl9vcmlnaW5hbCcgbm90IGluIGRhdGE6CiAgICAgICAgZGF0YVsncmVzb2x2'
    'ZXJfb3JpZ2luYWwnXT17J2xpbmsnOm9zLnJlYWRsaW5rKHBhdGgpIGlmIHBhdGguaXNfc3ltbGluaygpIGVsc2UgTm9uZSwK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAndGV4dCc6cGF0aC5yZWFkX3RleHQoKSBpZiBwYXRoLmV4aXN0'
    'cygpIGVsc2UgJycsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgJ2V4aXN0ZWQnOnBhdGguZXhpc3RzKCkg'
    'b3IgcGF0aC5pc19zeW1saW5rKCl9CiAgICBkYXRhWydkbnNfZmFsbGJhY2snXT1UcnVlCiAgICB3cml0ZShmdWxsX3N0YXRl'
    'KCksanNvbi5kdW1wcyhkYXRhKSkKICAgIHdyaXRlKHRhcmdldCwnbmFtZXNlcnZlciAxNzIuMjkuMjQ3LjJcbm9wdGlvbnMg'
    'dGltZW91dDozIGF0dGVtcHRzOjJcbicpCiAgICB0YXJnZXQuY2htb2QoMG82NDQpCiAgICAjIFRoZSBwYXJlbnQgbXVzdCBi'
    'ZSB0cmF2ZXJzYWJsZSBieSBhcHBsaWNhdGlvbnMuIFNlY3JldHMgcmVtYWluIHJvb3Qtb25seS4KICAgICMgUHV0IG9ubHkg'
    'dGhpcyBwdWJsaWMgcmVzb2x2ZXIgZmlsZSBvdXRzaWRlIHRoZSBjcmVkZW50aWFsIGRpcmVjdG9yeS4KICAgIHB1YmxpYz1Q'
    'YXRoKCcvcnVuL2V2Z2VuaXVtLXJlc29sdi5jb25mJykKICAgIHB1YmxpYy5wYXJlbnQubWtkaXIocGFyZW50cz1UcnVlLGV4'
    'aXN0X29rPVRydWUpCiAgICB3cml0ZShwdWJsaWMsdGFyZ2V0LnJlYWRfdGV4dCgpLG1vZGU9MG82NDQpCiAgICB0ZW1wb3Jh'
    'cnk9cGF0aC53aXRoX25hbWUoJy5ldmdlbml1bS1yZXNvbHYubmV3JykKICAgIHRlbXBvcmFyeS51bmxpbmsobWlzc2luZ19v'
    'az1UcnVlKTt0ZW1wb3Jhcnkuc3ltbGlua190byhwdWJsaWMpCiAgICBvcy5yZXBsYWNlKHRlbXBvcmFyeSxwYXRoKQoKCmRl'
    'ZiByZXN0b3JlX3Jlc29sdmVyX2ZpbGUoZGF0YSxwYXRoPVBhdGgoJy9ldGMvcmVzb2x2LmNvbmYnKSk6CiAgICBzYXZlZD1k'
    'YXRhLmdldCgncmVzb2x2ZXJfb3JpZ2luYWwnKQogICAgaWYgc2F2ZWQgYW5kIHBhdGguaXNfc3ltbGluaygpIGFuZCBvcy5y'
    'ZWFkbGluayhwYXRoKT09Jy9ydW4vZXZnZW5pdW0tcmVzb2x2LmNvbmYnOgogICAgICAgIHRlbXBvcmFyeT1wYXRoLndpdGhf'
    'bmFtZSgnLmV2Z2VuaXVtLXJlc29sdi5yZXN0b3JlJykKICAgICAgICB0ZW1wb3JhcnkudW5saW5rKG1pc3Npbmdfb2s9VHJ1'
    'ZSkKICAgICAgICBpZiBzYXZlZFsnbGluayddIGlzIG5vdCBOb25lOnRlbXBvcmFyeS5zeW1saW5rX3RvKHNhdmVkWydsaW5r'
    'J10pCiAgICAgICAgZWxzZTp0ZW1wb3Jhcnkud3JpdGVfdGV4dChzYXZlZFsndGV4dCddKTt0ZW1wb3JhcnkuY2htb2QoMG82'
    'NDQpCiAgICAgICAgaWYgc2F2ZWQuZ2V0KCdleGlzdGVkJyxUcnVlKTpvcy5yZXBsYWNlKHRlbXBvcmFyeSxwYXRoKQogICAg'
    'ICAgIGVsc2U6cGF0aC51bmxpbmsoKTt0ZW1wb3JhcnkudW5saW5rKCkKICAgIGVsaWYgbm90IHNhdmVkIGFuZCAnZG5zX2Jh'
    'Y2t1cCcgaW4gZGF0YToKICAgICAgICBwYXRoLndyaXRlX3RleHQoZGF0YVsnZG5zX2JhY2t1cCddKQoKCmRlZiByZWNvdmVy'
    'X3N5c3RlbV9kbnMoKToKICAgIGZvciBfIGluIHJhbmdlKDIpOgogICAgICAgIGlmIHN5c3RlbV9kbnNfaGVhbHRoKCk6cmV0'
    'dXJuIFRydWUKICAgICAgICBpZiBTVE9QOnJldHVybiBGYWxzZQogICAgICAgIHRpbWUuc2xlZXAoLjMpCiAgICBpZiBub3Qg'
    'ZnVsbF9zdGF0ZSgpLmV4aXN0cygpOnJldHVybiBGYWxzZQogICAgaWYgcG9saWN5IGlzIG5vdCBOb25lIGFuZCBwb2xpY3ku'
    'aW5jbHVzaXZlKHBvbGljeS5sb2FkKCkpOnJldHVybiBGYWxzZQogICAgIyBTd2l0Y2ggb25seSB0aGUgcmVzb2x2ZXIgZmls'
    'ZSB3ZSBvd247IG5ldmVyIHN0b3AgYW5vdGhlciBWUE4gb3IgcmVzb2x2ZXIuCiAgICBzdGFnZSgncmVwYWlyaW5nJywn0J/Q'
    'tdGA0LXQutC70Y7Rh9Cw0Y4g0L3QtdC40YHQv9GA0LDQstC90YvQuSDRgdC40YHRgtC10LzQvdGL0LkgRE5TINC90LAg0LfQ'
    'sNGJ0LjRidGR0L3QvdGL0Lkg0YDQtdC30LXRgNCyLicsOTAsYWN0aXZlPUZhbHNlLGVycm9yX2NvZGU9J3N5c3RlbV9kbnNf'
    'ZmFpbGVkJykKICAgIHVzZV9yZXNvbHZlcl9maWxlKCkKICAgIHJldHVybiBzeXN0ZW1fZG5zX2hlYWx0aCgpCgoKZGVmIGNo'
    'ZWNrX3N5c3RlbV9kbnMoKToKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3ku'
    'bG9hZCgpKToKICAgICAgICBpZiBub3Qgc3lzdGVtX2Ruc19oZWFsdGgoKToKICAgICAgICAgICAgcmV0dXJuICfQodC40YHR'
    'gtC10LzQvdGL0LkgRE5TINC90LXQtNC+0YHRgtGD0L/QtdC9LiDQn9GA0LjQu9C+0LbQtdC90LjRjyDQvNC+0LPRg9GCINC9'
    '0LUg0L7RgtC60YDRi9Cy0LDRgtGMINGB0LDQudGC0Ysg0L/QviDQuNC80LXQvdC4LicKICAgIGVsaWYgbm90IHJlY292ZXJf'
    'c3lzdGVtX2RucygpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignc3lzdGVtX2Ruc19mYWlsZWQnKQogICAgcmV0dXJu'
    'ICcnCgoKZGVmIGNvbm5lY3RlZF9tZXNzYWdlKGxhYmVsLCBkbnNfd2FybmluZyk6CiAgICBtZXNzYWdlID0gJ9Cf0L7QtNC6'
    '0LvRjtGH0LXQvdC+OiAnK2xhYmVsKycuJwogICAgcmV0dXJuIG1lc3NhZ2UrJyAnK2Ruc193YXJuaW5nIGlmIGRuc193YXJu'
    'aW5nIGVsc2UgbWVzc2FnZQoKClRVTk5FTF9TRVJWSUNFID0gJycnW1VuaXRdCkRlc2NyaXB0aW9uPUV2Z2VuaXVtIGZ1bGwt'
    'ZGV2aWNlIEVzdG9uaWEgVlBOCkFmdGVyPW5ldHdvcmsudGFyZ2V0ClN0YXJ0TGltaXRJbnRlcnZhbFNlYz0xODAKU3RhcnRM'
    'aW1pdEJ1cnN0PTMKW1NlcnZpY2VdClR5cGU9c2ltcGxlCkV4ZWNTdGFydD0vdXNyL2xvY2FsL3NiaW4vdnBuY3RsIHtwcmVm'
    'aXh9LXR1bm5lbApFeGVjU3RvcFBvc3Q9L3Vzci9sb2NhbC9zYmluL3ZwbmN0bCB7cHJlZml4fS10dW5uZWwtY2xlYW51cApU'
    'aW1lb3V0U3RvcFNlYz0yMApLaWxsTW9kZT1taXhlZApVTWFzaz0wMDc3Ck1lbW9yeU1heD01MTJNClJlc3RhcnQ9b24tZmFp'
    'bHVyZQpSZXN0YXJ0U2VjPTMKJycnCgpSRUNPVkVSWV9TRVJWSUNFID0gJycnW1VuaXRdCkRlc2NyaXB0aW9uPVJlY292ZXIg'
    'aW50ZXJydXB0ZWQgRXZnZW5pdW0gVlBOIHR1bm5lbCByZXNvdXJjZXMKRGVmYXVsdERlcGVuZGVuY2llcz1ubwpBZnRlcj1s'
    'b2NhbC1mcy50YXJnZXQKQmVmb3JlPW5ldHdvcmstcHJlLnRhcmdldCB2cG4teHJheS5zZXJ2aWNlCltTZXJ2aWNlXQpUeXBl'
    'PW9uZXNob3QKRXhlY1N0YXJ0PS91c3IvbG9jYWwvc2Jpbi92cG5jdGwge3ByZWZpeH0tdHVubmVsLWNsZWFudXAKW0luc3Rh'
    'bGxdCldhbnRlZEJ5PW11bHRpLXVzZXIudGFyZ2V0CicnJwoKR1VBUkRfU0VSVklDRSA9ICcnJ1tVbml0XQpEZXNjcmlwdGlv'
    'bj1Fdmdlbml1bSBmdWxsLWRldmljZSBraWxsIHN3aXRjaApEZWZhdWx0RGVwZW5kZW5jaWVzPW5vCkFmdGVyPWxvY2FsLWZz'
    'LnRhcmdldApCZWZvcmU9bmV0d29yay1wcmUudGFyZ2V0CltTZXJ2aWNlXQpUeXBlPW9uZXNob3QKUmVtYWluQWZ0ZXJFeGl0'
    'PXllcwpFeGVjU3RhcnQ9e25mdH0gLWYge3Jvb3R9L2Z1bGwtZ3VhcmQubmZ0CltJbnN0YWxsXQpXYW50ZWRCeT1tdWx0aS11'
    'c2VyLnRhcmdldAonJycKCgpVTklUX1RFTVBMQVRFUyA9IHsndW5pdCc6IFRVTk5FTF9TRVJWSUNFLCAncmVjb3ZlcnknOiBS'
    'RUNPVkVSWV9TRVJWSUNFLCAnZ3VhcmQnOiBHVUFSRF9TRVJWSUNFfQoKCkJPT1RfVEFSR0VUID0gJ1tJbnN0YWxsXVxuV2Fu'
    'dGVkQnk9bXVsdGktdXNlci50YXJnZXRcbicKCgpkZWYgdW5pdF90ZXh0KGxheW91dCwgcm9sZSwgbmZ0PScvdXNyL2Jpbi9u'
    'ZnQnLCAqLCBwYW5pYz1GYWxzZSk6CiAgICB0ZW1wbGF0ZSA9IFVOSVRfVEVNUExBVEVTW3JvbGVdCiAgICBpZiBsYXlvdXQg'
    'PT0gTEVHQUNZIGFuZCByb2xlID09ICdyZWNvdmVyeSc6CiAgICAgICAgdGVtcGxhdGUgPSB0ZW1wbGF0ZS5yZXBsYWNlKCdp'
    'bnRlcnJ1cHRlZCBFdmdlbml1bSBWUE4gdHVubmVsJywgJ29ubHkgaW50ZXJydXB0ZWQgRXZnZW5pdW0gdHVubmVsIHRlc3Qn'
    'KQogICAgaWYgcGFuaWMgYW5kIHJvbGUgPT0gJ3VuaXQnOgogICAgICAgIHRlbXBsYXRlID0gKHRlbXBsYXRlLnJlcGxhY2Uo'
    'J1N0YXJ0TGltaXRJbnRlcnZhbFNlYz0xODAnLCAnU3RhcnRMaW1pdEludGVydmFsU2VjPTAnKQogICAgICAgICAgICAgICAg'
    'ICAgIC5yZXBsYWNlKCdSZXN0YXJ0PW9uLWZhaWx1cmUnLCAnUmVzdGFydD1hbHdheXMnKQogICAgICAgICAgICAgICAgICAg'
    'IC5yZXBsYWNlKCdSZXN0YXJ0U2VjPTMnLCAnUmVzdGFydFNlYz01JykgKyBCT09UX1RBUkdFVCkKICAgIHJldHVybiB0ZW1w'
    'bGF0ZS5mb3JtYXQocHJlZml4PWxheW91dC5jb21tYW5kX3ByZWZpeCwgcm9vdD1sYXlvdXQucm9vdCwgbmZ0PW5mdCkKCgpk'
    'ZWYga25vd25fdW5pdChsYXlvdXQsIHJvbGUsIGRhdGEpOgogICAgaWYgcm9sZSA9PSAndW5pdCc6CiAgICAgICAgY3VycmVu'
    'dCA9IHVuaXRfdGV4dChsYXlvdXQsIHJvbGUpCiAgICAgICAgY3VycmVudF9wYW5pYyA9IHVuaXRfdGV4dChsYXlvdXQsIHJv'
    'bGUsIHBhbmljPVRydWUpCiAgICAgICAgbGVnYWN5ID0gY3VycmVudC5yZXBsYWNlKCdNZW1vcnlNYXg9NTEyTScsICdNZW1v'
    'cnlNYXg9MjU2TScpCiAgICAgICAgbGVnYWN5X3BhbmljID0gY3VycmVudF9wYW5pYy5yZXBsYWNlKCdNZW1vcnlNYXg9NTEy'
    'TScsICdNZW1vcnlNYXg9MjU2TScpCiAgICAgICAgcmV0dXJuIGRhdGEgaW4gKAogICAgICAgICAgICBjdXJyZW50LmVuY29k'
    'ZSgpLAogICAgICAgICAgICBjdXJyZW50X3BhbmljLmVuY29kZSgpLAogICAgICAgICAgICAoY3VycmVudCArIEJPT1RfVEFS'
    'R0VUKS5lbmNvZGUoKSwKICAgICAgICAgICAgbGVnYWN5LmVuY29kZSgpLAogICAgICAgICAgICBsZWdhY3lfcGFuaWMuZW5j'
    'b2RlKCksCiAgICAgICAgICAgIChsZWdhY3kgKyBCT09UX1RBUkdFVCkuZW5jb2RlKCksICAjIDAuNi4xIC8gMC41LjgKICAg'
    'ICAgICApCiAgICBiaW5hcmllcyA9ICgnL3Vzci9iaW4vbmZ0JywgJy91c3Ivc2Jpbi9uZnQnLCAnL3NiaW4vbmZ0Jywgc2h1'
    'dGlsLndoaWNoKCduZnQnKSkKICAgIHJldHVybiBhbnkoZGF0YSA9PSB1bml0X3RleHQobGF5b3V0LCByb2xlLCBuZnQpLmVu'
    'Y29kZSgpIGZvciBuZnQgaW4gYmluYXJpZXMgaWYgbmZ0KQoKCmRlZiBoYXNfbGF5b3V0KGxheW91dCk6CiAgICBwYXRocyA9'
    'IChsYXlvdXQucm9vdCwgbGF5b3V0LnN0YXRlLCBsYXlvdXQucnVudGltZSwgKihVTklUX0RJUiAvIGdldGF0dHIobGF5b3V0'
    'LCByb2xlKSBmb3Igcm9sZSBpbiBVTklUX1RFTVBMQVRFUykpCiAgICByZXR1cm4gYW55KG9zLnBhdGgubGV4aXN0cyhwYXRo'
    'KSBmb3IgcGF0aCBpbiBwYXRocykKCgpkZWYgdHJhbnNpdGlvbl9sYXlvdXRzKCk6CiAgICB0cnk6CiAgICAgICAgZGlyZWN0'
    'aW9uID0gTEFZT1VUX1RSQU5TQUNUSU9OLnJlYWRfdGV4dCgpLnN0cmlwKCkKICAgIGV4Y2VwdCBGaWxlTm90Rm91bmRFcnJv'
    'cjoKICAgICAgICByZXR1cm4gTm9uZQogICAgaWYgZGlyZWN0aW9uID09ICd1cGdyYWRlJzoKICAgICAgICByZXR1cm4gTEVH'
    'QUNZLCBDVVJSRU5UCiAgICBpZiBkaXJlY3Rpb24gPT0gJ3JvbGxiYWNrJzoKICAgICAgICByZXR1cm4gQ1VSUkVOVCwgTEVH'
    'QUNZCiAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LXQutC+0YDRgNC10LrRgtC90LDRjyDQt9Cw0L/QuNGB0Ywg0L4g0L/Q'
    'tdGA0LXQvdC+0YHQtSDRhNCw0LnQu9C+0LIgVlBOLicpCgoKZGVmIHNlbGVjdF9pbnN0YWxsZWRfbGF5b3V0KCk6CiAgICAj'
    'IEFsc28gd29ya3MgYmV0d2VlbiB0aGUgb2xkIHVwZGF0ZXIgc3dhcHBpbmcgImN1cnJlbnQiIGFuZCBzdGFydGluZyBvdXIg'
    'ZmluYWxpemVyLgogICAgcGVuZGluZyA9IHRyYW5zaXRpb25fbGF5b3V0cygpCiAgICBpZiBwZW5kaW5nOgogICAgICAgIHNv'
    'dXJjZSwgdGFyZ2V0ID0gcGVuZGluZwogICAgICAgIHVzZV9sYXlvdXQodGFyZ2V0IGlmIHRhcmdldC5yb290LmlzX2Rpcigp'
    'IGFuZCBub3Qgc291cmNlLnJvb3QuZXhpc3RzKCkgZWxzZSBzb3VyY2UpCiAgICBlbHNlOgogICAgICAgIGlmIG5vdCBMRUdB'
    'Q1kucm9vdC5leGlzdHMoKSBhbmQgQ1VSUkVOVC5yb290LmlzX2RpcigpOgogICAgICAgICAgICB1c2VfbGF5b3V0KENVUlJF'
    'TlQpCiAgICAgICAgZWxzZToKICAgICAgICAgICAgdXNlX2xheW91dChMRUdBQ1kgaWYgaGFzX2xheW91dChMRUdBQ1kpIGVs'
    'c2UgQ1VSUkVOVCkKCgpkZWYgdW5pdF9saW5rcyhuYW1lKToKICAgIGZvciBraW5kIGluICgnd2FudHMnLCAncmVxdWlyZXMn'
    'LCAndXBob2xkcycpOgogICAgICAgIHlpZWxkIGZyb20gVU5JVF9ESVIuZ2xvYignKi4nICsga2luZCArICcvJyArIG5hbWUp'
    'CgoKZGVmIGxheW91dF9pbl91c2UobGF5b3V0LCAqLCBjaGVja19kZXN0aW5hdGlvbj1GYWxzZSk6CiAgICAiIiJLZWVwIGxp'
    'dmUgd29ya2VycyBhbmQgcmV0YWluZWQgZmFpbC1jbG9zZWQgY29uZmlndXJhdGlvbnMgd2l0aCB0aGVpciBvcmlnaW5hbCBu'
    'YW1lcy4iIiIKICAgIGlmICgobGF5b3V0LnJvb3QgLyAnbmV0d29yay5qc29uJykuZXhpc3RzKCkgb3IgKGxheW91dC5yb290'
    'IC8gJ2Z1bGwtbmV0d29yay5qc29uJykuZXhpc3RzKCkKICAgICAgICAgICAgb3IgKFBhdGgoJy9ydW4vbmV0bnMnKSAvIGxh'
    'eW91dC5uYW1lc3BhY2UpLmV4aXN0cygpCiAgICAgICAgICAgIG9yIChQYXRoKCcvZXRjL25ldG5zJykgLyBsYXlvdXQubmFt'
    'ZXNwYWNlKS5leGlzdHMoKQogICAgICAgICAgICBvciAoUGF0aCgnL3N5cy9jbGFzcy9uZXQnKSAvIGxheW91dC5ob3N0KS5l'
    'eGlzdHMoKQogICAgICAgICAgICBvciBhbnkodW5pdF9saW5rcyhsYXlvdXQuZ3VhcmQpKSBvciBhbnkodW5pdF9saW5rcyhs'
    'YXlvdXQudW5pdCkpKToKICAgICAgICByZXR1cm4gVHJ1ZQogICAgaWYgbm90IGhhc19sYXlvdXQobGF5b3V0KSBhbmQgbm90'
    'IGNoZWNrX2Rlc3RpbmF0aW9uOgogICAgICAgIHJldHVybiBGYWxzZQogICAgZm9yIG5hbWUgaW4gKGxheW91dC51bml0LCBs'
    'YXlvdXQuZ3VhcmQsIGxheW91dC5yZWNvdmVyeSk6CiAgICAgICAgcmVzdWx0ID0gY29tbWFuZChbJ3N5c3RlbWN0bCcsICdz'
    'aG93JywgJy1wJywgJ0FjdGl2ZVN0YXRlJywgJy0tdmFsdWUnLCBuYW1lXSwgY2hlY2s9RmFsc2UpCiAgICAgICAgc3RhdGUg'
    'PSByZXN1bHQuc3Rkb3V0LnN0cmlwKCkKICAgICAgICBpZiBub3Qgc3RhdGU6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVF'
    'cnJvcign0J3QtSDRg9C00LDQu9C+0YHRjCDQvtC/0YDQtdC00LXQu9C40YLRjCDRgdC+0YHRgtC+0Y/QvdC40LUg0YHQu9GD'
    '0LbQsSBWUE4g0LTQu9GPINC+0LHQvdC+0LLQu9C10L3QuNGPLiDQn9C+0LLRgtC+0YDQuNGC0LUgdnBuIHVwZGF0ZS4nKQog'
    'ICAgICAgIGlmIHN0YXRlIG5vdCBpbiAoJ2luYWN0aXZlJywgJ2ZhaWxlZCcpOgogICAgICAgICAgICByZXR1cm4gVHJ1ZQog'
    'ICAgaWYgbm90IHNodXRpbC53aGljaCgnbmZ0Jyk6CiAgICAgICAgcmV0dXJuIChVTklUX0RJUiAvIGxheW91dC5ndWFyZCku'
    'ZXhpc3RzKCkKICAgIHJlc3VsdCA9IGNvbW1hbmQoWyduZnQnLCAnLWonLCAnbGlzdCcsICd0YWJsZXMnXSwgY2hlY2s9RmFs'
    'c2UpCiAgICBpZiByZXN1bHQucmV0dXJuY29kZToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQtNCw0LvQ'
    'vtGB0Ywg0L/RgNC+0LLQtdGA0LjRgtGMINGB0L7RhdGA0LDQvdGR0L3QvdGL0LUg0L/RgNCw0LLQuNC70LAgVlBOLiDQn9C+'
    '0LLRgtC+0YDQuNGC0LUgdnBuIHVwZGF0ZS4nKQogICAgdHJ5OgogICAgICAgIHRhYmxlcyA9IFtyZWNvcmRbJ3RhYmxlJ10g'
    'Zm9yIHJlY29yZCBpbiBqc29uLmxvYWRzKHJlc3VsdC5zdGRvdXQgb3IgJ3sibmZ0YWJsZXMiOltdfScpWyduZnRhYmxlcydd'
    'IGlmICd0YWJsZScgaW4gcmVjb3JkXQogICAgZXhjZXB0IChWYWx1ZUVycm9yLCBLZXlFcnJvciwgVHlwZUVycm9yKSBhcyBl'
    'cnJvcjoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQtNCw0LvQvtGB0Ywg0L/RgNC+0YfQuNGC0LDRgtGM'
    'INGB0L/QuNGB0L7QuiDRgtCw0LHQu9C40YYgVlBOINC00LvRjyDQvtCx0L3QvtCy0LvQtdC90LjRjy4nKSBmcm9tIGVycm9y'
    'CiAgICByZXR1cm4gYW55KHQuZ2V0KCdmYW1pbHknKSA9PSAnaW5ldCcgYW5kIHQuZ2V0KCduYW1lJykgaW4gKGxheW91dC5n'
    'dWFyZF90YWJsZSwgbGF5b3V0Lmhvc3RfdGFibGUpIGZvciB0IGluIHRhYmxlcykKCgpkZWYgbWFuYWdlZF91bml0KHBhdGgs'
    'IGxheW91dCwgcm9sZSk6CiAgICBpbmZvID0gcGF0aC5sc3RhdCgpCiAgICByZXR1cm4gKHN0YXQuU19JU1JFRyhpbmZvLnN0'
    'X21vZGUpIGFuZCBpbmZvLnN0X3VpZCA9PSBvcy5nZXRldWlkKCkgYW5kIGluZm8uc3RfbmxpbmsgPT0gMQogICAgICAgICAg'
    'ICBhbmQgaW5mby5zdF9zaXplIDwgNDA5NiBhbmQga25vd25fdW5pdChsYXlvdXQsIHJvbGUsIHBhdGgucmVhZF9ieXRlcygp'
    'KSkKCgpkZWYgY2FuX21vdmVfZmlsZXMoc291cmNlLCB0YXJnZXQsIHJlc3VtaW5nKToKICAgIGZvciBvbGQsIG5ldyBpbiAo'
    'KHNvdXJjZS5yb290LCB0YXJnZXQucm9vdCksIChzb3VyY2UucnVudGltZSwgdGFyZ2V0LnJ1bnRpbWUpLCAoc291cmNlLnN0'
    'YXRlLCB0YXJnZXQuc3RhdGUpKToKICAgICAgICBpZiBvbGQuaXNfc3ltbGluaygpIG9yIG5ldy5pc19zeW1saW5rKCkgb3Ig'
    'KG9sZC5leGlzdHMoKSBhbmQgbmV3LmV4aXN0cygpKToKICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgaWYgbmV3'
    'LmV4aXN0cygpIGFuZCBub3QgcmVzdW1pbmc6CiAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgIGZvciBwYXRoIGlu'
    'IChvbGQsIG5ldyk6CiAgICAgICAgICAgIGlmIG5vdCBwYXRoLmV4aXN0cygpOgogICAgICAgICAgICAgICAgY29udGludWUK'
    'ICAgICAgICAgICAgaW5mbyA9IHBhdGgubHN0YXQoKQogICAgICAgICAgICBpZiBpbmZvLnN0X3VpZCAhPSBvcy5nZXRldWlk'
    'KCk6CiAgICAgICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgICAgICAgICAgaWYgb2xkID09IHNvdXJjZS5zdGF0ZToKICAg'
    'ICAgICAgICAgICAgIGlmIG5vdCBzdGF0LlNfSVNSRUcoaW5mby5zdF9tb2RlKSBvciBpbmZvLnN0X25saW5rICE9IDE6CiAg'
    'ICAgICAgICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgICAgIGVsaWYgbm90IHN0YXQuU19JU0RJUihpbmZvLnN0'
    'X21vZGUpOgogICAgICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBmb3Igcm9sZSBpbiBVTklUX1RFTVBMQVRFUzoKICAg'
    'ICAgICBvbGQgPSBVTklUX0RJUiAvIGdldGF0dHIoc291cmNlLCByb2xlKQogICAgICAgIG5ldyA9IFVOSVRfRElSIC8gZ2V0'
    'YXR0cih0YXJnZXQsIHJvbGUpCiAgICAgICAgaWYgYW55KG9zLnBhdGgubGV4aXN0cyh1bml0LndpdGhfbmFtZSh1bml0Lm5h'
    'bWUgKyAnLmQnKSkgZm9yIHVuaXQgaW4gKG9sZCwgbmV3KSk6CiAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgIGlm'
    'IG9zLnBhdGgubGV4aXN0cyhvbGQpIGFuZCBub3QgbWFuYWdlZF91bml0KG9sZCwgc291cmNlLCByb2xlKToKICAgICAgICAg'
    'ICAgcmV0dXJuIEZhbHNlCiAgICAgICAgaWYgb3MucGF0aC5sZXhpc3RzKG5ldykgYW5kIG5vdCAocmVzdW1pbmcgYW5kIG1h'
    'bmFnZWRfdW5pdChuZXcsIHRhcmdldCwgcm9sZSkpOgogICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgICAgICBmb3IgbGlu'
    'ayBpbiB1bml0X2xpbmtzKG9sZC5uYW1lKToKICAgICAgICAgICAgcmVwbGFjZW1lbnQgPSBsaW5rLndpdGhfbmFtZShuZXcu'
    'bmFtZSkKICAgICAgICAgICAgaWYgbm90IGxpbmsuaXNfc3ltbGluaygpIG9yIGxpbmsucmVzb2x2ZSgpICE9IG9sZDoKICAg'
    'ICAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgICAgICBpZiBvcy5wYXRoLmxleGlzdHMocmVwbGFjZW1lbnQpIGFu'
    'ZCBub3QgKHJlc3VtaW5nIGFuZCByZXBsYWNlbWVudC5pc19zeW1saW5rKCkgYW5kIHJlcGxhY2VtZW50LnJlc29sdmUoKSA9'
    'PSBuZXcpOgogICAgICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgaWYgbm90IHJlc3VtaW5nIGFuZCBhbnkodW5p'
    'dF9saW5rcyhuZXcubmFtZSkpOgogICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgIHJldHVybiBUcnVlCgoKZGVmIHVwZGF0'
    'ZV9nZW5lcmF0ZWRfcGF0aHMocm9vdCwgc291cmNlLCB0YXJnZXQpOgogICAgIyBUaGVzZSB0aHJlZSBwcml2YXRlIGZpbGVz'
    'IGFyZSBnZW5lcmF0ZWQgYnkgdGhpcyBjbGllbnQuIElkZW50aXR5IGFuZCBjcmVkZW50aWFsIGZpbGVzIG1vdmUgdW5jaGFu'
    'Z2VkLgogICAgcmVwbGFjZW1lbnRzID0gewogICAgICAgICdzdHJvbmdzd2FuLmNvbmYnOiBbKHN0cihzb3VyY2UucnVudGlt'
    'ZSkgKyAnLycsIHN0cih0YXJnZXQucnVudGltZSkgKyAnLycpXSwKICAgICAgICAnY29ubmVjdGlvbi5jb25mJzogWyhzdHIo'
    'c291cmNlLnJvb3QpICsgJy8nLCBzdHIodGFyZ2V0LnJvb3QpICsgJy8nKSwKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICgnXG4gJyArIHNvdXJjZS5pa2UgKyAnIHsnLCAnXG4gJyArIHRhcmdldC5pa2UgKyAnIHsnKSwKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICgnXG4gICAnICsgc291cmNlLmlrZSArICctbmV0IHsnLCAnXG4gICAnICsgdGFyZ2V0LmlrZSArICct'
    'bmV0IHsnKV0sCiAgICAgICAgJ2Z1bGwtZ3VhcmQubmZ0JzogWygndGFibGUgaW5ldCAnICsgc291cmNlLmd1YXJkX3RhYmxl'
    'ICsgJyB7JywgJ3RhYmxlIGluZXQgJyArIHRhcmdldC5ndWFyZF90YWJsZSArICcgeycpLAogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAoJyInICsgc291cmNlLmhvc3QgKyAnIicsICciJyArIHRhcmdldC5ob3N0ICsgJyInKV0sCiAgICB9CiAgICBm'
    'b3IgbmFtZSwgY2hhbmdlcyBpbiByZXBsYWNlbWVudHMuaXRlbXMoKToKICAgICAgICBwYXRoID0gcm9vdCAvIG5hbWUKICAg'
    'ICAgICBpZiBwYXRoLmlzX3N5bWxpbmsoKSBvciBub3QgcGF0aC5pc19maWxlKCk6CiAgICAgICAgICAgIGNvbnRpbnVlCiAg'
    'ICAgICAgYmVmb3JlID0gcGF0aC5yZWFkX3RleHQoKQogICAgICAgIGFmdGVyID0gYmVmb3JlCiAgICAgICAgZm9yIG9sZCwg'
    'bmV3IGluIGNoYW5nZXM6CiAgICAgICAgICAgIGFmdGVyID0gYWZ0ZXIucmVwbGFjZShvbGQsIG5ldykKICAgICAgICBpZiBh'
    'ZnRlciAhPSBiZWZvcmU6CiAgICAgICAgICAgIHdyaXRlKHBhdGgsIGFmdGVyKQoKCmRlZiBtb3ZlX2lkbGVfbGF5b3V0KHNv'
    'dXJjZSwgdGFyZ2V0KToKICAgICIiIkNhbGxlZCB1bmRlciB0aGUgQ0xJIG9wZXJhdGlvbiBsb2NrLiBFYWNoIGRpc2sgc3Rl'
    'cCBjYW4gcmVzdW1lIGFmdGVyIGludGVycnVwdGlvbi4iIiIKICAgIHBlbmRpbmcgPSB0cmFuc2l0aW9uX2xheW91dHMoKQog'
    'ICAgaWYgcGVuZGluZyBhbmQgcGVuZGluZyAhPSAoc291cmNlLCB0YXJnZXQpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJv'
    'cign0KPQttC1INCy0YvQv9C+0LvQvdGP0LXRgtGB0Y8g0LTRgNGD0LPQvtC5INC/0LXRgNC10L3QvtGBINGE0LDQudC70L7Q'
    'siBWUE4uJykKICAgIGlmIG5vdCBwZW5kaW5nIGFuZCBub3QgaGFzX2xheW91dChzb3VyY2UpOgogICAgICAgIHVzZV9sYXlv'
    'dXQodGFyZ2V0KQogICAgICAgIHJldHVybiBUcnVlCiAgICBpZiBsYXlvdXRfaW5fdXNlKHNvdXJjZSkgb3IgbGF5b3V0X2lu'
    'X3VzZSh0YXJnZXQsIGNoZWNrX2Rlc3RpbmF0aW9uPVRydWUpOgogICAgICAgIHJldHVybiBGYWxzZQogICAgaWYgbm90IGNh'
    'bl9tb3ZlX2ZpbGVzKHNvdXJjZSwgdGFyZ2V0LCBib29sKHBlbmRpbmcpKToKICAgICAgICBpZiBwZW5kaW5nOgogICAgICAg'
    'ICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cf0LXRgNC10L3QvtGBINC/0YDQuNC+0YHRgtCw0L3QvtCy0LvQtdC9INC40Lct'
    '0LfQsCDQutC+0L3RhNC70LjQutGC0LAg0YTQsNC50LvQvtCyIFZQTi4nKQogICAgICAgIHJldHVybiBGYWxzZQogICAgaWYg'
    'bm90IHBlbmRpbmc6CiAgICAgICAgd3JpdGUoTEFZT1VUX1RSQU5TQUNUSU9OLCAndXBncmFkZScgaWYgdGFyZ2V0ID09IENV'
    'UlJFTlQgZWxzZSAncm9sbGJhY2snKQoKICAgIGZvciByb2xlIGluIFVOSVRfVEVNUExBVEVTOgogICAgICAgIG9sZCA9IFVO'
    'SVRfRElSIC8gZ2V0YXR0cihzb3VyY2UsIHJvbGUpCiAgICAgICAgbmV3ID0gVU5JVF9ESVIgLyBnZXRhdHRyKHRhcmdldCwg'
    'cm9sZSkKICAgICAgICBpZiBub3Qgb2xkLmV4aXN0cygpOgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIGlmIG5vdCBu'
    'ZXcuZXhpc3RzKCk6CiAgICAgICAgICAgIG5mdCA9IHNodXRpbC53aGljaCgnbmZ0Jykgb3IgJy91c3Ivc2Jpbi9uZnQnCiAg'
    'ICAgICAgICAgIGN1cnJlbnRfcGFuaWMgPSB1bml0X3RleHQoc291cmNlLCByb2xlLCBwYW5pYz1UcnVlKQogICAgICAgICAg'
    'ICBsZWdhY3lfcGFuaWMgPSBjdXJyZW50X3BhbmljLnJlcGxhY2UoJ01lbW9yeU1heD01MTJNJywgJ01lbW9yeU1heD0yNTZN'
    'JykKICAgICAgICAgICAgcGFuaWMgPSByb2xlID09ICd1bml0JyBhbmQgb2xkLnJlYWRfYnl0ZXMoKSBpbiAoY3VycmVudF9w'
    'YW5pYy5lbmNvZGUoKSwgbGVnYWN5X3BhbmljLmVuY29kZSgpKQogICAgICAgICAgICB3cml0ZShuZXcsIHVuaXRfdGV4dCh0'
    'YXJnZXQsIHJvbGUsIG5mdCwgcGFuaWM9cGFuaWMpLCBtb2RlPTBvNjQ0KQogICAgICAgIGZvciBsaW5rIGluIHVuaXRfbGlu'
    'a3Mob2xkLm5hbWUpOgogICAgICAgICAgICByZXBsYWNlbWVudCA9IGxpbmsud2l0aF9uYW1lKG5ldy5uYW1lKQogICAgICAg'
    'ICAgICBpZiBub3QgcmVwbGFjZW1lbnQuaXNfc3ltbGluaygpOgogICAgICAgICAgICAgICAgcmVwbGFjZW1lbnQuc3ltbGlu'
    'a190byhvcy5wYXRoLnJlbHBhdGgobmV3LCBsaW5rLnBhcmVudCkpCiAgICAgICAgICAgIGxpbmsudW5saW5rKCkKICAgICAg'
    'ICBvbGQudW5saW5rKCkKICAgIGZvciBvbGQsIG5ldyBpbiAoKHNvdXJjZS5zdGF0ZSwgdGFyZ2V0LnN0YXRlKSwgKHNvdXJj'
    'ZS5ydW50aW1lLCB0YXJnZXQucnVudGltZSksIChzb3VyY2Uucm9vdCwgdGFyZ2V0LnJvb3QpKToKICAgICAgICBpZiBvbGQu'
    'ZXhpc3RzKCk6CiAgICAgICAgICAgIG9sZC5yZW5hbWUobmV3KQogICAgdXBkYXRlX2dlbmVyYXRlZF9wYXRocyh0YXJnZXQu'
    'cm9vdCwgc291cmNlLCB0YXJnZXQpCiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ2RhZW1vbi1yZWxvYWQnXSkKICAgIExB'
    'WU9VVF9UUkFOU0FDVElPTi51bmxpbmsoKQogICAgdXNlX2xheW91dCh0YXJnZXQpCiAgICByZXR1cm4gVHJ1ZQoKCmRlZiBm'
    'aW5pc2hfbmFtZV90cmFuc2l0aW9uKCk6CiAgICBwZW5kaW5nID0gdHJhbnNpdGlvbl9sYXlvdXRzKCkKICAgIGlmIHBlbmRp'
    'bmc6CiAgICAgICAgaWYgbm90IG1vdmVfaWRsZV9sYXlvdXQoKnBlbmRpbmcpOgogICAgICAgICAgICByYWlzZSBSdW50aW1l'
    'RXJyb3IoJ9Cf0LXRgNC10L3QvtGBINC40LzRkdC9IFZQTiDQtdGJ0ZEg0L3QtSDQt9Cw0LLQtdGA0YjRkdC9LicpCiAgICBl'
    'bGlmIExBWU9VVCA9PSBMRUdBQ1k6CiAgICAgICAgbW92ZV9pZGxlX2xheW91dChMRUdBQ1ksIENVUlJFTlQpCgoKZGVmIG1p'
    'Z3JhdGVfdW5pdF9tb2RlcygpOgogICAgIiIiTWFrZSBlYXJsaWVyIGdlbmVyYXRlZCBzZXJ2aWNlIGRlc2NyaXB0aW9ucyBy'
    'ZWFkYWJsZSwgaW5jbHVkaW5nIG9uIGlkbGUgY2xpZW50cy4iIiIKICAgIGZvciByb2xlIGluIFVOSVRfVEVNUExBVEVTOgog'
    'ICAgICAgIG5hbWUgPSBnZXRhdHRyKExBWU9VVCwgcm9sZSkKICAgICAgICB0cnk6CiAgICAgICAgICAgIGZkID0gb3Mub3Bl'
    'bihVTklUX0RJUiAvIG5hbWUsIG9zLk9fUkRPTkxZIHwgb3MuT19OT0ZPTExPVyB8IG9zLk9fTk9OQkxPQ0spCiAgICAgICAg'
    'ZXhjZXB0IE9TRXJyb3IgYXMgZXJyb3I6CiAgICAgICAgICAgIGlmIGVycm9yLmVycm5vIGluIChlcnJuby5FTk9FTlQsIGVy'
    'cm5vLkVMT09QKToKICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgIHJhaXNlCiAgICAgICAgdHJ5OgogICAg'
    'ICAgICAgICBpbmZvID0gb3MuZnN0YXQoZmQpCiAgICAgICAgICAgIGlmIChub3Qgc3RhdC5TX0lTUkVHKGluZm8uc3RfbW9k'
    'ZSkgb3IgaW5mby5zdF9ubGluayAhPSAxCiAgICAgICAgICAgICAgICAgICAgb3IgaW5mby5zdF91aWQgIT0gb3MuZ2V0ZXVp'
    'ZCgpIG9yIHN0YXQuU19JTU9ERShpbmZvLnN0X21vZGUpICE9IDBvNjAwKToKICAgICAgICAgICAgICAgIGNvbnRpbnVlCiAg'
    'ICAgICAgICAgICMgQSBsb2NhbCByZXBsYWNlbWVudCBtYXkgY29udGFpbiBjcmVkZW50aWFscy4gT25seSBtaWdyYXRlIG91'
    'ciBvd24gdGVtcGxhdGVzLgogICAgICAgICAgICBpZiBpbmZvLnN0X3NpemUgPCA0MDk2IGFuZCBrbm93bl91bml0KExBWU9V'
    'VCwgcm9sZSwgb3MucmVhZChmZCwgNDA5NikpOgogICAgICAgICAgICAgICAgb3MuZmNobW9kKGZkLCAwbzY0NCkKICAgICAg'
    'ICBmaW5hbGx5OgogICAgICAgICAgICBvcy5jbG9zZShmZCkKCgpkZWYgcGVyc2lzdF9ndWFyZChydWxlcyk6CiAgICAjIEd1'
    'YXJkIHBlcnNpc3RlbmNlIHByZWNlZGVzIHN3aXRjaGluZy4gQ2xlYW51cCBhZnRlciBhIGNyYXNoIG5ldmVyIG9wZW5zIHRo'
    'ZSBJbnRlcm5ldC4KICAgIG5mdCA9IHNodXRpbC53aGljaCgnbmZ0JykKICAgIGlmIG5vdCBuZnQ6CiAgICAgICAgcmFpc2Ug'
    'RmlsZU5vdEZvdW5kRXJyb3IoJ25mdCcpCiAgICB3cml0ZShST09ULydmdWxsLWd1YXJkLm5mdCcscnVsZXMpCiAgICB3cml0'
    'ZShVTklUX0RJUiAvIEdVQVJEX1VOSVQsIHVuaXRfdGV4dChMQVlPVVQsICdndWFyZCcsIG5mdCksIG1vZGU9MG82NDQpCiAg'
    'ICBjb21tYW5kKFsnc3lzdGVtY3RsJywnZGFlbW9uLXJlbG9hZCddKQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2VuYWJs'
    'ZScsR1VBUkRfVU5JVF0pCgoKZGVmIGNvbmZpZ3VyZV9zeXN0ZW1fZG5zKCk6CiAgICBpZiBub3QgZnVsbF9zdGF0ZSgpLmV4'
    'aXN0cygpOnJldHVybgogICAgZGF0YT1qc29uLmxvYWRzKGZ1bGxfc3RhdGUoKS5yZWFkX3RleHQoKSkKICAgIGlmIHBvbGlj'
    'eSBpcyBub3QgTm9uZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKToKICAgICAgICByZXN0b3JlX3Jlc29s'
    'dmVyX2ZpbGUoZGF0YSkKICAgICAgICBpZiBkYXRhLmdldCgnZG5zX21vZGUnKT09J3Jlc29sdmVkX2xpbmsnOgogICAgICAg'
    'ICAgICBjb21tYW5kKFsncmVzb2x2ZWN0bCcsJ3JldmVydCcsRlVMTF9IT1NUXSxjaGVjaz1GYWxzZSkKICAgICAgICBkYXRh'
    'WydkbnNfbW9kZSddPSdkaXJlY3QnCiAgICAgICAgd3JpdGUoZnVsbF9zdGF0ZSgpLGpzb24uZHVtcHMoZGF0YSkpCiAgICAg'
    'ICAgcmV0dXJuCiAgICBpZiBzaHV0aWwud2hpY2goJ3Jlc29sdmVjdGwnKSBhbmQgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2lz'
    'LWFjdGl2ZScsJy0tcXVpZXQnLCdzeXN0ZW1kLXJlc29sdmVkJ10sY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMDoKICAg'
    'ICAgICBkYXRhWydkbnNfbW9kZSddPSdyZXNvbHZlZF9saW5rJwogICAgICAgIHdyaXRlKGZ1bGxfc3RhdGUoKSxqc29uLmR1'
    'bXBzKGRhdGEpKQogICAgICAgIGNvbW1hbmQoWydyZXNvbHZlY3RsJywnZG5zJyxGVUxMX0hPU1QsJzE3Mi4yOS4yNDcuMidd'
    'KQogICAgICAgIGNvbW1hbmQoWydyZXNvbHZlY3RsJywnZG9tYWluJyxGVUxMX0hPU1QsJ34uJ10pCiAgICAgICAgY29tbWFu'
    'ZChbJ3Jlc29sdmVjdGwnLCdkZWZhdWx0LXJvdXRlJyxGVUxMX0hPU1QsJ3llcyddKQogICAgICAgIGNvbW1hbmQoWydyZXNv'
    'bHZlY3RsJywnZmx1c2gtY2FjaGVzJ10sY2hlY2s9RmFsc2UpCiAgICBlbHNlOgogICAgICAgIHVzZV9yZXNvbHZlcl9maWxl'
    'KCkKCgpkZWYgYWN0aXZhdGVfZnVsbChhZGRyZXNzKToKICAgIG9sZF9hZGRyZXNzZXMgPSBbYVsnbG9jYWwnXSBmb3IgbGlu'
    'ayBpbiBqc29uLmxvYWRzKGNvbW1hbmQoWydpcCcsJy1qJywnLTQnLCdhZGRyJywnc2hvdycsJ3Njb3BlJywnZ2xvYmFsJ10p'
    'LnN0ZG91dCkKICAgICAgICAgICAgICAgICAgICAgaWYgbGluay5nZXQoJ2lmbmFtZScpIG5vdCBpbiAoSE9TVCxGVUxMX0hP'
    'U1QpCiAgICAgICAgICAgICAgICAgICAgIGZvciBhIGluIGxpbmsuZ2V0KCdhZGRyX2luZm8nLFtdKSBpZiBhLmdldCgnc2Nv'
    'cGUnKSA9PSAnZ2xvYmFsJ10KICAgIGlmIG5vdCBmdWxsX3N0YXRlKCkuZXhpc3RzKCk6CiAgICAgICAgaWYgUGF0aCgnL3N5'
    'cy9jbGFzcy9uZXQvJytGVUxMX0hPU1QpLmV4aXN0cygpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Z1bGxf'
    'aW50ZXJmYWNlX2NvbGxpc2lvbicpCiAgICAgICAgaWYgY29tbWFuZChbJ2lwJywncm91dGUnLCdzaG93JywndGFibGUnLEZV'
    'TExfVEFCTEVdLGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdm'
    'dWxsX3RhYmxlX2NvbGxpc2lvbicpCiAgICAgICAgaWYgY29tbWFuZChbJ2lwJywncm91dGUnLCdzaG93JywndGFibGUnLEFE'
    'TUlOX1RBQkxFXSxjaGVjaz1GYWxzZSkuc3Rkb3V0LnN0cmlwKCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign'
    'YWRtaW5fdGFibGVfY29sbGlzaW9uJykKICAgICAgICBpZiBhbnkoci5nZXQoJ3ByaW9yaXR5JykgaW4gKDc5LDgwKSBmb3Ig'
    'ciBpbiBqc29uLmxvYWRzKGNvbW1hbmQoWydpcCcsJy1qJywnLTQnLCdydWxlJ10pLnN0ZG91dCkpOgogICAgICAgICAgICBy'
    'YWlzZSBSdW50aW1lRXJyb3IoJ2Z1bGxfcnVsZV9jb2xsaXNpb24nKQogICAgICAgIHdyaXRlKGZ1bGxfc3RhdGUoKSxqc29u'
    'LmR1bXBzKHsnYWN0aXZlJzpGYWxzZX0pKQogICAgZnVsbF9uYW1lc3BhY2UoYWRkcmVzcykKICAgIHN0YXJ0X25hbWVzcGFj'
    'ZV9kbnMoKQogICAgIyBWYWxpZGF0ZSB0aGUgZWdyZXNzIGZpbHRlciBiZWZvcmUgaW50ZXJydXB0aW5nIHRoZSBwcmV2aW91'
    'cyBWUE4uCiAgICBpZiBub3QgZWdyZXNzX2hlYWx0aCgpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZXN0b25pYV9l'
    'Z3Jlc3NfZmFpbGVkJykKICAgIHJ1bGVzID0gZnVsbF9maXJld2FsbCgpCiAgICAjIFJlcGFpciBtYXkgaW5oZXJpdCBhIGd1'
    'YXJkIGZyb20gYW4gb2xkZXIgdmVyc2lvbi4gUmVwbGFjZSBvdXIgdGFibGUgaW4KICAgICMgb25lIG5mdCB0cmFuc2FjdGlv'
    'biwgc28gZml4ZXMgYXBwbHkgd2l0aG91dCBvcGVuaW5nIGFuIHVuZ3VhcmRlZCB3aW5kb3cuCiAgICByZXBsYWNlbWVudCA9'
    'ICgnZGVsZXRlIHRhYmxlIGluZXQgJytGVUxMX0dVQVJEKydcbicgaWYgZnVsbF9ndWFyZF9hY3RpdmUoKSBlbHNlICcnKSty'
    'dWxlcwogICAgY29tbWFuZChbJ25mdCcsJy1jJywnLWYnLCctJ10sZGF0YT1yZXBsYWNlbWVudCkKICAgIGNvbW1hbmQoWydu'
    'ZnQnLCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQogICAgcGVyc2lzdF9ndWFyZChydWxlcykKICAgICMgVGhpcyBjb21t'
    'YW5kIHN0b3BzIG9ubHkgdGhpcyBtYW5hZ2VyJ3MgcHJldmlvdXMgWHJheSBtb2RlIGFuZCByZW1vdmVzIGl0cyBndWFyZC4K'
    'ICAgIGNvbW1hbmQoWycvdXNyL2xvY2FsL3NiaW4vdnBuY3RsJyxMQVlPVVQuY29tbWFuZF9wcmVmaXgrJy1wYXVzZS1tYWlu'
    'J10sdGltZW91dD00MCkKICAgIGNvbW1hbmQoWydpcCcsJ3JvdXRlJywncmVwbGFjZScsJ3VucmVhY2hhYmxlJywnZGVmYXVs'
    'dCcsJ21ldHJpYycsJzMyNzYwJywndGFibGUnLEZVTExfVEFCTEVdKQogICAgIyBJbmNsdXNpb24gbW9kZSBuZXZlciBpbnN0'
    'YWxscyBhbiBpbnRlcmltIGZ1bGwtZGV2aWNlIFZQTiByb3V0ZSwgZXZlbgogICAgIyBkdXJpbmcgcmVjb25uZWN0LiBUaGUg'
    'Y2xhc3NpZmllciByZXRhaW5zIGl0cyBUVU4gZGVmYXVsdCBvciBmYWlscyBjbG9zZWQuCiAgICBpZiBwb2xpY3kgaXMgTm9u'
    'ZSBvciBub3QgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKToKICAgICAgICBjb21tYW5kKFsnaXAnLCdyb3V0ZScs'
    'J3JlcGxhY2UnLCdkZWZhdWx0JywndmlhJywnMTcyLjI5LjI0Ny4yJywnZGV2JyxGVUxMX0hPU1QsJ21ldHJpYycsJzEwJywn'
    'dGFibGUnLEZVTExfVEFCTEVdKQogICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnODAnLCdsb29r'
    'dXAnLEZVTExfVEFCTEVdLGNoZWNrPUZhbHNlKQogICAgZm9yIHJ1bGUgaW4gKFsncHJpb3JpdHknLCc3OScsJ3RvJyxDTElF'
    'TlQrJy8zMicsJ2xvb2t1cCcsJ21haW4nXSwKICAgICAgICAgICAgICAgICBbJ3ByaW9yaXR5JywnNzknLCdpaWYnLEZVTExf'
    'SE9TVCwnbG9va3VwJywnbWFpbiddKToKICAgICAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywqcnVsZV0sY2hlY2s9'
    'RmFsc2UpCiAgICAgICAgY29tbWFuZChbJ2lwJywncnVsZScsJ2FkZCcsKnJ1bGVdKQogICAgY29tbWFuZChbJ2lwJywncnVs'
    'ZScsJ2FkZCcsJ3ByaW9yaXR5JywnODAnLCdsb29rdXAnLEZVTExfVEFCTEVdKQogICAgY29uZmlndXJlX3N5c3RlbV9kbnMo'
    'KQogICAgY2xlYXJfZG5zX21hcHBpbmdzKHByZXZpb3VzX3Zwbj1UcnVlKQogICAgcmV0aXJlX3ByZXZpb3VzX2Nvbm5lY3Rp'
    'b25zKG9sZF9hZGRyZXNzZXMpCiAgICBpZiBwb2xpY3kgaXMgbm90IE5vbmU6CiAgICAgICAgcG9saWN5LmFwcGx5KCkKICAg'
    'IGRuc193YXJuaW5nID0gY2hlY2tfc3lzdGVtX2RucygpCiAgICAjIFRlc3QgdGhlIGFjdHVhbCBob3N0IHBhdGggYXMgd2Vs'
    'bCBhcyBuYW1lc3BhY2UgcHJvYmVzIGJlZm9yZSBhbm5vdW5jaW5nIGNvbm5lY3RlZC4KICAgIGlmIHBvbGljeSBpcyBub3Qg'
    'Tm9uZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKToKICAgICAgICBvYnNlcnZlZCA9IHNlbGVjdGVkX2hv'
    'c3RfZWdyZXNzKCkKICAgIGVsc2U6CiAgICAgICAgY2hlY2sgPSBjb21tYW5kKFsnY3VybCcsJy00JywnLS1ub3Byb3h5Jywn'
    'JyBpZiBwb2xpY3kgaXMgbm90IE5vbmUgZWxzZSAnKicsJy0tZmFpbCcsJy0tc2lsZW50JywnLS1tYXgtdGltZScsJzEwJywq'
    'KFsnLS1zb2NrczUtaG9zdG5hbWUnLCcxMjcuMC4wLjE6MTg1NTQnXSBpZiBwb2xpY3kgaXMgbm90IE5vbmUgZWxzZSBbXSks'
    'J2h0dHBzOi8vYXBpLmlwaWZ5Lm9yZyddLHRpbWVvdXQ9MTIpCiAgICAgICAgb2JzZXJ2ZWQgPSBjaGVjay5zdGRvdXQuc3Ry'
    'aXAoKQogICAgaWYgb2JzZXJ2ZWQgIT0gJzM4LjE4MC4xNjQuNjcnOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignaG9z'
    'dF9lZ3Jlc3NfZmFpbGVkJykKICAgIGRhdGE9anNvbi5sb2FkcyhmdWxsX3N0YXRlKCkucmVhZF90ZXh0KCkpCiAgICBkYXRh'
    'WydhY3RpdmUnXT1UcnVlCiAgICB3cml0ZShmdWxsX3N0YXRlKCksanNvbi5kdW1wcyhkYXRhKSkKICAgIHJldHVybiBkbnNf'
    'd2FybmluZwoKCmRlZiBjbGVhbnVwX2Z1bGwocmVsZWFzZT1GYWxzZSk6CiAgICBnbG9iYWwgRE5TX1BST0NFU1MKICAgIGlm'
    'IEROU19QUk9DRVNTIGlzIG5vdCBOb25lIGFuZCBETlNfUFJPQ0VTUy5wb2xsKCkgaXMgTm9uZToKICAgICAgICBETlNfUFJP'
    'Q0VTUy50ZXJtaW5hdGUoKQogICAgICAgIHRyeTpETlNfUFJPQ0VTUy53YWl0KHRpbWVvdXQ9MykKICAgICAgICBleGNlcHQg'
    'c3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZDpETlNfUFJPQ0VTUy5raWxsKCk7RE5TX1BST0NFU1Mud2FpdCgpCiAgICBETlNf'
    'UFJPQ0VTUz1Ob25lCiAgICBrZWVwX2RpcmVjdCA9IG5vdCByZWxlYXNlIGFuZCBwb2xpY3kgaXMgbm90IE5vbmUgYW5kIHBv'
    'bGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSkKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgbm90IGtlZXBfZGly'
    'ZWN0OgogICAgICAgIHBvbGljeS5zdG9wKHJlbGVhc2U9cmVsZWFzZSkKICAgIGlmIG5vdCBmdWxsX3N0YXRlKCkuZXhpc3Rz'
    'KCk6CiAgICAgICAgcmV0dXJuCiAgICBkYXRhPWpzb24ubG9hZHMoZnVsbF9zdGF0ZSgpLnJlYWRfdGV4dCgpKQogICAgaWYg'
    'bm90IGtlZXBfZGlyZWN0OmNvbW1hbmQoWydpcCcsJ3JvdXRlJywnZGVsJywnZGVmYXVsdCcsJ21ldHJpYycsJzEwJywndGFi'
    'bGUnLEZVTExfVEFCTEVdLGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChbJ2lwJywnbGluaycsJ2RlbCcsRlVMTF9IT1NUXSxj'
    'aGVjaz1GYWxzZSkKICAgICMgT24gZmFpbHVyZTogcmV0YWluIHJvdXRpbmcsIEROUyBhbmQgdGhlIHBlcnNpc3RlbnQgZ3Vh'
    'cmQgdW50aWwgZXhwbGljaXQgZGlzY29ubmVjdC4KICAgIGlmIG5vdCByZWxlYXNlOgogICAgICAgIHJldHVybgogICAgcmVz'
    'dG9yZV9yZXNvbHZlcl9maWxlKGRhdGEpCiAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywncHJpb3JpdHknLCc4MCcs'
    'J2xvb2t1cCcsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywncHJpb3Jp'
    'dHknLCc3OScsJ3RvJyxDTElFTlQrJy8zMicsJ2xvb2t1cCcsJ21haW4nXSxjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydp'
    'cCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0eScsJzc5JywnaWlmJyxGVUxMX0hPU1QsJ2xvb2t1cCcsJ21haW4nXSxjaGVjaz1G'
    'YWxzZSkKICAgIGNvbW1hbmQoWydpcCcsJ3JvdXRlJywnZmx1c2gnLCd0YWJsZScsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2Up'
    'CiAgICBmb3Igc2VydmVyIGluICgnMTkyLjE2OC4wLjE2MycsICczOC4xODAuMTY0LjY3Jyk6CiAgICAgICAgY29tbWFuZChb'
    'J2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnNzknLCd0bycsc2VydmVyLCdpcHByb3RvJywndGNwJywnZHBvcnQnLCcy'
    'MicsJ2xvb2t1cCcsQURNSU5fVEFCTEVdLGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2Rpc2FibGUn'
    'LCctLW5vdycsR1VBUkRfVU5JVF0sY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnbmZ0JywnZGVsZXRlJywndGFibGUnLCdp'
    'bmV0JyxGVUxMX0dVQVJEXSxjaGVjaz1GYWxzZSkKICAgIGNsZWFyX2Ruc19tYXBwaW5ncygpCiAgICBjbGVhcl9kbnNfbWFw'
    'cGluZ3MocHJldmlvdXNfdnBuPVRydWUpCiAgICBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ2ZsdXNoJywndGFibGUnLEFETUlO'
    'X1RBQkxFXSxjaGVjaz1GYWxzZSkKICAgIGZ1bGxfc3RhdGUoKS51bmxpbmsoKQogICAgY29tbWFuZChbJ3Jlc29sdmVjdGwn'
    'LCdmbHVzaC1jYWNoZXMnXSxjaGVjaz1GYWxzZSkgaWYgc2h1dGlsLndoaWNoKCdyZXNvbHZlY3RsJykgZWxzZSBOb25lCgoK'
    'ZGVmIGNvbW1hbmQoYXJncywgY2hlY2s9VHJ1ZSwgdGltZW91dD0yMCwgZGF0YT1Ob25lLCBlbnY9Tm9uZSk6CiAgICBjcCA9'
    'IHN1YnByb2Nlc3MucnVuKFtzdHIoeCkgZm9yIHggaW4gYXJnc10sIGlucHV0PWRhdGEsIHRleHQ9VHJ1ZSwgY2FwdHVyZV9v'
    'dXRwdXQ9VHJ1ZSwKICAgICAgICAgICAgICAgICAgICAgICAgdGltZW91dD10aW1lb3V0LCBlbnY9ZW52LCBjaGVjaz1GYWxz'
    'ZSkKICAgIGlmIGNoZWNrIGFuZCBjcC5yZXR1cm5jb2RlOgogICAgICAgICMgQXJndW1lbnRzIG1heSBjb250YWluIGEgQ1NS'
    'IHBhdGg7IGRvIG5vdCBwcm9wYWdhdGUgcHJvY2VzcyBvdXRwdXQgdG8gR1VJL2xvZ3MuCiAgICAgICAgcmFpc2UgUnVudGlt'
    'ZUVycm9yKCdjb21tYW5kX2ZhaWxlZCcpCiAgICByZXR1cm4gY3AKCgpkZWYgaW5zaWRlKGFyZ3MsICoqa3dhcmdzKToKICAg'
    'IHJldHVybiBjb21tYW5kKFsnaXAnLCAnbmV0bnMnLCAnZXhlYycsIE5TLCAqYXJnc10sICoqa3dhcmdzKQoKCmRlZiB3cml0'
    'ZShwYXRoLCB2YWx1ZSwgKiwgbW9kZT0wbzYwMCk6CiAgICBwYXRoLnBhcmVudC5ta2RpcihwYXJlbnRzPVRydWUsIG1vZGU9'
    'MG83MDAsIGV4aXN0X29rPVRydWUpCiAgICBmZCwgdGVtcG9yYXJ5ID0gdGVtcGZpbGUubWtzdGVtcChwcmVmaXg9Jy4nICsg'
    'cGF0aC5uYW1lICsgJy4nLCBkaXI9cGF0aC5wYXJlbnQpCiAgICB0cnk6CiAgICAgICAgd2l0aCBvcy5mZG9wZW4oZmQsICd3'
    'JykgYXMgc3RyZWFtOgogICAgICAgICAgICBzdHJlYW0ud3JpdGUodmFsdWUpCiAgICAgICAgICAgIHN0cmVhbS5mbHVzaCgp'
    'CiAgICAgICAgICAgIG9zLmZjaG1vZChmZCwgbW9kZSkKICAgICAgICBvcy5yZXBsYWNlKHRlbXBvcmFyeSwgcGF0aCkKICAg'
    'IGZpbmFsbHk6CiAgICAgICAgUGF0aCh0ZW1wb3JhcnkpLnVubGluayhtaXNzaW5nX29rPVRydWUpCgoKZGVmIHNhdmVkKCk6'
    'CiAgICB0cnk6CiAgICAgICAgcmV0dXJuIGpzb24ubG9hZHMoU1RBVEUucmVhZF90ZXh0KCkpCiAgICBleGNlcHQgKE9TRXJy'
    'b3IsIFZhbHVlRXJyb3IpOgogICAgICAgIHJldHVybiB7fQoKCmRlZiBzdGFnZShwaGFzZSwgbWVzc2FnZSwgcHJvZ3Jlc3Ms'
    'ICoqZmllbGRzKToKICAgIGRhdGEgPSB7KipzYXZlZCgpLCAncGhhc2UnOiBwaGFzZSwgJ21lc3NhZ2UnOiBtZXNzYWdlLCAn'
    'cHJvZ3Jlc3MnOiBwcm9ncmVzcywKICAgICAgICAgICAgJ3VwZGF0ZWQnOiBpbnQodGltZS50aW1lKCkpLCAnaGVhcnRiZWF0'
    'JzogdGltZS5tb25vdG9uaWMoKSwgKipmaWVsZHN9CiAgICB3cml0ZShTVEFURSwganNvbi5kdW1wcyhkYXRhLCBlbnN1cmVf'
    'YXNjaWk9RmFsc2UpKQogICAgaWYgc3VwcG9ydF9hcGkgaXMgbm90IE5vbmU6CiAgICAgICAgdHJ5OnN1cHBvcnRfYXBpLnJl'
    'Y29yZChST09ULHdyaXRlLGRhdGEpCiAgICAgICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsVHlwZUVycm9yKTpwYXNz'
    'CgoKZGVmIHNlbGVjdGVkX3JvdXRlKCk6CiAgICB0cnk6dmFsdWU9anNvbi5sb2FkcygoUk9PVC8nc2VsZWN0aW9uLmpzb24n'
    'KS5yZWFkX3RleHQoKSkuZ2V0KCdyb3V0ZScsJ2F1dG8nKQogICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsQXR0cmli'
    'dXRlRXJyb3IpOnZhbHVlPSdhdXRvJwogICAgcmV0dXJuIHZhbHVlIGlmIHZhbHVlIGluIHsnYXV0bycsKihjWydpZCddIGZv'
    'ciBjIGluIENBTkRJREFURVMpfSBlbHNlICdhdXRvJwoKCmRlZiBzZWxlY3Rfcm91dGUodmFsdWUpOgogICAgaWYgdmFsdWUg'
    'bm90IGluIHsnYXV0bycsKihjWydpZCddIGZvciBjIGluIENBTkRJREFURVMpfTpyYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQ'
    't9Cy0LXRgdGC0L3Ri9C5INC80LDRgNGI0YDRg9GCLicpCiAgICB3cml0ZShST09ULydzZWxlY3Rpb24uanNvbicsanNvbi5k'
    'dW1wcyh7J3JvdXRlJzp2YWx1ZX0pKQoKCmRlZiByb3V0ZV9jaG9pY2VzKCk6CiAgICByYW5raW5nPXJhbmtfYXBpLlJhbmtp'
    'bmcoUk9PVC8ncmFua2luZy5qc29uJyxbY1snaWQnXSBmb3IgYyBpbiBDQU5ESURBVEVTXSkgaWYgcmFua19hcGkgZWxzZSBO'
    'b25lCiAgICBvcmRlcj1yYW5raW5nLmNhbmRpZGF0ZXMoKSBpZiByYW5raW5nIGFuZCByYW5raW5nLmxvYWQoKSBlbHNlIFtd'
    'CiAgICByZXR1cm4geydzZWxlY3RlZCc6c2VsZWN0ZWRfcm91dGUoKSwnY2hvaWNlcyc6W3snaWQnOmNbJ2lkJ10sJ2xhYmVs'
    'JzpjWydsYWJlbCddfSBmb3IgYyBpbiBDQU5ESURBVEVTXSwKICAgICAgICAgICAgJ29yZGVyJzpvcmRlciwnZW50cmllcyc6'
    'cmFua2luZy5kYXRhWydlbnRyaWVzJ10gaWYgb3JkZXIgZWxzZSB7fX0KCgpkZWYgc3RhdHVzKCk6CiAgICBkYXRhID0gc2F2'
    'ZWQoKQogICAgcnVubmluZyA9IGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnaXMtYWN0aXZlJywgJy0tcXVpZXQnLCBVTklUXSwg'
    'Y2hlY2s9RmFsc2UsIHRpbWVvdXQ9MikucmV0dXJuY29kZSA9PSAwCiAgICBpZiBkYXRhLmdldCgncGhhc2UnKSA9PSAnY29u'
    'bmVjdGVkJyBhbmQgKG5vdCBydW5uaW5nIG9yIHRpbWUubW9ub3RvbmljKCktZGF0YS5nZXQoJ2hlYXJ0YmVhdCcsIDApID4g'
    'OTApOgogICAgICAgIGRhdGEudXBkYXRlKHBoYXNlPSdpbnRlcnJ1cHRlZCcsIG1lc3NhZ2U9J9Ch0L7QtdC00LjQvdC10L3Q'
    'uNC1INC+0YHRgtCw0L3QvtCy0LjQu9C+0YHRjC4g0J/RgNC+0LLQtdGA0YzRgtC1INGB0L7RgdGC0L7Rj9C90LjQtSDQt9Cw'
    '0YnQuNGC0Ysg0Lgg0L3QsNC20LzQuNGC0LUgwqvQn9C+0YfQuNC90LjRgtGMwrsuJywgYWN0aXZlPUZhbHNlKQogICAgcHVi'
    'bGljID0ge2tleTogZGF0YVtrZXldIGZvciBrZXkgaW4gKCdwaGFzZScsICdtZXNzYWdlJywgJ3Byb2dyZXNzJywgJ2FjdGl2'
    'ZScsICd1cGRhdGVkJywgJ21ldHJpY3MnLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgJ3Njb3Bl'
    'JywgJ3NpbmNlJywgJ3JldHJ5JywgJ2Vycm9yX2NvZGUnLCAncGF0aCcpIGlmIGtleSBpbiBkYXRhfQogICAgdG9rZW5faW5m'
    'byA9IHRva2VuX3N0YXR1cygpCiAgICByZXR1cm4geydwaGFzZSc6ICdvZmYnLCAnbWVzc2FnZSc6ICgn0KLQvtC60LXQvSDR'
    'gdC+0YXRgNCw0L3RkdC9LiDQndCw0LbQvNC40YLQtSDCq9Cf0L7QtNC60LvRjtGH0LjRgtGMwrsuJyBpZiB0b2tlbl9pbmZv'
    'WydoYXNfdG9rZW4nXSBlbHNlICfQktCy0LXQtNC40YLQtSDQuCDQv9C+0LTRgtCy0LXRgNC00LjRgtC1INGC0L7QutC10L0g'
    '0LrQu9C40LXQvdGC0LAuJyksCiAgICAgICAgICAgICdwcm9ncmVzcyc6IDAsICdhY3RpdmUnOiBGYWxzZSwgKipwdWJsaWMs'
    'ICdydW5uaW5nJzogcnVubmluZywgJ3BhbmljJzpwYW5pY19lbmFibGVkKCksCiAgICAgICAgICAgICoqdG9rZW5faW5mbywg'
    'KipkZXZpY2Vfc3RhdHVzKCksICdiaWxsaW5nJzogYmlsbGluZ19zdGF0dXMoKSwgJ3JvdXRlcyc6cm91dGVfY2hvaWNlcygp'
    'LCAnaXNvbGF0ZWQnOiBGYWxzZSwgJ2Z1bGxfZGV2aWNlJzogcG9saWN5IGlzIE5vbmUgb3Igbm90IHBvbGljeS5pbmNsdXNp'
    'dmUocG9saWN5LmxvYWQoKSksICdndWFyZCc6IGZ1bGxfZ3VhcmRfYWN0aXZlKCksICdwcm90b2NvbCc6ICdJS0V2MiDihpIg'
    '0K3RgdGC0L7QvdC40Y8nfQoKCkBjb250ZXh0bGliLmNvbnRleHRtYW5hZ2VyCmRlZiBuYW1lc3BhY2UoKToKICAgIGJlZm9y'
    'ZSA9IG9zLm9wZW4oJy9wcm9jL3NlbGYvbnMvbmV0Jywgb3MuT19SRE9OTFkpCiAgICB0YXJnZXQgPSBvcy5vcGVuKCcvcnVu'
    'L25ldG5zLycrTlMsIG9zLk9fUkRPTkxZKQogICAgdHJ5OgogICAgICAgIG9zLnNldG5zKHRhcmdldCwgb3MuQ0xPTkVfTkVX'
    'TkVUKQogICAgICAgIHlpZWxkCiAgICBmaW5hbGx5OgogICAgICAgIG9zLnNldG5zKGJlZm9yZSwgb3MuQ0xPTkVfTkVXTkVU'
    'KQogICAgICAgIG9zLmNsb3NlKHRhcmdldCkKICAgICAgICBvcy5jbG9zZShiZWZvcmUpCgoKZGVmIHBoeXNpY2FsX3JvdXRl'
    'KCk6CiAgICByb3V0ZXMgPSBqc29uLmxvYWRzKGNvbW1hbmQoWydpcCcsICctaicsICctNCcsICdyb3V0ZScsICdzaG93Jywg'
    'J3RhYmxlJywgJ21haW4nLCAnZGVmYXVsdCddKS5zdGRvdXQpCiAgICBjYW5kaWRhdGVzID0gW3IgZm9yIHIgaW4gcm91dGVz'
    'IGlmIHIuZ2V0KCdkZXYnKSBhbmQKICAgICAgICAgICAgICAgICAgbm90IHJbJ2RldiddLnN0YXJ0c3dpdGgoKCd0dW4nLCAn'
    'eHJheScsICd3ZycsICdldm4tJykpXQogICAgaWYgbm90IGNhbmRpZGF0ZXM6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9y'
    'KCdub19waHlzaWNhbF9yb3V0ZScpCiAgICByb3V0ZSA9IG1pbihjYW5kaWRhdGVzLCBrZXk9bGFtYmRhIHI6ICgwIGlmIHIu'
    'Z2V0KCdnYXRld2F5JykgZWxzZSAxLCByLmdldCgnbWV0cmljJywgMCkpKQogICAgaWYgbm90IHJlLmZ1bGxtYXRjaChyJ1tB'
    'LVphLXowLTlfLjotXXsxLDE1fScsIHJvdXRlWydkZXYnXSk6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnZhbGlk'
    'X2ludGVyZmFjZScpCiAgICBpZiByb3V0ZS5nZXQoJ2dhdGV3YXknKToKICAgICAgICBpcGFkZHJlc3MuSVB2NEFkZHJlc3Mo'
    'cm91dGVbJ2dhdGV3YXknXSkKICAgIHJldHVybiByb3V0ZQoKCmRlZiBob3N0X3J1bGVzKGlmYWNlLCBwcmV2aW91c19mb3J3'
    'YXJkPVRydWUpOgogICAgIyBTY29wZSBldmVyeSBuZXcgZm9yd2FyZGluZy9OQVQgcnVsZSB0byBvdXIgb25lIGludGVyZmFj'
    'ZSBhbmQgdGhlIGNvbmZpZ3VyZWQgaW5ncmVzcyBhZGRyZXNzLgogICAgcHJlc2VydmVfZGlzYWJsZWQgPSAnJyBpZiBwcmV2'
    'aW91c19mb3J3YXJkIGVsc2UgJycnICBpaWZuYW1lICJ3YXlkcm9pZDAiIG1ldGEgbmZwcm90byBpcHY0IGFjY2VwdAogIG9p'
    'Zm5hbWUgIndheWRyb2lkMCIgbWV0YSBuZnByb3RvIGlwdjQgY3Qgc3RhdGUgZXN0YWJsaXNoZWQscmVsYXRlZCBhY2NlcHQK'
    'ICBtZXRhIG5mcHJvdG8gaXB2NCBkcm9wJycnCiAgICByZXR1cm4gZicnJ3RhYmxlIGluZXQge05GVH0ge3sKIGNoYWluIGZv'
    'cndhcmQge3sKICB0eXBlIGZpbHRlciBob29rIGZvcndhcmQgcHJpb3JpdHkgLTIwOyBwb2xpY3kgYWNjZXB0OwogIGlpZm5h'
    'bWUgIntIT1NUfSIgaXAgZGFkZHIge3sge1NFUlZFUn0gfX0gdWRwIGRwb3J0IHtJS0VfUE9SVH0gYWNjZXB0CiAgaWlmbmFt'
    'ZSAie0hPU1R9IiBpcCBzYWRkciB7Q0xJRU5UfSBpcCBkYWRkciAzOC4xODAuMTY0LjY3IHVkcCBkcG9ydCA0NDMgYWNjZXB0'
    'CiAgaWlmbmFtZSAie0hPU1R9IiBpcCBzYWRkciB7Q0xJRU5UfSBpcCBkYWRkciAzOC4xODAuMTY0LjY3IHRjcCBkcG9ydCB7'
    'eyAyNDU3MSwgMjQ1NzgsIDI0NTgyIH19IGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAg'
    'ZGFkZHIgMTk1LjIwOS4yMTEuMTYzIHRjcCBkcG9ydCB7eyAyNDU3OSwgMjQ1ODMgfX0gYWNjZXB0CiAgaWlmbmFtZSAie0hP'
    'U1R9IiBpcCBkYWRkciB7eyB7U0VSVkVSfSB9fSB0Y3AgZHBvcnQgODQ0MyBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0iIGRy'
    'b3AKICBvaWZuYW1lICJ7SE9TVH0iIGlwIHNhZGRyIHt7IHtTRVJWRVJ9LCAzOC4xODAuMTY0LjY3IH19IGN0IHN0YXRlIGVz'
    'dGFibGlzaGVkLHJlbGF0ZWQgYWNjZXB0CiAgb2lmbmFtZSAie0hPU1R9IiBkcm9wCntwcmVzZXJ2ZV9kaXNhYmxlZH0KIH19'
    'CiBjaGFpbiBuYXQge3sKICB0eXBlIG5hdCBob29rIHBvc3Ryb3V0aW5nIHByaW9yaXR5IHNyY25hdDsgcG9saWN5IGFjY2Vw'
    'dDsKICBpcCBzYWRkciB7Q0xJRU5UfSBvaWZuYW1lICJ7aWZhY2V9IiBtYXNxdWVyYWRlCiB9fQp9fScnJwoKCmRlZiBzZXR1'
    'cF9uZXR3b3JrKCk6CiAgICByb3V0ZSA9IHBoeXNpY2FsX3JvdXRlKCkKICAgICMgUmVmdXNlIG5hbWUvYWRkcmVzcyBjb2xs'
    'aXNpb25zIHJhdGhlciB0aGFuIHJlcHVycG9zaW5nIGFub3RoZXIgYXBwbGljYXRpb24ncyByZXNvdXJjZXMuCiAgICBpZiBQ'
    'YXRoKCcvcnVuL25ldG5zLycrTlMpLmV4aXN0cygpIG9yIFBhdGgoJy9zeXMvY2xhc3MvbmV0LycrSE9TVCkuZXhpc3RzKCkg'
    'b3IgKFBhdGgoJy9ldGMvbmV0bnMnKS9OUykuZXhpc3RzKCk6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCd0ZXN0X25h'
    'bWVzcGFjZV9leGlzdHMnKQogICAgaWYgY29tbWFuZChbJ2lwJywgJy00JywgJ3JvdXRlJywgJ3Nob3cnLCAndGFibGUnLCBz'
    'dHIoVEFCTEUpXSwgY2hlY2s9RmFsc2UpLnN0ZG91dC5zdHJpcCgpOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigndGVz'
    'dF90YWJsZV9pbl91c2UnKQogICAgaWYgYW55KE5FVFdPUksgaW4gbGluZSBmb3IgbGluZSBpbiBjb21tYW5kKFsnaXAnLCAn'
    'LTQnLCAncm91dGUnLCAnc2hvdycsICd0YWJsZScsICdhbGwnXSkuc3Rkb3V0LnNwbGl0bGluZXMoKSk6CiAgICAgICAgcmFp'
    'c2UgUnVudGltZUVycm9yKCd0ZXN0X25ldHdvcmtfaW5fdXNlJykKICAgIG9sZF9mb3J3YXJkID0gUGF0aCgnL3Byb2Mvc3lz'
    'L25ldC9pcHY0L2lwX2ZvcndhcmQnKS5yZWFkX3RleHQoKS5zdHJpcCgpCiAgICAjIFJlY29yZCBvd25lcnNoaXAgYmVmb3Jl'
    'IGNyZWF0aW5nIGFueXRoaW5nOiBjbGVhbnVwIGlzIHZhbGlkIGFmdGVyIGV2ZXJ5IHBhcnRpYWwgc3RlcC4KICAgIHVwbGlu'
    'ayA9IFBhdGgoJy9wcm9jL3N5cy9uZXQvaXB2NC9jb25mJykvcm91dGVbJ2RldiddLydmb3J3YXJkaW5nJwogICAgd3JpdGUo'
    'Uk9PVC8nbmV0d29yay5qc29uJywganNvbi5kdW1wcyh7J2ZvcndhcmQnOiBvbGRfZm9yd2FyZCwgJ2ludGVyZmFjZSc6IHJv'
    'dXRlWydkZXYnXSwgJ3VwbGlua19mb3J3YXJkJzogdXBsaW5rLnJlYWRfdGV4dCgpLnN0cmlwKCl9KSkKICAgIGNvbW1hbmQo'
    'WydpcCcsICduZXRucycsICdhZGQnLCBOU10pCiAgICB3cml0ZShQYXRoKCcvZXRjL25ldG5zJykvTlMvJ3Jlc29sdi5jb25m'
    'JywgJ25hbWVzZXJ2ZXIgMS4xLjEuMVxubmFtZXNlcnZlciA5LjkuOS45XG5vcHRpb25zIHRpbWVvdXQ6MiBhdHRlbXB0czoy'
    'XG4nKQogICAgIyBuc3MtcmVzb2x2ZSB0YWxrcyB0byB0aGUgaG9zdCBkYWVtb24gb3ZlciBhIFVuaXggc29ja2V0IGV2ZW4g'
    'aW5zaWRlIG5ldG5zLgogICAgbnNzPVBhdGgoJy9ldGMvbnNzd2l0Y2guY29uZicpLnJlYWRfdGV4dCgpCiAgICBuc3M9cmUu'
    'c3ViKHInXmhvc3RzOi4qJCcsICdob3N0czogZmlsZXMgZG5zJywgbnNzLCBmbGFncz1yZS5NKQogICAgd3JpdGUoUGF0aCgn'
    'L2V0Yy9uZXRucycpL05TLyduc3N3aXRjaC5jb25mJywgbnNzKQogICAgY29tbWFuZChbJ2lwJywgJ2xpbmsnLCAnYWRkJywg'
    'SE9TVCwgJ3R5cGUnLCAndmV0aCcsICdwZWVyJywgJ25hbWUnLCBQRUVSXSkKICAgIGNvbW1hbmQoWydpcCcsICdsaW5rJywg'
    'J3NldCcsIFBFRVIsICduZXRucycsIE5TXSkKICAgIGNvbW1hbmQoWydpcCcsICdhZGRyJywgJ2FkZCcsIEdBVEVXQVkrJy8z'
    'MCcsICdkZXYnLCBIT1NUXSkKICAgIGNvbW1hbmQoWydpcCcsICdsaW5rJywgJ3NldCcsIEhPU1QsICd1cCddKQogICAgaW5z'
    'aWRlKFsnaXAnLCAnYWRkcicsICdhZGQnLCBDTElFTlQrJy8zMCcsICdkZXYnLCBQRUVSXSkKICAgIGluc2lkZShbJ2lwJywg'
    'J2xpbmsnLCAnc2V0JywgUEVFUiwgJ3VwJ10pCiAgICBpbnNpZGUoWydpcCcsICdsaW5rJywgJ3NldCcsICdsbycsICd1cCdd'
    'KQogICAgaW5zaWRlKFsnaXAnLCAncm91dGUnLCAnYWRkJywgJ2RlZmF1bHQnLCAndmlhJywgR0FURVdBWV0pCiAgICAjIEEg'
    'cmVjb25uZWN0IGNyZWF0ZXMgYSBORVcgVENQIHNvY2tldCBhZnRlciBJS0UgaW5zdGFsbHMgaXRzIGRlZmF1bHQgcm91dGUu'
    'CiAgICAjIEtlZXAgdGhlIHJlbGF5IHNvY2tldCBvbiB0aGUgbmFtZXNwYWNlIHVwbGluayB3aXRoIHRoZSBwaHlzaWNhbCB2'
    'ZXRoIHNvdXJjZTsKICAgICMgb3RoZXJ3aXNlIHNvdXJjZSBzZWxlY3Rpb24gZ2l2ZXMgaXQgdGhlIFZQTiBWSVAgYW5kIHR1'
    'bm5lbHMgaXQgaW50byBpdHNlbGYuCiAgICBpZiBBQ1RJVkUuZ2V0KCd0cmFuc3BvcnRfYWRkcmVzcycpOgogICAgICAgIGlu'
    'c2lkZShbJ2lwJywncnVsZScsJ2FkZCcsJ3ByaW9yaXR5JywnODknLCd0bycsQUNUSVZFWyd0cmFuc3BvcnRfYWRkcmVzcydd'
    'KycvMzInLAogICAgICAgICAgICAgICAgJ2lwcHJvdG8nLCd0Y3AnLCdkcG9ydCcsc3RyKEFDVElWRVsndHJhbnNwb3J0X3Bv'
    'cnQnXSksJ2xvb2t1cCcsJ21haW4nXSkKICAgIHZpYV9hcmdzID0gWyd2aWEnLCByb3V0ZVsnZ2F0ZXdheSddXSBpZiByb3V0'
    'ZS5nZXQoJ2dhdGV3YXknKSBlbHNlIFtdCiAgICBjb21tYW5kKFsnaXAnLCAncm91dGUnLCAnYWRkJywgJ3RhYmxlJywgc3Ry'
    'KFRBQkxFKSwgJ2RlZmF1bHQnLCAqdmlhX2FyZ3MsICdkZXYnLCByb3V0ZVsnZGV2J11dKQogICAgZm9yIGFkZHJlc3MgaW4g'
    'RU5EUE9JTlRTOgogICAgICAgIGNvbW1hbmQoWydpcCcsICdydWxlJywgJ2FkZCcsICdwcmlvcml0eScsIHN0cihQUklPUklU'
    'WSksICdmcm9tJywgQ0xJRU5UKycvMzInLAogICAgICAgICAgICAgICAgICd0bycsIGFkZHJlc3MrJy8zMicsICdsb29rdXAn'
    'LCBzdHIoVEFCTEUpXSkKICAgIHJ1bGVzID0gaG9zdF9ydWxlcyhyb3V0ZVsnZGV2J10sIHByZXZpb3VzX2ZvcndhcmQ9b2xk'
    'X2ZvcndhcmQgPT0gJzEnKQogICAgY29tbWFuZChbJ25mdCcsICctYycsICctZicsICctJ10sIGRhdGE9cnVsZXMpCiAgICBj'
    'b21tYW5kKFsnbmZ0JywgJy1mJywgJy0nXSwgZGF0YT1ydWxlcykKICAgICMgUGVyLWludGVyZmFjZSBmb3J3YXJkaW5nIGF2'
    'b2lkcyBpcF9mb3J3YXJkJ3MgZ2xvYmFsIGRlZmF1bHRzIHJlc2V0LgogICAgKFBhdGgoJy9wcm9jL3N5cy9uZXQvaXB2NC9j'
    'b25mJykvSE9TVC8nZm9yd2FyZGluZycpLndyaXRlX3RleHQoJzFcbicpCiAgICB1cGxpbmsud3JpdGVfdGV4dCgnMVxuJykK'
    'ICAgIGF2YWlsID0gUGF0aCgnL3Byb2Mvc3lzL25ldC9pcHY0L3RjcF9hdmFpbGFibGVfY29uZ2VzdGlvbl9jb250cm9sJykK'
    'ICAgIGlmIGF2YWlsLmlzX2ZpbGUoKSBhbmQgJ2JicicgaW4gYXZhaWwucmVhZF90ZXh0KCkuc3BsaXQoKToKICAgICAgICBp'
    'bnNpZGUoWydzeXNjdGwnLCctcXcnLCduZXQuaXB2NC50Y3BfY29uZ2VzdGlvbl9jb250cm9sPWJiciddLGNoZWNrPUZhbHNl'
    'KQogICAgY29tbWFuZChbJ2lwJywnbGluaycsJ3NldCcsSE9TVCwndHhxdWV1ZWxlbicsJzQwOTYnXSxjaGVjaz1GYWxzZSkK'
    'ICAgIGluc2lkZShbJ2lwJywnbGluaycsJ3NldCcsUEVFUiwndHhxdWV1ZWxlbicsJzQwOTYnXSxjaGVjaz1GYWxzZSkKICAg'
    'IGluc2lkZShbJ3RjJywncWRpc2MnLCdyZXBsYWNlJywnZGV2JyxQRUVSLCdyb290JywnZnEnXSxjaGVjaz1GYWxzZSkKCgpk'
    'ZWYgY2xlYW51cCgpOgogICAgY2xlYW51cF9mdWxsKCkKICAgICMgQW4gdW5vd25lZCBuYW1lc3BhY2UvdGFibGUgbXVzdCBu'
    'ZXZlciBiZSBkZWxldGVkIGJ5IGEgZ2VuZXJpYyBjbGVhbnVwIGNhbGwuCiAgICBpZiBub3QgKFJPT1QvJ25ldHdvcmsuanNv'
    'bicpLmV4aXN0cygpOgogICAgICAgIHJldHVybgogICAgZGF0YSA9IGpzb24ubG9hZHMoKFJPT1QvJ25ldHdvcmsuanNvbicp'
    'LnJlYWRfdGV4dCgpKQogICAgY29tbWFuZChbJ25mdCcsICdkZWxldGUnLCAndGFibGUnLCAnaW5ldCcsIE5GVF0sIGNoZWNr'
    'PUZhbHNlKQogICAgZm9yIGFkZHJlc3MgaW4gKCpFTkRQT0lOVFMsICpMRUdBQ1lfRU5EUE9JTlRTKToKICAgICAgICBjb21t'
    'YW5kKFsnaXAnLCAncnVsZScsICdkZWwnLCAncHJpb3JpdHknLCBzdHIoUFJJT1JJVFkpLCAnZnJvbScsIENMSUVOVCsnLzMy'
    'JywKICAgICAgICAgICAgICAgICAndG8nLCBhZGRyZXNzKycvMzInLCAnbG9va3VwJywgc3RyKFRBQkxFKV0sIGNoZWNrPUZh'
    'bHNlKQogICAgZm9yIGFkZHJlc3MgaW4gZGF0YS5nZXQoJ21lYXN1cmVtZW50X2lwcycsIFtdKToKICAgICAgICBpZiBpcGFk'
    'ZHJlc3MuaXBfYWRkcmVzcyhhZGRyZXNzKS5pc19nbG9iYWw6CiAgICAgICAgICAgIGNvbW1hbmQoWydpcCcsICdydWxlJywg'
    'J2RlbCcsICdwcmlvcml0eScsICcxMTEnLCAnZnJvbScsIENMSUVOVCsnLzMyJywgJ3RvJywgYWRkcmVzcysnLzMyJywgJ2xv'
    'b2t1cCcsIHN0cihUQUJMRSldLCBjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsICdyb3V0ZScsICdmbHVzaCcsICd0'
    'YWJsZScsIHN0cihUQUJMRSldLCBjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsICduZXRucycsICdkZWwnLCBOU10s'
    'IGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChbJ2lwJywgJ2xpbmsnLCAnZGVsJywgSE9TVF0sIGNoZWNrPUZhbHNlKQogICAg'
    'aWYgJ3VwbGlua19mb3J3YXJkJyBpbiBkYXRhOgogICAgICAgIHBhdGggPSBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvY29u'
    'ZicpL2RhdGFbJ2ludGVyZmFjZSddLydmb3J3YXJkaW5nJwogICAgICAgIGlmIHBhdGguZXhpc3RzKCk6CiAgICAgICAgICAg'
    'IHBhdGgud3JpdGVfdGV4dChkYXRhWyd1cGxpbmtfZm9yd2FyZCddKydcbicpCiAgICBlbGlmIGRhdGEuZ2V0KCdmb3J3YXJk'
    'JykgPT0gJzAnIGFuZCBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvaXBfZm9yd2FyZCcpLnJlYWRfdGV4dCgpLnN0cmlwKCkg'
    'PT0gJzEnOgogICAgICAgIFBhdGgoJy9wcm9jL3N5cy9uZXQvaXB2NC9pcF9mb3J3YXJkJykud3JpdGVfdGV4dCgnMFxuJykK'
    'ICAgIChQYXRoKCcvZXRjL25ldG5zJykvTlMvJ3Jlc29sdi5jb25mJykudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKICAgIChQ'
    'YXRoKCcvZXRjL25ldG5zJykvTlMvJ25zc3dpdGNoLmNvbmYnKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQogICAgd2l0aCBj'
    'b250ZXh0bGliLnN1cHByZXNzKE9TRXJyb3IpOgogICAgICAgIChQYXRoKCcvZXRjL25ldG5zJykvTlMpLnJtZGlyKCkKICAg'
    'IChST09ULyduZXR3b3JrLmpzb24nKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQoKCgoKZGVmIHRsc19yZXF1ZXN0KGFkZHJl'
    'c3MsIHBhdGgsIGJvZHk9Tm9uZSwgY2xpZW50PUZhbHNlLCB0aW1lb3V0PTgsIGlkZW50aXR5PVNFUlZFUik6CiAgICBjb250'
    'ZXh0ID0gc3NsLmNyZWF0ZV9kZWZhdWx0X2NvbnRleHQoY2FkYXRhPVBJTk5FRF9DQSkKICAgIGlmIGNsaWVudDoKICAgICAg'
    'ICBjb250ZXh0LmxvYWRfY2VydF9jaGFpbihzdHIoUk9PVC8nY2xpZW50LnBlbScpLCBzdHIoUk9PVC8nY2xpZW50LWtleS5w'
    'ZW0nKSkKICAgIHNvY2sgPSBzb2NrZXQuY3JlYXRlX2Nvbm5lY3Rpb24oKGFkZHJlc3MsIDg0NDMpLCB0aW1lb3V0PXRpbWVv'
    'dXQpCiAgICB0cnk6CiAgICAgICAgdGxzID0gY29udGV4dC53cmFwX3NvY2tldChzb2NrLCBzZXJ2ZXJfaG9zdG5hbWU9aWRl'
    'bnRpdHkpCiAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICBzb2NrLmNsb3NlKCkKICAgICAgICByYWlzZQogICAg'
    'Y29ubmVjdGlvbiA9IGh0dHAuY2xpZW50LkhUVFBDb25uZWN0aW9uKGFkZHJlc3MsIDg0NDMsIHRpbWVvdXQ9dGltZW91dCkK'
    'ICAgIGNvbm5lY3Rpb24uc29jayA9IHRscwogICAgZW5jb2RlZCA9IGpzb24uZHVtcHMoYm9keSwgc2VwYXJhdG9ycz0oJywn'
    'LCAnOicpKS5lbmNvZGUoKSBpZiBib2R5IGlzIG5vdCBOb25lIGVsc2UgTm9uZQogICAgdHJ5OgogICAgICAgIGNvbm5lY3Rp'
    'b24ucmVxdWVzdCgnUE9TVCcgaWYgYm9keSBpcyBub3QgTm9uZSBlbHNlICdHRVQnLCBwYXRoLCBib2R5PWVuY29kZWQsCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIGhlYWRlcnM9eydDb250ZW50LVR5cGUnOiAnYXBwbGljYXRpb24vanNvbicsICdD'
    'b25uZWN0aW9uJzogJ2Nsb3NlJ30pCiAgICAgICAgcmVzcG9uc2UgPSBjb25uZWN0aW9uLmdldHJlc3BvbnNlKCkKICAgICAg'
    'ICByYXcgPSByZXNwb25zZS5yZWFkKDIwMDAxKQogICAgICAgIGlmIDUwMCA8PSByZXNwb25zZS5zdGF0dXMgPCA2MDA6CiAg'
    'ICAgICAgICAgIHJhaXNlIGh0dHAuY2xpZW50LkhUVFBFeGNlcHRpb24oZidodHRwX3tyZXNwb25zZS5zdGF0dXN9JykKICAg'
    'ICAgICBpZiByZXNwb25zZS5zdGF0dXMgIT0gMjAwIG9yIGxlbihyYXcpID4gMjAwMDA6CiAgICAgICAgICAgIHJhaXNlIFJ1'
    'bnRpbWVFcnJvcigncmVxdWVzdF9yZWplY3RlZCcpCiAgICAgICAgcmV0dXJuIGpzb24ubG9hZHMocmF3KQogICAgZmluYWxs'
    'eToKICAgICAgICBjb25uZWN0aW9uLmNsb3NlKCkKCgpQT1JUQUxfSE9TVCA9ICdjb25uZWN0LnZlbGlraWlldmdlbml1cy5j'
    'b20nCgoKZGVmIF9wb3J0YWxfYmlsbGluZ19yZXF1ZXN0KHBheWxvYWQsIHRpbWVvdXQ9NSk6CiAgICBjb250ZXh0ID0gc3Ns'
    'LmNyZWF0ZV9kZWZhdWx0X2NvbnRleHQoKQogICAgc2Vzc2lvbl9jb25uID0gaHR0cC5jbGllbnQuSFRUUFNDb25uZWN0aW9u'
    'KFBPUlRBTF9IT1NULCA0NDMsIHRpbWVvdXQ9dGltZW91dCwgY29udGV4dD1jb250ZXh0KQogICAgdHJ5OgogICAgICAgIHNl'
    'c3Npb25fY29ubi5yZXF1ZXN0KCdHRVQnLCAnL2FwaS9zZXNzaW9uJywgaGVhZGVycz17J0FjY2VwdCc6ICdhcHBsaWNhdGlv'
    'bi9qc29uJywgJ0Nvbm5lY3Rpb24nOiAnY2xvc2UnfSkKICAgICAgICBzZXNzaW9uX3Jlc3AgPSBzZXNzaW9uX2Nvbm4uZ2V0'
    'cmVzcG9uc2UoKQogICAgICAgIHNlc3Npb25fcmF3ID0gc2Vzc2lvbl9yZXNwLnJlYWQoMjAwMDEpCiAgICAgICAgaWYgc2Vz'
    'c2lvbl9yZXNwLnN0YXR1cyAhPSAyMDAgb3IgbGVuKHNlc3Npb25fcmF3KSA+IDIwMDAwOgogICAgICAgICAgICByYWlzZSBo'
    'dHRwLmNsaWVudC5IVFRQRXhjZXB0aW9uKGYnaHR0cF97c2Vzc2lvbl9yZXNwLnN0YXR1c30nKQogICAgICAgIHNpZCA9ICcn'
    'CiAgICAgICAgZm9yIGhlYWRlciBpbiBzZXNzaW9uX3Jlc3AuaGVhZGVycy5nZXRfYWxsKCdTZXQtQ29va2llJykgb3IgKCk6'
    'CiAgICAgICAgICAgIHBhaXIgPSBoZWFkZXIuc3BsaXQoJzsnLCAxKVswXS5zdHJpcCgpCiAgICAgICAgICAgIG5hbWUsIHNl'
    'cCwgdmFsdWUgPSBwYWlyLnBhcnRpdGlvbignPScpCiAgICAgICAgICAgIGlmIHNlcCBhbmQgbmFtZS5zdHJpcCgpID09ICdf'
    'X0hvc3QtZXZnX2Nvbm5lY3QnOgogICAgICAgICAgICAgICAgc2lkID0gdmFsdWUuc3RyaXAoKS5zdHJpcCgnIicpCiAgICAg'
    'ICAgICAgICAgICBicmVhawogICAgICAgIHNlc3Npb25fZGF0YSA9IGpzb24ubG9hZHMoc2Vzc2lvbl9yYXcpCiAgICAgICAg'
    'Y3NyZiA9IHNlc3Npb25fZGF0YS5nZXQoJ2NzcmYnKSBpZiBpc2luc3RhbmNlKHNlc3Npb25fZGF0YSwgZGljdCkgZWxzZSBO'
    'b25lCiAgICAgICAgaWYgbm90IHNpZCBvciBub3QgaXNpbnN0YW5jZShjc3JmLCBzdHIpIG9yIG5vdCBjc3JmOgogICAgICAg'
    'ICAgICByYWlzZSBWYWx1ZUVycm9yKCdpbnZhbGlkX3BvcnRhbF9zZXNzaW9uJykKICAgIGZpbmFsbHk6CiAgICAgICAgc2Vz'
    'c2lvbl9jb25uLmNsb3NlKCkKCiAgICBib2R5ID0ganNvbi5kdW1wcyhwYXlsb2FkLCBzZXBhcmF0b3JzPSgnLCcsICc6Jykp'
    'LmVuY29kZSgpCiAgICBiaWxsaW5nX2Nvbm4gPSBodHRwLmNsaWVudC5IVFRQU0Nvbm5lY3Rpb24oUE9SVEFMX0hPU1QsIDQ0'
    'MywgdGltZW91dD10aW1lb3V0LCBjb250ZXh0PWNvbnRleHQpCiAgICB0cnk6CiAgICAgICAgYmlsbGluZ19jb25uLnJlcXVl'
    'c3QoCiAgICAgICAgICAgICdQT1NUJywKICAgICAgICAgICAgJy9hcGkvYmlsbGluZycsCiAgICAgICAgICAgIGJvZHk9Ym9k'
    'eSwKICAgICAgICAgICAgaGVhZGVycz17CiAgICAgICAgICAgICAgICAnQ29udGVudC1UeXBlJzogJ2FwcGxpY2F0aW9uL2pz'
    'b24nLAogICAgICAgICAgICAgICAgJ0Nvb2tpZSc6IGYnX19Ib3N0LWV2Z19jb25uZWN0PXtzaWR9JywKICAgICAgICAgICAg'
    'ICAgICdYLUNTUkYtVG9rZW4nOiBjc3JmLAogICAgICAgICAgICAgICAgJ0Nvbm5lY3Rpb24nOiAnY2xvc2UnLAogICAgICAg'
    'ICAgICB9LAogICAgICAgICkKICAgICAgICBiaWxsaW5nX3Jlc3AgPSBiaWxsaW5nX2Nvbm4uZ2V0cmVzcG9uc2UoKQogICAg'
    'ICAgIGJpbGxpbmdfcmF3ID0gYmlsbGluZ19yZXNwLnJlYWQoMjAwMDEpCiAgICAgICAgaWYgYmlsbGluZ19yZXNwLnN0YXR1'
    'cyBpbiAoNDAxLCA0MDMpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ3JlcXVlc3RfcmVqZWN0ZWQnKQogICAg'
    'ICAgIGlmIGJpbGxpbmdfcmVzcC5zdGF0dXMgIT0gMjAwIG9yIGxlbihiaWxsaW5nX3JhdykgPiAyMDAwMDoKICAgICAgICAg'
    'ICAgcmFpc2UgaHR0cC5jbGllbnQuSFRUUEV4Y2VwdGlvbihmJ2h0dHBfe2JpbGxpbmdfcmVzcC5zdGF0dXN9JykKICAgICAg'
    'ICBkYXRhID0ganNvbi5sb2FkcyhiaWxsaW5nX3JhdykKICAgICAgICBpZiBub3QgaXNpbnN0YW5jZShkYXRhLCBkaWN0KToK'
    'ICAgICAgICAgICAgcmFpc2UgVmFsdWVFcnJvcignaW52YWxpZF9wb3J0YWxfcmVzcG9uc2UnKQogICAgICAgIHJldHVybiBk'
    'YXRhCiAgICBmaW5hbGx5OgogICAgICAgIGJpbGxpbmdfY29ubi5jbG9zZSgpCgoKZGVmIGVucm9sbCgpOgogICAgdG9rZW4g'
    'PSAoUk9PVC8ndG9rZW4nKS5yZWFkX3RleHQoKS5zdHJpcCgpCiAgICBpZiBub3QgcmUuZnVsbG1hdGNoKFRPS0VOX1BBVFRF'
    'Uk4sIHRva2VuKToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2ludmFsaWRfdG9rZW4nKQogICAgdHJ5OgogICAgICAg'
    'IGNhY2hlZCA9IGpzb24ubG9hZHMoKFJPT1QvJ3Byb2ZpbGUuanNvbicpLnJlYWRfdGV4dCgpKQogICAgICAgIGlmIChjYWNo'
    'ZWQuZ2V0KCdjYScpID09IFBJTk5FRF9DQSBhbmQgY2FjaGVkLmdldCgnc2VydmVyJykgPT0gU0VSVkVSIGFuZAogICAgICAg'
    'ICAgICByZS5mdWxsbWF0Y2gocidkZXZpY2UtW2EtZjAtOV17MjR9JywgY2FjaGVkLmdldCgnaWRlbnRpdHknLCAnJykpIGFu'
    'ZAogICAgICAgICAgICBjYWNoZWQuZ2V0KCdlbmRwb2ludCcpIGluIEVORFBPSU5UUyBhbmQgY2FjaGVkLmdldCgncGh5c2lj'
    'YWxfbmV0d29yaycpIGFuZAogICAgICAgICAgICBjb21tYW5kKFsnb3BlbnNzbCcsICd4NTA5JywgJy1pbicsIFJPT1QvJ2Ns'
    'aWVudC5wZW0nLCAnLWNoZWNrZW5kJywgc3RyKDcqODY0MDApLCAnLW5vb3V0J10sIGNoZWNrPUZhbHNlKS5yZXR1cm5jb2Rl'
    'ID09IDApOgogICAgICAgICAgICBjb250ZXh0ID0gc3NsLlNTTENvbnRleHQoc3NsLlBST1RPQ09MX1RMU19DTElFTlQpCiAg'
    'ICAgICAgICAgIGNvbnRleHQubG9hZF9jZXJ0X2NoYWluKHN0cihST09ULydjbGllbnQucGVtJyksIHN0cihST09ULydjbGll'
    'bnQta2V5LnBlbScpKQogICAgICAgICAgICByb3V0ZSA9IHBoeXNpY2FsX3JvdXRlKCkKICAgICAgICAgICAgY3VycmVudCA9'
    'IGhhc2hsaWIuc2hhMjU2KGpzb24uZHVtcHMoe2tleTogcm91dGUuZ2V0KGtleSkgZm9yIGtleSBpbiAoJ2RldicsICdnYXRl'
    'd2F5JywgJ3ByZWZzcmMnKX0sIHNvcnRfa2V5cz1UcnVlKS5lbmNvZGUoKSkuaGV4ZGlnZXN0KCkKICAgICAgICAgICAgYWRk'
    'cmVzcyA9IGNhY2hlZFsnZW5kcG9pbnQnXSBpZiBjYWNoZWQuZ2V0KCdwaHlzaWNhbF9uZXR3b3JrJykgPT0gY3VycmVudCBl'
    'bHNlIFNFUlZFUgogICAgICAgICAgICByZXR1cm4gY2FjaGVkWydpZGVudGl0eSddLCBhZGRyZXNzCiAgICBleGNlcHQgKE9T'
    'RXJyb3IsIFZhbHVlRXJyb3IsIHNzbC5TU0xFcnJvcik6CiAgICAgICAgcGFzcwogICAgc3RhZ2UoJ3Rva2VuJywgJ9Cf0L7Q'
    'u9GD0YfQsNGOINGB0LXRgNGC0LjRhNC40LrQsNGCINC00LvRjyDRjdGC0L7Qs9C+INGD0YHRgtGA0L7QudGB0YLQstCwLics'
    'IDI1KQogICAgaWYgbm90IChST09ULydjbGllbnQta2V5LnBlbScpLmV4aXN0cygpOgogICAgICAgIGNvbW1hbmQoWydvcGVu'
    'c3NsJywgJ2dlbnBrZXknLCAnLWFsZ29yaXRobScsICdSU0EnLCAnLXBrZXlvcHQnLCAncnNhX2tleWdlbl9iaXRzOjMwNzIn'
    'LAogICAgICAgICAgICAgICAgICctb3V0JywgUk9PVC8nY2xpZW50LWtleS5wZW0nXSwgdGltZW91dD0zMCkKICAgICAgICAo'
    'Uk9PVC8nY2xpZW50LWtleS5wZW0nKS5jaG1vZCgwbzYwMCkKICAgIGlmIG5vdCAoUk9PVC8nZGV2aWNlJykuZXhpc3RzKCk6'
    'CiAgICAgICAgd3JpdGUoUk9PVC8nZGV2aWNlJywgc2VjcmV0cy50b2tlbl9oZXgoMTYpKQogICAgY29tbWFuZChbJ29wZW5z'
    'c2wnLCAncmVxJywgJy1uZXcnLCAnLWtleScsIFJPT1QvJ2NsaWVudC1rZXkucGVtJywgJy1zdWJqJywgJy9DTj1ldmdlbml1'
    'bS1kZXZpY2UnLAogICAgICAgICAgICAgJy1vdXQnLCBST09ULydyZXF1ZXN0LnBlbSddKQogICAgcGF5bG9hZCA9IHsndG9r'
    'ZW4nOiB0b2tlbiwgJ2RldmljZSc6IChST09ULydkZXZpY2UnKS5yZWFkX3RleHQoKS5zdHJpcCgpLCAnY3NyJzogKFJPT1Qv'
    'J3JlcXVlc3QucGVtJykucmVhZF90ZXh0KCl9CiAgICBsYXN0ID0gTm9uZQogICAgZm9yIGFkZHJlc3MgaW4gKFNFUlZFUiwp'
    'OgogICAgICAgIHRyeToKICAgICAgICAgICAgd2l0aCBuYW1lc3BhY2UoKToKICAgICAgICAgICAgICAgIHJlcGx5ID0gdGxz'
    'X3JlcXVlc3QoYWRkcmVzcywgJy9lbnJvbGwnLCBwYXlsb2FkLCB0aW1lb3V0PTYpCiAgICAgICAgICAgIHByb2ZpbGUgPSBy'
    'ZXBseS5nZXQoJ3Byb2ZpbGUnLCB7fSkKICAgICAgICAgICAgaWYgcmVwbHkuZ2V0KCdvaycpIGlzIG5vdCBUcnVlIG9yIHBy'
    'b2ZpbGUuZ2V0KCdjYScpICE9IFBJTk5FRF9DQSBvciBwcm9maWxlLmdldCgnc2VydmVyJykgIT0gU0VSVkVSOgogICAgICAg'
    'ICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnZhbGlkX3Byb2ZpbGUnKQogICAgICAgICAgICBpZiBub3QgcmUuZnVs'
    'bG1hdGNoKHInZGV2aWNlLVthLWYwLTldezI0fScsIHByb2ZpbGUuZ2V0KCdpZGVudGl0eScsICcnKSk6CiAgICAgICAgICAg'
    'ICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2ludmFsaWRfaWRlbnRpdHknKQogICAgICAgICAgICB3cml0ZShST09ULydjbGll'
    'bnQucGVtJywgcHJvZmlsZVsnY2VydGlmaWNhdGUnXSkKICAgICAgICAgICAgd3JpdGUoUk9PVC8nY2EucGVtJywgUElOTkVE'
    'X0NBKQogICAgICAgICAgICB3cml0ZShST09ULyd4NTA5Jy8nY2xpZW50LnBlbScsIHByb2ZpbGVbJ2NlcnRpZmljYXRlJ10p'
    'CiAgICAgICAgICAgIHdyaXRlKFJPT1QvJ3g1MDljYScvJ2NhLnBlbScsIFBJTk5FRF9DQSkKICAgICAgICAgICAgd3JpdGUo'
    'Uk9PVC8ncHJpdmF0ZScvJ2NsaWVudC1rZXkucGVtJywgKFJPT1QvJ2NsaWVudC1rZXkucGVtJykucmVhZF90ZXh0KCkpCiAg'
    'ICAgICAgICAgIGNvbW1hbmQoWydvcGVuc3NsJywgJ3ZlcmlmeScsICctcHVycG9zZScsICdzc2xjbGllbnQnLCAnLUNBZmls'
    'ZScsIFJPT1QvJ2NhLnBlbScsIFJPT1QvJ2NsaWVudC5wZW0nXSkKICAgICAgICAgICAgY3R4ID0gc3NsLlNTTENvbnRleHQo'
    'c3NsLlBST1RPQ09MX1RMU19DTElFTlQpCiAgICAgICAgICAgIGN0eC5sb2FkX2NlcnRfY2hhaW4oc3RyKFJPT1QvJ2NsaWVu'
    'dC5wZW0nKSwgc3RyKFJPT1QvJ2NsaWVudC1rZXkucGVtJykpCiAgICAgICAgICAgIGJpbGxpbmdfZGF0YSA9IHJlcGx5Lmdl'
    'dCgnYmlsbGluZycpIGlmIGlzaW5zdGFuY2UocmVwbHkuZ2V0KCdiaWxsaW5nJyksIGRpY3QpIGVsc2UgcHJvZmlsZS5nZXQo'
    'J2JpbGxpbmcnKQogICAgICAgICAgICBpZiBpc2luc3RhbmNlKGJpbGxpbmdfZGF0YSwgZGljdCk6CiAgICAgICAgICAgICAg'
    'ICB3aXRoIGNvbnRleHRsaWIuc3VwcHJlc3MoT1NFcnJvciwgVmFsdWVFcnJvciwgVHlwZUVycm9yKToKICAgICAgICAgICAg'
    'ICAgICAgICBfY2FjaGVfYmlsbGluZyhiaWxsaW5nX2RhdGEpCiAgICAgICAgICAgIHJvdXRlID0gcGh5c2ljYWxfcm91dGUo'
    'KQogICAgICAgICAgICBmaW5nZXJwcmludCA9IGhhc2hsaWIuc2hhMjU2KGpzb24uZHVtcHMoe2tleTogcm91dGUuZ2V0KGtl'
    'eSkgZm9yIGtleSBpbiAoJ2RldicsICdnYXRld2F5JywgJ3ByZWZzcmMnKX0sIHNvcnRfa2V5cz1UcnVlKS5lbmNvZGUoKSku'
    'aGV4ZGlnZXN0KCkKICAgICAgICAgICAgd3JpdGUoUk9PVC8ncHJvZmlsZS5qc29uJywganNvbi5kdW1wcyh7Kipwcm9maWxl'
    'LCAnZW5kcG9pbnQnOiBhZGRyZXNzLCAncGh5c2ljYWxfbmV0d29yayc6IGZpbmdlcnByaW50fSkpCiAgICAgICAgICAgIHJl'
    'dHVybiBwcm9maWxlWydpZGVudGl0eSddLCBhZGRyZXNzCiAgICAgICAgZXhjZXB0IChPU0Vycm9yLCBzc2wuU1NMRXJyb3Is'
    'IFJ1bnRpbWVFcnJvciwgaHR0cC5jbGllbnQuSFRUUEV4Y2VwdGlvbikgYXMgZXhjOgogICAgICAgICAgICBsYXN0ID0gZXhj'
    'CiAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Vucm9sbG1lbnRfdW5hdmFpbGFibGUnKSBmcm9tIGxhc3QKCgpkZWYgZGFlbW9u'
    'X2NvbmZpZ3MoaWRlbnRpdHksIGFkZHJlc3MpOgogICAgUlVOVElNRS5ta2Rpcihtb2RlPTBvNzAwLCBwYXJlbnRzPVRydWUs'
    'IGV4aXN0X29rPVRydWUpCiAgICBpbmNsdWRlcyA9ICdcbicuam9pbignaW5jbHVkZSAnK3N0cihwKSBmb3IgcGF0dGVybiBp'
    'biAoJy9ldGMvc3Ryb25nc3dhbi5kL2NoYXJvbi8qLmNvbmYnLCAnL2V0Yy9zdHJvbmdzd2FuL3N0cm9uZ3N3YW4uZC9jaGFy'
    'b24vKi5jb25mJykKICAgICAgICAgICAgICAgICAgICAgICAgIGZvciBwIGluIFBhdGgoJy8nKS5nbG9iKHBhdHRlcm4ubHN0'
    'cmlwKCcvJykpKQogICAgd3JpdGUoUk9PVC8nc3Ryb25nc3dhbi5jb25mJywgZicnJ2NoYXJvbiB7ewogbG9hZF9tb2R1bGFy'
    'ID0geWVzCiBpbnN0YWxsX3JvdXRlcyA9IHllcwogcm91dGluZ190YWJsZSA9IDUxODIyCiByb3V0aW5nX3RhYmxlX3ByaW8g'
    'PSAxMDAKIHBsdWdpbnMge3sKe2luY2x1ZGVzfQogIHZpY2kge3sgc29ja2V0ID0gdW5peDovL3tSVU5USU1FfS9jaGFyb24u'
    'dmljaSB9fQogIHJlc29sdmUge3sgbG9hZCA9IG5vIH19CiAga2VybmVsLWxpYmlwc2VjIHt7IGxvYWQgPSBubyB9fQogfX0K'
    'fX0KY2hhcm9uLXN5c3RlbWQge3sgam91cm5hbCB7eyBkZWZhdWx0ID0gMDsgaWtlID0gMSB9fSB9fQonJycpCiAgICBlc3Bf'
    'cHJvcG9zYWxzID0gJ2FlczI1NmdjbTE2LGNoYWNoYTIwcG9seTEzMDUnIGlmIHBsYXRmb3JtLm1hY2hpbmUoKS5sb3dlcigp'
    'IGluICgneDg2XzY0JywgJ2FtZDY0JykgZWxzZSAnY2hhY2hhMjBwb2x5MTMwNScKICAgICMgQWJzb2x1dGUgY3JlZGVudGlh'
    'bHMgYXJlIGxvY2FsIHRvIHRoaXMgZGV2aWNlLCBub3Qgc2hhcmVkIGJ5IHRoZSBhY2NvdW50IHRva2VuLgogICAgd3JpdGUo'
    'Uk9PVC8nY29ubmVjdGlvbi5jb25mJywgZicnJ2Nvbm5lY3Rpb25zIHt7CiB7TEFZT1VULmlrZX0ge3sKICB2ZXJzaW9uID0g'
    'MgogIHJlbW90ZV9hZGRycyA9IHthZGRyZXNzfQogIHJlbW90ZV9wb3J0ID0ge0FDVElWRVsncG9ydCddfQogIGxvY2FsX3Bv'
    'cnQgPSA0NTAwCiAgdmlwcyA9IDAuMC4wLjAKICBwcm9wb3NhbHMgPSBhZXMyNTZnY20xNi1wcmZzaGEzODQtZWNwMzg0CiAg'
    'ZW5jYXAgPSB5ZXMKICBmcmFnbWVudGF0aW9uID0geWVzCiAgbW9iaWtlID0geWVzCiAgZHBkX2RlbGF5ID0gMTVzCiAgbG9j'
    'YWwge3sgYXV0aCA9IGVhcC10bHM7IGlkID0ge2lkZW50aXR5fTsgZWFwX2lkID0ge2lkZW50aXR5fTsgY2VydHMgPSB7Uk9P'
    'VH0vY2xpZW50LnBlbSB9fQogIHJlbW90ZSB7eyBhdXRoID0gcHVia2V5OyBpZCA9IHtBQ1RJVkVbJ2lkZW50aXR5J119OyBj'
    'YWNlcnRzID0ge1JPT1R9L2NhLnBlbSB9fQogIGNoaWxkcmVuIHt7CiAgIHtMQVlPVVQuaWtlfS1uZXQge3sKICAgIGxvY2Fs'
    'X3RzID0gZHluYW1pYwogICAgcmVtb3RlX3RzID0gMC4wLjAuMC8wCiAgICByZXFpZCA9IHtSRVFJRH0KICAgIGVzcF9wcm9w'
    'b3NhbHMgPSB7ZXNwX3Byb3Bvc2Fsc30KICAgIHJlcGxheV93aW5kb3cgPSAxMDI0CiAgICBkcGRfYWN0aW9uID0gY2xlYXIK'
    'ICAgIHN0YXJ0X2FjdGlvbiA9IG5vbmUKICAgfX0KICB9fQogfX0KfX0Kc2VjcmV0cyB7eyBwcml2YXRlLWNsaWVudCB7eyBm'
    'aWxlID0ge1JPT1R9L2NsaWVudC1rZXkucGVtIH19IH19CicnJykKICAgICMgU3Ryb25nU3dhbiBjb25maWcgdXNlcyBuZXds'
    'aW5lcywgbm90IHNlbWljb2xvbiBzZXBhcmF0b3JzIChub3JtYWxpemUgY29tcGFjdCBibG9ja3MpLgogICAgZm9yIG5hbWUg'
    'aW4gKCdzdHJvbmdzd2FuLmNvbmYnLCAnY29ubmVjdGlvbi5jb25mJyk6CiAgICAgICAgcGF0aCA9IFJPT1QvbmFtZQogICAg'
    'ICAgIHBhdGgud3JpdGVfdGV4dChwYXRoLnJlYWRfdGV4dCgpLnJlcGxhY2UoJzsgJywgJ1xuJykucmVwbGFjZSgneyAnLCAn'
    'e1xuJykucmVwbGFjZSgnIH0nLCAnXG59JykpCiAgICBydWxlcyA9IGYnJyd0YWJsZSBpbmV0IHtOQU1FU1BBQ0VfR1VBUkR9'
    'IHt7CiBjaGFpbiBvdXRwdXQge3sKICB0eXBlIGZpbHRlciBob29rIG91dHB1dCBwcmlvcml0eSAtMTA7IHBvbGljeSBkcm9w'
    'OwogIG9pZm5hbWUgImxvIiBhY2NlcHQKICBpcCBkYWRkciAxMjcuMC4wLjEgdWRwIGRwb3J0IDI0NTczIGFjY2VwdAogIG9p'
    'Zm5hbWUgIntGVUxMX1BFRVJ9IiBpcCBkYWRkciAxNzIuMjkuMjQ3LjEgbWV0YSBsNHByb3RvIHt7IHRjcCwgdWRwIH19IHRo'
    'IHNwb3J0IDUzIGFjY2VwdAogIGlwIGRhZGRyIHthZGRyZXNzfSB1ZHAgZHBvcnQge0FDVElWRVsncG9ydCddfSBhY2NlcHQK'
    'ICBpcCBkYWRkciAzOC4xODAuMTY0LjY3IHRjcCBkcG9ydCB7eyAyNDU3MSwgMjQ1NzgsIDI0NTgyIH19IGFjY2VwdAogIGlw'
    'IGRhZGRyIDE5NS4yMDkuMjExLjE2MyB0Y3AgZHBvcnQge3sgMjQ1NzksIDI0NTgzIH19IGFjY2VwdAogIG1ldGEgc2t1aWQg'
    'MCBpcCBkYWRkciB7eyB7JywgJy5qb2luKGRpY3QuZnJvbWtleXMoKFNFUlZFUiwgYWRkcmVzcykpKX0gfX0gdGNwIGRwb3J0'
    'IDg0NDMgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgaXBzZWMgb3V0IHJlcWlkIHtSRVFJRH0gYWNjZXB0CiB9fQogY2hh'
    'aW4gZm9yd2FyZCB7eyB0eXBlIGZpbHRlciBob29rIGZvcndhcmQgcHJpb3JpdHkgLTEwOyBwb2xpY3kgZHJvcDsgfX0KfX0n'
    'JycKICAgIGluc2lkZShbJ25mdCcsICctYycsICctZicsICctJ10sIGRhdGE9cnVsZXMpCiAgICBpbnNpZGUoWyduZnQnLCAn'
    'LWYnLCAnLSddLCBkYXRhPXJ1bGVzKQoKCmRlZiBzd2FuX2NvbW1hbmQoKmFyZ3MpOgogICAgcmV0dXJuIFsnaXAnLCAnbmV0'
    'bnMnLCAnZXhlYycsIE5TLCAnc3dhbmN0bCcsICphcmdzLCAnLS11cmknLCAndW5peDovLycgKyBzdHIoUlVOVElNRSAvICdj'
    'aGFyb24udmljaScpXQoKCmRlZiBzd2FuKCphcmdzLCB0aW1lb3V0PTE1LCBjaGVjaz1UcnVlKToKICAgIHJldHVybiBjb21t'
    'YW5kKHN3YW5fY29tbWFuZCgqYXJncyksIHRpbWVvdXQ9dGltZW91dCwgY2hlY2s9Y2hlY2spCgoKZGVmIGluaXRpYXRlX2lr'
    'ZSh0aW1lb3V0PTM1KToKICAgICMgS2lsbE1vZGU9bWl4ZWQgZGVsaXZlcnMgU0lHVEVSTSB0byB0aGlzIHdvcmtlciBmaXJz'
    'dC4gRG8gbm90IHNwZW5kIHRoZQogICAgIyBlbnRpcmUgaGFuZHNoYWtlIGRlYWRsaW5lIGluIHN3YW5jdGwgYWZ0ZXIgdGhl'
    'IHdvcmtlciBoYXMgYmVlbiBzdG9wcGVkLgogICAgaWYgU1RPUDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2NhbmNl'
    'bGxlZCcpCiAgICBhcmdzID0gc3dhbl9jb21tYW5kKCctLWluaXRpYXRlJywgJy0tY2hpbGQnLCBMQVlPVVQuaWtlICsgJy1u'
    'ZXQnKQogICAgZGVhZGxpbmUgPSB0aW1lLm1vbm90b25pYygpICsgdGltZW91dAogICAgcmVxdWVzdCA9IHN1YnByb2Nlc3Mu'
    'UG9wZW4oYXJncywgc3RkaW49c3VicHJvY2Vzcy5ERVZOVUxMLCBzdGRvdXQ9c3VicHJvY2Vzcy5ERVZOVUxMLCBzdGRlcnI9'
    'c3VicHJvY2Vzcy5ERVZOVUxMKQogICAgdHJ5OgogICAgICAgIHdoaWxlIG5vdCBTVE9QOgogICAgICAgICAgICByZW1haW5p'
    'bmcgPSBkZWFkbGluZSAtIHRpbWUubW9ub3RvbmljKCkKICAgICAgICAgICAgaWYgcmVtYWluaW5nIDw9IDA6CiAgICAgICAg'
    'ICAgICAgICByYWlzZSBzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKGFyZ3MsIHRpbWVvdXQpCiAgICAgICAgICAgIHRyeToK'
    'ICAgICAgICAgICAgICAgIHJlc3VsdCA9IHJlcXVlc3Qud2FpdCh0aW1lb3V0PW1pbihyZW1haW5pbmcsIDAuMikpCiAgICAg'
    'ICAgICAgIGV4Y2VwdCBzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkOgogICAgICAgICAgICAgICAgY29udGludWUKICAgICAg'
    'ICAgICAgaWYgU1RPUDoKICAgICAgICAgICAgICAgIGJyZWFrCiAgICAgICAgICAgIGlmIHJlc3VsdDoKICAgICAgICAgICAg'
    'ICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignY29tbWFuZF9mYWlsZWQnKQogICAgICAgICAgICByZXR1cm4KICAgICAgICByYWlz'
    'ZSBSdW50aW1lRXJyb3IoJ2NhbmNlbGxlZCcpCiAgICBmaW5hbGx5OgogICAgICAgICMgT25seSB0aGUgc3luY2hyb25vdXMg'
    'cmVxdWVzdCBpcyBvd25lZCBoZXJlLiBzdGFydF9jYW5kaWRhdGUoKQogICAgICAgICMgb3ducyBjaGFyb24sIGFuZCB0aGUg'
    'd29ya2VyIHJldGFpbnMgdGhlIGd1YXJkIGR1cmluZyBpdHMgY2xlYW51cC4KICAgICAgICBzdG9wX3Byb2Nlc3MocmVxdWVz'
    'dCwgZ3JhY2U9MSkKCgpkZWYgaW5zdGFsbGVkKCk6CiAgICB0cnk6CiAgICAgICAgcmVzdWx0ID0gc3dhbignLS1saXN0LXNh'
    'cycsICctLXJhdycsIHRpbWVvdXQ9MywgY2hlY2s9RmFsc2UpCiAgICAgICAgcmV0dXJuIHJlc3VsdC5yZXR1cm5jb2RlID09'
    'IDAgYW5kICdzdGF0ZT1FU1RBQkxJU0hFRCcgaW4gcmVzdWx0LnN0ZG91dCBhbmQgJ3N0YXRlPUlOU1RBTExFRCcgaW4gcmVz'
    'dWx0LnN0ZG91dAogICAgZXhjZXB0IChPU0Vycm9yLCBzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKToKICAgICAgICByZXR1'
    'cm4gRmFsc2UKCgpkZWYgaGVhbHRoKCk6CiAgICB3aXRoIG5hbWVzcGFjZSgpOgogICAgICAgIHJldHVybiB0bHNfcmVxdWVz'
    'dChIRUFMVEgsICcvaGVhbHRoJywgY2xpZW50PVRydWUsIGlkZW50aXR5PUFDVElWRVsnaWRlbnRpdHknXSwgdGltZW91dD0z'
    'KS5nZXQoJ3NlcnZpY2UnKSBpbiAoJ2V2Z2VuaXVtLXZwbicsICdldmdlbml1bS1zdGFyZml2ZScpCgoKZGVmIGRvd25sb2Fk'
    'KHNpemU9MTA0ODU3Nik6CiAgICAjIEEgYm91bmRlZCBpbnRlZ3JpdHkgY2hlY2ssIG5vdCBhIGNsYWltIHRvIGhhdmUgbWVh'
    'c3VyZWQgdGhlIElTUCdzIG1heGltdW0gcmF0ZS4KICAgICMgUHJvdG9jb2wgdjEgdXNlcyB0aGlzIGZpeGVkIHNlZWQgb24g'
    'ZGVwbG95ZWQgY29sbGVjdG9ycyBhbmQgZWFybGllciBjbGllbnRzLgogICAgYmxvY2sgPSBoYXNobGliLnNoYWtlXzI1Nihi'
    'J2V2Z2VuaXVtLXN0YXJmaXZlLWludGVncml0eS12MScpLmRpZ2VzdCg2NTUzNikKICAgIGV4cGVjdGVkID0gaGFzaGxpYi5z'
    'aGEyNTYoKGJsb2NrKihzaXplLy9sZW4oYmxvY2spKzEpKVs6c2l6ZV0pLmhleGRpZ2VzdCgpCiAgICBjb250ZXh0ID0gc3Ns'
    'LmNyZWF0ZV9kZWZhdWx0X2NvbnRleHQoY2FkYXRhPVBJTk5FRF9DQSkKICAgIGNvbnRleHQubG9hZF9jZXJ0X2NoYWluKHN0'
    'cihST09ULydjbGllbnQucGVtJyksIHN0cihST09ULydjbGllbnQta2V5LnBlbScpKQogICAgd2l0aCBuYW1lc3BhY2UoKToK'
    'ICAgICAgICBzb2NrID0gc29ja2V0LmNyZWF0ZV9jb25uZWN0aW9uKChIRUFMVEgsIDg0NDMpLCB0aW1lb3V0PTEwKQogICAg'
    'ICAgIHRscyA9IGNvbnRleHQud3JhcF9zb2NrZXQoc29jaywgc2VydmVyX2hvc3RuYW1lPUFDVElWRVsnaWRlbnRpdHknXSkK'
    'ICAgICAgICBjb25uZWN0aW9uID0gaHR0cC5jbGllbnQuSFRUUENvbm5lY3Rpb24oSEVBTFRILCA4NDQzLCB0aW1lb3V0PTEw'
    'KTsgY29ubmVjdGlvbi5zb2NrID0gdGxzCiAgICAgICAgdHJ5OgogICAgICAgICAgICBzdGFydCA9IHRpbWUubW9ub3Rvbmlj'
    'KCkKICAgICAgICAgICAgY29ubmVjdGlvbi5yZXF1ZXN0KCdHRVQnLCAnL2Jsb2I/c2l6ZT0nK3N0cihzaXplKSkKICAgICAg'
    'ICAgICAgcmVzcG9uc2UgPSBjb25uZWN0aW9uLmdldHJlc3BvbnNlKCkKICAgICAgICAgICAgaWYgcmVzcG9uc2Uuc3RhdHVz'
    'ICE9IDIwMDoKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigndHJhbnNmZXJfaHR0cCcpCiAgICAgICAgICAg'
    'IGRpZ2VzdCA9IGhhc2hsaWIuc2hhMjU2KCk7IHJlY2VpdmVkID0gMAogICAgICAgICAgICB3aGlsZSByZWNlaXZlZCA8IHNp'
    'emU6CiAgICAgICAgICAgICAgICBkYXRhID0gcmVzcG9uc2UucmVhZChtaW4oNjU1MzYsIHNpemUtcmVjZWl2ZWQpKQogICAg'
    'ICAgICAgICAgICAgaWYgbm90IGRhdGE6CiAgICAgICAgICAgICAgICAgICAgYnJlYWsKICAgICAgICAgICAgICAgIGRpZ2Vz'
    'dC51cGRhdGUoZGF0YSk7IHJlY2VpdmVkICs9IGxlbihkYXRhKQogICAgICAgICAgICBlbGFwc2VkID0gdGltZS5tb25vdG9u'
    'aWMoKS1zdGFydAogICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgIGNvbm5lY3Rpb24uY2xvc2UoKQogICAgaWYgcmVjZWl2'
    'ZWQgIT0gc2l6ZSBvciBkaWdlc3QuaGV4ZGlnZXN0KCkgIT0gZXhwZWN0ZWQ6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9y'
    'KCdpbnRlZ3JpdHlfZmFpbGVkJykKICAgIHJldHVybiB7J2J5dGVzJzogcmVjZWl2ZWQsICdkb3dubG9hZF9tYnBzJzogcm91'
    'bmQocmVjZWl2ZWQqOC9lbGFwc2VkLzFlNiwgMiksCiAgICAgICAgICAgICdlbGFwc2VkX21zJzogcm91bmQoZWxhcHNlZCox'
    'MDAwKSwgJ2ludGVncml0eSc6IFRydWUsICdsaW1pdGVkX3NhbXBsZSc6IFRydWV9CgoKZGVmIF9iaWxsaW5nX2NhY2hlX3Bh'
    'dGgoKToKICAgIHJldHVybiBST09UIC8gJ2JpbGxpbmcuanNvbicKCgpkZWYgX3JlYWRfYmlsbGluZ19jYWNoZSgpOgogICAg'
    'cGF0aCA9IF9iaWxsaW5nX2NhY2hlX3BhdGgoKQogICAgaWYgcGF0aC5pc19zeW1saW5rKCkgb3Igbm90IHRva2VuX3N0YXR1'
    'cygpWydoYXNfdG9rZW4nXToKICAgICAgICByZXR1cm4ge30KICAgIHRyeToKICAgICAgICBkYXRhID0ganNvbi5sb2Fkcyhw'
    'YXRoLnJlYWRfdGV4dCgpKQogICAgZXhjZXB0IChPU0Vycm9yLCBWYWx1ZUVycm9yKToKICAgICAgICByZXR1cm4ge30KICAg'
    'IGlmIG5vdCBpc2luc3RhbmNlKGRhdGEsIGRpY3QpOgogICAgICAgIHJldHVybiB7fQogICAgaWYgJ3RhcmlmZicgaW4gZGF0'
    'YSBvciAndnBuX2FsbG93ZWQnIGluIGRhdGE6CiAgICAgICAgY2xlYW4gPSB7azogdiBmb3IgaywgdiBpbiBkYXRhLml0ZW1z'
    'KCkgaWYgayBub3QgaW4gKCd0b2tlbicsICdhdmFpbGFibGUnLCAnY2FjaGVkJyl9CiAgICAgICAgc3luY19lcnJvciA9IHN0'
    'cihkYXRhLmdldCgnc3luY19lcnJvcicpIG9yICcnKQogICAgICAgIHN0YWxlID0gYm9vbChkYXRhLmdldCgnc3RhbGUnKSBv'
    'ciBzeW5jX2Vycm9yKQogICAgICAgIHJldHVybiB7KipjbGVhbiwgJ2F2YWlsYWJsZSc6IFRydWUsICdjYWNoZWQnOiBUcnVl'
    'LCAnc3RhbGUnOiBzdGFsZSwgJ3N5bmNfZXJyb3InOiBzeW5jX2Vycm9yfQogICAgc3luY19lcnJvciA9IGRhdGEuZ2V0KCdz'
    'eW5jX2Vycm9yJykKICAgIGlmIGlzaW5zdGFuY2Uoc3luY19lcnJvciwgc3RyKSBhbmQgc3luY19lcnJvcjoKICAgICAgICBy'
    'ZXR1cm4geydhdmFpbGFibGUnOiBGYWxzZSwgJ2NhY2hlZCc6IEZhbHNlLCAnc3RhbGUnOiBUcnVlLCAnc3luY19lcnJvcic6'
    'IHN5bmNfZXJyb3J9CiAgICByZXR1cm4ge30KCgpkZWYgX2NhY2hlX2JpbGxpbmcoYmlsbGluZyk6CiAgICBpZiBub3QgaXNp'
    'bnN0YW5jZShiaWxsaW5nLCBkaWN0KSBvciAoJ3RhcmlmZicgbm90IGluIGJpbGxpbmcgYW5kICd2cG5fYWxsb3dlZCcgbm90'
    'IGluIGJpbGxpbmcpOgogICAgICAgIHJldHVybiBOb25lCiAgICByZWNvcmQgPSB7azogdiBmb3IgaywgdiBpbiBiaWxsaW5n'
    'Lml0ZW1zKCkgaWYgayBub3QgaW4gKCd0b2tlbicsICdzdGFsZScsICdzeW5jX2Vycm9yJywgJ2F2YWlsYWJsZScsICdjYWNo'
    'ZWQnKX0KICAgIHJlY29yZFsnZmV0Y2hlZF9hdCddID0gaW50KHRpbWUudGltZSgpKQogICAgd3JpdGUoX2JpbGxpbmdfY2Fj'
    'aGVfcGF0aCgpLCBqc29uLmR1bXBzKHJlY29yZCwgZW5zdXJlX2FzY2lpPUZhbHNlKSkKICAgIHJldHVybiB7KipyZWNvcmQs'
    'ICdhdmFpbGFibGUnOiBUcnVlLCAnY2FjaGVkJzogRmFsc2UsICdzdGFsZSc6IEZhbHNlLCAnc3luY19lcnJvcic6ICcnfQoK'
    'CmRlZiBiaWxsaW5nX3N0YXR1cyhyZWZyZXNoPUZhbHNlKToKICAgIGlmIG5vdCByZWZyZXNoOgogICAgICAgIHJldHVybiBf'
    'cmVhZF9iaWxsaW5nX2NhY2hlKCkKICAgIGlmIG5vdCB0b2tlbl9zdGF0dXMoKVsnaGFzX3Rva2VuJ106CiAgICAgICAgcmFp'
    'c2UgVmFsdWVFcnJvcign0KHQvdCw0YfQsNC70LAg0L/QvtC00YLQstC10YDQtNC40YLQtSDRgtC+0LrQtdC9INC60LvQuNC1'
    '0L3RgtCwLicpCiAgICBpZiBub3QgKFJPT1QgLyAnZGV2aWNlJykuZXhpc3RzKCk6CiAgICAgICAgd3JpdGUoUk9PVCAvICdk'
    'ZXZpY2UnLCBzZWNyZXRzLnRva2VuX2hleCgxNikpCiAgICBwYXlsb2FkID0geyd0b2tlbic6IChST09UIC8gJ3Rva2VuJyku'
    'cmVhZF90ZXh0KCkuc3RyaXAoKSwgJ2RldmljZSc6IChST09UIC8gJ2RldmljZScpLnJlYWRfdGV4dCgpLnN0cmlwKCl9CiAg'
    'ICByZXBseSA9IE5vbmUKICAgIHByaW1hcnlfZXhjID0gTm9uZQogICAgdHJ5OgogICAgICAgIHdpdGggbmFtZXNwYWNlKCkg'
    'aWYgUGF0aCgnL3J1bi9uZXRucy8nICsgTlMpLmV4aXN0cygpIGVsc2UgY29udGV4dGxpYi5udWxsY29udGV4dCgpOgogICAg'
    'ICAgICAgICByZXBseSA9IHRsc19yZXF1ZXN0KFNFUlZFUiwgJy9iaWxsaW5nJywgcGF5bG9hZCwgdGltZW91dD01KQogICAg'
    'ZXhjZXB0IFJ1bnRpbWVFcnJvciBhcyBleGM6CiAgICAgICAgcHJpbWFyeV9leGMgPSBleGMKICAgIGV4Y2VwdCAoT1NFcnJv'
    'ciwgc3NsLlNTTEVycm9yLCBWYWx1ZUVycm9yLCBLZXlFcnJvciwgaHR0cC5jbGllbnQuSFRUUEV4Y2VwdGlvbikgYXMgZXhj'
    'OgogICAgICAgIHByaW1hcnlfZXhjID0gZXhjCiAgICBpZiBwcmltYXJ5X2V4YyBpcyBOb25lOgogICAgICAgIHRyeToKICAg'
    'ICAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UocmVwbHksIGRpY3QpIG9yIHJlcGx5LmdldCgnb2snKSBpcyBub3QgVHJ1ZSBv'
    'ciBub3QgaXNpbnN0YW5jZShyZXBseS5nZXQoJ2JpbGxpbmcnKSwgZGljdCk6CiAgICAgICAgICAgICAgICByYWlzZSBWYWx1'
    'ZUVycm9yKCdpbnZhbGlkX2JpbGxpbmcnKQogICAgICAgICAgICBjYWNoZWQgPSBfY2FjaGVfYmlsbGluZyhyZXBseVsnYmls'
    'bGluZyddKQogICAgICAgICAgICBpZiBjYWNoZWQgaXMgTm9uZToKICAgICAgICAgICAgICAgIHJhaXNlIFZhbHVlRXJyb3Io'
    'J2ludmFsaWRfYmlsbGluZycpCiAgICAgICAgICAgIHJldHVybiBjYWNoZWQKICAgICAgICBleGNlcHQgKE9TRXJyb3IsIFZh'
    'bHVlRXJyb3IsIEtleUVycm9yLCBUeXBlRXJyb3IpIGFzIGV4YzoKICAgICAgICAgICAgcHJpbWFyeV9leGMgPSBleGMKICAg'
    'IGlmIGlzaW5zdGFuY2UocHJpbWFyeV9leGMsIFJ1bnRpbWVFcnJvcik6CiAgICAgICAgc3luY19lcnJvciA9ICdyZXF1ZXN0'
    'X3JlamVjdGVkJwogICAgZWxzZToKICAgICAgICB0cnk6CiAgICAgICAgICAgIHBvcnRhbF9yZXBseSA9IF9wb3J0YWxfYmls'
    'bGluZ19yZXF1ZXN0KHBheWxvYWQsIHRpbWVvdXQ9NSkKICAgICAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UocG9ydGFsX3Jl'
    'cGx5LCBkaWN0KSBvciBwb3J0YWxfcmVwbHkuZ2V0KCdvaycpIGlzIG5vdCBUcnVlIG9yIG5vdCBpc2luc3RhbmNlKHBvcnRh'
    'bF9yZXBseS5nZXQoJ2JpbGxpbmcnKSwgZGljdCk6CiAgICAgICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCdpbnZhbGlk'
    'X2JpbGxpbmcnKQogICAgICAgICAgICBjYWNoZWQgPSBfY2FjaGVfYmlsbGluZyhwb3J0YWxfcmVwbHlbJ2JpbGxpbmcnXSkK'
    'ICAgICAgICAgICAgaWYgY2FjaGVkIGlzIE5vbmU6CiAgICAgICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCdpbnZhbGlk'
    'X2JpbGxpbmcnKQogICAgICAgICAgICByZXR1cm4gY2FjaGVkCiAgICAgICAgZXhjZXB0IFJ1bnRpbWVFcnJvcjoKICAgICAg'
    'ICAgICAgc3luY19lcnJvciA9ICdyZXF1ZXN0X3JlamVjdGVkJwogICAgICAgIGV4Y2VwdCAoT1NFcnJvciwgc3NsLlNTTEVy'
    'cm9yLCBWYWx1ZUVycm9yLCBLZXlFcnJvciwgVHlwZUVycm9yLCBodHRwLmNsaWVudC5IVFRQRXhjZXB0aW9uLCB1cmxsaWIu'
    'ZXJyb3IuVVJMRXJyb3IpOgogICAgICAgICAgICBzeW5jX2Vycm9yID0gJ3VuYXZhaWxhYmxlJwogICAgZXhpc3RpbmcgPSBf'
    'cmVhZF9iaWxsaW5nX2NhY2hlKCkKICAgIGlmIGV4aXN0aW5nLmdldCgnYXZhaWxhYmxlJykgb3IgJ3RhcmlmZicgaW4gZXhp'
    'c3Rpbmcgb3IgJ3Zwbl9hbGxvd2VkJyBpbiBleGlzdGluZzoKICAgICAgICBjbGVhbiA9IHtrOiB2IGZvciBrLCB2IGluIGV4'
    'aXN0aW5nLml0ZW1zKCkgaWYgayBub3QgaW4gKCdhdmFpbGFibGUnLCAnY2FjaGVkJywgJ3Rva2VuJyl9CiAgICAgICAgcmVj'
    'b3JkID0geyoqY2xlYW4sICdzdGFsZSc6IFRydWUsICdzeW5jX2Vycm9yJzogc3luY19lcnJvcn0KICAgICAgICB3cml0ZShf'
    'YmlsbGluZ19jYWNoZV9wYXRoKCksIGpzb24uZHVtcHMocmVjb3JkLCBlbnN1cmVfYXNjaWk9RmFsc2UpKQogICAgICAgIHJl'
    'dHVybiB7KipjbGVhbiwgJ2F2YWlsYWJsZSc6IFRydWUsICdjYWNoZWQnOiBUcnVlLCAnc3RhbGUnOiBUcnVlLCAnc3luY19l'
    'cnJvcic6IHN5bmNfZXJyb3J9CiAgICB3cml0ZShfYmlsbGluZ19jYWNoZV9wYXRoKCksIGpzb24uZHVtcHMoeydzdGFsZSc6'
    'IFRydWUsICdzeW5jX2Vycm9yJzogc3luY19lcnJvciwgJ2ZldGNoZWRfYXQnOiBpbnQodGltZS50aW1lKCkpfSwgZW5zdXJl'
    'X2FzY2lpPUZhbHNlKSkKICAgIHJldHVybiB7J2F2YWlsYWJsZSc6IEZhbHNlLCAnY2FjaGVkJzogRmFsc2UsICdzdGFsZSc6'
    'IFRydWUsICdzeW5jX2Vycm9yJzogc3luY19lcnJvcn0KCgpkZWYgZGV2aWNlX3N0YXR1cygpOgogICAgdHJ5OgogICAgICAg'
    'IGluZm89anNvbi5sb2FkcygoUk9PVC8nZGV2aWNlLWluZm8uanNvbicpLnJlYWRfdGV4dCgpKQogICAgICAgIHJldHVybiB7'
    'J2RldmljZV9uYW1lJzppbmZvLmdldCgnbmFtZScsJycpLCdkZXZpY2VfbnVtYmVyJzppbmZvLmdldCgnbnVtYmVyJyksCiAg'
    'ICAgICAgICAgICAgICAnZGV2aWNlX25hbWVfcGVuZGluZyc6Ym9vbChpbmZvLmdldCgncGVuZGluZycpIG9yIGluZm8uZ2V0'
    'KCdzeW5jX2Vycm9yJykpfQogICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IpOnJldHVybiB7J2RldmljZV9uYW1lJzon'
    'JywnZGV2aWNlX251bWJlcic6Tm9uZSwnZGV2aWNlX25hbWVfcGVuZGluZyc6RmFsc2V9CgoKZGVmIHN5bmNfZGV2aWNlX25h'
    'bWUobmFtZT1Ob25lKToKICAgIGltcG9ydCB1bmljb2RlZGF0YQogICAgaWYgbm90IHRva2VuX3N0YXR1cygpWydoYXNfdG9r'
    'ZW4nXTpyYWlzZSBWYWx1ZUVycm9yKCfQodC90LDRh9Cw0LvQsCDQv9C+0LTRgtCy0LXRgNC00LjRgtC1INGC0L7QutC10L0g'
    '0LrQu9C40LXQvdGC0LAuJykKICAgIGlmIG5hbWUgaXMgbm90IE5vbmU6CiAgICAgICAgbmFtZT11bmljb2RlZGF0YS5ub3Jt'
    'YWxpemUoJ05GQycsc3RyKG5hbWUpKS5zdHJpcCgpCiAgICAgICAgaWYgbm90IDE8PWxlbihuYW1lKTw9NjQgb3IgYW55KHVu'
    'aWNvZGVkYXRhLmNhdGVnb3J5KGMpLnN0YXJ0c3dpdGgoJ0MnKSBmb3IgYyBpbiBuYW1lKToKICAgICAgICAgICAgcmFpc2Ug'
    'VmFsdWVFcnJvcign0JjQvNGPINC00L7Qu9C20L3QviDRgdC+0LTQtdGA0LbQsNGC0Ywg0L7RgiAxINC00L4gNjQg0L7QsdGL'
    '0YfQvdGL0YUg0YHQuNC80LLQvtC70L7Qsi4nKQogICAgaWYgbm90IChST09ULydkZXZpY2UnKS5leGlzdHMoKTp3cml0ZShS'
    'T09ULydkZXZpY2UnLHNlY3JldHMudG9rZW5faGV4KDE2KSkKICAgIHRyeTppbmZvPWpzb24ubG9hZHMoKFJPT1QvJ2Rldmlj'
    'ZS1pbmZvLmpzb24nKS5yZWFkX3RleHQoKSkKICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yKTppbmZvPXt9CiAgICBp'
    'ZiBuYW1lIGlzIG5vdCBOb25lOmluZm8udXBkYXRlKG5hbWU9bmFtZSxwZW5kaW5nPVRydWUpCiAgICBwYXlsb2FkPXsndG9r'
    'ZW4nOihST09ULyd0b2tlbicpLnJlYWRfdGV4dCgpLnN0cmlwKCksJ2RldmljZSc6KFJPT1QvJ2RldmljZScpLnJlYWRfdGV4'
    'dCgpLnN0cmlwKCl9CiAgICBpZiBpbmZvLmdldCgncGVuZGluZycpOnBheWxvYWRbJ25hbWUnXT1pbmZvWyduYW1lJ10KICAg'
    'IHRyeToKICAgICAgICB3aXRoIG5hbWVzcGFjZSgpIGlmIFBhdGgoJy9ydW4vbmV0bnMvJytOUykuZXhpc3RzKCkgZWxzZSBj'
    'b250ZXh0bGliLm51bGxjb250ZXh0KCk6CiAgICAgICAgICAgIHJlcGx5PXRsc19yZXF1ZXN0KFNFUlZFUiwnL2RldmljZScs'
    'cGF5bG9hZCx0aW1lb3V0PTUpCiAgICAgICAgaWYgaXNpbnN0YW5jZShyZXBseSxkaWN0KSBhbmQgaXNpbnN0YW5jZShyZXBs'
    'eS5nZXQoJ2JpbGxpbmcnKSxkaWN0KToKICAgICAgICAgICAgd2l0aCBjb250ZXh0bGliLnN1cHByZXNzKE9TRXJyb3IsVmFs'
    'dWVFcnJvcixUeXBlRXJyb3IpOgogICAgICAgICAgICAgICAgX2NhY2hlX2JpbGxpbmcocmVwbHlbJ2JpbGxpbmcnXSkKICAg'
    'ICAgICB2YWx1ZT1yZXBseVsnZGV2aWNlJ107bnVtYmVyPWludCh2YWx1ZVsnbnVtYmVyJ10pCiAgICAgICAgaWYgbm90IGlz'
    'aW5zdGFuY2UodmFsdWVbJ25hbWUnXSxzdHIpIG9yIG5vdCAxPD1sZW4odmFsdWVbJ25hbWUnXSk8PTY0IG9yIG51bWJlcjwx'
    'OnJhaXNlIFZhbHVlRXJyb3IoJ2ludmFsaWRfZGV2aWNlX21ldGFkYXRhJykKICAgICAgICBpbmZvPXsnbmFtZSc6dmFsdWVb'
    'J25hbWUnXSwnbnVtYmVyJzpudW1iZXIsJ3BlbmRpbmcnOkZhbHNlLCdzeW5jX2Vycm9yJzpGYWxzZX0KICAgICAgICBpZiBp'
    'c2luc3RhbmNlKHZhbHVlLGRpY3QpIGFuZCBpc2luc3RhbmNlKHZhbHVlLmdldCgnYmlsbGluZycpLGRpY3QpIGFuZCBub3Qg'
    'KGlzaW5zdGFuY2UocmVwbHksZGljdCkgYW5kIGlzaW5zdGFuY2UocmVwbHkuZ2V0KCdiaWxsaW5nJyksZGljdCkpOgogICAg'
    'ICAgICAgICB3aXRoIGNvbnRleHRsaWIuc3VwcHJlc3MoT1NFcnJvcixWYWx1ZUVycm9yLFR5cGVFcnJvcik6CiAgICAgICAg'
    'ICAgICAgICBfY2FjaGVfYmlsbGluZyh2YWx1ZVsnYmlsbGluZyddKQogICAgZXhjZXB0IChPU0Vycm9yLFJ1bnRpbWVFcnJv'
    'cixWYWx1ZUVycm9yLEtleUVycm9yLGh0dHAuY2xpZW50LkhUVFBFeGNlcHRpb24pOgogICAgICAgIGluZm9bJ3N5bmNfZXJy'
    'b3InXT1UcnVlCiAgICB3cml0ZShST09ULydkZXZpY2UtaW5mby5qc29uJyxqc29uLmR1bXBzKGluZm8sZW5zdXJlX2FzY2lp'
    'PUZhbHNlKSkKICAgIHJldHVybiBkZXZpY2Vfc3RhdHVzKCkKCgpkZWYgdG9rZW5fc3RhdHVzKCk6CiAgICB0cnk6CiAgICAg'
    'ICAgdG9rZW4gPSAoUk9PVC8ndG9rZW4nKS5yZWFkX3RleHQoKS5zdHJpcCgpCiAgICBleGNlcHQgRmlsZU5vdEZvdW5kRXJy'
    'b3I6CiAgICAgICAgdG9rZW4gPSAnJwogICAgdmFsaWQgPSByZS5mdWxsbWF0Y2goVE9LRU5fUEFUVEVSTiwgdG9rZW4pIGlz'
    'IG5vdCBOb25lCiAgICByZXR1cm4geydoYXNfdG9rZW4nOiB2YWxpZCwKICAgICAgICAgICAgJ3Rva2VuX2hpbnQnOiAnRVZO'
    'MS3igKLigKLigKLigKIgwrcgSUQgJyArIGhhc2hsaWIuc2hhMjU2KHRva2VuLmVuY29kZSgpKS5oZXhkaWdlc3QoKVs6OF0g'
    'aWYgdmFsaWQgZWxzZSAnJ30KCgpkZWYgc2F2ZV90b2tlbih0b2tlbik6CiAgICB0b2tlbiA9IHRva2VuLnN0cmlwKCkKICAg'
    'IGlmIG5vdCByZS5mdWxsbWF0Y2goVE9LRU5fUEFUVEVSTiwgdG9rZW4pOgogICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ9Cd'
    '0YPQttC10L0g0YLQvtC60LXQvSDQutC70LjQtdC90YLQsCDRhNC+0YDQvNCw0YLQsCBFVk4xLeKApicpCiAgICBST09ULm1r'
    'ZGlyKG1vZGU9MG83MDAsIHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIG9sZCA9IChST09ULyd0b2tlbicpLnJl'
    'YWRfdGV4dCgpLnN0cmlwKCkgaWYgKFJPT1QvJ3Rva2VuJykuZXhpc3RzKCkgZWxzZSAnJwogICAgaWYgb2xkID09IHRva2Vu'
    'OgogICAgICAgIHN5bmNfZGV2aWNlX25hbWUoKTtyZXR1cm4KICAgIGlmIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnaXMtYWN0'
    'aXZlJywgJy0tcXVpZXQnLCBVTklUXSwgY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMDoKICAgICAgICByYWlzZSBSdW50'
    'aW1lRXJyb3IoJ9Ch0L3QsNGH0LDQu9CwINC+0YLQutC70Y7Rh9C40YLQtSBWUE4t0YLRg9C90L3QtdC70Ywg0L/QtdGA0LXQ'
    'tCDRgdC80LXQvdC+0Lkg0YLQvtC60LXQvdCwLicpCiAgICAjIEEgZGlmZmVyZW50IGFjY291bnQgbmVlZHMgaXRzIG93biBk'
    'ZXZpY2UgY3JlZGVudGlhbHMuIE5ldmVyIHJldXNlIGl0cyBjZXJ0aWZpY2F0ZS4KICAgIGZvciBuYW1lIGluICgnZGV2aWNl'
    'LWluZm8uanNvbicsICdkZXZpY2UnLCAnYmlsbGluZy5qc29uJywgJ2NsaWVudC1rZXkucGVtJywgJ2NsaWVudC5wZW0nLCAn'
    'cHJvZmlsZS5qc29uJywgJ3JlcXVlc3QucGVtJywKICAgICAgICAgICAgICAgICAncHJpdmF0ZS9jbGllbnQta2V5LnBlbScs'
    'ICd4NTA5L2NsaWVudC5wZW0nLCAncmFua2luZy5qc29uJywgJ3JlY2FsaWJyYXRlJywgJ2V2ZW50cy5qc29uJywgJ3N1cHBv'
    'cnQtcHJldmlldy5qc29uJyk6CiAgICAgICAgKFJPT1QvbmFtZSkudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKICAgIHdyaXRl'
    'KFJPT1QvJ3Rva2VuJywgdG9rZW4pCiAgICBzeW5jX2RldmljZV9uYW1lKCkKICAgIHN0YWdlKCdvZmYnLCAn0KLQvtC60LXQ'
    'vSDRgdC+0YXRgNCw0L3RkdC9LiDQndCw0LbQvNC40YLQtSDCq9Cf0L7QtNC60LvRjtGH0LjRgtGMwrsuJywgMCwgYWN0aXZl'
    'PUZhbHNlLCBtZXRyaWNzPXt9KQoKCmRlZiBwYW5pY19lbmFibGVkKCk6CiAgICB0cnk6cmV0dXJuIGpzb24ubG9hZHMoKFJP'
    'T1QvJ3BhbmljLmpzb24nKS5yZWFkX3RleHQoKSkuZ2V0KCdlbmFibGVkJykgaXMgVHJ1ZQogICAgZXhjZXB0IChPU0Vycm9y'
    'LFZhbHVlRXJyb3IsQXR0cmlidXRlRXJyb3IpOnJldHVybiBGYWxzZQoKCmRlZiBzZXRfcGFuaWMoZW5hYmxlZCk6CiAgICBp'
    'ZiB0eXBlKGVuYWJsZWQpIGlzIG5vdCBib29sOnJhaXNlIFZhbHVlRXJyb3IoJ3BhbmljIGV4cGVjdHMgYSBib29sZWFuJykK'
    'ICAgIHdyaXRlKFJPT1QvJ3BhbmljLmpzb24nLGpzb24uZHVtcHMoeydlbmFibGVkJzplbmFibGVkfSkpCiAgICBpZiBlbmFi'
    'bGVkOgogICAgICAgIGNvbm5lY3QocmVzdGFydD1UcnVlKQogICAgZWxzZToKICAgICAgICBjb21tYW5kKFsnc3lzdGVtY3Rs'
    'JywnZGlzYWJsZScsVU5JVF0sY2hlY2s9RmFsc2UpCiAgICAgICAgaWYgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ2lzLWFjdGl2'
    'ZScsJy0tcXVpZXQnLFVOSVRdLGNoZWNrPUZhbHNlKS5yZXR1cm5jb2RlPT0wOgogICAgICAgICAgICBjb25uZWN0KHJlc3Rh'
    'cnQ9VHJ1ZSkKCgpkZWYgcmVjb3ZlcnlfcGF1c2Uoc2Vjb25kcyk6CiAgICAjIEtlZXAgU0lHVEVSTSByZXNwb25zaXZlIGV2'
    'ZW4gZHVyaW5nIGFuIGluZGVmaW5pdGVseSBsb25nIG91dGFnZS4KICAgIGZvciBfIGluIHJhbmdlKGludChzZWNvbmRzKjEw'
    'KSk6CiAgICAgICAgaWYgU1RPUDpyZXR1cm4KICAgICAgICB0aW1lLnNsZWVwKC4xKQoKCmRlZiByZWNvdmVyeV9yb3V0ZShy'
    'YW5rLGN1cnJlbnQsc2VsZWN0ZWQscGFuaWM9RmFsc2UpOgogICAgaWYgcGFuaWMgb3Igc2VsZWN0ZWQ9PSdhdXRvJzoKICAg'
    'ICAgICByZXR1cm4gcmFuay5uZXh0X2FmdGVyKGN1cnJlbnQpIG9yIG5leHQoaXRlcihyYW5rLmNhbmRpZGF0ZXMoKSksTm9u'
    'ZSkKICAgIHJldHVybiBjdXJyZW50CgoKZGVmIGNvbm5lY3QodG9rZW49JycsIHJlcGFpcj1GYWxzZSwgcmVzdGFydD1GYWxz'
    'ZSk6CiAgICBST09ULm1rZGlyKG1vZGU9MG83MDAsIHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIGlmIHRva2Vu'
    'OgogICAgICAgIHNhdmVfdG9rZW4odG9rZW4pCiAgICBpZiBub3QgdG9rZW5fc3RhdHVzKClbJ2hhc190b2tlbiddOgogICAg'
    'ICAgIHJhaXNlIFZhbHVlRXJyb3IoJ9CS0LLQtdC00LjRgtC1INC4INC/0L7QtNGC0LLQtdGA0LTQuNGC0LUg0YLQvtC60LXQ'
    'vSDQutC70LjQtdC90YLQsC4nKQogICAgZW5zdXJlX2RlcGVuZGVuY2llcygpCiAgICBpZiByZXBhaXI6CiAgICAgICAgd3Jp'
    'dGUoUk9PVC8ncmVjYWxpYnJhdGUnLCAnMScpCiAgICBwYW5pYyA9IHBhbmljX2VuYWJsZWQoKQogICAgd3JpdGUoVU5JVF9E'
    'SVIgLyBVTklULCB1bml0X3RleHQoTEFZT1VULCAndW5pdCcsIHBhbmljPXBhbmljKSwgbW9kZT0wbzY0NCkKICAgIHdyaXRl'
    'KFVOSVRfRElSIC8gUkVDT1ZFUllfVU5JVCwgdW5pdF90ZXh0KExBWU9VVCwgJ3JlY292ZXJ5JyksIG1vZGU9MG82NDQpCiAg'
    'ICBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ2RhZW1vbi1yZWxvYWQnXSkKICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnZW5h'
    'YmxlJywgUkVDT1ZFUllfVU5JVF0pCiAgICBpZiBwYW5pYzoKICAgICAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ2VuYWJs'
    'ZScsIFVOSVRdKQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsJ3Jlc2V0LWZhaWxlZCcsVU5JVF0sY2hlY2s9RmFsc2UpCiAg'
    'ICBzdGFnZSgnc3RhcnRpbmcnICwgJ9CT0L7RgtC+0LLQu9GOINC/0L7QtNC60LvRjtGH0LXQvdC40LUg0LIg0K3RgdGC0L7Q'
    'vdC40Y4uJywgMiwgYWN0aXZlPUZhbHNlLCByZXRyeT0wLCBlcnJvcl9jb2RlPScnKQogICAgY29tbWFuZChbJ3N5c3RlbWN0'
    'bCcsICdyZXN0YXJ0JyBpZiByZXBhaXIgb3IgcmVzdGFydCBlbHNlICdzdGFydCcsIFVOSVRdKQogICAgcHJpbnQoJ1ZQTiDQ'
    't9Cw0L/Rg9GB0LrQsNC10YLRgdGPLicsZmx1c2g9VHJ1ZSkKCgpkZWYgZGlzY29ubmVjdCgpOgogICAgY29tbWFuZChbJ3N5'
    'c3RlbWN0bCcsJ2Rpc2FibGUnLFVOSVRdLGNoZWNrPUZhbHNlKQogICAgc3RvcHBlZCA9IGNvbW1hbmQoWydzeXN0ZW1jdGwn'
    'LCAnc3RvcCcsIFVOSVRdLCBjaGVjaz1GYWxzZSwgdGltZW91dD0yNSkKICAgIGlmIHN0b3BwZWQucmV0dXJuY29kZToKICAg'
    'ICAgICAjIEEgZmlyc3Qgb3IgcmVwZWF0ZWQgZXhwbGljaXQgZGlzY29ubmVjdCBtYXkgaGF2ZSBubyB0dW5uZWwgdW5pdC4K'
    'ICAgICAgICAjIEEgZmFpbGVkIHN0b3Agb2YgYW4gaW5zdGFsbGVkIHdvcmtlciBtdXN0IHJldGFpbiBpdHMgZ3VhcmQuCiAg'
    'ICAgICAgc3RhdGUgPSBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ3Nob3cnLCAnLXAnLCAnTG9hZFN0YXRlJywgJy1wJywgJ0Fj'
    'dGl2ZVN0YXRlJywgVU5JVF0sIGNoZWNrPUZhbHNlLCB0aW1lb3V0PTMpCiAgICAgICAgaWYgc3RhdGUucmV0dXJuY29kZSBu'
    'b3QgaW4gKDAsIDQpIG9yIHNldChzdGF0ZS5zdGRvdXQuc3BsaXRsaW5lcygpKSAhPSB7J0xvYWRTdGF0ZT1ub3QtZm91bmQn'
    'LCAnQWN0aXZlU3RhdGU9aW5hY3RpdmUnfToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCfQndC1INGD0LTQsNC7'
    '0L7RgdGMINC+0YHRgtCw0L3QvtCy0LjRgtGMINGB0LvRg9C20LHRgyBWUE4uINCX0LDRidC40YLQsCDRgdC+0YXRgNCw0L3Q'
    'tdC90LAuJykKICAgIGNsZWFudXAoKQogICAgY2xlYW51cF9mdWxsKHJlbGVhc2U9VHJ1ZSkKICAgIHN0YWdlKCdvZmYnLCAn'
    'VlBOINCy0YvQutC70Y7Rh9C10L0uJywgMCwgYWN0aXZlPUZhbHNlKQogICAgcHJpbnQoJ1ZQTiDQstGL0LrQu9GO0YfQtdC9'
    'LicpCgoKZGVmIHN0YXJ0X2RhZW1vbihlbnYpOgogICAgKFJVTlRJTUUvJ2NoYXJvbi52aWNpJykudW5saW5rKG1pc3Npbmdf'
    'b2s9VHJ1ZSkKICAgIGxvZyA9IChST09ULydjaGFyb24ubG9nJykub3BlbigndycpCiAgICBkYWVtb24gPSBzdWJwcm9jZXNz'
    'LlBvcGVuKFsnaXAnLCAnbmV0bnMnLCAnZXhlYycsIE5TLCBjaGFyb25fYmluYXJ5KCldLAogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICBlbnY9ZW52LCBzdGRpbj1zdWJwcm9jZXNzLkRFVk5VTEwsIHN0ZG91dD1sb2csIHN0ZGVycj1sb2cpCiAg'
    'ICBsb2cuY2xvc2UoKQogICAgdHJ5OgogICAgICAgIGZvciBfIGluIHJhbmdlKDYwKToKICAgICAgICAgICAgaWYgU1RPUCBv'
    'ciBkYWVtb24ucG9sbCgpIGlzIG5vdCBOb25lOgogICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdkYWVtb25f'
    'c3RvcHBlZCcpCiAgICAgICAgICAgIGlmIChSVU5USU1FLydjaGFyb24udmljaScpLmV4aXN0cygpIGFuZCBzd2FuKCctLXN0'
    'YXRzJywgY2hlY2s9RmFsc2UsIHRpbWVvdXQ9MSkucmV0dXJuY29kZSA9PSAwOgogICAgICAgICAgICAgICAgYnJlYWsKICAg'
    'ICAgICAgICAgdGltZS5zbGVlcCguMSkKICAgICAgICBzd2FuKCctLWxvYWQtY3JlZHMnLCAnLS1ub3Byb21wdCcsICctLWZp'
    'bGUnLCBST09ULydjb25uZWN0aW9uLmNvbmYnKQogICAgICAgIHN3YW4oJy0tbG9hZC1jb25ucycsICctLWZpbGUnLCBST09U'
    'Lydjb25uZWN0aW9uLmNvbmYnKQogICAgICAgIHJldHVybiBkYWVtb24KICAgIGV4Y2VwdCBCYXNlRXhjZXB0aW9uOgogICAg'
    'ICAgIHN0b3BfcHJvY2VzcyhkYWVtb24pCiAgICAgICAgcmFpc2UKCgpkZWYgc3RvcF9wcm9jZXNzKHByb2Nlc3MsIGdyYWNl'
    'PTUpOgogICAgaWYgcHJvY2VzcyBpcyBub3QgTm9uZSBhbmQgcHJvY2Vzcy5wb2xsKCkgaXMgTm9uZToKICAgICAgICBwcm9j'
    'ZXNzLnRlcm1pbmF0ZSgpCiAgICAgICAgdHJ5OnByb2Nlc3Mud2FpdCh0aW1lb3V0PWdyYWNlKQogICAgICAgIGV4Y2VwdCBz'
    'dWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkOnByb2Nlc3Mua2lsbCgpO3Byb2Nlc3Mud2FpdCh0aW1lb3V0PTMpCgoKZGVmIHN0'
    'b3BfY2FuZGlkYXRlKGRhZW1vbj1Ob25lKToKICAgIGdsb2JhbCBUTFNfUFJPQ0VTUwogICAgc3RvcF9wcm9jZXNzKGRhZW1v'
    'bikKICAgIHN0b3BfcHJvY2VzcyhUTFNfUFJPQ0VTUyk7VExTX1BST0NFU1M9Tm9uZQogICAgY2xlYW51cCgpCgoKZGVmIHBy'
    'ZXBhcmVfZGF0YV9wbGFuZShhZGRyZXNzKToKICAgIGlmIG5vdCBmdWxsX3N0YXRlKCkuZXhpc3RzKCk6CiAgICAgICAgaWYg'
    'UGF0aCgnL3N5cy9jbGFzcy9uZXQvJytGVUxMX0hPU1QpLmV4aXN0cygpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJy'
    'b3IoJ2Z1bGxfaW50ZXJmYWNlX2NvbGxpc2lvbicpCiAgICAgICAgaWYgY29tbWFuZChbJ2lwJywncm91dGUnLCdzaG93Jywn'
    'dGFibGUnLEZVTExfVEFCTEVdLGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKToKICAgICAgICAgICAgcmFpc2UgUnVudGlt'
    'ZUVycm9yKCdmdWxsX3RhYmxlX2NvbGxpc2lvbicpCiAgICAgICAgaWYgY29tbWFuZChbJ2lwJywncm91dGUnLCdzaG93Jywn'
    'dGFibGUnLEFETUlOX1RBQkxFXSxjaGVjaz1GYWxzZSkuc3Rkb3V0LnN0cmlwKCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRp'
    'bWVFcnJvcignYWRtaW5fdGFibGVfY29sbGlzaW9uJykKICAgICAgICBpZiBhbnkoci5nZXQoJ3ByaW9yaXR5JykgaW4gKDc5'
    'LDgwKSBmb3IgciBpbiBqc29uLmxvYWRzKGNvbW1hbmQoWydpcCcsJy1qJywnLTQnLCdydWxlJ10pLnN0ZG91dCkpOgogICAg'
    'ICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Z1bGxfcnVsZV9jb2xsaXNpb24nKQogICAgICAgIHdyaXRlKGZ1bGxfc3Rh'
    'dGUoKSxqc29uLmR1bXBzKHsnYWN0aXZlJzpGYWxzZSwnbWVhc3VyZW1lbnRfb25seSc6VHJ1ZX0pKQogICAgZnVsbF9uYW1l'
    'c3BhY2UoYWRkcmVzcykKICAgIHN0YXJ0X25hbWVzcGFjZV9kbnMoKQoKCmRlZiBzdGFydF9jYW5kaWRhdGUoY2FuZGlkYXRl'
    'LGlkZW50aXR5KToKICAgIGdsb2JhbCBBQ1RJVkUsVExTX1BST0NFU1MKICAgIEFDVElWRT1jYW5kaWRhdGUKICAgIHdyaXRl'
    'KFJPT1QvJ2FjdGl2ZS1wYXRoLmpzb24nLGpzb24uZHVtcHMoeydpZCc6Y2FuZGlkYXRlWydpZCddfSkpCiAgICBzZXR1cF9u'
    'ZXR3b3JrKCkKICAgIGRhZW1vbl9jb25maWdzKGlkZW50aXR5LGNhbmRpZGF0ZVsnYWRkcmVzcyddKQogICAgaWYgY2FuZGlk'
    'YXRlWyd0bHMnXSBvciBjYW5kaWRhdGUuZ2V0KCdldmd0Jykgb3IgY2FuZGlkYXRlLmdldCgnZXZndF9ycycpOgogICAgICAg'
    'IGlmIGNhbmRpZGF0ZS5nZXQoJ2V2Z3RfcnMnKToKICAgICAgICAgICAgYmluYXJ5PWZpbmRfZXZndF9yc19iaW5hcnkoKQog'
    'ICAgICAgICAgICBpZiBiaW5hcnkgaXMgTm9uZTpyYWlzZSBSdW50aW1lRXJyb3IoJ2V2Z3RfcnNfdW5hdmFpbGFibGUnKQog'
    'ICAgICAgICAgICBjYXJyaWVyPWJ1aWxkX2V2Z3RfcnNfY2FycmllcihiaW5hcnksY2FuZGlkYXRlKQogICAgICAgIGVsaWYg'
    'Y2FuZGlkYXRlLmdldCgnZXZndCcpOgogICAgICAgICAgICBiaW5hcnk9ZW5zdXJlX2V2Z3RfYmluYXJ5KCkKICAgICAgICAg'
    'ICAgY2Fycmllcj1bc3RyKGJpbmFyeSksJy1tb2RlJywnY2xpZW50JywnLXNlcnZlcicsY2FuZGlkYXRlLmdldCgndHJhbnNw'
    'b3J0X2FkZHJlc3MnLGNhbmRpZGF0ZVsnYWRkcmVzcyddKSsnOicrc3RyKGNhbmRpZGF0ZS5nZXQoJ3RyYW5zcG9ydF9wb3J0'
    'JywyNDU3OCkpLCctc2VydmVyLW5hbWUnLGNhbmRpZGF0ZVsnaWRlbnRpdHknXSwKICAgICAgICAgICAgICAgICAgICAgJy11'
    'ZHAtbGlzdGVuJywnMTI3LjAuMC4xOjI0NTczJywnLXVkcC1wZWVyJyxDTElFTlQrJzo0NTAwJywKICAgICAgICAgICAgICAg'
    'ICAgICAgJy1jYScsc3RyKFJPT1QvJ2NhLnBlbScpLCctY2VydCcsc3RyKFJPT1QvJ2NsaWVudC5wZW0nKSwnLWtleScsc3Ry'
    'KFJPT1QvJ2NsaWVudC1rZXkucGVtJyldCiAgICAgICAgZWxzZTpjYXJyaWVyPVsnL3Vzci9sb2NhbC9zYmluL3ZwbmN0bCcs'
    'J2ludGVybmFsLXRscy1jbGllbnQnXQogICAgICAgIFRMU19QUk9DRVNTPXN1YnByb2Nlc3MuUG9wZW4oWydpcCcsJ25ldG5z'
    'JywnZXhlYycsTlMsKmNhcnJpZXJdLAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgc3RkaW49c3VicHJv'
    'Y2Vzcy5ERVZOVUxMLHN0ZG91dD1zdWJwcm9jZXNzLkRFVk5VTEwsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBzdGRlcnI9Tm9uZSBpZiAoY2FuZGlkYXRlLmdldCgnZXZndCcpIG9yIGNhbmRpZGF0ZS5nZXQoJ2V2Z3RfcnMnKSkg'
    'ZWxzZSBzdWJwcm9jZXNzLkRFVk5VTEwpCiAgICAgICAgZm9yIF8gaW4gcmFuZ2UoNTApOgogICAgICAgICAgICBpZiBTVE9Q'
    'OnJhaXNlIFJ1bnRpbWVFcnJvcignY2FuY2VsbGVkJykKICAgICAgICAgICAgaWYgVExTX1BST0NFU1MucG9sbCgpIGlzIG5v'
    'dCBOb25lOnJhaXNlIFJ1bnRpbWVFcnJvcigndGxzX2NhcnJpZXJfc3RvcHBlZCcpCiAgICAgICAgICAgIGlmICcxMjcuMC4w'
    'LjE6MjQ1NzMnIGluIGluc2lkZShbJ3NzJywnLWFudSddLGNoZWNrPUZhbHNlKS5zdGRvdXQ6YnJlYWsKICAgICAgICAgICAg'
    'dGltZS5zbGVlcCguMSkKICAgICAgICBlbHNlOnJhaXNlIFJ1bnRpbWVFcnJvcigndGxzX2NhcnJpZXJfbm90X3JlYWR5JykK'
    'ICAgICAgICBpbnNpZGUoWyduZnQnLCctZicsJy0nXSxkYXRhPWYidGFibGUgaXAgZXZuX3Rsc19jYXJyaWVyIHt7XG4gY2hh'
    'aW4gb3V0cHV0IHt7XG4gdHlwZSBuYXQgaG9vayBvdXRwdXQgcHJpb3JpdHkgZHN0bmF0OyBwb2xpY3kgYWNjZXB0O1xuIGlw'
    'IGRhZGRyIHtjYW5kaWRhdGVbJ2FkZHJlc3MnXX0gdWRwIGRwb3J0IHtjYW5kaWRhdGVbJ3BvcnQnXX0gcmVkaXJlY3QgdG8g'
    'OjI0NTczXG4gfX1cbn19XG4iKQogICAgZW52PXsqKm9zLmVudmlyb24sJ1NUUk9OR1NXQU5fQ09ORic6c3RyKFJPT1QvJ3N0'
    'cm9uZ3N3YW4uY29uZicpfTtlbnYucG9wKCdOT1RJRllfU09DS0VUJyxOb25lKQogICAgZGFlbW9uPXN0YXJ0X2RhZW1vbihl'
    'bnYpCiAgICB0cnk6CiAgICAgICAgaW5pdGlhdGVfaWtlKCkKICAgICAgICBpZiBTVE9QOnJhaXNlIFJ1bnRpbWVFcnJvcign'
    'Y2FuY2VsbGVkJykKICAgICAgICBpZiBub3QgaW5zdGFsbGVkKCk6cmFpc2UgUnVudGltZUVycm9yKCdoYW5kc2hha2VfZmFp'
    'bGVkJykKICAgICAgICBwcmVwYXJlX2RhdGFfcGxhbmUoY2FuZGlkYXRlWydhZGRyZXNzJ10pCiAgICAgICAgaWYgbm90IGVn'
    'cmVzc19oZWFsdGgoKTpyYWlzZSBSdW50aW1lRXJyb3IoJ2VzdG9uaWFfZWdyZXNzX2ZhaWxlZCcpCiAgICAgICAgcmV0dXJu'
    'IGRhZW1vbgogICAgZXhjZXB0IEJhc2VFeGNlcHRpb246CiAgICAgICAgc3RvcF9wcm9jZXNzKGRhZW1vbik7cmFpc2UKCgpk'
    'ZWYgc3BlZWRfc2FtcGxlKHNpemU9MjA5NzE1Mik6CiAgICAiIiJCb3VuZGVkIHN5bnRoZXRpYyBiaWRpcmVjdGlvbmFsIHBy'
    'b2JlOyBuZXZlciByZWFkcyB1c2VyIGZpbGVzLiIiIgogICAgcGF5bG9hZD1ST09ULydzcGVlZC1wYXlsb2FkLmJpbicKICAg'
    'IGlmIG5vdCBwYXlsb2FkLmV4aXN0cygpIG9yIHBheWxvYWQuc3RhdCgpLnN0X3NpemUhPXNpemU6CiAgICAgICAgd2l0aCBw'
    'YXlsb2FkLm9wZW4oJ3diJykgYXMgZjoKICAgICAgICAgICAgZm9yIF8gaW4gcmFuZ2Uoc2l6ZS8vNjU1MzYpOmYud3JpdGUo'
    'c2VjcmV0cy50b2tlbl9ieXRlcyg2NTUzNikpCiAgICAgICAgcGF5bG9hZC5jaG1vZCgwbzYwMCkKICAgIGJhc2U9WydjdXJs'
    'JywnLTQnLCctLW5vcHJveHknLCcqJywnLS1mYWlsJywnLS1zaWxlbnQnLCctLXNob3ctZXJyb3InLCctLWNvbm5lY3QtdGlt'
    'ZW91dCcsJzMnLCctLW1heC10aW1lJywnMTInLAogICAgICAgICAgJy0tb3V0cHV0JywnL2Rldi9udWxsJywnLS13cml0ZS1v'
    'dXQnLCcle2h0dHBfY29kZX0gJXtzaXplX2Rvd25sb2FkfSAle3NpemVfdXBsb2FkfSAle3RpbWVfdG90YWx9ICV7dGltZV9j'
    'b25uZWN0fSddCiAgICByZXN1bHRzPVtdCiAgICBmb3IgZGlyZWN0aW9uIGluICgnZG93bicsJ3VwJyk6CiAgICAgICAgaWYg'
    'U1RPUDpyYWlzZSBSdW50aW1lRXJyb3IoJ2NhbmNlbGxlZCcpCiAgICAgICAgZXh0cmE9WydodHRwczovL3NwZWVkLmNsb3Vk'
    'ZmxhcmUuY29tL19fZG93bj9ieXRlcz0nK3N0cihzaXplKV0gaWYgZGlyZWN0aW9uPT0nZG93bicgZWxzZSBbJy0tZGF0YS1i'
    'aW5hcnknLCdAJytzdHIocGF5bG9hZCksJ2h0dHBzOi8vc3BlZWQuY2xvdWRmbGFyZS5jb20vX191cCddCiAgICAgICAgcj1p'
    'bnNpZGUoYmFzZStleHRyYSx0aW1lb3V0PTE0LGNoZWNrPUZhbHNlKQogICAgICAgIHRyeToKICAgICAgICAgICAgY29kZSxk'
    'b3duLHVwLGVsYXBzZWQsbGF0ZW5jeT1yLnN0ZG91dC5zcGxpdCgpCiAgICAgICAgICAgIGNvdW50PWZsb2F0KGRvd24gaWYg'
    'ZGlyZWN0aW9uPT0nZG93bicgZWxzZSB1cCkKICAgICAgICAgICAgaWYgci5yZXR1cm5jb2RlIG9yIGNvZGUhPScyMDAnIG9y'
    'IGNvdW50PHNpemU6cmFpc2UgVmFsdWVFcnJvcigpCiAgICAgICAgICAgIHJlc3VsdHMuYXBwZW5kKChjb3VudCo4L21heCgu'
    'MDAxLGZsb2F0KGVsYXBzZWQpKS8xZTYsZmxvYXQobGF0ZW5jeSkqMTAwMCkpCiAgICAgICAgZXhjZXB0IChWYWx1ZUVycm9y'
    'LFR5cGVFcnJvcik6cmV0dXJuIHsnYXZhaWxhYmxlJzpGYWxzZX0KICAgIHJldHVybiB7J2F2YWlsYWJsZSc6VHJ1ZSwnZG93'
    'bmxvYWRfbWJwcyc6cm91bmQocmVzdWx0c1swXVswXSwyKSwndXBsb2FkX21icHMnOnJvdW5kKHJlc3VsdHNbMV1bMF0sMiks'
    'CiAgICAgICAgICAgICdsYXRlbmN5X21zJzpyb3VuZChtYXgoeFsxXSBmb3IgeCBpbiByZXN1bHRzKSwxKSwnc2FtcGxlX2J5'
    'dGVzJzpzaXplfQoKCmRlZiB0cmFmZmljX3RvdGFsKCk6CiAgICB0cnk6CiAgICAgICAgc3RhdHM9UGF0aCgnL3N5cy9jbGFz'
    'cy9uZXQnKS9GVUxMX0hPU1QvJ3N0YXRpc3RpY3MnCiAgICAgICAgcmV0dXJuIHN1bShpbnQoKHN0YXRzL25hbWUpLnJlYWRf'
    'dGV4dCgpKSBmb3IgbmFtZSBpbiAoJ3J4X2J5dGVzJywndHhfYnl0ZXMnKSkKICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVy'
    'cm9yKTpyZXR1cm4gMAoKCmRlZiBzcGVlZF9kZWdyYWRlZChzYW1wbGUsYmFzZWxpbmUpOgogICAgIyBSZXF1aXJlIHVzYWJs'
    'ZSBzYW1wbGVzIGFuZCBhIG1lYW5pbmdmdWwgYmFzZWxpbmUgaW4gdGhlIGFmZmVjdGVkIGRpcmVjdGlvbi4KICAgIHJldHVy'
    'biBib29sKHNhbXBsZS5nZXQoJ2F2YWlsYWJsZScpIGFuZCBhbnkoCiAgICAgICAgYmFzZWxpbmUuZ2V0KGssMCk+PTIgYW5k'
    'IHNhbXBsZS5nZXQoaywwKTxiYXNlbGluZVtrXSouMgogICAgICAgIGZvciBrIGluICgnZG93bmxvYWRfbWJwcycsJ3VwbG9h'
    'ZF9tYnBzJykpKQoKCmRlZiB3b3JrZXIoKToKICAgIGdsb2JhbCBTVE9QCiAgICBTVE9QPUZhbHNlCiAgICBzaWduYWwuc2ln'
    'bmFsKHNpZ25hbC5TSUdURVJNLGxhbWJkYSAqXzpnbG9iYWxzKCkuX19zZXRpdGVtX18oJ1NUT1AnLFRydWUpKQogICAgc2ln'
    'bmFsLnNpZ25hbChzaWduYWwuU0lHSU5ULGxhbWJkYSAqXzpnbG9iYWxzKCkuX19zZXRpdGVtX18oJ1NUT1AnLFRydWUpKQog'
    'ICAgYXR0ZW1wdHM9MAogICAgd2hpbGUgbm90IFNUT1A6CiAgICAgICAgd29ya2VyX29uY2UoKQogICAgICAgIGlmIFNUT1Ag'
    'b3Igbm90IHBhbmljX2VuYWJsZWQoKTpyZXR1cm4KICAgICAgICBhdHRlbXB0cys9MQogICAgICAgIHN0YWdlKCdyZXBhaXJp'
    'bmcnLCfQn9Cw0L3QuNGH0LXRgdC60LjQuSDQv9C+0LjRgdC6OiDQv9C+0LLRgtC+0YDRj9GOINC/0L7QtNCz0L7RgtC+0LLQ'
    'utGDIFZQTi4nLDUsCiAgICAgICAgICAgICAgYWN0aXZlPUZhbHNlLHJldHJ5PWF0dGVtcHRzKQogICAgICAgIHJlY292ZXJ5'
    'X3BhdXNlKG1pbigzMCw1KmF0dGVtcHRzKSkKCgpkZWYgd29ya2VyX29uY2UoKToKICAgIGRhZW1vbj1Ob25lCiAgICByYW5r'
    'PXJhbmtfYXBpLlJhbmtpbmcoUk9PVC8ncmFua2luZy5qc29uJyxbeFsnaWQnXSBmb3IgeCBpbiBDQU5ESURBVEVTXSkKICAg'
    'IHRyeToKICAgICAgICBjbGVhbnVwKCk7cmVmcmVzaF9yZXRhaW5lZF9ndWFyZCgpCiAgICAgICAgc3RhZ2UoJ3ByZXBhcmUn'
    'LCfQk9C+0YLQvtCy0LvRjiDQt9Cw0YnQuNGJ0ZHQvdC90YvQtSDQvNCw0YDRiNGA0YPRgtGLLicsNSxhY3RpdmU9RmFsc2Us'
    'bWV0cmljcz17fSxlcnJvcl9jb2RlPScnLHNjb3BlPSdzZWxlY3RlZCcgaWYgcG9saWN5IGlzIG5vdCBOb25lIGFuZCBwb2xp'
    'Y3kuaW5jbHVzaXZlKHBvbGljeS5sb2FkKCkpIGVsc2UgJ2Z1bGwtZGV2aWNlJyxyb3V0aW5nX3dvcmtlcl9waWQ9b3MuZ2V0'
    'cGlkKCkpCiAgICAgICAgc2V0dXBfbmV0d29yaygpCiAgICAgICAgaWRlbnRpdHksXz1lbnJvbGwoKQogICAgICAgIHN5bmNf'
    'ZGV2aWNlX25hbWUoKQogICAgICAgIGNsZWFudXAoKQogICAgICAgIGxvYWRlZD1yYW5rLmxvYWQoKQogICAgICAgIHNlbGVj'
    'dGVkPXNlbGVjdGVkX3JvdXRlKCkKICAgICAgICByZWJ1aWxkPShST09ULydyZWNhbGlicmF0ZScpLmV4aXN0cygpIG9yIChz'
    'ZWxlY3RlZD09J2F1dG8nIGFuZCBub3QgbG9hZGVkKQogICAgICAgIGlmIG5vdCBsb2FkZWQ6cmFuay5ib290c3RyYXAoKQog'
    'ICAgICAgIGlmIHJlYnVpbGQgYW5kIG5vdCBwYW5pY19lbmFibGVkKCk6CiAgICAgICAgICAgIG1lYXN1cmVtZW50cz17fQog'
    'ICAgICAgICAgICBmb3IgaSxjYW5kaWRhdGUgaW4gZW51bWVyYXRlKENBTkRJREFURVMpOgogICAgICAgICAgICAgICAgaWYg'
    'U1RPUDpyZXR1cm4KICAgICAgICAgICAgICAgIHN0YWdlKCdyYW5raW5nJywn0J/RgNC+0LLQtdGA0Y/RjiDQvNCw0YDRiNGA'
    '0YPRgjogJytjYW5kaWRhdGVbJ2xhYmVsJ10sMTAraW50KGkqNjAvbGVuKENBTkRJREFURVMpKSxhY3RpdmU9RmFsc2UscGF0'
    'aD1jYW5kaWRhdGVbJ2lkJ10pCiAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICAgICAgZGFlbW9uPXN0YXJ0'
    'X2NhbmRpZGF0ZShjYW5kaWRhdGUsaWRlbnRpdHkpCiAgICAgICAgICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAg'
    'ICAgICAgICBpbnRlZ3JpdHk9ZG93bmxvYWQoMTA0ODU3NilbJ2ludGVncml0eSddCiAgICAgICAgICAgICAgICAgICAgZXhj'
    'ZXB0IFJ1bnRpbWVFcnJvciBhcyBlcnJvcjoKICAgICAgICAgICAgICAgICAgICAgICAgaWYgc3RyKGVycm9yKT09J2ludGVn'
    'cml0eV9mYWlsZWQnOnJhaXNlCiAgICAgICAgICAgICAgICAgICAgICAgIGludGVncml0eT1Ob25lCiAgICAgICAgICAgICAg'
    'ICAgICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3Isc3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZCk6CiAgICAgICAgICAg'
    'ICAgICAgICAgICAgIGludGVncml0eT1Ob25lCiAgICAgICAgICAgICAgICAgICAgbWVhc3VyZW1lbnRzW2NhbmRpZGF0ZVsn'
    'aWQnXV09eydvayc6VHJ1ZSwqKnNwZWVkX3NhbXBsZSgyMDk3MTUyIGlmIGludGVncml0eSBpcyBUcnVlIGVsc2UgMTA0ODU3'
    'NiksJ2ludGVncml0eSc6aW50ZWdyaXR5fQogICAgICAgICAgICAgICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsUnVu'
    'dGltZUVycm9yLHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpOgogICAgICAgICAgICAgICAgICAgIGlmIFNUT1A6cmV0dXJu'
    'CiAgICAgICAgICAgICAgICAgICAgbWVhc3VyZW1lbnRzW2NhbmRpZGF0ZVsnaWQnXV09eydvayc6RmFsc2V9CiAgICAgICAg'
    'ICAgICAgICBmaW5hbGx5OgogICAgICAgICAgICAgICAgICAgIHN0b3BfY2FuZGlkYXRlKGRhZW1vbik7ZGFlbW9uPU5vbmUK'
    'ICAgICAgICAgICAgcmFuay5idWlsZChtZWFzdXJlbWVudHMpCiAgICAgICAgICAgIChST09ULydyZWNhbGlicmF0ZScpLnVu'
    'bGluayhtaXNzaW5nX29rPVRydWUpCiAgICAgICAgY2FuZGlkYXRlcz17eFsnaWQnXTp4IGZvciB4IGluIENBTkRJREFURVN9'
    'CiAgICAgICAgY3VycmVudD1zZWxlY3RlZCBpZiBzZWxlY3RlZCE9J2F1dG8nIGVsc2UgbmV4dChpdGVyKHJhbmsuY2FuZGlk'
    'YXRlcygpKSxOb25lKQogICAgICAgIHdoaWxlIGN1cnJlbnQgYW5kIG5vdCBTVE9QOgogICAgICAgICAgICBjYW5kaWRhdGU9'
    'Y2FuZGlkYXRlc1tjdXJyZW50XQogICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICBzdGFnZSgnaGFuZHNoYWtlJywn'
    '0J/QvtC00LrQu9GO0YfQsNGOOiAnK2NhbmRpZGF0ZVsnbGFiZWwnXSw3NSxhY3RpdmU9RmFsc2UscGF0aD1jdXJyZW50KQog'
    'ICAgICAgICAgICAgICAgZGFlbW9uPXN0YXJ0X2NhbmRpZGF0ZShjYW5kaWRhdGUsaWRlbnRpdHkpCiAgICAgICAgICAgICAg'
    'ICBzdGFnZSgncm91dGluZycsJ9Cf0L7QtNC60LvRjtGH0LDRjiDRgtGA0LDRhNC40Log0Log0L/RgNC+0LLQtdGA0LXQvdC9'
    '0L7QvNGDINC80LDRgNGI0YDRg9GC0YMuJyw5MikKICAgICAgICAgICAgICAgIGRuc193YXJuaW5nID0gYWN0aXZhdGVfZnVs'
    'bChjYW5kaWRhdGVbJ2FkZHJlc3MnXSkKICAgICAgICAgICAgICAgIHN0YWdlKCdjb25uZWN0ZWQnLGNvbm5lY3RlZF9tZXNz'
    'YWdlKGNhbmRpZGF0ZVsnbGFiZWwnXSwgZG5zX3dhcm5pbmcpLDEwMCxhY3RpdmU9VHJ1ZSxwYXRoPWN1cnJlbnQsCiAgICAg'
    'ICAgICAgICAgICAgICAgICBtZXRyaWNzPXJhbmsuZGF0YVsnZW50cmllcyddW2N1cnJlbnRdLHNpbmNlPWludCh0aW1lLnRp'
    'bWUoKSksZXJyb3JfY29kZT0nJykKICAgICAgICAgICAgICAgIGZhaWx1cmVzPTA7c2xvdz0wO2xhc3RfdHJhZmZpYz10cmFm'
    'ZmljX3RvdGFsKCk7bmV4dF9zcGVlZD10aW1lLm1vbm90b25pYygpKzYwMCtzZWNyZXRzLnJhbmRiZWxvdyg2MCk7bmV4dF9l'
    'Z3Jlc3M9dGltZS5tb25vdG9uaWMoKSsyMAogICAgICAgICAgICAgICAgd2hpbGUgbm90IFNUT1A6CiAgICAgICAgICAgICAg'
    'ICAgICAgZm9yIF8gaW4gcmFuZ2UoMjAgaWYgcGFuaWNfZW5hYmxlZCgpIGVsc2UgNTApOgogICAgICAgICAgICAgICAgICAg'
    'ICAgICBpZiBTVE9QOmJyZWFrCiAgICAgICAgICAgICAgICAgICAgICAgIHRpbWUuc2xlZXAoLjEpCiAgICAgICAgICAgICAg'
    'ICAgICAgaWYgU1RPUDpicmVhawogICAgICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAgICAgICAgaWYg'
    'cG9saWN5IGlzIG5vdCBOb25lOnBvbGljeS5lbnN1cmVfcm91dGUoKQogICAgICAgICAgICAgICAgICAgICAgICBpZiBETlNf'
    'UFJPQ0VTUyBpcyBOb25lIG9yIEROU19QUk9DRVNTLnBvbGwoKSBpcyBub3QgTm9uZToKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIHN0YWdlKCdyZXBhaXJpbmcnLCfQn9C10YDQtdC30LDQv9GD0YHQutCw0Y4g0LfQsNGJ0LjRidGR0L3QvdGL0Lkg'
    'RE5TLicsOTAsYWN0aXZlPUZhbHNlLGVycm9yX2NvZGU9J3ByaXZhdGVfZG5zX3N0b3BwZWQnKQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgc3RhcnRfbmFtZXNwYWNlX2RucygpCiAgICAgICAgICAgICAgICAgICAgICAgIG5vdz10aW1lLm1vbm90'
    'b25pYygpCiAgICAgICAgICAgICAgICAgICAgICAgIGNoZWNrX2VncmVzcz1ib29sKGZhaWx1cmVzIG9yIG5vdz49bmV4dF9l'
    'Z3Jlc3MpCiAgICAgICAgICAgICAgICAgICAgICAgIGhlYWx0aHk9cGF0aF9oZWFsdGh5KGRhZW1vbixjaGVja19lZ3Jlc3M9'
    'Y2hlY2tfZWdyZXNzKQogICAgICAgICAgICAgICAgICAgICAgICBpZiBoZWFsdGh5IGFuZCBjaGVja19lZ3Jlc3M6CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBuZXh0X2VncmVzcz1ub3crMjAKICAgICAgICAgICAgICAgICAgICAgICAgaWYgaGVh'
    'bHRoeToKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRuc193YXJuaW5nID0gY2hlY2tfc3lzdGVtX2RucygpCiAgICAg'
    'ICAgICAgICAgICAgICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsUnVudGltZUVycm9yLHN1YnByb2Nlc3MuVGltZW91'
    'dEV4cGlyZWQpOmhlYWx0aHk9RmFsc2UKICAgICAgICAgICAgICAgICAgICBmYWlsdXJlcz0wIGlmIGhlYWx0aHkgZWxzZSBm'
    'YWlsdXJlcysxCiAgICAgICAgICAgICAgICAgICAgaWYgZmFpbHVyZXM+PTM6cmFpc2UgUnVudGltZUVycm9yKCdwYXRoX2hl'
    'YWx0aF9mYWlsZWQnKQogICAgICAgICAgICAgICAgICAgIGlmIG5vdCBoZWFsdGh5OgogICAgICAgICAgICAgICAgICAgICAg'
    'ICBzdGFnZSgnY2hlY2tpbmcnLCfQntGC0LLQtdGCINC30LDQtNC10YDQttC40LLQsNC10YLRgdGPLiDQn9GA0L7QstC10YDR'
    'j9GOINGC0LXQutGD0YnQuNC5INC80LDRgNGI0YDRg9GCLicsOTAsYWN0aXZlPUZhbHNlKQogICAgICAgICAgICAgICAgICAg'
    'ICAgICBjb250aW51ZQogICAgICAgICAgICAgICAgICAgIGlmIHRpbWUubW9ub3RvbmljKCk+PW5leHRfc3BlZWQ6CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgIHRyYWZmaWM9dHJhZmZpY190b3RhbCgpCiAgICAgICAgICAgICAgICAgICAgICAgIGlmIG5v'
    'dCBzbG93IGFuZCB0cmFmZmljLWxhc3RfdHJhZmZpYzw0MTk0MzA0OgogICAgICAgICAgICAgICAgICAgICAgICAgICAgbGFz'
    'dF90cmFmZmljPXRyYWZmaWM7bmV4dF9zcGVlZD10aW1lLm1vbm90b25pYygpKzYwMCtzZWNyZXRzLnJhbmRiZWxvdyg2MCkK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGxhc3RfdHJhZmZpYz10'
    'cmFmZmljCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzYW1wbGU9c3BlZWRfc2FtcGxlKDIwOTcxNTIpO2Jhc2VsaW5l'
    'PXJhbmsuZGF0YVsnZW50cmllcyddW2N1cnJlbnRdCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBkZWdyYWRlZD1zcGVl'
    'ZF9kZWdyYWRlZChzYW1wbGUsYmFzZWxpbmUpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzbG93PXNsb3crMSBpZiBk'
    'ZWdyYWRlZCBlbHNlIDAKICAgICAgICAgICAgICAgICAgICAgICAgICAgIG5leHRfc3BlZWQ9dGltZS5tb25vdG9uaWMoKSso'
    'MjAgaWYgc2xvdyBlbHNlIDYwMCtzZWNyZXRzLnJhbmRiZWxvdyg2MCkpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBp'
    'ZiBzbG93Pj0zOnJhaXNlIFJ1bnRpbWVFcnJvcignY29uZmlybWVkX3NwZWVkX2Ryb3AnKQogICAgICAgICAgICAgICAgICAg'
    'IHN0YWdlKCdjb25uZWN0ZWQnLGNvbm5lY3RlZF9tZXNzYWdlKGNhbmRpZGF0ZVsnbGFiZWwnXSwgZG5zX3dhcm5pbmcpLDEw'
    'MCxhY3RpdmU9VHJ1ZSxwYXRoPWN1cnJlbnQsZXJyb3JfY29kZT0nJykKICAgICAgICAgICAgZXhjZXB0IChPU0Vycm9yLFZh'
    'bHVlRXJyb3IsUnVudGltZUVycm9yLHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpIGFzIGV4YzoKICAgICAgICAgICAgICAg'
    'IGlmIFNUT1A6YnJlYWsKICAgICAgICAgICAgICAgIHJlYXNvbj1zdHIoZXhjKSBpZiByZS5mdWxsbWF0Y2goJ1thLXpfXXsx'
    'LDY0fScsc3RyKGV4YykpIGVsc2UgJ2Nvbm5lY3Rpb25fZmFpbGVkJwogICAgICAgICAgICAgICAgIyBBIG1pc3NpbmcgcGh5'
    'c2ljYWwgaW50ZXJmYWNlIGlzIG5vdCBhIHRyYW5zcG9ydCdzIGRlZmVhdC4KICAgICAgICAgICAgICAgIHRyeToKICAgICAg'
    'ICAgICAgICAgICAgICByb3V0ZT1waHlzaWNhbF9yb3V0ZSgpO2NhcnJpZXI9UGF0aCgnL3N5cy9jbGFzcy9uZXQnKS9yb3V0'
    'ZVsnZGV2J10vJ2NhcnJpZXInCiAgICAgICAgICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgICAgICAgICBvZmZs'
    'aW5lPWNhcnJpZXIuZXhpc3RzKCkgYW5kIGNhcnJpZXIucmVhZF90ZXh0KCkuc3RyaXAoKT09JzAnCiAgICAgICAgICAgICAg'
    'ICAgICAgZXhjZXB0IE9TRXJyb3I6CiAgICAgICAgICAgICAgICAgICAgICAgIG9wZXJzdGF0ZT1QYXRoKCcvc3lzL2NsYXNz'
    'L25ldCcpL3JvdXRlWydkZXYnXS8nb3BlcnN0YXRlJwogICAgICAgICAgICAgICAgICAgICAgICB0cnk6b2ZmbGluZT1vcGVy'
    'c3RhdGUuZXhpc3RzKCkgYW5kIG9wZXJzdGF0ZS5yZWFkX3RleHQoKS5zdHJpcCgpPT0nZG93bicKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgZXhjZXB0IE9TRXJyb3I6b2ZmbGluZT1GYWxzZQogICAgICAgICAgICAgICAgZXhjZXB0IChPU0Vycm9yLFJ1'
    'bnRpbWVFcnJvcik6b2ZmbGluZT1UcnVlCiAgICAgICAgICAgICAgICBpZiBub3Qgb2ZmbGluZToKICAgICAgICAgICAgICAg'
    'ICAgICBjdXJyZW50PXJlY292ZXJ5X3JvdXRlKHJhbmssY3VycmVudCxzZWxlY3RlZCxwYW5pY19lbmFibGVkKCkpCiAgICAg'
    'ICAgICAgICAgICBzdGFnZSgncmVwYWlyaW5nJywn0KHQstGP0LfRjCDQv9C+0YLQtdGA0Y/QvdCwLiDQn9C10YDQtdC60LvR'
    'jtGH0LDRjiDQt9Cw0YnQuNGJ0ZHQvdC90YvQuSDQvNCw0YDRiNGA0YPRgi4nIGlmIG5vdCBvZmZsaW5lIGVsc2UgJ9Ce0LbQ'
    'uNC00LDRjiDQstC+0YHRgdGC0LDQvdC+0LLQu9C10L3QuNGPINGE0LjQt9C40YfQtdGB0LrQvtC5INGB0LXRgtC4LicsNjUs'
    'CiAgICAgICAgICAgICAgICAgICAgICBhY3RpdmU9RmFsc2UsZXJyb3JfY29kZT1yZWFzb24pCiAgICAgICAgICAgICAgICBy'
    'ZWNvdmVyeV9wYXVzZSgoMSBpZiBub3Qgb2ZmbGluZSBlbHNlIDMpIGlmIHBhbmljX2VuYWJsZWQoKSBlbHNlICgzIGlmIG5v'
    'dCBvZmZsaW5lIGVsc2UgMTApKQogICAgICAgICAgICBmaW5hbGx5OgogICAgICAgICAgICAgICAgc3RvcF9jYW5kaWRhdGUo'
    'ZGFlbW9uKTtkYWVtb249Tm9uZQogICAgICAgIGlmIG5vdCBTVE9QOgogICAgICAgICAgICBzdGFnZSgnZmFpbGVkJywn0J3Q'
    'tdGCINC90LDRgdGC0YDQvtC10L3QvdGL0YUg0LzQsNGA0YjRgNGD0YLQvtCyLicsMCwKICAgICAgICAgICAgICAgICAgYWN0'
    'aXZlPUZhbHNlLGVycm9yX2NvZGU9J3JhbmtpbmdfZXhoYXVzdGVkJykKICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9y'
    'LFJ1bnRpbWVFcnJvcixzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKSBhcyBleGM6CiAgICAgICAgaWYgbm90IFNUT1A6CiAg'
    'ICAgICAgICAgIGNvZGU9c3RyKGV4YykgaWYgcmUuZnVsbG1hdGNoKCdbYS16X117MSw2NH0nLHN0cihleGMpKSBlbHNlICdj'
    'b25uZWN0aW9uX2ZhaWxlZCcKICAgICAgICAgICAgc3RhZ2UoJ2ZhaWxlZCcsJ9Cd0LUg0YPQtNCw0LvQvtGB0Ywg0L/QvtC0'
    '0LPQvtGC0L7QstC40YLRjCBWUE4uINCd0LDQttC80LjRgtC1IMKr0JLQvtGB0YHRgtCw0L3QvtCy0LjRgtGMwrsuJywwLGFj'
    'dGl2ZT1GYWxzZSxlcnJvcl9jb2RlPWNvZGUpCiAgICBmaW5hbGx5OgogICAgICAgIHN0b3BfY2FuZGlkYXRlKGRhZW1vbikK'
    'ICAgICAgICBpZiBTVE9QOnN0YWdlKCdvZmYnLCdWUE4g0LLRi9C60LvRjtGH0LXQvS4nLDAsYWN0aXZlPUZhbHNlKQo='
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
