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

MANAGER_VERSION = "0.6.4"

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

STANDALONE_GUI_PY_B64 = (
    'IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwpmcm9tIF9fZnV0dXJlX18gaW1wb3J0IGFubm90YXRpb25zCgppbXBvcnQgYmFzZTY0'
    'CmltcG9ydCBodHRwLnNlcnZlcgppbXBvcnQganNvbgppbXBvcnQgb3MKaW1wb3J0IHBhdGhsaWIKaW1wb3J0IHNlY3JldHMK'
    'aW1wb3J0IHNodXRpbAppbXBvcnQgc3VicHJvY2VzcwppbXBvcnQgc3lzCmltcG9ydCB0aHJlYWRpbmcKaW1wb3J0IHVybGxp'
    'Yi5wYXJzZQoKQVBQX05BTUUgPSAiRXZnZW5pdW0gTmV0d29yayIKVlBOID0gIi91c3IvbG9jYWwvYmluL3ZwbiIKSEVSRSA9'
    'IHBhdGhsaWIuUGF0aChfX2ZpbGVfXykucmVzb2x2ZSgpLnBhcmVudApRTUxfRklMRSA9IEhFUkUgLyAiZXZnZW5pdW1fZ3Vp'
    'LnFtbCIKTUFYX0JPRFkgPSA2NCAqIDEwMjQKCgpkZWYgZmluZF9xbWxfcnVudGltZSgpIC0+IHN0ciB8IE5vbmU6CiAgICBm'
    'b3IgY2FuZGlkYXRlIGluICgKICAgICAgICAiL3Vzci9iaW4vcW1sNiIsCiAgICAgICAgIi91c3IvYmluL3FtbC1xdDYiLAog'
    'ICAgICAgICIvdXNyL2xpYi9xdDYvYmluL3FtbCIsCiAgICAgICAgIi91c3IvbGliNjQvcXQ2L2Jpbi9xbWwiLAogICAgICAg'
    'ICIvdXNyL2Jpbi9xbWwiLAogICAgKToKICAgICAgICBpZiBwYXRobGliLlBhdGgoY2FuZGlkYXRlKS5pc19maWxlKCkgYW5k'
    'IG9zLmFjY2VzcyhjYW5kaWRhdGUsIG9zLlhfT0spOgogICAgICAgICAgICByZXR1cm4gY2FuZGlkYXRlCiAgICByZXR1cm4g'
    'c2h1dGlsLndoaWNoKCJxbWw2Iikgb3Igc2h1dGlsLndoaWNoKCJxbWwtcXQ2Iikgb3Igc2h1dGlsLndoaWNoKCJxbWwiKQoK'
    'CmRlZiBydW5fdnBuKGFyZ3M6IGxpc3Rbc3RyXSwgdGltZW91dDogaW50ID0gNzUwLCBzZWNyZXRfaW5wdXQ6IHN0ciB8IE5v'
    'bmUgPSBOb25lKSAtPiBzdHI6CiAgICBzdGRpbl9vcHRpb25zID0geyJpbnB1dCI6IHNlY3JldF9pbnB1dH0gaWYgc2VjcmV0'
    'X2lucHV0IGlzIG5vdCBOb25lIGVsc2UgeyJzdGRpbiI6IHN1YnByb2Nlc3MuREVWTlVMTH0KICAgIGNwID0gc3VicHJvY2Vz'
    'cy5ydW4oCiAgICAgICAgW1ZQTiwgKmFyZ3NdLAogICAgICAgIHRleHQ9VHJ1ZSwKICAgICAgICBzdGRvdXQ9c3VicHJvY2Vz'
    'cy5QSVBFLAogICAgICAgIHN0ZGVycj1zdWJwcm9jZXNzLlBJUEUsCiAgICAgICAgdGltZW91dD10aW1lb3V0LAogICAgICAg'
    'ICoqc3RkaW5fb3B0aW9ucywKICAgICAgICBjaGVjaz1GYWxzZSwKICAgICkKICAgIGlmIGNwLnJldHVybmNvZGUgIT0gMDoK'
    'ICAgICAgICBkZXRhaWwgPSAoY3Auc3RkZXJyIG9yIGNwLnN0ZG91dCBvciBmImV4aXQge2NwLnJldHVybmNvZGV9Iikuc3Ry'
    'aXAoKQogICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcihkZXRhaWwpCiAgICByZXR1cm4gKGNwLnN0ZG91dCBvciAiIikuc3Ry'
    'aXAoKQoKCmRlZiBydW5fdnBuX2pzb24oYXJnczogbGlzdFtzdHJdKSAtPiBkaWN0OgogICAgcmF3ID0gcnVuX3Zwbihhcmdz'
    'LCB0aW1lb3V0PTEwKQogICAgdHJ5OgogICAgICAgIGRhdGEgPSBqc29uLmxvYWRzKHJhdykKICAgIGV4Y2VwdCBqc29uLkpT'
    'T05EZWNvZGVFcnJvciBhcyBleGM6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKGYiVlBOIE1hbmFnZXIg0LLQtdGA0L3R'
    'g9C7INC90LXQutC+0YDRgNC10LrRgtC90YvQuSBKU09OOiB7ZXhjfSIpIGZyb20gZXhjCiAgICBpZiBub3QgaXNpbnN0YW5j'
    'ZShkYXRhLCBkaWN0KToKICAgICAgICByYWlzZSBSdW50aW1lRXJyb3IoIlZQTiBNYW5hZ2VyINCy0LXRgNC90YPQuyDQvdC1'
    '0L7QttC40LTQsNC90L3Ri9C5INC+0YLQstC10YIuIikKICAgIHJldHVybiBkYXRhCgoKZGVmIGVuY29kZV91aV9wYXlsb2Fk'
    'KHBheWxvYWQ6IGRpY3QpIC0+IHN0cjoKICAgIHJhdyA9IGpzb24uZHVtcHMocGF5bG9hZCwgZW5zdXJlX2FzY2lpPUZhbHNl'
    'LCBzZXBhcmF0b3JzPSgiLCIsICI6IikpCiAgICBxdW90ZWQgPSB1cmxsaWIucGFyc2UucXVvdGUocmF3LCBzYWZlPSIiKQog'
    'ICAgcmV0dXJuIGJhc2U2NC5iNjRlbmNvZGUocXVvdGVkLmVuY29kZSgiYXNjaWkiKSkuZGVjb2RlKCJhc2NpaSIpCgoKY2xh'
    'c3MgQXBpU2VydmVyKGh0dHAuc2VydmVyLlRocmVhZGluZ0hUVFBTZXJ2ZXIpOgogICAgZGFlbW9uX3RocmVhZHMgPSBUcnVl'
    'CiAgICBhbGxvd19yZXVzZV9hZGRyZXNzID0gRmFsc2UKCiAgICBkZWYgX19pbml0X18oc2VsZiwgYWRkcmVzcywgaGFuZGxl'
    'ciwgdG9rZW46IHN0cik6CiAgICAgICAgc3VwZXIoKS5fX2luaXRfXyhhZGRyZXNzLCBoYW5kbGVyKQogICAgICAgIHNlbGYu'
    'dG9rZW4gPSB0b2tlbgoKCmNsYXNzIEhhbmRsZXIoaHR0cC5zZXJ2ZXIuQmFzZUhUVFBSZXF1ZXN0SGFuZGxlcik6CiAgICBz'
    'ZXJ2ZXI6IEFwaVNlcnZlcgoKICAgIGRlZiBsb2dfbWVzc2FnZShzZWxmLCBfZm9ybWF0OiBzdHIsICpfYXJncykgLT4gTm9u'
    'ZToKICAgICAgICByZXR1cm4KCiAgICBkZWYgX2hlYWRlcnMoc2VsZiwgc3RhdHVzOiBpbnQgPSAyMDAsIGNvbnRlbnRfdHlw'
    'ZTogc3RyID0gImFwcGxpY2F0aW9uL2pzb247IGNoYXJzZXQ9dXRmLTgiKSAtPiBOb25lOgogICAgICAgIHNlbGYuc2VuZF9y'
    'ZXNwb25zZShzdGF0dXMpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigiQ29udGVudC1UeXBlIiwgY29udGVudF90eXBlKQog'
    'ICAgICAgIHNlbGYuc2VuZF9oZWFkZXIoIkNhY2hlLUNvbnRyb2wiLCAibm8tc3RvcmUiKQogICAgICAgIHNlbGYuc2VuZF9o'
    'ZWFkZXIoIkFjY2Vzcy1Db250cm9sLUFsbG93LU9yaWdpbiIsICIqIikKICAgICAgICBzZWxmLnNlbmRfaGVhZGVyKCJBY2Nl'
    'c3MtQ29udHJvbC1BbGxvdy1IZWFkZXJzIiwgIkNvbnRlbnQtVHlwZSwgWC1Fdmdlbml1bS1Ub2tlbiIpCiAgICAgICAgc2Vs'
    'Zi5zZW5kX2hlYWRlcigiQWNjZXNzLUNvbnRyb2wtQWxsb3ctTWV0aG9kcyIsICJHRVQsIFBPU1QsIE9QVElPTlMiKQogICAg'
    'ICAgIHNlbGYuZW5kX2hlYWRlcnMoKQoKICAgIGRlZiBfanNvbihzZWxmLCBwYXlsb2FkOiBkaWN0LCBzdGF0dXM6IGludCA9'
    'IDIwMCkgLT4gTm9uZToKICAgICAgICBkYXRhID0ganNvbi5kdW1wcyhwYXlsb2FkLCBlbnN1cmVfYXNjaWk9RmFsc2UsIHNl'
    'cGFyYXRvcnM9KCIsIiwgIjoiKSkuZW5jb2RlKCJ1dGYtOCIpCiAgICAgICAgc2VsZi5zZW5kX3Jlc3BvbnNlKHN0YXR1cykK'
    'ICAgICAgICBzZWxmLnNlbmRfaGVhZGVyKCJDb250ZW50LVR5cGUiLCAiYXBwbGljYXRpb24vanNvbjsgY2hhcnNldD11dGYt'
    'OCIpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigiQ29udGVudC1MZW5ndGgiLCBzdHIobGVuKGRhdGEpKSkKICAgICAgICBz'
    'ZWxmLnNlbmRfaGVhZGVyKCJDYWNoZS1Db250cm9sIiwgIm5vLXN0b3JlIikKICAgICAgICBzZWxmLnNlbmRfaGVhZGVyKCJB'
    'Y2Nlc3MtQ29udHJvbC1BbGxvdy1PcmlnaW4iLCAiKiIpCiAgICAgICAgc2VsZi5zZW5kX2hlYWRlcigiQWNjZXNzLUNvbnRy'
    'b2wtQWxsb3ctSGVhZGVycyIsICJDb250ZW50LVR5cGUsIFgtRXZnZW5pdW0tVG9rZW4iKQogICAgICAgIHNlbGYuc2VuZF9o'
    'ZWFkZXIoIkFjY2Vzcy1Db250cm9sLUFsbG93LU1ldGhvZHMiLCAiR0VULCBQT1NULCBPUFRJT05TIikKICAgICAgICB0cnk6'
    'CiAgICAgICAgICAgIHNlbGYuZW5kX2hlYWRlcnMoKQogICAgICAgICAgICBzZWxmLndmaWxlLndyaXRlKGRhdGEpCiAgICAg'
    'ICAgZXhjZXB0IChCcm9rZW5QaXBlRXJyb3IsIENvbm5lY3Rpb25SZXNldEVycm9yKToKICAgICAgICAgICAgIyBUaGUgVUkg'
    'bWF5IGhhdmUgY2xvc2VkIG9yIGNhbmNlbGVkIGEgcG9sbC4gRG8gbm90IGVtaXQgYSBzZWNvbmQgcmVzcG9uc2UuCiAgICAg'
    'ICAgICAgIHJldHVybgoKICAgIGRlZiBfYXV0aG9yaXplZChzZWxmKSAtPiBib29sOgogICAgICAgIHJldHVybiBzZWNyZXRz'
    'LmNvbXBhcmVfZGlnZXN0KAogICAgICAgICAgICBzZWxmLmhlYWRlcnMuZ2V0KCJYLUV2Z2VuaXVtLVRva2VuIiwgIiIpLAog'
    'ICAgICAgICAgICBzZWxmLnNlcnZlci50b2tlbiwKICAgICAgICApCgogICAgZGVmIF9yZXF1aXJlX2F1dGgoc2VsZikgLT4g'
    'Ym9vbDoKICAgICAgICBpZiBzZWxmLl9hdXRob3JpemVkKCk6CiAgICAgICAgICAgIHJldHVybiBUcnVlCiAgICAgICAgc2Vs'
    'Zi5fanNvbih7Im9rIjogRmFsc2UsICJlcnJvciI6ICJ1bmF1dGhvcml6ZWQifSwgNDAzKQogICAgICAgIHJldHVybiBGYWxz'
    'ZQoKICAgIGRlZiBfcmVhZF9qc29uKHNlbGYpIC0+IGRpY3Q6CiAgICAgICAgdHJ5OgogICAgICAgICAgICBsZW5ndGggPSBp'
    'bnQoc2VsZi5oZWFkZXJzLmdldCgiQ29udGVudC1MZW5ndGgiLCAiMCIpKQogICAgICAgIGV4Y2VwdCBWYWx1ZUVycm9yIGFz'
    'IGV4YzoKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCLQndC10LrQvtGA0YDQtdC60YLQvdGL0LkgQ29udGVudC1M'
    'ZW5ndGguIikgZnJvbSBleGMKICAgICAgICBpZiBsZW5ndGggPCAwIG9yIGxlbmd0aCA+IE1BWF9CT0RZOgogICAgICAgICAg'
    'ICByYWlzZSBSdW50aW1lRXJyb3IoItCh0LvQuNGI0LrQvtC8INCx0L7Qu9GM0YjQvtC5INC30LDQv9GA0L7RgS4iKQogICAg'
    'ICAgIHJhdyA9IHNlbGYucmZpbGUucmVhZChsZW5ndGgpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBwYXlsb2FkID0ganNv'
    'bi5sb2FkcyhyYXcuZGVjb2RlKCJ1dGYtOCIpIGlmIHJhdyBlbHNlICJ7fSIpCiAgICAgICAgZXhjZXB0IChVbmljb2RlRGVj'
    'b2RlRXJyb3IsIGpzb24uSlNPTkRlY29kZUVycm9yKSBhcyBleGM6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcihm'
    'ItCd0LXQutC+0YDRgNC10LrRgtC90YvQuSBKU09OOiB7ZXhjfSIpIGZyb20gZXhjCiAgICAgICAgaWYgbm90IGlzaW5zdGFu'
    'Y2UocGF5bG9hZCwgZGljdCk6CiAgICAgICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcigi0J7QttC40LTQsNC70YHRjyBKU09O'
    'IG9iamVjdC4iKQogICAgICAgIHJldHVybiBwYXlsb2FkCgogICAgZGVmIGRvX09QVElPTlMoc2VsZikgLT4gTm9uZToKICAg'
    'ICAgICBzZWxmLl9oZWFkZXJzKDIwNCkKCiAgICBkZWYgZG9fR0VUKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgaWYgbm90IHNl'
    'bGYuX3JlcXVpcmVfYXV0aCgpOgogICAgICAgICAgICByZXR1cm4KICAgICAgICB0cnk6CiAgICAgICAgICAgIGlmIHNlbGYu'
    'cGF0aCA9PSAiL2FwaS9zdGF0ZSI6CiAgICAgICAgICAgICAgICBzZWxmLl9qc29uKHsib2siOiBUcnVlLCAic3RhdGUiOiBy'
    'dW5fdnBuX2pzb24oWyJ1aSIsICJzdGF0ZSJdKX0pCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgaWYgc2Vs'
    'Zi5wYXRoID09ICIvYXBpL3J1bm5pbmciOgogICAgICAgICAgICAgICAgc2VsZi5fanNvbih7Im9rIjogVHJ1ZSwgInJ1bm5p'
    'bmciOiBydW5fdnBuX2pzb24oWyJ1aSIsICJydW5uaW5nIl0pfSkKICAgICAgICAgICAgICAgIHJldHVybgogICAgICAgICAg'
    'ICBpZiBzZWxmLnBhdGggPT0gIi9hcGkvaGVhbHRoIjoKICAgICAgICAgICAgICAgIHNlbGYuX2pzb24oeyJvayI6IFRydWUs'
    'ICJhcHAiOiBBUFBfTkFNRX0pCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgc2VsZi5fanNvbih7Im9rIjog'
    'RmFsc2UsICJlcnJvciI6ICJub3QgZm91bmQifSwgNDA0KQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZXhjOgogICAg'
    'ICAgICAgICBzZWxmLl9qc29uKHsib2siOiBGYWxzZSwgImVycm9yIjogc3RyKGV4Yyl9LCA1MDApCgogICAgZGVmIGRvX1BP'
    'U1Qoc2VsZikgLT4gTm9uZToKICAgICAgICBpZiBub3Qgc2VsZi5fcmVxdWlyZV9hdXRoKCk6CiAgICAgICAgICAgIHJldHVy'
    'bgogICAgICAgIHRyeToKICAgICAgICAgICAgcGF5bG9hZCA9IHNlbGYuX3JlYWRfanNvbigpCiAgICAgICAgICAgIGlmIHNl'
    'bGYucGF0aCA9PSAiL2FwaS9hY3Rpb24iOgogICAgICAgICAgICAgICAgdG9rZW4gPSBlbmNvZGVfdWlfcGF5bG9hZChwYXls'
    'b2FkKQogICAgICAgICAgICAgICAgb3V0cHV0ID0gcnVuX3ZwbihbInVpIiwgImFjdGlvbiIsICItIl0sIHNlY3JldF9pbnB1'
    'dD10b2tlbikKICAgICAgICAgICAgICAgIHJlcGx5ID0geyJvayI6IFRydWUsICJvdXRwdXQiOiBvdXRwdXR9CiAgICAgICAg'
    'ICAgICAgICBpZiBwYXlsb2FkLmdldCgiYWN0aW9uIikgPT0gInRva2VuLXNhdmUiOgogICAgICAgICAgICAgICAgICAgIHJl'
    'cGx5WyJzdGF0ZSJdID0gcnVuX3Zwbl9qc29uKFsidWkiLCAic3RhdGUiXSkKICAgICAgICAgICAgICAgIHNlbGYuX2pzb24o'
    'cmVwbHkpCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgaWYgc2VsZi5wYXRoID09ICIvYXBpL3RvZ2dsZSI6'
    'CiAgICAgICAgICAgICAgICBvdXRwdXQgPSBydW5fdnBuKFsidG9nZ2xlIl0pCiAgICAgICAgICAgICAgICBzZWxmLl9qc29u'
    'KHsib2siOiBUcnVlLCAib3V0cHV0Ijogb3V0cHV0LCAic3RhdGUiOiBydW5fdnBuX2pzb24oWyJ1aSIsICJzdGF0ZSJdKX0p'
    'CiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgc2VsZi5fanNvbih7Im9rIjogRmFsc2UsICJlcnJvciI6ICJu'
    'b3QgZm91bmQifSwgNDA0KQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZXhjOgogICAgICAgICAgICBzZWxmLl9qc29u'
    'KHsib2siOiBGYWxzZSwgImVycm9yIjogc3RyKGV4Yyl9LCA1MDApCgoKZGVmIHN0YXRlX2xvZ19wYXRoKCkgLT4gcGF0aGxp'
    'Yi5QYXRoOgogICAgcm9vdCA9IHBhdGhsaWIuUGF0aChvcy5lbnZpcm9uLmdldCgiWERHX1NUQVRFX0hPTUUiLCBwYXRobGli'
    'LlBhdGguaG9tZSgpIC8gIi5sb2NhbCIgLyAic3RhdGUiKSkKICAgIHBhdGggPSByb290IC8gImV2Z2VuaXVtLW5ldHdvcmsi'
    'IC8gImd1aS5sb2ciCiAgICBwYXRoLnBhcmVudC5ta2RpcihwYXJlbnRzPVRydWUsIGV4aXN0X29rPVRydWUpCiAgICByZXR1'
    'cm4gcGF0aAoKCmRlZiBsYXVuY2hfZGV0YWNoZWQoKSAtPiBpbnQ6CiAgICBpZiBub3QgUU1MX0ZJTEUuaXNfZmlsZSgpOgog'
    'ICAgICAgIHByaW50KGYi0J3QtSDQvdCw0LnQtNC10L0g0LjQvdGC0LXRgNGE0LXQudGBOiB7UU1MX0ZJTEV9IiwgZmlsZT1z'
    'eXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCiAgICBpZiBub3QgZmluZF9xbWxfcnVudGltZSgpOgogICAgICAgIHByaW50'
    'KCLQndC1INC90LDQudC00LXQvSBRdCA2IFFNTCBydW50aW1lIChBcmNoOiBxdDYtZGVjbGFyYXRpdmU7IEZlZG9yYTogcXQ2'
    'LXF0ZGVjbGFyYXRpdmUtZGV2ZWwpLiIsIGZpbGU9c3lzLnN0ZGVycikKICAgICAgICByZXR1cm4gMQogICAgbG9nX3BhdGgg'
    'PSBzdGF0ZV9sb2dfcGF0aCgpCiAgICB3aXRoIGxvZ19wYXRoLm9wZW4oImFiIiwgYnVmZmVyaW5nPTApIGFzIGxvZzoKICAg'
    'ICAgICBzdWJwcm9jZXNzLlBvcGVuKAogICAgICAgICAgICBbc3lzLmV4ZWN1dGFibGUsIHN0cihwYXRobGliLlBhdGgoX19m'
    'aWxlX18pLnJlc29sdmUoKSldLAogICAgICAgICAgICBzdGRpbj1zdWJwcm9jZXNzLkRFVk5VTEwsCiAgICAgICAgICAgIHN0'
    'ZG91dD1sb2csCiAgICAgICAgICAgIHN0ZGVycj1sb2csCiAgICAgICAgICAgIHN0YXJ0X25ld19zZXNzaW9uPVRydWUsCiAg'
    'ICAgICAgICAgIGNsb3NlX2Zkcz1UcnVlLAogICAgICAgICkKICAgIHJldHVybiAwCgoKZGVmIHJ1bl9ndWkoKSAtPiBpbnQ6'
    'CiAgICBxbWwgPSBmaW5kX3FtbF9ydW50aW1lKCkKICAgIGlmIG5vdCBxbWw6CiAgICAgICAgcHJpbnQoItCd0LUg0L3QsNC5'
    '0LTQtdC9IFF0IDYgUU1MIHJ1bnRpbWUgKEFyY2g6IHF0Ni1kZWNsYXJhdGl2ZTsgRmVkb3JhOiBxdDYtcXRkZWNsYXJhdGl2'
    'ZS1kZXZlbCkuIiwgZmlsZT1zeXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCiAgICBpZiBub3QgUU1MX0ZJTEUuaXNfZmls'
    'ZSgpOgogICAgICAgIHByaW50KGYi0J3QtSDQvdCw0LnQtNC10L0g0LjQvdGC0LXRgNGE0LXQudGBOiB7UU1MX0ZJTEV9Iiwg'
    'ZmlsZT1zeXMuc3RkZXJyKQogICAgICAgIHJldHVybiAxCgogICAgdG9rZW4gPSBzZWNyZXRzLnRva2VuX3VybHNhZmUoMzIp'
    'CiAgICBzZXJ2ZXIgPSBBcGlTZXJ2ZXIoKCIxMjcuMC4wLjEiLCAwKSwgSGFuZGxlciwgdG9rZW4pCiAgICBwb3J0ID0gaW50'
    'KHNlcnZlci5zZXJ2ZXJfYWRkcmVzc1sxXSkKICAgIHRocmVhZCA9IHRocmVhZGluZy5UaHJlYWQodGFyZ2V0PXNlcnZlci5z'
    'ZXJ2ZV9mb3JldmVyLCBuYW1lPSJldmdlbml1bS1ndWktYXBpIiwgZGFlbW9uPVRydWUpCiAgICB0aHJlYWQuc3RhcnQoKQoK'
    'ICAgIGVudiA9IG9zLmVudmlyb24uY29weSgpCiAgICBlbnYuc2V0ZGVmYXVsdCgiUVRfUVVJQ0tfQ09OVFJPTFNfU1RZTEUi'
    'LCAiQmFzaWMiKQogICAgZW52LnNldGRlZmF1bHQoIlFNTF9ESVNBQkxFX0RJU0tfQ0FDSEUiLCAiMCIpCgogICAgdHJ5Ogog'
    'ICAgICAgIGNwID0gc3VicHJvY2Vzcy5ydW4oCiAgICAgICAgICAgIFtxbWwsIHN0cihRTUxfRklMRSksICItLSIsIHN0cihw'
    'b3J0KSwgdG9rZW5dLAogICAgICAgICAgICBlbnY9ZW52LAogICAgICAgICAgICBjaGVjaz1GYWxzZSwKICAgICAgICApCiAg'
    'ICAgICAgcmV0dXJuIGludChjcC5yZXR1cm5jb2RlKQogICAgZmluYWxseToKICAgICAgICBzZXJ2ZXIuc2h1dGRvd24oKQog'
    'ICAgICAgIHNlcnZlci5zZXJ2ZXJfY2xvc2UoKQogICAgICAgIHRocmVhZC5qb2luKHRpbWVvdXQ9MikKCgpkZWYgc2VsZl90'
    'ZXN0KCkgLT4gaW50OgogICAgc2FtcGxlID0geyJhY3Rpb24iOiAiYXBwX2FkZCIsICJ0YXJnZXQiOiAiL29wdC9leGFtcGxl'
    'L2Jpbi9hcHAifQogICAgdG9rZW4gPSBlbmNvZGVfdWlfcGF5bG9hZChzYW1wbGUpCiAgICBkZWNvZGVkID0gdXJsbGliLnBh'
    'cnNlLnVucXVvdGUoYmFzZTY0LmI2NGRlY29kZSh0b2tlbikuZGVjb2RlKCJhc2NpaSIpKQogICAgYXNzZXJ0IGpzb24ubG9h'
    'ZHMoZGVjb2RlZCkgPT0gc2FtcGxlCiAgICBhc3NlcnQgTUFYX0JPRFkgPD0gMTAyNCAqIDEwMjQKICAgIHFtbCA9IEhFUkUg'
    'LyAiZXZnZW5pdW1fZ3VpLnFtbCIKICAgIGlmIHFtbC5leGlzdHMoKToKICAgICAgICB0ZXh0ID0gcW1sLnJlYWRfdGV4dChl'
    'bmNvZGluZz0idXRmLTgiKQogICAgICAgIGFzc2VydCAiRXZnZW5pdW0gTmV0d29yayIgaW4gdGV4dAogICAgICAgIGFzc2Vy'
    'dCAiL2FwaS9ydW5uaW5nIiBpbiB0ZXh0CiAgICAgICAgYXNzZXJ0ICIvYXBpL2FjdGlvbiIgaW4gdGV4dAogICAgcHJpbnQo'
    'ImV2Z2VuaXVtLWd1aSBzZWxmLXRlc3QgT0siKQogICAgcmV0dXJuIDAKCgpkZWYgbWFpbigpIC0+IGludDoKICAgIGlmICIt'
    'LXNlbGYtdGVzdCIgaW4gc3lzLmFyZ3Y6CiAgICAgICAgcmV0dXJuIHNlbGZfdGVzdCgpCiAgICBpZiAiLS1kZXRhY2giIGlu'
    'IHN5cy5hcmd2OgogICAgICAgIHJldHVybiBsYXVuY2hfZGV0YWNoZWQoKQogICAgcmV0dXJuIHJ1bl9ndWkoKQoKCmlmIF9f'
    'bmFtZV9fID09ICJfX21haW5fXyI6CiAgICByYWlzZSBTeXN0ZW1FeGl0KG1haW4oKSkK'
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
    'LCAiYXBwbGljYXRpb25zIiwgIm5ldHdvcmtzIiwgInBvcnRzIiwgImRucyIsICIiXVtwYWdlSW5kZXhdCiAgICBwcm9wZXJ0'
    'eSBib29sIHNob3dCYXNlOiBmYWxzZQoKICAgIHJlYWRvbmx5IHByb3BlcnR5IHZhciBhcmdzOiBRdC5hcHBsaWNhdGlvbi5h'
    'cmd1bWVudHMKICAgIHJlYWRvbmx5IHByb3BlcnR5IHN0cmluZyBhcGlUb2tlbjogYXJncy5sZW5ndGggPj0gMiA/IFN0cmlu'
    'ZyhhcmdzW2FyZ3MubGVuZ3RoIC0gMV0pIDogIiIKICAgIHJlYWRvbmx5IHByb3BlcnR5IHN0cmluZyBhcGlQb3J0OiBhcmdz'
    'Lmxlbmd0aCA+PSAzID8gU3RyaW5nKGFyZ3NbYXJncy5sZW5ndGggLSAyXSkgOiAiMCIKICAgIHJlYWRvbmx5IHByb3BlcnR5'
    'IHN0cmluZyBhcGlCYXNlOiAiaHR0cDovLzEyNy4wLjAuMToiICsgYXBpUG9ydAoKICAgIHByb3BlcnR5IGJvb2wgc3RhdGVQ'
    'ZW5kaW5nOiBmYWxzZQogICAgcHJvcGVydHkgYm9vbCBydW5uaW5nUGVuZGluZzogZmFsc2UKCiAgICBmdW5jdGlvbiBhcGko'
    'bWV0aG9kLCBwYXRoLCBib2R5LCBjYWxsYmFjaywgb3BlcmF0aW9uKSB7CiAgICAgICAgY29uc3QgeGhyID0gbmV3IFhNTEh0'
    'dHBSZXF1ZXN0KCkKICAgICAgICBsZXQgZmluaXNoZWQgPSBmYWxzZQogICAgICAgIGNvbnN0IHRpbWVyID0gcmVxdWVzdFRp'
    'bWVyLmNyZWF0ZU9iamVjdChyb290KQogICAgICAgIGZ1bmN0aW9uIGZpbmlzaChlcnJvciwgcGF5bG9hZCkgewogICAgICAg'
    'ICAgICBpZiAoZmluaXNoZWQpCiAgICAgICAgICAgICAgICByZXR1cm4KICAgICAgICAgICAgZmluaXNoZWQgPSB0cnVlCiAg'
    'ICAgICAgICAgIHRpbWVyLnN0b3AoKQogICAgICAgICAgICB0aW1lci5kZXN0cm95KCkKICAgICAgICAgICAgaWYgKHBhdGgg'
    'PT09ICIvYXBpL3N0YXRlIikgcm9vdC5zdGF0ZVBlbmRpbmcgPSBmYWxzZQogICAgICAgICAgICBpZiAocGF0aCA9PT0gIi9h'
    'cGkvcnVubmluZyIpIHJvb3QucnVubmluZ1BlbmRpbmcgPSBmYWxzZQogICAgICAgICAgICBpZiAob3BlcmF0aW9uKSB7CiAg'
    'ICAgICAgICAgICAgICByb290LmJ1c3kgPSBmYWxzZQogICAgICAgICAgICAgICAgcm9vdC5lcnJvclRleHQgPSBlcnJvciB8'
    'fCAiIgogICAgICAgICAgICB9IGVsc2UgewogICAgICAgICAgICAgICAgcm9vdC5wb2xsRXJyb3JUZXh0ID0gZXJyb3IgfHwg'
    'IiIKICAgICAgICAgICAgfQogICAgICAgICAgICBpZiAoIWVycm9yICYmIGNhbGxiYWNrKSBjYWxsYmFjayhwYXlsb2FkKQog'
    'ICAgICAgIH0KICAgICAgICB0aW1lci5pbnRlcnZhbCA9IG9wZXJhdGlvbiA/IDc4MDAwMCA6IDEyMDAwCiAgICAgICAgdGlt'
    'ZXIudHJpZ2dlcmVkLmNvbm5lY3QoZnVuY3Rpb24oKSB7CiAgICAgICAgICAgIGZpbmlzaChvcGVyYXRpb24gPyAi0J7RgtCy'
    '0LXRgiDQvtC/0LXRgNCw0YbQuNC4INC90LUg0L/QvtC70YPRh9C10L0uINCf0YDQvtCy0LXRgNGMIHZwbiBzdGF0dXMg0L/Q'
    'tdGA0LXQtCDQv9C+0LLRgtC+0YDQvdGL0Lwg0L/QtdGA0LXQutC70Y7Rh9C10L3QuNC10LwuIiA6ICLQntC/0YDQvtGBINGB'
    '0L7RgdGC0L7Rj9C90LjRjyDQvdC1INC30LDQstC10YDRiNC40LvRgdGPIiwgbnVsbCkKICAgICAgICAgICAgeGhyLmFib3J0'
    'KCkKICAgICAgICB9KQogICAgICAgIHhoci5vcGVuKG1ldGhvZCwgYXBpQmFzZSArIHBhdGgsIHRydWUpCiAgICAgICAgeGhy'
    'LnNldFJlcXVlc3RIZWFkZXIoIlgtRXZnZW5pdW0tVG9rZW4iLCBhcGlUb2tlbikKICAgICAgICBpZiAoYm9keSAhPT0gbnVs'
    'bCkKICAgICAgICAgICAgeGhyLnNldFJlcXVlc3RIZWFkZXIoIkNvbnRlbnQtVHlwZSIsICJhcHBsaWNhdGlvbi9qc29uOyBj'
    'aGFyc2V0PXV0Zi04IikKICAgICAgICB4aHIub25yZWFkeXN0YXRlY2hhbmdlID0gZnVuY3Rpb24oKSB7CiAgICAgICAgICAg'
    'IGlmICh4aHIucmVhZHlTdGF0ZSAhPT0gWE1MSHR0cFJlcXVlc3QuRE9ORSB8fCBmaW5pc2hlZCkKICAgICAgICAgICAgICAg'
    'IHJldHVybgogICAgICAgICAgICBsZXQgcGF5bG9hZCA9IG51bGwKICAgICAgICAgICAgdHJ5IHsgcGF5bG9hZCA9IEpTT04u'
    'cGFyc2UoU3RyaW5nKHhoci5yZXNwb25zZVRleHQgfHwgInt9IikpIH0KICAgICAgICAgICAgY2F0Y2ggKGUpIHsgZmluaXNo'
    'KCLQndC1INGD0LTQsNC70L7RgdGMINGA0LDQt9C+0LHRgNCw0YLRjCDQvtGC0LLQtdGCINC70L7QutCw0LvRjNC90L7Qs9C+'
    'IEFQSSIsIG51bGwpOyByZXR1cm4gfQogICAgICAgICAgICBpZiAoeGhyLnN0YXR1cyA8IDIwMCB8fCB4aHIuc3RhdHVzID49'
    'IDMwMCB8fCAhcGF5bG9hZC5vaykgewogICAgICAgICAgICAgICAgZmluaXNoKFN0cmluZyhwYXlsb2FkLmVycm9yIHx8ICgi'
    'SFRUUCAiICsgeGhyLnN0YXR1cykpLCBudWxsKQogICAgICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgICAgIH0KICAgICAg'
    'ICAgICAgZmluaXNoKG51bGwsIHBheWxvYWQpCiAgICAgICAgfQogICAgICAgIHRpbWVyLnN0YXJ0KCkKICAgICAgICB4aHIu'
    'c2VuZChib2R5ID09PSBudWxsID8gbnVsbCA6IEpTT04uc3RyaW5naWZ5KGJvZHkpKQogICAgfQoKICAgIENvbXBvbmVudCB7'
    'CiAgICAgICAgaWQ6IHJlcXVlc3RUaW1lcgogICAgICAgIFRpbWVyIHsgcmVwZWF0OiBmYWxzZSB9CiAgICB9CgogICAgZnVu'
    'Y3Rpb24gcmVmcmVzaFN0YXRlKCkgewogICAgICAgIGlmIChzdGF0ZVBlbmRpbmcpIHJldHVybgogICAgICAgIHN0YXRlUGVu'
    'ZGluZyA9IHRydWUKICAgICAgICBhcGkoIkdFVCIsICIvYXBpL3N0YXRlIiwgbnVsbCwgZnVuY3Rpb24ocGF5bG9hZCkgewog'
    'ICAgICAgICAgICByb290LnN0YXRlID0gcGF5bG9hZC5zdGF0ZSB8fCAoe30pCiAgICAgICAgfSkKICAgIH0KCiAgICBmdW5j'
    'dGlvbiByZWZyZXNoUnVubmluZygpIHsKICAgICAgICBpZiAocnVubmluZ1BlbmRpbmcpIHJldHVybgogICAgICAgIHJ1bm5p'
    'bmdQZW5kaW5nID0gdHJ1ZQogICAgICAgIGFwaSgiR0VUIiwgIi9hcGkvcnVubmluZyIsIG51bGwsIGZ1bmN0aW9uKHBheWxv'
    'YWQpIHsKICAgICAgICAgICAgcm9vdC5ydW5uaW5nQXBwcyA9IChwYXlsb2FkLnJ1bm5pbmcgJiYgcGF5bG9hZC5ydW5uaW5n'
    'LmFwcGxpY2F0aW9ucykgfHwgW10KICAgICAgICB9KQogICAgfQoKICAgIGZ1bmN0aW9uIGFjdGlvbihwYXlsb2FkLCBvblN1'
    'Y2Nlc3MpIHsKICAgICAgICBpZiAoYnVzeSB8fCAoQm9vbGVhbihzdGF0ZS5jb25uZWN0aW5nKSAmJiBwYXlsb2FkLmFjdGlv'
    'biAhPT0gImRpc2Nvbm5lY3QiKSkKICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgYnVzeSA9IHRydWUKICAgICAgICBhcGko'
    'IlBPU1QiLCAiL2FwaS9hY3Rpb24iLCBwYXlsb2FkLCBmdW5jdGlvbihfcmVwbHkpIHsKICAgICAgICAgICAgcm9vdC5idXN5'
    'ID0gZmFsc2UKICAgICAgICAgICAgaWYgKF9yZXBseS5zdGF0ZSkgcm9vdC5zdGF0ZSA9IF9yZXBseS5zdGF0ZQogICAgICAg'
    'ICAgICBpZiAob25TdWNjZXNzKSBvblN1Y2Nlc3MoX3JlcGx5KQogICAgICAgICAgICByb290LnJlZnJlc2hTdGF0ZSgpCiAg'
    'ICAgICAgICAgIHJvb3QucmVmcmVzaFJ1bm5pbmcoKQogICAgICAgIH0sIHRydWUpCiAgICB9CgogICAgZnVuY3Rpb24gdG9n'
    'Z2xlVnBuKCkgewogICAgICAgIGlmIChidXN5IHx8IEJvb2xlYW4oc3RhdGUuY29ubmVjdGluZykpCiAgICAgICAgICAgIHJl'
    'dHVybgogICAgICAgIGJ1c3kgPSB0cnVlCiAgICAgICAgYXBpKCJQT1NUIiwgIi9hcGkvdG9nZ2xlIiwge30sIGZ1bmN0aW9u'
    'KHBheWxvYWQpIHsKICAgICAgICAgICAgcm9vdC5idXN5ID0gZmFsc2UKICAgICAgICAgICAgcm9vdC5zdGF0ZSA9IHBheWxv'
    'YWQuc3RhdGUgfHwgKHt9KQogICAgICAgIH0sIHRydWUpCiAgICB9CgogICAgZnVuY3Rpb24gZmlsdGVyZWRSdW5uaW5nKCkg'
    'ewogICAgICAgIGNvbnN0IG5lZWRsZSA9IGFwcFNlYXJjaC50ZXh0LnRyaW0oKS50b0xvd2VyQ2FzZSgpCiAgICAgICAgaWYg'
    'KCFuZWVkbGUubGVuZ3RoKQogICAgICAgICAgICByZXR1cm4gcnVubmluZ0FwcHMKICAgICAgICByZXR1cm4gcnVubmluZ0Fw'
    'cHMuZmlsdGVyKGZ1bmN0aW9uKGFwcCkgewogICAgICAgICAgICByZXR1cm4gU3RyaW5nKGFwcC5uYW1lIHx8ICIiKS50b0xv'
    'd2VyQ2FzZSgpLmluY2x1ZGVzKG5lZWRsZSkKICAgICAgICAgICAgICAgIHx8IFN0cmluZyhhcHAuZXhlIHx8ICIiKS50b0xv'
    'd2VyQ2FzZSgpLmluY2x1ZGVzKG5lZWRsZSkKICAgICAgICB9KQogICAgfQoKICAgIENvbXBvbmVudC5vbkNvbXBsZXRlZDog'
    'ewogICAgICAgIHJlZnJlc2hTdGF0ZSgpCiAgICAgICAgcmVmcmVzaFJ1bm5pbmcoKQogICAgfQoKICAgIFRpbWVyIHsKICAg'
    'ICAgICBpbnRlcnZhbDogMjUwMAogICAgICAgIHJlcGVhdDogdHJ1ZQogICAgICAgIHJ1bm5pbmc6IHRydWUKICAgICAgICBv'
    'blRyaWdnZXJlZDogcm9vdC5yZWZyZXNoU3RhdGUoKQogICAgfQoKICAgIEMuRGlhbG9nIHsKICAgICAgICBpZDogc3VwcG9y'
    'dERpYWxvZwogICAgICAgIHRpdGxlOiAi0J7RgtGH0ZHRgiDQtNC70Y8g0L/QvtC00LTQtdGA0LbQutC4IgogICAgICAgIG1v'
    'ZGFsOiB0cnVlCiAgICAgICAgYW5jaG9ycy5jZW50ZXJJbjogcGFyZW50CiAgICAgICAgd2lkdGg6IE1hdGgubWluKHJvb3Qu'
    'd2lkdGgtNjAsNzYwKQogICAgICAgIGhlaWdodDogTWF0aC5taW4ocm9vdC5oZWlnaHQtNTAsNjIwKQogICAgICAgIENvbHVt'
    'bkxheW91dCB7CiAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAgIHNwYWNpbmc6IDEyCiAgICAg'
    'ICAgICAgIEMuTGFiZWwgeyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyB0ZXh0OiAi0JLQ'
    'tdGA0YHQuNGPLCDRjdGC0LDQv9GLINC/0L7QtNC60LvRjtGH0LXQvdC40Y8sINC+0YjQuNCx0LrQuCDQuCDQt9Cw0LzQtdGA'
    '0YsuINCR0LXQtyDRgtC+0LrQtdC90L7Qsiwg0LrQu9GO0YfQtdC5LCDQuNGB0YLQvtGA0LjQuCDRgdCw0LnRgtC+0LIg0Lgg'
    '0YHQv9C40YHQutCwINC/0YDQuNC70L7QttC10L3QuNC5LiDQntGC0L/RgNCw0LLQutCwINC00L7QsdGA0L7QstC+0LvRjNC9'
    '0LDRjzsg0YHQtdGA0LLQtdGAINGF0YDQsNC90LjRgiDQvtGC0YfRkdGCINC00L4gNyDQtNC90LXQuS4iIH0KICAgICAgICAg'
    'ICAgQy5TY3JvbGxWaWV3IHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgTGF5b3V0LmZpbGxIZWlnaHQ6IHRydWUKICAgICAg'
    'ICAgICAgICAgIEMuVGV4dEFyZWEgeyB0ZXh0OiByb290LnJlcG9ydFRleHQ7IHJlYWRPbmx5OiB0cnVlOyBzZWxlY3RCeU1v'
    'dXNlOiB0cnVlOyB3cmFwTW9kZTogVGV4dEVkaXQuV3JhcDsgZm9udC5mYW1pbHk6ICJtb25vc3BhY2UiOyBmb250LnBpeGVs'
    'U2l6ZTogMTEgfQogICAgICAgICAgICB9CiAgICAgICAgICAgIEMuQ2hlY2tCb3ggeyBpZDogcmVwb3J0Q29uc2VudDsgdGV4'
    'dDogItCg0LDQt9GA0LXRiNCw0Y4g0L7RgtC/0YDQsNCy0LjRgtGMINC/0L7QutCw0LfQsNC90L3Ri9C5INC+0YLRh9GR0YIg'
    '0LLQu9Cw0LTQtdC70YzRhtGDIFZQTiIgfQogICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgRmxhdEJ1'
    'dHRvbiB7IGxhYmVsOiAi0J7RgtC/0YDQsNCy0LjRgtGMIjsgcHJpbWFyeTogdHJ1ZTsgZW5hYmxlZEJ1dHRvbjogcmVwb3J0'
    'Q29uc2VudC5jaGVja2VkICYmICFyb290LmJ1c3k7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjoicmVwb3J0LXNl'
    'bmQiLHJlcG9ydF9pZDpyb290LnJlcG9ydElkLGNvbnNlbnQ6dHJ1ZX0sZnVuY3Rpb24oKXtzdXBwb3J0RGlhbG9nLmNsb3Nl'
    'KCk7cm9vdC5lcnJvclRleHQ9ItCe0YLRh9GR0YIg0L7RgtC/0YDQsNCy0LvQtdC9LiBJRDogIityb290LnJlcG9ydElkfSkg'
    'fQogICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0JfQsNC60YDRi9GC0YwiOyBvbkNsaWNrZWQ6IHN1cHBv'
    'cnREaWFsb2cuY2xvc2UoKSB9CiAgICAgICAgICAgIH0KICAgICAgICAgICAgQy5MYWJlbCB7IHZpc2libGU6ICFyb290LnN0'
    'YXRlLmFjdGl2ZTsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcDsgdGV4dDogItCV0YHQu9C4'
    'INC30LDRidC40YLQsCDQsdC70L7QutC40YDRg9C10YIg0YHQtdGC0YwsINC+0YLRh9GR0YIg0L7RgdGC0LDQvdC10YLRgdGP'
    'INC70L7QutCw0LvRjNC90L4g0LTQviDQstC+0YHRgdGC0LDQvdC+0LLQu9C10L3QuNGPINC40LvQuCDRj9Cy0L3QvtCz0L4g'
    '0L7RgtC60LvRjtGH0LXQvdC40Y8gVlBOLiI7IGNvbG9yOiByb290LnRleHRNdXRlZCB9CiAgICAgICAgfQogICAgfQoKICAg'
    'IGNvbXBvbmVudCBGbGF0QnV0dG9uOiBSZWN0YW5nbGUgewogICAgICAgIGlkOiBmbGF0QnV0dG9uCiAgICAgICAgcmVxdWly'
    'ZWQgcHJvcGVydHkgc3RyaW5nIGxhYmVsCiAgICAgICAgcHJvcGVydHkgYm9vbCBwcmltYXJ5OiBmYWxzZQogICAgICAgIHBy'
    'b3BlcnR5IGJvb2wgZGFuZ2VyOiBmYWxzZQogICAgICAgIHByb3BlcnR5IGJvb2wgZW5hYmxlZEJ1dHRvbjogdHJ1ZQogICAg'
    'ICAgIHNpZ25hbCBjbGlja2VkKCkKICAgICAgICBpbXBsaWNpdEhlaWdodDogNDIKICAgICAgICBpbXBsaWNpdFdpZHRoOiBN'
    'YXRoLm1heCg5MiwgYnV0dG9uVGV4dC5pbXBsaWNpdFdpZHRoICsgMjgpCiAgICAgICAgcmFkaXVzOiA1CiAgICAgICAgY29s'
    'b3I6ICFlbmFibGVkQnV0dG9uID8gIiMyYzI0MmYiCiAgICAgICAgICAgICAgOiBkYW5nZXIgPyAoYnV0dG9uTW91c2UuY29u'
    'dGFpbnNNb3VzZSA/ICIjNWIyOTM5IiA6ICIjM2EyMDJkIikKICAgICAgICAgICAgICA6IHByaW1hcnkgPyAoYnV0dG9uTW91'
    'c2UuY29udGFpbnNNb3VzZSA/ICIjZmY3Yjg5IiA6IHJvb3QuYWNjZW50KQogICAgICAgICAgICAgIDogKGJ1dHRvbk1vdXNl'
    'LmNvbnRhaW5zTW91c2UgPyAiIzM4MjQzMiIgOiAiIzI5MjAyYiIpCiAgICAgICAgYm9yZGVyLndpZHRoOiBwcmltYXJ5ID8g'
    'MCA6IDEKICAgICAgICBib3JkZXIuY29sb3I6IGRhbmdlciA/ICIjODc1NTY4IiA6IHJvb3QuYm9yZGVyCiAgICAgICAgb3Bh'
    'Y2l0eTogZW5hYmxlZEJ1dHRvbiA/IDEgOiAwLjQ1CiAgICAgICAgYWN0aXZlRm9jdXNPblRhYjogZW5hYmxlZEJ1dHRvbgog'
    'ICAgICAgIEFjY2Vzc2libGUucm9sZTogQWNjZXNzaWJsZS5CdXR0b24KICAgICAgICBBY2Nlc3NpYmxlLm5hbWU6IGxhYmVs'
    'CiAgICAgICAgQWNjZXNzaWJsZS5vblByZXNzQWN0aW9uOiBpZiAoZW5hYmxlZEJ1dHRvbikgY2xpY2tlZCgpCiAgICAgICAg'
    'S2V5cy5vblJldHVyblByZXNzZWQ6IGlmIChlbmFibGVkQnV0dG9uKSBjbGlja2VkKCkKICAgICAgICBLZXlzLm9uU3BhY2VQ'
    'cmVzc2VkOiBpZiAoZW5hYmxlZEJ1dHRvbikgY2xpY2tlZCgpCiAgICAgICAgUmVjdGFuZ2xlIHsgYW5jaG9ycy5maWxsOiBw'
    'YXJlbnQ7IGFuY2hvcnMubWFyZ2luczogLTM7IHJhZGl1czogNzsgY29sb3I6ICJ0cmFuc3BhcmVudCI7IGJvcmRlci5jb2xv'
    'cjogcm9vdC5hY2NlbnQ7IHZpc2libGU6IGZsYXRCdXR0b24uYWN0aXZlRm9jdXMgfQoKICAgICAgICBDLkxhYmVsIHsKICAg'
    'ICAgICAgICAgaWQ6IGJ1dHRvblRleHQKICAgICAgICAgICAgYW5jaG9ycy5jZW50ZXJJbjogcGFyZW50CiAgICAgICAgICAg'
    'IHRleHQ6IGZsYXRCdXR0b24ubGFiZWwKICAgICAgICAgICAgY29sb3I6ICFmbGF0QnV0dG9uLmVuYWJsZWRCdXR0b24gPyBy'
    'b290LnRleHRNdXRlZCA6IGZsYXRCdXR0b24ucHJpbWFyeSA/ICIjMTgwZDEzIiA6IChmbGF0QnV0dG9uLmRhbmdlciA/IHJv'
    'b3QuYmFkIDogcm9vdC50ZXh0TWFpbikKICAgICAgICAgICAgZm9udC5waXhlbFNpemU6IDEzCiAgICAgICAgICAgIGZvbnQu'
    'd2VpZ2h0OiBGb250LkRlbWlCb2xkCiAgICAgICAgfQogICAgICAgIE1vdXNlQXJlYSB7CiAgICAgICAgICAgIGlkOiBidXR0'
    'b25Nb3VzZQogICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgICAgICBlbmFibGVkOiBmbGF0QnV0dG9u'
    'LmVuYWJsZWRCdXR0b24KICAgICAgICAgICAgaG92ZXJFbmFibGVkOiB0cnVlCiAgICAgICAgICAgIGN1cnNvclNoYXBlOiBl'
    'bmFibGVkID8gUXQuUG9pbnRpbmdIYW5kQ3Vyc29yIDogUXQuQXJyb3dDdXJzb3IKICAgICAgICAgICAgb25DbGlja2VkOiBm'
    'bGF0QnV0dG9uLmNsaWNrZWQoKQogICAgICAgIH0KICAgIH0KCiAgICBjb21wb25lbnQgTmF2QnV0dG9uOiBSZWN0YW5nbGUg'
    'ewogICAgICAgIGlkOiBuYXYKICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBzdHJpbmcgbGFiZWwKICAgICAgICByZXF1aXJl'
    'ZCBwcm9wZXJ0eSBpbnQgaW5kZXgKICAgICAgICBwcm9wZXJ0eSBzdHJpbmcgc2hvcnRMYWJlbDogIiIKICAgICAgICBzaWdu'
    'YWwgY2xpY2tlZCgpCiAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgIGltcGxpY2l0V2lkdGg6IDE4Ngog'
    'ICAgICAgIGhlaWdodDogNDgKICAgICAgICByYWRpdXM6IDQKICAgICAgICBjb2xvcjogcm9vdC5wYWdlSW5kZXggPT09IGlu'
    'ZGV4ID8gIiMzYTIwMmQiIDogKG5hdk1vdXNlLmNvbnRhaW5zTW91c2UgPyByb290LnNpZGViYXJIb3ZlciA6ICJ0cmFuc3Bh'
    'cmVudCIpCgogICAgICAgIFJvd0xheW91dCB7CiAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAgICAgICAgICAg'
    'IGFuY2hvcnMubGVmdE1hcmdpbjogMTIKICAgICAgICAgICAgYW5jaG9ycy5yaWdodE1hcmdpbjogMTIKICAgICAgICAgICAg'
    'c3BhY2luZzogMTEKICAgICAgICAgICAgUmVjdGFuZ2xlIHsKICAgICAgICAgICAgICAgIGltcGxpY2l0V2lkdGg6IDI4CiAg'
    'ICAgICAgICAgICAgICBpbXBsaWNpdEhlaWdodDogMjgKICAgICAgICAgICAgICAgIHJhZGl1czogMwogICAgICAgICAgICAg'
    'ICAgY29sb3I6IHJvb3QucGFnZUluZGV4ID09PSBuYXYuaW5kZXggPyByb290LmFjY2VudCA6ICIjMzAyMzMwIgogICAgICAg'
    'ICAgICAgICAgQy5MYWJlbCB7CiAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5jZW50ZXJJbjogcGFyZW50CiAgICAgICAg'
    'ICAgICAgICAgICAgdGV4dDogbmF2LnNob3J0TGFiZWwKICAgICAgICAgICAgICAgICAgICBjb2xvcjogIndoaXRlIgogICAg'
    'ICAgICAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAxMAogICAgICAgICAgICAgICAgICAgIGZvbnQud2VpZ2h0OiBGb250'
    'LkJvbGQKICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgfQogICAgICAgICAgICBDLkxhYmVsIHsKICAgICAgICAgICAg'
    'ICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgIHRleHQ6IG5hdi5sYWJlbAogICAgICAgICAgICAg'
    'ICAgY29sb3I6IHJvb3QucGFnZUluZGV4ID09PSBuYXYuaW5kZXggPyAid2hpdGUiIDogIiNiYWE4YWYiCiAgICAgICAgICAg'
    'ICAgICBmb250LnBpeGVsU2l6ZTogMTQKICAgICAgICAgICAgICAgIGZvbnQud2VpZ2h0OiByb290LnBhZ2VJbmRleCA9PT0g'
    'bmF2LmluZGV4ID8gRm9udC5EZW1pQm9sZCA6IEZvbnQuTm9ybWFsCiAgICAgICAgICAgIH0KICAgICAgICB9CiAgICAgICAg'
    'TW91c2VBcmVhIHsKICAgICAgICAgICAgaWQ6IG5hdk1vdXNlCiAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAg'
    'ICAgICAgICAgIGhvdmVyRW5hYmxlZDogdHJ1ZQogICAgICAgICAgICBjdXJzb3JTaGFwZTogUXQuUG9pbnRpbmdIYW5kQ3Vy'
    'c29yCiAgICAgICAgICAgIG9uQ2xpY2tlZDogewogICAgICAgICAgICAgICAgcm9vdC5wYWdlSW5kZXggPSBuYXYuaW5kZXgK'
    'ICAgICAgICAgICAgICAgIG5hdi5jbGlja2VkKCkKICAgICAgICAgICAgfQogICAgICAgIH0KICAgIH0KCiAgICBjb21wb25l'
    'bnQgUmliYm9uU3dpdGNoOiBDLlN3aXRjaCB7CiAgICAgICAgaWQ6IGNvbnRyb2wKICAgICAgICBpbmRpY2F0b3I6IFJlY3Rh'
    'bmdsZSB7CiAgICAgICAgICAgIHg6IGNvbnRyb2wubGVmdFBhZGRpbmc7IHk6IChjb250cm9sLmhlaWdodCAtIGhlaWdodCkg'
    'LyAyCiAgICAgICAgICAgIGltcGxpY2l0V2lkdGg6IDQ0OyBpbXBsaWNpdEhlaWdodDogMjQ7IHJhZGl1czogMTIKICAgICAg'
    'ICAgICAgY29sb3I6IGNvbnRyb2wuY2hlY2tlZCA/IHJvb3QuYWNjZW50IDogIiM0ODMwM2MiCiAgICAgICAgICAgIGJvcmRl'
    'ci5jb2xvcjogY29udHJvbC5hY3RpdmVGb2N1cyA/IHJvb3QudGV4dE1haW4gOiByb290LmJvcmRlcgogICAgICAgICAgICBS'
    'ZWN0YW5nbGUgewogICAgICAgICAgICAgICAgd2lkdGg6IDE4OyBoZWlnaHQ6IDE4OyByYWRpdXM6IDk7IHk6IDMKICAgICAg'
    'ICAgICAgICAgIHg6IGNvbnRyb2wuY2hlY2tlZCA/IHBhcmVudC53aWR0aCAtIHdpZHRoIC0gMyA6IDMKICAgICAgICAgICAg'
    'ICAgIGNvbG9yOiBjb250cm9sLmNoZWNrZWQgPyAiIzE4MGQxMyIgOiByb290LnRleHRNYWluCiAgICAgICAgICAgIH0KICAg'
    'ICAgICB9CiAgICAgICAgY29udGVudEl0ZW06IEMuTGFiZWwgewogICAgICAgICAgICB0ZXh0OiBjb250cm9sLnRleHQ7IGNv'
    'bG9yOiByb290LnRleHRNYWluCiAgICAgICAgICAgIGxlZnRQYWRkaW5nOiBjb250cm9sLmluZGljYXRvci53aWR0aCArIGNv'
    'bnRyb2wuc3BhY2luZwogICAgICAgICAgICB2ZXJ0aWNhbEFsaWdubWVudDogVGV4dC5BbGlnblZDZW50ZXIKICAgICAgICB9'
    'CiAgICB9CgogICAgY29tcG9uZW50IFJpYmJvbk1hcms6IENhbnZhcyB7CiAgICAgICAgb25QYWludDogewogICAgICAgICAg'
    'ICBjb25zdCBjdHggPSBnZXRDb250ZXh0KCIyZCIpCiAgICAgICAgICAgIGN0eC5yZXNldCgpOyBjdHguc2NhbGUod2lkdGgg'
    'LyAxMTAsIGhlaWdodCAvIDEyMCkKICAgICAgICAgICAgZm9yIChsZXQgc2lkZSA9IDA7IHNpZGUgPCAyOyBzaWRlKyspIHsK'
    'ICAgICAgICAgICAgICAgIGN0eC5zYXZlKCkKICAgICAgICAgICAgICAgIGlmIChzaWRlKSB7IGN0eC50cmFuc2xhdGUoMTEw'
    'LCAwKTsgY3R4LnNjYWxlKC0xLCAxKSB9CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbygxMCwgNik7CmN0eC5iZXppZXJD'
    'dXJ2ZVRvKC00LCAxNywgMSwgMjksIDEyLCAzOCk7CmN0eC5iZXppZXJDdXJ2ZVRvKDQsIDUyLCAxMywgNjMsIDIyLCA3MCk7'
    'CmN0eC5iZXppZXJDdXJ2ZVRvKDE3LCA4MiwgMjgsIDk4LCAzNCwgMTEyKTsKY3R4LmJlemllckN1cnZlVG8oMzcsIDk1LCA0'
    'NCwgODIsIDM3LCA2OCk7CmN0eC5iZXppZXJDdXJ2ZVRvKDQ4LCA1NSwgNDksIDQ2LCA0MSwgMzYpOwpjdHguYmV6aWVyQ3Vy'
    'dmVUbyg1OCwgMTMsIDQwLCAtNCwgMTAsIDYpOwpjdHguY2xvc2VQYXRoKCk7CmN0eC5maWxsU3R5bGUgPSAiIzcwMmE0MCI7'
    'IGN0eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbyg0NCwgNyk7CmN0eC5iZXppZXJDdXJ2ZVRvKDEwLCAt'
    'NCwgLTgsIDEyLCA4LCAyNyk7CmN0eC5iZXppZXJDdXJ2ZVRvKDE1LCAzNCwgMzIsIDM4LCA0MSwgNDMpOwpjdHgubGluZVRv'
    'KDQ2LCAzMSk7CmN0eC5iZXppZXJDdXJ2ZVRvKDMzLCAyNCwgMTMsIDIyLCAxMiwgMTUpOwpjdHguYmV6aWVyQ3VydmVUbygx'
    'OCwgOSwgMzEsIDgsIDQ0LCA3KTsKY3R4LmNsb3NlUGF0aCgpOwpjdHguZmlsbFN0eWxlID0gcm9vdC5hY2NlbnQ7IGN0eC5m'
    'aWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbyg1LCAyNik7CmN0eC5iZXppZXJDdXJ2ZVRvKC0zLCA0NCwgMTMs'
    'IDUzLCAzNCwgNTkpOwpjdHguYmV6aWVyQ3VydmVUbygzOCwgNjEsIDQwLCA2NCwgNDEsIDY3KTsKY3R4LmxpbmVUbyg0NSwg'
    'NTMpOwpjdHguYmV6aWVyQ3VydmVUbygzMSwgNDQsIDEwLCA0MiwgMTEsIDM0KTsKY3R4LmNsb3NlUGF0aCgpOwpjdHguZmls'
    'bFN0eWxlID0gcm9vdC5hY2NlbnQ7IGN0eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbygxMiwgNTEpOwpj'
    'dHguYmV6aWVyQ3VydmVUbyg4LCA2NywgMjEsIDc3LCAzMywgODApOwpjdHgubGluZVRvKDM4LCA5MCk7CmN0eC5saW5lVG8o'
    'NDEsIDc1KTsKY3R4LmJlemllckN1cnZlVG8oMzAsIDY2LCAxOSwgNjMsIDE4LCA1OCk7CmN0eC5jbG9zZVBhdGgoKTsKY3R4'
    'LmZpbGxTdHlsZSA9IHJvb3QuYWNjZW50OyBjdHguZmlsbCgpOwpjdHguYmVnaW5QYXRoKCk7CmN0eC5tb3ZlVG8oMjIsIDc2'
    'KTsKY3R4LmJlemllckN1cnZlVG8oMjAsIDg5LCAzMSwgMTAxLCAzNCwgMTEyKTsKY3R4LmxpbmVUbygzOSwgOTMpOwpjdHgu'
    'YmV6aWVyQ3VydmVUbygzMSwgODgsIDI5LCA4MywgMjksIDgxKTsKY3R4LmNsb3NlUGF0aCgpOwpjdHguZmlsbFN0eWxlID0g'
    'cm9vdC5hY2NlbnQ7IGN0eC5maWxsKCk7CmN0eC5iZWdpblBhdGgoKTsKY3R4Lm1vdmVUbygzOSwgOCk7CmN0eC5iZXppZXJD'
    'dXJ2ZVRvKDIxLCAzLCA0LCAxMSwgOCwgMjApOwpjdHgubW92ZVRvKDcsIDM0KTsKY3R4LmJlemllckN1cnZlVG8oNywgNDMs'
    'IDIzLCA0OCwgMzQsIDUyKTsKY3R4Lm1vdmVUbygxNiwgNjApOwpjdHguYmV6aWVyQ3VydmVUbygxNywgNjcsIDI3LCA3MSwg'
    'MzMsIDczKTsKY3R4LnN0cm9rZVN0eWxlID0gIiNmZmFjYjgiOyBjdHgubGluZVdpZHRoID0gMS4yOyBjdHguc3Ryb2tlKCk7'
    'CmN0eC5yZXN0b3JlKCkKfQp9Cn0KCiAgICBjb21wb25lbnQgQ2FyZDogUmVjdGFuZ2xlIHsKICAgICAgICByYWRpdXM6IDcK'
    'ICAgICAgICBjb2xvcjogcm9vdC5zdXJmYWNlCiAgICAgICAgYm9yZGVyLndpZHRoOiAxCiAgICAgICAgYm9yZGVyLmNvbG9y'
    'OiByb290LmJvcmRlcgogICAgfQoKICAgIC8vIE5hdGl2ZSBzeXN0ZW0gb3BlcmF0aW9ucyBwcmVzZXJ2ZSBzbmFwcGluZywg'
    'Y29tcG9zaXRvciBzY2FsaW5nIGFuZCByZXNpemUgbGltaXRzLgogICAgUmVjdGFuZ2xlIHsKICAgICAgICBpZDogdGl0bGVC'
    'YXIKICAgICAgICBvYmplY3ROYW1lOiAid2luZG93VGl0bGVCYXIiCiAgICAgICAgYW5jaG9ycyB7IGxlZnQ6IHBhcmVudC5s'
    'ZWZ0OyByaWdodDogcGFyZW50LnJpZ2h0OyB0b3A6IHBhcmVudC50b3AgfQogICAgICAgIGhlaWdodDogMzgKICAgICAgICBj'
    'b2xvcjogcm9vdC5zaWRlYmFyCiAgICAgICAgTW91c2VBcmVhIHsKICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQK'
    'ICAgICAgICAgICAgYWNjZXB0ZWRCdXR0b25zOiBRdC5MZWZ0QnV0dG9uCiAgICAgICAgICAgIG9uUHJlc3NlZDogZnVuY3Rp'
    'b24obW91c2UpIHsgcm9vdC5zdGFydFN5c3RlbU1vdmUoKSB9CiAgICAgICAgICAgIG9uRG91YmxlQ2xpY2tlZDogZnVuY3Rp'
    'b24obW91c2UpIHsgbW91c2UuYWNjZXB0ZWQgPSB0cnVlIH0KICAgICAgICB9CiAgICAgICAgQy5MYWJlbCB7CiAgICAgICAg'
    'ICAgIGFuY2hvcnMgeyBsZWZ0OiBwYXJlbnQubGVmdDsgbGVmdE1hcmdpbjogMTg7IHZlcnRpY2FsQ2VudGVyOiBwYXJlbnQu'
    'dmVydGljYWxDZW50ZXIgfQogICAgICAgICAgICB0ZXh0OiAiRVZHRU5JVU0gTkVUV09SSyIKICAgICAgICAgICAgY29sb3I6'
    'IHJvb3QudGV4dE11dGVkCiAgICAgICAgICAgIGZvbnQucGl4ZWxTaXplOiAxMAogICAgICAgICAgICBmb250LmxldHRlclNw'
    'YWNpbmc6IDEuNgogICAgICAgIH0KICAgICAgICBSb3cgewogICAgICAgICAgICBhbmNob3JzIHsgcmlnaHQ6IHBhcmVudC5y'
    'aWdodDsgcmlnaHRNYXJnaW46IDc7IHRvcDogcGFyZW50LnRvcDsgYm90dG9tOiBwYXJlbnQuYm90dG9tIH0KICAgICAgICAg'
    'ICAgQy5Ub29sQnV0dG9uIHsKICAgICAgICAgICAgICAgIGlkOiBtaW5pbWl6ZVdpbmRvdwogICAgICAgICAgICAgICAgb2Jq'
    'ZWN0TmFtZTogIm1pbmltaXplV2luZG93IgogICAgICAgICAgICAgICAgd2lkdGg6IDQ0OyBoZWlnaHQ6IHRpdGxlQmFyLmhl'
    'aWdodAogICAgICAgICAgICAgICAgQWNjZXNzaWJsZS5uYW1lOiAi0KHQstC10YDQvdGD0YLRjCIKICAgICAgICAgICAgICAg'
    'IGhvdmVyRW5hYmxlZDogdHJ1ZQogICAgICAgICAgICAgICAgb25DbGlja2VkOiByb290LnNob3dNaW5pbWl6ZWQoKQogICAg'
    'ICAgICAgICAgICAgYmFja2dyb3VuZDogUmVjdGFuZ2xlIHsgY29sb3I6IG1pbmltaXplV2luZG93LmhvdmVyZWQgPyByb290'
    'LnNpZGViYXJIb3ZlciA6ICJ0cmFuc3BhcmVudCIgfQogICAgICAgICAgICAgICAgY29udGVudEl0ZW06IEl0ZW0gewogICAg'
    'ICAgICAgICAgICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMuY2VudGVySW46IHBhcmVudDsgd2lkdGg6IDEyOyBoZWlnaHQ6'
    'IDE7IGNvbG9yOiByb290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgIEMuVG9vbFRpcC52'
    'aXNpYmxlOiBob3ZlcmVkCiAgICAgICAgICAgICAgICBDLlRvb2xUaXAudGV4dDogItCh0LLQtdGA0L3Rg9GC0YwiCiAgICAg'
    'ICAgICAgIH0KICAgICAgICAgICAgQy5Ub29sQnV0dG9uIHsKICAgICAgICAgICAgICAgIGlkOiBjbG9zZVdpbmRvdwogICAg'
    'ICAgICAgICAgICAgb2JqZWN0TmFtZTogImNsb3NlV2luZG93IgogICAgICAgICAgICAgICAgd2lkdGg6IDQ0OyBoZWlnaHQ6'
    'IHRpdGxlQmFyLmhlaWdodAogICAgICAgICAgICAgICAgQWNjZXNzaWJsZS5uYW1lOiAi0JfQsNC60YDRi9GC0YwiCiAgICAg'
    'ICAgICAgICAgICBob3ZlckVuYWJsZWQ6IHRydWUKICAgICAgICAgICAgICAgIG9uQ2xpY2tlZDogcm9vdC5jbG9zZSgpCiAg'
    'ICAgICAgICAgICAgICBiYWNrZ3JvdW5kOiBSZWN0YW5nbGUgeyBjb2xvcjogY2xvc2VXaW5kb3cuaG92ZXJlZCA/IHJvb3Qu'
    'YWNjZW50U29mdCA6ICJ0cmFuc3BhcmVudCIgfQogICAgICAgICAgICAgICAgY29udGVudEl0ZW06IEl0ZW0gewogICAgICAg'
    'ICAgICAgICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMuY2VudGVySW46IHBhcmVudDsgd2lkdGg6IDE0OyBoZWlnaHQ6IDE7'
    'IHJvdGF0aW9uOiA0NTsgY29sb3I6IGNsb3NlV2luZG93LmhvdmVyZWQgPyByb290LmFjY2VudCA6IHJvb3QudGV4dE1haW4g'
    'fQogICAgICAgICAgICAgICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMuY2VudGVySW46IHBhcmVudDsgd2lkdGg6IDE0OyBo'
    'ZWlnaHQ6IDE7IHJvdGF0aW9uOiAtNDU7IGNvbG9yOiBjbG9zZVdpbmRvdy5ob3ZlcmVkID8gcm9vdC5hY2NlbnQgOiByb290'
    'LnRleHRNYWluIH0KICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgIEMuVG9vbFRpcC52aXNpYmxlOiBob3ZlcmVk'
    'CiAgICAgICAgICAgICAgICBDLlRvb2xUaXAudGV4dDogItCX0LDQutGA0YvRgtGMIgogICAgICAgICAgICB9CiAgICAgICAg'
    'fQogICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMgeyBsZWZ0OiBwYXJlbnQubGVmdDsgcmlnaHQ6IHBhcmVudC5yaWdodDsg'
    'Ym90dG9tOiBwYXJlbnQuYm90dG9tIH0gaGVpZ2h0OiAxOyBjb2xvcjogcm9vdC5ib3JkZXIgfQogICAgfQoKICAgIC8vIFNl'
    'cGFyYXRlIGNvcm5lciB6b25lcyBrZWVwIHJlc2l6aW5nIHVzYWJsZSB3aXRob3V0IGNvdmVyaW5nIGNhcHRpb24gYnV0dG9u'
    'cy4KICAgIGNvbXBvbmVudCBSZXNpemVab25lOiBNb3VzZUFyZWEgewogICAgICAgIHJlcXVpcmVkIHByb3BlcnR5IGludCBl'
    'ZGdlcwogICAgICAgIHo6IDEwMAogICAgICAgIGFjY2VwdGVkQnV0dG9uczogUXQuTGVmdEJ1dHRvbgogICAgICAgIG9uUHJl'
    'c3NlZDogZnVuY3Rpb24obW91c2UpIHsgcm9vdC5zdGFydFN5c3RlbVJlc2l6ZShlZGdlcykgfQogICAgfQogICAgUmVzaXpl'
    'Wm9uZSB7IG9iamVjdE5hbWU6ICJyZXNpemVUb3BMZWZ0IjsgYW5jaG9ycyB7IHRvcDogcGFyZW50LnRvcDsgbGVmdDogcGFy'
    'ZW50LmxlZnQgfSB3aWR0aDogMTA7IGhlaWdodDogMTA7IGVkZ2VzOiBRdC5Ub3BFZGdlIHwgUXQuTGVmdEVkZ2U7IGN1cnNv'
    'clNoYXBlOiBRdC5TaXplRkRpYWdDdXJzb3IgfQogICAgUmVzaXplWm9uZSB7IG9iamVjdE5hbWU6ICJyZXNpemVUb3BSaWdo'
    'dCI7IGFuY2hvcnMgeyB0b3A6IHBhcmVudC50b3A7IHJpZ2h0OiBwYXJlbnQucmlnaHQgfSB3aWR0aDogMTA7IGhlaWdodDog'
    'MTA7IGVkZ2VzOiBRdC5Ub3BFZGdlIHwgUXQuUmlnaHRFZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZUJEaWFnQ3Vyc29yIH0K'
    'ICAgIFJlc2l6ZVpvbmUgeyBvYmplY3ROYW1lOiAicmVzaXplQm90dG9tTGVmdCI7IGFuY2hvcnMgeyBib3R0b206IHBhcmVu'
    'dC5ib3R0b207IGxlZnQ6IHBhcmVudC5sZWZ0IH0gd2lkdGg6IDEwOyBoZWlnaHQ6IDEwOyBlZGdlczogUXQuQm90dG9tRWRn'
    'ZSB8IFF0LkxlZnRFZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZUJEaWFnQ3Vyc29yIH0KICAgIFJlc2l6ZVpvbmUgeyBvYmpl'
    'Y3ROYW1lOiAicmVzaXplQm90dG9tUmlnaHQiOyBhbmNob3JzIHsgYm90dG9tOiBwYXJlbnQuYm90dG9tOyByaWdodDogcGFy'
    'ZW50LnJpZ2h0IH0gd2lkdGg6IDEwOyBoZWlnaHQ6IDEwOyBlZGdlczogUXQuQm90dG9tRWRnZSB8IFF0LlJpZ2h0RWRnZTsg'
    'Y3Vyc29yU2hhcGU6IFF0LlNpemVGRGlhZ0N1cnNvciB9CiAgICBSZXNpemVab25lIHsgYW5jaG9ycyB7IHRvcDogcGFyZW50'
    'LnRvcDsgbGVmdDogcGFyZW50LmxlZnQ7IHJpZ2h0OiBwYXJlbnQucmlnaHQ7IGxlZnRNYXJnaW46IDEwOyByaWdodE1hcmdp'
    'bjogMTAgfSBoZWlnaHQ6IDU7IGVkZ2VzOiBRdC5Ub3BFZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZVZlckN1cnNvciB9CiAg'
    'ICBSZXNpemVab25lIHsgYW5jaG9ycyB7IGJvdHRvbTogcGFyZW50LmJvdHRvbTsgbGVmdDogcGFyZW50LmxlZnQ7IHJpZ2h0'
    'OiBwYXJlbnQucmlnaHQ7IGxlZnRNYXJnaW46IDEwOyByaWdodE1hcmdpbjogMTAgfSBoZWlnaHQ6IDU7IGVkZ2VzOiBRdC5C'
    'b3R0b21FZGdlOyBjdXJzb3JTaGFwZTogUXQuU2l6ZVZlckN1cnNvciB9CiAgICBSZXNpemVab25lIHsgYW5jaG9ycyB7IHRv'
    'cDogcGFyZW50LnRvcDsgYm90dG9tOiBwYXJlbnQuYm90dG9tOyBsZWZ0OiBwYXJlbnQubGVmdDsgdG9wTWFyZ2luOiAxMDsg'
    'Ym90dG9tTWFyZ2luOiAxMCB9IHdpZHRoOiA1OyBlZGdlczogUXQuTGVmdEVkZ2U7IGN1cnNvclNoYXBlOiBRdC5TaXplSG9y'
    'Q3Vyc29yIH0KICAgIFJlc2l6ZVpvbmUgeyBhbmNob3JzIHsgdG9wOiBwYXJlbnQudG9wOyBib3R0b206IHBhcmVudC5ib3R0'
    'b207IHJpZ2h0OiBwYXJlbnQucmlnaHQ7IHRvcE1hcmdpbjogMTA7IGJvdHRvbU1hcmdpbjogMTAgfSB3aWR0aDogNTsgZWRn'
    'ZXM6IFF0LlJpZ2h0RWRnZTsgY3Vyc29yU2hhcGU6IFF0LlNpemVIb3JDdXJzb3IgfQogICAgUmVjdGFuZ2xlIHsgYW5jaG9y'
    'cy5maWxsOiBwYXJlbnQ7IGNvbG9yOiAidHJhbnNwYXJlbnQiOyBib3JkZXIuY29sb3I6IHJvb3QuYm9yZGVyOyB6OiA5OSB9'
    'CgogICAgUm93TGF5b3V0IHsKICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgIGFuY2hvcnMudG9wTWFyZ2lu'
    'OiB0aXRsZUJhci5oZWlnaHQKICAgICAgICBhbmNob3JzLm1hcmdpbnM6IDEKICAgICAgICBzcGFjaW5nOiAwCiAgICAgICAg'
    'UmVjdGFuZ2xlIHsKICAgICAgICAgICAgTGF5b3V0LnByZWZlcnJlZFdpZHRoOiAyMjIKICAgICAgICAgICAgTGF5b3V0LmZp'
    'bGxIZWlnaHQ6IHRydWUKICAgICAgICAgICAgY29sb3I6IHJvb3Quc2lkZWJhcgogICAgICAgICAgICBDb2x1bW5MYXlvdXQg'
    'ewogICAgICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQKICAgICAgICAgICAgICAgIGFuY2hvcnMubWFyZ2luczog'
    'MTgKICAgICAgICAgICAgICAgIHNwYWNpbmc6IDgKICAgICAgICAgICAgICAgIFJpYmJvbk1hcmsgeyBMYXlvdXQucHJlZmVy'
    'cmVkV2lkdGg6IDQyOyBMYXlvdXQucHJlZmVycmVkSGVpZ2h0OiA1MDsgTGF5b3V0LnRvcE1hcmdpbjogOCB9CiAgICAgICAg'
    'ICAgICAgICBDLkxhYmVsIHsgdGV4dDogIkVWR0VOSVVNIjsgY29sb3I6IHJvb3QudGV4dE1haW47IGZvbnQucGl4ZWxTaXpl'
    'OiAyMTsgZm9udC5ib2xkOiB0cnVlOyBmb250LmxldHRlclNwYWNpbmc6IDEuNTsgTGF5b3V0LnRvcE1hcmdpbjogOCB9CiAg'
    'ICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogIk4gRSBUIFcgTyBSIEsiOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQ7IGZv'
    'bnQucGl4ZWxTaXplOiAxMDsgTGF5b3V0LmJvdHRvbU1hcmdpbjogMjggfQogICAgICAgICAgICAgICAgTmF2QnV0dG9uIHsg'
    'bGFiZWw6ICJWUE4iOyBzaG9ydExhYmVsOiAiVlBOIjsgaW5kZXg6IDAgfQogICAgICAgICAgICAgICAgTmF2QnV0dG9uIHsg'
    'bGFiZWw6ICLQn9GA0LjQu9C+0LbQtdC90LjRjyI7IHNob3J0TGFiZWw6ICJBUFAiOyBpbmRleDogMTsgb25DbGlja2VkOiBy'
    'b290LnJlZnJlc2hSdW5uaW5nKCkgfQogICAgICAgICAgICAgICAgTmF2QnV0dG9uIHsgbGFiZWw6ICLQodCw0LnRgtGLINC4'
    'IElQIjsgc2hvcnRMYWJlbDogIk5FVCI7IGluZGV4OiAyIH0KICAgICAgICAgICAgICAgIE5hdkJ1dHRvbiB7IGxhYmVsOiAi'
    '0J/QvtGA0YLRiyI7IHNob3J0TGFiZWw6ICJQUlQiOyBpbmRleDogMyB9CiAgICAgICAgICAgICAgICBOYXZCdXR0b24geyBs'
    'YWJlbDogIkROUyI7IHNob3J0TGFiZWw6ICJETlMiOyBpbmRleDogNCB9CiAgICAgICAgICAgICAgICBOYXZCdXR0b24geyBs'
    'YWJlbDogIldheWRyb2lkIjsgc2hvcnRMYWJlbDogIldBWSI7IGluZGV4OiA1IH0KICAgICAgICAgICAgICAgIEl0ZW0geyBM'
    'YXlvdXQuZmlsbEhlaWdodDogdHJ1ZSB9CiAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogcm9vdC5zdGF0ZS5hY3Rp'
    'dmUgPyAi4pePINCf0L7QtNC60LvRjtGH0LXQvdC+IiA6IChyb290LnN0YXRlLmd1YXJkID8gIuKXjyDQl9Cw0YnQuNGC0LAg'
    '0LLQutC70Y7Rh9C10L3QsCIgOiAi4peLINCe0YLQutC70Y7Rh9C10L3QviIpOyBjb2xvcjogcm9vdC5zdGF0ZS5hY3RpdmUg'
    'PyAiI2E2ZDhjMiIgOiAiI2JhYThhZiIgfQogICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQktC10YDRgdC40Y8g'
    'IiArIChyb290LnN0YXRlLm1hbmFnZXJfdmVyc2lvbiB8fCAi4oCmIik7IGNvbG9yOiAiI2FkOTI5ZSI7IGZvbnQucGl4ZWxT'
    'aXplOiAxMiB9CiAgICAgICAgICAgIH0KICAgICAgICB9CiAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgTGF5'
    'b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICBMYXlvdXQuZmlsbEhlaWdodDogdHJ1ZQogICAgICAgICAgICBMYXlv'
    'dXQubWFyZ2luczogMjgKICAgICAgICAgICAgc3BhY2luZzogMTYKICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICJFVkdF'
    'TklVTSAgLyAgIiArIChyb290LnBhZ2VJbmRleCA9PT0gMCA/ICLQn9Ce0JTQmtCb0K7Qp9CV0J3QmNCVIiA6ICLQmNCh0JrQ'
    'm9Cu0KfQldCd0JjQryIpOyBjb2xvcjogcm9vdC5hY2NlbnQ7IGZvbnQucGl4ZWxTaXplOiAxMDsgZm9udC5sZXR0ZXJTcGFj'
    'aW5nOiAxLjQgfQogICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogWyLQktCw0YggVlBOIiwgItCY0YHQutC70Y7Rh9C10L3Q'
    'uNGPINC/0YDQuNC70L7QttC10L3QuNC5IiwgItCh0LDQudGC0Ysg0LggSVAiLCAi0JjRgdC60LvRjtGH0LXQvdC40Y8g0L/Q'
    'vtGA0YLQvtCyIiwgIkROUyIsICJXYXlkcm9pZCJdW3Jvb3QucGFnZUluZGV4XTsgY29sb3I6IHJvb3QudGV4dE1haW47IGZv'
    'bnQucGl4ZWxTaXplOiAyNzsgZm9udC5ib2xkOiB0cnVlIH0KICAgICAgICAgICAgQy5MYWJlbCB7CiAgICAgICAgICAgICAg'
    'ICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICB2aXNpYmxlOiBCb29sZWFuKHJvb3QuZXJyb3JUZXh0'
    'IHx8IHJvb3QucG9sbEVycm9yVGV4dCkKICAgICAgICAgICAgICAgIHRleHQ6IHJvb3QuZXJyb3JUZXh0IHx8IHJvb3QucG9s'
    'bEVycm9yVGV4dAogICAgICAgICAgICAgICAgY29sb3I6IHJvb3QuYmFkCiAgICAgICAgICAgICAgICB3cmFwTW9kZTogVGV4'
    'dC5XcmFwCiAgICAgICAgICAgIH0KICAgICAgICAgICAgQy5CdXN5SW5kaWNhdG9yIHsgcnVubmluZzogcm9vdC5idXN5OyB2'
    'aXNpYmxlOiBydW5uaW5nOyBMYXlvdXQucHJlZmVycmVkSGVpZ2h0OiAyOCB9CiAgICAgICAgICAgIEMuU2Nyb2xsVmlldyB7'
    'CiAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbEhlaWdo'
    'dDogdHJ1ZQogICAgICAgICAgICAgICAgY2xpcDogdHJ1ZQogICAgICAgICAgICAgICAgY29udGVudFdpZHRoOiBhdmFpbGFi'
    'bGVXaWR0aAogICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICB3aWR0aDogcGFyZW50'
    'LndpZHRoCiAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTgKICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQg'
    'ewogICAgICAgICAgICAgICAgICAgICAgICB2aXNpYmxlOiByb290LnBhZ2VJbmRleCA9PT0gMAogICAgICAgICAgICAgICAg'
    'ICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgIHNwYWNpbmc6IDE4CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgIENhcmQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogcm9vdC50b2tl'
    'blNhdmVkCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICBpbXBsaWNpdEhlaWdodDogZGV2aWNlQm9keS5pbXBsaWNpdEhlaWdodCArIDMyCiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlkOiBkZXZp'
    'Y2VCb2R5CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5maWxsOiBwYXJlbnQ7IGFuY2hvcnMubWFy'
    'Z2luczogMTYKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIEMuTGFiZWwgeyB2aXNpYmxlOiAhcm9vdC5kZXZpY2VFZGl0aW5nOyB0ZXh0OiByb290LnR1bm5lbC5kZXZpY2VfbmFt'
    'ZSB8fCAi0J/QvtC70YPRh9Cw0Y4g0LjQvNGPINGD0YHRgtGA0L7QudGB0YLQstCw4oCmIjsgZm9udC5waXhlbFNpemU6IDE4'
    'OyBmb250LmJvbGQ6IHRydWU7IGNvbG9yOiByb290LnRleHRNYWluOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBlbGlkZTog'
    'VGV4dC5FbGlkZVJpZ2h0IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5UZXh0RmllbGQgeyBpZDog'
    'ZGV2aWNlTmFtZUlucHV0OyB2aXNpYmxlOiByb290LmRldmljZUVkaXRpbmc7IExheW91dC5maWxsV2lkdGg6IHRydWU7IG1h'
    'eGltdW1MZW5ndGg6IDY0OyBwbGFjZWhvbGRlclRleHQ6ICLQmNC80Y8g0YPRgdGC0YDQvtC50YHRgtCy0LAiOyBzZWxlY3RC'
    'eU1vdXNlOiB0cnVlIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiBy'
    'b290LmRldmljZUVkaXRpbmcgPyAi0KHQvtGF0YDQsNC90LjRgtGMIiA6ICLQmNC30LzQtdC90LjRgtGMINC40LzRjyI7IGVu'
    'YWJsZWRCdXR0b246ICFyb290LmJ1c3kgJiYgIXJvb3Quc3RhdGUuY29ubmVjdGluZyAmJiAoIXJvb3QuZGV2aWNlRWRpdGlu'
    'ZyB8fCBkZXZpY2VOYW1lSW5wdXQudGV4dC50cmltKCkubGVuZ3RoID4gMCk7IG9uQ2xpY2tlZDogewogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgaWYgKCFyb290LmRldmljZUVkaXRpbmcpIHsgZGV2aWNlTmFtZUlucHV0LnRl'
    'eHQ9cm9vdC50dW5uZWwuZGV2aWNlX25hbWUgfHwgIiI7IHJvb3QuZGV2aWNlRWRpdGluZz10cnVlOyBkZXZpY2VOYW1lSW5w'
    'dXQuZm9yY2VBY3RpdmVGb2N1cygpIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVsc2Ugcm9v'
    'dC5hY3Rpb24oe2FjdGlvbjoiZGV2aWNlLW5hbWUiLG5hbWU6ZGV2aWNlTmFtZUlucHV0LnRleHQudHJpbSgpfSxmdW5jdGlv'
    'bigpe3Jvb3QuZGV2aWNlRWRpdGluZz1mYWxzZX0pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0gfQog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgdmlzaWJsZTogcm9vdC5kZXZpY2VFZGl0'
    'aW5nOyBsYWJlbDogItCe0YLQvNC10L3QsCI7IG9uQ2xpY2tlZDogcm9vdC5kZXZpY2VFZGl0aW5nPWZhbHNlIH0KICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRl'
    'eHQ6IHJvb3QudHVubmVsLmRldmljZV9uYW1lX3BlbmRpbmcgPyAi0JjQvNGPINGB0L7RhdGA0LDQvdC10L3QviDQvdCwINC6'
    '0L7QvNC/0YzRjtGC0LXRgNC1INC4INCx0YPQtNC10YIg0L7RgtC/0YDQsNCy0LvQtdC90L4g0L/RgNC4INC/0L7QtNC60LvR'
    'jtGH0LXQvdC40LguIiA6ICLQrdGC0L4g0LjQvNGPINCy0LjQtNC90L4g0LIg0LLQtdCxLdC/0LDQvdC10LvQuCDRgdGA0LXQ'
    'tNC4INCy0LDRiNC40YUg0L/QvtC00LrQu9GO0YfQtdC90LjQuS4iOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9k'
    'ZTogVGV4dC5XcmFwOyBjb2xvcjogcm9vdC50ZXh0TXV0ZWQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAg'
    'ICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIENhcmQgewogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgaW1wbGljaXRIZWln'
    'aHQ6IE1hdGgubWF4KDI0MCwgY29ubmVjdGlvbkJvZHkuaW1wbGljaXRIZWlnaHQgKyA0OCkKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIFJlY3RhbmdsZSB7IGFuY2hvcnMubGVmdDogcGFyZW50LmxlZnQ7IGFuY2hvcnMudG9wOiBwYXJlbnQudG9w'
    'OyBhbmNob3JzLmxlZnRNYXJnaW46IDIwOyB3aWR0aDogNDQ7IGhlaWdodDogMzsgY29sb3I6IHJvb3QuYWNjZW50IH0KICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIFJpYmJvbk1hcmsgeyBhbmNob3JzLnJpZ2h0OiBwYXJlbnQucmlnaHQ7IGFuY2hv'
    'cnMudmVydGljYWxDZW50ZXI6IHBhcmVudC52ZXJ0aWNhbENlbnRlcjsgYW5jaG9ycy5yaWdodE1hcmdpbjogMjA7IHdpZHRo'
    'OiAxMDU7IGhlaWdodDogMTUwOyBvcGFjaXR5OiAwLjggfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5'
    'b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogY29ubmVjdGlvbkJvZHkKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBhbmNob3JzLmZpbGw6IHBhcmVudAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFu'
    'Y2hvcnMubWFyZ2luczogMjQKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBhbmNob3JzLnJpZ2h0TWFyZ2luOiAx'
    'NDUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxNQogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIEMuTGFiZWwgeyB0ZXh0OiByb290LnN0YXRlLmFjdGl2ZSA/ICLQn9C+0LTQutC70Y7Rh9C10L3QviDRh9C10YDQ'
    'tdC3INCt0YHRgtC+0L3QuNGOIiA6IChyb290LnR1bm5lbC5ydW5uaW5nID8gItCf0L7QtNC60LvRjtGH0LXQvdC40LXigKYi'
    'IDogItCT0L7RgtC+0LIg0Log0L/QvtC00LrQu9GO0YfQtdC90LjRjiIpOyBjb2xvcjogcm9vdC5zdGF0ZS5hY3RpdmUgPyBy'
    'b290Lmdvb2QgOiByb290LnRleHRNYWluOyBmb250LnBpeGVsU2l6ZTogMjM7IGZvbnQuYm9sZDogdHJ1ZTsgTGF5b3V0LmZp'
    'bGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5M'
    'YWJlbCB7IHRleHQ6IHJvb3QudHVubmVsLm1lc3NhZ2UgfHwgItCS0LLQtdC00LjRgtC1INGC0L7QutC10L0g0LrQu9C40LXQ'
    'vdGC0LAiOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyB3cmFwTW9kZTogVGV4dC5XcmFwOyBjb2xvcjogcm9vdC50ZXh0TXV0'
    'ZWQgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuUHJvZ3Jlc3NCYXIgeyBMYXlvdXQuZmlsbFdpZHRoOiB0'
    'cnVlOyB2aXNpYmxlOiBCb29sZWFuKHJvb3QudHVubmVsLnJ1bm5pbmcpICYmICFyb290LnN0YXRlLmFjdGl2ZTsgZnJvbTog'
    'MDsgdG86IDEwMDsgdmFsdWU6IE51bWJlcihyb290LnR1bm5lbC5wcm9ncmVzcyB8fCAwKSB9CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRv'
    'biB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZDogY29ubmVjdGlvbkJ1dHRvbgogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcmVhZG9ubHkgcHJvcGVydHkgYm9vbCBjYW5EaXNjb25uZWN0OiBC'
    'b29sZWFuKHJvb3QudHVubmVsLnJ1bm5pbmcgfHwgcm9vdC5zdGF0ZS5ndWFyZCkKICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGxhYmVsOiBjYW5EaXNjb25uZWN0ID8gItCe0YLQutC70Y7Rh9C40YLRjCIgOiAi0J/QvtC00LrQ'
    'u9GO0YfQuNGC0YwiCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBwcmltYXJ5OiB0cnVlCiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5ICYmIChyb290LnRv'
    'a2VuU2F2ZWQgfHwgY2FuRGlzY29ubmVjdCkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9uQ2xp'
    'Y2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogY2FuRGlzY29ubmVjdCA/ICJkaXNjb25uZWN0IiA6ICJjb25uZWN0In0pCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'RmxhdEJ1dHRvbiB7IGxhYmVsOiAi0JLQvtGB0YHRgtCw0L3QvtCy0LjRgtGMIjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVz'
    'eSAmJiAhcm9vdC5zdGF0ZS5jb25uZWN0aW5nICYmIHJvb3QudG9rZW5TYXZlZDsgb25DbGlja2VkOiByb290LmFjdGlvbih7'
    'YWN0aW9uOiAicmVwYWlyIn0pIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQktC10YHRjCDRgtGA0LDRhNC40Log0LjQtNGR0YIg0YfQtdGA0LXQ'
    'tyBWUE4sINC60YDQvtC80LUg0LLQutC70Y7Rh9GR0L3QvdGL0YUg0LjRgdC60LvRjtGH0LXQvdC40LkuINCf0YDQuCDQvtCx'
    '0YDRi9Cy0LUg0LfQsNGJ0LjRidGR0L3QvdGL0LUg0L/QvtC00LrQu9GO0YfQtdC90LjRjyDQsdC70L7QutC40YDRg9GO0YLR'
    'gdGPLiI7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiByb290LnRleHRNdXRl'
    'ZCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAg'
    'ICAgICAgICAgICAgQ2FyZCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICBpbXBsaWNpdEhlaWdodDogdG9rZW5Cb2R5LmltcGxpY2l0SGVpZ2h0ICsgNDAK'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgaWQ6IHRva2VuQm9keQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5tYXJnaW5zOiAyMAogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIHNwYWNpbmc6IDEyCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQ'
    'otC+0LrQtdC9INC60LvQuNC10L3RgtCwIjsgZm9udC5waXhlbFNpemU6IDE3OyBmb250LmJvbGQ6IHRydWU7IGNvbG9yOiBy'
    'b290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdmlzaWJsZTogcm9vdC50'
    'b2tlbkxvY2tlZDsgdGV4dDogcm9vdC50dW5uZWwudG9rZW5faGludCB8fCAi0KLQvtC60LXQvSDRgdC+0YXRgNCw0L3RkdC9'
    'IjsgY29sb3I6IHJvb3QudGV4dE11dGVkIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIEMuVGV4dEZpZWxkIHsgaWQ6IHRva2VuSW5wdXQ7IHZpc2libGU6ICFyb290LnRva2Vu'
    'TG9ja2VkOyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBwbGFjZWhvbGRlclRleHQ6ICJFVk4xLeKApiI7IGVjaG9Nb2RlOiBU'
    'ZXh0SW5wdXQuUGFzc3dvcmQ7IHNlbGVjdEJ5TW91c2U6IHRydWU7IGVuYWJsZWQ6ICFyb290LmJ1c3kgJiYgIXJvb3QudHVu'
    'bmVsLnJ1bm5pbmcgfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6IHJv'
    'b3QudG9rZW5Mb2NrZWQgPyAi0JjQt9C80LXQvdC40YLRjCIgOiAi0J/QvtC00YLQstC10YDQtNC40YLRjCI7IGVuYWJsZWRC'
    'dXR0b246ICFyb290LmJ1c3kgJiYgIXJvb3QudHVubmVsLnJ1bm5pbmcgJiYgKHJvb3QudG9rZW5Mb2NrZWQgfHwgL15FVk4x'
    'LVtBLVphLXowLTlfLV17NDN9JC8udGVzdCh0b2tlbklucHV0LnRleHQudHJpbSgpKSk7IG9uQ2xpY2tlZDogewogICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgaWYgKHJvb3QudG9rZW5Mb2NrZWQpIHJvb3QudG9rZW5FZGl0aW5n'
    'ID0gdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZWxzZSByb290LmFjdGlvbih7YWN0aW9u'
    'OiAidG9rZW4tc2F2ZSIsIHRva2VuOiB0b2tlbklucHV0LnRleHQudHJpbSgpfSwgZnVuY3Rpb24oKSB7IHRva2VuSW5wdXQu'
    'Y2xlYXIoKTsgcm9vdC50b2tlbkVkaXRpbmcgPSBmYWxzZSB9KQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICB9IH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IHZpc2libGU6IHJvb3QudG9r'
    'ZW5FZGl0aW5nOyBsYWJlbDogItCe0YLQvNC10L3QsCI7IG9uQ2xpY2tlZDogeyB0b2tlbklucHV0LmNsZWFyKCk7IHJvb3Qu'
    'dG9rZW5FZGl0aW5nID0gZmFsc2UgfSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0OiAi0J7QtNC40L0g0YLQvtC60LXQvSDQvdCwINGH0LXQu9C+0LLQ'
    'tdC60LAg4oCUINC00LvRjyDQstGB0LXRhSDQtdCz0L4g0YPRgdGC0YDQvtC50YHRgtCyLiI7IGNvbG9yOiByb290LnRleHRN'
    'dXRlZCB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAg'
    'ICAgICAgICAgICAgICAgQ2FyZCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVl'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBpbXBsaWNpdEhlaWdodDogcm91dGVCb2R5LmltcGxpY2l0SGVpZ2h0ICsg'
    'NDAKICAgICAgICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgaWQ6IHJvdXRlQm9keQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGFuY2hvcnMuZmlsbDogcGFyZW50'
    'CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgYW5jaG9ycy5tYXJnaW5zOiAyMAogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgIHNwYWNpbmc6IDEyCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6'
    'ICLQnNCw0YDRiNGA0YPRgiI7IGZvbnQucGl4ZWxTaXplOiAxNzsgZm9udC5ib2xkOiB0cnVlOyBjb2xvcjogcm9vdC50ZXh0'
    'TWFpbiB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5Db21ib0JveCB7CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgIGlkOiByb3V0ZVBpY2tlcgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlv'
    'dXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGVuYWJsZWQ6ICFyb290LmJ1'
    'c3kgJiYgIXJvb3Quc3RhdGUuY29ubmVjdGluZwogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBwcm9wZXJ0'
    'eSB2YXIgY2hvaWNlczogW3tpZDoiYXV0byIsbGFiZWw6ItCQ0LLRgtC+0LzQsNGC0LjRh9C10YHQutC4In1dLmNvbmNhdCgo'
    'cm9vdC50dW5uZWwucm91dGVzIHx8IHt9KS5jaG9pY2VzIHx8IFtdKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICBtb2RlbDogY2hvaWNlcwogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB0ZXh0Um9sZTogImxhYmVs'
    'IgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBjdXJyZW50SW5kZXg6IHsKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIHZhciBzZWxlY3RlZCA9IChyb290LnR1bm5lbC5yb3V0ZXMgfHwge30pLnNlbGVjdGVk'
    'IHx8ICJhdXRvIgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgZm9yIChsZXQgaT0wO2k8Y2hvaWNl'
    'cy5sZW5ndGg7aSsrKSBpZiAoY2hvaWNlc1tpXS5pZCA9PT0gc2VsZWN0ZWQpIHJldHVybiBpCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICByZXR1cm4gMAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIG9uQWN0aXZhdGVkOiByb290LmFjdGlvbih7YWN0aW9uOiJyb3V0'
    'ZSIsdmFsdWU6Y2hvaWNlc1tjdXJyZW50SW5kZXhdLmlkfSkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQkNCy0YLQvtC80LDRgtC40YfQtdGB0LrQ'
    'uDog0L7QtNC40L0g0LfQsNC80LXRgCwg0LfQsNGC0LXQvCDQv9C+0LTQutC70Y7Rh9C10L3QuNC1INC/0L4g0YHQvtGF0YDQ'
    'sNC90ZHQvdC90L7QvNGDINC/0L7RgNGP0LTQutGDLiDQmtCw0LbQtNGL0Lkg0L3QvtCy0YvQuSDQt9Cw0L/Rg9GB0Log4oCU'
    'INGBINC/0LXRgNCy0L7Qs9C+INC80LXRgdGC0LAuIMKr0JLQvtGB0YHRgtCw0L3QvtCy0LjRgtGMwrsg0L/QvtCy0YLQvtGA'
    '0Y/QtdGCINC30LDQvNC10YAuIjsgd3JhcE1vZGU6IFRleHQuV3JhcDsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgY29sb3I6'
    'IHJvb3QudGV4dE11dGVkIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBSZXBlYXRlciB7CiAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgIG1vZGVsOiAocm9vdC50dW5uZWwucm91dGVzIHx8IHt9KS5vcmRlciB8fCBbXQog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBkZWxlZ2F0ZTogQy5MYWJlbCB7CiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBzdHJpbmcgbW9kZWxEYXRhCiAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICByZXF1aXJlZCBwcm9wZXJ0eSBpbnQgaW5kZXgKICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIHRleHQ6IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICB2YXIgY2hvaWNlcyA9IChyb290LnR1bm5lbC5yb3V0ZXMgfHwge30pLmNob2ljZXMgfHwgW10KICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICB2YXIgbGFiZWwgPSBtb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICBmb3IgKGxldCBpPTA7aTxjaG9pY2VzLmxlbmd0aDtpKyspIGlmIChjaG9pY2VzW2ld'
    'LmlkID09PSBtb2RlbERhdGEpIGxhYmVsPWNob2ljZXNbaV0ubGFiZWwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICByZXR1cm4gKGluZGV4KzEpKyIuICIrbGFiZWwKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRy'
    'dWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHdyYXBNb2RlOiBUZXh0LldyYXAKICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGNvbG9yOiByb290LnRleHRNdXRlZAogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIEZsYXRCdXR0b24g'
    'eyBsYWJlbDogItCe0YLRh9GR0YIg0LTQu9GPINC/0L7QtNC00LXRgNC20LrQuCI7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1'
    'c3kgJiYgIXJvb3Quc3RhdGUuY29ubmVjdGluZzsgb25DbGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiJyZXBvcnQtcHJl'
    'dmlldyJ9LGZ1bmN0aW9uKHJlcGx5KXsKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHZhciByZXBvcnQ9SlNPTi5wYXJz'
    'ZShyZXBseS5vdXRwdXQpO3Jvb3QucmVwb3J0SWQ9cmVwb3J0LnJlcG9ydF9pZDtyb290LnJlcG9ydFRleHQ9SlNPTi5zdHJp'
    'bmdpZnkocmVwb3J0LG51bGwsMik7cmVwb3J0Q29uc2VudC5jaGVja2VkPWZhbHNlO3N1cHBvcnREaWFsb2cub3BlbigpCiAg'
    'ICAgICAgICAgICAgICAgICAgICAgIH0pIH0KICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi'
    '0J/RgNC+0LLQtdGA0LjRgtGMINC+0LHQvdC+0LLQu9C10L3QuNGPIjsgZW5hYmxlZEJ1dHRvbjogIXJvb3QuYnVzeTsgb25D'
    'bGlja2VkOiByb290LmFjdGlvbih7YWN0aW9uOiAidXBkYXRlIn0pIH0KICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAg'
    'ICAgICAgICAgICAgQ29sdW1uTGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogcm9vdC5wYWdlSW5k'
    'ZXggPj0gMSAmJiByb290LnBhZ2VJbmRleCA8PSA0CiAgICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6'
    'IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgc3BhY2luZzogMTYKICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJl'
    'bCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICB3cmFwTW9kZTogVGV4dC5XcmFwCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBjb2xvcjogcm9vdC50'
    'ZXh0TXV0ZWQKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHRleHQ6IHJvb3QucGFnZUluZGV4ID09PSAxID8gItCS0YvQ'
    'sdGA0LDQvdC90YvQtSDQv9GA0LjQu9C+0LbQtdC90LjRjyDQv9C+0LTQutC70Y7Rh9Cw0Y7RgtGB0Y8g0L3QsNC/0YDRj9C8'
    '0YPRji4g0J7RgdGC0LDQu9GM0L3Ri9C1INC40YHQv9C+0LvRjNC30YPRjtGCIFZQTi4iIDogcm9vdC5wYWdlSW5kZXggPT09'
    'IDIgPyAi0JTQvtCx0LDQstGM0YLQtSDQtNC+0LzQtdC9LCDQsNC00YDQtdGBINC40LvQuCDQv9C+0LTRgdC10YLRjC4g0JTQ'
    'vtC80LXQvdGLINCy0LrQu9GO0YfQsNGO0YIg0L/QvtC00LTQvtC80LXQvdGLOyDQt9C90LDQuiA9INC30LDQtNCw0ZHRgiDR'
    'gtC+0YfQvdC+0LUg0YHQvtCy0L/QsNC00LXQvdC40LUuINCf0YDQuCDQvtCx0YnQtdC8IElQINC70YPRh9GI0LUg0YPQutCw'
    '0LfRi9Cy0LDRgtGMINC00L7QvNC10L0uIiA6IHJvb3QucGFnZUluZGV4ID09PSAzID8gItCY0YHRhdC+0LTRj9GJ0LjQtSDi'
    'gJQg0L/QvtC00LrQu9GO0YfQtdC90LjRjyDQuiDRg9C60LDQt9Cw0L3QvdC+0LzRgyDQv9C+0YDRgtGDLiDQktGF0L7QtNGP'
    '0YnQuNC1IOKAlCDQv9GA0Y/QvNGL0LUg0L7RgtCy0LXRgtGLINCy0LDRiNC10LPQviDRgdC10YDQstC10YDQsC4g0J7QsdCw'
    'IOKAlCDQvtCx0LAg0L3QsNC/0YDQsNCy0LvQtdC90LjRjy4iIDogItCe0LHRi9GH0L3Ri9C5IEROUyDQvtGB0YLQsNGR0YLR'
    'gdGPINCyIFZQTi4g0JTQvtCx0LDQstC70LXQvdC90YvQtSDQt9C00LXRgdGMIEROUy3RgdC10YDQstC10YDRiyDQv9C+0LvR'
    'g9GH0LDRjtGCINC30LDQv9GA0L7RgdGLINC90LDQv9GA0Y/QvNGD0Y4g0Lgg0LzQvtCz0YPRgiDQstC40LTQtdGC0Ywg0LfQ'
    'sNC/0YDQsNGI0LjQstCw0LXQvNGL0LUg0LjQvNC10L3QsC4g0K3RgtC+INC90LUg0YHQv9C40YHQvtC6INGB0LDQudGC0L7Q'
    'si4iCiAgICAgICAgICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICAgICAgUm93TGF5b3V0IHsKICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IEMuQ29tYm9Cb3ggeyBpZDogcG9ydFByb3RvY29sOyB2aXNpYmxlOiByb290LnBhZ2VJbmRleCA9PT0gMzsgbW9kZWw6IFsi'
    'VENQIiwgIlVEUCIsICJCT1RIIl07IExheW91dC5wcmVmZXJyZWRXaWR0aDogMTAwIH0KICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgIEMuVGV4dEZpZWxkIHsgaWQ6IGV4Y2VwdGlvbklucHV0OyBMYXlvdXQuZmlsbFdpZHRoOiB0cnVlOyBzZWxlY3RC'
    'eU1vdXNlOiB0cnVlOyBwbGFjZWhvbGRlclRleHQ6IHJvb3QucGFnZUluZGV4ID09PSAxID8gItCY0LzRjyDQv9GA0L7RhtC1'
    '0YHRgdCwINC40LvQuCAv0L/QvtC70L3Ri9C5L9C/0YPRgtGMIiA6IHJvb3QucGFnZUluZGV4ID09PSAyID8gImV4YW1wbGUu'
    'Y29tINC40LvQuCAxOTIuMTY4LjEuMjAiIDogcm9vdC5wYWdlSW5kZXggPT09IDMgPyAiMjU1NjUiIDogItCQ0LTRgNC10YEg'
    'RE5TLCDQvdCw0L/RgNC40LzQtdGAIDE5Mi4xNjguMS4xIiB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkNvbWJv'
    'Qm94IHsgaWQ6IHBvcnREaXJlY3Rpb247IHZpc2libGU6IHJvb3QucGFnZUluZGV4ID09PSAzOyBtb2RlbDogWyLQmNGB0YXQ'
    'vtC00Y/RidC40LUiLCAi0JLRhdC+0LTRj9GJ0LjQtSIsICLQntCx0LAiXTsgTGF5b3V0LnByZWZlcnJlZFdpZHRoOiAxNDAg'
    'fQogICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0JTQvtCx0LDQstC40YLRjCI7IHBy'
    'aW1hcnk6IHRydWU7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3kgJiYgZXhjZXB0aW9uSW5wdXQudGV4dC50cmltKCkubGVu'
    'Z3RoID4gMDsgb25DbGlja2VkOiB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgY29uc3QgdmFsdWUgPSByb290'
    'LnBhZ2VJbmRleCA9PT0gMyA/IHBvcnRQcm90b2NvbC5jdXJyZW50VGV4dC50b0xvd2VyQ2FzZSgpICsgIjoiICsgZXhjZXB0'
    'aW9uSW5wdXQudGV4dC50cmltKCkgKyAiOiIgKyBbIm91dCIsICJpbiIsICJib3RoIl1bcG9ydERpcmVjdGlvbi5jdXJyZW50'
    'SW5kZXhdIDogZXhjZXB0aW9uSW5wdXQudGV4dC50cmltKCkKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICByb290'
    'LmFjdGlvbih7YWN0aW9uOiAiYWRkIiwgY2F0ZWdvcnk6IHJvb3QuY2F0ZWdvcnksIHZhbHVlOiB2YWx1ZX0sIGZ1bmN0aW9u'
    'KCkgeyBleGNlcHRpb25JbnB1dC5jbGVhcigpIH0pCiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9IH0KICAgICAgICAg'
    'ICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICBSZXBlYXRlciB7CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICBtb2RlbDogcm9vdC5wb2xpY3lbcm9vdC5jYXRlZ29yeV0gfHwgW10KICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIGRlbGVnYXRlOiBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJlcXVpcmVkIHByb3Bl'
    'cnR5IHN0cmluZyBtb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBMYXlvdXQuZmlsbFdpZHRoOiB0'
    'cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6IG1vZGVsRGF0YTsgTGF5b3V0LmZp'
    'bGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3JhcEFueXdoZXJlOyBjb2xvcjogcm9vdC50ZXh0TWFpbiB9CiAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgRmxhdEJ1dHRvbiB7IGxhYmVsOiAi0KPQtNCw0LvQuNGC0YwiOyBkYW5nZXI6'
    'IHRydWU7IGVuYWJsZWRCdXR0b246ICFyb290LmJ1c3k7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogInJlbW92'
    'ZSIsIGNhdGVnb3J5OiByb290LmNhdGVnb3J5LCB2YWx1ZTogbW9kZWxEYXRhfSkgfQogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgfQogICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB2aXNp'
    'YmxlOiAhKHJvb3QucG9saWN5W3Jvb3QuY2F0ZWdvcnldIHx8IFtdKS5sZW5ndGg7IHRleHQ6ICLQktCw0YjQuNGFINC40YHQ'
    'utC70Y7Rh9C10L3QuNC5INC/0L7QutCwINC90LXRgiI7IGNvbG9yOiByb290LnRleHRNdXRlZCB9CiAgICAgICAgICAgICAg'
    'ICAgICAgICAgIFJpYmJvblN3aXRjaCB7IHRleHQ6ICLQntGC0L7QsdGA0LDQt9C40YLRjCDQsdCw0LfQvtCy0YvQtSDQuNGB'
    '0LrQu9GO0YfQtdC90LjRjyI7IGNoZWNrZWQ6IHJvb3Quc2hvd0Jhc2U7IG9uVG9nZ2xlZDogcm9vdC5zaG93QmFzZSA9IGNo'
    'ZWNrZWQgfQogICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogcm9vdC5zaG93'
    'QmFzZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgUmVwZWF0ZXIgewogICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgIG1vZGVsOiAocm9vdC5wb2xpY3kuYmFzZSB8fCB7fSlbcm9vdC5jYXRlZ29yeV0gfHwgW10KICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICBkZWxlZ2F0ZTogUm93TGF5b3V0IHsKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgcmVxdWlyZWQgcHJvcGVydHkgdmFyIG1vZGVsRGF0YQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBM'
    'YXlvdXQuZmlsbFdpZHRoOiB0cnVlCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIEMuTGFiZWwgeyB0ZXh0'
    'OiBtb2RlbERhdGEubGFiZWw7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHdyYXBNb2RlOiBUZXh0LldyYXA7IGNvbG9yOiBy'
    'b290LnRleHRNYWluIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgUmliYm9uU3dpdGNoIHsgY2hlY2tl'
    'ZDogQm9vbGVhbihtb2RlbERhdGEuZW5hYmxlZCk7IGVuYWJsZWQ6ICFyb290LmJ1c3k7IG9uVG9nZ2xlZDogcm9vdC5hY3Rp'
    'b24oe2FjdGlvbjogImJhc2UiLCBjYXRlZ29yeTogcm9vdC5jYXRlZ29yeSwgdmFsdWU6IG1vZGVsRGF0YS5pZCwgZW5hYmxl'
    'ZDogY2hlY2tlZH0pIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3Jh'
    'cE1vZGU6IFRleHQuV3JhcDsgY29sb3I6IHJvb3QudGV4dE11dGVkOyB0ZXh0OiAi0JLRiyDQvNC+0LbQtdGC0LUg0LLRi9C6'
    '0LvRjtGH0LjRgtGMINC70Y7QsdC+0LUg0LHQsNC30L7QstC+0LUg0L/RgNCw0LLQuNC70L4uINCh0LrRgNGL0YLQuNC1INGB'
    '0L/QuNGB0LrQsCDQvdC1INC80LXQvdGP0LXRgiDQtdCz0L4g0YHQvtGB0YLQvtGP0L3QuNC1LiIgfQogICAgICAgICAgICAg'
    'ICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgIENvbHVtbkxheW91dCB7CiAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICB2aXNpYmxlOiByb290LnBhZ2VJbmRleCA9PT0gMQogICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0'
    'LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6ICLQl9Cw0L/Rg9GJ'
    '0LXQvdGLINGB0LXQudGH0LDRgSI7IGZvbnQucGl4ZWxTaXplOiAxODsgZm9udC5ib2xkOiB0cnVlOyBjb2xvcjogcm9vdC50'
    'ZXh0TWFpbiB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBSb3dMYXlvdXQgewogICAgICAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgIExheW91dC5maWxsV2lkdGg6IHRydWUKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLlRleHRG'
    'aWVsZCB7IGlkOiBhcHBTZWFyY2g7IExheW91dC5maWxsV2lkdGg6IHRydWU7IHBsYWNlaG9sZGVyVGV4dDogItCf0L7QuNGB'
    '0Log0L/RgNC40LvQvtC20LXQvdC40Y8iIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsg'
    'bGFiZWw6ICLQntCx0L3QvtCy0LjRgtGMINGB0L/QuNGB0L7QuiI7IGVuYWJsZWRCdXR0b246ICFyb290LnJ1bm5pbmdQZW5k'
    'aW5nOyBvbkNsaWNrZWQ6IHJvb3QucmVmcmVzaFJ1bm5pbmcoKSB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICBSZXBlYXRlciB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgbW9k'
    'ZWw6IHJvb3QucGFnZUluZGV4ID09PSAxID8gcm9vdC5maWx0ZXJlZFJ1bm5pbmcoKSA6IFtdCiAgICAgICAgICAgICAgICAg'
    'ICAgICAgICAgICAgICAgZGVsZWdhdGU6IFJvd0xheW91dCB7CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg'
    'IHJlcXVpcmVkIHByb3BlcnR5IHZhciBtb2RlbERhdGEKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5'
    'b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDb2x1bW5MYXlvdXQgewog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAg'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgQy5MYWJlbCB7IHRleHQ6IG1vZGVsRGF0YS5uYW1lOyBjb2xvcjogcm9v'
    'dC50ZXh0TWFpbiB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgdGV4dDogbW9k'
    'ZWxEYXRhLmV4ZTsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgZWxpZGU6IFRleHQuRWxpZGVNaWRkbGU7IGNvbG9yOiByb290'
    'LnRleHRNdXRlZDsgZm9udC5waXhlbFNpemU6IDExIH0KICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgfQog'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICBGbGF0QnV0dG9uIHsgbGFiZWw6IG1vZGVsRGF0YS5leGNsdWRl'
    'ZCA/ICLQlNC+0LHQsNCy0LvQtdC90L4iIDogItCSINC+0LHRhdC+0LQiOyBlbmFibGVkQnV0dG9uOiAhcm9vdC5idXN5ICYm'
    'ICFtb2RlbERhdGEuZXhjbHVkZWQ7IG9uQ2xpY2tlZDogcm9vdC5hY3Rpb24oe2FjdGlvbjogImFkZCIsIGNhdGVnb3J5OiAi'
    'YXBwbGljYXRpb25zIiwgdmFsdWU6IFN0cmluZyhtb2RlbERhdGEuZXhlIHx8IG1vZGVsRGF0YS5uYW1lIHx8ICIiKX0pIH0K'
    'ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAg'
    'ICAgICAgICAgICAgICAgIH0KICAgICAgICAgICAgICAgICAgICB9CiAgICAgICAgICAgICAgICAgICAgQ29sdW1uTGF5b3V0'
    'IHsKICAgICAgICAgICAgICAgICAgICAgICAgdmlzaWJsZTogcm9vdC5wYWdlSW5kZXggPT09IDUKICAgICAgICAgICAgICAg'
    'ICAgICAgICAgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZQogICAgICAgICAgICAgICAgICAgICAgICBzcGFjaW5nOiAxOAogICAg'
    'ICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3JhcE1vZGU6IFRleHQuV3Jh'
    'cDsgY29sb3I6IHJvb3QudGV4dE11dGVkOyB0ZXh0OiAiV2F5ZHJvaWQg0YPQv9GA0LDQstC70Y/QtdGC0YHRjyDQvtGC0LTQ'
    'tdC70YzQvdC+INC+0YIg0L/RgNC40LvQvtC20LXQvdC40Lkg0LrQvtC80L/RjNGO0YLQtdGA0LAuINCf0L4g0YPQvNC+0LvR'
    'h9Cw0L3QuNGOINCy0LXRgdGMINC10LPQviDRgtGA0LDRhNC40LosINCy0LrQu9GO0YfQsNGPIEROUywg0LjQtNGR0YIg0L3Q'
    'sNC/0YDRj9C80YPRji4iIH0KICAgICAgICAgICAgICAgICAgICAgICAgUmliYm9uU3dpdGNoIHsgdGV4dDogIldheWRyb2lk'
    'INCyINC+0LHRhdC+0LQgVlBOIjsgY2hlY2tlZDogcm9vdC5wb2xpY3kud2F5ZHJvaWRfZGlyZWN0ICE9PSBmYWxzZTsgZW5h'
    'YmxlZDogIXJvb3QuYnVzeTsgb25Ub2dnbGVkOiByb290LmFjdGlvbih7YWN0aW9uOiAid2F5ZHJvaWQiLCBlbmFibGVkOiBj'
    'aGVja2VkfSkgfQogICAgICAgICAgICAgICAgICAgICAgICBDLkxhYmVsIHsgTGF5b3V0LmZpbGxXaWR0aDogdHJ1ZTsgd3Jh'
    'cE1vZGU6IFRleHQuV3JhcDsgY29sb3I6IHJvb3QudGV4dE11dGVkOyB0ZXh0OiByb290LnBvbGljeS53YXlkcm9pZF9kaXJl'
    'Y3QgIT09IGZhbHNlID8gItCf0YDRj9C80L7QtSDQv9C+0LTQutC70Y7Rh9C10L3QuNC1OiBXYXlkcm9pZCDQuNGB0L/QvtC7'
    '0YzQt9GD0LXRgiDQsNC00YDQtdGBINCy0LDRiNC10LPQviDQv9GA0L7QstCw0LnQtNC10YDQsC4g0J7QsdGJ0LjQtSDQuNGB'
    '0LrQu9GO0YfQtdC90LjRjyDQvdC1INC+0LPRgNCw0L3QuNGH0LjQstCw0Y7RgiDRjdGC0L7RgiDRgNC10LbQuNC8LiIgOiAi'
    'V2F5ZHJvaWQg0LjRgdC/0L7Qu9GM0LfRg9C10YIgVlBOLiDQn9GA0Lgg0L7QsdGA0YvQstC1INGC0YPQvdC90LXQu9GPINC1'
    '0LPQviDQstC90LXRiNC90LjQtSDQv9C+0LTQutC70Y7Rh9C10L3QuNGPINCx0LvQvtC60LjRgNGD0Y7RgtGB0Y8uIiB9CiAg'
    'ICAgICAgICAgICAgICAgICAgfQogICAgICAgICAgICAgICAgfQogICAgICAgICAgICB9CiAgICAgICAgfQogICAgfQp9Cg=='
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
 return args.cmd not in (None,'status','version','logs','rules','watch','internal-waydroid-watch','internal-vpn-tunnel','internal-vpn-tunnel-cleanup','internal-tls-client','internal-vpn-pause-main') and not (args.cmd=='ui' and args.ui_cmd in ('state','running'))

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
