package org.moltskin.android

import android.annotation.SuppressLint
import android.graphics.Bitmap
import android.view.ViewGroup
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.ArrowBack
import androidx.compose.material.icons.rounded.ArrowForward
import androidx.compose.material.icons.rounded.AutoAwesome
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Key
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.Shield
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.moltskin.core.AgentGovernanceMode
import org.moltskin.core.FingerprintHardening
import org.moltskin.core.L10nKey
import org.moltskin.core.WorkspaceProfile

@SuppressLint("SetJavaScriptEnabled")
@Composable
fun WorkspaceBrowserScreen(
    state: StudioState,
    workspace: WorkspaceProfile,
    onClose: () -> Unit,
) {
    val scope = rememberCoroutineScope()
    val boundProxy = state.proxyFor(workspace)
    val initialUrl = workspace.tabs.firstOrNull()?.urlString ?: "moltskin://sandbox"

    var addressText by remember(workspace.id) { mutableStateOf(initialUrl) }
    var progress by remember(workspace.id) { mutableFloatStateOf(1f) }
    var agentPrompt by remember { mutableStateOf("") }
    var toastMsg by remember { mutableStateOf<String?>(null) }
    var webViewInstance by remember(workspace.id) { mutableStateOf<WebView?>(null) }

    fun loadTarget(wv: WebView?, rawUrl: String) {
        val target = wv ?: return
        var trimmed = rawUrl.trim()
        if (trimmed.isEmpty()) return
        if (trimmed.equals("moltskin://sandbox", ignoreCase = true)) {
            addressText = "moltskin://sandbox"
            target.loadDataWithBaseURL(
                "https://sandbox.moltskin.local/",
                buildSandboxInspectorHtml(workspace, boundProxy?.exitIP ?: boundProxy?.host),
                "text/html",
                "UTF-8",
                null,
            )
            return
        }
        if (!trimmed.contains("://")) {
            trimmed = if (trimmed.contains(".") && !trimmed.contains(" ")) "https://$trimmed"
            else "https://duckduckgo.com/?q=$trimmed"
        }
        addressText = trimmed
        val headers = mapOf("Accept-Language" to FingerprintHardening.acceptLanguageHeader(workspace.preferredLanguage))
        target.loadUrl(trimmed, headers)
    }

    DisposableEffect(workspace.id) {
        onDispose { state.attachActiveWebView(null) }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Color.White)
            .statusBarsPadding()
            .navigationBarsPadding()
    ) {
        // 1. Isolation Security Header
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .background(Color(0xFFF8FAFC))
                .padding(horizontal = 10.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onClose, modifier = Modifier.size(34.dp)) {
                Icon(Icons.Rounded.Close, contentDescription = "Close", tint = Color(0xFF475569))
            }
            Spacer(Modifier.width(4.dp))
            Column(modifier = Modifier.weight(1f)) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(
                        workspace.name,
                        fontWeight = FontWeight.Bold,
                        fontSize = 13.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Surface(color = Color(0xFFDBEAFE), shape = CircleShape) {
                        Text(
                            workspace.profileStoreKey.take(9),
                            color = Color(0xFF1D4ED8),
                            fontSize = 10.sp,
                            fontFamily = FontFamily.Monospace,
                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 1.dp),
                        )
                    }
                }
                Text(
                    boundProxy?.let { "${it.flagEmoji} ${it.exitIP ?: it.host}:${it.port} · WebRTC Guard" }
                        ?: "🌐 ${state.tr(L10nKey.DIRECT_CHROME_NATIVE)}",
                    fontSize = 11.sp,
                    color = Color(0xFF64748B),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            // 1-Tap 2FA Autofill Pill
            Surface(
                onClick = {
                    scope.launch {
                        toastMsg = state.autofillWorkspace(workspace)
                        delay(2200)
                        toastMsg = null
                    }
                },
                color = Color(0xFFE0E7FF),
                shape = CircleShape,
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Icon(Icons.Rounded.Key, contentDescription = null, tint = Color(0xFF4338CA), modifier = Modifier.size(14.dp))
                    Text("2FA", color = Color(0xFF4338CA), fontWeight = FontWeight.SemiBold, fontSize = 11.sp)
                }
            }
            Spacer(Modifier.width(6.dp))
            Icon(Icons.Rounded.Shield, contentDescription = null, tint = Color(0xFF2563EB), modifier = Modifier.size(18.dp))
        }

        // 2. Address & Nav Bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .background(Color.White)
                .padding(horizontal = 10.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            IconButton(
                onClick = { webViewInstance?.goBack() },
                modifier = Modifier.size(30.dp),
            ) {
                Icon(Icons.Rounded.ArrowBack, contentDescription = "Back", modifier = Modifier.size(18.dp))
            }
            IconButton(
                onClick = { webViewInstance?.goForward() },
                modifier = Modifier.size(30.dp),
            ) {
                Icon(Icons.Rounded.ArrowForward, contentDescription = "Forward", modifier = Modifier.size(18.dp))
            }
            Row(
                modifier = Modifier
                    .weight(1f)
                    .clip(RoundedCornerShape(10.dp))
                    .background(Color(0xFFF1F5F9))
                    .padding(horizontal = 10.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                BasicTextField(
                    value = addressText,
                    onValueChange = { addressText = it },
                    singleLine = true,
                    textStyle = TextStyle(fontSize = 13.sp, color = Color(0xFF0F172A)),
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Go),
                    keyboardActions = KeyboardActions(onGo = { loadTarget(webViewInstance, addressText) }),
                    modifier = Modifier.weight(1f),
                )
                IconButton(
                    onClick = {
                        if (addressText.equals("moltskin://sandbox", ignoreCase = true)) {
                            loadTarget(webViewInstance, "moltskin://sandbox")
                        } else {
                            webViewInstance?.reload()
                        }
                    },
                    modifier = Modifier.size(20.dp),
                ) {
                    Icon(Icons.Rounded.Refresh, contentDescription = "Reload", tint = Color(0xFF64748B), modifier = Modifier.size(16.dp))
                }
            }
        }

        if (progress < 1f) {
            LinearProgressIndicator(
                progress = { progress.coerceIn(0.05f, 1f) },
                modifier = Modifier.fillMaxWidth().height(2.dp),
                color = Color(0xFF2563EB),
            )
        }

        // 3. Isolated ProfileStore WebView + Floating AI Agent Drawer
        Box(modifier = Modifier.weight(1f).fillMaxWidth()) {
            AndroidView(
                modifier = Modifier.fillMaxSize(),
                factory = { ctx ->
                    WebView(ctx).apply {
                        layoutParams = ViewGroup.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT,
                            ViewGroup.LayoutParams.MATCH_PARENT,
                        )
                        // Physical multi-profile isolation via AndroidX WebKit ProfileStore
                        if (WebViewFeature.isFeatureSupported(WebViewFeature.MULTI_PROFILE)) {
                            runCatching { WebViewCompat.setProfile(this, workspace.profileStoreKey) }
                        }
                        settings.javaScriptEnabled = true
                        settings.domStorageEnabled = true
                        settings.databaseEnabled = true
                        settings.mixedContentMode = WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE
                        settings.userAgentString = FingerprintHardening.genuineMobileChromeUserAgent()

                        val hardenScript = FingerprintHardening.buildDocumentStartScript(workspace)
                        webViewClient = object : WebViewClient() {
                            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                                view?.evaluateJavascript(hardenScript, null)
                                if (!url.isNullOrBlank() && !url.contains("sandbox.moltskin.local")) {
                                    addressText = url
                                }
                            }

                            override fun onPageFinished(view: WebView?, url: String?) {
                                view?.evaluateJavascript(hardenScript, null)
                                progress = 1f
                            }

                            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                                return false
                            }
                        }
                        webChromeClient = object : WebChromeClient() {
                            override fun onProgressChanged(view: WebView?, newProgress: Int) {
                                progress = newProgress / 100f
                            }
                        }

                        webViewInstance = this
                        state.attachActiveWebView(this)
                        loadTarget(this, initialUrl)
                    }
                },
            )

            toastMsg?.let { msg ->
                Surface(
                    color = Color(0xDD0F172A),
                    shape = CircleShape,
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .padding(bottom = 126.dp),
                ) {
                    Text(
                        msg,
                        color = Color.White,
                        fontSize = 12.sp,
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 8.dp),
                    )
                }
            }

            // Floating AI Agent Control Bar
            Column(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .fillMaxWidth()
                    .padding(horizontal = 12.dp, vertical = 10.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                state.pendingApproval?.takeIf { it.workspaceId == workspace.id }?.let { pending ->
                    Card(
                        colors = CardDefaults.cardColors(containerColor = Color(0xFFFFF7ED)),
                        shape = RoundedCornerShape(16.dp),
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(state.tr(L10nKey.MODE_APPROVAL), fontWeight = FontWeight.Bold, fontSize = 12.sp, color = Color(0xFF9A3412))
                                Text(pending.action.thought, fontSize = 11.sp, color = Color(0xFF7C2D12), maxLines = 2)
                            }
                            OutlinedButton(onClick = { state.resolveApproval(false) }) {
                                Text(state.tr(L10nKey.REJECT_ACTION), fontSize = 11.sp)
                            }
                            Button(onClick = { state.resolveApproval(true) }) {
                                Text(state.tr(L10nKey.APPROVE_ACTION), fontSize = 11.sp)
                            }
                        }
                    }
                }

                Card(
                    colors = CardDefaults.cardColors(containerColor = Color(0xF5FFFFFF)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 8.dp),
                    shape = RoundedCornerShape(20.dp),
                ) {
                    Column(
                        modifier = Modifier.fillMaxWidth().padding(10.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            Icon(Icons.Rounded.AutoAwesome, contentDescription = null, tint = Color(0xFF2563EB), modifier = Modifier.size(16.dp))
                            SingleChoiceSegmentedButtonRow(modifier = Modifier.weight(1f)) {
                                val modes = listOf(
                                    AgentGovernanceMode.APPROVAL to state.tr(L10nKey.MODE_APPROVAL),
                                    AgentGovernanceMode.AUTO_DRAFT to state.tr(L10nKey.MODE_AUTO),
                                    AgentGovernanceMode.SOLO to state.tr(L10nKey.MODE_SOLO),
                                )
                                modes.forEachIndexed { i, (mode, title) ->
                                    SegmentedButton(
                                        selected = state.agentSettings.governanceMode == mode,
                                        onClick = {
                                            state.agentSettings = state.agentSettings.copy(governanceMode = mode)
                                            state.save()
                                        },
                                        shape = SegmentedButtonDefaults.itemShape(index = i, count = modes.size),
                                        icon = {},
                                    ) {
                                        Text(title, fontSize = 11.sp, maxLines = 1)
                                    }
                                }
                            }
                        }

                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            Box(
                                modifier = Modifier
                                    .weight(1f)
                                    .clip(RoundedCornerShape(12.dp))
                                    .background(Color(0xFFF1F5F9))
                                    .padding(horizontal = 12.dp, vertical = 10.dp),
                            ) {
                                if (agentPrompt.isEmpty()) {
                                    Text(state.tr(L10nKey.AGENT_PLACEHOLDER), fontSize = 12.sp, color = Color(0xFF94A3B8), maxLines = 1)
                                }
                                BasicTextField(
                                    value = agentPrompt,
                                    onValueChange = { agentPrompt = it },
                                    singleLine = true,
                                    textStyle = TextStyle(fontSize = 13.sp, color = Color(0xFF0F172A)),
                                    modifier = Modifier.fillMaxWidth(),
                                )
                            }
                            Button(
                                onClick = {
                                    val cmd = agentPrompt.trim()
                                    if (cmd.isNotEmpty()) {
                                        agentPrompt = ""
                                        scope.launch { state.runBrowserAgent(cmd, workspace.id) }
                                    }
                                },
                                enabled = !state.isAgentRunning && agentPrompt.isNotBlank(),
                                colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2563EB)),
                                shape = RoundedCornerShape(12.dp),
                            ) {
                                Text(state.tr(L10nKey.RUN_AGENT), fontSize = 12.sp)
                            }
                        }
                    }
                }
            }
        }
    }
}

private fun buildSandboxInspectorHtml(ws: WorkspaceProfile, proxyLabel: String?): String = """
<!doctype html>
<html lang="${ws.preferredLanguage}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<title>Moltskin Android Sandbox</title>
<style>
  body { font-family: -apple-system, Roboto, sans-serif; margin: 0; padding: 16px 14px 150px; background: #f3f5f9; color: #0f172a; }
  .card { background: #fff; border-radius: 16px; padding: 15px; margin-bottom: 12px; box-shadow: 0 1px 3px rgba(15,23,42,0.06); }
  .badge { display: inline-block; font-size: 11px; font-weight: 700; color: #1d4ed8; background: #dbeafe; padding: 3px 9px; border-radius: 999px; margin-bottom: 8px; }
  h2 { margin: 0 0 6px; font-size: 17px; }
  p { margin: 0; font-size: 13px; color: #475569; line-height: 1.45; }
  .kv { display: flex; justify-content: space-between; padding: 7px 0; border-bottom: 1px solid #f1f5f9; font-size: 12px; gap: 10px; }
  .kv:last-child { border-bottom: none; }
  .k { color: #64748b; white-space: nowrap; }
  .v { font-family: monospace; color: #0f172a; text-align: right; word-break: break-all; }
  .ok { color: #15803d; font-weight: 700; }
  input { width: 100%; box-sizing: border-box; padding: 10px 12px; margin-top: 8px; border: 1px solid #cbd5e1; border-radius: 10px; font-size: 14px; }
  button { width: 100%; margin-top: 10px; padding: 11px; border: none; border-radius: 10px; background: #2563eb; color: #fff; font-weight: 600; font-size: 14px; }
</style>
</head>
<body>
  <div class="card">
    <span class="badge">ProfileStore · ${ws.profileStoreKey}</span>
    <h2>High-Privilege Sandbox Active</h2>
    <p>Isolated Chromium ProfileStore + ${proxyLabel ?: "Direct Route"} + WebRTC &amp; Canvas/ClientRects Guard.</p>
  </div>
  <div class="card">
    <div class="kv"><span class="k">navigator.webdriver</span><span class="v ok" id="wd">checking...</span></div>
    <div class="kv"><span class="k">Accept-Language</span><span class="v">${ws.preferredLanguage}</span></div>
    <div class="kv"><span class="k">Hardware / RAM</span><span class="v" id="hw">-</span></div>
    <div class="kv"><span class="k">Chrome Identity</span><span class="v" id="ua">-</span></div>
  </div>
  <div class="card">
    <h2>Vault + 2FA &amp; AI Autofill Sandbox</h2>
    <p>Tap the purple <b>2FA</b> pill above or ask the AI agent below to autofill.</p>
    <form onsubmit="event.preventDefault(); document.getElementById('btn').textContent='Verified in Isolated ProfileStore ✓';">
      <input type="email" name="email" placeholder="Email / Username" autocomplete="username">
      <input type="password" name="password" placeholder="Password" autocomplete="current-password">
      <input type="text" name="otp" placeholder="6-Digit 2FA TOTP Code" inputmode="numeric">
      <button id="btn" type="submit">Verify Isolated Sign-In</button>
    </form>
  </div>
  <script>
    document.getElementById('wd').textContent = String(navigator.webdriver) + ' (Clean)';
    document.getElementById('hw').textContent = navigator.hardwareConcurrency + ' cores · ' + (navigator.deviceMemory || 8) + ' GB';
    document.getElementById('ua').textContent = navigator.userAgent.replace(/^Mozilla\/5\.0 /, '');
  </script>
</body>
</html>
""".trimIndent()
