# EvgeniumVPN Release Verification Report (`M6` & `M10`)

**Date:** 2026-12-09 UTC  
**Repository:** `https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux`  
**Final Verified Commits:** `072926d6fe4c12f66d9daa23fd6948bdfc38e489` (M7–M10 release), `a7d5819` & `fbdfca2` (`publish-windows.sh` manifest commits), `7b3e4d6de2a83026e1455e59229e9f8277cfbc33` (legacy `0.6.1` panic-mode migration fix + `0.7.1` rebuild)  
**Product Name:** `EvgeniumVPN` (preserving repository slug, system paths, Android `applicationId`, and self-updater URLs for seamless upgrades from `0.6.6`, `0.7.0`, `0.2.11`, `0.3.0`, and `0.2.11-beta`).  
**Status:** **ALL 3 PLATFORMS PUBLISHED & M6 PHASE 2 TIER 5 PASS (`157/157`, `0` awaiting)**

---

## 1. Final Published GitHub Releases (`M10` / `M6 Phase 2`)

All three platform releases are published as non-draft, non-prerelease GitHub releases (`isDraft: false`, `isPrerelease: false`):

### 1.1 Linux Stable Release (`v0.7.1`)
- **Workflow Run:** `Test Evgenium VPN` (`48394838691` on `7b3e4d6de2a83026e1455e59229e9f8277cfbc33` — `test` 2m44s + `publish-linux` 15s **PASS**)
- **Release Tag:** `v0.7.1` (`name: "Linux 0.7.1 — EvgeniumVPN"`, `isDraft: false`, `isPrerelease: false`, `targetCommitish: 7b3e4d6de2a83026e1455e59229e9f8277cfbc33`)
- **Assets (`gh release view v0.7.1`):**
  - `vpn-manager-0.7.1.tar.gz` — `size: 139446`, `digest: sha256:20d465b74a280495aeabccba3beaff12a9b0f11446a16bc1673ab6abb51e4984`
  - `vpn-manager-0.7.1.tar.gz.sha256` — `size: 91`, `digest: sha256:412d57a5085961cbdc4731453a23bb66168b0db5afd0e04c260dd3015896a53a`
- **Manifest Parity (`update/stable.json`, `update/experimental.json`, `update/testing.json`):**
  - `version: "0.7.1"`, `sha256: "20d465b74a280495aeabccba3beaff12a9b0f11446a16bc1673ab6abb51e4984"`
  - `url: "https://raw.githubusercontent.com/velikiievgeniusultimate/Evgenium_Network_Linux/main/dist/vpn-manager-0.7.1.tar.gz"`

### 1.2 Windows Stable Release (`windows-v0.3.1`)
- **Workflow Run:** `Windows client` (`48391822436` on `072926d6fe4c12f66d9daa23fd6948bdfc38e489` — `build` 10m58s including `Optional real Windows full-tunnel E2E` + `publish` 16s **PASS**)
- **Additional Windows CI:** `Windows native widget prototype` (`48391822772` **PASS**)
- **Release Tag:** `windows-v0.3.1` (`name: "EvgeniumVPN Windows 0.3.1"`, `isDraft: false`, `isPrerelease: false`, `targetCommitish: 072926d6fe4c12f66d9daa23fd6948bdfc38e489`)
- **Assets (`gh release view windows-v0.3.1`):**
  - `Evgenium-Windows-0.3.1-x64-Setup.exe` — `size: 24625864`, `digest: sha256:995ddc7fa331ba68575f7590430a7c636ce76406943889b107bd3a71ca05acc3`
  - `SHA256SUMS` — `size: 103`, `digest: sha256:f1493b711ec4886f5ab237a3cefaf4153ada561bb9211a3df23b07d9ba6b3248`
- **Manifest Parity (`releases/windows/stable.json` & `releases/windows/experimental.json`):**
  - Automated publisher commits: `a7d5819` (`stable.json`) and `fbdfca2` (`experimental.json`)
  - `schema: 2`, `version: "0.3.1"`, `prerelease` omitted on `stable.json` (`false` on `experimental.json`) for backward compatibility with legacy Windows `0.2.11` `Validate-Manifest`
  - `installer_sha256: "995ddc7fa331ba68575f7590430a7c636ce76406943889b107bd3a71ca05acc3"`, `installer_size: 24625864`

### 1.3 Android Signed Stable Release (`android-v0.3.0`, `versionCode 23`)
- **Android CI:** `Android lab build` (`48391822535` **PASS**)
- **Release Signing Verification (`apksigner verify --print-certs` & `zipalign -c -P 16 4`):**
  - Signer SHA-256: `2cc051f3ec0950ac29a3e86772449e9d8492fed078e323768d25facb397f9aee` (exact match to `android/release-certificate.der` / `UpdatePolicy.SIGNER`); `zipalign -c -P 16 4` **PASS**.
- **Release Tag:** `android-v0.3.0` (`name: "EvgeniumVPN Android 0.3.0"`, `isDraft: false`, `isPrerelease: false`, `versionCode: 23`, `min_sdk: 26`)
- **Assets (`gh release view android-v0.3.0`):**
  - `Evgenium-Android-0.3.0.apk` — `size: 33231623`, `digest: sha256:bb38208008f993fc8926a68e834de840efeb070ddc43276bc9871bb744b4dcf9`
  - `Evgenium-Android-0.3.0-sources.tar.gz` — `size: 63334262`, `digest: sha256:067b75e7b2100e19744baca2e48d169c88d7dbb32702720a6179578b27fe18de`
  - `SBOM.json` — `size: 50837`, `digest: sha256:2212f75300d4b2cc7b0f2a9591669d69d73824b3e9bc3f90897ac735bf556b9e`
  - `SHA256SUMS` — `size: 357`, `digest: sha256:e8e89f2ee199f09eb07ddd0aea51167ef6821e1ed94f16a5c07b49c344d94593`
  - `SOURCE-README.txt` — `size: 882`, `digest: sha256:b5de90589dcf6a6f17571495350c34c7d03a9e30f33c86fe2de828f20924743a`
- **Manifest Parity (`releases/android/{stable,experimental,beta}.json`):**
  - `python3 android/update-manifest.py --check`: `Validated Android manifests: beta.json, stable.json, experimental.json`

---

## 2. `M6 Phase 2 Tier 5` E2E & Live Auto-Update Discovery Evidence

- **Tier 0 Self-Check (`python3 tests/e2e/run_e2e.py --self-check -v`):** **`8/8 PASS`** (`3.338s`; `0` fail, `0` awaiting, `0` unexpected, `0` errors)
- **Live E2E Tiers 1–4 (`EVG_E2E_LIVE_STARFIVE=1 EVG_E2E_LIVE_GITHUB=1 python3 tests/e2e/run_e2e.py --tier all -v`):** **`157/157 PASS`** (`136.369s`; `T1=69, T2=65, T3=15, T4=8`, `0` awaiting, `0` unexpected, `0` errors, `0` skipped)
- **Live StarFive Dual-Path Coexistence (`python3 tests/e2e/starfive_dual_path_harness.py --live --json`):** **`PASS`** (`ok: true`, `simultaneous_coexistence: true`, `errors: []`, `isolated_netns: evg-e2e-156294`, `leaked_test_netns: []`, before/after `firewall_sha256` identical `672179c36b15c1e8676e1644394b76c43587b738df98d8c2dcc0944d4cfd7cc2`; paths: `legacy_hsvds :24579` `31.75ms`, `legacy_estonia :24571` `3.14ms`, `new_rust_hsvds :24583` `3.21ms`, `new_rust_estonia :24582` `0.12ms`)
- **Live GitHub 3-Platform Release E2E (`python3 tests/e2e/github_release_e2e.py --live --json`):** **`PASS`** (`ok: true`, `errors: []`; live non-draft/non-prerelease tags `v0.7.1`, `windows-v0.3.1`, `android-v0.3.0` verified with matching SHA-256 digests and sizes)
- **Live Raw GitHub Previous-Version Auto-Update Discovery Proofs (`HTTP 200` on asset URLs):**
  - **Linux (`0.6.6 -> 0.7.1` & `0.7.0 -> 0.7.1`):** `update/stable.json` reports `version=0.7.1`, `sha256=20d465b74a280495aeabccba3beaff12a9b0f11446a16bc1673ab6abb51e4984`, `HTTP 200`.
  - **Windows (`0.2.11 -> 0.3.1` & `0.3.0 -> 0.3.1`):** `releases/windows/stable.json` passes `validate_windows_0211_manifest` and `validate_windows_channel_manifest`, reports `version=0.3.1`, `sha256=995ddc7fa331ba68575f7590430a7c636ce76406943889b107bd3a71ca05acc3`, `HTTP 200`.
  - **Android (`0.2.11-beta -> 0.3.0`):** `validate_android_0211_manifest(beta.json, installed_vc=22) == 23`; `releases/android/stable.json` reports `version=0.3.0`, `version_code=23`, `sha256=bb38208008f993fc8926a68e834de840efeb070ddc43276bc9871bb744b4dcf9`, `HTTP 200`.

### 2.1 `R3` Compliance Summary
- `ownpc` was **never** contacted, queried, or invoked (decommissioned per `R3`).
- `HSVDS`, `Estonia`, and `StarFive-Connect` remained fully operational with zero client disconnects, `0` leaked test namespaces (`leaked_test_netns: []`), and identical before/after `firewall_sha256` (`672179c36b15c1e8676e1644394b76c43587b738df98d8c2dcc0944d4cfd7cc2`).

---

## 3. Historical Baseline (`M6 Phase 1` — `v0.7.0` / `windows-v0.3.0`)

- **Verified Commit Baseline:** `72e335f85deca428fdd33fdd8aa4a90b5a438570` (`Test Evgenium VPN` CI run `48280827666`)
- **Linux `v0.7.0` (`e21255dc865554812a1ae34357430b2572bcdb54`):** `Test Evgenium VPN` (`48276559197` / `48277964104` **PASS**), `vpn-manager-0.7.0.tar.gz` (`130569` B, `sha256:8c6302b30b7f54141d83bf7fe824c168452e53fada620dfd71de01da92af9e16`).
- **Windows `windows-v0.3.0` (`e049c6940cc8a3642b4da5e42fc4de02b02ee349`):** `Windows client` (`48277963678` **PASS**), `Evgenium-Windows-0.3.0-x64-Setup.exe` (`24622043` B, `sha256:b693cf83af822afeae4ca76838648ab78d9978dc3ae3107aed5180ff5920de71`), automated manifest commits `6c60253` & `f80eb4b`.
- **StarFive-Connect Speed Benchmarks (`docs/BENCHMARKS_BASELINE.md`):** Direct `91.09 / 95.77 Mbps`, `ru-wg` `38.12 Mbps`, `ru-udp` `34.13 / 26.37 Mbps`, `ru-tcp` `26.05 Mbps`, `ru-xhttp` `23.33 Mbps`.
- **Pre-signing Phase 1 E2E:** `149/157` (`8` `[AWAITING M5/M6]` owner-`release.p12`-gated Android checks, subsequently resolved to `157/157 PASS` in `M6 Phase 2 Tier 5`).
