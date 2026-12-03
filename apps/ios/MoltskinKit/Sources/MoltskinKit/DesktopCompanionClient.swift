import Foundation

public struct DesktopRemoteProfile: Identifiable, Codable, Hashable, Sendable {
    public var id: String
    public var name: String
    public var status: String
    public var osFamily: String
    public var proxySummary: String
    public var browserLanguage: String

    public init(
        id: String,
        name: String,
        status: String,
        osFamily: String = "macos",
        proxySummary: String = "",
        browserLanguage: String = "en-US"
    ) {
        self.id = id
        self.name = name
        self.status = status
        self.osFamily = osFamily
        self.proxySummary = proxySummary
        self.browserLanguage = browserLanguage
    }

    public var isRunning: Bool {
        status == "running" || status == "starting"
    }
}

public struct DesktopMemoryPoolStatus: Codable, Sendable {
    public var residentCount: Int
    public var maxResident: Int
    public var hibernatedCount: Int
    public var savedMB: Int

    public init(residentCount: Int = 0, maxResident: Int = 10, hibernatedCount: Int = 0, savedMB: Int = 0) {
        self.residentCount = residentCount
        self.maxResident = maxResident
        self.hibernatedCount = hibernatedCount
        self.savedMB = savedMB
    }
}

/// Connects the iOS app to a desktop Moltskin instance (`http://LAN-IP:8765` or Tailscale/Cloudflare tunnel)
/// to inspect/launch/stop full 42-patch C++ Chromium profiles, stream/tap live viewports, hibernate idle RAM, and dispatch AI studio commands.
public enum DesktopCompanionClient {
    /// Parses `moltskin://pair?url=http%3A%2F%2F192.168.1.10%3A8765&token=abc123` or `http://host:8765#token=...`.
    public static func parsePairingPayload(_ raw: String) -> (serverURL: String, token: String)? {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let comps = URLComponents(string: trimmed) else { return nil }
        if comps.scheme?.lowercased() == "moltskin" {
            let urlVal = comps.queryItems?.first(where: { $0.name == "url" })?.value ?? ""
            let tokVal = comps.queryItems?.first(where: { $0.name == "token" })?.value ?? ""
            guard !urlVal.isEmpty, !tokVal.isEmpty else { return nil }
            return (urlVal.trimmingCharacters(in: CharacterSet(charactersIn: "/")), tokVal)
        }
        if let scheme = comps.scheme?.lowercased(), (scheme == "http" || scheme == "https"),
           let tokVal = comps.queryItems?.first(where: { $0.name == "token" })?.value, !tokVal.isEmpty {
            var base = comps
            base.queryItems = nil
            base.fragment = nil
            if let cleanURL = base.string?.trimmingCharacters(in: CharacterSet(charactersIn: "/")) {
                return (cleanURL, tokVal)
            }
        }
        return nil
    }

    public static func checkHealth(serverURL: String) async throws -> String {
        let url = try endpoint(serverURL, path: "/api/v1/health")
        let (data, resp) = try await URLSession.shared.data(from: url)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode),
              let obj = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw URLError(.badServerResponse)
        }
        return (obj["version"] as? String) ?? "connected"
    }

    public static func fetchProfiles(serverURL: String, token: String) async throws -> [DesktopRemoteProfile] {
        let req = try authorizedRequest(serverURL, path: "/api/v1/profiles", token: token)
        let (data, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode),
              let root = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let items = root["data"] as? [[String: Any]] else {
            throw URLError(.userAuthenticationRequired)
        }
        return items.compactMap { row in
            guard let id = row["id"] as? String,
                  let name = row["name"] as? String else { return nil }
            let status = (row["status"] as? String) ?? "ready"
            let plat = (row["chromium_platform"] as? String) ?? ""
            let osFamily = plat.split(separator: ":").first.map(String.init) ?? "desktop"
            let lang = (row["browser_language"] as? String) ?? "en-US"
            let proxyID = (row["proxy_id"] as? String) ?? ""
            return DesktopRemoteProfile(
                id: id,
                name: name,
                status: status,
                osFamily: osFamily.isEmpty ? "desktop" : osFamily,
                proxySummary: proxyID.isEmpty ? "Direct" : proxyID,
                browserLanguage: lang.isEmpty ? "en-US" : lang
            )
        }
    }

    public static func setProfileRunning(serverURL: String, token: String, profileID: String, launch: Bool) async throws {
        let action = launch ? "launch" : "stop"
        var req = try authorizedRequest(serverURL, path: "/api/v1/profiles/\(profileID)/\(action)", token: token)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = Data("{}".utf8)
        let (_, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
    }

    public static func captureScreenshot(serverURL: String, token: String, profileID: String) async throws -> Data {
        var req = try authorizedRequest(serverURL, path: "/api/v1/profiles/\(profileID)/pages/screenshot", token: token)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = Data(#"{"full_page":false,"format":"jpeg"}"#.utf8)
        let (data, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode),
              let root = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let payload = root["data"] as? [String: Any],
              let b64 = payload["data_base64"] as? String,
              let decoded = Data(base64Encoded: b64) else {
            throw URLError(.cannotDecodeContentData)
        }
        return decoded
    }

    public static func sendRemoteTap(serverURL: String, token: String, profileID: String, x: Int, y: Int) async throws {
        var req = try authorizedRequest(serverURL, path: "/api/v1/profiles/\(profileID)/live/input", token: token)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let body: [String: Any] = ["type": "click", "x": x, "y": y, "button": "left"]
        req.httpBody = try JSONSerialization.data(withJSONObject: body)
        _ = try await URLSession.shared.data(for: req)
    }

    public static func sendRemoteNavigate(serverURL: String, token: String, profileID: String, urlString: String) async throws {
        var req = try authorizedRequest(serverURL, path: "/api/v1/profiles/\(profileID)/pages/navigate", token: token)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let body: [String: Any] = ["url": urlString]
        req.httpBody = try JSONSerialization.data(withJSONObject: body)
        _ = try await URLSession.shared.data(for: req)
    }

    public static func fetchMemoryPool(serverURL: String, token: String) async throws -> DesktopMemoryPoolStatus {
        let req = try authorizedRequest(serverURL, path: "/api/v1/memory-pool", token: token)
        let (data, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode),
              let root = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let d = root["data"] as? [String: Any] else {
            throw URLError(.badServerResponse)
        }
        return DesktopMemoryPoolStatus(
            residentCount: (d["resident_count"] as? Int) ?? 0,
            maxResident: (d["max_resident"] as? Int) ?? 10,
            hibernatedCount: (d["hibernated_count"] as? Int) ?? 0,
            savedMB: Int((d["estimated_saved_mb"] as? Double) ?? Double((d["estimated_saved_mb"] as? Int) ?? 0))
        )
    }

    public static func reclaimIdleMemory(serverURL: String, token: String) async throws {
        var req = try authorizedRequest(serverURL, path: "/api/v1/memory-pool/reclaim", token: token)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = Data("{}".utf8)
        _ = try await URLSession.shared.data(for: req)
    }

    public static func sendDesktopAgentPrompt(serverURL: String, token: String, prompt: String, profileID: String?) async throws -> String {
        var req = try authorizedRequest(serverURL, path: "/api/v1/agent/chat", token: token)
        req.httpMethod = "POST"
        req.timeoutInterval = 45
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        var body: [String: Any] = ["message": prompt]
        if let profileID, !profileID.isEmpty {
            body["profile_id"] = profileID
        }
        req.httpBody = try JSONSerialization.data(withJSONObject: body)
        let (data, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode),
              let root = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw URLError(.badServerResponse)
        }
        if let d = root["data"] as? [String: Any], let reply = d["reply"] as? String {
            return reply
        }
        return "Dispatched to Desktop AI Studio."
    }

    private static func endpoint(_ base: String, path: String) throws -> URL {
        let clean = base.trimmingCharacters(in: CharacterSet(charactersIn: "/ "))
        guard let url = URL(string: clean + path) else {
            throw URLError(.badURL)
        }
        return url
    }

    private static func authorizedRequest(_ base: String, path: String, token: String) throws -> URLRequest {
        let url = try endpoint(base, path: path)
        var req = URLRequest(url: url)
        req.timeoutInterval = 12
        req.setValue("Bearer \(token.trimmingCharacters(in: .whitespacesAndNewlines))", forHTTPHeaderField: "Authorization")
        return req
    }
}
