import MoltskinKit
import SwiftUI

@main
struct MoltskinIOSApp: App {
    @State private var store = AppStoreState()

    var body: some Scene {
        WindowGroup {
            RootStudioView(store: store)
                .environment(\.layoutDirection, store.language.isRTL ? .rightToLeft : .leftToRight)
                .preferredColorScheme(
                    store.appearanceMode == 1 ? .light : (store.appearanceMode == 2 ? .dark : nil)
                )
                .onOpenURL { url in
                    store.handleIncomingURL(url)
                }
        }
    }
}

struct RootStudioView: View {
    @Bindable var store: AppStoreState

    var body: some View {
        TabView(selection: $store.selectedTab) {
            WorkspacesTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabWorkspaces), systemImage: "square.stack.3d.up.fill")
                }
                .tag(0)

            AgentStudioTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabAgent), systemImage: "sparkles")
                }
                .tag(1)

            ProxiesTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabProxies), systemImage: "network.badge.shield.half.filled")
                }
                .tag(2)

            VaultAndStudioTabView(store: store)
                .tabItem {
                    Label(store.tr(.tabStudio), systemImage: "lock.shield.fill")
                }
                .tag(3)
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
