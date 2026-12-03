import MoltskinKit
import SwiftUI

struct AgentStudioTabView: View {
    @Bindable var store: AppStoreState
    @State private var selectedWorkspaceID: UUID?
    @State private var promptInput: String = ""
    @State private var dispatchTargetMode: Int = 0 // 0 = Local iOS Sandbox, 1 = Paired Desktop Chromium
    @State private var selectedRemoteID: String = ""
    @State private var remoteReply: String?

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        targetAndGovernanceCard
                        quickTemplatesRow
                        executionTimelineSection
                    }
                    .padding(16)
                }
                .background(Color(.systemGroupedBackground))

                composerBar
            }
            .navigationTitle(store.tr(.tabAgent))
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

    private var targetAndGovernanceCard: some View {
        VStack(alignment: .leading, spacing: 12) {
            Picker("Engine", selection: $dispatchTargetMode) {
                Text(store.tr(.engineLocalSandbox)).tag(0)
                Text(store.tr(.engineDesktopChromium)).tag(1)
            }
            .pickerStyle(.segmented)

            if dispatchTargetMode == 0 {
                HStack {
                    Image(systemName: "at")
                        .foregroundStyle(.blue)
                    Picker("Target Workspace", selection: $selectedWorkspaceID) {
                        ForEach(store.workspaces) { ws in
                            Text(ws.name).tag(Optional(ws.id))
                        }
                    }
                    Spacer()
                    if let wsID = selectedWorkspaceID {
                        Button(store.tr(.openBrowser)) {
                            store.presentedWorkspaceID = wsID
                        }
                        .buttonStyle(.bordered)
                        .controlSize(.mini)
                    }
                }
            } else {
                HStack {
                    Image(systemName: "desktopcomputer")
                        .foregroundStyle(.indigo)
                    if store.remoteProfiles.isEmpty {
                        Text(store.remoteConnection.serverURL)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                        Spacer()
                        Button(store.tr(.pairNow)) {
                            Task { await store.syncDesktopStudio() }
                        }
                        .buttonStyle(.bordered)
                        .controlSize(.mini)
                    } else {
                        Picker("Remote Window", selection: $selectedRemoteID) {
                            ForEach(store.remoteProfiles) { rp in
                                Text(rp.name).tag(rp.id)
                            }
                        }
                    }
                }
            }

            Picker("Governance", selection: $store.agentSettings.governanceMode) {
                Text(store.tr(.modeApproval)).tag(AgentGovernanceMode.approval)
                Text(store.tr(.modeAuto)).tag(AgentGovernanceMode.autoDraft)
                Text(store.tr(.modeSolo)).tag(AgentGovernanceMode.solo)
            }
            .pickerStyle(.segmented)
        }
        .padding(14)
        .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
    }

    private var quickTemplatesRow: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 8) {
                quickChip(store.tr(.chipSummarize), prompt: "Summarize the current page and key links")
                quickChip(store.tr(.chipOpenDocs), prompt: "Navigate to https://developer.apple.com/documentation/webkit")
                quickChip(store.tr(.chipScrollDown), prompt: "Scroll down")
                quickChip(store.tr(.autofillNow), prompt: "Autofill login & 2FA")
            }
        }
    }

    private func quickChip(_ label: String, prompt: String) -> some View {
        Button {
            promptInput = prompt
        } label: {
            Text(label)
                .font(.caption.weight(.medium))
                .padding(.horizontal, 12)
                .padding(.vertical, 7)
                .background(Color(.secondarySystemGroupedBackground), in: Capsule())
        }
        .buttonStyle(.plain)
    }

    private var executionTimelineSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Text(store.tr(.agentTrailTitle))
                    .font(.subheadline.weight(.semibold))
                Spacer()
                if !store.agentSteps.isEmpty {
                    Button("Clear") {
                        store.agentSteps.removeAll()
                        store.save()
                    }
                    .font(.caption)
                }
            }

            if let approval = store.pendingApproval {
                HStack(spacing: 10) {
                    Image(systemName: "hand.raised.circle.fill")
                        .font(.title3)
                        .foregroundStyle(.orange)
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
                .padding(12)
                .background(Color.orange.opacity(0.12), in: RoundedRectangle(cornerRadius: 14))
            }

            if let reply = remoteReply {
                Text(reply)
                    .font(.caption)
                    .padding(12)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Color.indigo.opacity(0.1), in: RoundedRectangle(cornerRadius: 12))
            }

            if store.agentSteps.isEmpty {
                VStack(spacing: 8) {
                    Image(systemName: "wand.and.stars")
                        .font(.largeTitle)
                        .foregroundStyle(.tertiary)
                    Text(store.tr(.agentReadyHint))
                        .font(.footnote.weight(.medium))
                        .foregroundStyle(.secondary)
                }
                .frame(maxWidth: .infinity)
                .padding(.vertical, 36)
                .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16))
            } else {
                ForEach(store.agentSteps.reversed()) { step in
                    HStack(alignment: .top, spacing: 10) {
                        Image(systemName: icon(for: step.kind))
                            .foregroundStyle(color(for: step.kind))
                            .font(.subheadline)
                            .frame(width: 22)
                        VStack(alignment: .leading, spacing: 3) {
                            HStack {
                                Text(step.workspaceName)
                                    .font(.caption2.weight(.semibold))
                                    .foregroundStyle(.blue)
                                Spacer()
                                Text(step.timestamp, style: .time)
                                    .font(.caption2)
                                    .foregroundStyle(.tertiary)
                            }
                            Text(step.summary)
                                .font(.footnote)
                            if let detail = step.detail, !detail.isEmpty {
                                Text(detail)
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }
                    .padding(12)
                    .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 14))
                }
            }
        }
    }

    private var composerBar: some View {
        HStack(spacing: 10) {
            TextField(store.tr(.agentPlaceholder), text: $promptInput, axis: .vertical)
                .lineLimit(1...3)
                .font(.subheadline)
                .padding(.horizontal, 12)
                .padding(.vertical, 9)
                .background(Color(.secondarySystemBackground), in: RoundedRectangle(cornerRadius: 14))

            Button {
                submitCommand()
            } label: {
                if store.isAgentRunning {
                    ProgressView().controlSize(.small)
                } else {
                    Image(systemName: "arrow.up.circle.fill")
                        .font(.system(size: 30))
                }
            }
            .disabled(store.isAgentRunning || promptInput.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .background(.bar)
    }

    private func submitCommand() {
        let cmd = promptInput.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cmd.isEmpty else { return }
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
        case .userInstruction: return "person.crop.circle.fill"
        case .observation: return "eye.fill"
        case .action: return "cursorarrow.click.2"
        case .approvalRequired: return "hand.raised.fill"
        case .result: return "checkmark.seal.fill"
        case .error: return "exclamationmark.triangle.fill"
        }
    }

    private func color(for kind: AgentExecutionStep.StepKind) -> Color {
        switch kind {
        case .userInstruction: return .primary
        case .observation: return .teal
        case .action: return .blue
        case .approvalRequired: return .orange
        case .result: return .green
        case .error: return .red
        }
    }
}
