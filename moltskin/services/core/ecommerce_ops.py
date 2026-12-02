"""Upper-Layer Cross-Border E-Commerce Multi-Store Workbench (`domain='ecommerce'`).

Key capabilities:
1. Pre-Flight Store Anti-Association Iron Gate (`check_pre_launch_store_guard`):
   enforced directly inside `launcher.launch()` before Chromium spawns:
   - Blocks direct (proxy-less) launch on guarded store profiles (`STORE_GUARD_NO_PROXY`).
   - Blocks launch when current proxy `exit_ip` drifts away from `bound_exit_ip` (`STORE_GUARD_IP_DRIFT`).
   - Blocks launch when another store or same-platform profile shares the same proxy / exit IP (`STORE_GUARD_IP_CONFLICT`).
2. Read-Only Time-Sliced Store Patrol (`patrol_store`):
   audits proxy/IP isolation and optionally inspects live Seller Central / TikTok Shop /
   Shopify dashboard metrics in a bounded `memory_governor` lease (strictly read-only),
   then swaps the window back into 0 MB hibernation.
3. Listing Anti-Hijack & BuyBox Monitor (`ecommerce_listing_monitors`):
   tracks ASIN/SKU BuyBox price, seller count, BSR rank, and rating using non-store
   buyer/scout windows, flagging `hijack_alert=1` on unauthorized co-sellers or price drops.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import sqlite3
import time
from typing import Any

from . import cdp, config, db, memory_governor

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
    if "etsy" in combined:
        return "Etsy"
    if tokens and tokens[0] == "tiktok":
        return "TikTok Shop"
    return str(raw or "").strip() or default


def audit_store_isolation(
    conn: sqlite3.Connection,
    profile_row: sqlite3.Row | dict[str, Any],
    proxy_row: sqlite3.Row | dict[str, Any] | None = None,
) -> tuple[str | None, str | None, list[str]]:
    """Audit anti-association safety for a profile.

    Returns `(error_code, blocking_message, notes)`.
    When `store_guard_enabled == 1`, a non-None `error_code` MUST block `launcher.launch()`.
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

    store_row = conn.execute("SELECT platform FROM ecommerce_stores WHERE profile_id=?", (pid,)).fetchone()
    my_platform = _normalize_ecom_platform(
        store_row["platform"] if store_row else prof.get("social_platform"),
        prof.get("name") or "",
    )

    if proxy is None:
        msg = "防关联铁闸拦截：该店铺窗口未绑定独立代理，严禁本机直连裸奔启动"
        notes.append("未绑定独立代理（直连高危）")
        return ("STORE_GUARD_NO_PROXY" if guarded else None, msg if guarded else None, notes)

    cur_ip = str(proxy.get("exit_ip") or "").strip()
    if bound_ip:
        if not cur_ip:
            msg = f"防关联铁闸拦截：店铺已锁定白名单出口 IP ({bound_ip})，当前代理尚未测速确认出口 IP"
            notes.append(f"代理未测速校验锁定 IP ({bound_ip})")
            return ("STORE_GUARD_IP_DRIFT" if guarded else None, msg if guarded else None, notes)
        if cur_ip != bound_ip:
            msg = (
                f"防关联铁闸拦截：当前代理出口 IP ({cur_ip}) 与店铺白名单锁定 IP ({bound_ip}) 不一致，"
                "已阻止启动以防异地跳 IP 触发二审"
            )
            notes.append(f"出口 IP 漂移：当前 {cur_ip} ≠ 锁定 {bound_ip}")
            return ("STORE_GUARD_IP_DRIFT" if guarded else None, msg if guarded else None, notes)
        notes.append(f"白名单静态 IP 已对齐 ({bound_ip})")

    # Check if any other store or same-platform profile shares the same proxy endpoint or exit_ip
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
        msg = f"防关联铁闸拦截：当前代理/出口 IP 与店铺环境「{joined}」重复共用，严禁多店同 IP 启动"
        notes.append(f"代理/出口 IP 与「{joined}」冲突")
        return ("STORE_GUARD_IP_CONFLICT" if guarded else None, msg if guarded else None, notes)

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


def ensure_discovered_stores() -> None:
    """Auto-register existing e-commerce profiles (e.g. Amazon/Shopify/跨境品牌店铺) into `ecommerce_stores`."""
    with db.session() as conn:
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
            plat_raw = str(p["social_platform"] or "").lower()
            gname = str(p["group_name"] or "")
            pname = str(p["name"] or "")
            is_ecom = (
                int(p["store_guard_enabled"] or 0) == 1
                or any(k in plat_raw for k in ("amazon", "shopify", "tiktok_shop", "ebay", "etsy", "temu", "shopee"))
                or ("店铺" in gname or "电商" in gname or "旗舰店" in pname or "Shop" in pname)
            )
            if not is_ecom:
                continue
            plat = _normalize_ecom_platform(p["social_platform"], pname)
            startup_urls = json.loads(p["startup_urls"] or "[]")
            seller_url = startup_urls[0] if startup_urls else ""
            region = str(p["proxy_country"] or "US").upper()
            sid = _new_id("sto")
            conn.execute(
                """
                INSERT OR IGNORE INTO ecommerce_stores (
                  id, profile_id, platform, store_name, seller_url, region,
                  account_health_score, health_status, orders_today, gmv_today,
                  unshipped_urgent, low_stock_skus, negative_reviews_7d, unread_tickets,
                  guard_notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 98.0, 'healthy', 0, 0.0, 0, 0, 0, 0, '[]', ?, ?)
                """,
                (sid, p["id"], plat, pname, seller_url, region, now_iso, now_iso),
            )


def configure_store_guard(profile_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Toggle `store_guard_enabled` and optionally lock the profile's current proxy `exit_ip`."""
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


def upsert_store(payload: dict[str, Any]) -> dict[str, Any]:
    profile_id = str(payload.get("profile_id") or "").strip()
    if not profile_id:
        raise ValueError("请选择要绑定的店铺浏览器窗口")

    with db.session() as conn:
        prof = conn.execute(
            "SELECT p.*, px.country AS proxy_country, px.exit_ip FROM profiles p "
            "LEFT JOIN proxies px ON px.id = p.proxy_id WHERE p.id=?",
            (profile_id,),
        ).fetchone()
        if prof is None:
            raise KeyError("所选浏览器窗口不存在")

        existing = conn.execute("SELECT * FROM ecommerce_stores WHERE profile_id=?", (profile_id,)).fetchone()
        store_name = str(payload.get("store_name") or (existing["store_name"] if existing else prof["name"])).strip()
        platform = _normalize_ecom_platform(
            payload.get("platform") or (existing["platform"] if existing else prof["social_platform"]),
            store_name,
        )
        seller_url = str(
            payload.get("seller_url") if "seller_url" in payload else (existing["seller_url"] if existing else "")
        ).strip()
        region = str(
            payload.get("region") or (existing["region"] if existing else (prof["proxy_country"] or "US"))
        ).strip().upper()

        score = float(
            payload.get("account_health_score")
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

        # Optional inline store guard toggle during store creation/edit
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
                       account_health_score=?, health_status=?, orders_today=?, gmv_today=?,
                       unshipped_urgent=?, low_stock_skus=?, negative_reviews_7d=?, unread_tickets=?,
                       guard_notes=?, last_patrol_at=COALESCE(last_patrol_at, ?), updated_at=?
                 WHERE profile_id=?
                """,
                (
                    platform, store_name, seller_url, region,
                    score, health_status, orders_today, gmv_today,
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
                  account_health_score, health_status, orders_today, gmv_today,
                  unshipped_urgent, low_stock_skus, negative_reviews_7d, unread_tickets,
                  guard_notes, last_patrol_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sid, profile_id, platform, store_name, seller_url, region,
                    score, health_status, orders_today, gmv_today,
                    unshipped, low_stock, neg_rev, tickets,
                    json.dumps(notes, ensure_ascii=False), now_iso, now_iso, now_iso,
                ),
            )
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


def _hydrate_store_row(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["guard_notes"] = json.loads(d.get("guard_notes") or "[]")
    d["store_guard_enabled"] = bool(d.get("store_guard_enabled", 0))
    d["hibernated"] = bool(d.get("hibernated_at"))
    d["pinned_resident"] = bool(d.get("pinned_resident", 0))
    return d


def delete_store(store_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM ecommerce_stores WHERE id=? OR profile_id=?", (store_id, store_id)).rowcount
    return bool(deleted)


def _extract_seller_metrics_from_text(text: str) -> dict[str, Any]:
    """Read-only extraction of order / GMV / health cues from Seller Central / TikTok Shop / Shopify."""
    out: dict[str, Any] = {}
    if not text:
        return out
    m_orders = re.search(r"(?:Orders\s+today|今日订单|待发货订单)\s*[:：]?\s*(\d{1,6})", text, re.IGNORECASE)
    if m_orders:
        out["orders_today"] = int(m_orders.group(1))
    m_gmv = re.search(r"(?:Sales\s+today|Today's\s+sales|今日销售额|GMV)\s*[:：]?\s*(?:US\$|\$|€|£|¥)?\s*(\d[\d,]*(?:\.\d{1,2})?)", text, re.IGNORECASE)
    if m_gmv:
        out["gmv_today"] = float(m_gmv.group(1).replace(",", ""))
    m_unshipped = re.search(r"(?:Unshipped|即将逾期|待发货)\s*[:：]?\s*(\d{1,5})", text, re.IGNORECASE)
    if m_unshipped:
        out["unshipped_urgent"] = int(m_unshipped.group(1))
    return out


def patrol_store(profile_id: str, *, auto_launch_slice: bool = False) -> dict[str, Any]:
    """Perform safe read-only store isolation & Seller dashboard patrol, then hibernate if temporary."""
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

    # Never launch a store window if anti-association audit flags an IP conflict or drift!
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
# Listing Anti-Hijack & BuyBox Monitor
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

    platform = _normalize_ecom_platform(payload.get("platform") or "Amazon", product_title, str(payload.get("product_url") or ""))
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
        buybox_price = max(0.0, float(payload.get("buybox_price") if payload.get("buybox_price") is not None else our_price))
        seller_count = max(1, int(payload.get("seller_count") or 1))
        bsr_rank = max(0, int(payload.get("bsr_rank") or 0))
        rating = max(0.0, min(5.0, float(payload.get("rating") if payload.get("rating") is not None else 4.8)))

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
              our_price, buybox_price, seller_count, hijack_alert, bsr_rank, rating,
              last_checked_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mid, platform, sku_or_asin, product_title[:160], product_url, scout_pid,
                our_price, buybox_price, seller_count, hijack_alert, bsr_rank, rating,
                now_iso, now_iso, now_iso,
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
        bsr_rank = int(payload["bsr_rank"]) if payload.get("bsr_rank") is not None else int(cur["bsr_rank"])
        rating = float(payload["rating"]) if payload.get("rating") is not None else float(cur["rating"])
        hijack_alert = 1 if (
            seller_count > 1 or (our_price > 0 and 0 < buybox_price < our_price * 0.96)
        ) else 0
        now_iso = db.now()
        conn.execute(
            """
            UPDATE ecommerce_listing_monitors
               SET our_price=?, buybox_price=?, seller_count=?, hijack_alert=?,
                   bsr_rank=?, rating=?, last_checked_at=?, updated_at=?
             WHERE id=?
            """,
            (our_price, buybox_price, seller_count, hijack_alert, bsr_rank, rating, now_iso, now_iso, item_id),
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


def get_ecommerce_dashboard(platform: str = "all") -> dict[str, Any]:
    ensure_discovered_stores()
    with db.session() as conn:
        rows = conn.execute(
            """
            SELECT s.*, p.name AS profile_name, p.status AS profile_status,
                   p.store_guard_enabled, p.bound_exit_ip, p.hibernated_at, p.pinned_resident,
                   px.name AS proxy_name, px.exit_ip AS proxy_exit_ip, px.country AS proxy_country,
                   px.status AS proxy_status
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

        stores: list[dict[str, Any]] = []
        for r in rows:
            if platform and platform != "all" and r["platform"].lower() != platform.lower():
                continue
            code, block_msg, live_notes = audit_store_isolation(conn, r)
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
            stores.append(d)

    listings = list_listing_monitors(platform=platform)
    guarded_count = sum(1 for s in stores if s["store_guard_enabled"])
    conflict_count = sum(1 for s in stores if s["health_status"] == "ip_conflict")
    urgent_orders = sum(int(s["unshipped_urgent"] or 0) for s in stores)
    total_gmv = round(sum(float(s["gmv_today"] or 0.0) for s in stores), 2)
    total_orders = sum(int(s["orders_today"] or 0) for s in stores)
    hijack_alerts = sum(1 for m in listings if m["hijack_alert"])

    return {
        "summary": {
            "total_stores": len(stores),
            "guarded_stores": guarded_count,
            "ip_conflict_stores": conflict_count,
            "total_orders_today": total_orders,
            "total_gmv_today": total_gmv,
            "urgent_unshipped": urgent_orders,
            "hijack_alerts": hijack_alerts,
            "total_listings": len(listings),
        },
        "platforms": list(ECOM_PLATFORMS),
        "profiles": [
            {
                **dict(p),
                "store_guard_enabled": bool(p["store_guard_enabled"]),
            }
            for p in all_profiles
        ],
        "stores": stores,
        "listings": listings,
    }


def export_stores_csv() -> str:
    dash = get_ecommerce_dashboard()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "store_name",
            "platform",
            "region",
            "window_name",
            "store_guard_enabled",
            "bound_exit_ip",
            "proxy_exit_ip",
            "health_status",
            "account_health_score",
            "orders_today",
            "gmv_today",
            "unshipped_urgent",
            "low_stock_skus",
            "negative_reviews_7d",
            "unread_tickets",
            "last_patrol_at",
        ]
    )
    for s in dash["stores"]:
        writer.writerow(
            [
                s["store_name"],
                s["platform"],
                s["region"],
                s.get("profile_name") or "",
                "yes" if s["store_guard_enabled"] else "no",
                s.get("bound_exit_ip") or "",
                s.get("proxy_exit_ip") or "",
                s["health_status"],
                s["account_health_score"],
                s["orders_today"],
                s["gmv_today"],
                s["unshipped_urgent"],
                s["low_stock_skus"],
                s["negative_reviews_7d"],
                s["unread_tickets"],
                s.get("last_patrol_at") or "",
            ]
        )
    return buf.getvalue()
