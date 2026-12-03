# Moltskin Android · High-Privilege GitHub Edition

Open-source native Android multi-workspace anti-detect browser, AI browser agent, and Desktop Studio companion built specifically for **direct GitHub Releases APK distribution** (no Google Play Store permission restrictions).

## High-Privilege Capabilities Unlocked

1. **Physical Multi-Container Isolation (`ProfileStore`)**:
   - Uses AndroidX WebKit `ProfileStore` (`WebViewCompat.setProfile`) so every workspace gets an isolated Chromium profile (independent Cookies, `localStorage`, `IndexedDB`, ServiceWorkers, and cache).
2. **Dual-Mode Proxy & Leak Guard**:
   - **Per-Workspace Local Auth Proxy Bridge (`LocalProxyBridgeServer`)**: Pure-Kotlin `127.0.0.1` HTTP CONNECT + **SOCKS5 (RFC 1928 / RFC 1929 auth)** bridge wired via `ProxyController.setProxyOverride` — supports Decodo / Oxylabs / Smartproxy authenticated residential proxies with zero root.
   - **Pre-Launch Fail-Closed Exit-IP Gate**: Probes the bound proxy before opening the browser; blocks launch if unreachable so cellular/Wi-Fi IP never leaks.
   - **System `VpnService` Kill-Switch (`MoltskinVpnService`)**: High-privilege local TUN guard (excluded from Play Store, enabled in GitHub APK).
3. **Anti-Detect Fingerprint Hardening & `moltskin://sandbox`**:
   - Clean Mobile Chrome UA (no `; wv)` marker), coherent `Accept-Language`, `navigator.webdriver = false`, WebRTC STUN UDP suppression, deterministic per-workspace Canvas/ClientRects micro-noise, and built-in `moltskin://sandbox` self-inspector.
4. **In-App & Cross-App AI Agent**:
   - Approval / Auto Draft / Solo governance modes, OpenAI / DeepSeek / OpenRouter + zero-key local heuristic execution, plus optional **`MoltskinAccessibilityAgentService`** for cross-app UI inspection.
5. **Desktop-Compatible Fernet Vault, Live 2FA & GitHub Direct Updater**:
   - 100% compatible with desktop `secret_store.py` & iOS `FernetCrypto.swift` (`AES-128-CBC + HMAC-SHA256`), live RFC 6238 6-digit TOTP, `moltskin://pair?...` Desktop companion control, 20 languages + live Arabic/Persian RTL mirroring, and built-in GitHub Releases direct APK self-updater (`REQUEST_INSTALL_PACKAGES`).

## Build & Install

```bash
cd apps/android
./gradlew :core:test :app:assembleRelease
```

Or use the one-command GitHub Release packaging script:

```bash
cd apps/android
./scripts/build_github_apk.sh
```
