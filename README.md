<div align="center">

<picture>
  <img src="docs/logo-wordmark.svg" width="290" alt="Moltskin">
</picture>

### Native Anti-Detect Fingerprint Browser · Local-First Multi-Window AI Studio

<p>
  <a href="https://github.com/yushui2022/Moltskin/releases"><img src="https://img.shields.io/badge/Release-v0.12.0--beta-2563eb?style=flat-square" alt="Release v0.12.0-beta"></a>
  <img src="https://img.shields.io/badge/Chromium-159.0.8154.59_(10_Orthogonal_C%2B%2B_Patches)-0f172a?style=flat-square" alt="Chromium 159.0.8154.59">
  <img src="https://img.shields.io/badge/Platform-macOS_arm64_%7C_Windows_x64_%7C_Linux_x86__64-475569?style=flat-square" alt="Platform">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-16a34a?style=flat-square" alt="MIT License"></a>
</p>

<p dir="ltr">
  <strong>English</strong> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.uk.md">Українська</a> ·
  <a href="README.pt.md">Português</a> ·
  <a href="README.vi.md">Tiếng Việt</a> ·
  <a href="README.th.md">ไทย</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.id.md">Bahasa Indonesia</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a>
</p>

<p>
  <a href="#quick-start">Quick Start &amp; Downloads</a> ·
  <a href="#five-specialized-workspaces">Workspaces</a> ·
  <a href="#five-engineering-pillars">10 Orthogonal C++ Patches</a> ·
  <a href="#ai-agent--stealth-mcp-server">MCP &amp; Python SDK</a> ·
  <a href="docs/API.md">API Reference</a>
</p>

</div>

---

<p align="center">
  <img src="docs/screenshots/en/overview.png" width="100%" alt="Moltskin v0.11 Studio Overview — Native Anti-Detect Browser & Multi-Window AI Studio">
</p>

**Moltskin** is a local-first, open-source multi-profile browser and multi-window AI automation studio built on a custom-patched **Chromium `159.0.8154.59`** engine (**10 orthogonal auditable C++ patches (consolidated from 42)**). All browser profiles, `Fernet`-encrypted credentials, 2FA secrets, Cookies, and per-window AI memories stay **100% on your local machine** (`SQLite WAL`) — with a built-in 20-language control panel (including bidirectional Arabic/Persian RTL).

> **Project Stage & Honest Scope (`Beta`)**: Moltskin is in active Beta. Its 10-patch orthogonal Chromium engine and proxy/isolation checks are designed to improve **cross-API fingerprint consistency and environment hygiene**, not to guarantee immunity from third-party platform risk controls. See [chromium/fingerprint-coverage.md](chromium/fingerprint-coverage.md), [chromium/UPSTREAM_SLA.md](chromium/UPSTREAM_SLA.md), and [SECURITY.md](SECURITY.md) for verified scope, upstream Chromium security SLA, and security boundaries.

| Platform | Status | Engine / Packaging |
| :--- | :--- | :--- |
| **macOS (`arm64`)** | **Beta (`v0.12.0-beta`)** | 10-patch orthogonal Chromium `159.0.8154.59` · Developer ID signed & notarized `.dmg` |
| **Windows (`x64`)** | **Beta (Prebuilt `v0.9.0-beta.2` / Source `159`)** | Prebuilt `.zip` is still `v0.9.0-beta.2` (unsigned, legacy kernel); source branch synced to Chromium `159.0.8154.59` (`build_windows.py` + Inno Setup) |
| **Linux (`x86_64`)** | **Beta (Source)** | 10-patch orthogonal Chromium `159.0.8154.59` · build via `chromium/build_linux.py` |
| **iOS / Android** | **Early Alpha** | Native mobile clients in `apps/ios/` & `apps/android/` (not yet packaged for release; distinct from desktop C++ Chromium) |

---

## Live Multi-Window Orchestration

A single natural-language prompt coordinates **multiple isolated browser environments** in parallel across residential ISP proxies — streaming live 60fps viewports side-by-side inside the workspace while driving independent human-like cursors in the background without stealing OS window focus.

<p align="center">
  <img src="docs/screenshots/en/live-multi-window-demo.gif" width="100%" alt="Live 4-Window Concurrent AI Orchestration & Approval Gate">
</p>

---

## Why Moltskin?

| Capability | Stock Playwright / Chrome MCP | Cloud Anti-Detect SaaS | **Moltskin (`v0.11`)** |
| :--- | :--- | :--- | :--- |
| **Browser Engine** | Unpatched stock Chromium | Opaque closed-source binary | **Open-source `159.0.8154.59` + 10 orthogonal auditable C++ patches (consolidated from 42)** |
| **Data Sovereignty** | Plaintext scripts / env vars | Cloud-synced profile & Cookie vaults | **100% Local-First SQLite (WAL) + local `Fernet` encryption** |
| **Anti-Bot & CDP Stealth** | Enables `Runtime.enable` & `webdriver` | External WebDriver / scannable ports | **Zero-`Runtime.enable` isolated-world CDP + Blink root stealth** |
| **Input Biometrics** | `0ms` teleport clicks & `paste` events | Rigid macro replay | **Fitts's Law minimum-jerk arcs, Gaussian hitboxes & digraph typing** |
| **Multi-Window Viewport** | Separate OS windows stealing focus | External OS windows only | **Embedded 60fps binary WebSocket 2×2 live wall + 1-click takeover** |
| **Memory Governance** | Unbounded RAM growth across tabs | Manual open/close only | **Time-sliced Memory Pool: auto-hibernates idle processes, keeps Cookies** |

---

## Five Specialized Workspaces

| 30 Built-In Platforms & Multi-Account Auto-Login | AI Web Environment Studio & 5-Gate Diagnostics |
| :---: | :---: |
| <img src="docs/screenshots/en/create-profile.png" alt="30 Built-In Social, Store, AI & Email Platforms"> | <img src="docs/screenshots/en/ai-web-hub.png" alt="AI Web Environment Studio & 5-Gate Diagnostics"> |
| Bind **Social, E-Commerce, AI & Email** (`Gmail`, `Outlook`, `Proton`, `Yahoo`, `Work Mail`) on a single profile with domain-matched credentials & live 2FA autofill. | Dedicated isolated windows for **Claude, ChatGPT, Gemini, Grok, Perplexity & DeepSeek** with same-host GPU personas, exit-IP drift locks, and 1-click 5-gate diagnostics. |

| Local `Fernet` Password Vault & Live 2FA Codes | Residential Proxy Pool & 1-Click `curl` Parser |
| :---: | :---: |
| <img src="docs/screenshots/en/social-vault.png" alt="Encrypted Password Vault & Live 2FA Codes"> | <img src="docs/screenshots/en/proxies.png" alt="Residential Proxy Pool & Smart curl Parser"> |
| Local `Fernet`-encrypted credential vault with live RFC 6238 6-digit TOTP codes, window bindings, and zero-paste biometric autofill. | Paste raw vendor `curl -U ... -x ...` snippets directly to extract credentials, classify Residential ISP vs. Datacenter ASNs, and align timezone & locale. |

### Workspace Capabilities at a Glance

1. **Profiles & Dedicated Email Windows**: Manage isolated desktop & mobile (`Android` / `iOS`) environments across **30 built-in platforms**, including first-class **Email Windows** (`Gmail`, `Outlook`, `Proton`, `Yahoo`, `Work Mail`), multi-window tiling, isolated-world **Synchronizer**, and non-destructive shared bookmark bars.
2. **AI Web Studio (`#/ai-web-hub`)**: Dedicated isolated profiles for **Claude, ChatGPT, Gemini, Grok, Perplexity & DeepSeek** combining same-host hardware personas, strict `webrtc_policy='proxy'`, exit-IP drift locks, and a **5-Gate Environment Check** (Proxy & Region, Residential ISP vs. Datacenter ASN, IP Drift & Multi-Account Collision, Native GPU Persona, WebRTC & Locale) to reduce observable environment anomalies.
3. **Cross-Border E-Commerce Isolation (`#/ecommerce-hub`)**: Dedicated 1-store-1-IP isolation for **Amazon, TikTok Shop, Shopify, Shopee, Temu, eBay, Etsy, and Walmart** — featuring pre-launch proxy IP preflight checks, shared-IP collision blocking, Cookie import, live seller 2FA codes, and built-in seller central bookmarks.
4. **Web Scraper & Lead Extractor (`#/scraper-hub`)**: Real-browser multi-window rotation scraping (automatically excluding protected stores, AI chats, and private email windows) with **3 source modes** (`URLs + {1..N} pagination`, `Keyword Search` across Google/TikTok/YouTube/Reddit/X/Amazon/GitHub/Bing, `2-Level Directory Sublink Crawling`), **AI Custom Prompt Extraction**, automatic email/phone mining, **Markdown full-text + PNG screenshot archiving**, and Excel (CSV) / JSONL export.
5. **Social Media Ops & Memory Pool (`#/social-analytics`)**: Account overview with live follower sync, visual **Post Calendar** (drag-and-drop video/image/caption scheduling), automated **Cookie Warm-up** journeys, competitor/lead radar, and a **Time-Sliced Memory Pool** that hibernates idle Chromium processes while preserving open tabs and login sessions.

---

## Core Architecture

```mermaid
flowchart TB
    subgraph UI["Desktop Studio Plane · Multi-Language UI (EN / ZH / JA / ES / PT / FR)"]
        direction LR
        Workspaces["5 Workspaces: Profiles · Social Ops<br/>AI Studio · Store Isolation · Web Scraper"]
        Viewport["60fps Binary WebSocket Live Wall<br/>1-Click Takeover · Dual AI Cursors"]
        SideAgent["Multi-Window AI Side Agent<br/>Approval / Auto / Solo · @Window Pin"]
    end

    subgraph Core["Local Security & Orchestration Daemon · FastAPI (127.0.0.1)"]
        direction LR
        Orchestrator["Parallel Wave Executor + Memory Pool<br/>Per-Window Persona Memory Isolation"]
        StealthCDP["Zero-Runtime.enable CDP<br/>Isolated World + Biometrics Engine"]
        ProxyBridge["Async Loopback ProxyBridge<br/>Zero CLI Credential Exposure"]
        Vault["SQLite WAL + Fernet Vault<br/>ASN Classifier + Offline MaxMind GeoIP"]
    end

    subgraph Kernel["Isolated Browser Processes · Moltskin Chromium (159.0.8154.59)"]
        direction LR
        W1["Window #1 · TikTok + Gmail<br/>Apple M3 · US ISP · WebRTC Proxy-Locked"]
        W2["Window #2 · Claude Research<br/>Zero-Noise Native GPU · IP Drift Lock"]
        W3["Window #3 · Amazon US Store<br/>1-Store-1-IP Preflight Gate · 2FA"]
        W4["Window #4 · Scraper Scout Pool<br/>Auto-Rotated · Auto-Hibernated"]
    end

    UI <-->|"Bearer Token + Binary WS (127.0.0.1)"| Core
    StealthCDP <-->|"DevToolsActivePort + Trusted Input"| Kernel
    ProxyBridge <-->|"Encrypted Upstream HTTP / SOCKS5"| Kernel
```

---

## Five Engineering Pillars

### 1. Chromium C++ Kernel Architecture (`0001`–`0010`)

Every profile runs in its own OS process and `user_data_dir` backed by **10 orthogonal C++ subsystem patches (consolidated from 42 chronological patches)** compiled directly into Chromium `159.0.8154.59`:

| Patch Domain | Patch IDs | Root-Level Mechanism |
| :--- | :--- | :--- |
| **Core Switches & Shared Flags** | `0001` | Centralizes Moltskin command-line flags, renderer process propagation, and shared `moltskin_*.h` headers across `chrome/`, `content/`, and `blink/`. |
| **Native OS Shell & Workbench UI** | `0002` | Native macOS dual-app Dock badges, panel shortcut URL handling, and Windows/macOS workbench toolbar integration. |
| **Edge-Aware Canvas & ClientRects** | `0003` | Deterministic `±1` pixel noise strictly on anti-aliased edges/glyphs across 2D/Offscreen/Blob paths (preserving solid fills byte-for-byte) plus `float32` fractional `ClientRects`/`TextMetrics` perturbation. |
| **Silence-Preserving Audio** | `0004` | Sub-audible deterministic perturbation across `OfflineAudioContext`, `decodeAudioData`, `AnalyserNode`, and destination channel counts while keeping silent frames exact zero. |
| **WebGL1/2 & WebGPU Parity** | `0005` | Aligns WebGL1/2 parameters, extension lists, WebGPU `adapter.info`, and dynamic symbol-preserving D3D11 HLSL `WEBGL_debug_shaders` signatures. |
| **Font Enumeration & WebFont Filter** | `0006` | Cross-OS local font access and CSS/WebFont family allowlisting in Blink and browser font access manager. |
| **Geolocation, WebRTC & Port-Scan Shield** | `0007` | Deterministic GeoIP coordinate micro-jitter; WebRTC IPv4 virtual `srflx` synthesis synchronized across `onicecandidate`, multi-`m=` SDP & `getStats()` + IPv6 relay enforcement; media capture policy & loopback port-scan protection. |
| **Navigator, UA-CH, Screen & Mobile** | `0008` | Spec-verified desktop presets, full `Sec-CH-UA` high-entropy metadata without `HeadlessChrome`, coherent `hardwareConcurrency`/`deviceMemory`/quota jitter, plus Android/iOS touch, viewport, and plugins emulation. |
| **Cross-Platform Locale, Timezone & Speech** | `0009` | Per-window `Accept-Language`, Blink/ICU locale, per-profile Windows ICU `TZ` override (preventing host registry timezone leaks), and default `SpeechSynthesis` voice alignment. |
| **CDP & Automation Stealth** | `0010` | Strips `AutomationControlled` at Blink/content root (`navigator.webdriver === false` in Window & Workers) and suppresses automation infobars/flags. |

> **Engineering Scope & Host-OS Fidelity Note:** Same-host native OS profiles (`macOS Apple Silicon` on macOS, `Windows` on Windows, `Linux` on Linux) are generated by default and recommended for strict anti-fraud environments, as underlying GPU rasterization and font glyph metrics run natively on the host OS. Cross-OS presets align JS/HTTP Client Hints, WebGL1/2 limits, extension lists, `WEBGL_debug_shaders` signatures, and CSS font-family visibility as a compatibility layer. Full verification matrix: [chromium/README.md](chromium/README.md) · [chromium/fingerprint-coverage.md](chromium/fingerprint-coverage.md).

### 2. Zero-Jump 60fps Embedded Viewport & Background Rendering
- **Silent Background Launches**: Launching or controlling browsers never steals desktop focus (`panel_dock_shim.m` + AppKit frontmost PID lock) and keeps `ui::Compositor` active at 60fps even when occluded (`--disable-backgrounding-occluded-windows`).
- **Binary WebSocket Screencast Relay (`live_view.py`)**: Streams low-latency JPEG frames + real-time cursor coordinates over a multiplexed binary WebSocket into the **2×2 Live Wall** or full-screen **Interactive Takeover Modal** (with full mouse, wheel, keyboard, and IME composition forwarding).

### 3. Multi-Window Concurrent AI Studio
- **True Parallel Wave Execution**: Multi-window tool calls execute concurrently across distinct `profile_id`s via `ThreadPoolExecutor`, illuminating active windows simultaneously and driving independent native-pointer AI cursors.
- **Three Governance Modes**: Switch seamlessly between **Approval Mode** (intercepts account actions & final publish submissions), **Auto Mode** (drafts autonomously, intercepts only final publish), and **Solo Mode** (full autonomous execution).
- **Per-Window Persona Memory Isolation**: Each browser window stores its own isolated `persona`, operational `facts`, and action trail in SQLite (`agent_window_memories`), scoped cleanly via `@Window` mentions with zero cross-account prompt leakage.

### 4. Smart Proxy Parser & Zero-Leak `ProxyBridge`
- **Paste Raw Vendor Snippets**: Paste purchased proxy strings directly from **Decodo / Smartproxy**, Oxylabs, Bright Data, IPRoyal, or PIA — including multi-line `curl` commands:
  ```bash
  curl -U "user-region-us-ip-48.45.79.140:<YOUR_PROXY_PASSWORD>" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"
  ```
- **Credential-Safe Local `ProxyBridge`**: Upstream credentials are encrypted at rest via `Fernet` and terminated by an in-process `asyncio` `127.0.0.1` loopback tunnel — proxy passwords never appear in Chromium CLI arguments or `ps` output.

### 5. International Multi-Language Control Panel
- Switch UI languages instantly in **Settings → Appearance & Language** between **English**, **简体中文**, **日本語**, **Español**, **Português**, and **Français**, alongside customizable light/dark themes, accent palettes, and typography. Panel language settings are strictly isolated to the control UI and never alter browser fingerprint locales (`--moltskin-locale`) or `Accept-Language` headers.

---

## AI Agent & Stealth MCP Server

Connect **Claude Code**, **OpenAI Codex**, **Cursor**, **Claude Desktop**, or **Antigravity** directly to your local Moltskin cluster via [`mcp_server.py`](moltskin/services/core/mcp_server.py) — powered by the same zero-`Runtime.enable` isolated-world CDP client and [`humanize.py`](moltskin/services/core/humanize.py) behavioral biometrics engine.

```bash
# Claude Code (auto-discovers running Moltskin port & api.token)
claude mcp add moltskin -- /path/to/Moltskin/.venv/bin/python /path/to/Moltskin/moltskin/services/core/mcp_server.py
```

<details>
<summary><strong>OpenAI Codex / Cursor / Claude Desktop Configuration &amp; All 57+ MCP Tools</strong></summary>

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

#### Built-In Stealth MCP Tools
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

> **Desktop Downloads (Zero External Dependencies):**
> - **macOS Apple Silicon (Apple-Notarized `.dmg`):** Download [`Moltskin-0.12.0-beta-macOS-arm64.dmg`](https://github.com/yushui2022/Moltskin/releases/download/v0.12.0-beta/Moltskin-0.12.0-beta-macOS-arm64.dmg), drag **`Moltskin`** into **`Applications`**, and launch (includes built-in lossless updater) · [Release Notes](https://github.com/yushui2022/Moltskin/releases/tag/v0.12.0-beta)
> - **Windows 10 / 11 x64 (Portable Bundle `.zip`):** Download [`Moltskin-0.9.0-beta.2-Windows-x64.zip`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2-windows.1/Moltskin-0.9.0-beta.2-Windows-x64.zip), extract, and double-click **`Moltskin.exe`** (bundled custom Chromium 158 + portable Python, zero registry writes) · [Release Notes](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2-windows.1)

### Option 1: macOS Apple Silicon Desktop `.dmg` (Apple-Notarized)
1. Download [`Moltskin-0.12.0-beta-macOS-arm64.dmg`](https://github.com/yushui2022/Moltskin/releases/download/v0.12.0-beta/Moltskin-0.12.0-beta-macOS-arm64.dmg) from [GitHub Releases](https://github.com/yushui2022/Moltskin/releases/tag/v0.12.0-beta).
2. Open the disk image and drag **`Moltskin`** into **`Applications`**.
3. Launch **`Moltskin`** from Applications or Launchpad (switch UI language anytime under **Settings → Interface Language**).

### Option 2: Windows 10 / 11 x64 Portable `.zip` (Zero-Install)
1. Download [`Moltskin-0.9.0-beta.2-Windows-x64.zip`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2-windows.1/Moltskin-0.9.0-beta.2-Windows-x64.zip) from [GitHub Releases](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2-windows.1).
2. Extract to any writable folder (ASCII path without spaces recommended; keep the internal `data\` folder when upgrading manually to preserve all profiles and Cookies).
3. Double-click **`Moltskin.exe`** to launch the desktop studio.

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
├── apps/
│   └── ios/                  # Native iOS 17+ Multi-Workspace Privacy Browser, Isolated AI Agent & Desktop Companion
├── chromium/                 # Pinned Chromium 159.0.8154.59 build scripts, OS bundlers & isolation shims
│   └── patches/              # 0001..0010 (10 orthogonal C++ subsystem patches, consolidated from 42)
├── moltskin/
│   ├── services/core/        # FastAPI daemon, AI Studio, AI Web Guard, Store Isolation, Scraper, Memory Pool & MCP
│   └── client.py             # Python SDK client
├── platforms/                # Host OS process, window & lock adapters (macOS / Windows / Linux)
├── release/                  # macOS notarized DMG packager (release/macos/) & Windows launcher (release/windows/)
├── web/                      # Zero-build studio UI (index.html), multi-language engine (i18n.js) & start page
└── tests/                    # API, UI, biometric stealth & real-kernel fingerprint regression tests
```

## License

MIT License — see [LICENSE](LICENSE) and [NOTICE](NOTICE).

---

## Disclaimer & Compliance Notice

1. **Educational & Engineering Research Only**: Moltskin is developed strictly for browser privacy engineering research, multi-environment QA testing, and legitimate web automation study.
2. **Geographic & Regulatory Compliance**: Use of this software in violation of applicable local laws and regulations (including unauthorized use within Mainland China or targeting platforms/systems operating within Mainland China) is strictly prohibited. Moltskin is a local browser environment manager and **does not include, bundle, or provide any VPN, proxy, or network circumvention service**.
3. **Lawful Use & Limitation of Liability**: Users must comply with all applicable laws, regulations, and third-party terms of service, and must never use this project for unauthorized access, fraud, abuse, or illicit activities. Provided `"AS IS"` without warranty of any kind; users assume full legal responsibility for their actions.
