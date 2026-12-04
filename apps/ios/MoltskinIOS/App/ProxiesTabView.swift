import MoltskinKit
import SwiftUI
import UIKit

struct ProxiesTabView: View {
    @Bindable var store: AppStoreState
    @State private var showImportSheet = false
    @State private var schemeFilter: String = "ALL"
    @State private var clipboardBanner: String?

    private var filteredProxies: [ProxyConfigItem] {
        store.proxies.filter { px in
            schemeFilter == "ALL" || px.scheme.rawValue.uppercased() == schemeFilter
        }
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 14) {
                    // 1-Tap Clipboard Quick Import Card
                    SurfaceCard(cornerRadius: 16, padding: 13) {
                        HStack(spacing: 12) {
                            Image(systemName: "doc.on.clipboard.fill")
                                .font(.system(size: 16, weight: .semibold))
                                .foregroundStyle(MoltskinTheme.teal)
                                .frame(width: 38, height: 38)
                                .background(MoltskinTheme.teal.opacity(0.12), in: RoundedRectangle(cornerRadius: 10, style: .continuous))

                            VStack(alignment: .leading, spacing: 2) {
                                Text(store.language == .zhCN ? "从剪贴板一键识别导入" : "1-Tap Clipboard Proxy Import")
                                    .font(.subheadline.weight(.semibold))
                                Text(clipboardBanner ?? (store.language == .zhCN ? "支持 Decodo curl · SOCKS5 · host:port:user:pass" : "Supports Decodo curl · SOCKS5 · host:port:user:pass"))
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                                    .lineLimit(1)
                            }
                            Spacer()
                            Button(store.language == .zhCN ? "读取" : "Paste") {
                                importFromClipboard()
                            }
                            .font(.caption.weight(.semibold))
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(MoltskinTheme.teal, in: Capsule())
                            .foregroundStyle(.white)
                            .buttonStyle(.plain)
                        }
                    }

                    if store.proxies.isEmpty {
                        emptyFormatsGuideCard
                    } else {
                        // Protocol Filter Chips
                        HStack(spacing: 8) {
                            FilterChip(title: store.language == .zhCN ? "全部" : "All", count: store.proxies.count, selected: schemeFilter == "ALL") {
                                schemeFilter = "ALL"
                            }
                            FilterChip(title: "SOCKS5", selected: schemeFilter == "SOCKS5") {
                                schemeFilter = "SOCKS5"
                            }
                            FilterChip(title: "HTTP", selected: schemeFilter == "HTTP") {
                                schemeFilter = "HTTP"
                            }
                            Spacer()
                        }

                        ForEach(filteredProxies) { px in
                            proxyCard(px)
                        }
                    }
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 10)
            }
            .background(MoltskinTheme.canvas)
            .navigationTitle(store.tr(.tabProxies))
            .toolbar {
                if !store.proxies.isEmpty {
                    ToolbarItem(placement: .topBarLeading) {
                        Button {
                            MoltskinHaptics.light()
                            Task { await store.checkAllProxiesConcurrently() }
                        } label: {
                            if store.isCheckingProxies {
                                ProgressView().controlSize(.small)
                            } else {
                                Image(systemName: "bolt.horizontal.circle")
                            }
                        }
                    }
                }
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        MoltskinHaptics.light()
                        showImportSheet = true
                    } label: {
                        Image(systemName: "plus")
                            .font(.system(size: 15, weight: .bold))
                    }
                }
            }
            .sheet(isPresented: $showImportSheet) {
                SmartPasteProxySheet(store: store)
            }
        }
    }

    private var emptyFormatsGuideCard: some View {
        SurfaceCard(cornerRadius: 18, padding: 16) {
            VStack(alignment: .leading, spacing: 14) {
                HStack(spacing: 10) {
                    Image(systemName: "network.badge.shield.half.filled")
                        .font(.title2)
                        .foregroundStyle(MoltskinTheme.brand)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(store.language == .zhCN ? "单窗口原生代理隔离" : "Per-Workspace Native Proxy")
                            .font(.subheadline.weight(.bold))
                        Text("iOS 17+ Network.ProxyConfiguration · Fail-Closed")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                }

                VStack(alignment: .leading, spacing: 8) {
                    formatExampleRow("curl", "curl -U \"user-region-us:pass\" -x \"isp.decodo.com:10001\"")
                    formatExampleRow("SOCKS5", "socks5://user:pass@proxy.jp.example:1080")
                    formatExampleRow("4-Part", "host:port:username:password")
                }

                Button {
                    MoltskinHaptics.light()
                    showImportSheet = true
                } label: {
                    Text(store.tr(.smartPasteProxy))
                        .font(.subheadline.weight(.semibold))
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 11)
                        .background(MoltskinTheme.brand, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
                        .foregroundStyle(.white)
                }
                .buttonStyle(.plain)
            }
        }
    }

    private func formatExampleRow(_ tag: String, _ sample: String) -> some View {
        HStack(spacing: 8) {
            Text(tag)
                .font(.system(size: 10, weight: .bold, design: .monospaced))
                .padding(.horizontal, 7)
                .padding(.vertical, 3)
                .background(MoltskinTheme.brandSoft, in: Capsule())
                .foregroundStyle(MoltskinTheme.brand)
            Text(sample)
                .font(.system(size: 11, design: .monospaced))
                .foregroundStyle(.secondary)
                .lineLimit(1)
        }
    }

    private func proxyCard(_ px: ProxyConfigItem) -> some View {
        SurfaceCard(cornerRadius: 16, padding: 13) {
            HStack(spacing: 12) {
                Text(px.flagEmoji)
                    .font(.title2)
                    .frame(width: 40, height: 40)
                    .background(MoltskinTheme.subtleFill, in: RoundedRectangle(cornerRadius: 11, style: .continuous))

                VStack(alignment: .leading, spacing: 3) {
                    HStack(spacing: 6) {
                        Text(px.name)
                            .font(.subheadline.weight(.semibold))
                            .lineLimit(1)
                        Text(px.scheme.rawValue.uppercased())
                            .font(.system(size: 9, weight: .bold, design: .monospaced))
                            .padding(.horizontal, 5)
                            .padding(.vertical, 2)
                            .background(MoltskinTheme.subtleFill, in: Capsule())
                            .foregroundStyle(.secondary)
                    }
                    Text(px.endpointSummary)
                        .font(.caption2.monospaced())
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                    if let exit = px.exitIP {
                        Text("Exit \(exit)")
                            .font(.caption2.monospaced())
                            .foregroundStyle(MoltskinTheme.brand)
                    }
                }
                Spacer()
                statusBadge(for: px)
            }
        }
        .contextMenu {
            Button(role: .destructive) {
                store.proxies.removeAll { $0.id == px.id }
                store.save()
            } label: {
                Label(store.language == .zhCN ? "删除代理" : "Delete Proxy", systemImage: "trash")
            }
        }
    }

    @ViewBuilder
    private func statusBadge(for px: ProxyConfigItem) -> some View {
        switch px.status {
        case .ok:
            Text("\(px.latencyMs ?? 0) ms")
                .font(.caption2.weight(.bold).monospacedDigit())
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(MoltskinTheme.success.opacity(0.14), in: Capsule())
                .foregroundStyle(MoltskinTheme.success)
        case .slow:
            Text("\(px.latencyMs ?? 0) ms")
                .font(.caption2.weight(.bold).monospacedDigit())
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(MoltskinTheme.warning.opacity(0.14), in: Capsule())
                .foregroundStyle(MoltskinTheme.warning)
        case .failed:
            Text("Fail")
                .font(.caption2.weight(.bold))
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(MoltskinTheme.danger.opacity(0.14), in: Capsule())
                .foregroundStyle(MoltskinTheme.danger)
        case .unchecked:
            Text("Ready")
                .font(.caption2.weight(.medium))
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(MoltskinTheme.subtleFill, in: Capsule())
                .foregroundStyle(.secondary)
        }
    }

    private func importFromClipboard() {
        let clip = UIPasteboard.general.string?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        guard !clip.isEmpty else {
            MoltskinHaptics.warning()
            clipboardBanner = store.language == .zhCN ? "剪贴板为空，请先复制代理串或 curl 命令" : "Clipboard is empty"
            return
        }
        do {
            let count = try store.importProxies(from: clip)
            MoltskinHaptics.success()
            clipboardBanner = store.language == .zhCN ? "已成功导入 \(count) 条代理" : "Imported \(count) proxy item(s)"
        } catch {
            MoltskinHaptics.warning()
            clipboardBanner = store.language == .zhCN ? "未识别到有效代理格式，请点击右上角手动粘贴" : "No valid proxy format in clipboard"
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
                    Text("• curl -U \"user-region-us:pass\" -x \"isp.decodo.com:10001\"\n• socks5://user:pass@host:1080\n• host:port:user:pass")
                }

                if let err = parseError {
                    Section {
                        Text(err)
                            .font(.caption)
                            .foregroundStyle(MoltskinTheme.danger)
                    }
                }
            }
            .navigationTitle(store.tr(.addProxy))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(store.language == .zhCN ? "取消" : "Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(store.language == .zhCN ? "导入" : "Import") {
                        do {
                            _ = try store.importProxies(from: rawText)
                            MoltskinHaptics.success()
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
