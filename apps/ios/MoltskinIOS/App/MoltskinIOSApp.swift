import MoltskinKit
import SwiftUI

@main
struct MoltskinIOSApp: App {
    @State private var store = AppStoreState()

    var body: some Scene {
        WindowGroup {
            RootStudioView(store: store)
                .environment(\.layoutDirection, store.language.isRTL ? .rightToLeft : .leftToRight)
                .onOpenURL { url in
                    store.handleIncomingURL(url)
                }
        }
    }
}

struct RootStudioView: View {
    @Bindable var store: AppStoreState

    var body: some View {
        TabView {
            WorkspacesTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabWorkspaces), systemImage: "square.stack.3d.up.fill")
                }

            AgentStudioTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabAgent), systemImage: "sparkles")
                }

            ProxiesTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabProxies), systemImage: "network.badge.shield.half.filled")
                }

            VaultAndStudioTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabStudio), systemImage: "lock.shield.fill")
                }
        }
        .tint(Color(red: 0.145, green: 0.388, blue: 0.922))
        .fullScreenCover(
            isPresented: Binding(
                get: { store.presentedWorkspaceID != nil },
                set: { if !$0 { store.presentedWorkspaceID = nil } }
            )
        ) {
            if let wsID = store.presentedWorkspaceID,
               let ws = store.workspaces.first(where: { $0.id == wsID }) {
                WorkspaceBrowserView(store: store, workspaceID: ws.id)
                    .environment(\.layoutDirection, store.language.isRTL ? .rightToLeft : .leftToRight)
            }
        }
        .alert(
            store.tr(.preflightBlockedTitle),
            isPresented: Binding(
                get: { store.preflightAlertMessage != nil },
                set: { if !$0 { store.preflightAlertMessage = nil } }
            )
        ) {
            Button("OK", role: .cancel) { store.preflightAlertMessage = nil }
        } message: {
            Text(store.preflightAlertMessage ?? "")
        }
    }
}
