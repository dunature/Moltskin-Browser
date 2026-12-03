import Foundation

public enum AppLanguage: String, Codable, CaseIterable, Identifiable, Sendable {
    case zhCN = "zh-CN"
    case zhTW = "zh-TW"
    case en = "en"
    case ja = "ja"
    case ko = "ko"
    case ru = "ru"
    case uk = "uk"
    case pt = "pt"
    case vi = "vi"
    case th = "th"
    case hi = "hi"
    case de = "de"
    case es = "es"
    case fr = "fr"
    case it = "it"
    case pl = "pl"
    case tr = "tr"
    case id = "id"
    case fa = "fa"
    case ar = "ar"

    public var id: String { rawValue }

    public var isRTL: Bool {
        self == .ar || self == .fa
    }

    public var nativeDisplayName: String {
        switch self {
        case .zhCN: return "简体中文"
        case .zhTW: return "繁體中文"
        case .en: return "English"
        case .ja: return "日本語"
        case .ko: return "한국어"
        case .ru: return "Русский"
        case .uk: return "Українська"
        case .pt: return "Português"
        case .vi: return "Tiếng Việt"
        case .th: return "ไทย"
        case .hi: return "हिन्दी"
        case .de: return "Deutsch"
        case .es: return "Español"
        case .fr: return "Français"
        case .it: return "Italiano"
        case .pl: return "Polski"
        case .tr: return "Türkçe"
        case .id: return "Bahasa Indonesia"
        case .fa: return "فارسی"
        case .ar: return "العربية"
        }
    }
}

public enum L10nKey: String, CaseIterable, Sendable {
    case tabWorkspaces
    case tabAgent
    case tabProxies
    case tabStudio
    case workspacesSubtitle
    case newWorkspace
    case localSandboxes
    case remoteDesktopWindows
    case openBrowser
    case verifyIP
    case addProxy
    case smartPasteProxy
    case checkAllProxies
    case agentPlaceholder
    case runAgent
    case modeApproval
    case modeAuto
    case modeSolo
    case approveAction
    case rejectAction
    case vaultAnd2FA
    case desktopCompanion
    case languageSetting
    case aiModelSettings
    case pairNow
    case hibernateIdle
    case autofillNow
    case isolatedSandboxBadge
    case preflightBlockedTitle
    case vaultShort
    case directSafariNative
}

public enum LocalizationCatalog {
    public static func tr(_ key: L10nKey, lang: AppLanguage) -> String {
        if let langMap = table[lang], let text = langMap[key] {
            return text
        }
        return table[.en]?[key] ?? key.rawValue
    }

    private static let table: [AppLanguage: [L10nKey: String]] = [
        .zhCN: [
            .tabWorkspaces: "工作区", .tabAgent: "AI 控窗", .tabProxies: "代理 IP", .tabStudio: "密钥与远控",
            .workspacesSubtitle: "iOS 17 物理沙盒隔离 · 单窗口独立代理 · 真机 Safari 自洽",
            .newWorkspace: "新建工作区", .localSandboxes: "手机本地独立沙盒", .remoteDesktopWindows: "已配对电脑满血窗口",
            .openBrowser: "打开窗口", .verifyIP: "测出口", .addProxy: "导入代理", .smartPasteProxy: "智能粘贴代理 / curl 命令",
            .checkAllProxies: "并发测速", .agentPlaceholder: "输入指令，如：打开页面并总结或自动填表...", .runAgent: "执行",
            .modeApproval: "审批模式", .modeAuto: "自动拟稿", .modeSolo: "Solo 全托管",
            .approveAction: "批准执行", .rejectAction: "拦截", .vaultAnd2FA: "密码本与 2FA 验证码",
            .desktopCompanion: "电脑端扫码/地址配对", .languageSetting: "界面语言（20 国语言）", .aiModelSettings: "AI 模型与密钥配置",
            .pairNow: "连接电脑", .hibernateIdle: "一键休眠电脑闲置窗", .autofillNow: "填入账号与 2FA",
            .isolatedSandboxBadge: "独立沙盒", .preflightBlockedTitle: "出口 IP 门禁拦截", .vaultShort: "2FA 密钥", .directSafariNative: "本机直连 · 原生 Safari 自洽",
        ],
        .zhTW: [
            .tabWorkspaces: "工作區", .tabAgent: "AI 控窗", .tabProxies: "代理 IP", .tabStudio: "金鑰與遠控",
            .workspacesSubtitle: "iOS 17 實體沙盒隔離 · 單視窗獨立代理 · 原生 Safari 自洽",
            .newWorkspace: "新增工作區", .localSandboxes: "手機本機獨立沙盒", .remoteDesktopWindows: "已配對電腦視窗",
            .openBrowser: "開啟視窗", .verifyIP: "測出口", .addProxy: "匯入代理", .smartPasteProxy: "智慧貼上代理 / curl 指令",
            .checkAllProxies: "批次測速", .agentPlaceholder: "輸入指令，例如：開啟網頁並摘要或自動填表...", .runAgent: "執行",
            .modeApproval: "審批模式", .modeAuto: "自動擬稿", .modeSolo: "Solo 全託管",
            .approveAction: "核准執行", .rejectAction: "攔截", .vaultAnd2FA: "密碼庫與 2FA 驗證碼",
            .desktopCompanion: "電腦端配對連線", .languageSetting: "介面語言（20 種語言）", .aiModelSettings: "AI 模型與金鑰設定",
            .pairNow: "連線電腦", .hibernateIdle: "一鍵休眠電腦閒置視窗", .autofillNow: "填入帳號與 2FA",
            .isolatedSandboxBadge: "獨立沙盒", .preflightBlockedTitle: "出口 IP 門禁攔截", .vaultShort: "2FA 金鑰", .directSafariNative: "本機直連 · 原生 Safari 自洽",
        ],
        .en: [
            .tabWorkspaces: "Workspaces", .tabAgent: "AI Agent", .tabProxies: "Proxies", .tabStudio: "Vault & Studio",
            .workspacesSubtitle: "iOS 17 Physical DataStore · Per-Window Proxy · Native Safari Identity",
            .newWorkspace: "New Workspace", .localSandboxes: "On-Device Isolated Sandboxes", .remoteDesktopWindows: "Paired Desktop Windows",
            .openBrowser: "Open", .verifyIP: "Check IP", .addProxy: "Import Proxy", .smartPasteProxy: "Smart Paste Proxy / curl Snippet",
            .checkAllProxies: "Check All", .agentPlaceholder: "Ask AI to navigate, summarize, or autofill...", .runAgent: "Run",
            .modeApproval: "Approval", .modeAuto: "Auto Draft", .modeSolo: "Solo Mode",
            .approveAction: "Approve", .rejectAction: "Cancel", .vaultAnd2FA: "Encrypted Vault & Live 2FA",
            .desktopCompanion: "Desktop Studio Pairing", .languageSetting: "Interface Language (20)", .aiModelSettings: "AI Model & API Key",
            .pairNow: "Pair Desktop", .hibernateIdle: "Hibernate Idle Desktop Windows", .autofillNow: "Autofill + 2FA",
            .isolatedSandboxBadge: "Isolated", .preflightBlockedTitle: "Proxy Preflight Gate Blocked", .vaultShort: "2FA Vault", .directSafariNative: "Direct · Native Safari",
        ],
        .ja: [
            .tabWorkspaces: "ワークスペース", .tabAgent: "AI操作", .tabProxies: "プロキシ", .tabStudio: "鍵と遠隔管理",
            .workspacesSubtitle: "iOS 17 物理サンドボックス · 個別プロキシ · 純正Safari整合",
            .newWorkspace: "新規作成", .localSandboxes: "端末内の独立サンドボックス", .remoteDesktopWindows: "連携済みPCウィンドウ",
            .openBrowser: "開く", .verifyIP: "IP確認", .addProxy: "プロキシ追加", .smartPasteProxy: "プロキシ / curl 一括貼り付け",
            .checkAllProxies: "一括測定", .agentPlaceholder: "AIにページ移動・要約・自動入力を指示...", .runAgent: "実行",
            .modeApproval: "承認モード", .modeAuto: "自動下書き", .modeSolo: "Solo自動実行",
            .approveAction: "承認する", .rejectAction: "却下", .vaultAnd2FA: "暗号化Vault & 2FAコード",
            .desktopCompanion: "PC版Moltskin連携", .languageSetting: "表示言語（20言語）", .aiModelSettings: "AIモデル設定",
            .pairNow: "PCと接続", .hibernateIdle: "待機PCウィンドウを休止", .autofillNow: "自動入力+2FA",
            .isolatedSandboxBadge: "独立分離", .preflightBlockedTitle: "プロキシ事前検証ブロック", .vaultShort: "2FA 鍵庫", .directSafariNative: "直接接続 · 純正 Safari",
        ],
        .ko: [
            .tabWorkspaces: "워크스페이스", .tabAgent: "AI 에이전트", .tabProxies: "프록시", .tabStudio: "금고 및 원격",
            .workspacesSubtitle: "iOS 17 물리 샌드박스 · 창별 독립 프록시 · 순정 Safari 정합성",
            .newWorkspace: "새 워크스페이스", .localSandboxes: "기기 내 독립 샌드박스", .remoteDesktopWindows: "연결된 PC 창",
            .openBrowser: "열기", .verifyIP: "IP 점검", .addProxy: "프록시 추가", .smartPasteProxy: "프록시 / curl 스마트 붙여넣기",
            .checkAllProxies: "일괄 측정", .agentPlaceholder: "AI에게 이동, 요약, 자동 입력 지시...", .runAgent: "실행",
            .modeApproval: "승인 모드", .modeAuto: "자동 초안", .modeSolo: "Solo 자율",
            .approveAction: "승인", .rejectAction: "차단", .vaultAnd2FA: "암호 금고 및 2FA 인증기",
            .desktopCompanion: "데스크톱 스튜디오 연결", .languageSetting: "인터페이스 언어 (20개국어)", .aiModelSettings: "AI 모델 설정",
            .pairNow: "PC 연결", .hibernateIdle: "유휴 PC 창 절전", .autofillNow: "자동완성+2FA",
            .isolatedSandboxBadge: "독립 격리", .preflightBlockedTitle: "출구 IP 게이트 차단", .vaultShort: "2FA 금고", .directSafariNative: "직접 연결 · 순정 Safari",
        ],
        .ru: [
            .tabWorkspaces: "Профили", .tabAgent: "AI Агент", .tabProxies: "Прокси", .tabStudio: "Сейф и ПК",
            .workspacesSubtitle: "Физическая песочница iOS 17 · Отдельный прокси · Нативный Safari",
            .newWorkspace: "Новый профиль", .localSandboxes: "Локальные песочницы iPhone", .remoteDesktopWindows: "Окна на ПК",
            .openBrowser: "Открыть", .verifyIP: "Проверить IP", .addProxy: "Добавить прокси", .smartPasteProxy: "Умная вставка прокси / curl",
            .checkAllProxies: "Проверить все", .agentPlaceholder: "Поручите AI открыть сайт, заполнить форму...", .runAgent: "Пуск",
            .modeApproval: "С подтверждением", .modeAuto: "Черновик", .modeSolo: "Solo режим",
            .approveAction: "Одобрить", .rejectAction: "Отмена", .vaultAnd2FA: "Сейф паролей и 2FA TOTP",
            .desktopCompanion: "Связь с Moltskin на ПК", .languageSetting: "Язык интерфейса (20)", .aiModelSettings: "Настройки AI модели",
            .pairNow: "Подключить ПК", .hibernateIdle: "Усыпить окна ПК", .autofillNow: "Ввод + 2FA",
            .isolatedSandboxBadge: "Изолирован", .preflightBlockedTitle: "Заблокировано шлюзом IP", .vaultShort: "2FA Сейф", .directSafariNative: "Прямое · Нативный Safari",
        ],
        .uk: [
            .tabWorkspaces: "Профілі", .tabAgent: "AI Агент", .tabProxies: "Проксі", .tabStudio: "Сейф і ПК",
            .workspacesSubtitle: "Пісочниця iOS 17 · Окремий проксі на вікно · Нативний Safari",
            .newWorkspace: "Новий профіль", .localSandboxes: "Локальні пісочниці iPhone", .remoteDesktopWindows: "Підключені вікна ПК",
            .openBrowser: "Відкрити", .verifyIP: "Перевірити IP", .addProxy: "Додати проксі", .smartPasteProxy: "Розумна вставка проксі / curl",
            .checkAllProxies: "Перевірити всі", .agentPlaceholder: "Доручіть AI навігацію чи автозаповнення...", .runAgent: "Пуск",
            .modeApproval: "Підтвердження", .modeAuto: "Авточернетка", .modeSolo: "Solo режим",
            .approveAction: "Схвалити", .rejectAction: "Скасувати", .vaultAnd2FA: "Сховище паролів і 2FA",
            .desktopCompanion: "Парування з ПК", .languageSetting: "Мова інтерфейсу (20)", .aiModelSettings: "Модель AI та ключ",
            .pairNow: "Підключити ПК", .hibernateIdle: "Приспати вікна ПК", .autofillNow: "Ввід + 2FA",
            .isolatedSandboxBadge: "Ізольовано", .preflightBlockedTitle: "Шлюз IP заблокував запуск", .vaultShort: "2FA Сейф", .directSafariNative: "Пряме · Нативний Safari",
        ],
        .pt: [
            .tabWorkspaces: "Espaços", .tabAgent: "Agente IA", .tabProxies: "Proxies", .tabStudio: "Cofre & PC",
            .workspacesSubtitle: "Sandbox físico iOS 17 · Proxy por janela · Safari nativo",
            .newWorkspace: "Novo Espaço", .localSandboxes: "Sandboxes locais no iPhone", .remoteDesktopWindows: "Janelas do Desktop",
            .openBrowser: "Abrir", .verifyIP: "Testar IP", .addProxy: "Importar Proxy", .smartPasteProxy: "Colar Proxy / comando curl",
            .checkAllProxies: "Testar Todos", .agentPlaceholder: "Peça à IA para navegar, resumir ou preencher...", .runAgent: "Executar",
            .modeApproval: "Aprovação", .modeAuto: "Rascunho", .modeSolo: "Modo Solo",
            .approveAction: "Aprovar", .rejectAction: "Cancelar", .vaultAnd2FA: "Cofre Criptografado & 2FA",
            .desktopCompanion: "Pareamento com Desktop", .languageSetting: "Idioma da Interface (20)", .aiModelSettings: "Modelo IA & Chave API",
            .pairNow: "Conectar PC", .hibernateIdle: "Hibernar Janelas Ociosas", .autofillNow: "Preencher + 2FA",
            .isolatedSandboxBadge: "Isolado", .preflightBlockedTitle: "Bloqueado pelo Gate de IP", .vaultShort: "Cofre 2FA", .directSafariNative: "Direto · Safari Nativo",
        ],
        .vi: [
            .tabWorkspaces: "Không gian", .tabAgent: "AI Điều khiển", .tabProxies: "Proxy", .tabStudio: "Kho khóa & PC",
            .workspacesSubtitle: "Sandbox vật lý iOS 17 · Proxy riêng từng cửa sổ · Safari chuẩn",
            .newWorkspace: "Tạo mới", .localSandboxes: "Sandbox độc lập trên máy", .remoteDesktopWindows: "Cửa sổ máy tính đã ghép",
            .openBrowser: "Mở", .verifyIP: "Kiểm tra IP", .addProxy: "Nhập Proxy", .smartPasteProxy: "Dán nhanh Proxy / lệnh curl",
            .checkAllProxies: "Đo tất cả", .agentPlaceholder: "Yêu cầu AI mở trang, tóm tắt hoặc điền biểu mẫu...", .runAgent: "Chạy",
            .modeApproval: "Duyệt tay", .modeAuto: "Tự soạn", .modeSolo: "Chế độ Solo",
            .approveAction: "Phê duyệt", .rejectAction: "Hủy", .vaultAnd2FA: "Kho mật khẩu & mã 2FA",
            .desktopCompanion: "Ghép nối máy tính", .languageSetting: "Ngôn ngữ giao diện (20)", .aiModelSettings: "Cấu hình AI & API Key",
            .pairNow: "Kết nối PC", .hibernateIdle: "Ngủ đông cửa sổ rảnh", .autofillNow: "Điền + 2FA",
            .isolatedSandboxBadge: "Cô lập", .preflightBlockedTitle: "Cổng kiểm tra IP đã chặn", .vaultShort: "Kho 2FA", .directSafariNative: "Trực tiếp · Safari Chuẩn",
        ],
        .th: [
            .tabWorkspaces: "เวิร์กสเปซ", .tabAgent: "AI คุมเว็บ", .tabProxies: "พร็อกซี", .tabStudio: "คลังรหัส & PC",
            .workspacesSubtitle: "แซนด์บ็อกซ์แยกอิสระ iOS 17 · พร็อกซีแยกหน้าต่าง · Safari แท้",
            .newWorkspace: "สร้างใหม่", .localSandboxes: "แซนด์บ็อกซ์ในเครื่อง", .remoteDesktopWindows: "หน้าต่างคอมพิวเตอร์ที่เชื่อมต่อ",
            .openBrowser: "เปิด", .verifyIP: "เช็ก IP", .addProxy: "เพิ่มพร็อกซี", .smartPasteProxy: "วางพร็อกซี / คำสั่ง curl อัจฉริยะ",
            .checkAllProxies: "เช็กทั้งหมด", .agentPlaceholder: "สั่งให้ AI นำทาง สรุปเนื้อหา หรือกรอกฟอร์ม...", .runAgent: "รัน",
            .modeApproval: "โหมดอนุมัติ", .modeAuto: "ร่างอัตโนมัติ", .modeSolo: "โหมด Solo",
            .approveAction: "อนุมัติ", .rejectAction: "ยกเลิก", .vaultAnd2FA: "คลังรหัสผ่านและรหัส 2FA",
            .desktopCompanion: "เชื่อมต่อคอมพิวเตอร์", .languageSetting: "ภาษาอินเทอร์เฟซ (20 ภาษา)", .aiModelSettings: "ตั้งค่าโมเดล AI",
            .pairNow: "เชื่อมต่อ PC", .hibernateIdle: "พักหน้าต่างว่างบน PC", .autofillNow: "กรอก+2FA",
            .isolatedSandboxBadge: "แยกอิสระ", .preflightBlockedTitle: "บล็อกโดยเกตตรวจสอบ IP", .vaultShort: "คลัง 2FA", .directSafariNative: "เชื่อมต่อตรง · Safari แท้",
        ],
        .hi: [
            .tabWorkspaces: "वर्कस्पेस", .tabAgent: "AI एजेंट", .tabProxies: "प्रॉक्सी", .tabStudio: "वॉल्ट व रिमोट",
            .workspacesSubtitle: "iOS 17 भौतिक सैंडबॉक्स · प्रति-विंडो प्रॉक्सी · मूल Safari पहचान",
            .newWorkspace: "नया वर्कस्पेस", .localSandboxes: "फ़ोन के स्वतंत्र सैंडबॉक्स", .remoteDesktopWindows: "जुड़ी हुई डेस्कटॉप विंडो",
            .openBrowser: "खोलें", .verifyIP: "IP जाँचें", .addProxy: "प्रॉक्सी जोड़ें", .smartPasteProxy: "प्रॉक्सी / curl स्मार्ट पेस्ट",
            .checkAllProxies: "सभी जाँचें", .agentPlaceholder: "AI को पेज खोलने, सारांश या ऑटोफ़िल के लिए कहें...", .runAgent: "चलाएँ",
            .modeApproval: "अनुमोदन मोड", .modeAuto: "ऑटो ड्राफ़्ट", .modeSolo: "Solo मोड",
            .approveAction: "अनुमति दें", .rejectAction: "रोकें", .vaultAnd2FA: "सुरक्षित वॉल्ट और 2FA कोड",
            .desktopCompanion: "डेस्कटॉप पेयरिंग", .languageSetting: "इंटरफ़ेस भाषा (20)", .aiModelSettings: "AI मॉडल और API कुंजी",
            .pairNow: "PC जोड़ें", .hibernateIdle: "निष्क्रिय PC विंडो सुलाएँ", .autofillNow: "ऑटोफ़िल+2FA",
            .isolatedSandboxBadge: "पृथक", .preflightBlockedTitle: "प्रॉक्सी IP गेट द्वारा अवरुद्ध", .vaultShort: "2FA वॉल्ट", .directSafariNative: "सीधा कनेक्शन · मूल Safari",
        ],
        .de: [
            .tabWorkspaces: "Arbeitsbereiche", .tabAgent: "KI-Agent", .tabProxies: "Proxys", .tabStudio: "Tresor & PC",
            .workspacesSubtitle: "iOS 17 Datenspeicher-Isolation · Proxy pro Fenster · Nativer Safari",
            .newWorkspace: "Neuer Bereich", .localSandboxes: "Lokale iPhone-Sandboxes", .remoteDesktopWindows: "Gekoppelte Desktop-Fenster",
            .openBrowser: "Öffnen", .verifyIP: "IP prüfen", .addProxy: "Proxy importieren", .smartPasteProxy: "Proxy / curl-Befehl einfügen",
            .checkAllProxies: "Alle prüfen", .agentPlaceholder: "KI zum Navigieren, Zusammenfassen oder Ausfüllen...", .runAgent: "Start",
            .modeApproval: "Freigabe", .modeAuto: "Auto-Entwurf", .modeSolo: "Solo-Modus",
            .approveAction: "Freigeben", .rejectAction: "Abbrechen", .vaultAnd2FA: "Passwort-Tresor & Live-2FA",
            .desktopCompanion: "Desktop-Kopplung", .languageSetting: "Oberflächensprache (20)", .aiModelSettings: "KI-Modell & API-Schlüssel",
            .pairNow: "PC koppeln", .hibernateIdle: "Inaktive PC-Fenster pausieren", .autofillNow: "Ausfüllen+2FA",
            .isolatedSandboxBadge: "Isoliert", .preflightBlockedTitle: "IP-Sicherheitsgate blockiert", .vaultShort: "2FA-Tresor", .directSafariNative: "Direkt · Nativer Safari",
        ],
        .es: [
            .tabWorkspaces: "Espacios", .tabAgent: "Agente IA", .tabProxies: "Proxies", .tabStudio: "Bóveda y PC",
            .workspacesSubtitle: "Sandbox físico iOS 17 · Proxy por ventana · Identidad Safari nativa",
            .newWorkspace: "Nuevo Espacio", .localSandboxes: "Sandboxes aislados en iPhone", .remoteDesktopWindows: "Ventanas de PC vinculadas",
            .openBrowser: "Abrir", .verifyIP: "Probar IP", .addProxy: "Importar Proxy", .smartPasteProxy: "Pegado inteligente Proxy / curl",
            .checkAllProxies: "Probar todos", .agentPlaceholder: "Pide a la IA navegar, resumir o autocompletar...", .runAgent: "Ejecutar",
            .modeApproval: "Aprobación", .modeAuto: "Borrador", .modeSolo: "Modo Solo",
            .approveAction: "Aprobar", .rejectAction: "Cancelar", .vaultAnd2FA: "Bóveda Cifrada y 2FA en vivo",
            .desktopCompanion: "Vinculación con PC", .languageSetting: "Idioma de interfaz (20)", .aiModelSettings: "Modelo IA y API Key",
            .pairNow: "Vincular PC", .hibernateIdle: "Hibernar ventanas inactivas", .autofillNow: "Rellenar+2FA",
            .isolatedSandboxBadge: "Aislado", .preflightBlockedTitle: "Bloqueado por control de IP", .vaultShort: "Bóveda 2FA", .directSafariNative: "Directo · Safari Nativo",
        ],
        .fr: [
            .tabWorkspaces: "Espaces", .tabAgent: "Agent IA", .tabProxies: "Proxys", .tabStudio: "Coffre & PC",
            .workspacesSubtitle: "Sandbox physique iOS 17 · Proxy par fenêtre · Identité Safari native",
            .newWorkspace: "Nouvel Espace", .localSandboxes: "Sandboxes isolés sur iPhone", .remoteDesktopWindows: "Fenêtres PC jumelées",
            .openBrowser: "Ouvrir", .verifyIP: "Tester IP", .addProxy: "Importer Proxy", .smartPasteProxy: "Collage intelligent Proxy / curl",
            .checkAllProxies: "Tout tester", .agentPlaceholder: "Demandez à l'IA de naviguer ou remplir...", .runAgent: "Lancer",
            .modeApproval: "Approbation", .modeAuto: "Brouillon", .modeSolo: "Mode Solo",
            .approveAction: "Approuver", .rejectAction: "Annuler", .vaultAnd2FA: "Coffre chiffré & codes 2FA",
            .desktopCompanion: "Jumelage Bureau Moltskin", .languageSetting: "Langue de l'interface (20)", .aiModelSettings: "Modèle IA & Clé API",
            .pairNow: "Connecter PC", .hibernateIdle: "Mettre en veille fenêtres PC", .autofillNow: "Remplir+2FA",
            .isolatedSandboxBadge: "Isolé", .preflightBlockedTitle: "Bloqué par le sas IP proxy", .vaultShort: "Coffre 2FA", .directSafariNative: "Direct · Safari Natif",
        ],
        .it: [
            .tabWorkspaces: "Spazi", .tabAgent: "Agente IA", .tabProxies: "Proxy", .tabStudio: "Cassaforte & PC",
            .workspacesSubtitle: "Sandbox fisico iOS 17 · Proxy per finestra · Safari nativo",
            .newWorkspace: "Nuovo Spazio", .localSandboxes: "Sandbox isolati su iPhone", .remoteDesktopWindows: "Finestre PC abbinate",
            .openBrowser: "Apri", .verifyIP: "Verifica IP", .addProxy: "Importa Proxy", .smartPasteProxy: "Incolla Proxy / comando curl",
            .checkAllProxies: "Testa tutti", .agentPlaceholder: "Chiedi all'IA di navigare o compilare...", .runAgent: "Avvia",
            .modeApproval: "Approvazione", .modeAuto: "Bozza auto", .modeSolo: "Modalità Solo",
            .approveAction: "Approva", .rejectAction: "Annulla", .vaultAnd2FA: "Cassaforte cifrata & 2FA",
            .desktopCompanion: "Abbinamento Desktop", .languageSetting: "Lingua interfaccia (20)", .aiModelSettings: "Modello IA & API Key",
            .pairNow: "Collega PC", .hibernateIdle: "Iberna finestre PC inattive", .autofillNow: "Compila+2FA",
            .isolatedSandboxBadge: "Isolato", .preflightBlockedTitle: "Bloccato dal controllo IP", .vaultShort: "Cassaforte 2FA", .directSafariNative: "Diretto · Safari Nativo",
        ],
        .pl: [
            .tabWorkspaces: "Przestrzenie", .tabAgent: "Agent AI", .tabProxies: "Proxy", .tabStudio: "Sejf i PC",
            .workspacesSubtitle: "Fizyczny sandbox iOS 17 · Osobne proxy na okno · Natywny Safari",
            .newWorkspace: "Nowa przestrzeń", .localSandboxes: "Lokalne piaskownice iPhone", .remoteDesktopWindows: "Sparowane okna PC",
            .openBrowser: "Otwórz", .verifyIP: "Sprawdź IP", .addProxy: "Importuj Proxy", .smartPasteProxy: "Wklej Proxy / polecenie curl",
            .checkAllProxies: "Sprawdź wszystkie", .agentPlaceholder: "Poleć AI nawigację, podsumowanie lub wypełnienie...", .runAgent: "Uruchom",
            .modeApproval: "Zatwierdzanie", .modeAuto: "Szkic auto", .modeSolo: "Tryb Solo",
            .approveAction: "Zatwierdź", .rejectAction: "Anuluj", .vaultAnd2FA: "Szyfrowany sejf i kody 2FA",
            .desktopCompanion: "Parowanie z komputerem", .languageSetting: "Język interfejsu (20)", .aiModelSettings: "Model AI i klucz API",
            .pairNow: "Połącz PC", .hibernateIdle: "Uśpij nieaktywne okna PC", .autofillNow: "Wypełnij+2FA",
            .isolatedSandboxBadge: "Izolowany", .preflightBlockedTitle: "Zablokowano przez bramkę IP", .vaultShort: "Sejf 2FA", .directSafariNative: "Bezpośrednio · Safari",
        ],
        .tr: [
            .tabWorkspaces: "Alanlar", .tabAgent: "YZ Ajanı", .tabProxies: "Proxy'ler", .tabStudio: "Kasa ve PC",
            .workspacesSubtitle: "iOS 17 Fiziksel Sandbox · Pencere Başı Proxy · Doğal Safari Kimliği",
            .newWorkspace: "Yeni Alan", .localSandboxes: "Cihaz İçi İzole Alanlar", .remoteDesktopWindows: "Eşleşmiş Bilgisayar Pencereleri",
            .openBrowser: "Aç", .verifyIP: "IP Testi", .addProxy: "Proxy Ekle", .smartPasteProxy: "Akıllı Proxy / curl Yapıştır",
            .checkAllProxies: "Tümünü Test Et", .agentPlaceholder: "YZ'den gezinmesini veya form doldurmasını isteyin...", .runAgent: "Çalıştır",
            .modeApproval: "Onay Modu", .modeAuto: "Oto Taslak", .modeSolo: "Solo Mod",
            .approveAction: "Onayla", .rejectAction: "İptal", .vaultAnd2FA: "Şifreli Kasa ve Canlı 2FA",
            .desktopCompanion: "Masaüstü Eşleştirme", .languageSetting: "Arayüz Dili (20)", .aiModelSettings: "YZ Modeli ve API Anahtarı",
            .pairNow: "PC Bağla", .hibernateIdle: "Boştaki PC Pencerelerini Uyut", .autofillNow: "Doldur+2FA",
            .isolatedSandboxBadge: "İzole", .preflightBlockedTitle: "Proxy IP Kapısı Engelledi", .vaultShort: "2FA Kasa", .directSafariNative: "Doğrudan · Doğal Safari",
        ],
        .id: [
            .tabWorkspaces: "Ruang Kerja", .tabAgent: "Agen AI", .tabProxies: "Proksi", .tabStudio: "Brankas & PC",
            .workspacesSubtitle: "Sandbox Fisik iOS 17 · Proksi per Jendela · Identitas Safari Asli",
            .newWorkspace: "Ruang Baru", .localSandboxes: "Sandbox Terisolasi di iPhone", .remoteDesktopWindows: "Jendela Desktop Terhubung",
            .openBrowser: "Buka", .verifyIP: "Cek IP", .addProxy: "Impor Proksi", .smartPasteProxy: "Tempel Cerdas Proksi / curl",
            .checkAllProxies: "Uji Semua", .agentPlaceholder: "Minta AI membuka situs, merangkum, atau isi otomatis...", .runAgent: "Jalankan",
            .modeApproval: "Persetujuan", .modeAuto: "Draf Otomatis", .modeSolo: "Mode Solo",
            .approveAction: "Setujui", .rejectAction: "Batal", .vaultAnd2FA: "Brankas Sandi & Kode 2FA",
            .desktopCompanion: "Pasangkan ke Desktop", .languageSetting: "Bahasa Antarmuka (20)", .aiModelSettings: "Model AI & Kunci API",
            .pairNow: "Hubungkan PC", .hibernateIdle: "Tidurkan Jendela PC Menganggur", .autofillNow: "Isi+2FA",
            .isolatedSandboxBadge: "Terisolasi", .preflightBlockedTitle: "Diblokir Gerbang IP Proksi", .vaultShort: "Brankas 2FA", .directSafariNative: "Langsung · Safari Asli",
        ],
        .fa: [
            .tabWorkspaces: "فضاهای کاری", .tabAgent: "دستیار هوشمند", .tabProxies: "پروکسی‌ها", .tabStudio: "گاوصندوق و رایانه",
            .workspacesSubtitle: "سندباکس فیزیکی iOS 17 · پروکسی مستقل هر پنجره · هویت بومی Safari",
            .newWorkspace: "فضای کاری جدید", .localSandboxes: "سندباکس‌های مجزا روی آیفون", .remoteDesktopWindows: "پنجره‌های متصل رایانه",
            .openBrowser: "باز کردن", .verifyIP: "بررسی IP", .addProxy: "افزودن پروکسی", .smartPasteProxy: "جای‌گذاری هوشمند پروکسی / curl",
            .checkAllProxies: "بررسی همه", .agentPlaceholder: "از هوش مصنوعی بخواهید صفحه را باز یا فرم را پر کند...", .runAgent: "اجرا",
            .modeApproval: "حالت تأیید", .modeAuto: "پیش‌نویس خودکار", .modeSolo: "حالت Solo",
            .approveAction: "تأیید اجرا", .rejectAction: "لغو", .vaultAnd2FA: "گاوصندوق رمز و کدهای 2FA",
            .desktopCompanion: "اتصال به نسخه دسکتاپ", .languageSetting: "زبان رابط کاربری (۲۰ زبان)", .aiModelSettings: "تنظیمات مدل هوش مصنوعی",
            .pairNow: "اتصال به رایانه", .hibernateIdle: "خواب زمستانی پنجره‌های بیکار", .autofillNow: "تکمیل خودکار + 2FA",
            .isolatedSandboxBadge: "ایزوله", .preflightBlockedTitle: "مسدود شده توسط درگاه بررسی IP", .vaultShort: "گاوصندوق 2FA", .directSafariNative: "اتصال مستقیم · Safari بومی",
        ],
        .ar: [
            .tabWorkspaces: "مساحات العمل", .tabAgent: "وكيل الذكاء", .tabProxies: "الوكلاء", .tabStudio: "الخزنة والحاسوب",
            .workspacesSubtitle: "عزل فعلي iOS 17 · وكيل مستقل لكل نافذة · هوية Safari أصلية",
            .newWorkspace: "مساحة جديدة", .localSandboxes: "بيئات معزولة على الآيفون", .remoteDesktopWindows: "نوافذ الحاسوب المقترنة",
            .openBrowser: "فتح", .verifyIP: "فحص IP", .addProxy: "استيراد وكيل", .smartPasteProxy: "لصق ذكي للوكيل / أمر curl",
            .checkAllProxies: "فحص الكل", .agentPlaceholder: "اطلب من الذكاء الاصطناعي التصفح أو الملء التلقائي...", .runAgent: "تشغيل",
            .modeApproval: "وضع الموافقة", .modeAuto: "مسودة تلقائية", .modeSolo: "وضع Solo",
            .approveAction: "موافقة", .rejectAction: "إلغاء", .vaultAnd2FA: "خزنة مشفرة ورموز 2FA",
            .desktopCompanion: "الاقتران بسطح المكتب", .languageSetting: "لغة الواجهة (20 لغة)", .aiModelSettings: "إعدادات نموذج الذكاء",
            .pairNow: "ربط الحاسوب", .hibernateIdle: "إسبات النوافذ الخاملة", .autofillNow: "ملء + 2FA",
            .isolatedSandboxBadge: "معزول", .preflightBlockedTitle: "تم الحظر بواسطة بوابة فحص IP", .vaultShort: "خزنة 2FA", .directSafariNative: "اتصال مباشر · Safari أصلي",
        ],
    ]
}
