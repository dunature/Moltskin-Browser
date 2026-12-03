package org.moltskin.core

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import java.net.HttpURLConnection
import java.net.URI
import java.net.URL
import java.net.URLDecoder

data class PairingPayload(
    val serverURL: String,
    val token: String,
)

data class GitHubReleaseInfo(
    val tagName: String,
    val apkDownloadUrl: String?,
    val htmlUrl: String,
    val notes: String,
)

object DesktopCompanionClient {
    private val json = Json { ignoreUnknownKeys = true }

    fun parsePairingPayload(raw: String): PairingPayload? {
        val trimmed = raw.trim()
        if (!trimmed.lowercase().startsWith("moltskin://pair")) return null
        val uri = runCatching { URI(trimmed) }.getOrNull() ?: return null
        val params = (uri.rawQuery ?: "")
            .split("&")
            .mapNotNull { pair ->
                val idx = pair.indexOf('=')
                if (idx <= 0) null
                else pair.substring(0, idx).lowercase() to URLDecoder.decode(pair.substring(idx + 1), "UTF-8")
            }.toMap()
        val url = params["url"]?.trimEnd('/') ?: return null
        val token = params["token"] ?: ""
        return PairingPayload(serverURL = url, token = token)
    }

    suspend fun checkHealth(serverURL: String): String = withContext(Dispatchers.IO) {
        val body = httpRequest("${serverURL.trimEnd('/')}/api/v1/health", "GET", token = "")
        val obj = json.parseToJsonElement(body).jsonObject
        obj["version"]?.jsonPrimitive?.content ?: "1.0"
    }

    suspend fun fetchProfiles(serverURL: String, token: String): List<DesktopRemoteProfile> = withContext(Dispatchers.IO) {
        val body = httpRequest("${serverURL.trimEnd('/')}/api/v1/profiles", "GET", token = token)
        val el = json.parseToJsonElement(body)
        val arr = if (el is JsonObject) el["profiles"]?.jsonArray ?: el["items"]?.jsonArray else el.jsonArray
        arr?.mapNotNull { item ->
            val o = item.jsonObject
            val id = o["id"]?.jsonPrimitive?.content ?: return@mapNotNull null
            DesktopRemoteProfile(
                id = id,
                name = o["name"]?.jsonPrimitive?.content ?: id,
                status = o["status"]?.jsonPrimitive?.content ?: "stopped",
                osFamily = o["os_family"]?.jsonPrimitive?.content ?: "macos",
                browserLanguage = o["language"]?.jsonPrimitive?.content ?: "en-US",
            )
        } ?: emptyList()
    }

    suspend fun fetchMemoryPool(serverURL: String, token: String): DesktopMemoryPoolStatus = withContext(Dispatchers.IO) {
        val body = httpRequest("${serverURL.trimEnd('/')}/api/v1/memory-pool/status", "GET", token = token)
        val o = json.parseToJsonElement(body).jsonObject
        DesktopMemoryPoolStatus(
            residentCount = o["resident_count"]?.jsonPrimitive?.intOrNull ?: 0,
            maxResident = o["max_resident"]?.jsonPrimitive?.intOrNull ?: 5,
            savedMB = o["estimated_saved_mb"]?.jsonPrimitive?.intOrNull ?: 0,
        )
    }

    suspend fun setProfileRunning(serverURL: String, token: String, profileId: String, launch: Boolean) = withContext(Dispatchers.IO) {
        val action = if (launch) "launch" else "stop"
        httpRequest("${serverURL.trimEnd('/')}/api/v1/profiles/$profileId/$action", "POST", token = token, jsonBody = "{}")
    }

    suspend fun reclaimIdleMemory(serverURL: String, token: String) = withContext(Dispatchers.IO) {
        httpRequest("${serverURL.trimEnd('/')}/api/v1/memory-pool/reclaim", "POST", token = token, jsonBody = "{}")
    }

    suspend fun sendDesktopAgentPrompt(serverURL: String, token: String, prompt: String, profileId: String?): String = withContext(Dispatchers.IO) {
        val payload = buildJsonObject {
            put("prompt", prompt)
            if (!profileId.isNullOrBlank()) put("profile_id", profileId)
        }
        val body = httpRequest("${serverURL.trimEnd('/')}/api/v1/agent/chat", "POST", token = token, jsonBody = payload.toString())
        val o = json.parseToJsonElement(body).jsonObject
        o["reply"]?.jsonPrimitive?.content ?: o["message"]?.jsonPrimitive?.content ?: body
    }

    suspend fun checkLatestGitHubRelease(repo: String = "yushui2022/Moltskin-Browser"): GitHubReleaseInfo = withContext(Dispatchers.IO) {
        val conn = (URL("https://api.github.com/repos/$repo/releases/latest").openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            connectTimeout = 8_000
            readTimeout = 8_000
            setRequestProperty("Accept", "application/vnd.github+json")
            setRequestProperty("User-Agent", "Moltskin-Android-GitHub-Edition")
        }
        val raw = conn.inputStream.bufferedReader().readText()
        val obj = json.parseToJsonElement(raw).jsonObject
        val tag = obj["tag_name"]?.jsonPrimitive?.content ?: "v0.0.0"
        val htmlUrl = obj["html_url"]?.jsonPrimitive?.content ?: "https://github.com/$repo/releases"
        val notes = obj["body"]?.jsonPrimitive?.content?.take(300) ?: ""
        val apkUrl = obj["assets"]?.jsonArray?.firstOrNull { asset ->
            asset.jsonObject["name"]?.jsonPrimitive?.content?.endsWith(".apk", ignoreCase = true) == true
        }?.jsonObject?.get("browser_download_url")?.jsonPrimitive?.content
        GitHubReleaseInfo(tagName = tag, apkDownloadUrl = apkUrl, htmlUrl = htmlUrl, notes = notes)
    }

    private fun httpRequest(url: String, method: String, token: String, jsonBody: String? = null): String {
        val conn = (URL(url).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 8_000
            readTimeout = 12_000
            setRequestProperty("Accept", "application/json")
            if (token.isNotBlank()) setRequestProperty("Authorization", "Bearer $token")
            if (jsonBody != null) {
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
            }
        }
        if (jsonBody != null) {
            conn.outputStream.use { it.write(jsonBody.toByteArray(Charsets.UTF_8)) }
        }
        val stream = if (conn.responseCode in 200..299) conn.inputStream else conn.errorStream
        val text = stream?.bufferedReader()?.readText().orEmpty()
        if (conn.responseCode !in 200..299) {
            throw IllegalStateException("HTTP ${conn.responseCode}: ${text.take(180)}")
        }
        return text
    }
}
