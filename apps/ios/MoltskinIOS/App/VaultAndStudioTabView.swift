import MoltskinKit
import SwiftUI
import UIKit

struct VaultAndStudioTabView: View {
    @Bindable var store: AppStoreState
    @State private var showAddVaultSheet = false
    @State private var showDesktopSheet = false
    @State private var showAISheet = false

    var body: some View {
        NavigationStack {
            TimelineView(.periodic(from: .now, by: 1.0)) { context in
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        // 1. 1Password-Grade Live 2FA Authenticator & Fernet Vault
                        VStack(alignment: .leading, spacing: 10) {
                            HStack {
                                Text(store.tr(.vaultAnd2FA))
                                    .font(.subheadline.weight(.semibold))
                                    .foregroundStyle(.secondary)
                                Spacer()
                                Button {
                                    MoltskinHaptics.light()
                                    showAddVaultSheet = true
                                } label: {
                                    HStack(spacing: 3) {
                                        Image(systemName: "plus")
                                        Text(store.language == .zhCN ? "新增" : "Add")
                                    }
                                    .font(.caption.weight(.semibold))
                                    .foregroundStyle(MoltskinTheme.brand)
                                }
                                .buttonStyle(.plain)
                            }
                            .padding(.horizontal, 2)

                            ForEach(store.vaultItems) { item in
                                VaultAuthenticatorCard(store: store, item: item, now: context.date)
                            }

                            Text(store.tr(.vaultFooterNote))
                                .font(.caption2)
                                .foregroundStyle(.tertiary)
                                .padding(.horizontal, 4)
                        }

                        // 2. Visual Desktop Studio Companion Card (Clean sheet instead of raw inputs)
                        VStack(alignment: .leading, spacing: 10) {
                            Text(store.tr(.desktopCompanion))
                                .font(.subheadline.weight(.semibold))
                                .foregroundStyle(.secondary)
                                .padding(.horizontal, 2)

                            SurfaceCard(cornerRadius: 18, padding: 14) {
                                VStack(spacing: 12) {
                                    HStack(spacing: 12) {
                                        ZStack {
                                            RoundedRectangle(cornerRadius: 12, style: .continuous)
                                                .fill(MoltskinTheme.indigo.opacity(0.12))
                                                .frame(width: 42, height: 42)
                                            Image(systemName: "desktopcomputer")
                                                .font(.system(size: 18, weight: .semibold))
                                                .foregroundStyle(MoltskinTheme.indigo)
                                        }

                                        VStack(alignment: .leading, spacing: 3) {
                                            HStack(spacing: 6) {
                                                Text("Moltskin Desktop")
                                                    .font(.subheadline.weight(.semibold))
                                                if let ver = store.remoteConnection.lastConnectedVersion {
                                                    Text("v\(ver)")
                                                        .font(.caption2.weight(.semibold))
                                                        .padding(.horizontal, 6)
                                                        .padding(.vertical, 2)
                                                        .background(MoltskinTheme.success.opacity(0.14), in: Capsule())
                                                        .foregroundStyle(MoltskinTheme.success)
                                                }
                                            }
                                            Text(store.remoteConnection.serverURL)
                                                .font(.caption.monospaced())
                                                .foregroundStyle(.secondary)
                                                .lineLimit(1)
                                        }
                                        Spacer()
                                        Button(store.language == .zhCN ? "配对" : "Configure") {
                                            MoltskinHaptics.light()
                                            showDesktopSheet = true
                                        }
                                        .font(.caption.weight(.semibold))
                                        .padding(.horizontal, 12)
                                        .padding(.vertical, 7)
                                        .background(MoltskinTheme.brandSoft, in: Capsule())
                                        .foregroundStyle(MoltskinTheme.brand)
                                        .buttonStyle(.plain)
                                    }

                                    if let pool = store.remoteMemoryPool {
                                        Divider().opacity(0.5)
                                        HStack {
                                            VStack(alignment: .leading, spacing: 2) {
                                                Text(store.language == .zhCN ? "电脑内存池状态" : "Desktop RAM Pool")
                                                    .font(.caption2.weight(.semibold))
                                                    .foregroundStyle(.secondary)
                                                Text("\(pool.residentCount)/\(pool.maxResident) Resident · Saved \(pool.savedMB) MB")
                                                    .font(.caption.monospacedDigit())
                                            }
                                            Spacer()
                                            Button(store.tr(.hibernateIdle)) {
                                                Task {
                                                    try? await DesktopCompanionClient.reclaimIdleMemory(
                                                        serverURL: store.remoteConnection.serverURL,
                                                        token: store.desktopBearerToken
                                                    )
                                                    await store.syncDesktopStudio()
                                                }
                                            }
                                            .font(.caption2.weight(.semibold))
                                            .buttonStyle(.bordered)
                                            .controlSize(.mini)
                                        }
                                    }
                                }
                            }
                        }

                        // 3. Clean Grouped Studio Preferences
                        VStack(alignment: .leading, spacing: 10) {
                            Text(store.language == .zhCN ? "工作台设置" : "Studio Preferences")
                                .font(.subheadline.weight(.semibold))
                                .foregroundStyle(.secondary)
                                .padding(.horizontal, 2)

                            SurfaceCard(cornerRadius: 18, padding: 0) {
                                VStack(spacing: 0) {
                                    // AI Model Config Row
                                    Button {
                                        MoltskinHaptics.light()
                                        showAISheet = true
                                    } label: {
                                        HStack(spacing: 12) {
                                            Image(systemName: "cpu.fill")
                                                .font(.system(size: 14, weight: .semibold))
                                                .foregroundStyle(MoltskinTheme.brand)
                                                .frame(width: 30, height: 30)
                                                .background(MoltskinTheme.brandSoft, in: RoundedRectangle(cornerRadius: 8, style: .continuous))
                                            VStack(alignment: .leading, spacing: 1) {
                                                Text(store.tr(.aiModelSettings))
                                                    .font(.subheadline.weight(.medium))
                                                    .foregroundStyle(.primary)
                                                Text(store.agentSettings.modelName)
                                                    .font(.caption2.monospaced())
                                                    .foregroundStyle(.secondary)
                                            }
                                            Spacer()
                                            Text(store.llmAPIKey.isEmpty ? (store.language == .zhCN ? "本地模式" : "Local") : "API Ready")
                                                .font(.caption2.weight(.semibold))
                                                .foregroundStyle(store.llmAPIKey.isEmpty ? .secondary : MoltskinTheme.success)
                                            Image(systemName: "chevron.right")
                                                .font(.caption2.weight(.bold))
                                                .foregroundStyle(.tertiary)
                                        }
                                        .padding(.horizontal, 14)
                                        .padding(.vertical, 12)
                                    }
                                    .buttonStyle(.plain)

                                    Divider().padding(.leading, 56)

                                    // 20-Language Picker Row
                                    HStack(spacing: 12) {
                                        Image(systemName: "globe")
                                            .font(.system(size: 14, weight: .semibold))
                                            .foregroundStyle(MoltskinTheme.teal)
                                            .frame(width: 30, height: 30)
                                            .background(MoltskinTheme.teal.opacity(0.12), in: RoundedRectangle(cornerRadius: 8, style: .continuous))
                                        Text(store.tr(.languageSetting))
                                            .font(.subheadline.weight(.medium))
                                        Spacer()
                                        Picker("", selection: $store.language) {
                                            ForEach(AppLanguage.allCases) { lang in
                                                Text("\(lang.nativeDisplayName) (\(lang.rawValue))").tag(lang)
                                            }
                                        }
                                        .labelsHidden()
                                        .onChange(of: store.language) { _, _ in
                                            store.save()
                                        }
                                    }
                                    .padding(.horizontal, 14)
                                    .padding(.vertical, 8)

                                    Divider().padding(.leading, 56)

                                    // Appearance Switcher (System / Light / Dark)
                                    HStack(spacing: 12) {
                                        Image(systemName: "circle.lefthalf.filled")
                                            .font(.system(size: 14, weight: .semibold))
                                            .foregroundStyle(MoltskinTheme.indigo)
                                            .frame(width: 30, height: 30)
                                            .background(MoltskinTheme.indigo.opacity(0.12), in: RoundedRectangle(cornerRadius: 8, style: .continuous))
                                        Text(store.language == .zhCN ? "外观主题" : "Appearance")
                                            .font(.subheadline.weight(.medium))
                                        Spacer()
                                        Picker("", selection: $store.appearanceMode) {
                                            Text(store.language == .zhCN ? "自动" : "Auto").tag(0)
                                            Text(store.language == .zhCN ? "浅色" : "Light").tag(1)
                                            Text(store.language == .zhCN ? "深色" : "Dark").tag(2)
                                        }
                                        .pickerStyle(.segmented)
                                        .frame(width: 150)
                                    }
                                    .padding(.horizontal, 14)
                                    .padding(.vertical, 10)
                                }
                            }
                        }
                    }
                    .padding(.horizontal, 16)
                    .padding(.vertical, 12)
                }
                .background(MoltskinTheme.canvas)
            }
            .navigationTitle(store.tr(.tabStudio))
            .sheet(isPresented: $showAddVaultSheet) {
                AddVaultCredentialSheet(store: store)
            }
            .sheet(isPresented: $showDesktopSheet) {
                DesktopPairingSheet(store: store)
            }
            .sheet(isPresented: $showAISheet) {
                AIModelConfigSheet(store: store)
            }
        }
    }
}

/// 1Password-grade 2FA TOTP card with formatted 3+3 code, animated 30s countdown ring & 1-tap haptic copy.
private struct VaultAuthenticatorCard: View {
    @Bindable var store: AppStoreState
    let item: VaultCredential
    let now: Date
    @State private var copied = false

    private func formattedCode(_ raw: String) -> String {
        guard raw.count == 6 else { return raw }
        return "\(raw.prefix(3)) \(raw.suffix(3))"
    }

    var body: some View {
        let totpRaw = store.decryptSecret(item.encryptedTOTPSecret)
        let totpTuple = totpRaw.isEmpty ? nil : TOTPGenerator.generate(secretOrURI: totpRaw, at: now)

        SurfaceCard(cornerRadius: 18, padding: 14) {
            HStack(spacing: 12) {
                ZStack {
                    RoundedRectangle(cornerRadius: 11, style: .continuous)
                        .fill(MoltskinTheme.brandSoft)
                        .frame(width: 40, height: 40)
                    Text(String(item.title.prefix(1)).uppercased())
                        .font(.system(size: 17, weight: .bold, design: .rounded))
                        .foregroundStyle(MoltskinTheme.brand)
                }

                VStack(alignment: .leading, spacing: 3) {
                    Text(item.title)
                        .font(.subheadline.weight(.semibold))
                        .lineLimit(1)
                    Text("\(item.username) · \(item.domain)")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }

                Spacer(minLength: 6)

                if let otp = totpTuple {
                    Button {
                        UIPasteboard.general.string = otp.code
                        MoltskinHaptics.success()
                        withAnimation(.spring(duration: 0.25)) { copied = true }
                        Task { @MainActor in
                            try? await Task.sleep(for: .seconds(1.4))
                            withAnimation { copied = false }
                        }
                    } label: {
                        HStack(spacing: 8) {
                            Text(copied ? (store.language == .zhCN ? "已复制" : "Copied") : formattedCode(otp.code))
                                .font(.system(size: 16, weight: .bold, design: .monospaced).monospacedDigit())
                                .foregroundStyle(copied ? MoltskinTheme.success : .primary)
                            TOTPRingView(remainingSeconds: otp.remainingSeconds)
                        }
                        .padding(.horizontal, 10)
                        .padding(.vertical, 6)
                        .background(MoltskinTheme.subtleFill, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
                    }
                    .buttonStyle(.plain)
                }
            }
        }
        .contextMenu {
            Button(role: .destructive) {
                store.vaultItems.removeAll { $0.id == item.id }
                store.save()
            } label: {
                Label(store.language == .zhCN ? "删除密钥" : "Delete Entry", systemImage: "trash")
            }
        }
    }
}

private struct DesktopPairingSheet: View {
    @Bindable var store: AppStoreState
    @Environment(\.dismiss) private var dismiss
    @State private var desktopTokenDraft: String = ""
    @State private var pairURIDraft: String = ""

    var body: some View {
        NavigationStack {
            Form {
                Section(store.tr(.desktopCompanion)) {
                    TextField("http://192.168.1.10:8765", text: $store.remoteConnection.serverURL)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                    SecureField(store.tr(.desktopTokenPlaceholder), text: $desktopTokenDraft)
                        .textInputAutocapitalization(.never)
                    TextField(store.tr(.pastePairURIPlaceholder), text: $pairURIDraft)
                        .font(.caption)
                        .textInputAutocapitalization(.never)
                }

                Section {
                    Button {
                        if !pairURIDraft.isEmpty, let url = URL(string: pairURIDraft) {
                            store.handleIncomingURL(url)
                        } else {
                            store.desktopBearerToken = desktopTokenDraft
                            store.save()
                            Task { await store.syncDesktopStudio() }
                        }
                        MoltskinHaptics.success()
                        dismiss()
                    } label: {
                        Text(store.tr(.pairNow))
                            .frame(maxWidth: .infinity)
                            .fontWeight(.semibold)
                    }
                }
            }
            .navigationTitle(store.tr(.desktopCompanion))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(store.language == .zhCN ? "关闭" : "Close") { dismiss() }
                }
            }
            .onAppear {
                desktopTokenDraft = store.desktopBearerToken
            }
        }
    }
}

private struct AIModelConfigSheet: View {
    @Bindable var store: AppStoreState
    @Environment(\.dismiss) private var dismiss
    @State private var apiKeyDraft: String = ""

    var body: some View {
        NavigationStack {
            Form {
                Section(store.tr(.aiModelSettings)) {
                    TextField("Base URL", text: $store.agentSettings.baseURL)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                    TextField("Model Name", text: $store.agentSettings.modelName)
                        .textInputAutocapitalization(.never)
                    SecureField("API Key (DeepSeek / OpenAI / OpenRouter)", text: $apiKeyDraft)
                        .textInputAutocapitalization(.never)
                }
            }
            .navigationTitle(store.tr(.aiModelSettings))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(store.language == .zhCN ? "取消" : "Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(store.language == .zhCN ? "保存" : "Save") {
                        store.llmAPIKey = apiKeyDraft
                        store.save()
                        MoltskinHaptics.success()
                        dismiss()
                    }
                    .fontWeight(.semibold)
                }
            }
            .onAppear {
                apiKeyDraft = store.llmAPIKey
            }
        }
    }
}

private struct AddVaultCredentialSheet: View {
    @Bindable var store: AppStoreState
    @Environment(\.dismiss) private var dismiss
    @State private var title = ""
    @State private var domain = ""
    @State private var username = ""
    @State private var password = ""
    @State private var totpSecret = ""

    var body: some View {
        NavigationStack {
            Form {
                TextField(store.language == .zhCN ? "名称（如 Gmail 美区 #1）" : "Label", text: $title)
                TextField(store.language == .zhCN ? "域名（如 google.com）" : "Domain", text: $domain)
                    .textInputAutocapitalization(.never)
                TextField(store.language == .zhCN ? "账号 / 邮箱" : "Username / Email", text: $username)
                    .textInputAutocapitalization(.never)
                SecureField(store.language == .zhCN ? "密码" : "Password", text: $password)
                TextField("2FA TOTP Secret / otpauth://", text: $totpSecret)
                    .font(.footnote.monospaced())
                    .textInputAutocapitalization(.never)
            }
            .navigationTitle(store.tr(.addVaultSecret))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(store.language == .zhCN ? "取消" : "Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(store.language == .zhCN ? "保存" : "Save") {
                        let encPass = store.encryptSecret(password)
                        let encTOTP = totpSecret.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                            ? nil
                            : store.encryptSecret(totpSecret)
                        let cred = VaultCredential(
                            title: title.isEmpty ? domain : title,
                            domain: domain,
                            username: username,
                            encryptedPassword: encPass,
                            encryptedTOTPSecret: encTOTP
                        )
                        store.vaultItems.insert(cred, at: 0)
                        store.save()
                        MoltskinHaptics.success()
                        dismiss()
                    }
                    .fontWeight(.semibold)
                    .disabled(username.isEmpty && password.isEmpty)
                }
            }
        }
    }
}

/// Live Remote Touch Viewport Takeover for full 42-patch Desktop Chromium windows.
struct RemoteViewportTakeoverSheet: View {
    @Bindable var store: AppStoreState
    let profile: DesktopRemoteProfile
    @Environment(\.dismiss) private var dismiss

    @State private var frameImage: UIImage?
    @State private var remoteURLInput: String = ""
    @State private var statusText: String = "Connecting to Desktop Chromium..."

    var body: some View {
        NavigationStack {
            VStack(spacing: 12) {
                HStack(spacing: 8) {
                    TextField("https://...", text: $remoteURLInput)
                        .font(.footnote)
                        .textFieldStyle(.roundedBorder)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                        .onSubmit {
                            Task {
                                try? await DesktopCompanionClient.sendRemoteNavigate(
                                    serverURL: store.remoteConnection.serverURL,
                                    token: store.desktopBearerToken,
                                    profileID: profile.id,
                                    urlString: remoteURLInput
                                )
                                await refreshFrame()
                            }
                        }
                    Button {
                        Task { await refreshFrame() }
                    } label: {
                        Image(systemName: "arrow.clockwise")
                    }
                    .buttonStyle(.bordered)
                }
                .padding(.horizontal)

                GeometryReader { geo in
                    ZStack {
                        RoundedRectangle(cornerRadius: 14)
                            .fill(Color.black.opacity(0.92))
                        if let img = frameImage {
                            Image(uiImage: img)
                                .resizable()
                                .scaledToFit()
                                .clipShape(RoundedRectangle(cornerRadius: 12))
                                .contentShape(Rectangle())
                                .gesture(
                                    SpatialTapGesture().onEnded { event in
                                        let scaleX = img.size.width / max(1, geo.size.width)
                                        let scaleY = img.size.height / max(1, geo.size.height)
                                        let rx = Int(event.location.x * scaleX)
                                        let ry = Int(event.location.y * scaleY)
                                        Task {
                                            try? await DesktopCompanionClient.sendRemoteTap(
                                                serverURL: store.remoteConnection.serverURL,
                                                token: store.desktopBearerToken,
                                                profileID: profile.id,
                                                x: rx,
                                                y: ry
                                            )
                                            try? await Task.sleep(for: .milliseconds(350))
                                            await refreshFrame()
                                        }
                                    }
                                )
                        } else {
                            VStack(spacing: 10) {
                                ProgressView().tint(.white)
                                Text(statusText)
                                    .font(.caption)
                                    .foregroundStyle(.white.opacity(0.75))
                            }
                        }
                    }
                }
                .padding(.horizontal)
            }
            .navigationTitle("Remote · \(profile.name)")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
            .task {
                while !Task.isCancelled {
                    await refreshFrame()
                    try? await Task.sleep(for: .milliseconds(1100))
                }
            }
        }
    }

    private func refreshFrame() async {
        do {
            let jpeg = try await DesktopCompanionClient.captureScreenshot(
                serverURL: store.remoteConnection.serverURL,
                token: store.desktopBearerToken,
                profileID: profile.id
            )
            if let decoded = UIImage(data: jpeg) {
                self.frameImage = decoded
            }
        } catch {
            self.statusText = error.localizedDescription
        }
    }
}
