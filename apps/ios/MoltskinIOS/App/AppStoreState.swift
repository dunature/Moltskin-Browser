import Foundation
import MoltskinKit
import Observation
import SwiftUI
import WebKit

struct PendingAgentApproval: Identifiable {
    let id = UUID()
    let workspaceID: UUID
    let action: PlannedBrowserAction
    let elementCoordinate: CGPoint?
}

@Observable
@MainActor
final class AppStoreState {
    var workspaces: [WorkspaceProfile] = []
    var proxies: [ProxyConfigItem] = []
    var vaultItems: [VaultCredential] = []
    var agentSteps: [AgentExecutionStep] = []
    var agentSettings: AgentModelSettings = AgentModelSettings()
    var remoteConnection: RemoteDesktopConnection = RemoteDesktopConnection()
    var remoteProfiles: [DesktopRemoteProfile] = []
    var remoteMemoryPool: DesktopMemoryPoolStatus?
    var language: AppLanguage = .zhCN
    var appearanceMode: Int = 0 // 0 = System, 1 = Light, 2 = Dark

    var activeSessions: [UUID: IsolatedWebSession] = [:]
    var selectedTab: Int = 0
    var presentedWorkspaceID: UUID?
    var isAgentRunning: Bool = false
    var pendingApproval: PendingAgentApproval?
    var preflightAlertMessage: String?
    var isCheckingProxies: Bool = false
    var isSyncingDesktop: Bool = false
    var desktopStatusBanner: String?

    private var approvalContinuation: CheckedContinuation<Bool, Never>?
    private let stateFileURL: URL
    private let masterKey: String

    init() {
        let fm = FileManager.default
        let baseDir = (try? fm.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true))
            ?? fm.temporaryDirectory
        let dir = baseDir.appendingPathComponent("MoltskinIOS", isDirectory: true)
        try? fm.createDirectory(at: dir, withIntermediateDirectories: true)
        self.stateFileURL = dir.appendingPathComponent("studio_state.json")
        self.masterKey = KeychainVaultStore.loadOrCreateMasterKey()
        loadOrSeedDefaultState()
        applyLaunchArguments()
    }

    private func applyLaunchArguments() {
        let args = CommandLine.arguments
        var idx = 1
        while idx < args.count {
            let flag = args[idx]
            let next = (idx + 1 < args.count) ? args[idx + 1] : ""
            switch flag {
            case "--lang" where !next.isEmpty:
                if let matched = AppLanguage.allCases.first(where: { $0.rawValue.lowercased() == next.lowercased() }) {
                    language = matched
                }
                idx += 2
            case "--tab" where !next.isEmpty:
                switch next.lowercased() {
                case "0", "workspaces": selectedTab = 0
                case "1", "agent": selectedTab = 1
                case "2", "proxies": selectedTab = 2
                case "3", "studio", "vault": selectedTab = 3
                default: break
                }
                idx += 2
            case "--open-workspace" where !next.isEmpty:
                if let wIdx = Int(next), workspaces.indices.contains(wIdx) {
                    let ws = workspaces[wIdx]
                    Task { @MainActor in
                        try? await Task.sleep(for: .milliseconds(250))
                        await openWorkspaceWithGate(ws)
                    }
                }
                idx += 2
            default:
                idx += 1
            }
        }
    }

    // MARK: - Localization Helper

    func tr(_ key: L10nKey) -> String {
        LocalizationCatalog.tr(key, lang: language)
    }

    // MARK: - Persistence

    private struct PersistedSnapshot: Codable {
        var workspaces: [WorkspaceProfile]
        var proxies: [ProxyConfigItem]
        var vaultItems: [VaultCredential]
        var agentSteps: [AgentExecutionStep]
        var agentSettings: AgentModelSettings
        var remoteConnection: RemoteDesktopConnection
        var language: AppLanguage
    }

    func save() {
        let snap = PersistedSnapshot(
            workspaces: workspaces,
            proxies: proxies,
            vaultItems: vaultItems,
            agentSteps: Array(agentSteps.suffix(80)),
            agentSettings: agentSettings,
            remoteConnection: remoteConnection,
            language: language
        )
        if let data = try? JSONEncoder().encode(snap) {
            try? data.write(to: stateFileURL, options: .atomic)
        }
    }

    private func loadOrSeedDefaultState() {
        if let data = try? Data(contentsOf: stateFileURL),
           let decoded = try? JSONDecoder().decode(PersistedSnapshot.self, from: data) {
            self.workspaces = decoded.workspaces
            self.proxies = decoded.proxies
            self.vaultItems = decoded.vaultItems
            self.agentSteps = decoded.agentSteps
            self.agentSettings = decoded.agentSettings
            self.remoteConnection = decoded.remoteConnection
            self.language = decoded.language
            return
        }

        // Seed clean, authentic starter workspaces demonstrating physical container isolation
        let vaultDemoPass = (try? FernetCipher.encrypt("DemoPass#2026", key: masterKey)) ?? ""
        let vaultDemoTOTP = try? FernetCipher.encrypt("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", key: masterKey)
        let demoVault = VaultCredential(
            title: "Creator Main Account",
            domain: "example.com",
            username: "creator.us@moltskin.org",
            encryptedPassword: vaultDemoPass,
            encryptedTOTPSecret: vaultDemoTOTP,
            notes: "Bound to Workspace #1 with RFC 6238 TOTP"
        )

        let ws1 = WorkspaceProfile(
            name: "AI Research · US Clean",
            groupTag: "AI Web",
            iconSymbol: "sparkles",
            accentHex: "#2563EB",
            preferredLanguage: "en-US",
            timezoneIdentifier: "America/New_York",
            webrtcPolicy: .proxyOnly,
            preflightIPGateEnabled: true,
            vaultCredentialID: demoVault.id,
            tabs: [
                BrowserTabItem(title: "Sandbox Check", urlString: "moltskin://sandbox"),
                BrowserTabItem(title: "Example", urlString: "https://example.com"),
            ],
            personaPrompt: "Research assistant focused on concise technical synthesis."
        )
        let ws2 = WorkspaceProfile(
            name: "TikTok · Tokyo Creator",
            groupTag: "Social",
            iconSymbol: "video.fill",
            accentHex: "#0D9488",
            preferredLanguage: "ja-JP",
            timezoneIdentifier: "Asia/Tokyo",
            webrtcPolicy: .proxyOnly,
            preflightIPGateEnabled: true,
            tabs: [
                BrowserTabItem(title: "Example JP", urlString: "https://example.com"),
            ],
            personaPrompt: "Japanese creator operations workspace."
        )
        let ws3 = WorkspaceProfile(
            name: "Amazon · UK Storefront",
            groupTag: "E-Commerce",
            iconSymbol: "bag.fill",
            accentHex: "#7C3AED",
            preferredLanguage: "en-GB",
            timezoneIdentifier: "Europe/London",
            webrtcPolicy: .strictBlock,
            preflightIPGateEnabled: true,
            tabs: [
                BrowserTabItem(title: "Store Check", urlString: "https://example.org"),
            ],
            personaPrompt: "Strict 1-Store-1-IP e-commerce workspace."
        )

        self.vaultItems = [demoVault]
        self.workspaces = [ws1, ws2, ws3]
        save()
    }

    // MARK: - Keychain Secrets

    var llmAPIKey: String {
        get { KeychainVaultStore.readString(account: "llm-api-key") ?? "" }
        set { KeychainVaultStore.saveString(newValue, account: "llm-api-key") }
    }

    var desktopBearerToken: String {
        get { KeychainVaultStore.readString(account: "desktop-bearer-token") ?? "" }
        set { KeychainVaultStore.saveString(newValue, account: "desktop-bearer-token") }
    }

    func encryptSecret(_ plain: String) -> String {
        (try? FernetCipher.encrypt(plain, key: masterKey)) ?? ""
    }

    func decryptSecret(_ stored: String?) -> String {
        guard let stored, !stored.isEmpty else { return "" }
        return (try? FernetCipher.decrypt(stored, key: masterKey)) ?? ""
    }

    // MARK: - Workspace & Proxy Isolation Lifecycle

    func proxy(for workspace: WorkspaceProfile) -> ProxyConfigItem? {
        guard let pid = workspace.proxyID else { return nil }
        return proxies.first(where: { $0.id == pid })
    }

    func session(for workspace: WorkspaceProfile) -> IsolatedWebSession {
        if let existing = activeSessions[workspace.id] {
            return existing
        }
        let created = IsolatedWebSession(workspace: workspace, proxy: proxy(for: workspace))
        activeSessions[workspace.id] = created
        return created
    }

    /// Runs the pre-launch Exit-IP Fail-Closed Gate when a proxy is bound before opening the browser sheet.
    func openWorkspaceWithGate(_ workspace: WorkspaceProfile) async {
        if let boundProxy = proxy(for: workspace), workspace.preflightIPGateEnabled {
            do {
                let probe = try await ProxyBridgeFactory.verifyExitIP(for: boundProxy)
                updateProxyProbeResult(proxyID: boundProxy.id, result: probe)
                if let idx = workspaces.firstIndex(where: { $0.id == workspace.id }) {
                    workspaces[idx].lastVerifiedIP = probe.exitIP
                    workspaces[idx].lastVerifiedCountry = probe.countryCode ?? boundProxy.countryCode
                    workspaces[idx].lastOpenedAt = Date()
                    save()
                }
            } catch {
                preflightAlertMessage = "\(boundProxy.name) (\(boundProxy.endpointSummary))\n\(error.localizedDescription)"
                return
            }
        } else if let idx = workspaces.firstIndex(where: { $0.id == workspace.id }) {
            workspaces[idx].lastOpenedAt = Date()
            save()
        }
        _ = session(for: workspace)
        presentedWorkspaceID = workspace.id
    }

    func addWorkspace(_ workspace: WorkspaceProfile) {
        workspaces.insert(workspace, at: 0)
        save()
    }

    func updateWorkspace(_ updated: WorkspaceProfile) {
        if let idx = workspaces.firstIndex(where: { $0.id == updated.id }) {
            workspaces[idx] = updated
            if let sess = activeSessions[updated.id] {
                sess.rebuildWebView(workspace: updated, proxy: proxy(for: updated))
            }
            save()
        }
    }

    func duplicateWorkspace(_ source: WorkspaceProfile) {
        var copy = source
        copy.id = UUID()
        copy.dataStoreIdentifier = UUID()
        copy.name = "\(source.name) Copy"
        workspaces.insert(copy, at: 0)
        save()
    }

    func deleteWorkspace(_ id: UUID) async {
        if let sess = activeSessions.removeValue(forKey: id) {
            await sess.clearContainerStorage()
        }
        if let ws = workspaces.first(where: { $0.id == id }) {
            try? await WKWebsiteDataStore.remove(forIdentifier: ws.dataStoreIdentifier)
        }
        workspaces.removeAll { $0.id == id }
        save()
    }

    func addNewTab(in workspaceID: UUID, urlString: String = "https://en.m.wikipedia.org") {
        guard let idx = workspaces.firstIndex(where: { $0.id == workspaceID }) else { return }
        let tab = BrowserTabItem(title: "Tab \(workspaces[idx].tabs.count + 1)", urlString: urlString)
        workspaces[idx].tabs.append(tab)
        workspaces[idx].activeTabID = tab.id
        save()
        activeSessions[workspaceID]?.load(urlString: urlString)
    }

    func selectTab(in workspaceID: UUID, tabID: UUID) {
        guard let idx = workspaces.firstIndex(where: { $0.id == workspaceID }),
              let tab = workspaces[idx].tabs.first(where: { $0.id == tabID }) else { return }
        workspaces[idx].activeTabID = tabID
        save()
        activeSessions[workspaceID]?.load(urlString: tab.urlString)
    }

    func closeTab(in workspaceID: UUID, tabID: UUID) {
        guard let idx = workspaces.firstIndex(where: { $0.id == workspaceID }),
              workspaces[idx].tabs.count > 1 else { return }
        workspaces[idx].tabs.removeAll { $0.id == tabID }
        if workspaces[idx].activeTabID == tabID, let next = workspaces[idx].tabs.first {
            workspaces[idx].activeTabID = next.id
            activeSessions[workspaceID]?.load(urlString: next.urlString)
        }
        save()
    }

    func syncCurrentTabMetadata(workspaceID: UUID, url: String, title: String) {
        guard let idx = workspaces.firstIndex(where: { $0.id == workspaceID }),
              let activeID = workspaces[idx].activeTabID,
              let tIdx = workspaces[idx].tabs.firstIndex(where: { $0.id == activeID }) else { return }
        if !url.isEmpty { workspaces[idx].tabs[tIdx].urlString = url }
        if !title.isEmpty { workspaces[idx].tabs[tIdx].title = title }
        workspaces[idx].tabs[tIdx].lastVisitedAt = Date()
        save()
    }

    // MARK: - Proxies

    func importProxies(from rawSnippet: String) throws -> Int {
        let parsed = try SmartProxyParser.parseBulk(rawSnippet)
        proxies.insert(contentsOf: parsed, at: 0)
        save()
        return parsed.count
    }

    func checkAllProxiesConcurrently() async {
        guard !proxies.isEmpty, !isCheckingProxies else { return }
        isCheckingProxies = true
        defer { isCheckingProxies = false; save() }

        let snapshot = proxies
        await withTaskGroup(of: (UUID, Result<ProxyExitCheckResult, Error>).self) { group in
            for item in snapshot {
                group.addTask {
                    do {
                        let res = try await ProxyBridgeFactory.verifyExitIP(for: item)
                        return (item.id, .success(res))
                    } catch {
                        return (item.id, .failure(error))
                    }
                }
            }
            for await (id, outcome) in group {
                switch outcome {
                case .success(let res):
                    updateProxyProbeResult(proxyID: id, result: res)
                case .failure:
                    if let idx = proxies.firstIndex(where: { $0.id == id }) {
                        proxies[idx].status = .failed
                    }
                }
            }
        }
    }

    private func updateProxyProbeResult(proxyID: UUID, result: ProxyExitCheckResult) {
        guard let idx = proxies.firstIndex(where: { $0.id == proxyID }) else { return }
        proxies[idx].exitIP = result.exitIP
        if let cc = result.countryCode, !cc.isEmpty { proxies[idx].countryCode = cc }
        if let tz = result.timezone, !tz.isEmpty { proxies[idx].timezone = tz }
        proxies[idx].latencyMs = result.latencyMs
        proxies[idx].status = result.latencyMs > 1200 ? .slow : .ok
    }

    // MARK: - Vault + Live 2FA Autofill

    func autofillWorkspace(_ workspace: WorkspaceProfile) async -> String {
        let sess = session(for: workspace)
        let cred = vaultItems.first(where: { $0.id == workspace.vaultCredentialID })
            ?? vaultItems.first(where: { $0.boundWorkspaceID == workspace.id })
            ?? vaultItems.first
        guard let cred else { return "No Vault credential configured" }
        let password = decryptSecret(cred.encryptedPassword)
        let totpSecret = decryptSecret(cred.encryptedTOTPSecret)
        let code = totpSecret.isEmpty ? "" : (TOTPGenerator.generate(secretOrURI: totpSecret)?.code ?? "")
        do {
            return try await sess.executeIsolatedAction(
                action: "autofill",
                username: cred.username,
                password: password,
                totp: code
            )
        } catch {
            return error.localizedDescription
        }
    }

    // MARK: - Native Isolated-World AI Browser Agent

    func runBrowserAgent(prompt: String, targetWorkspaceID: UUID) async {
        let cleanPrompt = prompt.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cleanPrompt.isEmpty, !isAgentRunning,
              let workspace = workspaces.first(where: { $0.id == targetWorkspaceID }) else { return }

        isAgentRunning = true
        defer {
            isAgentRunning = false
            pendingApproval = nil
            save()
        }

        let sess = session(for: workspace)
        appendAgentStep(workspace: workspace, kind: .userInstruction, summary: cleanPrompt)

        var history: [String] = []
        let maxIterations = max(1, min(agentSettings.maxSteps, 10))

        for _ in 0..<maxIterations {
            do {
                let obs = try await sess.captureIsolatedSnapshot()
                appendAgentStep(
                    workspace: workspace,
                    kind: .observation,
                    summary: obs.title.isEmpty ? obs.url : obs.title,
                    detail: "\(obs.elements.count) interactive elements in isolated world"
                )

                let planned = try await BrowserAgentPlanner.planNextAction(
                    goal: cleanPrompt,
                    persona: workspace.personaPrompt,
                    observation: obs,
                    history: history,
                    settings: agentSettings,
                    apiKey: llmAPIKey
                )

                if planned.action == .finish {
                    appendAgentStep(workspace: workspace, kind: .result, summary: planned.text ?? planned.thought, detail: planned.thought)
                    break
                }

                let coord: CGPoint? = {
                    if let tid = planned.targetId, let el = obs.elements.first(where: { $0.id == tid }) {
                        return CGPoint(x: el.x, y: el.y)
                    }
                    return nil
                }()

                if planned.requiresHumanApproval {
                    appendAgentStep(workspace: workspace, kind: .approvalRequired, summary: planned.thought)
                    let approved = await waitForHumanApproval(workspaceID: workspace.id, action: planned, coord: coord)
                    if !approved {
                        appendAgentStep(workspace: workspace, kind: .error, summary: "Action cancelled by user")
                        break
                    }
                }

                switch planned.action {
                case .navigate:
                    let url = planned.url ?? "https://example.com"
                    sess.load(urlString: url)
                    history.append("navigate(\(url))")
                    appendAgentStep(workspace: workspace, kind: .action, summary: "Navigate → \(url)", detail: planned.thought)
                    try? await Task.sleep(for: .milliseconds(1200))
                case .click:
                    let detail = try await sess.executeIsolatedAction(
                        action: "click",
                        targetId: planned.targetId,
                        focusCoordinate: coord
                    )
                    history.append("click(#\(planned.targetId ?? 0))")
                    appendAgentStep(workspace: workspace, kind: .action, summary: detail, detail: planned.thought)
                    try? await Task.sleep(for: .milliseconds(900))
                case .type:
                    let detail = try await sess.executeIsolatedAction(
                        action: "type",
                        targetId: planned.targetId,
                        text: planned.text,
                        submit: planned.submit ?? false,
                        focusCoordinate: coord
                    )
                    history.append("type(#\(planned.targetId ?? 0))")
                    appendAgentStep(workspace: workspace, kind: .action, summary: detail, detail: planned.thought)
                    try? await Task.sleep(for: .milliseconds(900))
                case .scroll:
                    let dir = planned.direction ?? "down"
                    let detail = try await sess.executeIsolatedAction(action: "scroll", direction: dir)
                    history.append("scroll(\(dir))")
                    appendAgentStep(workspace: workspace, kind: .action, summary: detail, detail: planned.thought)
                    try? await Task.sleep(for: .milliseconds(600))
                case .autofill:
                    let detail = await autofillWorkspace(workspace)
                    history.append("autofill")
                    appendAgentStep(workspace: workspace, kind: .action, summary: detail, detail: planned.thought)
                    break
                case .finish:
                    break
                }

                // If running in zero-key heuristic mode, finish cleanly after executing the primary command
                if llmAPIKey.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                    appendAgentStep(workspace: workspace, kind: .result, summary: planned.thought)
                    break
                }
            } catch {
                appendAgentStep(workspace: workspace, kind: .error, summary: error.localizedDescription)
                break
            }
        }
    }

    func resolvePendingApproval(_ approved: Bool) {
        pendingApproval = nil
        approvalContinuation?.resume(returning: approved)
        approvalContinuation = nil
    }

    private func waitForHumanApproval(workspaceID: UUID, action: PlannedBrowserAction, coord: CGPoint?) async -> Bool {
        await withCheckedContinuation { cont in
            self.approvalContinuation = cont
            self.pendingApproval = PendingAgentApproval(workspaceID: workspaceID, action: action, elementCoordinate: coord)
        }
    }

    private func appendAgentStep(workspace: WorkspaceProfile, kind: AgentExecutionStep.StepKind, summary: String, detail: String? = nil) {
        agentSteps.append(
            AgentExecutionStep(
                workspaceID: workspace.id,
                workspaceName: workspace.name,
                kind: kind,
                summary: summary,
                detail: detail
            )
        )
    }

    // MARK: - Desktop Companion Pairing & Remote Control

    func handleIncomingURL(_ url: URL) {
        if let parsed = DesktopCompanionClient.parsePairingPayload(url.absoluteString) {
            remoteConnection.serverURL = parsed.serverURL
            desktopBearerToken = parsed.token
            selectedTab = 3
            save()
            Task { await syncDesktopStudio() }
            return
        }
        guard url.scheme?.lowercased() == "moltskin" else { return }
        let host = (url.host ?? "").lowercased()
        let sub = url.pathComponents.dropFirst().first ?? ""
        switch host {
        case "tab":
            presentedWorkspaceID = nil
            switch sub.lowercased() {
            case "workspaces", "0": selectedTab = 0
            case "agent", "1": selectedTab = 1
            case "proxies", "2": selectedTab = 2
            case "studio", "vault", "3": selectedTab = 3
            default: break
            }
        case "open":
            if let idx = Int(sub), workspaces.indices.contains(idx) {
                let ws = workspaces[idx]
                Task { await openWorkspaceWithGate(ws) }
            } else if let uid = UUID(uuidString: sub),
                      let ws = workspaces.first(where: { $0.id == uid }) {
                Task { await openWorkspaceWithGate(ws) }
            }
        case "close":
            presentedWorkspaceID = nil
        case "lang":
            if let matched = AppLanguage.allCases.first(where: { $0.rawValue.lowercased() == sub.lowercased() }) {
                language = matched
                save()
            }
        default:
            break
        }
    }

    func syncDesktopStudio() async {
        guard !isSyncingDesktop else { return }
        isSyncingDesktop = true
        defer { isSyncingDesktop = false }
        let base = remoteConnection.serverURL
        let tok = desktopBearerToken
        do {
            let ver = try await DesktopCompanionClient.checkHealth(serverURL: base)
            remoteConnection.lastConnectedVersion = ver
            remoteConnection.lastSyncedAt = Date()
            if !tok.isEmpty {
                remoteProfiles = try await DesktopCompanionClient.fetchProfiles(serverURL: base, token: tok)
                remoteMemoryPool = try? await DesktopCompanionClient.fetchMemoryPool(serverURL: base, token: tok)
                desktopStatusBanner = "Moltskin Desktop v\(ver) · \(remoteProfiles.count) profiles"
            } else {
                desktopStatusBanner = "Desktop reachable (v\(ver)) — enter Bearer token to load windows"
            }
            save()
        } catch {
            desktopStatusBanner = error.localizedDescription
        }
    }
}
