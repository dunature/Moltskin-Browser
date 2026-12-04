package org.moltskin.android

import android.content.Intent
import android.provider.Settings
import android.webkit.WebView
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.AutoAwesome
import androidx.compose.material.icons.rounded.Bolt
import androidx.compose.material.icons.rounded.Computer
import androidx.compose.material.icons.rounded.Delete
import androidx.compose.material.icons.rounded.OpenInNew
import androidx.compose.material.icons.rounded.PhoneAndroid
import androidx.compose.material.icons.rounded.Public
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.Security
import androidx.compose.material.icons.rounded.ShoppingBag
import androidx.compose.material.icons.rounded.SystemUpdate
import androidx.compose.material.icons.rounded.VerifiedUser
import androidx.compose.material.icons.rounded.Videocam
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.moltskin.core.AgentGovernanceMode
import org.moltskin.core.AppLanguage
import org.moltskin.core.BrowserTabItem
import org.moltskin.core.L10nKey
import org.moltskin.core.ProxyHealthStatus
import org.moltskin.core.TotpGenerator
import org.moltskin.core.VaultCredential
import org.moltskin.core.WorkspaceProfile

@Composable
fun WorkspacesTab(state: StudioState) {
    val scope = rememberCoroutineScope()
    var showCreateDialog by remember { mutableStateOf(false) }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text("Moltskin", fontSize = 28.sp, fontWeight = FontWeight.ExtraBold, color = Color(0xFF0F172A))
                Surface(
                    onClick = { showCreateDialog = true },
                    color = Color(0xFF2563EB),
                    shape = CircleShape,
                ) {
                    Icon(Icons.Rounded.Add, contentDescription = state.tr(L10nKey.NEW_WORKSPACE), tint = Color.White, modifier = Modifier.padding(8.dp))
                }
            }
        }

        // Studio Summary Card
        item {
            Card(
                colors = CardDefaults.cardColors(containerColor = Color.White),
                shape = RoundedCornerShape(20.dp),
            ) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Row(verticalAlignment = Alignment.Top) {
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text("Moltskin Studio · Android GitHub Edition", color = Color(0xFF2563EB), fontWeight = FontWeight.Bold, fontSize = 14.sp)
                            Text(state.tr(L10nKey.WORKSPACES_SUBTITLE), color = Color(0xFF64748B), fontSize = 12.sp)
                        }
                        Icon(Icons.Rounded.VerifiedUser, contentDescription = null, tint = Color(0xFF16A34A))
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                        KpiPill(state.tr(L10nKey.ISOLATED_SANDBOX_BADGE), "${state.workspaces.size}", Color(0xFF2563EB), Modifier.weight(1f))
                        KpiPill(state.tr(L10nKey.TAB_PROXIES), "${state.proxies.size}", Color(0xFF0D9488), Modifier.weight(1f))
                        KpiPill(state.tr(L10nKey.VAULT_SHORT), "${state.vaultItems.size}", Color(0xFF4F46E5), Modifier.weight(1f))
                    }
                }
            }
        }

        item {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Icon(Icons.Rounded.PhoneAndroid, contentDescription = null, modifier = Modifier.size(18.dp))
                Text(state.tr(L10nKey.LOCAL_SANDBOXES), fontWeight = FontWeight.Bold, fontSize = 16.sp)
                Spacer(Modifier.weight(1f))
                Surface(color = Color(0xFFDBEAFE), shape = CircleShape) {
                    Text("${state.workspaces.size}", color = Color(0xFF2563EB), fontSize = 12.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(horizontal = 9.dp, vertical = 2.dp))
                }
            }
        }

        items(state.workspaces, key = { it.id }) { ws ->
            val px = state.proxyFor(ws)
            Card(
                colors = CardDefaults.cardColors(containerColor = Color.White),
                shape = RoundedCornerShape(18.dp),
            ) {
                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Surface(color = Color(0xFFEFF6FF), shape = RoundedCornerShape(12.dp), modifier = Modifier.size(42.dp)) {
                            Box(contentAlignment = Alignment.Center) {
                                val icon = when (ws.iconKey) {
                                    "video" -> Icons.Rounded.Videocam
                                    "bag" -> Icons.Rounded.ShoppingBag
                                    else -> Icons.Rounded.AutoAwesome
                                }
                                Icon(icon, contentDescription = null, tint = Color(0xFF2563EB))
                            }
                        }
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text(ws.name, fontWeight = FontWeight.Bold, fontSize = 15.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                                Surface(color = Color(0xFFF1F5F9), shape = CircleShape) {
                                    Text(ws.profileStoreKey.take(10), fontFamily = FontFamily.Monospace, fontSize = 11.sp, modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp))
                                }
                                Text(ws.preferredLanguage, fontSize = 11.sp, color = Color(0xFF64748B))
                            }
                        }
                        IconButton(onClick = { state.deleteWorkspace(ws.id) }) {
                            Icon(Icons.Rounded.Delete, contentDescription = "Delete", tint = Color(0xFF94A3B8), modifier = Modifier.size(18.dp))
                        }
                    }
                    HorizontalDivider(color = Color(0xFFF1F5F9))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            px?.let { "${it.flagEmoji} ${it.exitIP ?: it.host}:${it.port}" } ?: "🌐 ${state.tr(L10nKey.DIRECT_CHROME_NATIVE)}",
                            fontSize = 12.sp,
                            color = Color(0xFF64748B),
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                        Button(
                            onClick = { scope.launch { state.openWorkspaceWithGate(ws) } },
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2563EB)),
                            shape = CircleShape,
                            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 6.dp),
                        ) {
                            Icon(Icons.Rounded.OpenInNew, contentDescription = null, modifier = Modifier.size(14.dp))
                            Spacer(Modifier.width(5.dp))
                            Text(state.tr(L10nKey.OPEN_BROWSER), fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                        }
                    }
                }
            }
        }

        // Paired Desktop Section
        item {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Icon(Icons.Rounded.Computer, contentDescription = null, modifier = Modifier.size(18.dp))
                Text(state.tr(L10nKey.REMOTE_DESKTOP_WINDOWS), fontWeight = FontWeight.Bold, fontSize = 16.sp)
                Spacer(Modifier.weight(1f))
                IconButton(onClick = { scope.launch { state.syncDesktopStudio() } }) {
                    Icon(Icons.Rounded.Refresh, contentDescription = "Sync", tint = Color(0xFF2563EB))
                }
            }
            Card(
                colors = CardDefaults.cardColors(containerColor = Color.White),
                shape = RoundedCornerShape(16.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(state.tr(L10nKey.DESKTOP_COMPANION), fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                        Text(state.desktopStatusBanner ?: state.remoteConnection.serverURL, fontSize = 12.sp, color = Color(0xFF64748B))
                    }
                    OutlinedButton(onClick = { scope.launch { state.syncDesktopStudio() } }) {
                        Text(state.tr(L10nKey.PAIR_NOW), fontSize = 12.sp)
                    }
                }
            }
        }
    }

    if (showCreateDialog) {
        var name by remember { mutableStateOf("") }
        var startUrl by remember { mutableStateOf("moltskin://sandbox") }
        var lang by remember { mutableStateOf("en-US") }
        AlertDialog(
            onDismissRequest = { showCreateDialog = false },
            title = { Text(state.tr(L10nKey.NEW_WORKSPACE)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlinedTextField(value = name, onValueChange = { name = it }, label = { Text("Workspace Name") }, singleLine = true)
                    OutlinedTextField(value = startUrl, onValueChange = { startUrl = it }, label = { Text("Start URL") }, singleLine = true)
                    OutlinedTextField(value = lang, onValueChange = { lang = it }, label = { Text("Accept-Language") }, singleLine = true)
                }
            },
            confirmButton = {
                Button(onClick = {
                    state.addWorkspace(
                        WorkspaceProfile(
                            name = name.trim().ifEmpty { "Sandbox #${state.workspaces.size + 1}" },
                            preferredLanguage = lang.trim().ifEmpty { "en-US" },
                            tabs = listOf(BrowserTabItem(title = "Start", urlString = startUrl.trim().ifEmpty { "moltskin://sandbox" })),
                        )
                    )
                    showCreateDialog = false
                }) { Text("Create") }
            },
            dismissButton = { TextButton(onClick = { showCreateDialog = false }) { Text("Cancel") } },
        )
    }
}

@Composable
private fun KpiPill(title: String, value: String, color: Color, modifier: Modifier = Modifier) {
    Surface(color = color.copy(alpha = 0.08f), shape = RoundedCornerShape(12.dp), modifier = modifier) {
        Column(modifier = Modifier.padding(horizontal = 12.dp, vertical = 9.dp)) {
            Text(value, color = color, fontWeight = FontWeight.Bold, fontSize = 17.sp)
            Text(title, color = Color(0xFF64748B), fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
fun AgentStudioTab(state: StudioState) {
    val scope = rememberCoroutineScope()
    var prompt by remember { mutableStateOf("") }
    var targetWsId by remember { mutableStateOf(state.workspaces.firstOrNull()?.id ?: "") }

    Column(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Text(state.tr(L10nKey.TAB_AGENT), fontSize = 26.sp, fontWeight = FontWeight.ExtraBold)

        Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(18.dp)) {
            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                SingleChoiceSegmentedButtonRow(modifier = Modifier.fillMaxWidth()) {
                    val modes = listOf(
                        AgentGovernanceMode.APPROVAL to state.tr(L10nKey.MODE_APPROVAL),
                        AgentGovernanceMode.AUTO_DRAFT to state.tr(L10nKey.MODE_AUTO),
                        AgentGovernanceMode.SOLO to state.tr(L10nKey.MODE_SOLO),
                    )
                    modes.forEachIndexed { idx, (mode, label) ->
                        SegmentedButton(
                            selected = state.agentSettings.governanceMode == mode,
                            onClick = {
                                state.agentSettings = state.agentSettings.copy(governanceMode = mode)
                                state.save()
                            },
                            shape = SegmentedButtonDefaults.itemShape(index = idx, count = modes.size),
                            icon = {},
                        ) { Text(label, fontSize = 12.sp) }
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { prompt = "Summarize current page" }) { Text("总结页面", fontSize = 12.sp) }
                    OutlinedButton(onClick = { prompt = "Autofill login & 2FA" }) { Text(state.tr(L10nKey.AUTOFILL_NOW), fontSize = 12.sp) }
                }
            }
        }

        LazyColumn(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (state.agentSteps.isEmpty()) {
                item {
                    Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(16.dp)) {
                        Column(
                            modifier = Modifier.fillMaxWidth().padding(32.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            Icon(Icons.Rounded.AutoAwesome, contentDescription = null, tint = Color(0xFF94A3B8), modifier = Modifier.size(34.dp))
                            Text(state.tr(L10nKey.AGENT_READY_HINT), color = Color(0xFF64748B), fontSize = 13.sp)
                        }
                    }
                }
            } else {
                items(state.agentSteps.reversed(), key = { it.id }) { step ->
                    Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(14.dp)) {
                        Column(modifier = Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text(step.workspaceName, fontSize = 11.sp, color = Color(0xFF2563EB), fontWeight = FontWeight.Bold)
                            Text(step.summary, fontSize = 13.sp)
                            step.detail?.takeIf { it.isNotBlank() }?.let {
                                Text(it, fontSize = 11.sp, color = Color(0xFF64748B))
                            }
                        }
                    }
                }
            }
        }

        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = prompt,
                onValueChange = { prompt = it },
                placeholder = { Text(state.tr(L10nKey.AGENT_PLACEHOLDER), fontSize = 13.sp) },
                singleLine = true,
                modifier = Modifier.weight(1f),
            )
            Button(
                onClick = {
                    val wsId = targetWsId.ifEmpty { state.workspaces.firstOrNull()?.id ?: "" }
                    if (wsId.isNotEmpty() && prompt.isNotBlank()) {
                        val cmd = prompt.trim()
                        prompt = ""
                        scope.launch { state.runBrowserAgent(cmd, wsId) }
                    }
                },
                enabled = !state.isAgentRunning && prompt.isNotBlank(),
            ) {
                Text(state.tr(L10nKey.RUN_AGENT))
            }
        }
    }
}

@Composable
fun ProxiesTab(state: StudioState) {
    val scope = rememberCoroutineScope()
    var showImportDialog by remember { mutableStateOf(false) }

    Column(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Row(modifier = Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text(state.tr(L10nKey.TAB_PROXIES), fontSize = 26.sp, fontWeight = FontWeight.ExtraBold, modifier = Modifier.weight(1f))
            if (state.proxies.isNotEmpty()) {
                OutlinedButton(onClick = { scope.launch { state.checkAllProxies() } }) {
                    Icon(Icons.Rounded.Bolt, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(4.dp))
                    Text(state.tr(L10nKey.CHECK_ALL_PROXIES), fontSize = 12.sp)
                }
                Spacer(Modifier.width(8.dp))
            }
            Surface(onClick = { showImportDialog = true }, color = Color(0xFF2563EB), shape = CircleShape) {
                Icon(Icons.Rounded.Add, contentDescription = state.tr(L10nKey.ADD_PROXY), tint = Color.White, modifier = Modifier.padding(8.dp))
            }
        }

        if (state.proxies.isEmpty()) {
            Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(18.dp)) {
                Column(
                    modifier = Modifier.fillMaxWidth().padding(28.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    Icon(Icons.Rounded.Public, contentDescription = null, tint = Color(0xFF64748B), modifier = Modifier.size(44.dp))
                    Text(state.tr(L10nKey.PROXIES_EMPTY_DESC), fontSize = 13.sp, color = Color(0xFF475569))
                    Button(
                        onClick = { showImportDialog = true },
                        colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2563EB)),
                        shape = CircleShape,
                    ) {
                        Text(state.tr(L10nKey.SMART_PASTE_PROXY))
                    }
                }
            }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(state.proxies, key = { it.id }) { px ->
                    Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(16.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            Text(px.flagEmoji, fontSize = 24.sp)
                            Column(modifier = Modifier.weight(1f)) {
                                Text(px.name, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                Text(px.endpointSummary, fontFamily = FontFamily.Monospace, fontSize = 11.sp, color = Color(0xFF64748B))
                                px.exitIP?.let { Text("Exit IP: $it", fontFamily = FontFamily.Monospace, fontSize = 11.sp, color = Color(0xFF2563EB)) }
                            }
                            val badgeColor = when (px.status) {
                                ProxyHealthStatus.OK -> Color(0xFF16A34A)
                                ProxyHealthStatus.SLOW -> Color(0xFFD97706)
                                ProxyHealthStatus.FAILED -> Color(0xFFDC2626)
                                ProxyHealthStatus.UNCHECKED -> Color(0xFF64748B)
                            }
                            Surface(color = badgeColor.copy(alpha = 0.12f), shape = CircleShape) {
                                Text(
                                    px.latencyMs?.let { "${it}ms" } ?: px.status.name,
                                    color = badgeColor,
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.Bold,
                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                                )
                            }
                        }
                    }
                }
            }
        }
    }

    if (showImportDialog) {
        var raw by remember { mutableStateOf("") }
        var err by remember { mutableStateOf<String?>(null) }
        AlertDialog(
            onDismissRequest = { showImportDialog = false },
            title = { Text(state.tr(L10nKey.SMART_PASTE_PROXY)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = raw,
                        onValueChange = { raw = it },
                        minLines = 4,
                        placeholder = { Text("curl -U \"user-region-us:pass\" -x \"isp.decodo.com:10001\"\nsocks5://user:pass@host:1080") },
                    )
                    err?.let { Text(it, color = Color(0xFFDC2626), fontSize = 12.sp) }
                }
            },
            confirmButton = {
                Button(onClick = {
                    runCatching { state.importProxies(raw) }
                        .onSuccess { showImportDialog = false }
                        .onFailure { err = it.message }
                }) { Text("Import") }
            },
            dismissButton = { TextButton(onClick = { showImportDialog = false }) { Text("Cancel") } },
        )
    }
}

@Composable
fun VaultAndStudioTab(
    state: StudioState,
    onToggleVpnGuard: () -> Unit,
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val vpnRunning by MoltskinVpnService.isRunning.collectAsState()
    val a11yConnected by MoltskinAccessibilityAgentService.isConnected.collectAsState()

    var nowSeconds by remember { mutableLongStateOf(System.currentTimeMillis() / 1000L) }
    LaunchedEffect(Unit) {
        while (true) {
            nowSeconds = System.currentTimeMillis() / 1000L
            delay(1000L)
        }
    }

    var desktopUrl by remember { mutableStateOf(state.remoteConnection.serverURL) }
    var desktopToken by remember { mutableStateOf(state.desktopBearerToken) }
    var pairUri by remember { mutableStateOf("") }
    var langExpanded by remember { mutableStateOf(false) }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item {
            Text(state.tr(L10nKey.TAB_STUDIO), fontSize = 26.sp, fontWeight = FontWeight.ExtraBold)
        }

        // 1. High-Privilege GitHub Direct-APK Controls
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(18.dp)) {
                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        Icon(Icons.Rounded.Security, contentDescription = null, tint = Color(0xFF2563EB))
                        Text(state.tr(L10nKey.HIGH_PRIV_SECTION), fontWeight = FontWeight.Bold, fontSize = 15.sp)
                    }
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(state.tr(L10nKey.VPN_TUNNEL_GUARD), fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            Text("BIND_VPN_SERVICE · Local TUN Kill-Switch", fontSize = 11.sp, color = Color(0xFF64748B))
                        }
                        Switch(checked = vpnRunning, onCheckedChange = { onToggleVpnGuard() })
                    }
                    HorizontalDivider(color = Color(0xFFF1F5F9))
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(state.tr(L10nKey.ACCESSIBILITY_AGENT), fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            Text(if (a11yConnected) "Active · Cross-App Ready" else "BIND_ACCESSIBILITY_SERVICE", fontSize = 11.sp, color = Color(0xFF64748B))
                        }
                        OutlinedButton(onClick = {
                            context.startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                        }) {
                            Text(if (a11yConnected) "Active" else "Enable", fontSize = 12.sp)
                        }
                    }
                    HorizontalDivider(color = Color(0xFFF1F5F9))
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("WebView CDP Remote Debugging", fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            Text("chrome://inspect over USB / ADB", fontSize = 11.sp, color = Color(0xFF64748B))
                        }
                        Switch(
                            checked = state.webViewDebuggingEnabled,
                            onCheckedChange = {
                                state.webViewDebuggingEnabled = it
                                WebView.setWebContentsDebuggingEnabled(it)
                            },
                        )
                    }
                    HorizontalDivider(color = Color(0xFFF1F5F9))
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("42 补丁自研 C++ Chromium 内核", fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            val st = state.cppEngineStatus
                            val desc = when {
                                st.isInstalled -> "已安装 ${st.installedPackage} (${st.installedVersion})"
                                st.hasBundledAsset -> "已内置 ${st.bundledAssetName}，点击一键安装"
                                else -> "待在 Linux 编译机运行 chromium/build_android.py"
                            }
                            Text(desc, fontSize = 11.sp, color = Color(0xFF64748B))
                        }
                        if (state.cppEngineStatus.isInstalled) {
                            Switch(
                                checked = state.preferCppChromiumEngine,
                                onCheckedChange = { state.preferCppChromiumEngine = it },
                            )
                        } else if (state.cppEngineStatus.hasBundledAsset) {
                            OutlinedButton(onClick = {
                                val asset = state.cppEngineStatus.bundledAssetName ?: return@OutlinedButton
                                scope.launch { ChromiumEngineManager.installBundledEngineApk(context, asset) }
                            }) {
                                Text("Install", fontSize = 12.sp)
                            }
                        } else {
                            OutlinedButton(onClick = { state.refreshCppEngineStatus() }) {
                                Text("Refresh", fontSize = 12.sp)
                            }
                        }
                    }
                    HorizontalDivider(color = Color(0xFFF1F5F9))
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(state.tr(L10nKey.GITHUB_UPDATE_CHECK), fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            Text(state.githubUpdateStatus ?: "v${BuildConfig.VERSION_NAME} · ${BuildConfig.GITHUB_REPO}", fontSize = 11.sp, color = Color(0xFF64748B))
                        }
                        OutlinedButton(onClick = { scope.launch { state.checkGitHubUpdates() } }) {
                            Icon(Icons.Rounded.SystemUpdate, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(4.dp))
                            Text("Check", fontSize = 12.sp)
                        }
                    }
                    state.latestGitHubRelease?.apkDownloadUrl?.let { apkUrl ->
                        Button(
                            onClick = { scope.launch { DirectApkUpdater.downloadAndPromptInstall(context, apkUrl) } },
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Text("Download & Install ${state.latestGitHubRelease?.tagName} APK")
                        }
                    }
                }
            }
        }

        // 2. Live Fernet Vault + 2FA TOTP
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(18.dp)) {
                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(state.tr(L10nKey.VAULT_AND_2FA), fontWeight = FontWeight.Bold, fontSize = 15.sp)
                    state.vaultItems.forEach { item: VaultCredential ->
                        val secret = state.decryptSecret(item.encryptedTotpSecret)
                        val otp = if (secret.isNotBlank()) TotpGenerator.generate(secret, nowSeconds) else null
                        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(item.title, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                                Text("${item.username} · ${item.domain}", fontSize = 11.sp, color = Color(0xFF64748B))
                            }
                            otp?.let {
                                Surface(color = Color(0xFFDBEAFE), shape = CircleShape) {
                                    Text(
                                        "${it.code}  ${it.remainingSeconds}s",
                                        color = Color(0xFF1D4ED8),
                                        fontWeight = FontWeight.Bold,
                                        fontFamily = FontFamily.Monospace,
                                        fontSize = 12.sp,
                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        // 3. Desktop Companion Pairing
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(18.dp)) {
                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(state.tr(L10nKey.DESKTOP_COMPANION), fontWeight = FontWeight.Bold, fontSize = 15.sp)
                    OutlinedTextField(
                        value = desktopUrl,
                        onValueChange = {
                            desktopUrl = it
                            state.remoteConnection = state.remoteConnection.copy(serverURL = it)
                        },
                        label = { Text("Desktop URL") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    OutlinedTextField(
                        value = desktopToken,
                        onValueChange = {
                            desktopToken = it
                            state.desktopBearerToken = it
                        },
                        label = { Text("Bearer Token") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    OutlinedTextField(
                        value = pairUri,
                        onValueChange = { pairUri = it },
                        label = { Text("moltskin://pair?...") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = {
                            if (pairUri.isNotBlank()) {
                                state.handleIncomingDeepLink(pairUri)
                                desktopUrl = state.remoteConnection.serverURL
                                desktopToken = state.desktopBearerToken
                                pairUri = ""
                            }
                            scope.launch { state.syncDesktopStudio() }
                        }) {
                            Text(state.tr(L10nKey.PAIR_NOW))
                        }
                    }
                }
            }
        }

        // 4. 20-Language Selector with Live RTL Mirroring
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Color.White), shape = RoundedCornerShape(18.dp)) {
                Box(modifier = Modifier.fillMaxWidth().clickable { langExpanded = true }.padding(14.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                        Text(state.tr(L10nKey.LANGUAGE_SETTING), fontWeight = FontWeight.Bold, fontSize = 15.sp, modifier = Modifier.weight(1f))
                        Text("${state.language.nativeDisplayName} (${state.language.code})", color = Color(0xFF2563EB), fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
                    }
                    DropdownMenu(expanded = langExpanded, onDismissRequest = { langExpanded = false }) {
                        AppLanguage.entries.forEach { lang ->
                            DropdownMenuItem(
                                text = { Text("${lang.nativeDisplayName} (${lang.code})") },
                                onClick = {
                                    state.language = lang
                                    state.save()
                                    langExpanded = false
                                },
                            )
                        }
                    }
                }
            }
        }
    }
}
