"""Regression tests ensuring 100% English UI translation coverage in web/i18n.js."""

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


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required to evaluate web/i18n.js")
def test_i18n_english_mode_covers_all_static_html_and_dynamic_patterns():
    i18n_path = WEB_DIR / "i18n.js"
    index_path = WEB_DIR / "index.html"

    # 1. JavaScript syntax check
    subprocess.run(["node", "--check", str(i18n_path)], check=True)

    # 2. Extract static HTML text nodes and translatable attributes from web/index.html
    raw_html = index_path.read_text(encoding="utf-8")
    html_without_scripts = re.sub(r"<(script|style)\b[^>]*>[\s\S]*?</\1>", "", raw_html, flags=re.I)

    static_strings: set[str] = set()
    native_lang_labels = {"简体中文", "日本語"}

    for m in re.finditer(r">([^<>]+)<", html_without_scripts):
        val = html.unescape(re.sub(r"\s+", " ", m.group(1)).strip())
        if val and val != "页" and val not in native_lang_labels and ZH_RE.search(val):
            static_strings.add(val)

    for m in re.finditer(r'(?:placeholder|title|aria-label)\s*=\s*"([^"]+)"', html_without_scripts):
        val = html.unescape(m.group(1)).strip()
        if val and ZH_RE.search(val):
            static_strings.add(val)

    # Key dynamic runtime expressions across pages & modals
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
const sandbox = {
  window: { addEventListener(){}, dispatchEvent(){} },
  document: {
    readyState: "loading",
    documentElement: { lang: "en", setAttribute(){}, removeAttribute(){} },
    addEventListener(){},
    querySelector(){ return null; },
    querySelectorAll(){ return []; },
  },
  localStorage: { getItem(k){ return k === "moltskin_ui_lang" ? "en" : null; }, setItem(){} },
  CustomEvent: function(n, o){ this.type = n; this.detail = o && o.detail; },
  NodeFilter: { SHOW_TEXT: 4, FILTER_ACCEPT: 1, FILTER_REJECT: 2 },
  requestAnimationFrame(){},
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
const zh = /[\\u4e00-\\u9fff]/;
const untranslated = [];
for (const s of inputs) {
  const out = t(s);
  if (zh.test(out)) untranslated.push({ src: s, out });
}
process.stdout.write(JSON.stringify(untranslated));
"""
    proc = subprocess.run(
        ["node", "-e", node_script, str(i18n_path)],
        input=json.dumps(all_inputs, ensure_ascii=False),
        text=True,
        capture_output=True,
        check=True,
    )
    untranslated = json.loads(proc.stdout)
    assert untranslated == [], f"Untranslated Chinese strings in English mode: {untranslated[:10]}"
