#!/usr/bin/env python3
"""Opaque-box 4-tier E2E test runner for EvgeniumVPN.

Examples:
  python3 tests/e2e/run_e2e.py --self-check
  python3 tests/e2e/run_e2e.py --tier all --json
  python3 tests/e2e/run_e2e.py --tier 1 --feature F7
  python3 tests/e2e/run_e2e.py --live-starfive --live-github
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import unittest
from pathlib import Path
from typing import Any

E2E_ROOT = Path(__file__).resolve().parent
if str(E2E_ROOT) not in sys.path:
    sys.path.insert(0, str(E2E_ROOT))

from harness.tags import ALL_FEATURES


def _iter_tests(suite: unittest.TestSuite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _iter_tests(item)
        else:
            yield item


def _test_meta(test: unittest.TestCase) -> tuple[int | None, tuple[str, ...]]:
    method = getattr(test, test._testMethodName, None)
    tier_val = getattr(method, "_e2e_tier", None) if method else None
    feat_val = getattr(method, "_e2e_features", ()) if method else ()
    return tier_val, tuple(feat_val)


def discover_filtered_suite(
    *,
    tier_filter: str = "all",
    feature_filter: str | None = None,
    self_check: bool = False,
) -> tuple[unittest.TestSuite, list[dict[str, Any]]]:
    loader = unittest.TestLoader()
    raw = loader.discover(start_dir=str(E2E_ROOT), pattern="test_*.py", top_level_dir=str(E2E_ROOT))
    filtered = unittest.TestSuite()
    metadata: list[dict[str, Any]] = []

    for test in _iter_tests(raw):
        t_tier, t_feats = _test_meta(test)
        if self_check:
            if t_tier != 0:
                continue
        else:
            if t_tier == 0:
                continue
            if tier_filter != "all" and t_tier != int(tier_filter):
                continue
            if feature_filter and feature_filter not in t_feats:
                continue
        filtered.addTest(test)
        metadata.append({"id": test.id(), "tier": t_tier, "features": list(t_feats)})
    return filtered, metadata


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tier", choices=("1", "2", "3", "4", "all"), default="all")
    ap.add_argument("--feature", choices=ALL_FEATURES, default=None)
    ap.add_argument("--self-check", action="store_true", help="Run harness & dry-run infrastructure self-checks")
    ap.add_argument("--live-starfive", action="store_true", help="Enable EVG_E2E_LIVE_STARFIVE=1")
    ap.add_argument("--live-github", action="store_true", help="Enable EVG_E2E_LIVE_GITHUB=1")
    ap.add_argument("--json", action="store_true", help="Emit structured JSON summary")
    ap.add_argument("-v", "--verbose", action="store_true", help="Verbose unittest output")
    args = ap.parse_args()

    if args.live_starfive:
        os.environ["EVG_E2E_LIVE_STARFIVE"] = "1"
    if args.live_github:
        os.environ["EVG_E2E_LIVE_GITHUB"] = "1"

    suite, meta = discover_filtered_suite(
        tier_filter=args.tier,
        feature_filter=args.feature,
        self_check=args.self_check,
    )

    stream = sys.stderr if args.json else sys.stdout
    verbosity = 2 if args.verbose else (0 if args.json else 1)
    runner = unittest.TextTestRunner(stream=stream, verbosity=verbosity)
    result = runner.run(suite)

    tier_counts: dict[str, int] = {"1": 0, "2": 0, "3": 0, "4": 0, "0": 0}
    feature_counts: dict[str, int] = {f: 0 for f in ALL_FEATURES}
    for entry in meta:
        t_key = str(entry["tier"])
        tier_counts[t_key] = tier_counts.get(t_key, 0) + 1
        for f in entry["features"]:
            feature_counts[f] = feature_counts.get(f, 0) + 1

    awaiting_failures = []
    unexpected_failures = []
    for test, tb in result.failures:
        if "[AWAITING M" in tb:
            awaiting_failures.append({"id": test.id(), "reason": tb.strip().splitlines()[-1]})
        else:
            unexpected_failures.append({"id": test.id(), "reason": tb.strip().splitlines()[-1]})
    errors = [{"id": test.id(), "reason": tb.strip().splitlines()[-1]} for test, tb in result.errors]
    skipped = [{"id": test.id(), "reason": reason} for test, reason in result.skipped]

    summary = {
        "self_check": args.self_check,
        "total_discovered": len(meta),
        "tests_run": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped),
        "failed": len(result.failures),
        "awaiting_milestone_failures": len(awaiting_failures),
        "unexpected_failures": len(unexpected_failures),
        "errors": len(errors),
        "skipped": len(skipped),
        "tier_counts": {k: v for k, v in tier_counts.items() if k != "0"} if not args.self_check else {"self_check": tier_counts["0"]},
        "feature_counts": feature_counts,
        "awaiting_details": awaiting_failures,
        "unexpected_details": unexpected_failures,
        "error_details": errors,
        "skipped_details": skipped,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            f"\nE2E Summary: run={summary['tests_run']} pass={summary['passed']} "
            f"fail={summary['failed']} (awaiting_milestone={summary['awaiting_milestone_failures']}, "
            f"unexpected={summary['unexpected_failures']}) errors={summary['errors']} skipped={summary['skipped']}"
        )
        if not args.self_check:
            print(f"Tier counts: T1={tier_counts['1']} T2={tier_counts['2']} T3={tier_counts['3']} T4={tier_counts['4']}")

    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
