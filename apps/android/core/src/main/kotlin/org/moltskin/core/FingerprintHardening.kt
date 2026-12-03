package org.moltskin.core

/**
 * Coherent Android Chrome Mobile identity & high-privilege anti-detect hardening scripts:
 * - Genuine Android Chrome UA (zero `; wv)` WebView marker)
 * - Coherent `Accept-Language`
 * - Deterministic per-workspace Canvas/WebGL/ClientRects micro-noise + WebRTC STUN leak guard + `navigator.webdriver = false`
 * - Clean DOM snapshot & action execution scripts for the in-app AI Browser Agent
 */
object FingerprintHardening {
    fun genuineMobileChromeUserAgent(androidVersion: String = "15", chromeMajor: Int = 135): String {
        return "Mozilla/5.0 (Linux; Android $androidVersion; Pixel 9 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/$chromeMajor.0.0.0 Mobile Safari/537.36"
    }

    fun acceptLanguageHeader(preferredLanguage: String): String {
        val trimmed = preferredLanguage.trim()
        if (trimmed.isEmpty()) return "en-US,en;q=0.9"
        val parts = trimmed.split("-", limit = 2)
        return if (parts.size == 2 && !parts[0].equals(trimmed, ignoreCase = true)) {
            "$trimmed,${parts[0]};q=0.9"
        } else {
            trimmed
        }
    }

    /**
     * Injected at document start inside each isolated `ProfileStore` WebView.
     * Uses deterministic seed derived from workspace UUID so fingerprint stays stable across reloads
     * while differing cleanly across workspaces.
     */
    fun buildDocumentStartScript(workspace: WorkspaceProfile): String {
        val seed = workspace.profileStoreKey.hashCode().toLong() and 0x7FFFFFFFL
        val lang = workspace.preferredLanguage.replace("'", "")
        val langShort = lang.substringBefore("-")
        val blockWebRtcAll = workspace.webrtcPolicy == WebRTCLeakPolicy.STRICT_BLOCK
        val guardWebRtc = workspace.webrtcPolicy != WebRTCLeakPolicy.STANDARD
        val noiseEnabled = workspace.antiDetectCanvasWebGLNoise
        val hc = workspace.hardwareConcurrency.coerceIn(2, 16)
        val dm = workspace.deviceMemoryGB.coerceIn(2, 16)

        return """
        (function() {
          if (window.__moltskinHardened) return;
          Object.defineProperty(window, '__moltskinHardened', { value: true, enumerable: false });
          try {
            Object.defineProperty(navigator, 'webdriver', { get: () => false, configurable: true });
            Object.defineProperty(navigator, 'language', { get: () => '$lang', configurable: true });
            Object.defineProperty(navigator, 'languages', { get: () => Object.freeze(['$lang', '$langShort']), configurable: true });
            Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => $hc, configurable: true });
            Object.defineProperty(navigator, 'deviceMemory', { get: () => $dm, configurable: true });
          } catch (_) {}

          ${if (guardWebRtc) """
          try {
            const OrigPC = window.RTCPeerConnection || window.webkitRTCPeerConnection;
            if (OrigPC) {
              const blockAll = $blockWebRtcAll;
              const sanitize = (cfg) => {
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
                  return Reflect.construct(target, [sanitize(args[0]), ...args.slice(1)], newTarget);
                }
              });
              if ('RTCPeerConnection' in window) window.RTCPeerConnection = WrappedPC;
              if ('webkitRTCPeerConnection' in window) window.webkitRTCPeerConnection = WrappedPC;
            }
          } catch (_) {}
          """ else ""}

          ${if (noiseEnabled) """
          try {
            const seed = ${seed}L;
            const delta = ((seed % 5) - 2) * 0.00017;
            const origToDataURL = HTMLCanvasElement.prototype.toDataURL;
            HTMLCanvasElement.prototype.toDataURL = function() {
              try {
                const ctx = this.getContext('2d');
                if (ctx && this.width > 0 && this.height > 0) {
                  const px = ctx.getImageData(0, 0, 1, 1);
                  px.data[0] = (px.data[0] + Number(seed % 3)) & 255;
                  ctx.putImageData(px, 0, 0);
                }
              } catch (_) {}
              return origToDataURL.apply(this, arguments);
            };
            const origGetRect = Element.prototype.getBoundingClientRect;
            Element.prototype.getBoundingClientRect = function() {
              const r = origGetRect.apply(this, arguments);
              return new DOMRect(r.x + delta, r.y + delta, r.width, r.height);
            };
          } catch (_) {}
          """ else ""}
        })();
        """.trimIndent().replace("${seed}L", seed.toString())
    }

    val domSnapshotScript: String = """
        (function() {
          const map = (window.__moltskinAgentMap = new Map());
          map.clear();
          const nodes = Array.from(document.querySelectorAll('a[href], button, input, textarea, select, [role="button"], [role="link"]'));
          const items = [];
          let idx = 1;
          for (const el of nodes) {
            const r = el.getBoundingClientRect();
            if (r.width < 4 || r.height < 4) continue;
            const st = window.getComputedStyle(el);
            if (st.display === 'none' || st.visibility === 'hidden') continue;
            map.set(idx, el);
            const label = (el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('name') || '').trim().replace(/\s+/g, ' ').slice(0, 64);
            items.push({ id: idx, tag: el.tagName.toLowerCase(), type: el.getAttribute('type') || '', label: label, x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) });
            idx += 1;
            if (idx > 48) break;
          }
          return JSON.stringify({
            url: location.href,
            title: document.title || '',
            bodyExcerpt: (document.body ? document.body.innerText : '').replace(/\s+/g, ' ').trim().slice(0, 1000),
            elements: items
          });
        })();
    """.trimIndent()

    fun buildExecuteActionScript(
        action: String,
        targetId: Int = -1,
        text: String = "",
        direction: String = "down",
        username: String = "",
        password: String = "",
        totp: String = "",
    ): String {
        fun esc(v: String): String = v
            .replace("\\", "\\\\")
            .replace("\"", "\\\"")
            .replace("\n", "\\n")
            .replace("\r", "")

        return """
        (function() {
          const action = "${esc(action)}";
          const targetId = $targetId;
          const text = "${esc(text)}";
          const direction = "${esc(direction)}";
          const username = "${esc(username)}";
          const password = "${esc(password)}";
          const totp = "${esc(totp)}";
          const setVal = (el, val) => {
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set;
            if (setter) setter.call(el, val); else el.value = val;
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
          };
          if (action === 'scroll') {
            window.scrollBy({ top: direction === 'up' ? -480 : 480, behavior: 'smooth' });
            return JSON.stringify({ ok: true, detail: 'Scrolled ' + direction });
          }
          if (action === 'autofill') {
            let filled = 0;
            for (const inp of document.querySelectorAll('input')) {
              const t = (inp.type || '').toLowerCase();
              const hint = ((inp.name || '') + ' ' + (inp.id || '') + ' ' + (inp.placeholder || '') + ' ' + (inp.autocomplete || '')).toLowerCase();
              if (t === 'password' && password) { setVal(inp, password); filled++; }
              else if ((hint.includes('otp') || hint.includes('2fa') || hint.includes('totp') || hint.includes('code')) && totp) { setVal(inp, totp); filled++; }
              else if ((t === 'email' || hint.includes('user') || hint.includes('email') || hint.includes('login')) && username) { setVal(inp, username); filled++; }
            }
            return JSON.stringify({ ok: true, detail: 'Autofilled ' + filled + ' field(s)' });
          }
          const map = window.__moltskinAgentMap;
          const el = map ? map.get(targetId) : null;
          if (!el) return JSON.stringify({ ok: false, error: 'Target #' + targetId + ' not found' });
          el.scrollIntoView({ behavior: 'smooth', block: 'center' });
          if (action === 'click') {
            el.click();
            return JSON.stringify({ ok: true, detail: 'Clicked #' + targetId });
          }
          if (action === 'type') {
            el.focus();
            setVal(el, text);
            return JSON.stringify({ ok: true, detail: 'Typed into #' + targetId });
          }
          return JSON.stringify({ ok: false, error: 'Unsupported action: ' + action });
        })();
        """.trimIndent()
    }
}
