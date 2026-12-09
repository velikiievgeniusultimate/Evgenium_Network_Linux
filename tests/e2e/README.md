# EvgeniumVPN Opaque-Box E2E Test Suite (`tests/e2e/`)

Requirement-driven, zero-external-dependency Python `unittest` 4-tier E2E suite covering all 13 features (`F1`–`F13`) of `EvgeniumVPN`.

## Directory Layout

- `harness/`
  - `tags.py`: `@tier(1..4)` and `@feature("F1".."F13")` metadata decorators
  - `sandbox.py`: Unprivileged `bwrap --unshare-all` sandbox runner for `install.sh` and `vpnctl.py`
  - `netns.py`: Unprivileged `unshare -Urn` loopback netns + OpenSSL ephemeral mTLS PKI helper
  - `qml_driver.py`: Offscreen `/sbin/qml6` (`QT_QPA_PLATFORM=offscreen`) + `src/evgenium_gui.py` bridge runner
  - `https_fixture.py`: Ephemeral TLS `ThreadingHTTPServer` + stalling-stream server
  - `os_release.py`: 10-distro `/etc/os-release` + `/etc/arch-release` matrix (`arch`, `endeavouros`, `cachyos`, `manjaro`, `fedora`, `nobara`, `debian`, `ubuntu`, `linuxmint`, `pop`) + negative OS fixtures
  - `manifest_validators.py`: Legacy `0.2.11` Windows `Validate-Manifest`, legacy `0.2.11-beta` Android `AppUpdates`/`UpdatePolicy`, and Linux/Windows/Android channel schema validators
- `test_f01_audit_docs.py` .. `test_f13_github_release.py`: Tier 1 & Tier 2 tests for `F1`–`F13`
- `test_tier3_pairwise.py`: Tier 3 cross-feature pairwise combination tests
- `test_tier4_scenarios.py`: Tier 4 real-world end-to-end application scenarios
- `test_infra_selfcheck.py`: `--self-check` infrastructure verification
- `starfive_dual_path_harness.py`: Non-disruptive StarFive-Connect `ip netns` dual-path verifier (`--dry-run` / `--live`)
- `github_release_e2e.py`: Reproducible GitHub release & cross-platform updater parity verifier (`--dry-run` / `--live`)
- `run_e2e.py`: Filtered runner (`--self-check`, `--tier`, `--feature`, `--live-starfive`, `--live-github`, `--json`)

## Running

```bash
# 1. Verify all E2E harnesses, sandboxes, netns, QML driver, and dry-runs
python3 tests/e2e/run_e2e.py --self-check -v

# 2. Run all 4 tiers (offline deterministic mode)
python3 tests/e2e/run_e2e.py --tier all --json

# 3. Filter by tier or feature
python3 tests/e2e/run_e2e.py --tier 1 --feature F7 -v

# 4. Run via standard Python unittest discovery
python3 -m unittest discover -s tests/e2e -v

# 5. Run live StarFive-Connect & GitHub checks (M6)
python3 tests/e2e/run_e2e.py --live-starfive --live-github -v
python3 tests/e2e/starfive_dual_path_harness.py --live --mode external --json
python3 tests/e2e/github_release_e2e.py --live --json
```

> Note: `tests/e2e/` intentionally omits `__init__.py` so CI's `python -m unittest discover -s tests -v` continues executing the existing unit test suite cleanly without interference.
