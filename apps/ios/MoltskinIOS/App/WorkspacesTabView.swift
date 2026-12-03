import MoltskinKit
import SwiftUI

struct WorkspacesTabView: View {
    @Bindable var store: AppStoreState
    @State private var showCreateSheet = false
    @State private var remoteTakeoverProfile: DesktopRemoteProfile?

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    summaryHeaderCard

                    // Local iOS 17+ Physical Sandboxes
                    VStack(alignment: .leading, spacing: 12) {
                        HStack {
                            Label(store.tr(.localSandboxes), systemImage: "iphone.gen3")
                                .font(.headline)
                            Spacer()
                            Text("\(store.workspaces.count)")
                                .font(.caption.weight(.semibold))
                                .padding(.horizontal, 8)
                                .padding(.vertical, 3)
                                .background(Color.blue.opacity(0.12), in: Capsule())
                                .foregroundStyle(.blue)
                        }

                        ForEach(store.workspaces) { ws in
                            WorkspaceCardView(store: store, workspace: ws)
                        }
                    }

                    // Paired Desktop Chromium Windows (when paired)
                    VStack(alignment: .leading, spacing: 12) {
                        HStack {
                            Label(store.tr(.remoteDesktopWindows), systemImage: "desktopcomputer")
                                .font(.headline)
                            Spacer()
                            Button {
                                Task { await store.syncDesktopStudio() }
                            } label: {
                                if store.isSyncingDesktop {
                                    ProgressView().controlSize(.small)
                                } else {
                                    Image(systemName: "arrow.clockwise")
                                        .font(.subheadline.weight(.semibold))
                                }
                            }
                        }

                        if store.remoteProfiles.isEmpty {
                            HStack(spacing: 12) {
                                Image(systemName: "qrcode.viewfinder")
                                    .font(.title2)
                                    .foregroundStyle(.secondary)
                                VStack(alignment: .leading, spacing: 3) {
                                    Text(store.tr(.desktopCompanion))
                                        .font(.subheadline.weight(.medium))
                                    Text(store.desktopStatusBanner ?? store.remoteConnection.serverURL)
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                        .lineLimit(2)
                                }
                                Spacer()
                                Button(store.tr(.pairNow)) {
                                    Task { await store.syncDesktopStudio() }
                                }
                                .buttonStyle(.bordered)
                                .controlSize(.small)
                            }
                            .padding(14)
                            .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
                        } else {
                            ForEach(store.remoteProfiles) { remote in
                                RemoteDesktopCardView(
                                    store: store,
                                    profile: remote,
                                    onTakeover: { remoteTakeoverProfile = remote }
                                )
                            }
                        }
                    }
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 12)
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("Moltskin")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        showCreateSheet = true
                    } label: {
                        Label(store.tr(.newWorkspace), systemImage: "plus.circle.fill")
                            .fontWeight(.semibold)
                    }
                }
            }
            .sheet(isPresented: $showCreateSheet) {
                CreateWorkspaceSheet(store: store)
            }
            .sheet(item: $remoteTakeoverProfile) { profile in
                RemoteViewportTakeoverSheet(store: store, profile: profile)
            }
        }
    }

    private var summaryHeaderCard: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 4) {
                    Text("Moltskin Studio · iOS")
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(.blue)
                    Text(store.tr(.workspacesSubtitle))
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                Spacer()
                Image(systemName: "checkmark.shield.fill")
                    .font(.title3)
                    .foregroundStyle(.green)
            }

            HStack(spacing: 10) {
                kpiPill(title: store.tr(.isolatedSandboxBadge), value: "\(store.workspaces.count)", color: .blue)
                kpiPill(title: store.tr(.tabProxies), value: "\(store.proxies.count)", color: .teal)
                kpiPill(title: store.tr(.vaultShort), value: "\(store.vaultItems.count)", color: .indigo)
            }
        }
        .padding(16)
        .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 18))
    }

    private func kpiPill(title: String, value: String, color: Color) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(value)
                .font(.headline.monospacedDigit())
                .foregroundStyle(color)
            Text(title)
                .font(.caption2)
                .foregroundStyle(.secondary)
                .lineLimit(1)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(color.opacity(0.08), in: RoundedRectangle(cornerRadius: 12))
    }
}

private struct WorkspaceCardView: View {
    @Bindable var store: AppStoreState
    let workspace: WorkspaceProfile
    @State private var isOpening = false

    var body: some View {
        let boundProxy = store.proxy(for: workspace)
        let activeSess = store.activeSessions[workspace.id]

        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 12) {
                ZStack {
                    RoundedRectangle(cornerRadius: 12)
                        .fill(Color.blue.opacity(0.12))
                        .frame(width: 42, height: 42)
                    Image(systemName: workspace.iconSymbol)
                        .font(.system(size: 18, weight: .semibold))
                        .foregroundStyle(.blue)
                }

                VStack(alignment: .leading, spacing: 3) {
                    HStack(spacing: 6) {
                        Text(workspace.name)
                            .font(.subheadline.weight(.semibold))
                            .lineLimit(1)
                        if activeSess != nil {
                            Circle()
                                .fill(.green)
                                .frame(width: 7, height: 7)
                        }
                    }

                    HStack(spacing: 6) {
                        Text("Store \(workspace.dataStoreIdentifier.uuidString.prefix(6))")
                            .font(.caption2.monospaced())
                            .padding(.horizontal, 6)
                            .padding(.vertical, 2)
                            .background(Color(.tertiarySystemFill), in: Capsule())
                        Text(workspace.preferredLanguage)
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                        if let sess = activeSess {
                            Text("· \(sess.cookieCount) Cookies")
                                .font(.caption2)
                                .foregroundStyle(.secondary)
                        }
                    }
                }

                Spacer()

                Menu {
                    Button(role: .destructive) {
                        Task { await store.deleteWorkspace(workspace.id) }
                    } label: {
                        Label("Delete Sandbox", systemImage: "trash")
                    }
                } label: {
                    Image(systemName: "ellipsis.circle")
                        .foregroundStyle(.secondary)
                }
            }

            Divider()

            HStack(spacing: 8) {
                if let px = boundProxy {
                    Text("\(px.flagEmoji) \(px.exitIP ?? px.host)")
                        .font(.caption.monospaced())
                        .foregroundStyle(.primary)
                        .lineLimit(1)
                } else {
                    Text("🌐 \(store.tr(.directSafariNative))")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }

                Spacer()

                Button {
                    guard !isOpening else { return }
                    isOpening = true
                    Task {
                        await store.openWorkspaceWithGate(workspace)
                        isOpening = false
                    }
                } label: {
                    HStack(spacing: 5) {
                        if isOpening {
                            ProgressView().controlSize(.mini)
                        } else {
                            Image(systemName: "arrow.up.forward.app.fill")
                        }
                        Text(store.tr(.openBrowser))
                            .fontWeight(.semibold)
                    }
                    .font(.caption)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 7)
                    .background(Color.blue, in: Capsule())
                    .foregroundStyle(.white)
                }
            }
        }
        .padding(14)
        .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
    }
}

private struct RemoteDesktopCardView: View {
    @Bindable var store: AppStoreState
    let profile: DesktopRemoteProfile
    let onTakeover: () -> Void
    @State private var busy = false

    var body: some View {
        HStack(spacing: 12) {
            Image(systemName: profile.isRunning ? "bolt.horizontal.circle.fill" : "desktopcomputer")
                .font(.title3)
                .foregroundStyle(profile.isRunning ? .green : .secondary)

            VStack(alignment: .leading, spacing: 3) {
                Text(profile.name)
                    .font(.subheadline.weight(.semibold))
                Text("\(profile.osFamily.uppercased()) · \(profile.browserLanguage) · \(profile.status)")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
            Spacer()

            if profile.isRunning {
                Button("Live") { onTakeover() }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.small)
            }

            Button(profile.isRunning ? "Stop" : "Start") {
                busy = true
                Task {
                    try? await DesktopCompanionClient.setProfileRunning(
                        serverURL: store.remoteConnection.serverURL,
                        token: store.desktopBearerToken,
                        profileID: profile.id,
                        launch: !profile.isRunning
                    )
                    await store.syncDesktopStudio()
                    busy = false
                }
            }
            .buttonStyle(.bordered)
            .controlSize(.small)
            .disabled(busy)
        }
        .padding(14)
        .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
    }
}

private struct CreateWorkspaceSheet: View {
    @Bindable var store: AppStoreState
    @Environment(\.dismiss) private var dismiss

    @State private var name = ""
    @State private var groupTag = "Social"
    @State private var selectedProxyID: UUID?
    @State private var language = "en-US"
    @State private var startURL = "https://checkip.amazonaws.com"
    @State private var webrtcPolicy: WebRTCLeakPolicy = .proxyOnly
    @State private var preflightGate = true
    @State private var selectedVaultID: UUID?
    @State private var persona = ""

    private let languages = ["en-US", "en-GB", "ja-JP", "ko-KR", "de-DE", "fr-FR", "es-ES", "pt-BR", "zh-CN", "zh-TW", "ar-SA"]

    var body: some View {
        NavigationStack {
            Form {
                Section("Workspace Identity") {
                    TextField("Workspace Name (e.g. X · US Creator)", text: $name)
                    TextField("Group Tag", text: $groupTag)
                    TextField("Initial URL", text: $startURL)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                }

                Section("iOS 17 Proxy & Network Isolation") {
                    Picker("Bound Proxy", selection: $selectedProxyID) {
                        Text("Direct Connection").tag(UUID?.none)
                        ForEach(store.proxies) { px in
                            Text("\(px.flagEmoji) \(px.name) (\(px.host):\(px.port))").tag(Optional(px.id))
                        }
                    }
                    .onChange(of: selectedProxyID) { _, newVal in
                        if let pid = newVal,
                           let px = store.proxies.first(where: { $0.id == pid }),
                           let cc = px.countryCode {
                            language = CountryFlag.defaultLocaleAndTimezone(for: cc).language
                        }
                    }

                    Picker("Accept-Language", selection: $language) {
                        ForEach(languages, id: \.self) { lg in
                            Text(lg).tag(lg)
                        }
                    }

                    Picker("WebRTC Guard", selection: $webrtcPolicy) {
                        Text("Proxy / Relay Only").tag(WebRTCLeakPolicy.proxyOnly)
                        Text("Strict Block").tag(WebRTCLeakPolicy.strictBlock)
                        Text("Standard").tag(WebRTCLeakPolicy.standard)
                    }

                    Toggle("Pre-Launch Exit-IP Fail-Closed Gate", isOn: $preflightGate)
                }

                Section("Vault & AI Persona") {
                    Picker("Bound Vault Account", selection: $selectedVaultID) {
                        Text("None").tag(UUID?.none)
                        ForEach(store.vaultItems) { item in
                            Text("\(item.title) (\(item.username))").tag(Optional(item.id))
                        }
                    }
                    TextField("AI Agent Persona (optional)", text: $persona, axis: .vertical)
                        .lineLimit(2...4)
                }
            }
            .navigationTitle(store.tr(.newWorkspace))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Create") {
                        let cleanName = name.trimmingCharacters(in: .whitespacesAndNewlines)
                        let ws = WorkspaceProfile(
                            name: cleanName.isEmpty ? "Workspace #\(store.workspaces.count + 1)" : cleanName,
                            groupTag: groupTag,
                            proxyID: selectedProxyID,
                            preferredLanguage: language,
                            webrtcPolicy: webrtcPolicy,
                            preflightIPGateEnabled: preflightGate,
                            vaultCredentialID: selectedVaultID,
                            tabs: [BrowserTabItem(title: "Start", urlString: startURL)],
                            personaPrompt: persona
                        )
                        store.addWorkspace(ws)
                        dismiss()
                    }
                    .fontWeight(.semibold)
                }
            }
        }
    }
}
