import MoltskinKit
import SwiftUI

struct WorkspacesTabView: View {
    @Bindable var store: AppStoreState
    @State private var searchText = ""
    @State private var selectedGroup: String = "ALL"
    @State private var showCreateSheet = false
    @State private var editingWorkspace: WorkspaceProfile?
    @State private var remoteTakeoverProfile: DesktopRemoteProfile?

    private var availableGroups: [String] {
        var seen = Set<String>()
        var result: [String] = []
        for ws in store.workspaces {
            let tag = ws.groupTag.trimmingCharacters(in: .whitespacesAndNewlines)
            if !tag.isEmpty && seen.insert(tag).inserted {
                result.append(tag)
            }
        }
        return result
    }

    private var filteredWorkspaces: [WorkspaceProfile] {
        store.workspaces.filter { ws in
            let groupOK = (selectedGroup == "ALL") || (ws.groupTag == selectedGroup)
            let q = searchText.trimmingCharacters(in: .whitespacesAndNewlines)
            let searchOK = q.isEmpty
                || ws.name.localizedCaseInsensitiveContains(q)
                || ws.groupTag.localizedCaseInsensitiveContains(q)
                || ws.preferredLanguage.localizedCaseInsensitiveContains(q)
            return groupOK && searchOK
        }
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 14) {
                    compactStatusStrip

                    // Group Filter Chips
                    if !availableGroups.isEmpty {
                        ScrollView(.horizontal, showsIndicators: false) {
                            HStack(spacing: 8) {
                                FilterChip(
                                    title: store.language == .zhCN ? "全部" : "All",
                                    count: store.workspaces.count,
                                    selected: selectedGroup == "ALL"
                                ) {
                                    selectedGroup = "ALL"
                                }
                                ForEach(availableGroups, id: \.self) { group in
                                    FilterChip(
                                        title: group,
                                        count: store.workspaces.filter { $0.groupTag == group }.count,
                                        selected: selectedGroup == group
                                    ) {
                                        selectedGroup = group
                                    }
                                }
                            }
                            .padding(.vertical, 2)
                        }
                    }

                    // Local Physical Sandboxes
                    VStack(alignment: .leading, spacing: 10) {
                        ForEach(filteredWorkspaces) { ws in
                            WorkspaceCardView(
                                store: store,
                                workspace: ws,
                                onEdit: { editingWorkspace = ws }
                            )
                        }
                    }

                    // Paired Desktop Chromium Windows
                    desktopCompanionSection
                        .padding(.top, 4)
                }
                .padding(.horizontal, 16)
                .padding(.top, 6)
                .padding(.bottom, 28)
            }
            .background(MoltskinTheme.canvas)
            .navigationTitle("Moltskin")
            .searchable(
                text: $searchText,
                placement: .navigationBarDrawer(displayMode: .automatic),
                prompt: Text(store.language == .zhCN ? "搜索工作区、分组或语言..." : "Search workspaces, groups, locales...")
            )
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        MoltskinHaptics.light()
                        showCreateSheet = true
                    } label: {
                        Image(systemName: "plus")
                            .font(.system(size: 15, weight: .bold))
                    }
                }
            }
            .sheet(isPresented: $showCreateSheet) {
                WorkspaceEditorSheet(store: store, existing: nil)
            }
            .sheet(item: $editingWorkspace) { ws in
                WorkspaceEditorSheet(store: store, existing: ws)
            }
            .sheet(item: $remoteTakeoverProfile) { profile in
                RemoteViewportTakeoverSheet(store: store, profile: profile)
            }
        }
    }

    private var compactStatusStrip: some View {
        HStack(spacing: 10) {
            HStack(spacing: 7) {
                StatusDot(color: store.activeSessions.isEmpty ? MoltskinTheme.brand : MoltskinTheme.success)
                Text(
                    store.language == .zhCN
                        ? "\(store.workspaces.count) 沙盒 · \(store.activeSessions.count) 运行中 · \(store.proxies.count) 代理"
                        : "\(store.workspaces.count) Sandboxes · \(store.activeSessions.count) Active · \(store.proxies.count) Proxies"
                )
                .font(.caption.weight(.medium))
                .foregroundStyle(.secondary)
                .lineLimit(1)
            }

            Spacer(minLength: 4)

            Button {
                MoltskinHaptics.light()
                store.selectedTab = 3
            } label: {
                HStack(spacing: 4) {
                    Image(systemName: store.remoteProfiles.isEmpty ? "desktopcomputer" : "bolt.horizontal.fill")
                        .font(.system(size: 10, weight: .semibold))
                    Text(
                        store.remoteProfiles.isEmpty
                            ? (store.language == .zhCN ? "远控未连" : "Offline")
                            : "\(store.remoteProfiles.count) PC"
                    )
                    .font(.caption2.weight(.semibold))
                }
                .padding(.horizontal, 9)
                .padding(.vertical, 5)
                .background(
                    store.remoteProfiles.isEmpty ? MoltskinTheme.subtleFill : MoltskinTheme.success.opacity(0.14),
                    in: Capsule()
                )
                .foregroundStyle(store.remoteProfiles.isEmpty ? .secondary : MoltskinTheme.success)
            }
            .buttonStyle(.plain)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 9)
        .background(MoltskinTheme.cardSurface, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: 14, style: .continuous)
                .strokeBorder(MoltskinTheme.hairline, lineWidth: 0.75)
        )
    }

    private var desktopCompanionSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text(store.tr(.remoteDesktopWindows))
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(.secondary)
                Spacer()
                Button {
                    MoltskinHaptics.light()
                    Task { await store.syncDesktopStudio() }
                } label: {
                    if store.isSyncingDesktop {
                        ProgressView().controlSize(.mini)
                    } else {
                        Image(systemName: "arrow.clockwise")
                            .font(.caption.weight(.semibold))
                            .foregroundStyle(MoltskinTheme.brand)
                    }
                }
            }
            .padding(.horizontal, 2)

            if store.remoteProfiles.isEmpty {
                SurfaceCard(cornerRadius: 16, padding: 13) {
                    HStack(spacing: 12) {
                        ZStack {
                            RoundedRectangle(cornerRadius: 10, style: .continuous)
                                .fill(MoltskinTheme.indigo.opacity(0.12))
                                .frame(width: 38, height: 38)
                            Image(systemName: "macbook.and.iphone")
                                .font(.system(size: 16, weight: .semibold))
                                .foregroundStyle(MoltskinTheme.indigo)
                        }
                        VStack(alignment: .leading, spacing: 2) {
                            Text(store.tr(.desktopCompanion))
                                .font(.subheadline.weight(.semibold))
                            Text(store.desktopStatusBanner ?? store.remoteConnection.serverURL)
                                .font(.caption)
                                .foregroundStyle(.secondary)
                                .lineLimit(1)
                        }
                        Spacer()
                        Button(store.tr(.pairNow)) {
                            MoltskinHaptics.light()
                            Task { await store.syncDesktopStudio() }
                        }
                        .font(.caption.weight(.semibold))
                        .padding(.horizontal, 11)
                        .padding(.vertical, 6)
                        .background(MoltskinTheme.brandSoft, in: Capsule())
                        .foregroundStyle(MoltskinTheme.brand)
                        .buttonStyle(.plain)
                    }
                }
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
}

private struct WorkspaceCardView: View {
    @Bindable var store: AppStoreState
    let workspace: WorkspaceProfile
    let onEdit: () -> Void
    @State private var isOpening = false

    private var accent: Color {
        MoltskinTheme.accentColor(for: workspace.accentHex)
    }

    var body: some View {
        let boundProxy = store.proxy(for: workspace)
        let activeSess = store.activeSessions[workspace.id]

        SurfaceCard(cornerRadius: 18, padding: 14) {
            VStack(alignment: .leading, spacing: 11) {
                HStack(spacing: 12) {
                    // Branded Squircle Icon with Active State
                    ZStack(alignment: .topTrailing) {
                        RoundedRectangle(cornerRadius: 12, style: .continuous)
                            .fill(accent.opacity(0.13))
                            .frame(width: 44, height: 44)
                            .overlay(
                                Image(systemName: workspace.iconSymbol)
                                    .font(.system(size: 18, weight: .semibold))
                                    .foregroundStyle(accent)
                            )
                        if activeSess != nil {
                            StatusDot(color: MoltskinTheme.success, size: 8)
                                .offset(x: 2, y: -2)
                        }
                    }

                    VStack(alignment: .leading, spacing: 4) {
                        HStack(spacing: 6) {
                            Text(workspace.name)
                                .font(.system(size: 15, weight: .semibold))
                                .lineLimit(1)
                            Spacer(minLength: 2)
                            Text(workspace.groupTag)
                                .font(.system(size: 10, weight: .semibold))
                                .padding(.horizontal, 7)
                                .padding(.vertical, 2)
                                .background(accent.opacity(0.10), in: Capsule())
                                .foregroundStyle(accent)
                        }

                        HStack(spacing: 6) {
                            Text("ID \(workspace.dataStoreIdentifier.uuidString.prefix(6))")
                                .font(.system(size: 11, weight: .medium, design: .monospaced))
                                .foregroundStyle(.secondary)
                            Text("·")
                                .foregroundStyle(.tertiary)
                            Text(workspace.preferredLanguage)
                                .font(.caption2.weight(.medium))
                                .foregroundStyle(.secondary)
                            Text("·")
                                .foregroundStyle(.tertiary)
                            Text("\(workspace.tabs.count) Tabs")
                                .font(.caption2)
                                .foregroundStyle(.secondary)
                            if let sess = activeSess, sess.cookieCount > 0 {
                                Text("· \(sess.cookieCount) 🍪")
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                }

                // Bottom Action & Network Strip
                HStack(spacing: 8) {
                    if let px = boundProxy {
                        HStack(spacing: 5) {
                            Text(px.flagEmoji)
                                .font(.caption)
                            Text(px.exitIP ?? px.host)
                                .font(.caption.monospaced())
                                .foregroundStyle(.primary)
                                .lineLimit(1)
                            if let ms = px.latencyMs {
                                Text("\(ms)ms")
                                    .font(.system(size: 10, weight: .semibold).monospacedDigit())
                                    .foregroundStyle(ms < 1200 ? MoltskinTheme.success : MoltskinTheme.warning)
                            }
                        }
                        .padding(.horizontal, 9)
                        .padding(.vertical, 5)
                        .background(MoltskinTheme.subtleFill, in: Capsule())
                    } else {
                        HStack(spacing: 5) {
                            Image(systemName: "safari.fill")
                                .font(.system(size: 11))
                                .foregroundStyle(MoltskinTheme.brand)
                            Text(store.tr(.directSafariNative))
                                .font(.caption2.weight(.medium))
                                .foregroundStyle(.secondary)
                                .lineLimit(1)
                        }
                        .padding(.horizontal, 9)
                        .padding(.vertical, 5)
                        .background(MoltskinTheme.subtleFill, in: Capsule())
                    }

                    Spacer()

                    Button {
                        onEdit()
                    } label: {
                        Image(systemName: "slider.horizontal.3")
                            .font(.system(size: 13, weight: .semibold))
                            .foregroundStyle(.secondary)
                            .frame(width: 32, height: 30)
                            .background(MoltskinTheme.subtleFill, in: Circle())
                    }
                    .buttonStyle(.plain)

                    Button {
                        launchWorkspace()
                    } label: {
                        HStack(spacing: 4) {
                            if isOpening {
                                ProgressView().controlSize(.mini).tint(.white)
                            } else {
                                Image(systemName: "arrow.up.right")
                                    .font(.system(size: 11, weight: .bold))
                            }
                            Text(store.tr(.openBrowser))
                                .font(.caption.weight(.semibold))
                        }
                        .padding(.horizontal, 13)
                        .padding(.vertical, 7)
                        .background(MoltskinTheme.brand, in: Capsule())
                        .foregroundStyle(.white)
                    }
                    .buttonStyle(.plain)
                }
            }
        }
        .contentShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
        .onTapGesture {
            launchWorkspace()
        }
        .contextMenu {
            Button { launchWorkspace() } label: {
                Label(store.tr(.openBrowser), systemImage: "safari")
            }
            Button { onEdit() } label: {
                Label(store.language == .zhCN ? "编辑工作区" : "Edit Workspace", systemImage: "pencil")
            }
            Button { store.duplicateWorkspace(workspace) } label: {
                Label(store.language == .zhCN ? "复制为新沙盒" : "Duplicate Sandbox", systemImage: "plus.square.on.square")
            }
            Divider()
            Button(role: .destructive) {
                Task { await store.deleteWorkspace(workspace.id) }
            } label: {
                Label(store.language == .zhCN ? "删除沙盒" : "Delete Sandbox", systemImage: "trash")
            }
        }
    }

    private func launchWorkspace() {
        guard !isOpening else { return }
        MoltskinHaptics.medium()
        isOpening = true
        Task {
            await store.openWorkspaceWithGate(workspace)
            isOpening = false
        }
    }
}

private struct RemoteDesktopCardView: View {
    @Bindable var store: AppStoreState
    let profile: DesktopRemoteProfile
    let onTakeover: () -> Void
    @State private var busy = false

    var body: some View {
        SurfaceCard(cornerRadius: 16, padding: 13) {
            HStack(spacing: 12) {
                ZStack {
                    RoundedRectangle(cornerRadius: 10, style: .continuous)
                        .fill((profile.isRunning ? MoltskinTheme.success : Color.secondary).opacity(0.12))
                        .frame(width: 38, height: 38)
                    Image(systemName: profile.isRunning ? "bolt.horizontal.fill" : "desktopcomputer")
                        .font(.system(size: 16, weight: .semibold))
                        .foregroundStyle(profile.isRunning ? MoltskinTheme.success : .secondary)
                }

                VStack(alignment: .leading, spacing: 2) {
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
        }
    }
}

private struct WorkspaceEditorSheet: View {
    @Bindable var store: AppStoreState
    let existing: WorkspaceProfile?
    @Environment(\.dismiss) private var dismiss

    @State private var name = ""
    @State private var groupTag = "Social"
    @State private var accentHex = "#2563EB"
    @State private var iconSymbol = "sparkles"
    @State private var selectedProxyID: UUID?
    @State private var language = "en-US"
    @State private var startURL = "moltskin://sandbox"
    @State private var webrtcPolicy: WebRTCLeakPolicy = .proxyOnly
    @State private var preflightGate = true
    @State private var selectedVaultID: UUID?
    @State private var persona = ""

    private let languages = ["en-US", "en-GB", "ja-JP", "ko-KR", "de-DE", "fr-FR", "es-ES", "pt-BR", "zh-CN", "zh-TW", "ar-SA", "fa-IR"]
    private let accents = ["#2563EB", "#0D9488", "#7C3AED", "#EA580C", "#E11D48"]
    private let icons = ["sparkles", "video.fill", "bag.fill", "globe", "bolt.fill", "briefcase.fill"]

    var body: some View {
        NavigationStack {
            Form {
                Section(store.language == .zhCN ? "身份与外观" : "Identity & Appearance") {
                    TextField(store.language == .zhCN ? "工作区名称（如 X · 美区创作者）" : "Workspace Name", text: $name)
                    TextField(store.language == .zhCN ? "分组标签" : "Group Tag", text: $groupTag)
                    if existing == nil {
                        TextField(store.language == .zhCN ? "初始网址" : "Initial URL", text: $startURL)
                            .keyboardType(.URL)
                            .textInputAutocapitalization(.never)
                    }
                    HStack(spacing: 12) {
                        ForEach(accents, id: \.self) { hex in
                            Circle()
                                .fill(MoltskinTheme.accentColor(for: hex))
                                .frame(width: 24, height: 24)
                                .overlay(
                                    Circle().stroke(Color.primary, lineWidth: accentHex == hex ? 2.5 : 0)
                                        .padding(-3)
                                )
                                .onTapGesture { accentHex = hex }
                        }
                        Spacer()
                        ForEach(icons, id: \.self) { sym in
                            Image(systemName: sym)
                                .font(.system(size: 13, weight: .semibold))
                                .frame(width: 28, height: 28)
                                .background(iconSymbol == sym ? MoltskinTheme.brandSoft : Color.clear, in: RoundedRectangle(cornerRadius: 7))
                                .foregroundStyle(iconSymbol == sym ? MoltskinTheme.brand : .secondary)
                                .onTapGesture { iconSymbol = sym }
                        }
                    }
                    .padding(.vertical, 4)
                }

                Section(store.language == .zhCN ? "iOS 17 网络与代理隔离" : "iOS 17 Proxy & Network Isolation") {
                    Picker(store.language == .zhCN ? "绑定代理 IP" : "Bound Proxy", selection: $selectedProxyID) {
                        Text(store.language == .zhCN ? "本机直连" : "Direct Connection").tag(UUID?.none)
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

                    Picker(store.language == .zhCN ? "WebRTC 防漏策略" : "WebRTC Guard", selection: $webrtcPolicy) {
                        Text(store.language == .zhCN ? "仅代理中继 (推荐)" : "Proxy / Relay Only").tag(WebRTCLeakPolicy.proxyOnly)
                        Text(store.language == .zhCN ? "严格拦截" : "Strict Block").tag(WebRTCLeakPolicy.strictBlock)
                        Text(store.language == .zhCN ? "标准" : "Standard").tag(WebRTCLeakPolicy.standard)
                    }

                    Toggle(store.language == .zhCN ? "启动前出口 IP 熔断门禁" : "Pre-Launch Exit-IP Gate", isOn: $preflightGate)
                }

                Section(store.language == .zhCN ? "密钥库与 AI 角色" : "Vault & AI Persona") {
                    Picker(store.language == .zhCN ? "绑定账号/2FA" : "Bound Vault Account", selection: $selectedVaultID) {
                        Text(store.language == .zhCN ? "无" : "None").tag(UUID?.none)
                        ForEach(store.vaultItems) { item in
                            Text("\(item.title) (\(item.username))").tag(Optional(item.id))
                        }
                    }
                    TextField(store.language == .zhCN ? "AI 控窗人设提示词（选填）" : "AI Persona Prompt (optional)", text: $persona, axis: .vertical)
                        .lineLimit(2...4)
                }
            }
            .navigationTitle(existing == nil ? store.tr(.newWorkspace) : (store.language == .zhCN ? "编辑工作区" : "Edit Workspace"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(store.language == .zhCN ? "取消" : "Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(existing == nil ? (store.language == .zhCN ? "创建" : "Create") : (store.language == .zhCN ? "保存" : "Save")) {
                        let cleanName = name.trimmingCharacters(in: .whitespacesAndNewlines)
                        if var edited = existing {
                            edited.name = cleanName.isEmpty ? edited.name : cleanName
                            edited.groupTag = groupTag
                            edited.accentHex = accentHex
                            edited.iconSymbol = iconSymbol
                            edited.proxyID = selectedProxyID
                            edited.preferredLanguage = language
                            edited.webrtcPolicy = webrtcPolicy
                            edited.preflightIPGateEnabled = preflightGate
                            edited.vaultCredentialID = selectedVaultID
                            edited.personaPrompt = persona
                            store.updateWorkspace(edited)
                        } else {
                            let ws = WorkspaceProfile(
                                name: cleanName.isEmpty ? "Workspace #\(store.workspaces.count + 1)" : cleanName,
                                groupTag: groupTag,
                                iconSymbol: iconSymbol,
                                accentHex: accentHex,
                                proxyID: selectedProxyID,
                                preferredLanguage: language,
                                webrtcPolicy: webrtcPolicy,
                                preflightIPGateEnabled: preflightGate,
                                vaultCredentialID: selectedVaultID,
                                tabs: [BrowserTabItem(title: "Start", urlString: startURL)],
                                personaPrompt: persona
                            )
                            store.addWorkspace(ws)
                        }
                        MoltskinHaptics.success()
                        dismiss()
                    }
                    .fontWeight(.semibold)
                }
            }
            .onAppear {
                if let ws = existing {
                    name = ws.name
                    groupTag = ws.groupTag
                    accentHex = ws.accentHex
                    iconSymbol = ws.iconSymbol
                    selectedProxyID = ws.proxyID
                    language = ws.preferredLanguage
                    webrtcPolicy = ws.webrtcPolicy
                    preflightGate = ws.preflightIPGateEnabled
                    selectedVaultID = ws.vaultCredentialID
                    persona = ws.personaPrompt
                }
            }
        }
    }
}
