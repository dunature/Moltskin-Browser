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
    case engineLocalSandbox
    case engineDesktopChromium
    case chipSummarize
    case chipOpenDocs
    case chipScrollDown
    case agentTrailTitle
    case agentReadyHint
    case proxiesEmptyDesc
    case addVaultSecret
    case vaultFooterNote
    case pastePairURIPlaceholder
    case desktopTokenPlaceholder
}

public enum LocalizationCatalog {
    public static func tr(_ key: L10nKey, lang: AppLanguage) -> String {
        if let langMap = table[lang], let text = langMap[key] {
            return text
        }
        if let fallback = extraTable[lang]?[key] {
            return fallback
        }
        return table[.en]?[key] ?? extraTable[.en]?[key] ?? key.rawValue
    }

    private static let extraTable: [AppLanguage: [L10nKey: String]] = [
        .zhCN: [
            .engineLocalSandbox: "本地 iOS 沙盒", .engineDesktopChromium: "电脑满血窗口",
            .chipSummarize: "总结当前页面", .chipOpenDocs: "打开 WebKit 文档", .chipScrollDown: "向下滚动页面",
            .agentTrailTitle: "隔离世界执行轨迹", .agentReadyHint: "WKContentWorld 隔离引擎已就绪 · 网页零感知",
            .proxiesEmptyDesc: "基于 iOS 17 Network.ProxyConfiguration 实现单窗口 HTTP / HTTPS / SOCKS5 独立代理。\n支持直接粘贴 Decodo / Oxylabs / Smartproxy 的 curl 命令或代理串。",
            .addVaultSecret: "添加账号与 2FA 密钥", .vaultFooterNote: "采用与电脑端互通的 Fernet (AES-128-CBC + HMAC-SHA256) 静态加密，主密钥受 iOS 钥匙串保护。",
            .pastePairURIPlaceholder: "粘贴 moltskin://pair?... 配对链接", .desktopTokenPlaceholder: "桌面端 Bearer 访问令牌",
        ],
        .zhTW: [
            .engineLocalSandbox: "本機 iOS 沙盒", .engineDesktopChromium: "電腦版視窗",
            .chipSummarize: "摘要目前頁面", .chipOpenDocs: "開啟 WebKit 文件", .chipScrollDown: "向下捲動頁面",
            .agentTrailTitle: "隔離世界執行軌跡", .agentReadyHint: "WKContentWorld 隔離引擎已就緒 · 網頁零感知",
            .proxiesEmptyDesc: "透過 iOS 17 Network.ProxyConfiguration 實現單視窗 HTTP / HTTPS / SOCKS5 獨立代理。\n支援直接貼上 Decodo / Oxylabs / Smartproxy 的 curl 指令。",
            .addVaultSecret: "新增帳號與 2FA 金鑰", .vaultFooterNote: "採用與桌面版相容的 Fernet (AES-128-CBC + HMAC-SHA256) 加密，主金鑰受 iOS 鑰匙圈保護。",
            .pastePairURIPlaceholder: "貼上 moltskin://pair?... 配對連結", .desktopTokenPlaceholder: "桌面端 Bearer 權杖",
        ],
        .en: [
            .engineLocalSandbox: "iOS Sandbox", .engineDesktopChromium: "Desktop Chromium",
            .chipSummarize: "Summarize active page", .chipOpenDocs: "Open WebKit Docs", .chipScrollDown: "Scroll Down",
            .agentTrailTitle: "Isolated-World Action Trail", .agentReadyHint: "WKContentWorld.defaultClient Isolated Agent Ready",
            .proxiesEmptyDesc: "Supports HTTP, HTTPS & SOCKS5 per-workspace isolation via iOS 17 Network.ProxyConfiguration.\nPaste Decodo / Oxylabs / Smartproxy curl snippets directly.",
            .addVaultSecret: "Add Account & 2FA Secret", .vaultFooterNote: "Encrypted at rest with desktop-compatible Fernet (AES-128-CBC + HMAC-SHA256) backed by iOS Keychain.",
            .pastePairURIPlaceholder: "Paste moltskin://pair?...", .desktopTokenPlaceholder: "Desktop Bearer Token",
        ],
        .ja: [
            .engineLocalSandbox: "iOS サンドボックス", .engineDesktopChromium: "PC版 Chromium",
            .chipSummarize: "現在のページを要約", .chipOpenDocs: "WebKit公式を開く", .chipScrollDown: "下にスクロール",
            .agentTrailTitle: "隔離ワールド実行ログ", .agentReadyHint: "WKContentWorld 隔離エージェント待機中",
            .proxiesEmptyDesc: "iOS 17 Network.ProxyConfiguration によりウィンドウ別 HTTP / HTTPS / SOCKS5 分離を実現。\ncurl コマンドやプロキシ文字列をそのまま貼り付け可能。",
            .addVaultSecret: "アカウントと2FA鍵を追加", .vaultFooterNote: "PC版互換の Fernet (AES-128-CBC + HMAC-SHA256) で暗号化し、iOSキーチェーンで保護します。",
            .pastePairURIPlaceholder: "moltskin://pair?... を貼り付け", .desktopTokenPlaceholder: "PC版 Bearer トークン",
        ],
        .ko: [
            .engineLocalSandbox: "iOS 샌드박스", .engineDesktopChromium: "데스크톱 Chromium",
            .chipSummarize: "현재 페이지 요약", .chipOpenDocs: "WebKit 문서 열기", .chipScrollDown: "아래로 스크롤",
            .agentTrailTitle: "격리 월드 실행 기록", .agentReadyHint: "WKContentWorld 격리 에이전트 준비 완료",
            .proxiesEmptyDesc: "iOS 17 Network.ProxyConfiguration 기반 창별 HTTP / HTTPS / SOCKS5 독립 프록시 지원.\ncurl 스니펫을 바로 붙여넣으세요.",
            .addVaultSecret: "계정 및 2FA 시크릿 추가", .vaultFooterNote: "데스크톱 호환 Fernet (AES-128-CBC + HMAC-SHA256) 암호화 및 iOS 키체인 보호.",
            .pastePairURIPlaceholder: "moltskin://pair?... 붙여넣기", .desktopTokenPlaceholder: "데스크톱 Bearer 토큰",
        ],
        .ru: [
            .engineLocalSandbox: "Песочница iOS", .engineDesktopChromium: "Окна ПК",
            .chipSummarize: "Сводка страницы", .chipOpenDocs: "Открыть WebKit Docs", .chipScrollDown: "Прокрутить вниз",
            .agentTrailTitle: "Журнал изолированного мира", .agentReadyHint: "Изолированный агент WKContentWorld готов",
            .proxiesEmptyDesc: "Поддержка HTTP, HTTPS и SOCKS5 на каждое окно через iOS 17 Network.ProxyConfiguration.\nВставляйте команды curl напрямую.",
            .addVaultSecret: "Добавить аккаунт и 2FA", .vaultFooterNote: "Шифрование Fernet (AES-128-CBC + HMAC-SHA256), совместимое с ПК, в связке ключей iOS.",
            .pastePairURIPlaceholder: "Вставьте moltskin://pair?...", .desktopTokenPlaceholder: "Bearer-токен ПК",
        ],
        .uk: [
            .engineLocalSandbox: "Пісочниця iOS", .engineDesktopChromium: "Вікна ПК",
            .chipSummarize: "Підсумувати сторінку", .chipOpenDocs: "Відкрити WebKit Docs", .chipScrollDown: "Прокрутити вниз",
            .agentTrailTitle: "Журнал ізольованого світу", .agentReadyHint: "Ізольований агент WKContentWorld готовий",
            .proxiesEmptyDesc: "Підтримка HTTP, HTTPS та SOCKS5 на кожне вікно через iOS 17 Network.ProxyConfiguration.\nВставляйте команди curl напряму.",
            .addVaultSecret: "Додати акаунт і 2FA", .vaultFooterNote: "Шифрування Fernet (AES-128-CBC + HMAC-SHA256), сумісне з ПК, у в'язці ключів iOS.",
            .pastePairURIPlaceholder: "Вставте moltskin://pair?...", .desktopTokenPlaceholder: "Bearer-токен ПК",
        ],
        .pt: [
            .engineLocalSandbox: "Sandbox iOS", .engineDesktopChromium: "Chromium no PC",
            .chipSummarize: "Resumir página atual", .chipOpenDocs: "Abrir WebKit Docs", .chipScrollDown: "Rolar para baixo",
            .agentTrailTitle: "Histórico do Mundo Isolado", .agentReadyHint: "Agente isolado WKContentWorld pronto",
            .proxiesEmptyDesc: "Suporta HTTP, HTTPS e SOCKS5 por espaço via iOS 17 Network.ProxyConfiguration.\nCole comandos curl diretamente.",
            .addVaultSecret: "Adicionar Conta e 2FA", .vaultFooterNote: "Criptografado com Fernet (AES-128-CBC + HMAC-SHA256) compatível com desktop via Keychain.",
            .pastePairURIPlaceholder: "Colar moltskin://pair?...", .desktopTokenPlaceholder: "Token Bearer do Desktop",
        ],
        .vi: [
            .engineLocalSandbox: "Sandbox iOS", .engineDesktopChromium: "Chromium Máy tính",
            .chipSummarize: "Tóm tắt trang hiện tại", .chipOpenDocs: "Mở tài liệu WebKit", .chipScrollDown: "Cuộn xuống",
            .agentTrailTitle: "Nhật ký Thế giới Cô lập", .agentReadyHint: "Tác nhân cô lập WKContentWorld đã sẵn sàng",
            .proxiesEmptyDesc: "Hỗ trợ HTTP, HTTPS & SOCKS5 riêng từng cửa sổ qua iOS 17 Network.ProxyConfiguration.\nDán trực tiếp lệnh curl.",
            .addVaultSecret: "Thêm tài khoản & khóa 2FA", .vaultFooterNote: "Mã hóa Fernet (AES-128-CBC + HMAC-SHA256) tương thích máy tính, bảo vệ bởi iOS Keychain.",
            .pastePairURIPlaceholder: "Dán moltskin://pair?...", .desktopTokenPlaceholder: "Bearer Token máy tính",
        ],
        .th: [
            .engineLocalSandbox: "แซนด์บ็อกซ์ iOS", .engineDesktopChromium: "Chromium บน PC",
            .chipSummarize: "สรุปหน้าปัจจุบัน", .chipOpenDocs: "เปิดเอกสาร WebKit", .chipScrollDown: "เลื่อนลง",
            .agentTrailTitle: "ประวัติการทำงานแบบแยกโลก", .agentReadyHint: "เอเจนต์แยกส่วน WKContentWorld พร้อมทำงาน",
            .proxiesEmptyDesc: "รองรับ HTTP, HTTPS และ SOCKS5 แยกตามเวิร์กสเปซผ่าน iOS 17 Network.ProxyConfiguration\nวางคำสั่ง curl ได้ทันที",
            .addVaultSecret: "เพิ่มบัญชีและรหัส 2FA", .vaultFooterNote: "เข้ารหัสด้วย Fernet (AES-128-CBC + HMAC-SHA256) ที่เข้ากันได้กับพีซีบน iOS Keychain",
            .pastePairURIPlaceholder: "วางลิงก์ moltskin://pair?...", .desktopTokenPlaceholder: "โทเค็น Bearer ของพีซี",
        ],
        .hi: [
            .engineLocalSandbox: "iOS सैंडबॉक्स", .engineDesktopChromium: "डेस्कटॉप Chromium",
            .chipSummarize: "वर्तमान पेज का सारांश", .chipOpenDocs: "WebKit दस्तावेज़ खोलें", .chipScrollDown: "नीचे स्क्रॉल करें",
            .agentTrailTitle: "पृथक-वर्ल्ड एक्शन लॉग", .agentReadyHint: "WKContentWorld पृथक एजेंट तैयार है",
            .proxiesEmptyDesc: "iOS 17 Network.ProxyConfiguration द्वारा प्रति-विंडो HTTP, HTTPS व SOCKS5 प्रॉक्सी समर्थन।\ncurl कमांड सीधे पेस्ट करें।",
            .addVaultSecret: "खाता और 2FA कुंजी जोड़ें", .vaultFooterNote: "डेस्कटॉप-संगत Fernet (AES-128-CBC + HMAC-SHA256) व iOS Keychain द्वारा सुरक्षित।",
            .pastePairURIPlaceholder: "moltskin://pair?... पेस्ट करें", .desktopTokenPlaceholder: "डेस्कटॉप Bearer टोकन",
        ],
        .de: [
            .engineLocalSandbox: "iOS-Sandbox", .engineDesktopChromium: "Desktop-Chromium",
            .chipSummarize: "Seite zusammenfassen", .chipOpenDocs: "WebKit-Doku öffnen", .chipScrollDown: "Nach unten scrollen",
            .agentTrailTitle: "Isoliertes Ausführungsprotokoll", .agentReadyHint: "Isolierter WKContentWorld-Agent bereit",
            .proxiesEmptyDesc: "HTTP-, HTTPS- & SOCKS5-Isolation pro Bereich über iOS 17 Network.ProxyConfiguration.\ncurl-Befehle direkt einfügen.",
            .addVaultSecret: "Konto & 2FA hinzufügen", .vaultFooterNote: "Verschlüsselt mit Desktop-kompatiblem Fernet (AES-128-CBC + HMAC-SHA256) im iOS-Schlüsselbund.",
            .pastePairURIPlaceholder: "moltskin://pair?... einfügen", .desktopTokenPlaceholder: "Desktop-Bearer-Token",
        ],
        .es: [
            .engineLocalSandbox: "Sandbox iOS", .engineDesktopChromium: "Chromium de PC",
            .chipSummarize: "Resumir página actual", .chipOpenDocs: "Abrir WebKit Docs", .chipScrollDown: "Desplazar abajo",
            .agentTrailTitle: "Historial del Mundo Aislado", .agentReadyHint: "Agente aislado WKContentWorld listo",
            .proxiesEmptyDesc: "Aislamiento HTTP, HTTPS y SOCKS5 por ventana mediante iOS 17 Network.ProxyConfiguration.\nPega comandos curl directamente.",
            .addVaultSecret: "Añadir cuenta y secreto 2FA", .vaultFooterNote: "Cifrado con Fernet (AES-128-CBC + HMAC-SHA256) compatible con PC en el llavero de iOS.",
            .pastePairURIPlaceholder: "Pegar moltskin://pair?...", .desktopTokenPlaceholder: "Token Bearer de PC",
        ],
        .fr: [
            .engineLocalSandbox: "Sandbox iOS", .engineDesktopChromium: "Chromium Bureau",
            .chipSummarize: "Résumer la page", .chipOpenDocs: "Ouvrir doc WebKit", .chipScrollDown: "Défiler vers le bas",
            .agentTrailTitle: "Journal du Monde Isolé", .agentReadyHint: "Agent isolé WKContentWorld prêt",
            .proxiesEmptyDesc: "Isolation HTTP, HTTPS et SOCKS5 par espace via iOS 17 Network.ProxyConfiguration.\nCollez vos commandes curl directement.",
            .addVaultSecret: "Ajouter compte et clé 2FA", .vaultFooterNote: "Chiffré avec Fernet (AES-128-CBC + HMAC-SHA256) compatible bureau via le trousseau iOS.",
            .pastePairURIPlaceholder: "Coller moltskin://pair?...", .desktopTokenPlaceholder: "Jeton Bearer Bureau",
        ],
        .it: [
            .engineLocalSandbox: "Sandbox iOS", .engineDesktopChromium: "Chromium Desktop",
            .chipSummarize: "Riassumi pagina", .chipOpenDocs: "Apri doc WebKit", .chipScrollDown: "Scorri in basso",
            .agentTrailTitle: "Registro Mondo Isolato", .agentReadyHint: "Agente isolato WKContentWorld pronto",
            .proxiesEmptyDesc: "Isolamento HTTP, HTTPS e SOCKS5 per spazio tramite iOS 17 Network.ProxyConfiguration.\nIncolla direttamente comandi curl.",
            .addVaultSecret: "Aggiungi account e 2FA", .vaultFooterNote: "Cifrato con Fernet (AES-128-CBC + HMAC-SHA256) compatibile con desktop nel portachiavi iOS.",
            .pastePairURIPlaceholder: "Incolla moltskin://pair?...", .desktopTokenPlaceholder: "Token Bearer Desktop",
        ],
        .pl: [
            .engineLocalSandbox: "Piaskownica iOS", .engineDesktopChromium: "Chromium na PC",
            .chipSummarize: "Podsumuj stronę", .chipOpenDocs: "Otwórz WebKit Docs", .chipScrollDown: "Przewiń w dół",
            .agentTrailTitle: "Dziennik Świata Izolowanego", .agentReadyHint: "Izolowany agent WKContentWorld gotowy",
            .proxiesEmptyDesc: "Izolacja HTTP, HTTPS i SOCKS5 na każde okno przez iOS 17 Network.ProxyConfiguration.\nWklejaj polecenia curl bezpośrednio.",
            .addVaultSecret: "Dodaj konto i klucz 2FA", .vaultFooterNote: "Szyfrowanie Fernet (AES-128-CBC + HMAC-SHA256) zgodne z wersją PC w pęku kluczy iOS.",
            .pastePairURIPlaceholder: "Wklej moltskin://pair?...", .desktopTokenPlaceholder: "Token Bearer PC",
        ],
        .tr: [
            .engineLocalSandbox: "iOS Sandbox", .engineDesktopChromium: "Masaüstü Chromium",
            .chipSummarize: "Sayfayı özetle", .chipOpenDocs: "WebKit Belgelerini Aç", .chipScrollDown: "Aşağı Kaydır",
            .agentTrailTitle: "İzole Dünya İşlem Kaydı", .agentReadyHint: "WKContentWorld İzole Ajan Hazır",
            .proxiesEmptyDesc: "iOS 17 Network.ProxyConfiguration ile pencere başına HTTP, HTTPS ve SOCKS5 izolasyonu.\ncurl komutlarını doğrudan yapıştırın.",
            .addVaultSecret: "Hesap ve 2FA Anahtarı Ekle", .vaultFooterNote: "Masaüstü uyumlu Fernet (AES-128-CBC + HMAC-SHA256) ile şifrelenir ve iOS Anahtarlık ile korunur.",
            .pastePairURIPlaceholder: "moltskin://pair?... yapıştırın", .desktopTokenPlaceholder: "Masaüstü Bearer Jetonu",
        ],
        .id: [
            .engineLocalSandbox: "Sandbox iOS", .engineDesktopChromium: "Chromium Desktop",
            .chipSummarize: "Rangkum halaman aktif", .chipOpenDocs: "Buka Dokumen WebKit", .chipScrollDown: "Gulir ke Bawah",
            .agentTrailTitle: "Jejak Aksi Dunia Terisolasi", .agentReadyHint: "Agen Terisolasi WKContentWorld Siap",
            .proxiesEmptyDesc: "Mendukung isolasi HTTP, HTTPS & SOCKS5 per ruang via iOS 17 Network.ProxyConfiguration.\nTempel perintah curl secara langsung.",
            .addVaultSecret: "Tambah Akun & Rahasia 2FA", .vaultFooterNote: "Dienkripsi dengan Fernet (AES-128-CBC + HMAC-SHA256) kompatibel desktop di Rantai Kunci iOS.",
            .pastePairURIPlaceholder: "Tempel moltskin://pair?...", .desktopTokenPlaceholder: "Token Bearer Desktop",
        ],
        .fa: [
            .engineLocalSandbox: "سندباکس آیفون", .engineDesktopChromium: "مرورگر رایانه",
            .chipSummarize: "خلاصه‌سازی صفحه فعلی", .chipOpenDocs: "باز کردن مستندات WebKit", .chipScrollDown: "اسکرول به پایین",
            .agentTrailTitle: "گزارش عملیات محیط ایزوله", .agentReadyHint: "عامل ایزوله WKContentWorld آماده است",
            .proxiesEmptyDesc: "پشتیبانی از پروکسی مستقل HTTP، HTTPS و SOCKS5 برای هر پنجره با iOS 17 Network.ProxyConfiguration.\nدستورات curl را مستقیماً جای‌گذاری کنید.",
            .addVaultSecret: "افزودن حساب و کلید 2FA", .vaultFooterNote: "رمزنگاری‌شده با Fernet سازگار با دسکتاپ و محافظت‌شده در Keychain آیفون.",
            .pastePairURIPlaceholder: "پیوند moltskin://pair?... را جای‌گذاری کنید", .desktopTokenPlaceholder: "توکن دسترسی رایانه",
        ],
        .ar: [
            .engineLocalSandbox: "معزول الآيفون", .engineDesktopChromium: "متصفح الحاسوب",
            .chipSummarize: "تلخيص الصفحة الحالية", .chipOpenDocs: "فتح وثائق WebKit", .chipScrollDown: "التمرير لأسفل",
            .agentTrailTitle: "سجل عمليات العالم المعزول", .agentReadyHint: "وكيل WKContentWorld المعزول جاهز للعمل",
            .proxiesEmptyDesc: "يدعم عزل وكلاء HTTP وHTTPS وSOCKS5 لكل نافذة عبر iOS 17 Network.ProxyConfiguration.\nالصق أوامر curl مباشرة.",
            .addVaultSecret: "إضافة حساب ومفتاح 2FA", .vaultFooterNote: "مشفّر بمعيار Fernet المتوافق مع الحاسوب ومحمي داخل سلسلة مفاتيح iOS.",
            .pastePairURIPlaceholder: "الصق رابط moltskin://pair?...", .desktopTokenPlaceholder: "رمز وصول الحاسوب Bearer",
        ],
    ]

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
