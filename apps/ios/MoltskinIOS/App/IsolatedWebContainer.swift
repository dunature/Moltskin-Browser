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

        let wv = WKWebView(frame: .zero, configuration: config)
        wv.customUserAgent = SafariIdentityBuilder.genuineMobileSafariUserAgent()
        wv.navigationDelegate = self
        wv.uiDelegate = self
        wv.allowsBackForwardNavigationGestures = true
        self.webView = wv

        if let initialTab = workspace.tabs.first(where: { $0.id == workspace.activeTabID }) ?? workspace.tabs.first {
            load(urlString: initialTab.urlString)
        }
        Task { await refreshCookieCount() }
    }

    func load(urlString: String) {
        var trimmed = urlString.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return }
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
        currentURLString = webView.url?.absoluteString ?? currentURLString
        pageTitle = webView.title ?? ""
        canGoBack = webView.canGoBack
        canGoForward = webView.canGoForward
    }
}

struct IsolatedWebViewRepresentable: UIViewRepresentable {
    let session: IsolatedWebSession

    func makeUIView(context: Context) -> WKWebView {
        session.webView
    }

    func updateUIView(_ uiView: WKWebView, context: Context) {}
}
