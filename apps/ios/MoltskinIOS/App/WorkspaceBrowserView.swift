import MoltskinKit
import SwiftUI

struct WorkspaceBrowserView: View {
    @Bindable var store: AppStoreState
    let workspaceID: UUID

    @Environment(\.dismiss) private var dismiss
    @State private var addressInput: String = ""
    @State private var agentPrompt: String = ""
    @State private var showAgentDrawer: Bool = false
    @State private var showTabSheet: Bool = false
    @State private var toastMessage: String?

    private var workspace: WorkspaceProfile? {
        store.workspaces.first(where: { $0.id == workspaceID })
    }

    var body: some View {
        if let ws = workspace {
            let sess = store.session(for: ws)
            let boundProxy = store.proxy(for: ws)
            let accent = MoltskinTheme.accentColor(for: ws.accentHex)

            VStack(spacing: 0) {
                // 1. Slim Top Isolation Bar (gives 85%+ screen real estate back to the webpage)
                HStack(spacing: 8) {
                    Button {
                        MoltskinHaptics.light()
                        store.syncCurrentTabMetadata(workspaceID: ws.id, url: sess.currentURLString, title: sess.pageTitle)
                        dismiss()
                    } label: {
                        Image(systemName: "chevron.down")
                            .font(.system(size: 13, weight: .bold))
                            .foregroundStyle(.secondary)
                            .frame(width: 30, height: 30)
                            .background(MoltskinTheme.subtleFill, in: Circle())
                    }
                    .buttonStyle(.plain)

                    HStack(spacing: 6) {
                        StatusDot(color: accent, size: 7)
                        Text(ws.name)
                            .font(.caption.weight(.semibold))
                            .lineLimit(1)
                        Text(boundProxy.map { "\($0.flagEmoji) \($0.exitIP ?? $0.host)" } ?? "ID \(ws.dataStoreIdentifier.uuidString.prefix(4))")
                            .font(.system(size: 10, weight: .medium, design: .monospaced))
                            .padding(.horizontal, 6)
                            .padding(.vertical, 2)
                            .background(accent.opacity(0.11), in: Capsule())
                            .foregroundStyle(accent)
                    }

                    Spacer(minLength: 4)

                    // 1-Tap Vault + Live 2FA Autofill
                    Button {
                        MoltskinHaptics.medium()
                        Task {
                            let msg = await store.autofillWorkspace(ws)
                            showToast(msg)
                        }
                    } label: {
                        HStack(spacing: 4) {
                            Image(systemName: "key.fill")
                                .font(.system(size: 10, weight: .semibold))
                            Text("2FA")
                                .font(.caption2.weight(.bold))
                        }
                        .padding(.horizontal, 9)
                        .padding(.vertical, 5)
                        .background(MoltskinTheme.indigo.opacity(0.13), in: Capsule())
                        .foregroundStyle(MoltskinTheme.indigo)
                    }
                    .buttonStyle(.plain)
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 7)
                .background(.bar)
                .overlay(alignment: .bottom) {
                    if sess.isLoading {
                        ProgressView(value: max(0.08, sess.estimatedProgress))
                            .tint(accent)
                            .scaleEffect(x: 1, y: 0.6, anchor: .bottom)
                    } else {
                        Divider().opacity(0.5)
                    }
                }

                // 2. Full-Bleed Isolated WKWebView + Subtle Overlays
                ZStack(alignment: .bottom) {
                    IsolatedWebViewRepresentable(session: sess)
                        .overlay {
                            if store.isAgentRunning {
                                Rectangle()
                                    .strokeBorder(
                                        LinearGradient(colors: [MoltskinTheme.brand, MoltskinTheme.teal, MoltskinTheme.indigo], startPoint: .topLeading, endPoint: .bottomTrailing),
                                        lineWidth: 2.5
                                    )
                                    .allowsHitTesting(false)
                            }
                        }
                        .overlay(alignment: .topLeading) {
                            if let pt = sess.aiFocusPoint {
                                ZStack {
                                    Circle()
                                        .fill(MoltskinTheme.brand.opacity(0.22))
                                        .frame(width: 44, height: 44)
                                    Circle()
                                        .stroke(MoltskinTheme.brand, lineWidth: 2.5)
                                        .frame(width: 26, height: 26)
                                }
                                .position(x: pt.x, y: pt.y)
                                .allowsHitTesting(false)
                            }
                        }

                    VStack(spacing: 8) {
                        if let err = sess.lastNavigationError {
                            Text(err)
                                .font(.caption)
                                .padding(.horizontal, 12)
                                .padding(.vertical, 7)
                                .background(.ultraThinMaterial, in: Capsule())
                        }

                        if let toast = toastMessage {
                            Text(toast)
                                .font(.caption.weight(.medium))
                                .padding(.horizontal, 14)
                                .padding(.vertical, 8)
                                .background(Color.black.opacity(0.84), in: Capsule())
                                .foregroundStyle(.white)
                                .transition(.move(edge: .bottom).combined(with: .opacity))
                        }

                        if let approval = store.pendingApproval, approval.workspaceID == ws.id {
                            approvalBanner(approval)
                        }

                        if showAgentDrawer {
                            expandedAgentDrawer(workspace: ws)
                                .transition(.move(edge: .bottom).combined(with: .opacity))
                        }
                    }
                    .padding(.horizontal, 12)
                    .padding(.bottom, 10)
                }

                // 3. Safari-Style Bottom Unified Omnibar + 5-Action Dock
                bottomBrowserDock(workspace: ws, session: sess, accent: accent)
            }
            .onAppear {
                addressInput = sess.currentURLString
            }
            .onChange(of: sess.currentURLString) { _, newVal in
                addressInput = newVal
                store.syncCurrentTabMetadata(workspaceID: ws.id, url: newVal, title: sess.pageTitle)
            }
            .sheet(isPresented: $showTabSheet) {
                WorkspaceTabsGridSheet(store: store, workspace: ws)
                    .presentationDetents([.medium, .large])
                    .presentationDragIndicator(.visible)
            }
        }
    }

    private func bottomBrowserDock(workspace: WorkspaceProfile, session: IsolatedWebSession, accent: Color) -> some View {
        VStack(spacing: 8) {
            // Unified Omnibar Pill
            HStack(spacing: 8) {
                Image(systemName: session.currentURLString.hasPrefix("https") ? "lock.fill" : "shield.checkerboard")
                    .font(.system(size: 11, weight: .semibold))
                    .foregroundStyle(session.currentURLString.hasPrefix("https") ? MoltskinTheme.success : accent)

                TextField(store.language == .zhCN ? "搜索或输入网址" : "Search or enter website", text: $addressInput)
                    .font(.subheadline)
                    .keyboardType(.URL)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .onSubmit {
                        session.load(urlString: addressInput)
                    }

                if session.isLoading {
                    ProgressView().controlSize(.mini)
                } else {
                    Button {
                        MoltskinHaptics.light()
                        session.reload()
                    } label: {
                        Image(systemName: "arrow.clockwise")
                            .font(.system(size: 13, weight: .semibold))
                            .foregroundStyle(.secondary)
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 9)
            .background(MoltskinTheme.subtleFill, in: RoundedRectangle(cornerRadius: 14, style: .continuous))

            // 5-Action Safari Toolbar
            HStack {
                Button { session.goBack() } label: {
                    Image(systemName: "chevron.backward")
                        .font(.system(size: 17, weight: .medium))
                        .frame(width: 40, height: 32)
                }
                .disabled(!session.canGoBack)

                Spacer()

                Button { session.goForward() } label: {
                    Image(systemName: "chevron.forward")
                        .font(.system(size: 17, weight: .medium))
                        .frame(width: 40, height: 32)
                }
                .disabled(!session.canGoForward)

                Spacer()

                // Collapsible AI Sparkle Pill
                Button {
                    MoltskinHaptics.light()
                    withAnimation(.spring(response: 0.32, dampingFraction: 0.85)) {
                        showAgentDrawer.toggle()
                    }
                } label: {
                    HStack(spacing: 5) {
                        Image(systemName: "sparkles")
                            .font(.system(size: 13, weight: .semibold))
                        Text(store.language == .zhCN ? "AI 控窗" : "AI")
                            .font(.caption.weight(.semibold))
                    }
                    .padding(.horizontal, 13)
                    .padding(.vertical, 7)
                    .background(showAgentDrawer ? MoltskinTheme.brand : MoltskinTheme.brandSoft, in: Capsule())
                    .foregroundStyle(showAgentDrawer ? .white : MoltskinTheme.brand)
                }
                .buttonStyle(.plain)

                Spacer()

                // Multi-Tab Grid Switcher
                Button {
                    MoltskinHaptics.light()
                    showTabSheet = true
                } label: {
                    ZStack {
                        RoundedRectangle(cornerRadius: 5, style: .continuous)
                            .strokeBorder(Color.primary.opacity(0.7), lineWidth: 1.5)
                            .frame(width: 21, height: 21)
                        Text("\(workspace.tabs.count)")
                            .font(.system(size: 11, weight: .bold).monospacedDigit())
                            .foregroundStyle(.primary)
                    }
                    .frame(width: 40, height: 32)
                }
                .buttonStyle(.plain)

                Spacer()

                // Isolation & Security Menu
                Menu {
                    Button {
                        session.load(urlString: "moltskin://sandbox")
                    } label: {
                        Label(store.language == .zhCN ? "打开沙盒环境自检" : "Open Sandbox Inspector", systemImage: "checkmark.shield")
                    }
                    Button(role: .destructive) {
                        Task {
                            await session.clearContainerStorage()
                            showToast(store.language == .zhCN ? "已清空当前沙盒 Cookie 与缓存" : "Cleared sandbox cookies & cache")
                        }
                    } label: {
                        Label(
                            store.language == .zhCN ? "清空沙盒存储 (\(session.cookieCount) Cookie)" : "Clear Storage (\(session.cookieCount) Cookies)",
                            systemImage: "trash"
                        )
                    }
                } label: {
                    Image(systemName: "shield.lefthalf.filled")
                        .font(.system(size: 17, weight: .medium))
                        .foregroundStyle(MoltskinTheme.brand)
                        .frame(width: 40, height: 32)
                }
            }
            .foregroundStyle(.primary)
        }
        .padding(.horizontal, 14)
        .padding(.top, 9)
        .padding(.bottom, 6)
        .background(.ultraThinMaterial)
        .overlay(alignment: .top) {
            Divider().opacity(0.45)
        }
    }

    private func approvalBanner(_ approval: PendingAgentApproval) -> some View {
        HStack(spacing: 10) {
            Image(systemName: "hand.raised.fill")
                .foregroundStyle(MoltskinTheme.warning)
            VStack(alignment: .leading, spacing: 2) {
                Text(store.tr(.modeApproval))
                    .font(.caption.weight(.bold))
                Text(approval.action.thought)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
            }
            Spacer()
            Button(store.tr(.rejectAction)) { store.resolvePendingApproval(false) }
                .buttonStyle(.bordered)
                .controlSize(.small)
            Button(store.tr(.approveAction)) { store.resolvePendingApproval(true) }
                .buttonStyle(.borderedProminent)
                .controlSize(.small)
        }
        .padding(12)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 16, style: .continuous))
        .shadow(color: .black.opacity(0.10), radius: 10, y: 2)
    }

    private func expandedAgentDrawer(workspace: WorkspaceProfile) -> some View {
        VStack(spacing: 9) {
            HStack(spacing: 8) {
                Picker("Mode", selection: $store.agentSettings.governanceMode) {
                    Text(store.tr(.modeApproval)).tag(AgentGovernanceMode.approval)
                    Text(store.tr(.modeAuto)).tag(AgentGovernanceMode.autoDraft)
                    Text(store.tr(.modeSolo)).tag(AgentGovernanceMode.solo)
                }
                .pickerStyle(.segmented)
                .controlSize(.mini)

                Button {
                    withAnimation(.spring(response: 0.3, dampingFraction: 0.85)) {
                        showAgentDrawer = false
                    }
                } label: {
                    Image(systemName: "xmark.circle.fill")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
            }

            if let lastStep = store.agentSteps.last(where: { $0.workspaceID == workspace.id }) {
                HStack(spacing: 6) {
                    StatusDot(color: store.isAgentRunning ? MoltskinTheme.brand : MoltskinTheme.success, size: 6)
                    Text(lastStep.summary)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                    Spacer()
                }
            }

            HStack(spacing: 8) {
                TextField(store.tr(.agentPlaceholder), text: $agentPrompt)
                    .font(.footnote)
                    .textFieldStyle(.plain)
                    .padding(.horizontal, 11)
                    .padding(.vertical, 8)
                    .background(MoltskinTheme.subtleFill, in: RoundedRectangle(cornerRadius: 11, style: .continuous))
                    .onSubmit { triggerAgent(for: workspace) }

                Button {
                    triggerAgent(for: workspace)
                } label: {
                    if store.isAgentRunning {
                        ProgressView().controlSize(.small)
                    } else {
                        Image(systemName: "arrow.up.circle.fill")
                            .font(.system(size: 26))
                            .foregroundStyle(MoltskinTheme.brand)
                    }
                }
                .disabled(store.isAgentRunning || agentPrompt.trimmingCharacters(in: .whitespaces).isEmpty)
            }
        }
        .padding(12)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .strokeBorder(MoltskinTheme.hairline, lineWidth: 0.75)
        )
        .shadow(color: .black.opacity(0.12), radius: 14, y: 4)
    }

    private func triggerAgent(for workspace: WorkspaceProfile) {
        let prompt = agentPrompt.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !prompt.isEmpty else { return }
        MoltskinHaptics.medium()
        agentPrompt = ""
        Task {
            await store.runBrowserAgent(prompt: prompt, targetWorkspaceID: workspace.id)
        }
    }

    private func showToast(_ text: String) {
        withAnimation { toastMessage = text }
        Task { @MainActor in
            try? await Task.sleep(for: .seconds(2))
            withAnimation { toastMessage = nil }
        }
    }
}

private struct WorkspaceTabsGridSheet: View {
    @Bindable var store: AppStoreState
    let workspace: WorkspaceProfile
    @Environment(\.dismiss) private var dismiss

    private let columns = [
        GridItem(.flexible(), spacing: 12),
        GridItem(.flexible(), spacing: 12),
    ]

    var body: some View {
        NavigationStack {
            ScrollView {
                LazyVGrid(columns: columns, spacing: 12) {
                    ForEach(workspace.tabs) { tab in
                        tabCard(tab)
                    }
                }
                .padding(16)
            }
            .background(MoltskinTheme.canvas)
            .navigationTitle("\(workspace.name) (\(workspace.tabs.count))")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button {
                        MoltskinHaptics.light()
                        store.addNewTab(in: workspace.id, urlString: "https://example.com")
                        dismiss()
                    } label: {
                        Label(store.language == .zhCN ? "新标签页" : "New Tab", systemImage: "plus")
                    }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(store.language == .zhCN ? "完成" : "Done") { dismiss() }
                }
            }
        }
    }

    private func tabCard(_ tab: BrowserTabItem) -> some View {
        let isActive = tab.id == workspace.activeTabID
        let iconName = tab.urlString.hasPrefix("moltskin://") ? "checkmark.shield.fill" : "globe"
        let displayTitle = tab.title.isEmpty ? tab.urlString : tab.title
        let borderColor = isActive ? MoltskinTheme.brand : MoltskinTheme.hairline
        let borderWidth: CGFloat = isActive ? 1.8 : 0.75

        return Button {
            MoltskinHaptics.light()
            store.selectTab(in: workspace.id, tabID: tab.id)
            dismiss()
        } label: {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Image(systemName: iconName)
                        .font(.caption)
                        .foregroundStyle(isActive ? MoltskinTheme.brand : .secondary)
                    Text(displayTitle)
                        .font(.caption.weight(.semibold))
                        .lineLimit(1)
                    Spacer()
                    if workspace.tabs.count > 1 {
                        Button {
                            store.closeTab(in: workspace.id, tabID: tab.id)
                        } label: {
                            Image(systemName: "xmark")
                                .font(.system(size: 10, weight: .bold))
                                .foregroundStyle(.secondary)
                        }
                        .buttonStyle(.plain)
                    }
                }
                Text(tab.urlString)
                    .font(.caption2.monospaced())
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
                Spacer(minLength: 10)
            }
            .padding(12)
            .frame(maxWidth: .infinity, minHeight: 92, alignment: .topLeading)
            .background(MoltskinTheme.cardSurface, in: RoundedRectangle(cornerRadius: 16, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: 16, style: .continuous)
                    .strokeBorder(borderColor, lineWidth: borderWidth)
            )
        }
        .buttonStyle(.plain)
    }
}
