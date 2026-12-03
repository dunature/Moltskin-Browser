import Foundation

public enum ProxyProtocolType: String, Codable, CaseIterable, Identifiable, Sendable {
    case http
    case https
    case socks5

    public var id: String { rawValue }

    public var displayName: String {
        switch self {
        case .http: return "HTTP"
        case .https: return "HTTPS"
        case .socks5: return "SOCKS5"
        }
    }
}

public enum ProxyHealthStatus: String, Codable, Sendable {
    case unchecked
    case ok
    case slow
    case failed
}

public struct ProxyConfigItem: Identifiable, Codable, Hashable, Sendable {
    public var id: UUID
    public var name: String
    public var scheme: ProxyProtocolType
    public var host: String
    public var port: UInt16
    public var username: String?
    public var password: String?
    public var exitIP: String?
    public var countryCode: String?
    public var timezone: String?
    public var latencyMs: Int?
    public var status: ProxyHealthStatus
    public var createdAt: Date

    public init(
        id: UUID = UUID(),
        name: String,
        scheme: ProxyProtocolType = .http,
        host: String,
        port: UInt16,
        username: String? = nil,
        password: String? = nil,
        exitIP: String? = nil,
        countryCode: String? = nil,
        timezone: String? = nil,
        latencyMs: Int? = nil,
        status: ProxyHealthStatus = .unchecked,
        createdAt: Date = Date()
    ) {
        self.id = id
        self.name = name
        self.scheme = scheme
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.exitIP = exitIP
        self.countryCode = countryCode
        self.timezone = timezone
        self.latencyMs = latencyMs
        self.status = status
        self.createdAt = createdAt
    }

    public var endpointSummary: String {
        "\(scheme.displayName) · \(host):\(port)"
    }

    public var flagEmoji: String {
        CountryFlag.emoji(for: countryCode)
    }
}

public enum WebRTCLeakPolicy: String, Codable, CaseIterable, Identifiable, Sendable {
    case proxyOnly
    case strictBlock
    case standard

    public var id: String { rawValue }
}

public struct BrowserTabItem: Identifiable, Codable, Hashable, Sendable {
    public var id: UUID
    public var title: String
    public var urlString: String
    public var lastVisitedAt: Date

    public init(
        id: UUID = UUID(),
        title: String = "New Tab",
        urlString: String = "https://www.wikipedia.org",
        lastVisitedAt: Date = Date()
    ) {
        self.id = id
        self.title = title
        self.urlString = urlString
        self.lastVisitedAt = lastVisitedAt
    }
}

public struct WorkspaceProfile: Identifiable, Codable, Hashable, Sendable {
    public var id: UUID
    /// Persistent UUID passed to `WKWebsiteDataStore(forIdentifier:)` for OS-level physical storage & TLS session isolation.
    public var dataStoreIdentifier: UUID
    public var name: String
    public var groupTag: String
    public var iconSymbol: String
    public var accentHex: String
    public var proxyID: UUID?
    public var preferredLanguage: String
    public var timezoneIdentifier: String
    public var webrtcPolicy: WebRTCLeakPolicy
    public var preflightIPGateEnabled: Bool
    public var vaultCredentialID: UUID?
    public var tabs: [BrowserTabItem]
    public var activeTabID: UUID?
    public var personaPrompt: String
    public var notes: String
    public var lastVerifiedIP: String?
    public var lastVerifiedCountry: String?
    public var lastOpenedAt: Date?
    public var createdAt: Date

    public init(
        id: UUID = UUID(),
        dataStoreIdentifier: UUID = UUID(),
        name: String,
        groupTag: String = "Social",
        iconSymbol: String = "globe.americas.fill",
        accentHex: String = "#2563EB",
        proxyID: UUID? = nil,
        preferredLanguage: String = "en-US",
        timezoneIdentifier: String = "America/New_York",
        webrtcPolicy: WebRTCLeakPolicy = .proxyOnly,
        preflightIPGateEnabled: Bool = true,
        vaultCredentialID: UUID? = nil,
        tabs: [BrowserTabItem] = [BrowserTabItem(title: "Start", urlString: "https://checkip.amazonaws.com")],
        activeTabID: UUID? = nil,
        personaPrompt: String = "",
        notes: String = "",
        lastVerifiedIP: String? = nil,
        lastVerifiedCountry: String? = nil,
        lastOpenedAt: Date? = nil,
        createdAt: Date = Date()
    ) {
        self.id = id
        self.dataStoreIdentifier = dataStoreIdentifier
        self.name = name
        self.groupTag = groupTag
        self.iconSymbol = iconSymbol
        self.accentHex = accentHex
        self.proxyID = proxyID
        self.preferredLanguage = preferredLanguage
        self.timezoneIdentifier = timezoneIdentifier
        self.webrtcPolicy = webrtcPolicy
        self.preflightIPGateEnabled = preflightIPGateEnabled
        self.vaultCredentialID = vaultCredentialID
        self.tabs = tabs
        self.activeTabID = activeTabID ?? tabs.first?.id
        self.personaPrompt = personaPrompt
        self.notes = notes
        self.lastVerifiedIP = lastVerifiedIP
        self.lastVerifiedCountry = lastVerifiedCountry
        self.lastOpenedAt = lastOpenedAt
        self.createdAt = createdAt
    }
}

public struct VaultCredential: Identifiable, Codable, Hashable, Sendable {
    public var id: UUID
    public var title: String
    public var domain: String
    public var username: String
    public var encryptedPassword: String
    public var encryptedTOTPSecret: String?
    public var notes: String
    public var boundWorkspaceID: UUID?
    public var updatedAt: Date

    public init(
        id: UUID = UUID(),
        title: String,
        domain: String,
        username: String,
        encryptedPassword: String,
        encryptedTOTPSecret: String? = nil,
        notes: String = "",
        boundWorkspaceID: UUID? = nil,
        updatedAt: Date = Date()
    ) {
        self.id = id
        self.title = title
        self.domain = domain
        self.username = username
        self.encryptedPassword = encryptedPassword
        self.encryptedTOTPSecret = encryptedTOTPSecret
        self.notes = notes
        self.boundWorkspaceID = boundWorkspaceID
        self.updatedAt = updatedAt
    }
}

public enum AgentGovernanceMode: String, Codable, CaseIterable, Identifiable, Sendable {
    case approval
    case autoDraft
    case solo

    public var id: String { rawValue }
}

public struct AgentExecutionStep: Identifiable, Codable, Hashable, Sendable {
    public enum StepKind: String, Codable, Sendable {
        case userInstruction
        case observation
        case action
        case approvalRequired
        case result
        case error
    }

    public var id: UUID
    public var workspaceID: UUID?
    public var workspaceName: String
    public var kind: StepKind
    public var summary: String
    public var detail: String?
    public var timestamp: Date

    public init(
        id: UUID = UUID(),
        workspaceID: UUID? = nil,
        workspaceName: String = "",
        kind: StepKind,
        summary: String,
        detail: String? = nil,
        timestamp: Date = Date()
    ) {
        self.id = id
        self.workspaceID = workspaceID
        self.workspaceName = workspaceName
        self.kind = kind
        self.summary = summary
        self.detail = detail
        self.timestamp = timestamp
    }
}

public struct AgentModelSettings: Codable, Hashable, Sendable {
    public var baseURL: String
    public var modelName: String
    public var governanceMode: AgentGovernanceMode
    public var maxSteps: Int

    public init(
        baseURL: String = "https://api.deepseek.com/v1",
        modelName: String = "deepseek-chat",
        governanceMode: AgentGovernanceMode = .approval,
        maxSteps: Int = 8
    ) {
        self.baseURL = baseURL
        self.modelName = modelName
        self.governanceMode = governanceMode
        self.maxSteps = maxSteps
    }
}

public struct RemoteDesktopConnection: Codable, Hashable, Sendable {
    public var serverURL: String
    public var deviceLabel: String
    public var lastConnectedVersion: String?
    public var lastSyncedAt: Date?

    public init(
        serverURL: String = "http://127.0.0.1:8765",
        deviceLabel: String = "Mac Studio · Moltskin Desktop",
        lastConnectedVersion: String? = nil,
        lastSyncedAt: Date? = nil
    ) {
        self.serverURL = serverURL
        self.deviceLabel = deviceLabel
        self.lastConnectedVersion = lastConnectedVersion
        self.lastSyncedAt = lastSyncedAt
    }
}

public enum CountryFlag {
    public static func emoji(for countryCode: String?) -> String {
        guard let raw = countryCode?.trimmingCharacters(in: .whitespacesAndNewlines).uppercased(),
              raw.count == 2 else {
            return "🌐"
        }
        let base: UInt32 = 127397
        var scalars = String.UnicodeScalarView()
        for scalar in raw.unicodeScalars {
            guard scalar.value >= 65 && scalar.value <= 90,
                  let flagScalar = UnicodeScalar(base + scalar.value) else {
                return "🌐"
            }
            scalars.append(flagScalar)
        }
        return String(scalars)
    }

    public static func defaultLocaleAndTimezone(for countryCode: String?) -> (language: String, timezone: String) {
        switch (countryCode ?? "").uppercased() {
        case "US": return ("en-US", "America/New_York")
        case "GB", "UK": return ("en-GB", "Europe/London")
        case "JP": return ("ja-JP", "Asia/Tokyo")
        case "KR": return ("ko-KR", "Asia/Seoul")
        case "DE": return ("de-DE", "Europe/Berlin")
        case "FR": return ("fr-FR", "Europe/Paris")
        case "ES": return ("es-ES", "Europe/Madrid")
        case "IT": return ("it-IT", "Europe/Rome")
        case "PT", "BR": return ("pt-BR", "America/Sao_Paulo")
        case "RU": return ("ru-RU", "Europe/Moscow")
        case "UA": return ("uk-UA", "Europe/Kyiv")
        case "PL": return ("pl-PL", "Europe/Warsaw")
        case "TR": return ("tr-TR", "Europe/Istanbul")
        case "VN": return ("vi-VN", "Asia/Ho_Chi_Minh")
        case "TH": return ("th-TH", "Asia/Bangkok")
        case "ID": return ("id-ID", "Asia/Jakarta")
        case "IN": return ("hi-IN", "Asia/Kolkata")
        case "AE", "SA": return ("ar-SA", "Asia/Riyadh")
        case "IR": return ("fa-IR", "Asia/Tehran")
        case "TW", "HK": return ("zh-TW", "Asia/Taipei")
        case "SG": return ("en-US", "Asia/Singapore")
        default: return ("en-US", "America/New_York")
        }
    }
}
