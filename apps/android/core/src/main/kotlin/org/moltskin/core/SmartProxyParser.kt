package org.moltskin.core

import java.net.URI

/**
 * Multi-format residential proxy parser compatible with desktop `proxy_parser.py` and iOS `ProxyParser.swift`.
 * Supports Decodo/Smartproxy `curl -U ... -x ...`, `socks5://user:pass@host:port`, `http://`,
 * `host:port:user:pass` (including `@` in password), and IPv6 `[host]:port`.
 */
object SmartProxyParser {
    private val curlAuthRegex = Regex("""(?:-U|--proxy-user)\s+["']?([^"'\s]+)["']?""")
    private val curlHostRegex = Regex("""(?:-x|--proxy)\s+["']?([^"'\s]+)["']?""")
    private val countryHintRegex = Regex("""(?:region|country|cc|loc)[-_]([a-zA-Z]{2})(?:[-_]|$)""", RegexOption.IGNORE_CASE)
    private val ipHintRegex = Regex("""ip[-_](\d{1,3}(?:\.\d{1,3}){3})""", RegexOption.IGNORE_CASE)

    fun parseBatch(raw: String): List<ProxyConfigItem> {
        val trimmed = raw.trim()
        if (trimmed.isEmpty()) return emptyList()
        if (trimmed.startsWith("curl ", ignoreCase = true) || trimmed.contains(" -x ") || trimmed.contains(" --proxy ")) {
            return listOfNotNull(parseCurl(trimmed))
        }
        return trimmed.lines()
            .map { it.trim() }
            .filter { it.isNotEmpty() && !it.startsWith("#") }
            .mapNotNull { line ->
                if (line.startsWith("curl ", ignoreCase = true)) parseCurl(line) else parseLine(line)
            }
    }

    fun parseCurl(cmd: String): ProxyConfigItem? {
        val normalized = cmd.replace("\\\n", " ").replace("\n", " ")
        val hostRaw = curlHostRegex.find(normalized)?.groupValues?.get(1) ?: return null
        val authRaw = curlAuthRegex.find(normalized)?.groupValues?.get(1)
        val (user, pass) = splitUserPass(authRaw)
        val (scheme, host, port) = parseEndpoint(hostRaw, ProxyScheme.HTTP) ?: return null
        val cc = extractCountryCode(user)
        val exitHint = extractExitIP(user)
        val label = buildLabel(host, port, cc)
        return ProxyConfigItem(
            name = label,
            scheme = scheme,
            host = host,
            port = port,
            username = user,
            password = pass,
            countryCode = cc,
            exitIP = exitHint,
        )
    }

    fun parseLine(line: String): ProxyConfigItem? {
        val s = line.trim()
        if (s.isEmpty()) return null

        // 1. URI format: socks5://user:pass@host:port or http://...
        if (s.contains("://")) {
            val scheme = when {
                s.startsWith("socks5", ignoreCase = true) -> ProxyScheme.SOCKS5
                s.startsWith("https://", ignoreCase = true) -> ProxyScheme.HTTPS
                else -> ProxyScheme.HTTP
            }
            val uri = runCatching { URI(s) }.getOrNull() ?: return null
            val host = uri.host?.trim('[', ']') ?: return null
            val port = if (uri.port > 0) uri.port else if (scheme == ProxyScheme.SOCKS5) 1080 else 8080
            val (user, pass) = splitUserPass(uri.rawUserInfo)
            val cc = extractCountryCode(user)
            return ProxyConfigItem(
                name = buildLabel(host, port, cc),
                scheme = scheme,
                host = host,
                port = port,
                username = user,
                password = pass,
                countryCode = cc,
                exitIP = extractExitIP(user),
            )
        }

        // 2. Colon 4-part format `host:port:user:pass` (handles `@` and `:` inside password)
        if (!s.startsWith("[")) {
            val parts = s.split(":", limit = 4)
            if (parts.size == 4 && parts[1].toIntOrNull() != null) {
                val host = parts[0]
                val port = parts[1].toInt()
                val user = parts[2]
                val pass = parts[3]
                val cc = extractCountryCode(user)
                return ProxyConfigItem(
                    name = buildLabel(host, port, cc),
                    scheme = ProxyScheme.HTTP,
                    host = host,
                    port = port,
                    username = user,
                    password = pass,
                    countryCode = cc,
                    exitIP = extractExitIP(user),
                )
            }
        }

        // 3. `user:pass@host:port`
        val atIdx = s.lastIndexOf('@')
        if (atIdx > 0) {
            val (user, pass) = splitUserPass(s.substring(0, atIdx))
            val (scheme, host, port) = parseEndpoint(s.substring(atIdx + 1), ProxyScheme.HTTP) ?: return null
            val cc = extractCountryCode(user)
            return ProxyConfigItem(
                name = buildLabel(host, port, cc),
                scheme = scheme,
                host = host,
                port = port,
                username = user,
                password = pass,
                countryCode = cc,
                exitIP = extractExitIP(user),
            )
        }

        // 4. Plain `host:port` or `[ipv6]:port`
        val (scheme, host, port) = parseEndpoint(s, ProxyScheme.HTTP) ?: return null
        return ProxyConfigItem(
            name = buildLabel(host, port, null),
            scheme = scheme,
            host = host,
            port = port,
        )
    }

    private fun parseEndpoint(raw: String, defaultScheme: ProxyScheme): Triple<ProxyScheme, String, Int>? {
        var working = raw.trim()
        var scheme = defaultScheme
        if (working.contains("://")) {
            scheme = when {
                working.startsWith("socks5", ignoreCase = true) -> ProxyScheme.SOCKS5
                working.startsWith("https://", ignoreCase = true) -> ProxyScheme.HTTPS
                else -> ProxyScheme.HTTP
            }
            working = working.substringAfter("://").substringBefore("/")
        }
        if (working.startsWith("[")) {
            val endBracket = working.indexOf(']')
            if (endBracket <= 1) return null
            val host = working.substring(1, endBracket)
            val portStr = working.substring(endBracket + 1).removePrefix(":")
            val port = portStr.toIntOrNull() ?: return null
            return Triple(scheme, host, port)
        }
        val colon = working.lastIndexOf(':')
        if (colon <= 0) return null
        val host = working.substring(0, colon)
        val port = working.substring(colon + 1).toIntOrNull() ?: return null
        return Triple(scheme, host, port)
    }

    private fun splitUserPass(raw: String?): Pair<String?, String?> {
        if (raw.isNullOrBlank()) return null to null
        val idx = raw.indexOf(':')
        return if (idx < 0) raw to "" else raw.substring(0, idx) to raw.substring(idx + 1)
    }

    private fun extractCountryCode(username: String?): String? {
        if (username.isNullOrBlank()) return null
        return countryHintRegex.find(username)?.groupValues?.get(1)?.uppercase()
    }

    private fun extractExitIP(username: String?): String? {
        if (username.isNullOrBlank()) return null
        return ipHintRegex.find(username)?.groupValues?.get(1)
    }

    private fun buildLabel(host: String, port: Int, cc: String?): String {
        val prefix = if (!cc.isNullOrBlank()) "$cc · " else ""
        return "$prefix$host:$port"
    }
}
