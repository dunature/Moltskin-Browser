import MoltskinKit
import SwiftUI

struct AgentStudioTabView: View {
    @Bindable var store: AppStoreState
    @State private var selectedWorkspaceID: UUID?
    @State private var promptInput: String = ""
    @State private var dispatchTargetMode: Int = 0 // 0 = Local iOS Sandbox, 1 = Paired Desktop Chromium
    @State private var selectedRemoteID: String = ""
    @State private var remoteReply: String?

    private let starterColumns = [
        GridItem(.flexible(), spacing: 10),
        GridItem(.flexible(), spacing: 10),
    ]

    private var selectedWorkspace: WorkspaceProfile? {
        store.workspaces.first(where: { $0.id == selectedWorkspaceID }) ?? store.workspaces.first
    }

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                // Compact Top Target + Governance Ribbon
                HStack(spacing: 8) {
                    Menu {
                        Section(store.tr(.engineLocalSandbox)) {
                            ForEach(store.workspaces) { ws in
                                Button {
                                    dispatchTargetMode = 0
                                    selectedWorkspaceID = ws.id
                                } label: {
                                    Label(ws.name, systemImage: ws.iconSymbol)
                                }
                            }
                        }
                        if !store.remoteProfiles.isEmpty {
                            Section(store.tr(.engineDesktopChromium)) {
                                ForEach(store.remoteProfiles) { rp in
                                    Button {
                                        dispatchTargetMode = 1
                                        selectedRemoteID = rp.id
                                    } label: {
                                        Label(rp.name, systemImage: "desktopcomputer")
                                    }
                                }
                            }
                        }
                    } label: {
                        HStack(spacing: 6) {
                            Image(systemName: dispatchTargetMode == 0 ? "iphone.gen3" : "desktopcomputer")
                                .font(.caption.weight(.semibold))
                                .foregroundStyle(MoltskinTheme.brand)
                            Text(dispatchTargetMode == 0 ? (selectedWorkspace?.name ?? "Sandbox") : (store.remoteProfiles.first(where: { $0.id == selectedRemoteID })?.name ?? "Desktop"))
                                .font(.caption.weight(.semibold))
                                .lineLimit(1)
                            Image(systemName: "chevron.up.chevron.down")
                                .font(.system(size: 9, weight: .bold))
                                .foregroundStyle(.secondary)
                        }
                        .padding(.horizontal, 11)
                        .padding(.vertical, 7)
                        .background(MoltskinTheme.cardSurface, in: Capsule())
                        .overlay(Capsule().strokeBorder(MoltskinTheme.hairline, lineWidth: 0.75))
                    }
                    .buttonStyle(.plain)

                    Spacer(minLength: 4)

                    // Governance Mode Menu Pill
                    Menu {
                        Button { setGovernance(.approval) } label: {
                            Label(store.tr(.modeApproval), systemImage: store.agentSettings.governanceMode == .approval ? "checkmark" : "hand.raised")
                        }
                        Button { setGovernance(.autoDraft) } label: {
                            Label(store.tr(.modeAuto), systemImage: store.agentSettings.governanceMode == .autoDraft ? "checkmark" : "doc.text")
                        }
                        Button { setGovernance(.solo) } label: {
                            Label(store.tr(.modeSolo), systemImage: store.agentSettings.governanceMode == .solo ? "checkmark" : "bolt.fill")
                        }
                    } label: {
                        HStack(spacing: 4) {
                            Image(systemName: governanceIcon)
                                .font(.system(size: 11, weight: .semibold))
                            Text(governanceTitle)
                                .font(.caption.weight(.semibold))
                        }
                        .padding(.horizontal, 10)
                        .padding(.vertical, 7)
                        .background(MoltskinTheme.brandSoft, in: Capsule())
                        .foregroundStyle(MoltskinTheme.brand)
                    }
                    .buttonStyle(.plain)
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 8)
                .background(MoltskinTheme.canvas)

                // Main Conversational Canvas
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        if let approval = store.pendingApproval {
                            approvalCard(approval)
                        }

                        if let reply = remoteReply {
                            SurfaceCard(cornerRadius: 16, padding: 14) {
                                HStack(alignment: .top, spacing: 10) {
                                    Image(systemName: "desktopcomputer")
                                        .foregroundStyle(MoltskinTheme.indigo)
                                    Text(reply)
                                        .font(.subheadline)
                                }
                            }
                        }

                        if store.agentSteps.isEmpty {
                            emptyHeroAndStarterGrid
                        } else {
                            HStack {
                                Text(store.tr(.agentTrailTitle))
                                    .font(.caption.weight(.semibold))
                                    .foregroundStyle(.secondary)
                                Spacer()
                                Button(store.language == .zhCN ? "清空记录" : "Clear") {
                                    MoltskinHaptics.light()
                                    store.agentSteps.removeAll()
                                    store.save()
                                }
                                .font(.caption.weight(.medium))
                                .foregroundStyle(MoltskinTheme.brand)
                            }
                            .padding(.horizontal, 2)

                            ForEach(store.agentSteps.reversed()) { step in
                                stepRow(step)
                            }
                        }
                    }
                    .padding(.horizontal, 16)
                    .padding(.vertical, 10)
                }
                .background(MoltskinTheme.canvas)

                // Floating Capsule Composer
                composerBar
            }
            .navigationTitle(store.tr(.tabAgent))
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    if let ws = selectedWorkspace {
                        Button {
                            MoltskinHaptics.light()
                            store.presentedWorkspaceID = ws.id
                        } label: {
                            Image(systemName: "safari")
                                .font(.system(size: 15, weight: .semibold))
                        }
                    }
                }
            }
            .onAppear {
                if selectedWorkspaceID == nil {
                    selectedWorkspaceID = store.workspaces.first?.id
                }
                if selectedRemoteID.isEmpty {
                    selectedRemoteID = store.remoteProfiles.first?.id ?? ""
                }
            }
        }
    }

    private var emptyHeroAndStarterGrid: some View {
        VStack(alignment: .leading, spacing: 18) {
            VStack(alignment: .leading, spacing: 6) {
                HStack(spacing: 8) {
                    Image(systemName: "sparkles")
                        .font(.title3.weight(.semibold))
                        .foregroundStyle(MoltskinTheme.brand)
                        .frame(width: 36, height: 36)
                        .background(MoltskinTheme.brandSoft, in: RoundedRectangle(cornerRadius: 11, style: .continuous))
                    VStack(alignment: .leading, spacing: 2) {
                        Text(store.tr(.agentReadyHint))
                            .font(.subheadline.weight(.semibold))
                        Text(store.language == .zhCN ? "隔离脚本世界执行，不留 navigator.webdriver 痕迹" : "Isolated WKContentWorld · Zero webdriver footprint")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }
            }
            .padding(.top, 8)

            LazyVGrid(columns: starterColumns, spacing: 10) {
                starterCard(
                    icon: "doc.text.magnifyingglass",
                    color: MoltskinTheme.brand,
                    title: store.tr(.chipSummarize),
                    subtitle: store.language == .zhCN ? "提炼当前网页要点" : "Extract page highlights",
                    prompt: "Summarize the current page and key links"
                )
                starterCard(
                    icon: "key.fill",
                    color: MoltskinTheme.indigo,
                    title: store.tr(.autofillNow),
                    subtitle: store.language == .zhCN ? "自动注入账号与动态码" : "Fill Vault login + TOTP",
                    prompt: "Autofill login & 2FA"
                )
                starterCard(
                    icon: "checkmark.shield.fill",
                    color: MoltskinTheme.teal,
                    title: store.language == .zhCN ? "环境自检" : "Sandbox Check",
                    subtitle: "moltskin://sandbox",
                    prompt: "Navigate to moltskin://sandbox"
                )
                starterCard(
                    icon: "arrow.down.circle.fill",
                    color: MoltskinTheme.warning,
                    title: store.tr(.chipScrollDown),
                    subtitle: store.language == .zhCN ? "自动翻页浏览内容" : "Scroll active viewport",
                    prompt: "Scroll down"
                )
            }
        }
    }

    private func starterCard(icon: String, color: Color, title: String, subtitle: String, prompt: String) -> some View {
        Button {
            MoltskinHaptics.light()
            promptInput = prompt
        } label: {
            SurfaceCard(cornerRadius: 16, padding: 13) {
                VStack(alignment: .leading, spacing: 8) {
                    Image(systemName: icon)
                        .font(.system(size: 16, weight: .semibold))
                        .foregroundStyle(color)
                        .frame(width: 32, height: 32)
                        .background(color.opacity(0.12), in: RoundedRectangle(cornerRadius: 9, style: .continuous))
                    Text(title)
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(.primary)
                        .lineLimit(1)
                    Text(subtitle)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
        }
        .buttonStyle(.plain)
    }

    private func stepRow(_ step: AgentExecutionStep) -> some View {
        SurfaceCard(cornerRadius: 15, padding: 12) {
            HStack(alignment: .top, spacing: 10) {
                Image(systemName: icon(for: step.kind))
                    .foregroundStyle(color(for: step.kind))
                    .font(.subheadline)
                    .frame(width: 24, height: 24)
                    .background(color(for: step.kind).opacity(0.12), in: Circle())
                VStack(alignment: .leading, spacing: 3) {
                    HStack {
                        Text(step.workspaceName)
                            .font(.caption2.weight(.semibold))
                            .foregroundStyle(MoltskinTheme.brand)
                        Spacer()
                        Text(step.timestamp, style: .time)
                            .font(.caption2.monospacedDigit())
                            .foregroundStyle(.tertiary)
                    }
                    Text(step.summary)
                        .font(.subheadline)
                    if let detail = step.detail, !detail.isEmpty {
                        Text(detail)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }
            }
        }
    }

    private func approvalCard(_ approval: PendingAgentApproval) -> some View {
        SurfaceCard(cornerRadius: 16, padding: 13) {
            HStack(spacing: 10) {
                Image(systemName: "hand.raised.circle.fill")
                    .font(.title2)
                    .foregroundStyle(MoltskinTheme.warning)
                VStack(alignment: .leading, spacing: 2) {
                    Text(store.tr(.modeApproval))
                        .font(.caption.weight(.bold))
                    Text(approval.action.thought)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                Spacer()
                Button(store.tr(.rejectAction)) { store.resolvePendingApproval(false) }
                    .buttonStyle(.bordered)
                    .controlSize(.small)
                Button(store.tr(.approveAction)) { store.resolvePendingApproval(true) }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.small)
            }
        }
    }

    private var composerBar: some View {
        HStack(spacing: 10) {
            TextField(store.tr(.agentPlaceholder), text: $promptInput, axis: .vertical)
                .lineLimit(1...3)
                .font(.subheadline)
                .padding(.horizontal, 14)
                .padding(.vertical, 10)
                .background(MoltskinTheme.cardSurface, in: RoundedRectangle(cornerRadius: 20, style: .continuous))
                .overlay(
                    RoundedRectangle(cornerRadius: 20, style: .continuous)
                        .strokeBorder(MoltskinTheme.hairline, lineWidth: 0.75)
                )

            Button {
                submitCommand()
            } label: {
                if store.isAgentRunning {
                    ProgressView()
                        .frame(width: 36, height: 36)
                        .background(MoltskinTheme.brandSoft, in: Circle())
                } else {
                    Image(systemName: "arrow.up")
                        .font(.system(size: 15, weight: .bold))
                        .foregroundStyle(.white)
                        .frame(width: 36, height: 36)
                        .background(
                            promptInput.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                                ? Color.secondary.opacity(0.3)
                                : MoltskinTheme.brand,
                            in: Circle()
                        )
                }
            }
            .buttonStyle(.plain)
            .disabled(store.isAgentRunning || promptInput.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 10)
        .background(.ultraThinMaterial)
    }

    private var governanceTitle: String {
        switch store.agentSettings.governanceMode {
        case .approval: return store.tr(.modeApproval)
        case .autoDraft: return store.tr(.modeAuto)
        case .solo: return store.tr(.modeSolo)
        }
    }

    private var governanceIcon: String {
        switch store.agentSettings.governanceMode {
        case .approval: return "hand.raised.fill"
        case .autoDraft: return "doc.text.fill"
        case .solo: return "bolt.fill"
        }
    }

    private func setGovernance(_ mode: AgentGovernanceMode) {
        MoltskinHaptics.light()
        store.agentSettings.governanceMode = mode
        store.save()
    }

    private func submitCommand() {
        let cmd = promptInput.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cmd.isEmpty else { return }
        MoltskinHaptics.medium()
        promptInput = ""

        if dispatchTargetMode == 0 {
            guard let wsID = selectedWorkspaceID ?? store.workspaces.first?.id else { return }
            Task { await store.runBrowserAgent(prompt: cmd, targetWorkspaceID: wsID) }
        } else {
            Task {
                do {
                    remoteReply = try await DesktopCompanionClient.sendDesktopAgentPrompt(
                        serverURL: store.remoteConnection.serverURL,
                        token: store.desktopBearerToken,
                        prompt: cmd,
                        profileID: selectedRemoteID.isEmpty ? nil : selectedRemoteID
                    )
                } catch {
                    remoteReply = error.localizedDescription
                }
            }
        }
    }

    private func icon(for kind: AgentExecutionStep.StepKind) -> String {
        switch kind {
        case .userInstruction: return "person.fill"
        case .observation: return "eye.fill"
        case .action: return "cursorarrow.click.2"
        case .approvalRequired: return "hand.raised.fill"
        case .result: return "checkmark"
        case .error: return "exclamationmark.triangle.fill"
        }
    }

    private func color(for kind: AgentExecutionStep.StepKind) -> Color {
        switch kind {
        case .userInstruction: return .primary
        case .observation: return MoltskinTheme.teal
        case .action: return MoltskinTheme.brand
        case .approvalRequired: return MoltskinTheme.warning
        case .result: return MoltskinTheme.success
        case .error: return MoltskinTheme.danger
        }
    }
}
