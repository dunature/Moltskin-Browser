package org.moltskin.core

import kotlinx.serialization.Serializable
import java.util.UUID

@Serializable
enum class ProxyScheme(val wireValue: String) {
    HTTP("http"),
    HTTPS("https"),
    SOCKS5("socks5");

    val displayName: String
        get() = wireValue.uppercase()
}

@Serializable
enum class ProxyHealthStatus {
    UNCHECKED, OK, SLOW, FAILED
}

@Serializable
data class ProxyConfigItem(
    val id: String = UUID.randomUUID().toString(),
    val name: String,
    val scheme: ProxyScheme = ProxyScheme.HTTP,
    val host: String,
    val port: Int,
    val username: String? = null,
    val password: String? = null,
    val countryCode: String? = null,
    val exitIP: String? = null,
    val latencyMs: Int? = null,
    val status: ProxyHealthStatus = ProxyHealthStatus.UNCHECKED,
) {
    val flagEmoji: String get() = CountryFlag.emoji(countryCode)
    val endpointSummary: String get() = "${scheme.wireValue}://$host:$port"
}

@Serializable
enum class WebRTCLeakPolicy {
    PROXY_ONLY,
    STRICT_BLOCK,
    STANDARD,
}

@Serializable
enum class BrowserEngineMode {
    SYSTEM_WEBVIEW_SANDBOX,
    MOLTSKIN_CPP_CHROMIUM,
}

@Serializable
data class BrowserTabItem(
    val id: String = UUID.randomUUID().toString(),
    val title: String = "Sandbox",
    val urlString: String = "moltskin://sandbox",
)

@Serializable
data class WorkspaceProfile(
    val id: String = UUID.randomUUID().toString(),
    val name: String,
    val groupTag: String = "General",
    val iconKey: String = "sparkles",
    val profileStoreKey: String = "ws_${UUID.randomUUID().toString().replace("-", "").take(12)}",
    val proxyId: String? = null,
    val preferredLanguage: String = "en-US",
    val timezoneId: String = "America/New_York",
    val webrtcPolicy: WebRTCLeakPolicy = WebRTCLeakPolicy.PROXY_ONLY,
    val engineMode: BrowserEngineMode = BrowserEngineMode.SYSTEM_WEBVIEW_SANDBOX,
    val preflightIPGateEnabled: Boolean = true,
    val antiDetectCanvasWebGLNoise: Boolean = true,
    val hardwareConcurrency: Int = 8,
    val deviceMemoryGB: Int = 8,
    val vaultCredentialId: String? = null,
    val tabs: List<BrowserTabItem> = listOf(BrowserTabItem()),
    val activeTabId: String = tabs.first().id,
    val lastVerifiedIP: String? = null,
    val lastVerifiedCountry: String? = null,
    val personaPrompt: String = "",
)

@Serializable
data class VaultCredential(
    val id: String = UUID.randomUUID().toString(),
    val title: String,
    val domain: String,
    val username: String,
    val encryptedPassword: String,
    val encryptedTotpSecret: String? = null,
    val notes: String = "",
)

@Serializable
enum class AgentGovernanceMode {
    APPROVAL,
    AUTO_DRAFT,
    SOLO,
}

@Serializable
enum class AgentStepKind {
    USER_INSTRUCTION,
    OBSERVATION,
    ACTION,
    APPROVAL_REQUIRED,
    RESULT,
    ERROR,
}

@Serializable
data class AgentExecutionStep(
    val id: String = UUID.randomUUID().toString(),
    val workspaceId: String,
    val workspaceName: String,
    val timestampMs: Long = System.currentTimeMillis(),
    val kind: AgentStepKind,
    val summary: String,
    val detail: String? = null,
)

@Serializable
data class AgentModelSettings(
    val baseURL: String = "https://api.deepseek.com/v1",
    val modelName: String = "deepseek-chat",
    val governanceMode: AgentGovernanceMode = AgentGovernanceMode.APPROVAL,
    val maxSteps: Int = 6,
)

@Serializable
data class RemoteDesktopConnection(
    val serverURL: String = "http://127.0.0.1:8765",
    val lastConnectedVersion: String? = null,
)

@Serializable
data class DesktopRemoteProfile(
    val id: String,
    val name: String,
    val status: String = "stopped",
    val osFamily: String = "macos",
    val browserLanguage: String = "en-US",
) {
    val isRunning: Boolean
        get() = status.lowercase() in setOf("running", "active", "launched")
}

@Serializable
data class DesktopMemoryPoolStatus(
    val residentCount: Int = 0,
    val maxResident: Int = 5,
    val savedMB: Int = 0,
)

object CountryFlag {
    fun emoji(countryCode: String?): String {
        val code = countryCode?.trim()?.uppercase() ?: return "🌐"
        if (code.length != 2 || !code.all { it in 'A'..'Z' }) return "🌐"
        val first = Character.toChars(0x1F1E6 + (code[0] - 'A'))
        val second = Character.toChars(0x1F1E6 + (code[1] - 'A'))
        return String(first) + String(second)
    }

    fun defaultLocaleAndTimezone(countryCode: String?): Pair<String, String> =
        when (countryCode?.trim()?.uppercase()) {
            "US" -> "en-US" to "America/New_York"
            "GB", "UK" -> "en-GB" to "Europe/London"
            "JP" -> "ja-JP" to "Asia/Tokyo"
            "KR" -> "ko-KR" to "Asia/Seoul"
            "DE" -> "de-DE" to "Europe/Berlin"
            "FR" -> "fr-FR" to "Europe/Paris"
            "ES" -> "es-ES" to "Europe/Madrid"
            "BR" -> "pt-BR" to "America/Sao_Paulo"
            "SG" -> "en-SG" to "Asia/Singapore"
            "HK" -> "zh-HK" to "Asia/Hong_Kong"
            "TW" -> "zh-TW" to "Asia/Taipei"
            "AE", "SA" -> "ar-SA" to "Asia/Riyadh"
            "IR" -> "fa-IR" to "Asia/Tehran"
            else -> "en-US" to "UTC"
        }
}
