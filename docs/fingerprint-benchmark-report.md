# Moltskin Fingerprint Spoofing & Isolation Benchmark Report

> Reproducible **12-surface Anti-Detect Fingerprint Benchmark** launched through Moltskin's exact production pipeline (`chromium.prepare_launch`). Verifies cross-restart determinism, cross-profile divergence, Main-Window ↔ Web-Worker consistency, anti-anomaly preservation (solid Canvas / silent WebAudio), and process/storage isolation.

## Test Environment

- **Timestamp (UTC)**: `2026-12-07T14:16:39Z`
- **Moltskin Commit**: `49272e2`
- **Chromium Kernel**: `159.0.8154.59` (`31` native C++ capabilities)
- **Host**: `Darwin 27.2.0` (`arm64`), CPU `Apple M5 Max`, RAM `64.0 GB`
- **Profiles Tested**:
  - **Profile A** (`US-Win-RTX3060`): `Win32` · `Windows 10` · `RTX 3060` · `1920×1080` · `en-US` · `America/New_York` · `8 cores` (tested across Run 1 + Restart)
  - **Profile B** (`DE-Mac-M3Pro`): `MacIntel` · `macOS 14.6` · `Apple M3 Pro` · `1440×900` · `de-DE` · `Europe/Berlin` · `12 cores`
- **Reproduce**: `uv run python chromium/benchmark_fingerprint.py`

## Overall Fingerprint Integrity Score: **12/12 Passed (100.0%)**

| ID | Fingerprint & Anti-Detect Surface | Result | Verified Evidence (Profile A Run 1 / Restart vs. Profile B) |
| :--- | :--- | :---: | :--- |
| `FP01` | WebDriver & Automation Stealth (`0010`) | **PASS** | Window & Worker `webdriver=False`, 0 `cdc_` globals, no `HeadlessChrome` in UA |
| `FP02` | Canvas 2D Determinism & Isolation (`0003`) | **PASS** | A1 `fc9f0a89f7c41008` == A2 `fc9f0a89f7c41008` ≠ B `c3393ac81a7d23f7` |
| `FP03` | Canvas Solid-Fill Anti-Anomaly (`0003`) | **PASS** | Solid `#176251` preserved exact RGBA `[23, 98, 81, 255]` (edge-aware noise only) |
| `FP04` | ClientRects Fractional Noise (`0003`) | **PASS** | A1 `166.421814x25.000000` == A2 `166.421814x25.000000` ≠ B `179.421783x25.000000` |
| `FP05` | WebAudio Determinism & Isolation (`0004`) | **PASS** | A1 `0bd5397eeb501454` == A2 `0bd5397eeb501454` ≠ B `91715bfd62b752f5` |
| `FP06` | WebAudio Silence Preservation (`0004`) | **PASS** | Silent buffer max |amplitude| = `0` (zero false noise on silence) |
| `FP07` | WebGL Vendor & Renderer Spoofing (`0005`) | **PASS** | A: `Google Inc. (NVIDIA)` / RTX 3060 vs B: `Google Inc. (Apple)` / Apple M3 Pro |
| `FP08` | Platform & UA-CH Alignment (`0008`) | **PASS** | A: `Win32`/`Windows` vs B: `MacIntel`/`macOS` |
| `FP09` | Hardware Concurrency (Window ↔ Worker) (`0008`) | **PASS** | A: `8` (Worker `8`) vs B: `12` (Worker `12`) |
| `FP10` | Screen Metrics & DPR (`0008`) | **PASS** | A: `1920x1080` @1x vs B: `1440x900` @2x |
| `FP11` | Locale & Timezone (Window ↔ Worker) (`0009`) | **PASS** | A: `en-US` / `America/New_York` vs B: `de-DE` / `Europe/Berlin` (Worker aligned) |
| `FP12` | Cross-Profile Cookie & Storage Isolation | **PASS** | Profile A persisted across restart; Profile B saw 0 bytes of Profile A cookies/localStorage |
