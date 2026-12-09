# EvgeniumVPN Release Verification Report (`M6`)

**Date:** 2026-12-09 UTC  
**Repository:** `https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux`  
**Verified Commit Baseline:** `72e335f85deca428fdd33fdd8aa4a90b5a438570` (`Test Evgenium VPN` CI run `48280827666`; releases `v0.7.0` at `e21255d` and `windows-v0.3.0` at `e049c69`)  
**Product Name:** `EvgeniumVPN` (rebranded from `Evgenium Network` / `evgenium_network_linux` while preserving repository slug, system paths, Android `applicationId`, and self-updater URLs for seamless upgrades from `0.6.6`, `0.2.11`, and `0.2.11-beta`).

---

## 1. Published GitHub Releases (`R5`)

### 1.1 Linux Stable Release (`v0.7.0`)
- **Workflow Run:** `Test Evgenium VPN` (`48276559197` / `48277964104` — `test` + `publish-linux` **PASS**)
- **Release Tag:** `v0.7.0` (`name: "Linux 0.7.0 — EvgeniumVPN"`, `isDraft: false`, `isPrerelease: false`, `targetCommitish: e21255dc865554812a1ae34357430b2572bcdb54`)
- **Assets (`gh release view v0.7.0`):**
  - `vpn-manager-0.7.0.tar.gz` — `size: 130569`, `digest: sha256:8c6302b30b7f54141d83bf7fe824c168452e53fada620dfd71de01da92af9e16`
  - `vpn-manager-0.7.0.tar.gz.sha256` — `size: 91`, `digest: sha256:c5af8347013d2e532dedd564623116f4a25656222c16efc0e489ed007d7edb5d`
- **Manifest Parity (`update/stable.json`, `update/experimental.json`, `update/testing.json`):**
  - `version: "0.7.0"`
  - `sha256: "8c6302b30b7f54141d83bf7fe824c168452e53fada620dfd71de01da92af9e16"` (exact match to `dist/vpn-manager-0.7.0.tar.gz` and `v0.7.0` release asset)
  - `url: "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.0.tar.gz"`

### 1.2 Windows Stable Release (`windows-v0.3.0`)
- **Workflow Run:** `Windows client` (`48277963678` on `windows-2022` — `build` including `Optional real Windows full-tunnel E2E` + `publish` **PASS**)
- **Release Tag:** `windows-v0.3.0` (`name: "EvgeniumVPN Windows 0.3.0"`, `isDraft: false`, `isPrerelease: false`, `targetCommitish: e049c6940cc8a3642b4da5e42fc4de02b02ee349`)
- **Assets (`gh release view windows-v0.3.0`):**
  - `Evgenium-Windows-0.3.0-x64-Setup.exe` — `size: 24622043`, `digest: sha256:b693cf83af822afeae4ca76838648ab78d9978dc3ae3107aed5180ff5920de71`
  - `SHA256SUMS` — `size: 103`, `digest: sha256:e669bb96ece5f87bfa25abe425eecce3c6fcc185a12f05f3fdae10991634dfae`
- **Manifest Parity (`releases/windows/stable.json` & `releases/windows/experimental.json`):**
  - Automated publisher commits: `6c60253` (`stable`) and `f80eb4b` (`experimental`)
  - `schema: 2`, `version: "0.3.0"`, `prerelease` omitted on `stable.json` (`false` on `experimental.json`) for full backward compatibility with legacy Windows `0.2.11` `Validate-Manifest`
  - `installer_sha256: "b693cf83af822afeae4ca76838648ab78d9978dc3ae3107aed5180ff5920de71"`, `installer_size: 24622043` (exact match to `windows-v0.3.0` release asset)
  - `installer_url: "https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/windows-v0.3.0/Evgenium-Windows-0.3.0-x64-Setup.exe"`

### 1.3 Android Release Status (`android-v0.3.0` — `pending_signing_key`)
- **Android Lab CI:** `Android lab build` (`48275449355`) **PASS** (`test_android_m5_contracts.py` + debug multi-ABI `./android/build.sh` + unit tests).
- **Release Signing Status:** `android-v0.3.0` remains **`pending_signing_key: true`** in `releases/android/stable.json` and `releases/android/experimental.json` (`version_code: 23`, `size: null`, `sha256: null`), and `releases/android/beta.json` remains honestly at `0.2.11-beta` (`version_code: 22`).
- **Reason:** The private release signing keystore (`release.p12` + `store-password.txt` matching `UpdatePolicy.SIGNER` = `2cc051f3ec0950ac29a3e86772449e9d8492fed078e323768d25facb397f9aee`) is held exclusively by the project owner and is not present in the repository, CI secrets, or test servers. No hashes or signatures were fabricated. Once supplied (`EVG_SIGNING_DIR`), running `EVG_ANDROID_RELEASE=1 ./android/build.sh` and `android/update-manifest.py --sync-beta` will populate `stable.json`, `experimental.json`, and `beta.json` for `android-v0.3.0`.

---

## 2. Other Triggered CI Workflows
- `EvgeniumTunnel prototype` (`48275449373`): **PASS** (`rust-tunnel`: `cargo fmt --check`, `cargo clippy -- -D warnings`, `cargo test --all-targets`, `amd64`/`arm64`/`riscv64` release builds; `transport`: `go vet`, `go test -race`, `FuzzFrames`, Linux builds)
- `Android lab build` (`48275449355`): **PASS**
- `Windows native widget prototype` (`48275449345`): **PASS**
- `Windows 11 support diagnostics` (`48275449249`): **PASS**

---

## 3. StarFive-Connect Live Dual-Path Coexistence Verification (`R3`, `F2`, `F4`, `F12`)
Executed `python3 tests/e2e/starfive_dual_path_harness.py --live --json` against live StarFive (`109.194.67.159:5555`) using isolated `ip netns` (`evg-e2e-<pid>`) and `AF_UNIX` host relay:
- **Host Integrity (Pre == Post):**
  - `evgenium-starfive-tunnel.service`: `active` -> `active`
  - `starfive-vpn-watchdog.timer`: `active` -> `active`
  - `vpn status --json`: `active: true`, `tunnel.path: "ru-udp"`, `tunnel.metrics.ok: true`, `policy.mode: "include"` (unchanged)
  - `sudo -n nft -s -t list table inet firewall | sha256sum`: `a61526ec9eb59e651e6e3d4680f8638734f6e0c82cd855cd74f6eb9c149b0a49` (harness stripped `firewall_sha256`: `672179c36b15c1e8676e1644394b76c43587b738df98d8c2dcc0944d4cfd7cc2`, identical before & after)
  - `leaked_test_netns`: `[]`
- **Dual-Path Probes (`simultaneous_coexistence: true`, `ok: true`):**
  - `legacy_hsvds` (`195.209.211.163:24579`): `ok: true` (`rtt_ms: 32.25`, `netns_only_lo: true`)
  - `new_rust_hsvds` (`195.209.211.163:24583`): `ok: true` (`rtt_ms: 2.9`, `netns_only_lo: true`)
  - `legacy_estonia` (`38.180.164.67:24571`): direct RU→EE probe failed (`ERR:timed out`, documented upstream blackhole on `38.180.164.67`); verified `evg-direct` netns loopback `127.0.0.1:24571` via `HSVDS -> evg-link` (`10.203.81.1`), `ok: true`, `rtt_ms: 2.89`, `via: "hsvds-evg-link"`, `direct_ru_ee_blackholed: true`
  - `new_rust_estonia` (`38.180.164.67:24582`): direct RU→EE probe failed (`ERR:timed out`); verified `evg-direct` netns loopback `127.0.0.1:24582` via `HSVDS -> evg-link` (`10.203.81.1`), `ok: true`, `rtt_ms: 0.14`, `via: "hsvds-evg-link"`, `direct_ru_ee_blackholed: true`
- **Full StarFive Speed & Connection Benchmarks (`docs/BENCHMARKS_BASELINE.md`):**
  - **Direct Baseline (`eth0` via `evn-policy`):** `91.09 Mbps` down (8 MiB CF) / `95.77 Mbps` up (8 MiB CF)
  - **`ru-wg` (`195.209.211.163:51820`):** `38.12 Mbps` down (8 MiB CF), `67.04 ms` ping (`1.1.1.1`, 0% loss)
  - **`ru-udp` (`195.209.211.163:24550`, `AF_UNIX` bridged):** `34.13 Mbps` down (8 MiB collector) / `26.37 Mbps` down (8 MiB CF), `64.39 ms` ping (`1.1.1.1`, 0% loss)
  - **`ru-tcp` (`195.209.211.163:24580`):** `26.05 Mbps` down (8 MiB CF), `73.50 ms` ping
  - **`ru-xhttp` (`195.209.211.163:24581`):** `23.33 Mbps` down (8 MiB CF), `67.64 ms` ping

---

## 4. Final E2E Tiers 0–4 & GitHub Release Parity Verification

- **Tier 0 Self-Check (`python3 tests/e2e/run_e2e.py --self-check -v`):** **`8/8 PASS`** (`fail=0`, `errors=0`, `skipped=0`)
- **Live E2E Tiers 1–4 (`EVG_E2E_LIVE_STARFIVE=1 EVG_E2E_LIVE_GITHUB=1 python3 tests/e2e/run_e2e.py --tier all --json`):** **`149/157 PASS`** (`unexpected_failures=0`, `skipped=0`):
  - **Tier 1 (Category-Partition Happy-Path):** `64/69` (`4` `[AWAITING M5/M6]` failures, `1` error — all `5` strictly owner-`release.p12`-gated Android `F11`/`F13` checks)
  - **Tier 2 (BVA & Negative):** `65/65` (**100% PASS**)
  - **Tier 3 (Cross-Feature Pairwise):** `14/15` (`1` `[AWAITING M5/M6]` failure — strictly owner-`release.p12`-gated Android `beta.json` `vc=22`)
  - **Tier 4 (Real-World Application Scenarios):** `6/8` (`2` `[AWAITING M5/M6]` failures — `test_scenario_04` and `test_scenario_08`, strictly owner-`release.p12`-gated Android `F11`/`F13` checks)
  - All `8` non-passing checks across Tiers 1–4 are strictly the owner-`release.p12`-gated Android `F11`/`F13` checks (`android-v0.3.0` unpublished, `releases/android/{stable,experimental}.json` `pending_signing_key: true`, `beta.json` at `vc=22`).
- **Live GitHub Release Parity (`python3 tests/e2e/github_release_e2e.py --live --json`):** Confirms `v0.7.0` and `windows-v0.3.0` non-draft/non-prerelease asset digest parity and HTTP `200` reachability, with strictly the `5` `release.p12`-gated Android checks failing.
- **Unit, Contract & Cargo Suites:**
  - `python3 -m unittest discover -s tests -v`: **`217/217 OK`** (including `5/5` consecutive passes on `tests.test_public_ports` after fixing TCP+UDP ephemeral port acquisition)
  - `python3 -m unittest discover -s windows -p "test_*.py" -v`: **`13/13 OK`** (`skipped=3` Windows-only handle/runner skips on Linux)
  - `python3 -m unittest android/tests/test_android_m5_contracts.py -v`: **`7/7 OK`**
  - `cargo test --manifest-path transport/evgenium-tunnel-rs/Cargo.toml`: **`8/8 passed`** (`6` unit + `2` integration)
