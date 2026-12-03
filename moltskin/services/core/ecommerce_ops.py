"""Upper-Layer Cross-Border E-Commerce Multi-Store Operations Suite (`domain='ecommerce'`).

Four core seller modules:
1. Store Anti-Association Iron Gate & Read-Only Patrol (`ecommerce_stores`):
   - Pre-flight launch blocker (`STORE_GUARD_NO_PROXY`, `STORE_GUARD_IP_DRIFT`, `STORE_GUARD_IP_CONFLICT`).
   - WebRTC & timezone/region alignment hygiene checks + daily orders, GMV, pending payout & ACOS tracking.
2. Core Listing Anti-Hijack & Competitor Intelligence (`ecommerce_listing_monitors`):
   - Tracks BuyBox price, co-seller count, BSR & rating via non-store buyer scout windows.
   - Generates Cease & Desist hijack warning letters + 1-click dispatches review pain-point jobs to Scraper Hub.
3. Unit Economics, FBA/Affiliate Commission & Break-Even ROAS Calculator (`ecommerce_profit_models`):
   - Multi-platform fee presets (Amazon FBA, TikTok Shop, Shopify, Temu, Shopee, Walmart), live FX conversion,
     net margin, ROI, break-even price, and break-even ad ROAS + persistent SKU evaluation table.
4. VOC Compliant After-Sales SLA & Creator Sample Seeding (`ecommerce_voc_tickets`, `ecommerce_affiliate_seeds`):
   - 24h buyer message SLA & 1–3★ negative review queue with ToS-compliant resolution templates (strictly blocking
     prohibited review-manipulation phrases).
   - TikTok Shop / DTC affiliate sample tracking from outreach -> shipped -> delivered -> posted -> GMV conversion.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
import io
import json
import os
import re
import sqlite3
import time
from typing import Any

from . import bookmarks_warmup, cdp, chromium_presets, config, cookies as cookie_store, db, geoip, memory_governor, proxy_checker, proxy_parser, secret_store, social_accounts

ECOM_GROUP_ID = "grp_preset_ecom_stores"
ECOM_GROUP_NAME = "电商 · 独立防关联店铺"

SELLER_BOOKMARK_PRESETS: dict[str, tuple[tuple[str, str], ...]] = {
    "amazon": (
        ("Seller Central 卖家后台", "https://sellercentral.amazon.com/"),
        ("Brand Registry 品牌备案", "https://brandregistry.amazon.com/"),
        ("Amazon Ads 广告中心", "https://advertising.amazon.com/"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
    "tiktok_shop": (
        ("TikTok Shop 卖家中心", "https://seller-us.tiktok.com/"),
        ("Affiliate 达人广场", "https://seller-us.tiktok.com/affiliate"),
        ("TikTok Ads 投流后台", "https://ads.tiktok.com/"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
    "shopify": (
        ("Shopify 店铺管理后台", "https://admin.shopify.com/"),
        ("Meta Ads 广告管理", "https://adsmanager.facebook.com/"),
        ("Google Merchant Center", "https://merchants.google.com/"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
    "temu": (
        ("Temu 跨境卖家中心", "https://seller.temu.com/"),
        ("USPS 物流追踪", "https://tools.usps.com/go/TrackConfirmAction_input"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
    "shopee": (
        ("Shopee 中国卖家中心", "https://seller.shopee.cn/"),
        ("Shopee 站点卖家后台", "https://seller.shopee.com/"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
    "walmart": (
        ("Walmart Seller Center", "https://seller.walmart.com/"),
        ("Walmart Connect 广告", "https://advertising.walmart.com/"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
    "ebay": (
        ("eBay Seller Hub", "https://www.ebay.com/sh/ovw"),
        ("Terapeak 选品研究", "https://www.ebay.com/sh/research"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
    "etsy": (
        ("Etsy Shop Manager", "https://www.etsy.com/your/shops/me/dashboard"),
        ("Etsy Ads 站内推广", "https://www.etsy.com/your/shops/me/advertising"),
        ("17TRACK 国际物流查询", "https://www.17track.net/zh-cn"),
    ),
}


def get_seller_bookmarks(platform: str, seller_url: str = "") -> list[dict[str, str]]:
    slug = _ECOM_SLUG_BY_PLATFORM.get(str(platform or "").strip().lower(), "amazon")
    presets = list(SELLER_BOOKMARK_PRESETS.get(slug, SELLER_BOOKMARK_PRESETS["amazon"]))
    clean_url = (seller_url or "").strip()
    out: list[dict[str, str]] = []
    if clean_url.startswith(("http://", "https://")):
        out.append({"id": f"bm_{slug}_0", "title": f"{platform} 卖家后台", "url": clean_url, "folder": ""})
    for idx, (title, url) in enumerate(presets, start=1):
        if clean_url and url.rstrip("/") == clean_url.rstrip("/"):
            continue
        out.append({"id": f"bm_{slug}_{idx}", "title": title, "url": url, "folder": ""})
    return out[:5]


def _ensure_store_columns(conn: sqlite3.Connection) -> None:
    cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(ecommerce_stores)").fetchall()}
    if "preflight_gate" not in cols:
        conn.execute("ALTER TABLE ecommerce_stores ADD COLUMN preflight_gate INTEGER NOT NULL DEFAULT 1")
    if "account_role" not in cols:
        conn.execute("ALTER TABLE ecommerce_stores ADD COLUMN account_role TEXT NOT NULL DEFAULT 'sub'")
    if "last_preflight" not in cols:
        conn.execute("ALTER TABLE ecommerce_stores ADD COLUMN last_preflight TEXT NOT NULL DEFAULT '{}'")

ECOM_CATALOG: tuple[dict[str, str], ...] = (
    {"key": "amazon", "platform": "Amazon", "label": "Amazon", "url": "https://sellercentral.amazon.com/"},
    {"key": "tiktok_shop", "platform": "TikTok Shop", "label": "TikTok Shop", "url": "https://seller-us.tiktok.com/"},
    {"key": "shopify", "platform": "Shopify", "label": "Shopify", "url": "https://admin.shopify.com/"},
    {"key": "temu", "platform": "Temu", "label": "Temu", "url": "https://seller.temu.com/"},
    {"key": "shopee", "platform": "Shopee", "label": "Shopee", "url": "https://seller.shopee.com/"},
    {"key": "walmart", "platform": "Walmart", "label": "Walmart", "url": "https://seller.walmart.com/"},
    {"key": "ebay", "platform": "eBay", "label": "eBay", "url": "https://www.ebay.com/sh/ovw"},
    {"key": "etsy", "platform": "Etsy", "label": "Etsy", "url": "https://www.etsy.com/your/shops/me/dashboard"},
)
_ECOM_SLUG_BY_PLATFORM = {c["platform"].lower(): c["key"] for c in ECOM_CATALOG}
_ECOM_URL_BY_PLATFORM = {c["platform"].lower(): c["url"] for c in ECOM_CATALOG}
_REGION_LOCALE_DEFAULTS: dict[str, tuple[str, str]] = {
    "US": ("en-US", "America/New_York"),
    "CA": ("en-CA", "America/Toronto"),
    "UK": ("en-GB", "Europe/London"),
    "GB": ("en-GB", "Europe/London"),
    "DE": ("de-DE", "Europe/Berlin"),
    "FR": ("fr-FR", "Europe/Paris"),
    "IT": ("it-IT", "Europe/Rome"),
    "ES": ("es-ES", "Europe/Madrid"),
    "JP": ("ja-JP", "Asia/Tokyo"),
    "SG": ("en-SG", "Asia/Singapore"),
    "MY": ("en-MY", "Asia/Kuala_Lumpur"),
    "TH": ("th-TH", "Asia/Bangkok"),
    "VN": ("vi-VN", "Asia/Ho_Chi_Minh"),
    "PH": ("en-PH", "Asia/Manila"),
    "MX": ("es-MX", "America/Mexico_City"),
    "AU": ("en-AU", "Australia/Sydney"),
}

ECOM_PLATFORMS = (
    "Amazon",
    "TikTok Shop",
    "Shopify",
    "Temu",
    "Shopee",
    "eBay",
    "Walmart",
    "Etsy",
)

_ECOM_PLATFORM_MAP = {
    "amazon": "Amazon",
    "tiktok_shop": "TikTok Shop",
    "tiktokshop": "TikTok Shop",
    "shopify": "Shopify",
    "temu": "Temu",
    "shopee": "Shopee",
    "ebay": "eBay",
    "walmart": "Walmart",
    "etsy": "Etsy",
}

PLATFORM_FEE_PRESETS: dict[str, dict[str, Any]] = {
    "Amazon": {
        "platform": "Amazon",
        "label": "Amazon FBA 北美/欧洲站",
        "platform_fee_pct": 15.0,
        "fulfillment_fee": 5.40,
        "affiliate_or_ad_pct": 12.0,
        "return_rate_pct": 4.5,
        "note": "含 15% 类目佣金 + FBA 尾程派送费 + 12% PPC 广告 TACoS 预留",
    },
    "TikTok Shop": {
        "platform": "TikTok Shop",
        "label": "TikTok Shop 美区/英区小店",
        "platform_fee_pct": 6.0,
        "fulfillment_fee": 4.80,
        "affiliate_or_ad_pct": 18.0,
        "return_rate_pct": 5.0,
        "note": "含 6% 平台佣金 + FBT 尾程 + 15% 达人带货佣金 + 3% 投流损耗",
    },
    "Shopify": {
        "platform": "Shopify",
        "label": "Shopify 品牌独立站 (DTC)",
        "platform_fee_pct": 3.4,
        "fulfillment_fee": 7.50,
        "affiliate_or_ad_pct": 25.0,
        "return_rate_pct": 3.0,
        "note": "含 Stripe/PayPal 通道费 + 云途/燕文专线直发 + Meta/Google 广告 CPA 占比",
    },
    "Temu": {
        "platform": "Temu",
        "label": "Temu 半托管本土仓",
        "platform_fee_pct": 0.0,
        "fulfillment_fee": 3.90,
        "affiliate_or_ad_pct": 5.0,
        "return_rate_pct": 4.0,
        "note": "半托管供货核价模型，重点核算海外仓尾程与活动报名折让",
    },
    "Shopee": {
        "platform": "Shopee",
        "label": "Shopee 东南亚本土/跨境店",
        "platform_fee_pct": 8.0,
        "fulfillment_fee": 2.20,
        "affiliate_or_ad_pct": 10.0,
        "return_rate_pct": 3.5,
        "note": "含佣金 + 免运活动服务费 + 站内搜索广告预留",
    },
    "Walmart": {
        "platform": "Walmart",
        "label": "Walmart WFS 北美站",
        "platform_fee_pct": 15.0,
        "fulfillment_fee": 5.10,
        "affiliate_or_ad_pct": 10.0,
        "return_rate_pct": 4.0,
        "note": "含 15% 类目佣金 + WFS 官方仓配费 + Sponsored Search 广告占比",
    },
}

_PROHIBITED_VOC_PHRASES = (
    "change your review",
    "remove your negative",
    "delete your review",
    "5-star review",
    "five star review",
    "positive review in exchange",
    "refund after you remove",
    "改好评",
    "删差评",
    "五星返现",
)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{os.urandom(6).hex()}"


def _normalize_ecom_platform(
    raw: str | None,
    fallback_name: str = "",
    fallback_url: str = "",
    *,
    default: str = "Amazon",
) -> str:
    tokens = [s.strip().lower() for s in str(raw or "").split(",") if s.strip()]
    for tok in tokens:
        if tok in _ECOM_PLATFORM_MAP:
            return _ECOM_PLATFORM_MAP[tok]
        for label in ECOM_PLATFORMS:
            if tok == label.lower():
                return label
    combined = f"{fallback_name} {fallback_url}".lower()
    if "amazon" in combined:
        return "Amazon"
    if "tiktok" in combined and ("shop" in combined or "seller" in combined or "店" in combined):
        return "TikTok Shop"
    if "shopify" in combined:
        return "Shopify"
    if "temu" in combined:
        return "Temu"
    if "shopee" in combined:
        return "Shopee"
    if "ebay" in combined:
        return "eBay"
    if "walmart" in combined:
        return "Walmart"
    if "etsy" in combined:
        return "Etsy"
    if tokens and tokens[0] == "tiktok":
        return "TikTok Shop"
    return str(raw or "").strip() or default


# ---------------------------------------------------------------------------
# 1. Store Anti-Association Iron Gate & Read-Only Store Patrol
# ---------------------------------------------------------------------------

def audit_store_isolation(
    conn: sqlite3.Connection,
    profile_row: sqlite3.Row | dict[str, Any],
    proxy_row: sqlite3.Row | dict[str, Any] | None = None,
) -> tuple[str | None, str | None, list[str]]:
    """Audit anti-association safety for a store profile.

    Returns `(error_code, blocking_message, notes)`.
    When `store_guard_enabled == 1`, a non-None `error_code` blocks `launcher.launch()`.
    """
    prof = dict(profile_row)
    pid = prof["id"]
    guarded = bool(int(prof.get("store_guard_enabled") or 0))
    bound_ip = str(prof.get("bound_exit_ip") or "").strip()
    notes: list[str] = []

    if proxy_row is None and prof.get("proxy_id"):
        fetched = conn.execute("SELECT * FROM proxies WHERE id=?", (prof["proxy_id"],)).fetchone()
        proxy = dict(fetched) if fetched else None
    elif proxy_row is not None:
        proxy = dict(proxy_row)
    else:
        proxy = None

    store_row = conn.execute("SELECT platform, region FROM ecommerce_stores WHERE profile_id=?", (pid,)).fetchone()
    my_platform = _normalize_ecom_platform(
        store_row["platform"] if store_row else prof.get("social_platform"),
        prof.get("name") or "",
    )
    store_region = str(store_row["region"] or "US").upper() if store_row else ""

    if proxy is None:
        msg = "防关联保护拦截：该店铺尚未绑定代理 IP，已禁止用本机网络直接打开"
        notes.append("未绑定代理 IP（已禁止本机直连）")
        return ("STORE_GUARD_NO_PROXY" if guarded else None, msg if guarded else None, notes)

    cur_ip = str(proxy.get("exit_ip") or "").strip()
    if bound_ip:
        if not cur_ip:
            msg = f"防关联保护拦截：店铺已锁定固定 IP ({bound_ip})，当前代理尚未测速确认出口 IP"
            notes.append(f"代理尚未检测出口 IP ({bound_ip})")
            return ("STORE_GUARD_IP_DRIFT" if guarded else None, msg if guarded else None, notes)
        if cur_ip != bound_ip:
            msg = (
                f"防关联保护拦截：当前代理 IP ({cur_ip}) 与店铺锁定的固定 IP ({bound_ip}) 不一致，"
                "已阻止打开以防异地跳 IP 触发平台验证"
            )
            notes.append(f"出口 IP 漂移：当前 {cur_ip} ≠ 锁定 {bound_ip}")
            return ("STORE_GUARD_IP_DRIFT" if guarded else None, msg if guarded else None, notes)
        notes.append(f"白名单静态 IP 已对齐 ({bound_ip})")

    other_rows = conn.execute(
        """
        SELECT p.id, p.name, p.proxy_id, p.social_platform, p.store_guard_enabled,
               es.platform AS store_platform,
               px.host, px.port, px.username, px.exit_ip
          FROM profiles p
          LEFT JOIN ecommerce_stores es ON es.profile_id = p.id
          LEFT JOIN proxies px ON px.id = p.proxy_id
         WHERE p.id != ? AND p.proxy_id IS NOT NULL
        """,
        (pid,),
    ).fetchall()

    my_endpoint = (
        str(proxy.get("host") or "").strip().lower(),
        int(proxy.get("port") or 0),
        str(proxy.get("username") or "").strip(),
    )

    conflicts: list[str] = []
    for other in other_rows:
        other_plat = _normalize_ecom_platform(
            other["store_platform"] or other["social_platform"],
            other["name"] or "",
            default="",
        )
        same_platform = bool(other_plat and other_plat.lower() == my_platform.lower())
        other_is_store = bool(other["store_platform"]) or bool(int(other["store_guard_enabled"] or 0))
        if not (same_platform or other_is_store):
            continue

        same_proxy_id = other["proxy_id"] == prof.get("proxy_id")
        other_ip = str(other["exit_ip"] or "").strip()
        same_exit_ip = bool(cur_ip and other_ip and cur_ip == other_ip)
        other_endpoint = (
            str(other["host"] or "").strip().lower(),
            int(other["port"] or 0),
            str(other["username"] or "").strip(),
        )
        same_endpoint = bool(my_endpoint[0] and my_endpoint == other_endpoint)

        if same_proxy_id or same_exit_ip or same_endpoint:
            conflicts.append(other["name"])

    if conflicts:
        joined = "、".join(conflicts[:3])
        msg = f"防关联保护拦截：当前代理 IP 与店铺「{joined}」重复共用，禁止多店使用同一个 IP"
        notes.append(f"代理/出口 IP 与「{joined}」冲突")
        return ("STORE_GUARD_IP_CONFLICT" if guarded else None, msg if guarded else None, notes)

    # Non-blocking environment hygiene advisories (WebRTC & region-country alignment)
    webrtc = str(prof.get("webrtc_policy") or "standard")
    if webrtc == "standard":
        notes.append("建议开启 WebRTC 跟随代理 (proxy) 强化防泄漏")
    px_country = str(proxy.get("country") or "").upper()
    if store_region and px_country and store_region in ("US", "GB", "UK", "DE", "JP", "SG"):
        norm_reg = "GB" if store_region == "UK" else store_region
        if px_country != norm_reg:
            notes.append(f"站点区域 ({store_region}) 与代理国家 ({px_country}) 不一致")

    if not notes:
        notes.append(f"独享代理隔离正常 ({cur_ip or proxy.get('host', '已绑定')})")
    return (None, None, notes)


def check_pre_launch_store_guard(
    conn: sqlite3.Connection,
    profile_row: sqlite3.Row | dict[str, Any],
    proxy_row: sqlite3.Row | dict[str, Any] | None,
) -> None:
    """Enforce Pre-Flight Store Anti-Association Gate inside `launcher.launch()`."""
    from . import launcher

    if int(profile_row["store_guard_enabled"] or 0) != 1:
        return
    code, msg, _notes = audit_store_isolation(conn, profile_row, proxy_row)
    if code and msg:
        raise launcher.LaunchError(code, msg, 409)


def _compute_store_health_status(
    *,
    has_ip_conflict: bool,
    score: float,
    unshipped_urgent: int,
    unread_tickets: int,
    low_stock_skus: int,
    negative_reviews_7d: int,
) -> str:
    if has_ip_conflict:
        return "ip_conflict"
    if unshipped_urgent > 0 or score < 70.0 or unread_tickets >= 5:
        return "urgent_action"
    if low_stock_skus > 0 or negative_reviews_7d > 0 or score < 85.0:
        return "risk_warning"
    return "healthy"


_ECOM_SLUGS = ("amazon", "shopify", "tiktok_shop", "ebay", "etsy", "temu", "shopee", "walmart")
_NON_ECOM_PRIMARY_SLUGS = (
    "x", "twitter", "tiktok", "instagram", "facebook", "reddit",
    "youtube", "discord", "linkedin", "telegram", "pinterest",
    "chatgpt", "claude", "gemini", "grok", "perplexity", "deepseek",
    "gmail", "outlook", "protonmail", "yahoo", "email",
)
_SOCIAL_NAME_PREFIXES = (
    "x ·", "twitter", "tiktok ·", "instagram", "facebook", "reddit",
    "youtube", "discord", "linkedin", "telegram", "pinterest",
    "chatgpt", "claude", "gemini", "grok", "perplexity", "deepseek",
    "gmail", "outlook", "proton", "yahoo", "邮箱", "企业邮箱",
)


def ensure_discovered_stores() -> None:
    """Auto-register genuine e-commerce profiles and prune false-positive social windows."""
    with db.session() as conn:
        _ensure_store_columns(conn)
        # Remove previously auto-discovered rows whose primary platform or name is social/AI and not explicitly guarded
        stale_rows = conn.execute(
            """
            SELECT s.id, s.store_name, s.orders_today, s.gmv_today,
                   p.name AS profile_name, p.social_platform, p.store_guard_enabled,
                   g.name AS group_name
              FROM ecommerce_stores s
              JOIN profiles p ON p.id = s.profile_id
              LEFT JOIN groups g ON g.id = p.group_id
            """
        ).fetchall()
        for sr in stale_rows:
            if int(sr["store_guard_enabled"] or 0) == 1:
                continue
            if int(sr["orders_today"] or 0) > 0 or float(sr["gmv_today"] or 0.0) > 0:
                continue
            if str(sr["store_name"] or "") != str(sr["profile_name"] or ""):
                continue
            gname = str(sr["group_name"] or "")
            pname = str(sr["profile_name"] or "")
            if "电商" in gname or "店铺" in gname or "旗舰店" in pname or "Shop" in pname:
                continue
            tokens = [t.strip().lower() for t in str(sr["social_platform"] or "").split(",") if t.strip()]
            is_social_win = (tokens and tokens[0] in _NON_ECOM_PRIMARY_SLUGS) or pname.strip().lower().startswith(_SOCIAL_NAME_PREFIXES)
            if is_social_win:
                conn.execute("DELETE FROM ecommerce_stores WHERE id = ?", (sr["id"],))

        dismissed_pids = {
            str(r["target_id"])
            for r in conn.execute(
                "SELECT DISTINCT target_id FROM logs WHERE action='ecommerce.store_dismiss' AND target_id IS NOT NULL"
            ).fetchall()
        }
        candidates = conn.execute(
            """
            SELECT p.*, g.name AS group_name, px.country AS proxy_country, px.exit_ip
              FROM profiles p
              LEFT JOIN groups g ON g.id = p.group_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
             WHERE p.id NOT IN (SELECT profile_id FROM ecommerce_stores)
            """
        ).fetchall()
        now_iso = db.now()
        for p in candidates:
            if str(p["id"]) in dismissed_pids:
                continue
            tokens = [t.strip().lower() for t in str(p["social_platform"] or "").split(",") if t.strip()]
            primary_tok = tokens[0] if tokens else ""
            gname = str(p["group_name"] or "")
            pname = str(p["name"] or "")
            if int(p["store_guard_enabled"] or 0) == 0 and pname.strip().lower().startswith(_SOCIAL_NAME_PREFIXES):
                continue
            is_ecom = (
                int(p["store_guard_enabled"] or 0) == 1
                or primary_tok in _ECOM_SLUGS
                or ("店铺" in gname or "电商" in gname or "旗舰店" in pname or "Shop" in pname)
            )
            if not is_ecom:
                continue
            plat = _normalize_ecom_platform(primary_tok or p["social_platform"], pname)
            startup_urls = json.loads(p["startup_urls"] or "[]")
            seller_url = startup_urls[0] if startup_urls else ""
            region = str(p["proxy_country"] or "US").upper()
            sid = _new_id("sto")
            conn.execute(
                """
                INSERT OR IGNORE INTO ecommerce_stores (
                  id, profile_id, platform, store_name, seller_url, region,
                  account_health_score, health_status, orders_today, gmv_today,
                  pending_payout, return_rate, acos,
                  unshipped_urgent, low_stock_skus, negative_reviews_7d, unread_tickets,
                  guard_notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 98.0, 'healthy', 0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0, 0, '[]', ?, ?)
                """,
                (sid, p["id"], plat, pname, seller_url, region, now_iso, now_iso),
            )


def configure_store_guard(profile_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    enabled = 1 if payload.get("store_guard_enabled", True) else 0
    lock_current_ip = bool(payload.get("lock_current_ip", True))
    explicit_ip = payload.get("bound_exit_ip")

    with db.session() as conn:
        prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("浏览器窗口不存在")
        proxy = (
            conn.execute("SELECT * FROM proxies WHERE id=?", (prof["proxy_id"],)).fetchone()
            if prof["proxy_id"]
            else None
        )
        if explicit_ip is not None:
            bound_ip = str(explicit_ip).strip()
        elif enabled and lock_current_ip:
            bound_ip = str(proxy["exit_ip"] or "").strip() if proxy else str(prof["bound_exit_ip"] or "").strip()
        elif not enabled:
            bound_ip = ""
        else:
            bound_ip = str(prof["bound_exit_ip"] or "").strip()

        now_iso = db.now()
        conn.execute(
            "UPDATE profiles SET store_guard_enabled=?, bound_exit_ip=?, updated_at=? WHERE id=?",
            (enabled, bound_ip, now_iso, profile_id),
        )
        updated_prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        code, _msg, notes = audit_store_isolation(conn, updated_prof, proxy)

        store = conn.execute("SELECT * FROM ecommerce_stores WHERE profile_id=?", (profile_id,)).fetchone()
        if store:
            new_health = _compute_store_health_status(
                has_ip_conflict=bool(code) or any("冲突" in n or "未绑定" in n or "漂移" in n for n in notes),
                score=float(store["account_health_score"] or 100.0),
                unshipped_urgent=int(store["unshipped_urgent"] or 0),
                unread_tickets=int(store["unread_tickets"] or 0),
                low_stock_skus=int(store["low_stock_skus"] or 0),
                negative_reviews_7d=int(store["negative_reviews_7d"] or 0),
            )
            conn.execute(
                "UPDATE ecommerce_stores SET health_status=?, guard_notes=?, updated_at=? WHERE profile_id=?",
                (new_health, json.dumps(notes, ensure_ascii=False), now_iso, profile_id),
            )

    db.log(
        "ecommerce.store_guard",
        profile_id,
        {"store_guard_enabled": bool(enabled), "bound_exit_ip": bound_ip},
    )
    return {
        "profile_id": profile_id,
        "store_guard_enabled": bool(enabled),
        "bound_exit_ip": bound_ip,
        "guard_notes": notes,
        "isolation_ok": code is None,
    }


def _hydrate_store_row(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["guard_notes"] = json.loads(d.get("guard_notes") or "[]")
    d["store_guard_enabled"] = bool(d.get("store_guard_enabled", 0))
    d["preflight_gate"] = bool(d.get("preflight_gate", 1))
    d["account_role"] = "master" if str(d.get("account_role") or "sub") == "master" else "sub"
    try:
        lp = json.loads(d.get("last_preflight") or "{}")
        d["last_preflight"] = lp if isinstance(lp, dict) else {}
    except Exception:  # noqa: BLE001
        d["last_preflight"] = {}
    d["hibernated"] = bool(d.get("hibernated_at"))
    d["pinned_resident"] = bool(d.get("pinned_resident", 0))
    d["pending_payout"] = float(d.get("pending_payout") or 0.0)
    d["return_rate"] = float(d.get("return_rate") or 0.0)
    d["acos"] = float(d.get("acos") or 0.0)
    return d


def _create_new_store_profile(conn: sqlite3.Connection, payload: dict[str, Any]) -> str:
    raw_plat = _normalize_ecom_platform(
        payload.get("platform") or "Amazon",
        str(payload.get("store_name") or ""),
        str(payload.get("seller_url") or ""),
    )
    plat_slug = _ECOM_SLUG_BY_PLATFORM.get(raw_plat.lower(), "amazon")
    default_url = _ECOM_URL_BY_PLATFORM.get(raw_plat.lower(), "https://sellercentral.amazon.com/")
    seller_url = str(payload.get("seller_url") or "").strip() or default_url
    proxy_id = str(payload.get("proxy_id") or "").strip() or None

    px_country = ""
    px_timezone = ""
    px_exit_ip = ""
    if proxy_id:
        px_row = conn.execute("SELECT country, timezone, exit_ip FROM proxies WHERE id=?", (proxy_id,)).fetchone()
        if px_row is not None:
            px_country = str(px_row["country"] or "").strip().upper()
            px_timezone = str(px_row["timezone"] or "").strip()
            px_exit_ip = str(px_row["exit_ip"] or "").strip()

    region = str(payload.get("region") or px_country or "US").strip().upper() or "US"
    preset = chromium_presets.generate_chromium_preset(
        "auto",
        proxy_country=px_country or ("GB" if region == "UK" else region),
        proxy_timezone=px_timezone,
    )
    def_lang, def_tz = _REGION_LOCALE_DEFAULTS.get(region, ("en-US", "America/New_York"))
    lang = str(preset.get("browser_language") or def_lang)
    tz = str(preset.get("browser_timezone") or def_tz)
    if not px_country and lang.lower().startswith("zh"):
        lang, tz = def_lang, def_tz

    ts = db.now()
    grp = conn.execute("SELECT id FROM groups WHERE id=? OR name=?", (ECOM_GROUP_ID, ECOM_GROUP_NAME)).fetchone()
    if grp is None:
        conn.execute(
            "INSERT OR IGNORE INTO groups(id, name, parent_id, sort_order, created_at, updated_at) VALUES (?, ?, NULL, 24, ?, ?)",
            (ECOM_GROUP_ID, ECOM_GROUP_NAME, ts, ts),
        )
        grp = conn.execute("SELECT id FROM groups WHERE id=? OR name=?", (ECOM_GROUP_ID, ECOM_GROUP_NAME)).fetchone()
    gid = str(grp["id"]) if grp else None

    req_name = str(payload.get("store_name") or "").strip()
    prof_name = db.available_profile_name(conn, req_name if req_name else f"{raw_plat} · {region} 店")
    pid = f"pf_{os.urandom(6).hex()}"
    udd = config.PROFILES_DIR / pid
    udd.mkdir(mode=0o700, parents=True, exist_ok=True)
    guard_on = 1 if payload.get("store_guard_enabled", True) else 0
    bound_ip = (str(payload.get("bound_exit_ip") or px_exit_ip).strip()) if guard_on else ""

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
          store_guard_enabled, bound_exit_ip,
          user_data_dir, status, created_at, updated_at
        ) VALUES (
          ?, ?, ?, ?, ?, '', 'native', 'chromium',
          ?, ?, ?,
          ?, ?,
          ?, ?, 1,
          'auto', 'proxy',
          ?, ?,
          1, 1,
          'custom', ?, ?,
          ?, ?,
          ?, 'ready', ?, ?
        )
        """,
        (
            pid,
            prof_name,
            gid,
            proxy_id,
            json.dumps([raw_plat, f"{region}站", "防关联"], ensure_ascii=False),
            preset["chromium_platform"],
            preset["chromium_user_agent"],
            preset["chromium_webgl"],
            preset["chromium_screen"],
            preset["browser_window_size"],
            lang,
            tz,
            preset["chromium_hardware_concurrency"],
            preset["chromium_device_memory"],
            json.dumps([seller_url], ensure_ascii=False),
            plat_slug,
            guard_on,
            bound_ip,
            str(udd),
            ts,
            ts,
        ),
    )
    return pid


def upsert_store(payload: dict[str, Any]) -> dict[str, Any]:
    profile_id = str(payload.get("profile_id") or "").strip()

    with db.session() as conn:
        _ensure_store_columns(conn)
        if not profile_id:
            profile_id = _create_new_store_profile(conn, payload)
            if "store_guard_enabled" not in payload:
                payload = {**payload, "store_guard_enabled": True}
        elif payload.get("proxy_id"):
            conn.execute(
                "UPDATE profiles SET proxy_id=?, updated_at=? WHERE id=?",
                (str(payload["proxy_id"]).strip(), db.now(), profile_id),
            )

        prof = conn.execute(
            "SELECT p.*, px.country AS proxy_country, px.exit_ip FROM profiles p "
            "LEFT JOIN proxies px ON px.id = p.proxy_id WHERE p.id=?",
            (profile_id,),
        ).fetchone()
        if prof is None:
            raise KeyError("所选浏览器窗口不存在")

        existing = conn.execute("SELECT * FROM ecommerce_stores WHERE profile_id=?", (profile_id,)).fetchone()
        conn.execute("DELETE FROM logs WHERE action='ecommerce.store_dismiss' AND target_id=?", (profile_id,))
        store_name = str(payload.get("store_name") or (existing["store_name"] if existing else prof["name"])).strip()
        platform = _normalize_ecom_platform(
            payload.get("platform") or (existing["platform"] if existing else prof["social_platform"]),
            store_name,
        )
        default_seller_url = _ECOM_URL_BY_PLATFORM.get(platform.lower(), "https://sellercentral.amazon.com/")
        seller_url = str(
            payload.get("seller_url") if "seller_url" in payload else (existing["seller_url"] if existing else "")
        ).strip() or default_seller_url
        region = str(
            payload.get("region") or (existing["region"] if existing else (prof["proxy_country"] or "US"))
        ).strip().upper()
        preflight_gate = (
            (1 if payload.get("preflight_gate") else 0)
            if "preflight_gate" in payload
            else (int(existing["preflight_gate"]) if (existing and "preflight_gate" in existing.keys()) else 1)
        )
        raw_role = str(
            payload.get("account_role")
            if "account_role" in payload
            else (existing["account_role"] if (existing and "account_role" in existing.keys()) else "sub")
        ).strip().lower()
        account_role = "master" if raw_role == "master" else "sub"

        score = float(
            payload["account_health_score"]
            if payload.get("account_health_score") is not None
            else (existing["account_health_score"] if existing else 98.0)
        )
        orders_today = max(
            0,
            int(payload["orders_today"]) if payload.get("orders_today") is not None else (existing["orders_today"] if existing else 0),
        )
        gmv_today = max(
            0.0,
            float(payload["gmv_today"]) if payload.get("gmv_today") is not None else (existing["gmv_today"] if existing else 0.0),
        )
        pending_payout = max(
            0.0,
            float(payload["pending_payout"]) if payload.get("pending_payout") is not None else (existing["pending_payout"] if existing else 0.0),
        )
        return_rate = max(
            0.0,
            float(payload["return_rate"]) if payload.get("return_rate") is not None else (existing["return_rate"] if existing else 0.0),
        )
        acos = max(
            0.0,
            float(payload["acos"]) if payload.get("acos") is not None else (existing["acos"] if existing else 0.0),
        )
        unshipped = max(
            0,
            int(payload["unshipped_urgent"]) if payload.get("unshipped_urgent") is not None else (existing["unshipped_urgent"] if existing else 0),
        )
        low_stock = max(
            0,
            int(payload["low_stock_skus"]) if payload.get("low_stock_skus") is not None else (existing["low_stock_skus"] if existing else 0),
        )
        neg_rev = max(
            0,
            int(payload["negative_reviews_7d"]) if payload.get("negative_reviews_7d") is not None else (existing["negative_reviews_7d"] if existing else 0),
        )
        tickets = max(
            0,
            int(payload["unread_tickets"]) if payload.get("unread_tickets") is not None else (existing["unread_tickets"] if existing else 0),
        )

        if "store_guard_enabled" in payload:
            guard_on = 1 if payload.get("store_guard_enabled") else 0
            bound_ip = (
                str(payload.get("bound_exit_ip") if payload.get("bound_exit_ip") is not None else (prof["exit_ip"] or "")).strip()
                if guard_on
                else ""
            )
            conn.execute(
                "UPDATE profiles SET store_guard_enabled=?, bound_exit_ip=?, updated_at=? WHERE id=?",
                (guard_on, bound_ip, db.now(), profile_id),
            )
            prof = conn.execute(
                "SELECT p.*, px.country AS proxy_country, px.exit_ip FROM profiles p "
                "LEFT JOIN proxies px ON px.id = p.proxy_id WHERE p.id=?",
                (profile_id,),
            ).fetchone()

        _code, _msg, notes = audit_store_isolation(conn, prof)
        has_conflict = any("冲突" in n or "未绑定" in n or "漂移" in n for n in notes)
        health_status = _compute_store_health_status(
            has_ip_conflict=has_conflict,
            score=score,
            unshipped_urgent=unshipped,
            unread_tickets=tickets,
            low_stock_skus=low_stock,
            negative_reviews_7d=neg_rev,
        )

        now_iso = db.now()
        if existing:
            conn.execute(
                """
                UPDATE ecommerce_stores
                   SET platform=?, store_name=?, seller_url=?, region=?,
                       preflight_gate=?, account_role=?,
                       account_health_score=?, health_status=?, orders_today=?, gmv_today=?,
                       pending_payout=?, return_rate=?, acos=?,
                       unshipped_urgent=?, low_stock_skus=?, negative_reviews_7d=?, unread_tickets=?,
                       guard_notes=?, last_patrol_at=COALESCE(last_patrol_at, ?), updated_at=?
                 WHERE profile_id=?
                """,
                (
                    platform, store_name, seller_url, region,
                    preflight_gate, account_role,
                    score, health_status, orders_today, gmv_today,
                    pending_payout, return_rate, acos,
                    unshipped, low_stock, neg_rev, tickets,
                    json.dumps(notes, ensure_ascii=False), now_iso, now_iso, profile_id,
                ),
            )
        else:
            sid = _new_id("sto")
            conn.execute(
                """
                INSERT INTO ecommerce_stores (
                  id, profile_id, platform, store_name, seller_url, region,
                  preflight_gate, account_role,
                  account_health_score, health_status, orders_today, gmv_today,
                  pending_payout, return_rate, acos,
                  unshipped_urgent, low_stock_skus, negative_reviews_7d, unread_tickets,
                  guard_notes, last_patrol_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sid, profile_id, platform, store_name, seller_url, region,
                    preflight_gate, account_role,
                    score, health_status, orders_today, gmv_today,
                    pending_payout, return_rate, acos,
                    unshipped, low_stock, neg_rev, tickets,
                    json.dumps(notes, ensure_ascii=False), now_iso, now_iso, now_iso,
                ),
            )
        try:
            pdir = config.stored_profile_directory(profile_id, prof["user_data_dir"])
            bookmarks_warmup.sync_bookmarks_to_chromium_profile(pdir, get_seller_bookmarks(platform, seller_url))
        except Exception:  # noqa: BLE001
            pass
        row = conn.execute(
            """
            SELECT s.*, p.name AS profile_name, p.status AS profile_status,
                   p.store_guard_enabled, p.bound_exit_ip, p.hibernated_at, p.pinned_resident,
                   px.name AS proxy_name, px.exit_ip AS proxy_exit_ip, px.country AS proxy_country
              FROM ecommerce_stores s
              JOIN profiles p ON p.id = s.profile_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
             WHERE s.profile_id = ?
            """,
            (profile_id,),
        ).fetchone()
    return _hydrate_store_row(row)


def should_open_store_gate_by_id(profile_id: str) -> bool:
    """Return True if this profile is an e-commerce store with Pre-Flight Security Gate enabled."""
    try:
        with db.session() as conn:
            _ensure_store_columns(conn)
            row = conn.execute(
                "SELECT preflight_gate FROM ecommerce_stores WHERE profile_id=?",
                (profile_id,),
            ).fetchone()
            return bool(row and int(row["preflight_gate"] or 0) == 1)
    except Exception:  # noqa: BLE001
        return False


def build_workbench_store_gate_context(conn: sqlite3.Connection, profile_id: str) -> dict[str, Any] | None:
    """Return rich Store Security Gate metadata for `web/workbench.html`, or None if not a store."""
    try:
        _ensure_store_columns(conn)
        row = conn.execute(
            """
            SELECT s.*, p.store_guard_enabled, p.bound_exit_ip, p.webrtc_policy,
                   p.browser_language, p.browser_timezone,
                   px.exit_ip AS proxy_exit_ip, px.country AS proxy_country, px.timezone AS proxy_timezone
              FROM ecommerce_stores s
              JOIN profiles p ON p.id = s.profile_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
             WHERE s.profile_id = ?
            """,
            (profile_id,),
        ).fetchone()
    except Exception:  # noqa: BLE001
        return None
    if row is None:
        return None
    plat = str(row["platform"] or "Amazon")
    slug = _ECOM_SLUG_BY_PLATFORM.get(plat.lower(), "amazon")
    default_url = _ECOM_URL_BY_PLATFORM.get(plat.lower(), "https://sellercentral.amazon.com/")
    seller_url = str(row["seller_url"] or "").strip() or default_url
    reg = str(row["region"] or row["proxy_country"] or "US").upper()
    exp_country = "GB" if reg == "UK" else reg
    return {
        "is_store_gate": True,
        "preflight_gate": bool(int(row["preflight_gate"] or 0)),
        "account_role": "master" if str(row["account_role"] or "sub") == "master" else "sub",
        "store_name": str(row["store_name"] or ""),
        "platform": plat,
        "platform_slug": slug,
        "region": reg,
        "expected_country": exp_country,
        "seller_url": seller_url,
        "store_guard_enabled": bool(row["store_guard_enabled"]),
        "bound_exit_ip": str(row["bound_exit_ip"] or row["proxy_exit_ip"] or ""),
        "webrtc_policy": str(row["webrtc_policy"] or "standard"),
        "browser_timezone": str(row["browser_timezone"] or ""),
        "browser_language": str(row["browser_language"] or ""),
        "seller_bookmarks": get_seller_bookmarks(plat, seller_url),
    }


def run_store_preflight(profile_id: str, *, align_environment: bool = True) -> dict[str, Any]:
    """Probe the store's dedicated proxy in real time, verify ASN/ISP purity, and audit 5 isolation gates."""
    ensure_discovered_stores()
    with db.session() as conn:
        _ensure_store_columns(conn)
        prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("店铺浏览器窗口不存在")
        store = conn.execute("SELECT * FROM ecommerce_stores WHERE profile_id=?", (profile_id,)).fetchone()
        if store is None:
            raise KeyError("该窗口尚未纳管为跨境店铺")
        proxy = (
            conn.execute("SELECT * FROM proxies WHERE id=?", (prof["proxy_id"],)).fetchone()
            if prof["proxy_id"]
            else None
        )

    probe: dict[str, Any] = {}
    if proxy is not None:
        probe = proxy_checker.check_and_save(dict(proxy))

    now_iso = db.now()
    with db.session() as conn:
        _ensure_store_columns(conn)
        prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        store = conn.execute("SELECT * FROM ecommerce_stores WHERE profile_id=?", (profile_id,)).fetchone()
        proxy = (
            conn.execute("SELECT * FROM proxies WHERE id=?", (prof["proxy_id"],)).fetchone()
            if prof["proxy_id"]
            else None
        )

        # Optionally auto-align WebRTC + timezone/language + initial IP lock on successful probe
        if align_environment and proxy is not None and probe.get("status") in ("ok", "slow"):
            new_tz = str(probe.get("timezone") or proxy["timezone"] or prof["browser_timezone"] or "")
            new_lang = str(
                geoip.locale_for_country(probe.get("country") or proxy["country"], probe.get("locale"))
                or prof["browser_language"]
                or "en-US"
            )
            new_bound = str(prof["bound_exit_ip"] or "").strip()
            if int(prof["store_guard_enabled"] or 0) == 1 and not new_bound and probe.get("exit_ip"):
                new_bound = str(probe["exit_ip"]).strip()
            conn.execute(
                """
                UPDATE profiles
                   SET webrtc_policy = CASE WHEN webrtc_policy = 'standard' THEN 'proxy' ELSE webrtc_policy END,
                       browser_timezone = CASE WHEN ? != '' THEN ? ELSE browser_timezone END,
                       browser_language = CASE WHEN ? != '' THEN ? ELSE browser_language END,
                       bound_exit_ip = ?,
                       updated_at = ?
                 WHERE id = ?
                """,
                (new_tz, new_tz, new_lang, new_lang, new_bound, now_iso, profile_id),
            )
            prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()

        code, block_msg, notes = audit_store_isolation(conn, prof, proxy)
        exit_ip = str(probe.get("exit_ip") or (proxy["exit_ip"] if proxy else "") or "").strip()
        country = str(probe.get("country") or (proxy["country"] if proxy else "") or "").strip().upper()
        tz = str(probe.get("timezone") or (proxy["timezone"] if proxy else "") or "").strip()
        latency_ms = probe.get("latency_ms") if probe else (proxy["latency_ms"] if proxy else None)
        isp_org = str(probe.get("isp_org") or "").strip()
        ip_type = str(probe.get("ip_type") or "unknown")
        ip_type_label = str(probe.get("ip_type_label") or "待识别网络")

        checks: list[dict[str, str]] = []
        # 1. Proxy Connectivity
        if proxy is None:
            checks.append({"key": "proxy", "status": "block", "label": "代理连通与 IP", "detail": "尚未绑定代理 IP（默认禁止本机网络直连打开）"})
        elif probe.get("status") == "failed":
            checks.append({"key": "proxy", "status": "block", "label": "代理连通与 IP", "detail": f"代理连接失败：{probe.get('error') or '超时或无法连接'}"})
        else:
            ms_txt = f"{latency_ms} ms" if latency_ms is not None else "连通正常"
            checks.append({"key": "proxy", "status": "pass", "label": "代理连通与 IP", "detail": f"出口 {exit_ip}（{country or '未知地区'} · {ms_txt}）"})

        # 2. Same-Platform Shared IP Isolation
        shared_note = next((n for n in notes if "冲突" in n), "")
        if shared_note:
            checks.append({"key": "isolation", "status": "block", "label": "多店防撞 IP", "detail": shared_note})
        else:
            checks.append({"key": "isolation", "status": "pass", "label": "多店防撞 IP", "detail": f"当前 {store['platform']} 无其他店铺共用该代理或出口 IP"})

        # 3. Bound Exit IP Whitelist
        bound_ip = str(prof["bound_exit_ip"] or "").strip()
        if bound_ip and exit_ip and bound_ip != exit_ip:
            checks.append({"key": "whitelist", "status": "block", "label": "固定 IP 锁定", "detail": f"出口 IP 已变动（原锁定 {bound_ip} ≠ 当前 {exit_ip}）"})
        elif bound_ip:
            checks.append({"key": "whitelist", "status": "pass", "label": "固定 IP 锁定", "detail": f"出口与锁定的固定 IP {bound_ip} 完全一致"})
        else:
            checks.append({"key": "whitelist", "status": "warn", "label": "固定 IP 锁定", "detail": "尚未锁定固定出口 IP（建议开启锁定防止 IP 跳变）"})

        # 4. ASN / ISP Purity
        if proxy is None or probe.get("status") == "failed":
            checks.append({"key": "isp", "status": "warn", "label": "网络类型（宽带 / 机房）", "detail": "代理连通后自动识别家庭宽带 ISP 或云服务器机房 IP"})
        elif ip_type == "datacenter":
            checks.append({"key": "isp", "status": "warn", "label": "网络类型（宽带 / 机房）", "detail": f"{ip_type_label}（{isp_org}）· 高风控平台建议使用家庭/静态住宅宽带 IP"})
        elif isp_org:
            checks.append({"key": "isp", "status": "pass", "label": "网络类型（宽带 / 机房）", "detail": f"{ip_type_label}（{isp_org}）"})
        else:
            checks.append({"key": "isp", "status": "pass", "label": "网络类型（宽带 / 机房）", "detail": "代理通信正常（当前查询源未返回运营商名称）"})

        # 5. Timezone / Language / WebRTC Alignment
        webrtc_ok = str(prof["webrtc_policy"] or "standard") in ("proxy", "disabled")
        reg_code = "GB" if str(store["region"] or "US").upper() == "UK" else str(store["region"] or "US").upper()
        region_mismatch = bool(country and reg_code and country != reg_code)
        if not webrtc_ok:
            checks.append({"key": "env", "status": "warn", "label": "时区 · 语言 · WebRTC", "detail": "WebRTC 尚未锁代理，存在局域网真实 IP 泄露风险"})
        elif region_mismatch:
            checks.append({"key": "env", "status": "warn", "label": "时区 · 语言 · WebRTC", "detail": f"代理国家 ({country}) 与登记站点 ({store['region']}) 不一致，请确认是否为跨区运营"})
        else:
            checks.append({
                "key": "env",
                "status": "pass",
                "label": "时区 · 语言 · WebRTC",
                "detail": f"WebRTC 已锁代理 · 时区 {prof['browser_timezone'] or tz or '自动'} · 语言 {prof['browser_language'] or 'en-US'}",
            })

        if any(c["status"] == "block" for c in checks):
            verdict = "block"
        elif any(c["status"] == "warn" for c in checks):
            verdict = "warn"
        else:
            verdict = "pass"

        report = {
            "profile_id": profile_id,
            "store_name": store["store_name"],
            "platform": store["platform"],
            "platform_slug": _ECOM_SLUG_BY_PLATFORM.get(str(store["platform"] or "").lower(), "amazon"),
            "region": store["region"],
            "checked_at": now_iso,
            "verdict": verdict,
            "can_open": code is None and (proxy is not None or not bool(prof["store_guard_enabled"])),
            "blocking_alert": block_msg,
            "exit_ip": exit_ip,
            "country": country,
            "timezone": str(prof["browser_timezone"] or tz or ""),
            "latency_ms": latency_ms,
            "isp_org": isp_org,
            "ip_type": ip_type,
            "ip_type_label": ip_type_label,
            "checks": checks,
        }
        conn.execute(
            "UPDATE ecommerce_stores SET last_preflight=?, guard_notes=?, last_patrol_at=?, updated_at=? WHERE profile_id=?",
            (json.dumps(report, ensure_ascii=False), json.dumps(notes, ensure_ascii=False), now_iso, now_iso, profile_id),
        )
    db.log("ecommerce.preflight", profile_id, {"verdict": verdict, "exit_ip": exit_ip, "ip_type": ip_type})
    return report


def run_all_stores_preflight() -> dict[str, Any]:
    ensure_discovered_stores()
    with db.session() as conn:
        pids = [str(r["profile_id"]) for r in conn.execute("SELECT profile_id FROM ecommerce_stores ORDER BY created_at ASC").fetchall()]
    results = [run_store_preflight(pid, align_environment=True) for pid in pids]
    return {
        "checked_count": len(results),
        "pass_count": sum(1 for r in results if r["verdict"] == "pass"),
        "warn_count": sum(1 for r in results if r["verdict"] == "warn"),
        "block_count": sum(1 for r in results if r["verdict"] == "block"),
        "results": results,
    }


def probe_candidate_proxy_for_ecommerce(payload: dict[str, Any]) -> dict[str, Any]:
    """Parse & probe a pasted proxy string or existing proxy_id, checking store IP collisions."""
    proxy_id = str(payload.get("proxy_id") or "").strip()
    raw_text = str(payload.get("text") or "").strip()

    if proxy_id:
        with db.session() as conn:
            px_row = conn.execute("SELECT * FROM proxies WHERE id=?", (proxy_id,)).fetchone()
        if px_row is None:
            raise KeyError("所选代理不存在")
        probe = proxy_checker.check_and_save(dict(px_row))
        parsed_meta = {
            "proxy_id": proxy_id,
            "name": px_row["name"],
            "protocol": px_row["protocol"],
            "host": px_row["host"],
            "port": int(px_row["port"]),
            "username": px_row["username"] or "",
        }
    elif raw_text:
        parsed = proxy_parser.parse_proxy_text(raw_text)
        enc_pw = secret_store.encrypt(parsed["password"]) if parsed.get("password") else None
        probe = proxy_checker.check_proxy(
            parsed["protocol"],
            parsed["host"],
            int(parsed["port"]),
            parsed.get("username"),
            enc_pw,
            channel=parsed.get("channel"),
        )
        parsed_meta = {
            "proxy_id": "",
            "name": parsed["name"],
            "protocol": parsed["protocol"],
            "host": parsed["host"],
            "port": int(parsed["port"]),
            "username": parsed.get("username") or "",
        }
    else:
        raise ValueError("请粘贴代理配置串或选择已有独享代理")

    exit_ip = str(probe.get("exit_ip") or "").strip()
    colliding_stores: list[dict[str, str]] = []
    with db.session() as conn:
        rows = conn.execute(
            """
            SELECT s.store_name, s.platform, s.region, p.bound_exit_ip,
                   px.host, px.port, px.exit_ip AS proxy_exit_ip
              FROM ecommerce_stores s
              JOIN profiles p ON p.id = s.profile_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
            """
        ).fetchall()
        for r in rows:
            same_ip = bool(exit_ip and (exit_ip == str(r["proxy_exit_ip"] or "") or exit_ip == str(r["bound_exit_ip"] or "")))
            same_ep = bool(
                r["host"]
                and str(r["host"]).lower() == str(parsed_meta["host"]).lower()
                and int(r["port"] or 0) == int(parsed_meta["port"])
            )
            if same_ip or same_ep:
                colliding_stores.append({
                    "store_name": str(r["store_name"]),
                    "platform": str(r["platform"]),
                    "region": str(r["region"] or "US"),
                })

    return {
        "parsed": parsed_meta,
        "probe": probe,
        "colliding_stores": colliding_stores,
        "has_collision": len(colliding_stores) > 0,
    }


def bind_probed_proxy_to_store(profile_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Create (or reuse) a proxy, bind it to the target store window, lock Iron Gate, and run preflight."""
    proxy_id = str(payload.get("proxy_id") or "").strip()
    raw_text = str(payload.get("text") or "").strip()
    custom_name = str(payload.get("name") or "").strip()

    with db.session() as conn:
        prof = conn.execute("SELECT id, name, status FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("目标店铺窗口不存在")
        if prof["status"] == "running":
            raise ValueError("请先关闭该店铺浏览器窗口后再换绑独享代理")

        if not proxy_id:
            if not raw_text:
                raise ValueError("请先粘贴代理配置串或选择已有代理")
            parsed = proxy_parser.parse_proxy_text(raw_text)
            dup = conn.execute(
                "SELECT id FROM proxies WHERE protocol=? AND host=? AND port=? AND COALESCE(username,'')=?",
                (parsed["protocol"], parsed["host"], int(parsed["port"]), parsed.get("username") or ""),
            ).fetchone()
            if dup is not None:
                proxy_id = str(dup["id"])
            else:
                proxy_id = f"px_{os.urandom(6).hex()}"
                ts = db.now()
                enc_pw = secret_store.encrypt(parsed["password"]) if parsed.get("password") else None
                conn.execute(
                    """
                    INSERT INTO proxies (id, name, protocol, host, port, username, password, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'unchecked', ?, ?)
                    """,
                    (
                        proxy_id,
                        custom_name or parsed["name"],
                        parsed["protocol"],
                        parsed["host"],
                        int(parsed["port"]),
                        parsed.get("username"),
                        enc_pw,
                        ts,
                        ts,
                    ),
                )

        conn.execute(
            "UPDATE profiles SET proxy_id=?, store_guard_enabled=1, bound_exit_ip='', updated_at=? WHERE id=?",
            (proxy_id, db.now(), profile_id),
        )

    return run_store_preflight(profile_id, align_environment=True)


def delete_store(store_id: str) -> bool:
    pid = ""
    with db.session() as conn:
        row = conn.execute("SELECT profile_id FROM ecommerce_stores WHERE id=? OR profile_id=?", (store_id, store_id)).fetchone()
        if row is not None:
            pid = str(row["profile_id"] or "")
        deleted = conn.execute("DELETE FROM ecommerce_stores WHERE id=? OR profile_id=?", (store_id, store_id)).rowcount
        if deleted and pid:
            conn.execute(
                "UPDATE profiles SET store_guard_enabled=0, bound_exit_ip='', updated_at=? WHERE id=?",
                (db.now(), pid),
            )
    if deleted and pid:
        db.log("ecommerce.store_dismiss", pid, {"store_id": store_id})
    return bool(deleted)


def _extract_seller_metrics_from_text(text: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not text:
        return out
    m_orders = re.search(r"(?:Orders\s+today|今日订单|待发货订单)\s*[:：]?\s*(\d{1,6})", text, re.IGNORECASE)
    if m_orders:
        out["orders_today"] = int(m_orders.group(1))
    m_gmv = re.search(
        r"(?:Sales\s+today|Today's\s+sales|今日销售额|GMV)\s*[:：]?\s*(?:US\$|\$|€|£|¥)?\s*(\d[\d,]*(?:\.\d{1,2})?)",
        text,
        re.IGNORECASE,
    )
    if m_gmv:
        out["gmv_today"] = float(m_gmv.group(1).replace(",", ""))
    m_unshipped = re.search(r"(?:Unshipped|即将逾期|待发货)\s*[:：]?\s*(\d{1,5})", text, re.IGNORECASE)
    if m_unshipped:
        out["unshipped_urgent"] = int(m_unshipped.group(1))
    return out


def patrol_store(profile_id: str, *, auto_launch_slice: bool = False) -> dict[str, Any]:
    from . import launcher

    ensure_discovered_stores()
    with db.session() as conn:
        prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("店铺环境不存在")
        store = conn.execute("SELECT * FROM ecommerce_stores WHERE profile_id=?", (profile_id,)).fetchone()
        sess = conn.execute(
            "SELECT id FROM sessions WHERE profile_id=? AND state IN ('starting','running') LIMIT 1",
            (profile_id,),
        ).fetchone()
        code, block_msg, notes = audit_store_isolation(conn, prof)

    has_conflict = bool(code) or any("冲突" in n or "未绑定" in n or "漂移" in n for n in notes)
    extracted: dict[str, Any] = {}
    was_running = sess is not None
    launched_temp = False

    if not has_conflict and (was_running or auto_launch_slice):
        try:
            if not was_running and auto_launch_slice:
                memory_governor.acquire_lease(profile_id, "ecom_patrol")
                memory_governor.ensure_capacity_for_launch(profile_id, force_evict_idle=True)
                launcher.launch(profile_id, actor="ecom_patrol", background=True)
                launched_temp = True
                time.sleep(0.8)

            profile_dir = config.stored_profile_directory(profile_id, prof["user_data_dir"])
            if store and store["seller_url"] and launched_temp:
                try:
                    cdp.navigate(profile_dir, store["seller_url"], wait_until="domcontentloaded", timeout=15.0)
                except Exception:  # noqa: BLE001
                    pass
            snap = cdp.snapshot(profile_dir, max_elements=80, include_text=True)
            extracted = _extract_seller_metrics_from_text(str(snap.get("text") or ""))
        except Exception:  # noqa: BLE001
            pass
        finally:
            if launched_temp:
                memory_governor.release_lease(profile_id)
                if not int(prof["pinned_resident"] or 0):
                    try:
                        memory_governor.hibernate_profile(profile_id, reason="ecom_patrol_swap", force=False)
                    except Exception:  # noqa: BLE001
                        pass

    payload: dict[str, Any] = {"profile_id": profile_id, **extracted}
    res = upsert_store(payload)
    with db.session() as conn:
        conn.execute(
            "UPDATE ecommerce_stores SET last_patrol_at=?, updated_at=? WHERE profile_id=?",
            (db.now(), db.now(), profile_id),
        )
    res["last_patrol_at"] = db.now()
    res["blocking_alert"] = block_msg
    return res


def patrol_all_stores(*, auto_launch_slice: bool = False) -> dict[str, Any]:
    ensure_discovered_stores()
    with db.session() as conn:
        rows = conn.execute("SELECT profile_id FROM ecommerce_stores ORDER BY created_at ASC").fetchall()
    results: list[dict[str, Any]] = []
    for r in rows:
        try:
            results.append(patrol_store(r["profile_id"], auto_launch_slice=auto_launch_slice))
        except Exception:  # noqa: BLE001
            pass
    return {"patrolled_count": len(results), "stores": results}


# ---------------------------------------------------------------------------
# 2. Core Listing Anti-Hijack, Cease & Desist & Review Scraper Bridge
# ---------------------------------------------------------------------------

def _hydrate_listing_row(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["hijack_alert"] = bool(d.get("hijack_alert", 0))
    return d


def list_listing_monitors(platform: str = "all") -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if platform and platform != "all":
        clauses.append("LOWER(m.platform) = LOWER(?)")
        params.append(platform)
    where_sql = " AND ".join(clauses)
    with db.session() as conn:
        rows = conn.execute(
            f"""
            SELECT m.*, p.name AS scout_profile_name
              FROM ecommerce_listing_monitors m
              LEFT JOIN profiles p ON p.id = m.scout_profile_id
             WHERE {where_sql}
             ORDER BY m.hijack_alert DESC, m.updated_at DESC
            """,
            tuple(params),
        ).fetchall()
    return [_hydrate_listing_row(r) for r in rows]


def create_listing_monitor(payload: dict[str, Any]) -> dict[str, Any]:
    sku_or_asin = str(payload.get("sku_or_asin") or "").strip()
    product_title = str(payload.get("product_title") or "").strip()
    if not sku_or_asin or not product_title:
        raise ValueError("请填写 ASIN / SKU 编号与商品标题")

    platform = _normalize_ecom_platform(
        payload.get("platform") or "Amazon", product_title, str(payload.get("product_url") or "")
    )
    product_url = str(payload.get("product_url") or "").strip()
    if not product_url and platform == "Amazon" and re.match(r"^B0[A-Z0-9]{8}$", sku_or_asin.upper()):
        product_url = f"https://www.amazon.com/dp/{sku_or_asin.upper()}"

    scout_pid = str(payload.get("scout_profile_id") or "").strip() or None
    with db.session() as conn:
        if scout_pid:
            sprof = conn.execute("SELECT name, store_guard_enabled FROM profiles WHERE id=?", (scout_pid,)).fetchone()
            if sprof and int(sprof["store_guard_enabled"] or 0) == 1:
                raise ValueError(
                    f"防关联保护拦截：严禁使用主力店铺窗口「{sprof['name']}」去抓取前台竞品/跟卖页，请选择普通买家侦察号"
                )

        our_price = max(0.0, float(payload.get("our_price") or 0.0))
        buybox_price = max(
            0.0, float(payload["buybox_price"]) if payload.get("buybox_price") is not None else our_price
        )
        seller_count = max(1, int(payload.get("seller_count") or 1))
        hijacker_names = str(payload.get("hijacker_names") or "").strip()
        bsr_rank = max(0, int(payload.get("bsr_rank") or 0))
        rating = max(0.0, min(5.0, float(payload["rating"]) if payload.get("rating") is not None else 4.8))
        review_count = max(0, int(payload.get("review_count") or 0))

        hijack_alert = 1 if (
            payload.get("hijack_alert")
            or seller_count > 1
            or (our_price > 0 and 0 < buybox_price < our_price * 0.96)
        ) else 0

        mid = _new_id("lst")
        now_iso = db.now()
        conn.execute(
            """
            INSERT INTO ecommerce_listing_monitors (
              id, platform, sku_or_asin, product_title, product_url, scout_profile_id,
              our_price, buybox_price, seller_count, hijack_alert, hijacker_names,
              bsr_rank, rating, review_count, last_checked_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mid, platform, sku_or_asin, product_title[:160], product_url, scout_pid,
                our_price, buybox_price, seller_count, hijack_alert, hijacker_names,
                bsr_rank, rating, review_count, now_iso, now_iso, now_iso,
            ),
        )
        row = conn.execute(
            """
            SELECT m.*, p.name AS scout_profile_name
              FROM ecommerce_listing_monitors m
              LEFT JOIN profiles p ON p.id = m.scout_profile_id
             WHERE m.id = ?
            """,
            (mid,),
        ).fetchone()
    db.log("ecommerce.listing_create", mid, {"sku_or_asin": sku_or_asin, "hijack_alert": bool(hijack_alert)})
    return _hydrate_listing_row(row)


def update_listing_monitor(item_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM ecommerce_listing_monitors WHERE id=?", (item_id,)).fetchone()
        if cur is None:
            raise KeyError("监控条目不存在")
        our_price = float(payload["our_price"]) if payload.get("our_price") is not None else float(cur["our_price"])
        buybox_price = float(payload["buybox_price"]) if payload.get("buybox_price") is not None else float(cur["buybox_price"])
        seller_count = int(payload["seller_count"]) if payload.get("seller_count") is not None else int(cur["seller_count"])
        hijacker_names = str(payload["hijacker_names"]).strip() if "hijacker_names" in payload else str(cur["hijacker_names"] or "")
        bsr_rank = int(payload["bsr_rank"]) if payload.get("bsr_rank") is not None else int(cur["bsr_rank"])
        rating = float(payload["rating"]) if payload.get("rating") is not None else float(cur["rating"])
        review_count = int(payload["review_count"]) if payload.get("review_count") is not None else int(cur["review_count"] or 0)
        hijack_alert = 1 if (
            seller_count > 1 or (our_price > 0 and 0 < buybox_price < our_price * 0.96)
        ) else 0
        now_iso = db.now()
        conn.execute(
            """
            UPDATE ecommerce_listing_monitors
               SET our_price=?, buybox_price=?, seller_count=?, hijack_alert=?, hijacker_names=?,
                   bsr_rank=?, rating=?, review_count=?, last_checked_at=?, updated_at=?
             WHERE id=?
            """,
            (
                our_price, buybox_price, seller_count, hijack_alert, hijacker_names,
                bsr_rank, rating, review_count, now_iso, now_iso, item_id,
            ),
        )
        row = conn.execute(
            """
            SELECT m.*, p.name AS scout_profile_name
              FROM ecommerce_listing_monitors m
              LEFT JOIN profiles p ON p.id = m.scout_profile_id
             WHERE m.id = ?
            """,
            (item_id,),
        ).fetchone()
    return _hydrate_listing_row(row)


def delete_listing_monitor(item_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM ecommerce_listing_monitors WHERE id=?", (item_id,)).rowcount
    return bool(deleted)


def generate_hijack_warning_letter(item_id: str, brand_name: str = "Our Registered Brand") -> dict[str, Any]:
    """Generate a formal Cease & Desist notice + Test Buy evidence checklist for hijacked ASIN/SKU."""
    with db.session() as conn:
        item = conn.execute("SELECT * FROM ecommerce_listing_monitors WHERE id=?", (item_id,)).fetchone()
    if item is None:
        raise KeyError("监控商品不存在")
    brand = (brand_name or "").strip() or "Our Registered Brand"
    hijacker = str(item["hijacker_names"] or "Unauthorized Seller").strip()
    letter = (
        f"Subject: Urgent Notice of Unauthorized Listing & Trademark Infringement — {item['platform']} {item['sku_or_asin']}\n\n"
        f"To {hijacker},\n\n"
        f"We are writing as the exclusive trademark owner and manufacturer of {brand} ({item['product_title']}, "
        f"ID: {item['sku_or_asin']}). We do not distribute through unauthorized resellers, and any unit sold by "
        f"your storefront lacks manufacturer warranty, authenticity verification, and safety certification — "
        f"rendering it materially different from the genuine {brand} product.\n\n"
        f"Please remove your offer from {item['sku_or_asin']} (current BuyBox price ${float(item['buybox_price']):.2f} vs "
        f"MSRP ${float(item['our_price']):.2f}) within 24 hours. If the unauthorized offer remains active, we will "
        f"complete a documented Test Buy inspection and submit a formal intellectual property & counterfeit report "
        f"through Brand Registry.\n\n"
        f"Sincerely,\nBrand Protection Team — {brand}"
    )
    checklist = [
        "1. 使用非店铺独立买家窗口截图对方 Seller Profile、Business Address 与跟卖报价",
        "2. 先通过买家号发送本封站内 Cease & Desist 警告信（严禁包含威胁或辱骂字眼，保持客观法务措辞）",
        "3. 若 24 小时未下架，用买家号执行 Test Buy 下单留存 Order ID，收货拍摄包装/钢印/UPC 差异对比照并提交 Brand Registry",
    ]
    return {"item_id": item_id, "sku_or_asin": item["sku_or_asin"], "letter": letter, "checklist": checklist}


def dispatch_listing_review_scrape(item_id: str) -> dict[str, Any]:
    """Create a Scraper Hub `ecommerce_product_reviews` job directly from a monitored listing."""
    from . import scraper_ops

    with db.session() as conn:
        item = conn.execute("SELECT * FROM ecommerce_listing_monitors WHERE id=?", (item_id,)).fetchone()
    if item is None:
        raise KeyError("监控商品不存在")
    target_url = str(item["product_url"] or "").strip()
    if not target_url:
        raise ValueError("该监控条目未配置商品 URL，请先补充前台商品链接")

    pool = [item["scout_profile_id"]] if item["scout_profile_id"] else []
    job = scraper_ops.create_job(
        {
            "name": f"差评痛点拆解 · {item['sku_or_asin']}",
            "template_key": "ecommerce_product_reviews",
            "target_urls": [target_url],
            "pool_profile_ids": pool,
            "rotate_every_n_urls": 5,
            "scroll_rounds": 3,
            "swap_out_after": True,
        }
    )
    return job


# ---------------------------------------------------------------------------
# 3. Unit Economics, FBA/Affiliate Commission & Break-Even ROAS Calculator
# ---------------------------------------------------------------------------

def calculate_unit_economics(payload: dict[str, Any]) -> dict[str, Any]:
    """Compute exact unit profit, net margin %, ROI %, break-even price, and break-even ROAS."""
    fx_rate = max(0.01, float(payload.get("fx_rate") or 7.20))
    sale_price = max(0.0, float(payload.get("sale_price") or 0.0))
    cogs_cny = max(0.0, float(payload.get("cogs_cny") or 0.0))
    first_leg_cny = max(0.0, float(payload.get("first_leg_cny") or 0.0))
    fulfillment_fee = max(0.0, float(payload.get("fulfillment_fee") or 0.0))
    platform_fee_pct = max(0.0, min(95.0, float(payload.get("platform_fee_pct") if payload.get("platform_fee_pct") is not None else 15.0)))
    affiliate_or_ad_pct = max(0.0, min(95.0, float(payload.get("affiliate_or_ad_pct") if payload.get("affiliate_or_ad_pct") is not None else 12.0)))
    return_rate_pct = max(0.0, min(95.0, float(payload.get("return_rate_pct") if payload.get("return_rate_pct") is not None else 4.0)))
    other_cost = max(0.0, float(payload.get("other_cost") or 0.0))

    landed_cogs_usd = (cogs_cny + first_leg_cny) / fx_rate
    fixed_unit_cost = landed_cogs_usd + fulfillment_fee + other_cost

    platform_fee_usd = sale_price * (platform_fee_pct / 100.0)
    ad_or_aff_usd = sale_price * (affiliate_or_ad_pct / 100.0)
    return_loss_usd = sale_price * (return_rate_pct / 100.0)

    total_cost_usd = fixed_unit_cost + platform_fee_usd + ad_or_aff_usd + return_loss_usd
    net_profit_usd = sale_price - total_cost_usd
    net_profit_cny = net_profit_usd * fx_rate

    margin_pct = (net_profit_usd / sale_price * 100.0) if sale_price > 0 else 0.0
    roi_pct = (net_profit_usd / landed_cogs_usd * 100.0) if landed_cogs_usd > 0 else 0.0

    keep_ratio = 1.0 - (platform_fee_pct + affiliate_or_ad_pct + return_rate_pct) / 100.0
    breakeven_price = (fixed_unit_cost / keep_ratio) if keep_ratio > 0.02 else 0.0

    # Break-even ROAS = 1 / (gross margin ratio before ad/affiliate spend)
    pre_ad_margin_ratio = (
        (sale_price - fixed_unit_cost - platform_fee_usd - return_loss_usd) / sale_price
        if sale_price > 0
        else 0.0
    )
    breakeven_roas = (1.0 / pre_ad_margin_ratio) if pre_ad_margin_ratio > 0.02 else 0.0
    max_cpa_usd = max(0.0, sale_price - fixed_unit_cost - platform_fee_usd - return_loss_usd)

    return {
        "fx_rate": round(fx_rate, 4),
        "sale_price": round(sale_price, 2),
        "cogs_cny": round(cogs_cny, 2),
        "first_leg_cny": round(first_leg_cny, 2),
        "landed_cogs_usd": round(landed_cogs_usd, 2),
        "fulfillment_fee": round(fulfillment_fee, 2),
        "platform_fee_pct": round(platform_fee_pct, 2),
        "platform_fee_usd": round(platform_fee_usd, 2),
        "affiliate_or_ad_pct": round(affiliate_or_ad_pct, 2),
        "ad_or_aff_usd": round(ad_or_aff_usd, 2),
        "return_rate_pct": round(return_rate_pct, 2),
        "return_loss_usd": round(return_loss_usd, 2),
        "other_cost": round(other_cost, 2),
        "total_cost_usd": round(total_cost_usd, 2),
        "net_profit_usd": round(net_profit_usd, 2),
        "net_profit_cny": round(net_profit_cny, 2),
        "margin_pct": round(margin_pct, 2),
        "roi_pct": round(roi_pct, 2),
        "breakeven_price": round(breakeven_price, 2),
        "breakeven_roas": round(breakeven_roas, 2),
        "max_cpa_usd": round(max_cpa_usd, 2),
    }


def list_profit_models(stage: str = "all") -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if stage and stage != "all":
        clauses.append("stage = ?")
        params.append(stage)
    where_sql = " AND ".join(clauses)
    with db.session() as conn:
        rows = conn.execute(
            f"SELECT * FROM ecommerce_profit_models WHERE {where_sql} ORDER BY updated_at DESC",
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def create_profit_model(payload: dict[str, Any]) -> dict[str, Any]:
    sku_name = str(payload.get("sku_name") or "").strip()
    if not sku_name:
        raise ValueError("请填写选品名称或 SKU 编号")
    platform = _normalize_ecom_platform(payload.get("platform") or "Amazon", sku_name)
    currency = str(payload.get("currency") or "USD").strip().upper() or "USD"
    stage = str(payload.get("stage") or "evaluating").strip()
    if stage not in ("evaluating", "sampling", "launched", "dropped"):
        stage = "evaluating"

    calc = calculate_unit_economics(payload)
    mid = _new_id("prf")
    now_iso = db.now()
    with db.session() as conn:
        conn.execute(
            """
            INSERT INTO ecommerce_profit_models (
              id, sku_name, platform, currency, fx_rate, sale_price, cogs_cny, first_leg_cny,
              fulfillment_fee, platform_fee_pct, affiliate_or_ad_pct, return_rate_pct, other_cost,
              net_profit_usd, margin_pct, roi_pct, breakeven_price, breakeven_roas,
              stage, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mid,
                sku_name[:140],
                platform,
                currency,
                calc["fx_rate"],
                calc["sale_price"],
                calc["cogs_cny"],
                calc["first_leg_cny"],
                calc["fulfillment_fee"],
                calc["platform_fee_pct"],
                calc["affiliate_or_ad_pct"],
                calc["return_rate_pct"],
                calc["other_cost"],
                calc["net_profit_usd"],
                calc["margin_pct"],
                calc["roi_pct"],
                calc["breakeven_price"],
                calc["breakeven_roas"],
                stage,
                str(payload.get("notes") or "").strip(),
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM ecommerce_profit_models WHERE id=?", (mid,)).fetchone()
    db.log("ecommerce.profit_model_save", mid, {"sku_name": sku_name, "margin_pct": calc["margin_pct"]})
    return dict(row)


def update_profit_model_stage(model_id: str, stage: str) -> dict[str, Any]:
    if stage not in ("evaluating", "sampling", "launched", "dropped"):
        raise ValueError("无效的选品阶段")
    with db.session() as conn:
        cur = conn.execute("SELECT id FROM ecommerce_profit_models WHERE id=?", (model_id,)).fetchone()
        if cur is None:
            raise KeyError("选品测算记录不存在")
        conn.execute(
            "UPDATE ecommerce_profit_models SET stage=?, updated_at=? WHERE id=?",
            (stage, db.now(), model_id),
        )
        row = conn.execute("SELECT * FROM ecommerce_profit_models WHERE id=?", (model_id,)).fetchone()
    return dict(row)


def delete_profit_model(model_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM ecommerce_profit_models WHERE id=?", (model_id,)).rowcount
    return bool(deleted)


# ---------------------------------------------------------------------------
# 4. VOC Compliant After-Sales Tickets & Creator Affiliate Seeding
# ---------------------------------------------------------------------------

def build_compliant_voc_reply(
    *,
    ticket_type: str,
    buyer_handle: str,
    order_or_asin: str,
    content: str,
) -> str:
    """Draft a warm, platform-compliant buyer resolution message (zero review-manipulation risk)."""
    buyer = (buyer_handle or "Customer").strip()
    ref = f" (Ref: {order_or_asin})" if order_or_asin else ""
    low = (content or "").lower()

    if ticket_type == "return_dispute" or any(k in low for k in ("broken", "defective", "dead", "damaged", "missing")):
        return (
            f"Hello {buyer}, thank you for contacting us{ref}. We sincerely apologize that your item arrived "
            "with an issue. We have authorized a hassle-free replacement unit or full refund — please reply "
            "with your preference and shipping confirmation, and we will dispatch it within 1 business day."
        )
    if ticket_type == "buyer_message":
        return (
            f"Hello {buyer}, thanks for reaching out{ref}! Here are the details regarding your inquiry. "
            "Please let us know if you need quick-start setup steps or compatibility assistance — our support "
            "team responds within 12 hours."
        )
    if ticket_type == "policy_warning":
        return (
            "Root-Cause & Corrective Action Plan (POA) Draft: 1) Identified root cause in listing/fulfillment documentation; "
            "2) Immediately audited affected inventory and updated compliance attributes; "
            "3) Implemented pre-shipment QC verification to prevent recurrence."
        )
    return (
        f"Hello {buyer}, we truly appreciate you sharing your experience{ref} and apologize that the product "
        "did not meet expectations. Our engineering support team would like to help troubleshoot or arrange a "
        "complimentary warranty replacement — please message us via official Order Support if we can assist."
    )


def validate_voc_reply_compliance(reply_text: str) -> None:
    """Block prohibited review-manipulation phrases that trigger Amazon/TikTok account suspension."""
    low = (reply_text or "").lower()
    for bad in _PROHIBITED_VOC_PHRASES:
        if bad in low:
            raise ValueError(
                f"平台合规红线拦截：回复草稿包含疑似诱导改评/删差评敏感词（{bad}），极易触发操纵评论封店，请使用纯净售后关怀措辞"
            )


def list_voc_tickets(status: str = "all") -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if status and status != "all":
        clauses.append("t.status = ?")
        params.append(status)
    where_sql = " AND ".join(clauses)
    with db.session() as conn:
        rows = conn.execute(
            f"""
            SELECT t.*, p.name AS profile_name
              FROM ecommerce_voc_tickets t
              LEFT JOIN profiles p ON p.id = t.profile_id
             WHERE {where_sql}
             ORDER BY
               CASE t.status WHEN 'pending' THEN 0 WHEN 'replied' THEN 1 ELSE 2 END,
               CASE t.severity WHEN 'urgent_sla' THEN 0 WHEN 'high' THEN 1 ELSE 2 END,
               t.created_at DESC
            """,
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def create_voc_ticket(payload: dict[str, Any]) -> dict[str, Any]:
    content = str(payload.get("content") or "").strip()
    if not content:
        raise ValueError("请填写客诉、买家站内信或差评内容")
    ticket_type = str(payload.get("ticket_type") or "negative_review").strip()
    if ticket_type not in ("negative_review", "buyer_message", "return_dispute", "policy_warning"):
        ticket_type = "negative_review"

    rating = max(1, min(5, int(payload.get("rating") or (5 if ticket_type == "buyer_message" else 1))))
    severity = str(payload.get("severity") or "").strip()
    if severity not in ("urgent_sla", "high", "normal"):
        severity = "urgent_sla" if ticket_type in ("buyer_message", "return_dispute", "policy_warning") else ("high" if rating <= 2 else "normal")

    profile_id = str(payload.get("profile_id") or "").strip() or None
    store_name = str(payload.get("store_name") or "").strip()
    platform = _normalize_ecom_platform(payload.get("platform") or "Amazon", store_name)

    with db.session() as conn:
        if profile_id and not store_name:
            srow = conn.execute("SELECT store_name, platform FROM ecommerce_stores WHERE profile_id=?", (profile_id,)).fetchone()
            if srow:
                store_name = srow["store_name"]
                platform = srow["platform"]

        buyer_handle = str(payload.get("buyer_handle") or "Buyer").strip()
        order_or_asin = str(payload.get("order_or_asin") or "").strip()
        custom_reply = str(payload.get("compliant_reply") or "").strip()
        if custom_reply:
            validate_voc_reply_compliance(custom_reply)
            reply = custom_reply
        else:
            reply = build_compliant_voc_reply(
                ticket_type=ticket_type,
                buyer_handle=buyer_handle,
                order_or_asin=order_or_asin,
                content=content,
            )

        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()
        sla_due = (now_dt + timedelta(hours=24)).isoformat() if severity == "urgent_sla" else None
        tid = _new_id("voc")
        conn.execute(
            """
            INSERT INTO ecommerce_voc_tickets (
              id, profile_id, store_name, platform, ticket_type, severity,
              order_or_asin, buyer_handle, rating, content, compliant_reply,
              sla_due_at, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                tid, profile_id, store_name or platform, platform, ticket_type, severity,
                order_or_asin, buyer_handle, rating, content, reply, sla_due, now_iso, now_iso,
            ),
        )
        row = conn.execute(
            "SELECT t.*, p.name AS profile_name FROM ecommerce_voc_tickets t "
            "LEFT JOIN profiles p ON p.id = t.profile_id WHERE t.id=?",
            (tid,),
        ).fetchone()
    return dict(row)


def update_voc_ticket(ticket_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM ecommerce_voc_tickets WHERE id=?", (ticket_id,)).fetchone()
        if cur is None:
            raise KeyError("售后工单不存在")
        status = str(payload.get("status") or cur["status"]).strip()
        if status not in ("pending", "replied", "resolved"):
            raise ValueError("无效的工单状态")
        reply = str(payload["compliant_reply"]).strip() if "compliant_reply" in payload else str(cur["compliant_reply"])
        validate_voc_reply_compliance(reply)
        conn.execute(
            "UPDATE ecommerce_voc_tickets SET status=?, compliant_reply=?, updated_at=? WHERE id=?",
            (status, reply, db.now(), ticket_id),
        )
        row = conn.execute(
            "SELECT t.*, p.name AS profile_name FROM ecommerce_voc_tickets t "
            "LEFT JOIN profiles p ON p.id = t.profile_id WHERE t.id=?",
            (ticket_id,),
        ).fetchone()
    return dict(row)


def delete_voc_ticket(ticket_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM ecommerce_voc_tickets WHERE id=?", (ticket_id,)).rowcount
    return bool(deleted)


def list_affiliate_seeds(stage: str = "all") -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if stage and stage != "all":
        clauses.append("a.stage = ?")
        params.append(stage)
    where_sql = " AND ".join(clauses)
    with db.session() as conn:
        rows = conn.execute(
            f"""
            SELECT a.*, p.name AS store_profile_name
              FROM ecommerce_affiliate_seeds a
              LEFT JOIN profiles p ON p.id = a.store_profile_id
             WHERE {where_sql}
             ORDER BY a.gmv_driven DESC, a.updated_at DESC
            """,
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def create_affiliate_seed(payload: dict[str, Any]) -> dict[str, Any]:
    creator = str(payload.get("creator_handle") or "").strip()
    sku = str(payload.get("product_sku") or "").strip()
    if not creator or not sku:
        raise ValueError("请填写带货达人账号与寄样商品名称/SKU")
    if not creator.startswith("@"):
        creator = "@" + creator
    stage = str(payload.get("stage") or "outreach").strip()
    if stage not in ("outreach", "shipped", "delivered", "posted", "converting"):
        stage = "outreach"

    store_pid = str(payload.get("store_profile_id") or "").strip() or None
    platform = _normalize_ecom_platform(payload.get("platform") or "TikTok Shop", sku)
    aid = _new_id("aff")
    now_iso = db.now()
    with db.session() as conn:
        conn.execute(
            """
            INSERT INTO ecommerce_affiliate_seeds (
              id, store_profile_id, platform, creator_handle, product_sku,
              commission_pct, sample_tracking_no, stage, video_url,
              orders_driven, gmv_driven, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                aid,
                store_pid,
                platform,
                creator[:80],
                sku[:120],
                max(0.0, min(80.0, float(payload.get("commission_pct") if payload.get("commission_pct") is not None else 15.0))),
                str(payload.get("sample_tracking_no") or "").strip(),
                stage,
                str(payload.get("video_url") or "").strip(),
                max(0, int(payload.get("orders_driven") or 0)),
                max(0.0, float(payload.get("gmv_driven") or 0.0)),
                str(payload.get("notes") or "").strip(),
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute(
            "SELECT a.*, p.name AS store_profile_name FROM ecommerce_affiliate_seeds a "
            "LEFT JOIN profiles p ON p.id = a.store_profile_id WHERE a.id=?",
            (aid,),
        ).fetchone()
    return dict(row)


def update_affiliate_seed(seed_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM ecommerce_affiliate_seeds WHERE id=?", (seed_id,)).fetchone()
        if cur is None:
            raise KeyError("达人寄样记录不存在")
        stage = str(payload.get("stage") or cur["stage"]).strip()
        if stage not in ("outreach", "shipped", "delivered", "posted", "converting"):
            raise ValueError("无效的寄样履约阶段")
        tracking = str(payload["sample_tracking_no"]).strip() if "sample_tracking_no" in payload else str(cur["sample_tracking_no"])
        orders = int(payload["orders_driven"]) if payload.get("orders_driven") is not None else int(cur["orders_driven"])
        gmv = float(payload["gmv_driven"]) if payload.get("gmv_driven") is not None else float(cur["gmv_driven"])
        conn.execute(
            """
            UPDATE ecommerce_affiliate_seeds
               SET stage=?, sample_tracking_no=?, orders_driven=?, gmv_driven=?, updated_at=?
             WHERE id=?
            """,
            (stage, tracking, orders, gmv, db.now(), seed_id),
        )
        row = conn.execute(
            "SELECT a.*, p.name AS store_profile_name FROM ecommerce_affiliate_seeds a "
            "LEFT JOIN profiles p ON p.id = a.store_profile_id WHERE a.id=?",
            (seed_id,),
        ).fetchone()
    return dict(row)


def delete_affiliate_seed(seed_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM ecommerce_affiliate_seeds WHERE id=?", (seed_id,)).rowcount
    return bool(deleted)


# ---------------------------------------------------------------------------
# Unified Dashboard & Exports
# ---------------------------------------------------------------------------

def get_ecommerce_dashboard(platform: str = "all") -> dict[str, Any]:
    ensure_discovered_stores()
    with db.session() as conn:
        rows = conn.execute(
            """
            SELECT s.*, p.name AS profile_name, p.status AS profile_status,
                   p.user_data_dir,
                   p.proxy_id, p.social_platform, p.account_username, p.account_password,
                   p.totp_secret,
                   p.store_guard_enabled, p.bound_exit_ip, p.hibernated_at, p.pinned_resident,
                   p.webrtc_policy, p.browser_language, p.browser_timezone,
                   px.name AS proxy_name, px.host AS proxy_host, px.port AS proxy_port,
                   px.protocol AS proxy_protocol, px.exit_ip AS proxy_exit_ip,
                   px.country AS proxy_country, px.status AS proxy_status,
                   px.latency_ms AS proxy_latency_ms
              FROM ecommerce_stores s
              JOIN profiles p ON p.id = s.profile_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
             ORDER BY s.created_at ASC
            """
        ).fetchall()
        all_profiles = conn.execute(
            """
            SELECT p.id, p.name, p.social_platform, p.store_guard_enabled, p.bound_exit_ip,
                   px.exit_ip AS proxy_exit_ip, px.country AS proxy_country
              FROM profiles p
              LEFT JOIN proxies px ON px.id = p.proxy_id
             ORDER BY p.created_at ASC
            """
        ).fetchall()

        vault_by_pid: dict[str, list[sqlite3.Row]] = {}
        has_vault_tbl = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='vault_items'"
        ).fetchone()
        if has_vault_tbl is not None:
            for vr in conn.execute("SELECT profile_id, platform, username, password_enc, totp_secret_enc FROM vault_items WHERE profile_id != ''").fetchall():
                vault_by_pid.setdefault(str(vr["profile_id"]), []).append(vr)

        counts_by_slug = {c["key"]: 0 for c in ECOM_CATALOG}
        for r in rows:
            slug = _ECOM_SLUG_BY_PLATFORM.get(str(r["platform"] or "").lower(), "")
            if slug in counts_by_slug:
                counts_by_slug[slug] += 1

        stores: list[dict[str, Any]] = []
        for r in rows:
            if platform and platform != "all" and r["platform"].lower() != platform.lower():
                continue
            prof_ctx = {
                "id": r["profile_id"],
                "name": r["profile_name"],
                "proxy_id": r["proxy_id"],
                "social_platform": r["social_platform"],
                "store_guard_enabled": r["store_guard_enabled"],
                "bound_exit_ip": r["bound_exit_ip"],
                "webrtc_policy": r["webrtc_policy"],
            }
            code, block_msg, live_notes = audit_store_isolation(conn, prof_ctx)
            d = _hydrate_store_row(r)
            d["guard_notes"] = live_notes
            d["blocking_alert"] = block_msg
            has_conflict = bool(code) or any("冲突" in n or "未绑定" in n or "漂移" in n for n in live_notes)
            d["health_status"] = _compute_store_health_status(
                has_ip_conflict=has_conflict,
                score=float(d["account_health_score"] or 100.0),
                unshipped_urgent=int(d["unshipped_urgent"] or 0),
                unread_tickets=int(d["unread_tickets"] or 0),
                low_stock_skus=int(d["low_stock_skus"] or 0),
                negative_reviews_7d=int(d["negative_reviews_7d"] or 0),
            )

            # Classify clean isolation state for UI without fake ERP noise
            if not r["proxy_id"]:
                iso_state = "no_proxy"
            elif any("冲突" in n for n in live_notes):
                iso_state = "ip_conflict"
            elif any("漂移" in n or "校验锁定" in n for n in live_notes):
                iso_state = "ip_drift"
            elif d["store_guard_enabled"]:
                iso_state = "locked_safe"
            else:
                iso_state = "proxy_unlocked"
            d["isolation_state"] = iso_state
            d["platform_slug"] = _ECOM_SLUG_BY_PLATFORM.get(str(r["platform"] or "").lower(), "amazon")

            # Resolve real seller credentials & live 6-digit 2FA status
            cred_user = str(r["account_username"] or "").strip()
            has_pw = bool(r["account_password"])
            raw_totp_enc = str(r["totp_secret"] or "")
            for vr in vault_by_pid.get(str(r["profile_id"]), []):
                cred_user = cred_user or str(vr["username"] or "").strip()
                has_pw = has_pw or bool(vr["password_enc"])
                if not raw_totp_enc and vr["totp_secret_enc"]:
                    raw_totp_enc = str(vr["totp_secret_enc"])
            has_2fa = bool(raw_totp_enc)
            totp_code = ""
            totp_remaining = 0
            if raw_totp_enc:
                try:
                    raw_totp = secret_store.decrypt(raw_totp_enc) or ""
                    if raw_totp:
                        gen = social_accounts.generate_totp(raw_totp)
                        totp_code = str(gen.get("code") or "")
                        totp_remaining = int(gen.get("remaining_seconds") or 0)
                except Exception:  # noqa: BLE001
                    totp_code = ""
                    totp_remaining = 0
            d["cred_username"] = cred_user
            d["has_password"] = has_pw
            d["has_totp"] = has_2fa
            d["totp_code"] = totp_code
            d["totp_remaining"] = totp_remaining
            d["seller_bookmarks"] = get_seller_bookmarks(str(r["platform"] or "Amazon"), str(r["seller_url"] or ""))
            cookie_cnt = 0
            try:
                pdir = config.stored_profile_directory(str(r["profile_id"]), str(r["user_data_dir"] or ""))
                cookie_cnt = len(cookie_store.read_cookies(pdir, engine="chromium"))
            except Exception:  # noqa: BLE001
                cookie_cnt = 0
            d["cookie_count"] = cookie_cnt
            d.pop("user_data_dir", None)
            d.pop("account_password", None)
            d.pop("totp_secret", None)
            stores.append(d)

    listings = list_listing_monitors(platform=platform)
    profit_models = list_profit_models()
    voc_tickets = list_voc_tickets()
    affiliates = list_affiliate_seeds()

    guarded_count = sum(1 for s in stores if s["store_guard_enabled"])
    conflict_count = sum(1 for s in stores if s["health_status"] == "ip_conflict")
    urgent_orders = sum(int(s["unshipped_urgent"] or 0) for s in stores)
    total_gmv = round(sum(float(s["gmv_today"] or 0.0) for s in stores), 2)
    total_payout = round(sum(float(s["pending_payout"] or 0.0) for s in stores), 2)
    total_orders = sum(int(s["orders_today"] or 0) for s in stores)
    hijack_alerts = sum(1 for m in listings if m["hijack_alert"])
    pending_voc = sum(1 for v in voc_tickets if v["status"] == "pending")
    affiliate_gmv = round(sum(float(a["gmv_driven"] or 0.0) for a in affiliates), 2)

    return {
        "summary": {
            "total_stores": len(stores),
            "guarded_stores": guarded_count,
            "ip_conflict_stores": conflict_count,
            "total_orders_today": total_orders,
            "total_gmv_today": total_gmv,
            "total_pending_payout": total_payout,
            "urgent_unshipped": urgent_orders,
            "hijack_alerts": hijack_alerts,
            "total_listings": len(listings),
            "saved_profit_skus": len(profit_models),
            "pending_voc_tickets": pending_voc,
            "active_affiliates": len(affiliates),
            "affiliate_gmv_total": affiliate_gmv,
        },
        "platforms": list(ECOM_PLATFORMS),
        "catalog": [
            {**c, "count": counts_by_slug.get(c["key"], 0)}
            for c in ECOM_CATALOG
        ],
        "fee_presets": PLATFORM_FEE_PRESETS,
        "profiles": [
            {
                **dict(p),
                "store_guard_enabled": bool(p["store_guard_enabled"]),
            }
            for p in all_profiles
        ],
        "stores": stores,
        "listings": listings,
        "profit_models": profit_models,
        "voc_tickets": voc_tickets,
        "affiliates": affiliates,
    }


def export_stores_csv() -> str:
    dash = get_ecommerce_dashboard()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "store_name", "platform", "region", "window_name", "store_guard_enabled",
            "bound_exit_ip", "proxy_exit_ip", "health_status", "account_health_score",
            "orders_today", "gmv_today", "pending_payout", "acos", "return_rate",
            "unshipped_urgent", "low_stock_skus", "negative_reviews_7d", "unread_tickets", "last_patrol_at",
        ]
    )
    for s in dash["stores"]:
        writer.writerow(
            [
                s["store_name"], s["platform"], s["region"], s.get("profile_name") or "",
                "yes" if s["store_guard_enabled"] else "no",
                s.get("bound_exit_ip") or "", s.get("proxy_exit_ip") or "",
                s["health_status"], s["account_health_score"], s["orders_today"], s["gmv_today"],
                s.get("pending_payout") or 0.0, s.get("acos") or 0.0, s.get("return_rate") or 0.0,
                s["unshipped_urgent"], s["low_stock_skus"], s["negative_reviews_7d"],
                s["unread_tickets"], s.get("last_patrol_at") or "",
            ]
        )
    return buf.getvalue()
