import Foundation

public enum ProxyParserError: LocalizedError, Equatable {
    case emptyInput
    case unsupportedScheme(String)
    case invalidEndpoint(String)
    case invalidPort(String)

    public var errorDescription: String? {
        switch self {
        case .emptyInput:
            return "Proxy text is empty."
        case .unsupportedScheme(let scheme):
            return "Unsupported proxy protocol: \(scheme) (expected HTTP, HTTPS, or SOCKS5)."
        case .invalidEndpoint(let detail):
            return "Invalid proxy endpoint: \(detail)"
        case .invalidPort(let raw):
            return "Invalid proxy port: \(raw)"
        }
    }
}

/// Parses real-world vendor proxy snippets identically to desktop `proxy_parser.py`:
/// - Decodo / Smartproxy / Oxylabs multi-line `curl -U "user:pass" -x "host:port"` commands
/// - Standard & extended URIs (`http://u:p@host:port`, `socks5h://u:p@host:port`, `socks5://host:port:u:p`)
/// - Compact strings (`host:port:user:pass`, `user:pass@host:port`, `[ipv6]:port:user:pass`)
public enum SmartProxyParser {
    public static func parseSingle(_ rawInput: String, defaultName: String? = nil) throws -> ProxyConfigItem {
        let items = try parseBulk(rawInput)
        guard var first = items.first else {
            throw ProxyParserError.emptyInput
        }
        if let customName = defaultName?.trimmingCharacters(in: .whitespacesAndNewlines), !customName.isEmpty {
            first.name = customName
        }
        return first
    }

    public static func parseBulk(_ rawInput: String) throws -> [ProxyConfigItem] {
        let cleaned = normalizeQuotes(rawInput)
            .replacingOccurrences(of: "\\\r\n", with: " ")
            .replacingOccurrences(of: "\\\n", with: " ")

        let rawLines = cleaned
            .components(separatedBy: .newlines)
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }

        guard !rawLines.isEmpty else {
            throw ProxyParserError.emptyInput
        }

        var results: [ProxyConfigItem] = []
        var pendingLabel: String?

        for line in rawLines {
            if line.hasPrefix("#") {
                let comment = String(line.dropFirst()).trimmingCharacters(in: .whitespaces)
                if !comment.isEmpty { pendingLabel = comment }
                continue
            }

            if line.lowercased().hasPrefix("curl ") || line.lowercased().contains(" -x ") || line.lowercased().contains("--proxy") {
                if let parsed = try parseCurlLine(line, preferredName: pendingLabel) {
                    results.append(parsed)
                    pendingLabel = nil
                    continue
                }
            }

            // If line has no digits or colons, treat it as a remark/country header line (e.g. "美国")
            if !line.contains(":") {
                pendingLabel = line
                continue
            }

            let item = try parseEndpointToken(line, defaultScheme: .http, preferredName: pendingLabel)
            results.append(item)
            pendingLabel = nil
        }

        guard !results.isEmpty else {
            throw ProxyParserError.emptyInput
        }
        return results
    }

    private static func normalizeQuotes(_ s: String) -> String {
        s.replacingOccurrences(of: "\u{feff}", with: "")
            .replacingOccurrences(of: "“", with: "\"")
            .replacingOccurrences(of: "”", with: "\"")
            .replacingOccurrences(of: "‘", with: "'")
            .replacingOccurrences(of: "’", with: "'")
    }

    private static func normalizeScheme(_ raw: String?, fallback: ProxyProtocolType = .http) throws -> ProxyProtocolType {
        guard let s = raw?.trimmingCharacters(in: .whitespacesAndNewlines).lowercased(), !s.isEmpty else {
            return fallback
        }
        switch s {
        case "http": return .http
        case "https": return .https
        case "socks5", "socks5h", "socks": return .socks5
        default: throw ProxyParserError.unsupportedScheme(s)
        }
    }

    private static func shellSplit(_ line: String) -> [String] {
        var tokens: [String] = []
        var current = ""
        var quote: Character?
        var escaped = false

        for ch in line {
            if escaped {
                current.append(ch)
                escaped = false
                continue
            }
            if ch == "\\" && quote != "'" {
                escaped = true
                continue
            }
            if let q = quote {
                if ch == q {
                    quote = nil
                } else {
                    current.append(ch)
                }
                continue
            }
            if ch == "\"" || ch == "'" {
                quote = ch
                continue
            }
            if ch.isWhitespace {
                if !current.isEmpty {
                    tokens.append(current)
                    current = ""
                }
                continue
            }
            current.append(ch)
        }
        if !current.isEmpty {
            tokens.append(current)
        }
        return tokens
    }

    private static func parseCurlLine(_ line: String, preferredName: String?) throws -> ProxyConfigItem? {
        let tokens = shellSplit(line)
        var proxyArg: String?
        var userArg: String?
        var defaultScheme: ProxyProtocolType = .http

        var i = 0
        while i < tokens.count {
            let tok = tokens[i]
            if (tok == "-x" || tok == "--proxy") && i + 1 < tokens.count {
                proxyArg = tokens[i + 1]
                i += 2
                continue
            }
            if tok.hasPrefix("--proxy=") {
                proxyArg = String(tok.dropFirst("--proxy=".count))
                i += 1
                continue
            }
            if tok.hasPrefix("-x") && tok.count > 2 {
                proxyArg = String(tok.dropFirst(2))
                i += 1
                continue
            }
            if (tok == "--socks5" || tok == "--socks5-hostname" || tok == "--socks5-basic") && i + 1 < tokens.count {
                proxyArg = tokens[i + 1]
                defaultScheme = .socks5
                i += 2
                continue
            }
            if (tok == "-U" || tok == "--proxy-user") && i + 1 < tokens.count {
                userArg = tokens[i + 1]
                i += 2
                continue
            }
            if tok.hasPrefix("--proxy-user=") {
                userArg = String(tok.dropFirst("--proxy-user=".count))
                i += 1
                continue
            }
            if tok.hasPrefix("-U") && tok.count > 2 {
                userArg = String(tok.dropFirst(2))
                i += 1
                continue
            }
            i += 1
        }

        guard let endpoint = proxyArg else { return nil }
        var item = try parseEndpointToken(endpoint, defaultScheme: defaultScheme, preferredName: preferredName)
        if let uArg = userArg, !uArg.isEmpty {
            let parts = uArg.split(separator: ":", maxSplits: 1, omittingEmptySubsequences: false)
            item.username = String(parts[0]).removingPercentEncoding ?? String(parts[0])
            item.password = parts.count > 1 ? (String(parts[1]).removingPercentEncoding ?? String(parts[1])) : ""
            enrichMetadataFromUsername(&item)
            item.name = suggestedName(for: item, explicitLabel: preferredName)
        }
        return item
    }

    private static func parseEndpointToken(
        _ rawToken: String,
        defaultScheme: ProxyProtocolType,
        preferredName: String?
    ) throws -> ProxyConfigItem {
        let trimmed = rawToken.trimmingCharacters(in: .whitespacesAndNewlines)
        var scheme = defaultScheme
        var rest = trimmed

        if let schemeRange = trimmed.range(of: "://") {
            let schemeStr = String(trimmed[..<schemeRange.lowerBound])
            scheme = try normalizeScheme(schemeStr, fallback: defaultScheme)
            rest = String(trimmed[schemeRange.upperBound...])
            while rest.hasSuffix("/") { rest.removeLast() }
        }

        var hostRaw = ""
        var portRaw = ""
        var username: String?
        var password: String?

        let colonParts = rest.split(separator: ":", omittingEmptySubsequences: false).map(String.init)
        let isColonQuadWithAtInPassword = colonParts.count >= 4 && Int(colonParts[1]) != nil && !colonParts[0].contains("@")

        if !isColonQuadWithAtInPassword, let lastAt = rest.lastIndex(of: "@") {
            let left = String(rest[..<lastAt])
            let right = String(rest[rest.index(after: lastAt)...])
            let credPart: String
            let hostPortPart: String

            if looksLikeHostPort(right) {
                credPart = left
                hostPortPart = right
            } else if looksLikeHostPort(left) {
                hostPortPart = left
                credPart = right
            } else {
                throw ProxyParserError.invalidEndpoint(trimmed)
            }

            let credSplit = credPart.split(separator: ":", maxSplits: 1, omittingEmptySubsequences: false)
            username = String(credSplit[0]).removingPercentEncoding ?? String(credSplit[0])
            password = credSplit.count > 1
                ? (String(credSplit[1]).removingPercentEncoding ?? String(credSplit[1]))
                : ""

            guard let colon = hostPortPart.lastIndex(of: ":") else {
                throw ProxyParserError.invalidEndpoint(hostPortPart)
            }
            hostRaw = String(hostPortPart[..<colon])
            portRaw = String(hostPortPart[hostPortPart.index(after: colon)...])
        } else if rest.hasPrefix("[") {
            guard let closeBracket = rest.firstIndex(of: "]") else {
                throw ProxyParserError.invalidEndpoint(rest)
            }
            hostRaw = String(rest[...closeBracket])
            let afterBracket = String(rest[rest.index(after: closeBracket)...])
            guard afterBracket.hasPrefix(":") else {
                throw ProxyParserError.invalidEndpoint(rest)
            }
            let tailParts = String(afterBracket.dropFirst())
                .split(separator: ":", omittingEmptySubsequences: false)
                .map(String.init)
            portRaw = tailParts[0]
            if tailParts.count >= 3 {
                username = tailParts[1]
                password = tailParts.dropFirst(2).joined(separator: ":")
            } else if tailParts.count != 1 {
                throw ProxyParserError.invalidEndpoint(rest)
            }
        } else {
            let parts = rest.split(separator: ":", omittingEmptySubsequences: false).map(String.init)
            if parts.count == 2 {
                hostRaw = parts[0]
                portRaw = parts[1]
            } else if parts.count >= 4 {
                hostRaw = parts[0]
                portRaw = parts[1]
                username = parts[2]
                password = parts.dropFirst(3).joined(separator: ":")
            } else {
                throw ProxyParserError.invalidEndpoint(rest)
            }
        }

        let cleanHost = hostRaw
            .trimmingCharacters(in: CharacterSet(charactersIn: "[] \t"))
        guard !cleanHost.isEmpty else {
            throw ProxyParserError.invalidEndpoint(trimmed)
        }
        guard let portInt = Int(portRaw), (1...65535).contains(portInt) else {
            throw ProxyParserError.invalidPort(portRaw)
        }

        var item = ProxyConfigItem(
            name: "",
            scheme: scheme,
            host: cleanHost,
            port: UInt16(portInt),
            username: username,
            password: password
        )
        enrichMetadataFromUsername(&item)
        item.name = suggestedName(for: item, explicitLabel: preferredName)
        return item
    }

    private static func looksLikeHostPort(_ s: String) -> Bool {
        guard let colon = s.lastIndex(of: ":") else { return false }
        let host = String(s[..<colon])
        let port = String(s[s.index(after: colon)...])
        guard !host.isEmpty, let p = Int(port), (1...65535).contains(p) else { return false }
        if host.hasPrefix("[") { return host.hasSuffix("]") }
        return !host.contains(":")
    }

    private static func enrichMetadataFromUsername(_ item: inout ProxyConfigItem) {
        guard let u = item.username, !u.isEmpty else { return }
        if let countryMatch = u.range(
            of: #"(?:^|[-_])(?:country|cc|region|zone)[-_]([A-Za-z]{2})(?:$|[-_])"#,
            options: .regularExpression
        ) {
            let token = String(u[countryMatch]).trimmingCharacters(in: CharacterSet(charactersIn: "-_"))
            let alpha = String(token.suffix(2)).uppercased()
            item.countryCode = alpha
            item.timezone = CountryFlag.defaultLocaleAndTimezone(for: alpha).timezone
        }
        if let ipMatch = u.range(
            of: #"(?:^|[-_])ip[-_](\d{1,3}(?:\.\d{1,3}){3})(?:$|[-_])"#,
            options: .regularExpression
        ) {
            let sub = String(u[ipMatch])
            if let digitsRange = sub.range(of: #"\d{1,3}(?:\.\d{1,3}){3}"#, options: .regularExpression) {
                item.exitIP = String(sub[digitsRange])
            }
        }
    }

    private static func suggestedName(for item: ProxyConfigItem, explicitLabel: String?) -> String {
        if let label = explicitLabel?.trimmingCharacters(in: .whitespacesAndNewlines), !label.isEmpty {
            if let ip = item.exitIP {
                return "\(label) · \(ip)"
            }
            return label
        }
        let prefix = item.countryCode ?? item.scheme.displayName
        if let ip = item.exitIP {
            return "\(prefix) · \(ip)"
        }
        return "\(prefix) · \(item.host):\(item.port)"
    }
}
