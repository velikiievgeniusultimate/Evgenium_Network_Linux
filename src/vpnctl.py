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

MANAGER_VERSION = "0.6.6"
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

APP_ICON_SVG = r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><title>Evgenium Network</title><rect x="8" y="8" width="496" height="496" rx="96" fill="#19151c"/><g transform="translate(80 64) scale(3.2)" color="#ff586d"><g><path d="M10 6 C-4 17 1 29 12 38 C4 52 13 63 22 70 C17 82 28 98 34 112 C37 95 44 82 37 68 C48 55 49 46 41 36 C58 13 40 -4 10 6 Z" fill="#702a40"/><path d="M44 7 C10 -4 -8 12 8 27 C15 34 32 38 41 43 L46 31 C33 24 13 22 12 15 C18 9 31 8 44 7 Z" fill="currentColor"/><path d="M5 26 C-3 44 13 53 34 59 C38 61 40 64 41 67 L45 53 C31 44 10 42 11 34 Z" fill="currentColor"/><path d="M12 51 C8 67 21 77 33 80 L38 90 L41 75 C30 66 19 63 18 58 Z" fill="currentColor"/><path d="M22 76 C20 89 31 101 34 112 L39 93 C31 88 29 83 29 81 Z" fill="currentColor"/><path d="M39 8 C21 3 4 11 8 20 M7 34 C7 43 23 48 34 52 M16 60 C17 67 27 71 33 73" fill="none" stroke="#ffacb8" stroke-width="1.2" stroke-linecap="round"/></g><g transform="translate(110 0) scale(-1 1)"><path d="M10 6 C-4 17 1 29 12 38 C4 52 13 63 22 70 C17 82 28 98 34 112 C37 95 44 82 37 68 C48 55 49 46 41 36 C58 13 40 -4 10 6 Z" fill="#702a40"/><path d="M44 7 C10 -4 -8 12 8 27 C15 34 32 38 41 43 L46 31 C33 24 13 22 12 15 C18 9 31 8 44 7 Z" fill="currentColor"/><path d="M5 26 C-3 44 13 53 34 59 C38 61 40 64 41 67 L45 53 C31 44 10 42 11 34 Z" fill="currentColor"/><path d="M12 51 C8 67 21 77 33 80 L38 90 L41 75 C30 66 19 63 18 58 Z" fill="currentColor"/><path d="M22 76 C20 89 31 101 34 112 L39 93 C31 88 29 83 29 81 Z" fill="currentColor"/><path d="M39 8 C21 3 4 11 8 20 M7 34 C7 43 23 48 34 52 M16 60 C17 67 27 71 33 73" fill="none" stroke="#ffacb8" stroke-width="1.2" stroke-linecap="round"/></g></g></svg>'''

PLASMOID_METADATA = r'''{
  "KPlugin": {
    "Authors": [
      {
        "Name": "Evgenium"
      }
    ],
    "Category": "System Information",
    "Description": "Quick VPN switch for Evgenium Network Linux",
    "Icon": "evgenium-network",
    "Id": "com.evgenium.network",
    "Name": "Evgenium Network",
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
    toolTipMainText: "E-VPN"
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
                root.errorText = stderrText.length > 0 ? stderrText : (stdoutText.length > 0 ? stdoutText : "Не удалось открыть Evgenium Network")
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
Name=Evgenium Network
Comment=Evgenium VPN control and exclusions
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
    'dCB0aHJlYWRpbmcKaW1wb3J0IHVybGxpYi5wYXJzZQoKQVBQX05BTUUgPSAiRXZnZW5pdW0gTmV0d29yayIKVlBOID0gIi91'
    'c3IvbG9jYWwvYmluL3ZwbiIKSEVSRSA9IHBhdGhsaWIuUGF0aChfX2ZpbGVfXykucmVzb2x2ZSgpLnBhcmVudApRTUxfRklM'
    'RSA9IEhFUkUgLyAiZXZnZW5pdW1fZ3VpLnFtbCIKTUFYX0JPRFkgPSA2NCAqIDEwMjQKCgpkZWYgZmluZF9xbWxfcnVudGlt'
    'ZSgpIC0+IHN0ciB8IE5vbmU6CiAgICBmb3IgY2FuZGlkYXRlIGluICgKICAgICAgICAiL3Vzci9iaW4vcW1sNiIsCiAgICAg'
    'ICAgIi91c3IvYmluL3FtbC1xdDYiLAogICAgICAgICIvdXNyL2xpYi9xdDYvYmluL3FtbCIsCiAgICAgICAgIi91c3IvbGli'
    'NjQvcXQ2L2Jpbi9xbWwiLAogICAgICAgICIvdXNyL2Jpbi9xbWwiLAogICAgKToKICAgICAgICBpZiBwYXRobGliLlBhdGgo'
    'Y2FuZGlkYXRlKS5pc19maWxlKCkgYW5kIG9zLmFjY2VzcyhjYW5kaWRhdGUsIG9zLlhfT0spOgogICAgICAgICAgICByZXR1'
    'cm4gY2FuZGlkYXRlCiAgICByZXR1cm4gc2h1dGlsLndoaWNoKCJxbWw2Iikgb3Igc2h1dGlsLndoaWNoKCJxbWwtcXQ2Iikg'
    'b3Igc2h1dGlsLndoaWNoKCJxbWwiKQoKCmRlZiBydW5fdnBuKGFyZ3M6IGxpc3Rbc3RyXSwgdGltZW91dDogaW50ID0gNzUw'
    'LCBzZWNyZXRfaW5wdXQ6IHN0ciB8IE5vbmUgPSBOb25lKSAtPiBzdHI6CiAgICBzdGRpbl9vcHRpb25zID0geyJpbnB1dCI6'
    'IHNlY3JldF9pbnB1dH0gaWYgc2VjcmV0X2lucHV0IGlzIG5vdCBOb25lIGVsc2UgeyJzdGRpbiI6IHN1YnByb2Nlc3MuREVW'
    'TlVMTH0KICAgIGNwID0gc3VicHJvY2Vzcy5ydW4oCiAgICAgICAgW1ZQTiwgKmFyZ3NdLAogICAgICAgIHRleHQ9VHJ1ZSwK'
    'ICAgICAgICBzdGRvdXQ9c3VicHJvY2Vzcy5QSVBFLAogICAgICAgIHN0ZGVycj1zdWJwcm9jZXNzLlBJUEUsCiAgICAgICAg'
    'dGltZW91dD10aW1lb3V0LAogICAgICAgICoqc3RkaW5fb3B0aW9ucywKICAgICAgICBjaGVjaz1GYWxzZSwKICAgICkKICAg'
    'IGlmIGNwLnJldHVybmNvZGUgIT0gMDoKICAgICAgICBkZXRhaWwgPSAoY3Auc3RkZXJyIG9yIGNwLnN0ZG91dCBvciBmImV4'
    'aXQge2NwLnJldHVybmNvZGV9Iikuc3RyaXAoKQogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcihkZXRhaWwpCiAgICByZXR1'
    'cm4gKGNwLnN0ZG91dCBvciAiIikuc3RyaXAoKQoKCmRlZiBydW5fdnBuX2pzb24oYXJnczogbGlzdFtzdHJdKSAtPiBkaWN0'
    'OgogICAgcmF3ID0gcnVuX3ZwbihhcmdzLCB0aW1lb3V0PTEwKQogICAgdHJ5OgogICAgICAgIGRhdGEgPSBqc29uLmxvYWRz'
    'KHJhdykKICAgIGV4Y2VwdCBqc29uLkpTT05EZWNvZGVFcnJvciBhcyBleGM6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9y'
    'KGYiVlBOIE1hbmFnZXIg0LLQtdGA0L3Rg9C7INC90LXQutC+0YDRgNC10LrRgtC90YvQuSBKU09OOiB7ZXhjfSIpIGZyb20g'
    'ZXhjCiAgICBpZiBub3QgaXNpbnN0YW5jZShkYXRhLCBkaWN0KToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoIlZQTiBN'
    'YW5hZ2VyINCy0LXRgNC90YPQuyDQvdC10L7QttC40LTQsNC90L3Ri9C5INC+0YLQstC10YIuIikKICAgIHJldHVybiBkYXRh'
    'CgoKZGVmIGVuY29kZV91aV9wYXlsb2FkKHBheWxvYWQ6IGRpY3QpIC0+IHN0cjoKICAgIHJhdyA9IGpzb24uZHVtcHMocGF5'
    'bG9hZCwgZW5zdXJlX2FzY2lpPUZhbHNlLCBzZXBhcmF0b3JzPSgiLCIsICI6IikpCiAgICBxdW90ZWQgPSB1cmxsaWIucGFy'
    'c2UucXVvdGUocmF3LCBzYWZlPSIiKQogICAgcmV0dXJuIGJhc2U2NC5iNjRlbmNvZGUocXVvdGVkLmVuY29kZSgiYXNjaWki'
    'KSkuZGVjb2RlKCJhc2NpaSIpCgoKY2xhc3MgUHVibGljUG9ydDoKICAgIGRlZiBfX2luaXRfXyhzZWxmKToKICAgICAgICBz'
    'ZWxmLmxvY2sgPSB0aHJlYWRpbmcuTG9jaygpCiAgICAgICAgc2VsZi5wcm9jZXNzID0gTm9uZQogICAgICAgIHNlbGYuYWRk'
    'cmVzcyA9ICIiCgogICAgZGVmIHN0YXR1cyhzZWxmKToKICAgICAgICB3aXRoIHNlbGYubG9jazoKICAgICAgICAgICAgaWYg'
    'c2VsZi5wcm9jZXNzIGFuZCBzZWxmLnByb2Nlc3MucG9sbCgpIGlzIG5vdCBOb25lOgogICAgICAgICAgICAgICAgc2VsZi5f'
    'Y2xvc2UoKQogICAgICAgICAgICByZXR1cm4gc2VsZi5hZGRyZXNzCgogICAgZGVmIF9jbG9zZShzZWxmKToKICAgICAgICBp'
    'ZiBzZWxmLnByb2Nlc3M6CiAgICAgICAgICAgIHNlbGYucHJvY2Vzcy5zdGRpbi5jbG9zZSgpCiAgICAgICAgICAgIHNlbGYu'
    'cHJvY2Vzcy53YWl0KHRpbWVvdXQ9NSkKICAgICAgICAgICAgc2VsZi5wcm9jZXNzLnN0ZG91dC5jbG9zZSgpCiAgICAgICAg'
    'ICAgIHNlbGYucHJvY2Vzcy5zdGRlcnIuY2xvc2UoKQogICAgICAgICAgICBzZWxmLnByb2Nlc3MgPSBOb25lCiAgICAgICAg'
    'c2VsZi5hZGRyZXNzID0gIiIKCiAgICBkZWYgY2xvc2Uoc2VsZik6CiAgICAgICAgd2l0aCBzZWxmLmxvY2s6CiAgICAgICAg'
    'ICAgIHNlbGYuX2Nsb3NlKCkKCiAgICBkZWYgb3BlbihzZWxmLCBwb3J0LCBwcm90b2NvbCk6CiAgICAgICAgaWYgdHlwZShw'
    'b3J0KSBpcyBub3QgaW50IG9yIG5vdCAxIDw9IHBvcnQgPD0gNjU1MzUgb3IgcHJvdG9jb2wgbm90IGluICgidGNwIiwidWRw'
    'IiwiYm90aCIpOgogICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCLQktCy0LXQtNC40YLQtSDQu9C+0LrQsNC70YzQvdGL'
    '0Lkg0L/QvtGA0YIg0L7RgiAxINC00L4gNjU1MzUuIikKICAgICAgICB3aXRoIHNlbGYubG9jazoKICAgICAgICAgICAgc2Vs'
    'Zi5fY2xvc2UoKQogICAgICAgICAgICBjaGlsZCA9IHN1YnByb2Nlc3MuUG9wZW4oCiAgICAgICAgICAgICAgICBbIi91c3Iv'
    'YmluL3N1ZG8iLCItbiIsIi91c3IvbG9jYWwvc2Jpbi92cG5jdGwiLCJpbnRlcm5hbC1wdWJsaWMtcG9ydCIsc3RyKHBvcnQp'
    'LHByb3RvY29sXSwKICAgICAgICAgICAgICAgIHN0ZGluPXN1YnByb2Nlc3MuUElQRSwgc3Rkb3V0PXN1YnByb2Nlc3MuUElQ'
    'RSwgc3RkZXJyPXN1YnByb2Nlc3MuUElQRSwgdGV4dD1UcnVlKQogICAgICAgICAgICBzZWxmLnByb2Nlc3MgPSBjaGlsZAog'
    'ICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICByZWFkYWJsZSwgXywgXyA9IHNlbGVjdC5zZWxlY3QoW2NoaWxkLnN0'
    'ZG91dF0sIFtdLCBbXSwgMjUpCiAgICAgICAgICAgICAgICBhZGRyZXNzID0gY2hpbGQuc3Rkb3V0LnJlYWRsaW5lKCkuc3Ry'
    'aXAoKSBpZiByZWFkYWJsZSBlbHNlICIiCiAgICAgICAgICAgICAgICBpZiBub3QgcmUuZnVsbG1hdGNoKHIiMTk1XC4yMDlc'
    'LjIxMVwuMTYzOjMyWzAxXVswLTldezJ9IiwgYWRkcmVzcyk6CiAgICAgICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVy'
    'cm9yKCJIU1ZEUyDQvdC1INC+0YLQutGA0YvQuyDQv9C+0YDRgi4g0J/RgNC+0LLQtdGA0YzRgtC1INGC0L7QutC10L0g0Lgg'
    '0YHQstGP0LfRjCDRgSDRgdC10YDQstC10YDQvtC8LiIpCiAgICAgICAgICAgICAgICBzZWxmLmFkZHJlc3MgPSBhZGRyZXNz'
    'CiAgICAgICAgICAgIGV4Y2VwdCBCYXNlRXhjZXB0aW9uOgogICAgICAgICAgICAgICAgc2VsZi5fY2xvc2UoKQogICAgICAg'
    'ICAgICAgICAgcmFpc2UKCgpjbGFzcyBBcGlTZXJ2ZXIoaHR0cC5zZXJ2ZXIuVGhyZWFkaW5nSFRUUFNlcnZlcik6CiAgICBk'
    'YWVtb25fdGhyZWFkcyA9IFRydWUKICAgIGFsbG93X3JldXNlX2FkZHJlc3MgPSBGYWxzZQoKICAgIGRlZiBfX2luaXRfXyhz'
    'ZWxmLCBhZGRyZXNzLCBoYW5kbGVyLCB0b2tlbjogc3RyKToKICAgICAgICBzdXBlcigpLl9faW5pdF9fKGFkZHJlc3MsIGhh'
    'bmRsZXIpCiAgICAgICAgc2VsZi50b2tlbiA9IHRva2VuCiAgICAgICAgc2VsZi5wdWJsaWNfcG9ydCA9IFB1YmxpY1BvcnQo'
    'KQoKCmNsYXNzIEhhbmRsZXIoaHR0cC5zZXJ2ZXIuQmFzZUhUVFBSZXF1ZXN0SGFuZGxlcik6CiAgICBzZXJ2ZXI6IEFwaVNl'
    'cnZlcgoKICAgIGRlZiBsb2dfbWVzc2FnZShzZWxmLCBfZm9ybWF0OiBzdHIsICpfYXJncykgLT4gTm9uZToKICAgICAgICBy'
    'ZXR1cm4KCiAgICBkZWYgX2hlYWRlcnMoc2VsZiwgc3RhdHVzOiBpbnQgPSAyMDAsIGNvbnRlbnRfdHlwZTogc3RyID0gImFw'
    'cGxpY2F0aW9uL2pzb247IGNoYXJzZXQ9dXRmLTgiKSAtPiBOb25lOgogICAgICAgIHNlbGYuc2VuZF9yZXNwb25zZShzdGF0'
    'dXMpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigiQ29udGVudC1UeXBlIiwgY29udGVudF90eXBlKQogICAgICAgIHNlbGYu'
    'c2VuZF9oZWFkZXIoIkNhY2hlLUNvbnRyb2wiLCAibm8tc3RvcmUiKQogICAgICAgIHNlbGYuc2VuZF9oZWFkZXIoIkFjY2Vz'
    'cy1Db250cm9sLUFsbG93LU9yaWdpbiIsICIqIikKICAgICAgICBzZWxmLnNlbmRfaGVhZGVyKCJBY2Nlc3MtQ29udHJvbC1B'
    'bGxvdy1IZWFkZXJzIiwgIkNvbnRlbnQtVHlwZSwgWC1Fdmdlbml1bS1Ub2tlbiIpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRl'
    'cigiQWNjZXNzLUNvbnRyb2wtQWxsb3ctTWV0aG9kcyIsICJHRVQsIFBPU1QsIE9QVElPTlMiKQogICAgICAgIHNlbGYuZW5k'
    'X2hlYWRlcnMoKQoKICAgIGRlZiBfanNvbihzZWxmLCBwYXlsb2FkOiBkaWN0LCBzdGF0dXM6IGludCA9IDIwMCkgLT4gTm9u'
    'ZToKICAgICAgICBkYXRhID0ganNvbi5kdW1wcyhwYXlsb2FkLCBlbnN1cmVfYXNjaWk9RmFsc2UsIHNlcGFyYXRvcnM9KCIs'
    'IiwgIjoiKSkuZW5jb2RlKCJ1dGYtOCIpCiAgICAgICAgc2VsZi5zZW5kX3Jlc3BvbnNlKHN0YXR1cykKICAgICAgICBzZWxm'
    'LnNlbmRfaGVhZGVyKCJDb250ZW50LVR5cGUiLCAiYXBwbGljYXRpb24vanNvbjsgY2hhcnNldD11dGYtOCIpCiAgICAgICAg'
    'c2VsZi5zZW5kX2hlYWRlcigiQ29udGVudC1MZW5ndGgiLCBzdHIobGVuKGRhdGEpKSkKICAgICAgICBzZWxmLnNlbmRfaGVh'
    'ZGVyKCJDYWNoZS1Db250cm9sIiwgIm5vLXN0b3JlIikKICAgICAgICBzZWxmLnNlbmRfaGVhZGVyKCJBY2Nlc3MtQ29udHJv'
    'bC1BbGxvdy1PcmlnaW4iLCAiKiIpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigiQWNjZXNzLUNvbnRyb2wtQWxsb3ctSGVh'
    'ZGVycyIsICJDb250ZW50LVR5cGUsIFgtRXZnZW5pdW0tVG9rZW4iKQogICAgICAgIHNlbGYuc2VuZF9oZWFkZXIoIkFjY2Vz'
    'cy1Db250cm9sLUFsbG93LU1ldGhvZHMiLCAiR0VULCBQT1NULCBPUFRJT05TIikKICAgICAgICB0cnk6CiAgICAgICAgICAg'
    'IHNlbGYuZW5kX2hlYWRlcnMoKQogICAgICAgICAgICBzZWxmLndmaWxlLndyaXRlKGRhdGEpCiAgICAgICAgZXhjZXB0IChC'
    'cm9rZW5QaXBlRXJyb3IsIENvbm5lY3Rpb25SZXNldEVycm9yKToKICAgICAgICAgICAgIyBUaGUgVUkgbWF5IGhhdmUgY2xv'
    'c2VkIG9yIGNhbmNlbGVkIGEgcG9sbC4gRG8gbm90IGVtaXQgYSBzZWNvbmQgcmVzcG9uc2UuCiAgICAgICAgICAgIHJldHVy'
    'bgoKICAgIGRlZiBfYXV0aG9yaXplZChzZWxmKSAtPiBib29sOgogICAgICAgIHJldHVybiBzZWNyZXRzLmNvbXBhcmVfZGln'
    'ZXN0KAogICAgICAgICAgICBzZWxmLmhlYWRlcnMuZ2V0KCJYLUV2Z2VuaXVtLVRva2VuIiwgIiIpLAogICAgICAgICAgICBz'
    'ZWxmLnNlcnZlci50b2tlbiwKICAgICAgICApCgogICAgZGVmIF9yZXF1aXJlX2F1dGgoc2VsZikgLT4gYm9vbDoKICAgICAg'
    'ICBpZiBzZWxmLl9hdXRob3JpemVkKCk6CiAgICAgICAgICAgIHJldHVybiBUcnVlCiAgICAgICAgc2VsZi5fanNvbih7Im9r'
    'IjogRmFsc2UsICJlcnJvciI6ICJ1bmF1dGhvcml6ZWQifSwgNDAzKQogICAgICAgIHJldHVybiBGYWxzZQoKICAgIGRlZiBf'
    'cmVhZF9qc29uKHNlbGYpIC0+IGRpY3Q6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBsZW5ndGggPSBpbnQoc2VsZi5oZWFk'
    'ZXJzLmdldCgiQ29udGVudC1MZW5ndGgiLCAiMCIpKQogICAgICAgIGV4Y2VwdCBWYWx1ZUVycm9yIGFzIGV4YzoKICAgICAg'
    'ICAgICAgcmFpc2UgUnVudGltZUVycm9yKCLQndC10LrQvtGA0YDQtdC60YLQvdGL0LkgQ29udGVudC1MZW5ndGguIikgZnJv'
    'bSBleGMKICAgICAgICBpZiBsZW5ndGggPCAwIG9yIGxlbmd0aCA+IE1BWF9CT0RZOgogICAgICAgICAgICByYWlzZSBSdW50'
    'aW1lRXJyb3IoItCh0LvQuNGI0LrQvtC8INCx0L7Qu9GM0YjQvtC5INC30LDQv9GA0L7RgS4iKQogICAgICAgIHJhdyA9IHNl'
    'bGYucmZpbGUucmVhZChsZW5ndGgpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBwYXlsb2FkID0ganNvbi5sb2FkcyhyYXcu'
    'ZGVjb2RlKCJ1dGYtOCIpIGlmIHJhdyBlbHNlICJ7fSIpCiAgICAgICAgZXhjZXB0IChVbmljb2RlRGVjb2RlRXJyb3IsIGpz'
    'b24uSlNPTkRlY29kZUVycm9yKSBhcyBleGM6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcihmItCd0LXQutC+0YDR'
    'gNC10LrRgtC90YvQuSBKU09OOiB7ZXhjfSIpIGZyb20gZXhjCiAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UocGF5bG9hZCwg'
    'ZGljdCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigi0J7QttC40LTQsNC70YHRjyBKU09OIG9iamVjdC4iKQog'
    'ICAgICAgIHJldHVybiBwYXlsb2FkCgogICAgZGVmIGRvX09QVElPTlMoc2VsZikgLT4gTm9uZToKICAgICAgICBzZWxmLl9o'
    'ZWFkZXJzKDIwNCkKCiAgICBkZWYgZG9fR0VUKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgaWYgbm90IHNlbGYuX3JlcXVpcmVf'
    'YXV0aCgpOgogICAgICAgICAgICByZXR1cm4KICAgICAgICB0cnk6CiAgICAgICAgICAgIGlmIHNlbGYucGF0aCA9PSAiL2Fw'
    'aS9zdGF0ZSI6CiAgICAgICAgICAgICAgICBzdGF0ZSA9IHJ1bl92cG5fanNvbihbInVpIiwgInN0YXRlIl0pCiAgICAgICAg'
    'ICAgICAgICBzdGF0ZVsicHVibGljX3BvcnQiXSA9IHNlbGYuc2VydmVyLnB1YmxpY19wb3J0LnN0YXR1cygpCiAgICAgICAg'
    'ICAgICAgICBzZWxmLl9qc29uKHsib2siOiBUcnVlLCAic3RhdGUiOiBzdGF0ZX0pCiAgICAgICAgICAgICAgICByZXR1cm4K'
    'ICAgICAgICAgICAgaWYgc2VsZi5wYXRoID09ICIvYXBpL3J1bm5pbmciOgogICAgICAgICAgICAgICAgc2VsZi5fanNvbih7'
    'Im9rIjogVHJ1ZSwgInJ1bm5pbmciOiBydW5fdnBuX2pzb24oWyJ1aSIsICJydW5uaW5nIl0pfSkKICAgICAgICAgICAgICAg'
    'IHJldHVybgogICAgICAgICAgICBpZiBzZWxmLnBhdGggPT0gIi9hcGkvaGVhbHRoIjoKICAgICAgICAgICAgICAgIHNlbGYu'
    'X2pzb24oeyJvayI6IFRydWUsICJhcHAiOiBBUFBfTkFNRX0pCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAg'
    'c2VsZi5fanNvbih7Im9rIjogRmFsc2UsICJlcnJvciI6ICJub3QgZm91bmQifSwgNDA0KQogICAgICAgIGV4Y2VwdCBFeGNl'
    'cHRpb24gYXMgZXhjOgogICAgICAgICAgICBzZWxmLl9qc29uKHsib2siOiBGYWxzZSwgImVycm9yIjogc3RyKGV4Yyl9LCA1'
    'MDApCgogICAgZGVmIGRvX1BPU1Qoc2VsZikgLT4gTm9uZToKICAgICAgICBpZiBub3Qgc2VsZi5fcmVxdWlyZV9hdXRoKCk6'
    'CiAgICAgICAgICAgIHJldHVybgogICAgICAgIHRyeToKICAgICAgICAgICAgcGF5bG9hZCA9IHNlbGYuX3JlYWRfanNvbigp'
    'CiAgICAgICAgICAgIGlmIHNlbGYucGF0aCA9PSAiL2FwaS9hY3Rpb24iOgogICAgICAgICAgICAgICAgYWN0aW9uID0gcGF5'
    'bG9hZC5nZXQoImFjdGlvbiIpCiAgICAgICAgICAgICAgICBpZiBhY3Rpb24gPT0gImxpdmUtc3VwcG9ydCI6CiAgICAgICAg'
    'ICAgICAgICAgICAgY29tbWFuZCA9IFsiL3Vzci9iaW4vc3VkbyIsIi1uIiwiL3Vzci9sb2NhbC9zYmluL3ZwbmN0bCIsImlu'
    'dGVybmFsLWxpdmUtc3VwcG9ydCJdCiAgICAgICAgICAgICAgICAgICAgZm9yIG5hbWUsIGZsYWcgaW4gKCgieC10ZXJtaW5h'
    'bC1lbXVsYXRvciIsIi1lIiksKCJrb25zb2xlIiwiLWUiKSwoImdub21lLXRlcm1pbmFsIiwiLS0iKSwoInhmY2U0LXRlcm1p'
    'bmFsIiwiLXgiKSwoInh0ZXJtIiwiLWUiKSk6CiAgICAgICAgICAgICAgICAgICAgICAgIGV4ZWN1dGFibGUgPSBzaHV0aWwu'
    'd2hpY2gobmFtZSkKICAgICAgICAgICAgICAgICAgICAgICAgaWYgZXhlY3V0YWJsZToKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIHN1YnByb2Nlc3MuUG9wZW4oW2V4ZWN1dGFibGUsZmxhZywqY29tbWFuZF0sc3RhcnRfbmV3X3Nlc3Npb249VHJ1'
    'ZSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNlbGYuX2pzb24oeyJvayI6IFRydWUsICJvdXRwdXQiOiAiIn0pCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3Io'
    'ItCe0YLQutGA0L7QudGC0LUg0YLQtdGA0LzQuNC90LDQuyDQuCDQstGL0L/QvtC70L3QuNGC0LUgdnBuIGxpdmUtc3VwcG9y'
    'dC4iKQogICAgICAgICAgICAgICAgaWYgYWN0aW9uIGluICgicHVibGljLW9wZW4iLCJwdWJsaWMtY2xvc2UiKToKICAgICAg'
    'ICAgICAgICAgICAgICBpZiBhY3Rpb24gPT0gInB1YmxpYy1vcGVuIjoKICAgICAgICAgICAgICAgICAgICAgICAgc2VsZi5z'
    'ZXJ2ZXIucHVibGljX3BvcnQub3BlbihwYXlsb2FkLmdldCgicG9ydCIpLHBheWxvYWQuZ2V0KCJwcm90b2NvbCIpKQogICAg'
    'ICAgICAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICAgICAgICAgIHNlbGYuc2VydmVyLnB1YmxpY19wb3J0LmNs'
    'b3NlKCkKICAgICAgICAgICAgICAgICAgICBzZWxmLl9qc29uKHsib2siOiBUcnVlLCAib3V0cHV0Ijogc2VsZi5zZXJ2ZXIu'
    'cHVibGljX3BvcnQuc3RhdHVzKCl9KQogICAgICAgICAgICAgICAgICAgIHJldHVybgogICAgICAgICAgICAgICAgaWYgYWN0'
    'aW9uID09ICJ0b2tlbi1zYXZlIjoKICAgICAgICAgICAgICAgICAgICBzZWxmLnNlcnZlci5wdWJsaWNfcG9ydC5jbG9zZSgp'
    'CiAgICAgICAgICAgICAgICB0b2tlbiA9IGVuY29kZV91aV9wYXlsb2FkKHBheWxvYWQpCiAgICAgICAgICAgICAgICBvdXRw'
    'dXQgPSBydW5fdnBuKFsidWkiLCAiYWN0aW9uIiwgIi0iXSwgc2VjcmV0X2lucHV0PXRva2VuKQogICAgICAgICAgICAgICAg'
    'cmVwbHkgPSB7Im9rIjogVHJ1ZSwgIm91dHB1dCI6IG91dHB1dH0KICAgICAgICAgICAgICAgIGlmIHBheWxvYWQuZ2V0KCJh'
    'Y3Rpb24iKSA9PSAidG9rZW4tc2F2ZSI6CiAgICAgICAgICAgICAgICAgICAgcmVwbHlbInN0YXRlIl0gPSBydW5fdnBuX2pz'
    'b24oWyJ1aSIsICJzdGF0ZSJdKQogICAgICAgICAgICAgICAgc2VsZi5fanNvbihyZXBseSkKICAgICAgICAgICAgICAgIHJl'
    'dHVybgogICAgICAgICAgICBpZiBzZWxmLnBhdGggPT0gIi9hcGkvdG9nZ2xlIjoKICAgICAgICAgICAgICAgIG91dHB1dCA9'
    'IHJ1bl92cG4oWyJ0b2dnbGUiXSkKICAgICAgICAgICAgICAgIHNlbGYuX2pzb24oeyJvayI6IFRydWUsICJvdXRwdXQiOiBv'
    'dXRwdXQsICJzdGF0ZSI6IHJ1bl92cG5fanNvbihbInVpIiwgInN0YXRlIl0pfSkKICAgICAgICAgICAgICAgIHJldHVybgog'
    'ICAgICAgICAgICBzZWxmLl9qc29uKHsib2siOiBGYWxzZSwgImVycm9yIjogIm5vdCBmb3VuZCJ9LCA0MDQpCiAgICAgICAg'
    'ZXhjZXB0IEV4Y2VwdGlvbiBhcyBleGM6CiAgICAgICAgICAgIHNlbGYuX2pzb24oeyJvayI6IEZhbHNlLCAiZXJyb3IiOiBz'
    'dHIoZXhjKX0sIDUwMCkKCgpkZWYgc3RhdGVfbG9nX3BhdGgoKSAtPiBwYXRobGliLlBhdGg6CiAgICByb290ID0gcGF0aGxp'
    'Yi5QYXRoKG9zLmVudmlyb24uZ2V0KCJYREdfU1RBVEVfSE9NRSIsIHBhdGhsaWIuUGF0aC5ob21lKCkgLyAiLmxvY2FsIiAv'
    'ICJzdGF0ZSIpKQogICAgcGF0aCA9IHJvb3QgLyAiZXZnZW5pdW0tbmV0d29yayIgLyAiZ3VpLmxvZyIKICAgIHBhdGgucGFy'
    'ZW50Lm1rZGlyKHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIHJldHVybiBwYXRoCgoKZGVmIGxhdW5jaF9kZXRh'
    'Y2hlZCgpIC0+IGludDoKICAgIGlmIG5vdCBRTUxfRklMRS5pc19maWxlKCk6CiAgICAgICAgcHJpbnQoZiLQndC1INC90LDQ'
    'udC00LXQvSDQuNC90YLQtdGA0YTQtdC50YE6IHtRTUxfRklMRX0iLCBmaWxlPXN5cy5zdGRlcnIpCiAgICAgICAgcmV0dXJu'
    'IDEKICAgIGlmIG5vdCBmaW5kX3FtbF9ydW50aW1lKCk6CiAgICAgICAgcHJpbnQoItCd0LUg0L3QsNC50LTQtdC9IFF0IDYg'
    'UU1MIHJ1bnRpbWUgKEFyY2g6IHF0Ni1kZWNsYXJhdGl2ZTsgRmVkb3JhOiBxdDYtcXRkZWNsYXJhdGl2ZS1kZXZlbCkuIiwg'
    'ZmlsZT1zeXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCiAgICBsb2dfcGF0aCA9IHN0YXRlX2xvZ19wYXRoKCkKICAgIHdp'
    'dGggbG9nX3BhdGgub3BlbigiYWIiLCBidWZmZXJpbmc9MCkgYXMgbG9nOgogICAgICAgIHN1YnByb2Nlc3MuUG9wZW4oCiAg'
    'ICAgICAgICAgIFtzeXMuZXhlY3V0YWJsZSwgc3RyKHBhdGhsaWIuUGF0aChfX2ZpbGVfXykucmVzb2x2ZSgpKV0sCiAgICAg'
    'ICAgICAgIHN0ZGluPXN1YnByb2Nlc3MuREVWTlVMTCwKICAgICAgICAgICAgc3Rkb3V0PWxvZywKICAgICAgICAgICAgc3Rk'
    'ZXJyPWxvZywKICAgICAgICAgICAgc3RhcnRfbmV3X3Nlc3Npb249VHJ1ZSwKICAgICAgICAgICAgY2xvc2VfZmRzPVRydWUs'
    'CiAgICAgICAgKQogICAgcmV0dXJuIDAKCgpkZWYgcnVuX2d1aSgpIC0+IGludDoKICAgIHFtbCA9IGZpbmRfcW1sX3J1bnRp'
    'bWUoKQogICAgaWYgbm90IHFtbDoKICAgICAgICBwcmludCgi0J3QtSDQvdCw0LnQtNC10L0gUXQgNiBRTUwgcnVudGltZSAo'
    'QXJjaDogcXQ2LWRlY2xhcmF0aXZlOyBGZWRvcmE6IHF0Ni1xdGRlY2xhcmF0aXZlLWRldmVsKS4iLCBmaWxlPXN5cy5zdGRl'
    'cnIpCiAgICAgICAgcmV0dXJuIDEKICAgIGlmIG5vdCBRTUxfRklMRS5pc19maWxlKCk6CiAgICAgICAgcHJpbnQoZiLQndC1'
    'INC90LDQudC00LXQvSDQuNC90YLQtdGA0YTQtdC50YE6IHtRTUxfRklMRX0iLCBmaWxlPXN5cy5zdGRlcnIpCiAgICAgICAg'
    'cmV0dXJuIDEKCiAgICB0b2tlbiA9IHNlY3JldHMudG9rZW5fdXJsc2FmZSgzMikKICAgIHNlcnZlciA9IEFwaVNlcnZlcigo'
    'IjEyNy4wLjAuMSIsIDApLCBIYW5kbGVyLCB0b2tlbikKICAgIHBvcnQgPSBpbnQoc2VydmVyLnNlcnZlcl9hZGRyZXNzWzFd'
    'KQogICAgdGhyZWFkID0gdGhyZWFkaW5nLlRocmVhZCh0YXJnZXQ9c2VydmVyLnNlcnZlX2ZvcmV2ZXIsIG5hbWU9ImV2Z2Vu'
    'aXVtLWd1aS1hcGkiLCBkYWVtb249VHJ1ZSkKICAgIHRocmVhZC5zdGFydCgpCgogICAgZW52ID0gb3MuZW52aXJvbi5jb3B5'
    'KCkKICAgIGVudi5zZXRkZWZhdWx0KCJRVF9RVUlDS19DT05UUk9MU19TVFlMRSIsICJCYXNpYyIpCiAgICBlbnYuc2V0ZGVm'
    'YXVsdCgiUU1MX0RJU0FCTEVfRElTS19DQUNIRSIsICIwIikKCiAgICB0cnk6CiAgICAgICAgY3AgPSBzdWJwcm9jZXNzLnJ1'
    'bigKICAgICAgICAgICAgW3FtbCwgc3RyKFFNTF9GSUxFKSwgIi0tIiwgc3RyKHBvcnQpLCB0b2tlbl0sCiAgICAgICAgICAg'
    'IGVudj1lbnYsCiAgICAgICAgICAgIGNoZWNrPUZhbHNlLAogICAgICAgICkKICAgICAgICByZXR1cm4gaW50KGNwLnJldHVy'
    'bmNvZGUpCiAgICBmaW5hbGx5OgogICAgICAgIHNlcnZlci5wdWJsaWNfcG9ydC5jbG9zZSgpCiAgICAgICAgc2VydmVyLnNo'
    'dXRkb3duKCkKICAgICAgICBzZXJ2ZXIuc2VydmVyX2Nsb3NlKCkKICAgICAgICB0aHJlYWQuam9pbih0aW1lb3V0PTIpCgoK'
    'ZGVmIHNlbGZfdGVzdCgpIC0+IGludDoKICAgIHNhbXBsZSA9IHsiYWN0aW9uIjogImFwcF9hZGQiLCAidGFyZ2V0IjogIi9v'
    'cHQvZXhhbXBsZS9iaW4vYXBwIn0KICAgIHRva2VuID0gZW5jb2RlX3VpX3BheWxvYWQoc2FtcGxlKQogICAgZGVjb2RlZCA9'
    'IHVybGxpYi5wYXJzZS51bnF1b3RlKGJhc2U2NC5iNjRkZWNvZGUodG9rZW4pLmRlY29kZSgiYXNjaWkiKSkKICAgIGFzc2Vy'
    'dCBqc29uLmxvYWRzKGRlY29kZWQpID09IHNhbXBsZQogICAgYXNzZXJ0IE1BWF9CT0RZIDw9IDEwMjQgKiAxMDI0CiAgICBx'
    'bWwgPSBIRVJFIC8gImV2Z2VuaXVtX2d1aS5xbWwiCiAgICBpZiBxbWwuZXhpc3RzKCk6CiAgICAgICAgdGV4dCA9IHFtbC5y'
    'ZWFkX3RleHQoZW5jb2Rpbmc9InV0Zi04IikKICAgICAgICBhc3NlcnQgIkV2Z2VuaXVtIE5ldHdvcmsiIGluIHRleHQKICAg'
    'ICAgICBhc3NlcnQgIi9hcGkvcnVubmluZyIgaW4gdGV4dAogICAgICAgIGFzc2VydCAiL2FwaS9hY3Rpb24iIGluIHRleHQK'
    'ICAgIHByaW50KCJldmdlbml1bS1ndWkgc2VsZi10ZXN0IE9LIikKICAgIHJldHVybiAwCgoKZGVmIG1haW4oKSAtPiBpbnQ6'
    'CiAgICBpZiAiLS1zZWxmLXRlc3QiIGluIHN5cy5hcmd2OgogICAgICAgIHJldHVybiBzZWxmX3Rlc3QoKQogICAgaWYgIi0t'
    'ZGV0YWNoIiBpbiBzeXMuYXJndjoKICAgICAgICByZXR1cm4gbGF1bmNoX2RldGFjaGVkKCkKICAgIHJldHVybiBydW5fZ3Vp'
    'KCkKCgppZiBfX25hbWVfXyA9PSAiX19tYWluX18iOgogICAgcmFpc2UgU3lzdGVtRXhpdChtYWluKCkpCg=='
)

STANDALONE_GUI_QML_B64 = (
    'aW1wb3J0IFF0UXVpY2sKaW1wb3J0IFF0UW1sCmltcG9ydCBRdFF1aWNrLkNvbnRyb2xzIGFzIEMKaW1wb3J0IFF0UXVpY2su'
    'TGF5b3V0cwoKQy5BcHBsaWNhdGlvbldpbmRvdyB7CiAgICBpZDogcm9vdAogICAgd2lkdGg6IDEwNDAKICAgIGhlaWdodDog'
    'NzAwCiAgICBtaW5pbXVtV2lkdGg6IDg2MAogICAgbWluaW11bUhlaWdodDogNTgwCiAgICB2aXNpYmxlOiB0cnVlCiAgICB0'
    'aXRsZTogIkV2Z2VuaXVtIE5ldHdvcmsiCiAgICBjb2xvcjogIiMxNDEyMTciCiAgICBmbGFnczogUXQuV2luZG93IHwgUXQu'
    'RnJhbWVsZXNzV2luZG93SGludCB8IFF0LldpbmRvd1N5c3RlbU1lbnVIaW50IHwgUXQuV2luZG93TWluaW1pemVCdXR0b25I'
    'aW50CgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29sb3IgYmc6ICIjMTQxMjE3IgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29s'
    'b3Igc3VyZmFjZTogIiMyMTFjMjQiCiAgICByZWFkb25seSBwcm9wZXJ0eSBjb2xvciBzaWRlYmFyOiAiIzE5MTUxYyIKICAg'
    'IHJlYWRvbmx5IHByb3BlcnR5IGNvbG9yIHNpZGViYXJIb3ZlcjogIiMyYjIwMmEiCiAgICByZWFkb25seSBwcm9wZXJ0eSBj'
    'b2xvciBhY2NlbnQ6ICIjZmY1ODZkIgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29sb3IgYWNjZW50U29mdDogIiMzYTIwMmQi'
    'CiAgICByZWFkb25seSBwcm9wZXJ0eSBjb2xvciB0ZXh0TWFpbjogIiNmZmYxZTkiCiAgICByZWFkb25seSBwcm9wZXJ0eSBj'
    'b2xvciB0ZXh0TXV0ZWQ6ICIjYmFhOGFmIgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29sb3IgYm9yZGVyOiAiIzQ4MzAzYyIK'
    'ICAgIHJlYWRvbmx5IHByb3BlcnR5IGNvbG9yIGdvb2Q6ICIjYTZkOGMyIgogICAgcmVhZG9ubHkgcHJvcGVydHkgY29sb3Ig'
    'YmFkOiAiI2ZmYWQ5ZSIKCiAgICBmb250LmZhbWlseTogIk5vdG8gU2FucyIKICAgIHBhbGV0dGUud2luZG93OiBiZwogICAg'
    'cGFsZXR0ZS53aW5kb3dUZXh0OiB0ZXh0TWFpbgogICAgcGFsZXR0ZS5iYXNlOiAiIzE4MTMxYiIKICAgIHBhbGV0dGUuYWx0'
    'ZXJuYXRlQmFzZTogc3VyZmFjZQogICAgcGFsZXR0ZS50ZXh0OiB0ZXh0TWFpbgogICAgcGFsZXR0ZS5idXR0b246ICIjMjky'
    'MDJiIgogICAgcGFsZXR0ZS5idXR0b25UZXh0OiB0ZXh0TWFpbgogICAgcGFsZXR0ZS5oaWdobGlnaHQ6IGFjY2VudAogICAg'
    'cGFsZXR0ZS5oaWdobGlnaHRlZFRleHQ6ICIjMTgwZDEzIgogICAgcGFsZXR0ZS5wbGFjZWhvbGRlclRleHQ6IHRleHRNdXRl'
    'ZAogICAgcGFsZXR0ZS5taWQ6IGJvcmRlcgogICAgcGFsZXR0ZS5saWdodDogYm9yZGVyCiAgICBwYWxldHRlLmRhcms6IHRl'
    'eHRNdXRlZAoKICAgIHByb3BlcnR5IHN0cmluZyByZXBvcnRUZXh0OiAiIgogICAgcHJvcGVydHkgc3RyaW5nIHJlcG9ydElk'
    'OiAiIgogICAgcHJvcGVydHkgaW50IHBhZ2VJbmRleDogMAogICAgcHJvcGVydHkgYm9vbCBidXN5OiBmYWxzZQogICAgcHJv'
    'cGVydHkgc3RyaW5nIGVycm9yVGV4dDogIiIKICAgIHByb3BlcnR5IHN0cmluZyBwb2xsRXJyb3JUZXh0OiAiIgogICAgcHJv'
    'cGVydHkgdmFyIHN0YXRlOiAoe30pCiAgICBwcm9wZXJ0eSB2YXIgcnVubmluZ0FwcHM6IFtdCiAgICBwcm9wZXJ0eSBib29s'
    'IHRva2VuRWRpdGluZzogZmFsc2UKICAgIHByb3BlcnR5IGJvb2wgZGV2aWNlRWRpdGluZzogZmFsc2UKICAgIHJlYWRvbmx5'
    'IHByb3BlcnR5IGJvb2wgdG9rZW5TYXZlZDogQm9vbGVhbihyb290LnR1bm5lbC5oYXNfdG9rZW4pCiAgICByZWFkb25seSBw'
    'cm9wZXJ0eSBib29sIHRva2VuTG9ja2VkOiB0b2tlblNhdmVkICYmICF0b2tlbkVkaXRpbmcKICAgIHJlYWRvbmx5IHByb3Bl'
    'cnR5IHZhciB0dW5uZWw6IHJvb3Quc3RhdGUudHVubmVsIHx8ICh7fSkKICAgIHJlYWRvbmx5IHByb3BlcnR5IHZhciBwb2xp'
    'Y3k6IHJvb3Quc3RhdGUucG9saWN5IHx8ICh7fSkKICAgIHJlYWRvbmx5IHByb3BlcnR5IHN0cmluZyBjYXRlZ29yeTogWyIi'
    'LCAiYXBwbGljYXRpb25zIiwgIm5ldHdvcmtzIiwgInBvcnRzIiwgImRucyIsICIiLCAiIl1bcGFnZUluZGV4XQogICAgcHJv'
    'cGVydHkgYm9vbCBzaG93QmFzZTogZmFsc2UKCiAgICByZWFkb25seSBwcm9wZXJ0eSB2YXIgYXJnczogUXQuYXBwbGljYXRp'
    'b24uYXJndW1lbnRzCiAgICByZWFkb25seSBwcm9wZXJ0eSBzdHJpbmcgYXBpVG9rZW46IGFyZ3MubGVuZ3RoID49IDIgPyBT'
    'dHJpbmcoYXJnc1thcmdzLmxlbmd0aCAtIDFdKSA6ICIiCiAgICByZWFkb25seSBwcm9wZXJ0eSBzdHJpbmcgYXBpUG9ydDog'
    'YXJncy5sZW5ndGggPj0gMyA/IFN0cmluZyhhcmdzW2FyZ3MubGVuZ3RoIC0gMl0pIDogIjAiCiAgICByZWFkb25seSBwcm9w'
    'ZXJ0eSBzdHJpbmcgYXBpQmFzZTogImh0dHA6Ly8xMjcuMC4wLjE6IiArIGFwaVBvcnQKCiAgICBwcm9wZXJ0eSBib29sIHN0'
    'YXRlUGVuZGluZzogZmFsc2UKICAgIHByb3BlcnR5IGJvb2wgcnVubmluZ1BlbmRpbmc6IGZhbHNlCgogICAgZnVuY3Rpb24g'
    'YXBpKG1ldGhvZCwgcGF0aCwgYm9keSwgY2FsbGJhY2ssIG9wZXJhdGlvbikgewogICAgICAgIGNvbnN0IHhociA9IG5ldyBY'
    'TUxIdHRwUmVxdWVzdCgpCiAgICAgICAgbGV0IGZpbmlzaGVkID0gZmFsc2UKICAgICAgICBjb25zdCB0aW1lciA9IHJlcXVl'
    'c3RUaW1lci5jcmVhdGVPYmplY3Qocm9vdCkKICAgICAgICBmdW5jdGlvbiBmaW5pc2goZXJyb3IsIHBheWxvYWQpIHsKICAg'
    'ICAgICAgICAgaWYgKGZpbmlzaGVkKQogICAgICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgICAgIGZpbmlzaGVkID0gdHJ1'
    'ZQogICAgICAgICAgICB0aW1lci5zdG9wKCkKICAgICAgICAgICAgdGltZXIuZGVzdHJveSgpCiAgICAgICAgICAgIGlmIChw'
    'YXRoID09PSAiL2FwaS9zdGF0ZSIpIHJvb3Quc3RhdGVQZW5kaW5nID0gZmFsc2UKICAgICAgICAgICAgaWYgKHBhdGggPT09'
    'ICIvYXBpL3J1bm5pbmciKSByb290LnJ1bm5pbmdQZW5kaW5nID0gZmFsc2UKICAgICAgICAgICAgaWYgKG9wZXJhdGlvbikg'
    'ewogICAgICAgICAgICAgICAgcm9vdC5idXN5ID0gZmFsc2UKICAgICAgICAgICAgICAgIHJvb3QuZXJyb3JUZXh0ID0gZXJy'
    'b3IgfHwgIiIKICAgICAgICAgICAgfSBlbHNlIHsKICAgICAgICAgICAgICAgIHJvb3QucG9sbEVycm9yVGV4dCA9IGVycm9y'
    'IHx8ICIiCiAgICAgICAgICAgIH0KICAgICAgICAgICAgaWYgKCFlcnJvciAmJiBjYWxsYmFjaykgY2FsbGJhY2socGF5bG9h'
    'ZCkKICAgICAgICB9CiAgICAgICAgdGltZXIuaW50ZXJ2YWwgPSBvcGVyYXRpb24gPyA3ODAwMDAgOiAxMjAwMAogICAgICAg'
    'IHRpbWVyLnRyaWdnZXJlZC5jb25uZWN0KGZ1bmN0aW9uKCkgewogICAgICAgICAgICBmaW5pc2gob3BlcmF0aW9uID8gItCe'
    '0YLQstC10YIg0L7Qv9C10YDQsNGG0LjQuCDQvdC1INC/0L7Qu9GD0YfQtdC9LiDQn9GA0L7QstC10YDRjCB2cG4gc3RhdHVz'
    'INC/0LXRgNC10LQg0L/QvtCy0YLQvtGA0L3Ri9C8INC/0LXRgNC10LrQu9GO0YfQtdC90LjQtdC8LiIgOiAi0J7Qv9GA0L7R'
    'gSDRgdC+0YHRgtC+0Y/QvdC40Y8g0L3QtSDQt9Cw0LLQtdGA0YjQuNC70YHRjyIsIG51bGwpCiAgICAgICAgICAgIHhoci5h'
    'Ym9ydCgpCiAgICAgICAgfSkKICAgICAgICB4aHIub3BlbihtZXRob2QsIGFwaUJhc2UgKyBwYXRoLCB0cnVlKQogICAgICAg'
    'IHhoci5zZXRSZXF1ZXN0SGVhZGVyKCJYLUV2Z2VuaXVtLVRva2VuIiwgYXBpVG9rZW4pCiAgICAgICAgaWYgKGJvZHkgIT09'
    'IG51bGwpCiAgICAgICAgICAgIHhoci5zZXRSZXF1ZXN0SGVhZGVyKCJDb250ZW50LVR5cGUiLCAiYXBwbGljYXRpb24vanNv'
    'bjsgY2hhcnNldD11dGYtOCIpCiAgICAgICAgeGhyLm9ucmVhZHlzdGF0ZWNoYW5nZSA9IGZ1bmN0aW9uKCkgewogICAgICAg'
    'ICAgICBpZiAoeGhyLnJlYWR5U3RhdGUgIT09IFhNTEh0dHBSZXF1ZXN0LkRPTkUgfHwgZmluaXNoZWQpCiAgICAgICAgICAg'
    'ICAgICByZXR1cm4KICAgICAgICAgICAgbGV0IHBheWxvYWQgPSBudWxsCiAgICAgICAgICAgIHRyeSB7IHBheWxvYWQgPSBK'
    'U09OLnBhcnNlKFN0cmluZyh4aHIucmVzcG9uc2VUZXh0IHx8ICJ7fSIpKSB9CiAgICAgICAgICAgIGNhdGNoIChlKSB7IGZp'
    'bmlzaCgi0J3QtSDRg9C00LDQu9C+0YHRjCDRgNCw0LfQvtCx0YDQsNGC0Ywg0L7RgtCy0LXRgiDQu9C+0LrQsNC70YzQvdC+'
    '0LPQviBBUEkiLCBudWxsKTsgcmV0dXJuIH0KICAgICAgICAgICAgaWYgKHhoci5zdGF0dXMgPCAyMDAgfHwgeGhyLnN0YXR1'
    'cyA+PSAzMDAgfHwgIXBheWxvYWQub2spIHsKICAgICAgICAgICAgICAgIGZpbmlzaChTdHJpbmcocGF5bG9hZC5lcnJvciB8'
    'fCAoIkhUVFAgIiArIHhoci5zdGF0dXMpKSwgbnVsbCkKICAgICAgICAgICAgICAgIHJldHVybgogICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgIGZpbmlzaChudWxsLCBwYXlsb2FkKQogICAgICAgIH0KICAgICAgICB0aW1lci5zdGFydCgpCiAgICAgICAg'
    'eGhyLnNlbmQoYm9keSA9PT0gbnVsbCA/IG51bGwgOiBKU09OLnN0cmluZ2lmeShib2R5KSkKICAgIH0KCiAgICBDb21wb25l'
    'bnQgewogICAgICAgIGlkOiByZXF1ZXN0VGltZXIKICAgICAgICBUaW1lciB7IHJlcGVhdDogZmFsc2UgfQogICAgfQoKICAg'
    'IGZ1bmN0aW9uIHJlZnJlc2hTdGF0ZSgpIHsKICAgICAgICBpZiAoc3RhdGVQZW5kaW5nKSByZXR1cm4KICAgICAgICBzdGF0'
    'ZVBlbmRpbmcgPSB0cnVlCiAgICAgICAgYXBpKCJHRVQiLCAiL2FwaS9zdGF0ZSIsIG51bGwsIGZ1bmN0aW9uKHBheWxvYWQp'
    'IHsKICAgICAgICAgICAgcm9vdC5zdGF0ZSA9IHBheWxvYWQuc3RhdGUgfHwgKHt9KQogICAgICAgIH0pCiAgICB9CgogICAg'
    'ZnVuY3Rpb24gcmVmcmVzaFJ1bm5pbmcoKSB7CiAgICAgICAgaWYgKHJ1bm5pbmdQZW5kaW5nKSByZXR1cm4KICAgICAgICBy'
    'dW5uaW5nUGVuZGluZyA9IHRydWUKICAgICAgICBhcGkoIkdFVCIsICIvYXBpL3J1bm5pbmciLCBudWxsLCBmdW5jdGlvbihw'
    'YXlsb2FkKSB7CiAgICAgICAgICAgIHJvb3QucnVubmluZ0FwcHMgPSAocGF5bG9hZC5ydW5uaW5nICYmIHBheWxvYWQucnVu'
    'bmluZy5hcHBsaWNhdGlvbnMpIHx8IFtdCiAgICAgICAgfSkKICAgIH0KCiAgICBmdW5jdGlvbiBhY3Rpb24ocGF5bG9hZCwg'
    'b25TdWNjZXNzKSB7CiAgICAgICAgY29uc3QgcG9ydEFjdGlvbiA9IHBheWxvYWQuYWN0aW9uID09PSAicHVibGljLW9wZW4i'
    'IHx8IHBheWxvYWQuYWN0aW9uID09PSAicHVibGljLWNsb3NlIgogICAgICAgIGlmIChidXN5IHx8IChCb29sZWFuKHN0YXRl'
    'LmNvbm5lY3RpbmcpICYmIHBheWxvYWQuYWN0aW9uICE9PSAiZGlzY29ubmVjdCIgJiYgIXBvcnRBY3Rpb24pKQogICAgICAg'
    'ICAgICByZXR1cm4KICAgICAgICBidXN5ID0gdHJ1ZQogICAgICAgIGFwaSgiUE9TVCIsICIvYXBpL2FjdGlvbiIsIHBheWxv'
    'YWQsIGZ1bmN0aW9uKF9yZXBseSkgewogICAgICAgICAgICByb290LmJ1c3kgPSBmYWxzZQogICAgICAgICAgICBpZiAoX3Jl'
    'cGx5LnN0YXRlKSByb290LnN0YXRlID0gX3JlcGx5LnN0YXRlCiAgICAgICAgICAgIGlmIChvblN1Y2Nlc3MpIG9uU3VjY2Vz'
    'cyhfcmVwbHkpCiAgICAgICAgICAgIHJvb3QucmVmcmVzaFN0YXRlKCkKICAgICAgICAgICAgcm9vdC5yZWZyZXNoUnVubmlu'
    'ZygpCiAgICAgICAgfSwgdHJ1ZSkKICAgIH0KCiAgICBmdW5jdGlvbiB0b2dnbGVWcG4oKSB7CiAgICAgICAgaWYgKGJ1c3kg'
    'fHwgQm9vbGVhbihzdGF0ZS5jb25uZWN0aW5nKSkKICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgYnVzeSA9IHRydWUKICAg'
    'ICAgICBhcGkoIlBPU1QiLCAiL2FwaS90b2dnbGUiLCB7fSwgZnVuY3Rpb24ocGF5bG9hZCkgewogICAgICAgICAgICByb290'
    'LmJ1c3kgPSBmYWxzZQogICAgICAgICAgICByb290LnN0YXRlID0gcGF5bG9hZC5zdGF0ZSB8fCAoe30pCiAgICAgICAgfSwg'
    'dHJ1ZSkKICAgIH0KCiAgICBmdW5jdGlvbiBmaWx0ZXJlZFJ1bm5pbmcoKSB7CiAgICAgICAgY29uc3QgbmVlZGxlID0gYXBw'
    'U2VhcmNoLnRleHQudHJpbSgpLnRvTG93ZXJDYXNlKCkKICAgICAgICBpZiAoIW5lZWRsZS5sZW5ndGgpCiAgICAgICAgICAg'
    'IHJldHVybiBydW5uaW5nQXBwcwogICAgICAgIHJldHVybiBydW5uaW5nQXBwcy5maWx0ZXIoZnVuY3Rpb24oYXBwKSB7CiAg'
    'ICAgICAgICAgIHJldHVybiBTdHJpbmcoYXBwLm5hbWUgfHwgIiIpLnRvTG93ZXJDYXNlKCkuaW5jbHVkZXMobmVlZGxlKQog'
    'ICAgICAgICAgICAgICAgfHwgU3RyaW5nKGFwcC5leGUgfHwgIiIpLnRvTG93ZXJDYXNlKCkuaW5jbHVkZXMobmVlZGxlKQog'
    'ICAgICAgIH0pCiAgICB9CgogICAgQ29tcG9uZW50Lm9uQ29tcGxldGVkOiB7CiAgICAgICAgcmVmcmVzaFN0YXRlKCkKICAg'
    'ICAgICByZWZyZXNoUnVubmluZygpCiAgICB9CgogICAgVGltZXIgewogICAgICAgIGludGVydmFsOiAyNTAwCiAgICAgICAg'
    'cmVwZWF0OiB0cnVlCiAgICAgICAgcnVubmluZzogdHJ1ZQogICAgICAgIG9uVHJpZ2dlcmVkOiByb290LnJlZnJlc2hTdGF0'
    'ZSgpCiAgICB9CgogICAgQy5EaWFsb2cgewogICAgICAgIGlkOiBzdXBwb3J0RGlhbG9nCiAgICAgICAgdGl0bGU6ICLQntGC'
    '0YfRkdGCINC00LvRjyDQv9C+0LTQtNC10YDQttC60LgiCiAgICAgICAgbW9kYWw6IHRydWUKICAgICAgICBhbmNob3JzLmNl'
    'bnRlckluOiBwYXJlbnQKICAgICAgICB3aWR0aDogTWF0aC5taW4ocm9vdC53aWR0aC02MCw3NjApCiAgICAgICAgaGVpZ2h0'
    'OiBNYXRoLm1pbihyb290LmhlaWdodC01MCw2MjApCiAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgYW5jaG9y'
    'cy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgc3BhY2luZzogMTIKICAgICAgICAgICAgQy5MYWJlbCB7IExheW91dC5maWxs'
    'V2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IHRleHQ6ICLQktC10YDRgdC40Y8sINGN0YLQsNC/0Ysg0L/QvtC0'
    '0LrQu9GO0YfQtdC90LjRjywg0L7RiNC40LHQutC4INC4INC30LDQvNC10YDRiy4g0JHQtdC3INGC0L7QutC10L3QvtCyLCDQ'
    'utC70Y7Rh9C10LksINC40YHRgtC+0YDQuNC4INGB0LDQudGC0L7QsiDQuCDRgdC/0LjRgdC60LAg0L/RgNC40LvQvtC20LXQ'
    'vdC40LkuINCe0YLQv9GA0LDQstC60LAg0LTQvtCx0YDQvtCy0L7Qu9GM0L3QsNGPOyDRgdC10YDQstC10YAg0YXRgNCw0L3Q'
    'uNGCINC+0YLRh9GR0YIg0LTQviA3INC00L3QtdC5LiIgfQogICAgICAgICAgICBDLlNjcm9sbFZpZXcgeyBMYXlvdXQuZmls'
    'bFdpZHRoOiB0cnVlOyBMYXlvdXQuZmlsbEhlaWdodDogdHJ1ZQogICAgICAgICAgICAgICAgQy5UZXh0QXJlYSB7IHRleHQ6'
    'IHJvb3QucmVwb3J0VGV4dDsgcmVhZE9ubHk6IHRydWU7IHNlbGVjdEJ5TW91c2U6IHRydWU7IHdyYXBNb2RlOiBUZXh0RWRp'
    'dC5XcmFwOyBmb250LmZhbWlseTogIm1vbm9zcGFjZSI7IGZvbnQucGl4ZWxTaXplOiAxMSB9CiAgICAgICAgICAgIH0KICAg'
    'ICAgICAgICAgQy5DaGVja0JveCB7IGlkOiByZXBvcnRDb25zZW50OyB0ZXh0OiAi0KDQsNC30YDQtdGI0LDRjiDQvtGC0L/R'
    'gNCw0LLQuNGC0Ywg0L/QvtC60LDQt9Cw0L3QvdGL0Lkg0L7RgtGH0ZHRgiDQstC70LDQtNC10LvRjNGG0YMgVlBOIiB9CiAg'
    'ICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQntGC0L/RgNCw0LLQ'
    'uNGC0YwiOyBwcmltYXJ5OiB0cnVlOyBlbmFibGVkQnV0dG9uOiByZXBvcnRDb25zZW50LmNoZWNrZWQgJiYgIXJvb3QuYnVz'
    'eTsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiJyZXBvcnQtc2VuZCIscmVwb3J0X2lkOnJvb3QucmVwb3J0SWQs'
    'Y29uc2VudDp0cnVlfSxmdW5jdGlvbigpe3N1cHBvcnREaWFsb2cuY2xvc2UoKTtyb290LmVycm9yVGV4dD0i0J7RgtGH0ZHR'
    'giDQvtGC0L/RgNCw0LLQu9C10L0uIElEOiAiK3Jvb3QucmVwb3J0SWR9KSB9CiAgICAgICAgICAgICAgICBGbGF0QnV0dG9u'
    'IHsgbGFiZWw6ICLQl9Cw0LrRgNGL0YLRjCI7IG9uQ2xpY2tlZDogc3VwcG9ydERpYWxvZy5jbG9zZSgpIH0KICAgICAgICAg'
    'ICAgfQogICAgICAgICAgICBDLkxhYmVsIHsgdmlzaWJsZTogIXJvb3Quc3RhdGUuYWN0aXZlOyBMYXlvdXQuZmlsbFdpZHRo'
    'OiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyB0ZXh0OiAi0JXRgdC70Lgg0LfQsNGJ0LjRgtCwINCx0LvQvtC60LjRgNGD'
    '0LXRgiDRgdC10YLRjCwg0L7RgtGH0ZHRgiDQvtGB0YLQsNC90LXRgtGB0Y8g0LvQvtC60LDQu9GM0L3QviDQtNC+INCy0L7R'
    'gdGB0YLQsNC90L7QstC70LXQvdC40Y8g0LjQu9C4INGP0LLQvdC+0LPQviDQvtGC0LrQu9GO0YfQtdC90LjRjyBWUE4uIjsg'
    'Y29sb3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAgICB9CiAgICB9CgogICAgY29tcG9uZW50IEZsYXRCdXR0b246IFJlY3Rh'
    'bmdsZSB7CiAgICAgICAgaWQ6IGZsYXRCdXR0b24KICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBzdHJpbmcgbGFiZWwKICAg'
    'ICAgICBwcm9wZXJ0eSBib29sIHByaW1hcnk6IGZhbHNlCiAgICAgICAgcHJvcGVydHkgYm9vbCBkYW5nZXI6IGZhbHNlCiAg'
    'ICAgICAgcHJvcGVydHkgYm9vbCBlbmFibGVkQnV0dG9uOiB0cnVlCiAgICAgICAgc2lnbmFsIGNsaWNrZWQoKQogICAgICAg'
    'IGltcGxpY2l0SGVpZ2h0OiA0MgogICAgICAgIGltcGxpY2l0V2lkdGg6IE1hdGgubWF4KDkyLCBidXR0b25UZXh0LmltcGxp'
    'Y2l0V2lkdGggKyAyOCkKICAgICAgICByYWRpdXM6IDUKICAgICAgICBjb2xvcjogIWVuYWJsZWRCdXR0b24gPyAiIzJjMjQy'
    'ZiIKICAgICAgICAgICAgICA6IGRhbmdlciA/IChidXR0b25Nb3VzZS5jb250YWluc01vdXNlID8gIiM1YjI5MzkiIDogIiMz'
    'YTIwMmQiKQogICAgICAgICAgICAgIDogcHJpbWFyeSA/IChidXR0b25Nb3VzZS5jb250YWluc01vdXNlID8gIiNmZjdiODki'
    'IDogcm9vdC5hY2NlbnQpCiAgICAgICAgICAgICAgOiAoYnV0dG9uTW91c2UuY29udGFpbnNNb3VzZSA/ICIjMzgyNDMyIiA6'
    'ICIjMjkyMDJiIikKICAgICAgICBib3JkZXIud2lkdGg6IHByaW1hcnkgPyAwIDogMQogICAgICAgIGJvcmRlci5jb2xvcjog'
    'ZGFuZ2VyID8gIiM4NzU1NjgiIDogcm9vdC5ib3JkZXIKICAgICAgICBvcGFjaXR5OiBlbmFibGVkQnV0dG9uID8gMSA6IDAu'
    'NDUKICAgICAgICBhY3RpdmVGb2N1c09uVGFiOiBlbmFibGVkQnV0dG9uCiAgICAgICAgQWNjZXNzaWJsZS5yb2xlOiBBY2Nl'
    'c3NpYmxlLkJ1dHRvbgogICAgICAgIEFjY2Vzc2libGUubmFtZTogbGFiZWwKICAgICAgICBBY2Nlc3NpYmxlLm9uUHJlc3NB'
    'Y3Rpb246IGlmIChlbmFibGVkQnV0dG9uKSBjbGlja2VkKCkKICAgICAgICBLZXlzLm9uUmV0dXJuUHJlc3NlZDogaWYgKGVu'
    'YWJsZWRCdXR0b24pIGNsaWNrZWQoKQogICAgICAgIEtleXMub25TcGFjZVByZXNzZWQ6IGlmIChlbmFibGVkQnV0dG9uKSBj'
    'bGlja2VkKCkKICAgICAgICBSZWN0YW5nbGUgeyBhbmNob3JzLmZpbGw6IHBhcmVudDsgYW5jaG9ycy5tYXJnaW5zOiAtMzsg'
    'cmFkaXVzOiA3OyBjb2xvcjogInRyYW5zcGFyZW50IjsgYm9yZGVyLmNvbG9yOiByb290LmFjY2VudDsgdmlzaWJsZTogZmxh'
    'dEJ1dHRvbi5hY3RpdmVGb2N1cyB9CgogICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICBpZDogYnV0dG9uVGV4dAogICAg'
    'ICAgICAgICBhbmNob3JzLmNlbnRlckluOiBwYXJlbnQKICAgICAgICAgICAgdGV4dDogZmxhdEJ1dHRvbi5sYWJlbAogICAg'
    'ICAgICAgICBjb2xvcjogIWZsYXRCdXR0b24uZW5hYmxlZEJ1dHRvbiA/IHJvb3QudGV4dE11dGVkIDogZmxhdEJ1dHRvbi5w'
    'cmltYXJ5ID8gIiMxODBkMTMiIDogKGZsYXRCdXR0b24uZGFuZ2VyID8gcm9vdC5iYWQgOiByb290LnRleHRNYWluKQogICAg'
    'ICAgICAgICBmb250LnBpeGVsU2l6ZTogMTMKICAgICAgICAgICAgZm9udC53ZWlnaHQ6IEZvbnQuRGVtaUJvbGQKICAgICAg'
    'ICB9CiAgICAgICAgTW91c2VBcmVhIHsKICAgICAgICAgICAgaWQ6IGJ1dHRvbk1vdXNlCiAgICAgICAgICAgIGFuY2hvcnMu'
    'ZmlsbDogcGFyZW50CiAgICAgICAgICAgIGVuYWJsZWQ6IGZsYXRCdXR0b24uZW5hYmxlZEJ1dHRvbgogICAgICAgICAgICBo'
    'b3ZlckVuYWJsZWQ6IHRydWUKICAgICAgICAgICAgY3Vyc29yU2hhcGU6IGVuYWJsZWQgPyBRdC5Qb2ludGluZ0hhbmRDdXJz'
    'b3IgOiBRdC5BcnJvd0N1cnNvcgogICAgICAgICAgICBvbkNsaWNrZWQ6IGZsYXRCdXR0b24uY2xpY2tlZCgpCiAgICAgICAg'
    'fQogICAgfQoKICAgIGNvbXBvbmVudCBOYXZCdXR0b246IFJlY3RhbmdsZSB7CiAgICAgICAgaWQ6IG5hdgogICAgICAgIHJl'
    'cXVpcmVkIHByb3BlcnR5IHN0cmluZyBsYWJlbAogICAgICAgIHJlcXVpcmVkIHByb3BlcnR5IGludCBpbmRleAogICAgICAg'
    'IHByb3BlcnR5IHN0cmluZyBzaG9ydExhYmVsOiAiIgogICAgICAgIHNpZ25hbCBjbGlja2VkKCkKICAgICAgICBMYXlvdXQu'
    'ZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgaW1wbGljaXRXaWR0aDogMTg2CiAgICAgICAgaGVpZ2h0OiA0OAogICAgICAgIHJh'
    'ZGl1czogNAogICAgICAgIGNvbG9yOiByb290LnBhZ2VJbmRleCA9PT0gaW5kZXggPyAiIzNhMjAyZCIgOiAobmF2TW91c2Uu'
    'Y29udGFpbnNNb3VzZSA/IHJvb3Quc2lkZWJhckhvdmVyIDogInRyYW5zcGFyZW50IikKCiAgICAgICAgUm93TGF5b3V0IHsK'
    'ICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgYW5jaG9ycy5sZWZ0TWFyZ2luOiAxMgogICAg'
    'ICAgICAgICBhbmNob3JzLnJpZ2h0TWFyZ2luOiAxMgogICAgICAgICAgICBzcGFjaW5nOiAxMQogICAgICAgICAgICBSZWN0'
    'YW5nbGUgewogICAgICAgICAgICAgICAgaW1wbGljaXRXaWR0aDogMjgKICAgICAgICAgICAgICAgIGltcGxpY2l0SGVpZ2h0'
    'OiAyOAogICAgICAgICAgICAgICAgcmFkaXVzOiAzCiAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC5wYWdlSW5kZXggPT09'
    'IG5hdi5pbmRleCA/IHJvb3QuYWNjZW50IDogIiMzMDIzMzAiCiAgICAgICAgICAgICAgICBDLkxhYmVsIHsKICAgICAgICAg'
    'ICAgICAgICAgICBhbmNob3JzLmNlbnRlckluOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICB0ZXh0OiBuYXYuc2hvcnRM'
    'YWJlbAogICAgICAgICAgICAgICAgICAgIGNvbG9yOiAid2hpdGUiCiAgICAgICAgICAgICAgICAgICAgZm9udC5waXhlbFNp'
    'emU6IDEwCiAgICAgICAgICAgICAgICAgICAgZm9udC53ZWlnaHQ6IEZvbnQuQm9sZAogICAgICAgICAgICAgICAgfQogICAg'
    'ICAgICAgICB9CiAgICAgICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQog'
    'ICAgICAgICAgICAgICAgdGV4dDogbmF2LmxhYmVsCiAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC5wYWdlSW5kZXggPT09'
    'IG5hdi5pbmRleCA/ICJ3aGl0ZSIgOiAiI2JhYThhZiIKICAgICAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAxNAogICAg'
    'ICAgICAgICAgICAgZm9udC53ZWlnaHQ6IHJvb3QucGFnZUluZGV4ID09PSBuYXYuaW5kZXggPyBGb250LkRlbWlCb2xkIDog'
    'Rm9udC5Ob3JtYWwKICAgICAgICAgICAgfQogICAgICAgIH0KICAgICAgICBNb3VzZUFyZWEgewogICAgICAgICAgICBpZDog'
    'bmF2TW91c2UKICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgaG92ZXJFbmFibGVkOiB0cnVl'
    'CiAgICAgICAgICAgIGN1cnNvclNoYXBlOiBRdC5Qb2ludGluZ0hhbmRDdXJzb3IKICAgICAgICAgICAgb25DbGlja2VkOiB7'
    'CiAgICAgICAgICAgICAgICByb290LnBhZ2VJbmRleCA9IG5hdi5pbmRleAogICAgICAgICAgICAgICAgbmF2LmNsaWNrZWQo'
    'KQogICAgICAgICAgICB9CiAgICAgICAgfQogICAgfQoKICAgIGNvbXBvbmVudCBSaWJib25Td2l0Y2g6IEMuU3dpdGNoIHsK'
    'ICAgICAgICBpZDogY29udHJvbAogICAgICAgIGluZGljYXRvcjogUmVjdGFuZ2xlIHsKICAgICAgICAgICAgeDogY29udHJv'
    'bC5sZWZ0UGFkZGluZzsgeTogKGNvbnRyb2wuaGVpZ2h0IC0gaGVpZ2h0KSAvIDIKICAgICAgICAgICAgaW1wbGljaXRXaWR0'
    'aDogNDQ7IGltcGxpY2l0SGVpZ2h0OiAyNDsgcmFkaXVzOiAxMgogICAgICAgICAgICBjb2xvcjogY29udHJvbC5jaGVja2Vk'
    'ID8gcm9vdC5hY2NlbnQgOiAiIzQ4MzAzYyIKICAgICAgICAgICAgYm9yZGVyLmNvbG9yOiBjb250cm9sLmFjdGl2ZUZvY3Vz'
    'ID8gcm9vdC50ZXh0TWFpbiA6IHJvb3QuYm9yZGVyCiAgICAgICAgICAgIFJlY3RhbmdsZSB7CiAgICAgICAgICAgICAgICB3'
    'aWR0aDogMTg7IGhlaWdodDogMTg7IHJhZGl1czogOTsgeTogMwogICAgICAgICAgICAgICAgeDogY29udHJvbC5jaGVja2Vk'
    'ID8gcGFyZW50LndpZHRoIC0gd2lkdGggLSAzIDogMwogICAgICAgICAgICAgICAgY29sb3I6IGNvbnRyb2wuY2hlY2tlZCA/'
    'ICIjMTgwZDEzIiA6IHJvb3QudGV4dE1haW4KICAgICAgICAgICAgfQogICAgICAgIH0KICAgICAgICBjb250ZW50SXRlbTog'
    'Qy5MYWJlbCB7CiAgICAgICAgICAgIHRleHQ6IGNvbnRyb2wudGV4dDsgY29sb3I6IHJvb3QudGV4dE1haW4KICAgICAgICAg'
    'ICAgbGVmdFBhZGRpbmc6IGNvbnRyb2wuaW5kaWNhdG9yLndpZHRoICsgY29udHJvbC5zcGFjaW5nCiAgICAgICAgICAgIHZl'
    'cnRpY2FsQWxpZ25tZW50OiBUZXh0LkFsaWduVkNlbnRlcgogICAgICAgIH0KICAgIH0KCiAgICBjb21wb25lbnQgUmliYm9u'
    'TWFyazogQ2FudmFzIHsKICAgICAgICBvblBhaW50OiB7CiAgICAgICAgICAgIGNvbnN0IGN0eCA9IGdldENvbnRleHQoIjJk'
    'IikKICAgICAgICAgICAgY3R4LnJlc2V0KCk7IGN0eC5zY2FsZSh3aWR0aCAvIDExMCwgaGVpZ2h0IC8gMTIwKQogICAgICAg'
    'ICAgICBmb3IgKGxldCBzaWRlID0gMDsgc2lkZSA8IDI7IHNpZGUrKykgewogICAgICAgICAgICAgICAgY3R4LnNhdmUoKQog'
    'ICAgICAgICAgICAgICAgaWYgKHNpZGUpIHsgY3R4LnRyYW5zbGF0ZSgxMTAsIDApOyBjdHguc2NhbGUoLTEsIDEpIH0KY3R4'
    'LmJlZ2luUGF0aCgpOwpjdHgubW92ZVRvKDEwLCA2KTsKY3R4LmJlemllckN1cnZlVG8oLTQsIDE3LCAxLCAyOSwgMTIsIDM4'
    'KTsKY3R4LmJlemllckN1cnZlVG8oNCwgNTIsIDEzLCA2MywgMjIsIDcwKTsKY3R4LmJlemllckN1cnZlVG8oMTcsIDgyLCAy'
    'OCwgOTgsIDM0LCAxMTIpOwpjdHguYmV6aWVyQ3VydmVUbygzNywgOTUsIDQ0LCA4MiwgMzcsIDY4KTsKY3R4LmJlemllckN1'
    'cnZlVG8oNDgsIDU1LCA0OSwgNDYsIDQxLCAzNik7CmN0eC5iZXppZXJDdXJ2ZVRvKDU4LCAxMywgNDAsIC00LCAxMCwgNik7'
    'CmN0eC5jbG9zZVBhdGgoKTsKY3R4LmZpbGxTdHlsZSA9ICIjNzAyYTQwIjsgY3R4LmZpbGwoKTsKY3R4LmJlZ2luUGF0aCgp'
    'OwpjdHgubW92ZVRvKDQ0LCA3KTsKY3R4LmJlemllckN1cnZlVG8oMTAsIC00LCAtOCwgMTIsIDgsIDI3KTsKY3R4LmJlemll'
    'ckN1cnZlVG8oMTUsIDM0LCAzMiwgMzgsIDQxLCA0Myk7CmN0eC5saW5lVG8oNDYsIDMxKTsKY3R4LmJlemllckN1cnZlVG8o'
    'MzMsIDI0LCAxMywgMjIsIDEyLCAxNSk7CmN0eC5iZXppZXJDdXJ2ZVRvKDE4LCA5LCAzMSwgOCwgNDQsIDcpOwpjdHguY2xv'
    'c2VQYXRoKCk7CmN0eC5maWxsU3R5bGUgPSByb290LmFjY2VudDsgY3R4LmZpbGwoKTsKY3R4LmJlZ2luUGF0aCgpOwpjdHgu'
    'bW92ZVRvKDUsIDI2KTsKY3R4LmJlemllckN1cnZlVG8oLTMsIDQ0LCAxMywgNTMsIDM0LCA1OSk7CmN0eC5iZXppZXJDdXJ2'
    'ZVRvKDM4LCA2MSwgNDAsIDY0LCA0MSwgNjcpOwpjdHgubGluZVRvKDQ1LCA1Myk7CmN0eC5iZXppZXJDdXJ2ZVRvKDMxLCA0'
    'NCwgMTAsIDQyLCAxMSwgMzQpOwpjdHguY2xvc2VQYXRoKCk7CmN0eC5maWxsU3R5bGUgPSByb290LmFjY2VudDsgY3R4LmZp'
    'bGwoKTsKY3R4LmJlZ2luUGF0aCgpOwpjdHgubW92ZVRvKDEyLCA1MSk7CmN0eC5iZXppZXJDdXJ2ZVRvKDgsIDY3LCAyMSwg'
    'NzcsIDMzLCA4MCk7CmN0eC5saW5lVG8oMzgsIDkwKTsKY3R4LmxpbmVUbyg0MSwgNzUpOwpjdHguYmV6aWVyQ3VydmVUbygz'
    'MCwgNjYsIDE5LCA2MywgMTgsIDU4KTsKY3R4LmNsb3NlUGF0aCgpOwpjdHguZmlsbFN0eWxlID0gcm9vdC5hY2NlbnQ7IGN0'
    'eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbygyMiwgNzYpOwpjdHguYmV6aWVyQ3VydmVUbygyMCwgODks'
    'IDMxLCAxMDEsIDM0LCAxMTIpOwpjdHgubGluZVRvKDM5LCA5Myk7CmN0eC5iZXppZXJDdXJ2ZVRvKDMxLCA4OCwgMjksIDgz'
    'LCAyOSwgODEpOwpjdHguY2xvc2VQYXRoKCk7CmN0eC5maWxsU3R5bGUgPSByb290LmFjY2VudDsgY3R4LmZpbGwoKTsKY3R4'
    'LmJlZ2luUGF0aCgpOwpjdHgubW92ZVRvKDM5LCA4KTsKY3R4LmJlemllckN1cnZlVG8oMjEsIDMsIDQsIDExLCA4LCAyMCk7'
    'CmN0eC5tb3ZlVG8oNywgMzQpOwpjdHguYmV6aWVyQ3VydmVUbyg3LCA0MywgMjMsIDQ4LCAzNCwgNTIpOwpjdHgubW92ZVRv'
    'KDE2LCA2MCk7CmN0eC5iZXppZXJDdXJ2ZVRvKDE3LCA2NywgMjcsIDcxLCAzMywgNzMpOwpjdHguc3Ryb2tlU3R5bGUgPSAi'
    'I2ZmYWNiOCI7IGN0eC5saW5lV2lkdGggPSAxLjI7IGN0eC5zdHJva2UoKTsKY3R4LnJlc3RvcmUoKQp9Cn0KfQoKICAgIGNv'
    'bXBvbmVudCBDYXJkOiBSZWN0YW5nbGUgewogICAgICAgIHJhZGl1czogNwogICAgICAgIGNvbG9yOiByb290LnN1cmZhY2UK'
    'ICAgICAgICBib3JkZXIud2lkdGg6IDEKICAgICAgICBib3JkZXIuY29sb3I6IHJvb3QuYm9yZGVyCiAgICB9CgogICAgLy8g'
    'TmF0aXZlIHN5c3RlbSBvcGVyYXRpb25zIHByZXNlcnZlIHNuYXBwaW5nLCBjb21wb3NpdG9yIHNjYWxpbmcgYW5kIHJlc2l6'
    'ZSBsaW1pdHMuCiAgICBSZWN0YW5nbGUgewogICAgICAgIGlkOiB0aXRsZUJhcgogICAgICAgIG9iamVjdE5hbWU6ICJ3aW5k'
    'b3dUaXRsZUJhciIKICAgICAgICBhbmNob3JzIHsgbGVmdDogcGFyZW50LmxlZnQ7IHJpZ2h0OiBwYXJlbnQucmlnaHQ7IHRv'
    'cDogcGFyZW50LnRvcCB9CiAgICAgICAgaGVpZ2h0OiAzOAogICAgICAgIGNvbG9yOiByb290LnNpZGViYXIKICAgICAgICBN'
    'b3VzZUFyZWEgewogICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgICAgICBhY2NlcHRlZEJ1dHRvbnM6'
    'IFF0LkxlZnRCdXR0b24KICAgICAgICAgICAgb25QcmVzc2VkOiBmdW5jdGlvbihtb3VzZSkgeyByb290LnN0YXJ0U3lzdGVt'
    'TW92ZSgpIH0KICAgICAgICAgICAgb25Eb3VibGVDbGlja2VkOiBmdW5jdGlvbihtb3VzZSkgeyBtb3VzZS5hY2NlcHRlZCA9'
    'IHRydWUgfQogICAgICAgIH0KICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAgYW5jaG9ycyB7IGxlZnQ6IHBhcmVudC5s'
    'ZWZ0OyBsZWZ0TWFyZ2luOiAxODsgdmVydGljYWxDZW50ZXI6IHBhcmVudC52ZXJ0aWNhbENlbnRlciB9CiAgICAgICAgICAg'
    'IHRleHQ6ICJFVkdFTklVTSBORVRXT1JLIgogICAgICAgICAgICBjb2xvcjogcm9vdC50ZXh0TXV0ZWQKICAgICAgICAgICAg'
    'Zm9udC5waXhlbFNpemU6IDEwCiAgICAgICAgICAgIGZvbnQubGV0dGVyU3BhY2luZzogMS42CiAgICAgICAgfQogICAgICAg'
    'IFJvdyB7CiAgICAgICAgICAgIGFuY2hvcnMgeyByaWdodDogcGFyZW50LnJpZ2h0OyByaWdodE1hcmdpbjogNzsgdG9wOiBw'
    'YXJlbnQudG9wOyBib3R0b206IHBhcmVudC5ib3R0b20gfQogICAgICAgICAgICBDLlRvb2xCdXR0b24gewogICAgICAgICAg'
    'ICAgICAgaWQ6IG1pbmltaXplV2luZG93CiAgICAgICAgICAgICAgICBvYmplY3ROYW1lOiAibWluaW1pemVXaW5kb3ciCiAg'
    'ICAgICAgICAgICAgICB3aWR0aDogNDQ7IGhlaWdodDogdGl0bGVCYXIuaGVpZ2h0CiAgICAgICAgICAgICAgICBBY2Nlc3Np'
    'YmxlLm5hbWU6ICLQodCy0LXRgNC90YPRgtGMIgogICAgICAgICAgICAgICAgaG92ZXJFbmFibGVkOiB0cnVlCiAgICAgICAg'
    'ICAgICAgICBvbkNsaWNrZWQ6IHJvb3Quc2hvd01pbmltaXplZCgpCiAgICAgICAgICAgICAgICBiYWNrZ3JvdW5kOiBSZWN0'
    'YW5nbGUgeyBjb2xvcjogbWluaW1pemVXaW5kb3cuaG92ZXJlZCA/IHJvb3Quc2lkZWJhckhvdmVyIDogInRyYW5zcGFyZW50'
    'IiB9CiAgICAgICAgICAgICAgICBjb250ZW50SXRlbTogSXRlbSB7CiAgICAgICAgICAgICAgICAgICAgUmVjdGFuZ2xlIHsg'
    'YW5jaG9ycy5jZW50ZXJJbjogcGFyZW50OyB3aWR0aDogMTI7IGhlaWdodDogMTsgY29sb3I6IHJvb3QudGV4dE1haW4gfQog'
    'ICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgQy5Ub29sVGlwLnZpc2libGU6IGhvdmVyZWQKICAgICAgICAgICAg'
    'ICAgIEMuVG9vbFRpcC50ZXh0OiAi0KHQstC10YDQvdGD0YLRjCIKICAgICAgICAgICAgfQogICAgICAgICAgICBDLlRvb2xC'
    'dXR0b24gewogICAgICAgICAgICAgICAgaWQ6IGNsb3NlV2luZG93CiAgICAgICAgICAgICAgICBvYmplY3ROYW1lOiAiY2xv'
    'c2VXaW5kb3ciCiAgICAgICAgICAgICAgICB3aWR0aDogNDQ7IGhlaWdodDogdGl0bGVCYXIuaGVpZ2h0CiAgICAgICAgICAg'
    'ICAgICBBY2Nlc3NpYmxlLm5hbWU6ICLQl9Cw0LrRgNGL0YLRjCIKICAgICAgICAgICAgICAgIGhvdmVyRW5hYmxlZDogdHJ1'
    'ZQogICAgICAgICAgICAgICAgb25DbGlja2VkOiByb290LmNsb3NlKCkKICAgICAgICAgICAgICAgIGJhY2tncm91bmQ6IFJl'
    'Y3RhbmdsZSB7IGNvbG9yOiBjbG9zZVdpbmRvdy5ob3ZlcmVkID8gcm9vdC5hY2NlbnRTb2Z0IDogInRyYW5zcGFyZW50IiB9'
    'CiAgICAgICAgICAgICAgICBjb250ZW50SXRlbTogSXRlbSB7CiAgICAgICAgICAgICAgICAgICAgUmVjdGFuZ2xlIHsgYW5j'
    'aG9ycy5jZW50ZXJJbjogcGFyZW50OyB3aWR0aDogMTQ7IGhlaWdodDogMTsgcm90YXRpb246IDQ1OyBjb2xvcjogY2xvc2VX'
    'aW5kb3cuaG92ZXJlZCA/IHJvb3QuYWNjZW50IDogcm9vdC50ZXh0TWFpbiB9CiAgICAgICAgICAgICAgICAgICAgUmVjdGFu'
    'Z2xlIHsgYW5jaG9ycy5jZW50ZXJJbjogcGFyZW50OyB3aWR0aDogMTQ7IGhlaWdodDogMTsgcm90YXRpb246IC00NTsgY29s'
    'b3I6IGNsb3NlV2luZG93LmhvdmVyZWQgPyByb290LmFjY2VudCA6IHJvb3QudGV4dE1haW4gfQogICAgICAgICAgICAgICAg'
    'fQogICAgICAgICAgICAgICAgQy5Ub29sVGlwLnZpc2libGU6IGhvdmVyZWQKICAgICAgICAgICAgICAgIEMuVG9vbFRpcC50'
    'ZXh0OiAi0JfQsNC60YDRi9GC0YwiCiAgICAgICAgICAgIH0KICAgICAgICB9CiAgICAgICAgUmVjdGFuZ2xlIHsgYW5jaG9y'
    'cyB7IGxlZnQ6IHBhcmVudC5sZWZ0OyByaWdodDogcGFyZW50LnJpZ2h0OyBib3R0b206IHBhcmVudC5ib3R0b20gfSBoZWln'
    'aHQ6IDE7IGNvbG9yOiByb290LmJvcmRlciB9CiAgICB9CgogICAgLy8gU2VwYXJhdGUgY29ybmVyIHpvbmVzIGtlZXAgcmVz'
    'aXppbmcgdXNhYmxlIHdpdGhvdXQgY292ZXJpbmcgY2FwdGlvbiBidXR0b25zLgogICAgY29tcG9uZW50IFJlc2l6ZVpvbmU6'
    'IE1vdXNlQXJlYSB7CiAgICAgICAgcmVxdWlyZWQgcHJvcGVydHkgaW50IGVkZ2VzCiAgICAgICAgejogMTAwCiAgICAgICAg'
    'YWNjZXB0ZWRCdXR0b25zOiBRdC5MZWZ0QnV0dG9uCiAgICAgICAgb25QcmVzc2VkOiBmdW5jdGlvbihtb3VzZSkgeyByb290'
    'LnN0YXJ0U3lzdGVtUmVzaXplKGVkZ2VzKSB9CiAgICB9CiAgICBSZXNpemVab25lIHsgb2JqZWN0TmFtZTogInJlc2l6ZVRv'
    'cExlZnQiOyBhbmNob3JzIHsgdG9wOiBwYXJlbnQudG9wOyBsZWZ0OiBwYXJlbnQubGVmdCB9IHdpZHRoOiAxMDsgaGVpZ2h0'
    'OiAxMDsgZWRnZXM6IFF0LlRvcEVkZ2UgfCBRdC5MZWZ0RWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNpemVGRGlhZ0N1cnNvciB9'
    'CiAgICBSZXNpemVab25lIHsgb2JqZWN0TmFtZTogInJlc2l6ZVRvcFJpZ2h0IjsgYW5jaG9ycyB7IHRvcDogcGFyZW50LnRv'
    'cDsgcmlnaHQ6IHBhcmVudC5yaWdodCB9IHdpZHRoOiAxMDsgaGVpZ2h0OiAxMDsgZWRnZXM6IFF0LlRvcEVkZ2UgfCBRdC5S'
    'aWdodEVkZ2U7IGN1cnNvclNoYXBlOiBRdC5TaXplQkRpYWdDdXJzb3IgfQogICAgUmVzaXplWm9uZSB7IG9iamVjdE5hbWU6'
    'ICJyZXNpemVCb3R0b21MZWZ0IjsgYW5jaG9ycyB7IGJvdHRvbTogcGFyZW50LmJvdHRvbTsgbGVmdDogcGFyZW50LmxlZnQg'
    'fSB3aWR0aDogMTA7IGhlaWdodDogMTA7IGVkZ2VzOiBRdC5Cb3R0b21FZGdlIHwgUXQuTGVmdEVkZ2U7IGN1cnNvclNoYXBl'
    'OiBRdC5TaXplQkRpYWdDdXJzb3IgfQogICAgUmVzaXplWm9uZSB7IG9iamVjdE5hbWU6ICJyZXNpemVCb3R0b21SaWdodCI7'
    'IGFuY2hvcnMgeyBib3R0b206IHBhcmVudC5ib3R0b207IHJpZ2h0OiBwYXJlbnQucmlnaHQgfSB3aWR0aDogMTA7IGhlaWdo'
    'dDogMTA7IGVkZ2VzOiBRdC5Cb3R0b21FZGdlIHwgUXQuUmlnaHRFZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZUZEaWFnQ3Vy'
    'c29yIH0KICAgIFJlc2l6ZVpvbmUgeyBhbmNob3JzIHsgdG9wOiBwYXJlbnQudG9wOyBsZWZ0OiBwYXJlbnQubGVmdDsgcmln'
    'aHQ6IHBhcmVudC5yaWdodDsgbGVmdE1hcmdpbjogMTA7IHJpZ2h0TWFyZ2luOiAxMCB9IGhlaWdodDogNTsgZWRnZXM6IFF0'
    'LlRvcEVkZ2U7IGN1cnNvclNoYXBlOiBRdC5TaXplVmVyQ3Vyc29yIH0KICAgIFJlc2l6ZVpvbmUgeyBhbmNob3JzIHsgYm90'
    'dG9tOiBwYXJlbnQuYm90dG9tOyBsZWZ0OiBwYXJlbnQubGVmdDsgcmlnaHQ6IHBhcmVudC5yaWdodDsgbGVmdE1hcmdpbjog'
    'MTA7IHJpZ2h0TWFyZ2luOiAxMCB9IGhlaWdodDogNTsgZWRnZXM6IFF0LkJvdHRvbUVkZ2U7IGN1cnNvclNoYXBlOiBRdC5T'
    'aXplVmVyQ3Vyc29yIH0KICAgIFJlc2l6ZVpvbmUgeyBhbmNob3JzIHsgdG9wOiBwYXJlbnQudG9wOyBib3R0b206IHBhcmVu'
    'dC5ib3R0b207IGxlZnQ6IHBhcmVudC5sZWZ0OyB0b3BNYXJnaW46IDEwOyBib3R0b21NYXJnaW46IDEwIH0gd2lkdGg6IDU7'
    'IGVkZ2VzOiBRdC5MZWZ0RWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNpemVIb3JDdXJzb3IgfQogICAgUmVzaXplWm9uZSB7IGFu'
    'Y2hvcnMgeyB0b3A6IHBhcmVudC50b3A7IGJvdHRvbTogcGFyZW50LmJvdHRvbTsgcmlnaHQ6IHBhcmVudC5yaWdodDsgdG9w'
    'TWFyZ2luOiAxMDsgYm90dG9tTWFyZ2luOiAxMCB9IHdpZHRoOiA1OyBlZGdlczogUXQuUmlnaHRFZGdlOyBjdXJzb3JTaGFw'
    'ZTogUXQuU2l6ZUhvckN1cnNvciB9CiAgICBSZWN0YW5nbGUgeyBhbmNob3JzLmZpbGw6IHBhcmVudDsgY29sb3I6ICJ0cmFu'
    'c3BhcmVudCI7IGJvcmRlci5jb2xvcjogcm9vdC5ib3JkZXI7IHo6IDk5IH0KCiAgICBSb3dMYXlvdXQgewogICAgICAgIGFu'
    'Y2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgYW5jaG9ycy50b3BNYXJnaW46IHRpdGxlQmFyLmhlaWdodAogICAgICAgIGFu'
    'Y2hvcnMubWFyZ2luczogMQogICAgICAgIHNwYWNpbmc6IDAKICAgICAgICBSZWN0YW5nbGUgewogICAgICAgICAgICBMYXlv'
    'dXQucHJlZmVycmVkV2lkdGg6IDIyMgogICAgICAgICAgICBMYXlvdXQuZmlsbEhlaWdodDogdHJ1ZQogICAgICAgICAgICBj'
    'b2xvcjogcm9vdC5zaWRlYmFyCiAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICBhbmNob3JzLmZp'
    'bGw6IHBhcmVudAogICAgICAgICAgICAgICAgYW5jaG9ycy5tYXJnaW5zOiAxOAogICAgICAgICAgICAgICAgc3BhY2luZzog'
    'OAogICAgICAgICAgICAgICAgUmliYm9uTWFyayB7IExheW91dC5wcmVmZXJyZWRXaWR0aDogNDI7IExheW91dC5wcmVmZXJy'
    'ZWRIZWlnaHQ6IDUwOyBMYXlvdXQudG9wTWFyZ2luOiA4IH0KICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAiRVZH'
    'RU5JVU0iOyBjb2xvcjogcm9vdC50ZXh0TWFpbjsgZm9udC5waXhlbFNpemU6IDIxOyBmb250LmJvbGQ6IHRydWU7IGZvbnQu'
    'bGV0dGVyU3BhY2luZzogMS41OyBMYXlvdXQudG9wTWFyZ2luOiA4IH0KICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0'
    'OiAiTiBFIFQgVyBPIFIgSyI7IGNvbG9yOiByb290LnRleHRNdXRlZDsgZm9udC5waXhlbFNpemU6IDEwOyBMYXlvdXQuYm90'
    'dG9tTWFyZ2luOiAyOCB9CiAgICAgICAgICAgICAgICBOYXZCdXR0b24geyBsYWJlbDogIlZQTiI7IHNob3J0TGFiZWw6ICJW'
    'UE4iOyBpbmRleDogMCB9CiAgICAgICAgICAgICAgICBOYXZCdXR0b24geyBsYWJlbDogItCf0YDQuNC70L7QttC10L3QuNGP'
    'Ijsgc2hvcnRMYWJlbDogIkFQUCI7IGluZGV4OiAxOyBvbkNsaWNrZWQ6IHJvb3QucmVmcmVzaFJ1bm5pbmcoKSB9CiAgICAg'
    'ICAgICAgICAgICBOYXZCdXR0b24geyBsYWJlbDogItCh0LDQudGC0Ysg0LggSVAiOyBzaG9ydExhYmVsOiAiTkVUIjsgaW5k'
    'ZXg6IDIgfQogICAgICAgICAgICAgICAgTmF2QnV0dG9uIHsgbGFiZWw6ICLQn9C+0YDRgtGLIjsgc2hvcnRMYWJlbDogIlBS'
    'VCI7IGluZGV4OiAzIH0KICAgICAgICAgICAgICAgIE5hdkJ1dHRvbiB7IGxhYmVsOiAiRE5TIjsgc2hvcnRMYWJlbDogIkRO'
    'UyI7IGluZGV4OiA0IH0KICAgICAgICAgICAgICAgIE5hdkJ1dHRvbiB7IGxhYmVsOiAiV2F5ZHJvaWQiOyBzaG9ydExhYmVs'
    'OiAiV0FZIjsgaW5kZXg6IDUgfQogICAgICAgICAgICAgICAgTmF2QnV0dG9uIHsgbGFiZWw6ICLQntGC0LrRgNGL0YLRjCDQ'
    'v9C+0YDRgiI7IHNob3J0TGFiZWw6ICJXQU4iOyBpbmRleDogNiB9CiAgICAgICAgICAgICAgICBJdGVtIHsgTGF5b3V0LmZp'
    'bGxIZWlnaHQ6IHRydWUgfQogICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6IHJvb3Quc3RhdGUuYWN0aXZlID8gIuKX'
    'jyDQn9C+0LTQutC70Y7Rh9C10L3QviIgOiAocm9vdC5zdGF0ZS5ndWFyZCA/ICLil48g0JfQsNGJ0LjRgtCwINCy0LrQu9GO'
    '0YfQtdC90LAiIDogIuKXiyDQntGC0LrQu9GO0YfQtdC90L4iKTsgY29sb3I6IHJvb3Quc3RhdGUuYWN0aXZlID8gIiNhNmQ4'
    'YzIiIDogIiNiYWE4YWYiIH0KICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAi0JLQtdGA0YHQuNGPICIgKyAocm9v'
    'dC5zdGF0ZS5tYW5hZ2VyX3ZlcnNpb24gfHwgIuKApiIpOyBjb2xvcjogIiNhZDkyOWUiOyBmb250LnBpeGVsU2l6ZTogMTIg'
    'fQogICAgICAgICAgICB9CiAgICAgICAgfQogICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgIExheW91dC5maWxs'
    'V2lkdGg6IHRydWUKICAgICAgICAgICAgTGF5b3V0LmZpbGxIZWlnaHQ6IHRydWUKICAgICAgICAgICAgTGF5b3V0Lm1hcmdp'
    'bnM6IDI4CiAgICAgICAgICAgIHNwYWNpbmc6IDE2CiAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAiRVZHRU5JVU0gIC8g'
    'ICIgKyAocm9vdC5wYWdlSW5kZXggPT09IDAgPyAi0J/QntCU0JrQm9Cu0KfQldCd0JjQlSIgOiByb290LnBhZ2VJbmRleCA9'
    'PT0gNiA/ICLQktCl0J7QlNCv0KnQmNCVINCf0J7QlNCa0JvQrtCn0JXQndCY0K8iIDogItCY0KHQmtCb0K7Qp9CV0J3QmNCv'
    'Iik7IGNvbG9yOiByb290LmFjY2VudDsgZm9udC5waXhlbFNpemU6IDEwOyBmb250LmxldHRlclNwYWNpbmc6IDEuNCB9CiAg'
    'ICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiBbItCS0LDRiCBWUE4iLCAi0JjRgdC60LvRjtGH0LXQvdC40Y8g0L/RgNC40LvQ'
    'vtC20LXQvdC40LkiLCAi0KHQsNC50YLRiyDQuCBJUCIsICLQmNGB0LrQu9GO0YfQtdC90LjRjyDQv9C+0YDRgtC+0LIiLCAi'
    'RE5TIiwgIldheWRyb2lkIiwgItCe0YLQutGA0YvRgtGMINC/0L7RgNGCIl1bcm9vdC5wYWdlSW5kZXhdOyBjb2xvcjogcm9v'
    'dC50ZXh0TWFpbjsgZm9udC5waXhlbFNpemU6IDI3OyBmb250LmJvbGQ6IHRydWUgfQogICAgICAgICAgICBDLkxhYmVsIHsK'
    'ICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgIHZpc2libGU6IEJvb2xlYW4o'
    'cm9vdC5lcnJvclRleHQgfHwgcm9vdC5wb2xsRXJyb3JUZXh0KQogICAgICAgICAgICAgICAgdGV4dDogcm9vdC5lcnJvclRl'
    'eHQgfHwgcm9vdC5wb2xsRXJyb3JUZXh0CiAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC5iYWQKICAgICAgICAgICAgICAg'
    'IHdyYXBNb2RlOiBUZXh0LldyYXAKICAgICAgICAgICAgfQogICAgICAgICAgICBDLkJ1c3lJbmRpY2F0b3IgeyBydW5uaW5n'
    'OiByb290LmJ1c3k7IHZpc2libGU6IHJ1bm5pbmc7IExheW91dC5wcmVmZXJyZWRIZWlnaHQ6IDI4IH0KICAgICAgICAgICAg'
    'Qy5TY3JvbGxWaWV3IHsKICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgIExh'
    'eW91dC5maWxsSGVpZ2h0OiB0cnVlCiAgICAgICAgICAgICAgICBjbGlwOiB0cnVlCiAgICAgICAgICAgICAgICBjb250ZW50'
    'V2lkdGg6IGF2YWlsYWJsZVdpZHRoCiAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAg'
    'IHdpZHRoOiBwYXJlbnQud2lkdGgKICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxOAogICAgICAgICAgICAgICAgICAg'
    'IENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6IHJvb3QucGFnZUluZGV4ID09PSAwCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgc3Bh'
    'Y2luZzogMTgKICAgICAgICAgICAgICAgICAgICAgICAgQ2FyZCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB2aXNp'
    'YmxlOiByb290LnRva2VuU2F2ZWQKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxpY2l0SGVpZ2h0OiBkZXZpY2VCb2R5LmltcGxpY2l0SGVpZ2h0ICsg'
    'MzIKICAgICAgICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgaWQ6IGRldmljZUJvZHkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVu'
    'dDsgYW5jaG9ycy5tYXJnaW5zOiAxNgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHZpc2libGU6ICFyb290LmRldmljZUVkaXRpbmc7IHRleHQ6IHJvb3QudHVu'
    'bmVsLmRldmljZV9uYW1lIHx8ICLQn9C+0LvRg9GH0LDRjiDQuNC80Y8g0YPRgdGC0YDQvtC50YHRgtCy0LDigKYiOyBmb250'
    'LnBpeGVsU2l6ZTogMTg7IGZvbnQuYm9sZDogdHJ1ZTsgY29sb3I6IHJvb3QudGV4dE1haW47IExheW91dC5maWxsV2lkdGg6'
    'IHRydWU7IGVsaWRlOiBUZXh0LkVsaWRlUmlnaHQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLlRl'
    'eHRGaWVsZCB7IGlkOiBkZXZpY2VOYW1lSW5wdXQ7IHZpc2libGU6IHJvb3QuZGV2aWNlRWRpdGluZzsgTGF5b3V0LmZpbGxX'
    'aWR0aDogdHJ1ZTsgbWF4aW11bUxlbmd0aDogNjQ7IHBsYWNlaG9sZGVyVGV4dDogItCY0LzRjyDRg9GB0YLRgNC+0LnRgdGC'
    '0LLQsCI7IHNlbGVjdEJ5TW91c2U6IHRydWUgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0'
    'dG9uIHsgbGFiZWw6IHJvb3QuZGV2aWNlRWRpdGluZyA/ICLQodC+0YXRgNCw0L3QuNGC0YwiIDogItCY0LfQvNC10L3QuNGC'
    '0Ywg0LjQvNGPIjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeSAmJiAhcm9vdC5zdGF0ZS5jb25uZWN0aW5nICYmICghcm9v'
    'dC5kZXZpY2VFZGl0aW5nIHx8IGRldmljZU5hbWVJbnB1dC50ZXh0LnRyaW0oKS5sZW5ndGggPiAwKTsgb25DbGlja2VkOiB7'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZiAoIXJvb3QuZGV2aWNlRWRpdGluZykgeyBkZXZp'
    'Y2VOYW1lSW5wdXQudGV4dD1yb290LnR1bm5lbC5kZXZpY2VfbmFtZSB8fCAiIjsgcm9vdC5kZXZpY2VFZGl0aW5nPXRydWU7'
    'IGRldmljZU5hbWVJbnB1dC5mb3JjZUFjdGl2ZUZvY3VzKCkgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgZWxzZSByb290LmFjdGlvbih7YWN0aW9uOiJkZXZpY2UtbmFtZSIsbmFtZTpkZXZpY2VOYW1lSW5wdXQudGV4dC50'
    'cmltKCl9LGZ1bmN0aW9uKCl7cm9vdC5kZXZpY2VFZGl0aW5nPWZhbHNlfSkKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgfSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyB2aXNpYmxlOiBy'
    'b290LmRldmljZUVkaXRpbmc7IGxhYmVsOiAi0J7RgtC80LXQvdCwIjsgb25DbGlja2VkOiByb290LmRldmljZUVkaXRpbmc9'
    'ZmFsc2UgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBDLkxhYmVsIHsgdGV4dDogcm9vdC50dW5uZWwuZGV2aWNlX25hbWVfcGVuZGluZyA/ICLQmNC80Y8g0YHQvtGF0YDQsNC9'
    '0LXQvdC+INC90LAg0LrQvtC80L/RjNGO0YLQtdGA0LUg0Lgg0LHRg9C00LXRgiDQvtGC0L/RgNCw0LLQu9C10L3QviDQv9GA'
    '0Lgg0L/QvtC00LrQu9GO0YfQtdC90LjQuC4iIDogItCt0YLQviDQuNC80Y8g0LLQuNC00L3QviDQsiDQstC10LEt0L/QsNC9'
    '0LXQu9C4INGB0YDQtdC00Lgg0LLQsNGI0LjRhSDQv9C+0LTQutC70Y7Rh9C10L3QuNC5LiI7IExheW91dC5maWxsV2lkdGg6'
    'IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiByb290LnRleHRNdXRlZCB9CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgQ2FyZCB7CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBpbXBsaWNpdEhlaWdodDogTWF0aC5tYXgoMjQwLCBjb25uZWN0aW9uQm9keS5pbXBsaWNpdEhlaWdodCArIDQ4KQogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgUmVjdGFuZ2xlIHsgYW5jaG9ycy5sZWZ0OiBwYXJlbnQubGVmdDsgYW5jaG9ycy50'
    'b3A6IHBhcmVudC50b3A7IGFuY2hvcnMubGVmdE1hcmdpbjogMjA7IHdpZHRoOiA0NDsgaGVpZ2h0OiAzOyBjb2xvcjogcm9v'
    'dC5hY2NlbnQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgUmliYm9uTWFyayB7IGFuY2hvcnMucmlnaHQ6IHBhcmVu'
    'dC5yaWdodDsgYW5jaG9ycy52ZXJ0aWNhbENlbnRlcjogcGFyZW50LnZlcnRpY2FsQ2VudGVyOyBhbmNob3JzLnJpZ2h0TWFy'
    'Z2luOiAyMDsgd2lkdGg6IDEwNTsgaGVpZ2h0OiAxNTA7IG9wYWNpdHk6IDAuOCB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlkOiBjb25uZWN0aW9uQm9keQog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgYW5jaG9ycy5tYXJnaW5zOiAyNAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMu'
    'cmlnaHRNYXJnaW46IDE0NQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNwYWNpbmc6IDE1CiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6IHJvb3Quc3RhdGUuYWN0aXZlID8gItCf0L7QtNC60LvRjtGH'
    '0LXQvdC+INGH0LXRgNC10Lcg0K3RgdGC0L7QvdC40Y4iIDogKHJvb3QudHVubmVsLnJ1bm5pbmcgPyAi0J/QvtC00LrQu9GO'
    '0YfQtdC90LjQteKApiIgOiAi0JPQvtGC0L7QsiDQuiDQv9C+0LTQutC70Y7Rh9C10L3QuNGOIik7IGNvbG9yOiByb290LnN0'
    'YXRlLmFjdGl2ZSA/IHJvb3QuZ29vZCA6IHJvb3QudGV4dE1haW47IGZvbnQucGl4ZWxTaXplOiAyMzsgZm9udC5ib2xkOiB0'
    'cnVlOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwIH0KICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogcm9vdC50dW5uZWwubWVzc2FnZSB8fCAi0JLQstC10LTQuNGC0LUg0YLQvtC6'
    '0LXQvSDQutC70LjQtdC90YLQsCI7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9y'
    'OiByb290LnRleHRNdXRlZCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5Qcm9ncmVzc0JhciB7IExheW91'
    'dC5maWxsV2lkdGg6IHRydWU7IHZpc2libGU6IEJvb2xlYW4ocm9vdC50dW5uZWwucnVubmluZykgJiYgIXJvb3Quc3RhdGUu'
    'YWN0aXZlOyBmcm9tOiAwOyB0bzogMTAwOyB2YWx1ZTogTnVtYmVyKHJvb3QudHVubmVsLnByb2dyZXNzIHx8IDApIH0KICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBGbGF0QnV0dG9uIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlkOiBjb25uZWN0aW9u'
    'QnV0dG9uCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICByZWFkb25seSBwcm9wZXJ0eSBib29sIGNh'
    'bkRpc2Nvbm5lY3Q6IEJvb2xlYW4ocm9vdC50dW5uZWwucnVubmluZyB8fCByb290LnN0YXRlLmd1YXJkKQogICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbGFiZWw6IGNhbkRpc2Nvbm5lY3QgPyAi0J7RgtC60LvRjtGH0LjRgtGM'
    'IiA6ICLQn9C+0LTQutC70Y7Rh9C40YLRjCIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHByaW1h'
    'cnk6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVuYWJsZWRCdXR0b246ICFyb290LmJ1'
    'c3kgJiYgKHJvb3QudG9rZW5TYXZlZCB8fCBjYW5EaXNjb25uZWN0KQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiBjYW5EaXNjb25uZWN0ID8gImRpc2Nvbm5lY3QiIDog'
    'ImNvbm5lY3QifSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQktC+0YHRgdGC0LDQvdC+0LLQuNGC0YwiOyBlbmFibGVkQnV0'
    'dG9uOiAhcm9vdC5idXN5ICYmICFyb290LnN0YXRlLmNvbm5lY3RpbmcgJiYgcm9vdC50b2tlblNhdmVkOyBvbkNsaWNrZWQ6'
    'IHJvb3QuYWN0aW9uKHthY3Rpb246ICJyZXBhaXIifSkgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogItCS0LXRgdGMINGC0YDQsNGE0LjQuiDQuNC0'
    '0ZHRgiDRh9C10YDQtdC3IFZQTiwg0LrRgNC+0LzQtSDQstC60LvRjtGH0ZHQvdC90YvRhSDQuNGB0LrQu9GO0YfQtdC90LjQ'
    'uS4g0J/RgNC4INC+0LHRgNGL0LLQtSDQt9Cw0YnQuNGJ0ZHQvdC90YvQtSDQv9C+0LTQutC70Y7Rh9C10L3QuNGPINCx0LvQ'
    'vtC60LjRgNGD0Y7RgtGB0Y8uIjsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsgY29sb3I6'
    'IHJvb3QudGV4dE11dGVkIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAg'
    'fQogICAgICAgICAgICAgICAgICAgICAgICBDYXJkIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxs'
    'V2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxpY2l0SGVpZ2h0OiB0b2tlbkJvZHkuaW1wbGlj'
    'aXRIZWlnaHQgKyA0MAogICAgICAgICAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBpZDogdG9rZW5Cb2R5CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5m'
    'aWxsOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLm1hcmdpbnM6IDIwCiAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxh'
    'YmVsIHsgdGV4dDogItCi0L7QutC10L0g0LrQu9C40LXQvdGC0LAiOyBmb250LnBpeGVsU2l6ZTogMTc7IGZvbnQuYm9sZDog'
    'dHJ1ZTsgY29sb3I6IHJvb3QudGV4dE1haW4gfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB2'
    'aXNpYmxlOiByb290LnRva2VuTG9ja2VkOyB0ZXh0OiByb290LnR1bm5lbC50b2tlbl9oaW50IHx8ICLQotC+0LrQtdC9INGB'
    '0L7RhdGA0LDQvdGR0L0iOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5UZXh0RmllbGQgeyBpZDogdG9rZW5JbnB1dDsgdmlzaWJs'
    'ZTogIXJvb3QudG9rZW5Mb2NrZWQ7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHBsYWNlaG9sZGVyVGV4dDogIkVWTjEt4oCm'
    'IjsgZWNob01vZGU6IFRleHRJbnB1dC5QYXNzd29yZDsgc2VsZWN0QnlNb3VzZTogdHJ1ZTsgZW5hYmxlZDogIXJvb3QuYnVz'
    'eSAmJiAhcm9vdC50dW5uZWwucnVubmluZyB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0'
    'b24geyBsYWJlbDogcm9vdC50b2tlbkxvY2tlZCA/ICLQmNC30LzQtdC90LjRgtGMIiA6ICLQn9C+0LTRgtCy0LXRgNC00LjR'
    'gtGMIjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeSAmJiAhcm9vdC50dW5uZWwucnVubmluZyAmJiAocm9vdC50b2tlbkxv'
    'Y2tlZCB8fCAvXkVWTjEtW0EtWmEtejAtOV8tXXs0M30kLy50ZXN0KHRva2VuSW5wdXQudGV4dC50cmltKCkpKTsgb25DbGlj'
    'a2VkOiB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZiAocm9vdC50b2tlbkxvY2tlZCkgcm9v'
    'dC50b2tlbkVkaXRpbmcgPSB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBlbHNlIHJvb3Qu'
    'YWN0aW9uKHthY3Rpb246ICJ0b2tlbi1zYXZlIiwgdG9rZW46IHRva2VuSW5wdXQudGV4dC50cmltKCl9LCBmdW5jdGlvbigp'
    'IHsgdG9rZW5JbnB1dC5jbGVhcigpOyByb290LnRva2VuRWRpdGluZyA9IGZhbHNlIH0pCiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIH0gfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgdmlz'
    'aWJsZTogcm9vdC50b2tlbkVkaXRpbmc7IGxhYmVsOiAi0J7RgtC80LXQvdCwIjsgb25DbGlja2VkOiB7IHRva2VuSW5wdXQu'
    'Y2xlYXIoKTsgcm9vdC50b2tlbkVkaXRpbmcgPSBmYWxzZSB9IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQntC00LjQvSDRgtC+0LrQtdC9INC9'
    '0LAg0YfQtdC70L7QstC10LrQsCDigJQg0LTQu9GPINCy0YHQtdGFINC10LPQviDRg9GB0YLRgNC+0LnRgdGC0LIuIjsgY29s'
    'b3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAg'
    'ICAgfQogICAgICAgICAgICAgICAgICAgICAgICBDYXJkIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5m'
    'aWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGltcGxpY2l0SGVpZ2h0OiByb3V0ZUJvZHkuaW1w'
    'bGljaXRIZWlnaHQgKyA0MAogICAgICAgICAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICBpZDogcm91dGVCb2R5CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9y'
    'cy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLm1hcmdpbnM6IDIwCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTIKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBD'
    'LkxhYmVsIHsgdGV4dDogItCc0LDRgNGI0YDRg9GCIjsgZm9udC5waXhlbFNpemU6IDE3OyBmb250LmJvbGQ6IHRydWU7IGNv'
    'bG9yOiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkNvbWJvQm94IHsKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaWQ6IHJvdXRlUGlja2VyCiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZW5h'
    'YmxlZDogIXJvb3QuYnVzeSAmJiAhcm9vdC5zdGF0ZS5jb25uZWN0aW5nCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIHByb3BlcnR5IHZhciBjaG9pY2VzOiBbe2lkOiJhdXRvIixsYWJlbDoi0JDQstGC0L7QvNCw0YLQuNGH0LXRgdC6'
    '0LgifV0uY29uY2F0KChyb290LnR1bm5lbC5yb3V0ZXMgfHwge30pLmNob2ljZXMgfHwgW10pCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIG1vZGVsOiBjaG9pY2VzCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHRl'
    'eHRSb2xlOiAibGFiZWwiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGN1cnJlbnRJbmRleDogewogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdmFyIHNlbGVjdGVkID0gKHJvb3QudHVubmVsLnJvdXRlcyB8'
    'fCB7fSkuc2VsZWN0ZWQgfHwgImF1dG8iCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBmb3IgKGxl'
    'dCBpPTA7aTxjaG9pY2VzLmxlbmd0aDtpKyspIGlmIChjaG9pY2VzW2ldLmlkID09PSBzZWxlY3RlZCkgcmV0dXJuIGkKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJldHVybiAwCiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgb25BY3RpdmF0ZWQ6IHJvb3QuYWN0aW9u'
    'KHthY3Rpb246InJvdXRlIix2YWx1ZTpjaG9pY2VzW2N1cnJlbnRJbmRleF0uaWR9KQogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogItCQ0LLRgtC+0LzQ'
    'sNGC0LjRh9C10YHQutC4OiDQvtC00LjQvSDQt9Cw0LzQtdGALCDQt9Cw0YLQtdC8INC/0L7QtNC60LvRjtGH0LXQvdC40LUg'
    '0L/QviDRgdC+0YXRgNCw0L3RkdC90L3QvtC80YMg0L/QvtGA0Y/QtNC60YMuINCa0LDQttC00YvQuSDQvdC+0LLRi9C5INC3'
    '0LDQv9GD0YHQuiDigJQg0YEg0L/QtdGA0LLQvtCz0L4g0LzQtdGB0YLQsC4gwqvQktC+0YHRgdGC0LDQvdC+0LLQuNGC0YzC'
    'uyDQv9C+0LLRgtC+0YDRj9C10YIg0LfQsNC80LXRgC4iOyB3cmFwTW9kZTogVGV4dC5XcmFwOyBMYXlvdXQuZmlsbFdpZHRo'
    'OiB0cnVlOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJlcGVhdGVy'
    'IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbW9kZWw6IChyb290LnR1bm5lbC5yb3V0ZXMgfHwge30p'
    'Lm9yZGVyIHx8IFtdCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRlbGVnYXRlOiBDLkxhYmVsIHsKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVkIHByb3BlcnR5IHN0cmluZyBtb2RlbERhdGEK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVkIHByb3BlcnR5IGludCBpbmRleAogICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgdGV4dDogewogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIHZhciBjaG9pY2VzID0gKHJvb3QudHVubmVsLnJvdXRlcyB8fCB7fSkuY2hvaWNlcyB8fCBbXQog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZhciBsYWJlbCA9IG1vZGVsRGF0YQogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZvciAobGV0IGk9MDtpPGNob2ljZXMubGVuZ3RoO2krKykg'
    'aWYgKGNob2ljZXNbaV0uaWQgPT09IG1vZGVsRGF0YSkgbGFiZWw9Y2hvaWNlc1tpXS5sYWJlbAogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJldHVybiAoaW5kZXgrMSkrIi4gIitsYWJlbAogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0'
    'LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgd3JhcE1vZGU6IFRleHQu'
    'V3JhcAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY29sb3I6IHJvb3QudGV4dE11dGVkCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAg'
    'ICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0J7RgtC60YDRi9GC0Ywg0LbQuNCy0YPRjiDQt9Cw0Y/QstC60YMiOyBlbmFibGVk'
    'QnV0dG9uOiByb290LnRva2VuU2F2ZWQgJiYgIXJvb3QuYnVzeTsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiJs'
    'aXZlLXN1cHBvcnQifSkgfQogICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6ICLQntGC0YfRkdGC'
    'INC00LvRjyDQv9C+0LTQtNC10YDQttC60LgiOyBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5ICYmICFyb290LnN0YXRlLmNv'
    'bm5lY3Rpbmc7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjoicmVwb3J0LXByZXZpZXcifSxmdW5jdGlvbihyZXBs'
    'eSl7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB2YXIgcmVwb3J0PUpTT04ucGFyc2UocmVwbHkub3V0cHV0KTtyb290'
    'LnJlcG9ydElkPXJlcG9ydC5yZXBvcnRfaWQ7cm9vdC5yZXBvcnRUZXh0PUpTT04uc3RyaW5naWZ5KHJlcG9ydCxudWxsLDIp'
    'O3JlcG9ydENvbnNlbnQuY2hlY2tlZD1mYWxzZTtzdXBwb3J0RGlhbG9nLm9wZW4oKQogICAgICAgICAgICAgICAgICAgICAg'
    'ICB9KSB9CiAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCf0YDQvtCy0LXRgNC40YLRjCDQ'
    'vtCx0L3QvtCy0LvQtdC90LjRjyI7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3k7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24o'
    'e2FjdGlvbjogInVwZGF0ZSJ9KSB9CiAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgIENvbHVtbkxh'
    'eW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6IHJvb3QucGFnZUluZGV4ID49IDEgJiYgcm9vdC5wYWdl'
    'SW5kZXggPD0gNAogICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgIHNwYWNpbmc6IDE2CiAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgewogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgd3JhcE1vZGU6'
    'IFRleHQuV3JhcAogICAgICAgICAgICAgICAgICAgICAgICAgICAgY29sb3I6IHJvb3QudGV4dE11dGVkCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICB0ZXh0OiByb290LnBhZ2VJbmRleCA9PT0gMSA/ICLQktGL0LHRgNCw0L3QvdGL0LUg0L/RgNC4'
    '0LvQvtC20LXQvdC40Y8g0L/QvtC00LrQu9GO0YfQsNGO0YLRgdGPINC90LDQv9GA0Y/QvNGD0Y4uINCe0YHRgtCw0LvRjNC9'
    '0YvQtSDQuNGB0L/QvtC70YzQt9GD0Y7RgiBWUE4uIiA6IHJvb3QucGFnZUluZGV4ID09PSAyID8gItCU0L7QsdCw0LLRjNGC'
    '0LUg0LTQvtC80LXQvSwg0LDQtNGA0LXRgSDQuNC70Lgg0L/QvtC00YHQtdGC0YwuINCU0L7QvNC10L3RiyDQstC60LvRjtGH'
    '0LDRjtGCINC/0L7QtNC00L7QvNC10L3Rizsg0LfQvdCw0LogPSDQt9Cw0LTQsNGR0YIg0YLQvtGH0L3QvtC1INGB0L7QstC/'
    '0LDQtNC10L3QuNC1LiDQn9GA0Lgg0L7QsdGJ0LXQvCBJUCDQu9GD0YfRiNC1INGD0LrQsNC30YvQstCw0YLRjCDQtNC+0LzQ'
    'tdC9LiIgOiByb290LnBhZ2VJbmRleCA9PT0gMyA/ICLQmNGB0YXQvtC00Y/RidC40LUg4oCUINC/0L7QtNC60LvRjtGH0LXQ'
    'vdC40Y8g0Log0YPQutCw0LfQsNC90L3QvtC80YMg0L/QvtGA0YLRgy4g0JLRhdC+0LTRj9GJ0LjQtSDigJQg0L/RgNGP0LzR'
    'i9C1INC+0YLQstC10YLRiyDQstCw0YjQtdCz0L4g0YHQtdGA0LLQtdGA0LAuINCe0LHQsCDigJQg0L7QsdCwINC90LDQv9GA'
    '0LDQstC70LXQvdC40Y8uIiA6ICLQntCx0YvRh9C90YvQuSBETlMg0L7RgdGC0LDRkdGC0YHRjyDQsiBWUE4uINCU0L7QsdCw'
    '0LLQu9C10L3QvdGL0LUg0LfQtNC10YHRjCBETlMt0YHQtdGA0LLQtdGA0Ysg0L/QvtC70YPRh9Cw0Y7RgiDQt9Cw0L/RgNC+'
    '0YHRiyDQvdCw0L/RgNGP0LzRg9GOINC4INC80L7Qs9GD0YIg0LLQuNC00LXRgtGMINC30LDQv9GA0LDRiNC40LLQsNC10LzR'
    'i9C1INC40LzQtdC90LAuINCt0YLQviDQvdC1INGB0L/QuNGB0L7QuiDRgdCw0LnRgtC+0LIuIgogICAgICAgICAgICAgICAg'
    'ICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkNvbWJvQm94IHsgaWQ6IHBv'
    'cnRQcm90b2NvbDsgdmlzaWJsZTogcm9vdC5wYWdlSW5kZXggPT09IDM7IG1vZGVsOiBbIlRDUCIsICJVRFAiLCAiQk9USCJd'
    'OyBMYXlvdXQucHJlZmVycmVkV2lkdGg6IDEwMCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLlRleHRGaWVsZCB7'
    'IGlkOiBleGNlcHRpb25JbnB1dDsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgc2VsZWN0QnlNb3VzZTogdHJ1ZTsgcGxhY2Vo'
    'b2xkZXJUZXh0OiByb290LnBhZ2VJbmRleCA9PT0gMSA/ICLQmNC80Y8g0L/RgNC+0YbQtdGB0YHQsCDQuNC70LggL9C/0L7Q'
    'u9C90YvQuS/Qv9GD0YLRjCIgOiByb290LnBhZ2VJbmRleCA9PT0gMiA/ICJleGFtcGxlLmNvbSDQuNC70LggMTkyLjE2OC4x'
    'LjIwIiA6IHJvb3QucGFnZUluZGV4ID09PSAzID8gIjI1NTY1IiA6ICLQkNC00YDQtdGBIEROUywg0L3QsNC/0YDQuNC80LXR'
    'gCAxOTIuMTY4LjEuMSIgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5Db21ib0JveCB7IGlkOiBwb3J0RGlyZWN0'
    'aW9uOyB2aXNpYmxlOiByb290LnBhZ2VJbmRleCA9PT0gMzsgbW9kZWw6IFsi0JjRgdGF0L7QtNGP0YnQuNC1IiwgItCS0YXQ'
    'vtC00Y/RidC40LUiLCAi0J7QsdCwIl07IExheW91dC5wcmVmZXJyZWRXaWR0aDogMTQwIH0KICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCU0L7QsdCw0LLQuNGC0YwiOyBwcmltYXJ5OiB0cnVlOyBlbmFibGVk'
    'QnV0dG9uOiAhcm9vdC5idXN5ICYmIGV4Y2VwdGlvbklucHV0LnRleHQudHJpbSgpLmxlbmd0aCA+IDA7IG9uQ2xpY2tlZDog'
    'ewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGNvbnN0IHZhbHVlID0gcm9vdC5wYWdlSW5kZXggPT09IDMgPyBw'
    'b3J0UHJvdG9jb2wuY3VycmVudFRleHQudG9Mb3dlckNhc2UoKSArICI6IiArIGV4Y2VwdGlvbklucHV0LnRleHQudHJpbSgp'
    'ICsgIjoiICsgWyJvdXQiLCAiaW4iLCAiYm90aCJdW3BvcnREaXJlY3Rpb24uY3VycmVudEluZGV4XSA6IGV4Y2VwdGlvbklu'
    'cHV0LnRleHQudHJpbSgpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcm9vdC5hY3Rpb24oe2FjdGlvbjogImFk'
    'ZCIsIGNhdGVnb3J5OiByb290LmNhdGVnb3J5LCB2YWx1ZTogdmFsdWV9LCBmdW5jdGlvbigpIHsgZXhjZXB0aW9uSW5wdXQu'
    'Y2xlYXIoKSB9KQogICAgICAgICAgICAgICAgICAgICAgICAgICAgfSB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAg'
    'ICAgICAgICAgICAgICAgICAgICAgUmVwZWF0ZXIgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgbW9kZWw6IHJvb3Qu'
    'cG9saWN5W3Jvb3QuY2F0ZWdvcnldIHx8IFtdCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBkZWxlZ2F0ZTogUm93TGF5'
    'b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBzdHJpbmcgbW9kZWxEYXRh'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiBtb2RlbERhdGE7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBN'
    'b2RlOiBUZXh0LldyYXBBbnl3aGVyZTsgY29sb3I6IHJvb3QudGV4dE1haW4gfQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCj0LTQsNC70LjRgtGMIjsgZGFuZ2VyOiB0cnVlOyBlbmFibGVkQnV0dG9u'
    'OiAhcm9vdC5idXN5OyBvbkNsaWNrZWQ6IHJvb3QuYWN0aW9uKHthY3Rpb246ICJyZW1vdmUiLCBjYXRlZ29yeTogcm9vdC5j'
    'YXRlZ29yeSwgdmFsdWU6IG1vZGVsRGF0YX0pIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAg'
    'ICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdmlzaWJsZTogIShyb290LnBvbGljeVty'
    'b290LmNhdGVnb3J5XSB8fCBbXSkubGVuZ3RoOyB0ZXh0OiAi0JLQsNGI0LjRhSDQuNGB0LrQu9GO0YfQtdC90LjQuSDQv9C+'
    '0LrQsCDQvdC10YIiOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAgICAgICAgICAgICAgICAgICBSaWJib25Td2l0'
    'Y2ggeyB0ZXh0OiAi0J7RgtC+0LHRgNCw0LfQuNGC0Ywg0LHQsNC30L7QstGL0LUg0LjRgdC60LvRjtGH0LXQvdC40Y8iOyBj'
    'aGVja2VkOiByb290LnNob3dCYXNlOyBvblRvZ2dsZWQ6IHJvb3Quc2hvd0Jhc2UgPSBjaGVja2VkIH0KICAgICAgICAgICAg'
    'ICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6'
    'IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6IHJvb3Quc2hvd0Jhc2UKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIFJlcGVhdGVyIHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBtb2RlbDogKHJvb3QucG9s'
    'aWN5LmJhc2UgfHwge30pW3Jvb3QuY2F0ZWdvcnldIHx8IFtdCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZGVs'
    'ZWdhdGU6IFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVkIHByb3BlcnR5'
    'IHZhciBtb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1'
    'ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogbW9kZWxEYXRhLmxhYmVsOyBM'
    'YXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyBjb2xvcjogcm9vdC50ZXh0TWFpbiB9CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIFJpYmJvblN3aXRjaCB7IGNoZWNrZWQ6IEJvb2xlYW4obW9kZWxEYXRh'
    'LmVuYWJsZWQpOyBlbmFibGVkOiAhcm9vdC5idXN5OyBvblRvZ2dsZWQ6IHJvb3QuYWN0aW9uKHthY3Rpb246ICJiYXNlIiwg'
    'Y2F0ZWdvcnk6IHJvb3QuY2F0ZWdvcnksIHZhbHVlOiBtb2RlbERhdGEuaWQsIGVuYWJsZWQ6IGNoZWNrZWR9KSB9CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgQy5MYWJlbCB7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNv'
    'bG9yOiByb290LnRleHRNdXRlZDsgdGV4dDogItCS0Ysg0LzQvtC20LXRgtC1INCy0YvQutC70Y7Rh9C40YLRjCDQu9GO0LHQ'
    'vtC1INCx0LDQt9C+0LLQvtC1INC/0YDQsNCy0LjQu9C+LiDQodC60YDRi9GC0LjQtSDRgdC/0LjRgdC60LAg0L3QtSDQvNC1'
    '0L3Rj9C10YIg0LXQs9C+INGB0L7RgdGC0L7Rj9C90LjQtS4iIH0KICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAg'
    'ICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogcm9v'
    'dC5wYWdlSW5kZXggPT09IDEKICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAi0JfQsNC/0YPRidC10L3RiyDRgdC10LnRh9Cw0YEi'
    'OyBmb250LnBpeGVsU2l6ZTogMTg7IGZvbnQuYm9sZDogdHJ1ZTsgY29sb3I6IHJvb3QudGV4dE1haW4gfQogICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmls'
    'bFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5UZXh0RmllbGQgeyBpZDogYXBwU2VhcmNo'
    'OyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBwbGFjZWhvbGRlclRleHQ6ICLQn9C+0LjRgdC6INC/0YDQuNC70L7QttC10L3Q'
    'uNGPIiB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0J7QsdC90L7QstC4'
    '0YLRjCDRgdC/0LjRgdC+0LoiOyBlbmFibGVkQnV0dG9uOiAhcm9vdC5ydW5uaW5nUGVuZGluZzsgb25DbGlja2VkOiByb290'
    'LnJlZnJlc2hSdW5uaW5nKCkgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgUmVwZWF0ZXIgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIG1vZGVsOiByb290LnBhZ2VJbmRleCA9'
    'PT0gMSA/IHJvb3QuZmlsdGVyZWRSdW5uaW5nKCkgOiBbXQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRlbGVn'
    'YXRlOiBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSB2'
    'YXIgbW9kZWxEYXRhCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiBtb2RlbERhdGEubmFtZTsgY29sb3I6IHJvb3QudGV4dE1haW4gfQogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6IG1vZGVsRGF0YS5leGU7IExheW91dC5m'
    'aWxsV2lkdGg6IHRydWU7IGVsaWRlOiBUZXh0LkVsaWRlTWlkZGxlOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQ7IGZvbnQucGl4'
    'ZWxTaXplOiAxMSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiBtb2RlbERhdGEuZXhjbHVkZWQgPyAi0JTQvtCx0LDQstC70LXQ'
    'vdC+IiA6ICLQkiDQvtCx0YXQvtC0IjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeSAmJiAhbW9kZWxEYXRhLmV4Y2x1ZGVk'
    'OyBvbkNsaWNrZWQ6IHJvb3QuYWN0aW9uKHthY3Rpb246ICJhZGQiLCBjYXRlZ29yeTogImFwcGxpY2F0aW9ucyIsIHZhbHVl'
    'OiBTdHJpbmcobW9kZWxEYXRhLmV4ZSB8fCBtb2RlbERhdGEubmFtZSB8fCAiIil9KSB9CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgIHZpc2libGU6IHJvb3QucGFnZUluZGV4ID09PSA2CiAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxs'
    'V2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTIKICAgICAgICAgICAgICAgICAgICAgICAg'
    'Qy5MYWJlbCB7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiByb290LnRleHRN'
    'dXRlZDsgdGV4dDogcm9vdC50b2tlblNhdmVkID8gItCX0LDQv9GD0YHRgtC40YLQtSDQuNCz0YDRgyDQuNC70Lgg0YHQtdGA'
    '0LLQtdGAINC90LAg0J/Qmi4g0JvRjtCx0L7QuSwg0LrQvtC80YMg0LjQt9Cy0LXRgdGC0LXQvSDQv9GD0LHQu9C40YfQvdGL'
    '0Lkg0LDQtNGA0LXRgSwg0YHQvNC+0LbQtdGCINC/0L7QtNC60LvRjtGH0LjRgtGM0YHRjyDQuiDQstGL0LHRgNCw0L3QvdC+'
    '0LzRgyDQv9C+0YDRgtGDLCDQv9C+0LrQsCDQv9GA0LjQu9C+0LbQtdC90LjQtSDQvtGC0LrRgNGL0YLQvi4iIDogItCh0L3Q'
    'sNGH0LDQu9CwINC/0L7QtNGC0LLQtdGA0LTQuNGC0LUg0YLQvtC60LXQvSDQstC+INCy0LrQu9Cw0LTQutC1IFZQTi4iIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuVGV4dEZp'
    'ZWxkIHsgaWQ6IHB1YmxpY0xvY2FsOyBwbGFjZWhvbGRlclRleHQ6ICLQm9C+0LrQsNC70YzQvdGL0Lkg0L/QvtGA0YIiOyBt'
    'YXhpbXVtTGVuZ3RoOiA1OyB2YWxpZGF0b3I6IEludFZhbGlkYXRvciB7IGJvdHRvbTogMTsgdG9wOiA2NTUzNSB9IGVuYWJs'
    'ZWQ6ICFyb290LnN0YXRlLnB1YmxpY19wb3J0IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuQ29tYm9Cb3ggeyBp'
    'ZDogcHVibGljUHJvdG87IG1vZGVsOiBbIlRDUCArIFVEUCIsICJUQ1AiLCAiVURQIl07IGVuYWJsZWQ6ICFyb290LnN0YXRl'
    'LnB1YmxpY19wb3J0IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCe0YLQutGA'
    '0YvRgtGMIjsgcHJpbWFyeTogdHJ1ZTsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeSAmJiByb290LnRva2VuU2F2ZWQgJiYg'
    'cHVibGljTG9jYWwuYWNjZXB0YWJsZUlucHV0ICYmICFyb290LnN0YXRlLnB1YmxpY19wb3J0OyBvbkNsaWNrZWQ6IHJvb3Qu'
    'YWN0aW9uKHthY3Rpb246InB1YmxpYy1vcGVuIiwgcG9ydDpOdW1iZXIocHVibGljTG9jYWwudGV4dCksIHByb3RvY29sOlsi'
    'Ym90aCIsInRjcCIsInVkcCJdW3B1YmxpY1Byb3RvLmN1cnJlbnRJbmRleF19KSB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'IH0KICAgICAgICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZpc2li'
    'bGU6ICEhcm9vdC5zdGF0ZS5wdWJsaWNfcG9ydAogICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5UZXh0RmllbGQgeyBp'
    'ZDogcHVibGljQWRkcmVzczsgcmVhZE9ubHk6IHRydWU7IHNlbGVjdEJ5TW91c2U6IHRydWU7IHRleHQ6IHJvb3Quc3RhdGUu'
    'cHVibGljX3BvcnQgfHwgIiIgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0KHQ'
    'utC+0L/QuNGA0L7QstCw0YLRjCI7IG9uQ2xpY2tlZDogeyBwdWJsaWNBZGRyZXNzLnNlbGVjdEFsbCgpOyBwdWJsaWNBZGRy'
    'ZXNzLmNvcHkoKSB9IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24geyBsYWJlbDogItCX0LDQutGA'
    '0YvRgtGMINC/0L7RgNGCIjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeTsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0'
    'aW9uOiJwdWJsaWMtY2xvc2UifSkgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgfQog'
    'ICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgIHZpc2libGU6IHJvb3Qu'
    'cGFnZUluZGV4ID09PSA1CiAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgc3BhY2luZzogMTgKICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IExheW91dC5maWxs'
    'V2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiByb290LnRleHRNdXRlZDsgdGV4dDogIldheWRyb2lk'
    'INGD0L/RgNCw0LLQu9GP0LXRgtGB0Y8g0L7RgtC00LXQu9GM0L3QviDQvtGCINC/0YDQuNC70L7QttC10L3QuNC5INC60L7Q'
    'vNC/0YzRjtGC0LXRgNCwLiDQn9C+INGD0LzQvtC70YfQsNC90LjRjiDQstC10YHRjCDQtdCz0L4g0YLRgNCw0YTQuNC6LCDQ'
    'stC60LvRjtGH0LDRjyBETlMsINC40LTRkdGCINC90LDQv9GA0Y/QvNGD0Y4uIiB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'IFJpYmJvblN3aXRjaCB7IHRleHQ6ICJXYXlkcm9pZCDQsiDQvtCx0YXQvtC0IFZQTiI7IGNoZWNrZWQ6IHJvb3QucG9saWN5'
    'LndheWRyb2lkX2RpcmVjdCAhPT0gZmFsc2U7IGVuYWJsZWQ6ICFyb290LmJ1c3k7IG9uVG9nZ2xlZDogcm9vdC5hY3Rpb24o'
    'e2FjdGlvbjogIndheWRyb2lkIiwgZW5hYmxlZDogY2hlY2tlZH0pIH0KICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJl'
    'bCB7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiByb290LnRleHRNdXRlZDsg'
    'dGV4dDogcm9vdC5wb2xpY3kud2F5ZHJvaWRfZGlyZWN0ICE9PSBmYWxzZSA/ICLQn9GA0Y/QvNC+0LUg0L/QvtC00LrQu9GO'
    '0YfQtdC90LjQtTogV2F5ZHJvaWQg0LjRgdC/0L7Qu9GM0LfRg9C10YIg0LDQtNGA0LXRgSDQstCw0YjQtdCz0L4g0L/RgNC+'
    '0LLQsNC50LTQtdGA0LAuINCe0LHRidC40LUg0LjRgdC60LvRjtGH0LXQvdC40Y8g0L3QtSDQvtCz0YDQsNC90LjRh9C40LLQ'
    'sNGO0YIg0Y3RgtC+0YIg0YDQtdC20LjQvC4iIDogIldheWRyb2lkINC40YHQv9C+0LvRjNC30YPQtdGCIFZQTi4g0J/RgNC4'
    'INC+0LHRgNGL0LLQtSDRgtGD0L3QvdC10LvRjyDQtdCz0L4g0LLQvdC10YjQvdC40LUg0L/QvtC00LrQu9GO0YfQtdC90LjR'
    'jyDQsdC70L7QutC40YDRg9GO0YLRgdGPLiIgfQogICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgIH0KICAg'
    'ICAgICAgICAgfQogICAgICAgIH0KICAgIH0KfQo='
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
  echo "Evgenium Network GUI is not installed. Run: vpn gui install" >&2
  exit 1
fi
exec /usr/bin/python3 "$GUI" "$@"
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

def http_get(url: str, max_bytes: int = MAX_DOWNLOAD_BYTES) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        fail("Разрешены только HTTPS URL.")

    ctx = ssl.create_default_context()
    retryable_http = {408, 425, 429, 500, 502, 503, 504}
    attempts = 4
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": f"EvgeniusVPNManager/{MANAGER_VERSION}",
                "Accept": "application/vnd.github+json, application/json, text/plain, */*",
            },
        )
        retryable = False
        try:
            with urllib.request.urlopen(req, timeout=40, context=ctx) as r:
                out = bytearray()
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    out += chunk
                    if len(out) > max_bytes:
                        fail(f"Загрузка превысила лимит {max_bytes} bytes.")
                return bytes(out)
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
    ok(f"Evgenium Network GUI установлен: {package}")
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
    ok("Evgenium Network GUI удалён из профиля пользователя.")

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
    print("Шестерёнка E-VPN открывает отдельное приложение Evgenium Network.")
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
        ok("Plasma-виджет Evgenium Network удалён.")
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

def manager_update_manifest(settings: dict, manifest_url: str) -> bool:
    info("Проверяю обновление VPN Manager...")
    manifest = json.loads(http_get(manifest_url, 1024 * 1024))
    version = str(manifest.get("version") or "")
    url = str(manifest.get("url") or "")
    expected = str(manifest.get("sha256") or "").lower()

    if version == MANAGER_VERSION:
        info(f"VPN Manager {MANAGER_VERSION}: проверяю завершение установки CLI и GUI...")
        finish_installation(settings, reconnect=False)
        return False
    if not re.fullmatch(r"[0-9A-Za-z._+-]+", version):
        fail("Некорректная version в manager manifest.")
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        fail("Некорректный sha256 в manager manifest.")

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
    'b2NrZXQKaW1wb3J0IHBsYXRmb3JtCmltcG9ydCB1cmxsaWIucmVxdWVzdAppbXBvcnQgc3NsCmltcG9ydCBzdGF0CmltcG9y'
    'dCBzdWJwcm9jZXNzCmltcG9ydCB0ZW1wZmlsZQppbXBvcnQgdGltZQppbXBvcnQgc3lzCmZyb20gdHlwaW5nIGltcG9ydCBO'
    'YW1lZFR1cGxlCgpjbGFzcyBMYXlvdXQoTmFtZWRUdXBsZSk6CiAgICByb290OiBQYXRoCiAgICBydW50aW1lOiBQYXRoCiAg'
    'ICBzdGF0ZTogUGF0aAogICAgdW5pdDogc3RyCiAgICByZWNvdmVyeTogc3RyCiAgICBndWFyZDogc3RyCiAgICBuYW1lc3Bh'
    'Y2U6IHN0cgogICAgaG9zdDogc3RyCiAgICBwZWVyOiBzdHIKICAgIGhvc3RfdGFibGU6IHN0cgogICAgbmFtZXNwYWNlX3Rh'
    'YmxlOiBzdHIKICAgIGd1YXJkX3RhYmxlOiBzdHIKICAgIGNvbW1hbmRfcHJlZml4OiBzdHIKICAgIGlrZTogc3RyCgoKQ1VS'
    'UkVOVCA9IExheW91dChQYXRoKCcvZXRjL3Zwbi1tYW5hZ2VyL3R1bm5lbCcpLCBQYXRoKCcvcnVuL2V2Z2VuaXVtLXZwbicp'
    'LAogICAgICAgICAgICAgICAgIFBhdGgoJy92YXIvbGliL3Zwbi1tYW5hZ2VyL3R1bm5lbC5qc29uJyksCiAgICAgICAgICAg'
    'ICAgICAgJ2V2Z2VuaXVtLXZwbi5zZXJ2aWNlJywgJ2V2Z2VuaXVtLXZwbi1yZWNvdmVyeS5zZXJ2aWNlJywgJ2V2Z2VuaXVt'
    'LXZwbi1raWxsc3dpdGNoLnNlcnZpY2UnLAogICAgICAgICAgICAgICAgICdldm4tdnBuJywgJ2V2bi12cG4taG9zdCcsICdl'
    'dm4tdnBuLXBlZXInLCAnZXZnZW5pdW1fdnBuX2hvc3QnLAogICAgICAgICAgICAgICAgICdldmdlbml1bV92cG5fbmFtZXNw'
    'YWNlJywgJ2V2Z2VuaXVtX3Zwbl9ndWFyZCcsICdpbnRlcm5hbC12cG4nLCAnZXZnZW5pdW0tdnBuJykKIyBWZXJzaW9ucyB0'
    'aHJvdWdoIDAuNS44IHVzZWQgdGhlIGZvcm1lciBpbmdyZXNzIGhvc3QncyBuYW1lIGZvciBsb2NhbCByZXNvdXJjZXMuCkxF'
    'R0FDWSA9IExheW91dChQYXRoKCcvZXRjL3Zwbi1tYW5hZ2VyL3N0YXJmaXZlLXR1bm5lbCcpLCBQYXRoKCcvcnVuL2V2Z2Vu'
    'aXVtLXN0YXJmaXZlLXR1bm5lbCcpLAogICAgICAgICAgICAgICAgUGF0aCgnL3Zhci9saWIvdnBuLW1hbmFnZXIvc3RhcmZp'
    'dmUtdHVubmVsLmpzb24nKSwKICAgICAgICAgICAgICAgICdldmdlbml1bS1zdGFyZml2ZS10dW5uZWwuc2VydmljZScsICdl'
    'dmdlbml1bS1zdGFyZml2ZS10dW5uZWwtcmVjb3Zlci5zZXJ2aWNlJywKICAgICAgICAgICAgICAgICdldmdlbml1bS1zdGFy'
    'Zml2ZS1mdWxsLWd1YXJkLnNlcnZpY2UnLCAnZXZuLXN0YXJmaXZlJywgJ2V2bi1zZi1ob3N0JywgJ2V2bi1zZi1wZWVyJywK'
    'ICAgICAgICAgICAgICAgICdldmdlbml1bV9zdGFyZml2ZV9sYWJfaG9zdCcsICdldm5fc3RhcmZpdmVfZ3VhcmQnLCAnZXZu'
    'X3N0YXJmaXZlX2Z1bGwnLCAnaW50ZXJuYWwtc3RhcmZpdmUnLCAnc3RhcmZpdmUnKQpVTklUX0RJUiA9IFBhdGgoJy9ldGMv'
    'c3lzdGVtZC9zeXN0ZW0nKQpMQVlPVVRfVFJBTlNBQ1RJT04gPSBQYXRoKCcvdmFyL2xpYi92cG4tbWFuYWdlci90dW5uZWwt'
    'bGF5b3V0LXRyYW5zaXRpb24nKQoKCmRlZiB1c2VfbGF5b3V0KGxheW91dCk6CiAgICBnbG9iYWwgTEFZT1VULCBST09ULCBS'
    'VU5USU1FLCBTVEFURSwgVU5JVCwgUkVDT1ZFUllfVU5JVCwgR1VBUkRfVU5JVCwgTlMsIEhPU1QsIFBFRVIsIE5GVCwgTkFN'
    'RVNQQUNFX0dVQVJELCBGVUxMX0dVQVJECiAgICBMQVlPVVQgPSBsYXlvdXQKICAgIFJPT1QsIFJVTlRJTUUsIFNUQVRFID0g'
    'bGF5b3V0LnJvb3QsIGxheW91dC5ydW50aW1lLCBsYXlvdXQuc3RhdGUKICAgIFVOSVQsIFJFQ09WRVJZX1VOSVQsIEdVQVJE'
    'X1VOSVQgPSBsYXlvdXQudW5pdCwgbGF5b3V0LnJlY292ZXJ5LCBsYXlvdXQuZ3VhcmQKICAgIE5TLCBIT1NULCBQRUVSID0g'
    'bGF5b3V0Lm5hbWVzcGFjZSwgbGF5b3V0Lmhvc3QsIGxheW91dC5wZWVyCiAgICBORlQsIE5BTUVTUEFDRV9HVUFSRCwgRlVM'
    'TF9HVUFSRCA9IGxheW91dC5ob3N0X3RhYmxlLCBsYXlvdXQubmFtZXNwYWNlX3RhYmxlLCBsYXlvdXQuZ3VhcmRfdGFibGUK'
    'Cgp1c2VfbGF5b3V0KENVUlJFTlQpCk5FVFdPUksgPSAnMTcyLjI5LjI0Ni4wLzMwJwpDTElFTlQgPSAnMTcyLjI5LjI0Ni4y'
    'JwpHQVRFV0FZID0gJzE3Mi4yOS4yNDYuMScKVEFCTEUgPSA1MTgyNApQUklPUklUWSA9IDc1ClNFUlZFUiA9ICcxOTUuMjA5'
    'LjIxMS4xNjMnCklLRV9QT1JUID0gMjQ1NTAKRU5EUE9JTlRTID0gKFNFUlZFUiwgJzM4LjE4MC4xNjQuNjcnKQpDQU5ESURB'
    'VEVTID0gKAogeydpZCc6J3J1LXVkcCcsJ2FkZHJlc3MnOlNFUlZFUiwnaWRlbnRpdHknOlNFUlZFUiwncG9ydCc6MjQ1NTAs'
    'J3Rscyc6RmFsc2UsJ2xhYmVsJzonSFNWRFMg4oaSINCt0YHRgtC+0L3QuNGPJ30sCiB7J2lkJzonZWUtdGxzJywnYWRkcmVz'
    'cyc6JzM4LjE4MC4xNjQuNjcnLCdpZGVudGl0eSc6JzM4LjE4MC4xNjQuNjcnLCdwb3J0Jzo0NDMsJ3Rscyc6VHJ1ZSwnbGFi'
    'ZWwnOifQrdGB0YLQvtC90LjRjyDRh9C10YDQtdC3IFRMUyd9LAogeydpZCc6J2VlLWV2Z3QnLCdhZGRyZXNzJzonMzguMTgw'
    'LjE2NC42NycsJ2lkZW50aXR5JzonMzguMTgwLjE2NC42NycsJ3BvcnQnOjQ0MywndGxzJzpGYWxzZSwnZXZndCc6VHJ1ZSwn'
    'bGFiZWwnOifQrdGB0YLQvtC90LjRjyDRh9C10YDQtdC3IEV2Z2VuaXVtVHVubmVsJ30sCiB7J2lkJzonZWUtZXZndC1ydScs'
    'J2FkZHJlc3MnOiczOC4xODAuMTY0LjY3JywnaWRlbnRpdHknOiczOC4xODAuMTY0LjY3JywncG9ydCc6NDQzLCd0bHMnOkZh'
    'bHNlLCdldmd0JzpUcnVlLCd0cmFuc3BvcnRfYWRkcmVzcyc6U0VSVkVSLCd0cmFuc3BvcnRfcG9ydCc6MjQ1NzksJ2xhYmVs'
    'JzonRXZnZW5pdW1UdW5uZWwgwrcgSFNWRFMg4oaSINCt0YHRgtC+0L3QuNGPJ30sCikKQUNUSVZFID0gQ0FORElEQVRFU1sw'
    'XQpyYW5rX2FwaSA9IE5vbmUKc3VwcG9ydF9hcGkgPSBOb25lCnRsc19hcGkgPSBOb25lClRMU19QUk9DRVNTID0gTm9uZQoj'
    'IEtlcHQgb25seSBmb3IgcmVtb3Zpbmcgcm91dGVzIGluc3RhbGxlZCBieSBwcmUtbWlncmF0aW9uIHZlcnNpb25zLgpMRUdB'
    'Q1lfRU5EUE9JTlRTID0gKCcxMDkuMTk0LjY3LjE1OScsICcxOTIuMTY4LjAuMTYzJykKSEVBTFRIID0gJzEwLjc3LjAuMScK'
    'UkVRSUQgPSAxNzcKVE9LRU5fUEFUVEVSTiA9IHInRVZOMS1bQS1aYS16MC05Xy1dezQzfScKU1RPUCA9IEZhbHNlCkROU19Q'
    'Uk9DRVNTID0gTm9uZQpwb2xpY3kgPSBOb25lClBJTk5FRF9DQSA9ICctLS0tLUJFR0lOIENFUlRJRklDQVRFLS0tLS1cbk1J'
    'SUVPRENDQXFDZ0F3SUJBZ0lVYmtKKzhTYXFBZ3dZMVJEQWpaUlRqY3FROWVNd0RRWUpLb1pJaHZjTkFRRUxcbkJRQXdJakVn'
    'TUI0R0ExVUVBd3dYUlhablpXNXBkVzBnY0hKcGRtRjBaU0JXVUU0Z1EwRXdIaGNOTWpZeE1EQTNcbk1Ua3hNelF4V2hjTk16'
    'WXhNREEwTVRreE16UXhXakFpTVNBd0hnWURWUVFEREJkRmRtZGxibWwxYlNCd2NtbDJcbllYUmxJRlpRVGlCRFFUQ0NBYUl3'
    'RFFZSktvWklodmNOQVFFQkJRQURnZ0dQQURDQ0FZb0NnZ0dCQU9aK252aUVcbjJPckY3UGR0a2svWElhRlZJdkpsdkMxMVZa'
    'ZjlybGpDQkl2QnlrYnNyQXJHcnlRSEdudXVYTE5hYVM4TnRMeFlcbk5lU0JESzZNZGdZSkFlanNQNHdJVHViM25NalNHMnVt'
    'SUlWVTZtRStHRG96R1BsTk1OSitiaGtLYVZoYVBqRkVcbnlZTFlyZFBlNVZBNHcrNXAwTlpPRDZDQkhEM3RFWFdCTlJJZVZT'
    'V2J0TUlUc09FUzFQZS9hQUw3djNvTklWa1ZcbjhuRHc5ajcrd0cyeTVkaGJwN0tVSkhickRCMDI0cjdjWXJRM2F4WUY2Z3lr'
    'am16dHBLWHNia3hRdjI3QnZoU0JcbmUwRWt0Si9qQ1M2UjlJSW1ZZ0lRckNyYVdabVZTY25HRi9BcTRUTncxSDRPekZDa1Ir'
    'N0pVbFluU1lVdk1SaTFcbkx6S2VrVUMrMi8wV0ZtaG5Db0R0ZGpjb1lieHBMcEtEZWxHaVMzUnNOQ3Z4bnNsTWFQejVoQ2NG'
    'NjRZN1Jpalhcbmo2RHVDWXBGWVdscjEzQjIwcUFuUm9VYXMrQWpYN1BYQ2tSNHhPaEgra1c4L0htRkhpSGtvaFdFMHdsbElT'
    'QlhcblZCbzdLQk9aZDhTVmV3eWJkMnJCNHNvWG91VHRqWHMvalRnZStIV3hRREdQUDF1bWZ6OGNGTFIvdVFJREFRQUJcbm8y'
    'WXdaREFkQmdOVkhRNEVGZ1FVb1FmVGlmNzd4V3QwNmhhWGgzaGE4OTBxa1Q4d0h3WURWUjBqQkJnd0ZvQVVcbm9RZlRpZjc3'
    'eFd0MDZoYVhoM2hhODkwcWtUOHdFZ1lEVlIwVEFRSC9CQWd3QmdFQi93SUJBREFPQmdOVkhROEJcbkFmOEVCQU1DQVFZd0RR'
    'WUpLb1pJaHZjTkFRRUxCUUFEZ2dHQkFJN0dLbm1mSmp1TDFRdnlSdGx3K0hyNkFZL1pcbk94ZER2RUNlZm9GTDdRNDFWWmEr'
    'TDdESTg3a01MWUh5Z1JIdXNoNjZvVXY4NzhUV010YXNuYnQvOHdZZzZqcndcbkF5Z3BnL0YzVkQyNHlUcm5KN09DZHlHaWI2'
    'TEd1dXN1VFA0clVHc2NjV2N6blFYWUZrelJWejFWZVlNWlVOK1BcbnRBVmlObDRFUlMxZmgrY0d6VDRPcVhRa0pEa1JlcUgv'
    'SENURThrVVFVVWdYYVNYcGhLakdhOHBSMkhWZUZ1a1hcbiswcHAxaVIrNmRpNGFDS2Fwa2FUaVZSM3I2MnRSQlV3YnhvRllS'
    'eXhOWHluVEs5RWhuTTI1V0Vwbi9xdTBsc0Rcbm9YckZWbWowQVFmQVVIUk4vMnJQTC8vdzZSUEVwSGdVY3J0N3p1U2dvWEpa'
    'aDBEVDMwVkVJSzlOTmJ1S1NGZDlcbklpV3ZyeGJWUVM2bVFndEVaTjRMYzJIbTFwdlkrV3JJK0gwM3U4MDQyK2NwTElzQ254'
    'UG05V3ZpN2RNWHhxb2Jcbm8yL2FMMnhERzVHLzhXVlIvVzVFQWZ2S2R4ZHJrM0g2MDJvY2NvdjcrSmcxdm94aTAwSWJkTUV4'
    'b014ZDVhZWhcbmZYUmlKaFRFRm91SXBtRVNDRjR2Vk1sV0ZyM21xbFEzR0tTUFZBPT1cbi0tLS0tRU5EIENFUlRJRklDQVRF'
    'LS0tLS1cbicKCgpGVUxMX0hPU1QgPSAnZXZuLWZ1bGwtaG9zdCcKRlVMTF9QRUVSID0gJ2V2bi1mdWxsLXBlZXInCkZVTExf'
    'TkVUID0gJzE3Mi4yOS4yNDcuMC8zMCcKRlVMTF9UQUJMRSA9ICc1MTgyOCcKQURNSU5fVEFCTEUgPSAnNTE4MjknCmRlZiBm'
    'dWxsX3N0YXRlKCk6CiAgICByZXR1cm4gUk9PVC8nZnVsbC1uZXR3b3JrLmpzb24nCgoKZGVmIGNoYXJvbl9iaW5hcnkoKToK'
    'ICAgIGNhbmRpZGF0ZXMgPSAoJy91c3Ivc2Jpbi9jaGFyb24tc3lzdGVtZCcsICcvdXNyL2Jpbi9jaGFyb24tc3lzdGVtZCcs'
    'CiAgICAgICAgICAgICAgICAgICcvdXNyL2xpYi9pcHNlYy9jaGFyb24tc3lzdGVtZCcsICcvdXNyL2xpYmV4ZWMvaXBzZWMv'
    'Y2hhcm9uLXN5c3RlbWQnLAogICAgICAgICAgICAgICAgICAnL3Vzci9saWIvc3Ryb25nc3dhbi9jaGFyb24tc3lzdGVtZCcs'
    'ICcvdXNyL2xpYmV4ZWMvc3Ryb25nc3dhbi9jaGFyb24tc3lzdGVtZCcpCiAgICByZXR1cm4gbmV4dCgocCBmb3IgcCBpbiBj'
    'YW5kaWRhdGVzIGlmIFBhdGgocCkuaXNfZmlsZSgpKSwgTm9uZSkKCgpFVkdUX1ZFUlNJT04gPSAnMC4zLjAnCkVWR1RfQVNT'
    'RVRTID0gewogJ3g4Nl82NCc6ICgnYW1kNjQnLCdmZGNjOTRkNjVlYTZjM2RhNzY4ZjY2NjYwMDIxNzgzZGFhNDVjMzY1NmNj'
    'OTQ2YmFmZDUxMTFhODZiYjI4NWE2JyksCiAnYWFyY2g2NCc6ICgnYXJtNjQnLCc0MzMzYzFhNzRiYWRhYjYzODdlOGE1YmJm'
    'MmYxZTJmNGY0MDlkYTIwMzdlOTRiMzJlODQ2NmI3MDA2ODhjMDJkJyksCiAncmlzY3Y2NCc6ICgncmlzY3Y2NCcsJ2ZjMGMx'
    'NGMwZmI0YmQwYWVjMjJkNzcxYmFkMjEzMWY3YTVkZjA1OWQ2ZjdmYjUzN2M0NjVmMWYyYWUyNWEyMWYnKSwKfQoKZGVmIGVu'
    'c3VyZV9ldmd0X2JpbmFyeSgpOgogICAgYXNzZXQ9RVZHVF9BU1NFVFMuZ2V0KHBsYXRmb3JtLm1hY2hpbmUoKSkKICAgIGlm'
    'IGFzc2V0IGlzIE5vbmU6cmFpc2UgUnVudGltZUVycm9yKCdldmd0X2FyY2hfdW5zdXBwb3J0ZWQnKQogICAgYXJjaCxkaWdl'
    'c3Q9YXNzZXQKICAgIHBhdGg9Uk9PVC8oJ2V2Z2VuaXVtLXR1bm5lbC0nK0VWR1RfVkVSU0lPTikKICAgIGlmIHBhdGguaXNf'
    'c3ltbGluaygpOnJhaXNlIFJ1bnRpbWVFcnJvcignZXZndF9iaW5hcnlfc3ltbGluaycpCiAgICBpZiBwYXRoLmlzX2ZpbGUo'
    'KSBhbmQgaGFzaGxpYi5zaGEyNTYocGF0aC5yZWFkX2J5dGVzKCkpLmhleGRpZ2VzdCgpPT1kaWdlc3Q6CiAgICAgICAgcGF0'
    'aC5jaG1vZCgwbzcwMCk7cmV0dXJuIHBhdGgKICAgIFJPT1QubWtkaXIobW9kZT0wbzcwMCxwYXJlbnRzPVRydWUsZXhpc3Rf'
    'b2s9VHJ1ZSkKICAgIHVybD0naHR0cHM6Ly9naXRodWIuY29tL3ZlbGlraWlldmdlbml1c3VsdGltYXRlL0V2Z2VuaXVtX05l'
    'dHdvcmtfTGludXgvcmVsZWFzZXMvZG93bmxvYWQvZXZnZW5pdW0tdHVubmVsLXYnK0VWR1RfVkVSU0lPTisnL2V2Z2VuaXVt'
    'LXR1bm5lbC1saW51eC0nK2FyY2gKICAgIHdpdGggdXJsbGliLnJlcXVlc3QudXJsb3Blbih1cmwsdGltZW91dD0zMCkgYXMg'
    'cmVzcG9uc2U6YmxvYj1yZXNwb25zZS5yZWFkKDE2KjEwMjQqMTAyNCsxKQogICAgaWYgbGVuKGJsb2IpPjE2KjEwMjQqMTAy'
    'NCBvciBoYXNobGliLnNoYTI1NihibG9iKS5oZXhkaWdlc3QoKSE9ZGlnZXN0OgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJv'
    'cignZXZndF9iaW5hcnlfY2hlY2tzdW1fZmFpbGVkJykKICAgIHRtcD1wYXRoLndpdGhfbmFtZShwYXRoLm5hbWUrJy5uZXcn'
    'KQogICAgZmQ9b3Mub3Blbih0bXAsb3MuT19XUk9OTFl8b3MuT19DUkVBVHxvcy5PX1RSVU5DfG9zLk9fTk9GT0xMT1csMG83'
    'MDApCiAgICB0cnk6CiAgICAgICAgd2l0aCBvcy5mZG9wZW4oZmQsJ3diJykgYXMgb3V0cHV0Om91dHB1dC53cml0ZShibG9i'
    'KTtvdXRwdXQuZmx1c2goKTtvcy5mc3luYyhvdXRwdXQuZmlsZW5vKCkpCiAgICAgICAgb3MuY2htb2QodG1wLDBvNzAwKTtv'
    'cy5yZXBsYWNlKHRtcCxwYXRoKQogICAgZmluYWxseTp0bXAudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKICAgIHJldHVybiBw'
    'YXRoCgoKZGVmIGVuc3VyZV9kZXBlbmRlbmNpZXMoKToKICAgIGlmIGNoYXJvbl9iaW5hcnkoKSBhbmQgYWxsKHNodXRpbC53'
    'aGljaChwKSBmb3IgcCBpbiAoJ3N3YW5jdGwnLCdpcCcsJ25mdCcsJ2N1cmwnLCdvcGVuc3NsJywnY29ubnRyYWNrJykpOgog'
    'ICAgICAgIGVuc3VyZV9ldmd0X2JpbmFyeSgpCiAgICAgICAgcmV0dXJuCiAgICBzdGFnZSgnZGVwZW5kZW5jaWVzJywgJ9Cj'
    '0YHRgtCw0L3QsNCy0LvQuNCy0LDRjiDQvdC10L7QsdGF0L7QtNC40LzRi9C1INGB0LjRgdGC0LXQvNC90YvQtSDQutC+0LzQ'
    'v9C+0L3QtdC90YLRiyBWUE4uJywgMywgYWN0aXZlPUZhbHNlKQogICAgaWYgc2h1dGlsLndoaWNoKCdwYWNtYW4nKToKICAg'
    'ICAgICBhcmdzID0gWydwYWNtYW4nLCctUycsJy0tbmVlZGVkJywnLS1ub2NvbmZpcm0nLCdzdHJvbmdzd2FuJywnaXByb3V0'
    'ZTInLCduZnRhYmxlcycsJ2N1cmwnLCdvcGVuc3NsJywnY2EtY2VydGlmaWNhdGVzJywnY29ubnRyYWNrLXRvb2xzJ10KICAg'
    'IGVsaWYgc2h1dGlsLndoaWNoKCdkbmYnKToKICAgICAgICBhcmdzID0gWydkbmYnLCdpbnN0YWxsJywnLXknLCctLXNldG9w'
    'dD1pbnN0YWxsX3dlYWtfZGVwcz1GYWxzZScsJ3N0cm9uZ3N3YW4nLCdpcHJvdXRlJywnbmZ0YWJsZXMnLCdjdXJsJywnb3Bl'
    'bnNzbCcsJ2NhLWNlcnRpZmljYXRlcycsJ2Nvbm50cmFjay10b29scyddCiAgICBlbGlmIHNodXRpbC53aGljaCgnYXB0LWdl'
    'dCcpOgogICAgICAgIGNvbW1hbmQoWydhcHQtZ2V0JywndXBkYXRlJ10sdGltZW91dD0zMDApCiAgICAgICAgYXJncyA9IFsn'
    'YXB0LWdldCcsJ2luc3RhbGwnLCcteScsJy0tbm8taW5zdGFsbC1yZWNvbW1lbmRzJywnY2hhcm9uLXN5c3RlbWQnLCdzdHJv'
    'bmdzd2FuLXN3YW5jdGwnLCdsaWJzdHJvbmdzd2FuLXN0YW5kYXJkLXBsdWdpbnMnLCdsaWJjaGFyb24tZXh0cmEtcGx1Z2lu'
    'cycsJ2lwcm91dGUyJywnbmZ0YWJsZXMnLCdjdXJsJywnb3BlbnNzbCcsJ2NhLWNlcnRpZmljYXRlcycsJ2Nvbm50cmFjaydd'
    'CiAgICBlbHNlOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0JDQstGC0L7QvNCw0YLQuNGH0LXRgdC60LDRjyDRg9GB'
    '0YLQsNC90L7QstC60LAg0LrQu9C40LXQvdGC0LAg0L/QvtC00LTQtdGA0LbQuNCy0LDQtdGCIEFyY2gsIEZlZG9yYSDQuCBE'
    'ZWJpYW4vVWJ1bnR1LicpCiAgICBjb21tYW5kKGFyZ3MsIHRpbWVvdXQ9MzAwKQogICAgaWYgbm90IGNoYXJvbl9iaW5hcnko'
    'KSBvciBub3QgYWxsKHNodXRpbC53aGljaChwKSBmb3IgcCBpbiAoJ3N3YW5jdGwnLCdjb25udHJhY2snKSk6CiAgICAgICAg'
    'cmFpc2UgUnVudGltZUVycm9yKCfQn9Cw0LrQtdGCIHN0cm9uZ1N3YW4g0L3QtSDQv9GA0LXQtNC+0YHRgtCw0LLQuNC7INC9'
    '0LXQvtCx0YXQvtC00LjQvNGL0LUg0L/RgNC+0LPRgNCw0LzQvNGLLicpCiAgICBlbnN1cmVfZXZndF9iaW5hcnkoKQoKCmRl'
    'ZiBjbGVhcl9kbnNfbWFwcGluZ3MocHJldmlvdXNfdnBuPUZhbHNlKToKICAgICIiIkZvcmdldCBvbmx5IHRoaXMgbWFuYWdl'
    'cidzIG9ic29sZXRlIEROUyBOQVQsIG5ldmVyIGZsdXNoIGFsbCBjb25uZWN0aW9ucy4KCiAgICBSZW1vdmluZyBhbiBuZnQg'
    'TkFUIGNoYWluIGRvZXMgbm90IHJlbW92ZSBleGlzdGluZyBjb25udHJhY2sgdHJhbnNsYXRpb25zLgogICAgQSBydW5uaW5n'
    'IHJlc29sdmVyIGNhbiByZXVzZSBpdHMgVURQIHNvY2tldCBpbmRlZmluaXRlbHkgYWZ0ZXIgYSBWUE4gc3dpdGNoLgogICAg'
    'IiIiCiAgICBmaWx0ZXJzID0gKFsnLS1yZXBseS1wb3J0LXNyYycsJzE4NTUzJ10gaWYgcHJldmlvdXNfdnBuIGVsc2UKICAg'
    'ICAgICAgICAgICAgWyctLXJlcGx5LXBvcnQtc3JjJywnNTMnLCctLWRzdC1uYXQnLCcxLjEuMS4xJ10pCiAgICBmb3IgcHJv'
    'dG9jb2wgaW4gKCd1ZHAnLCd0Y3AnKToKICAgICAgICByZXN1bHQgPSBjb21tYW5kKFsnY29ubnRyYWNrJywnLUQnLCctZics'
    'J2lwdjQnLCctcCcscHJvdG9jb2wsCiAgICAgICAgICAgICAgICAgICAgICAgICAgJy0tZHBvcnQnLCc1MycsKmZpbHRlcnNd'
    'LCBjaGVjaz1GYWxzZSwKICAgICAgICAgICAgICAgICAgICAgICAgIGVudj17Kipvcy5lbnZpcm9uLCdMQ19BTEwnOidDJ30p'
    'CiAgICAgICAgZW1wdHkgPSByZXN1bHQucmV0dXJuY29kZSA9PSAxIGFuZCAnMCBmbG93IGVudHJpZXMgaGF2ZSBiZWVuIGRl'
    'bGV0ZWQnIGluIHJlc3VsdC5zdGRlcnIKICAgICAgICBpZiByZXN1bHQucmV0dXJuY29kZSAhPSAwIGFuZCBub3QgZW1wdHk6'
    'CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZG5zX3RyYW5zaXRpb25fY2xlYW51cF9mYWlsZWQnKQoKCmRlZiBm'
    'dWxsX2d1YXJkX2FjdGl2ZSgpOgogICAgcmV0dXJuIGNvbW1hbmQoWyduZnQnLCdsaXN0JywndGFibGUnLCdpbmV0JyxGVUxM'
    'X0dVQVJEXSxjaGVjaz1GYWxzZSkucmV0dXJuY29kZSA9PSAwCgoKZGVmIGZ1bGxfZmlyZXdhbGwoKToKICAgIGlmIHBvbGlj'
    'eSBpcyBub3QgTm9uZToKICAgICAgICBzZXR0aW5ncz1wb2xpY3kuYXBpLmxvYWRfc2V0dGluZ3MoKQogICAgICAgIHJldHVy'
    'biBwb2xpY3kuZmlyZXdhbGwocG9saWN5LmxvYWQoKSxwb2xpY3kubG9jYWxfbmV0d29ya3MocGh5c2ljYWxfcm91dGUoKSks'
    'aW50KHNldHRpbmdzWyJ4cmF5X3VpZCJdKSkKICAgICMgTWluaW1hbCBndWFyZCB1c2VkIGJ5IGlzb2xhdGVkIHByb3RvY29s'
    'IHRlc3RzLgogICAgIyBLZWVwIGxvY2FsIHN0dWIgRE5TIG9uIGxvb3BiYWNrLiBETkFUIG9mIDEyNy84IG9udG8gYSB2ZXRo'
    'IGZhaWxzIExpbnV4J3MKICAgICMgbG9vcGJhY2sgcm91dGUgY2hlY2tzOyB1cHN0cmVhbSByZXNvbHZlciB0cmFmZmljIHN0'
    'aWxsIG9iZXlzIHRoZSBmdWxsIGd1YXJkLgogICAgcmV0dXJuIGYnJyd0YWJsZSBpbmV0IHtGVUxMX0dVQVJEfSB7ewogY2hh'
    'aW4gZG5zIHt7IHR5cGUgbmF0IGhvb2sgb3V0cHV0IHByaW9yaXR5IC0xMDE7IHBvbGljeSBhY2NlcHQ7CiAgaXAgZGFkZHIg'
    'MTI3LjAuMC4wLzggcmV0dXJuCiAgaXAgZGFkZHIge3sgMS4xLjEuMSwgOS45LjkuOSB9fSByZXR1cm4KICBtZXRhIG5mcHJv'
    'dG8gaXB2NCBtZXRhIGw0cHJvdG8ge3sgdGNwLCB1ZHAgfX0gdGggZHBvcnQgNTMgZG5hdCBpcCB0byAxLjEuMS4xCiB9fQog'
    'Y2hhaW4gc291cmNlIHt7IHR5cGUgbmF0IGhvb2sgcG9zdHJvdXRpbmcgcHJpb3JpdHkgc3JjbmF0OyBwb2xpY3kgYWNjZXB0'
    'OwogIG1ldGEgbmZwcm90byBpcHY0IG9pZm5hbWUgIntGVUxMX0hPU1R9IiBzbmF0IGlwIHRvIDE3Mi4yOS4yNDcuMQogfX0K'
    'IGNoYWluIG91dHB1dCB7eyB0eXBlIGZpbHRlciBob29rIG91dHB1dCBwcmlvcml0eSAtMzA7IHBvbGljeSBkcm9wOwogIG9p'
    'Zm5hbWUgImxvIiBhY2NlcHQKICBtZXRhIG5mcHJvdG8gaXB2NCBvaWZuYW1lICJ7RlVMTF9IT1NUfSIgYWNjZXB0CiAgaXAg'
    'ZGFkZHIgMjU1LjI1NS4yNTUuMjU1IHVkcCBzcG9ydCA2OCB1ZHAgZHBvcnQgNjcgYWNjZXB0CiB9fQogY2hhaW4gZm9yd2Fy'
    'ZCB7eyB0eXBlIGZpbHRlciBob29rIGZvcndhcmQgcHJpb3JpdHkgLTMwOyBwb2xpY3kgZHJvcDsKICBpaWZuYW1lICJ7SE9T'
    'VH0iIGlwIHNhZGRyIHtDTElFTlR9IGlwIGRhZGRyIHt7IHtTRVJWRVJ9IH19IHVkcCBkcG9ydCB7SUtFX1BPUlR9IGFjY2Vw'
    'dAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzguMTgwLjE2NC42NyB1ZHAgZHBvcnQg'
    'NDQzIGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzguMTgwLjE2NC42NyB0'
    'Y3AgZHBvcnQge3sgMjQ1NzEsIDI0NTc4IH19IGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0g'
    'aXAgZGFkZHIgMTk1LjIwOS4yMTEuMTYzIHRjcCBkcG9ydCAyNDU3OSBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0iIGlwIHNh'
    'ZGRyIHtDTElFTlR9IGlwIGRhZGRyIHt7IHtTRVJWRVJ9IH19IHRjcCBkcG9ydCA4NDQzIGFjY2VwdAogIG9pZm5hbWUgIntI'
    'T1NUfSIgaXAgZGFkZHIge0NMSUVOVH0gY3Qgc3RhdGUgZXN0YWJsaXNoZWQscmVsYXRlZCBhY2NlcHQKICBtZXRhIG5mcHJv'
    'dG8gaXB2NCBvaWZuYW1lICJ7RlVMTF9IT1NUfSIgYWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgaWlmbmFtZSAie0ZVTExf'
    'SE9TVH0iIGN0IHN0YXRlIGVzdGFibGlzaGVkLHJlbGF0ZWQgYWNjZXB0CiB9fQp9fScnJwoKCgpkZWYgcmVmcmVzaF9yZXRh'
    'aW5lZF9ndWFyZCgpOgogICAgIiIiTW92ZSBvbmx5IHRoZSBWUE4gdHJhbnNwb3J0IGV4Y2VwdGlvbiB3aGVuIGFuIGluZ3Jl'
    'c3MgZW5kcG9pbnQgY2hhbmdlcy4iIiIKICAgIGlmIG5vdCBmdWxsX2d1YXJkX2FjdGl2ZSgpOgogICAgICAgIHJldHVybgog'
    'ICAgcnVsZXMgPSBmdWxsX2ZpcmV3YWxsKCkKICAgIHJlcGxhY2VtZW50ID0gJ2RlbGV0ZSB0YWJsZSBpbmV0ICcrRlVMTF9H'
    'VUFSRCsnXG4nK3J1bGVzCiAgICBjb21tYW5kKFsnbmZ0JywnLWMnLCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQogICAg'
    'IyBQZXJzaXN0IHRoZSBjbG9zZWQgZ3VhcmQgYmVmb3JlIGNoYW5naW5nIHRoZSBhY3RpdmUgZXhjZXB0aW9uOyBhIGNyYXNo'
    'IHN0YXlzIGNsb3NlZC4KICAgIHdyaXRlKFJPT1QvJ2Z1bGwtZ3VhcmQubmZ0JyxydWxlcykKICAgIGNvbW1hbmQoWyduZnQn'
    'LCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQoKCmRlZiB2aXJ0dWFsX2lwKCk6CiAgICBkYXRhID0ganNvbi5sb2Fkcyhp'
    'bnNpZGUoWydpcCcsJy1qJywnLTQnLCdhZGRyJ10pLnN0ZG91dCkKICAgIGlwcyA9IFthWydsb2NhbCddIGZvciBsaW5rIGlu'
    'IGRhdGEgZm9yIGEgaW4gbGluay5nZXQoJ2FkZHJfaW5mbycsIFtdKQogICAgICAgICAgIGlmIGlwYWRkcmVzcy5pcF9hZGRy'
    'ZXNzKGFbJ2xvY2FsJ10pIGluIGlwYWRkcmVzcy5pcF9uZXR3b3JrKCcxMC43Ny4wLjAvMjQnKV0KICAgIGlmIGxlbihpcHMp'
    'ICE9IDE6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCd2aXJ0dWFsX2lwX21pc3NpbmcnKQogICAgcmV0dXJuIGlwc1sw'
    'XQoKCmRlZiBmdWxsX25hbWVzcGFjZShhZGRyZXNzKToKICAgIHZpcCA9IHZpcnR1YWxfaXAoKQogICAgaWYgbm90IFBhdGgo'
    'Jy9zeXMvY2xhc3MvbmV0LycrRlVMTF9IT1NUKS5leGlzdHMoKToKICAgICAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnYWRk'
    'JyxGVUxMX0hPU1QsJ3R5cGUnLCd2ZXRoJywncGVlcicsJ25hbWUnLEZVTExfUEVFUl0pCiAgICAgICAgY29tbWFuZChbJ2lw'
    'JywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCduZXRucycsTlNdKQogICAgY29tbWFuZChbJ2lwJywnYWRkcicsJ3JlcGxhY2Un'
    'LCcxNzIuMjkuMjQ3LjEvMzAnLCdkZXYnLEZVTExfSE9TVF0pCiAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnc2V0JyxGVUxM'
    'X0hPU1QsJ210dScsJzEyODAnLCd1cCddKQogICAgaW5zaWRlKFsnaXAnLCdhZGRyJywncmVwbGFjZScsJzE3Mi4yOS4yNDcu'
    'Mi8zMCcsJ2RldicsRlVMTF9QRUVSXSkKICAgIGluc2lkZShbJ2lwJywnbGluaycsJ3NldCcsRlVMTF9QRUVSLCdtdHUnLCcx'
    'MjgwJywndXAnXSkKICAgIGluc2lkZShbJ3N5c2N0bCcsJy1xdycsJ25ldC5pcHY0LmNvbmYuYWxsLmZvcndhcmRpbmc9MScs'
    'J25ldC5pcHY0LmNvbmYuYWxsLnJwX2ZpbHRlcj0wJ10pCiAgICAjIFN0cm9uZ1N3YW4ncyBjYXRjaC1hbGwgcm91dGUgbXVz'
    'dCBub3QgY2FwdHVyZSByZXBsaWVzIHRvIHRoZSBob3N0LWZhY2luZyBpbnRlcmZhY2UuCiAgICBpbnNpZGUoWydpcCcsJ3J1'
    'bGUnLCdkZWwnLCdwcmlvcml0eScsJzkwJywndG8nLEZVTExfTkVULCdsb29rdXAnLCdtYWluJ10sY2hlY2s9RmFsc2UpCiAg'
    'ICBpbnNpZGUoWydpcCcsJ3J1bGUnLCdhZGQnLCdwcmlvcml0eScsJzkwJywndG8nLEZVTExfTkVULCdsb29rdXAnLCdtYWlu'
    'J10pCiAgICBkZWxldGlvbnMgPSAnJwogICAgZm9yIGZhbWlseSx0YWJsZSBpbiBbKCdpbmV0JywnZXZuX2Z1bGxfZm9yd2Fy'
    'ZCcpLCgnbmV0ZGV2JywnZXZuX2Z1bGxfd2lyZScpXToKICAgICAgICBpZiBpbnNpZGUoWyduZnQnLCdsaXN0JywndGFibGUn'
    'LGZhbWlseSx0YWJsZV0sY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMDoKICAgICAgICAgICAgZGVsZXRpb25zICs9IGYn'
    'ZGVsZXRlIHRhYmxlIHtmYW1pbHl9IHt0YWJsZX1cbicKICAgIHJ1bGVzID0gZGVsZXRpb25zICsgZicnJ3RhYmxlIGluZXQg'
    'ZXZuX2Z1bGxfZm9yd2FyZCB7ewogY2hhaW4gZm9yd2FyZCB7eyB0eXBlIGZpbHRlciBob29rIGZvcndhcmQgcHJpb3JpdHkg'
    'LTU7IHBvbGljeSBkcm9wOwogIGlpZm5hbWUgIntGVUxMX1BFRVJ9IiBvaWZuYW1lICJ7UEVFUn0iIGlwIHNhZGRyIDE3Mi4y'
    'OS4yNDcuMSBhY2NlcHQKICBpaWZuYW1lIHt7ICJ7UEVFUn0iLCAibG8iIH19IG9pZm5hbWUgIntGVUxMX1BFRVJ9IiBpcCBk'
    'YWRkciAxNzIuMjkuMjQ3LjEgaXBzZWMgaW4gcmVxaWQge1JFUUlEfSBjdCBzdGF0ZSBlc3RhYmxpc2hlZCxyZWxhdGVkIGFj'
    'Y2VwdAogfX0KIGNoYWluIG5hdCB7eyB0eXBlIG5hdCBob29rIHBvc3Ryb3V0aW5nIHByaW9yaXR5IHNyY25hdDsgcG9saWN5'
    'IGFjY2VwdDsKICBpcCBzYWRkciAxNzIuMjkuMjQ3LjEgb2lmbmFtZSAie1BFRVJ9IiBzbmF0IGlwIHRvIHt2aXB9CiB9fQp9'
    'fQp0YWJsZSBuZXRkZXYgZXZuX2Z1bGxfd2lyZSB7ewogY2hhaW4gZWdyZXNzIHt7IHR5cGUgZmlsdGVyIGhvb2sgZWdyZXNz'
    'IGRldmljZSAie1BFRVJ9IiBwcmlvcml0eSAwOyBwb2xpY3kgZHJvcDsKICBldGhlciB0eXBlIGFycCBhY2NlcHQKICBpcCBk'
    'YWRkciB7YWRkcmVzc30gdWRwIGRwb3J0IHtBQ1RJVkVbJ3BvcnQnXX0gYWNjZXB0CiAgaXAgZGFkZHIgMzguMTgwLjE2NC42'
    'NyB0Y3AgZHBvcnQge3sgMjQ1NzEsIDI0NTc4IH19IGFjY2VwdAogIGlwIGRhZGRyIDE5NS4yMDkuMjExLjE2MyB0Y3AgZHBv'
    'cnQgMjQ1NzkgYWNjZXB0CiAgaXAgZGFkZHIge2FkZHJlc3N9IHRjcCBkcG9ydCA4NDQzIGFjY2VwdAogfX0KfX0nJycKICAg'
    'IGluc2lkZShbJ25mdCcsJy1jJywnLWYnLCctJ10sZGF0YT1ydWxlcykKICAgIGluc2lkZShbJ25mdCcsJy1mJywnLSddLGRh'
    'dGE9cnVsZXMpCiAgICAjIFJlcGxhY2UgdGhlIG9yaWdpbmFsIGxhYiBmb3J3YXJkIGRyb3A7IGhvc3QgaW5ncmVzcyByZW1h'
    'aW5zIGNvbnN0cmFpbmVkIGJ5IGZ1bGxfZm9yd2FyZC4KICAgIGluc2lkZShbJ25mdCcsJ2ZsdXNoJywnY2hhaW4nLCdpbmV0'
    'JyxOQU1FU1BBQ0VfR1VBUkQsJ2ZvcndhcmQnXSkKICAgIGluc2lkZShbJ25mdCcsJ2FkZCcsJ3J1bGUnLCdpbmV0JyxOQU1F'
    'U1BBQ0VfR1VBUkQsJ2ZvcndhcmQnLCdpaWZuYW1lJyxGVUxMX1BFRVIsJ21ldGEnLCduZnByb3RvJywnaXB2NCcsJ2FjY2Vw'
    'dCddKQogICAgaW5zaWRlKFsnbmZ0JywnYWRkJywncnVsZScsJ2luZXQnLE5BTUVTUEFDRV9HVUFSRCwnZm9yd2FyZCcsJ29p'
    'Zm5hbWUnLEZVTExfUEVFUiwnaXBzZWMnLCdpbicsJ3JlcWlkJyxzdHIoUkVRSUQpLCdjdCcsJ3N0YXRlJywnZXN0YWJsaXNo'
    'ZWQscmVsYXRlZCcsJ2FjY2VwdCddKQoKCl9FR1JFU1NfUFJPQkVTID0gKCdodHRwczovLzEuMS4xLjEvY2RuLWNnaS90cmFj'
    'ZScsICdodHRwczovL2FwaS5pcGlmeS5vcmcnKQpfZWdyZXNzX3ByZWZlcnJlZCA9IDAKCgpkZWYgcGFyc2VfZXhpdChib2R5'
    'LCB0cmFjZSk6CiAgICB2YWx1ZXMgPSBbbGluZVszOl0gZm9yIGxpbmUgaW4gYm9keS5zcGxpdGxpbmVzKCkgaWYgbGluZS5z'
    'dGFydHN3aXRoKCdpcD0nKV0gaWYgdHJhY2UgZWxzZSBbYm9keS5zdHJpcCgpXQogICAgaWYgbGVuKHZhbHVlcykgIT0gMToK'
    'ICAgICAgICByZXR1cm4gTm9uZQogICAgdHJ5OgogICAgICAgIHJldHVybiBzdHIoaXBhZGRyZXNzLklQdjRBZGRyZXNzKHZh'
    'bHVlc1swXSkpCiAgICBleGNlcHQgaXBhZGRyZXNzLkFkZHJlc3NWYWx1ZUVycm9yOgogICAgICAgIHJldHVybiBOb25lCgoK'
    'ZGVmIHByb2JlX2VncmVzcyhydW4sIG9yZGVyLCBwcm94eV9hcmdzPSgpKToKICAgICIiIlJldHVybiB0aGUgZmlyc3QgdmVy'
    'aWZpZWQgSVAsIGluY2x1ZGluZyBhIHdyb25nIGV4aXQsIGFuZCBpdHMgcHJvYmUgaW5kZXguIiIiCiAgICBmb3IgaW5kZXgg'
    'aW4gb3JkZXI6CiAgICAgICAgdXJsID0gX0VHUkVTU19QUk9CRVNbaW5kZXhdCiAgICAgICAgdHJ5OgogICAgICAgICAgICBy'
    'ZXN1bHQgPSBydW4oWydjdXJsJywnLTQnLCpwcm94eV9hcmdzLCctLWZhaWwnLCctLXNpbGVudCcsJy0tc2hvdy1lcnJvcics'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgJy0tY29ubmVjdC10aW1lb3V0JywnMycsJy0tbWF4LXRpbWUnLCc1JywnLS1t'
    'YXgtZmlsZXNpemUnLCczMjc2OCcsdXJsXSx0aW1lb3V0PTcsY2hlY2s9RmFsc2UpCiAgICAgICAgZXhjZXB0IChPU0Vycm9y'
    'LHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpOgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIGlmIHJlc3VsdC5yZXR1'
    'cm5jb2RlICE9IDA6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgb2JzZXJ2ZWQgPSBwYXJzZV9leGl0KHJlc3VsdC5z'
    'dGRvdXQsIGluZGV4ID09IDApCiAgICAgICAgaWYgb2JzZXJ2ZWQgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBv'
    'YnNlcnZlZCwgaW5kZXgKICAgIHJldHVybiBOb25lLCBOb25lCgoKZGVmIGVncmVzc19oZWFsdGgoKToKICAgIGdsb2JhbCBf'
    'ZWdyZXNzX3ByZWZlcnJlZAogICAgb2JzZXJ2ZWQsIGluZGV4ID0gcHJvYmVfZWdyZXNzKGluc2lkZSwgKF9lZ3Jlc3NfcHJl'
    'ZmVycmVkLCAxLV9lZ3Jlc3NfcHJlZmVycmVkKSwgKCctLW5vcHJveHknLCcqJykpCiAgICBpZiBvYnNlcnZlZCAhPSAnMzgu'
    'MTgwLjE2NC42Nyc6CiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBfZWdyZXNzX3ByZWZlcnJlZCA9IGluZGV4CiAgICByZXR1'
    'cm4gVHJ1ZQoKCmRlZiBzZWxlY3RlZF9ob3N0X2VncmVzcygpOgogICAgIyBDaGVjayB0aGUgaG9zdCBjbGFzc2lmaWVyIGFu'
    'ZCBWUE4gcm91dGUgd2l0aCBhIG51bWVyaWMgSFRUUFMgZW5kcG9pbnQgZmlyc3QuCiAgICAjIFNPQ0tTIHJlc29sdmVzIHRo'
    'ZSBmYWxsYmFjayBob3N0bmFtZSBpdHNlbGYsIGluZGVwZW5kZW50bHkgb2YgcmVzb2x2LmNvbmYuCiAgICBvYnNlcnZlZCwg'
    'XyA9IHByb2JlX2VncmVzcyhjb21tYW5kLCAoMCwgMSksCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAoJy0tbm9w'
    'cm94eScsJycsJy0tc29ja3M1LWhvc3RuYW1lJywnMTI3LjAuMC4xOjE4NTU0JykpCiAgICByZXR1cm4gb2JzZXJ2ZWQKCgpk'
    'ZWYgcGF0aF9oZWFsdGh5KGRhZW1vbik6CiAgICAjIFRoZSBwcml2YXRlIGRpYWdub3N0aWMgSFRUUCBjb2xsZWN0b3IgaXMg'
    'bm90IHBhcnQgb2YgdGhlIFZQTiBkYXRhIHBsYW5lLgogICAgIyBJdHMgb3V0YWdlL3Jlc3RhcnQgbXVzdCBub3QgZGlzY2Fy'
    'ZCBhIHdvcmtpbmcgcm91dGUncyB0aHJlZS1sb3NzIGJ1ZGdldC4KICAgIHJldHVybiAoZGFlbW9uLnBvbGwoKSBpcyBOb25l'
    'IGFuZCBpbnN0YWxsZWQoKQogICAgICAgICAgICBhbmQgKFRMU19QUk9DRVNTIGlzIE5vbmUgb3IgVExTX1BST0NFU1MucG9s'
    'bCgpIGlzIE5vbmUpIGFuZCBlZ3Jlc3NfaGVhbHRoKCkpCgoKZGVmIHJldGlyZV9wcmV2aW91c19jb25uZWN0aW9ucyhhZGRy'
    'ZXNzZXMpOgogICAgIyBUaGUgZmlyZXdhbGwgYWxyZWFkeSBibG9ja3Mgb2xkIG5vbi1leGVtcHQgZmxvd3MuIERvIG5vdCBr'
    'aWxsIGFsbCBzb2NrZXRzCiAgICAjIHNoYXJpbmcgYSBwaHlzaWNhbCBzb3VyY2UgYWRkcmVzczogdGhhdCBkZXN0cm95cyBT'
    'U0gsIExBTiBhbmQgYXBwIGV4Y2x1c2lvbnMuCiAgICAjIE9ubHkgdGhpcyBtYW5hZ2VyJ3MgRE5TIHRyYW5zbGF0aW9ucyBu'
    'ZWVkIGV4cGxpY2l0IHJldGlyZW1lbnQgKGhhbmRsZWQgYWJvdmUpLgogICAgcmV0dXJuCgoKZGVmIHN5c3RlbV9kbnNfaGVh'
    'bHRoKHJlc29sdl9jb25mPVBhdGgoJy9ldGMvcmVzb2x2LmNvbmYnKSk6CiAgICAjIGdldGFkZHJpbmZvL2N1cmwgbWF5IHVz'
    'ZSBuc3MtcmVzb2x2ZSBvdmVyIGEgVW5peCBzb2NrZXQgYW5kIG1pc3MgYSBicm9rZW4KICAgICMgVURQIHN0dWIgdXNlZCBi'
    'eSBvdGhlciBhcHBsaWNhdGlvbnMuIEV4ZXJjaXNlIHJlc29sdi5jb25mIGluZGVwZW5kZW50bHkuCiAgICB0cnk6CiAgICAg'
    'ICAgbGluZXMgPSByZXNvbHZfY29uZi5yZWFkX3RleHQoKS5zcGxpdGxpbmVzKCkKICAgIGV4Y2VwdCAoT1NFcnJvciwgVW5p'
    'Y29kZUVycm9yKToKICAgICAgICByZXR1cm4gRmFsc2UKICAgIHNlcnZlcnMgPSBbbGluZS5zcGxpdCgpWzFdIGZvciBsaW5l'
    'IGluIGxpbmVzCiAgICAgICAgICAgICAgIGlmIGxpbmUuc3BsaXQoKVs6MV0gPT0gWyduYW1lc2VydmVyJ10gYW5kIGxlbihs'
    'aW5lLnNwbGl0KCkpID49IDJdWzozXQogICAgZm9yIHNlcnZlciBpbiBzZXJ2ZXJzOgogICAgICAgIHRyeToKICAgICAgICAg'
    'ICAgZmFtaWx5ID0gc29ja2V0LkFGX0lORVQ2IGlmIGlwYWRkcmVzcy5pcF9hZGRyZXNzKHNlcnZlcikudmVyc2lvbiA9PSA2'
    'IGVsc2Ugc29ja2V0LkFGX0lORVQKICAgICAgICAgICAgdHJhbnNhY3Rpb24gPSBzZWNyZXRzLnRva2VuX2J5dGVzKDIpCiAg'
    'ICAgICAgICAgIHF1ZXJ5ID0gdHJhbnNhY3Rpb24rYidceDAxXHgwMFx4MDBceDAxXHgwMFx4MDBceDAwXHgwMFx4MDBceDAw'
    'JwogICAgICAgICAgICBxdWVyeSArPSBiJ1x4MDNhcGlceDA1aXBpZnlceDAzb3JnXHgwMFx4MDBceDAxXHgwMFx4MDEnCiAg'
    'ICAgICAgICAgIHdpdGggc29ja2V0LnNvY2tldChmYW1pbHksIHNvY2tldC5TT0NLX0RHUkFNKSBhcyByZXNvbHZlcjoKICAg'
    'ICAgICAgICAgICAgIHJlc29sdmVyLnNldHRpbWVvdXQoMikKICAgICAgICAgICAgICAgIHJlc29sdmVyLmNvbm5lY3QoKHNl'
    'cnZlciwgNTMpKQogICAgICAgICAgICAgICAgcmVzb2x2ZXIuc2VuZChxdWVyeSkKICAgICAgICAgICAgICAgIGFuc3dlciA9'
    'IHJlc29sdmVyLnJlY3YoNDA5NikKICAgICAgICAgICAgaWYgKGxlbihhbnN3ZXIpID49IDEyIGFuZCBhbnN3ZXJbOjJdID09'
    'IHRyYW5zYWN0aW9uIGFuZAogICAgICAgICAgICAgICAgICAgIGFuc3dlclsyXSAmIDB4ODAgYW5kIGFuc3dlclszXSAmIDE1'
    'ID09IDAgYW5kCiAgICAgICAgICAgICAgICAgICAgaW50LmZyb21fYnl0ZXMoYW5zd2VyWzY6OF0sICdiaWcnKSA+IDApOgog'
    'ICAgICAgICAgICAgICAgcmV0dXJuIFRydWUKICAgICAgICBleGNlcHQgKE9TRXJyb3IsIFZhbHVlRXJyb3IpOgogICAgICAg'
    'ICAgICBjb250aW51ZQogICAgcmV0dXJuIEZhbHNlCgoKZGVmIHN0YXJ0X25hbWVzcGFjZV9kbnMoKToKICAgICIiIkEgcHJp'
    'dmF0ZSBETlMgZW5kcG9pbnQgcmVhY2hhYmxlIG9ubHkgb3ZlciB0aGUgaG9zdC9uYW1lc3BhY2UgdmV0aC4iIiIKICAgIGds'
    'b2JhbCBETlNfUFJPQ0VTUwogICAgaWYgRE5TX1BST0NFU1MgaXMgbm90IE5vbmUgYW5kIEROU19QUk9DRVNTLnBvbGwoKSBp'
    'cyBOb25lOnJldHVybgogICAgY2ZnID0geydsb2cnOnsnbG9nbGV2ZWwnOid3YXJuaW5nJywnYWNjZXNzJzonbm9uZSd9LAog'
    'ICAgICAnaW5ib3VuZHMnOlt7J3RhZyc6J2Rucy1pbicsJ2xpc3Rlbic6JzE3Mi4yOS4yNDcuMicsJ3BvcnQnOjUzLCdwcm90'
    'b2NvbCc6J2Rva29kZW1vLWRvb3InLAogICAgICAgICAgICAgICAgICAgJ3NldHRpbmdzJzp7J2FkZHJlc3MnOicxLjEuMS4x'
    'JywncG9ydCc6NTMsJ25ldHdvcmsnOid0Y3AsdWRwJ319XSwKICAgICAgJ2Rucyc6eydzZXJ2ZXJzJzpbJzEuMS4xLjEnLCd0'
    'Y3A6Ly85LjkuOS45JywnaHR0cHM6Ly8xLjAuMC4xL2Rucy1xdWVyeSddLAogICAgICAgICAgICAgJ3F1ZXJ5U3RyYXRlZ3kn'
    'OidVc2VJUHY0JywndGFnJzonZG5zLWVuZ2luZScsJ2VuYWJsZVBhcmFsbGVsUXVlcnknOlRydWV9LAogICAgICAnb3V0Ym91'
    'bmRzJzpbeyd0YWcnOid3aXJlJywncHJvdG9jb2wnOidmcmVlZG9tJ30sCiAgICAgICAgICAgICAgICAgICB7J3RhZyc6J2Ru'
    'cycsJ3Byb3RvY29sJzonZG5zJywnc2V0dGluZ3MnOnsncnVsZXMnOlt7J3FUeXBlJzonMSwyOCcsJ2FjdGlvbic6J2hpamFj'
    'ayd9LHsnYWN0aW9uJzonZGlyZWN0J31dfX1dLAogICAgICAncm91dGluZyc6eydydWxlcyc6W3sndHlwZSc6J2ZpZWxkJywn'
    'aW5ib3VuZFRhZyc6WydkbnMtaW4nXSwnb3V0Ym91bmRUYWcnOidkbnMnfSwKICAgICAgICAgICAgICAgICAgICAgICAgICB7'
    'J3R5cGUnOidmaWVsZCcsJ2luYm91bmRUYWcnOlsnZG5zLWVuZ2luZSddLCdvdXRib3VuZFRhZyc6J3dpcmUnfV19fQogICAg'
    'cGF0aD1ST09ULyduYW1lc3BhY2UtZG5zLmpzb24nO3dyaXRlKHBhdGgsanNvbi5kdW1wcyhjZmcpKQogICAgYmluYXJ5PScv'
    'b3B0L3Zwbi1tYW5hZ2VyL2Jpbi94cmF5JwogICAgaW5zaWRlKFtiaW5hcnksJ3J1bicsJy10ZXN0JywnLWNvbmZpZycscGF0'
    'aF0pCiAgICBETlNfUFJPQ0VTUz1zdWJwcm9jZXNzLlBvcGVuKFsnaXAnLCduZXRucycsJ2V4ZWMnLE5TLGJpbmFyeSwncnVu'
    'JywnLWNvbmZpZycsc3RyKHBhdGgpXSwKICAgICAgICBzdGRpbj1zdWJwcm9jZXNzLkRFVk5VTEwsc3Rkb3V0PXN1YnByb2Nl'
    'c3MuREVWTlVMTCxzdGRlcnI9c3VicHJvY2Vzcy5ERVZOVUxMKQogICAgZm9yIF8gaW4gcmFuZ2UoMzApOgogICAgICAgIGlm'
    'IEROU19QUk9DRVNTLnBvbGwoKSBpcyBub3QgTm9uZTpyYWlzZSBSdW50aW1lRXJyb3IoJ3ByaXZhdGVfZG5zX3N0b3BwZWQn'
    'KQogICAgICAgIGlmICcxNzIuMjkuMjQ3LjI6NTMnIGluIGluc2lkZShbJ3NzJywnLWxudSddLGNoZWNrPUZhbHNlKS5zdGRv'
    'dXQ6CiAgICAgICAgICAgIHdyaXRlKFBhdGgoJy9ldGMvbmV0bnMnKS9OUy8ncmVzb2x2LmNvbmYnLCduYW1lc2VydmVyIDE3'
    'Mi4yOS4yNDcuMlxub3B0aW9ucyB0aW1lb3V0OjMgYXR0ZW1wdHM6MlxuJykKICAgICAgICAgICAgcmV0dXJuCiAgICAgICAg'
    'dGltZS5zbGVlcCguMSkKICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigncHJpdmF0ZV9kbnNfbm90X3JlYWR5JykKCgpkZWYgdXNl'
    'X3Jlc29sdmVyX2ZpbGUocGF0aD1QYXRoKCcvZXRjL3Jlc29sdi5jb25mJykpOgogICAgZGF0YT1qc29uLmxvYWRzKGZ1bGxf'
    'c3RhdGUoKS5yZWFkX3RleHQoKSkKICAgIHRhcmdldD1ST09ULydyZXNvbHYtdnBuLmNvbmYnCiAgICBpZiAncmVzb2x2ZXJf'
    'b3JpZ2luYWwnIG5vdCBpbiBkYXRhOgogICAgICAgIGRhdGFbJ3Jlc29sdmVyX29yaWdpbmFsJ109eydsaW5rJzpvcy5yZWFk'
    'bGluayhwYXRoKSBpZiBwYXRoLmlzX3N5bWxpbmsoKSBlbHNlIE5vbmUsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgJ3RleHQnOnBhdGgucmVhZF90ZXh0KCkgaWYgcGF0aC5leGlzdHMoKSBlbHNlICcnLAogICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICdleGlzdGVkJzpwYXRoLmV4aXN0cygpIG9yIHBhdGguaXNfc3ltbGluaygpfQogICAgZGF0'
    'YVsnZG5zX2ZhbGxiYWNrJ109VHJ1ZQogICAgd3JpdGUoZnVsbF9zdGF0ZSgpLGpzb24uZHVtcHMoZGF0YSkpCiAgICB3cml0'
    'ZSh0YXJnZXQsJ25hbWVzZXJ2ZXIgMTcyLjI5LjI0Ny4yXG5vcHRpb25zIHRpbWVvdXQ6MyBhdHRlbXB0czoyXG4nKQogICAg'
    'dGFyZ2V0LmNobW9kKDBvNjQ0KQogICAgIyBUaGUgcGFyZW50IG11c3QgYmUgdHJhdmVyc2FibGUgYnkgYXBwbGljYXRpb25z'
    'LiBTZWNyZXRzIHJlbWFpbiByb290LW9ubHkuCiAgICAjIFB1dCBvbmx5IHRoaXMgcHVibGljIHJlc29sdmVyIGZpbGUgb3V0'
    'c2lkZSB0aGUgY3JlZGVudGlhbCBkaXJlY3RvcnkuCiAgICBwdWJsaWM9UGF0aCgnL3J1bi9ldmdlbml1bS1yZXNvbHYuY29u'
    'ZicpCiAgICBwdWJsaWMucGFyZW50Lm1rZGlyKHBhcmVudHM9VHJ1ZSxleGlzdF9vaz1UcnVlKQogICAgd3JpdGUocHVibGlj'
    'LHRhcmdldC5yZWFkX3RleHQoKSxtb2RlPTBvNjQ0KQogICAgdGVtcG9yYXJ5PXBhdGgud2l0aF9uYW1lKCcuZXZnZW5pdW0t'
    'cmVzb2x2Lm5ldycpCiAgICB0ZW1wb3JhcnkudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSk7dGVtcG9yYXJ5LnN5bWxpbmtfdG8o'
    'cHVibGljKQogICAgb3MucmVwbGFjZSh0ZW1wb3JhcnkscGF0aCkKCgpkZWYgcmVzdG9yZV9yZXNvbHZlcl9maWxlKGRhdGEs'
    'cGF0aD1QYXRoKCcvZXRjL3Jlc29sdi5jb25mJykpOgogICAgc2F2ZWQ9ZGF0YS5nZXQoJ3Jlc29sdmVyX29yaWdpbmFsJykK'
    'ICAgIGlmIHNhdmVkIGFuZCBwYXRoLmlzX3N5bWxpbmsoKSBhbmQgb3MucmVhZGxpbmsocGF0aCk9PScvcnVuL2V2Z2VuaXVt'
    'LXJlc29sdi5jb25mJzoKICAgICAgICB0ZW1wb3Jhcnk9cGF0aC53aXRoX25hbWUoJy5ldmdlbml1bS1yZXNvbHYucmVzdG9y'
    'ZScpCiAgICAgICAgdGVtcG9yYXJ5LnVubGluayhtaXNzaW5nX29rPVRydWUpCiAgICAgICAgaWYgc2F2ZWRbJ2xpbmsnXSBp'
    'cyBub3QgTm9uZTp0ZW1wb3Jhcnkuc3ltbGlua190byhzYXZlZFsnbGluayddKQogICAgICAgIGVsc2U6dGVtcG9yYXJ5Lndy'
    'aXRlX3RleHQoc2F2ZWRbJ3RleHQnXSk7dGVtcG9yYXJ5LmNobW9kKDBvNjQ0KQogICAgICAgIGlmIHNhdmVkLmdldCgnZXhp'
    'c3RlZCcsVHJ1ZSk6b3MucmVwbGFjZSh0ZW1wb3JhcnkscGF0aCkKICAgICAgICBlbHNlOnBhdGgudW5saW5rKCk7dGVtcG9y'
    'YXJ5LnVubGluaygpCiAgICBlbGlmIG5vdCBzYXZlZCBhbmQgJ2Ruc19iYWNrdXAnIGluIGRhdGE6CiAgICAgICAgcGF0aC53'
    'cml0ZV90ZXh0KGRhdGFbJ2Ruc19iYWNrdXAnXSkKCgpkZWYgcmVjb3Zlcl9zeXN0ZW1fZG5zKCk6CiAgICBmb3IgXyBpbiBy'
    'YW5nZSgyKToKICAgICAgICBpZiBzeXN0ZW1fZG5zX2hlYWx0aCgpOnJldHVybiBUcnVlCiAgICAgICAgaWYgU1RPUDpyZXR1'
    'cm4gRmFsc2UKICAgICAgICB0aW1lLnNsZWVwKC4zKQogICAgaWYgbm90IGZ1bGxfc3RhdGUoKS5leGlzdHMoKTpyZXR1cm4g'
    'RmFsc2UKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKTpyZXR1'
    'cm4gRmFsc2UKICAgICMgU3dpdGNoIG9ubHkgdGhlIHJlc29sdmVyIGZpbGUgd2Ugb3duOyBuZXZlciBzdG9wIGFub3RoZXIg'
    'VlBOIG9yIHJlc29sdmVyLgogICAgc3RhZ2UoJ3JlcGFpcmluZycsJ9Cf0LXRgNC10LrQu9GO0YfQsNGOINC90LXQuNGB0L/R'
    'gNCw0LLQvdGL0Lkg0YHQuNGB0YLQtdC80L3Ri9C5IEROUyDQvdCwINC30LDRidC40YnRkdC90L3Ri9C5INGA0LXQt9C10YDQ'
    'si4nLDkwLGFjdGl2ZT1GYWxzZSxlcnJvcl9jb2RlPSdzeXN0ZW1fZG5zX2ZhaWxlZCcpCiAgICB1c2VfcmVzb2x2ZXJfZmls'
    'ZSgpCiAgICByZXR1cm4gc3lzdGVtX2Ruc19oZWFsdGgoKQoKCmRlZiBjaGVja19zeXN0ZW1fZG5zKCk6CiAgICBpZiBwb2xp'
    'Y3kgaXMgbm90IE5vbmUgYW5kIHBvbGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSk6CiAgICAgICAgaWYgbm90IHN5c3Rl'
    'bV9kbnNfaGVhbHRoKCk6CiAgICAgICAgICAgIHJldHVybiAn0KHQuNGB0YLQtdC80L3Ri9C5IEROUyDQvdC10LTQvtGB0YLR'
    'g9C/0LXQvS4g0J/RgNC40LvQvtC20LXQvdC40Y8g0LzQvtCz0YPRgiDQvdC1INC+0YLQutGA0YvQstCw0YLRjCDRgdCw0LnR'
    'gtGLINC/0L4g0LjQvNC10L3QuC4nCiAgICBlbGlmIG5vdCByZWNvdmVyX3N5c3RlbV9kbnMoKToKICAgICAgICByYWlzZSBS'
    'dW50aW1lRXJyb3IoJ3N5c3RlbV9kbnNfZmFpbGVkJykKICAgIHJldHVybiAnJwoKCmRlZiBjb25uZWN0ZWRfbWVzc2FnZShs'
    'YWJlbCwgZG5zX3dhcm5pbmcpOgogICAgbWVzc2FnZSA9ICfQn9C+0LTQutC70Y7Rh9C10L3QvjogJytsYWJlbCsnLicKICAg'
    'IHJldHVybiBtZXNzYWdlKycgJytkbnNfd2FybmluZyBpZiBkbnNfd2FybmluZyBlbHNlIG1lc3NhZ2UKCgpUVU5ORUxfU0VS'
    'VklDRSA9ICcnJ1tVbml0XQpEZXNjcmlwdGlvbj1Fdmdlbml1bSBmdWxsLWRldmljZSBFc3RvbmlhIFZQTgpBZnRlcj1uZXR3'
    'b3JrLnRhcmdldApTdGFydExpbWl0SW50ZXJ2YWxTZWM9MTgwClN0YXJ0TGltaXRCdXJzdD0zCltTZXJ2aWNlXQpUeXBlPXNp'
    'bXBsZQpFeGVjU3RhcnQ9L3Vzci9sb2NhbC9zYmluL3ZwbmN0bCB7cHJlZml4fS10dW5uZWwKRXhlY1N0b3BQb3N0PS91c3Iv'
    'bG9jYWwvc2Jpbi92cG5jdGwge3ByZWZpeH0tdHVubmVsLWNsZWFudXAKVGltZW91dFN0b3BTZWM9MjAKS2lsbE1vZGU9bWl4'
    'ZWQKVU1hc2s9MDA3NwpNZW1vcnlNYXg9MjU2TQpSZXN0YXJ0PW9uLWZhaWx1cmUKUmVzdGFydFNlYz0zCicnJwoKUkVDT1ZF'
    'UllfU0VSVklDRSA9ICcnJ1tVbml0XQpEZXNjcmlwdGlvbj1SZWNvdmVyIGludGVycnVwdGVkIEV2Z2VuaXVtIFZQTiB0dW5u'
    'ZWwgcmVzb3VyY2VzCkRlZmF1bHREZXBlbmRlbmNpZXM9bm8KQWZ0ZXI9bG9jYWwtZnMudGFyZ2V0CkJlZm9yZT1uZXR3b3Jr'
    'LXByZS50YXJnZXQgdnBuLXhyYXkuc2VydmljZQpbU2VydmljZV0KVHlwZT1vbmVzaG90CkV4ZWNTdGFydD0vdXNyL2xvY2Fs'
    'L3NiaW4vdnBuY3RsIHtwcmVmaXh9LXR1bm5lbC1jbGVhbnVwCltJbnN0YWxsXQpXYW50ZWRCeT1tdWx0aS11c2VyLnRhcmdl'
    'dAonJycKCkdVQVJEX1NFUlZJQ0UgPSAnJydbVW5pdF0KRGVzY3JpcHRpb249RXZnZW5pdW0gZnVsbC1kZXZpY2Uga2lsbCBz'
    'd2l0Y2gKRGVmYXVsdERlcGVuZGVuY2llcz1ubwpBZnRlcj1sb2NhbC1mcy50YXJnZXQKQmVmb3JlPW5ldHdvcmstcHJlLnRh'
    'cmdldApbU2VydmljZV0KVHlwZT1vbmVzaG90ClJlbWFpbkFmdGVyRXhpdD15ZXMKRXhlY1N0YXJ0PXtuZnR9IC1mIHtyb290'
    'fS9mdWxsLWd1YXJkLm5mdApbSW5zdGFsbF0KV2FudGVkQnk9bXVsdGktdXNlci50YXJnZXQKJycnCgoKVU5JVF9URU1QTEFU'
    'RVMgPSB7J3VuaXQnOiBUVU5ORUxfU0VSVklDRSwgJ3JlY292ZXJ5JzogUkVDT1ZFUllfU0VSVklDRSwgJ2d1YXJkJzogR1VB'
    'UkRfU0VSVklDRX0KCgpCT09UX1RBUkdFVCA9ICdbSW5zdGFsbF1cbldhbnRlZEJ5PW11bHRpLXVzZXIudGFyZ2V0XG4nCgoK'
    'ZGVmIHVuaXRfdGV4dChsYXlvdXQsIHJvbGUsIG5mdD0nL3Vzci9iaW4vbmZ0JywgKiwgcGFuaWM9RmFsc2UpOgogICAgdGVt'
    'cGxhdGUgPSBVTklUX1RFTVBMQVRFU1tyb2xlXQogICAgaWYgbGF5b3V0ID09IExFR0FDWSBhbmQgcm9sZSA9PSAncmVjb3Zl'
    'cnknOgogICAgICAgIHRlbXBsYXRlID0gdGVtcGxhdGUucmVwbGFjZSgnaW50ZXJydXB0ZWQgRXZnZW5pdW0gVlBOIHR1bm5l'
    'bCcsICdvbmx5IGludGVycnVwdGVkIEV2Z2VuaXVtIHR1bm5lbCB0ZXN0JykKICAgIGlmIHBhbmljIGFuZCByb2xlID09ICd1'
    'bml0JzoKICAgICAgICB0ZW1wbGF0ZSA9ICh0ZW1wbGF0ZS5yZXBsYWNlKCdTdGFydExpbWl0SW50ZXJ2YWxTZWM9MTgwJywg'
    'J1N0YXJ0TGltaXRJbnRlcnZhbFNlYz0wJykKICAgICAgICAgICAgICAgICAgICAucmVwbGFjZSgnUmVzdGFydD1vbi1mYWls'
    'dXJlJywgJ1Jlc3RhcnQ9YWx3YXlzJykKICAgICAgICAgICAgICAgICAgICAucmVwbGFjZSgnUmVzdGFydFNlYz0zJywgJ1Jl'
    'c3RhcnRTZWM9NScpICsgQk9PVF9UQVJHRVQpCiAgICByZXR1cm4gdGVtcGxhdGUuZm9ybWF0KHByZWZpeD1sYXlvdXQuY29t'
    'bWFuZF9wcmVmaXgsIHJvb3Q9bGF5b3V0LnJvb3QsIG5mdD1uZnQpCgoKZGVmIGtub3duX3VuaXQobGF5b3V0LCByb2xlLCBk'
    'YXRhKToKICAgIGlmIHJvbGUgPT0gJ3VuaXQnOgogICAgICAgIHJldHVybiBkYXRhIGluICgKICAgICAgICAgICAgdW5pdF90'
    'ZXh0KGxheW91dCwgcm9sZSkuZW5jb2RlKCksCiAgICAgICAgICAgIHVuaXRfdGV4dChsYXlvdXQsIHJvbGUsIHBhbmljPVRy'
    'dWUpLmVuY29kZSgpLAogICAgICAgICAgICAodW5pdF90ZXh0KGxheW91dCwgcm9sZSkgKyBCT09UX1RBUkdFVCkuZW5jb2Rl'
    'KCksICAjIDAuNi4xCiAgICAgICAgKQogICAgYmluYXJpZXMgPSAoJy91c3IvYmluL25mdCcsICcvdXNyL3NiaW4vbmZ0Jywg'
    'Jy9zYmluL25mdCcsIHNodXRpbC53aGljaCgnbmZ0JykpCiAgICByZXR1cm4gYW55KGRhdGEgPT0gdW5pdF90ZXh0KGxheW91'
    'dCwgcm9sZSwgbmZ0KS5lbmNvZGUoKSBmb3IgbmZ0IGluIGJpbmFyaWVzIGlmIG5mdCkKCgpkZWYgaGFzX2xheW91dChsYXlv'
    'dXQpOgogICAgcGF0aHMgPSAobGF5b3V0LnJvb3QsIGxheW91dC5zdGF0ZSwgbGF5b3V0LnJ1bnRpbWUsICooVU5JVF9ESVIg'
    'LyBnZXRhdHRyKGxheW91dCwgcm9sZSkgZm9yIHJvbGUgaW4gVU5JVF9URU1QTEFURVMpKQogICAgcmV0dXJuIGFueShvcy5w'
    'YXRoLmxleGlzdHMocGF0aCkgZm9yIHBhdGggaW4gcGF0aHMpCgoKZGVmIHRyYW5zaXRpb25fbGF5b3V0cygpOgogICAgdHJ5'
    'OgogICAgICAgIGRpcmVjdGlvbiA9IExBWU9VVF9UUkFOU0FDVElPTi5yZWFkX3RleHQoKS5zdHJpcCgpCiAgICBleGNlcHQg'
    'RmlsZU5vdEZvdW5kRXJyb3I6CiAgICAgICAgcmV0dXJuIE5vbmUKICAgIGlmIGRpcmVjdGlvbiA9PSAndXBncmFkZSc6CiAg'
    'ICAgICAgcmV0dXJuIExFR0FDWSwgQ1VSUkVOVAogICAgaWYgZGlyZWN0aW9uID09ICdyb2xsYmFjayc6CiAgICAgICAgcmV0'
    'dXJuIENVUlJFTlQsIExFR0FDWQogICAgcmFpc2UgUnVudGltZUVycm9yKCfQndC10LrQvtGA0YDQtdC60YLQvdCw0Y8g0LfQ'
    'sNC/0LjRgdGMINC+INC/0LXRgNC10L3QvtGB0LUg0YTQsNC50LvQvtCyIFZQTi4nKQoKCmRlZiBzZWxlY3RfaW5zdGFsbGVk'
    'X2xheW91dCgpOgogICAgIyBBbHNvIHdvcmtzIGJldHdlZW4gdGhlIG9sZCB1cGRhdGVyIHN3YXBwaW5nICJjdXJyZW50IiBh'
    'bmQgc3RhcnRpbmcgb3VyIGZpbmFsaXplci4KICAgIHBlbmRpbmcgPSB0cmFuc2l0aW9uX2xheW91dHMoKQogICAgaWYgcGVu'
    'ZGluZzoKICAgICAgICBzb3VyY2UsIHRhcmdldCA9IHBlbmRpbmcKICAgICAgICB1c2VfbGF5b3V0KHRhcmdldCBpZiB0YXJn'
    'ZXQucm9vdC5pc19kaXIoKSBhbmQgbm90IHNvdXJjZS5yb290LmV4aXN0cygpIGVsc2Ugc291cmNlKQogICAgZWxzZToKICAg'
    'ICAgICBpZiBub3QgTEVHQUNZLnJvb3QuZXhpc3RzKCkgYW5kIENVUlJFTlQucm9vdC5pc19kaXIoKToKICAgICAgICAgICAg'
    'dXNlX2xheW91dChDVVJSRU5UKQogICAgICAgIGVsc2U6CiAgICAgICAgICAgIHVzZV9sYXlvdXQoTEVHQUNZIGlmIGhhc19s'
    'YXlvdXQoTEVHQUNZKSBlbHNlIENVUlJFTlQpCgoKZGVmIHVuaXRfbGlua3MobmFtZSk6CiAgICBmb3Iga2luZCBpbiAoJ3dh'
    'bnRzJywgJ3JlcXVpcmVzJywgJ3VwaG9sZHMnKToKICAgICAgICB5aWVsZCBmcm9tIFVOSVRfRElSLmdsb2IoJyouJyArIGtp'
    'bmQgKyAnLycgKyBuYW1lKQoKCmRlZiBsYXlvdXRfaW5fdXNlKGxheW91dCwgKiwgY2hlY2tfZGVzdGluYXRpb249RmFsc2Up'
    'OgogICAgIiIiS2VlcCBsaXZlIHdvcmtlcnMgYW5kIHJldGFpbmVkIGZhaWwtY2xvc2VkIGNvbmZpZ3VyYXRpb25zIHdpdGgg'
    'dGhlaXIgb3JpZ2luYWwgbmFtZXMuIiIiCiAgICBpZiAoKGxheW91dC5yb290IC8gJ25ldHdvcmsuanNvbicpLmV4aXN0cygp'
    'IG9yIChsYXlvdXQucm9vdCAvICdmdWxsLW5ldHdvcmsuanNvbicpLmV4aXN0cygpCiAgICAgICAgICAgIG9yIChQYXRoKCcv'
    'cnVuL25ldG5zJykgLyBsYXlvdXQubmFtZXNwYWNlKS5leGlzdHMoKQogICAgICAgICAgICBvciAoUGF0aCgnL2V0Yy9uZXRu'
    'cycpIC8gbGF5b3V0Lm5hbWVzcGFjZSkuZXhpc3RzKCkKICAgICAgICAgICAgb3IgKFBhdGgoJy9zeXMvY2xhc3MvbmV0Jykg'
    'LyBsYXlvdXQuaG9zdCkuZXhpc3RzKCkKICAgICAgICAgICAgb3IgYW55KHVuaXRfbGlua3MobGF5b3V0Lmd1YXJkKSkgb3Ig'
    'YW55KHVuaXRfbGlua3MobGF5b3V0LnVuaXQpKSk6CiAgICAgICAgcmV0dXJuIFRydWUKICAgIGlmIG5vdCBoYXNfbGF5b3V0'
    'KGxheW91dCkgYW5kIG5vdCBjaGVja19kZXN0aW5hdGlvbjoKICAgICAgICByZXR1cm4gRmFsc2UKICAgIGZvciBuYW1lIGlu'
    'IChsYXlvdXQudW5pdCwgbGF5b3V0Lmd1YXJkLCBsYXlvdXQucmVjb3ZlcnkpOgogICAgICAgIHJlc3VsdCA9IGNvbW1hbmQo'
    'WydzeXN0ZW1jdGwnLCAnc2hvdycsICctcCcsICdBY3RpdmVTdGF0ZScsICctLXZhbHVlJywgbmFtZV0sIGNoZWNrPUZhbHNl'
    'KQogICAgICAgIHN0YXRlID0gcmVzdWx0LnN0ZG91dC5zdHJpcCgpCiAgICAgICAgaWYgbm90IHN0YXRlOgogICAgICAgICAg'
    'ICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQtNCw0LvQvtGB0Ywg0L7Qv9GA0LXQtNC10LvQuNGC0Ywg0YHQvtGB0YLQ'
    'vtGP0L3QuNC1INGB0LvRg9C20LEgVlBOINC00LvRjyDQvtCx0L3QvtCy0LvQtdC90LjRjy4g0J/QvtCy0YLQvtGA0LjRgtC1'
    'IHZwbiB1cGRhdGUuJykKICAgICAgICBpZiBzdGF0ZSBub3QgaW4gKCdpbmFjdGl2ZScsICdmYWlsZWQnKToKICAgICAgICAg'
    'ICAgcmV0dXJuIFRydWUKICAgIGlmIG5vdCBzaHV0aWwud2hpY2goJ25mdCcpOgogICAgICAgIHJldHVybiAoVU5JVF9ESVIg'
    'LyBsYXlvdXQuZ3VhcmQpLmV4aXN0cygpCiAgICByZXN1bHQgPSBjb21tYW5kKFsnbmZ0JywgJy1qJywgJ2xpc3QnLCAndGFi'
    'bGVzJ10sIGNoZWNrPUZhbHNlKQogICAgaWYgcmVzdWx0LnJldHVybmNvZGU6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9y'
    'KCfQndC1INGD0LTQsNC70L7RgdGMINC/0YDQvtCy0LXRgNC40YLRjCDRgdC+0YXRgNCw0L3RkdC90L3Ri9C1INC/0YDQsNCy'
    '0LjQu9CwIFZQTi4g0J/QvtCy0YLQvtGA0LjRgtC1IHZwbiB1cGRhdGUuJykKICAgIHRyeToKICAgICAgICB0YWJsZXMgPSBb'
    'cmVjb3JkWyd0YWJsZSddIGZvciByZWNvcmQgaW4ganNvbi5sb2FkcyhyZXN1bHQuc3Rkb3V0IG9yICd7Im5mdGFibGVzIjpb'
    'XX0nKVsnbmZ0YWJsZXMnXSBpZiAndGFibGUnIGluIHJlY29yZF0KICAgIGV4Y2VwdCAoVmFsdWVFcnJvciwgS2V5RXJyb3Is'
    'IFR5cGVFcnJvcikgYXMgZXJyb3I6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCfQndC1INGD0LTQsNC70L7RgdGMINC/'
    '0YDQvtGH0LjRgtCw0YLRjCDRgdC/0LjRgdC+0Log0YLQsNCx0LvQuNGGIFZQTiDQtNC70Y8g0L7QsdC90L7QstC70LXQvdC4'
    '0Y8uJykgZnJvbSBlcnJvcgogICAgcmV0dXJuIGFueSh0LmdldCgnZmFtaWx5JykgPT0gJ2luZXQnIGFuZCB0LmdldCgnbmFt'
    'ZScpIGluIChsYXlvdXQuZ3VhcmRfdGFibGUsIGxheW91dC5ob3N0X3RhYmxlKSBmb3IgdCBpbiB0YWJsZXMpCgoKZGVmIG1h'
    'bmFnZWRfdW5pdChwYXRoLCBsYXlvdXQsIHJvbGUpOgogICAgaW5mbyA9IHBhdGgubHN0YXQoKQogICAgcmV0dXJuIChzdGF0'
    'LlNfSVNSRUcoaW5mby5zdF9tb2RlKSBhbmQgaW5mby5zdF91aWQgPT0gb3MuZ2V0ZXVpZCgpIGFuZCBpbmZvLnN0X25saW5r'
    'ID09IDEKICAgICAgICAgICAgYW5kIGluZm8uc3Rfc2l6ZSA8IDQwOTYgYW5kIGtub3duX3VuaXQobGF5b3V0LCByb2xlLCBw'
    'YXRoLnJlYWRfYnl0ZXMoKSkpCgoKZGVmIGNhbl9tb3ZlX2ZpbGVzKHNvdXJjZSwgdGFyZ2V0LCByZXN1bWluZyk6CiAgICBm'
    'b3Igb2xkLCBuZXcgaW4gKChzb3VyY2Uucm9vdCwgdGFyZ2V0LnJvb3QpLCAoc291cmNlLnJ1bnRpbWUsIHRhcmdldC5ydW50'
    'aW1lKSwgKHNvdXJjZS5zdGF0ZSwgdGFyZ2V0LnN0YXRlKSk6CiAgICAgICAgaWYgb2xkLmlzX3N5bWxpbmsoKSBvciBuZXcu'
    'aXNfc3ltbGluaygpIG9yIChvbGQuZXhpc3RzKCkgYW5kIG5ldy5leGlzdHMoKSk6CiAgICAgICAgICAgIHJldHVybiBGYWxz'
    'ZQogICAgICAgIGlmIG5ldy5leGlzdHMoKSBhbmQgbm90IHJlc3VtaW5nOgogICAgICAgICAgICByZXR1cm4gRmFsc2UKICAg'
    'ICAgICBmb3IgcGF0aCBpbiAob2xkLCBuZXcpOgogICAgICAgICAgICBpZiBub3QgcGF0aC5leGlzdHMoKToKICAgICAgICAg'
    'ICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgIGluZm8gPSBwYXRoLmxzdGF0KCkKICAgICAgICAgICAgaWYgaW5mby5zdF91'
    'aWQgIT0gb3MuZ2V0ZXVpZCgpOgogICAgICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICAgICAgICAgIGlmIG9sZCA9PSBz'
    'b3VyY2Uuc3RhdGU6CiAgICAgICAgICAgICAgICBpZiBub3Qgc3RhdC5TX0lTUkVHKGluZm8uc3RfbW9kZSkgb3IgaW5mby5z'
    'dF9ubGluayAhPSAxOgogICAgICAgICAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgICAgICBlbGlmIG5vdCBzdGF0'
    'LlNfSVNESVIoaW5mby5zdF9tb2RlKToKICAgICAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgZm9yIHJvbGUgaW4gVU5J'
    'VF9URU1QTEFURVM6CiAgICAgICAgb2xkID0gVU5JVF9ESVIgLyBnZXRhdHRyKHNvdXJjZSwgcm9sZSkKICAgICAgICBuZXcg'
    'PSBVTklUX0RJUiAvIGdldGF0dHIodGFyZ2V0LCByb2xlKQogICAgICAgIGlmIGFueShvcy5wYXRoLmxleGlzdHModW5pdC53'
    'aXRoX25hbWUodW5pdC5uYW1lICsgJy5kJykpIGZvciB1bml0IGluIChvbGQsIG5ldykpOgogICAgICAgICAgICByZXR1cm4g'
    'RmFsc2UKICAgICAgICBpZiBvcy5wYXRoLmxleGlzdHMob2xkKSBhbmQgbm90IG1hbmFnZWRfdW5pdChvbGQsIHNvdXJjZSwg'
    'cm9sZSk6CiAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgIGlmIG9zLnBhdGgubGV4aXN0cyhuZXcpIGFuZCBub3Qg'
    'KHJlc3VtaW5nIGFuZCBtYW5hZ2VkX3VuaXQobmV3LCB0YXJnZXQsIHJvbGUpKToKICAgICAgICAgICAgcmV0dXJuIEZhbHNl'
    'CiAgICAgICAgZm9yIGxpbmsgaW4gdW5pdF9saW5rcyhvbGQubmFtZSk6CiAgICAgICAgICAgIHJlcGxhY2VtZW50ID0gbGlu'
    'ay53aXRoX25hbWUobmV3Lm5hbWUpCiAgICAgICAgICAgIGlmIG5vdCBsaW5rLmlzX3N5bWxpbmsoKSBvciBsaW5rLnJlc29s'
    'dmUoKSAhPSBvbGQ6CiAgICAgICAgICAgICAgICByZXR1cm4gRmFsc2UKICAgICAgICAgICAgaWYgb3MucGF0aC5sZXhpc3Rz'
    'KHJlcGxhY2VtZW50KSBhbmQgbm90IChyZXN1bWluZyBhbmQgcmVwbGFjZW1lbnQuaXNfc3ltbGluaygpIGFuZCByZXBsYWNl'
    'bWVudC5yZXNvbHZlKCkgPT0gbmV3KToKICAgICAgICAgICAgICAgIHJldHVybiBGYWxzZQogICAgICAgIGlmIG5vdCByZXN1'
    'bWluZyBhbmQgYW55KHVuaXRfbGlua3MobmV3Lm5hbWUpKToKICAgICAgICAgICAgcmV0dXJuIEZhbHNlCiAgICByZXR1cm4g'
    'VHJ1ZQoKCmRlZiB1cGRhdGVfZ2VuZXJhdGVkX3BhdGhzKHJvb3QsIHNvdXJjZSwgdGFyZ2V0KToKICAgICMgVGhlc2UgdGhy'
    'ZWUgcHJpdmF0ZSBmaWxlcyBhcmUgZ2VuZXJhdGVkIGJ5IHRoaXMgY2xpZW50LiBJZGVudGl0eSBhbmQgY3JlZGVudGlhbCBm'
    'aWxlcyBtb3ZlIHVuY2hhbmdlZC4KICAgIHJlcGxhY2VtZW50cyA9IHsKICAgICAgICAnc3Ryb25nc3dhbi5jb25mJzogWyhz'
    'dHIoc291cmNlLnJ1bnRpbWUpICsgJy8nLCBzdHIodGFyZ2V0LnJ1bnRpbWUpICsgJy8nKV0sCiAgICAgICAgJ2Nvbm5lY3Rp'
    'b24uY29uZic6IFsoc3RyKHNvdXJjZS5yb290KSArICcvJywgc3RyKHRhcmdldC5yb290KSArICcvJyksCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAoJ1xuICcgKyBzb3VyY2UuaWtlICsgJyB7JywgJ1xuICcgKyB0YXJnZXQuaWtlICsgJyB7Jyks'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAoJ1xuICAgJyArIHNvdXJjZS5pa2UgKyAnLW5ldCB7JywgJ1xuICAgJyAr'
    'IHRhcmdldC5pa2UgKyAnLW5ldCB7JyldLAogICAgICAgICdmdWxsLWd1YXJkLm5mdCc6IFsoJ3RhYmxlIGluZXQgJyArIHNv'
    'dXJjZS5ndWFyZF90YWJsZSArICcgeycsICd0YWJsZSBpbmV0ICcgKyB0YXJnZXQuZ3VhcmRfdGFibGUgKyAnIHsnKSwKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgKCciJyArIHNvdXJjZS5ob3N0ICsgJyInLCAnIicgKyB0YXJnZXQuaG9zdCArICci'
    'JyldLAogICAgfQogICAgZm9yIG5hbWUsIGNoYW5nZXMgaW4gcmVwbGFjZW1lbnRzLml0ZW1zKCk6CiAgICAgICAgcGF0aCA9'
    'IHJvb3QgLyBuYW1lCiAgICAgICAgaWYgcGF0aC5pc19zeW1saW5rKCkgb3Igbm90IHBhdGguaXNfZmlsZSgpOgogICAgICAg'
    'ICAgICBjb250aW51ZQogICAgICAgIGJlZm9yZSA9IHBhdGgucmVhZF90ZXh0KCkKICAgICAgICBhZnRlciA9IGJlZm9yZQog'
    'ICAgICAgIGZvciBvbGQsIG5ldyBpbiBjaGFuZ2VzOgogICAgICAgICAgICBhZnRlciA9IGFmdGVyLnJlcGxhY2Uob2xkLCBu'
    'ZXcpCiAgICAgICAgaWYgYWZ0ZXIgIT0gYmVmb3JlOgogICAgICAgICAgICB3cml0ZShwYXRoLCBhZnRlcikKCgpkZWYgbW92'
    'ZV9pZGxlX2xheW91dChzb3VyY2UsIHRhcmdldCk6CiAgICAiIiJDYWxsZWQgdW5kZXIgdGhlIENMSSBvcGVyYXRpb24gbG9j'
    'ay4gRWFjaCBkaXNrIHN0ZXAgY2FuIHJlc3VtZSBhZnRlciBpbnRlcnJ1cHRpb24uIiIiCiAgICBwZW5kaW5nID0gdHJhbnNp'
    'dGlvbl9sYXlvdXRzKCkKICAgIGlmIHBlbmRpbmcgYW5kIHBlbmRpbmcgIT0gKHNvdXJjZSwgdGFyZ2V0KToKICAgICAgICBy'
    'YWlzZSBSdW50aW1lRXJyb3IoJ9Cj0LbQtSDQstGL0L/QvtC70L3Rj9C10YLRgdGPINC00YDRg9Cz0L7QuSDQv9C10YDQtdC9'
    '0L7RgSDRhNCw0LnQu9C+0LIgVlBOLicpCiAgICBpZiBub3QgcGVuZGluZyBhbmQgbm90IGhhc19sYXlvdXQoc291cmNlKToK'
    'ICAgICAgICB1c2VfbGF5b3V0KHRhcmdldCkKICAgICAgICByZXR1cm4gVHJ1ZQogICAgaWYgbGF5b3V0X2luX3VzZShzb3Vy'
    'Y2UpIG9yIGxheW91dF9pbl91c2UodGFyZ2V0LCBjaGVja19kZXN0aW5hdGlvbj1UcnVlKToKICAgICAgICByZXR1cm4gRmFs'
    'c2UKICAgIGlmIG5vdCBjYW5fbW92ZV9maWxlcyhzb3VyY2UsIHRhcmdldCwgYm9vbChwZW5kaW5nKSk6CiAgICAgICAgaWYg'
    'cGVuZGluZzoKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCfQn9C10YDQtdC90L7RgSDQv9GA0LjQvtGB0YLQsNC9'
    '0L7QstC70LXQvSDQuNC3LdC30LAg0LrQvtC90YTQu9C40LrRgtCwINGE0LDQudC70L7QsiBWUE4uJykKICAgICAgICByZXR1'
    'cm4gRmFsc2UKICAgIGlmIG5vdCBwZW5kaW5nOgogICAgICAgIHdyaXRlKExBWU9VVF9UUkFOU0FDVElPTiwgJ3VwZ3JhZGUn'
    'IGlmIHRhcmdldCA9PSBDVVJSRU5UIGVsc2UgJ3JvbGxiYWNrJykKCiAgICBmb3Igcm9sZSBpbiBVTklUX1RFTVBMQVRFUzoK'
    'ICAgICAgICBvbGQgPSBVTklUX0RJUiAvIGdldGF0dHIoc291cmNlLCByb2xlKQogICAgICAgIG5ldyA9IFVOSVRfRElSIC8g'
    'Z2V0YXR0cih0YXJnZXQsIHJvbGUpCiAgICAgICAgaWYgbm90IG9sZC5leGlzdHMoKToKICAgICAgICAgICAgY29udGludWUK'
    'ICAgICAgICBpZiBub3QgbmV3LmV4aXN0cygpOgogICAgICAgICAgICBuZnQgPSBzaHV0aWwud2hpY2goJ25mdCcpIG9yICcv'
    'dXNyL3NiaW4vbmZ0JwogICAgICAgICAgICBwYW5pYyA9IHJvbGUgPT0gJ3VuaXQnIGFuZCBvbGQucmVhZF9ieXRlcygpID09'
    'IHVuaXRfdGV4dChzb3VyY2UsIHJvbGUsIHBhbmljPVRydWUpLmVuY29kZSgpCiAgICAgICAgICAgIHdyaXRlKG5ldywgdW5p'
    'dF90ZXh0KHRhcmdldCwgcm9sZSwgbmZ0LCBwYW5pYz1wYW5pYyksIG1vZGU9MG82NDQpCiAgICAgICAgZm9yIGxpbmsgaW4g'
    'dW5pdF9saW5rcyhvbGQubmFtZSk6CiAgICAgICAgICAgIHJlcGxhY2VtZW50ID0gbGluay53aXRoX25hbWUobmV3Lm5hbWUp'
    'CiAgICAgICAgICAgIGlmIG5vdCByZXBsYWNlbWVudC5pc19zeW1saW5rKCk6CiAgICAgICAgICAgICAgICByZXBsYWNlbWVu'
    'dC5zeW1saW5rX3RvKG9zLnBhdGgucmVscGF0aChuZXcsIGxpbmsucGFyZW50KSkKICAgICAgICAgICAgbGluay51bmxpbmso'
    'KQogICAgICAgIG9sZC51bmxpbmsoKQogICAgZm9yIG9sZCwgbmV3IGluICgoc291cmNlLnN0YXRlLCB0YXJnZXQuc3RhdGUp'
    'LCAoc291cmNlLnJ1bnRpbWUsIHRhcmdldC5ydW50aW1lKSwgKHNvdXJjZS5yb290LCB0YXJnZXQucm9vdCkpOgogICAgICAg'
    'IGlmIG9sZC5leGlzdHMoKToKICAgICAgICAgICAgb2xkLnJlbmFtZShuZXcpCiAgICB1cGRhdGVfZ2VuZXJhdGVkX3BhdGhz'
    'KHRhcmdldC5yb290LCBzb3VyY2UsIHRhcmdldCkKICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnZGFlbW9uLXJlbG9hZCdd'
    'KQogICAgTEFZT1VUX1RSQU5TQUNUSU9OLnVubGluaygpCiAgICB1c2VfbGF5b3V0KHRhcmdldCkKICAgIHJldHVybiBUcnVl'
    'CgoKZGVmIGZpbmlzaF9uYW1lX3RyYW5zaXRpb24oKToKICAgIHBlbmRpbmcgPSB0cmFuc2l0aW9uX2xheW91dHMoKQogICAg'
    'aWYgcGVuZGluZzoKICAgICAgICBpZiBub3QgbW92ZV9pZGxlX2xheW91dCgqcGVuZGluZyk6CiAgICAgICAgICAgIHJhaXNl'
    'IFJ1bnRpbWVFcnJvcign0J/QtdGA0LXQvdC+0YEg0LjQvNGR0L0gVlBOINC10YnRkSDQvdC1INC30LDQstC10YDRiNGR0L0u'
    'JykKICAgIGVsaWYgTEFZT1VUID09IExFR0FDWToKICAgICAgICBtb3ZlX2lkbGVfbGF5b3V0KExFR0FDWSwgQ1VSUkVOVCkK'
    'CgpkZWYgbWlncmF0ZV91bml0X21vZGVzKCk6CiAgICAiIiJNYWtlIGVhcmxpZXIgZ2VuZXJhdGVkIHNlcnZpY2UgZGVzY3Jp'
    'cHRpb25zIHJlYWRhYmxlLCBpbmNsdWRpbmcgb24gaWRsZSBjbGllbnRzLiIiIgogICAgZm9yIHJvbGUgaW4gVU5JVF9URU1Q'
    'TEFURVM6CiAgICAgICAgbmFtZSA9IGdldGF0dHIoTEFZT1VULCByb2xlKQogICAgICAgIHRyeToKICAgICAgICAgICAgZmQg'
    'PSBvcy5vcGVuKFVOSVRfRElSIC8gbmFtZSwgb3MuT19SRE9OTFkgfCBvcy5PX05PRk9MTE9XIHwgb3MuT19OT05CTE9DSykK'
    'ICAgICAgICBleGNlcHQgT1NFcnJvciBhcyBlcnJvcjoKICAgICAgICAgICAgaWYgZXJyb3IuZXJybm8gaW4gKGVycm5vLkVO'
    'T0VOVCwgZXJybm8uRUxPT1ApOgogICAgICAgICAgICAgICAgY29udGludWUKICAgICAgICAgICAgcmFpc2UKICAgICAgICB0'
    'cnk6CiAgICAgICAgICAgIGluZm8gPSBvcy5mc3RhdChmZCkKICAgICAgICAgICAgaWYgKG5vdCBzdGF0LlNfSVNSRUcoaW5m'
    'by5zdF9tb2RlKSBvciBpbmZvLnN0X25saW5rICE9IDEKICAgICAgICAgICAgICAgICAgICBvciBpbmZvLnN0X3VpZCAhPSBv'
    'cy5nZXRldWlkKCkgb3Igc3RhdC5TX0lNT0RFKGluZm8uc3RfbW9kZSkgIT0gMG82MDApOgogICAgICAgICAgICAgICAgY29u'
    'dGludWUKICAgICAgICAgICAgIyBBIGxvY2FsIHJlcGxhY2VtZW50IG1heSBjb250YWluIGNyZWRlbnRpYWxzLiBPbmx5IG1p'
    'Z3JhdGUgb3VyIG93biB0ZW1wbGF0ZXMuCiAgICAgICAgICAgIGlmIGluZm8uc3Rfc2l6ZSA8IDQwOTYgYW5kIGtub3duX3Vu'
    'aXQoTEFZT1VULCByb2xlLCBvcy5yZWFkKGZkLCA0MDk2KSk6CiAgICAgICAgICAgICAgICBvcy5mY2htb2QoZmQsIDBvNjQ0'
    'KQogICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgIG9zLmNsb3NlKGZkKQoKCmRlZiBwZXJzaXN0X2d1YXJkKHJ1bGVzKToK'
    'ICAgICMgR3VhcmQgcGVyc2lzdGVuY2UgcHJlY2VkZXMgc3dpdGNoaW5nLiBDbGVhbnVwIGFmdGVyIGEgY3Jhc2ggbmV2ZXIg'
    'b3BlbnMgdGhlIEludGVybmV0LgogICAgbmZ0ID0gc2h1dGlsLndoaWNoKCduZnQnKQogICAgaWYgbm90IG5mdDoKICAgICAg'
    'ICByYWlzZSBGaWxlTm90Rm91bmRFcnJvcignbmZ0JykKICAgIHdyaXRlKFJPT1QvJ2Z1bGwtZ3VhcmQubmZ0JyxydWxlcykK'
    'ICAgIHdyaXRlKFVOSVRfRElSIC8gR1VBUkRfVU5JVCwgdW5pdF90ZXh0KExBWU9VVCwgJ2d1YXJkJywgbmZ0KSwgbW9kZT0w'
    'bzY0NCkKICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCdkYWVtb24tcmVsb2FkJ10pCiAgICBjb21tYW5kKFsnc3lzdGVtY3Rs'
    'JywnZW5hYmxlJyxHVUFSRF9VTklUXSkKCgpkZWYgY29uZmlndXJlX3N5c3RlbV9kbnMoKToKICAgIGlmIG5vdCBmdWxsX3N0'
    'YXRlKCkuZXhpc3RzKCk6cmV0dXJuCiAgICBkYXRhPWpzb24ubG9hZHMoZnVsbF9zdGF0ZSgpLnJlYWRfdGV4dCgpKQogICAg'
    'aWYgcG9saWN5IGlzIG5vdCBOb25lIGFuZCBwb2xpY3kuaW5jbHVzaXZlKHBvbGljeS5sb2FkKCkpOgogICAgICAgIHJlc3Rv'
    'cmVfcmVzb2x2ZXJfZmlsZShkYXRhKQogICAgICAgIGlmIGRhdGEuZ2V0KCdkbnNfbW9kZScpPT0ncmVzb2x2ZWRfbGluayc6'
    'CiAgICAgICAgICAgIGNvbW1hbmQoWydyZXNvbHZlY3RsJywncmV2ZXJ0JyxGVUxMX0hPU1RdLGNoZWNrPUZhbHNlKQogICAg'
    'ICAgIGRhdGFbJ2Ruc19tb2RlJ109J2RpcmVjdCcKICAgICAgICB3cml0ZShmdWxsX3N0YXRlKCksanNvbi5kdW1wcyhkYXRh'
    'KSkKICAgICAgICByZXR1cm4KICAgIGlmIHNodXRpbC53aGljaCgncmVzb2x2ZWN0bCcpIGFuZCBjb21tYW5kKFsnc3lzdGVt'
    'Y3RsJywnaXMtYWN0aXZlJywnLS1xdWlldCcsJ3N5c3RlbWQtcmVzb2x2ZWQnXSxjaGVjaz1GYWxzZSkucmV0dXJuY29kZSA9'
    'PSAwOgogICAgICAgIGRhdGFbJ2Ruc19tb2RlJ109J3Jlc29sdmVkX2xpbmsnCiAgICAgICAgd3JpdGUoZnVsbF9zdGF0ZSgp'
    'LGpzb24uZHVtcHMoZGF0YSkpCiAgICAgICAgY29tbWFuZChbJ3Jlc29sdmVjdGwnLCdkbnMnLEZVTExfSE9TVCwnMTcyLjI5'
    'LjI0Ny4yJ10pCiAgICAgICAgY29tbWFuZChbJ3Jlc29sdmVjdGwnLCdkb21haW4nLEZVTExfSE9TVCwnfi4nXSkKICAgICAg'
    'ICBjb21tYW5kKFsncmVzb2x2ZWN0bCcsJ2RlZmF1bHQtcm91dGUnLEZVTExfSE9TVCwneWVzJ10pCiAgICAgICAgY29tbWFu'
    'ZChbJ3Jlc29sdmVjdGwnLCdmbHVzaC1jYWNoZXMnXSxjaGVjaz1GYWxzZSkKICAgIGVsc2U6CiAgICAgICAgdXNlX3Jlc29s'
    'dmVyX2ZpbGUoKQoKCmRlZiBhY3RpdmF0ZV9mdWxsKGFkZHJlc3MpOgogICAgb2xkX2FkZHJlc3NlcyA9IFthWydsb2NhbCdd'
    'IGZvciBsaW5rIGluIGpzb24ubG9hZHMoY29tbWFuZChbJ2lwJywnLWonLCctNCcsJ2FkZHInLCdzaG93Jywnc2NvcGUnLCdn'
    'bG9iYWwnXSkuc3Rkb3V0KQogICAgICAgICAgICAgICAgICAgICBpZiBsaW5rLmdldCgnaWZuYW1lJykgbm90IGluIChIT1NU'
    'LEZVTExfSE9TVCkKICAgICAgICAgICAgICAgICAgICAgZm9yIGEgaW4gbGluay5nZXQoJ2FkZHJfaW5mbycsW10pIGlmIGEu'
    'Z2V0KCdzY29wZScpID09ICdnbG9iYWwnXQogICAgaWYgbm90IGZ1bGxfc3RhdGUoKS5leGlzdHMoKToKICAgICAgICBpZiBQ'
    'YXRoKCcvc3lzL2NsYXNzL25ldC8nK0ZVTExfSE9TVCkuZXhpc3RzKCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJv'
    'cignZnVsbF9pbnRlcmZhY2VfY29sbGlzaW9uJykKICAgICAgICBpZiBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3Nob3cnLCd0'
    'YWJsZScsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpLnN0ZG91dC5zdHJpcCgpOgogICAgICAgICAgICByYWlzZSBSdW50aW1l'
    'RXJyb3IoJ2Z1bGxfdGFibGVfY29sbGlzaW9uJykKICAgICAgICBpZiBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3Nob3cnLCd0'
    'YWJsZScsQURNSU5fVEFCTEVdLGNoZWNrPUZhbHNlKS5zdGRvdXQuc3RyaXAoKToKICAgICAgICAgICAgcmFpc2UgUnVudGlt'
    'ZUVycm9yKCdhZG1pbl90YWJsZV9jb2xsaXNpb24nKQogICAgICAgIGlmIGFueShyLmdldCgncHJpb3JpdHknKSBpbiAoNzks'
    'ODApIGZvciByIGluIGpzb24ubG9hZHMoY29tbWFuZChbJ2lwJywnLWonLCctNCcsJ3J1bGUnXSkuc3Rkb3V0KSk6CiAgICAg'
    'ICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZnVsbF9ydWxlX2NvbGxpc2lvbicpCiAgICAgICAgd3JpdGUoZnVsbF9zdGF0'
    'ZSgpLGpzb24uZHVtcHMoeydhY3RpdmUnOkZhbHNlfSkpCiAgICBmdWxsX25hbWVzcGFjZShhZGRyZXNzKQogICAgc3RhcnRf'
    'bmFtZXNwYWNlX2RucygpCiAgICAjIFZhbGlkYXRlIHRoZSBlZ3Jlc3MgZmlsdGVyIGJlZm9yZSBpbnRlcnJ1cHRpbmcgdGhl'
    'IHByZXZpb3VzIFZQTi4KICAgIGlmIG5vdCBlZ3Jlc3NfaGVhbHRoKCk6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdl'
    'c3RvbmlhX2VncmVzc19mYWlsZWQnKQogICAgcnVsZXMgPSBmdWxsX2ZpcmV3YWxsKCkKICAgICMgUmVwYWlyIG1heSBpbmhl'
    'cml0IGEgZ3VhcmQgZnJvbSBhbiBvbGRlciB2ZXJzaW9uLiBSZXBsYWNlIG91ciB0YWJsZSBpbgogICAgIyBvbmUgbmZ0IHRy'
    'YW5zYWN0aW9uLCBzbyBmaXhlcyBhcHBseSB3aXRob3V0IG9wZW5pbmcgYW4gdW5ndWFyZGVkIHdpbmRvdy4KICAgIHJlcGxh'
    'Y2VtZW50ID0gKCdkZWxldGUgdGFibGUgaW5ldCAnK0ZVTExfR1VBUkQrJ1xuJyBpZiBmdWxsX2d1YXJkX2FjdGl2ZSgpIGVs'
    'c2UgJycpK3J1bGVzCiAgICBjb21tYW5kKFsnbmZ0JywnLWMnLCctZicsJy0nXSxkYXRhPXJlcGxhY2VtZW50KQogICAgY29t'
    'bWFuZChbJ25mdCcsJy1mJywnLSddLGRhdGE9cmVwbGFjZW1lbnQpCiAgICBwZXJzaXN0X2d1YXJkKHJ1bGVzKQogICAgIyBU'
    'aGlzIGNvbW1hbmQgc3RvcHMgb25seSB0aGlzIG1hbmFnZXIncyBwcmV2aW91cyBYcmF5IG1vZGUgYW5kIHJlbW92ZXMgaXRz'
    'IGd1YXJkLgogICAgY29tbWFuZChbJy91c3IvbG9jYWwvc2Jpbi92cG5jdGwnLExBWU9VVC5jb21tYW5kX3ByZWZpeCsnLXBh'
    'dXNlLW1haW4nXSx0aW1lb3V0PTQwKQogICAgY29tbWFuZChbJ2lwJywncm91dGUnLCdyZXBsYWNlJywndW5yZWFjaGFibGUn'
    'LCdkZWZhdWx0JywnbWV0cmljJywnMzI3NjAnLCd0YWJsZScsRlVMTF9UQUJMRV0pCiAgICAjIEluY2x1c2lvbiBtb2RlIG5l'
    'dmVyIGluc3RhbGxzIGFuIGludGVyaW0gZnVsbC1kZXZpY2UgVlBOIHJvdXRlLCBldmVuCiAgICAjIGR1cmluZyByZWNvbm5l'
    'Y3QuIFRoZSBjbGFzc2lmaWVyIHJldGFpbnMgaXRzIFRVTiBkZWZhdWx0IG9yIGZhaWxzIGNsb3NlZC4KICAgIGlmIHBvbGlj'
    'eSBpcyBOb25lIG9yIG5vdCBwb2xpY3kuaW5jbHVzaXZlKHBvbGljeS5sb2FkKCkpOgogICAgICAgIGNvbW1hbmQoWydpcCcs'
    'J3JvdXRlJywncmVwbGFjZScsJ2RlZmF1bHQnLCd2aWEnLCcxNzIuMjkuMjQ3LjInLCdkZXYnLEZVTExfSE9TVCwnbWV0cmlj'
    'JywnMTAnLCd0YWJsZScsRlVMTF9UQUJMRV0pCiAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywncHJpb3JpdHknLCc4'
    'MCcsJ2xvb2t1cCcsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpCiAgICBmb3IgcnVsZSBpbiAoWydwcmlvcml0eScsJzc5Jywn'
    'dG8nLENMSUVOVCsnLzMyJywnbG9va3VwJywnbWFpbiddLAogICAgICAgICAgICAgICAgIFsncHJpb3JpdHknLCc3OScsJ2lp'
    'ZicsRlVMTF9IT1NULCdsb29rdXAnLCdtYWluJ10pOgogICAgICAgIGNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCpydWxl'
    'XSxjaGVjaz1GYWxzZSkKICAgICAgICBjb21tYW5kKFsnaXAnLCdydWxlJywnYWRkJywqcnVsZV0pCiAgICBjb21tYW5kKFsn'
    'aXAnLCdydWxlJywnYWRkJywncHJpb3JpdHknLCc4MCcsJ2xvb2t1cCcsRlVMTF9UQUJMRV0pCiAgICBjb25maWd1cmVfc3lz'
    'dGVtX2RucygpCiAgICBjbGVhcl9kbnNfbWFwcGluZ3MocHJldmlvdXNfdnBuPVRydWUpCiAgICByZXRpcmVfcHJldmlvdXNf'
    'Y29ubmVjdGlvbnMob2xkX2FkZHJlc3NlcykKICAgIGlmIHBvbGljeSBpcyBub3QgTm9uZToKICAgICAgICBwb2xpY3kuYXBw'
    'bHkoKQogICAgZG5zX3dhcm5pbmcgPSBjaGVja19zeXN0ZW1fZG5zKCkKICAgICMgVGVzdCB0aGUgYWN0dWFsIGhvc3QgcGF0'
    'aCBhcyB3ZWxsIGFzIG5hbWVzcGFjZSBwcm9iZXMgYmVmb3JlIGFubm91bmNpbmcgY29ubmVjdGVkLgogICAgaWYgcG9saWN5'
    'IGlzIG5vdCBOb25lIGFuZCBwb2xpY3kuaW5jbHVzaXZlKHBvbGljeS5sb2FkKCkpOgogICAgICAgIG9ic2VydmVkID0gc2Vs'
    'ZWN0ZWRfaG9zdF9lZ3Jlc3MoKQogICAgZWxzZToKICAgICAgICBjaGVjayA9IGNvbW1hbmQoWydjdXJsJywnLTQnLCctLW5v'
    'cHJveHknLCcnIGlmIHBvbGljeSBpcyBub3QgTm9uZSBlbHNlICcqJywnLS1mYWlsJywnLS1zaWxlbnQnLCctLW1heC10aW1l'
    'JywnMTAnLCooWyctLXNvY2tzNS1ob3N0bmFtZScsJzEyNy4wLjAuMToxODU1NCddIGlmIHBvbGljeSBpcyBub3QgTm9uZSBl'
    'bHNlIFtdKSwnaHR0cHM6Ly9hcGkuaXBpZnkub3JnJ10sdGltZW91dD0xMikKICAgICAgICBvYnNlcnZlZCA9IGNoZWNrLnN0'
    'ZG91dC5zdHJpcCgpCiAgICBpZiBvYnNlcnZlZCAhPSAnMzguMTgwLjE2NC42Nyc6CiAgICAgICAgcmFpc2UgUnVudGltZUVy'
    'cm9yKCdob3N0X2VncmVzc19mYWlsZWQnKQogICAgZGF0YT1qc29uLmxvYWRzKGZ1bGxfc3RhdGUoKS5yZWFkX3RleHQoKSkK'
    'ICAgIGRhdGFbJ2FjdGl2ZSddPVRydWUKICAgIHdyaXRlKGZ1bGxfc3RhdGUoKSxqc29uLmR1bXBzKGRhdGEpKQogICAgcmV0'
    'dXJuIGRuc193YXJuaW5nCgoKZGVmIGNsZWFudXBfZnVsbChyZWxlYXNlPUZhbHNlKToKICAgIGdsb2JhbCBETlNfUFJPQ0VT'
    'UwogICAgaWYgRE5TX1BST0NFU1MgaXMgbm90IE5vbmUgYW5kIEROU19QUk9DRVNTLnBvbGwoKSBpcyBOb25lOgogICAgICAg'
    'IEROU19QUk9DRVNTLnRlcm1pbmF0ZSgpCiAgICAgICAgdHJ5OkROU19QUk9DRVNTLndhaXQodGltZW91dD0zKQogICAgICAg'
    'IGV4Y2VwdCBzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkOkROU19QUk9DRVNTLmtpbGwoKTtETlNfUFJPQ0VTUy53YWl0KCkK'
    'ICAgIEROU19QUk9DRVNTPU5vbmUKICAgIGtlZXBfZGlyZWN0ID0gbm90IHJlbGVhc2UgYW5kIHBvbGljeSBpcyBub3QgTm9u'
    'ZSBhbmQgcG9saWN5LmluY2x1c2l2ZShwb2xpY3kubG9hZCgpKQogICAgaWYgcG9saWN5IGlzIG5vdCBOb25lIGFuZCBub3Qg'
    'a2VlcF9kaXJlY3Q6CiAgICAgICAgcG9saWN5LnN0b3AocmVsZWFzZT1yZWxlYXNlKQogICAgaWYgbm90IGZ1bGxfc3RhdGUo'
    'KS5leGlzdHMoKToKICAgICAgICByZXR1cm4KICAgIGRhdGE9anNvbi5sb2FkcyhmdWxsX3N0YXRlKCkucmVhZF90ZXh0KCkp'
    'CiAgICBpZiBub3Qga2VlcF9kaXJlY3Q6Y29tbWFuZChbJ2lwJywncm91dGUnLCdkZWwnLCdkZWZhdWx0JywnbWV0cmljJywn'
    'MTAnLCd0YWJsZScsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnaXAnLCdsaW5rJywnZGVsJyxGVUxM'
    'X0hPU1RdLGNoZWNrPUZhbHNlKQogICAgIyBPbiBmYWlsdXJlOiByZXRhaW4gcm91dGluZywgRE5TIGFuZCB0aGUgcGVyc2lz'
    'dGVudCBndWFyZCB1bnRpbCBleHBsaWNpdCBkaXNjb25uZWN0LgogICAgaWYgbm90IHJlbGVhc2U6CiAgICAgICAgcmV0dXJu'
    'CiAgICByZXN0b3JlX3Jlc29sdmVyX2ZpbGUoZGF0YSkKICAgIGNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0'
    'eScsJzgwJywnbG9va3VwJyxGVUxMX1RBQkxFXSxjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwn'
    'LCdwcmlvcml0eScsJzc5JywndG8nLENMSUVOVCsnLzMyJywnbG9va3VwJywnbWFpbiddLGNoZWNrPUZhbHNlKQogICAgY29t'
    'bWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnNzknLCdpaWYnLEZVTExfSE9TVCwnbG9va3VwJywnbWFpbidd'
    'LGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChbJ2lwJywncm91dGUnLCdmbHVzaCcsJ3RhYmxlJyxGVUxMX1RBQkxFXSxjaGVj'
    'az1GYWxzZSkKICAgIGZvciBzZXJ2ZXIgaW4gKCcxOTIuMTY4LjAuMTYzJywgJzM4LjE4MC4xNjQuNjcnKToKICAgICAgICBj'
    'b21tYW5kKFsnaXAnLCdydWxlJywnZGVsJywncHJpb3JpdHknLCc3OScsJ3RvJyxzZXJ2ZXIsJ2lwcHJvdG8nLCd0Y3AnLCdk'
    'cG9ydCcsJzIyJywnbG9va3VwJyxBRE1JTl9UQUJMRV0sY2hlY2s9RmFsc2UpCiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywn'
    'ZGlzYWJsZScsJy0tbm93JyxHVUFSRF9VTklUXSxjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWyduZnQnLCdkZWxldGUnLCd0'
    'YWJsZScsJ2luZXQnLEZVTExfR1VBUkRdLGNoZWNrPUZhbHNlKQogICAgY2xlYXJfZG5zX21hcHBpbmdzKCkKICAgIGNsZWFy'
    'X2Ruc19tYXBwaW5ncyhwcmV2aW91c192cG49VHJ1ZSkKICAgIGNvbW1hbmQoWydpcCcsJ3JvdXRlJywnZmx1c2gnLCd0YWJs'
    'ZScsQURNSU5fVEFCTEVdLGNoZWNrPUZhbHNlKQogICAgZnVsbF9zdGF0ZSgpLnVubGluaygpCiAgICBjb21tYW5kKFsncmVz'
    'b2x2ZWN0bCcsJ2ZsdXNoLWNhY2hlcyddLGNoZWNrPUZhbHNlKSBpZiBzaHV0aWwud2hpY2goJ3Jlc29sdmVjdGwnKSBlbHNl'
    'IE5vbmUKCgpkZWYgY29tbWFuZChhcmdzLCBjaGVjaz1UcnVlLCB0aW1lb3V0PTIwLCBkYXRhPU5vbmUsIGVudj1Ob25lKToK'
    'ICAgIGNwID0gc3VicHJvY2Vzcy5ydW4oW3N0cih4KSBmb3IgeCBpbiBhcmdzXSwgaW5wdXQ9ZGF0YSwgdGV4dD1UcnVlLCBj'
    'YXB0dXJlX291dHB1dD1UcnVlLAogICAgICAgICAgICAgICAgICAgICAgICB0aW1lb3V0PXRpbWVvdXQsIGVudj1lbnYsIGNo'
    'ZWNrPUZhbHNlKQogICAgaWYgY2hlY2sgYW5kIGNwLnJldHVybmNvZGU6CiAgICAgICAgIyBBcmd1bWVudHMgbWF5IGNvbnRh'
    'aW4gYSBDU1IgcGF0aDsgZG8gbm90IHByb3BhZ2F0ZSBwcm9jZXNzIG91dHB1dCB0byBHVUkvbG9ncy4KICAgICAgICByYWlz'
    'ZSBSdW50aW1lRXJyb3IoJ2NvbW1hbmRfZmFpbGVkJykKICAgIHJldHVybiBjcAoKCmRlZiBpbnNpZGUoYXJncywgKiprd2Fy'
    'Z3MpOgogICAgcmV0dXJuIGNvbW1hbmQoWydpcCcsICduZXRucycsICdleGVjJywgTlMsICphcmdzXSwgKiprd2FyZ3MpCgoK'
    'ZGVmIHdyaXRlKHBhdGgsIHZhbHVlLCAqLCBtb2RlPTBvNjAwKToKICAgIHBhdGgucGFyZW50Lm1rZGlyKHBhcmVudHM9VHJ1'
    'ZSwgbW9kZT0wbzcwMCwgZXhpc3Rfb2s9VHJ1ZSkKICAgIGZkLCB0ZW1wb3JhcnkgPSB0ZW1wZmlsZS5ta3N0ZW1wKHByZWZp'
    'eD0nLicgKyBwYXRoLm5hbWUgKyAnLicsIGRpcj1wYXRoLnBhcmVudCkKICAgIHRyeToKICAgICAgICB3aXRoIG9zLmZkb3Bl'
    'bihmZCwgJ3cnKSBhcyBzdHJlYW06CiAgICAgICAgICAgIHN0cmVhbS53cml0ZSh2YWx1ZSkKICAgICAgICAgICAgc3RyZWFt'
    'LmZsdXNoKCkKICAgICAgICAgICAgb3MuZmNobW9kKGZkLCBtb2RlKQogICAgICAgIG9zLnJlcGxhY2UodGVtcG9yYXJ5LCBw'
    'YXRoKQogICAgZmluYWxseToKICAgICAgICBQYXRoKHRlbXBvcmFyeSkudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKCgpkZWYg'
    'c2F2ZWQoKToKICAgIHRyeToKICAgICAgICByZXR1cm4ganNvbi5sb2FkcyhTVEFURS5yZWFkX3RleHQoKSkKICAgIGV4Y2Vw'
    'dCAoT1NFcnJvciwgVmFsdWVFcnJvcik6CiAgICAgICAgcmV0dXJuIHt9CgoKZGVmIHN0YWdlKHBoYXNlLCBtZXNzYWdlLCBw'
    'cm9ncmVzcywgKipmaWVsZHMpOgogICAgZGF0YSA9IHsqKnNhdmVkKCksICdwaGFzZSc6IHBoYXNlLCAnbWVzc2FnZSc6IG1l'
    'c3NhZ2UsICdwcm9ncmVzcyc6IHByb2dyZXNzLAogICAgICAgICAgICAndXBkYXRlZCc6IGludCh0aW1lLnRpbWUoKSksICdo'
    'ZWFydGJlYXQnOiB0aW1lLm1vbm90b25pYygpLCAqKmZpZWxkc30KICAgIHdyaXRlKFNUQVRFLCBqc29uLmR1bXBzKGRhdGEs'
    'IGVuc3VyZV9hc2NpaT1GYWxzZSkpCiAgICBpZiBzdXBwb3J0X2FwaSBpcyBub3QgTm9uZToKICAgICAgICB0cnk6c3VwcG9y'
    'dF9hcGkucmVjb3JkKFJPT1Qsd3JpdGUsZGF0YSkKICAgICAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixUeXBlRXJy'
    'b3IpOnBhc3MKCgpkZWYgc2VsZWN0ZWRfcm91dGUoKToKICAgIHRyeTp2YWx1ZT1qc29uLmxvYWRzKChST09ULydzZWxlY3Rp'
    'b24uanNvbicpLnJlYWRfdGV4dCgpKS5nZXQoJ3JvdXRlJywnYXV0bycpCiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJv'
    'cixBdHRyaWJ1dGVFcnJvcik6dmFsdWU9J2F1dG8nCiAgICByZXR1cm4gdmFsdWUgaWYgdmFsdWUgaW4geydhdXRvJywqKGNb'
    'J2lkJ10gZm9yIGMgaW4gQ0FORElEQVRFUyl9IGVsc2UgJ2F1dG8nCgoKZGVmIHNlbGVjdF9yb3V0ZSh2YWx1ZSk6CiAgICBp'
    'ZiB2YWx1ZSBub3QgaW4geydhdXRvJywqKGNbJ2lkJ10gZm9yIGMgaW4gQ0FORElEQVRFUyl9OnJhaXNlIFZhbHVlRXJyb3Io'
    'J9Cd0LXQuNC30LLQtdGB0YLQvdGL0Lkg0LzQsNGA0YjRgNGD0YIuJykKICAgIHdyaXRlKFJPT1QvJ3NlbGVjdGlvbi5qc29u'
    'Jyxqc29uLmR1bXBzKHsncm91dGUnOnZhbHVlfSkpCgoKZGVmIHJvdXRlX2Nob2ljZXMoKToKICAgIHJhbmtpbmc9cmFua19h'
    'cGkuUmFua2luZyhST09ULydyYW5raW5nLmpzb24nLFtjWydpZCddIGZvciBjIGluIENBTkRJREFURVNdKSBpZiByYW5rX2Fw'
    'aSBlbHNlIE5vbmUKICAgIG9yZGVyPXJhbmtpbmcuY2FuZGlkYXRlcygpIGlmIHJhbmtpbmcgYW5kIHJhbmtpbmcubG9hZCgp'
    'IGVsc2UgW10KICAgIHJldHVybiB7J3NlbGVjdGVkJzpzZWxlY3RlZF9yb3V0ZSgpLCdjaG9pY2VzJzpbeydpZCc6Y1snaWQn'
    'XSwnbGFiZWwnOmNbJ2xhYmVsJ119IGZvciBjIGluIENBTkRJREFURVNdLAogICAgICAgICAgICAnb3JkZXInOm9yZGVyLCdl'
    'bnRyaWVzJzpyYW5raW5nLmRhdGFbJ2VudHJpZXMnXSBpZiBvcmRlciBlbHNlIHt9fQoKCmRlZiBzdGF0dXMoKToKICAgIGRh'
    'dGEgPSBzYXZlZCgpCiAgICBydW5uaW5nID0gY29tbWFuZChbJ3N5c3RlbWN0bCcsICdpcy1hY3RpdmUnLCAnLS1xdWlldCcs'
    'IFVOSVRdLCBjaGVjaz1GYWxzZSwgdGltZW91dD0yKS5yZXR1cm5jb2RlID09IDAKICAgIGlmIGRhdGEuZ2V0KCdwaGFzZScp'
    'ID09ICdjb25uZWN0ZWQnIGFuZCAobm90IHJ1bm5pbmcgb3IgdGltZS5tb25vdG9uaWMoKS1kYXRhLmdldCgnaGVhcnRiZWF0'
    'JywgMCkgPiA5MCk6CiAgICAgICAgZGF0YS51cGRhdGUocGhhc2U9J2ludGVycnVwdGVkJywgbWVzc2FnZT0n0KHQvtC10LTQ'
    'uNC90LXQvdC40LUg0L7RgdGC0LDQvdC+0LLQuNC70L7RgdGMLiDQn9GA0L7QstC10YDRjNGC0LUg0YHQvtGB0YLQvtGP0L3Q'
    'uNC1INC30LDRidC40YLRiyDQuCDQvdCw0LbQvNC40YLQtSDCq9Cf0L7Rh9C40L3QuNGC0YzCuy4nLCBhY3RpdmU9RmFsc2Up'
    'CiAgICBwdWJsaWMgPSB7a2V5OiBkYXRhW2tleV0gZm9yIGtleSBpbiAoJ3BoYXNlJywgJ21lc3NhZ2UnLCAncHJvZ3Jlc3Mn'
    'LCAnYWN0aXZlJywgJ3VwZGF0ZWQnLCAnbWV0cmljcycsCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAnc2NvcGUnLCAnc2luY2UnLCAncmV0cnknLCAnZXJyb3JfY29kZScsICdwYXRoJykgaWYga2V5IGluIGRhdGF9CiAgICB0'
    'b2tlbl9pbmZvID0gdG9rZW5fc3RhdHVzKCkKICAgIHJldHVybiB7J3BoYXNlJzogJ29mZicsICdtZXNzYWdlJzogKCfQotC+'
    '0LrQtdC9INGB0L7RhdGA0LDQvdGR0L0uINCd0LDQttC80LjRgtC1IMKr0J/QvtC00LrQu9GO0YfQuNGC0YzCuy4nIGlmIHRv'
    'a2VuX2luZm9bJ2hhc190b2tlbiddIGVsc2UgJ9CS0LLQtdC00LjRgtC1INC4INC/0L7QtNGC0LLQtdGA0LTQuNGC0LUg0YLQ'
    'vtC60LXQvSDQutC70LjQtdC90YLQsC4nKSwKICAgICAgICAgICAgJ3Byb2dyZXNzJzogMCwgJ2FjdGl2ZSc6IEZhbHNlLCAq'
    'KnB1YmxpYywgJ3J1bm5pbmcnOiBydW5uaW5nLCAncGFuaWMnOnBhbmljX2VuYWJsZWQoKSwKICAgICAgICAgICAgKip0b2tl'
    'bl9pbmZvLCAqKmRldmljZV9zdGF0dXMoKSwgJ3JvdXRlcyc6cm91dGVfY2hvaWNlcygpLCAnaXNvbGF0ZWQnOiBGYWxzZSwg'
    'J2Z1bGxfZGV2aWNlJzogcG9saWN5IGlzIE5vbmUgb3Igbm90IHBvbGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSksICdn'
    'dWFyZCc6IGZ1bGxfZ3VhcmRfYWN0aXZlKCksICdwcm90b2NvbCc6ICdJS0V2MiDihpIg0K3RgdGC0L7QvdC40Y8nfQoKCkBj'
    'b250ZXh0bGliLmNvbnRleHRtYW5hZ2VyCmRlZiBuYW1lc3BhY2UoKToKICAgIGJlZm9yZSA9IG9zLm9wZW4oJy9wcm9jL3Nl'
    'bGYvbnMvbmV0Jywgb3MuT19SRE9OTFkpCiAgICB0YXJnZXQgPSBvcy5vcGVuKCcvcnVuL25ldG5zLycrTlMsIG9zLk9fUkRP'
    'TkxZKQogICAgdHJ5OgogICAgICAgIG9zLnNldG5zKHRhcmdldCwgb3MuQ0xPTkVfTkVXTkVUKQogICAgICAgIHlpZWxkCiAg'
    'ICBmaW5hbGx5OgogICAgICAgIG9zLnNldG5zKGJlZm9yZSwgb3MuQ0xPTkVfTkVXTkVUKQogICAgICAgIG9zLmNsb3NlKHRh'
    'cmdldCkKICAgICAgICBvcy5jbG9zZShiZWZvcmUpCgoKZGVmIHBoeXNpY2FsX3JvdXRlKCk6CiAgICByb3V0ZXMgPSBqc29u'
    'LmxvYWRzKGNvbW1hbmQoWydpcCcsICctaicsICctNCcsICdyb3V0ZScsICdzaG93JywgJ3RhYmxlJywgJ21haW4nLCAnZGVm'
    'YXVsdCddKS5zdGRvdXQpCiAgICBjYW5kaWRhdGVzID0gW3IgZm9yIHIgaW4gcm91dGVzIGlmIHIuZ2V0KCdnYXRld2F5Jykg'
    'YW5kIHIuZ2V0KCdkZXYnKSBhbmQKICAgICAgICAgICAgICAgICAgbm90IHJbJ2RldiddLnN0YXJ0c3dpdGgoKCd0dW4nLCAn'
    'eHJheScsICd3ZycsICdldm4tJykpXQogICAgaWYgbm90IGNhbmRpZGF0ZXM6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9y'
    'KCdub19waHlzaWNhbF9yb3V0ZScpCiAgICByb3V0ZSA9IG1pbihjYW5kaWRhdGVzLCBrZXk9bGFtYmRhIHI6IHIuZ2V0KCdt'
    'ZXRyaWMnLCAwKSkKICAgIGlmIG5vdCByZS5mdWxsbWF0Y2gocidbQS1aYS16MC05Xy46LV17MSwxNX0nLCByb3V0ZVsnZGV2'
    'J10pOgogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignaW52YWxpZF9pbnRlcmZhY2UnKQogICAgaXBhZGRyZXNzLklQdjRB'
    'ZGRyZXNzKHJvdXRlWydnYXRld2F5J10pCiAgICByZXR1cm4gcm91dGUKCgpkZWYgaG9zdF9ydWxlcyhpZmFjZSwgcHJldmlv'
    'dXNfZm9yd2FyZD1UcnVlKToKICAgICMgU2NvcGUgZXZlcnkgbmV3IGZvcndhcmRpbmcvTkFUIHJ1bGUgdG8gb3VyIG9uZSBp'
    'bnRlcmZhY2UgYW5kIHRoZSBjb25maWd1cmVkIGluZ3Jlc3MgYWRkcmVzcy4KICAgIHByZXNlcnZlX2Rpc2FibGVkID0gJycg'
    'aWYgcHJldmlvdXNfZm9yd2FyZCBlbHNlICcnJyAgaWlmbmFtZSAid2F5ZHJvaWQwIiBtZXRhIG5mcHJvdG8gaXB2NCBhY2Nl'
    'cHQKICBvaWZuYW1lICJ3YXlkcm9pZDAiIG1ldGEgbmZwcm90byBpcHY0IGN0IHN0YXRlIGVzdGFibGlzaGVkLHJlbGF0ZWQg'
    'YWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgZHJvcCcnJwogICAgcmV0dXJuIGYnJyd0YWJsZSBpbmV0IHtORlR9IHt7CiBj'
    'aGFpbiBmb3J3YXJkIHt7CiAgdHlwZSBmaWx0ZXIgaG9vayBmb3J3YXJkIHByaW9yaXR5IC0yMDsgcG9saWN5IGFjY2VwdDsK'
    'ICBpaWZuYW1lICJ7SE9TVH0iIGlwIGRhZGRyIHt7IHtTRVJWRVJ9IH19IHVkcCBkcG9ydCB7SUtFX1BPUlR9IGFjY2VwdAog'
    'IGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzguMTgwLjE2NC42NyB1ZHAgZHBvcnQgNDQz'
    'IGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAgZGFkZHIgMzguMTgwLjE2NC42NyB0Y3Ag'
    'ZHBvcnQge3sgMjQ1NzEsIDI0NTc4IH19IGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgaXAgc2FkZHIge0NMSUVOVH0gaXAg'
    'ZGFkZHIgMTk1LjIwOS4yMTEuMTYzIHRjcCBkcG9ydCAyNDU3OSBhY2NlcHQKICBpaWZuYW1lICJ7SE9TVH0iIGlwIGRhZGRy'
    'IHt7IHtTRVJWRVJ9IH19IHRjcCBkcG9ydCA4NDQzIGFjY2VwdAogIGlpZm5hbWUgIntIT1NUfSIgZHJvcAogIG9pZm5hbWUg'
    'IntIT1NUfSIgaXAgc2FkZHIge3sge1NFUlZFUn0sIDM4LjE4MC4xNjQuNjcgfX0gY3Qgc3RhdGUgZXN0YWJsaXNoZWQscmVs'
    'YXRlZCBhY2NlcHQKICBvaWZuYW1lICJ7SE9TVH0iIGRyb3AKe3ByZXNlcnZlX2Rpc2FibGVkfQogfX0KIGNoYWluIG5hdCB7'
    'ewogIHR5cGUgbmF0IGhvb2sgcG9zdHJvdXRpbmcgcHJpb3JpdHkgc3JjbmF0OyBwb2xpY3kgYWNjZXB0OwogIGlwIHNhZGRy'
    'IHtDTElFTlR9IG9pZm5hbWUgIntpZmFjZX0iIG1hc3F1ZXJhZGUKIH19Cn19JycnCgoKZGVmIHNldHVwX25ldHdvcmsoKToK'
    'ICAgIHJvdXRlID0gcGh5c2ljYWxfcm91dGUoKQogICAgIyBSZWZ1c2UgbmFtZS9hZGRyZXNzIGNvbGxpc2lvbnMgcmF0aGVy'
    'IHRoYW4gcmVwdXJwb3NpbmcgYW5vdGhlciBhcHBsaWNhdGlvbidzIHJlc291cmNlcy4KICAgIGlmIFBhdGgoJy9ydW4vbmV0'
    'bnMvJytOUykuZXhpc3RzKCkgb3IgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJytIT1NUKS5leGlzdHMoKSBvciAoUGF0aCgnL2V0'
    'Yy9uZXRucycpL05TKS5leGlzdHMoKToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ3Rlc3RfbmFtZXNwYWNlX2V4aXN0'
    'cycpCiAgICBpZiBjb21tYW5kKFsnaXAnLCAnLTQnLCAncm91dGUnLCAnc2hvdycsICd0YWJsZScsIHN0cihUQUJMRSldLCBj'
    'aGVjaz1GYWxzZSkuc3Rkb3V0LnN0cmlwKCk6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCd0ZXN0X3RhYmxlX2luX3Vz'
    'ZScpCiAgICBpZiBhbnkoTkVUV09SSyBpbiBsaW5lIGZvciBsaW5lIGluIGNvbW1hbmQoWydpcCcsICctNCcsICdyb3V0ZScs'
    'ICdzaG93JywgJ3RhYmxlJywgJ2FsbCddKS5zdGRvdXQuc3BsaXRsaW5lcygpKToKICAgICAgICByYWlzZSBSdW50aW1lRXJy'
    'b3IoJ3Rlc3RfbmV0d29ya19pbl91c2UnKQogICAgb2xkX2ZvcndhcmQgPSBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvaXBf'
    'Zm9yd2FyZCcpLnJlYWRfdGV4dCgpLnN0cmlwKCkKICAgICMgUmVjb3JkIG93bmVyc2hpcCBiZWZvcmUgY3JlYXRpbmcgYW55'
    'dGhpbmc6IGNsZWFudXAgaXMgdmFsaWQgYWZ0ZXIgZXZlcnkgcGFydGlhbCBzdGVwLgogICAgdXBsaW5rID0gUGF0aCgnL3By'
    'b2Mvc3lzL25ldC9pcHY0L2NvbmYnKS9yb3V0ZVsnZGV2J10vJ2ZvcndhcmRpbmcnCiAgICB3cml0ZShST09ULyduZXR3b3Jr'
    'Lmpzb24nLCBqc29uLmR1bXBzKHsnZm9yd2FyZCc6IG9sZF9mb3J3YXJkLCAnaW50ZXJmYWNlJzogcm91dGVbJ2RldiddLCAn'
    'dXBsaW5rX2ZvcndhcmQnOiB1cGxpbmsucmVhZF90ZXh0KCkuc3RyaXAoKX0pKQogICAgY29tbWFuZChbJ2lwJywgJ25ldG5z'
    'JywgJ2FkZCcsIE5TXSkKICAgIHdyaXRlKFBhdGgoJy9ldGMvbmV0bnMnKS9OUy8ncmVzb2x2LmNvbmYnLCAnbmFtZXNlcnZl'
    'ciAxLjEuMS4xXG5uYW1lc2VydmVyIDkuOS45Ljlcbm9wdGlvbnMgdGltZW91dDoyIGF0dGVtcHRzOjJcbicpCiAgICAjIG5z'
    'cy1yZXNvbHZlIHRhbGtzIHRvIHRoZSBob3N0IGRhZW1vbiBvdmVyIGEgVW5peCBzb2NrZXQgZXZlbiBpbnNpZGUgbmV0bnMu'
    'CiAgICBuc3M9UGF0aCgnL2V0Yy9uc3N3aXRjaC5jb25mJykucmVhZF90ZXh0KCkKICAgIG5zcz1yZS5zdWIocideaG9zdHM6'
    'LiokJywgJ2hvc3RzOiBmaWxlcyBkbnMnLCBuc3MsIGZsYWdzPXJlLk0pCiAgICB3cml0ZShQYXRoKCcvZXRjL25ldG5zJykv'
    'TlMvJ25zc3dpdGNoLmNvbmYnLCBuc3MpCiAgICBjb21tYW5kKFsnaXAnLCAnbGluaycsICdhZGQnLCBIT1NULCAndHlwZScs'
    'ICd2ZXRoJywgJ3BlZXInLCAnbmFtZScsIFBFRVJdKQogICAgY29tbWFuZChbJ2lwJywgJ2xpbmsnLCAnc2V0JywgUEVFUiwg'
    'J25ldG5zJywgTlNdKQogICAgY29tbWFuZChbJ2lwJywgJ2FkZHInLCAnYWRkJywgR0FURVdBWSsnLzMwJywgJ2RldicsIEhP'
    'U1RdKQogICAgY29tbWFuZChbJ2lwJywgJ2xpbmsnLCAnc2V0JywgSE9TVCwgJ3VwJ10pCiAgICBpbnNpZGUoWydpcCcsICdh'
    'ZGRyJywgJ2FkZCcsIENMSUVOVCsnLzMwJywgJ2RldicsIFBFRVJdKQogICAgaW5zaWRlKFsnaXAnLCAnbGluaycsICdzZXQn'
    'LCBQRUVSLCAndXAnXSkKICAgIGluc2lkZShbJ2lwJywgJ2xpbmsnLCAnc2V0JywgJ2xvJywgJ3VwJ10pCiAgICBpbnNpZGUo'
    'WydpcCcsICdyb3V0ZScsICdhZGQnLCAnZGVmYXVsdCcsICd2aWEnLCBHQVRFV0FZXSkKICAgICMgQSByZWNvbm5lY3QgY3Jl'
    'YXRlcyBhIE5FVyBUQ1Agc29ja2V0IGFmdGVyIElLRSBpbnN0YWxscyBpdHMgZGVmYXVsdCByb3V0ZS4KICAgICMgS2VlcCB0'
    'aGUgcmVsYXkgc29ja2V0IG9uIHRoZSBuYW1lc3BhY2UgdXBsaW5rIHdpdGggdGhlIHBoeXNpY2FsIHZldGggc291cmNlOwog'
    'ICAgIyBvdGhlcndpc2Ugc291cmNlIHNlbGVjdGlvbiBnaXZlcyBpdCB0aGUgVlBOIFZJUCBhbmQgdHVubmVscyBpdCBpbnRv'
    'IGl0c2VsZi4KICAgIGlmIEFDVElWRS5nZXQoJ3RyYW5zcG9ydF9hZGRyZXNzJyk6CiAgICAgICAgaW5zaWRlKFsnaXAnLCdy'
    'dWxlJywnYWRkJywncHJpb3JpdHknLCc4OScsJ3RvJyxBQ1RJVkVbJ3RyYW5zcG9ydF9hZGRyZXNzJ10rJy8zMicsCiAgICAg'
    'ICAgICAgICAgICAnaXBwcm90bycsJ3RjcCcsJ2Rwb3J0JyxzdHIoQUNUSVZFWyd0cmFuc3BvcnRfcG9ydCddKSwnbG9va3Vw'
    'JywnbWFpbiddKQogICAgY29tbWFuZChbJ2lwJywgJ3JvdXRlJywgJ2FkZCcsICd0YWJsZScsIHN0cihUQUJMRSksICdkZWZh'
    'dWx0JywgJ3ZpYScsIHJvdXRlWydnYXRld2F5J10sICdkZXYnLCByb3V0ZVsnZGV2J11dKQogICAgZm9yIGFkZHJlc3MgaW4g'
    'RU5EUE9JTlRTOgogICAgICAgIGNvbW1hbmQoWydpcCcsICdydWxlJywgJ2FkZCcsICdwcmlvcml0eScsIHN0cihQUklPUklU'
    'WSksICdmcm9tJywgQ0xJRU5UKycvMzInLAogICAgICAgICAgICAgICAgICd0bycsIGFkZHJlc3MrJy8zMicsICdsb29rdXAn'
    'LCBzdHIoVEFCTEUpXSkKICAgIHJ1bGVzID0gaG9zdF9ydWxlcyhyb3V0ZVsnZGV2J10sIHByZXZpb3VzX2ZvcndhcmQ9b2xk'
    'X2ZvcndhcmQgPT0gJzEnKQogICAgY29tbWFuZChbJ25mdCcsICctYycsICctZicsICctJ10sIGRhdGE9cnVsZXMpCiAgICBj'
    'b21tYW5kKFsnbmZ0JywgJy1mJywgJy0nXSwgZGF0YT1ydWxlcykKICAgICMgUGVyLWludGVyZmFjZSBmb3J3YXJkaW5nIGF2'
    'b2lkcyBpcF9mb3J3YXJkJ3MgZ2xvYmFsIGRlZmF1bHRzIHJlc2V0LgogICAgKFBhdGgoJy9wcm9jL3N5cy9uZXQvaXB2NC9j'
    'b25mJykvSE9TVC8nZm9yd2FyZGluZycpLndyaXRlX3RleHQoJzFcbicpCiAgICB1cGxpbmsud3JpdGVfdGV4dCgnMVxuJykK'
    'CgpkZWYgY2xlYW51cCgpOgogICAgY2xlYW51cF9mdWxsKCkKICAgICMgQW4gdW5vd25lZCBuYW1lc3BhY2UvdGFibGUgbXVz'
    'dCBuZXZlciBiZSBkZWxldGVkIGJ5IGEgZ2VuZXJpYyBjbGVhbnVwIGNhbGwuCiAgICBpZiBub3QgKFJPT1QvJ25ldHdvcmsu'
    'anNvbicpLmV4aXN0cygpOgogICAgICAgIHJldHVybgogICAgZGF0YSA9IGpzb24ubG9hZHMoKFJPT1QvJ25ldHdvcmsuanNv'
    'bicpLnJlYWRfdGV4dCgpKQogICAgY29tbWFuZChbJ25mdCcsICdkZWxldGUnLCAndGFibGUnLCAnaW5ldCcsIE5GVF0sIGNo'
    'ZWNrPUZhbHNlKQogICAgZm9yIGFkZHJlc3MgaW4gKCpFTkRQT0lOVFMsICpMRUdBQ1lfRU5EUE9JTlRTKToKICAgICAgICBj'
    'b21tYW5kKFsnaXAnLCAncnVsZScsICdkZWwnLCAncHJpb3JpdHknLCBzdHIoUFJJT1JJVFkpLCAnZnJvbScsIENMSUVOVCsn'
    'LzMyJywKICAgICAgICAgICAgICAgICAndG8nLCBhZGRyZXNzKycvMzInLCAnbG9va3VwJywgc3RyKFRBQkxFKV0sIGNoZWNr'
    'PUZhbHNlKQogICAgZm9yIGFkZHJlc3MgaW4gZGF0YS5nZXQoJ21lYXN1cmVtZW50X2lwcycsIFtdKToKICAgICAgICBpZiBp'
    'cGFkZHJlc3MuaXBfYWRkcmVzcyhhZGRyZXNzKS5pc19nbG9iYWw6CiAgICAgICAgICAgIGNvbW1hbmQoWydpcCcsICdydWxl'
    'JywgJ2RlbCcsICdwcmlvcml0eScsICcxMTEnLCAnZnJvbScsIENMSUVOVCsnLzMyJywgJ3RvJywgYWRkcmVzcysnLzMyJywg'
    'J2xvb2t1cCcsIHN0cihUQUJMRSldLCBjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsICdyb3V0ZScsICdmbHVzaCcs'
    'ICd0YWJsZScsIHN0cihUQUJMRSldLCBjaGVjaz1GYWxzZSkKICAgIGNvbW1hbmQoWydpcCcsICduZXRucycsICdkZWwnLCBO'
    'U10sIGNoZWNrPUZhbHNlKQogICAgY29tbWFuZChbJ2lwJywgJ2xpbmsnLCAnZGVsJywgSE9TVF0sIGNoZWNrPUZhbHNlKQog'
    'ICAgaWYgJ3VwbGlua19mb3J3YXJkJyBpbiBkYXRhOgogICAgICAgIHBhdGggPSBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQv'
    'Y29uZicpL2RhdGFbJ2ludGVyZmFjZSddLydmb3J3YXJkaW5nJwogICAgICAgIGlmIHBhdGguZXhpc3RzKCk6CiAgICAgICAg'
    'ICAgIHBhdGgud3JpdGVfdGV4dChkYXRhWyd1cGxpbmtfZm9yd2FyZCddKydcbicpCiAgICBlbGlmIGRhdGEuZ2V0KCdmb3J3'
    'YXJkJykgPT0gJzAnIGFuZCBQYXRoKCcvcHJvYy9zeXMvbmV0L2lwdjQvaXBfZm9yd2FyZCcpLnJlYWRfdGV4dCgpLnN0cmlw'
    'KCkgPT0gJzEnOgogICAgICAgIFBhdGgoJy9wcm9jL3N5cy9uZXQvaXB2NC9pcF9mb3J3YXJkJykud3JpdGVfdGV4dCgnMFxu'
    'JykKICAgIChQYXRoKCcvZXRjL25ldG5zJykvTlMvJ3Jlc29sdi5jb25mJykudW5saW5rKG1pc3Npbmdfb2s9VHJ1ZSkKICAg'
    'IChQYXRoKCcvZXRjL25ldG5zJykvTlMvJ25zc3dpdGNoLmNvbmYnKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQogICAgd2l0'
    'aCBjb250ZXh0bGliLnN1cHByZXNzKE9TRXJyb3IpOgogICAgICAgIChQYXRoKCcvZXRjL25ldG5zJykvTlMpLnJtZGlyKCkK'
    'ICAgIChST09ULyduZXR3b3JrLmpzb24nKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQoKCgoKZGVmIHRsc19yZXF1ZXN0KGFk'
    'ZHJlc3MsIHBhdGgsIGJvZHk9Tm9uZSwgY2xpZW50PUZhbHNlLCB0aW1lb3V0PTgsIGlkZW50aXR5PVNFUlZFUik6CiAgICBj'
    'b250ZXh0ID0gc3NsLmNyZWF0ZV9kZWZhdWx0X2NvbnRleHQoY2FkYXRhPVBJTk5FRF9DQSkKICAgIGlmIGNsaWVudDoKICAg'
    'ICAgICBjb250ZXh0LmxvYWRfY2VydF9jaGFpbihzdHIoUk9PVC8nY2xpZW50LnBlbScpLCBzdHIoUk9PVC8nY2xpZW50LWtl'
    'eS5wZW0nKSkKICAgIHNvY2sgPSBzb2NrZXQuY3JlYXRlX2Nvbm5lY3Rpb24oKGFkZHJlc3MsIDg0NDMpLCB0aW1lb3V0PXRp'
    'bWVvdXQpCiAgICB0cnk6CiAgICAgICAgdGxzID0gY29udGV4dC53cmFwX3NvY2tldChzb2NrLCBzZXJ2ZXJfaG9zdG5hbWU9'
    'aWRlbnRpdHkpCiAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICBzb2NrLmNsb3NlKCkKICAgICAgICByYWlzZQog'
    'ICAgY29ubmVjdGlvbiA9IGh0dHAuY2xpZW50LkhUVFBDb25uZWN0aW9uKGFkZHJlc3MsIDg0NDMsIHRpbWVvdXQ9dGltZW91'
    'dCkKICAgIGNvbm5lY3Rpb24uc29jayA9IHRscwogICAgZW5jb2RlZCA9IGpzb24uZHVtcHMoYm9keSwgc2VwYXJhdG9ycz0o'
    'JywnLCAnOicpKS5lbmNvZGUoKSBpZiBib2R5IGlzIG5vdCBOb25lIGVsc2UgTm9uZQogICAgdHJ5OgogICAgICAgIGNvbm5l'
    'Y3Rpb24ucmVxdWVzdCgnUE9TVCcgaWYgYm9keSBpcyBub3QgTm9uZSBlbHNlICdHRVQnLCBwYXRoLCBib2R5PWVuY29kZWQs'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgIGhlYWRlcnM9eydDb250ZW50LVR5cGUnOiAnYXBwbGljYXRpb24vanNvbics'
    'ICdDb25uZWN0aW9uJzogJ2Nsb3NlJ30pCiAgICAgICAgcmVzcG9uc2UgPSBjb25uZWN0aW9uLmdldHJlc3BvbnNlKCkKICAg'
    'ICAgICByYXcgPSByZXNwb25zZS5yZWFkKDIwMDAxKQogICAgICAgIGlmIHJlc3BvbnNlLnN0YXR1cyAhPSAyMDAgb3IgbGVu'
    'KHJhdykgPiAyMDAwMDoKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdyZXF1ZXN0X3JlamVjdGVkJykKICAgICAg'
    'ICByZXR1cm4ganNvbi5sb2FkcyhyYXcpCiAgICBmaW5hbGx5OgogICAgICAgIGNvbm5lY3Rpb24uY2xvc2UoKQoKCmRlZiBl'
    'bnJvbGwoKToKICAgIHRva2VuID0gKFJPT1QvJ3Rva2VuJykucmVhZF90ZXh0KCkuc3RyaXAoKQogICAgaWYgbm90IHJlLmZ1'
    'bGxtYXRjaChUT0tFTl9QQVRURVJOLCB0b2tlbik6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnZhbGlkX3Rva2Vu'
    'JykKICAgIHRyeToKICAgICAgICBjYWNoZWQgPSBqc29uLmxvYWRzKChST09ULydwcm9maWxlLmpzb24nKS5yZWFkX3RleHQo'
    'KSkKICAgICAgICBpZiAoY2FjaGVkLmdldCgnY2EnKSA9PSBQSU5ORURfQ0EgYW5kIGNhY2hlZC5nZXQoJ3NlcnZlcicpID09'
    'IFNFUlZFUiBhbmQKICAgICAgICAgICAgcmUuZnVsbG1hdGNoKHInZGV2aWNlLVthLWYwLTldezI0fScsIGNhY2hlZC5nZXQo'
    'J2lkZW50aXR5JywgJycpKSBhbmQKICAgICAgICAgICAgY2FjaGVkLmdldCgnZW5kcG9pbnQnKSBpbiBFTkRQT0lOVFMgYW5k'
    'IGNhY2hlZC5nZXQoJ3BoeXNpY2FsX25ldHdvcmsnKSBhbmQKICAgICAgICAgICAgY29tbWFuZChbJ29wZW5zc2wnLCAneDUw'
    'OScsICctaW4nLCBST09ULydjbGllbnQucGVtJywgJy1jaGVja2VuZCcsIHN0cig3Kjg2NDAwKSwgJy1ub291dCddLCBjaGVj'
    'az1GYWxzZSkucmV0dXJuY29kZSA9PSAwKToKICAgICAgICAgICAgY29udGV4dCA9IHNzbC5TU0xDb250ZXh0KHNzbC5QUk9U'
    'T0NPTF9UTFNfQ0xJRU5UKQogICAgICAgICAgICBjb250ZXh0LmxvYWRfY2VydF9jaGFpbihzdHIoUk9PVC8nY2xpZW50LnBl'
    'bScpLCBzdHIoUk9PVC8nY2xpZW50LWtleS5wZW0nKSkKICAgICAgICAgICAgcm91dGUgPSBwaHlzaWNhbF9yb3V0ZSgpCiAg'
    'ICAgICAgICAgIGN1cnJlbnQgPSBoYXNobGliLnNoYTI1Nihqc29uLmR1bXBzKHtrZXk6IHJvdXRlLmdldChrZXkpIGZvciBr'
    'ZXkgaW4gKCdkZXYnLCAnZ2F0ZXdheScsICdwcmVmc3JjJyl9LCBzb3J0X2tleXM9VHJ1ZSkuZW5jb2RlKCkpLmhleGRpZ2Vz'
    'dCgpCiAgICAgICAgICAgIGFkZHJlc3MgPSBjYWNoZWRbJ2VuZHBvaW50J10gaWYgY2FjaGVkLmdldCgncGh5c2ljYWxfbmV0'
    'd29yaycpID09IGN1cnJlbnQgZWxzZSBTRVJWRVIKICAgICAgICAgICAgcmV0dXJuIGNhY2hlZFsnaWRlbnRpdHknXSwgYWRk'
    'cmVzcwogICAgZXhjZXB0IChPU0Vycm9yLCBWYWx1ZUVycm9yLCBzc2wuU1NMRXJyb3IpOgogICAgICAgIHBhc3MKICAgIHN0'
    'YWdlKCd0b2tlbicsICfQn9C+0LvRg9GH0LDRjiDRgdC10YDRgtC40YTQuNC60LDRgiDQtNC70Y8g0Y3RgtC+0LPQviDRg9GB'
    '0YLRgNC+0LnRgdGC0LLQsC4nLCAyNSkKICAgIGlmIG5vdCAoUk9PVC8nY2xpZW50LWtleS5wZW0nKS5leGlzdHMoKToKICAg'
    'ICAgICBjb21tYW5kKFsnb3BlbnNzbCcsICdnZW5wa2V5JywgJy1hbGdvcml0aG0nLCAnUlNBJywgJy1wa2V5b3B0JywgJ3Jz'
    'YV9rZXlnZW5fYml0czozMDcyJywKICAgICAgICAgICAgICAgICAnLW91dCcsIFJPT1QvJ2NsaWVudC1rZXkucGVtJ10sIHRp'
    'bWVvdXQ9MzApCiAgICAgICAgKFJPT1QvJ2NsaWVudC1rZXkucGVtJykuY2htb2QoMG82MDApCiAgICBpZiBub3QgKFJPT1Qv'
    'J2RldmljZScpLmV4aXN0cygpOgogICAgICAgIHdyaXRlKFJPT1QvJ2RldmljZScsIHNlY3JldHMudG9rZW5faGV4KDE2KSkK'
    'ICAgIGNvbW1hbmQoWydvcGVuc3NsJywgJ3JlcScsICctbmV3JywgJy1rZXknLCBST09ULydjbGllbnQta2V5LnBlbScsICct'
    'c3ViaicsICcvQ049ZXZnZW5pdW0tZGV2aWNlJywKICAgICAgICAgICAgICctb3V0JywgUk9PVC8ncmVxdWVzdC5wZW0nXSkK'
    'ICAgIHBheWxvYWQgPSB7J3Rva2VuJzogdG9rZW4sICdkZXZpY2UnOiAoUk9PVC8nZGV2aWNlJykucmVhZF90ZXh0KCkuc3Ry'
    'aXAoKSwgJ2Nzcic6IChST09ULydyZXF1ZXN0LnBlbScpLnJlYWRfdGV4dCgpfQogICAgbGFzdCA9IE5vbmUKICAgIGZvciBh'
    'ZGRyZXNzIGluIChTRVJWRVIsKToKICAgICAgICB0cnk6CiAgICAgICAgICAgIHdpdGggbmFtZXNwYWNlKCk6CiAgICAgICAg'
    'ICAgICAgICByZXBseSA9IHRsc19yZXF1ZXN0KGFkZHJlc3MsICcvZW5yb2xsJywgcGF5bG9hZCwgdGltZW91dD02KQogICAg'
    'ICAgICAgICBwcm9maWxlID0gcmVwbHkuZ2V0KCdwcm9maWxlJywge30pCiAgICAgICAgICAgIGlmIHJlcGx5LmdldCgnb2sn'
    'KSBpcyBub3QgVHJ1ZSBvciBwcm9maWxlLmdldCgnY2EnKSAhPSBQSU5ORURfQ0Egb3IgcHJvZmlsZS5nZXQoJ3NlcnZlcicp'
    'ICE9IFNFUlZFUjoKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignaW52YWxpZF9wcm9maWxlJykKICAgICAg'
    'ICAgICAgaWYgbm90IHJlLmZ1bGxtYXRjaChyJ2RldmljZS1bYS1mMC05XXsyNH0nLCBwcm9maWxlLmdldCgnaWRlbnRpdHkn'
    'LCAnJykpOgogICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnZhbGlkX2lkZW50aXR5JykKICAgICAgICAg'
    'ICAgd3JpdGUoUk9PVC8nY2xpZW50LnBlbScsIHByb2ZpbGVbJ2NlcnRpZmljYXRlJ10pCiAgICAgICAgICAgIHdyaXRlKFJP'
    'T1QvJ2NhLnBlbScsIFBJTk5FRF9DQSkKICAgICAgICAgICAgd3JpdGUoUk9PVC8neDUwOScvJ2NsaWVudC5wZW0nLCBwcm9m'
    'aWxlWydjZXJ0aWZpY2F0ZSddKQogICAgICAgICAgICB3cml0ZShST09ULyd4NTA5Y2EnLydjYS5wZW0nLCBQSU5ORURfQ0Ep'
    'CiAgICAgICAgICAgIHdyaXRlKFJPT1QvJ3ByaXZhdGUnLydjbGllbnQta2V5LnBlbScsIChST09ULydjbGllbnQta2V5LnBl'
    'bScpLnJlYWRfdGV4dCgpKQogICAgICAgICAgICBjb21tYW5kKFsnb3BlbnNzbCcsICd2ZXJpZnknLCAnLXB1cnBvc2UnLCAn'
    'c3NsY2xpZW50JywgJy1DQWZpbGUnLCBST09ULydjYS5wZW0nLCBST09ULydjbGllbnQucGVtJ10pCiAgICAgICAgICAgIGN0'
    'eCA9IHNzbC5TU0xDb250ZXh0KHNzbC5QUk9UT0NPTF9UTFNfQ0xJRU5UKQogICAgICAgICAgICBjdHgubG9hZF9jZXJ0X2No'
    'YWluKHN0cihST09ULydjbGllbnQucGVtJyksIHN0cihST09ULydjbGllbnQta2V5LnBlbScpKQogICAgICAgICAgICByb3V0'
    'ZSA9IHBoeXNpY2FsX3JvdXRlKCkKICAgICAgICAgICAgZmluZ2VycHJpbnQgPSBoYXNobGliLnNoYTI1Nihqc29uLmR1bXBz'
    'KHtrZXk6IHJvdXRlLmdldChrZXkpIGZvciBrZXkgaW4gKCdkZXYnLCAnZ2F0ZXdheScsICdwcmVmc3JjJyl9LCBzb3J0X2tl'
    'eXM9VHJ1ZSkuZW5jb2RlKCkpLmhleGRpZ2VzdCgpCiAgICAgICAgICAgIHdyaXRlKFJPT1QvJ3Byb2ZpbGUuanNvbicsIGpz'
    'b24uZHVtcHMoeyoqcHJvZmlsZSwgJ2VuZHBvaW50JzogYWRkcmVzcywgJ3BoeXNpY2FsX25ldHdvcmsnOiBmaW5nZXJwcmlu'
    'dH0pKQogICAgICAgICAgICByZXR1cm4gcHJvZmlsZVsnaWRlbnRpdHknXSwgYWRkcmVzcwogICAgICAgIGV4Y2VwdCAoT1NF'
    'cnJvciwgc3NsLlNTTEVycm9yLCBSdW50aW1lRXJyb3IpIGFzIGV4YzoKICAgICAgICAgICAgbGFzdCA9IGV4YwogICAgcmFp'
    'c2UgUnVudGltZUVycm9yKCdlbnJvbGxtZW50X3VuYXZhaWxhYmxlJykgZnJvbSBsYXN0CgoKZGVmIGRhZW1vbl9jb25maWdz'
    'KGlkZW50aXR5LCBhZGRyZXNzKToKICAgIFJVTlRJTUUubWtkaXIobW9kZT0wbzcwMCwgcGFyZW50cz1UcnVlLCBleGlzdF9v'
    'az1UcnVlKQogICAgaW5jbHVkZXMgPSAnXG4nLmpvaW4oJ2luY2x1ZGUgJytzdHIocCkgZm9yIHBhdHRlcm4gaW4gKCcvZXRj'
    'L3N0cm9uZ3N3YW4uZC9jaGFyb24vKi5jb25mJywgJy9ldGMvc3Ryb25nc3dhbi9zdHJvbmdzd2FuLmQvY2hhcm9uLyouY29u'
    'ZicpCiAgICAgICAgICAgICAgICAgICAgICAgICBmb3IgcCBpbiBQYXRoKCcvJykuZ2xvYihwYXR0ZXJuLmxzdHJpcCgnLycp'
    'KSkKICAgIHdyaXRlKFJPT1QvJ3N0cm9uZ3N3YW4uY29uZicsIGYnJydjaGFyb24ge3sKIGxvYWRfbW9kdWxhciA9IHllcwog'
    'aW5zdGFsbF9yb3V0ZXMgPSB5ZXMKIHJvdXRpbmdfdGFibGUgPSA1MTgyMgogcm91dGluZ190YWJsZV9wcmlvID0gMTAwCiBw'
    'bHVnaW5zIHt7CntpbmNsdWRlc30KICB2aWNpIHt7IHNvY2tldCA9IHVuaXg6Ly97UlVOVElNRX0vY2hhcm9uLnZpY2kgfX0K'
    'ICByZXNvbHZlIHt7IGxvYWQgPSBubyB9fQogIGtlcm5lbC1saWJpcHNlYyB7eyBsb2FkID0gbm8gfX0KIH19Cn19CmNoYXJv'
    'bi1zeXN0ZW1kIHt7IGpvdXJuYWwge3sgZGVmYXVsdCA9IDA7IGlrZSA9IDEgfX0gfX0KJycnKQogICAgIyBBYnNvbHV0ZSBj'
    'cmVkZW50aWFscyBhcmUgbG9jYWwgdG8gdGhpcyBkZXZpY2UsIG5vdCBzaGFyZWQgYnkgdGhlIGFjY291bnQgdG9rZW4uCiAg'
    'ICB3cml0ZShST09ULydjb25uZWN0aW9uLmNvbmYnLCBmJycnY29ubmVjdGlvbnMge3sKIHtMQVlPVVQuaWtlfSB7ewogIHZl'
    'cnNpb24gPSAyCiAgcmVtb3RlX2FkZHJzID0ge2FkZHJlc3N9CiAgcmVtb3RlX3BvcnQgPSB7QUNUSVZFWydwb3J0J119CiAg'
    'bG9jYWxfcG9ydCA9IDQ1MDAKICB2aXBzID0gMC4wLjAuMAogIHByb3Bvc2FscyA9IGFlczI1NmdjbTE2LXByZnNoYTM4NC1l'
    'Y3AzODQKICBlbmNhcCA9IHllcwogIGZyYWdtZW50YXRpb24gPSB5ZXMKICBtb2Jpa2UgPSB5ZXMKICBkcGRfZGVsYXkgPSAx'
    'NXMKICBsb2NhbCB7eyBhdXRoID0gZWFwLXRsczsgaWQgPSB7aWRlbnRpdHl9OyBlYXBfaWQgPSB7aWRlbnRpdHl9OyBjZXJ0'
    'cyA9IHtST09UfS9jbGllbnQucGVtIH19CiAgcmVtb3RlIHt7IGF1dGggPSBwdWJrZXk7IGlkID0ge0FDVElWRVsnaWRlbnRp'
    'dHknXX07IGNhY2VydHMgPSB7Uk9PVH0vY2EucGVtIH19CiAgY2hpbGRyZW4ge3sKICAge0xBWU9VVC5pa2V9LW5ldCB7ewog'
    'ICAgbG9jYWxfdHMgPSBkeW5hbWljCiAgICByZW1vdGVfdHMgPSAwLjAuMC4wLzAKICAgIHJlcWlkID0ge1JFUUlEfQogICAg'
    'ZXNwX3Byb3Bvc2FscyA9IGNoYWNoYTIwcG9seTEzMDUKICAgIGRwZF9hY3Rpb24gPSBjbGVhcgogICAgc3RhcnRfYWN0aW9u'
    'ID0gbm9uZQogICB9fQogIH19CiB9fQp9fQpzZWNyZXRzIHt7IHByaXZhdGUtY2xpZW50IHt7IGZpbGUgPSB7Uk9PVH0vY2xp'
    'ZW50LWtleS5wZW0gfX0gfX0KJycnKQogICAgIyBTdHJvbmdTd2FuIGNvbmZpZyB1c2VzIG5ld2xpbmVzLCBub3Qgc2VtaWNv'
    'bG9uIHNlcGFyYXRvcnMgKG5vcm1hbGl6ZSBjb21wYWN0IGJsb2NrcykuCiAgICBmb3IgbmFtZSBpbiAoJ3N0cm9uZ3N3YW4u'
    'Y29uZicsICdjb25uZWN0aW9uLmNvbmYnKToKICAgICAgICBwYXRoID0gUk9PVC9uYW1lCiAgICAgICAgcGF0aC53cml0ZV90'
    'ZXh0KHBhdGgucmVhZF90ZXh0KCkucmVwbGFjZSgnOyAnLCAnXG4nKS5yZXBsYWNlKCd7ICcsICd7XG4nKS5yZXBsYWNlKCcg'
    'fScsICdcbn0nKSkKICAgIHJ1bGVzID0gZicnJ3RhYmxlIGluZXQge05BTUVTUEFDRV9HVUFSRH0ge3sKIGNoYWluIG91dHB1'
    'dCB7ewogIHR5cGUgZmlsdGVyIGhvb2sgb3V0cHV0IHByaW9yaXR5IC0xMDsgcG9saWN5IGRyb3A7CiAgb2lmbmFtZSAibG8i'
    'IGFjY2VwdAogIGlwIGRhZGRyIDEyNy4wLjAuMSB1ZHAgZHBvcnQgMjQ1NzMgYWNjZXB0CiAgb2lmbmFtZSAie0ZVTExfUEVF'
    'Un0iIGlwIGRhZGRyIDE3Mi4yOS4yNDcuMSBtZXRhIGw0cHJvdG8ge3sgdGNwLCB1ZHAgfX0gdGggc3BvcnQgNTMgYWNjZXB0'
    'CiAgaXAgZGFkZHIge2FkZHJlc3N9IHVkcCBkcG9ydCB7QUNUSVZFWydwb3J0J119IGFjY2VwdAogIGlwIGRhZGRyIDM4LjE4'
    'MC4xNjQuNjcgdGNwIGRwb3J0IHt7IDI0NTcxLCAyNDU3OCB9fSBhY2NlcHQKICBpcCBkYWRkciAxOTUuMjA5LjIxMS4xNjMg'
    'dGNwIGRwb3J0IDI0NTc5IGFjY2VwdAogIG1ldGEgc2t1aWQgMCBpcCBkYWRkciB7YWRkcmVzc30gdGNwIGRwb3J0IDg0NDMg'
    'YWNjZXB0CiAgbWV0YSBuZnByb3RvIGlwdjQgaXBzZWMgb3V0IHJlcWlkIHtSRVFJRH0gYWNjZXB0CiB9fQogY2hhaW4gZm9y'
    'd2FyZCB7eyB0eXBlIGZpbHRlciBob29rIGZvcndhcmQgcHJpb3JpdHkgLTEwOyBwb2xpY3kgZHJvcDsgfX0KfX0nJycKICAg'
    'IGluc2lkZShbJ25mdCcsICctYycsICctZicsICctJ10sIGRhdGE9cnVsZXMpCiAgICBpbnNpZGUoWyduZnQnLCAnLWYnLCAn'
    'LSddLCBkYXRhPXJ1bGVzKQoKCmRlZiBzd2FuX2NvbW1hbmQoKmFyZ3MpOgogICAgcmV0dXJuIFsnaXAnLCAnbmV0bnMnLCAn'
    'ZXhlYycsIE5TLCAnc3dhbmN0bCcsICphcmdzLCAnLS11cmknLCAndW5peDovLycgKyBzdHIoUlVOVElNRSAvICdjaGFyb24u'
    'dmljaScpXQoKCmRlZiBzd2FuKCphcmdzLCB0aW1lb3V0PTE1LCBjaGVjaz1UcnVlKToKICAgIHJldHVybiBjb21tYW5kKHN3'
    'YW5fY29tbWFuZCgqYXJncyksIHRpbWVvdXQ9dGltZW91dCwgY2hlY2s9Y2hlY2spCgoKZGVmIGluaXRpYXRlX2lrZSh0aW1l'
    'b3V0PTM1KToKICAgICMgS2lsbE1vZGU9bWl4ZWQgZGVsaXZlcnMgU0lHVEVSTSB0byB0aGlzIHdvcmtlciBmaXJzdC4gRG8g'
    'bm90IHNwZW5kIHRoZQogICAgIyBlbnRpcmUgaGFuZHNoYWtlIGRlYWRsaW5lIGluIHN3YW5jdGwgYWZ0ZXIgdGhlIHdvcmtl'
    'ciBoYXMgYmVlbiBzdG9wcGVkLgogICAgaWYgU1RPUDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2NhbmNlbGxlZCcp'
    'CiAgICBhcmdzID0gc3dhbl9jb21tYW5kKCctLWluaXRpYXRlJywgJy0tY2hpbGQnLCBMQVlPVVQuaWtlICsgJy1uZXQnKQog'
    'ICAgZGVhZGxpbmUgPSB0aW1lLm1vbm90b25pYygpICsgdGltZW91dAogICAgcmVxdWVzdCA9IHN1YnByb2Nlc3MuUG9wZW4o'
    'YXJncywgc3RkaW49c3VicHJvY2Vzcy5ERVZOVUxMLCBzdGRvdXQ9c3VicHJvY2Vzcy5ERVZOVUxMLCBzdGRlcnI9c3VicHJv'
    'Y2Vzcy5ERVZOVUxMKQogICAgdHJ5OgogICAgICAgIHdoaWxlIG5vdCBTVE9QOgogICAgICAgICAgICByZW1haW5pbmcgPSBk'
    'ZWFkbGluZSAtIHRpbWUubW9ub3RvbmljKCkKICAgICAgICAgICAgaWYgcmVtYWluaW5nIDw9IDA6CiAgICAgICAgICAgICAg'
    'ICByYWlzZSBzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKGFyZ3MsIHRpbWVvdXQpCiAgICAgICAgICAgIHRyeToKICAgICAg'
    'ICAgICAgICAgIHJlc3VsdCA9IHJlcXVlc3Qud2FpdCh0aW1lb3V0PW1pbihyZW1haW5pbmcsIDAuMikpCiAgICAgICAgICAg'
    'IGV4Y2VwdCBzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkOgogICAgICAgICAgICAgICAgY29udGludWUKICAgICAgICAgICAg'
    'aWYgU1RPUDoKICAgICAgICAgICAgICAgIGJyZWFrCiAgICAgICAgICAgIGlmIHJlc3VsdDoKICAgICAgICAgICAgICAgIHJh'
    'aXNlIFJ1bnRpbWVFcnJvcignY29tbWFuZF9mYWlsZWQnKQogICAgICAgICAgICByZXR1cm4KICAgICAgICByYWlzZSBSdW50'
    'aW1lRXJyb3IoJ2NhbmNlbGxlZCcpCiAgICBmaW5hbGx5OgogICAgICAgICMgT25seSB0aGUgc3luY2hyb25vdXMgcmVxdWVz'
    'dCBpcyBvd25lZCBoZXJlLiBzdGFydF9jYW5kaWRhdGUoKQogICAgICAgICMgb3ducyBjaGFyb24sIGFuZCB0aGUgd29ya2Vy'
    'IHJldGFpbnMgdGhlIGd1YXJkIGR1cmluZyBpdHMgY2xlYW51cC4KICAgICAgICBzdG9wX3Byb2Nlc3MocmVxdWVzdCwgZ3Jh'
    'Y2U9MSkKCgpkZWYgaW5zdGFsbGVkKCk6CiAgICB0cnk6CiAgICAgICAgcmVzdWx0ID0gc3dhbignLS1saXN0LXNhcycsICct'
    'LXJhdycsIHRpbWVvdXQ9MywgY2hlY2s9RmFsc2UpCiAgICAgICAgcmV0dXJuIHJlc3VsdC5yZXR1cm5jb2RlID09IDAgYW5k'
    'ICdzdGF0ZT1FU1RBQkxJU0hFRCcgaW4gcmVzdWx0LnN0ZG91dCBhbmQgJ3N0YXRlPUlOU1RBTExFRCcgaW4gcmVzdWx0LnN0'
    'ZG91dAogICAgZXhjZXB0IChPU0Vycm9yLCBzdWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKToKICAgICAgICByZXR1cm4gRmFs'
    'c2UKCgpkZWYgaGVhbHRoKCk6CiAgICB3aXRoIG5hbWVzcGFjZSgpOgogICAgICAgIHJldHVybiB0bHNfcmVxdWVzdChIRUFM'
    'VEgsICcvaGVhbHRoJywgY2xpZW50PVRydWUsIGlkZW50aXR5PUFDVElWRVsnaWRlbnRpdHknXSwgdGltZW91dD0zKS5nZXQo'
    'J3NlcnZpY2UnKSBpbiAoJ2V2Z2VuaXVtLXZwbicsICdldmdlbml1bS1zdGFyZml2ZScpCgoKZGVmIGRvd25sb2FkKHNpemU9'
    'MTA0ODU3Nik6CiAgICAjIEEgYm91bmRlZCBpbnRlZ3JpdHkgY2hlY2ssIG5vdCBhIGNsYWltIHRvIGhhdmUgbWVhc3VyZWQg'
    'dGhlIElTUCdzIG1heGltdW0gcmF0ZS4KICAgICMgUHJvdG9jb2wgdjEgdXNlcyB0aGlzIGZpeGVkIHNlZWQgb24gZGVwbG95'
    'ZWQgY29sbGVjdG9ycyBhbmQgZWFybGllciBjbGllbnRzLgogICAgYmxvY2sgPSBoYXNobGliLnNoYWtlXzI1NihiJ2V2Z2Vu'
    'aXVtLXN0YXJmaXZlLWludGVncml0eS12MScpLmRpZ2VzdCg2NTUzNikKICAgIGV4cGVjdGVkID0gaGFzaGxpYi5zaGEyNTYo'
    'KGJsb2NrKihzaXplLy9sZW4oYmxvY2spKzEpKVs6c2l6ZV0pLmhleGRpZ2VzdCgpCiAgICBjb250ZXh0ID0gc3NsLmNyZWF0'
    'ZV9kZWZhdWx0X2NvbnRleHQoY2FkYXRhPVBJTk5FRF9DQSkKICAgIGNvbnRleHQubG9hZF9jZXJ0X2NoYWluKHN0cihST09U'
    'LydjbGllbnQucGVtJyksIHN0cihST09ULydjbGllbnQta2V5LnBlbScpKQogICAgd2l0aCBuYW1lc3BhY2UoKToKICAgICAg'
    'ICBzb2NrID0gc29ja2V0LmNyZWF0ZV9jb25uZWN0aW9uKChIRUFMVEgsIDg0NDMpLCB0aW1lb3V0PTEwKQogICAgICAgIHRs'
    'cyA9IGNvbnRleHQud3JhcF9zb2NrZXQoc29jaywgc2VydmVyX2hvc3RuYW1lPUFDVElWRVsnaWRlbnRpdHknXSkKICAgICAg'
    'ICBjb25uZWN0aW9uID0gaHR0cC5jbGllbnQuSFRUUENvbm5lY3Rpb24oSEVBTFRILCA4NDQzLCB0aW1lb3V0PTEwKTsgY29u'
    'bmVjdGlvbi5zb2NrID0gdGxzCiAgICAgICAgdHJ5OgogICAgICAgICAgICBzdGFydCA9IHRpbWUubW9ub3RvbmljKCkKICAg'
    'ICAgICAgICAgY29ubmVjdGlvbi5yZXF1ZXN0KCdHRVQnLCAnL2Jsb2I/c2l6ZT0nK3N0cihzaXplKSkKICAgICAgICAgICAg'
    'cmVzcG9uc2UgPSBjb25uZWN0aW9uLmdldHJlc3BvbnNlKCkKICAgICAgICAgICAgaWYgcmVzcG9uc2Uuc3RhdHVzICE9IDIw'
    'MDoKICAgICAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigndHJhbnNmZXJfaHR0cCcpCiAgICAgICAgICAgIGRpZ2Vz'
    'dCA9IGhhc2hsaWIuc2hhMjU2KCk7IHJlY2VpdmVkID0gMAogICAgICAgICAgICB3aGlsZSByZWNlaXZlZCA8IHNpemU6CiAg'
    'ICAgICAgICAgICAgICBkYXRhID0gcmVzcG9uc2UucmVhZChtaW4oNjU1MzYsIHNpemUtcmVjZWl2ZWQpKQogICAgICAgICAg'
    'ICAgICAgaWYgbm90IGRhdGE6CiAgICAgICAgICAgICAgICAgICAgYnJlYWsKICAgICAgICAgICAgICAgIGRpZ2VzdC51cGRh'
    'dGUoZGF0YSk7IHJlY2VpdmVkICs9IGxlbihkYXRhKQogICAgICAgICAgICBlbGFwc2VkID0gdGltZS5tb25vdG9uaWMoKS1z'
    'dGFydAogICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgIGNvbm5lY3Rpb24uY2xvc2UoKQogICAgaWYgcmVjZWl2ZWQgIT0g'
    'c2l6ZSBvciBkaWdlc3QuaGV4ZGlnZXN0KCkgIT0gZXhwZWN0ZWQ6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdpbnRl'
    'Z3JpdHlfZmFpbGVkJykKICAgIHJldHVybiB7J2J5dGVzJzogcmVjZWl2ZWQsICdkb3dubG9hZF9tYnBzJzogcm91bmQocmVj'
    'ZWl2ZWQqOC9lbGFwc2VkLzFlNiwgMiksCiAgICAgICAgICAgICdlbGFwc2VkX21zJzogcm91bmQoZWxhcHNlZCoxMDAwKSwg'
    'J2ludGVncml0eSc6IFRydWUsICdsaW1pdGVkX3NhbXBsZSc6IFRydWV9CgoKZGVmIGRldmljZV9zdGF0dXMoKToKICAgIHRy'
    'eToKICAgICAgICBpbmZvPWpzb24ubG9hZHMoKFJPT1QvJ2RldmljZS1pbmZvLmpzb24nKS5yZWFkX3RleHQoKSkKICAgICAg'
    'ICByZXR1cm4geydkZXZpY2VfbmFtZSc6aW5mby5nZXQoJ25hbWUnLCcnKSwnZGV2aWNlX251bWJlcic6aW5mby5nZXQoJ251'
    'bWJlcicpLAogICAgICAgICAgICAgICAgJ2RldmljZV9uYW1lX3BlbmRpbmcnOmJvb2woaW5mby5nZXQoJ3BlbmRpbmcnKSBv'
    'ciBpbmZvLmdldCgnc3luY19lcnJvcicpKX0KICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yKTpyZXR1cm4geydkZXZp'
    'Y2VfbmFtZSc6JycsJ2RldmljZV9udW1iZXInOk5vbmUsJ2RldmljZV9uYW1lX3BlbmRpbmcnOkZhbHNlfQoKCmRlZiBzeW5j'
    'X2RldmljZV9uYW1lKG5hbWU9Tm9uZSk6CiAgICBpbXBvcnQgdW5pY29kZWRhdGEKICAgIGlmIG5vdCB0b2tlbl9zdGF0dXMo'
    'KVsnaGFzX3Rva2VuJ106cmFpc2UgVmFsdWVFcnJvcign0KHQvdCw0YfQsNC70LAg0L/QvtC00YLQstC10YDQtNC40YLQtSDR'
    'gtC+0LrQtdC9INC60LvQuNC10L3RgtCwLicpCiAgICBpZiBuYW1lIGlzIG5vdCBOb25lOgogICAgICAgIG5hbWU9dW5pY29k'
    'ZWRhdGEubm9ybWFsaXplKCdORkMnLHN0cihuYW1lKSkuc3RyaXAoKQogICAgICAgIGlmIG5vdCAxPD1sZW4obmFtZSk8PTY0'
    'IG9yIGFueSh1bmljb2RlZGF0YS5jYXRlZ29yeShjKS5zdGFydHN3aXRoKCdDJykgZm9yIGMgaW4gbmFtZSk6CiAgICAgICAg'
    'ICAgIHJhaXNlIFZhbHVlRXJyb3IoJ9CY0LzRjyDQtNC+0LvQttC90L4g0YHQvtC00LXRgNC20LDRgtGMINC+0YIgMSDQtNC+'
    'IDY0INC+0LHRi9GH0L3Ri9GFINGB0LjQvNCy0L7Qu9C+0LIuJykKICAgIGlmIG5vdCAoUk9PVC8nZGV2aWNlJykuZXhpc3Rz'
    'KCk6d3JpdGUoUk9PVC8nZGV2aWNlJyxzZWNyZXRzLnRva2VuX2hleCgxNikpCiAgICB0cnk6aW5mbz1qc29uLmxvYWRzKChS'
    'T09ULydkZXZpY2UtaW5mby5qc29uJykucmVhZF90ZXh0KCkpCiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcik6aW5m'
    'bz17fQogICAgaWYgbmFtZSBpcyBub3QgTm9uZTppbmZvLnVwZGF0ZShuYW1lPW5hbWUscGVuZGluZz1UcnVlKQogICAgcGF5'
    'bG9hZD17J3Rva2VuJzooUk9PVC8ndG9rZW4nKS5yZWFkX3RleHQoKS5zdHJpcCgpLCdkZXZpY2UnOihST09ULydkZXZpY2Un'
    'KS5yZWFkX3RleHQoKS5zdHJpcCgpfQogICAgaWYgaW5mby5nZXQoJ3BlbmRpbmcnKTpwYXlsb2FkWyduYW1lJ109aW5mb1sn'
    'bmFtZSddCiAgICB0cnk6CiAgICAgICAgd2l0aCBuYW1lc3BhY2UoKSBpZiBQYXRoKCcvcnVuL25ldG5zLycrTlMpLmV4aXN0'
    'cygpIGVsc2UgY29udGV4dGxpYi5udWxsY29udGV4dCgpOgogICAgICAgICAgICByZXBseT10bHNfcmVxdWVzdChTRVJWRVIs'
    'Jy9kZXZpY2UnLHBheWxvYWQsdGltZW91dD01KQogICAgICAgIHZhbHVlPXJlcGx5WydkZXZpY2UnXTtudW1iZXI9aW50KHZh'
    'bHVlWydudW1iZXInXSkKICAgICAgICBpZiBub3QgaXNpbnN0YW5jZSh2YWx1ZVsnbmFtZSddLHN0cikgb3Igbm90IDE8PWxl'
    'bih2YWx1ZVsnbmFtZSddKTw9NjQgb3IgbnVtYmVyPDE6cmFpc2UgVmFsdWVFcnJvcignaW52YWxpZF9kZXZpY2VfbWV0YWRh'
    'dGEnKQogICAgICAgIGluZm89eyduYW1lJzp2YWx1ZVsnbmFtZSddLCdudW1iZXInOm51bWJlciwncGVuZGluZyc6RmFsc2Us'
    'J3N5bmNfZXJyb3InOkZhbHNlfQogICAgZXhjZXB0IChPU0Vycm9yLFJ1bnRpbWVFcnJvcixWYWx1ZUVycm9yLEtleUVycm9y'
    'LGh0dHAuY2xpZW50LkhUVFBFeGNlcHRpb24pOgogICAgICAgIGluZm9bJ3N5bmNfZXJyb3InXT1UcnVlCiAgICB3cml0ZShS'
    'T09ULydkZXZpY2UtaW5mby5qc29uJyxqc29uLmR1bXBzKGluZm8sZW5zdXJlX2FzY2lpPUZhbHNlKSkKICAgIHJldHVybiBk'
    'ZXZpY2Vfc3RhdHVzKCkKCgpkZWYgdG9rZW5fc3RhdHVzKCk6CiAgICB0cnk6CiAgICAgICAgdG9rZW4gPSAoUk9PVC8ndG9r'
    'ZW4nKS5yZWFkX3RleHQoKS5zdHJpcCgpCiAgICBleGNlcHQgRmlsZU5vdEZvdW5kRXJyb3I6CiAgICAgICAgdG9rZW4gPSAn'
    'JwogICAgdmFsaWQgPSByZS5mdWxsbWF0Y2goVE9LRU5fUEFUVEVSTiwgdG9rZW4pIGlzIG5vdCBOb25lCiAgICByZXR1cm4g'
    'eydoYXNfdG9rZW4nOiB2YWxpZCwKICAgICAgICAgICAgJ3Rva2VuX2hpbnQnOiAnRVZOMS3igKLigKLigKLigKIgwrcgSUQg'
    'JyArIGhhc2hsaWIuc2hhMjU2KHRva2VuLmVuY29kZSgpKS5oZXhkaWdlc3QoKVs6OF0gaWYgdmFsaWQgZWxzZSAnJ30KCgpk'
    'ZWYgc2F2ZV90b2tlbih0b2tlbik6CiAgICB0b2tlbiA9IHRva2VuLnN0cmlwKCkKICAgIGlmIG5vdCByZS5mdWxsbWF0Y2go'
    'VE9LRU5fUEFUVEVSTiwgdG9rZW4pOgogICAgICAgIHJhaXNlIFZhbHVlRXJyb3IoJ9Cd0YPQttC10L0g0YLQvtC60LXQvSDQ'
    'utC70LjQtdC90YLQsCDRhNC+0YDQvNCw0YLQsCBFVk4xLeKApicpCiAgICBST09ULm1rZGlyKG1vZGU9MG83MDAsIHBhcmVu'
    'dHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIG9sZCA9IChST09ULyd0b2tlbicpLnJlYWRfdGV4dCgpLnN0cmlwKCkgaWYg'
    'KFJPT1QvJ3Rva2VuJykuZXhpc3RzKCkgZWxzZSAnJwogICAgaWYgb2xkID09IHRva2VuOgogICAgICAgIHN5bmNfZGV2aWNl'
    'X25hbWUoKTtyZXR1cm4KICAgIGlmIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnaXMtYWN0aXZlJywgJy0tcXVpZXQnLCBVTklU'
    'XSwgY2hlY2s9RmFsc2UpLnJldHVybmNvZGUgPT0gMDoKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ9Ch0L3QsNGH0LDQ'
    'u9CwINC+0YLQutC70Y7Rh9C40YLQtSBWUE4t0YLRg9C90L3QtdC70Ywg0L/QtdGA0LXQtCDRgdC80LXQvdC+0Lkg0YLQvtC6'
    '0LXQvdCwLicpCiAgICAjIEEgZGlmZmVyZW50IGFjY291bnQgbmVlZHMgaXRzIG93biBkZXZpY2UgY3JlZGVudGlhbHMuIE5l'
    'dmVyIHJldXNlIGl0cyBjZXJ0aWZpY2F0ZS4KICAgIGZvciBuYW1lIGluICgnZGV2aWNlLWluZm8uanNvbicsICdkZXZpY2Un'
    'LCAnY2xpZW50LWtleS5wZW0nLCAnY2xpZW50LnBlbScsICdwcm9maWxlLmpzb24nLCAncmVxdWVzdC5wZW0nLAogICAgICAg'
    'ICAgICAgICAgICdwcml2YXRlL2NsaWVudC1rZXkucGVtJywgJ3g1MDkvY2xpZW50LnBlbScsICdyYW5raW5nLmpzb24nLCAn'
    'cmVjYWxpYnJhdGUnLCAnZXZlbnRzLmpzb24nLCAnc3VwcG9ydC1wcmV2aWV3Lmpzb24nKToKICAgICAgICAoUk9PVC9uYW1l'
    'KS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQogICAgd3JpdGUoUk9PVC8ndG9rZW4nLCB0b2tlbikKICAgIHN5bmNfZGV2aWNl'
    'X25hbWUoKQogICAgc3RhZ2UoJ29mZicsICfQotC+0LrQtdC9INGB0L7RhdGA0LDQvdGR0L0uINCd0LDQttC80LjRgtC1IMKr'
    '0J/QvtC00LrQu9GO0YfQuNGC0YzCuy4nLCAwLCBhY3RpdmU9RmFsc2UsIG1ldHJpY3M9e30pCgoKZGVmIHBhbmljX2VuYWJs'
    'ZWQoKToKICAgIHRyeTpyZXR1cm4ganNvbi5sb2FkcygoUk9PVC8ncGFuaWMuanNvbicpLnJlYWRfdGV4dCgpKS5nZXQoJ2Vu'
    'YWJsZWQnKSBpcyBUcnVlCiAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixBdHRyaWJ1dGVFcnJvcik6cmV0dXJuIEZh'
    'bHNlCgoKZGVmIHNldF9wYW5pYyhlbmFibGVkKToKICAgIGlmIHR5cGUoZW5hYmxlZCkgaXMgbm90IGJvb2w6cmFpc2UgVmFs'
    'dWVFcnJvcigncGFuaWMgZXhwZWN0cyBhIGJvb2xlYW4nKQogICAgd3JpdGUoUk9PVC8ncGFuaWMuanNvbicsanNvbi5kdW1w'
    'cyh7J2VuYWJsZWQnOmVuYWJsZWR9KSkKICAgIGlmIGVuYWJsZWQ6CiAgICAgICAgY29ubmVjdChyZXN0YXJ0PVRydWUpCiAg'
    'ICBlbHNlOgogICAgICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCdkaXNhYmxlJyxVTklUXSxjaGVjaz1GYWxzZSkKICAgICAg'
    'ICBpZiBjb21tYW5kKFsnc3lzdGVtY3RsJywnaXMtYWN0aXZlJywnLS1xdWlldCcsVU5JVF0sY2hlY2s9RmFsc2UpLnJldHVy'
    'bmNvZGU9PTA6CiAgICAgICAgICAgIGNvbm5lY3QocmVzdGFydD1UcnVlKQoKCmRlZiByZWNvdmVyeV9wYXVzZShzZWNvbmRz'
    'KToKICAgICMgS2VlcCBTSUdURVJNIHJlc3BvbnNpdmUgZXZlbiBkdXJpbmcgYW4gaW5kZWZpbml0ZWx5IGxvbmcgb3V0YWdl'
    'LgogICAgZm9yIF8gaW4gcmFuZ2UoaW50KHNlY29uZHMqMTApKToKICAgICAgICBpZiBTVE9QOnJldHVybgogICAgICAgIHRp'
    'bWUuc2xlZXAoLjEpCgoKZGVmIHJlY292ZXJ5X3JvdXRlKHJhbmssY3VycmVudCxzZWxlY3RlZCxwYW5pYz1GYWxzZSk6CiAg'
    'ICBpZiBwYW5pYyBvciBzZWxlY3RlZD09J2F1dG8nOgogICAgICAgIHJldHVybiByYW5rLm5leHRfYWZ0ZXIoY3VycmVudCkg'
    'b3IgbmV4dChpdGVyKHJhbmsuY2FuZGlkYXRlcygpKSxOb25lKQogICAgcmV0dXJuIGN1cnJlbnQKCgpkZWYgY29ubmVjdCh0'
    'b2tlbj0nJywgcmVwYWlyPUZhbHNlLCByZXN0YXJ0PUZhbHNlKToKICAgIFJPT1QubWtkaXIobW9kZT0wbzcwMCwgcGFyZW50'
    'cz1UcnVlLCBleGlzdF9vaz1UcnVlKQogICAgaWYgdG9rZW46CiAgICAgICAgc2F2ZV90b2tlbih0b2tlbikKICAgIGlmIG5v'
    'dCB0b2tlbl9zdGF0dXMoKVsnaGFzX3Rva2VuJ106CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcign0JLQstC10LTQuNGC0LUg'
    '0Lgg0L/QvtC00YLQstC10YDQtNC40YLQtSDRgtC+0LrQtdC9INC60LvQuNC10L3RgtCwLicpCiAgICBlbnN1cmVfZGVwZW5k'
    'ZW5jaWVzKCkKICAgIGlmIHJlcGFpcjoKICAgICAgICB3cml0ZShST09ULydyZWNhbGlicmF0ZScsICcxJykKICAgIHBhbmlj'
    'ID0gcGFuaWNfZW5hYmxlZCgpCiAgICB3cml0ZShVTklUX0RJUiAvIFVOSVQsIHVuaXRfdGV4dChMQVlPVVQsICd1bml0Jywg'
    'cGFuaWM9cGFuaWMpLCBtb2RlPTBvNjQ0KQogICAgd3JpdGUoVU5JVF9ESVIgLyBSRUNPVkVSWV9VTklULCB1bml0X3RleHQo'
    'TEFZT1VULCAncmVjb3ZlcnknKSwgbW9kZT0wbzY0NCkKICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnZGFlbW9uLXJlbG9h'
    'ZCddKQogICAgY29tbWFuZChbJ3N5c3RlbWN0bCcsICdlbmFibGUnLCBSRUNPVkVSWV9VTklUXSkKICAgIGlmIHBhbmljOgog'
    'ICAgICAgIGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAnZW5hYmxlJywgVU5JVF0pCiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywn'
    'cmVzZXQtZmFpbGVkJyxVTklUXSxjaGVjaz1GYWxzZSkKICAgIHN0YWdlKCdzdGFydGluZycgLCAn0JPQvtGC0L7QstC70Y4g'
    '0L/QvtC00LrQu9GO0YfQtdC90LjQtSDQsiDQrdGB0YLQvtC90LjRji4nLCAyLCBhY3RpdmU9RmFsc2UsIHJldHJ5PTAsIGVy'
    'cm9yX2NvZGU9JycpCiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywgJ3Jlc3RhcnQnIGlmIHJlcGFpciBvciByZXN0YXJ0IGVs'
    'c2UgJ3N0YXJ0JywgVU5JVF0pCiAgICBwcmludCgnVlBOINC30LDQv9GD0YHQutCw0LXRgtGB0Y8uJyxmbHVzaD1UcnVlKQoK'
    'CmRlZiBkaXNjb25uZWN0KCk6CiAgICBjb21tYW5kKFsnc3lzdGVtY3RsJywnZGlzYWJsZScsVU5JVF0sY2hlY2s9RmFsc2Up'
    'CiAgICBzdG9wcGVkID0gY29tbWFuZChbJ3N5c3RlbWN0bCcsICdzdG9wJywgVU5JVF0sIGNoZWNrPUZhbHNlLCB0aW1lb3V0'
    'PTI1KQogICAgaWYgc3RvcHBlZC5yZXR1cm5jb2RlOgogICAgICAgICMgQSBmaXJzdCBvciByZXBlYXRlZCBleHBsaWNpdCBk'
    'aXNjb25uZWN0IG1heSBoYXZlIG5vIHR1bm5lbCB1bml0LgogICAgICAgICMgQSBmYWlsZWQgc3RvcCBvZiBhbiBpbnN0YWxs'
    'ZWQgd29ya2VyIG11c3QgcmV0YWluIGl0cyBndWFyZC4KICAgICAgICBzdGF0ZSA9IGNvbW1hbmQoWydzeXN0ZW1jdGwnLCAn'
    'c2hvdycsICctcCcsICdMb2FkU3RhdGUnLCAnLXAnLCAnQWN0aXZlU3RhdGUnLCBVTklUXSwgY2hlY2s9RmFsc2UsIHRpbWVv'
    'dXQ9MykKICAgICAgICBpZiBzdGF0ZS5yZXR1cm5jb2RlIG5vdCBpbiAoMCwgNCkgb3Igc2V0KHN0YXRlLnN0ZG91dC5zcGxp'
    'dGxpbmVzKCkpICE9IHsnTG9hZFN0YXRlPW5vdC1mb3VuZCcsICdBY3RpdmVTdGF0ZT1pbmFjdGl2ZSd9OgogICAgICAgICAg'
    'ICByYWlzZSBSdW50aW1lRXJyb3IoJ9Cd0LUg0YPQtNCw0LvQvtGB0Ywg0L7RgdGC0LDQvdC+0LLQuNGC0Ywg0YHQu9GD0LbQ'
    'sdGDIFZQTi4g0JfQsNGJ0LjRgtCwINGB0L7RhdGA0LDQvdC10L3QsC4nKQogICAgY2xlYW51cCgpCiAgICBjbGVhbnVwX2Z1'
    'bGwocmVsZWFzZT1UcnVlKQogICAgc3RhZ2UoJ29mZicsICdWUE4g0LLRi9C60LvRjtGH0LXQvS4nLCAwLCBhY3RpdmU9RmFs'
    'c2UpCiAgICBwcmludCgnVlBOINCy0YvQutC70Y7Rh9C10L0uJykKCgpkZWYgc3RhcnRfZGFlbW9uKGVudik6CiAgICAoUlVO'
    'VElNRS8nY2hhcm9uLnZpY2knKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQogICAgbG9nID0gKFJPT1QvJ2NoYXJvbi5sb2cn'
    'KS5vcGVuKCd3JykKICAgIGRhZW1vbiA9IHN1YnByb2Nlc3MuUG9wZW4oWydpcCcsICduZXRucycsICdleGVjJywgTlMsIGNo'
    'YXJvbl9iaW5hcnkoKV0sCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVudj1lbnYsIHN0ZGluPXN1YnByb2Nlc3Mu'
    'REVWTlVMTCwgc3Rkb3V0PWxvZywgc3RkZXJyPWxvZykKICAgIGxvZy5jbG9zZSgpCiAgICB0cnk6CiAgICAgICAgZm9yIF8g'
    'aW4gcmFuZ2UoNjApOgogICAgICAgICAgICBpZiBTVE9QIG9yIGRhZW1vbi5wb2xsKCkgaXMgbm90IE5vbmU6CiAgICAgICAg'
    'ICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2RhZW1vbl9zdG9wcGVkJykKICAgICAgICAgICAgaWYgKFJVTlRJTUUvJ2No'
    'YXJvbi52aWNpJykuZXhpc3RzKCkgYW5kIHN3YW4oJy0tc3RhdHMnLCBjaGVjaz1GYWxzZSwgdGltZW91dD0xKS5yZXR1cm5j'
    'b2RlID09IDA6CiAgICAgICAgICAgICAgICBicmVhawogICAgICAgICAgICB0aW1lLnNsZWVwKC4xKQogICAgICAgIHN3YW4o'
    'Jy0tbG9hZC1jcmVkcycsICctLW5vcHJvbXB0JywgJy0tZmlsZScsIFJPT1QvJ2Nvbm5lY3Rpb24uY29uZicpCiAgICAgICAg'
    'c3dhbignLS1sb2FkLWNvbm5zJywgJy0tZmlsZScsIFJPT1QvJ2Nvbm5lY3Rpb24uY29uZicpCiAgICAgICAgcmV0dXJuIGRh'
    'ZW1vbgogICAgZXhjZXB0IEJhc2VFeGNlcHRpb246CiAgICAgICAgc3RvcF9wcm9jZXNzKGRhZW1vbikKICAgICAgICByYWlz'
    'ZQoKCmRlZiBzdG9wX3Byb2Nlc3MocHJvY2VzcywgZ3JhY2U9NSk6CiAgICBpZiBwcm9jZXNzIGlzIG5vdCBOb25lIGFuZCBw'
    'cm9jZXNzLnBvbGwoKSBpcyBOb25lOgogICAgICAgIHByb2Nlc3MudGVybWluYXRlKCkKICAgICAgICB0cnk6cHJvY2Vzcy53'
    'YWl0KHRpbWVvdXQ9Z3JhY2UpCiAgICAgICAgZXhjZXB0IHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQ6cHJvY2Vzcy5raWxs'
    'KCk7cHJvY2Vzcy53YWl0KHRpbWVvdXQ9MykKCgpkZWYgc3RvcF9jYW5kaWRhdGUoZGFlbW9uPU5vbmUpOgogICAgZ2xvYmFs'
    'IFRMU19QUk9DRVNTCiAgICBzdG9wX3Byb2Nlc3MoZGFlbW9uKQogICAgc3RvcF9wcm9jZXNzKFRMU19QUk9DRVNTKTtUTFNf'
    'UFJPQ0VTUz1Ob25lCiAgICBjbGVhbnVwKCkKCgpkZWYgcHJlcGFyZV9kYXRhX3BsYW5lKGFkZHJlc3MpOgogICAgaWYgbm90'
    'IGZ1bGxfc3RhdGUoKS5leGlzdHMoKToKICAgICAgICBpZiBQYXRoKCcvc3lzL2NsYXNzL25ldC8nK0ZVTExfSE9TVCkuZXhp'
    'c3RzKCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZnVsbF9pbnRlcmZhY2VfY29sbGlzaW9uJykKICAgICAg'
    'ICBpZiBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3Nob3cnLCd0YWJsZScsRlVMTF9UQUJMRV0sY2hlY2s9RmFsc2UpLnN0ZG91'
    'dC5zdHJpcCgpOgogICAgICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoJ2Z1bGxfdGFibGVfY29sbGlzaW9uJykKICAgICAg'
    'ICBpZiBjb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3Nob3cnLCd0YWJsZScsQURNSU5fVEFCTEVdLGNoZWNrPUZhbHNlKS5zdGRv'
    'dXQuc3RyaXAoKToKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdhZG1pbl90YWJsZV9jb2xsaXNpb24nKQogICAg'
    'ICAgIGlmIGFueShyLmdldCgncHJpb3JpdHknKSBpbiAoNzksODApIGZvciByIGluIGpzb24ubG9hZHMoY29tbWFuZChbJ2lw'
    'JywnLWonLCctNCcsJ3J1bGUnXSkuc3Rkb3V0KSk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcignZnVsbF9ydWxl'
    'X2NvbGxpc2lvbicpCiAgICAgICAgd3JpdGUoZnVsbF9zdGF0ZSgpLGpzb24uZHVtcHMoeydhY3RpdmUnOkZhbHNlLCdtZWFz'
    'dXJlbWVudF9vbmx5JzpUcnVlfSkpCiAgICBmdWxsX25hbWVzcGFjZShhZGRyZXNzKQogICAgc3RhcnRfbmFtZXNwYWNlX2Ru'
    'cygpCgoKZGVmIHN0YXJ0X2NhbmRpZGF0ZShjYW5kaWRhdGUsaWRlbnRpdHkpOgogICAgZ2xvYmFsIEFDVElWRSxUTFNfUFJP'
    'Q0VTUwogICAgQUNUSVZFPWNhbmRpZGF0ZQogICAgd3JpdGUoUk9PVC8nYWN0aXZlLXBhdGguanNvbicsanNvbi5kdW1wcyh7'
    'J2lkJzpjYW5kaWRhdGVbJ2lkJ119KSkKICAgIHNldHVwX25ldHdvcmsoKQogICAgZGFlbW9uX2NvbmZpZ3MoaWRlbnRpdHks'
    'Y2FuZGlkYXRlWydhZGRyZXNzJ10pCiAgICBpZiBjYW5kaWRhdGVbJ3RscyddIG9yIGNhbmRpZGF0ZS5nZXQoJ2V2Z3QnKToK'
    'ICAgICAgICBpZiBjYW5kaWRhdGUuZ2V0KCdldmd0Jyk6CiAgICAgICAgICAgIGJpbmFyeT1lbnN1cmVfZXZndF9iaW5hcnko'
    'KQogICAgICAgICAgICBjYXJyaWVyPVtzdHIoYmluYXJ5KSwnLW1vZGUnLCdjbGllbnQnLCctc2VydmVyJyxjYW5kaWRhdGUu'
    'Z2V0KCd0cmFuc3BvcnRfYWRkcmVzcycsY2FuZGlkYXRlWydhZGRyZXNzJ10pKyc6JytzdHIoY2FuZGlkYXRlLmdldCgndHJh'
    'bnNwb3J0X3BvcnQnLDI0NTc4KSksJy1zZXJ2ZXItbmFtZScsY2FuZGlkYXRlWydpZGVudGl0eSddLAogICAgICAgICAgICAg'
    'ICAgICAgICAnLXVkcC1saXN0ZW4nLCcxMjcuMC4wLjE6MjQ1NzMnLCctdWRwLXBlZXInLENMSUVOVCsnOjQ1MDAnLAogICAg'
    'ICAgICAgICAgICAgICAgICAnLWNhJyxzdHIoUk9PVC8nY2EucGVtJyksJy1jZXJ0JyxzdHIoUk9PVC8nY2xpZW50LnBlbScp'
    'LCcta2V5JyxzdHIoUk9PVC8nY2xpZW50LWtleS5wZW0nKV0KICAgICAgICBlbHNlOmNhcnJpZXI9WycvdXNyL2xvY2FsL3Ni'
    'aW4vdnBuY3RsJywnaW50ZXJuYWwtdGxzLWNsaWVudCddCiAgICAgICAgVExTX1BST0NFU1M9c3VicHJvY2Vzcy5Qb3Blbihb'
    'J2lwJywnbmV0bnMnLCdleGVjJyxOUywqY2Fycmllcl0sCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBz'
    'dGRpbj1zdWJwcm9jZXNzLkRFVk5VTEwsc3Rkb3V0PXN1YnByb2Nlc3MuREVWTlVMTCwKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIHN0ZGVycj1Ob25lIGlmIGNhbmRpZGF0ZS5nZXQoJ2V2Z3QnKSBlbHNlIHN1YnByb2Nlc3MuREVW'
    'TlVMTCkKICAgICAgICBmb3IgXyBpbiByYW5nZSg1MCk6CiAgICAgICAgICAgIGlmIFNUT1A6cmFpc2UgUnVudGltZUVycm9y'
    'KCdjYW5jZWxsZWQnKQogICAgICAgICAgICBpZiBUTFNfUFJPQ0VTUy5wb2xsKCkgaXMgbm90IE5vbmU6cmFpc2UgUnVudGlt'
    'ZUVycm9yKCd0bHNfY2Fycmllcl9zdG9wcGVkJykKICAgICAgICAgICAgaWYgJzEyNy4wLjAuMToyNDU3MycgaW4gaW5zaWRl'
    'KFsnc3MnLCctYW51J10sY2hlY2s9RmFsc2UpLnN0ZG91dDpicmVhawogICAgICAgICAgICB0aW1lLnNsZWVwKC4xKQogICAg'
    'ICAgIGVsc2U6cmFpc2UgUnVudGltZUVycm9yKCd0bHNfY2Fycmllcl9ub3RfcmVhZHknKQogICAgICAgIGluc2lkZShbJ25m'
    'dCcsJy1mJywnLSddLGRhdGE9J3RhYmxlIGlwIGV2bl90bHNfY2FycmllciB7XG4gY2hhaW4gb3V0cHV0IHtcbiB0eXBlIG5h'
    'dCBob29rIG91dHB1dCBwcmlvcml0eSBkc3RuYXQ7IHBvbGljeSBhY2NlcHQ7XG4gaXAgZGFkZHIgMzguMTgwLjE2NC42NyB1'
    'ZHAgZHBvcnQgNDQzIHJlZGlyZWN0IHRvIDoyNDU3M1xuIH1cbn1cbicpCiAgICBlbnY9eyoqb3MuZW52aXJvbiwnU1RST05H'
    'U1dBTl9DT05GJzpzdHIoUk9PVC8nc3Ryb25nc3dhbi5jb25mJyl9O2Vudi5wb3AoJ05PVElGWV9TT0NLRVQnLE5vbmUpCiAg'
    'ICBkYWVtb249c3RhcnRfZGFlbW9uKGVudikKICAgIHRyeToKICAgICAgICBpbml0aWF0ZV9pa2UoKQogICAgICAgIGlmIFNU'
    'T1A6cmFpc2UgUnVudGltZUVycm9yKCdjYW5jZWxsZWQnKQogICAgICAgIGlmIG5vdCBpbnN0YWxsZWQoKTpyYWlzZSBSdW50'
    'aW1lRXJyb3IoJ2hhbmRzaGFrZV9mYWlsZWQnKQogICAgICAgIHByZXBhcmVfZGF0YV9wbGFuZShjYW5kaWRhdGVbJ2FkZHJl'
    'c3MnXSkKICAgICAgICBpZiBub3QgZWdyZXNzX2hlYWx0aCgpOnJhaXNlIFJ1bnRpbWVFcnJvcignZXN0b25pYV9lZ3Jlc3Nf'
    'ZmFpbGVkJykKICAgICAgICByZXR1cm4gZGFlbW9uCiAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICBzdG9wX3By'
    'b2Nlc3MoZGFlbW9uKTtyYWlzZQoKCmRlZiBzcGVlZF9zYW1wbGUoc2l6ZT0yMDk3MTUyKToKICAgICIiIkJvdW5kZWQgc3lu'
    'dGhldGljIGJpZGlyZWN0aW9uYWwgcHJvYmU7IG5ldmVyIHJlYWRzIHVzZXIgZmlsZXMuIiIiCiAgICBwYXlsb2FkPVJPT1Qv'
    'J3NwZWVkLXBheWxvYWQuYmluJwogICAgaWYgbm90IHBheWxvYWQuZXhpc3RzKCkgb3IgcGF5bG9hZC5zdGF0KCkuc3Rfc2l6'
    'ZSE9c2l6ZToKICAgICAgICB3aXRoIHBheWxvYWQub3Blbignd2InKSBhcyBmOgogICAgICAgICAgICBmb3IgXyBpbiByYW5n'
    'ZShzaXplLy82NTUzNik6Zi53cml0ZShzZWNyZXRzLnRva2VuX2J5dGVzKDY1NTM2KSkKICAgICAgICBwYXlsb2FkLmNobW9k'
    'KDBvNjAwKQogICAgYmFzZT1bJ2N1cmwnLCctNCcsJy0tbm9wcm94eScsJyonLCctLWZhaWwnLCctLXNpbGVudCcsJy0tc2hv'
    'dy1lcnJvcicsJy0tY29ubmVjdC10aW1lb3V0JywnMycsJy0tbWF4LXRpbWUnLCcxMicsCiAgICAgICAgICAnLS1vdXRwdXQn'
    'LCcvZGV2L251bGwnLCctLXdyaXRlLW91dCcsJyV7aHR0cF9jb2RlfSAle3NpemVfZG93bmxvYWR9ICV7c2l6ZV91cGxvYWR9'
    'ICV7dGltZV90b3RhbH0gJXt0aW1lX2Nvbm5lY3R9J10KICAgIHJlc3VsdHM9W10KICAgIGZvciBkaXJlY3Rpb24gaW4gKCdk'
    'b3duJywndXAnKToKICAgICAgICBpZiBTVE9QOnJhaXNlIFJ1bnRpbWVFcnJvcignY2FuY2VsbGVkJykKICAgICAgICBleHRy'
    'YT1bJ2h0dHBzOi8vc3BlZWQuY2xvdWRmbGFyZS5jb20vX19kb3duP2J5dGVzPScrc3RyKHNpemUpXSBpZiBkaXJlY3Rpb249'
    'PSdkb3duJyBlbHNlIFsnLS1kYXRhLWJpbmFyeScsJ0AnK3N0cihwYXlsb2FkKSwnaHR0cHM6Ly9zcGVlZC5jbG91ZGZsYXJl'
    'LmNvbS9fX3VwJ10KICAgICAgICByPWluc2lkZShiYXNlK2V4dHJhLHRpbWVvdXQ9MTQsY2hlY2s9RmFsc2UpCiAgICAgICAg'
    'dHJ5OgogICAgICAgICAgICBjb2RlLGRvd24sdXAsZWxhcHNlZCxsYXRlbmN5PXIuc3Rkb3V0LnNwbGl0KCkKICAgICAgICAg'
    'ICAgY291bnQ9ZmxvYXQoZG93biBpZiBkaXJlY3Rpb249PSdkb3duJyBlbHNlIHVwKQogICAgICAgICAgICBpZiByLnJldHVy'
    'bmNvZGUgb3IgY29kZSE9JzIwMCcgb3IgY291bnQ8c2l6ZTpyYWlzZSBWYWx1ZUVycm9yKCkKICAgICAgICAgICAgcmVzdWx0'
    'cy5hcHBlbmQoKGNvdW50KjgvbWF4KC4wMDEsZmxvYXQoZWxhcHNlZCkpLzFlNixmbG9hdChsYXRlbmN5KSoxMDAwKSkKICAg'
    'ICAgICBleGNlcHQgKFZhbHVlRXJyb3IsVHlwZUVycm9yKTpyZXR1cm4geydhdmFpbGFibGUnOkZhbHNlfQogICAgcmV0dXJu'
    'IHsnYXZhaWxhYmxlJzpUcnVlLCdkb3dubG9hZF9tYnBzJzpyb3VuZChyZXN1bHRzWzBdWzBdLDIpLCd1cGxvYWRfbWJwcyc6'
    'cm91bmQocmVzdWx0c1sxXVswXSwyKSwKICAgICAgICAgICAgJ2xhdGVuY3lfbXMnOnJvdW5kKG1heCh4WzFdIGZvciB4IGlu'
    'IHJlc3VsdHMpLDEpLCdzYW1wbGVfYnl0ZXMnOnNpemV9CgoKZGVmIHRyYWZmaWNfdG90YWwoKToKICAgIHRyeToKICAgICAg'
    'ICBzdGF0cz1QYXRoKCcvc3lzL2NsYXNzL25ldCcpL0ZVTExfSE9TVC8nc3RhdGlzdGljcycKICAgICAgICByZXR1cm4gc3Vt'
    'KGludCgoc3RhdHMvbmFtZSkucmVhZF90ZXh0KCkpIGZvciBuYW1lIGluICgncnhfYnl0ZXMnLCd0eF9ieXRlcycpKQogICAg'
    'ZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IpOnJldHVybiAwCgoKZGVmIHNwZWVkX2RlZ3JhZGVkKHNhbXBsZSxiYXNlbGlu'
    'ZSk6CiAgICAjIFJlcXVpcmUgdXNhYmxlIHNhbXBsZXMgYW5kIGEgbWVhbmluZ2Z1bCBiYXNlbGluZSBpbiB0aGUgYWZmZWN0'
    'ZWQgZGlyZWN0aW9uLgogICAgcmV0dXJuIGJvb2woc2FtcGxlLmdldCgnYXZhaWxhYmxlJykgYW5kIGFueSgKICAgICAgICBi'
    'YXNlbGluZS5nZXQoaywwKT49MiBhbmQgc2FtcGxlLmdldChrLDApPGJhc2VsaW5lW2tdKi4yCiAgICAgICAgZm9yIGsgaW4g'
    'KCdkb3dubG9hZF9tYnBzJywndXBsb2FkX21icHMnKSkpCgoKZGVmIHdvcmtlcigpOgogICAgZ2xvYmFsIFNUT1AKICAgIFNU'
    'T1A9RmFsc2UKICAgIHNpZ25hbC5zaWduYWwoc2lnbmFsLlNJR1RFUk0sbGFtYmRhICpfOmdsb2JhbHMoKS5fX3NldGl0ZW1f'
    'XygnU1RPUCcsVHJ1ZSkpCiAgICBzaWduYWwuc2lnbmFsKHNpZ25hbC5TSUdJTlQsbGFtYmRhICpfOmdsb2JhbHMoKS5fX3Nl'
    'dGl0ZW1fXygnU1RPUCcsVHJ1ZSkpCiAgICBhdHRlbXB0cz0wCiAgICB3aGlsZSBub3QgU1RPUDoKICAgICAgICB3b3JrZXJf'
    'b25jZSgpCiAgICAgICAgaWYgU1RPUCBvciBub3QgcGFuaWNfZW5hYmxlZCgpOnJldHVybgogICAgICAgIGF0dGVtcHRzKz0x'
    'CiAgICAgICAgc3RhZ2UoJ3JlcGFpcmluZycsJ9Cf0LDQvdC40YfQtdGB0LrQuNC5INC/0L7QuNGB0Lo6INC/0L7QstGC0L7R'
    'gNGP0Y4g0L/QvtC00LPQvtGC0L7QstC60YMgVlBOLicsNSwKICAgICAgICAgICAgICBhY3RpdmU9RmFsc2UscmV0cnk9YXR0'
    'ZW1wdHMpCiAgICAgICAgcmVjb3ZlcnlfcGF1c2UobWluKDMwLDUqYXR0ZW1wdHMpKQoKCmRlZiB3b3JrZXJfb25jZSgpOgog'
    'ICAgZGFlbW9uPU5vbmUKICAgIHJhbms9cmFua19hcGkuUmFua2luZyhST09ULydyYW5raW5nLmpzb24nLFt4WydpZCddIGZv'
    'ciB4IGluIENBTkRJREFURVNdKQogICAgdHJ5OgogICAgICAgIGNsZWFudXAoKTtyZWZyZXNoX3JldGFpbmVkX2d1YXJkKCkK'
    'ICAgICAgICBzdGFnZSgncHJlcGFyZScsJ9CT0L7RgtC+0LLQu9GOINC30LDRidC40YnRkdC90L3Ri9C1INC80LDRgNGI0YDR'
    'g9GC0YsuJyw1LGFjdGl2ZT1GYWxzZSxtZXRyaWNzPXt9LGVycm9yX2NvZGU9Jycsc2NvcGU9J3NlbGVjdGVkJyBpZiBwb2xp'
    'Y3kgaXMgbm90IE5vbmUgYW5kIHBvbGljeS5pbmNsdXNpdmUocG9saWN5LmxvYWQoKSkgZWxzZSAnZnVsbC1kZXZpY2UnLHJv'
    'dXRpbmdfd29ya2VyX3BpZD1vcy5nZXRwaWQoKSkKICAgICAgICBzZXR1cF9uZXR3b3JrKCkKICAgICAgICBpZGVudGl0eSxf'
    'PWVucm9sbCgpCiAgICAgICAgc3luY19kZXZpY2VfbmFtZSgpCiAgICAgICAgY2xlYW51cCgpCiAgICAgICAgbG9hZGVkPXJh'
    'bmsubG9hZCgpCiAgICAgICAgc2VsZWN0ZWQ9c2VsZWN0ZWRfcm91dGUoKQogICAgICAgIHJlYnVpbGQ9KFJPT1QvJ3JlY2Fs'
    'aWJyYXRlJykuZXhpc3RzKCkgb3IgKHNlbGVjdGVkPT0nYXV0bycgYW5kIG5vdCBsb2FkZWQpCiAgICAgICAgaWYgbm90IGxv'
    'YWRlZDpyYW5rLmJvb3RzdHJhcCgpCiAgICAgICAgaWYgcmVidWlsZCBhbmQgbm90IHBhbmljX2VuYWJsZWQoKToKICAgICAg'
    'ICAgICAgbWVhc3VyZW1lbnRzPXt9CiAgICAgICAgICAgIGZvciBpLGNhbmRpZGF0ZSBpbiBlbnVtZXJhdGUoQ0FORElEQVRF'
    'Uyk6CiAgICAgICAgICAgICAgICBpZiBTVE9QOnJldHVybgogICAgICAgICAgICAgICAgc3RhZ2UoJ3JhbmtpbmcnLCfQn9GA'
    '0L7QstC10YDRj9GOINC80LDRgNGI0YDRg9GCOiAnK2NhbmRpZGF0ZVsnbGFiZWwnXSwxMCtpbnQoaSo2MC9sZW4oQ0FORElE'
    'QVRFUykpLGFjdGl2ZT1GYWxzZSxwYXRoPWNhbmRpZGF0ZVsnaWQnXSkKICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAg'
    'ICAgICAgICAgICBkYWVtb249c3RhcnRfY2FuZGlkYXRlKGNhbmRpZGF0ZSxpZGVudGl0eSkKICAgICAgICAgICAgICAgICAg'
    'ICB0cnk6CiAgICAgICAgICAgICAgICAgICAgICAgIGludGVncml0eT1kb3dubG9hZCgxMDQ4NTc2KVsnaW50ZWdyaXR5J10K'
    'ICAgICAgICAgICAgICAgICAgICBleGNlcHQgUnVudGltZUVycm9yIGFzIGVycm9yOgogICAgICAgICAgICAgICAgICAgICAg'
    'ICBpZiBzdHIoZXJyb3IpPT0naW50ZWdyaXR5X2ZhaWxlZCc6cmFpc2UKICAgICAgICAgICAgICAgICAgICAgICAgaW50ZWdy'
    'aXR5PU5vbmUKICAgICAgICAgICAgICAgICAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixzdWJwcm9jZXNzLlRpbWVv'
    'dXRFeHBpcmVkKToKICAgICAgICAgICAgICAgICAgICAgICAgaW50ZWdyaXR5PU5vbmUKICAgICAgICAgICAgICAgICAgICBt'
    'ZWFzdXJlbWVudHNbY2FuZGlkYXRlWydpZCddXT17J29rJzpUcnVlLCoqc3BlZWRfc2FtcGxlKDIwOTcxNTIpLCdpbnRlZ3Jp'
    'dHknOmludGVncml0eX0KICAgICAgICAgICAgICAgIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLFJ1bnRpbWVFcnJvcixz'
    'dWJwcm9jZXNzLlRpbWVvdXRFeHBpcmVkKToKICAgICAgICAgICAgICAgICAgICBpZiBTVE9QOnJldHVybgogICAgICAgICAg'
    'ICAgICAgICAgIG1lYXN1cmVtZW50c1tjYW5kaWRhdGVbJ2lkJ11dPXsnb2snOkZhbHNlfQogICAgICAgICAgICAgICAgZmlu'
    'YWxseToKICAgICAgICAgICAgICAgICAgICBzdG9wX2NhbmRpZGF0ZShkYWVtb24pO2RhZW1vbj1Ob25lCiAgICAgICAgICAg'
    'IHJhbmsuYnVpbGQobWVhc3VyZW1lbnRzKQogICAgICAgICAgICAoUk9PVC8ncmVjYWxpYnJhdGUnKS51bmxpbmsobWlzc2lu'
    'Z19vaz1UcnVlKQogICAgICAgIGNhbmRpZGF0ZXM9e3hbJ2lkJ106eCBmb3IgeCBpbiBDQU5ESURBVEVTfQogICAgICAgIGN1'
    'cnJlbnQ9c2VsZWN0ZWQgaWYgc2VsZWN0ZWQhPSdhdXRvJyBlbHNlIG5leHQoaXRlcihyYW5rLmNhbmRpZGF0ZXMoKSksTm9u'
    'ZSkKICAgICAgICB3aGlsZSBjdXJyZW50IGFuZCBub3QgU1RPUDoKICAgICAgICAgICAgY2FuZGlkYXRlPWNhbmRpZGF0ZXNb'
    'Y3VycmVudF0KICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgc3RhZ2UoJ2hhbmRzaGFrZScsJ9Cf0L7QtNC60LvR'
    'jtGH0LDRjjogJytjYW5kaWRhdGVbJ2xhYmVsJ10sNzUsYWN0aXZlPUZhbHNlLHBhdGg9Y3VycmVudCkKICAgICAgICAgICAg'
    'ICAgIGRhZW1vbj1zdGFydF9jYW5kaWRhdGUoY2FuZGlkYXRlLGlkZW50aXR5KQogICAgICAgICAgICAgICAgc3RhZ2UoJ3Jv'
    'dXRpbmcnLCfQn9C+0LTQutC70Y7Rh9Cw0Y4g0YLRgNCw0YTQuNC6INC6INC/0YDQvtCy0LXRgNC10L3QvdC+0LzRgyDQvNCw'
    '0YDRiNGA0YPRgtGDLicsOTIpCiAgICAgICAgICAgICAgICBkbnNfd2FybmluZyA9IGFjdGl2YXRlX2Z1bGwoY2FuZGlkYXRl'
    'WydhZGRyZXNzJ10pCiAgICAgICAgICAgICAgICBzdGFnZSgnY29ubmVjdGVkJyxjb25uZWN0ZWRfbWVzc2FnZShjYW5kaWRh'
    'dGVbJ2xhYmVsJ10sIGRuc193YXJuaW5nKSwxMDAsYWN0aXZlPVRydWUscGF0aD1jdXJyZW50LAogICAgICAgICAgICAgICAg'
    'ICAgICAgbWV0cmljcz1yYW5rLmRhdGFbJ2VudHJpZXMnXVtjdXJyZW50XSxzaW5jZT1pbnQodGltZS50aW1lKCkpLGVycm9y'
    'X2NvZGU9JycpCiAgICAgICAgICAgICAgICBmYWlsdXJlcz0wO3Nsb3c9MDtsYXN0X3RyYWZmaWM9dHJhZmZpY190b3RhbCgp'
    'O25leHRfc3BlZWQ9dGltZS5tb25vdG9uaWMoKSs2MDArc2VjcmV0cy5yYW5kYmVsb3coNjApCiAgICAgICAgICAgICAgICB3'
    'aGlsZSBub3QgU1RPUDoKICAgICAgICAgICAgICAgICAgICBmb3IgXyBpbiByYW5nZSgyMCBpZiBwYW5pY19lbmFibGVkKCkg'
    'ZWxzZSA1MCk6CiAgICAgICAgICAgICAgICAgICAgICAgIGlmIFNUT1A6YnJlYWsKICAgICAgICAgICAgICAgICAgICAgICAg'
    'dGltZS5zbGVlcCguMSkKICAgICAgICAgICAgICAgICAgICBpZiBTVE9QOmJyZWFrCiAgICAgICAgICAgICAgICAgICAgdHJ5'
    'OgogICAgICAgICAgICAgICAgICAgICAgICBpZiBwb2xpY3kgaXMgbm90IE5vbmU6cG9saWN5LmVuc3VyZV9yb3V0ZSgpCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgIGlmIEROU19QUk9DRVNTIGlzIE5vbmUgb3IgRE5TX1BST0NFU1MucG9sbCgpIGlzIG5v'
    'dCBOb25lOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgc3RhZ2UoJ3JlcGFpcmluZycsJ9Cf0LXRgNC10LfQsNC/0YPR'
    'gdC60LDRjiDQt9Cw0YnQuNGJ0ZHQvdC90YvQuSBETlMuJyw5MCxhY3RpdmU9RmFsc2UsZXJyb3JfY29kZT0ncHJpdmF0ZV9k'
    'bnNfc3RvcHBlZCcpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzdGFydF9uYW1lc3BhY2VfZG5zKCkKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgaGVhbHRoeT1wYXRoX2hlYWx0aHkoZGFlbW9uKQogICAgICAgICAgICAgICAgICAgICAgICBpZiBo'
    'ZWFsdGh5OgogICAgICAgICAgICAgICAgICAgICAgICAgICAgZG5zX3dhcm5pbmcgPSBjaGVja19zeXN0ZW1fZG5zKCkKICAg'
    'ICAgICAgICAgICAgICAgICBleGNlcHQgKE9TRXJyb3IsVmFsdWVFcnJvcixSdW50aW1lRXJyb3Isc3VicHJvY2Vzcy5UaW1l'
    'b3V0RXhwaXJlZCk6aGVhbHRoeT1GYWxzZQogICAgICAgICAgICAgICAgICAgIGZhaWx1cmVzPTAgaWYgaGVhbHRoeSBlbHNl'
    'IGZhaWx1cmVzKzEKICAgICAgICAgICAgICAgICAgICBpZiBmYWlsdXJlcz49MjpyYWlzZSBSdW50aW1lRXJyb3IoJ3BhdGhf'
    'aGVhbHRoX2ZhaWxlZCcpCiAgICAgICAgICAgICAgICAgICAgaWYgbm90IGhlYWx0aHk6CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgIHN0YWdlKCdjaGVja2luZycsJ9Ce0YLQstC10YIg0LfQsNC00LXRgNC20LjQstCw0LXRgtGB0Y8uINCf0YDQvtCy0LXR'
    'gNGP0Y4g0YLQtdC60YPRidC40Lkg0LzQsNGA0YjRgNGD0YIuJyw5MCxhY3RpdmU9RmFsc2UpCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgIGNvbnRpbnVlCiAgICAgICAgICAgICAgICAgICAgaWYgdGltZS5tb25vdG9uaWMoKT49bmV4dF9zcGVlZDoKICAg'
    'ICAgICAgICAgICAgICAgICAgICAgdHJhZmZpYz10cmFmZmljX3RvdGFsKCkKICAgICAgICAgICAgICAgICAgICAgICAgaWYg'
    'bm90IHNsb3cgYW5kIHRyYWZmaWMtbGFzdF90cmFmZmljPDQxOTQzMDQ6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBs'
    'YXN0X3RyYWZmaWM9dHJhZmZpYztuZXh0X3NwZWVkPXRpbWUubW9ub3RvbmljKCkrNjAwK3NlY3JldHMucmFuZGJlbG93KDYw'
    'KQogICAgICAgICAgICAgICAgICAgICAgICBlbHNlOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgbGFzdF90cmFmZmlj'
    'PXRyYWZmaWMKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNhbXBsZT1zcGVlZF9zYW1wbGUoMjA5NzE1Mik7YmFzZWxp'
    'bmU9cmFuay5kYXRhWydlbnRyaWVzJ11bY3VycmVudF0KICAgICAgICAgICAgICAgICAgICAgICAgICAgIGRlZ3JhZGVkPXNw'
    'ZWVkX2RlZ3JhZGVkKHNhbXBsZSxiYXNlbGluZSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHNsb3c9c2xvdysxIGlm'
    'IGRlZ3JhZGVkIGVsc2UgMAogICAgICAgICAgICAgICAgICAgICAgICAgICAgbmV4dF9zcGVlZD10aW1lLm1vbm90b25pYygp'
    'KygyMCBpZiBzbG93IGVsc2UgNjAwK3NlY3JldHMucmFuZGJlbG93KDYwKSkKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IGlmIHNsb3c+PTM6cmFpc2UgUnVudGltZUVycm9yKCdjb25maXJtZWRfc3BlZWRfZHJvcCcpCiAgICAgICAgICAgICAgICAg'
    'ICAgc3RhZ2UoJ2Nvbm5lY3RlZCcsY29ubmVjdGVkX21lc3NhZ2UoY2FuZGlkYXRlWydsYWJlbCddLCBkbnNfd2FybmluZyks'
    'MTAwLGFjdGl2ZT1UcnVlLHBhdGg9Y3VycmVudCxlcnJvcl9jb2RlPScnKQogICAgICAgICAgICBleGNlcHQgKE9TRXJyb3Is'
    'VmFsdWVFcnJvcixSdW50aW1lRXJyb3Isc3VicHJvY2Vzcy5UaW1lb3V0RXhwaXJlZCkgYXMgZXhjOgogICAgICAgICAgICAg'
    'ICAgaWYgU1RPUDpicmVhawogICAgICAgICAgICAgICAgcmVhc29uPXN0cihleGMpIGlmIHJlLmZ1bGxtYXRjaCgnW2Etel9d'
    'ezEsNjR9JyxzdHIoZXhjKSkgZWxzZSAnY29ubmVjdGlvbl9mYWlsZWQnCiAgICAgICAgICAgICAgICAjIEEgbWlzc2luZyBw'
    'aHlzaWNhbCBpbnRlcmZhY2UgaXMgbm90IGEgdHJhbnNwb3J0J3MgZGVmZWF0LgogICAgICAgICAgICAgICAgdHJ5OgogICAg'
    'ICAgICAgICAgICAgICAgIHJvdXRlPXBoeXNpY2FsX3JvdXRlKCk7Y2Fycmllcj1QYXRoKCcvc3lzL2NsYXNzL25ldCcpL3Jv'
    'dXRlWydkZXYnXS8nY2FycmllcicKICAgICAgICAgICAgICAgICAgICBvZmZsaW5lPWNhcnJpZXIuZXhpc3RzKCkgYW5kIGNh'
    'cnJpZXIucmVhZF90ZXh0KCkuc3RyaXAoKT09JzAnCiAgICAgICAgICAgICAgICBleGNlcHQgKE9TRXJyb3IsUnVudGltZUVy'
    'cm9yKTpvZmZsaW5lPVRydWUKICAgICAgICAgICAgICAgIGlmIG5vdCBvZmZsaW5lOgogICAgICAgICAgICAgICAgICAgIGN1'
    'cnJlbnQ9cmVjb3Zlcnlfcm91dGUocmFuayxjdXJyZW50LHNlbGVjdGVkLHBhbmljX2VuYWJsZWQoKSkKICAgICAgICAgICAg'
    'ICAgIHN0YWdlKCdyZXBhaXJpbmcnLCfQodCy0Y/Qt9GMINC/0L7RgtC10YDRj9C90LAuINCf0LXRgNC10LrQu9GO0YfQsNGO'
    'INC30LDRidC40YnRkdC90L3Ri9C5INC80LDRgNGI0YDRg9GCLicgaWYgbm90IG9mZmxpbmUgZWxzZSAn0J7QttC40LTQsNGO'
    'INCy0L7RgdGB0YLQsNC90L7QstC70LXQvdC40Y8g0YTQuNC30LjRh9C10YHQutC+0Lkg0YHQtdGC0LguJyw2NSwKICAgICAg'
    'ICAgICAgICAgICAgICAgIGFjdGl2ZT1GYWxzZSxlcnJvcl9jb2RlPXJlYXNvbikKICAgICAgICAgICAgICAgIHJlY292ZXJ5'
    'X3BhdXNlKCgxIGlmIG5vdCBvZmZsaW5lIGVsc2UgMykgaWYgcGFuaWNfZW5hYmxlZCgpIGVsc2UgKDMgaWYgbm90IG9mZmxp'
    'bmUgZWxzZSAxMCkpCiAgICAgICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgICAgICBzdG9wX2NhbmRpZGF0ZShkYWVtb24p'
    'O2RhZW1vbj1Ob25lCiAgICAgICAgaWYgbm90IFNUT1A6CiAgICAgICAgICAgIHN0YWdlKCdmYWlsZWQnLCfQndC10YIg0L3Q'
    'sNGB0YLRgNC+0LXQvdC90YvRhSDQvNCw0YDRiNGA0YPRgtC+0LIuJywwLAogICAgICAgICAgICAgICAgICBhY3RpdmU9RmFs'
    'c2UsZXJyb3JfY29kZT0ncmFua2luZ19leGhhdXN0ZWQnKQogICAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsUnVudGlt'
    'ZUVycm9yLHN1YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpIGFzIGV4YzoKICAgICAgICBpZiBub3QgU1RPUDoKICAgICAgICAg'
    'ICAgY29kZT1zdHIoZXhjKSBpZiByZS5mdWxsbWF0Y2goJ1thLXpfXXsxLDY0fScsc3RyKGV4YykpIGVsc2UgJ2Nvbm5lY3Rp'
    'b25fZmFpbGVkJwogICAgICAgICAgICBzdGFnZSgnZmFpbGVkJywn0J3QtSDRg9C00LDQu9C+0YHRjCDQv9C+0LTQs9C+0YLQ'
    'vtCy0LjRgtGMIFZQTi4g0J3QsNC20LzQuNGC0LUgwqvQktC+0YHRgdGC0LDQvdC+0LLQuNGC0YzCuy4nLDAsYWN0aXZlPUZh'
    'bHNlLGVycm9yX2NvZGU9Y29kZSkKICAgIGZpbmFsbHk6CiAgICAgICAgc3RvcF9jYW5kaWRhdGUoZGFlbW9uKQogICAgICAg'
    'IGlmIFNUT1A6c3RhZ2UoJ29mZicsJ1ZQTiDQstGL0LrQu9GO0YfQtdC9LicsMCxhY3RpdmU9RmFsc2UpCg=='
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
    'b3V0ZVsnZGV2J10sJ3Njb3BlJywnbGluaycsJ3RhYmxlJyxQSFlTSUNBTF9UQUJMRV0pCiB0dW5uZWwuY29tbWFuZChbJ2lw'
    'Jywncm91dGUnLCdyZXBsYWNlJywnZGVmYXVsdCcsJ3ZpYScscm91dGVbJ2dhdGV3YXknXSwnZGV2Jyxyb3V0ZVsnZGV2J10s'
    'J21ldHJpYycsJzEwJywndGFibGUnLFBIWVNJQ0FMX1RBQkxFXSkKIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3Jl'
    'cGxhY2UnLCdkZWZhdWx0JywndmlhJywnMTcyLjI5LjI0Ny4yJywnZGV2Jyx0dW5uZWwuRlVMTF9IT1NULCdtZXRyaWMnLCcx'
    'MCcsJ3RhYmxlJyxWUE5fVEFCTEVdKQogZm9yIHByaW9yaXR5LG1hcmssdGFibGUgaW4gWyg3NixESVJFQ1QsUEhZU0lDQUxf'
    'VEFCTEUpLCg3NyxWUE4sVlBOX1RBQkxFKV06CiAgdHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdkZWwnLCdwcmlvcml0'
    'eScscHJpb3JpdHksJ2Z3bWFyaycsc3RyKG1hcmspLCdsb29rdXAnLHRhYmxlXSxjaGVjaz1GYWxzZSkKICB0dW5uZWwuY29t'
    'bWFuZChbJ2lwJywncnVsZScsJ2FkZCcsJ3ByaW9yaXR5Jyxwcmlvcml0eSwnZndtYXJrJyxzdHIobWFyayksJ2xvb2t1cCcs'
    'dGFibGVdKQogIyBSZXBsaWVzIHRvIGEgZm9yd2FyZGVkIGNvbnRhaW5lciByZXR1cm4gdGhyb3VnaCBpdHMgY29ubmVjdGVk'
    'IG1haW4gcm91dGUuCiB0dW5uZWwuY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnNzgnLCdpaWYnLFRV'
    'TiwnbG9va3VwJywnbWFpbiddLGNoZWNrPUZhbHNlKQogdHVubmVsLmNvbW1hbmQoWydpcCcsJ3J1bGUnLCdhZGQnLCdwcmlv'
    'cml0eScsJzc4JywnaWlmJyxUVU4sJ2xvb2t1cCcsJ21haW4nXSkKICMgQSB0ZW1wb3JhcnkgY2xvc2VkIHN0YXRlIGlzIGFj'
    'Y2VwdGFibGU7IGFuIHVuZ3VhcmRlZCBzdGF0ZSBpcyBub3QuCiBvcy5yZXBsYWNlKHRtcCxjZmcpCiB0dW5uZWwud3JpdGUo'
    'dHVubmVsLlJPT1QvJ2Z1bGwtZ3VhcmQubmZ0JyxydWxlcykKIHR1bm5lbC5jb21tYW5kKFsnbmZ0JywnLWYnLCctJ10sZGF0'
    'YT1yZXBsYWNlbWVudCkKIHN5bmNfd2F5ZHJvaWRfbmV0d29yayhmb3JjZT1UcnVlKQogaW5zdGFsbCgpCiB0dW5uZWwuY29t'
    'bWFuZChbJ3N5c3RlbWN0bCcsJ3Jlc3RhcnQnLFNFUlZJQ0VdKQogZm9yIF8gaW4gcmFuZ2UoODApOgogIGlmIFBhdGgoJy9z'
    'eXMvY2xhc3MvbmV0LycrVFVOKS5leGlzdHMoKTpicmVhawogIHRpbWUuc2xlZXAoLjEpCiBlbHNlOnJhaXNlIFJ1bnRpbWVF'
    'cnJvcign0J3QtSDRg9C00LDQu9C+0YHRjCDQt9Cw0L/Rg9GB0YLQuNGC0Ywg0L7QsdGA0LDQsdC+0YLRh9C40Log0LjRgdC6'
    '0LvRjtGH0LXQvdC40LkuJykKIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0JywnZGV2'
    'JyxUVU4sJ21ldHJpYycsJzEwJywndGFibGUnLHR1bm5lbC5GVUxMX1RBQkxFXSkKIHR1bm5lbC5jb25maWd1cmVfc3lzdGVt'
    'X2RucygpCiB0dW5uZWwuY2xlYXJfZG5zX21hcHBpbmdzKCkKICMgRXhwbGljaXRseSByZXF1ZXN0ZWQgRE5TIGV4Y2VwdGlv'
    'bnMgbmVlZCBzdGFsZSBwb3J0LTUzIG1hcHBpbmdzIHJlbW92ZWQgdG9vLgogZm9yIHByb3RvIGluICgndWRwJywndGNwJyk6'
    'CiAgdHVubmVsLmNvbW1hbmQoWydjb25udHJhY2snLCctRCcsJy1mJywnaXB2NCcsJy1wJyxwcm90bywnLS1kcG9ydCcsJzUz'
    'JywnLS1yZXBseS1wb3J0LXNyYycsc3RyKEROU19QT1JUKV0sY2hlY2s9RmFsc2UpCgoKZGVmIHN0b3AocmVsZWFzZT1GYWxz'
    'ZSk6CiB0dW5uZWwuY29tbWFuZChbJ3N5c3RlbWN0bCcsJ3N0b3AnLFNFUlZJQ0VdLGNoZWNrPUZhbHNlKQogaWYgcmVsZWFz'
    'ZSBhbmQgUEFUSC53aXRoX25hbWUoJ3BvbGljeS1uZXR3b3JrLmpzb24nKS5leGlzdHMoKToKICB0dW5uZWwuY29tbWFuZChb'
    'J2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5JywnNzgnLCdpaWYnLFRVTiwnbG9va3VwJywnbWFpbiddLGNoZWNrPUZhbHNl'
    'KQogIGZvciBwcmlvcml0eSxtYXJrLHRhYmxlIGluIFsoNzYsRElSRUNULFBIWVNJQ0FMX1RBQkxFKSwoNzcsVlBOLFZQTl9U'
    'QUJMRSldOgogICB0dW5uZWwuY29tbWFuZChbJ2lwJywncnVsZScsJ2RlbCcsJ3ByaW9yaXR5Jyxwcmlvcml0eSwnZndtYXJr'
    'JyxzdHIobWFyayksJ2xvb2t1cCcsdGFibGVdLGNoZWNrPUZhbHNlKQogICB0dW5uZWwuY29tbWFuZChbJ2lwJywncm91dGUn'
    'LCdmbHVzaCcsJ3RhYmxlJyx0YWJsZV0sY2hlY2s9RmFsc2UpCiAgUEFUSC53aXRoX25hbWUoJ3BvbGljeS1uZXR3b3JrLmpz'
    'b24nKS51bmxpbmsobWlzc2luZ19vaz1UcnVlKQoKCmRlZiBjaGFuZ2UoYWN0aW9uLGNhdGVnb3J5PScnLHZhbHVlPScnLHN0'
    'YXRlPU5vbmUpOgogb2xkPWxvYWQoKTtwPWpzb24ubG9hZHMoanNvbi5kdW1wcyhvbGQpKQogaWYgYWN0aW9uPT0nbW9kZSc6'
    'CiAgaWYgdmFsdWUgbm90IGluICgnYWxsJywnaW5jbHVkZScpOnJhaXNlIFZhbHVlRXJyb3IoJ9Cg0LXQttC40Lw6IGFsbCDQ'
    'uNC70LggaW5jbHVkZS4nKQogIHBbJ21vZGUnXT12YWx1ZQogZWxpZiBhY3Rpb24uc3RhcnRzd2l0aCgnaW5jbHVkZS0nKToK'
    'ICBpZiBhY3Rpb24gbm90IGluICgnaW5jbHVkZS1hZGQnLCdpbmNsdWRlLXJlbW92ZScpIG9yIGNhdGVnb3J5IG5vdCBpbiBD'
    'QVRFR09SSUVTOnJhaXNlIFZhbHVlRXJyb3IoJ9Cd0LXQuNC30LLQtdGB0YLQvdC+0LUg0LTQtdC50YHRgtCy0LjQtSDRgdC/'
    '0LjRgdC60LAgVlBOLicpCiAgaWYgY2F0ZWdvcnk9PSdwb3J0cycgYW5kIHN0cih2YWx1ZSkuY291bnQoJzonKT09MTp2YWx1'
    'ZT1zdHIodmFsdWUpKyc6b3V0JwogIHZhbHVlPW5vcm1hbGl6ZShjYXRlZ29yeSx2YWx1ZSkKICBpZiBjYXRlZ29yeT09J3Bv'
    'cnRzJyBhbmQgbm90IHZhbHVlLmVuZHN3aXRoKCc6b3V0Jyk6cmFpc2UgVmFsdWVFcnJvcign0JIg0YHQv9C40YHQutC1IFZQ'
    'TiDQstGL0LHQuNGA0LDRjtGC0YHRjyDQuNGB0YXQvtC00Y/RidC40LUg0L/QvtGA0YLRiyAoOm91dCk7INC+0YLQstC10YLR'
    'iyDRgdC10YDQstC10YDQvtCyINC+0YHRgtCw0Y7RgtGB0Y8gRElSRUNULicpCiAgaWYgYWN0aW9uPT0naW5jbHVkZS1hZGQn'
    'IGFuZCB2YWx1ZSBub3QgaW4gcFsnaW5jbHVkZSddW2NhdGVnb3J5XTpwWydpbmNsdWRlJ11bY2F0ZWdvcnldLmFwcGVuZCh2'
    'YWx1ZSkKICBpZiBhY3Rpb249PSdpbmNsdWRlLXJlbW92ZSc6cFsnaW5jbHVkZSddW2NhdGVnb3J5XT1beCBmb3IgeCBpbiBw'
    'WydpbmNsdWRlJ11bY2F0ZWdvcnldIGlmIHghPXZhbHVlXQogZWxpZiBhY3Rpb249PSd3YXlkcm9pZCc6cFsnd2F5ZHJvaWRf'
    'ZGlyZWN0J109Ym9vbChzdGF0ZSkKIGVsaWYgYWN0aW9uPT0nYmFzZSc6CiAgaWYgY2F0ZWdvcnkgbm90IGluIEJBU0Ugb3Ig'
    'dmFsdWUgbm90IGluIHtlWydpZCddIGZvciBlIGluIEJBU0VbY2F0ZWdvcnldfTpyYWlzZSBWYWx1ZUVycm9yKCfQndC10LjQ'
    't9Cy0LXRgdGC0L3QvtC1INCx0LDQt9C+0LLQvtC1INC/0YDQsNCy0LjQu9C+LicpCiAga2V5PWNhdGVnb3J5Kyc6Jyt2YWx1'
    'ZQogIHBbJ2Rpc2FibGVkX2Jhc2UnXT1beCBmb3IgeCBpbiBwWydkaXNhYmxlZF9iYXNlJ10gaWYgeCE9a2V5XQogIGlmIG5v'
    'dCBzdGF0ZTpwWydkaXNhYmxlZF9iYXNlJ10uYXBwZW5kKGtleSkKIGVsaWYgYWN0aW9uIGluICgnYWRkJywncmVtb3ZlJyk6'
    'CiAgaWYgY2F0ZWdvcnkgbm90IGluIENBVEVHT1JJRVM6cmFpc2UgVmFsdWVFcnJvcign0J3QtdC40LfQstC10YHRgtC90LDR'
    'jyDQutCw0YLQtdCz0L7RgNC40Y8uJykKICB2YWx1ZT1ub3JtYWxpemUoY2F0ZWdvcnksdmFsdWUpCiAgaWYgYWN0aW9uPT0n'
    'YWRkJyBhbmQgdmFsdWUgbm90IGluIHBbY2F0ZWdvcnldOnBbY2F0ZWdvcnldLmFwcGVuZCh2YWx1ZSkKICBpZiBhY3Rpb249'
    'PSdyZW1vdmUnOnBbY2F0ZWdvcnldPVt4IGZvciB4IGluIHBbY2F0ZWdvcnldIGlmIHghPXZhbHVlXQogZWxzZTpyYWlzZSBW'
    'YWx1ZUVycm9yKCfQndC10LjQt9Cy0LXRgdGC0L3QvtC1INC00LXQudGB0YLQstC40LUuJykKIGlmIHA9PW9sZDpyZXR1cm4g'
    'cHVibGljKCkKIGlmIHR1bm5lbC5mdWxsX2d1YXJkX2FjdGl2ZSgpIGFuZCBub3QgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJyt0'
    'dW5uZWwuRlVMTF9IT1NUKS5leGlzdHMoKToKICByYWlzZSBSdW50aW1lRXJyb3IoJ1ZQTiDQstC+0YHRgdGC0LDQvdCw0LLQ'
    'u9C40LLQsNC10YLRgdGPLiDQn9C+0LLRgtC+0YDQuNGC0LUg0LjQt9C80LXQvdC10L3QuNC1INC/0YDQsNCy0LjQuyDQv9C+'
    '0YHQu9C1INC/0L7QtNC60LvRjtGH0LXQvdC40Y87INC/0YDQtdC20L3QuNC1INC/0YDQsNCy0LjQu9CwINGB0L7RhdGA0LDQ'
    'vdC10L3Riy4nKQogaWYgYWN0aW9uPT0nbW9kZSc6CiAgIyBBbiB1cGRhdGUgY2FuIGxlYXZlIHRoZSBvbGQgd29ya2VyIHJ1'
    'bm5pbmcgdG8gcHJlc2VydmUgYSBsaXZlIHR1bm5lbC4gQQogICMgd29ya2VyIGZyb20gYmVmb3JlIGluY2x1ZGUgbW9kZSB3'
    'b3VsZCByZWFwcGx5IGZ1bGwgbW9kZSBvbiBpdHMgbmV4dCByZXRyeS4KICBtYWluX3BpZD10dW5uZWwuY29tbWFuZChbJ3N5'
    'c3RlbWN0bCcsJ3Nob3cnLCctcCcsJ01haW5QSUQnLCctLXZhbHVlJyx0dW5uZWwuVU5JVF0sY2hlY2s9RmFsc2UpLnN0ZG91'
    'dC5zdHJpcCgpCiAgaWYgbWFpbl9waWQuaXNkZWNpbWFsKCkgYW5kIG1haW5fcGlkIT0nMCcgYW5kIG1haW5fcGlkIT1zdHIo'
    'dHVubmVsLnNhdmVkKCkuZ2V0KCdyb3V0aW5nX3dvcmtlcl9waWQnKSk6CiAgIHJhaXNlIFJ1bnRpbWVFcnJvcign0KDQsNCx'
    '0L7RgtCw0LXRgiDRgtGD0L3QvdC10LvRjCwg0LfQsNC/0YPRidC10L3QvdGL0Lkg0LTQviDQvtCx0L3QvtCy0LvQtdC90LjR'
    'jy4g0JLRi9C/0L7Qu9C90LjRgtC1IHZwbiByZXBhaXIsINC30LDRgtC10Lwg0L/QvtCy0YLQvtGA0LjRgtC1INGB0LzQtdC9'
    '0YMg0YDQtdC20LjQvNCwLicpCiBzYXZlKHApCiBpZiB0dW5uZWwuZnVsbF9ndWFyZF9hY3RpdmUoKSBhbmQgUGF0aCgnL3N5'
    'cy9jbGFzcy9uZXQvJyt0dW5uZWwuRlVMTF9IT1NUKS5leGlzdHMoKToKICB0cnk6YXBwbHkoKQogIGV4Y2VwdCBFeGNlcHRp'
    'b246CiAgIHNhdmUob2xkKQogICB0cnk6YXBwbHkoKQogICBleGNlcHQgRXhjZXB0aW9uOnBhc3MKICAgcmFpc2UKIHJldHVy'
    'biBwdWJsaWMoKQoKZGVmIGVuc3VyZV9yb3V0ZSgpOgogaWYgUGF0aCgnL3N5cy9jbGFzcy9uZXQvJytUVU4pLmV4aXN0cygp'
    'OgogIHR1bm5lbC5jb21tYW5kKFsnaXAnLCdyb3V0ZScsJ3JlcGxhY2UnLCdkZWZhdWx0JywnZGV2JyxUVU4sJ21ldHJpYycs'
    'JzEwJywndGFibGUnLHR1bm5lbC5GVUxMX1RBQkxFXSkKIGVsc2U6cmFpc2UgUnVudGltZUVycm9yKCdwb2xpY3lfZW5naW5l'
    'X3VuYXZhaWxhYmxlJykK'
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
    'Jyd9ClhGUk09eydYZnJtSW5FcnJvcicsJ1hmcm1Jbk5vU3RhdGVzJywnWGZybUluU3RhdGVQcm90b0Vycm9yJywnWGZybUlu'
    'U3RhdGVTZXFFcnJvcicsJ1hmcm1JblN0YXRlRXhwaXJlZCcsJ1hmcm1JblN0YXRlTWlzbWF0Y2gnLCdYZnJtSW5UbXBsTWlz'
    'bWF0Y2gnLCdYZnJtSW5Ob1BvbHMnLCdYZnJtSW5Qb2xCbG9jaycsJ1hmcm1PdXRFcnJvcicsJ1hmcm1PdXROb1N0YXRlcycs'
    'J1hmcm1PdXRTdGF0ZUV4cGlyZWQnLCdYZnJtT3V0UG9sQmxvY2snfQpOVU1CRVJTPVhGUk18eydkb3dubG9hZF9tYnBzJywn'
    'dXBsb2FkX21icHMnLCdsYXRlbmN5X21zJywnc2NvcmUnLCdsb3NzZXMnLCdzYW1wbGVfYnl0ZXMnLCdyeF9ieXRlcycsJ3R4'
    'X2J5dGVzJywncnhfcGFja2V0cycsJ3R4X3BhY2tldHMnLCdyeF9lcnJvcnMnLCd0eF9lcnJvcnMnLCdyeF9kcm9wcGVkJywn'
    'dHhfZHJvcHBlZCd9CmRlZiBudW1iZXIodik6CiBpZiB0eXBlKHYpIG5vdCBpbiAoaW50LGZsb2F0KSBvciBub3QgbWF0aC5p'
    'c2Zpbml0ZSh2KSBvciBub3QgMDw9djw9MioqNjM6cmFpc2UgVmFsdWVFcnJvcignbWV0cmljJykKIHJldHVybiByb3VuZCh2'
    'LDMpIGlmIGlzaW5zdGFuY2UodixmbG9hdCkgZWxzZSB2CgpkZWYgY2xlYW5fYnVuZGxlKGJvZHkpOgogaWYgbm90IGlzaW5z'
    'dGFuY2UoYm9keSxkaWN0KSBvciBib2R5LmdldCgnc2NoZW1hJykhPTEgb3IgYm9keS5nZXQoJ2V2ZW50JykhPSdzdXBwb3J0'
    'X2J1bmRsZScgb3IgYm9keS5nZXQoJ2NvbnNlbnQnKSBpcyBub3QgVHJ1ZTpyYWlzZSBWYWx1ZUVycm9yKCdjb25zZW50JykK'
    'IGlmIG5vdCByZS5mdWxsbWF0Y2goJ1thLWYwLTldezMyfScsc3RyKGJvZHkuZ2V0KCdyZXBvcnRfaWQnLCcnKSkpOnJhaXNl'
    'IFZhbHVlRXJyb3IoJ3JlcG9ydF9pZCcpCiB2ZXJzaW9uPWJvZHkuZ2V0KCdtYW5hZ2VyJywnJykKIGlmIG5vdCBpc2luc3Rh'
    'bmNlKHZlcnNpb24sc3RyKSBvciBub3QgcmUuZnVsbG1hdGNoKHInXGQrXC5cZCtcLlxkKycsdmVyc2lvbik6cmFpc2UgVmFs'
    'dWVFcnJvcigndmVyc2lvbicpCiBpZiBib2R5LmdldCgnYXJjaGl0ZWN0dXJlJykgbm90IGluIHsneDg2XzY0JywnYWFyY2g2'
    'NCcsJ3Jpc2N2NjQnLCdvdGhlcid9OnJhaXNlIFZhbHVlRXJyb3IoJ2FyY2hpdGVjdHVyZScpCiBpZiBib2R5LmdldCgnc3lz'
    'dGVtJykgbm90IGluIHsnYXJjaCcsJ2VuZGVhdm91cm9zJywnZmVkb3JhJywnc3RlYW1vcycsJ2RlYmlhbicsJ3VidW50dScs'
    'J290aGVyJ306cmFpc2UgVmFsdWVFcnJvcignc3lzdGVtJykKIHJlc3VsdD17azpib2R5W2tdIGZvciBrIGluICgnc2NoZW1h'
    'JywnZXZlbnQnLCdjb25zZW50JywncmVwb3J0X2lkJywnbWFuYWdlcicsJ2FyY2hpdGVjdHVyZScsJ3N5c3RlbScpfQogcmVz'
    'dWx0Wyd0aW1lJ109bnVtYmVyKGJvZHkuZ2V0KCd0aW1lJywwKSkKIGV2ZW50cz1ib2R5LmdldCgnZXZlbnRzJyxbXSkKIGlm'
    'IG5vdCBpc2luc3RhbmNlKGV2ZW50cyxsaXN0KSBvciBsZW4oZXZlbnRzKT4xMjg6cmFpc2UgVmFsdWVFcnJvcignZXZlbnRz'
    'JykKIHJlc3VsdFsnZXZlbnRzJ109W10KIGZvciBpdGVtIGluIGV2ZW50czoKICBpZiBub3QgaXNpbnN0YW5jZShpdGVtLGRp'
    'Y3QpIG9yIGl0ZW0uZ2V0KCdwaGFzZScpIG5vdCBpbiBQSEFTRVMgb3IgaXRlbS5nZXQoJ2NvZGUnLCcnKSBub3QgaW4gQ09E'
    'RVMgb3IgaXRlbS5nZXQoJ3BhdGgnLCcnKSBub3QgaW4gUEFUSFM6cmFpc2UgVmFsdWVFcnJvcignZXZlbnQnKQogIHJlc3Vs'
    'dFsnZXZlbnRzJ10uYXBwZW5kKHsndGltZSc6bnVtYmVyKGl0ZW1bJ3RpbWUnXSksJ3BoYXNlJzppdGVtWydwaGFzZSddLCdj'
    'b2RlJzppdGVtLmdldCgnY29kZScsJycpLCdwYXRoJzppdGVtLmdldCgncGF0aCcsJycpLCdhY3RpdmUnOml0ZW0uZ2V0KCdh'
    'Y3RpdmUnKSBpcyBUcnVlfSkKIHN0YXRlPWJvZHkuZ2V0KCdzdGF0ZScse30pCiBpZiBub3QgaXNpbnN0YW5jZShzdGF0ZSxk'
    'aWN0KTpyYWlzZSBWYWx1ZUVycm9yKCdzdGF0ZScpCiByZXN1bHRbJ3N0YXRlJ109e2s6c3RhdGUuZ2V0KGspIGlzIFRydWUg'
    'Zm9yIGsgaW4gKCdhY3RpdmUnLCdndWFyZCcsJ25hbWVzcGFjZScsJ2Ruc19mYWxsYmFjaycpfQogcmVzdWx0WydwYXRocydd'
    'PXt9CiBwYXRocz1ib2R5LmdldCgncGF0aHMnLHt9KQogaWYgbm90IGlzaW5zdGFuY2UocGF0aHMsZGljdCkgb3IgbGVuKHBh'
    'dGhzKT5sZW4oUEFUSFMpLTE6cmFpc2UgVmFsdWVFcnJvcigncGF0aHMnKQogZm9yIG5hbWUsdmFsdWVzIGluIHBhdGhzLml0'
    'ZW1zKCk6CiAgaWYgbmFtZSBub3QgaW4gUEFUSFMteycnfTpyYWlzZSBWYWx1ZUVycm9yKCdwYXRoJykKICBpZiBub3QgaXNp'
    'bnN0YW5jZSh2YWx1ZXMsZGljdCk6cmFpc2UgVmFsdWVFcnJvcigncGF0aCcpCiAgcmVzdWx0WydwYXRocyddW25hbWVdPXtr'
    'Om51bWJlcih2KSBmb3Igayx2IGluIHZhbHVlcy5pdGVtcygpIGlmIGsgaW4gTlVNQkVSU30KIGNvdW50ZXJzPWJvZHkuZ2V0'
    'KCdjb3VudGVycycse30pCiBpZiBub3QgaXNpbnN0YW5jZShjb3VudGVycyxkaWN0KTpyYWlzZSBWYWx1ZUVycm9yKCdjb3Vu'
    'dGVycycpCiByZXN1bHRbJ2NvdW50ZXJzJ109e2s6bnVtYmVyKHYpIGZvciBrLHYgaW4gY291bnRlcnMuaXRlbXMoKSBpZiBr'
    'IGluIE5VTUJFUlN9CiByZXR1cm4gcmVzdWx0CgpkZWYgcmVjb3JkKHJvb3Qsd3JpdGUsZGF0YSk6CiBldmVudD17J3RpbWUn'
    'OmludCh0aW1lLnRpbWUoKSksJ3BoYXNlJzpkYXRhLmdldCgncGhhc2UnKSBpZiBkYXRhLmdldCgncGhhc2UnKSBpbiBQSEFT'
    'RVMgZWxzZSAnZmFpbGVkJywKICAgICAgICAnY29kZSc6ZGF0YS5nZXQoJ2Vycm9yX2NvZGUnLCcnKSBpZiBkYXRhLmdldCgn'
    'ZXJyb3JfY29kZScsJycpIGluIENPREVTIGVsc2UgJ290aGVyJywKICAgICAgICAncGF0aCc6ZGF0YS5nZXQoJ3BhdGgnLCcn'
    'KSBpZiBkYXRhLmdldCgncGF0aCcsJycpIGluIFBBVEhTIGVsc2UgJycsICdhY3RpdmUnOmRhdGEuZ2V0KCdhY3RpdmUnKSBp'
    'cyBUcnVlfQogcGF0aD1yb290LydldmVudHMuanNvbicKIHRyeTpldmVudHM9anNvbi5sb2FkcyhwYXRoLnJlYWRfdGV4dCgp'
    'KQogZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IpOmV2ZW50cz1bXQogaWYgbm90IGV2ZW50cyBvciBhbnkoZXZlbnRzWy0x'
    'XS5nZXQoaykhPWV2ZW50W2tdIGZvciBrIGluICgncGhhc2UnLCdjb2RlJywncGF0aCcsJ2FjdGl2ZScpKToKICB3cml0ZShw'
    'YXRoLGpzb24uZHVtcHMoKGV2ZW50cytbZXZlbnRdKVstMTI4Ol0pKQoKZGVmIHByZXBhcmUodHVubmVsLHZlcnNpb24pOgog'
    'dHJ5OmV2ZW50cz1qc29uLmxvYWRzKCh0dW5uZWwuUk9PVC8nZXZlbnRzLmpzb24nKS5yZWFkX3RleHQoKSkKIGV4Y2VwdCAo'
    'T1NFcnJvcixWYWx1ZUVycm9yKTpldmVudHM9W10KIHRyeTpwYXRocz1qc29uLmxvYWRzKCh0dW5uZWwuUk9PVC8ncmFua2lu'
    'Zy5qc29uJykucmVhZF90ZXh0KCkpWydlbnRyaWVzJ10KIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLEtleUVycm9yKTpw'
    'YXRocz17fQogdHJ5Om5ldHdvcms9anNvbi5sb2Fkcyh0dW5uZWwuZnVsbF9zdGF0ZSgpLnJlYWRfdGV4dCgpKQogZXhjZXB0'
    'IChPU0Vycm9yLFZhbHVlRXJyb3IpOm5ldHdvcms9e30KIHRyeTpzeXN0ZW09cGxhdGZvcm0uZnJlZWRlc2t0b3Bfb3NfcmVs'
    'ZWFzZSgpLmdldCgnSUQnLCdvdGhlcicpCiBleGNlcHQgT1NFcnJvcjpzeXN0ZW09J290aGVyJwogaWYgc3lzdGVtIG5vdCBp'
    'biB7J2FyY2gnLCdlbmRlYXZvdXJvcycsJ2ZlZG9yYScsJ3N0ZWFtb3MnLCdkZWJpYW4nLCd1YnVudHUnfTpzeXN0ZW09J290'
    'aGVyJwogYXJjaD1wbGF0Zm9ybS5tYWNoaW5lKCk7YXJjaD1hcmNoIGlmIGFyY2ggaW4geyd4ODZfNjQnLCdhYXJjaDY0Jywn'
    'cmlzY3Y2NCd9IGVsc2UgJ290aGVyJwogY291bnRlcnM9e30KICMgT25seSB0aGUgVlBOJ3Mgb3duIGludGVyZmFjZSwgbm8g'
    'cHJvY2VzcyBsaXN0IG9yIHJlbW90ZSBhZGRyZXNzZXMuCiBzdGF0cz1QYXRoKCcvc3lzL2NsYXNzL25ldCcpL3R1bm5lbC5G'
    'VUxMX0hPU1QvJ3N0YXRpc3RpY3MnCiBmb3Iga2V5IGluICgncnhfYnl0ZXMnLCd0eF9ieXRlcycsJ3J4X3BhY2tldHMnLCd0'
    'eF9wYWNrZXRzJywncnhfZXJyb3JzJywndHhfZXJyb3JzJywncnhfZHJvcHBlZCcsJ3R4X2Ryb3BwZWQnKToKICB0cnk6Y291'
    'bnRlcnNba2V5XT1pbnQoKHN0YXRzL2tleSkucmVhZF90ZXh0KCkpCiAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IpOnBh'
    'c3MKIGlmIFBhdGgoJy9ydW4vbmV0bnMnLHR1bm5lbC5OUykuZXhpc3RzKCk6CiAgdHJ5OgogICByZXN1bHQ9dHVubmVsLmlu'
    'c2lkZShbJ2NhdCcsJy9wcm9jL25ldC94ZnJtX3N0YXQnXSxjaGVjaz1GYWxzZSx0aW1lb3V0PTIpCiAgIGZvciBsaW5lIGlu'
    'IHJlc3VsdC5zdGRvdXQuc3BsaXRsaW5lcygpOgogICAga2V5LHZhbHVlPWxpbmUuc3BsaXQoKQogICAgaWYga2V5IGluIFhG'
    'Uk06Y291bnRlcnNba2V5XT1pbnQodmFsdWUpCiAgZXhjZXB0IChPU0Vycm9yLFZhbHVlRXJyb3IsUnVudGltZUVycm9yLHN1'
    'YnByb2Nlc3MuVGltZW91dEV4cGlyZWQpOnBhc3MKIHJlcG9ydD1jbGVhbl9idW5kbGUoeydzY2hlbWEnOjEsJ2V2ZW50Jzon'
    'c3VwcG9ydF9idW5kbGUnLCdjb25zZW50JzpUcnVlLCdyZXBvcnRfaWQnOnNlY3JldHMudG9rZW5faGV4KDE2KSwKICAgJ21h'
    'bmFnZXInOnZlcnNpb24sJ3RpbWUnOmludCh0aW1lLnRpbWUoKSksJ2FyY2hpdGVjdHVyZSc6YXJjaCwnc3lzdGVtJzpzeXN0'
    'ZW0sJ2V2ZW50cyc6ZXZlbnRzLAogICAncGF0aHMnOnBhdGhzLCdjb3VudGVycyc6Y291bnRlcnMsJ3N0YXRlJzp7J2FjdGl2'
    'ZSc6dHVubmVsLnNhdmVkKCkuZ2V0KCdhY3RpdmUnLEZhbHNlKSwKICAgICdndWFyZCc6dHVubmVsLmZ1bGxfZ3VhcmRfYWN0'
    'aXZlKCksJ25hbWVzcGFjZSc6UGF0aCgnL3J1bi9uZXRucycsdHVubmVsLk5TKS5leGlzdHMoKSwnZG5zX2ZhbGxiYWNrJzpu'
    'ZXR3b3JrLmdldCgnZG5zX2ZhbGxiYWNrJyxGYWxzZSl9fSkKICMgUHJlcGFyaW5nIGEgcHJldmlldyBpcyBuZXZlciBwZXJt'
    'aXNzaW9uIHRvIHRyYW5zbWl0IGl0LgogcmVwb3J0Wydjb25zZW50J109RmFsc2UKIHR1bm5lbC53cml0ZSh0dW5uZWwuUk9P'
    'VC8nc3VwcG9ydC1wcmV2aWV3Lmpzb24nLGpzb24uZHVtcHMocmVwb3J0LGVuc3VyZV9hc2NpaT1GYWxzZSxpbmRlbnQ9Mikp'
    'CiByZXR1cm4gcmVwb3J0CgpkZWYgc2VuZCh0dW5uZWwscmVwb3J0X2lkLGNvbnNlbnQpOgogaWYgY29uc2VudCBpcyBub3Qg'
    'VHJ1ZTpyYWlzZSBWYWx1ZUVycm9yKCfQlNC70Y8g0L7RgtC/0YDQsNCy0LrQuCDRgtGA0LXQsdGD0LXRgtGB0Y8g0Y/QstC9'
    '0L7QtSDRgdC+0LPQu9Cw0YHQuNC1LicpCiByZXBvcnQ9anNvbi5sb2FkcygodHVubmVsLlJPT1QvJ3N1cHBvcnQtcHJldmll'
    'dy5qc29uJykucmVhZF90ZXh0KCkpCiBpZiByZXBvcnQuZ2V0KCdyZXBvcnRfaWQnKSE9cmVwb3J0X2lkIG9yIHRpbWUudGlt'
    'ZSgpLXJlcG9ydC5nZXQoJ3RpbWUnLDApPjg2NDAwOnJhaXNlIFZhbHVlRXJyb3IoJ9Ch0L3QsNGH0LDQu9CwINC/0L7QtNCz'
    '0L7RgtC+0LLRjNGC0LUg0L3QvtCy0YvQuSDQvtGC0YfRkdGCLicpCiByZXBvcnRbJ2NvbnNlbnQnXT1UcnVlO3JlcG9ydD1j'
    'bGVhbl9idW5kbGUocmVwb3J0KQogIyBOZXZlciBpbnN0YWxsIGEgYnlwYXNzIGFyb3VuZCBhbiBhY3RpdmUga2lsbCBzd2l0'
    'Y2ggdG8gdXBsb2FkIGEgcmVwb3J0LgogaWYgUGF0aCgnL3J1bi9uZXRucycsdHVubmVsLk5TKS5leGlzdHMoKSBhbmQgdHVu'
    'bmVsLmluc3RhbGxlZCgpOgogIHRyeTpzZWxlY3RlZD1qc29uLmxvYWRzKCh0dW5uZWwuUk9PVC8nYWN0aXZlLXBhdGguanNv'
    'bicpLnJlYWRfdGV4dCgpKVsnaWQnXQogIGV4Y2VwdCAoT1NFcnJvcixWYWx1ZUVycm9yLEtleUVycm9yKTpzZWxlY3RlZD0n'
    'cnUtdWRwJwogIGNhbmRpZGF0ZT1uZXh0KHggZm9yIHggaW4gdHVubmVsLkNBTkRJREFURVMgaWYgeFsnaWQnXT09c2VsZWN0'
    'ZWQpCiAgd2l0aCB0dW5uZWwubmFtZXNwYWNlKCk6cmVwbHk9dHVubmVsLnRsc19yZXF1ZXN0KHR1bm5lbC5IRUFMVEgsJy9y'
    'ZXBvcnQnLHJlcG9ydCxjbGllbnQ9VHJ1ZSxpZGVudGl0eT1jYW5kaWRhdGVbJ2lkZW50aXR5J10pCiBlbGlmIG5vdCB0dW5u'
    'ZWwuZnVsbF9ndWFyZF9hY3RpdmUoKToKICByZXBseT10dW5uZWwudGxzX3JlcXVlc3QodHVubmVsLlNFUlZFUiwnL3JlcG9y'
    'dCcscmVwb3J0LGNsaWVudD1UcnVlKQogZWxzZTpyYWlzZSBSdW50aW1lRXJyb3IoJ9CX0LDRidC40YLQsCDQsdC70L7QutC4'
    '0YDRg9C10YIg0YHQtdGC0YwuINCe0YLRh9GR0YIg0YHQvtGF0YDQsNC90ZHQvTsg0L7RgtC/0YDQsNCy0YzRgtC1INC/0L7R'
    'gdC70LUg0LLQvtGB0YHRgtCw0L3QvtCy0LvQtdC90LjRjyDQuNC70Lgg0Y/QstC90L7Qs9C+INC+0YLQutC70Y7Rh9C10L3Q'
    'uNGPIFZQTi4nKQogaWYgcmVwbHkuZ2V0KCdhY2NlcHRlZCcpIGlzIG5vdCBUcnVlIG9yIHJlcGx5LmdldCgncmVwb3J0X2lk'
    'JykhPXJlcG9ydF9pZDpyYWlzZSBSdW50aW1lRXJyb3IoJ9Ch0LXRgNCy0LXRgCDQvdC1INC/0L7QtNGC0LLQtdGA0LTQuNC7'
    'INC/0L7Qu9GD0YfQtdC90LjQtSDQvtGC0YfRkdGC0LAuJykKIHJldHVybiByZXBvcnRfaWQK'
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
  run(['pacman','-S','--needed','--noconfirm','qt6-declarative'],timeout=300)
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
 if not has_token:print('Для нового VPN нужен клиентский токен: откройте Evgenium Network или выполните vpn token save.')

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
 elif action=='update':manager_update_manifest(settings,settings['manager_manifest_url'])
 elif action in ('add','remove','base','waydroid'):
  if action in ('base','waydroid') and not isinstance(data.get('enabled'),bool):fail('Ожидался переключатель.')
  policy.change(action,str(data.get('category','')),str(data.get('value','')),data.get('enabled'))
 else:fail('Неизвестное действие.')

def operation_requires_lock(args):
 return args.cmd not in (None,'status','version','logs','rules','watch','live-support','internal-live-support','internal-public-port','internal-waydroid-watch','internal-vpn-tunnel','internal-vpn-tunnel-cleanup','internal-tls-client','internal-vpn-pause-main') and not (args.cmd=='ui' and args.ui_cmd in ('state','running'))

def self_test():
 assert re.fullmatch(r'\d+\.\d+\.\d+',MANAGER_VERSION)
 assert policy.config(policy.defaults())['outbounds'][0]['protocol']=='freedom'
 for source in (STANDALONE_GUI_PY_B64,VPN_TUNNEL_PY_B64,NETWORK_POLICY_PY_B64,SUPPORT_REPORTS_PY_B64,PATH_RANKING_PY_B64,TLS_TRANSPORT_PY_B64):compile(base64.b64decode(source),'embedded','exec')
 assert 'VLESS' not in base64.b64decode(STANDALONE_GUI_QML_B64).decode()
 print('Evgenium token VPN self-test OK')

def terminal_status(st=None,check_ip=False):
 st=st or status_data();t=st['tunnel'];p=st['policy']
 print('Evgenium '+MANAGER_VERSION)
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
 p=argparse.ArgumentParser(prog='vpn',description='Evgenium: VPN для всего трафика или только выбранных приложений и адресов')
 p.add_argument('--self-test',action='store_true')
 sub=p.add_subparsers(dest='cmd')
 for name in ('on','repair','toggle'):
  a=sub.add_parser(name,help={'on':'Подключить и показать этапы','repair':'Восстановить соединение','toggle':'Переключить VPN'}[name]);a.add_argument('--no-wait',action='store_true',help='Запустить в фоне')
 for name in ('off','rules','watch','update','version','internal-sync','internal-after-update','internal-waydroid-watch','internal-vpn-tunnel','internal-vpn-tunnel-cleanup','internal-tls-client','internal-vpn-pause-main','manager-rollback'):sub.add_parser(name)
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
  elif cmd=='update':manager_update_manifest(settings,settings['manager_manifest_url'])
  elif cmd in ('internal-sync','internal-after-update'):finish_installation(settings)
  elif cmd=='manager-rollback':manager_rollback()
  elif cmd=='gui':(cmd_gui_install if args.operation=='install' else cmd_gui_remove)(settings)
  elif cmd=='widget':(cmd_widget_install if args.operation=='install' else cmd_widget_remove)(settings)
  elif cmd=='logs':print(run(['journalctl','-u',vpn_tunnel.UNIT,'-u',policy.SERVICE,'-n',str(max(1,min(args.n,500))),'--no-pager'],capture=True).stdout)
  elif cmd=='version':print('Evgenium '+MANAGER_VERSION)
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
