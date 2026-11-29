# Moltskin

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-wordmark-dark.webp">
    <img src="docs/logo-wordmark-light.webp" width="360" alt="Moltskin">
  </picture>
</p>

[中文文档](README.zh-CN.md) · [Changelog](CHANGELOG.md) · [Chromium Kernel Docs](chromium/README.md) · [API Reference](docs/API.md)

Moltskin is an open-source, local-first multi-profile fingerprint browser built on our own patched **Moltskin Chromium** kernel (`158.0.8127.88`, C++ patches `0001`–`0033`). Every profile runs in an isolated OS process and `user_data_dir` with self-consistent hardware/software fingerprints, per-window authenticated HTTP/HTTPS/SOCKS5 proxy bridging, an AdsPower-class social media operations suite (encrypted credentials, RFC 6238 2FA TOTP & biometric autofill, multi-window arrangement & isolated-world Synchronizer, Paste-as-Human, shared bookmarks, and Cookie Robot warm-up), portable login state, `.crx`/`.zip` extension mounting, and stealth MCP / Python SDK automation.

> **macOS Apple Silicon Alpha:** Prebuilt packages are published on [GitHub Releases](https://github.com/yushui2022/Moltskin/releases). It is an active preview build under continuous iteration — see [Release notes](docs/release-notes-0.8.0-alpha.2.md) and [macOS Alpha Guide](docs/release-macos-alpha.md).

![Moltskin overview](docs/screenshots/overview.png)

| Proxy Pool & Smart `curl` Parser | Quick Proxy & Direct Host IP |
|---|---|
| ![Proxies](docs/screenshots/proxies.png) | ![Smart Proxy](docs/screenshots/smart-proxy.png) |

| Multi-Window Synchronizer | Built-In DeepSeek Side Agent |
|---|---|
| ![Synchronizer](docs/screenshots/synchronizer.png) | ![Side Agent](docs/screenshots/side-agent.png) |

---

## Key Capabilities

### 1. Self-Developed Moltskin Chromium Kernel (`0001`–`0032`)
- **One-Click Self-Consistent Profiles**: Generate realistic, internally coherent hardware/OS bundles (`macOS`, `Windows`, `Linux`) matching User-Agent, `Sec-CH-UA` high-entropy Client Hints (`Google Chrome` brand list), screen/workspace geometry & DPR, WebGL1/WebGL2 (`ANGLE D3D11` HLSL translated shaders on cross-OS Windows, Metal on macOS) & WebGPU `adapter.info`, CPU logical cores (`hardwareConcurrency`), RAM (`deviceMemory`), and per-profile storage quota.
- **Edge-Aware Canvas & Silence-Preserving Audio Noise**: Deterministic per-profile `±1` pixel perturbation on anti-aliased text/paths/gradients (preserving solid fills and known-pixel probes byte-for-byte) plus inaudible sample perturbation across `OfflineAudioContext`, `decodeAudioData`, and `AnalyserNode`.
- **Locale, Fonts, Speech & Media Privacy**: Per-window language (`Accept-Language` + Blink ICU locale + OS-appropriate `speechSynthesis` voices), cross-OS font allowlisting, Local Font Access blocking, camera/microphone blocking, virtual media device labels, and hardware reporting caps.
- **Geolocation & WebRTC Public IP Alignment (`0031`)**: Auto-spoof `navigator.geolocation` with deterministic micro-jitter around the proxy exit IP's coordinates (or custom lat/lon), disable non-proxied WebRTC UDP, and synthesize matching public ICE candidates (`--moltskin-webrtc-public-ip`) with zero host IP leak.
- **Automation & CDP Stealth (`0009`, `0030`)**: `navigator.webdriver` stays `false` across Window and Worker contexts, `AutomationControlled` runtime flags are stripped at the Blink root, and built-in page automation operates strictly through `Page.createIsolatedWorld` + trusted `Input` events (`Runtime.enable` is hard-blocked).

### 2. Dual-App Desktop Experience (`Moltskin` vs `Moltskin Browser`)
- **Separate Desktop Identities on macOS (`0032`)**:
  - **`Moltskin.app` (Control Panel)**: Dedicated emerald console app icon and `Moltskin` menu bar / Dock identity for managing profiles, proxies, groups, extensions, and schedules.
  - **`Moltskin Browser.app` (Isolated Profile Windows)**: Distinct cobalt orbital-globe browser icon, `Moltskin Browser` menu bar identity, native macOS Dock window-number badges (`1`, `2`, …), and an orbital globe toolbar button.
- **Dedicated Browser Environment Start Page (`workbench.html`)**: Each launched browser window opens its own isolated start page (or custom startup URLs / restored session tabs) featuring live exit IP & geolocation telemetry, an omnibox URL/search bar, and one-click fingerprint verification shortcuts (`BrowserScan`, `PixelScan`, `CreepJS`, `IPinfo`).

### 3. Smart Proxy Parser & Direct Host IP Detection
- **Paste Purchased Proxies Directly**: Paste raw vendor snippets straight from **Decodo / Smartproxy**, Oxylabs, Bright Data, IPRoyal, PIA/922, etc. — including multi-line `region label + curl -U "user:pass" -x "host:port" "https://..."` commands, `socks5h://user:pass@host:port`, `protocol://host:port:user:pass`, `host:port:user:pass`, or key-value blocks.
- **Multi-Channel Probing & Inline Quick Edit**: Switch between `IPinfo`, `Decodo (IPinfo)`, `IP-API`, and `ipify + offline MMDB` lookup channels; test proxies before saving; and click the inline `✎` button in any window row to switch or paste proxies on the fly.
- **Follow Host IP (`直连模式`)**: Profiles without a proxy automatically display the `直` direct-mode badge alongside the host machine's detected public exit IP and country (`154.64.x.x / US`, `223.166.x.x / CN`).
- **Credential-Safe Local `ProxyBridge`**: Upstream proxy passwords are encrypted at rest (`Fernet`) and terminated by an async `127.0.0.1` loopback bridge — credentials never appear in Chromium CLI flags or process listings.

### 4. Social Media Multi-Account Operations Suite (AdsPower Parity)
- **Encrypted Credentials, Built-In 2FA (TOTP) & Biometric 1-Click Autofill**: Presets for X (Twitter), TikTok, Instagram, Facebook, Reddit, YouTube, Discord, LinkedIn, Telegram, Pinterest, and Amazon; `Fernet`-encrypted passwords and Base32 / `otpauth://totp/...` secrets; live 30-second 6-digit TOTP codes in both the panel and `workbench.html`; and isolated-world login/password/OTP field detection with humanized typing.
- **Paste as Human Typing**: Type long captions or replies character-by-character with biometric digraph keystroke cadence (ASCII + CJK) and **zero DOM `paste` events**.
- **Multi-Window Tile/Cascade Arrangement & Isolated-World Synchronizer**: Tile or cascade open windows (`grid`, `horizontal`, `cascade`) via CDP `Browser.setWindowBounds`, replicate Master window URL/click/scroll/input events to Followers in real time inside `Page.createIsolatedWorld`, or broadcast per-window distinct copy (`paste_unique`) to avoid duplicate-content throttling.
- **Shared Bookmark Bar & Cookie Robot Warm-Up**: Non-destructively merge global or group bookmarks (`bookmarks.html` or `Title | URL`) into each Chromium profile's `Default/Bookmarks` on launch while preserving user-starred bookmarks, and run automated humanized warm-up browsing (`social_global`, `ecommerce_us`, `tech_creator`, or custom URLs).

### 5. Built-In Multi-Window DeepSeek Side Agent, Per-Window Memory & MCP
- **Resizable & Wide-Screen Right-Hand Side Agent (`⌘J` / `Ctrl+J`)**: Configure your official **DeepSeek API Key** (`deepseek-chat` V3 or `deepseek-reasoner` R1 with live reasoning trace, encrypted at rest via `Fernet`) directly in Settings; drag the left edge to resize or toggle `⤢` wide-screen mode.
- **Multi-Window Concurrent Orchestration & `田` Split Live Monitor**: Dispatch `batch_launch_profiles` (auto-tiled grid launch), `batch_dispatch_windows` (concurrent per-window URL navigation, credential autofill, and individualized humanized copy typing), and `compare_windows_snapshots`, while watching live viewports across per-window tabs or a 2-column **`田` Multi-Window Live Wall**.
- **Isolated Per-Window Memory & Context Compaction**: Every browser profile maintains its own SQLite-persisted `persona`, structured `facts`, and recent action trail (`🧠` Memory Drawer + `save_window_memory` tool), scoped via `@Pin` composer chips (`[Window #seq]` prompt isolation) with automatic compaction of older `snapshot_page` DOM element trees and persistent multi-thread history (`🕒`).
- **5 Interactive Cards & 3 Confirmation Modes**: Includes the **Multi-Account Picker Card** (`ask_account_choice`), **Single/Multi-Window Confirmation Card with inline editable draft textareas**, **Final Publish Review Card**, **Window Memory Saved Card**, and **Multi-Window Batch Report Card**, paired with `confirm_account` (default), `confirm_publish`, and `auto` execution modes.
- **Chromium Extensions, Portable Backups & 57-Tool MCP Server**: Upload `.crx` / `.zip` extensions, export cross-machine login-state archives, or connect external agents (**Claude Code, OpenAI Codex, Claude Desktop, Cursor**) via `mcp_server.py` + `humanize.py`.

---

## Architecture

```text
┌──────────────────────────────────────────────────────────────────┐
│  Moltskin Control Panel (Moltskin.app / Web UI — Vanilla HTML/JS)│
└───────────────────────────────┬──────────────────────────────────┘
                                │ HTTP + Bearer Token (127.0.0.1)
┌───────────────────────────────▼──────────────────────────────────┐
│  FastAPI Local Service (moltskin/services/core)                  │
│  profiles · smart proxy parser · async ProxyBridge · cookies     │
│  extensions · state sync · backups · scheduler · stealth CDP/MCP │
│  SQLite (WAL) + Fernet Secret Store + Offline MaxMind MMDB       │
└───────────────────────────────┬──────────────────────────────────┘
                                │ 1 isolated process + user_data_dir per window
┌───────────────────────────────▼──────────────────────────────────┐
│  Moltskin Chromium 158.0.8127.88 (Moltskin Browser.app / chrome) │
│  C++ Patches 0001..0033 (Blink / WebGL / Audio / Geo / WebRTC)   │
└──────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Option 1: macOS Apple Silicon Release Bundle
1. Download and unzip `Moltskin-<version>-macOS-arm64.zip` from [GitHub Releases](https://github.com/yushui2022/Moltskin/releases) (or build locally via `./release/macos/build_alpha.sh`).
2. Double-click **`Setup.command`** once to create the local Python `.venv`.
3. Double-click **`Start Moltskin.command`** to launch the `Moltskin` desktop control panel (or run **`Install Moltskin.command`** to add `Moltskin.app` to `~/Applications`).

### Option 2: Run from Source (macOS / Linux)
Requirements: Python 3.10+, [uv](https://github.com/astral-sh/uv) (or `venv`), and a built **Moltskin Chromium** binary (see [chromium/README.md](chromium/README.md) for building on macOS `arm64` and Ubuntu `x86_64`, plus [Linux remote noVNC viewer](chromium/remote/README.md)).

```bash
git clone https://github.com/yushui2022/Moltskin.git
cd Moltskin

uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt

# Point to your compiled Moltskin Chromium bundle or binary:
export MOLTSKIN_CHROMIUM_BINARY="$HOME/chromium-baseline/src/out/MoltskinHardwarePrivacy/Chromium.app"

# Open the native desktop panel + background service:
.venv/bin/python chromium/open_panel.py

# Or start the headless/web HTTP service directly on http://127.0.0.1:8765:
.venv/bin/python run.py
```

---

## API Overview

Base URL: `http://127.0.0.1:8765/api/v1`  
Bearer token is generated on first run at `data/api.token`.

```bash
TOKEN=$(cat data/api.token)
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8765/api/v1/profiles
```

| Method | Endpoint | Description |
|---|---|---|
| `GET / POST` | `/profiles` | List or create browser profiles |
| `POST` | `/chromium/fingerprint-preset` | Generate a self-consistent Chromium hardware/OS preset |
| `POST` | `/profiles/{id}/launch` · `/stop` | Start or stop an isolated browser window |
| `PUT` | `/profiles/{id}/proxy` | Bind direct mode, pool proxy, or inline custom/pasted proxy |
| `POST` | `/proxies/parse` · `/proxies/test` | Parse raw `curl` / vendor proxy text and test exit IP/geo |
| `GET` | `/network/direct-ip` | Detect host direct public exit IP and country |
| `GET / POST` | `/proxies` · `/proxies/bulk` | Manage proxy pool and bulk import up to 500 endpoints |
| `POST` | `/profiles/{id}/verify` · `/self-test` | Runtime fingerprint verification & headless CreepJS report |
| `GET / PUT / DELETE` | `/profiles/{id}/cookies` | Import/export/clear cookies (JSON, Netscape, Hubstudio) |
| `POST` | `/profiles/{id}/pages/*` | Stealth isolated-world page navigation, snapshot, input & eval |
| `GET / POST` | `/export/profiles` · `/import/profiles` | Portable profile JSON export & import (`v17`) |
| `GET / POST` | `/backup` · `/backup/restore` | Full SQLite, extensions & portable login-state archive |

Interactive OpenAPI docs: `http://127.0.0.1:8765/docs` · Full reference: [docs/API.md](docs/API.md)

---

## AI Agent & Stealth Browser MCP (Claude Code / Codex / Cursor)

Moltskin ships a built-in **Model Context Protocol (MCP) Server** ([`moltskin/services/core/mcp_server.py`](moltskin/services/core/mcp_server.py)) and **Behavioral Biometrics Engine** ([`moltskin/services/core/humanize.py`](moltskin/services/core/humanize.py)) so AI coding and automation agents can orchestrate isolated anti-detect browser environments alongside human-like stealth page interactions:

- **Zero-`Runtime.enable` Stealth (`0009` + `0030`)**: `CDPBrowserSession` strictly blocks `Runtime.enable`, `Debugger.enable`, and `Console.enable`. DOM snapshots (`snapshot_page`) and async waits (`wait_for_page`) execute inside `Page.createIsolatedWorld` (redacting `<input type="password">` values as `***`).
- **Behavioral Biometrics (`humanize=True` by default)**: Per-tab stateful cursor memory, Fitts's Law + asymmetric minimum-jerk velocity profiles, cubic Bézier forearm/wrist arcs with damped 8–12 Hz physiological tremor and overshoot homing, truncated 2D Gaussian hitbox sampling (left-biased on wide text inputs + `elementFromPoint` occlusion checks), inertial multi-frame wheel momentum, and digraph keystroke dynamics (dwell/flight timing + hardware-trusted `selectAll` clearing with `InputEvent.isTrusted === true`).
- **Native Multimodal Vision**: `screenshot_page` returns a native MCP `ImageContent` block rather than raw base64 JSON text, allowing vision models to inspect pages directly without blowing up text context tokens.
- **Smart Vendor Proxy Binding & Zero-Config Discovery**: Pass raw `curl -U ... -x ...` vendor snippets straight to `create_profile` or `assign_profile_proxy`; on both source checkouts (`./data`) and macOS desktop installs (`~/Library/Application Support/Moltskin`), the MCP server auto-discovers the active port and `api.token`.

### 1. Client Setup (start `Moltskin.app` or `run.py` first)

#### Claude Code
```bash
claude mcp add moltskin -- /path/to/Moltskin/.venv/bin/python /path/to/Moltskin/moltskin/services/core/mcp_server.py
```

#### OpenAI Codex CLI (`~/.codex/config.toml`)
```toml
[mcp_servers.moltskin]
command = "/path/to/Moltskin/.venv/bin/python"
args = ["/path/to/Moltskin/moltskin/services/core/mcp_server.py"]
```

#### Claude Desktop / Cursor (`mcp.json`)
```json
{
  "mcpServers": {
    "moltskin": {
      "command": "/path/to/Moltskin/.venv/bin/python",
      "args": ["/path/to/Moltskin/moltskin/services/core/mcp_server.py"]
    }
  }
}
```

### 2. All 57 Built-In MCP Tools

| Category | Tools |
|---|---|
| **Profiles & Fingerprints (13)** | `list_profiles`, `get_profile`, `create_profile`, `update_profile`, `trash_profile`, `batch_profiles`, `launch_profile`, `stop_profile`, `profile_status`, `verify_profile`, `run_self_test`, `reset_fingerprint`, `engine_info` |
| **Smart Proxy & Network (8)** | `parse_proxy_text`, `test_proxy`, `get_direct_ip`, `assign_profile_proxy`, `align_profile_proxy`, `list_proxies`, `create_proxy`, `check_proxy` |
| **Stealth & Humanized Page Control (16)** | `list_pages`, `new_page`, `close_page`, `navigate_page`, `navigate_history`, `wait_for_page`, `snapshot_page`, `move_mouse`, `click_page`, `hover_page`, `drag_page`, `scroll_page`, `fill_page`, `press_key`, `evaluate_page`, `screenshot_page` |
| **Social Media, Synchronizer & Warm-Up (7)** | `get_profile_totp`, `autofill_profile_login`, `paste_as_human`, `arrange_windows`, `broadcast_windows`, `warmup_profile`, `manage_bookmarks` |
| **Cookies, Extensions & Schedules (13)** | `get_cookies`, `set_cookies`, `copy_cookies`, `sync_profile_state`, `list_extensions`, `set_profile_extensions`, `list_schedules`, `create_schedule`, `run_schedule`, `list_groups`, `create_group`, `list_tags`, `stats` |

### 3. Python SDK

```python
from moltskin.client import MoltskinClient

with MoltskinClient() as client:
    profile = client.create_profile(
        "us-store-01",
        os_family="windows",
        proxy_text='curl -U "user:pass" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"',
    )
    client.launch(profile["id"])
    client.navigate_page(profile["id"], "https://example.com")
    client.wait_for_page(profile["id"], text="Example Domain")
    print(client.snapshot_page(profile["id"])["text"])
    client.stop(profile["id"])
```

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `MOLTSKIN_DATA_DIR` | `./data` | SQLite database, profiles, extensions, logs & token root |
| `MOLTSKIN_CHROMIUM_BINARY` | auto-detected | Path to `Moltskin Browser.app` / `Chromium.app` (macOS) or `chrome` (Linux) |
| `MOLTSKIN_CHROMIUM_BUILDS_DIR` | unset | Optional directory of versioned Moltskin Chromium builds |
| `MOLTSKIN_GEOIP_DIR` | auto-detected | Optional directory containing offline MaxMind `.mmdb` databases |
| `MOLTSKIN_HOST` | `127.0.0.1` | HTTP bind address |
| `MOLTSKIN_PORT` | `8765` | HTTP service port |
| `MOLTSKIN_HEADLESS` | unset | Force headless browser launches when set to `1` |
| `MOLTSKIN_OPEN_MANAGER` | `1` | Allow opening session workbench / manager startup pages |

---

## Testing

```bash
pip install -r requirements-dev.txt

# Fast API & unit tests (no native browser required):
pytest -q tests/test_smoke.py tests/test_smart_proxy_module.py

# Full native Chromium + UI + stealth CDP regression suite:
MOLTSKIN_TEST_NATIVE_BROWSERS=1 \
MOLTSKIN_CHROMIUM_BINARY="$HOME/chromium-baseline/src/out/MoltskinHardwarePrivacy/Chromium.app/Contents/MacOS/Chromium" \
pytest -q tests
```

---

## Disclaimer & License

Moltskin is a browser environment management tool intended for legitimate testing, privacy protection, authorized data collection, and compliant multi-account operations. It does not provide capabilities for bulk account registration, identity fraud, captcha farming, or bypassing platform KYC.

Licensed under the **Apache License 2.0** — see [LICENSE](LICENSE) and [NOTICE](NOTICE).
