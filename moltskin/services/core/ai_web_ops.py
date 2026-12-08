"""AI Anti-Ban Stable Window Generator & Pre-Launch Guard.

Generates and audits stable, ban-resistant browser environments tailored for high-risk
AI web platforms (Claude, ChatGPT, Gemini, Grok, Perplexity, DeepSeek):
- Native same-host hardware persona (GPU Metal/D3D11 + screen + fonts match real OS)
- Zero-noise Pure Native mode (prevents OpenAI Sentinel PoW degradation & Turnstile loops)
  or subtle Isolated Persona mode (for multi-account matrix on one host)
- Strict WebRTC proxy-only routing (`webrtc_policy='proxy'`, zero LAN/domestic IP leak)
- Automatic proxy Geo/Timezone/Locale alignment (`locale_auto=1`, `geolocation='auto'`)
- Optional Pre-Launch Exit-IP Drift Lock (`ip_lock=1`) blocking bare-IP or jumped-IP launches
"""

from __future__ import annotations

import json
import os
import sqlite3
from typing import Any

from . import chromium_presets, config, db, proxy_checker, secret_store, social_accounts, vault as secret_vault

AI_WEB_GROUP_ID = "grp_preset_ai_web"
AI_WEB_GROUP_NAME = "AI · 防封稳定环境"

AI_WEB_CATALOG: dict[str, dict[str, str]] = {
    "claude": {
        "key": "claude",
        "label": "Claude",
        "icon": "claude",
        "url": "https://claude.ai/new",
        "risk_tag": "严防秒封 · 禁泄真实 IP",
        "summary": "强制 WebRTC 仅走代理阻断真实/局域网 IP 泄露，配合固定住宅 IP 防跳锁与原生真机硬件画像",
    },
    "chatgpt": {
        "key": "chatgpt",
        "label": "ChatGPT",
        "icon": "chatgpt",
        "url": "https://chatgpt.com/",
        "risk_tag": "防 PoW 降智 · 纯净真机",
        "summary": "采用零噪点原生同宿主 GPU 画像避免触发 Sentinel 算力降智，自动对齐出口国家时区与语言",
    },
    "gemini": {
        "key": "gemini",
        "label": "Gemini",
        "icon": "gemini",
        "url": "https://gemini.google.com/app",
        "risk_tag": "防异地二审 · 长效会话",
        "summary": "独立沙箱持久化 Google 登录 Cookie，严格同步代理地区语言与时区避免频繁手机验证码拦截",
    },
    "grok": {
        "key": "grok",
        "label": "Grok",
        "icon": "grok",
        "url": "https://grok.com/",
        "risk_tag": "过人机验证 · 同宿主画像",
        "summary": "消除跨系统字体与着色器伪装破绽，提升 Cloudflare Turnstile 真机信誉度减少循环验证",
    },
    "perplexity": {
        "key": "perplexity",
        "label": "Perplexity",
        "icon": "perplexity",
        "url": "https://www.perplexity.ai/",
        "risk_tag": "低熵稳态 · 独立检索域",
        "summary": "纯净无篡改硬件指纹配合代理出口隔离，保障深度检索长周期在线免重登",
    },
    "deepseek": {
        "key": "deepseek",
        "label": "DeepSeek",
        "icon": "deepseek",
        "url": "https://chat.deepseek.com/",
        "risk_tag": "独立沙箱 · 免频繁重登",
        "summary": "独立存储域与原生硬件环境隔离对话上下文，避免多端混用触发风控验证",
    },
}

AI_WEB_KEYS = tuple(AI_WEB_CATALOG.keys())


def _ensure_ai_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_web_guards (
          profile_id     TEXT PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
          platform       TEXT NOT NULL DEFAULT 'chatgpt',
          fp_mode        TEXT NOT NULL DEFAULT 'pure_native' CHECK (fp_mode IN ('pure_native','isolated_persona')),
          ip_lock        INTEGER NOT NULL DEFAULT 0 CHECK (ip_lock IN (0,1)),
          locked_exit_ip TEXT NOT NULL DEFAULT '',
          hardware_label TEXT NOT NULL DEFAULT '',
          updated_at     TEXT NOT NULL
        )
        """
    )
    # Migrate any rows created under the earlier `ai_web_accounts` table smoothly
    old_tbl = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_web_accounts'"
    ).fetchone()
    if old_tbl is not None:
        conn.execute(
            """
            INSERT OR IGNORE INTO ai_web_guards (profile_id, platform, fp_mode, ip_lock, locked_exit_ip, hardware_label, updated_at)
            SELECT profile_id, platform, 'pure_native', 0, '', '', updated_at FROM ai_web_accounts
            """
        )
        conn.execute("DROP TABLE IF EXISTS ai_web_accounts")
    # Upgrade legacy group name if present
    conn.execute(
        "UPDATE groups SET name = ? WHERE id = ? AND name = 'AI · 网页账号池'",
        (AI_WEB_GROUP_NAME, AI_WEB_GROUP_ID),
    )
    if "PYTEST_CURRENT_TEST" not in os.environ:
        fixed_flag = conn.execute("SELECT value FROM settings WHERE key='ai_starter_locale_fix_v1'").fetchone()
        if not fixed_flag:
            # Repair un-proxied starter AI windows that previously received random fr-FR / ja-JP locales
            conn.execute(
                "UPDATE profiles SET browser_language='zh-CN', browser_timezone='Asia/Shanghai', locale_auto=1 "
                "WHERE proxy_id IS NULL AND social_platform='deepseek' AND browser_language NOT LIKE 'zh%'"
            )
            conn.execute(
                "UPDATE profiles SET browser_language='en-US', browser_timezone='America/Los_Angeles', locale_auto=1 "
                "WHERE proxy_id IS NULL AND social_platform IN ('chatgpt','claude','gemini','grok','perplexity') "
                "AND browser_language NOT LIKE 'en%'"
            )
            # If a platform has only 1 window and was left in noisy mode without multi-account need, normalize to pure_native
            for pk in AI_WEB_KEYS:
                cnt = conn.execute("SELECT COUNT(*) FROM profiles WHERE social_platform=?", (pk,)).fetchone()[0]
                if cnt == 1:
                    conn.execute(
                        "UPDATE profiles SET chromium_canvas_noise=0, chromium_audio_noise=0 WHERE social_platform=?",
                        (pk,),
                    )
                    conn.execute(
                        "UPDATE ai_web_guards SET fp_mode='pure_native' "
                        "WHERE profile_id IN (SELECT id FROM profiles WHERE social_platform=?)",
                        (pk,),
                    )
            conn.execute(
                "INSERT OR REPLACE INTO settings(key, value) VALUES ('ai_starter_locale_fix_v1', 'true')"
            )


def _primary_ai_platform(raw_sp: str, meta_plat: str = "") -> str:
    if meta_plat and meta_plat in AI_WEB_CATALOG:
        return meta_plat
    for k in social_accounts.parse_platforms(raw_sp):
        if k in AI_WEB_CATALOG:
            return k
    return "chatgpt"


def _build_hardened_bundle(
    conn: sqlite3.Connection,
    platform: str,
    fp_mode: str = "pure_native",
    proxy_id: str | None = None,
) -> tuple[dict[str, Any], str]:
    px_country = ""
    px_timezone = ""
    px_exit_ip = ""
    if proxy_id:
        px_row = conn.execute(
            "SELECT country, timezone, exit_ip FROM proxies WHERE id = ?",
            (proxy_id,),
        ).fetchone()
        if px_row is not None:
            px_country = str(px_row["country"] or "").strip()
            px_timezone = str(px_row["timezone"] or "").strip()
            px_exit_ip = str(px_row["exit_ip"] or "").strip()

    preset = chromium_presets.generate_chromium_preset(
        "auto",
        proxy_country=px_country,
        proxy_timezone=px_timezone,
    )
    # Without a bound proxy: DeepSeek defaults to zh-CN/Asia/Shanghai; overseas AI defaults to clean en-US baseline
    # while keeping `locale_auto=1` so binding any proxy auto-syncs locale & timezone at launch.
    lang = str(preset.get("browser_language") or "en-US")
    tz = str(preset.get("browser_timezone") or "America/Los_Angeles")
    if not px_country:
        if platform == "deepseek":
            lang = "zh-CN"
            tz = "Asia/Shanghai"
        else:
            lang = "en-US"
            tz = "America/Los_Angeles"

    use_noise = 1 if fp_mode == "isolated_persona" else 0
    preset["browser_language"] = lang
    preset["browser_timezone"] = tz
    preset["chromium_canvas_noise"] = use_noise
    preset["chromium_audio_noise"] = use_noise
    preset["webrtc_policy"] = "proxy"
    preset["geolocation"] = "auto"
    preset["locale_auto"] = 1
    return preset, px_exit_ip


def _short_hw_label(raw_label: str, raw_webgl: str, raw_plat: str) -> str:
    if raw_label:
        # e.g. 'MacBook Pro 14"/16" (Apple M3 Pro · 11/12核 / 18GB+)' -> 'Apple M3 Pro'
        if "(" in raw_label and "·" in raw_label:
            return raw_label.split("(", 1)[1].split("·", 1)[0].strip()
        return raw_label[:28]
    if raw_webgl and "|" in raw_webgl:
        return raw_webgl.split("|", 1)[0].strip()[:28]
    if raw_plat.startswith("macos"):
        return "macOS 原生真机"
    if raw_plat.startswith("windows"):
        return "Windows 原生真机"
    return "未固定硬件画像"


def _audit_row(
    r: sqlite3.Row,
    plat_key: str,
    shared_ip_peers: list[str],
) -> dict[str, Any]:
    issues: list[str] = []
    score = 0

    webrtc = str(r["webrtc_policy"] or "standard")
    webrtc_ok = webrtc in ("proxy", "disabled")
    if webrtc_ok:
        score += 25
    else:
        issues.append("WebRTC 未锁代理（存在真实/局域网 IP 泄露风险）")

    raw_plat = str(r["chromium_platform"] or "")
    raw_ua = str(r["chromium_user_agent"] or "")
    host_family = chromium_presets.resolve_os_family("auto")
    cross_os = bool(raw_plat and not raw_plat.startswith(host_family))
    persona_ok = bool(raw_plat and raw_ua and not cross_os)
    if persona_ok:
        score += 25
    elif cross_os:
        score += 10
        issues.append("当前使用跨系统模拟指纹（易触发 Turnstile / Sentinel 降智）")
    else:
        issues.append("尚未固化同宿主真机硬件画像")

    locale_auto = bool(int(r["locale_auto"] if r["locale_auto"] is not None else 1))
    lang = str(r["browser_language"] or "")
    zh_mismatch = plat_key != "deepseek" and lang.lower().startswith("zh")
    locale_ok = locale_auto and not zh_mismatch
    if locale_ok:
        score += 15
    else:
        issues.append("浏览器语言/时区未对齐海外代理区域")

    has_proxy = bool(r["proxy_id"])
    is_overseas_ai = plat_key != "deepseek"
    ip_lock = bool(int(r["ai_ip_lock"] or 0))
    locked_ip = str(r["ai_locked_exit_ip"] or "").strip()
    cur_ip = str(r["proxy_exit_ip"] or "").strip()
    ip_drifted = bool(ip_lock and locked_ip and cur_ip and cur_ip != locked_ip)
    has_conflict = len(shared_ip_peers) > 0

    if not has_proxy:
        if is_overseas_ai:
            issues.append("未绑定独立代理（本机直连易触发地区风控）")
        else:
            score += 25
    else:
        if has_conflict:
            issues.append(f"与同平台窗口「{'、'.join(shared_ip_peers[:2])}」共用代理 IP")
        elif ip_drifted:
            issues.append(f"代理出口 IP 已漂移（当前 {cur_ip} ≠ 锁定 {locked_ip}）")
        else:
            score += 25
            if ip_lock or r["proxy_status"] in ("ok", "slow"):
                score += 10

    score = max(0, min(100, score))
    needs_harden = not (webrtc_ok and persona_ok and locale_ok)

    if has_conflict or ip_drifted or not webrtc_ok or cross_os:
        grade = "at_risk"
        grade_label = "存在风控隐患"
    elif not has_proxy and is_overseas_ai:
        grade = "needs_proxy"
        grade_label = "指纹已加固 · 待绑代理"
    elif not has_proxy and not is_overseas_ai:
        grade = "hardened"
        grade_label = "国内直连稳态"
    elif score >= 85:
        grade = "hardened"
        grade_label = "高稳态防封"
    else:
        grade = "needs_proxy"
        grade_label = "基础稳态"

    fp_mode = str(r["ai_fp_mode"] or ("isolated_persona" if int(r["chromium_canvas_noise"] or 0) else "pure_native"))
    hw_short = _short_hw_label(str(r["ai_hardware_label"] or ""), str(r["chromium_webgl"] or ""), raw_plat)

    return {
        "stability_score": score,
        "stability_grade": grade,
        "stability_label": grade_label,
        "needs_harden": needs_harden,
        "webrtc_ok": webrtc_ok,
        "webrtc_policy": webrtc,
        "persona_ok": persona_ok,
        "locale_ok": locale_ok,
        "fp_mode": fp_mode,
        "fp_mode_label": "纯净真机（防降智）" if fp_mode == "pure_native" else "微噪隔离（多号防关联）",
        "hardware_short": hw_short,
        "ip_lock": ip_lock,
        "locked_exit_ip": locked_ip,
        "ip_drifted": ip_drifted,
        "shared_ip_conflict": has_conflict,
        "issues": issues,
    }


def list_dashboard(platform: str = "all", grade_filter: str = "all") -> dict[str, Any]:
    with db.session() as conn:
        _ensure_ai_table(conn)
        rows = conn.execute(
            """
            SELECT p.*,
                   g.name AS group_name,
                   px.name AS proxy_name,
                   px.protocol AS proxy_protocol,
                   px.host AS proxy_host,
                   px.port AS proxy_port,
                   px.exit_ip AS proxy_exit_ip,
                   px.country AS proxy_country,
                   px.status AS proxy_status,
                   px.latency_ms AS proxy_latency,
                   aw.platform AS ai_platform,
                   aw.fp_mode AS ai_fp_mode,
                   aw.ip_lock AS ai_ip_lock,
                   aw.locked_exit_ip AS ai_locked_exit_ip,
                   aw.hardware_label AS ai_hardware_label
              FROM profiles p
              LEFT JOIN groups g ON g.id = p.group_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
              LEFT JOIN ai_web_guards aw ON aw.profile_id = p.id
             ORDER BY CASE WHEN p.sort_order > 0 THEN 0 ELSE 1 END, p.sort_order ASC, p.created_at ASC, p.id ASC
            """
        ).fetchall()

    ai_candidates: list[tuple[sqlite3.Row, str, list[str]]] = []
    counts_by_plat = {k: 0 for k in AI_WEB_KEYS}

    for r in rows:
        plats = social_accounts.parse_platforms(r["social_platform"] or "")
        ai_plats = [k for k in plats if k in AI_WEB_CATALOG]
        has_aw_row = bool(r["ai_platform"])
        if not ai_plats and not has_aw_row:
            continue
        plat_key = _primary_ai_platform(r["social_platform"] or "", r["ai_platform"] or "")
        for ak in (ai_plats or [plat_key]):
            if ak in counts_by_plat:
                counts_by_plat[ak] += 1
        ai_candidates.append((r, plat_key, ai_plats or [plat_key]))

    # Detect same-platform proxy / exit_ip sharing across AI windows
    windows: list[dict[str, Any]] = []
    for r, plat_key, ai_plats in ai_candidates:
        peers: list[str] = []
        if r["proxy_id"]:
            my_ip = str(r["proxy_exit_ip"] or "").strip()
            for other_r, other_plat, other_plats in ai_candidates:
                if other_r["id"] == r["id"] or not other_r["proxy_id"]:
                    continue
                if plat_key != other_plat and plat_key not in other_plats:
                    continue
                other_ip = str(other_r["proxy_exit_ip"] or "").strip()
                if other_r["proxy_id"] == r["proxy_id"] or (my_ip and other_ip and my_ip == other_ip):
                    peers.append(str(other_r["name"]))

        audit = _audit_row(r, plat_key, peers)

        if platform and platform != "all" and plat_key != platform and platform not in ai_plats:
            continue
        if grade_filter == "hardened" and audit["stability_grade"] != "hardened":
            continue
        if grade_filter == "needs_proxy" and audit["stability_grade"] != "needs_proxy":
            continue
        if grade_filter == "at_risk" and audit["stability_grade"] != "at_risk":
            continue

        cat = AI_WEB_CATALOG[plat_key]
        windows.append(
            {
                "profile_id": r["id"],
                "name": r["name"],
                "status": r["status"],
                "hibernated": bool(r["hibernated_at"]),
                "platform": plat_key,
                "platform_label": cat["label"],
                "platform_icon": cat["icon"],
                "platforms": ai_plats,
                "browser_language": r["browser_language"] or "en-US",
                "browser_timezone": r["browser_timezone"] or "跟随代理",
                "group_name": r["group_name"] or "",
                "proxy_id": r["proxy_id"] or "",
                "proxy_name": r["proxy_name"] or "",
                "proxy_exit_ip": r["proxy_exit_ip"] or "",
                "proxy_country": r["proxy_country"] or "",
                "proxy_host": r["proxy_host"] or "",
                "proxy_port": r["proxy_port"] or 0,
                "proxy_protocol": r["proxy_protocol"] or "",
                "proxy_latency": r["proxy_latency"],
                **audit,
            }
        )

    catalog_out = [
        {**meta, "count": counts_by_plat.get(key, 0)}
        for key, meta in AI_WEB_CATALOG.items()
    ]
    return {
        "catalog": catalog_out,
        "total_count": sum(counts_by_plat.values()),
        "windows": windows,
    }


def create_stable_window(payload: dict[str, Any]) -> dict[str, Any]:
    raw_plat = str(payload.get("platform") or "claude").strip().lower()
    if raw_plat not in AI_WEB_CATALOG:
        raise ValueError(f"不支持的 AI 网页平台：{raw_plat}")
    cat = AI_WEB_CATALOG[raw_plat]
    fp_mode = str(payload.get("fp_mode") or "pure_native").strip()
    if fp_mode not in ("pure_native", "isolated_persona"):
        fp_mode = "pure_native"

    proxy_id = str(payload.get("proxy_id") or "").strip() or None
    ip_lock = 1 if bool(payload.get("ip_lock", bool(proxy_id))) else 0
    existing_pid = str(payload.get("profile_id") or "").strip()
    uname = str(payload.get("account_username") or "").strip()[:160]
    raw_pw = str(payload.get("account_password") or "")
    ts = db.now()

    with db.session() as conn:
        _ensure_ai_table(conn)
        grp = conn.execute("SELECT id FROM groups WHERE id = ? OR name = ?", (AI_WEB_GROUP_ID, AI_WEB_GROUP_NAME)).fetchone()
        if grp is None:
            conn.execute(
                "INSERT OR IGNORE INTO groups(id, name, parent_id, sort_order, created_at, updated_at) "
                "VALUES (?, ?, NULL, 28, ?, ?)",
                (AI_WEB_GROUP_ID, AI_WEB_GROUP_NAME, ts, ts),
            )
            grp = conn.execute("SELECT id FROM groups WHERE id = ? OR name = ?", (AI_WEB_GROUP_ID, AI_WEB_GROUP_NAME)).fetchone()
        gid = str(grp["id"]) if grp else None

        if existing_pid:
            prof = conn.execute("SELECT * FROM profiles WHERE id = ?", (existing_pid,)).fetchone()
            if prof is None:
                raise ValueError("所选浏览器窗口不存在")
            eff_proxy_id = proxy_id or (str(prof["proxy_id"]) if prof["proxy_id"] else None)
            preset, px_exit_ip = _build_hardened_bundle(conn, raw_plat, fp_mode=fp_mode, proxy_id=eff_proxy_id)
            cur_plats = social_accounts.parse_platforms(prof["social_platform"] or "")
            if raw_plat not in cur_plats:
                cur_plats.append(raw_plat)
            conn.execute(
                """
                UPDATE profiles SET
                  proxy_id = COALESCE(?, proxy_id),
                  social_platform = ?,
                  chromium_platform = ?,
                  chromium_user_agent = ?,
                  chromium_webgl = ?,
                  chromium_screen = ?,
                  browser_window_size = ?,
                  browser_language = ?,
                  browser_timezone = ?,
                  locale_auto = 1,
                  geolocation = 'auto',
                  webrtc_policy = 'proxy',
                  chromium_hardware_concurrency = ?,
                  chromium_device_memory = ?,
                  chromium_canvas_noise = ?,
                  chromium_audio_noise = ?,
                  updated_at = ?
                WHERE id = ?
                """,
                (
                    proxy_id,
                    ",".join(cur_plats),
                    preset["chromium_platform"],
                    preset["chromium_user_agent"],
                    preset["chromium_webgl"],
                    preset["chromium_screen"],
                    preset["browser_window_size"],
                    preset["browser_language"],
                    preset["browser_timezone"],
                    preset["chromium_hardware_concurrency"],
                    preset["chromium_device_memory"],
                    preset["chromium_canvas_noise"],
                    preset["chromium_audio_noise"],
                    ts,
                    existing_pid,
                ),
            )
            pid = existing_pid
            prof_name = str(prof["name"])
        else:
            preset, px_exit_ip = _build_hardened_bundle(conn, raw_plat, fp_mode=fp_mode, proxy_id=proxy_id)
            pid = f"pf_{os.urandom(6).hex()}"
            req_name = str(payload.get("name") or "").strip()
            prof_name = (
                db.available_profile_name(conn, req_name)
                if req_name
                else db.available_profile_name(conn, cat["label"])
            )
            pw_enc = (secret_store.encrypt(raw_pw) or "") if raw_pw else ""
            udd = config.PROFILES_DIR / pid
            udd.mkdir(mode=0o700, parents=True, exist_ok=True)
            mode_tag = "纯净真机" if fp_mode == "pure_native" else "微噪隔离"
            next_ord = int(conn.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM profiles").fetchone()[0])
            conn.execute(
                """
                INSERT INTO profiles (
                  id, name, group_id, proxy_id, tags, remark, os, engine,
                  chromium_platform, chromium_user_agent, chromium_webgl,
                  chromium_screen, browser_window_size,
                  browser_language, browser_timezone, locale_auto,
                  geolocation, webrtc_policy,
                  chromium_hardware_concurrency, chromium_device_memory,
                  chromium_canvas_noise, chromium_audio_noise,
                  startup_page, startup_urls, social_platform,
                  account_username, account_password,
                  sort_order, user_data_dir, status, created_at, updated_at
                ) VALUES (
                  ?, ?, ?, ?, ?, ?, 'native', 'chromium',
                  ?, ?, ?,
                  ?, ?,
                  ?, ?, 1,
                  'auto', 'proxy',
                  ?, ?,
                  ?, ?,
                  'custom', ?, ?,
                  ?, ?,
                  ?, ?, 'ready', ?, ?
                )
                """,
                (
                    pid,
                    prof_name,
                    gid,
                    proxy_id,
                    json.dumps([cat["label"], "防封稳态", mode_tag], ensure_ascii=False),
                    f"{cat['label']} 防封稳定环境（WebRTC 锁代理 · 同宿主真机画像）",
                    preset["chromium_platform"],
                    preset["chromium_user_agent"],
                    preset["chromium_webgl"],
                    preset["chromium_screen"],
                    preset["browser_window_size"],
                    preset["browser_language"],
                    preset["browser_timezone"],
                    preset["chromium_hardware_concurrency"],
                    preset["chromium_device_memory"],
                    preset["chromium_canvas_noise"],
                    preset["chromium_audio_noise"],
                    json.dumps([cat["url"]], ensure_ascii=False),
                    raw_plat,
                    uname,
                    pw_enc,
                    next_ord,
                    str(udd),
                    ts,
                    ts,
                ),
            )
            conn.execute(
                "INSERT OR REPLACE INTO profile_modules(profile_id, module) VALUES (?, 'ai_web')",
                (pid,),
            )

        conn.execute(
            """
            INSERT INTO ai_web_guards (profile_id, platform, fp_mode, ip_lock, locked_exit_ip, hardware_label, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(profile_id) DO UPDATE SET
              platform = excluded.platform,
              fp_mode = excluded.fp_mode,
              ip_lock = excluded.ip_lock,
              locked_exit_ip = CASE WHEN excluded.locked_exit_ip != '' THEN excluded.locked_exit_ip ELSE ai_web_guards.locked_exit_ip END,
              hardware_label = excluded.hardware_label,
              updated_at = excluded.updated_at
            """,
            (pid, raw_plat, fp_mode, ip_lock, px_exit_ip if ip_lock else "", preset["template_label"], ts),
        )

    if uname or raw_pw:
        secret_vault.sync_profile_platform_credentials(
            pid,
            prof_name,
            [{"platform": raw_plat, "username": uname, "password": raw_pw}],
        )

    db.log("ai_web.create", pid, {"platform": raw_plat, "fp_mode": fp_mode, "ip_lock": bool(ip_lock)})
    dash = list_dashboard()
    created_item = next((x for x in dash["windows"] if x["profile_id"] == pid), None)
    return created_item or {"profile_id": pid, "platform": raw_plat, "fp_mode": fp_mode}


def harden_window(profile_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    body = payload or {}
    with db.session() as conn:
        _ensure_ai_table(conn)
        prof = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("浏览器窗口不存在")
        cur = conn.execute("SELECT * FROM ai_web_guards WHERE profile_id = ?", (profile_id,)).fetchone()
        plat = _primary_ai_platform(prof["social_platform"] or "", cur["platform"] if cur else "")
        fp_mode = str(body.get("fp_mode") or (cur["fp_mode"] if cur else "pure_native")).strip()
        if fp_mode not in ("pure_native", "isolated_persona"):
            fp_mode = "pure_native"
        preset, px_exit_ip = _build_hardened_bundle(
            conn,
            plat,
            fp_mode=fp_mode,
            proxy_id=str(prof["proxy_id"]) if prof["proxy_id"] else None,
        )
        ts = db.now()
        conn.execute(
            """
            UPDATE profiles SET
              chromium_platform = ?,
              chromium_user_agent = ?,
              chromium_webgl = ?,
              chromium_screen = ?,
              browser_window_size = ?,
              browser_language = ?,
              browser_timezone = ?,
              locale_auto = 1,
              geolocation = 'auto',
              webrtc_policy = 'proxy',
              chromium_hardware_concurrency = ?,
              chromium_device_memory = ?,
              chromium_canvas_noise = ?,
              chromium_audio_noise = ?,
              updated_at = ?
            WHERE id = ?
            """,
            (
                preset["chromium_platform"],
                preset["chromium_user_agent"],
                preset["chromium_webgl"],
                preset["chromium_screen"],
                preset["browser_window_size"],
                preset["browser_language"],
                preset["browser_timezone"],
                preset["chromium_hardware_concurrency"],
                preset["chromium_device_memory"],
                preset["chromium_canvas_noise"],
                preset["chromium_audio_noise"],
                ts,
                profile_id,
            ),
        )
        ip_lock = int(cur["ip_lock"]) if cur else 0
        locked_ip = str(cur["locked_exit_ip"] or px_exit_ip) if (cur and ip_lock) else ""
        conn.execute(
            """
            INSERT INTO ai_web_guards (profile_id, platform, fp_mode, ip_lock, locked_exit_ip, hardware_label, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(profile_id) DO UPDATE SET
              fp_mode = excluded.fp_mode,
              hardware_label = excluded.hardware_label,
              updated_at = excluded.updated_at
            """,
            (profile_id, plat, fp_mode, ip_lock, locked_ip, preset["template_label"], ts),
        )
    dash = list_dashboard()
    item = next((x for x in dash["windows"] if x["profile_id"] == profile_id), None)
    return item or {"profile_id": profile_id, "fp_mode": fp_mode}


def update_guard_settings(profile_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        _ensure_ai_table(conn)
        prof = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("浏览器窗口不存在")
        cur = conn.execute("SELECT * FROM ai_web_guards WHERE profile_id = ?", (profile_id,)).fetchone()
        plat = _primary_ai_platform(prof["social_platform"] or "", cur["platform"] if cur else "")
        fp_mode = str(payload.get("fp_mode") if "fp_mode" in payload else (cur["fp_mode"] if cur else "pure_native")).strip()
        if fp_mode not in ("pure_native", "isolated_persona"):
            fp_mode = "pure_native"

        ip_lock = int(bool(payload["ip_lock"])) if "ip_lock" in payload else (int(cur["ip_lock"]) if cur else 0)
        px_exit_ip = ""
        if prof["proxy_id"]:
            px = conn.execute("SELECT exit_ip FROM proxies WHERE id = ?", (prof["proxy_id"],)).fetchone()
            if px is not None:
                px_exit_ip = str(px["exit_ip"] or "").strip()

        if ip_lock:
            locked_ip = str(payload.get("locked_exit_ip") or px_exit_ip or (cur["locked_exit_ip"] if cur else "")).strip()
        else:
            locked_ip = ""

        ts = db.now()
        if "fp_mode" in payload:
            use_noise = 1 if fp_mode == "isolated_persona" else 0
            conn.execute(
                "UPDATE profiles SET chromium_canvas_noise = ?, chromium_audio_noise = ?, updated_at = ? WHERE id = ?",
                (use_noise, use_noise, ts, profile_id),
            )

        hw_label = str(cur["hardware_label"]) if cur else ""
        conn.execute(
            """
            INSERT INTO ai_web_guards (profile_id, platform, fp_mode, ip_lock, locked_exit_ip, hardware_label, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(profile_id) DO UPDATE SET
              fp_mode = excluded.fp_mode,
              ip_lock = excluded.ip_lock,
              locked_exit_ip = excluded.locked_exit_ip,
              updated_at = excluded.updated_at
            """,
            (profile_id, plat, fp_mode, ip_lock, locked_ip, hw_label, ts),
        )
    dash = list_dashboard()
    item = next((x for x in dash["windows"] if x["profile_id"] == profile_id), None)
    return item or {"profile_id": profile_id, "fp_mode": fp_mode, "ip_lock": bool(ip_lock)}


def check_pre_launch_ai_guard(
    conn: sqlite3.Connection,
    profile_row: sqlite3.Row | dict[str, Any],
    proxy_row: sqlite3.Row | dict[str, Any] | None,
) -> None:
    """Block accidental bare-IP or drifted-IP launches when AI `ip_lock == 1`."""
    from . import launcher

    _ensure_ai_table(conn)
    pid = str(profile_row["id"])
    guard = conn.execute("SELECT * FROM ai_web_guards WHERE profile_id = ?", (pid,)).fetchone()
    if guard is None or int(guard["ip_lock"] or 0) != 1:
        return

    if proxy_row is None:
        raise launcher.LaunchError(
            "AI_GUARD_NO_PROXY",
            "AI 防封保护拦截：该窗口已开启「固定 IP 保护」，当前未绑定代理，已阻止本机直连启动以防秒封",
            409,
        )

    cur_ip = str(proxy_row.get("exit_ip") or "").strip()
    locked_ip = str(guard["locked_exit_ip"] or "").strip()
    if locked_ip and cur_ip and cur_ip != locked_ip:
        raise launcher.LaunchError(
            "AI_GUARD_IP_DRIFT",
            f"AI 防封保护拦截：当前代理出口 IP ({cur_ip}) 与锁定固定 IP ({locked_ip}) 不一致，已阻止跳 IP 启动",
            409,
        )
    if not locked_ip and cur_ip:
        conn.execute(
            "UPDATE ai_web_guards SET locked_exit_ip = ?, updated_at = ? WHERE profile_id = ?",
            (cur_ip, db.now(), pid),
        )


def remove_from_ai_guard(profile_id: str) -> bool:
    with db.session() as conn:
        _ensure_ai_table(conn)
        prof = conn.execute("SELECT id, social_platform FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if prof is None:
            return False
        conn.execute("DELETE FROM ai_web_guards WHERE profile_id = ?", (profile_id,))
        remaining = [
            k for k in social_accounts.parse_platforms(prof["social_platform"] or "")
            if k not in AI_WEB_CATALOG
        ]
        conn.execute(
            "UPDATE profiles SET social_platform = ?, updated_at = ? WHERE id = ?",
            (",".join(remaining), db.now(), profile_id),
        )
    return True


_OVERSEAS_AI_BLOCKED_REGIONS = {"CN", "HK", "MO", "RU", "BY", "KP", "IR"}


def check_ai_window(profile_id: str, *, probe_direct: bool = True) -> dict[str, Any]:
    """Run a live 5-gate anti-ban & anti-degradation check on an AI browser window."""
    with db.session() as conn:
        _ensure_ai_table(conn)
        prof = conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("浏览器窗口不存在")
        proxy = (
            conn.execute("SELECT * FROM proxies WHERE id = ?", (prof["proxy_id"],)).fetchone()
            if prof["proxy_id"]
            else None
        )

    probe: dict[str, Any] = {}
    if proxy is not None:
        probe = proxy_checker.check_and_save(dict(proxy))
    elif probe_direct:
        try:
            probe = proxy_checker.check_direct_ip(force_refresh=False)
        except Exception as exc:  # noqa: BLE001
            probe = {"status": "failed", "error": str(exc)}

    now_iso = db.now()
    dash = list_dashboard()
    win = next((x for x in dash["windows"] if x["profile_id"] == profile_id), None)
    if win is None:
        # Ensure any generic profile checked via this endpoint still gets evaluated cleanly
        with db.session() as conn:
            row = conn.execute(
                """
                SELECT p.*, '' AS group_name, px.name AS proxy_name, px.protocol AS proxy_protocol,
                       px.host AS proxy_host, px.port AS proxy_port, px.exit_ip AS proxy_exit_ip,
                       px.country AS proxy_country, px.status AS proxy_status, px.latency_ms AS proxy_latency,
                       aw.platform AS ai_platform, aw.fp_mode AS ai_fp_mode, aw.ip_lock AS ai_ip_lock,
                       aw.locked_exit_ip AS ai_locked_exit_ip, aw.hardware_label AS ai_hardware_label
                  FROM profiles p
                  LEFT JOIN proxies px ON px.id = p.proxy_id
                  LEFT JOIN ai_web_guards aw ON aw.profile_id = p.id
                 WHERE p.id = ?
                """,
                (profile_id,),
            ).fetchone()
            plat_key = _primary_ai_platform(row["social_platform"] or "", row["ai_platform"] or "")
            audit = _audit_row(row, plat_key, [])
            cat = AI_WEB_CATALOG[plat_key]
            win = {
                "profile_id": profile_id,
                "name": row["name"],
                "platform": plat_key,
                "platform_label": cat["label"],
                "browser_language": row["browser_language"] or "en-US",
                "browser_timezone": row["browser_timezone"] or "跟随代理",
                "proxy_id": row["proxy_id"] or "",
                "proxy_name": row["proxy_name"] or "",
                "proxy_exit_ip": row["proxy_exit_ip"] or "",
                "proxy_country": row["proxy_country"] or "",
                "proxy_latency": row["proxy_latency"],
                **audit,
            }

    plat_key = str(win.get("platform") or "chatgpt")
    plat_label = str(win.get("platform_label") or AI_WEB_CATALOG.get(plat_key, {}).get("label") or "AI")
    has_proxy = bool(win.get("proxy_id"))
    ip_lock = bool(win.get("ip_lock"))
    locked_ip = str(win.get("locked_exit_ip") or "").strip()

    exit_ip = str(probe.get("exit_ip") or win.get("proxy_exit_ip") or "").strip()
    country = str(probe.get("country") or win.get("proxy_country") or "").strip().upper()
    tz = str(probe.get("timezone") or win.get("browser_timezone") or "").strip()
    latency_ms = probe.get("latency_ms") if probe.get("latency_ms") is not None else win.get("proxy_latency")
    isp_org = str(probe.get("isp_org") or "").strip()
    ip_type = str(probe.get("ip_type") or "unknown")
    ip_type_label = str(probe.get("ip_type_label") or ("系统直连网络" if not has_proxy else "待识别网络"))

    is_overseas_ai = plat_key != "deepseek"
    region_blocked = bool(is_overseas_ai and country in _OVERSEAS_AI_BLOCKED_REGIONS)

    # Lock initial IP automatically if `ip_lock` is on and proxy just resolved an IP
    if has_proxy and ip_lock and not locked_ip and exit_ip and probe.get("status") in ("ok", "slow"):
        with db.session() as conn:
            conn.execute(
                "UPDATE ai_web_guards SET locked_exit_ip = ?, updated_at = ? WHERE profile_id = ?",
                (exit_ip, now_iso, profile_id),
            )
        locked_ip = exit_ip

    ip_drifted = bool(has_proxy and ip_lock and locked_ip and exit_ip and locked_ip != exit_ip)

    checks: list[dict[str, str]] = []

    # 1. Proxy & Exit Region
    if has_proxy:
        if probe.get("status") == "failed":
            checks.append({
                "key": "proxy",
                "status": "block",
                "label": "代理连通与出口地区",
                "detail": f"代理连接失败：{probe.get('error') or '超时或无法连接代理服务器'}",
            })
        elif region_blocked:
            checks.append({
                "key": "proxy",
                "status": "block",
                "label": "代理与出口地区",
                "detail": f"出口 {exit_ip} 位于受限地区 ({country})，访问 {plat_label} 极易触发拦截或封号",
            })
        else:
            ms_txt = f"{latency_ms} ms" if latency_ms is not None else "连通正常"
            checks.append({
                "key": "proxy",
                "status": "pass",
                "label": "代理连通与出口地区",
                "detail": f"独立代理出口 {exit_ip}（{country or '海外地区'} · {ms_txt}）",
            })
    else:
        if ip_lock:
            checks.append({
                "key": "proxy",
                "status": "block",
                "label": "代理连通与出口地区",
                "detail": "已开启「未绑代理禁开」，当前尚未绑定独立代理，已阻止直连启动",
            })
        elif region_blocked:
            checks.append({
                "key": "proxy",
                "status": "warn",
                "label": "代理连通与出口地区",
                "detail": f"当前使用系统网络（{exit_ip or '直连'} · {country}），访问 {plat_label} 建议绑定美/日/新/英独立代理",
            })
        else:
            net_desc = f"{exit_ip} · {country}" if exit_ip else "本机系统网络"
            checks.append({
                "key": "proxy",
                "status": "warn" if is_overseas_ai else "pass",
                "label": "代理连通与出口地区",
                "detail": (
                    f"当前使用系统网络（{net_desc}），建议绑定独立静态代理防止出口 IP 变动"
                    if is_overseas_ai
                    else f"当前出口（{net_desc}）可直接访问 {plat_label}"
                ),
            })

    # 2. ISP / Network Type (Residential vs Datacenter PoW Degradation)
    if probe.get("status") == "failed" and has_proxy:
        checks.append({
            "key": "isp",
            "status": "warn",
            "label": "网络类型（防降智 / 防秒封）",
            "detail": "代理恢复连通后自动识别家庭宽带 ISP 或机房云服务器 IP",
        })
    elif ip_type == "datacenter":
        checks.append({
            "key": "isp",
            "status": "warn",
            "label": "网络类型（防降智 / 防秒封）",
            "detail": f"{ip_type_label}（{isp_org}）· 机房 IP 易触发 {plat_label} 算力降智或循环验证，建议换住宅/ISP 宽带",
        })
    elif isp_org:
        checks.append({
            "key": "isp",
            "status": "pass",
            "label": "网络类型（防降智 / 防秒封）",
            "detail": f"{ip_type_label}（{isp_org}）· 原生宽带信誉良好",
        })
    else:
        checks.append({
            "key": "isp",
            "status": "pass" if has_proxy else "warn",
            "label": "网络类型（防降智 / 防秒封）",
            "detail": "网络通信正常（绑定住宅/ISP 代理可降低人机验证与降智概率）" if not has_proxy else "代理通信正常",
        })

    # 3. Fixed IP Drift Lock & Multi-Account Shared IP Isolation
    if ip_drifted:
        checks.append({
            "key": "ip_lock",
            "status": "block",
            "label": "固定 IP 防跳变与多号隔离",
            "detail": f"出口 IP 已偏离锁定值（原锁定 {locked_ip} ≠ 当前 {exit_ip}），已触发防跳锁拦截",
        })
    elif win.get("shared_ip_conflict"):
        peer_issue = next((x for x in (win.get("issues") or []) if "共用" in x), "与同平台其他窗口共用同一代理 IP")
        checks.append({
            "key": "ip_lock",
            "status": "warn",
            "label": "固定 IP 防跳变与多号隔离",
            "detail": f"{peer_issue}，多账号高频并发易关联风控",
        })
    elif has_proxy and ip_lock:
        checks.append({
            "key": "ip_lock",
            "status": "pass",
            "label": "固定 IP 防跳变与多号隔离",
            "detail": f"已锁定固定出口 IP {locked_ip or exit_ip}，且无同平台撞 IP",
        })
    elif has_proxy:
        checks.append({
            "key": "ip_lock",
            "status": "pass",
            "label": "固定 IP 防跳变与多号隔离",
            "detail": "当前无同平台撞 IP（可在行内开启「锁定 IP」防止节点意外切换）",
        })
    else:
        checks.append({
            "key": "ip_lock",
            "status": "warn",
            "label": "固定 IP 防跳变与多号隔离",
            "detail": "绑定独立代理后可开启「锁定 IP」，防止代理掉线直连裸奔",
        })

    # 4. Same-Host Hardware Persona (Anti-Turnstile / Anti-PoW Degradation)
    if win.get("persona_ok"):
        checks.append({
            "key": "persona",
            "status": "pass",
            "label": "真机硬件指纹（防人机循环）",
            "detail": f"{win.get('hardware_short')} · {win.get('fp_mode_label')}，与宿主机系统一致无伪装破绽",
        })
    else:
        checks.append({
            "key": "persona",
            "status": "warn",
            "label": "真机硬件指纹（防人机循环）",
            "detail": "指纹尚未对齐宿主机原生 GPU 画像，点击下方「一键加固指纹」即可修复",
        })

    # 5. WebRTC Leak Protection & Locale/Timezone Alignment
    eff_tz_show = (tz or win.get("browser_timezone")) if has_proxy else (win.get("browser_timezone") or tz)
    if win.get("webrtc_ok") and win.get("locale_ok"):
        checks.append({
            "key": "webrtc",
            "status": "pass",
            "label": "WebRTC 防泄露与语言时区",
            "detail": f"WebRTC 已强制走代理 · 语言 {win.get('browser_language')} · 时区 {eff_tz_show}",
        })
    else:
        checks.append({
            "key": "webrtc",
            "status": "warn",
            "label": "WebRTC 防泄露与语言时区",
            "detail": "WebRTC 未锁代理或浏览器语言未对齐海外区域，存在真实地区暴露风险",
        })

    hard_blocked = bool(
        (not has_proxy and ip_lock)
        or (has_proxy and probe.get("status") == "failed")
        or ip_drifted
        or (has_proxy and region_blocked)
    )
    if any(c["status"] == "block" for c in checks):
        verdict = "block"
    elif any(c["status"] == "warn" for c in checks):
        verdict = "warn"
    else:
        verdict = "pass"

    return {
        "profile_id": profile_id,
        "name": win.get("name") or "",
        "platform": plat_key,
        "platform_label": plat_label,
        "checked_at": now_iso,
        "verdict": verdict,
        "can_open": not hard_blocked,
        "has_proxy": has_proxy,
        "needs_harden": bool(win.get("needs_harden")),
        "stability_score": int(win.get("stability_score") or 0),
        "exit_ip": exit_ip or ("未绑代理" if not has_proxy else "连接失败"),
        "connection_mode": "独立代理" if has_proxy else "系统直连",
        "country": country,
        "timezone": tz,
        "latency_ms": latency_ms,
        "ip_type": ip_type,
        "ip_type_label": ip_type_label,
        "isp_org": isp_org,
        "checks": checks,
    }


def check_all_ai_windows(platform: str = "all") -> dict[str, Any]:
    """Batch-check all AI windows (reusing cached direct IP probe once so unpaid/unbound rows return fast)."""
    dash = list_dashboard(platform=platform)
    reports: list[dict[str, Any]] = []
    pass_cnt = 0
    warn_cnt = 0
    block_cnt = 0
    for w in dash["windows"]:
        rep = check_ai_window(w["profile_id"], probe_direct=True)
        reports.append(rep)
        if rep["verdict"] == "pass":
            pass_cnt += 1
        elif rep["verdict"] == "warn":
            warn_cnt += 1
        else:
            block_cnt += 1
    return {
        "checked_count": len(reports),
        "pass_count": pass_cnt,
        "warn_count": warn_cnt,
        "block_count": block_cnt,
        "reports": reports,
    }
