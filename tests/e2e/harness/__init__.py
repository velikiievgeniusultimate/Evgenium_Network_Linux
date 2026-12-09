"""Shared harness utilities for EvgeniumVPN opaque-box E2E tests."""
from __future__ import annotations

import pathlib
import sys

E2E_ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO_ROOT = E2E_ROOT.parent.parent
STARFIVE_DIR = pathlib.Path("/home/Evgenius/Desktop/StarFive-Connect/StarFive-Connect")

if str(E2E_ROOT) not in sys.path:
    sys.path.insert(0, str(E2E_ROOT))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
