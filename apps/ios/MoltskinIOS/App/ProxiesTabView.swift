import MoltskinKit
import SwiftUI

struct ProxiesTabView: View {
    @Bindable var store: AppStoreState
    @State private var showImportSheet = false

    var body: some View {
        NavigationStack {
            Group {
                if store.proxies.isEmpty {
                    ContentUnavailableView {
                        Label(store.tr(.tabProxies), systemImage: "network.badge.shield.half.filled")
                    } description: {
                        Text("Supports HTTP, HTTPS & SOCKS5 per-workspace isolation via iOS 17 Network.ProxyConfiguration.\nPaste Decodo / Oxylabs / Smartproxy curl snippets directly.")
                    } actions: {
                        Button(store.tr(.smartPasteProxy)) {
                            showImportSheet = true
                        }
                        .buttonStyle(.borderedProminent)
                    }
                } else {
                    List {
                        ForEach(store.proxies) { px in
                            HStack(spacing: 12) {
                                Text(px.flagEmoji)
                                    .font(.title2)
                                VStack(alignment: .leading, spacing: 3) {
                                    Text(px.name)
                                        .font(.subheadline.weight(.semibold))
                                    Text(px.endpointSummary)
                                        .font(.caption.monospaced())
                                        .foregroundStyle(.secondary)
                                    if let exit = px.exitIP {
                                        Text("Exit IP: \(exit)")
                                            .font(.caption2.monospaced())
                                            .foregroundStyle(.blue)
                                    }
                                }
                                Spacer()
                                statusBadge(for: px)
                            }
                            .padding(.vertical, 4)
                        }
                        .onDelete { offsets in
                            store.proxies.remove(atOffsets: offsets)
                            store.save()
                        }
                    }
                }
            }
            .navigationTitle(store.tr(.tabProxies))
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    if !store.proxies.isEmpty {
                        Button {
                            Task { await store.checkAllProxiesConcurrently() }
                        } label: {
                            if store.isCheckingProxies {
                                ProgressView().controlSize(.small)
                            } else {
                                Label(store.tr(.checkAllProxies), systemImage: "bolt.horizontal.circle")
                            }
                        }
                    }
                }
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        showImportSheet = true
                    } label: {
                        Label(store.tr(.addProxy), systemImage: "plus.circle.fill")
                    }
                }
            }
            .sheet(isPresented: $showImportSheet) {
                SmartPasteProxySheet(store: store)
            }
        }
    }

    @ViewBuilder
    private func statusBadge(for px: ProxyConfigItem) -> some View {
        switch px.status {
        case .ok:
            Text("\(px.latencyMs ?? 0) ms")
                .font(.caption2.weight(.semibold).monospacedDigit())
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(Color.green.opacity(0.14), in: Capsule())
                .foregroundStyle(.green)
        case .slow:
            Text("\(px.latencyMs ?? 0) ms")
                .font(.caption2.weight(.semibold).monospacedDigit())
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(Color.orange.opacity(0.14), in: Capsule())
                .foregroundStyle(.orange)
        case .failed:
            Text("Failed")
                .font(.caption2.weight(.semibold))
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(Color.red.opacity(0.14), in: Capsule())
                .foregroundStyle(.red)
        case .unchecked:
            Text("Ready")
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
    }
}

private struct SmartPasteProxySheet: View {
    @Bindable var store: AppStoreState
    @Environment(\.dismiss) private var dismiss
    @State private var rawText = ""
    @State private var parseError: String?

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextEditor(text: $rawText)
                        .font(.footnote.monospaced())
                        .frame(minHeight: 160)
                } header: {
                    Text(store.tr(.smartPasteProxy))
                } footer: {
                    Text("Examples:\n• curl -U \"user-region-us-ip-48.45.79.140:pass\" -x \"isp.decodo.com:10001\"\n• socks5://user:pass@host:1080\n• host:port:user:pass")
                }

                if let err = parseError {
                    Section {
                        Text(err)
                            .font(.caption)
                            .foregroundStyle(.red)
                    }
                }
            }
            .navigationTitle(store.tr(.addProxy))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Import") {
                        do {
                            _ = try store.importProxies(from: rawText)
                            dismiss()
                        } catch {
                            parseError = error.localizedDescription
                        }
                    }
                    .fontWeight(.semibold)
                    .disabled(rawText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
            }
        }
    }
}
