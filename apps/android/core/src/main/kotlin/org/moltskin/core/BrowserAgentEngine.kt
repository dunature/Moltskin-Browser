package org.moltskin.core

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.net.HttpURLConnection
import java.net.URL

@Serializable
data class InteractiveDomElement(
    val id: Int,
    val tag: String,
    val type: String = "",
    val label: String = "",
    val x: Int = 0,
    val y: Int = 0,
)

@Serializable
data class PageObservationSnapshot(
    val url: String = "",
    val title: String = "",
    val bodyExcerpt: String = "",
    val elements: List<InteractiveDomElement> = emptyList(),
)

@Serializable
data class PlannedBrowserAction(
    val action: String, // navigate, click, type, scroll, autofill, finish
    val targetId: Int? = null,
    val url: String? = null,
    val text: String? = null,
    val direction: String? = null,
    val thought: String = "",
    val requiresApproval: Boolean = false,
)

object BrowserAgentEngine {
    private val json = Json { ignoreUnknownKeys = true }
    private val urlRegex = Regex("""https?://[^\s"'<>]+""")

    fun isHighRiskAction(action: PlannedBrowserAction, mode: AgentGovernanceMode): Boolean {
        return when (mode) {
            AgentGovernanceMode.SOLO -> false
            AgentGovernanceMode.AUTO_DRAFT -> action.action in setOf("click", "autofill") && action.requiresApproval
            AgentGovernanceMode.APPROVAL -> action.action in setOf("click", "type", "autofill", "navigate")
        }
    }

    suspend fun planNextAction(
        instruction: String,
        snapshot: PageObservationSnapshot,
        settings: AgentModelSettings,
        apiKey: String,
        history: List<String> = emptyList(),
    ): PlannedBrowserAction {
        if (apiKey.trim().isEmpty()) {
            return heuristicPlan(instruction, snapshot)
        }
        return runCatching {
            callOpenAICompatibleLLM(instruction, snapshot, settings, apiKey, history)
        }.getOrElse {
            heuristicPlan(instruction, snapshot)
        }
    }

    fun heuristicPlan(instruction: String, snapshot: PageObservationSnapshot): PlannedBrowserAction {
        val lower = instruction.lowercase()
        val urlMatch = urlRegex.find(instruction)?.value
        if (urlMatch != null) {
            return PlannedBrowserAction(
                action = "navigate",
                url = urlMatch,
                thought = "Navigating isolated workspace to $urlMatch",
            )
        }
        if (lower.contains("autofill") || lower.contains("2fa") || lower.contains("填表") || lower.contains("登录")) {
            return PlannedBrowserAction(
                action = "autofill",
                thought = "Injecting bound Fernet Vault credentials & live 2FA code",
                requiresApproval = true,
            )
        }
        if (lower.contains("scroll up") || lower.contains("向上")) {
            return PlannedBrowserAction(action = "scroll", direction = "up", thought = "Scrolling up")
        }
        if (lower.contains("scroll") || lower.contains("向下") || lower.contains("滚动")) {
            return PlannedBrowserAction(action = "scroll", direction = "down", thought = "Scrolling down")
        }
        if (lower.contains("summarize") || lower.contains("总结") || lower.contains("摘要")) {
            val summary = snapshot.bodyExcerpt.take(260).ifEmpty { snapshot.title.ifEmpty { snapshot.url } }
            return PlannedBrowserAction(
                action = "finish",
                thought = "Page: ${snapshot.title}\n$summary",
            )
        }
        val matchingEl = snapshot.elements.firstOrNull { el ->
            el.label.isNotBlank() && lower.contains(el.label.lowercase())
        }
        if (matchingEl != null) {
            return PlannedBrowserAction(
                action = "click",
                targetId = matchingEl.id,
                thought = "Clicking #${matchingEl.id} (${matchingEl.label})",
                requiresApproval = true,
            )
        }
        return PlannedBrowserAction(
            action = "finish",
            thought = "Inspected ${snapshot.title.ifEmpty { snapshot.url }} (${snapshot.elements.size} interactive elements). Configure an API Key in Studio for multi-step LLM reasoning.",
        )
    }

    private suspend fun callOpenAICompatibleLLM(
        instruction: String,
        snapshot: PageObservationSnapshot,
        settings: AgentModelSettings,
        apiKey: String,
        history: List<String>,
    ): PlannedBrowserAction = withContext(Dispatchers.IO) {
        val base = settings.baseURL.trimEnd('/')
        val conn = (URL("$base/chat/completions").openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"
            connectTimeout = 15_000
            readTimeout = 25_000
            doOutput = true
            setRequestProperty("Content-Type", "application/json")
            setRequestProperty("Authorization", "Bearer $apiKey")
        }
        val elementsBrief = snapshot.elements.take(30).joinToString("\n") {
            "#${it.id} <${it.tag} ${it.type}> ${it.label}"
        }
        val userPrompt = """
            Instruction: $instruction
            Current URL: ${snapshot.url}
            Page Title: ${snapshot.title}
            Recent steps: ${history.joinToString(" -> ")}
            Interactive Elements:
            $elementsBrief
            Return ONLY JSON: {"action":"navigate|click|type|scroll|autofill|finish","targetId":1,"url":"","text":"","direction":"down","thought":"","requiresApproval":false}
        """.trimIndent()

        val payload = buildJsonObject {
            put("model", JsonPrimitive(settings.modelName))
            put("temperature", JsonPrimitive(0.1))
            put("messages", buildJsonArray {
                add(buildJsonObject {
                    put("role", JsonPrimitive("system"))
                    put("content", JsonPrimitive("You are Moltskin Android Browser Agent. Return strict JSON only."))
                })
                add(buildJsonObject {
                    put("role", JsonPrimitive("user"))
                    put("content", JsonPrimitive(userPrompt))
                })
            })
        }
        conn.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
        val respText = conn.inputStream.bufferedReader().readText()
        val root = json.parseToJsonElement(respText).jsonObject
        val content = root["choices"]?.jsonArray?.firstOrNull()?.jsonObject
            ?.get("message")?.jsonObject?.get("content")?.jsonPrimitive?.content
            ?: throw IllegalStateException("Empty LLM response")
        val cleaned = content.trim().removePrefix("```json").removePrefix("```").removeSuffix("```").trim()
        json.decodeFromString<PlannedBrowserAction>(cleaned)
    }
}
