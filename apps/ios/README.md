# Moltskin for iOS (`apps/ios/`)

Open-source native **Multi-Workspace Privacy Browser, Isolated-World AI Browser Agent & Desktop Studio Companion** for iPhone and iPad (iOS 17.0+, Swift / SwiftUI, zero external dependencies).

## Architecture Overview

Unlike legacy WebView wrappers that attempt detectable JavaScript fingerprint monkey-patching on iOS, **Moltskin for iOS** combines genuine iPhone herd-anonymity physics with Apple's native iOS 17+ isolation primitives and full Desktop Chromium pairing:

1. **Physical Per-Workspace Storage Isolation (`WKWebsiteDataStore(forIdentifier: UUID)`)**
   - Every workspace owns a dedicated OS-level data store on disk: Cookies, `localStorage`, `IndexedDB`, ServiceWorkers, HSTS cache, and TLS session tickets never cross-contaminate across accounts.
2. **Per-Workspace Proxy Routing & Fail-Closed Preflight Gate (`Network.ProxyConfiguration`)**
   - Attaches HTTP `CONNECT`, HTTPS, or `SOCKS5` (with credentials) directly to each workspace's `WKWebsiteDataStore.proxyConfigurations`.
   - Includes desktop-identical **Smart Proxy Paste** (`SmartProxyParser`: Decodo / Smartproxy `curl` commands, `socks5://`, `host:port:user:pass`, IPv6) and a pre-launch exit-IP gate (`ProxyBridgeFactory.verifyExitIP`).
   - Suppresses non-proxied WebRTC STUN UDP leaks across main frames and iframes.
3. **Genuine Mobile Safari Identity Alignment**
   - Aligns `WKWebView.customUserAgent` with the exact host iOS Mobile Safari token and regional `Accept-Language` header — 100% consistent with Apple `SecureTransport` TLS (`JA3/JA4`), `Apple GPU`, and system fonts.
4. **Native Isolated-World AI Browser Agent (`WKContentWorld.defaultClient`)**
   - Scans interactive DOM elements and executes `navigate`, `click`, `type`, `scroll`, and `autofill` inside Apple's isolated script world (zero globals leaked to page `window`), with **Approval / Auto Draft / Solo** governance modes.
5. **Fernet-Compatible Encrypted Vault, Live 2FA & Desktop Remote Companion**
   - Encrypts credentials with desktop-compatible `Fernet` (`AES-128-CBC + PKCS7 + HMAC-SHA256`) backed by iOS Keychain, generates live RFC 6238 6-digit TOTP codes, and pairs via `moltskin://pair?url=...&token=...` to launch/stop/tap full 42-patch Desktop Chromium windows remotely.
6. **20 Built-In Interface Languages + Bidirectional `RTL ↔ LTR`**
   - Ships with all 20 Moltskin interface languages including live right-to-left layout mirroring for Arabic (`ar`) and Persian (`fa`).

## Quick Start

```bash
# 1. Run core Swift package unit tests:
cd apps/ios/MoltskinKit && swift test

# 2. Open in Xcode (no XcodeGen or CocoaPods needed):
open apps/ios/MoltskinIOS/MoltskinIOS.xcodeproj

# 3. Or build from CLI for iPhone Simulator:
xcodebuild -project apps/ios/MoltskinIOS/MoltskinIOS.xcodeproj \
  -scheme MoltskinIOS \
  -sdk iphonesimulator \
  -configuration Debug \
  CODE_SIGNING_ALLOWED=NO build
```
