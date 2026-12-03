import MoltskinKit
import SwiftUI
import UIKit

struct VaultAndStudioTabView: View {
    @Bindable var store: AppStoreState
    @State private var showAddVaultSheet = false
    @State private var apiKeyDraft: String = ""
    @State private var desktopTokenDraft: String = ""
    @State private var pairURIDraft: String = ""

    var body: some View {
        NavigationStack {
            TimelineView(.periodic(from: .now, by: 1.0)) { context in
                Form {
                    // 1. Live Fernet Vault + 2FA TOTP Authenticator
                    Section {
                        ForEach(store.vaultItems) { item in
                            VaultRowView(store: store, item: item, now: context.date)
                        }
                        .onDelete { offsets in
                            store.vaultItems.remove(atOffsets: offsets)
                            store.save()
                        }

                        Button {
                            showAddVaultSheet = true
                        } label: {
                            Label("Add Account & 2FA Secret", systemImage: "plus.circle.fill")
                        }
                    } header: {
                        Text(store.tr(.vaultAnd2FA))
                    } footer: {
                        Text("Encrypted at rest with desktop-compatible Fernet (AES-128-CBC + HMAC-SHA256) backed by iOS Keychain.")
                    }

                    // 2. Desktop Moltskin Studio Companion
                    Section(store.tr(.desktopCompanion)) {
                        TextField("Desktop URL (e.g. http://192.168.1.10:8765)", text: $store.remoteConnection.serverURL)
                            .keyboardType(.URL)
                            .textInputAutocapitalization(.never)
                            .autocorrectionDisabled()

                        SecureField("Desktop Bearer Token", text: $desktopTokenDraft)
                            .textInputAutocapitalization(.never)
                            .onChange(of: desktopTokenDraft) { _, val in
                                store.desktopBearerToken = val
                            }

                        HStack {
                            TextField("Paste moltskin://pair?...", text: $pairURIDraft)
                                .font(.caption)
                                .textInputAutocapitalization(.never)
                            if !pairURIDraft.isEmpty {
                                Button("Apply") {
                                    if let url = URL(string: pairURIDraft) {
                                        store.handleIncomingURL(url)
                                        desktopTokenDraft = store.desktopBearerToken
                                        pairURIDraft = ""
                                    }
                                }
                                .buttonStyle(.bordered)
                                .controlSize(.small)
                            }
                        }

                        HStack {
                            Button(store.tr(.pairNow)) {
                                Task { await store.syncDesktopStudio() }
                            }
                            Spacer()
                            if let pool = store.remoteMemoryPool {
                                Text("RAM: \(pool.residentCount)/\(pool.maxResident) · Saved \(pool.savedMB) MB")
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                            }
                        }

                        if store.remoteMemoryPool != nil {
                            Button(store.tr(.hibernateIdle)) {
                                Task {
                                    try? await DesktopCompanionClient.reclaimIdleMemory(
                                        serverURL: store.remoteConnection.serverURL,
                                        token: store.desktopBearerToken
                                    )
                                    await store.syncDesktopStudio()
                                }
                            }
                        }
                    }

                    // 3. AI Browser Agent Model Config
                    Section(store.tr(.aiModelSettings)) {
                        TextField("OpenAI-Compatible Base URL", text: $store.agentSettings.baseURL)
                            .keyboardType(.URL)
                            .textInputAutocapitalization(.never)
                        TextField("Model Name", text: $store.agentSettings.modelName)
                            .textInputAutocapitalization(.never)
                        SecureField("API Key (DeepSeek / OpenAI / OpenRouter)", text: $apiKeyDraft)
                            .textInputAutocapitalization(.never)
                            .onChange(of: apiKeyDraft) { _, newVal in
                                store.llmAPIKey = newVal
                            }
                    }

                    // 4. 20-Language Flagship Selector (with Live RTL Mirroring)
                    Section(store.tr(.languageSetting)) {
                        Picker(store.tr(.languageSetting), selection: $store.language) {
                            ForEach(AppLanguage.allCases) { lang in
                                Text("\(lang.nativeDisplayName) (\(lang.rawValue))").tag(lang)
                            }
                        }
                        .onChange(of: store.language) { _, _ in
                            store.save()
                        }
                    }
                }
            }
            .navigationTitle(store.tr(.tabStudio))
            .onAppear {
                apiKeyDraft = store.llmAPIKey
                desktopTokenDraft = store.desktopBearerToken
            }
            .sheet(isPresented: $showAddVaultSheet) {
                AddVaultCredentialSheet(store: store)
            }
        }
    }
}

private struct VaultRowView: View {
    @Bindable var store: AppStoreState
    let item: VaultCredential
    let now: Date
    @State private var copied = false

    var body: some View {
        let totpRaw = store.decryptSecret(item.encryptedTOTPSecret)
        let totpTuple = totpRaw.isEmpty ? nil : TOTPGenerator.generate(secretOrURI: totpRaw, at: now)

        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 3) {
                Text(item.title)
                    .font(.subheadline.weight(.semibold))
                Text("\(item.username) · \(item.domain)")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            Spacer()
            if let otp = totpTuple {
                Button {
                    UIPasteboard.general.string = otp.code
                    copied = true
                    Task { @MainActor in
                        try? await Task.sleep(for: .seconds(1.2))
                        copied = false
                    }
                } label: {
                    HStack(spacing: 6) {
                        Text(copied ? "Copied" : otp.code)
                            .font(.subheadline.weight(.bold).monospacedDigit())
                        Text("\(otp.remainingSeconds)s")
                            .font(.caption2.monospacedDigit())
                            .foregroundStyle(otp.remainingSeconds <= 5 ? .red : .secondary)
                    }
                    .padding(.horizontal, 10)
                    .padding(.vertical, 6)
                    .background(Color.blue.opacity(0.1), in: Capsule())
                }
                .buttonStyle(.plain)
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
                TextField("Label (e.g. Gmail US #1)", text: $title)
                TextField("Domain (e.g. google.com)", text: $domain)
                    .textInputAutocapitalization(.never)
                TextField("Username / Email", text: $username)
                    .textInputAutocapitalization(.never)
                SecureField("Password", text: $password)
                TextField("2FA TOTP Secret or otpauth:// URI", text: $totpSecret)
                    .font(.footnote.monospaced())
                    .textInputAutocapitalization(.never)
            }
            .navigationTitle("New Vault Entry")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save") {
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
