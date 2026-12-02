"""AI Web Account Pool (ChatGPT, Claude, Gemini, Grok, Perplexity, DeepSeek).

Manages isolated anti-detect browser environments dedicated to web AI subscriptions,
tracking subscription tiers, cooldown/rate-limit state, and 1-click environment creation.
"""

from __future__ import annotations

import json
import os
from typing import Any

from . import config, db, secret_store, social_accounts, vault as secret_vault

AI_WEB_GROUP_ID = "grp_preset_ai_web"
AI_WEB_GROUP_NAME = "AI · 网页账号池"

AI_WEB_CATALOG: dict[str, dict[str, str]] = {
    "chatgpt": {
        "key": "chatgpt",
        "label": "ChatGPT",
        "icon": "chatgpt",
        "url": "https://chatgpt.com/",
        "default_tier": "Plus",
        "summary": "GPT-4o / o3 / Deep Research 独立指纹与固定 IP 防封环境",
    },
    "claude": {
        "key": "claude",
        "label": "Claude",
        "icon": "claude",
        "url": "https://claude.ai/new",
        "default_tier": "Pro",
        "summary": "Claude Sonnet / Opus 多号防风控隔离与 5 小时额度轮转",
    },
    "gemini": {
        "key": "gemini",
        "label": "Gemini",
        "icon": "gemini",
        "url": "https://gemini.google.com/app",
        "default_tier": "Advanced",
        "summary": "Gemini Pro / Deep Research 独立 Google 账号隔离环境",
    },
    "grok": {
        "key": "grok",
        "label": "Grok",
        "icon": "grok",
        "url": "https://grok.com/",
        "default_tier": "SuperGrok",
        "summary": "Grok 实时检索与深度推理多账号独立环境",
    },
    "perplexity": {
        "key": "perplexity",
        "label": "Perplexity",
        "icon": "perplexity",
        "url": "https://www.perplexity.ai/",
        "default_tier": "Pro",
        "summary": "Perplexity Pro Search 学术与多源检索独立环境",
    },
    "deepseek": {
        "key": "deepseek",
        "label": "DeepSeek",
        "icon": "deepseek",
        "url": "https://chat.deepseek.com/",
        "default_tier": "Web",
        "summary": "DeepSeek R1 深度思考与联网搜索独立网页环境",
    },
}

AI_WEB_KEYS = tuple(AI_WEB_CATALOG.keys())


def _ensure_ai_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_web_accounts (
          profile_id    TEXT PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
          platform      TEXT NOT NULL DEFAULT 'chatgpt',
          plan_tier     TEXT NOT NULL DEFAULT 'Plus',
          quota_status  TEXT NOT NULL DEFAULT 'available' CHECK (quota_status IN ('available','cooldown','limited')),
          quota_note    TEXT NOT NULL DEFAULT '',
          updated_at    TEXT NOT NULL
        )
        """
    )


def _primary_ai_platform(raw_sp: str, meta_plat: str = "") -> str:
    if meta_plat and meta_plat in AI_WEB_CATALOG:
        return meta_plat
    for k in social_accounts.parse_platforms(raw_sp):
        if k in AI_WEB_CATALOG:
            return k
    return "chatgpt"


def list_dashboard(platform: str = "all", quota: str = "all") -> dict[str, Any]:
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
                   px.latency_ms AS proxy_latency,
                   aw.platform AS ai_platform,
                   aw.plan_tier AS ai_plan_tier,
                   aw.quota_status AS ai_quota_status,
                   aw.quota_note AS ai_quota_note,
                   aw.updated_at AS ai_updated_at
              FROM profiles p
              LEFT JOIN groups g ON g.id = p.group_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
              LEFT JOIN ai_web_accounts aw ON aw.profile_id = p.id
             ORDER BY p.created_at ASC, p.id ASC
            """
        ).fetchall()

    counts_by_plat = {k: 0 for k in AI_WEB_KEYS}
    accounts: list[dict[str, Any]] = []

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

        cat = AI_WEB_CATALOG[plat_key]
        plat_accounts = secret_vault.profile_platform_accounts_summary(r)
        missing_pw = [pk for pk in plats if not (plat_accounts.get(pk) or {}).get("has_password")]
        row_has_pw = bool(r["account_password"])
        has_pw = (len(missing_pw) == 0) if plats else row_has_pw

        q_status = r["ai_quota_status"] or "available"
        if platform and platform != "all" and plat_key != platform and platform not in ai_plats:
            continue
        if quota == "available" and q_status != "available":
            continue
        if quota == "cooldown" and q_status == "available":
            continue
        if quota == "pending_cred" and has_pw:
            continue

        p_info = plat_accounts.get(plat_key) or {}
        acct_user = p_info.get("username") or r["account_username"] or ""

        accounts.append(
            {
                "profile_id": r["id"],
                "name": r["name"],
                "status": r["status"],
                "hibernated": bool(r["hibernated_at"]),
                "platform": plat_key,
                "platform_label": cat["label"],
                "platform_icon": cat["icon"],
                "platforms": ai_plats or [plat_key],
                "account_username": acct_user,
                "has_account_password": has_pw,
                "missing_password_platforms": missing_pw,
                "plan_tier": r["ai_plan_tier"] or cat["default_tier"],
                "quota_status": q_status,
                "quota_note": r["ai_quota_note"] or "",
                "group_name": r["group_name"] or "",
                "proxy_id": r["proxy_id"] or "",
                "proxy_name": r["proxy_name"] or "",
                "proxy_exit_ip": r["proxy_exit_ip"] or "",
                "proxy_country": r["proxy_country"] or "",
                "proxy_host": r["proxy_host"] or "",
                "proxy_port": r["proxy_port"] or 0,
                "proxy_protocol": r["proxy_protocol"] or "",
                "proxy_latency": r["proxy_latency"],
                "last_opened_at": r["last_opened_at"],
            }
        )

    catalog_out = [
        {**meta, "count": counts_by_plat.get(key, 0)}
        for key, meta in AI_WEB_CATALOG.items()
    ]
    return {
        "catalog": catalog_out,
        "total_count": sum(counts_by_plat.values()),
        "accounts": accounts,
    }


def create_or_enroll_account(payload: dict[str, Any]) -> dict[str, Any]:
    raw_plat = str(payload.get("platform") or "chatgpt").strip().lower()
    if raw_plat not in AI_WEB_CATALOG:
        raise ValueError(f"不支持的 AI 网页平台：{raw_plat}")
    cat = AI_WEB_CATALOG[raw_plat]
    tier = str(payload.get("plan_tier") or cat["default_tier"]).strip()[:24] or cat["default_tier"]
    uname = str(payload.get("account_username") or "").strip()[:160]
    raw_pw = str(payload.get("account_password") or "")
    proxy_id = str(payload.get("proxy_id") or "").strip() or None
    existing_pid = str(payload.get("profile_id") or "").strip()
    ts = db.now()

    with db.session() as conn:
        _ensure_ai_table(conn)
        # Ensure dedicated AI Web group exists
        grp = conn.execute("SELECT id FROM groups WHERE name = ?", (AI_WEB_GROUP_NAME,)).fetchone()
        if grp is None:
            conn.execute(
                "INSERT OR IGNORE INTO groups(id, name, parent_id, sort_order, created_at, updated_at) "
                "VALUES (?, ?, NULL, 28, ?, ?)",
                (AI_WEB_GROUP_ID, AI_WEB_GROUP_NAME, ts, ts),
            )
            grp = conn.execute("SELECT id FROM groups WHERE name = ?", (AI_WEB_GROUP_NAME,)).fetchone()
        gid = str(grp["id"]) if grp else None

        if existing_pid:
            prof = conn.execute("SELECT * FROM profiles WHERE id = ?", (existing_pid,)).fetchone()
            if prof is None:
                raise ValueError("所选浏览器窗口不存在")
            cur_plats = social_accounts.parse_platforms(prof["social_platform"] or "")
            if raw_plat not in cur_plats:
                cur_plats.append(raw_plat)
            norm_sp = ",".join(cur_plats)
            conn.execute(
                "UPDATE profiles SET social_platform = ?, updated_at = ? WHERE id = ?",
                (norm_sp, ts, existing_pid),
            )
            pid = existing_pid
            prof_name = str(prof["name"])
        else:
            pid = f"pf_{os.urandom(6).hex()}"
            req_name = str(payload.get("name") or "").strip()
            prof_name = (
                db.available_profile_name(conn, req_name)
                if req_name
                else db.available_profile_name(conn, f"{cat['label']} · {tier} 账号")
            )
            pw_enc = (secret_store.encrypt(raw_pw) or "") if raw_pw else ""
            udd = config.PROFILES_DIR / pid
            udd.mkdir(mode=0o700, parents=True, exist_ok=True)
            conn.execute(
                """
                INSERT INTO profiles (
                  id, name, group_id, proxy_id, tags, remark, os, engine,
                  startup_page, startup_urls, social_platform,
                  account_username, account_password,
                  chromium_canvas_noise, chromium_audio_noise,
                  user_data_dir, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'native', 'chromium', 'custom', ?, ?, ?, ?, 1, 1, ?, 'ready', ?, ?)
                """,
                (
                    pid,
                    prof_name,
                    gid,
                    proxy_id,
                    json.dumps([cat["label"], tier], ensure_ascii=False),
                    f"{cat['label']} 独立网页环境",
                    json.dumps([cat["url"]], ensure_ascii=False),
                    raw_plat,
                    uname,
                    pw_enc,
                    str(udd),
                    ts,
                    ts,
                ),
            )

        conn.execute(
            """
            INSERT INTO ai_web_accounts (profile_id, platform, plan_tier, quota_status, quota_note, updated_at)
            VALUES (?, ?, ?, 'available', '', ?)
            ON CONFLICT(profile_id) DO UPDATE SET
              platform = excluded.platform,
              plan_tier = excluded.plan_tier,
              updated_at = excluded.updated_at
            """,
            (pid, raw_plat, tier, ts),
        )

    if uname or raw_pw:
        secret_vault.sync_profile_platform_credentials(
            pid,
            prof_name,
            [{"platform": raw_plat, "username": uname, "password": raw_pw}],
        )

    db.log("ai_web.create", pid, {"platform": raw_plat, "tier": tier})
    dash = list_dashboard()
    created_item = next((x for x in dash["accounts"] if x["profile_id"] == pid), None)
    return created_item or {"profile_id": pid, "platform": raw_plat, "plan_tier": tier}


def update_account_meta(profile_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        _ensure_ai_table(conn)
        prof = conn.execute("SELECT id, social_platform FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("浏览器窗口不存在")
        cur = conn.execute("SELECT * FROM ai_web_accounts WHERE profile_id = ?", (profile_id,)).fetchone()
        plat = _primary_ai_platform(prof["social_platform"] or "", cur["platform"] if cur else "")
        cat = AI_WEB_CATALOG[plat]
        tier = str(payload.get("plan_tier") if "plan_tier" in payload else (cur["plan_tier"] if cur else cat["default_tier"])).strip()[:24]
        q_status = str(payload.get("quota_status") if "quota_status" in payload else (cur["quota_status"] if cur else "available")).strip()
        if q_status not in ("available", "cooldown", "limited"):
            q_status = "available"
        q_note = str(payload.get("quota_note") if "quota_note" in payload else (cur["quota_note"] if cur else "")).strip()[:160]
        ts = db.now()
        conn.execute(
            """
            INSERT INTO ai_web_accounts (profile_id, platform, plan_tier, quota_status, quota_note, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(profile_id) DO UPDATE SET
              plan_tier = excluded.plan_tier,
              quota_status = excluded.quota_status,
              quota_note = excluded.quota_note,
              updated_at = excluded.updated_at
            """,
            (profile_id, plat, tier or cat["default_tier"], q_status, q_note, ts),
        )
    dash = list_dashboard()
    item = next((x for x in dash["accounts"] if x["profile_id"] == profile_id), None)
    return item or {"profile_id": profile_id, "plan_tier": tier, "quota_status": q_status}


def remove_from_pool(profile_id: str) -> bool:
    with db.session() as conn:
        _ensure_ai_table(conn)
        prof = conn.execute("SELECT id, social_platform FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if prof is None:
            return False
        conn.execute("DELETE FROM ai_web_accounts WHERE profile_id = ?", (profile_id,))
        remaining = [
            k for k in social_accounts.parse_platforms(prof["social_platform"] or "")
            if k not in AI_WEB_CATALOG
        ]
        conn.execute(
            "UPDATE profiles SET social_platform = ?, updated_at = ? WHERE id = ?",
            (",".join(remaining), db.now(), profile_id),
        )
    return True
