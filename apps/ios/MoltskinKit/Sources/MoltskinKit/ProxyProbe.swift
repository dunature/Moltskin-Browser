import Foundation
import Network

public struct ProxyExitCheckResult: Sendable, Equatable {
    public var exitIP: String
    public var countryCode: String?
    public var timezone: String?
    public var org: String?
    public var latencyMs: Int

    public init(
        exitIP: String,
        countryCode: String? = nil,
        timezone: String? = nil,
        org: String? = nil,
        latencyMs: Int
    ) {
        self.exitIP = exitIP
        self.countryCode = countryCode
        self.timezone = timezone
        self.org = org
        self.latencyMs = latencyMs
    }
}

public enum ProxyBridgeFactory {
    /// Builds an iOS 17+ / macOS 14+ `Network.ProxyConfiguration` matching `WKWebsiteDataStore.proxyConfigurations`.
    /// Fail-closed by design in `Network.framework`: if the proxy is unreachable or auth fails, requests fail instead of leaking host cellular/Wi-Fi IP.
    public static func makeNetworkProxyConfiguration(for item: ProxyConfigItem) -> ProxyConfiguration? {
        guard let nwPort = NWEndpoint.Port(rawValue: item.port) else {
            return nil
        }
        let endpoint = NWEndpoint.hostPort(host: NWEndpoint.Host(item.host), port: nwPort)
        let config: ProxyConfiguration
        switch item.scheme {
        case .socks5:
            config = ProxyConfiguration(socksv5Proxy: endpoint)
        case .https:
            config = ProxyConfiguration(httpCONNECTProxy: endpoint, tlsOptions: NWProtocolTLS.Options())
        case .http:
            config = ProxyConfiguration(httpCONNECTProxy: endpoint, tlsOptions: nil)
        }
        if let user = item.username, !user.isEmpty {
            config.applyCredential(username: user, password: item.password ?? "")
        }
        return config
    }

    public static func makeProxiedURLSession(for proxy: ProxyConfigItem?, timeout: TimeInterval = 10) -> URLSession {
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = timeout
        cfg.timeoutIntervalForResource = timeout + 2
        cfg.waitsForConnectivity = false
        if let proxy, let netProxy = makeNetworkProxyConfiguration(for: proxy) {
            cfg.proxyConfigurations = [netProxy]
        }
        return URLSession(configuration: cfg)
    }

    /// Probes the real exit IP, country, and timezone over the exact `ProxyConfiguration` bound to a workspace before loading pages.
    public static func verifyExitIP(for proxy: ProxyConfigItem?) async throws -> ProxyExitCheckResult {
        let session = makeProxiedURLSession(for: proxy, timeout: 9)
        defer { session.invalidateAndCancel() }

        let started = ContinuousClock.now
        // Primary: ipinfo.io/json; fallback: api.ipify.org
        if let url = URL(string: "https://ipinfo.io/json") {
            var req = URLRequest(url: url)
            req.setValue("application/json", forHTTPHeaderField: "Accept")
            if let (data, resp) = try? await session.data(for: req),
               let http = resp as? HTTPURLResponse,
               (200..<300).contains(http.statusCode),
               let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
               let ip = (json["ip"] as? String)?.trimmingCharacters(in: .whitespacesAndNewlines),
               !ip.isEmpty {
                let elapsed = started.duration(to: .now)
                let ms = max(1, Int(elapsed.components.seconds * 1000) + Int(elapsed.components.attoseconds / 1_000_000_000_000_000))
                return ProxyExitCheckResult(
                    exitIP: ip,
                    countryCode: (json["country"] as? String)?.uppercased(),
                    timezone: json["timezone"] as? String,
                    org: json["org"] as? String,
                    latencyMs: ms
                )
            }
        }

        let fallbackURL = URL(string: "https://api.ipify.org?format=json")!
        let (data, response) = try await session.data(from: fallbackURL)
        guard let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
        guard let obj = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let ip = (obj["ip"] as? String)?.trimmingCharacters(in: .whitespacesAndNewlines),
              !ip.isEmpty else {
            throw URLError(.cannotParseResponse)
        }
        let elapsed = started.duration(to: .now)
        let ms = max(1, Int(elapsed.components.seconds * 1000) + Int(elapsed.components.attoseconds / 1_000_000_000_000_000))
        return ProxyExitCheckResult(
            exitIP: ip,
            countryCode: proxy?.countryCode,
            timezone: proxy?.timezone,
            org: nil,
            latencyMs: ms
        )
    }
}
