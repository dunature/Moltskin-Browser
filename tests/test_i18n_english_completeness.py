"""Regression tests ensuring 100% UI localization coverage across all 13 supported languages."""

from __future__ import annotations

import html
import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"
ZH_RE = re.compile(r"[\u4e00-\u9fff]")
SIMP_ONLY_RE = re.compile(
    r"[们这没为进开关设浏览账态页缓唤驻软户绑检测选择删编辑复粘贴导录码钥盘执创暂无败错误试联网级统计详预规则权调]"
)
NON_CJK_LANGS = ("en", "ko", "ru", "pt", "vi", "de", "es", "fr", "tr", "id")
ALL_NON_ZH_CN = ("zh-TW", "en", "ja", "ko", "ru", "pt", "vi", "de", "es", "fr", "tr", "id")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required to evaluate web/i18n.js")
def test_i18n_13langs_cover_all_static_html_and_dynamic_patterns():
    i18n_path = WEB_DIR / "i18n.js"
    index_path = WEB_DIR / "index.html"

    # 1. JavaScript syntax check
    subprocess.run(["node", "--check", str(i18n_path)], check=True)

    # 2. Verify #sUiLang includes all 13 languages
    raw_html = index_path.read_text(encoding="utf-8")
    m_sel = re.search(r'<select[^>]*id="sUiLang"[^>]*>([\s\S]*?)</select>', raw_html)
    assert m_sel is not None
    opt_vals = re.findall(r'<option\s+value="([^"]+)"', m_sel.group(1))
    for required_lang in ("zh-CN", *ALL_NON_ZH_CN):
        assert required_lang in opt_vals, f"Missing {required_lang} in #sUiLang"

    # 3. Extract static HTML text nodes and translatable attributes from web/index.html
    html_without_scripts = re.sub(r"<(script|style)\b[^>]*>[\s\S]*?</\1>", "", raw_html, flags=re.I)

    static_strings: set[str] = set()
    native_lang_labels = {"简体中文", "繁體中文", "日本語", "한국어"}

    for m in re.finditer(r">([^<>]+)<", html_without_scripts):
        val = html.unescape(re.sub(r"\s+", " ", m.group(1)).strip())
        if val and val != "页" and val not in native_lang_labels and ZH_RE.search(val):
            static_strings.add(val)

    for m in re.finditer(r'(?:placeholder|title|aria-label)\s*=\s*"([^"]+)"', html_without_scripts):
        val = html.unescape(m.group(1)).strip()
        if val and ZH_RE.search(val):
            static_strings.add(val)

    dynamic_samples = [
        "系统网络 · 日本(JP) · 103.76.86.13",
        "系统网络（当前出口：103.76.86.13 · 日本(JP) · Asia/Tokyo）",
        "🇯🇵 系统网络(JP)",
        "覆盖 3 / 12 窗",
        "2 / 4 家已绑代理 IP",
        "3 / 4 家开启安全起始页",
        "2 家 2FA · 18 条 Cookie",
        "余量 188",
        "40% 负载",
        "唤醒",
        "休眠",
        "粉丝",
        "https://用户名:密码@主机:端口",
        "socks5://主机:端口",
        "主机:端口:用户名:密码",
        "#1 TikTok · 短视频主号",
        "23 小时前",
    ]
    all_inputs = sorted(static_strings | set(dynamic_samples))

    node_script = """
const fs = require("fs");
const vm = require("vm");
const inputs = JSON.parse(fs.readFileSync(0, "utf8"));
const langs = ["zh-TW", "en", "ja", "ko", "ru", "pt", "vi", "de", "es", "fr", "tr", "id"];
const sandbox = {
  window: { addEventListener(){}, dispatchEvent(){} },
  document: {
    readyState: "loading",
    documentElement: { lang: "en", setAttribute(){}, removeAttribute(){} },
    addEventListener(){},
    querySelector(){ return null; },
    querySelectorAll(){ return []; },
  },
  localStorage: { getItem(){ return "en"; }, setItem(){} },
  CustomEvent: function(n, o){ this.type = n; this.detail = o && o.detail; },
  NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
  queueMicrotask,
  fetch: async () => ({ ok: false }),
  setTimeout,
  Intl,
};
sandbox.window.window = sandbox.window;
sandbox.window.document = sandbox.document;
sandbox.window.localStorage = sandbox.localStorage;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), sandbox);
const t = sandbox.window.MoltskinI18n.t;
const out = {};
for (const lang of langs) {
  out[lang] = inputs.map((s) => [s, t(s, lang)]);
}
process.stdout.write(JSON.stringify(out));
"""
    proc = subprocess.run(
        ["node", "-e", node_script, str(i18n_path)],
        input=json.dumps(all_inputs, ensure_ascii=False),
        text=True,
        capture_output=True,
        check=True,
    )
    results = json.loads(proc.stdout)

    for lang in NON_CJK_LANGS:
        leaks = [(src, tr) for src, tr in results[lang] if ZH_RE.search(tr)]
        assert leaks == [], f"[{lang}] Untranslated CJK strings: {leaks[:10]}"

    ja_leaks = [(src, tr) for src, tr in results["ja"] if SIMP_ONLY_RE.search(tr)]
    assert ja_leaks == [], f"[ja] Residual Simplified Chinese chars: {ja_leaks[:10]}"

    tw_leaks = [(src, tr) for src, tr in results["zh-TW"] if SIMP_ONLY_RE.search(tr)]
    assert tw_leaks == [], f"[zh-TW] Residual Simplified Chinese chars: {tw_leaks[:10]}"
