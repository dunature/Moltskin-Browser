<div align="center">

<picture>
  <img src="docs/logo-wordmark.svg" width="290" alt="Moltskin">
</picture>

### Native Anti-Detect Fingerprint Browser · Multi-Window AI Studio

**Built from source on a custom-patched Chromium `158.0.8127.88` C++ kernel (`0001`–`0041`) — native macOS & Windows desktop builds, local-first, zero telemetry, orchestrated in parallel by AI.**

<p>
  <a href="https://github.com/yushui2022/Moltskin/releases"><img src="https://img.shields.io/badge/release-v0.9.0--beta.2-0d9488?style=flat-square" alt="Release v0.9.0-beta.2"></a>
  <a href="chromium/README.md"><img src="https://img.shields.io/badge/Chromium_Kernel-158.0.8127.88-2563eb?style=flat-square" alt="Chromium 158.0.8127.88"></a>
  <a href="chromium/fingerprint-coverage.md"><img src="https://img.shields.io/badge/C%2B%2B_Patches-41_Root_Patches-4f46e5?style=flat-square" alt="41 C++ Patches"></a>
  <a href="docs/API.md"><img src="https://img.shields.io/badge/MCP_%26_SDK-57_Stealth_Tools-18181b?style=flat-square" alt="57 MCP Tools"></a>
  <img src="https://img.shields.io/badge/Platform-macOS_arm64_%7C_Windows_x64_%7C_Linux_x86__64-475569?style=flat-square" alt="Platform">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-16a34a?style=flat-square" alt="License"></a>
</p>

<p>
  <strong>English</strong> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="#live-multi-window-orchestration">Live Demo</a> ·
  <a href="#1-chromium-c-kernel-architecture-00010041">41 C++ Patches</a> ·
  <a href="#ai-agent--57-tool-stealth-mcp">MCP &amp; Python SDK</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="docs/API.md">API Docs</a>
</p>

</div>

---

<p align="center">
  <img src="docs/screenshots/product-showcase.png" width="100%" alt="Moltskin v0.9 Product Showcase — Native Anti-Detect Browser & Multi-Window AI Studio">
</p>

> **Desktop Downloads (Zero External Dependencies):**
> - **macOS Apple Silicon (Apple-Notarized `.dmg`):** Download [`Moltskin-0.9.0-beta.2-macOS-arm64.dmg`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2/Moltskin-0.9.0-beta.2-macOS-arm64.dmg), drag **`Moltskin`** into **`Applications`**, and double-click to launch (with built-in lossless updater) · [Release Notes](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2)
> - **Windows 10 / 11 x64 (Portable Bundle `.zip`):** Download [`Moltskin-0.9.0-beta.2-Windows-x64.zip`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2-windows.1/Moltskin-0.9.0-beta.2-Windows-x64.zip), extract, and double-click **`Moltskin.exe`** (bundled custom Chromium 158 + portable Python, zero registry writes) · [Release Notes](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2-windows.1)

---

## Live Multi-Window Orchestration

Below is an unedited real-time desktop capture: **DeepSeek V4.1 Flash** concurrently orchestrates **5 isolated overseas fingerprint browsers** across static US (`48.45.79.140`, `America/New_York`) and Singapore (`144.225.200.9`, `Asia/Singapore`) ISP proxies — streaming 4 live 60fps viewports inside the studio wall while driving independent biometric cursors across CreepJS (`0% headless` / `0% stealth` static probe groups, Window-to-Worker parity, and proxy-aligned WebRTC IPv4 ICE candidates).

<p align="center">
  <img src="docs/screenshots/live-multi-window-demo.gif" width="100%" alt="Live 5-Window Concurrent AI Orchestration & CreepJS Verification">
</p>

---

## Why Moltskin?

| Capability | Stock Playwright / Chrome MCP | Closed-Source Anti-Detect SaaS | **Moltskin (`v0.9`)** |
| :--- | :--- | :--- | :--- |
| **Browser Engine** | Unpatched stock Chromium | Opaque proprietary binary | **Open-source `158.0.8127.88` + 41 auditable C++ patches** |
| **Data & Credentials** | Plaintext scripts / env vars | Cloud-synced profile vaults | **100% Local-First SQLite (WAL) + `Fernet` encryption** |
| **CDP & Anti-Bot Stealth** | Enables `Runtime.enable` & `webdriver` | External Selenium/Puppeteer hooks | **Zero-`Runtime.enable` isolated-world CDP + Blink root stealth** |
| **Input Biometrics** | `0ms` instant teleport & clipboard paste | Basic macro replay | **Fitts's Law minimum-jerk arcs, Gaussian hitboxes & digraph typing** |
| **Multi-Window Viewport** | Separate OS windows stealing focus | External OS windows only | **Embedded 60fps binary WebSocket 2×2 live wall (zero focus steal)** |
| **AI Agent & Memory** | Single-context stateless prompts | None / external add-on | **Built-in parallel wave orchestrator + isolated per-window Persona memory** |

---

## Product Visual Tour

| Self-Consistent Fingerprint & Social Vault | Multi-Window Isolated-World Synchronizer |
| :---: | :---: |
| <img src="docs/screenshots/create-profile.png" alt="Create Profile & Fingerprint Preset"> | <img src="docs/screenshots/synchronizer.png" alt="Multi-Window Synchronizer"> |
| One-click coherent `macOS` / `Windows` / `Linux` hardware presets, multi-platform brand badges, and encrypted 2FA TOTP vault. | Real-time Master-to-Follower click/scroll/input mirroring in isolated worlds plus per-window unique copy broadcasting. |

| Proxy Inventory & Multi-Channel Health Probing | Smart Vendor `curl` Parser & Inline Assignment |
| :---: | :---: |
| <img src="docs/screenshots/proxies.png" alt="Proxy Pool Inventory"> | <img src="docs/screenshots/smart-proxy.png" alt="Smart Proxy Parser"> |
| Encrypted HTTP / HTTPS / SOCKS5 pool with `IPinfo`, `Decodo`, `IP-API`, and offline MaxMind `.mmdb` GeoIP probing. | Paste raw vendor `curl -U ... -x ...` snippets directly; auto-aligns timezone, locale, geolocation, and WebRTC public IP. |

---

## Core Architecture

```mermaid
flowchart TB
    subgraph UI["Desktop Studio Plane · Moltskin.app / Moltskin.exe"]
        direction LR
        Panel["Environment & Proxy Ledger<br/>Social Vault · 2FA · Synchronizer"]
        Viewport["60fps Binary WebSocket Live Wall<br/>1-Click Takeover · Dual AI Cursors"]
        SideAgent["DeepSeek V4.1 / R1 Side Agent<br/>Approval / Auto / Solo · @Window Pin"]
    end

    subgraph Core["Local Security & Orchestration Daemon · FastAPI (127.0.0.1)"]
        direction LR
        Orchestrator["Parallel Wave Executor<br/>Per-Window Persona Memory"]
        StealthCDP["Zero-Runtime.enable CDP<br/>Isolated World + Biometrics Engine"]
        ProxyBridge["Async Loopback ProxyBridge<br/>Zero CLI Credential Exposure"]
        Vault["SQLite WAL + Fernet Vault<br/>Offline MaxMind GeoIP"]
    end

    subgraph Kernel["Isolated Browser Processes · Moltskin Chromium (158.0.8127.88)"]
        direction LR
        W1["Window #1 · TikTok US<br/>Apple M3 · US ISP · WebRTC Aligned"]
        W2["Window #2 · X Dev<br/>Apple M1 Pro · US ISP · Unique Canvas"]
        W3["Window #3 · Instagram<br/>Windows 11 · US ISP · Unique Audio"]
        W4["Window #4 · YouTube SG<br/>Mac Studio · SG ISP · Asia/Singapore"]
    end

    UI <-->|"Bearer Token + Binary WS (127.0.0.1)"| Core
    StealthCDP <-->|"DevToolsActivePort + Trusted Input"| Kernel
    ProxyBridge <-->|"Encrypted Upstream HTTP / SOCKS5"| Kernel
```

---

## Five Engineering Pillars

### 1. Chromium C++ Kernel Architecture (`0001`–`0041`)

Every profile runs in its own OS process and `user_data_dir` backed by **41 surgical C++ patches** compiled directly into Chromium `158.0.8127.88`:

| Patch Domain | Patch IDs | Root-Level Mechanism |
| :--- | :--- | :--- |
| **Platform, UA-CH & Mobile Emulation** | `0006` `0011` `0027` `0033` `0038` `0039` | Spec-verified desktop presets, full `Sec-CH-UA` high-entropy metadata without `kUACHOverrideBlank`, headless stealth, plus Android / iOS touch, viewport, plugins & speech voice emulation. |
| **Edge-Aware Canvas & WebGL/WebGPU** | `0007` `0012` `0013` `0020` `0022` `0024` `0029` | Deterministic `±1` pixel noise strictly on anti-aliased edges/glyphs (preserving solid fills byte-for-byte); WebGPU `adapter.info` alignment & dynamic symbol-preserving D3D11 HLSL `WEBGL_debug_shaders` simulation. |
| **Silence-Preserving Audio & Hardware** | `0008` `0014` `0015` `0025` `0028` | Sub-audible deterministic perturbation across `OfflineAudioContext`, `decodeAudioData`, and `AnalyserNode` while keeping silent frames exact zero; coherent `hardwareConcurrency`, `deviceMemory` & storage quota jitter. |
| **Cross-Platform Timezone, Fonts & Speech** | `0001` `0016` `0017` `0019` `0021` `0026` `0035` `0036` `0041` | Per-window `Accept-Language`, Blink ICU locale, default voice alignment, per-profile Windows ICU `TZ` override (preventing host registry timezone leaks), and cross-OS font family allowlisting. |
| **Geolocation, WebRTC & Port-Scan Shield** | `0004` `0005` `0031` `0034` `0037` | Deterministic GeoIP coordinate micro-jitter; WebRTC IPv4 ICE candidate rewrite + IPv6 relay enforcement; built-in loopback port-scan protection (`--moltskin-port-scan-protection`). |
| **CDP Stealth & Native macOS / Windows Shell** | `0002` `0003` `0009` `0023` `0030` `0032` `0040` | Strips `AutomationControlled` at Blink root (`navigator.webdriver === false` in Window & Workers); native macOS dual-app Dock badges and native Windows panel/workbench toolbar integration. |

> **Engineering Scope & Host-OS Fidelity Note:** Same-host native OS profiles (`macOS Apple Silicon` on macOS, `Windows` on Windows, `Linux` on Linux) are generated by default and recommended for strict anti-fraud environments, as underlying GPU rasterization and font glyph metrics run natively on the host OS. Cross-OS presets align JS/HTTP Client Hints, WebGL1/2 limits, extension lists, `WEBGL_debug_shaders` signatures, and CSS font-family visibility as a compatibility layer, without emulating a foreign OS graphics driver or TrueType rasterizer. Full verification matrix & known boundaries: [chromium/README.md](chromium/README.md) · [chromium/fingerprint-coverage.md](chromium/fingerprint-coverage.md).

### 2. Zero-Jump 60fps Embedded Viewport & Background Rendering
- **Silent Background Launches**: Launching or controlling browsers never steals macOS window focus (`panel_dock_shim.m` + AppKit frontmost PID lock) and keeps `ui::Compositor` active at 60fps even when occluded (`--disable-backgrounding-occluded-windows`).
- **Binary WebSocket Screencast Relay (`live_view.py`)**: Streams low-latency JPEG frames + real-time cursor coordinates over a multiplexed binary WebSocket into the **2×2 Live Wall** or full-screen **Interactive Takeover Modal** (with full mouse, wheel, keyboard, and CJK IME composition forwarding).

### 3. Multi-Window Concurrent AI Studio (`DeepSeek V4.1 Flash` / `R1`)
- **True Parallel Wave Execution**: Multi-window tool calls execute concurrently across distinct `profile_id`s via `ThreadPoolExecutor`, illuminating active windows simultaneously and driving independent native-pointer AI cursors.
- **Three Governance Modes**: Switch seamlessly between **Approval Mode** (`审批模式` — intercepts account actions & final publish submissions), **Auto Mode** (`自动模式` — drafts autonomously, intercepts only final publish), and **Solo Mode** (`Solo模式` — full autonomous execution).
- **Per-Window Persona Memory Isolation**: Each browser window stores its own isolated `persona`, operational `facts`, and action trail in SQLite (`agent_window_memories`), scoped cleanly via `@Window` chips with zero cross-account prompt leakage.

### 4. Smart Proxy Parser & Zero-Leak `ProxyBridge`
- **Paste Raw Vendor Snippets**: Paste purchased proxy strings directly from **Decodo / Smartproxy**, Oxylabs, Bright Data, IPRoyal, or PIA — including multi-line `curl` commands:
  ```bash
  curl -U "user-region-us-ip-48.45.79.140:<YOUR_PROXY_PASSWORD>" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"
  ```
- **Credential-Safe Local `ProxyBridge`**: Upstream credentials are encrypted at rest via `Fernet` and terminated by an in-process `asyncio` `127.0.0.1` loopback tunnel — proxy passwords never appear in Chromium CLI arguments or `ps` output.

### 5. Social Media Multi-Account Operations Suite
- **Encrypted Vault, Built-In 2FA (RFC 6238 TOTP) & 1-Click Biometric Autofill** across X, TikTok, Instagram, YouTube, Reddit, Discord, Facebook, LinkedIn, Telegram, Pinterest, and Amazon.
- **Zero-Paste Human Typing**: Types captions and replies character-by-character using biometric digraph dwell/flight cadence with **zero DOM `paste` events**.
- **Isolated-World Synchronizer, Shared Bookmarks & Cookie Robot Warm-Up**: Mirror Master actions to Follower windows in real time, merge team bookmark bars non-destructively, and run automated cookie warm-up journeys.

---

## AI Agent & 57-Tool Stealth MCP

Connect **Claude Code**, **OpenAI Codex**, **Cursor**, **Claude Desktop**, or **Antigravity** directly to your local Moltskin cluster via [`mcp_server.py`](moltskin/services/core/mcp_server.py) — powered by the same zero-`Runtime.enable` isolated-world CDP client and [`humanize.py`](moltskin/services/core/humanize.py) behavioral biometrics engine.

```bash
# Claude Code (auto-discovers running Moltskin port & api.token)
claude mcp add moltskin -- /path/to/Moltskin/.venv/bin/python /path/to/Moltskin/moltskin/services/core/mcp_server.py
```

<details>
<summary><strong>OpenAI Codex / Cursor / Claude Desktop Configuration &amp; All 57 MCP Tools</strong></summary>

#### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.moltskin]
command = "/path/to/Moltskin/.venv/bin/python"
args = ["/path/to/Moltskin/moltskin/services/core/mcp_server.py"]
```

#### Cursor / Claude Desktop (`mcp.json`)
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

#### 57 Built-In MCP Tools
| Domain | Tools |
| :--- | :--- |
| **Profiles & Fingerprints (13)** | `list_profiles`, `get_profile`, `create_profile`, `update_profile`, `trash_profile`, `batch_profiles`, `launch_profile`, `stop_profile`, `profile_status`, `verify_profile`, `run_self_test`, `reset_fingerprint`, `engine_info` |
| **Smart Proxy & GeoIP (8)** | `parse_proxy_text`, `test_proxy`, `get_direct_ip`, `assign_profile_proxy`, `align_profile_proxy`, `list_proxies`, `create_proxy`, `check_proxy` |
| **Stealth Biometric Page Control (16)** | `list_pages`, `new_page`, `close_page`, `navigate_page`, `navigate_history`, `wait_for_page`, `snapshot_page`, `move_mouse`, `click_page`, `hover_page`, `drag_page`, `scroll_page`, `fill_page`, `press_key`, `evaluate_page`, `screenshot_page` |
| **Social Suite & Synchronizer (7)** | `get_profile_totp`, `autofill_profile_login`, `paste_as_human`, `arrange_windows`, `broadcast_windows`, `warmup_profile`, `manage_bookmarks` |
| **State, Extensions & Schedules (13)** | `get_cookies`, `set_cookies`, `copy_cookies`, `sync_profile_state`, `list_extensions`, `set_profile_extensions`, `list_schedules`, `create_schedule`, `run_schedule`, `list_groups`, `create_group`, `list_tags`, `stats` |

</details>

### Python SDK

```python
from moltskin.client import MoltskinClient

with MoltskinClient() as client:
    profile = client.create_profile(
        "us-creator-01",
        os_family="macos",
        proxy_text='curl -U "user:pass" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"',
    )
    client.launch(profile["id"])
    client.navigate_page(profile["id"], "https://abrahamjuliot.github.io/creepjs/")
    print(client.snapshot_page(profile["id"])["title"])
    client.stop(profile["id"])
```

---

## Quick Start

### Option 1: macOS Apple Silicon Desktop `.dmg` (Apple-Notarized, Out-of-the-Box)
1. Download [`Moltskin-0.9.0-beta.2-macOS-arm64.dmg`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2/Moltskin-0.9.0-beta.2-macOS-arm64.dmg) from [GitHub Releases](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2).
2. Open the disk image and drag **`Moltskin`** into **`Applications`**.
3. Double-click **`Moltskin`** in Applications or Launchpad to launch the desktop studio (fully self-contained with custom Chromium 158 kernel, native Menu Bar supervisor, and built-in lossless updater).

### Option 2: Windows 10 / 11 x64 Portable `.zip` (Zero-Install, Out-of-the-Box)
1. Download [`Moltskin-0.9.0-beta.2-Windows-x64.zip`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2-windows.1/Moltskin-0.9.0-beta.2-Windows-x64.zip) from [GitHub Releases](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2-windows.1).
2. Extract the archive to any writable folder (ASCII path without spaces recommended; keep the internal `data\` folder when manually upgrading to preserve all profiles and Cookies).
3. Double-click **`Moltskin.exe`** to launch the desktop studio (bundled custom Chromium 158 + portable Python 3.11, zero registry writes; if Windows SmartScreen prompts on first run, click *More info → Run anyway*).

### Option 3: Run from Source (macOS / Windows / Linux)

```bash
git clone https://github.com/yushui2022/Moltskin.git
cd Moltskin

uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt

# Point to your compiled Moltskin Chromium bundle or binary (see chromium/README.md):
export MOLTSKIN_CHROMIUM_BINARY="/path/to/Moltskin Browser.app"

# Launch native desktop control panel + local service:
.venv/bin/python chromium/open_panel.py

# Or start the local HTTP/WebSocket daemon directly on http://127.0.0.1:8765:
.venv/bin/python run.py
```

---

## Verification & Testing

```bash
# Fast API, smart proxy, encryption, and UI contract suite:
.venv/bin/pytest

# Full end-to-end suite with live patched Moltskin Chromium verification:
MOLTSKIN_TEST_NATIVE_BROWSERS=1 .venv/bin/pytest
```

---

## Repository Layout

```text
Moltskin/
├── chromium/                 # Pinned Chromium 158.0.8127.88 build scripts, macOS/Windows bundlers & isolation shims
│   └── patches/              # 0001..0041 (41 C++ kernel privacy & anti-correlation patches)
├── moltskin/
│   ├── services/core/        # FastAPI daemon, parallel Side Agent, 60fps live_view, ProxyBridge, stealth CDP, updater & MCP
│   └── client.py             # Python SDK client
├── platforms/                # Host OS process, window & lock adapters (macOS / Windows / Linux)
├── release/                  # macOS notarized DMG packager (release/macos/) & Windows launcher (release/windows/)
├── web/                      # Zero-build studio UI (index.html), browser start page (workbench.html) & offline fonts
└── tests/                    # API, UI, biometric stealth & real-kernel fingerprint regression tests
```

## License

Apache License 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE).

---

## Disclaimer & Compliance Notice

1. **For Educational & Research Reference Only**: Moltskin is developed strictly for browser privacy engineering research, multi-environment isolation testing, and legitimate QA/automation study. **It is provided for educational and technical reference purposes only.**
2. **Geographic & Regulatory Restriction**: **Use of this project in Mainland China (excluding Hong Kong, Macau, and Taiwan) in violation of applicable laws and regulations is strictly prohibited**, as is using this software to target, scrape, or automate any website, platform, or information system operating within Mainland China. Moltskin is solely a local browser environment tool and **does not include, bundle, or provide any circumvention, VPN, or proxy service**.
3. **Lawful Use & Limitation of Liability**: Users must strictly comply with all applicable local laws, regulations, and third-party terms of service, and must never use this project for unauthorized access, fraud, spam, abuse, or illicit activities. This software is provided `"AS IS"` without warranty of any kind; by downloading, building, or running this project, you agree to assume full legal responsibility for your actions, and the authors and contributors shall bear no liability for any misuse or resulting damages.

> **中文提示**：本项目仅供浏览器内核与自动化技术学习参考，**严禁在中国大陆地区违规使用，亦严禁针对中国大陆境内平台与系统使用**；软件不提供任何跨境网络服务，使用者须自行承担全部合规与法律责任。
