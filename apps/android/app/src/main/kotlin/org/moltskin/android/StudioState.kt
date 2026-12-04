package org.moltskin.android

import android.content.Context
import android.webkit.WebView
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.webkit.ProxyConfig
import androidx.webkit.ProxyController
import androidx.webkit.WebViewFeature
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.moltskin.core.AgentExecutionStep
import org.moltskin.core.AgentModelSettings
import org.moltskin.core.AgentStepKind
import org.moltskin.core.AppLanguage
import org.moltskin.core.BrowserAgentEngine
import org.moltskin.core.BrowserTabItem
import org.moltskin.core.DesktopCompanionClient
import org.moltskin.core.DesktopMemoryPoolStatus
import org.moltskin.core.DesktopRemoteProfile
import org.moltskin.core.FernetCipher
import org.moltskin.core.FingerprintHardening
import org.moltskin.core.GitHubReleaseInfo
import org.moltskin.core.L10nKey
import org.moltskin.core.LocalProxyBridgeServer
import org.moltskin.core.LocalizationCatalog
import org.moltskin.core.PageObservationSnapshot
import org.moltskin.core.PlannedBrowserAction
import org.moltskin.core.ProxyConfigItem
import org.moltskin.core.ProxyHealthStatus
import org.moltskin.core.RemoteDesktopConnection
import org.moltskin.core.SmartProxyParser
import org.moltskin.core.TotpGenerator
import org.moltskin.core.VaultCredential
import org.moltskin.core.WebRTCLeakPolicy
import org.moltskin.core.WorkspaceProfile
import java.io.File
import java.util.concurrent.Executor

data class PendingAgentApproval(
    val workspaceId: String,
    val action: PlannedBrowserAction,
)

class StudioState(private val appContext: Context) {
    private val json = Json { ignoreUnknownKeys = true; prettyPrint = false }
    private val stateFile = File(appContext.filesDir, "moltskin_android_studio.json")
    private val prefs = appContext.getSharedPreferences("moltskin_secure_vault", Context.MODE_PRIVATE)
    private val proxyBridge = LocalProxyBridgeServer()

    val workspaces = mutableStateListOf<WorkspaceProfile>()
    val proxies = mutableStateListOf<ProxyConfigItem>()
    val vaultItems = mutableStateListOf<VaultCredential>()
    val agentSteps = mutableStateListOf<AgentExecutionStep>()
    val remoteProfiles = mutableStateListOf<DesktopRemoteProfile>()

    var language by mutableStateOf(AppLanguage.ZH_CN)
    var selectedTab by mutableIntStateOf(0)
    var presentedWorkspaceId by mutableStateOf<String?>(null)
    var agentSettings by mutableStateOf(AgentModelSettings())
    var remoteConnection by mutableStateOf(RemoteDesktopConnection())
    var remoteMemoryPool by mutableStateOf<DesktopMemoryPoolStatus?>(null)
    var desktopStatusBanner by mutableStateOf<String?>(null)
    var preflightAlertMessage by mutableStateOf<String?>(null)
    var latestGitHubRelease by mutableStateOf<GitHubReleaseInfo?>(null)
    var githubUpdateStatus by mutableStateOf<String?>(null)

    var isAgentRunning by mutableStateOf(false)
    var isSyncingDesktop by mutableStateOf(false)
    var isCheckingProxies by mutableStateOf(false)
    var webViewDebuggingEnabled by mutableStateOf(true)
    var preferCppChromiumEngine by mutableStateOf(false)
    var cppEngineStatus by mutableStateOf(ChromiumEngineManager.detectStatus(appContext))
    var pendingApproval by mutableStateOf<PendingAgentApproval?>(null)

    private var approvalDeferred: CompletableDeferred<Boolean>? = null
    private var activeWebViewRef: WebView? = null
    private val masterKey: String

    init {
        val existing = prefs.getString("fernet_master_key", null)
        masterKey = if (!existing.isNullOrBlank()) {
            existing
        } else {
            val fresh = FernetCipher.generateKey()
            prefs.edit().putString("fernet_master_key", fresh).apply()
            fresh
        }
        WebView.setWebContentsDebuggingEnabled(webViewDebuggingEnabled)
        loadOrSeed()
    }

    fun tr(key: L10nKey): String = LocalizationCatalog.tr(key, language)

    var llmApiKey: String
        get() = prefs.getString("llm_api_key", "") ?: ""
        set(value) { prefs.edit().putString("llm_api_key", value).apply() }

    var desktopBearerToken: String
        get() = prefs.getString("desktop_bearer_token", "") ?: ""
        set(value) { prefs.edit().putString("desktop_bearer_token", value).apply() }

    fun encryptSecret(plain: String): String =
        runCatching { FernetCipher.encrypt(plain, masterKey) }.getOrDefault("")

    fun decryptSecret(stored: String?): String =
        if (stored.isNullOrBlank()) "" else runCatching { FernetCipher.decrypt(stored, masterKey) }.getOrDefault("")

    fun attachActiveWebView(wv: WebView?) {
        activeWebViewRef = wv
    }

    fun proxyFor(ws: WorkspaceProfile): ProxyConfigItem? =
        ws.proxyId?.let { id -> proxies.firstOrNull { it.id == id } }

    fun addWorkspace(ws: WorkspaceProfile) {
        workspaces.add(0, ws)
        save()
    }

    fun deleteWorkspace(id: String) {
        workspaces.removeAll { it.id == id }
        if (presentedWorkspaceId == id) presentedWorkspaceId = null
        save()
    }

    fun importProxies(raw: String): Int {
        val parsed = SmartProxyParser.parseBatch(raw)
        if (parsed.isEmpty()) throw IllegalArgumentException("No valid proxy endpoints detected.")
        proxies.addAll(0, parsed)
        save()
        return parsed.size
    }

    suspend fun checkAllProxies() {
        if (isCheckingProxies || proxies.isEmpty()) return
        isCheckingProxies = true
        try {
            val snapshot = proxies.toList()
            for (px in snapshot) {
                val idx = proxies.indexOfFirst { it.id == px.id }
                if (idx < 0) continue
                val res = runCatching { LocalProxyBridgeServer.verifyExitIP(px) }.getOrNull()
                proxies[idx] = if (res != null) {
                    px.copy(
                        exitIP = res.exitIP,
                        latencyMs = res.latencyMs,
                        status = if (res.latencyMs < 1500) ProxyHealthStatus.OK else ProxyHealthStatus.SLOW,
                    )
                } else {
                    px.copy(status = ProxyHealthStatus.FAILED)
                }
            }
            save()
        } finally {
            isCheckingProxies = false
        }
    }

    suspend fun openWorkspaceWithGate(ws: WorkspaceProfile) {
        val boundProxy = proxyFor(ws)
        if (boundProxy != null && ws.preflightIPGateEnabled) {
            val probe = runCatching { LocalProxyBridgeServer.verifyExitIP(boundProxy) }
            probe.onFailure { err ->
                preflightAlertMessage = "${boundProxy.name} (${boundProxy.endpointSummary})\n${err.message ?: "Proxy unreachable"}"
                return
            }.onSuccess { res ->
                val pIdx = proxies.indexOfFirst { it.id == boundProxy.id }
                if (pIdx >= 0) {
                    proxies[pIdx] = proxies[pIdx].copy(exitIP = res.exitIP, latencyMs = res.latencyMs, status = ProxyHealthStatus.OK)
                }
                val wIdx = workspaces.indexOfFirst { it.id == ws.id }
                if (wIdx >= 0) {
                    workspaces[wIdx] = workspaces[wIdx].copy(lastVerifiedIP = res.exitIP, lastVerifiedCountry = res.countryCode ?: boundProxy.countryCode)
                }
                save()
            }
        }
        applyWorkspaceProxyToWebView(boundProxy)
        cppEngineStatus = ChromiumEngineManager.detectStatus(appContext)
        val useCpp = preferCppChromiumEngine || ws.engineMode == org.moltskin.core.BrowserEngineMode.MOLTSKIN_CPP_CHROMIUM
        val pkg = cppEngineStatus.installedPackage
        if (useCpp && !pkg.isNullOrBlank()) {
            val port = if (boundProxy != null) proxyBridge.startIfNeeded().also { proxyBridge.setUpstream(boundProxy) } else null
            if (ChromiumEngineManager.launchWorkspaceInCppEngine(appContext, pkg, ws, port)) {
                return
            }
        }
        presentedWorkspaceId = ws.id
    }

    fun refreshCppEngineStatus() {
        cppEngineStatus = ChromiumEngineManager.detectStatus(appContext)
    }

    private fun applyWorkspaceProxyToWebView(proxy: ProxyConfigItem?) {
        if (!WebViewFeature.isFeatureSupported(WebViewFeature.PROXY_OVERRIDE)) return
        val executor = Executor { r -> r.run() }
        if (proxy != null) {
            val port = proxyBridge.startIfNeeded()
            proxyBridge.setUpstream(proxy)
            val cfg = ProxyConfig.Builder()
                .addProxyRule("127.0.0.1:$port")
                .addBypassRule("localhost")
                .addBypassRule("127.0.0.1")
                .build()
            ProxyController.getInstance().setProxyOverride(cfg, executor) {}
        } else {
            proxyBridge.setUpstream(null)
            ProxyController.getInstance().clearProxyOverride(executor) {}
        }
    }

    fun handleIncomingDeepLink(uriString: String) {
        val parsed = DesktopCompanionClient.parsePairingPayload(uriString)
        if (parsed != null) {
            remoteConnection = remoteConnection.copy(serverURL = parsed.serverURL)
            desktopBearerToken = parsed.token
            selectedTab = 3
            save()
            return
        }
        val lower = uriString.lowercase()
        if (!lower.startsWith("moltskin://")) return
        val stripped = uriString.substringAfter("://")
        val host = stripped.substringBefore("/").lowercase()
        val sub = stripped.substringAfter("/", "")
        when (host) {
            "tab" -> {
                presentedWorkspaceId = null
                selectedTab = when (sub.lowercase()) {
                    "workspaces", "0" -> 0
                    "agent", "1" -> 1
                    "proxies", "2" -> 2
                    "studio", "vault", "3" -> 3
                    else -> selectedTab
                }
            }
            "open" -> {
                val idx = sub.toIntOrNull()
                if (idx != null && idx in workspaces.indices) {
                    applyWorkspaceProxyToWebView(proxyFor(workspaces[idx]))
                    presentedWorkspaceId = workspaces[idx].id
                }
            }
            "close" -> presentedWorkspaceId = null
            "lang" -> {
                AppLanguage.entries.firstOrNull { it.code.equals(sub, ignoreCase = true) }?.let {
                    language = it
                    save()
                }
            }
        }
    }

    suspend fun evalWebViewJS(script: String): String = withContext(Dispatchers.Main) {
        val wv = activeWebViewRef ?: return@withContext ""
        val def = CompletableDeferred<String>()
        wv.evaluateJavascript(script) { raw ->
            def.complete(raw ?: "")
        }
        def.await()
    }

    suspend fun autofillWorkspace(ws: WorkspaceProfile): String {
        val cred = vaultItems.firstOrNull { it.id == ws.vaultCredentialId } ?: vaultItems.firstOrNull()
            ?: return "No vault credential bound"
        val pass = decryptSecret(cred.encryptedPassword)
        val totpSecret = decryptSecret(cred.encryptedTotpSecret)
        val code = if (totpSecret.isNotBlank()) TotpGenerator.generate(totpSecret)?.code ?: "" else ""
        val script = FingerprintHardening.buildExecuteActionScript(
            action = "autofill",
            username = cred.username,
            password = pass,
            totp = code,
        )
        val res = evalWebViewJS(script)
        return if (res.contains("Autofilled")) "Autofilled ${cred.username}${if (code.isNotEmpty()) " + 2FA ($code)" else ""}"
        else "Autofill sent to active tab"
    }

    suspend fun runBrowserAgent(prompt: String, workspaceId: String) {
        if (isAgentRunning) return
        val ws = workspaces.firstOrNull { it.id == workspaceId } ?: return
        isAgentRunning = true
        appendAgentStep(ws, AgentStepKind.USER_INSTRUCTION, prompt)
        try {
            val rawSnap = evalWebViewJS(FingerprintHardening.domSnapshotScript)
            val decodedSnap = runCatching {
                val unquoted = json.decodeFromString<String>(rawSnap)
                json.decodeFromString<PageObservationSnapshot>(unquoted)
            }.getOrDefault(PageObservationSnapshot(url = ws.tabs.firstOrNull()?.urlString ?: "", title = ws.name))

            val plan = BrowserAgentEngine.planNextAction(prompt, decodedSnap, agentSettings, llmApiKey)
            if (BrowserAgentEngine.isHighRiskAction(plan, agentSettings.governanceMode)) {
                appendAgentStep(ws, AgentStepKind.APPROVAL_REQUIRED, plan.thought)
                val approved = waitForApproval(ws.id, plan)
                if (!approved) {
                    appendAgentStep(ws, AgentStepKind.ERROR, "Blocked by user approval gate")
                    return
                }
            }
            when (plan.action) {
                "navigate" -> {
                    val url = plan.url ?: "https://example.com"
                    withContext(Dispatchers.Main) { activeWebViewRef?.loadUrl(url) }
                    appendAgentStep(ws, AgentStepKind.ACTION, "Navigated to $url", plan.thought)
                }
                "autofill" -> {
                    val detail = autofillWorkspace(ws)
                    appendAgentStep(ws, AgentStepKind.ACTION, detail, plan.thought)
                }
                "click", "type", "scroll" -> {
                    val script = FingerprintHardening.buildExecuteActionScript(
                        action = plan.action,
                        targetId = plan.targetId ?: -1,
                        text = plan.text ?: "",
                        direction = plan.direction ?: "down",
                    )
                    evalWebViewJS(script)
                    appendAgentStep(ws, AgentStepKind.ACTION, "${plan.action} executed", plan.thought)
                }
                else -> {
                    appendAgentStep(ws, AgentStepKind.RESULT, plan.thought)
                }
            }
            save()
        } catch (e: Exception) {
            appendAgentStep(ws, AgentStepKind.ERROR, e.message ?: "Agent error")
        } finally {
            isAgentRunning = false
        }
    }

    private suspend fun waitForApproval(workspaceId: String, action: PlannedBrowserAction): Boolean {
        val def = CompletableDeferred<Boolean>()
        approvalDeferred = def
        pendingApproval = PendingAgentApproval(workspaceId, action)
        return def.await()
    }

    fun resolveApproval(approved: Boolean) {
        pendingApproval = null
        approvalDeferred?.complete(approved)
        approvalDeferred = null
    }

    private fun appendAgentStep(ws: WorkspaceProfile, kind: AgentStepKind, summary: String, detail: String? = null) {
        agentSteps.add(AgentExecutionStep(workspaceId = ws.id, workspaceName = ws.name, kind = kind, summary = summary, detail = detail))
        if (agentSteps.size > 60) agentSteps.removeAt(0)
    }

    suspend fun syncDesktopStudio() {
        if (isSyncingDesktop) return
        isSyncingDesktop = true
        try {
            val ver = DesktopCompanionClient.checkHealth(remoteConnection.serverURL)
            remoteConnection = remoteConnection.copy(lastConnectedVersion = ver)
            if (desktopBearerToken.isNotBlank()) {
                val list = DesktopCompanionClient.fetchProfiles(remoteConnection.serverURL, desktopBearerToken)
                remoteProfiles.clear()
                remoteProfiles.addAll(list)
                remoteMemoryPool = runCatching {
                    DesktopCompanionClient.fetchMemoryPool(remoteConnection.serverURL, desktopBearerToken)
                }.getOrNull()
                desktopStatusBanner = "Moltskin Desktop v$ver · ${remoteProfiles.size} profiles"
            } else {
                desktopStatusBanner = "Desktop reachable (v$ver) — enter Bearer token"
            }
            save()
        } catch (e: Exception) {
            desktopStatusBanner = e.message ?: "Desktop unreachable"
        } finally {
            isSyncingDesktop = false
        }
    }

    suspend fun checkGitHubUpdates() {
        githubUpdateStatus = "Checking GitHub Releases..."
        runCatching { DesktopCompanionClient.checkLatestGitHubRelease(BuildConfig.GITHUB_REPO) }
            .onSuccess { rel ->
                latestGitHubRelease = rel
                githubUpdateStatus = "Latest: ${rel.tagName}"
            }
            .onFailure { err ->
                githubUpdateStatus = err.message ?: "GitHub check failed"
            }
    }

    @Serializable
    private data class Snapshot(
        val workspaces: List<WorkspaceProfile>,
        val proxies: List<ProxyConfigItem>,
        val vaultItems: List<VaultCredential>,
        val agentSteps: List<AgentExecutionStep>,
        val agentSettings: AgentModelSettings,
        val remoteConnection: RemoteDesktopConnection,
        val language: AppLanguage,
    )

    fun save() {
        val snap = Snapshot(
            workspaces = workspaces.toList(),
            proxies = proxies.toList(),
            vaultItems = vaultItems.toList(),
            agentSteps = agentSteps.takeLast(50),
            agentSettings = agentSettings,
            remoteConnection = remoteConnection,
            language = language,
        )
        runCatching { stateFile.writeText(json.encodeToString(snap)) }
    }

    private fun loadOrSeed() {
        if (stateFile.exists()) {
            val decoded = runCatching { json.decodeFromString<Snapshot>(stateFile.readText()) }.getOrNull()
            if (decoded != null) {
                workspaces.addAll(decoded.workspaces)
                proxies.addAll(decoded.proxies)
                vaultItems.addAll(decoded.vaultItems)
                agentSteps.addAll(decoded.agentSteps)
                agentSettings = decoded.agentSettings
                remoteConnection = decoded.remoteConnection
                language = decoded.language
                return
            }
        }
        val demoVault = VaultCredential(
            title = "Creator Main Account",
            domain = "example.com",
            username = "creator.us@moltskin.org",
            encryptedPassword = encryptSecret("DemoPass#2026"),
            encryptedTotpSecret = encryptSecret("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"),
            notes = "Desktop & iOS compatible Fernet + RFC 6238 TOTP",
        )
        vaultItems.add(demoVault)
        workspaces.addAll(
            listOf(
                WorkspaceProfile(
                    name = "AI Research · US Clean",
                    groupTag = "AI Web",
                    iconKey = "sparkles",
                    preferredLanguage = "en-US",
                    timezoneId = "America/New_York",
                    webrtcPolicy = WebRTCLeakPolicy.PROXY_ONLY,
                    vaultCredentialId = demoVault.id,
                    tabs = listOf(
                        BrowserTabItem(title = "Sandbox Inspector", urlString = "moltskin://sandbox"),
                        BrowserTabItem(title = "Example", urlString = "https://example.com"),
                    ),
                ),
                WorkspaceProfile(
                    name = "TikTok · Tokyo Creator",
                    groupTag = "Social",
                    iconKey = "video",
                    preferredLanguage = "ja-JP",
                    timezoneId = "Asia/Tokyo",
                    webrtcPolicy = WebRTCLeakPolicy.PROXY_ONLY,
                    tabs = listOf(BrowserTabItem(title = "Sandbox Inspector", urlString = "moltskin://sandbox")),
                ),
                WorkspaceProfile(
                    name = "Amazon · UK Storefront",
                    groupTag = "E-Commerce",
                    iconKey = "bag",
                    preferredLanguage = "en-GB",
                    timezoneId = "Europe/London",
                    webrtcPolicy = WebRTCLeakPolicy.STRICT_BLOCK,
                    tabs = listOf(BrowserTabItem(title = "Sandbox Inspector", urlString = "moltskin://sandbox")),
                ),
            )
        )
        save()
    }
}
