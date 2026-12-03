import MoltskinKit
import SwiftUI

struct WorkspaceBrowserView: View {
    @Bindable var store: AppStoreState
    let workspaceID: UUID

    @Environment(\.dismiss) private var dismiss
    @State private var addressInput: String = ""
    @State private var agentPrompt: String = ""
    @State private var showAgentDrawer: Bool = true
    @State private var showTabSheet: Bool = false
    @State private var toastMessage: String?

    private var workspace: WorkspaceProfile? {
        store.workspaces.first(where: { $0.id == workspaceID })
    }

    var body: some View {
        if let ws = workspace {
            let sess = store.session(for: ws)
            let boundProxy = store.proxy(for: ws)

            VStack(spacing: 0) {
                // 1. Isolation Security Header
                HStack(spacing: 8) {
                    Button {
                        store.syncCurrentTabMetadata(workspaceID: ws.id, url: sess.currentURLString, title: sess.pageTitle)
                        dismiss()
                    } label: {
                        Image(systemName: "chevron.down.circle.fill")
                            .font(.title3)
                            .foregroundStyle(.secondary)
                    }

                    VStack(alignment: .leading, spacing: 1) {
                        HStack(spacing: 5) {
                            Text(ws.name)
                                .font(.caption.weight(.bold))
                                .lineLimit(1)
                            Text("UUID:\(ws.dataStoreIdentifier.uuidString.prefix(4))")
                                .font(.system(size: 10, design: .monospaced))
                                .padding(.horizontal, 5)
                                .padding(.vertical, 1)
                                .background(Color.blue.opacity(0.14), in: Capsule())
                                .foregroundStyle(.blue)
                        }
                        Text(boundProxy.map { "\($0.flagEmoji) \($0.exitIP ?? $0.host):\($0.port) · WebRTC Guard" } ?? "🌐 \(store.tr(.directSafariNative))")
                            .font(.system(size: 10))
                            .foregroundStyle(.secondary)
                            .lineLimit(1)
                    }

                    Spacer()

                    // 1-Tap Vault + Live 2FA Autofill
                    Button {
                        Task {
                            let msg = await store.autofillWorkspace(ws)
                            showToast(msg)
                        }
                    } label: {
                        Label("2FA", systemImage: "key.fill")
                            .font(.caption2.weight(.semibold))
                            .padding(.horizontal, 9)
                            .padding(.vertical, 5)
                            .background(Color.indigo.opacity(0.14), in: Capsule())
                            .foregroundStyle(.indigo)
                    }

                    // Multi-Tab Switcher
                    Button {
                        showTabSheet = true
                    } label: {
                        HStack(spacing: 3) {
                            Image(systemName: "square.on.square")
                            Text("\(ws.tabs.count)")
                                .monospacedDigit()
                        }
                        .font(.caption.weight(.semibold))
                        .padding(.horizontal, 9)
                        .padding(.vertical, 5)
                        .background(Color(.tertiarySystemFill), in: Capsule())
                    }

                    Menu {
                        Button {
                            Task {
                                await sess.clearContainerStorage()
                                showToast("Cleared isolated container storage")
                            }
                        } label: {
                            Label("Clear Sandbox Cookies (\(sess.cookieCount))", systemImage: "trash")
                        }
                    } label: {
                        Image(systemName: "shield.lefthalf.filled")
                            .font(.subheadline)
                            .foregroundStyle(.blue)
                    }
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(Color(.secondarySystemBackground))

                // 2. Address & Navigation Bar
                HStack(spacing: 8) {
                    Button { sess.goBack() } label: {
                        Image(systemName: "chevron.backward")
                    }
                    .disabled(!sess.canGoBack)

                    Button { sess.goForward() } label: {
                        Image(systemName: "chevron.forward")
                    }
                    .disabled(!sess.canGoForward)

                    HStack(spacing: 6) {
                        Image(systemName: sess.currentURLString.hasPrefix("https") ? "lock.fill" : "globe")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                        TextField("Search or enter URL", text: $addressInput)
                            .font(.footnote)
                            .keyboardType(.URL)
                            .textInputAutocapitalization(.never)
                            .autocorrectionDisabled()
                            .onSubmit {
                                sess.load(urlString: addressInput)
                            }
                        if sess.isLoading {
                            ProgressView().controlSize(.mini)
                        } else {
                            Button { sess.reload() } label: {
                                Image(systemName: "arrow.clockwise")
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                    .padding(.horizontal, 10)
                    .padding(.vertical, 7)
                    .background(Color(.tertiarySystemFill), in: RoundedRectangle(cornerRadius: 10))
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
                .background(Color(.systemBackground))

                if sess.isLoading {
                    ProgressView(value: max(0.08, sess.estimatedProgress))
                        .tint(.blue)
                }

                // 3. Isolated WKWebView + AI Agent Visual Halo & Pointer Overlay
                ZStack(alignment: .bottom) {
                    IsolatedWebViewRepresentable(session: sess)
                        .overlay {
                            if store.isAgentRunning {
                                RoundedRectangle(cornerRadius: 0)
                                    .strokeBorder(
                                        LinearGradient(colors: [.blue, .cyan, .indigo], startPoint: .topLeading, endPoint: .bottomTrailing),
                                        lineWidth: 3
                                    )
                                    .allowsHitTesting(false)
                            }
                        }
                        .overlay(alignment: .topLeading) {
                            if let pt = sess.aiFocusPoint {
                                ZStack {
                                    Circle()
                                        .fill(Color.blue.opacity(0.22))
                                        .frame(width: 44, height: 44)
                                    Circle()
                                        .stroke(Color.blue, lineWidth: 2.5)
                                        .frame(width: 26, height: 26)
                                }
                                .position(x: pt.x, y: pt.y)
                                .allowsHitTesting(false)
                            }
                        }

                    if let err = sess.lastNavigationError {
                        Text(err)
                            .font(.caption)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 8)
                            .background(.ultraThinMaterial, in: Capsule())
                            .padding(.bottom, 80)
                    }

                    if let toast = toastMessage {
                        Text(toast)
                            .font(.caption.weight(.medium))
                            .padding(.horizontal, 14)
                            .padding(.vertical, 8)
                            .background(.black.opacity(0.8), in: Capsule())
                            .foregroundStyle(.white)
                            .padding(.bottom, 88)
                    }

                    // 4. Floating Isolated-World AI Browser Agent Control Bar
                    floatingAgentControlOverlay(workspace: ws)
                }
            }
            .onAppear {
                addressInput = sess.currentURLString
            }
            .onChange(of: sess.currentURLString) { _, newVal in
                addressInput = newVal
                store.syncCurrentTabMetadata(workspaceID: ws.id, url: newVal, title: sess.pageTitle)
            }
            .sheet(isPresented: $showTabSheet) {
                WorkspaceTabsSheet(store: store, workspace: ws)
                    .presentationDetents([.medium])
            }
        }
    }

    @ViewBuilder
    private func floatingAgentControlOverlay(workspace: WorkspaceProfile) -> some View {
        VStack(spacing: 8) {
            if let approval = store.pendingApproval, approval.workspaceID == workspace.id {
                HStack(spacing: 10) {
                    Image(systemName: "hand.raised.fill")
                        .foregroundStyle(.orange)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(store.tr(.modeApproval))
                            .font(.caption.weight(.bold))
                        Text(approval.action.thought)
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                            .lineLimit(2)
                    }
                    Spacer()
                    Button(store.tr(.rejectAction)) {
                        store.resolvePendingApproval(false)
                    }
                    .buttonStyle(.bordered)
                    .controlSize(.small)

                    Button(store.tr(.approveAction)) {
                        store.resolvePendingApproval(true)
                    }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.small)
                }
                .padding(12)
                .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 16))
                .shadow(color: .black.opacity(0.12), radius: 8, y: 2)
            }

            if showAgentDrawer {
                VStack(spacing: 8) {
                    HStack(spacing: 6) {
                        Image(systemName: "sparkles")
                            .font(.caption.weight(.bold))
                            .foregroundStyle(.blue)
                        Picker("Mode", selection: $store.agentSettings.governanceMode) {
                            Text(store.tr(.modeApproval)).tag(AgentGovernanceMode.approval)
                            Text(store.tr(.modeAuto)).tag(AgentGovernanceMode.autoDraft)
                            Text(store.tr(.modeSolo)).tag(AgentGovernanceMode.solo)
                        }
                        .pickerStyle(.segmented)
                        .controlSize(.mini)

                        Button {
                            withAnimation { showAgentDrawer = false }
                        } label: {
                            Image(systemName: "chevron.down")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                    }

                    if let lastStep = store.agentSteps.last(where: { $0.workspaceID == workspace.id }) {
                        HStack(spacing: 6) {
                            Circle()
                                .fill(store.isAgentRunning ? Color.blue : Color.green)
                                .frame(width: 6, height: 6)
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
                            .padding(.horizontal, 10)
                            .padding(.vertical, 8)
                            .background(Color(.tertiarySystemFill), in: RoundedRectangle(cornerRadius: 10))
                            .onSubmit { triggerAgent(for: workspace) }

                        Button {
                            triggerAgent(for: workspace)
                        } label: {
                            if store.isAgentRunning {
                                ProgressView().controlSize(.small)
                            } else {
                                Text(store.tr(.runAgent))
                                    .font(.caption.weight(.bold))
                            }
                        }
                        .buttonStyle(.borderedProminent)
                        .controlSize(.small)
                        .disabled(store.isAgentRunning || agentPrompt.trimmingCharacters(in: .whitespaces).isEmpty)
                    }
                }
                .padding(10)
                .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 18))
                .shadow(color: .black.opacity(0.1), radius: 10, y: 2)
            } else {
                HStack {
                    Spacer()
                    Button {
                        withAnimation { showAgentDrawer = true }
                    } label: {
                        Label("AI Agent", systemImage: "sparkles")
                            .font(.caption.weight(.semibold))
                            .padding(.horizontal, 12)
                            .padding(.vertical, 8)
                            .background(.regularMaterial, in: Capsule())
                            .shadow(radius: 4)
                    }
                }
            }
        }
        .padding(.horizontal, 12)
        .padding(.bottom, 8)
    }

    private func triggerAgent(for workspace: WorkspaceProfile) {
        let prompt = agentPrompt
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

private struct WorkspaceTabsSheet: View {
    @Bindable var store: AppStoreState
    let workspace: WorkspaceProfile
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            List {
                ForEach(workspace.tabs) { tab in
                    Button {
                        store.selectTab(in: workspace.id, tabID: tab.id)
                        dismiss()
                    } label: {
                        HStack {
                            VStack(alignment: .leading, spacing: 2) {
                                Text(tab.title.isEmpty ? "Tab" : tab.title)
                                    .font(.subheadline.weight(.medium))
                                    .foregroundStyle(.primary)
                                Text(tab.urlString)
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                                    .lineLimit(1)
                            }
                            Spacer()
                            if tab.id == workspace.activeTabID {
                                Image(systemName: "checkmark.circle.fill")
                                    .foregroundStyle(.blue)
                            }
                        }
                    }
                }
            }
            .navigationTitle("Isolated Tabs (\(workspace.tabs.count))")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        store.addNewTab(in: workspace.id)
                        dismiss()
                    } label: {
                        Label("New Tab", systemImage: "plus")
                    }
                }
            }
        }
    }
}
