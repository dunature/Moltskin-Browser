import Foundation

public struct DOMElementDigest: Codable, Hashable, Sendable {
    public var id: Int
    public var tag: String
    public var type: String
    public var label: String
    public var x: Int
    public var y: Int

    public init(id: Int, tag: String, type: String, label: String, x: Int, y: Int) {
        self.id = id
        self.tag = tag
        self.type = type
        self.label = label
        self.x = x
        self.y = y
    }
}

public struct PageObservationSnapshot: Codable, Sendable {
    public var url: String
    public var title: String
    public var bodyExcerpt: String
    public var elements: [DOMElementDigest]

    public init(url: String, title: String, bodyExcerpt: String, elements: [DOMElementDigest]) {
        self.url = url
        self.title = title
        self.bodyExcerpt = bodyExcerpt
        self.elements = elements
    }
}

public struct PlannedBrowserAction: Codable, Equatable, Sendable {
    public enum ActionType: String, Codable, Sendable {
        case navigate
        case click
        case type
        case scroll
        case autofill
        case finish
    }

    public var action: ActionType
    public var url: String?
    public var targetId: Int?
    public var text: String?
    public var submit: Bool?
    public var direction: String?
    public var thought: String
    public var requiresHumanApproval: Bool

    public init(
        action: ActionType,
        url: String? = nil,
        targetId: Int? = nil,
        text: String? = nil,
        submit: Bool? = nil,
        direction: String? = nil,
        thought: String,
        requiresHumanApproval: Bool = false
    ) {
        self.action = action
        self.url = url
        self.targetId = targetId
        self.text = text
        self.submit = submit
        self.direction = direction
        self.thought = thought
        self.requiresHumanApproval = requiresHumanApproval
    }
}

/// Drives isolated `WKWebView` workspaces via OpenAI-compatible LLM endpoints (DeepSeek / OpenAI / OpenRouter / Claude-via-proxy)
/// plus a zero-key deterministic local command planner for instant offline navigation, scrolling, autofill, and page extraction.
public enum BrowserAgentPlanner {
    private static let sensitiveWords = [
        "publish", "post", "pay", "checkout", "purchase", "buy", "delete", "remove", "transfer", "send",
        "发布", "提交订单", "支付", "购买", "删除", "转账", "发送",
    ]

    public static func planNextAction(
        goal: String,
        persona: String,
        observation: PageObservationSnapshot,
        history: [String],
        settings: AgentModelSettings,
        apiKey: String?
    ) async throws -> PlannedBrowserAction {
        let trimmedKey = (apiKey ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmedKey.isEmpty {
            return heuristicPlan(goal: goal, observation: observation, history: history, mode: settings.governanceMode)
        }

        let base = settings.baseURL.trimmingCharacters(in: CharacterSet(charactersIn: "/ "))
        guard let endpoint = URL(string: "\(base)/chat/completions") else {
            return heuristicPlan(goal: goal, observation: observation, history: history, mode: settings.governanceMode)
        }

        let elementsText = observation.elements.prefix(45).map { el in
            "[\(el.id)] <\(el.tag)\(el.type.isEmpty ? "" : " type=\(el.type)")> \"\(el.label)\" @(\(el.x),\(el.y))"
        }.joined(separator: "\n")

        let systemPrompt = """
        You are Moltskin iOS Browser Agent controlling an isolated mobile Safari workspace.
        \(persona.isEmpty ? "" : "Workspace Persona: \(persona)")
        Respond ONLY with a single JSON object matching:
        {
          "action": "navigate" | "click" | "type" | "scroll" | "autofill" | "finish",
          "url": "https://... (for navigate)",
          "targetId": 1,
          "text": "text to type or final answer for finish",
          "submit": false,
          "direction": "down" | "up",
          "thought": "brief 1-sentence reason in user's language",
          "requiresHumanApproval": true/false (true if clicking a final publish, payment, or destructive button)
        }
        """

        let userPrompt = """
        Goal: \(goal)
        Previous steps: \(history.isEmpty ? "None" : history.joined(separator: " -> "))
        Current URL: \(observation.url)
        Title: \(observation.title)
        Visible text excerpt: \(observation.bodyExcerpt.prefix(700))
        Interactive elements:
        \(elementsText.isEmpty ? "(none)" : elementsText)
        """

        let body: [String: Any] = [
            "model": settings.modelName,
            "temperature": 0.1,
            "response_format": ["type": "json_object"],
            "messages": [
                ["role": "system", "content": systemPrompt],
                ["role": "user", "content": userPrompt],
            ],
        ]

        var request = URLRequest(url: endpoint)
        request.httpMethod = "POST"
        request.timeoutInterval = 25
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer \(trimmedKey)", forHTTPHeaderField: "Authorization")
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            let errText = String(data: data, encoding: .utf8) ?? "HTTP error"
            throw NSError(domain: "MoltskinAgent", code: 1, userInfo: [NSLocalizedDescriptionKey: String(errText.prefix(180))])
        }

        guard let root = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let choices = root["choices"] as? [[String: Any]],
              let msg = choices.first?["message"] as? [String: Any],
              let content = msg["content"] as? String else {
            throw NSError(domain: "MoltskinAgent", code: 2, userInfo: [NSLocalizedDescriptionKey: "Invalid LLM JSON response"])
        }

        let cleanedJSON = extractJSONObject(from: content)
        var planned = try JSONDecoder().decode(PlannedBrowserAction.self, from: Data(cleanedJSON.utf8))
        applyGovernanceRules(&planned, observation: observation, mode: settings.governanceMode)
        return planned
    }

    public static func heuristicPlan(
        goal: String,
        observation: PageObservationSnapshot,
        history: [String],
        mode: AgentGovernanceMode
    ) -> PlannedBrowserAction {
        let lower = goal.lowercased()

        if history.isEmpty {
            if let urlRange = goal.range(of: #"https?://[^\s]+"#, options: .regularExpression) {
                let targetURL = String(goal[urlRange])
                if observation.url != targetURL {
                    return PlannedBrowserAction(action: .navigate, url: targetURL, thought: "Navigating to \(targetURL)")
                }
            }
            if lower.contains("autofill") || lower.contains("自动填") || lower.contains("登录") || lower.contains("2fa") {
                var act = PlannedBrowserAction(action: .autofill, thought: "Filling bound Vault credentials & live 2FA code")
                applyGovernanceRules(&act, observation: observation, mode: mode)
                return act
            }
            if lower.contains("scroll") || lower.contains("滚动") || lower.contains("下滑") {
                let dir = (lower.contains("up") || lower.contains("上")) ? "up" : "down"
                return PlannedBrowserAction(action: .scroll, direction: dir, thought: "Scrolling \(dir) on active page")
            }
            // Match button/link click by keyword
            for el in observation.elements where !el.label.isEmpty {
                if goal.localizedCaseInsensitiveContains(el.label) && el.label.count >= 2 {
                    var act = PlannedBrowserAction(action: .click, targetId: el.id, thought: "Clicking matching element [\(el.id)] \(el.label)")
                    applyGovernanceRules(&act, observation: observation, mode: mode)
                    return act
                }
            }
        }

        let summary = observation.title.isEmpty
            ? String(observation.bodyExcerpt.prefix(220))
            : "\(observation.title) — \(observation.bodyExcerpt.prefix(180))"
        return PlannedBrowserAction(
            action: .finish,
            text: summary.isEmpty ? "Page ready (\(observation.elements.count) interactive elements indexed)." : summary,
            thought: "Completed local inspection (\(observation.elements.count) interactive elements)."
        )
    }

    private static func applyGovernanceRules(
        _ planned: inout PlannedBrowserAction,
        observation: PageObservationSnapshot,
        mode: AgentGovernanceMode
    ) {
        switch mode {
        case .solo:
            planned.requiresHumanApproval = false
        case .autoDraft:
            if planned.action == .click,
               let id = planned.targetId,
               let el = observation.elements.first(where: { $0.id == id }) {
                let lowerLabel = el.label.lowercased()
                if sensitiveWords.contains(where: { lowerLabel.contains($0) }) {
                    planned.requiresHumanApproval = true
                }
            }
        case .approval:
            if planned.action == .click || planned.action == .autofill || (planned.action == .type && planned.submit == true) {
                planned.requiresHumanApproval = true
            }
        }
    }

    private static func extractJSONObject(from text: String) -> String {
        guard let firstBrace = text.firstIndex(of: "{"),
              let lastBrace = text.lastIndex(of: "}") else {
            return text
        }
        return String(text[firstBrace...lastBrace])
    }
}
