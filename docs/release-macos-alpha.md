# Moltskin macOS Alpha

This is a self-contained technical-preview package for **Apple Silicon macOS 14+**.

## What is included

- **Moltskin local service & Web UI** (zero external browser dependencies)
- **Bundled `Moltskin Browser.app`** (`158.0.8127.88`, C++ patches `0001`–`0032`):
  - One-click self-consistent hardware/OS fingerprint presets
  - Edge-aware Canvas/WebGL noise, silence-preserving AudioContext noise, locale/speech/font isolation, geolocation spoofing & WebRTC public IP replacement (`0031`), and zero-`Runtime.enable` CDP stealth (`0030`)
  - Separate macOS identities (`0032`): **`Moltskin.app`** (emerald console Control Panel) vs **`Moltskin Browser.app`** (cobalt orbital-globe Browser Windows with native Dock window-number badges `1`, `2`, …)
  - Dedicated browser environment start page (`workbench.html`) and smart proxy parser supporting vendor `curl -U ... -x ...` snippets & direct host IP detection
- **`Setup.command`**, **`Start Moltskin.command`**, and **`Install Moltskin.command`**

## Install & Run

1. Move the unzipped folder to a permanent location (for example `~/Applications/Moltskin-Alpha`).
2. Double-click **`Setup.command`** once to initialize the local `.venv` and install lightweight Python dependencies. If macOS Gatekeeper prompts, right-click and choose **Open**.
3. Double-click **`Start Moltskin.command`** to launch the `Moltskin` desktop Control Panel.
4. Optional: double-click **`Install Moltskin.command`** to add `Moltskin.app` to `~/Applications`.

Because the preview bundle is ad-hoc signed rather than Apple-notarized, if Gatekeeper blocks first launch, clear the quarantine attribute once:

```bash
xattr -dr com.apple.quarantine "Moltskin-0.8.0-alpha.2-macOS-arm64"
```

## Data Directory

All SQLite metadata, encrypted proxy/cookie secrets, extensions, and isolated browser profile directories stay locally under:

```text
~/Library/Application Support/Moltskin
```

## Verification

Open the `Moltskin` Control Panel, click **创建窗口 → 一键随机生成指纹配置**, optionally paste a proxy or use Direct Mode (`直`), and click **打开**. A separate **`Moltskin Browser`** icon with badge `1` will appear in your Dock and open the isolated environment start page.
