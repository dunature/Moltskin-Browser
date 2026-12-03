import Foundation

/// Aligns `WKWebView` with genuine Mobile Safari without detectable JS prototype monkey-patching:
/// 1. Native `customUserAgent` matching the host iOS OS version (preventing `WKWebView` UA-suffix detection & Google OAuth blocks).
/// 2. Coherent `Accept-Language` HTTP header matching the workspace's target region.
/// 3. Non-proxied WebRTC STUN UDP suppression when a workspace runs behind an HTTP/SOCKS5 proxy.
/// 4. Isolated-world (`WKContentWorld.defaultClient`) DOM inspection & action script invisible to page scripts.
public enum SafariIdentityBuilder {
    public static func genuineMobileSafariUserAgent(osVersion: OperatingSystemVersion = ProcessInfo.processInfo.operatingSystemVersion) -> String {
        let major = max(17, min(osVersion.majorVersion, 26))
        let minor = max(0, osVersion.minorVersion)
        let osToken = "\(major)_\(minor)"
        let safariVersion = "\(major).\(minor)"
        return "Mozilla/5.0 (iPhone; CPU iPhone OS \(osToken) like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/\(safariVersion) Mobile/15E148 Safari/604.1"
    }

    public static func acceptLanguageHeader(for preferredLanguage: String) -> String {
        let trimmed = preferredLanguage.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return "en-US,en;q=0.9" }
        let parts = trimmed.split(separator: "-", maxSplits: 1).map(String.init)
        if parts.count == 2 && parts[0].lowercased() != trimmed.lowercased() {
            return "\(trimmed),\(parts[0]);q=0.9"
        }
        return trimmed
    }

    /// Document-start script injected across all frames ONLY when a workspace enforces WebRTC UDP leak protection.
    /// Restricts `RTCPeerConnection` ICE transport to `relay` (or strips direct STUN servers when no TURN relay is configured) so UDP STUN never bypasses `WKWebsiteDataStore.proxyConfigurations`.
    public static func webrtcLeakGuardScript(policy: WebRTCLeakPolicy) -> String? {
        switch policy {
        case .standard:
            return nil
        case .proxyOnly, .strictBlock:
            let blockCompletely = (policy == .strictBlock)
            return """
            (function() {
              const OrigPC = window.RTCPeerConnection || window.webkitRTCPeerConnection;
              if (!OrigPC) return;
              const blockAll = \(blockCompletely ? "true" : "false");
              const sanitizeConfig = (cfg) => {
                const base = Object.assign({}, cfg || {});
                if (blockAll) {
                  base.iceServers = [];
                  base.iceTransportPolicy = 'relay';
                  return base;
                }
                const servers = Array.isArray(base.iceServers) ? base.iceServers : [];
                base.iceServers = servers.filter(s => {
                  const urls = Array.isArray(s && s.urls) ? s.urls : (s && s.urls ? [s.urls] : []);
                  return urls.some(u => typeof u === 'string' && /^turns?:/i.test(u));
                });
                base.iceTransportPolicy = 'relay';
                return base;
              };
              const WrappedPC = new Proxy(OrigPC, {
                construct(target, args, newTarget) {
                  const nextArgs = [sanitizeConfig(args[0]), ...args.slice(1)];
                  return Reflect.construct(target, nextArgs, newTarget);
                }
              });
              if ('RTCPeerConnection' in window) window.RTCPeerConnection = WrappedPC;
              if ('webkitRTCPeerConnection' in window) window.webkitRTCPeerConnection = WrappedPC;
            })();
            """
        }
    }

    /// Runs strictly inside `WKContentWorld.defaultClient` (Apple's native isolated JS world — zero footprint in page `window`).
    /// Indexes interactive elements with `data-moltskin-idx` only in the isolated DOM bridge or via WeakMap inside the isolated world!
    public static let isolatedWorldSnapshotScript: String = """
    const store = (globalThis.__moltskinElements = new Map());
    store.clear();
    const selectors = 'a[href], button, input, textarea, select, [role="button"], [role="link"], [contenteditable="true"]';
    const nodes = Array.from(document.querySelectorAll(selectors));
    const items = [];
    let idx = 1;
    for (const el of nodes) {
      const rect = el.getBoundingClientRect();
      if (rect.width < 4 || rect.height < 4) continue;
      const style = window.getComputedStyle(el);
      if (style.visibility === 'hidden' || style.display === 'none') continue;
      store.set(idx, el);
      const tag = el.tagName.toLowerCase();
      const type = el.getAttribute('type') || '';
      const label = (
        el.innerText ||
        el.value ||
        el.getAttribute('aria-label') ||
        el.getAttribute('placeholder') ||
        el.getAttribute('name') ||
        ''
      ).replace(/\\s+/g, ' ').trim().slice(0, 80);
      items.push({
        id: idx,
        tag,
        type,
        label,
        x: Math.round(rect.left + rect.width / 2),
        y: Math.round(rect.top + rect.height / 2)
      });
      idx += 1;
      if (idx > 65) break;
    }
    const bodyText = (document.body ? document.body.innerText : '')
      .replace(/\\s+/g, ' ')
      .trim()
      .slice(0, 1600);
    return {
      url: location.href,
      title: document.title || '',
      bodyExcerpt: bodyText,
      elements: items
    };
    """

    /// Executes an AI Browser Agent or Vault Autofill action inside `WKContentWorld.defaultClient` without polluting page `window` globals.
    public static let isolatedWorldExecuteActionScript: String = """
    const map = globalThis.__moltskinElements;
    const setNativeValue = (el, val) => {
      const proto = el instanceof HTMLTextAreaElement
        ? HTMLTextAreaElement.prototype
        : HTMLInputElement.prototype;
      const desc = Object.getOwnPropertyDescriptor(proto, 'value');
      if (desc && desc.set) desc.set.call(el, val);
      else el.value = val;
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    };

    if (action === 'click') {
      const el = map && map.get(Number(targetId));
      if (!el) return { ok: false, error: 'Element #' + targetId + ' not found' };
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      el.focus();
      el.click();
      return { ok: true, detail: 'Clicked #' + targetId + ' (' + (el.innerText || el.tagName).slice(0, 32) + ')' };
    }
    if (action === 'type') {
      const el = map && map.get(Number(targetId));
      if (!el) return { ok: false, error: 'Input #' + targetId + ' not found' };
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      el.focus();
      setNativeValue(el, String(text || ''));
      if (submit) {
        const form = el.closest('form');
        if (form && form.requestSubmit) form.requestSubmit();
        else el.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true }));
      }
      return { ok: true, detail: 'Typed into #' + targetId };
    }
    if (action === 'scroll') {
      const dy = direction === 'up' ? -Math.round(window.innerHeight * 0.75) : Math.round(window.innerHeight * 0.75);
      window.scrollBy({ top: dy, behavior: 'smooth' });
      return { ok: true, detail: 'Scrolled ' + direction };
    }
    if (action === 'autofill') {
      const inputs = Array.from(document.querySelectorAll('input'));
      let filled = [];
      const passEl = inputs.find(i => i.type === 'password' && i.offsetParent !== null);
      const userEl = inputs.find(i =>
        i !== passEl &&
        i.offsetParent !== null &&
        ['text', 'email', 'tel', ''].includes((i.type || '').toLowerCase()) &&
        /user|mail|login|account|phone|id/i.test((i.name || '') + ' ' + (i.id || '') + ' ' + (i.placeholder || '') + ' ' + (i.autocomplete || ''))
      ) || inputs.find(i => i !== passEl && i.offsetParent !== null && ['text', 'email'].includes((i.type || 'text').toLowerCase()));
      const otpEl = inputs.find(i =>
        i !== passEl && i !== userEl && i.offsetParent !== null &&
        (/otp|totp|2fa|code|verify|token|pin/i.test((i.name || '') + ' ' + (i.id || '') + ' ' + (i.placeholder || '') + ' ' + (i.autocomplete || '')) || i.autocomplete === 'one-time-code')
      );
      if (username && userEl) { setNativeValue(userEl, username); filled.push('username'); }
      if (password && passEl) { setNativeValue(passEl, password); filled.push('password'); }
      if (totp && otpEl) { setNativeValue(otpEl, totp); filled.push('2fa'); }
      return { ok: filled.length > 0, detail: filled.length ? 'Filled ' + filled.join(', ') : 'No visible login fields found' };
    }
    return { ok: false, error: 'Unknown action: ' + action };
    """
}
