import Foundation
import MoltskinKit
import Observation
import SwiftUI
import WebKit

/// Wraps a physical iOS 17+ `WKWebsiteDataStore(forIdentifier:)` container + per-workspace `ProxyConfiguration`
/// + `WKContentWorld.defaultClient` isolated AI DOM execution bridge.
@Observable
@MainActor
final class IsolatedWebSession: NSObject, WKNavigationDelegate, WKUIDelegate {
    let workspaceID: UUID
    let dataStoreIdentifier: UUID
    private(set) var webView: WKWebView!

    var currentURLString: String = ""
    var pageTitle: String = ""
    var estimatedProgress: Double = 0
    var isLoading: Bool = false
    var canGoBack: Bool = false
    var canGoForward: Bool = false
    var cookieCount: Int = 0
    var aiFocusPoint: CGPoint?
    var lastNavigationError: String?

    private var preferredLanguage: String

    init(workspace: WorkspaceProfile, proxy: ProxyConfigItem?) {
        self.workspaceID = workspace.id
        self.dataStoreIdentifier = workspace.dataStoreIdentifier
        self.preferredLanguage = workspace.preferredLanguage
        super.init()
        rebuildWebView(workspace: workspace, proxy: proxy)
    }

    func rebuildWebView(workspace: WorkspaceProfile, proxy: ProxyConfigItem?) {
        self.preferredLanguage = workspace.preferredLanguage
        let store = WKWebsiteDataStore(forIdentifier: workspace.dataStoreIdentifier)
        if let proxy, let netProxy = ProxyBridgeFactory.makeNetworkProxyConfiguration(for: proxy) {
            store.proxyConfigurations = [netProxy]
        } else {
            store.proxyConfigurations = []
        }

        let contentController = WKUserContentController()
        if let guardJS = SafariIdentityBuilder.webrtcLeakGuardScript(policy: workspace.webrtcPolicy) {
            let script = WKUserScript(source: guardJS, injectionTime: .atDocumentStart, forMainFrameOnly: false)
            contentController.addUserScript(script)
        }

        let config = WKWebViewConfiguration()
        config.websiteDataStore = store
        config.userContentController = contentController
        config.allowsInlineMediaPlayback = true
        config.defaultWebpagePreferences.allowsContentJavaScript = true

        let wv = WKWebView(frame: CGRect(x: 0, y: 0, width: 393, height: 720), configuration: config)
        wv.customUserAgent = SafariIdentityBuilder.genuineMobileSafariUserAgent()
        wv.navigationDelegate = self
        wv.uiDelegate = self
        wv.allowsBackForwardNavigationGestures = true
        wv.isOpaque = true
        wv.backgroundColor = .systemBackground
        self.webView = wv

        if let initialTab = workspace.tabs.first(where: { $0.id == workspace.activeTabID }) ?? workspace.tabs.first {
            load(urlString: initialTab.urlString)
        }
        Task { await refreshCookieCount() }
    }

    func load(urlString: String) {
        var trimmed = urlString.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return }
        if trimmed.lowercased() == "moltskin://sandbox" {
            currentURLString = "moltskin://sandbox"
            pageTitle = "Sandbox Inspector"
            let storeShort = String(dataStoreIdentifier.uuidString.prefix(8))
            let html = """
            <!doctype html>
            <html lang="\(preferredLanguage)">
            <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
            <title>Moltskin Sandbox · \(storeShort)</title>
            <style>
              body { font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 0; padding: 18px 16px 120px; background: #f5f7fb; color: #0f172a; }
              .card { background: #fff; border-radius: 16px; padding: 16px; margin-bottom: 14px; box-shadow: 0 1px 3px rgba(15,23,42,0.06); }
              .badge { display: inline-block; font-size: 11px; font-weight: 600; color: #1d4ed8; background: #dbeafe; padding: 3px 9px; border-radius: 999px; margin-bottom: 8px; }
              h2 { margin: 0 0 6px; font-size: 18px; }
              p { margin: 0; font-size: 13px; color: #475569; line-height: 1.45; }
              .kv { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #f1f5f9; font-size: 12px; gap: 12px; }
              .kv:last-child { border-bottom: none; }
              .k { color: #64748b; white-space: nowrap; }
              .v { font-family: ui-monospace, SFMono-Regular, monospace; color: #0f172a; text-align: right; word-break: break-all; }
              .ok { color: #15803d; font-weight: 600; }
              input { width: 100%; box-sizing: border-box; padding: 10px 12px; margin-top: 8px; border: 1px solid #cbd5e1; border-radius: 10px; font-size: 14px; }
              button { width: 100%; margin-top: 10px; padding: 11px; border: none; border-radius: 10px; background: #2563eb; color: #fff; font-weight: 600; font-size: 14px; }
            </style>
            </head>
            <body>
              <div class="card">
                <span class="badge">WKWebsiteDataStore · \(storeShort)</span>
                <h2>Physical Sandbox Active</h2>
                <p>Cookies, IndexedDB, LocalStorage &amp; proxy route are hardware-isolated to container <b>\(storeShort)</b>.</p>
              </div>
              <div class="card">
                <div class="kv"><span class="k">navigator.webdriver</span><span class="v ok" id="wd">checking...</span></div>
                <div class="kv"><span class="k">Accept-Language</span><span class="v">\(preferredLanguage)</span></div>
                <div class="kv"><span class="k">Platform / GPU</span><span class="v" id="pf">-</span></div>
                <div class="kv"><span class="k">Safari Identity</span><span class="v" id="ua">-</span></div>
              </div>
              <div class="card">
                <h2>Vault + 2FA &amp; AI Autofill Sandbox</h2>
                <p>Tap the purple <b>2FA</b> pill above or ask the isolated-world AI agent below to autofill.</p>
                <form onsubmit="event.preventDefault(); document.getElementById('btn').textContent='Verified in Isolated Container ✓';">
                  <input type="email" name="email" placeholder="Email / Username" autocomplete="username">
                  <input type="password" name="password" placeholder="Password" autocomplete="current-password">
                  <input type="text" name="otp" placeholder="6-Digit 2FA TOTP Code" inputmode="numeric">
                  <button id="btn" type="submit">Verify Isolated Sign-In</button>
                </form>
              </div>
              <script>
                document.getElementById('wd').textContent = String(navigator.webdriver) + ' (Clean)';
                document.getElementById('pf').textContent = navigator.platform + ' · Apple GPU';
                document.getElementById('ua').textContent = navigator.userAgent.replace(/^Mozilla\\/5\\.0 /, '');
              </script>
            </body>
            </html>
            """
            webView.loadHTMLString(html, baseURL: nil)
            return
        }
        if !trimmed.contains("://") {
            if trimmed.contains(".") && !trimmed.contains(" ") {
                trimmed = "https://" + trimmed
            } else {
                let q = trimmed.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? trimmed
                trimmed = "https://duckduckgo.com/?q=\(q)"
            }
        }
        guard let url = URL(string: trimmed) else { return }
        lastNavigationError = nil
        var req = URLRequest(url: url)
        req.setValue(SafariIdentityBuilder.acceptLanguageHeader(for: preferredLanguage), forHTTPHeaderField: "Accept-Language")
        webView.load(req)
        currentURLString = trimmed
    }

    func reload() {
        webView.reload()
    }

    func goBack() {
        if webView.canGoBack { webView.goBack() }
    }

    func goForward() {
        if webView.canGoForward { webView.goForward() }
    }

    func refreshCookieCount() async {
        let cookies = await webView.configuration.websiteDataStore.httpCookieStore.allCookies()
        self.cookieCount = cookies.count
    }

    func clearContainerStorage() async {
        let types = WKWebsiteDataStore.allWebsiteDataTypes()
        await webView.configuration.websiteDataStore.removeData(ofTypes: types, modifiedSince: .distantPast)
        await refreshCookieCount()
    }

    // MARK: - Isolated World (`WKContentWorld.defaultClient`) AI DOM Bridge

    func captureIsolatedSnapshot() async throws -> PageObservationSnapshot {
        let raw = try await webView.callAsyncJavaScript(
            SafariIdentityBuilder.isolatedWorldSnapshotScript,
            arguments: [:],
            in: nil,
            contentWorld: .defaultClient
        )
        guard let dict = raw as? [String: Any] else {
            return PageObservationSnapshot(url: currentURLString, title: pageTitle, bodyExcerpt: "", elements: [])
        }
        let data = try JSONSerialization.data(withJSONObject: dict)
        return try JSONDecoder().decode(PageObservationSnapshot.self, from: data)
    }

    func executeIsolatedAction(
        action: String,
        targetId: Int? = nil,
        text: String? = nil,
        submit: Bool = false,
        direction: String = "down",
        username: String = "",
        password: String = "",
        totp: String = "",
        focusCoordinate: CGPoint? = nil
    ) async throws -> String {
        if let pt = focusCoordinate {
            withAnimation(.spring(duration: 0.3)) {
                self.aiFocusPoint = pt
            }
        }
        defer {
            Task { @MainActor in
                try? await Task.sleep(for: .milliseconds(900))
                withAnimation(.easeOut(duration: 0.25)) {
                    self.aiFocusPoint = nil
                }
            }
        }

        let args: [String: Any] = [
            "action": action,
            "targetId": targetId ?? -1,
            "text": text ?? "",
            "submit": submit,
            "direction": direction,
            "username": username,
            "password": password,
            "totp": totp,
        ]
        let raw = try await webView.callAsyncJavaScript(
            SafariIdentityBuilder.isolatedWorldExecuteActionScript,
            arguments: args,
            in: nil,
            contentWorld: .defaultClient
        )
        if let dict = raw as? [String: Any] {
            if let ok = dict["ok"] as? Bool, !ok {
                throw NSError(
                    domain: "MoltskinIsolatedAction",
                    code: 1,
                    userInfo: [NSLocalizedDescriptionKey: (dict["error"] as? String) ?? "Action failed"]
                )
            }
            return (dict["detail"] as? String) ?? "Done"
        }
        return "Done"
    }

    // MARK: - WKNavigationDelegate & WKUIDelegate

    func webView(_ webView: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        isLoading = true
        lastNavigationError = nil
        syncNavState()
    }

    func webView(_ webView: WKWebView, didCommit navigation: WKNavigation!) {
        estimatedProgress = webView.estimatedProgress
        syncNavState()
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        isLoading = false
        estimatedProgress = 1.0
        syncNavState()
        Task { await refreshCookieCount() }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        isLoading = false
        lastNavigationError = error.localizedDescription
        syncNavState()
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        isLoading = false
        lastNavigationError = error.localizedDescription
        syncNavState()
    }

    func webView(
        _ webView: WKWebView,
        createWebViewWith configuration: WKWebViewConfiguration,
        for navigationAction: WKNavigationAction,
        windowFeatures: WKWindowFeatures
    ) -> WKWebView? {
        // Keep target="_blank" popups strictly inside the same isolated workspace container!
        if navigationAction.targetFrame == nil, let url = navigationAction.request.url {
            load(urlString: url.absoluteString)
        }
        return nil
    }

    private func syncNavState() {
        if let urlStr = webView.url?.absoluteString, !urlStr.isEmpty, urlStr != "about:blank" {
            currentURLString = urlStr
        }
        if let t = webView.title, !t.isEmpty {
            pageTitle = t
        }
        canGoBack = webView.canGoBack
        canGoForward = webView.canGoForward
    }
}

struct IsolatedWebViewRepresentable: UIViewRepresentable {
    let session: IsolatedWebSession

    func makeUIView(context: Context) -> UIView {
        let host = UIView(frame: .zero)
        host.backgroundColor = .systemBackground
        attachWebViewIfNeeded(to: host)
        return host
    }

    func updateUIView(_ uiView: UIView, context: Context) {
        attachWebViewIfNeeded(to: uiView)
    }

    private func attachWebViewIfNeeded(to host: UIView) {
        let wv = session.webView!
        guard wv.superview !== host else { return }
        wv.removeFromSuperview()
        wv.translatesAutoresizingMaskIntoConstraints = false
        host.addSubview(wv)
        NSLayoutConstraint.activate([
            wv.leadingAnchor.constraint(equalTo: host.leadingAnchor),
            wv.trailingAnchor.constraint(equalTo: host.trailingAnchor),
            wv.topAnchor.constraint(equalTo: host.topAnchor),
            wv.bottomAnchor.constraint(equalTo: host.bottomAnchor),
        ])
    }
}
