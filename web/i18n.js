/* Moltskin Control Panel 20-Language Engine (with RTL/LTR Layout Switching)
 * Supported: zh-CN, zh-TW, en, ja, ko, ru, uk, pt, vi, th, hi, de, es, fr, it, pl, tr, id, fa, ar
 * Strictly UI-only (stored in panel localStorage); never touches browser
 * profile fingerprint settings, --moltskin-locale, or proxy regions.
 */
(function () {
  "use strict";

  const STORAGE_KEY = "moltskin_ui_lang";
  const SUPPORTED = [
    { code: "zh-CN", label: "简体中文", short: "简中" },
    { code: "zh-TW", label: "繁體中文", short: "繁中" },
    { code: "en", label: "English", short: "EN" },
    { code: "ja", label: "日本語", short: "日本語" },
    { code: "ko", label: "한국어", short: "한국어" },
    { code: "ru", label: "Русский", short: "RU" },
    { code: "pt", label: "Português", short: "PT" },
    { code: "vi", label: "Tiếng Việt", short: "VI" },
    { code: "de", label: "Deutsch", short: "DE" },
    { code: "es", label: "Español", short: "ES" },
    { code: "fr", label: "Français", short: "FR" },
    { code: "tr", label: "Türkçe", short: "TR" },
    { code: "id", label: "Bahasa Indonesia", short: "ID" },
    { code: "th", label: "ไทย", short: "TH" },
    { code: "uk", label: "Українська", short: "UK" },
    { code: "hi", label: "हिन्दी", short: "HI" },
    { code: "pl", label: "Polski", short: "PL" },
    { code: "it", label: "Italiano", short: "IT" },
    { code: "fa", label: "فارسی", short: "FA", dir: "rtl" },
    { code: "ar", label: "العربية", short: "AR", dir: "rtl" },
  ];
  const RTL_LANGS = new Set(["fa", "ar"]);
  const SUPPORTED_CODES = new Set(SUPPORTED.map((x) => x.code));

  // Lazy per-language dictionary cache (loaded on demand from /i18n/<lang>.json)
  const LOADED_DICTS = new Map();
  const PENDING_DICTS = new Map();

  function _compileTplPairs(tplPairs) {
    const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return (tplPairs || []).map((pair) => {
      const zhTpl = pair[0];
      const targetTpl = pair[1];
      const parts = zhTpl.split("${X}");
      let pattern = "^";
      for (let i = 0; i < parts.length; i++) {
        pattern += escRe(parts[i]);
        if (i < parts.length - 1) {
          const isTrailing = i === parts.length - 2 && parts[parts.length - 1] === "";
          pattern += isTrailing ? "([\\s\\S]+)" : "([\\s\\S]+?)";
        }
      }
      pattern += "$";
      return { re: new RegExp(pattern), targetTpl };
    });
  }

  function registerLangDict(lang, payload) {
    if (!lang || !payload || typeof payload !== "object") return null;
    const staticMap = new Map(Object.entries(payload.static || {}));
    const compiledTpls = _compileTplPairs(payload.tpl || []);
    const dict = { staticMap, compiledTpls };
    LOADED_DICTS.set(lang, dict);
    return dict;
  }

  function loadLangDict(lang) {
    if (!lang || lang === "zh-CN" || !SUPPORTED_CODES.has(lang)) {
      return Promise.resolve(null);
    }
    if (LOADED_DICTS.has(lang)) {
      return Promise.resolve(LOADED_DICTS.get(lang));
    }
    if (PENDING_DICTS.has(lang)) {
      return PENDING_DICTS.get(lang);
    }
    const req = (async () => {
      try {
        const res = await fetch(`/i18n/${encodeURIComponent(lang)}.json`, { cache: "no-store" });
        if (!res || !res.ok) return null;
        const data = await res.json();
        return registerLangDict(lang, data);
      } catch (_) {
        return null;
      } finally {
        PENDING_DICTS.delete(lang);
      }
    })();
    PENDING_DICTS.set(lang, req);
    return req;
  }

  // Dynamic regex patterns with full 12-language native formatters
  const PATTERNS = [
    {
      re: /^共\s*([\d,]+)\s*条$/,
      en: (_, n) => `${n} items`,
      ja: (_, n) => `全 ${n} 件`,
      ko: (_, n) => `총 ${n}개`,
      "zh-TW": (_, n) => `共 ${n} 條`,
      es: (_, n) => `${n} elementos`,
      fr: (_, n) => `${n} éléments`,
      ru: (_, n) => `Всего: ${n}`,
      pt: (_, n) => `${n} itens`,
      vi: (_, n) => `${n} mục`,
      de: (_, n) => `${n} Einträge`,
      tr: (_, n) => `Toplam ${n}`,
      id: (_, n) => `${n} item`,
      fa: (_, n) => `${n} مورد`,
      ar: (_, n) => `${n} عنصر`,
      th: (_, n) => `${n} รายการ`,
      uk: (_, n) => `Всього: ${n}`,
      hi: (_, n) => `कुल ${n}`,
      pl: (_, n) => `${n} поз.`,
      it: (_, n) => `${n} elementi`,
    },
    {
      re: /^已选\s*([\d,]+)\s*个$/,
      en: (_, n) => `${n} selected`,
      ja: (_, n) => `${n} 件選択`,
      ko: (_, n) => `${n}개 선택됨`,
      "zh-TW": (_, n) => `已選 ${n} 個`,
      es: (_, n) => `${n} seleccionados`,
      fr: (_, n) => `${n} sélectionnés`,
      ru: (_, n) => `Выбрано: ${n}`,
      pt: (_, n) => `${n} selecionados`,
      vi: (_, n) => `Đã chọn ${n}`,
      de: (_, n) => `${n} ausgewählt`,
      tr: (_, n) => `${n} seçildi`,
      id: (_, n) => `${n} dipilih`,
      fa: (_, n) => `${n} انتخاب‌شده`,
      ar: (_, n) => `تم تحديد ${n}`,
      th: (_, n) => `เลือกแล้ว ${n}`,
      uk: (_, n) => `Обрано: ${n}`,
      hi: (_, n) => `${n} चयनित`,
      pl: (_, n) => `Wybrano ${n}`,
      it: (_, n) => `${n} selezionati`,
    },
    {
      re: /^共\s*([\d,]+)\s*个窗口$/,
      en: (_, n) => `${n} windows`,
      ja: (_, n) => `全 ${n} ウィンドウ`,
      ko: (_, n) => `총 ${n}개 창`,
      "zh-TW": (_, n) => `共 ${n} 個視窗`,
      es: (_, n) => `${n} ventanas`,
      fr: (_, n) => `${n} fenêtres`,
      ru: (_, n) => `Окон: ${n}`,
      pt: (_, n) => `${n} janelas`,
      vi: (_, n) => `${n} cửa sổ`,
      de: (_, n) => `${n} Fenster`,
      tr: (_, n) => `${n} pencere`,
      id: (_, n) => `${n} jendela`,
      fa: (_, n) => `${n} پنجره`,
      ar: (_, n) => `${n} نافذة`,
      th: (_, n) => `${n} หน้าต่าง`,
      uk: (_, n) => `Вікон: ${n}`,
      hi: (_, n) => `${n} विंडो`,
      pl: (_, n) => `${n} okien`,
      it: (_, n) => `${n} finestre`,
    },
    {
      re: /^共\s*([\d,]+)\s*条记录$/,
      en: (_, n) => `${n} records`,
      ja: (_, n) => `全 ${n} 件の記録`,
      ko: (_, n) => `총 ${n}개 기록`,
      "zh-TW": (_, n) => `共 ${n} 筆記錄`,
      es: (_, n) => `${n} registros`,
      fr: (_, n) => `${n} entrées`,
      ru: (_, n) => `Записей: ${n}`,
      pt: (_, n) => `${n} registros`,
      vi: (_, n) => `${n} bản ghi`,
      de: (_, n) => `${n} Einträge`,
      tr: (_, n) => `${n} kayıt`,
      id: (_, n) => `${n} catatan`,
      fa: (_, n) => `${n} رکورد`,
      ar: (_, n) => `${n} سجل`,
    },
    {
      re: /^驻留\s*([\d/]+)\s*·\s*休眠\s*(\d+)$/,
      en: (_, a, s) => `Active ${a} · Idle ${s}`,
      ja: (_, a, s) => `常駐 ${a} · 休止 ${s}`,
      ko: (_, a, s) => `상주 ${a} · 절전 ${s}`,
      "zh-TW": (_, a, s) => `駐留 ${a} · 休眠 ${s}`,
      es: (_, a, s) => `Activas ${a} · Inactivas ${s}`,
      fr: (_, a, s) => `Actives ${a} · Veille ${s}`,
      ru: (_, a, s) => `Актив. ${a} · Сон ${s}`,
      pt: (_, a, s) => `Ativas ${a} · Inativas ${s}`,
      vi: (_, a, s) => `Chạy ${a} · Ngủ ${s}`,
      de: (_, a, s) => `Aktiv ${a} · Ruhe ${s}`,
      tr: (_, a, s) => `Aktif ${a} · Uyku ${s}`,
      id: (_, a, s) => `Aktif ${a} · Tidur ${s}`,
      fa: (_, a, s) => `فعال ${a} · خواب ${s}`,
      ar: (_, a, s) => `نشط ${a} · سكون ${s}`,
      th: (_, a, s) => `ทำงาน ${a} · พัก ${s}`,
      uk: (_, a, s) => `Актив. ${a} · Сон ${s}`,
      hi: (_, a, s) => `सक्रिय ${a} · स्लीप ${s}`,
      pl: (_, a, s) => `Aktywne ${a} · Uśpione ${s}`,
      it: (_, a, s) => `Attive ${a} · Sospese ${s}`,
    },
    {
      re: /^(\d+)\s*窗口$/,
      en: (_, n) => `${n} win`,
      ja: (_, n) => `${n} 窓`,
      ko: (_, n) => `${n}개 창`,
      "zh-TW": (_, n) => `${n} 視窗`,
      es: (_, n) => `${n} vent.`,
      fr: (_, n) => `${n} fen.`,
      ru: (_, n) => `${n} ок.`,
      pt: (_, n) => `${n} jan.`,
      vi: (_, n) => `${n} cửa sổ`,
      de: (_, n) => `${n} Fen.`,
      tr: (_, n) => `${n} pen.`,
      id: (_, n) => `${n} jnd.`,
    },
    {
      re: /^余量\s*([\d,]+)$/,
      en: (_, n) => `${n} remaining`,
      ja: (_, n) => `残り ${n}`,
      ko: (_, n) => `잔여 ${n}`,
      "zh-TW": (_, n) => `餘量 ${n}`,
      es: (_, n) => `${n} libres`,
      fr: (_, n) => `${n} restants`,
      ru: (_, n) => `Осталось ${n}`,
      pt: (_, n) => `${n} livres`,
      vi: (_, n) => `Còn ${n}`,
      de: (_, n) => `${n} frei`,
      tr: (_, n) => `${n} kalan`,
      id: (_, n) => `Sisa ${n}`,
      fa: (_, n) => `${n} باقی‌مانده`,
      ar: (_, n) => `متبقي ${n}`,
      th: (_, n) => `เหลือ ${n}`,
      uk: (_, n) => `Залишок ${n}`,
      hi: (_, n) => `${n} शेष`,
      pl: (_, n) => `Pozostało ${n}`,
      it: (_, n) => `${n} disponibili`,
    },
    {
      re: /^(\d+)%\s*负载$/,
      en: (_, n) => `${n}% load`,
      ja: (_, n) => `負荷 ${n}%`,
      ko: (_, n) => `부하 ${n}%`,
      "zh-TW": (_, n) => `${n}% 負載`,
      es: (_, n) => `${n}% carga`,
      fr: (_, n) => `${n}% charge`,
      ru: (_, n) => `${n}% нагрузка`,
      pt: (_, n) => `${n}% carga`,
      vi: (_, n) => `${n}% tải`,
      de: (_, n) => `${n}% Last`,
      tr: (_, n) => `%${n} yük`,
      id: (_, n) => `Beban ${n}%`,
      fa: (_, n) => `${n}% بار`,
      ar: (_, n) => `الحمل ${n}%`,
      th: (_, n) => `โหลด ${n}%`,
      uk: (_, n) => `${n}% навантаж.`,
      hi: (_, n) => `${n}% लोड`,
      pl: (_, n) => `${n}% obciążenia`,
      it: (_, n) => `${n}% carico`,
    },
    {
      re: /^(\d+)\s*国出口\s*·\s*(.+)$/,
      en: (_, n, ms) => `${n} regions · ${ms}`,
      ja: (_, n, ms) => `${n} 地域 · ${ms}`,
      ko: (_, n, ms) => `${n}개 국가 · ${ms}`,
      "zh-TW": (_, n, ms) => `${n} 國出口 · ${ms}`,
      es: (_, n, ms) => `${n} regiones · ${ms}`,
      fr: (_, n, ms) => `${n} régions · ${ms}`,
      ru: (_, n, ms) => `${n} стран · ${ms}`,
      pt: (_, n, ms) => `${n} regiões · ${ms}`,
      vi: (_, n, ms) => `${n} quốc gia · ${ms}`,
      de: (_, n, ms) => `${n} Regionen · ${ms}`,
      tr: (_, n, ms) => `${n} bölge · ${ms}`,
      id: (_, n, ms) => `${n} negara · ${ms}`,
    },
    {
      re: /^\/\s*([\d,]+)\s*可用$/,
      en: (_, n) => `/ ${n} available`,
      ja: (_, n) => `/ ${n} 利用可`,
      ko: (_, n) => `/ ${n} 사용 가능`,
      "zh-TW": (_, n) => `/ ${n} 可用`,
      es: (_, n) => `/ ${n} disp.`,
      fr: (_, n) => `/ ${n} disp.`,
      ru: (_, n) => `/ ${n} дост.`,
      pt: (_, n) => `/ ${n} disp.`,
      vi: (_, n) => `/ ${n} sẵn có`,
      de: (_, n) => `/ ${n} verf.`,
      tr: (_, n) => `/ ${n} uygun`,
      id: (_, n) => `/ ${n} tersedia`,
      fa: (_, n) => `/ ${n} آماده`,
      ar: (_, n) => `/ ${n} متاح`,
      th: (_, n) => `/ ${n} พร้อมใช้`,
      uk: (_, n) => `/ ${n} дост.`,
      hi: (_, n) => `/ ${n} उपलब्ध`,
      pl: (_, n) => `/ ${n} dost.`,
      it: (_, n) => `/ ${n} disp.`,
    },
    {
      re: /^\/\s*([\d,]+)\s*已启用$/,
      en: (_, n) => `/ ${n} enabled`,
      ja: (_, n) => `/ ${n} 有効`,
      ko: (_, n) => `/ ${n} 활성화됨`,
      "zh-TW": (_, n) => `/ ${n} 已啟用`,
      es: (_, n) => `/ ${n} activas`,
      fr: (_, n) => `/ ${n} activées`,
      ru: (_, n) => `/ ${n} вкл.`,
      pt: (_, n) => `/ ${n} ativas`,
      vi: (_, n) => `/ ${n} đã bật`,
      de: (_, n) => `/ ${n} aktiv`,
      tr: (_, n) => `/ ${n} etkin`,
      id: (_, n) => `/ ${n} aktif`,
      fa: (_, n) => `/ ${n} فعال`,
      ar: (_, n) => `/ ${n} مفعّل`,
      th: (_, n) => `/ ${n} เปิดใช้`,
      uk: (_, n) => `/ ${n} увімк.`,
      hi: (_, n) => `/ ${n} सक्रिय`,
      pl: (_, n) => `/ ${n} włącz.`,
      it: (_, n) => `/ ${n} attive`,
    },
    {
      re: /^(.+)\s*·\s*登录账号 \/ 邮箱 \/ 手机$/,
      en: (_, p) => `${p} · Username / Email / Phone`,
      ja: (_, p) => `${p} · ログインID / メール / 電話`,
      ko: (_, p) => `${p} · 아이디 / 이메일 / 전화번호`,
      "zh-TW": (_, p) => `${p} · 登入帳號 / 信箱 / 手機`,
      es: (_, p) => `${p} · Usuario / Correo / Teléfono`,
      fr: (_, p) => `${p} · Identifiant / E-mail / Téléphone`,
      ru: (_, p) => `${p} · Логин / Email / Телефон`,
      pt: (_, p) => `${p} · Usuário / E-mail / Telefone`,
      vi: (_, p) => `${p} · Tài khoản / Email / SĐT`,
      de: (_, p) => `${p} · Benutzer / E-Mail / Telefon`,
      tr: (_, p) => `${p} · Kullanıcı / E-posta / Telefon`,
      id: (_, p) => `${p} · Akun / Email / Telepon`,
    },
    {
      re: /^(.+)\s*·\s*登录密码（Fernet 本地加密保存）$/,
      en: (_, p) => `${p} · Password (Local Fernet Encrypted)`,
      ja: (_, p) => `${p} · パスワード（ローカル Fernet 暗号化）`,
      ko: (_, p) => `${p} · 비밀번호 (로컬 Fernet 암호화 저장)`,
      "zh-TW": (_, p) => `${p} · 登入密碼（Fernet 本機加密儲存）`,
      es: (_, p) => `${p} · Contraseña (cifrado Fernet local)`,
      fr: (_, p) => `${p} · Mot de passe (chiffrement Fernet local)`,
      ru: (_, p) => `${p} · Пароль (локальное шифрование Fernet)`,
      pt: (_, p) => `${p} · Senha (criptografia Fernet local)`,
      vi: (_, p) => `${p} · Mật khẩu (mã hóa Fernet cục bộ)`,
      de: (_, p) => `${p} · Passwort (lokal Fernet-verschlüsselt)`,
      tr: (_, p) => `${p} · Parola (yerel Fernet şifreli)`,
      id: (_, p) => `${p} · Sandi (terenkripsi Fernet lokal)`,
    },
    {
      re: /^(.+)\s*·\s*2FA 密钥（Base32 或 otpauth:\/\/ 链接）$/,
      en: (_, p) => `${p} · 2FA Secret (Base32 or otpauth://)`,
      ja: (_, p) => `${p} · 2FA シークレット（Base32 または otpauth://）`,
      ko: (_, p) => `${p} · 2FA 시크릿 키 (Base32 또는 otpauth://)`,
      "zh-TW": (_, p) => `${p} · 2FA 金鑰（Base32 或 otpauth:// 連結）`,
      es: (_, p) => `${p} · Clave 2FA (Base32 u otpauth://)`,
      fr: (_, p) => `${p} · Clé 2FA (Base32 ou otpauth://)`,
      ru: (_, p) => `${p} · Секрет 2FA (Base32 или otpauth://)`,
      pt: (_, p) => `${p} · Chave 2FA (Base32 ou otpauth://)`,
      vi: (_, p) => `${p} · Khóa 2FA (Base32 hoặc otpauth://)`,
      de: (_, p) => `${p} · 2FA-Schlüssel (Base32 oder otpauth://)`,
      tr: (_, p) => `${p} · 2FA Anahtarı (Base32 veya otpauth://)`,
      id: (_, p) => `${p} · Kunci 2FA (Base32 atau otpauth://)`,
    },
    {
      re: /^(.*?)[\u4e00-\u9fff]+\(([A-Z]{2})\)(.*)$/,
      en: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "en"),
      ja: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "ja"),
      ko: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "ko"),
      "zh-TW": (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "zh-TW"),
      es: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "es"),
      fr: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "fr"),
      ru: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "ru"),
      pt: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "pt"),
      vi: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "vi"),
      de: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "de"),
      tr: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "tr"),
      id: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "id"),
      fa: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "fa"),
      ar: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "ar"),
      th: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "th"),
      uk: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "uk"),
      hi: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "hi"),
      pl: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "pl"),
      it: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "it"),
    },
    {
      re: /^(.+?)\s*系统网络$/,
      en: (_, pre) => `${pre} System Net`,
      ja: (_, pre) => `${pre} システム回線`,
      ko: (_, pre) => `${pre} 시스템 네트워크`,
      "zh-TW": (_, pre) => `${pre} 系統網路`,
      es: (_, pre) => `${pre} Red del sistema`,
      fr: (_, pre) => `${pre} Réseau système`,
      ru: (_, pre) => `${pre} Системная сеть`,
      pt: (_, pre) => `${pre} Rede do sistema`,
      vi: (_, pre) => `${pre} Mạng hệ thống`,
      de: (_, pre) => `${pre} Systemnetz`,
      tr: (_, pre) => `${pre} Sistem Ağı`,
      id: (_, pre) => `${pre} Jaringan Sistem`,
      fa: (_, pre) => `${pre} شبکه سیستم`,
      ar: (_, pre) => `${pre} شبكة النظام`,
      th: (_, pre) => `${pre} เครือข่ายระบบ`,
      uk: (_, pre) => `${pre} Системна мережа`,
      hi: (_, pre) => `${pre} सिस्टम नेटवर्क`,
      pl: (_, pre) => `${pre} Sieć systemowa`,
      it: (_, pre) => `${pre} Rete di sistema`,
    },
    {
      re: /^已休眠\s*·\s*(\d+)页$/,
      en: (_, n) => `Sleeping · ${n} tabs`,
      ja: (_, n) => `休止中 · ${n}タブ`,
      ko: (_, n) => `절전 중 · ${n}탭`,
      "zh-TW": (_, n) => `已休眠 · ${n}分頁`,
      es: (_, n) => `En reposo · ${n} pest.`,
      fr: (_, n) => `En veille · ${n} onglets`,
      ru: (_, n) => `Сон · ${n} вкл.`,
      pt: (_, n) => `Em repouso · ${n} abas`,
      vi: (_, n) => `Ngủ đông · ${n} thẻ`,
      de: (_, n) => `Ruhe · ${n} Tabs`,
      tr: (_, n) => `Uyku · ${n} sekme`,
      id: (_, n) => `Tidur · ${n} tab`,
      fa: (_, n) => `خواب · ${n} تب`,
      ar: (_, n) => `سكون · ${n} تبويب`,
    },
    {
      re: /^(.+?)\s*·\s*防封稳定窗$/,
      en: (_, p) => `${p} · Stable Window`,
      ja: (_, p) => `${p} · 安定ウィンドウ`,
      ko: (_, p) => `${p} · 안정 창`,
      "zh-TW": (_, p) => `${p} · 防封穩定視窗`,
      es: (_, p) => `${p} · Ventana estable`,
      fr: (_, p) => `${p} · Fenêtre stable`,
      ru: (_, p) => `${p} · Стабильное окно`,
      pt: (_, p) => `${p} · Janela estável`,
      vi: (_, p) => `${p} · Cửa sổ ổn định`,
      de: (_, p) => `${p} · Stabiles Fenster`,
      tr: (_, p) => `${p} · Kararlı Pencere`,
      id: (_, p) => `${p} · Jendela Stabil`,
    },
    {
      re: /^(.+?)\s*·\s*([A-Z]{2})\s*店$/,
      en: (_, p, reg) => `${p} · ${reg} Store`,
      ja: (_, p, reg) => `${p} · ${reg} ストア`,
      ko: (_, p, reg) => `${p} · ${reg} 스토어`,
      "zh-TW": (_, p, reg) => `${p} · ${reg} 店`,
      es: (_, p, reg) => `${p} · Tienda ${reg}`,
      fr: (_, p, reg) => `${p} · Boutique ${reg}`,
      ru: (_, p, reg) => `${p} · Магазин ${reg}`,
      pt: (_, p, reg) => `${p} · Loja ${reg}`,
      vi: (_, p, reg) => `${p} · Cửa hàng ${reg}`,
      de: (_, p, reg) => `${p} · Shop ${reg}`,
      tr: (_, p, reg) => `${p} · ${reg} Mağaza`,
      id: (_, p, reg) => `${p} · Toko ${reg}`,
    },
    {
      re: /^(.+?)\s*密码待输入$/,
      en: (_, pre) => `${pre} pending`,
      ja: (_, pre) => `${pre} パスワード未入力`,
      ko: (_, pre) => `${pre} 비밀번호 미입력`,
      "zh-TW": (_, pre) => `${pre} 密碼待輸入`,
      es: (_, pre) => `${pre} pendiente`,
      fr: (_, pre) => `${pre} en attente`,
      ru: (_, pre) => `${pre} без пароля`,
      pt: (_, pre) => `${pre} pendente`,
      vi: (_, pre) => `${pre} chờ mật khẩu`,
      de: (_, pre) => `${pre} ausstehend`,
      tr: (_, pre) => `${pre} parola bekliyor`,
      id: (_, pre) => `${pre} belum diisi`,
    },
    {
      re: /^(\d+)\s*秒前$/,
      en: (_, n) => `${n}s ago`,
      ja: (_, n) => `${n}秒前`,
      ko: (_, n) => `${n}초 전`,
      "zh-TW": (_, n) => `${n} 秒前`,
      es: (_, n) => `hace ${n} s`,
      fr: (_, n) => `il y a ${n} s`,
      ru: (_, n) => `${n} с назад`,
      pt: (_, n) => `há ${n} s`,
      vi: (_, n) => `${n} giây trước`,
      de: (_, n) => `vor ${n} Sek.`,
      tr: (_, n) => `${n} sn önce`,
      id: (_, n) => `${n} dtk lalu`,
      fa: (_, n) => `${n} ثانیه پیش`,
      ar: (_, n) => `منذ ${n} ث`,
      th: (_, n) => `${n} วิที่แล้ว`,
      uk: (_, n) => `${n} с тому`,
      hi: (_, n) => `${n} से. पहले`,
      pl: (_, n) => `${n} s temu`,
      it: (_, n) => `${n} s fa`,
    },
    {
      re: /^(\d+)\s*分钟前$/,
      en: (_, n) => `${n}m ago`,
      ja: (_, n) => `${n}分前`,
      ko: (_, n) => `${n}분 전`,
      "zh-TW": (_, n) => `${n} 分鐘前`,
      es: (_, n) => `hace ${n} min`,
      fr: (_, n) => `il y a ${n} min`,
      ru: (_, n) => `${n} мин назад`,
      pt: (_, n) => `há ${n} min`,
      vi: (_, n) => `${n} phút trước`,
      de: (_, n) => `vor ${n} Min.`,
      tr: (_, n) => `${n} dk önce`,
      id: (_, n) => `${n} mnt lalu`,
      fa: (_, n) => `${n} دقیقه پیش`,
      ar: (_, n) => `منذ ${n} د`,
      th: (_, n) => `${n} นาทีที่แล้ว`,
      uk: (_, n) => `${n} хв тому`,
      hi: (_, n) => `${n} मि. पहले`,
      pl: (_, n) => `${n} min temu`,
      it: (_, n) => `${n} min fa`,
    },
    {
      re: /^(\d+)\s*小时前$/,
      en: (_, n) => `${n}h ago`,
      ja: (_, n) => `${n}時間前`,
      ko: (_, n) => `${n}시간 전`,
      "zh-TW": (_, n) => `${n} 小時前`,
      es: (_, n) => `hace ${n} h`,
      fr: (_, n) => `il y a ${n} h`,
      ru: (_, n) => `${n} ч назад`,
      pt: (_, n) => `há ${n} h`,
      vi: (_, n) => `${n} giờ trước`,
      de: (_, n) => `vor ${n} Std.`,
      tr: (_, n) => `${n} sa önce`,
      id: (_, n) => `${n} jam lalu`,
      fa: (_, n) => `${n} ساعت پیش`,
      ar: (_, n) => `منذ ${n} س`,
      th: (_, n) => `${n} ชม.ที่แล้ว`,
      uk: (_, n) => `${n} год тому`,
      hi: (_, n) => `${n} घं. पहले`,
      pl: (_, n) => `${n} godz. temu`,
      it: (_, n) => `${n} h fa`,
    },
    {
      re: /^(\d+)\s*天前$/,
      en: (_, n) => `${n}d ago`,
      ja: (_, n) => `${n}日前`,
      ko: (_, n) => `${n}일 전`,
      "zh-TW": (_, n) => `${n} 天前`,
      es: (_, n) => `hace ${n} d`,
      fr: (_, n) => `il y a ${n} j`,
      ru: (_, n) => `${n} дн. назад`,
      pt: (_, n) => `há ${n} d`,
      vi: (_, n) => `${n} ngày trước`,
      de: (_, n) => `vor ${n} Tg.`,
      tr: (_, n) => `${n} gün önce`,
      id: (_, n) => `${n} hari lalu`,
      fa: (_, n) => `${n} روز پیش`,
      ar: (_, n) => `منذ ${n} ي`,
      th: (_, n) => `${n} วันที่แล้ว`,
      uk: (_, n) => `${n} дн. тому`,
      hi: (_, n) => `${n} दिन पहले`,
      pl: (_, n) => `${n} dni temu`,
      it: (_, n) => `${n} g fa`,
    },
    {
      re: /^昨天\s+(.+)$/,
      en: (_, t) => `Yesterday ${t}`,
      ja: (_, t) => `昨日 ${t}`,
      ko: (_, t) => `어제 ${t}`,
      "zh-TW": (_, t) => `昨天 ${t}`,
      es: (_, t) => `Ayer ${t}`,
      fr: (_, t) => `Hier ${t}`,
      ru: (_, t) => `Вчера ${t}`,
      pt: (_, t) => `Ontem ${t}`,
      vi: (_, t) => `Hôm qua ${t}`,
      de: (_, t) => `Gestern ${t}`,
      tr: (_, t) => `Dün ${t}`,
      id: (_, t) => `Kemarin ${t}`,
      fa: (_, t) => `دیروز ${t}`,
      ar: (_, t) => `أمس ${t}`,
    },
    {
      re: /^([\d,]+)\s*MB\s*物理内存$/,
      en: (_, mb) => `${mb} MB RAM`,
      ja: (_, mb) => `${mb} MB 物理メモリ`,
      ko: (_, mb) => `${mb} MB 물리 메모리`,
      "zh-TW": (_, mb) => `${mb} MB 實體記憶體`,
      es: (_, mb) => `${mb} MB RAM`,
      fr: (_, mb) => `${mb} Mo RAM`,
      ru: (_, mb) => `${mb} МБ ОЗУ`,
      pt: (_, mb) => `${mb} MB RAM`,
      vi: (_, mb) => `${mb} MB RAM`,
      de: (_, mb) => `${mb} MB RAM`,
      tr: (_, mb) => `${mb} MB RAM`,
      id: (_, mb) => `${mb} MB RAM`,
      fa: (_, mb) => `${mb} MB رم`,
      ar: (_, mb) => `${mb} MB ذاكرة`,
      th: (_, mb) => `${mb} MB RAM`,
      uk: (_, mb) => `${mb} МБ ОЗП`,
      hi: (_, mb) => `${mb} MB RAM`,
      pl: (_, mb) => `${mb} MB RAM`,
      it: (_, mb) => `${mb} MB RAM`,
    },
    {
      re: /^([\d,]+)\s*MB\s*进程占用$/,
      en: (_, mb) => `${mb} MB active`,
      ja: (_, mb) => `${mb} MB プロセス使用`,
      ko: (_, mb) => `${mb} MB 프로세스 사용`,
      "zh-TW": (_, mb) => `${mb} MB 程序佔用`,
      es: (_, mb) => `${mb} MB en uso`,
      fr: (_, mb) => `${mb} Mo actifs`,
      ru: (_, mb) => `${mb} МБ процесс`,
      pt: (_, mb) => `${mb} MB ativos`,
      vi: (_, mb) => `${mb} MB tiến trình`,
      de: (_, mb) => `${mb} MB aktiv`,
      tr: (_, mb) => `${mb} MB etkin`,
      id: (_, mb) => `${mb} MB aktif`,
      fa: (_, mb) => `${mb} MB پردازش`,
      ar: (_, mb) => `${mb} MB نشط`,
      th: (_, mb) => `${mb} MB โปรเซส`,
      uk: (_, mb) => `${mb} МБ процес`,
      hi: (_, mb) => `${mb} MB सक्रिय`,
      pl: (_, mb) => `${mb} MB aktywne`,
      it: (_, mb) => `${mb} MB attivi`,
    },
    {
      re: /^\/\s*(\d+)\s*窗上限$/,
      en: (_, n) => `/ ${n} max`,
      ja: (_, n) => `/ 上限 ${n}`,
      ko: (_, n) => `/ 최대 ${n}개`,
      "zh-TW": (_, n) => `/ ${n} 視窗上限`,
      es: (_, n) => `/ máx. ${n}`,
      fr: (_, n) => `/ max. ${n}`,
      ru: (_, n) => `/ макс. ${n}`,
      pt: (_, n) => `/ máx. ${n}`,
      vi: (_, n) => `/ tối đa ${n}`,
      de: (_, n) => `/ max. ${n}`,
      tr: (_, n) => `/ maks. ${n}`,
      id: (_, n) => `/ maks. ${n}`,
      fa: (_, n) => `/ حداکثر ${n}`,
      ar: (_, n) => `/ الحد ${n}`,
      th: (_, n) => `/ สูงสุด ${n}`,
      uk: (_, n) => `/ макс. ${n}`,
      hi: (_, n) => `/ अधिकतम ${n}`,
      pl: (_, n) => `/ maks. ${n}`,
      it: (_, n) => `/ max ${n}`,
    },
    {
      re: /^窗\s*·\s*省约\s*([\d,]+)\s*MB$/,
      en: (_, mb) => `windows · ~${mb} MB saved`,
      ja: (_, mb) => `窓 · 約 ${mb} MB 節約`,
      ko: (_, mb) => `개 창 · 약 ${mb} MB 절약`,
      "zh-TW": (_, mb) => `視窗 · 省約 ${mb} MB`,
      es: (_, mb) => `vent. · ~${mb} MB ahorrados`,
      fr: (_, mb) => `fen. · ~${mb} Mo économisés`,
      ru: (_, mb) => `ок. · ~${mb} МБ сэконом.`,
      pt: (_, mb) => `jan. · ~${mb} MB poupados`,
      vi: (_, mb) => `cửa sổ · tiết kiệm ~${mb} MB`,
      de: (_, mb) => `Fen. · ~${mb} MB gespart`,
      tr: (_, mb) => `pen. · ~${mb} MB tasarruf`,
      id: (_, mb) => `jnd. · hemat ~${mb} MB`,
      fa: (_, mb) => `پنجره · ~${mb} MB ذخیره‌شده`,
      ar: (_, mb) => `نافذة · وفر ~${mb} MB`,
      th: (_, mb) => `หน้าต่าง · ประหยัด ~${mb} MB`,
      uk: (_, mb) => `вік. · ~${mb} МБ заощадж.`,
      hi: (_, mb) => `विंडो · ~${mb} MB बचत`,
      pl: (_, mb) => `ok. · ~${mb} MB oszczędz.`,
      it: (_, mb) => `fin. · ~${mb} MB risparmiati`,
    },
    {
      re: /^共省约\s*([\d,]+)\s*MB$/,
      en: (_, mb) => `~${mb} MB saved`,
      ja: (_, mb) => `約 ${mb} MB 節約`,
      ko: (_, mb) => `약 ${mb} MB 절약`,
      "zh-TW": (_, mb) => `共省約 ${mb} MB`,
      es: (_, mb) => `~${mb} MB ahorrados`,
      fr: (_, mb) => `~${mb} Mo économisés`,
      ru: (_, mb) => `~${mb} МБ сэконом.`,
      pt: (_, mb) => `~${mb} MB poupados`,
      vi: (_, mb) => `Tiết kiệm ~${mb} MB`,
      de: (_, mb) => `~${mb} MB gespart`,
      tr: (_, mb) => `~${mb} MB tasarruf`,
      id: (_, mb) => `Hemat ~${mb} MB`,
      fa: (_, mb) => `~${mb} MB ذخیره‌شده`,
      ar: (_, mb) => `توفير ~${mb} MB`,
      th: (_, mb) => `ประหยัด ~${mb} MB`,
      uk: (_, mb) => `~${mb} МБ заощадж.`,
      hi: (_, mb) => `~${mb} MB बचत`,
      pl: (_, mb) => `~${mb} MB oszczędz.`,
      it: (_, mb) => `~${mb} MB risparmiati`,
    },
    {
      re: /^并发槽位\s*(\d+)$/,
      en: (_, n) => `${n} slots`,
      ja: (_, n) => `同時実行枠 ${n}`,
      ko: (_, n) => `동시 슬롯 ${n}개`,
      "zh-TW": (_, n) => `並行槽位 ${n}`,
      es: (_, n) => `${n} ranuras`,
      fr: (_, n) => `${n} créneaux`,
      ru: (_, n) => `${n} слотов`,
      pt: (_, n) => `${n} slots`,
      vi: (_, n) => `${n} luồng`,
      de: (_, n) => `${n} Slots`,
      tr: (_, n) => `${n} yuva`,
      id: (_, n) => `${n} slot`,
      fa: (_, n) => `${n} اسلات`,
      ar: (_, n) => `${n} خانات`,
      th: (_, n) => `${n} สล็อต`,
      uk: (_, n) => `${n} слотів`,
      hi: (_, n) => `${n} स्लॉट`,
      pl: (_, n) => `${n} sloty`,
      it: (_, n) => `${n} slot`,
    },
    {
      re: /^运行\s*·\s*(\d+)\s*待跑(?:排期|任务)$/,
      en: (_, n) => `active · ${n} queued`,
      ja: (_, n) => `実行中 · 待機 ${n}`,
      ko: (_, n) => `실행 · 대기 ${n}개`,
      "zh-TW": (_, n) => `執行 · ${n} 待跑排程`,
      es: (_, n) => `activas · ${n} en cola`,
      fr: (_, n) => `actives · ${n} en file`,
      ru: (_, n) => `актив. · ${n} в очереди`,
      pt: (_, n) => `ativas · ${n} na fila`,
      vi: (_, n) => `đang chạy · ${n} chờ`,
      de: (_, n) => `aktiv · ${n} geplant`,
      tr: (_, n) => `aktif · ${n} sırada`,
      id: (_, n) => `aktif · ${n} antrean`,
      fa: (_, n) => `فعال · ${n} در صف`,
      ar: (_, n) => `نشط · ${n} بالانتظار`,
      th: (_, n) => `ทำงาน · รอคิว ${n}`,
      uk: (_, n) => `актив. · ${n} у черзі`,
      hi: (_, n) => `सक्रिय · ${n} कतार में`,
      pl: (_, n) => `aktywne · ${n} w kolejce`,
      it: (_, n) => `attive · ${n} in coda`,
    },
    {
      re: /^自动腾挪\s*(\d+)\s*次$/,
      en: (_, n) => `${n} auto-swaps`,
      ja: (_, n) => `自動退避 ${n} 回`,
      ko: (_, n) => `자동 스왑 ${n}회`,
      "zh-TW": (_, n) => `自動騰挪 ${n} 次`,
      es: (_, n) => `${n} intercambios auto.`,
      fr: (_, n) => `${n} rotations auto.`,
      ru: (_, n) => `${n} авто-выгрузок`,
      pt: (_, n) => `${n} trocas auto.`,
      vi: (_, n) => `${n} lần đảo tự động`,
      de: (_, n) => `${n} Auto-Swaps`,
      tr: (_, n) => `${n} oto. takas`,
      id: (_, n) => `${n} rotasi oto.`,
      fa: (_, n) => `${n} جابجایی خودکار`,
      ar: (_, n) => `${n} تبديل تلقائي`,
      th: (_, n) => `สลับอัตโนมัติ ${n} ครั้ง`,
      uk: (_, n) => `${n} авто-вивантажень`,
      hi: (_, n) => `${n} ऑटो-स्वैप`,
      pl: (_, n) => `${n} auto-zamian`,
      it: (_, n) => `${n} rotazioni auto.`,
    },
    {
      re: /^闲置\s+(.+)$/,
      en: (_, t) => `Idle ${translateText(t, "en")}`,
      ja: (_, t) => `待機 ${translateText(t, "ja")}`,
      ko: (_, t) => `유휴 ${translateText(t, "ko")}`,
      "zh-TW": (_, t) => `閒置 ${translateText(t, "zh-TW")}`,
      es: (_, t) => `Inactiva ${translateText(t, "es")}`,
      fr: (_, t) => `Inactive ${translateText(t, "fr")}`,
      ru: (_, t) => `Простой ${translateText(t, "ru")}`,
      pt: (_, t) => `Inativa ${translateText(t, "pt")}`,
      vi: (_, t) => `Nhàn rỗi ${translateText(t, "vi")}`,
      de: (_, t) => `Inaktiv ${translateText(t, "de")}`,
      tr: (_, t) => `Boşta ${translateText(t, "tr")}`,
      id: (_, t) => `Menganggur ${translateText(t, "id")}`,
    },
    {
      re: /^(\d+)\s*个标签页(.*)$/,
      en: (_, n, rest) => `${n} tabs${translateText(rest, "en")}`,
      ja: (_, n, rest) => `${n} タブ${translateText(rest, "ja")}`,
      ko: (_, n, rest) => `탭 ${n}개${translateText(rest, "ko")}`,
      "zh-TW": (_, n, rest) => `${n} 個分頁${translateText(rest, "zh-TW")}`,
      es: (_, n, rest) => `${n} pestañas${translateText(rest, "es")}`,
      fr: (_, n, rest) => `${n} onglets${translateText(rest, "fr")}`,
      ru: (_, n, rest) => `${n} вкл.${translateText(rest, "ru")}`,
      pt: (_, n, rest) => `${n} abas${translateText(rest, "pt")}`,
      vi: (_, n, rest) => `${n} thẻ${translateText(rest, "vi")}`,
      de: (_, n, rest) => `${n} Tabs${translateText(rest, "de")}`,
      tr: (_, n, rest) => `${n} sekme${translateText(rest, "tr")}`,
      id: (_, n, rest) => `${n} tab${translateText(rest, "id")}`,
    },
    {
      re: /^共\s*(\d+)\s*个(?:任务|采集任务|采集队列)$/,
      en: (_, n) => `${n} jobs`,
      ja: (_, n) => `全 ${n} タスク`,
      ko: (_, n) => `총 ${n}개 작업`,
      "zh-TW": (_, n) => `共 ${n} 個任務`,
      es: (_, n) => `${n} tareas`,
      fr: (_, n) => `${n} tâches`,
      ru: (_, n) => `Задач: ${n}`,
      pt: (_, n) => `${n} tarefas`,
      vi: (_, n) => `${n} tác vụ`,
      de: (_, n) => `${n} Aufgaben`,
      tr: (_, n) => `${n} görev`,
      id: (_, n) => `${n} tugas`,
    },
    {
      re: /^共\s*(\d+)\s*家店铺$/,
      en: (_, n) => `${n} stores`,
      ja: (_, n) => `全 ${n} 店舗`,
      ko: (_, n) => `총 ${n}개 스토어`,
      "zh-TW": (_, n) => `共 ${n} 家店鋪`,
      es: (_, n) => `${n} tiendas`,
      fr: (_, n) => `${n} boutiques`,
      ru: (_, n) => `Магазинов: ${n}`,
      pt: (_, n) => `${n} lojas`,
      vi: (_, n) => `${n} cửa hàng`,
      de: (_, n) => `${n} Shops`,
      tr: (_, n) => `${n} mağaza`,
      id: (_, n) => `${n} toko`,
    },
    {
      re: /^共\s*(\d+)\s*个分组$/,
      en: (_, n) => `${n} groups`,
      ja: (_, n) => `全 ${n} グループ`,
      ko: (_, n) => `총 ${n}개 그룹`,
      "zh-TW": (_, n) => `共 ${n} 個分組`,
      es: (_, n) => `${n} grupos`,
      fr: (_, n) => `${n} groupes`,
      ru: (_, n) => `Групп: ${n}`,
      pt: (_, n) => `${n} grupos`,
      vi: (_, n) => `${n} nhóm`,
      de: (_, n) => `${n} Gruppen`,
      tr: (_, n) => `${n} grup`,
      id: (_, n) => `${n} grup`,
    },
    {
      re: /^共\s*(\d+)\s*个纳管环境$/,
      en: (_, n) => `${n} profiles`,
      ja: (_, n) => `全 ${n} プロファイル`,
      ko: (_, n) => `총 ${n}개 프로필`,
      "zh-TW": (_, n) => `共 ${n} 個納管環境`,
      es: (_, n) => `${n} perfiles`,
      fr: (_, n) => `${n} profils`,
      ru: (_, n) => `Профилей: ${n}`,
      pt: (_, n) => `${n} perfis`,
      vi: (_, n) => `${n} hồ sơ`,
      de: (_, n) => `${n} Profile`,
      tr: (_, n) => `${n} profil`,
      id: (_, n) => `${n} profil`,
    },
    {
      re: /^共\s*(\d+)\s*条线索$/,
      en: (_, n) => `${n} leads`,
      ja: (_, n) => `全 ${n} 件のリード`,
      ko: (_, n) => `총 ${n}개 리드`,
      "zh-TW": (_, n) => `共 ${n} 條線索`,
      es: (_, n) => `${n} prospectos`,
      fr: (_, n) => `${n} pistes`,
      ru: (_, n) => `Лидов: ${n}`,
      pt: (_, n) => `${n} leads`,
      vi: (_, n) => `${n} khách tiềm năng`,
      de: (_, n) => `${n} Leads`,
      tr: (_, n) => `${n} fırsat`,
      id: (_, n) => `${n} prospek`,
    },
    {
      re: /^共\s*(\d+)\s*条结果$/,
      en: (_, n) => `${n} results`,
      ja: (_, n) => `全 ${n} 件の結果`,
      ko: (_, n) => `총 ${n}개 결과`,
      "zh-TW": (_, n) => `共 ${n} 筆結果`,
      es: (_, n) => `${n} resultados`,
      fr: (_, n) => `${n} résultats`,
      ru: (_, n) => `Результатов: ${n}`,
      pt: (_, n) => `${n} resultados`,
      vi: (_, n) => `${n} kết quả`,
      de: (_, n) => `${n} Ergebnisse`,
      tr: (_, n) => `${n} sonuç`,
      id: (_, n) => `${n} hasil`,
    },
    {
      re: /^共\s*(\d+)\s*段对话$/,
      en: (_, n) => `${n} chats`,
      ja: (_, n) => `全 ${n} 件の会話`,
      ko: (_, n) => `총 ${n}개 대화`,
      "zh-TW": (_, n) => `共 ${n} 段對話`,
      es: (_, n) => `${n} conversaciones`,
      fr: (_, n) => `${n} conversations`,
      ru: (_, n) => `Диалогов: ${n}`,
      pt: (_, n) => `${n} conversas`,
      vi: (_, n) => `${n} cuộc trò chuyện`,
      de: (_, n) => `${n} Chats`,
      tr: (_, n) => `${n} sohbet`,
      id: (_, n) => `${n} percakapan`,
    },
    {
      re: /^共\s*(\d+)\s*条计划（启用\s*(\d+)\s*条）$/,
      en: (_, total, act) => `${total} schedules (${act} active)`,
      ja: (_, total, act) => `全 ${total} 件の予定（有効 ${act} 件）`,
      ko: (_, total, act) => `총 ${total}개 일정 (활성 ${act}개)`,
      "zh-TW": (_, total, act) => `共 ${total} 條計畫（啟用 ${act} 條）`,
      es: (_, total, act) => `${total} tareas (${act} activas)`,
      fr: (_, total, act) => `${total} planifications (${act} actives)`,
      ru: (_, total, act) => `Расписаний: ${total} (актив. ${act})`,
      pt: (_, total, act) => `${total} agendamentos (${act} ativos)`,
      vi: (_, total, act) => `${total} lịch trình (${act} đang bật)`,
      de: (_, total, act) => `${total} Zeitpläne (${act} aktiv)`,
      tr: (_, total, act) => `${total} zamanlama (${act} etkin)`,
      id: (_, total, act) => `${total} jadwal (${act} aktif)`,
    },
    {
      re: /^(\d+)\s*个可用（已打开\s*(\d+)\s*个）$/,
      en: (_, total, op) => `${total} available (${op} open)`,
      ja: (_, total, op) => `利用可能 ${total}（起動中 ${op}）`,
      ko: (_, total, op) => `${total}개 사용 가능 (열림 ${op}개)`,
      "zh-TW": (_, total, op) => `${total} 個可用（已開啟 ${op} 個）`,
      es: (_, total, op) => `${total} disponibles (${op} abiertas)`,
      fr: (_, total, op) => `${total} disponibles (${op} ouvertes)`,
      ru: (_, total, op) => `Доступно ${total} (открыто ${op})`,
      pt: (_, total, op) => `${total} disponíveis (${op} abertas)`,
      vi: (_, total, op) => `${total} khả dụng (đang mở ${op})`,
      de: (_, total, op) => `${total} verfügbar (${op} offen)`,
      tr: (_, total, op) => `${total} uygun (${op} açık)`,
      id: (_, total, op) => `${total} tersedia (${op} terbuka)`,
    },
    {
      re: /^已打开窗口\s*\((\d+)\)$/,
      en: (_, n) => `Open Windows (${n})`,
      ja: (_, n) => `起動中のウィンドウ (${n})`,
      ko: (_, n) => `열린 창 (${n})`,
      "zh-TW": (_, n) => `已開啟視窗 (${n})`,
      es: (_, n) => `Ventanas abiertas (${n})`,
      fr: (_, n) => `Fenêtres ouvertes (${n})`,
      ru: (_, n) => `Открытые окна (${n})`,
      pt: (_, n) => `Janelas abertas (${n})`,
      vi: (_, n) => `Cửa sổ đang mở (${n})`,
      de: (_, n) => `Offene Fenster (${n})`,
      tr: (_, n) => `Açık Pencereler (${n})`,
      id: (_, n) => `Jendela Terbuka (${n})`,
    },
    {
      re: /^(\d+)\s*条结果\s*·\s*(\d+)\s*个邮箱$/,
      en: (_, r, e) => `${r} results · ${e} emails`,
      ja: (_, r, e) => `${r} 件の結果 · メール ${e} 件`,
      ko: (_, r, e) => `결과 ${r}개 · 이메일 ${e}개`,
      "zh-TW": (_, r, e) => `${r} 筆結果 · ${e} 個信箱`,
      es: (_, r, e) => `${r} resultados · ${e} correos`,
      fr: (_, r, e) => `${r} résultats · ${e} e-mails`,
      ru: (_, r, e) => `${r} результ. · ${e} email`,
      pt: (_, r, e) => `${r} resultados · ${e} e-mails`,
      vi: (_, r, e) => `${r} kết quả · ${e} email`,
      de: (_, r, e) => `${r} Ergebnisse · ${e} E-Mails`,
      tr: (_, r, e) => `${r} sonuç · ${e} e-posta`,
      id: (_, r, e) => `${r} hasil · ${e} email`,
    },
    {
      re: /^(\d+)\s*个采集任务$/,
      en: (_, n) => `${n} scrape jobs`,
      ja: (_, n) => `${n} 件の収集タスク`,
      ko: (_, n) => `수집 작업 ${n}개`,
      "zh-TW": (_, n) => `${n} 個擷取任務`,
      es: (_, n) => `${n} tareas de extracción`,
      fr: (_, n) => `${n} tâches d'extraction`,
      ru: (_, n) => `${n} задач парсинга`,
      pt: (_, n) => `${n} tarefas de coleta`,
      vi: (_, n) => `${n} tác vụ thu thập`,
      de: (_, n) => `${n} Scraping-Jobs`,
      tr: (_, n) => `${n} kazıma görevi`,
      id: (_, n) => `${n} tugas scraping`,
    },
    {
      re: /^(\d+)\s*家(?:在营)?店铺$/,
      en: (_, n) => `${n} stores`,
      ja: (_, n) => `${n} 店舗`,
      ko: (_, n) => `스토어 ${n}개`,
      "zh-TW": (_, n) => `${n} 家店鋪`,
      es: (_, n) => `${n} tiendas`,
      fr: (_, n) => `${n} boutiques`,
      ru: (_, n) => `${n} магаз.`,
      pt: (_, n) => `${n} lojas`,
      vi: (_, n) => `${n} cửa hàng`,
      de: (_, n) => `${n} Shops`,
      tr: (_, n) => `${n} mağaza`,
      id: (_, n) => `${n} toko`,
    },
    {
      re: /^运行中\s*(\d+)$/,
      en: (_, n) => `${n} running`,
      ja: (_, n) => `起動中 ${n}`,
      ko: (_, n) => `실행 중 ${n}`,
      "zh-TW": (_, n) => `執行中 ${n}`,
      es: (_, n) => `${n} activas`,
      fr: (_, n) => `${n} actives`,
      ru: (_, n) => `Активно: ${n}`,
      pt: (_, n) => `${n} ativas`,
      vi: (_, n) => `Đang chạy ${n}`,
      de: (_, n) => `${n} aktiv`,
      tr: (_, n) => `${n} çalışıyor`,
      id: (_, n) => `${n} berjalan`,
    },
    {
      re: /^净变化\s*([+\-\d.,KMB]+)$/,
      en: (_, d) => `Net ${d}`,
      ja: (_, d) => `純増減 ${d}`,
      ko: (_, d) => `순변동 ${d}`,
      "zh-TW": (_, d) => `淨變化 ${d}`,
      es: (_, d) => `Neto ${d}`,
      fr: (_, d) => `Net ${d}`,
      ru: (_, d) => `Изм. ${d}`,
      pt: (_, d) => `Líq. ${d}`,
      vi: (_, d) => `Biến động ${d}`,
      de: (_, d) => `Netto ${d}`,
      tr: (_, d) => `Net ${d}`,
      id: (_, d) => `Bersih ${d}`,
    },
    {
      re: /^(\d+)\s*核$/,
      en: (_, n) => `${n} cores`,
      ja: (_, n) => `${n} コア`,
      ko: (_, n) => `${n}코어`,
      "zh-TW": (_, n) => `${n} 核心`,
      es: (_, n) => `${n} núcleos`,
      fr: (_, n) => `${n} cœurs`,
      ru: (_, n) => `${n} ядер`,
      pt: (_, n) => `${n} núcleos`,
      vi: (_, n) => `${n} nhân`,
      de: (_, n) => `${n} Kerne`,
      tr: (_, n) => `${n} çekirdek`,
      id: (_, n) => `${n} inti`,
    },
    {
      re: /^(\d+)\s*个进程$/,
      en: (_, n) => `${n} processes`,
      ja: (_, n) => `${n} プロセス`,
      ko: (_, n) => `프로세스 ${n}개`,
      "zh-TW": (_, n) => `${n} 個程序`,
      es: (_, n) => `${n} procesos`,
      fr: (_, n) => `${n} processus`,
      ru: (_, n) => `${n} проц.`,
      pt: (_, n) => `${n} processos`,
      vi: (_, n) => `${n} tiến trình`,
      de: (_, n) => `${n} Prozesse`,
      tr: (_, n) => `${n} işlem`,
      id: (_, n) => `${n} proses`,
    },
    {
      re: /^打开\s*(\d+)\s*次$/,
      en: (_, n) => `Opened ${n}×`,
      ja: (_, n) => `起動 ${n} 回`,
      ko: (_, n) => `${n}회 열림`,
      "zh-TW": (_, n) => `開啟 ${n} 次`,
      es: (_, n) => `Abierta ${n}×`,
      fr: (_, n) => `Ouverte ${n}×`,
      ru: (_, n) => `Открыто ${n}×`,
      pt: (_, n) => `Aberta ${n}×`,
      vi: (_, n) => `Đã mở ${n}×`,
      de: (_, n) => `${n}× geöffnet`,
      tr: (_, n) => `${n}× açıldı`,
      id: (_, n) => `Dibuka ${n}×`,
    },
    {
      re: /^每\s*(\d+)\s*分钟$/,
      en: (_, n) => `Every ${n}m`,
      ja: (_, n) => `${n} 分ごと`,
      ko: (_, n) => `${n}분마다`,
      "zh-TW": (_, n) => `每 ${n} 分鐘`,
      es: (_, n) => `Cada ${n} min`,
      fr: (_, n) => `Toutes les ${n} min`,
      ru: (_, n) => `Каждые ${n} мин`,
      pt: (_, n) => `A cada ${n} min`,
      vi: (_, n) => `Mỗi ${n} phút`,
      de: (_, n) => `Alle ${n} Min.`,
      tr: (_, n) => `Her ${n} dk`,
      id: (_, n) => `Tiap ${n} mnt`,
    },
    {
      re: /^(\d{4})\s*年\s*(\d{1,2})\s*月$/,
      en: (_, y, m) => `${y}-${String(m).padStart(2, "0")}`,
      ja: (_, y, m) => `${y}年${m}月`,
      ko: (_, y, m) => `${y}년 ${m}월`,
      "zh-TW": (_, y, m) => `${y} 年 ${m} 月`,
      es: (_, y, m) => `${String(m).padStart(2, "0")}/${y}`,
      fr: (_, y, m) => `${String(m).padStart(2, "0")}/${y}`,
      ru: (_, y, m) => `${String(m).padStart(2, "0")}.${y}`,
      pt: (_, y, m) => `${String(m).padStart(2, "0")}/${y}`,
      vi: (_, y, m) => `Tháng ${m}/${y}`,
      de: (_, y, m) => `${String(m).padStart(2, "0")}/${y}`,
      tr: (_, y, m) => `${String(m).padStart(2, "0")}/${y}`,
      id: (_, y, m) => `${String(m).padStart(2, "0")}/${y}`,
    },
    {
      re: /^检测时间\s+(.+)$/,
      en: (_, t) => `Checked ${translateText(t, "en")}`,
      ja: (_, t) => `検証日時 ${translateText(t, "ja")}`,
      ko: (_, t) => `검사 시간 ${translateText(t, "ko")}`,
      "zh-TW": (_, t) => `檢測時間 ${translateText(t, "zh-TW")}`,
      es: (_, t) => `Verificado ${translateText(t, "es")}`,
      fr: (_, t) => `Vérifié ${translateText(t, "fr")}`,
      ru: (_, t) => `Проверено ${translateText(t, "ru")}`,
      pt: (_, t) => `Verificado ${translateText(t, "pt")}`,
      vi: (_, t) => `Kiểm tra lúc ${translateText(t, "vi")}`,
      de: (_, t) => `Geprüft ${translateText(t, "de")}`,
      tr: (_, t) => `Kontrol ${translateText(t, "tr")}`,
      id: (_, t) => `Diperiksa ${translateText(t, "id")}`,
    },
    {
      re: /^([A-Z]{2})\s*站$/,
      en: (_, r) => `${r} Store`,
      ja: (_, r) => `${r} ストア`,
      ko: (_, r) => `${r} 스토어`,
      "zh-TW": (_, r) => `${r} 站`,
      es: (_, r) => `Sitio ${r}`,
      fr: (_, r) => `Site ${r}`,
      ru: (_, r) => `Регион ${r}`,
      pt: (_, r) => `Loja ${r}`,
      vi: (_, r) => `Trạm ${r}`,
      de: (_, r) => `Marktplatz ${r}`,
      tr: (_, r) => `${r} Pazaryeri`,
      id: (_, r) => `Pasar ${r}`,
    },
    {
      re: /^快速新建：(.+)$/,
      en: (_, rest) => `Quick create: ${translateText(rest, "en")}`,
      ja: (_, rest) => `クイック作成：${translateText(rest, "ja")}`,
      ko: (_, rest) => `빠른 생성: ${translateText(rest, "ko")}`,
      "zh-TW": (_, rest) => `快速新建：${translateText(rest, "zh-TW")}`,
      es: (_, rest) => `Creación rápida: ${translateText(rest, "es")}`,
      fr: (_, rest) => `Création rapide : ${translateText(rest, "fr")}`,
      ru: (_, rest) => `Быстрое создание: ${translateText(rest, "ru")}`,
      pt: (_, rest) => `Criação rápida: ${translateText(rest, "pt")}`,
      vi: (_, rest) => `Tạo nhanh: ${translateText(rest, "vi")}`,
      de: (_, rest) => `Schnellerstellung: ${translateText(rest, "de")}`,
      tr: (_, rest) => `Hızlı oluştur: ${translateText(rest, "tr")}`,
      id: (_, rest) => `Buat cepat: ${translateText(rest, "id")}`,
    },
    {
      re: /^一键新建\s+(.+?)\s+防封窗口$/,
      en: (_, p) => `Quick-create ${p} hardened window`,
      ja: (_, p) => `${p} 凍結対策ウィンドウを作成`,
      ko: (_, p) => `${p} 차단 방지 창 빠른 생성`,
      "zh-TW": (_, p) => `一鍵新建 ${p} 防封視窗`,
      es: (_, p) => `Crear ventana protegida de ${p}`,
      fr: (_, p) => `Créer une fenêtre protégée ${p}`,
      ru: (_, p) => `Создать защищённое окно ${p}`,
      pt: (_, p) => `Criar janela protegida ${p}`,
      vi: (_, p) => `Tạo nhanh cửa sổ chống khóa ${p}`,
      de: (_, p) => `Geschütztes ${p}-Fenster erstellen`,
      tr: (_, p) => `Korumalı ${p} penceresi oluştur`,
      id: (_, p) => `Buat cepat jendela anti-blokir ${p}`,
    },
    {
      re: /^一键新建\s+(.+?)\s+店铺窗口.*$/,
      en: (_, p) => `Quick-create ${p} isolated store window`,
      ja: (_, p) => `${p} 分離ストアウィンドウを作成`,
      ko: (_, p) => `${p} 격리 스토어 창 빠른 생성`,
      "zh-TW": (_, p) => `一鍵新建 ${p} 店鋪隔離視窗`,
      es: (_, p) => `Crear ventana aislada de tienda ${p}`,
      fr: (_, p) => `Créer une fenêtre boutique isolée ${p}`,
      ru: (_, p) => `Создать изолированное окно магазина ${p}`,
      pt: (_, p) => `Criar janela isolada de loja ${p}`,
      vi: (_, p) => `Tạo nhanh cửa sổ cửa hàng ${p}`,
      de: (_, p) => `Isoliertes ${p}-Shop-Fenster erstellen`,
      tr: (_, p) => `İzole ${p} mağaza penceresi oluştur`,
      id: (_, p) => `Buat cepat jendela toko terisolasi ${p}`,
    },
    {
      re: /^点击更换代理：(.+)$/,
      en: (_, rest) => `Change proxy: ${translateText(rest, "en")}`,
      ja: (_, rest) => `プロキシ変更：${translateText(rest, "ja")}`,
      ko: (_, rest) => `프록시 변경: ${translateText(rest, "ko")}`,
      "zh-TW": (_, rest) => `點擊更換代理：${translateText(rest, "zh-TW")}`,
      es: (_, rest) => `Cambiar proxy: ${translateText(rest, "es")}`,
      fr: (_, rest) => `Changer le proxy : ${translateText(rest, "fr")}`,
      ru: (_, rest) => `Сменить прокси: ${translateText(rest, "ru")}`,
      pt: (_, rest) => `Alterar proxy: ${translateText(rest, "pt")}`,
      vi: (_, rest) => `Đổi proxy: ${translateText(rest, "vi")}`,
      de: (_, rest) => `Proxy ändern: ${translateText(rest, "de")}`,
      tr: (_, rest) => `Proxy değiştir: ${translateText(rest, "tr")}`,
      id: (_, rest) => `Ganti proxy: ${translateText(rest, "id")}`,
    },
    {
      re: /^选择\s+(.+)$/,
      en: (_, rest) => `Select ${translateText(rest, "en")}`,
      ja: (_, rest) => `${translateText(rest, "ja")} を選択`,
      ko: (_, rest) => `${translateText(rest, "ko")} 선택`,
      "zh-TW": (_, rest) => `選擇 ${translateText(rest, "zh-TW")}`,
      es: (_, rest) => `Seleccionar ${translateText(rest, "es")}`,
      fr: (_, rest) => `Sélectionner ${translateText(rest, "fr")}`,
      ru: (_, rest) => `Выбрать ${translateText(rest, "ru")}`,
      pt: (_, rest) => `Selecionar ${translateText(rest, "pt")}`,
      vi: (_, rest) => `Chọn ${translateText(rest, "vi")}`,
      de: (_, rest) => `${translateText(rest, "de")} auswählen`,
      tr: (_, rest) => `${translateText(rest, "tr")} seç`,
      id: (_, rest) => `Pilih ${translateText(rest, "id")}`,
    },
    {
      re: /^(.+)\s*·\s*Moltskin$/,
      en: (_, left) => `${translateText(left.trim(), "en")} · Moltskin`,
      ja: (_, left) => `${translateText(left.trim(), "ja")} · Moltskin`,
      ko: (_, left) => `${translateText(left.trim(), "ko")} · Moltskin`,
      "zh-TW": (_, left) => `${translateText(left.trim(), "zh-TW")} · Moltskin`,
      es: (_, left) => `${translateText(left.trim(), "es")} · Moltskin`,
      fr: (_, left) => `${translateText(left.trim(), "fr")} · Moltskin`,
      ru: (_, left) => `${translateText(left.trim(), "ru")} · Moltskin`,
      pt: (_, left) => `${translateText(left.trim(), "pt")} · Moltskin`,
      vi: (_, left) => `${translateText(left.trim(), "vi")} · Moltskin`,
      de: (_, left) => `${translateText(left.trim(), "de")} · Moltskin`,
      tr: (_, left) => `${translateText(left.trim(), "tr")} · Moltskin`,
      id: (_, left) => `${translateText(left.trim(), "id")} · Moltskin`,
      fa: (_, left) => `${translateText(left.trim(), "fa")} · Moltskin`,
      ar: (_, left) => `${translateText(left.trim(), "ar")} · Moltskin`,
      th: (_, left) => `${translateText(left.trim(), "th")} · Moltskin`,
      uk: (_, left) => `${translateText(left.trim(), "uk")} · Moltskin`,
      hi: (_, left) => `${translateText(left.trim(), "hi")} · Moltskin`,
      pl: (_, left) => `${translateText(left.trim(), "pl")} · Moltskin`,
      it: (_, left) => `${translateText(left.trim(), "it")} · Moltskin`,
    },
    {
      re: /^覆盖\s*([\d,]+)\s*\/\s*([\d,]+)\s*窗$/,
      en: (_, a, b) => `Covers ${a} / ${b} windows`,
      ja: (_, a, b) => `${a} / ${b} 窓に適用`,
      ko: (_, a, b) => `${a} / ${b}개 창 적용`,
      "zh-TW": (_, a, b) => `覆蓋 ${a} / ${b} 視窗`,
      es: (_, a, b) => `Cubre ${a} / ${b} ventanas`,
      fr: (_, a, b) => `Couvre ${a} / ${b} fenêtres`,
      ru: (_, a, b) => `Охват ${a} / ${b} окон`,
      pt: (_, a, b) => `Cobre ${a} / ${b} janelas`,
      vi: (_, a, b) => `Phủ ${a} / ${b} cửa sổ`,
      de: (_, a, b) => `Deckt ${a} / ${b} Fenster ab`,
      tr: (_, a, b) => `${a} / ${b} pencere`,
      id: (_, a, b) => `Mencakup ${a} / ${b} jendela`,
      fa: (_, a, b) => `پوشش ${a} / ${b} پنجره`,
      ar: (_, a, b) => `يغطي ${a} / ${b} نافذة`,
      th: (_, a, b) => `ครอบคลุม ${a} / ${b} หน้าต่าง`,
      uk: (_, a, b) => `Охоплює ${a} / ${b} вікон`,
      hi: (_, a, b) => `${a} / ${b} विंडो कवर`,
      pl: (_, a, b) => `Obejmuje ${a} / ${b} okien`,
      it: (_, a, b) => `Copre ${a} / ${b} finestre`,
    },
    {
      re: /^([\d,]+)\s*\/\s*([\d,]+)\s*家已绑代理\s*IP$/,
      en: (_, a, b) => `${a} / ${b} proxy IP bound`,
      ja: (_, a, b) => `${a} / ${b} 店舗プロキシ紐付済`,
      ko: (_, a, b) => `${a} / ${b}개 프록시 IP 연결됨`,
      "zh-TW": (_, a, b) => `${a} / ${b} 家已綁代理 IP`,
      es: (_, a, b) => `${a} / ${b} con IP proxy`,
      fr: (_, a, b) => `${a} / ${b} avec IP proxy`,
      ru: (_, a, b) => `${a} / ${b} с прокси IP`,
      pt: (_, a, b) => `${a} / ${b} com IP proxy`,
      vi: (_, a, b) => `${a} / ${b} đã gắn IP proxy`,
      de: (_, a, b) => `${a} / ${b} mit Proxy-IP`,
      tr: (_, a, b) => `${a} / ${b} proxy IP bağlı`,
      id: (_, a, b) => `${a} / ${b} terikat IP proxy`,
      fa: (_, a, b) => `${a} / ${b} متصل به IP پروکسی`,
      ar: (_, a, b) => `${a} / ${b} مرتبط بـ IP وكيل`,
      th: (_, a, b) => `ผูก IP พร็อกซี ${a} / ${b}`,
      uk: (_, a, b) => `${a} / ${b} з проксі IP`,
      hi: (_, a, b) => `${a} / ${b} प्रॉक्सी IP से जुड़े`,
      pl: (_, a, b) => `${a} / ${b} z IP proxy`,
      it: (_, a, b) => `${a} / ${b} con IP proxy`,
    },
    {
      re: /^([\d,]+)\s*\/\s*([\d,]+)\s*家开启安全起始页$/,
      en: (_, a, b) => `${a} / ${b} safe start page on`,
      ja: (_, a, b) => `${a} / ${b} 安全開始ページ有効`,
      ko: (_, a, b) => `${a} / ${b}개 안전 시작 페이지 켜짐`,
      "zh-TW": (_, a, b) => `${a} / ${b} 家開啟安全起始頁`,
      es: (_, a, b) => `${a} / ${b} inicio seguro activo`,
      fr: (_, a, b) => `${a} / ${b} page sûre active`,
      ru: (_, a, b) => `${a} / ${b} безоп. старт`,
      pt: (_, a, b) => `${a} / ${b} início seguro ativo`,
      vi: (_, a, b) => `${a} / ${b} bật trang kiểm tra`,
      de: (_, a, b) => `${a} / ${b} Sicherheitsstart an`,
      tr: (_, a, b) => `${a} / ${b} güvenli başlangıç açık`,
      id: (_, a, b) => `${a} / ${b} halaman aman aktif`,
      fa: (_, a, b) => `${a} / ${b} صفحه شروع امن فعال`,
      ar: (_, a, b) => `${a} / ${b} صفحة بدء آمنة`,
      th: (_, a, b) => `เปิดหน้าเริ่มปลอดภัย ${a} / ${b}`,
      uk: (_, a, b) => `${a} / ${b} безпеч. старт`,
      hi: (_, a, b) => `${a} / ${b} सुरक्षित प्रारंभ चालू`,
      pl: (_, a, b) => `${a} / ${b} bezpieczny start`,
      it: (_, a, b) => `${a} / ${b} avvio sicuro attivo`,
    },
    {
      re: /^([\d,]+)\s*家\s*2FA\s*·\s*([\d,]+)\s*条\s*Cookie$/,
      en: (_, a, b) => `${a} 2FA · ${b} Cookies`,
      ja: (_, a, b) => `${a} 店舗 2FA · Cookie ${b} 件`,
      ko: (_, a, b) => `2FA ${a}개 · Cookie ${b}개`,
      "zh-TW": (_, a, b) => `${a} 家 2FA · ${b} 條 Cookie`,
      es: (_, a, b) => `${a} 2FA · ${b} Cookies`,
      fr: (_, a, b) => `${a} 2FA · ${b} Cookies`,
      ru: (_, a, b) => `${a} 2FA · ${b} Cookies`,
      pt: (_, a, b) => `${a} 2FA · ${b} Cookies`,
      vi: (_, a, b) => `${a} 2FA · ${b} Cookie`,
      de: (_, a, b) => `${a} 2FA · ${b} Cookies`,
      tr: (_, a, b) => `${a} 2FA · ${b} Çerez`,
      id: (_, a, b) => `${a} 2FA · ${b} Cookie`,
      fa: (_, a, b) => `${a} 2FA · ${b} کوکی`,
      ar: (_, a, b) => `${a} 2FA · ${b} كوكيز`,
    },
    {
      re: /^系统网络（当前出口：(.+)）$/,
      en: (_, rest) => `System Net (Current exit: ${translateText(rest, "en")})`,
      ja: (_, rest) => `システム回線（現在の出口：${translateText(rest, "ja")}）`,
      ko: (_, rest) => `시스템 네트워크 (현재 출구: ${translateText(rest, "ko")})`,
      "zh-TW": (_, rest) => `系統網路（目前出口：${translateText(rest, "zh-TW")}）`,
      es: (_, rest) => `Red del sistema (Salida actual: ${translateText(rest, "es")})`,
      fr: (_, rest) => `Réseau système (Sortie actuelle : ${translateText(rest, "fr")})`,
      ru: (_, rest) => `Системная сеть (Текущий выход: ${translateText(rest, "ru")})`,
      pt: (_, rest) => `Rede do sistema (Saída atual: ${translateText(rest, "pt")})`,
      vi: (_, rest) => `Mạng hệ thống (Đầu ra hiện tại: ${translateText(rest, "vi")})`,
      de: (_, rest) => `Systemnetz (Aktueller Ausgang: ${translateText(rest, "de")})`,
      tr: (_, rest) => `Sistem Ağı (Mevcut çıkış: ${translateText(rest, "tr")})`,
      id: (_, rest) => `Jaringan Sistem (Keluar saat ini: ${translateText(rest, "id")})`,
      fa: (_, rest) => `شبکه سیستم (خروجی فعلی: ${translateText(rest, "fa")})`,
      ar: (_, rest) => `شبكة النظام (الخروج الحالي: ${translateText(rest, "ar")})`,
      th: (_, rest) => `เครือข่ายระบบ (ขาออกปัจจุบัน: ${translateText(rest, "th")})`,
      uk: (_, rest) => `Системна мережа (Поточний вихід: ${translateText(rest, "uk")})`,
      hi: (_, rest) => `सिस्टम नेटवर्क (वर्तमान एग्ज़िट: ${translateText(rest, "hi")})`,
      pl: (_, rest) => `Sieć systemowa (Bieżące wyjście: ${translateText(rest, "pl")})`,
      it: (_, rest) => `Rete di sistema (Uscita attuale: ${translateText(rest, "it")})`,
    },
    {
      re: /^系统网络\s*·\s*(.+)$/,
      en: (_, rest) => `System Net · ${translateText(rest, "en")}`,
      ja: (_, rest) => `システム回線 · ${translateText(rest, "ja")}`,
      ko: (_, rest) => `시스템 네트워크 · ${translateText(rest, "ko")}`,
      "zh-TW": (_, rest) => `系統網路 · ${translateText(rest, "zh-TW")}`,
      es: (_, rest) => `Red del sistema · ${translateText(rest, "es")}`,
      fr: (_, rest) => `Réseau système · ${translateText(rest, "fr")}`,
      ru: (_, rest) => `Системная сеть · ${translateText(rest, "ru")}`,
      pt: (_, rest) => `Rede do sistema · ${translateText(rest, "pt")}`,
      vi: (_, rest) => `Mạng hệ thống · ${translateText(rest, "vi")}`,
      de: (_, rest) => `Systemnetz · ${translateText(rest, "de")}`,
      tr: (_, rest) => `Sistem Ağı · ${translateText(rest, "tr")}`,
      id: (_, rest) => `Jaringan Sistem · ${translateText(rest, "id")}`,
      fa: (_, rest) => `شبکه سیستم · ${translateText(rest, "fa")}`,
      ar: (_, rest) => `شبكة النظام · ${translateText(rest, "ar")}`,
      th: (_, rest) => `เครือข่ายระบบ · ${translateText(rest, "th")}`,
      uk: (_, rest) => `Системна мережа · ${translateText(rest, "uk")}`,
      hi: (_, rest) => `सिस्टम नेटवर्क · ${translateText(rest, "hi")}`,
      pl: (_, rest) => `Sieć systemowa · ${translateText(rest, "pl")}`,
      it: (_, rest) => `Rete di sistema · ${translateText(rest, "it")}`,
    },
  ];

  const ZH_CHAR_RE = /[\u4e00-\u9fff]/;
  const REGION_ZH_RE = /^[\u4e00-\u9fff·\s]+\(([A-Z]{2})\)$/;
  const origText = new WeakMap();
  const origAttrs = new WeakMap();
  const ATTRS = ["placeholder", "title", "aria-label"];

  let currentLang = "zh-CN";
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved && SUPPORTED_CODES.has(saved)) currentLang = saved;
  } catch (_) {}
  function syncDir() {
    const dir = RTL_LANGS.has(currentLang) ? "rtl" : "ltr";
    if (document.documentElement.getAttribute("dir") !== dir) {
      document.documentElement.setAttribute("dir", dir);
    }
    if (document.body && document.body.getAttribute("dir") !== dir) {
      document.body.setAttribute("dir", dir);
    }
  }
  syncDir();

  function formatRegionCode(cc, lang) {
    try {
      const locMap = {
        "zh-CN": "zh-CN", "zh-TW": "zh-TW", en: "en", ja: "ja", ko: "ko",
        ru: "ru", pt: "pt", vi: "vi", de: "de", es: "es", fr: "fr", tr: "tr", id: "id", fa: "fa", ar: "ar",
        th: "th", uk: "uk", hi: "hi", pl: "pl", it: "it",
      };
      const loc = locMap[lang] || "en";
      const name = new Intl.DisplayNames([loc], { type: "region" }).of(cc);
      return name && name !== cc ? `${name} (${cc})` : cc;
    } catch (_) {
      return cc;
    }
  }

  function translateText(src, lang, depth = 0) {
    if (!src || lang === "zh-CN" || depth > 3) return src;
    const trimmed = src.trim();
    if (!trimmed) return src;

    const dict = LOADED_DICTS.get(lang);
    if (dict) {
      const hit = dict.staticMap.get(trimmed);
      if (hit) {
        return src.replace(trimmed, hit);
      }
    }

    const regMatch = trimmed.match(REGION_ZH_RE);
    if (regMatch) {
      return src.replace(trimmed, formatRegionCode(regMatch[1], lang));
    }

    for (let i = 0; i < PATTERNS.length; i++) {
      const p = PATTERNS[i];
      const m = trimmed.match(p.re);
      if (m) {
        const fn = p[lang] || p.en;
        if (fn) return src.replace(trimmed, fn(...m));
      }
    }

    if (ZH_CHAR_RE.test(trimmed)) {
      const compiledTpls = dict ? dict.compiledTpls : [];
      for (let i = 0; i < compiledTpls.length; i++) {
        const ct = compiledTpls[i];
        const m = trimmed.match(ct.re);
        if (m) {
          const targetTpl = ct.targetTpl;
          const rendered = targetTpl.replace(/\$\{(\d+)\}/g, (_, k) => {
            const idx = Number(k);
            const val = m[idx] != null ? m[idx] : "";
            return ZH_CHAR_RE.test(val) ? translateText(val, lang, depth + 1) : val;
          });
          return src.replace(trimmed, rendered);
        }
      }
      const seqMatch = trimmed.match(/^#(\d+)\s+(.+)$/);
      if (seqMatch) {
        const inner = translateText(seqMatch[2], lang, depth + 1);
        if (inner !== seqMatch[2]) return src.replace(trimmed, `#${seqMatch[1]} ${inner}`);
      }
      if (trimmed.includes(" · ")) {
        const parts = trimmed.split(" · ");
        const mapped = parts.map((pt) => translateText(pt, lang, depth + 1));
        if (mapped.some((v, idx) => v !== parts[idx])) {
          return src.replace(trimmed, mapped.join(" · "));
        }
      }
    }
    return src;
  }

  function pageUnitForLang(lang) {
    if (lang === "zh-CN") return "页";
    if (lang === "zh-TW") return "頁";
    if (lang === "ja") return "ページ";
    if (lang === "ko") return "페이지";
    return "";
  }

  function isSkippedNode(el, forAttr = false) {
    if (!el || el.nodeType !== 1) return false;
    const tag = el.tagName;
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "PRE" || tag === "SVG") {
      return true;
    }
    if (el.hasAttribute("data-no-i18n")) {
      return true;
    }
    if (!forAttr && el.getAttribute("translate") === "no") {
      return true;
    }
    if (el.classList && (
      el.classList.contains("agent-msg-text") ||
      el.classList.contains("chat-msg-body") ||
      el.classList.contains("profile-name-cell") ||
      el.classList.contains("mono-val")
    )) {
      return true;
    }
    return false;
  }

  function applyToTree(root) {
    if (!root) return;
    const lang = currentLang;

    // 1. Text nodes
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        let p = node.parentElement;
        let insideCode = false;
        while (p && p !== root.parentElement) {
          if (p.tagName === "TEXTAREA" || isSkippedNode(p, false)) return NodeFilter.FILTER_REJECT;
          if (p.tagName === "CODE") insideCode = true;
          p = p.parentElement;
        }
        if (insideCode) {
          const entry = origText.get(node);
          const checkStr = entry ? entry.base : node.nodeValue;
          if (!ZH_CHAR_RE.test(checkStr)) return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    let node;
    while ((node = walker.nextNode())) {
      const cur = node.nodeValue;
      let entry = origText.get(node);
      if (!entry || (cur !== entry.last && cur !== entry.base)) {
        entry = { base: cur, last: cur };
        origText.set(node, entry);
      }
      const base = entry.base;
      const trimmedBase = base.trim();
      let next;
      if (lang === "zh-CN") {
        next = base;
      } else if (trimmedBase === "页") {
        const unit = pageUnitForLang(lang);
        next = unit ? base.replace("页", unit) : "";
      } else {
        next = translateText(base, lang);
      }
      entry.last = next;
      if (cur !== next) {
        node.nodeValue = next;
      }
    }

    // 2. Attributes (placeholder, title, aria-label)
    const els = root.querySelectorAll ? root.querySelectorAll("[placeholder],[title],[aria-label]") : [];
    for (let i = 0; i < els.length; i++) {
      const el = els[i];
      if (isSkippedNode(el, true)) continue;
      let saved = origAttrs.get(el);
      if (!saved) {
        saved = {};
        origAttrs.set(el, saved);
      }
      for (let j = 0; j < ATTRS.length; j++) {
        const attr = ATTRS[j];
        if (!el.hasAttribute(attr)) continue;
        const curVal = el.getAttribute(attr);
        let entry = saved[attr];
        if (!entry || (curVal !== entry.last && curVal !== entry.base)) {
          entry = { base: curVal, last: curVal };
          saved[attr] = entry;
        }
        const nextVal = lang === "zh-CN" ? entry.base : translateText(entry.base, lang);
        entry.last = nextVal;
        if (curVal !== nextVal) {
          el.setAttribute(attr, nextVal);
        }
      }
    }
  }

  let isApplying = false;
  let applyScheduled = false;
  function scheduleApply() {
    if (applyScheduled) return;
    applyScheduled = true;
    queueMicrotask(() => {
      applyScheduled = false;
      applyAll();
    });
  }

  function syncSelectors() {
    const selects = document.querySelectorAll(".ui-lang-select");
    for (let i = 0; i < selects.length; i++) {
      if (selects[i].value !== currentLang) {
        selects[i].value = currentLang;
      }
    }
  }

  let origDocTitle = "";
  function applyAll() {
    if (isApplying) return;
    isApplying = true;
    try {
      document.documentElement.lang = currentLang;
      syncDir();
      if (!origDocTitle && document.title) origDocTitle = document.title;
      if (origDocTitle) {
        document.title = currentLang === "zh-CN" ? origDocTitle : translateText(origDocTitle, currentLang);
      }
      if (document.body) {
        applyToTree(document.body);
      }
      syncSelectors();
    } finally {
      isApplying = false;
    }
  }

  function setLang(lang) {
    if (!SUPPORTED_CODES.has(lang)) return;
    currentLang = lang;
    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch (_) {}
    if (lang !== "zh-CN" && !LOADED_DICTS.has(lang)) {
      loadLangDict(lang).then(() => {
        if (currentLang === lang) {
          applyAll();
          window.dispatchEvent(new CustomEvent("moltskin:langchange", { detail: { lang } }));
        }
      });
    }
    applyAll();
    window.dispatchEvent(new CustomEvent("moltskin:langchange", { detail: { lang } }));
  }

  const MODE_STORAGE_KEY = "moltskin_ui_mode";
  const ACCENT_STORAGE_KEY = "moltskin_ui_accent";
  const FONT_STORAGE_KEY = "moltskin_ui_font";
  const FONTSIZE_STORAGE_KEY = "moltskin_ui_font_size";
  const MODES = new Set(["light", "dark"]);
  const ACCENTS = new Set(["blue", "emerald", "violet", "amber", "rose", "slate"]);
  const FONTS = new Set(["sans", "system", "serif", "mono"]);
  const FONTSIZES = new Set(["sm", "md", "lg"]);

  let currentMode = "light";
  let currentAccent = "blue";
  let currentFont = "sans";
  let currentFontSize = "md";
  try {
    const legacy = localStorage.getItem("moltskin_ui_theme");
    const savedMode = localStorage.getItem(MODE_STORAGE_KEY);
    const savedAccent = localStorage.getItem(ACCENT_STORAGE_KEY);
    const savedFont = localStorage.getItem(FONT_STORAGE_KEY);
    const savedSize = localStorage.getItem(FONTSIZE_STORAGE_KEY);
    if (savedMode && MODES.has(savedMode)) currentMode = savedMode;
    else if (legacy === "obsidian") currentMode = "dark";
    if (savedAccent && ACCENTS.has(savedAccent)) currentAccent = savedAccent;
    else if (legacy && ACCENTS.has(legacy)) currentAccent = legacy;
    if (savedFont && FONTS.has(savedFont)) currentFont = savedFont;
    if (savedSize && FONTSIZES.has(savedSize)) currentFontSize = savedSize;
  } catch (_) {}

  function syncToggleButtons(attr, value) {
    const btns = document.querySelectorAll(`[${attr}]`);
    for (let i = 0; i < btns.length; i++) {
      const isActive = btns[i].getAttribute(attr) === value;
      btns[i].classList.toggle("active", isActive);
      btns[i].setAttribute("aria-checked", isActive ? "true" : "false");
    }
  }

  function applyAppearance() {
    if (currentMode === "dark") {
      document.documentElement.setAttribute("data-mode", "dark");
    } else {
      document.documentElement.removeAttribute("data-mode");
    }
    if (currentAccent === "blue") {
      document.documentElement.removeAttribute("data-accent");
    } else {
      document.documentElement.setAttribute("data-accent", currentAccent);
    }
    if (currentFont === "sans") {
      document.documentElement.removeAttribute("data-font");
    } else {
      document.documentElement.setAttribute("data-font", currentFont);
    }
    if (currentFontSize === "md") {
      document.documentElement.removeAttribute("data-font-size");
    } else {
      document.documentElement.setAttribute("data-font-size", currentFontSize);
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", currentMode === "dark" ? "#0f141c" : "#f5f7fb");
    syncToggleButtons("data-mode-choice", currentMode);
    syncToggleButtons("data-accent-choice", currentAccent);
    syncToggleButtons("data-font-choice", currentFont);
    syncToggleButtons("data-fontsize-choice", currentFontSize);
  }

  function setMode(mode) {
    if (!MODES.has(mode)) return;
    currentMode = mode;
    try { localStorage.setItem(MODE_STORAGE_KEY, mode); } catch (_) {}
    applyAppearance();
  }

  function setAccent(accent) {
    if (!ACCENTS.has(accent)) return;
    currentAccent = accent;
    try { localStorage.setItem(ACCENT_STORAGE_KEY, accent); } catch (_) {}
    applyAppearance();
  }

  function setFont(font) {
    if (!FONTS.has(font)) return;
    currentFont = font;
    try { localStorage.setItem(FONT_STORAGE_KEY, font); } catch (_) {}
    applyAppearance();
  }

  function setFontSize(size) {
    if (!FONTSIZES.has(size)) return;
    currentFontSize = size;
    try { localStorage.setItem(FONTSIZE_STORAGE_KEY, size); } catch (_) {}
    applyAppearance();
  }

  function fmtNum(n) {
    const v = Number(n || 0);
    if (v >= 1000000) return (v / 1000000).toFixed(2).replace(/\.?0+$/, "") + "M";
    if (v >= 10000) return (v / 1000).toFixed(1).replace(/\.0$/, "") + "K";
    return v.toLocaleString();
  }

  const CX_COLORS = ["#4f8ff7", "#f59e0b", "#22c55e", "#ec4899", "#a855f7", "#14b8a6"];
  let usageDays = 7;
  let winGroup = "profile";
  let tokGroup = "model";

  const USAGE_LABELS_MAP = {
    "zh-CN": {
      today: "今日", input: "输入 Token", output: "输出 Token", calls: "次调用",
      running: "运行中", launches: "次", updatedPrefix: "更新于",
      winSub: "查看一段时间内各环境的启动频次与分布。",
      noData: "该时间段暂无记录", totalUnit: "总计",
    },
    "zh-TW": {
      today: "今日", input: "輸入 Token", output: "輸出 Token", calls: "次呼叫",
      running: "執行中", launches: "次", updatedPrefix: "更新於",
      winSub: "檢視一段時間內各環境的啟動頻次與分佈。",
      noData: "該時間段暫無記錄", totalUnit: "總計",
    },
    en: {
      today: "Today", input: "Input Tokens", output: "Output Tokens", calls: "calls",
      running: "Active", launches: "runs", updatedPrefix: "Updated",
      winSub: "Track browser profile launches and distribution over time.",
      noData: "No activity in this range", totalUnit: "Total",
    },
    ja: {
      today: "本日", input: "入力トークン", output: "出力トークン", calls: "回",
      running: "起動中", launches: "回", updatedPrefix: "更新",
      winSub: "期間ごとのプロファイル起動回数と分布を確認できます。",
      noData: "この期間の記録なし", totalUnit: "合計",
    },
    ko: {
      today: "오늘", input: "입력 토큰", output: "출력 토큰", calls: "회 호출",
      running: "실행 중", launches: "회", updatedPrefix: "업데이트",
      winSub: "기간별 브라우저 프로필 실행 빈도와 분포를 확인합니다.",
      noData: "이 기간에 기록이 없습니다", totalUnit: "합계",
    },
    ru: {
      today: "Сегодня", input: "Вход. токены", output: "Выход. токены", calls: "вызовов",
      running: "Активно", launches: "зап.", updatedPrefix: "Обновлено",
      winSub: "Частота запусков и распределение профилей за период.",
      noData: "Нет активности за выбранный период", totalUnit: "Всего",
    },
    pt: {
      today: "Hoje", input: "Tokens entrada", output: "Tokens saída", calls: "chamadas",
      running: "Ativas", launches: "usos", updatedPrefix: "Atualizado",
      winSub: "Veja os lançamentos e a distribuição de ambientes ao longo do tempo.",
      noData: "Sem atividade neste período", totalUnit: "Total",
    },
    vi: {
      today: "Hôm nay", input: "Token đầu vào", output: "Token đầu ra", calls: "lượt gọi",
      running: "Đang chạy", launches: "lần", updatedPrefix: "Cập nhật",
      winSub: "Theo dõi tần suất mở và phân bổ hồ sơ trình duyệt theo thời gian.",
      noData: "Chưa có hoạt động trong khoảng thời gian này", totalUnit: "Tổng",
    },
    de: {
      today: "Heute", input: "Eingabe-Tokens", output: "Ausgabe-Tokens", calls: "Aufrufe",
      running: "Aktiv", launches: "Starts", updatedPrefix: "Aktualisiert",
      winSub: "Profilstarts und Verteilung im Zeitverlauf verfolgen.",
      noData: "Keine Aktivität in diesem Zeitraum", totalUnit: "Gesamt",
    },
    es: {
      today: "Hoy", input: "Tokens entrada", output: "Tokens salida", calls: "llamadas",
      running: "Activas", launches: "usos", updatedPrefix: "Actualizado",
      winSub: "Consulta los inicios y la distribución de entornos en el tiempo.",
      noData: "Sin actividad en este periodo", totalUnit: "Total",
    },
    fr: {
      today: "Aujourd'hui", input: "Tokens entrée", output: "Tokens sortie", calls: "appels",
      running: "Actives", launches: "fois", updatedPrefix: "Mis à jour",
      winSub: "Consultez les lancements et la répartition des profils sur la période.",
      noData: "Aucune activité sur cette période", totalUnit: "Total",
    },
    tr: {
      today: "Bugün", input: "Giriş Token", output: "Çıkış Token", calls: "çağrı",
      running: "Aktif", launches: "açılış", updatedPrefix: "Güncellendi",
      winSub: "Zaman içinde tarayıcı profili açılışlarını ve dağılımını izleyin.",
      noData: "Bu dönemde etkinlik yok", totalUnit: "Toplam",
    },
    id: {
      today: "Hari ini", input: "Token Masuk", output: "Token Keluar", calls: "panggilan",
      running: "Aktif", launches: "kali", updatedPrefix: "Diperbarui",
      winSub: "Pantau frekuensi peluncuran dan distribusi profil dari waktu ke waktu.",
      noData: "Tidak ada aktivitas pada periode ini", totalUnit: "Total",
    },
    fa: {
      today: "امروز", input: "توکن ورودی", output: "توکن خروجی", calls: "فراخوانی",
      running: "فعال", launches: "اجرا", updatedPrefix: "بروزرسانی",
      winSub: "بررسی تعداد اجرا و توزیع پروفایل‌های مرورگر در بازه زمانی.",
      noData: "بدون فعالیت در این بازه", totalUnit: "مجموع",
    },
    ar: {
      today: "اليوم", input: "رموز الإدخال", output: "رموز الإخراج", calls: "نداء",
      running: "نشط", launches: "تشغيل", updatedPrefix: "محدّث",
      winSub: "تتبع مرات تشغيل ملفات المتصفح وتوزيعها عبر الزمن.",
      noData: "لا يوجد نشاط في هذه الفترة", totalUnit: "الإجمالي",
    },
    th: {
      today: "วันนี้", input: "โทเค็นขาเข้า", output: "โทเค็นขาออก", calls: "ครั้ง",
      running: "ทำงานอยู่", launches: "ครั้ง", updatedPrefix: "อัปเดต",
      winSub: "ติดตามจำนวนการเปิดโปรไฟล์เบราว์เซอร์และการกระจายตามช่วงเวลา",
      noData: "ไม่มีกิจกรรมในช่วงเวลานี้", totalUnit: "รวม",
    },
    uk: {
      today: "Сьогодні", input: "Вхідні токени", output: "Вихідні токени", calls: "викликів",
      running: "Активно", launches: "зап.", updatedPrefix: "Оновлено",
      winSub: "Частота запусків і розподіл профілів за вибраний період.",
      noData: "Немає активності за цей період", totalUnit: "Всього",
    },
    hi: {
      today: "आज", input: "इनपुट टोकन", output: "आउटपुट टोकन", calls: "कॉल",
      running: "सक्रिय", launches: "बार", updatedPrefix: "अपडेट",
      winSub: "समय के साथ ब्राउज़र प्रोफ़ाइल लॉन्च और वितरण देखें।",
      noData: "इस अवधि में कोई गतिविधि नहीं", totalUnit: "कुल",
    },
    pl: {
      today: "Dziś", input: "Tokeny wej.", output: "Tokeny wyj.", calls: "wywołań",
      running: "Aktywne", launches: "uruch.", updatedPrefix: "Zaktualizowano",
      winSub: "Śledź uruchomienia i rozkład profili przeglądarki w czasie.",
      noData: "Brak aktywności w tym okresie", totalUnit: "Suma",
    },
    it: {
      today: "Oggi", input: "Token input", output: "Token output", calls: "chiamate",
      running: "Attive", launches: "avvii", updatedPrefix: "Aggiornato",
      winSub: "Monitora gli avvii e la distribuzione dei profili nel tempo.",
      noData: "Nessuna attività in questo periodo", totalUnit: "Totale",
    },
  };

  function usageLabels() {
    return USAGE_LABELS_MAP[currentLang] || USAGE_LABELS_MAP["zh-CN"];
  }

  const MONTH_NAMES = {
    en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    es: ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
    fr: ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
    pt: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
    ru: ["янв.", "февр.", "мар.", "апр.", "мая", "июн.", "июл.", "авг.", "сент.", "окт.", "нояб.", "дек."],
    de: ["Jan.", "Feb.", "Mär.", "Apr.", "Mai", "Jun.", "Jul.", "Aug.", "Sep.", "Okt.", "Nov.", "Dez."],
    tr: ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"],
    id: ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"],
    uk: ["січ.", "лют.", "бер.", "квіт.", "трав.", "черв.", "лип.", "серп.", "вер.", "жовт.", "лист.", "груд."],
    pl: ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"],
    it: ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"],
    th: ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."],
    hi: ["जन", "फ़र", "मार्च", "अप्रैल", "मई", "जून", "जुल", "अग", "सित", "अक्टू", "नव", "दिस"],
  };

  function fmtShortDate(isoDate) {
    if (!isoDate || isoDate.length < 10) return isoDate || "";
    const m = parseInt(isoDate.slice(5, 7), 10);
    const d = parseInt(isoDate.slice(8, 10), 10);
    if (currentLang === "zh-CN" || currentLang === "zh-TW" || currentLang === "ja") return `${m}月${d}日`;
    if (currentLang === "ko") return `${m}월 ${d}일`;
    if (currentLang === "vi" || currentLang === "fa" || currentLang === "ar") return `${m}/${d}`;
    const arr = MONTH_NAMES[currentLang];
    if (arr) {
      return currentLang === "en" ? `${arr[Math.max(0, m - 1)]} ${d}` : `${d} ${arr[Math.max(0, m - 1)]}`;
    }
    return `${MONTH_NAMES.en[Math.max(0, m - 1)]} ${d}`;
  }

  function fmtSlashDate(isoDate) {
    if (!isoDate || isoDate.length < 10) return isoDate || "";
    return `${isoDate.slice(0, 4)}/${parseInt(isoDate.slice(5, 7), 10)}/${parseInt(isoDate.slice(8, 10), 10)}`;
  }

  function fmtUpdatedUtc(isoTs) {
    if (!isoTs || isoTs.length < 16) return "";
    return `${fmtShortDate(isoTs.slice(0, 10))} UTC ${isoTs.slice(11, 16)}`;
  }

  function niceMax(rawMax) {
    if (!rawMax || rawMax <= 0) return 3;
    if (rawMax <= 3) return 3;
    const exp = Math.pow(10, Math.floor(Math.log10(rawMax)));
    const frac = rawMax / exp;
    let nice = 1;
    if (frac <= 1.2) nice = 1.2;
    else if (frac <= 1.5) nice = 1.5;
    else if (frac <= 2) nice = 2;
    else if (frac <= 3) nice = 3;
    else if (frac <= 5) nice = 5;
    else if (frac <= 7.5) nice = 7.5;
    else nice = 10;
    const top = Math.ceil((nice * exp) / 3) * 3;
    return Math.max(3, top);
  }

  function svgEl(tag, attrs) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => el.setAttribute(k, String(attrs[k])));
    }
    return el;
  }

  function showChartTooltip(ttEl, wrapEl, clientX, dateStr, items, unit) {
    if (!ttEl || !wrapEl) return;
    ttEl.textContent = "";
    const dEl = document.createElement("div");
    dEl.className = "cx-tt-date";
    dEl.textContent = fmtShortDate(dateStr);
    ttEl.appendChild(dEl);
    items.forEach((it) => {
      const row = document.createElement("div");
      row.className = "cx-tt-row";
      const nm = document.createElement("span");
      nm.className = "cx-tt-name";
      const dot = document.createElement("span");
      dot.className = "cx-tt-dot";
      dot.style.background = it.color;
      nm.append(dot, document.createTextNode(it.label));
      const val = document.createElement("span");
      val.className = "cx-tt-val";
      val.textContent = unit ? `${fmtNum(it.value)} ${unit}` : fmtNum(it.value);
      row.append(nm, val);
      ttEl.appendChild(row);
    });
    const rect = wrapEl.getBoundingClientRect();
    let left = clientX - rect.left + 14;
    if (left + 185 > rect.width) left = Math.max(8, clientX - rect.left - 190);
    ttEl.style.left = `${left}px`;
    ttEl.classList.add("show");
  }

  function renderStackedBarChart(svg, ttEl, wrapEl, dates, series, unit, totalLabel) {
    if (!svg) return;
    svg.textContent = "";
    const W = 760, H = 176, padL = 38, padR = 14, padT = 12, padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const n = Math.max(1, dates.length);

    const dayTotals = dates.map((_, i) => series.reduce((s, ser) => s + Number((ser.values || [])[i] || 0), 0));
    const maxVal = niceMax(Math.max(0, ...dayTotals));

    for (let t = 0; t <= 3; t++) {
      const v = Math.round((maxVal * t) / 3);
      const y = padT + plotH - (plotH * t) / 3;
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, class: "cx-grid-line" }));
      const txt = svgEl("text", { x: padL - 8, y: y + 4, "text-anchor": "end", class: "cx-axis-text" });
      txt.textContent = fmtNum(v);
      svg.appendChild(txt);
    }

    const slotW = plotW / n;
    const barW = Math.max(8, Math.min(n > 10 ? 14 : 32, slotW * 0.56));

    dates.forEach((d, i) => {
      const cx = padL + slotW * (i + 0.5);
      const bx = cx - barW / 2;

      const band = svgEl("rect", { x: padL + slotW * i, y: padT, width: slotW, height: plotH, class: "cx-hover-band" });
      const activeItems = series
        .map((ser, si) => ({ label: ser.label, color: CX_COLORS[si % CX_COLORS.length], value: Number((ser.values || [])[i] || 0) }))
        .filter((x) => x.value > 0);
      band.addEventListener("mousemove", (ev) => {
        const list = activeItems.length ? activeItems : [{ label: unit || totalLabel || "Total", color: CX_COLORS[0], value: 0 }];
        showChartTooltip(ttEl, wrapEl, ev.clientX, d, list, unit);
      });
      band.addEventListener("mouseleave", () => { if (ttEl) ttEl.classList.remove("show"); });
      svg.appendChild(band);

      let accH = 0;
      const nonZero = series
        .map((ser, si) => ({ val: Number((ser.values || [])[i] || 0), color: CX_COLORS[si % CX_COLORS.length] }))
        .filter((s) => s.val > 0);

      nonZero.forEach((seg, idx) => {
        const segH = Math.max(2, (seg.val / maxVal) * plotH);
        const y = padT + plotH - accH - segH;
        const isTop = idx === nonZero.length - 1;
        svg.appendChild(svgEl("rect", {
          x: bx, y, width: barW, height: Math.max(1.5, segH - (isTop ? 0 : 1)),
          rx: isTop ? 3 : 1, ry: isTop ? 3 : 1,
          fill: seg.color, opacity: "0.88", "pointer-events": "none",
        }));
        accH += segH;
      });
    });

    const tickIndices = n >= 3 ? [0, Math.floor((n - 1) / 2), n - 1] : [0, n - 1];
    tickIndices.forEach((idx, pos) => {
      const x = padL + slotW * (idx + 0.5);
      const anchor = pos === 0 ? "start" : (pos === tickIndices.length - 1 ? "end" : "middle");
      const tx = pos === 0 ? padL : (pos === tickIndices.length - 1 ? W - padR : x);
      const txt = svgEl("text", { x: tx, y: H - 6, "text-anchor": anchor, class: "cx-axis-text" });
      txt.textContent = fmtShortDate(dates[idx]);
      svg.appendChild(txt);
    });
  }

  function renderMultiLineChart(svg, ttEl, wrapEl, dates, series) {
    if (!svg) return;
    svg.textContent = "";
    const W = 760, H = 176, padL = 38, padR = 14, padT = 12, padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const n = Math.max(1, dates.length);

    let rawMax = 0;
    series.forEach((ser) => {
      (ser.values || []).forEach((v) => { if (Number(v || 0) > rawMax) rawMax = Number(v || 0); });
    });
    const maxVal = niceMax(rawMax);

    for (let t = 0; t <= 3; t++) {
      const v = Math.round((maxVal * t) / 3);
      const y = padT + plotH - (plotH * t) / 3;
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, class: "cx-grid-line" }));
      const txt = svgEl("text", { x: padL - 8, y: y + 4, "text-anchor": "end", class: "cx-axis-text" });
      txt.textContent = fmtNum(v);
      svg.appendChild(txt);
    }

    const xAt = (i) => (n <= 1 ? padL + plotW / 2 : padL + (plotW * i) / (n - 1));
    const yAt = (v) => padT + plotH - (Math.min(maxVal, Math.max(0, Number(v || 0))) / maxVal) * plotH;

    series.forEach((ser, si) => {
      const color = CX_COLORS[si % CX_COLORS.length];
      const pts = dates.map((_, i) => `${xAt(i).toFixed(1)},${yAt((ser.values || [])[i] || 0).toFixed(1)}`).join(" ");
      svg.appendChild(svgEl("polyline", {
        points: pts, fill: "none", stroke: color, "stroke-width": "2",
        "stroke-linejoin": "round", "stroke-linecap": "round", "pointer-events": "none",
      }));
    });

    const crosshair = svgEl("line", {
      x1: 0, y1: padT, x2: 0, y2: padT + plotH,
      stroke: "var(--border)", "stroke-width": "1", "stroke-dasharray": "3 3",
      opacity: "0", "pointer-events": "none",
    });
    svg.appendChild(crosshair);

    const slotW = plotW / n;
    dates.forEach((d, i) => {
      const cx = xAt(i);
      const bandX = i === 0 ? padL : cx - slotW / 2;
      const bandW = i === 0 || i === n - 1 ? slotW / 2 : slotW;
      const band = svgEl("rect", { x: bandX, y: padT, width: Math.max(6, bandW), height: plotH, class: "cx-hover-band" });
      band.addEventListener("mousemove", (ev) => {
        crosshair.setAttribute("x1", cx);
        crosshair.setAttribute("x2", cx);
        crosshair.setAttribute("opacity", "1");
        const items = series.map((ser, si) => ({
          label: ser.label, color: CX_COLORS[si % CX_COLORS.length], value: Number((ser.values || [])[i] || 0),
        }));
        showChartTooltip(ttEl, wrapEl, ev.clientX, d, items, "");
      });
      band.addEventListener("mouseleave", () => {
        crosshair.setAttribute("opacity", "0");
        if (ttEl) ttEl.classList.remove("show");
      });
      svg.appendChild(band);
    });

    const tickIndices = n >= 3 ? [0, Math.floor((n - 1) / 2), n - 1] : [0, n - 1];
    tickIndices.forEach((idx, pos) => {
      const anchor = pos === 0 ? "start" : (pos === tickIndices.length - 1 ? "end" : "middle");
      const tx = pos === 0 ? padL : (pos === tickIndices.length - 1 ? W - padR : xAt(idx));
      const txt = svgEl("text", { x: tx, y: H - 6, "text-anchor": anchor, class: "cx-axis-text" });
      txt.textContent = fmtShortDate(dates[idx]);
      svg.appendChild(txt);
    });
  }

  function syncUsageToggleUI() {
    document.querySelectorAll("[data-usage-days]").forEach((b) => {
      b.classList.toggle("active", Number(b.getAttribute("data-usage-days")) === usageDays);
    });
    document.querySelectorAll("[data-win-group]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-win-group") === winGroup);
    });
    document.querySelectorAll("[data-tok-group]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-tok-group") === tokGroup);
    });
  }

  let lastUsageData = null;
  function renderUsageSummary(data) {
    if (!data) return;
    lastUsageData = data;
    syncUsageToggleUI();
    const L = usageLabels();
    const dates = data.dates || [];
    const setEl = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };

    const win = data.windows || {};
    const wRange = Number(win.range_total != null ? win.range_total : win.total_launches || 0);
    const wToday = Number(win.today_launches || 0);
    const wLimit = Math.max(1, Number(win.daily_limit || 20000));
    const wRun = Number(win.running_count || 0);

    const upd = fmtUpdatedUtc(data.updated_at || "");
    setEl("usageWinSubtitle", upd ? `${L.winSub} ${L.updatedPrefix} ${upd}` : L.winSub);
    setEl("usageWinTotal", fmtNum(wRange));
    setEl("usageWinToday", `${L.today} ${fmtNum(wToday)} / ${fmtNum(wLimit)}`);
    if (dates.length >= 2) {
      setEl("usageDateRange", `${fmtSlashDate(dates[0])} – ${fmtSlashDate(dates[dates.length - 1])}`);
    }

    const runEl = document.getElementById("usageWinRunning");
    if (runEl) {
      runEl.textContent = "";
      runEl.classList.toggle("live", wRun > 0);
      if (wRun > 0) {
        const dot = document.createElement("span");
        dot.className = "cx-live-dot";
        runEl.appendChild(dot);
      }
      runEl.appendChild(document.createTextNode(`${L.running} ${wRun}`));
    }

    const rawWinSeries = winGroup === "platform" ? (win.daily_by_platform || []) : (win.daily_by_profile || []);
    const winSeries = rawWinSeries.map((s) => ({ ...s, label: translateText(String(s.label || ""), currentLang) }));
    renderStackedBarChart(
      document.getElementById("usageWinChart"),
      document.getElementById("usageWinTooltip"),
      document.getElementById("usageWinChartWrap"),
      dates,
      winSeries,
      L.launches,
      L.totalUnit,
    );

    const bdEl = document.getElementById("usageWinBreakdown");
    if (bdEl) {
      bdEl.textContent = "";
      if (!winSeries.length) {
        const empty = document.createElement("div");
        empty.className = "cx-kpi-meta";
        empty.textContent = L.noData;
        bdEl.appendChild(empty);
      } else {
        const sumAll = Math.max(1, winSeries.reduce((s, it) => s + Number(it.total || 0), 0));
        winSeries.forEach((it, idx) => {
          const pct = (Number(it.total || 0) / sumAll) * 100;
          const pctStr = pct > 0 && pct < 0.1 ? "<0.1%" : `${pct.toFixed(1).replace(/\.0$/, "")}%`;
          const cell = document.createElement("div");
          cell.className = "cx-bd-item";
          const bar = document.createElement("div");
          bar.className = "cx-bd-bar";
          bar.style.background = CX_COLORS[idx % CX_COLORS.length];
          const body = document.createElement("div");
          body.className = "cx-bd-body";
          const nm = document.createElement("div");
          nm.className = "cx-bd-name";
          nm.textContent = it.label;
          nm.title = it.label;
          const val = document.createElement("div");
          val.className = "cx-bd-val";
          val.textContent = pctStr;
          const sub = document.createElement("span");
          sub.className = "cx-bd-sub";
          sub.textContent = `${fmtNum(it.total)} ${L.launches}`;
          val.appendChild(sub);
          body.append(nm, val);
          cell.append(bar, body);
          bdEl.appendChild(cell);
        });
      }
    }

    const tok = data.tokens || {};
    const tot = tok.total || { input: 0, output: 0, total: 0, calls: 0 };
    const day = tok.today || { input: 0, output: 0, total: 0, calls: 0 };
    const tRange = Number(tok.range_total != null ? tok.range_total : tot.total || 0);

    setEl("usageTokensTotal", fmtNum(tRange));
    setEl("usageTokensMeta", `${fmtNum(tot.calls)} ${L.calls} · ${L.today} ${fmtNum(day.total)}`);

    const rawModels = tok.daily_by_model || [];
    const ioSeries = (tok.daily_io || [
      { key: "input", label: L.input, total: 0, values: dates.map(() => 0) },
      { key: "output", label: L.output, total: 0, values: dates.map(() => 0) },
    ]).map((s) => ({
      ...s,
      label: s.key === "input" ? L.input : (s.key === "output" ? L.output : s.label),
    }));
    const tokSeries = ((tokGroup === "model" && rawModels.length) ? rawModels : ioSeries).map((s) => ({
      ...s,
      label: translateText(String(s.label || ""), currentLang),
    }));

    renderMultiLineChart(
      document.getElementById("usageTokChart"),
      document.getElementById("usageTokTooltip"),
      document.getElementById("usageTokChartWrap"),
      dates,
      tokSeries,
    );

    const legEl = document.getElementById("usageTokLegend");
    if (legEl) {
      legEl.textContent = "";
      tokSeries.forEach((ser, idx) => {
        const item = document.createElement("span");
        item.className = "cx-leg-item";
        const dot = document.createElement("span");
        dot.className = "cx-leg-dot";
        dot.style.background = CX_COLORS[idx % CX_COLORS.length];
        const val = document.createElement("span");
        val.className = "cx-leg-val";
        val.textContent = fmtNum(ser.total || 0);
        item.append(dot, document.createTextNode(ser.label), val);
        legEl.appendChild(item);
      });
    }
  }

  async function loadUsageSummary() {
    const token = window.__MOLTSKIN_API_TOKEN__ || "";
    const btn = document.getElementById("usageRefreshBtn");
    if (btn) btn.classList.add("spinning");
    try {
      const resp = await fetch(`/api/v1/usage/summary?days=${usageDays}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) return;
      const body = await resp.json();
      if (body && body.data) renderUsageSummary(body.data);
    } catch (_) {
    } finally {
      if (btn) setTimeout(() => btn.classList.remove("spinning"), 320);
    }
  }

  async function resetUsageTokens() {
    const token = window.__MOLTSKIN_API_TOKEN__ || "";
    try {
      const resp = await fetch("/api/v1/usage/reset-tokens", {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (resp.ok) loadUsageSummary();
    } catch (_) {}
  }

  applyAppearance();

  function init() {
    applyAppearance();
    if (currentLang !== "zh-CN" && !LOADED_DICTS.has(currentLang)) {
      loadLangDict(currentLang).then(() => {
        applyAll();
        window.dispatchEvent(new CustomEvent("moltskin:langchange", { detail: { lang: currentLang } }));
      });
    }
    applyAll();
    renderUsageSummary(lastUsageData || { dates: [], windows: { daily_limit: 20000 }, tokens: {} });
    loadUsageSummary();
    window.addEventListener("hashchange", () => {
      if ((location.hash || "").includes("settings")) loadUsageSummary();
    });
    window.addEventListener("moltskin:langchange", () => {
      renderUsageSummary(lastUsageData || { dates: [], windows: { daily_limit: 20000 }, tokens: {} });
    });
    document.addEventListener("change", (ev) => {
      const t = ev.target;
      if (t && t.classList && t.classList.contains("ui-lang-select")) {
        setLang(t.value);
      }
    });
    document.addEventListener("click", (ev) => {
      const target = ev.target;
      if (!target || !target.closest) return;
      const modeBtn = target.closest("[data-mode-choice]");
      if (modeBtn) { setMode(modeBtn.getAttribute("data-mode-choice")); return; }
      const accentBtn = target.closest("[data-accent-choice]");
      if (accentBtn) { setAccent(accentBtn.getAttribute("data-accent-choice")); return; }
      const fontBtn = target.closest("[data-font-choice]");
      if (fontBtn) { setFont(fontBtn.getAttribute("data-font-choice")); return; }
      const sizeBtn = target.closest("[data-fontsize-choice]");
      if (sizeBtn) { setFontSize(sizeBtn.getAttribute("data-fontsize-choice")); return; }
      if (target.closest("#usageRefreshBtn")) { loadUsageSummary(); return; }
      if (target.closest("#usageResetTokensBtn")) { resetUsageTokens(); return; }
      const daysBtn = target.closest("[data-usage-days]");
      if (daysBtn) {
        const d = Number(daysBtn.getAttribute("data-usage-days")) === 30 ? 30 : 7;
        if (d !== usageDays) {
          usageDays = d;
          syncUsageToggleUI();
          loadUsageSummary();
        }
        return;
      }
      const winGrpBtn = target.closest("[data-win-group]");
      if (winGrpBtn) {
        winGroup = winGrpBtn.getAttribute("data-win-group") === "platform" ? "platform" : "profile";
        if (lastUsageData) renderUsageSummary(lastUsageData);
        return;
      }
      const tokGrpBtn = target.closest("[data-tok-group]");
      if (tokGrpBtn) {
        tokGroup = tokGrpBtn.getAttribute("data-tok-group") === "io" ? "io" : "model";
        if (lastUsageData) renderUsageSummary(lastUsageData);
        return;
      }
    });

    if (typeof MutationObserver !== "undefined" && document.body) {
      const obs = new MutationObserver(() => {
        if (isApplying || currentLang === "zh-CN") return;
        scheduleApply();
      });
      obs.observe(document.body, {
        childList: true,
        subtree: true,
        characterData: true,
        attributes: true,
        attributeFilter: ATTRS,
      });
    }
  }

  window.MoltskinI18n = {
    LANGUAGES: SUPPORTED,
    getLang: () => currentLang,
    isRtl: (langOverride) => RTL_LANGS.has(langOverride || currentLang),
    setLang,
    loadLang: loadLangDict,
    _registerDict: registerLangDict,
    t: (text, langOverride) => translateText(text, langOverride || currentLang),
    apply: applyAll,
  };
  window.MoltskinAppearance = {
    getMode: () => currentMode,
    setMode,
    getAccent: () => currentAccent,
    setAccent,
    getFont: () => currentFont,
    setFont,
    getFontSize: () => currentFontSize,
    setFontSize,
    refreshUsage: loadUsageSummary,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
