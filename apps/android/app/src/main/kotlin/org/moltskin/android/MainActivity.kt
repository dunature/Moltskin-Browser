package org.moltskin.android

import android.app.Activity
import android.content.Intent
import android.net.VpnService
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.AutoAwesome
import androidx.compose.material.icons.rounded.Layers
import androidx.compose.material.icons.rounded.Public
import androidx.compose.material.icons.rounded.Shield
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.unit.LayoutDirection
import org.moltskin.core.L10nKey

class MainActivity : ComponentActivity() {
    private lateinit var studioState: StudioState

    private val vpnPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK) {
            startVpnService()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        studioState = StudioState(applicationContext)
        intent?.dataString?.let { studioState.handleIncomingDeepLink(it) }

        setContent {
            val state = remember { studioState }
            val layoutDir = if (state.language.isRTL) LayoutDirection.Rtl else LayoutDirection.Ltr
            val colors = lightColorScheme(
                primary = Color(0xFF2563EB),
                secondary = Color(0xFF0D9488),
                tertiary = Color(0xFF4F46E5),
                background = Color(0xFFF3F5F9),
                surface = Color(0xFFFFFFFF),
            )

            CompositionLocalProvider(LocalLayoutDirection provides layoutDir) {
                MaterialTheme(colorScheme = colors) {
                    val activeWs = state.presentedWorkspaceId?.let { id ->
                        state.workspaces.firstOrNull { it.id == id }
                    }
                    if (activeWs != null) {
                        WorkspaceBrowserScreen(
                            state = state,
                            workspace = activeWs,
                            onClose = { state.presentedWorkspaceId = null },
                        )
                    } else {
                        Scaffold(
                            containerColor = Color(0xFFF3F5F9),
                            bottomBar = {
                                NavigationBar(containerColor = Color.White) {
                                    val tabs = listOf(
                                        Triple(0, state.tr(L10nKey.TAB_WORKSPACES), Icons.Rounded.Layers),
                                        Triple(1, state.tr(L10nKey.TAB_AGENT), Icons.Rounded.AutoAwesome),
                                        Triple(2, state.tr(L10nKey.TAB_PROXIES), Icons.Rounded.Public),
                                        Triple(3, state.tr(L10nKey.TAB_STUDIO), Icons.Rounded.Shield),
                                    )
                                    tabs.forEach { (idx, label, icon) ->
                                        NavigationBarItem(
                                            selected = state.selectedTab == idx,
                                            onClick = { state.selectedTab = idx },
                                            icon = { Icon(icon, contentDescription = label) },
                                            label = { Text(label, maxLines = 1) },
                                        )
                                    }
                                }
                            },
                        ) { innerPadding ->
                            Box(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .padding(innerPadding)
                            ) {
                                when (state.selectedTab) {
                                    0 -> WorkspacesTab(state = state)
                                    1 -> AgentStudioTab(state = state)
                                    2 -> ProxiesTab(state = state)
                                    else -> VaultAndStudioTab(
                                        state = state,
                                        onToggleVpnGuard = { toggleVpnGuard() },
                                    )
                                }
                            }
                        }
                    }

                    state.preflightAlertMessage?.let { msg ->
                        AlertDialog(
                            onDismissRequest = { state.preflightAlertMessage = null },
                            title = { Text(state.tr(L10nKey.PREFLIGHT_BLOCKED_TITLE)) },
                            text = { Text(msg) },
                            confirmButton = {
                                TextButton(onClick = { state.preflightAlertMessage = null }) {
                                    Text("OK")
                                }
                            },
                        )
                    }
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        intent.dataString?.let { studioState.handleIncomingDeepLink(it) }
    }

    private fun toggleVpnGuard() {
        if (MoltskinVpnService.isRunning.value) {
            val stopIntent = Intent(this, MoltskinVpnService::class.java).apply {
                action = MoltskinVpnService.ACTION_STOP
            }
            startService(stopIntent)
            return
        }
        val prep = VpnService.prepare(this)
        if (prep != null) {
            vpnPermissionLauncher.launch(prep)
        } else {
            startVpnService()
        }
    }

    private fun startVpnService() {
        val intent = Intent(this, MoltskinVpnService::class.java).apply {
            action = MoltskinVpnService.ACTION_START
        }
        startForegroundService(intent)
    }
}
