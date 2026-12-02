"""Upper-Layer Social Media Operations Suite (Calendar, Analytics/Shadowban Check & Radar).

Designed as a vertical operations shell on top of Moltskin's anti-detect browser kernel
and `memory_governor` time-sliced memory pool, with domain-extensible task tables ready
for E-Commerce (`domain='ecommerce'`) and Data Scraping (`domain='scraper'`).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime
import hashlib
import io
import json
import os
import re
import threading
import time
from typing import Any

from . import bookmarks_warmup, cdp, config, cookies as cookie_store, db, memory_governor, social_accounts

PLATFORM_HOME_URLS: dict[str, str] = {
    "TikTok": "https://www.tiktok.com/explore",
    "X": "https://x.com/explore",
    "Instagram": "https://www.instagram.com/",
    "YouTube": "https://www.youtube.com/",
    "Reddit": "https://www.reddit.com/",
    "LinkedIn": "https://www.linkedin.com/feed/",
    "Facebook": "https://www.facebook.com/",
    "Pinterest": "https://www.pinterest.com/",
    "Discord": "https://discord.com/channels/@me",
    "Telegram": "https://web.telegram.org/",
}

PLATFORM_STUDIO_URLS: dict[str, str] = {
    "TikTok": "https://www.tiktok.com/tiktokstudio/upload",
    "X": "https://x.com/compose/post",
    "Instagram": "https://www.instagram.com/",
    "YouTube": "https://studio.youtube.com/",
    "Reddit": "https://www.reddit.com/submit",
    "LinkedIn": "https://www.linkedin.com/feed/",
    "Facebook": "https://business.facebook.com/latest/composer",
    "Pinterest": "https://www.pinterest.com/pin-creation-tool/",
}

_HIGH_INTENT_KEYWORDS = (
    "price", "pricing", "quote", "quotation", "moq", "wholesale", "distributor",
    " bulk", "catalog", "partnership", "collab", "dm me", "how much", "where to buy",
    "demo", "trial", "enterprise", "报价", "合作", "批发", "代理", "多少钱", "怎么买", "询盘",
)
_NEGATIVE_KEYWORDS = (
    "scam", "fraud", "broken", "refund", "terrible", "worst", "fake", "ban",
    "not working", "crash", "spam", "投诉", "退款", "差评", "骗", "故障",
)

_running_task_ids: set[str] = set()
_task_lock = threading.Lock()
_slice_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="moltskin-timeslice")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{os.urandom(6).hex()}"


def _primary_platform(raw: str | None) -> str:
    if not raw:
        return "Web"
    first = str(raw).split(",")[0].strip()
    if not first:
        return "Web"
    meta = social_accounts.SOCIAL_PLATFORMS.get(first.lower())
    if meta and meta.get("label"):
        return str(meta["label"]).split(" ")[0]
    return first


def _parse_compact_number(raw: str) -> int:
    s = (raw or "").strip().replace(",", "").upper()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*([KMBW万]?)$", s)
    if not m:
        return 0
    val = float(m.group(1))
    unit = m.group(2)
    mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000, "W": 10_000, "万": 10_000}.get(unit, 1)
    return max(0, round(val * mult))


def classify_signal_intent(content: str, current_sentiment: str = "", current_type: str = "") -> tuple[str, str, str]:
    """Classify social comment/DM into `(signal_type, sentiment, suggested_reply)`."""
    low = (content or "").lower()
    matched_kw = ""
    for kw in _HIGH_INTENT_KEYWORDS:
        if kw in low:
            matched_kw = kw.strip()
            reply = (
                "Thanks for reaching out! We just sent our latest catalog, MOQ & pricing details "
                "to your DM — happy to arrange samples or a quick walkthrough."
            )
            return (current_type or "lead", "high_intent", reply)
    for kw in _NEGATIVE_KEYWORDS:
        if kw in low:
            matched_kw = kw.strip()
            reply = (
                "We're sorry to hear about this experience. Could you DM us your order/account ID "
                "so our support lead can resolve this for you right away?"
            )
            return (current_type or "negative_alert", "negative", reply)
    sentiment = current_sentiment if current_sentiment in ("high_intent", "positive", "neutral", "negative") else "positive"
    sig_type = current_type if current_type in ("lead", "mention", "comment", "competitor_viral", "negative_alert") else "comment"
    reply = "Appreciate your support! Let us know if you'd like to see a deeper breakdown in our next post."
    return (sig_type, sentiment, reply if not matched_kw else reply)


def effective_due_timestamp(task_id: str, scheduled_at: str, jitter_minutes: int) -> float:
    """Compute deterministic jittered epoch timestamp so tasks don't fire on exact robotic minutes."""
    raw = (scheduled_at or "").strip()
    if not raw:
        return float("inf")
    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.now().astimezone().tzinfo)
        base_ts = dt.timestamp()
    except ValueError:
        return float("inf")

    jitter = max(0, min(int(jitter_minutes or 0), 180))
    if jitter == 0:
        return base_ts
    digest = hashlib.sha256(f"{task_id}:{raw[:16]}".encode("utf-8")).digest()
    span_sec = jitter * 60
    offset_sec = (int.from_bytes(digest[:4], "big") % (2 * span_sec + 1)) - span_sec
    return base_ts + offset_sec


# ---------------------------------------------------------------------------
# 1. Operations Calendar & Time-Sliced Execution
# ---------------------------------------------------------------------------

def _hydrate_calendar_row(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["media_urls"] = json.loads(d.get("media_urls") or "[]")
    d["swap_out_after"] = bool(d.get("swap_out_after", 1))
    return d


def list_calendar_tasks(
    *,
    domain: str = "social",
    month: str | None = None,
    profile_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    clauses = ["t.domain = ?"]
    params: list[Any] = [domain or "social"]
    if month and re.match(r"^\d{4}-\d{2}$", month):
        clauses.append("substr(t.scheduled_at, 1, 7) = ?")
        params.append(month)
    if profile_id:
        clauses.append("t.profile_id = ?")
        params.append(profile_id)
    if status and status != "all":
        clauses.append("t.status = ?")
        params.append(status)

    where_sql = " AND ".join(clauses)
    with db.session() as conn:
        rows = conn.execute(
            f"""
            SELECT t.*, p.name AS profile_name, p.account_username, p.social_platform AS profile_platform
              FROM ops_calendar_tasks t
              LEFT JOIN profiles p ON p.id = t.profile_id
             WHERE {where_sql}
             ORDER BY t.scheduled_at ASC, t.created_at ASC
            """,
            tuple(params),
        ).fetchall()
    return [_hydrate_calendar_row(r) for r in rows]


def create_calendar_task(payload: dict[str, Any]) -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("请填写排期任务标题")
    task_type = str(payload.get("task_type") or "post").strip()
    if task_type not in ("post", "warmup", "inspect", "interact"):
        raise ValueError("不支持的任务类型")
    domain = str(payload.get("domain") or "social").strip()
    if domain not in ("social", "ecommerce", "scraper"):
        domain = "social"

    scheduled_at = str(payload.get("scheduled_at") or "").strip()
    if not scheduled_at:
        scheduled_at = datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M")

    profile_id = str(payload.get("profile_id") or "").strip() or None
    platform = str(payload.get("platform") or "").strip()
    tz_name = str(payload.get("timezone") or "").strip()

    with db.session() as conn:
        if profile_id:
            prof = conn.execute(
                "SELECT p.*, px.timezone AS proxy_tz, px.country AS proxy_country "
                "FROM profiles p LEFT JOIN proxies px ON px.id = p.proxy_id WHERE p.id = ?",
                (profile_id,),
            ).fetchone()
            if prof is None:
                raise ValueError("关联的浏览器窗口不存在")
            if not platform:
                platform = _primary_platform(prof["social_platform"])
            if not tz_name:
                tz_name = prof["browser_timezone"] or prof["proxy_tz"] or "UTC"

        tid = _new_id("cal")
        now_iso = db.now()
        status = str(payload.get("status") or "scheduled").strip()
        if status not in ("draft", "pending_approval", "scheduled"):
            status = "scheduled"

        target_url = str(payload.get("target_url") or "").strip()
        if not target_url and platform:
            target_url = (
                PLATFORM_STUDIO_URLS.get(platform, "")
                if task_type == "post"
                else PLATFORM_HOME_URLS.get(platform, "")
            )

        media_urls = payload.get("media_urls") if isinstance(payload.get("media_urls"), list) else []
        jitter_min = max(0, min(int(payload.get("jitter_minutes", 10)), 180))
        slice_min = max(1, min(int(payload.get("slice_duration_min", 8)), 120))
        swap_after = 1 if payload.get("swap_out_after", True) else 0

        conn.execute(
            """
            INSERT INTO ops_calendar_tasks (
              id, domain, profile_id, platform, task_type, title, content_body, media_urls,
              target_url, scheduled_at, timezone, jitter_minutes, slice_duration_min,
              swap_out_after, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tid,
                domain,
                profile_id,
                platform or "TikTok",
                task_type,
                title[:160],
                str(payload.get("content_body") or ""),
                json.dumps(media_urls, ensure_ascii=False),
                target_url,
                scheduled_at,
                tz_name or "UTC",
                jitter_min,
                slice_min,
                swap_after,
                status,
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute(
            "SELECT t.*, p.name AS profile_name, p.account_username "
            "FROM ops_calendar_tasks t LEFT JOIN profiles p ON p.id = t.profile_id WHERE t.id = ?",
            (tid,),
        ).fetchone()
    db.log("social.calendar_create", tid, {"title": title, "task_type": task_type, "profile_id": profile_id})
    return _hydrate_calendar_row(row)


def update_calendar_task(task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM ops_calendar_tasks WHERE id=?", (task_id,)).fetchone()
        if cur is None:
            raise KeyError("排期任务不存在")
        fields: dict[str, Any] = {}
        for key in ("title", "content_body", "target_url", "scheduled_at", "timezone", "platform", "task_type", "status"):
            if key in payload and payload[key] is not None:
                fields[key] = str(payload[key]).strip()
        if "profile_id" in payload:
            fields["profile_id"] = str(payload["profile_id"] or "").strip() or None
        if "jitter_minutes" in payload:
            fields["jitter_minutes"] = max(0, min(int(payload["jitter_minutes"]), 180))
        if "slice_duration_min" in payload:
            fields["slice_duration_min"] = max(1, min(int(payload["slice_duration_min"]), 120))
        if "swap_out_after" in payload:
            fields["swap_out_after"] = 1 if payload["swap_out_after"] else 0
        if "media_urls" in payload and isinstance(payload["media_urls"], list):
            fields["media_urls"] = json.dumps(payload["media_urls"], ensure_ascii=False)
        if fields:
            fields["updated_at"] = db.now()
            assign = ", ".join(f"{k}=?" for k in fields)
            conn.execute(f"UPDATE ops_calendar_tasks SET {assign} WHERE id=?", (*fields.values(), task_id))
        row = conn.execute(
            "SELECT t.*, p.name AS profile_name, p.account_username "
            "FROM ops_calendar_tasks t LEFT JOIN profiles p ON p.id = t.profile_id WHERE t.id = ?",
            (task_id,),
        ).fetchone()
    return _hydrate_calendar_row(row)


def delete_calendar_task(task_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM ops_calendar_tasks WHERE id=?", (task_id,)).rowcount
    return bool(deleted)


def execute_calendar_task(task_id: str) -> dict[str, Any]:
    """Execute one calendar task inside a bounded Time-Slice lease, then swap out if configured."""
    from . import launcher

    with _task_lock:
        if task_id in _running_task_ids:
            return {"task_id": task_id, "status": "running", "summary": "任务正在执行中"}
        _running_task_ids.add(task_id)

    try:
        with db.session() as conn:
            task = conn.execute("SELECT * FROM ops_calendar_tasks WHERE id=?", (task_id,)).fetchone()
            if task is None:
                raise KeyError("排期任务不存在")
            conn.execute(
                "UPDATE ops_calendar_tasks SET status='running', updated_at=? WHERE id=?",
                (db.now(), task_id),
            )

        profile_id = task["profile_id"]
        task_type = task["task_type"]
        platform = task["platform"] or "TikTok"
        swap_after = bool(task["swap_out_after"])

        if not profile_id:
            summary = "未绑定目标窗口，已完成排期标记"
            with db.session() as conn:
                conn.execute(
                    "UPDATE ops_calendar_tasks SET status='completed', last_run_at=?, result_summary=?, updated_at=? WHERE id=?",
                    (db.now(), summary, db.now(), task_id),
                )
            return {"task_id": task_id, "status": "completed", "summary": summary}

        with db.session() as conn:
            prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
            active_sess = conn.execute(
                "SELECT id FROM sessions WHERE profile_id=? AND state IN ('starting','running') LIMIT 1",
                (profile_id,),
            ).fetchone()
        if prof is None:
            raise ValueError("绑定的窗口已被删除")

        was_running = active_sess is not None
        memory_governor.acquire_lease(profile_id, f"timeslice:{task_type}")
        swapped_out = False
        try:
            if not was_running:
                memory_governor.ensure_capacity_for_launch(profile_id, force_evict_idle=True)
                launcher.launch(profile_id, actor="timeslice", background=True)
                time.sleep(0.8)

            profile_dir = config.stored_profile_directory(profile_id, prof["user_data_dir"])
            if task_type == "warmup":
                feed_url = task["target_url"] or PLATFORM_HOME_URLS.get(platform, "https://www.tiktok.com/explore")
                urls = [feed_url] + bookmarks_warmup.WARMUP_PRESETS["social_global"][:2]
                res = bookmarks_warmup.run_cookie_robot_on_directory(
                    profile_dir, urls, dwell_seconds=2.4, scroll_rounds=3
                )
                with db.session() as conn:
                    conn.execute(
                        "UPDATE profiles SET cookie_robot_warmed_at=?, updated_at=? WHERE id=?",
                        (db.now(), db.now(), profile_id),
                    )
                summary = f"完成 {platform} 站内推荐流拟人刷流养号（访问 {res['succeeded']}/{res['visited_total']} 页）"
            elif task_type == "inspect":
                snap = inspect_profile_health_and_metrics(profile_id, auto_launch_slice=False)
                summary = f"巡检完成：{snap['health_status']} · 粉丝 {snap['followers']} · 近7天曝光 {snap['views_7d']}"
            elif task_type == "post":
                studio_url = task["target_url"] or PLATFORM_STUDIO_URLS.get(platform, "https://x.com/compose/post")
                cdp.navigate(profile_dir, studio_url, wait_until="domcontentloaded", timeout=20.0)
                body = (task["content_body"] or "").strip()
                typed_ok = False
                if body:
                    for sel in ("[contenteditable='true']", "textarea", "[role='textbox']"):
                        try:
                            cdp.fill(profile_dir, sel, body[:500], humanize_input=True, speed=1.35)
                            typed_ok = True
                            break
                        except Exception:  # noqa: BLE001
                            continue
                summary = (
                    f"已打开 {platform} 创作者页面并拟人敲入文案草稿（待确认发布）"
                    if typed_ok
                    else f"已就绪 {platform} 创作者发布页（{studio_url}）"
                )
            else:
                nav_url = task["target_url"] or PLATFORM_HOME_URLS.get(platform, "https://x.com/notifications")
                cdp.navigate(profile_dir, nav_url, wait_until="domcontentloaded", timeout=18.0)
                summary = f"已完成 {platform} 互动通知页时间片巡检"

            final_status = "pending_approval" if (task_type == "post" and not swap_after) else "completed"
        finally:
            memory_governor.release_lease(profile_id)
            if swap_after and not int(prof["pinned_resident"] or 0):
                try:
                    memory_governor.hibernate_profile(profile_id, reason="timeslice_complete", force=False)
                    swapped_out = True
                    summary += " · 已自动休眠换出释放内存"
                except Exception:  # noqa: BLE001
                    pass

        now_iso = db.now()
        with db.session() as conn:
            conn.execute(
                "UPDATE ops_calendar_tasks SET status=?, last_run_at=?, result_summary=?, updated_at=? WHERE id=?",
                (final_status, now_iso, summary[:300], now_iso, task_id),
            )
        db.log(
            "social.timeslice_run",
            profile_id,
            {"task_id": task_id, "task_type": task_type, "swapped_out": swapped_out},
            actor="timeslice",
        )
        return {
            "task_id": task_id,
            "status": final_status,
            "swapped_out": swapped_out,
            "summary": summary,
        }
    except Exception as exc:  # noqa: BLE001
        err_msg = str(exc)[:260]
        with db.session() as conn:
            conn.execute(
                "UPDATE ops_calendar_tasks SET status='failed', last_run_at=?, result_summary=?, updated_at=? WHERE id=?",
                (db.now(), f"执行异常：{err_msg}", db.now(), task_id),
            )
        return {"task_id": task_id, "status": "failed", "summary": err_msg}
    finally:
        with _task_lock:
            _running_task_ids.discard(task_id)


def tick_due_timeslice_tasks() -> int:
    """Dispatch due `scheduled` tasks in waves bounded by `timeslice_concurrency`."""
    slice_cap = max(1, int(db.get_setting("timeslice_concurrency", 3)))
    with _task_lock:
        in_flight = len(_running_task_ids)
    available_slots = max(0, slice_cap - in_flight)
    if available_slots == 0:
        return 0

    now_ts = time.time()
    with db.session() as conn:
        rows = conn.execute(
            "SELECT id, scheduled_at, jitter_minutes FROM ops_calendar_tasks "
            "WHERE status = 'scheduled' ORDER BY scheduled_at ASC LIMIT 25"
        ).fetchall()

    dispatched = 0
    for r in rows:
        if dispatched >= available_slots:
            break
        tid = r["id"]
        with _task_lock:
            if tid in _running_task_ids:
                continue
        due_ts = effective_due_timestamp(tid, r["scheduled_at"], r["jitter_minutes"])
        if due_ts <= now_ts and (now_ts - due_ts) <= 86400:
            _slice_executor.submit(execute_calendar_task, tid)
            dispatched += 1
    return dispatched


# ---------------------------------------------------------------------------
# 2. Account Analytics & Shadowban / Environment Health Detection
# ---------------------------------------------------------------------------

def _evaluate_account_health(
    *,
    prof: dict[str, Any],
    proxy: dict[str, Any] | None,
    cookies_count: int,
    posts_count: int,
    views_7d: int,
    zero_view_streak: int,
    login_wall_detected: bool = False,
) -> tuple[str, list[str]]:
    notes: list[str] = []
    status = "healthy"

    if proxy is None:
        notes.append("未绑定独立代理 IP，多账号直连存在同出口关联风险")
        status = "proxy_issue"
    elif proxy.get("status") in ("failed", "mismatch"):
        notes.append(f"代理通道异常（状态：{proxy.get('status')}），建议立即更换或重测")
        status = "proxy_issue"
    else:
        lat = proxy.get("latency_ms")
        if lat and int(lat) > 900:
            notes.append(f"代理延迟偏高（{lat} ms），可能影响视频上传与推荐流加载")
            if status == "healthy":
                status = "warning"
        else:
            cc = proxy.get("country") or "海外"
            notes.append(f"独立代理出口正常（{cc}{f' · {lat}ms' if lat else ''}）")

    if login_wall_detected or (prof.get("account_username") and cookies_count == 0 and not prof.get("last_opened_at")):
        notes.append("尚未建立持久化登录 Cookie，首次打开将自动填入托管凭证")
        if login_wall_detected:
            status = "auth_expired"

    if zero_view_streak >= 3 or (posts_count >= 3 and 0 < views_7d < 35):
        status = "shadowban_risk"
        notes.append(
            f"近 {max(zero_view_streak, 3)} 条内容连续 0 播/极低曝光（7天播放 {views_7d}），疑似触发平台限流，建议暂停硬广发帖并排入 48h 站内刷流养号"
        )
    elif posts_count > 0 and views_7d >= 35:
        notes.append("近期内容自然推荐分发正常，未见 0 播限流特征")

    return status, notes


def record_account_snapshot(profile_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("环境不存在")
        proxy = (
            conn.execute("SELECT * FROM proxies WHERE id=?", (prof["proxy_id"],)).fetchone()
            if prof["proxy_id"]
            else None
        )
        prev = conn.execute(
            "SELECT followers FROM social_account_snapshots WHERE profile_id=? ORDER BY captured_at DESC LIMIT 1",
            (profile_id,),
        ).fetchone()

    prof_dict = dict(prof)
    proxy_dict = dict(proxy) if proxy else None
    profile_dir = config.stored_profile_directory(profile_id, prof["user_data_dir"])
    try:
        ck_count = len(cookie_store.read_chromium_cookies(profile_dir))
    except Exception:  # noqa: BLE001
        ck_count = 0

    followers = max(0, int(payload.get("followers") or 0))
    prev_followers = int(prev["followers"]) if prev else followers
    followers_delta = int(payload.get("followers_delta", followers - prev_followers))
    following = max(0, int(payload.get("following") or 0))
    posts_count = max(0, int(payload.get("posts_count") or 0))
    views_7d = max(0, int(payload.get("views_7d") or 0))
    likes_7d = max(0, int(payload.get("likes_7d") or 0))
    comments_7d = max(0, int(payload.get("comments_7d") or 0))
    shares_7d = max(0, int(payload.get("shares_7d") or 0))
    zero_streak = max(0, int(payload.get("zero_view_streak") or 0))

    if "engagement_rate" in payload and payload["engagement_rate"] is not None:
        eng_rate = round(float(payload["engagement_rate"]), 2)
    elif views_7d > 0:
        eng_rate = round(((likes_7d + comments_7d + shares_7d) / views_7d) * 100.0, 2)
    elif followers > 0:
        eng_rate = round(((likes_7d + comments_7d + shares_7d) / followers) * 100.0, 2)
    else:
        eng_rate = 0.0

    health_status, health_notes = _evaluate_account_health(
        prof=prof_dict,
        proxy=proxy_dict,
        cookies_count=ck_count,
        posts_count=posts_count,
        views_7d=views_7d,
        zero_view_streak=zero_streak,
        login_wall_detected=bool(payload.get("login_wall_detected", False)),
    )
    if payload.get("health_status") in ("healthy", "warning", "shadowban_risk", "auth_expired", "proxy_issue"):
        health_status = str(payload["health_status"])
    if isinstance(payload.get("health_notes"), list) and payload["health_notes"]:
        health_notes = [str(x) for x in payload["health_notes"][:6]]

    sid = _new_id("snap")
    now_iso = db.now()
    platform = str(payload.get("platform") or _primary_platform(prof["social_platform"]))
    handle = str(payload.get("handle") or prof["account_username"] or prof["name"])
    source = str(payload.get("source") or "manual")

    with db.session() as conn:
        conn.execute(
            """
            INSERT INTO social_account_snapshots (
              id, profile_id, platform, handle, followers, followers_delta, following,
              posts_count, views_7d, likes_7d, comments_7d, shares_7d, engagement_rate,
              zero_view_streak, health_status, health_notes, source, captured_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid, profile_id, platform, handle, followers, followers_delta, following,
                posts_count, views_7d, likes_7d, comments_7d, shares_7d, eng_rate,
                zero_streak, health_status, json.dumps(health_notes, ensure_ascii=False),
                source, now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM social_account_snapshots WHERE id=?", (sid,)).fetchone()
    out = dict(row)
    out["health_notes"] = json.loads(out["health_notes"] or "[]")
    return out


def _extract_metrics_from_text(text: str) -> dict[str, int]:
    """Best-effort stealth extraction of follower/view metrics from visible profile page text."""
    out: dict[str, int] = {}
    if not text:
        return out
    patterns = [
        ("followers", r"(\d+(?:[.,]\d+)?\s*[KMBW万]?)\s*(?:Followers|Subscribers|粉丝|关注者)", re.IGNORECASE),
        ("following", r"(\d+(?:[.,]\d+)?\s*[KMBW万]?)\s*(?:Following|正在关注)", re.IGNORECASE),
        ("likes_7d", r"(\d+(?:[.,]\d+)?\s*[KMBW万]?)\s*(?:Likes|获赞|赞)", re.IGNORECASE),
        ("views_7d", r"(\d+(?:[.,]\d+)?\s*[KMBW万]?)\s*(?:Views|Impressions|播放|浏览)", re.IGNORECASE),
    ]
    for key, pat, flags in patterns:
        m = re.search(pat, text, flags)
        if m:
            out[key] = _parse_compact_number(m.group(1))
    return out


def inspect_profile_health_and_metrics(
    profile_id: str,
    *,
    auto_launch_slice: bool = False,
) -> dict[str, Any]:
    """Inspect proxy alignment, login Cookie persistence, and (when running) live DOM metrics."""
    from . import launcher

    with db.session() as conn:
        prof = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if prof is None:
            raise KeyError("环境不存在")
        sess = conn.execute(
            "SELECT id FROM sessions WHERE profile_id=? AND state IN ('starting','running') LIMIT 1",
            (profile_id,),
        ).fetchone()
        prev = conn.execute(
            "SELECT * FROM social_account_snapshots WHERE profile_id=? ORDER BY captured_at DESC LIMIT 1",
            (profile_id,),
        ).fetchone()

    was_running = sess is not None
    launched_temp = False
    extracted: dict[str, Any] = {}
    login_wall = False

    if was_running or auto_launch_slice:
        try:
            if not was_running and auto_launch_slice:
                memory_governor.acquire_lease(profile_id, "inspect")
                memory_governor.ensure_capacity_for_launch(profile_id, force_evict_idle=True)
                launcher.launch(profile_id, actor="social_inspect", background=True)
                launched_temp = True
                time.sleep(0.8)

            profile_dir = config.stored_profile_directory(profile_id, prof["user_data_dir"])
            snap = cdp.snapshot(profile_dir, max_elements=60, max_text_chars=3000, timeout=4.0)
            page_text = str(snap.get("text") or "")
            page_url = str(snap.get("url") or "").lower()
            extracted = _extract_metrics_from_text(page_text)
            if any(tok in page_url for tok in ("/login", "/signin", "i/flow/login", "accounts/login")):
                login_wall = True
        except Exception:  # noqa: BLE001
            pass
        finally:
            if launched_temp:
                memory_governor.release_lease(profile_id)
                if not int(prof["pinned_resident"] or 0):
                    try:
                        memory_governor.hibernate_profile(profile_id, reason="inspect_complete", force=False)
                    except Exception:  # noqa: BLE001
                        pass

    base_payload: dict[str, Any] = {
        "followers": extracted.get("followers", prev["followers"] if prev else 0),
        "following": extracted.get("following", prev["following"] if prev else 0),
        "posts_count": prev["posts_count"] if prev else 0,
        "views_7d": extracted.get("views_7d", prev["views_7d"] if prev else 0),
        "likes_7d": extracted.get("likes_7d", prev["likes_7d"] if prev else 0),
        "comments_7d": prev["comments_7d"] if prev else 0,
        "shares_7d": prev["shares_7d"] if prev else 0,
        "zero_view_streak": prev["zero_view_streak"] if prev else 0,
        "login_wall_detected": login_wall,
        "source": "cdp_live" if (was_running or launched_temp) else "env_audit",
    }
    return record_account_snapshot(profile_id, base_payload)


def get_analytics_dashboard(platform_filter: str = "all") -> dict[str, Any]:
    with db.session() as conn:
        profiles = conn.execute(
            """
            SELECT p.*, px.name AS proxy_name, px.exit_ip, px.country AS proxy_country,
                   px.latency_ms AS proxy_latency, px.status AS proxy_status
              FROM profiles p
              LEFT JOIN proxies px ON px.id = p.proxy_id
             ORDER BY p.created_at ASC
            """
        ).fetchall()
        latest_snaps = conn.execute(
            """
            SELECT s.*
              FROM social_account_snapshots s
              JOIN (
                SELECT profile_id, MAX(captured_at) AS max_cap
                  FROM social_account_snapshots
                 GROUP BY profile_id
              ) m ON s.profile_id = m.profile_id AND s.captured_at = m.max_cap
            """
        ).fetchall()
        history_rows = conn.execute(
            """
            SELECT substr(captured_at, 1, 10) AS day,
                   SUM(followers) AS followers,
                   SUM(views_7d) AS views,
                   SUM(likes_7d + comments_7d + shares_7d) AS interactions
              FROM social_account_snapshots
             GROUP BY substr(captured_at, 1, 10)
             ORDER BY day ASC
             LIMIT 30
            """
        ).fetchall()

    snap_by_pid = {r["profile_id"]: dict(r) for r in latest_snaps}
    accounts: list[dict[str, Any]] = []

    for p in profiles:
        plat = _primary_platform(p["social_platform"])
        if platform_filter and platform_filter != "all" and plat.lower() != platform_filter.lower():
            continue
        snap = snap_by_pid.get(p["id"])
        if snap:
            notes = json.loads(snap.get("health_notes") or "[]")
            health_status = snap["health_status"]
        else:
            proxy_stub = (
                {"status": p["proxy_status"], "country": p["proxy_country"], "latency_ms": p["proxy_latency"]}
                if p["proxy_id"]
                else None
            )
            health_status, notes = _evaluate_account_health(
                prof=dict(p),
                proxy=proxy_stub,
                cookies_count=1 if p["last_opened_at"] else 0,
                posts_count=0,
                views_7d=0,
                zero_view_streak=0,
            )
        accounts.append(
            {
                "profile_id": p["id"],
                "profile_name": p["name"],
                "status": p["status"],
                "hibernated": bool(p["hibernated_at"]),
                "pinned_resident": bool(p["pinned_resident"]),
                "platform": snap["platform"] if snap else plat,
                "handle": (snap["handle"] if snap else "") or p["account_username"] or "—",
                "proxy_country": p["proxy_country"] or "",
                "proxy_exit_ip": p["exit_ip"] or "",
                "proxy_latency": p["proxy_latency"],
                "followers": int(snap["followers"]) if snap else 0,
                "followers_delta": int(snap["followers_delta"]) if snap else 0,
                "posts_count": int(snap["posts_count"]) if snap else 0,
                "views_7d": int(snap["views_7d"]) if snap else 0,
                "likes_7d": int(snap["likes_7d"]) if snap else 0,
                "comments_7d": int(snap["comments_7d"]) if snap else 0,
                "shares_7d": int(snap["shares_7d"]) if snap else 0,
                "engagement_rate": float(snap["engagement_rate"]) if snap else 0.0,
                "zero_view_streak": int(snap["zero_view_streak"]) if snap else 0,
                "health_status": health_status,
                "health_notes": notes,
                "warmed_at": p["cookie_robot_warmed_at"],
                "captured_at": snap["captured_at"] if snap else None,
            }
        )

    total_followers = sum(a["followers"] for a in accounts)
    net_delta = sum(a["followers_delta"] for a in accounts)
    total_views = sum(a["views_7d"] for a in accounts)
    eng_values = [a["engagement_rate"] for a in accounts if a["engagement_rate"] > 0]
    avg_eng = round(sum(eng_values) / len(eng_values), 2) if eng_values else 0.0

    shadowban_cnt = sum(1 for a in accounts if a["health_status"] == "shadowban_risk")
    issue_cnt = sum(1 for a in accounts if a["health_status"] in ("proxy_issue", "auth_expired", "warning"))
    healthy_cnt = sum(1 for a in accounts if a["health_status"] == "healthy")

    return {
        "summary": {
            "accounts_total": len(accounts),
            "total_followers": total_followers,
            "followers_delta": net_delta,
            "total_views_7d": total_views,
            "avg_engagement_rate": avg_eng,
            "healthy_count": healthy_cnt,
            "shadowban_risk_count": shadowban_cnt,
            "issue_count": issue_cnt,
        },
        "accounts": accounts,
        "daily_trend": [dict(r) for r in history_rows],
    }


def export_analytics_csv() -> str:
    dash = get_analytics_dashboard()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "窗口名称", "平台", "账号 Handle", "出口地区/IP", "粉丝数", "净增粉",
        "近7天曝光/播放", "点赞", "评论", "互动率(%)", "连续0播数", "健康检测状态", "诊断建议", "更新时间",
    ])
    for a in dash["accounts"]:
        writer.writerow([
            a["profile_name"],
            a["platform"],
            a["handle"],
            f"{a['proxy_country']} {a['proxy_exit_ip']}".strip(),
            a["followers"],
            a["followers_delta"],
            a["views_7d"],
            a["likes_7d"],
            a["comments_7d"],
            a["engagement_rate"],
            a["zero_view_streak"],
            a["health_status"],
            "；".join(a["health_notes"]),
            a["captured_at"] or "",
        ])
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 3. Competitor Watchlist & High-Intent B2B Leads / Sentiment Radar
# ---------------------------------------------------------------------------

def list_competitors(platform: str = "all") -> list[dict[str, Any]]:
    with db.session() as conn:
        if platform and platform != "all":
            rows = conn.execute(
                "SELECT c.*, p.name AS scout_profile_name FROM social_competitors c "
                "LEFT JOIN profiles p ON p.id = c.scout_profile_id "
                "WHERE lower(c.platform) = lower(?) ORDER BY c.viral_alert DESC, c.followers DESC",
                (platform,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT c.*, p.name AS scout_profile_name FROM social_competitors c "
                "LEFT JOIN profiles p ON p.id = c.scout_profile_id "
                "ORDER BY c.viral_alert DESC, c.followers DESC"
            ).fetchall()
    out = [dict(r) for r in rows]
    for item in out:
        item["viral_alert"] = bool(item.get("viral_alert"))
    return out


def create_competitor(payload: dict[str, Any]) -> dict[str, Any]:
    handle = str(payload.get("handle") or "").strip()
    if not handle:
        raise ValueError("请填写竞品账号 Handle（如 @brand_global）")
    platform = str(payload.get("platform") or "TikTok").strip() or "TikTok"
    display_name = str(payload.get("display_name") or handle.lstrip("@")).strip()
    profile_url = str(payload.get("profile_url") or "").strip()
    if not profile_url:
        clean_h = handle.lstrip("@")
        url_templates = {
            "TikTok": f"https://www.tiktok.com/@{clean_h}",
            "X": f"https://x.com/{clean_h}",
            "Instagram": f"https://www.instagram.com/{clean_h}/",
            "YouTube": f"https://www.youtube.com/@{clean_h}",
            "Reddit": f"https://www.reddit.com/user/{clean_h}/",
            "LinkedIn": f"https://www.linkedin.com/company/{clean_h}/",
        }
        profile_url = url_templates.get(platform, f"https://x.com/{clean_h}")

    followers = max(0, int(payload.get("followers") or 0))
    avg_views = max(0, int(payload.get("avg_views") or 0))
    viral_views = max(0, int(payload.get("latest_viral_views") or 0))
    viral_alert = 1 if (payload.get("viral_alert") or (avg_views > 0 and viral_views >= avg_views * 2.2)) else 0

    cid = _new_id("comp")
    now_iso = db.now()
    scout_pid = str(payload.get("scout_profile_id") or "").strip() or None

    with db.session() as conn:
        conn.execute(
            """
            INSERT INTO social_competitors (
              id, platform, handle, display_name, profile_url, scout_profile_id, category,
              followers, followers_delta, posts_per_week, avg_views, engagement_rate,
              viral_alert, latest_viral_title, latest_viral_views, latest_viral_url,
              last_checked_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                platform,
                handle if handle.startswith(("@", "u/", "r/")) else f"@{handle}",
                display_name,
                profile_url,
                scout_pid,
                str(payload.get("category") or "").strip(),
                followers,
                int(payload.get("followers_delta") or 0),
                float(payload.get("posts_per_week") or 0.0),
                avg_views,
                float(payload.get("engagement_rate") or 0.0),
                viral_alert,
                str(payload.get("latest_viral_title") or "").strip(),
                viral_views,
                str(payload.get("latest_viral_url") or "").strip(),
                now_iso if followers or avg_views else None,
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM social_competitors WHERE id=?", (cid,)).fetchone()
    d = dict(row)
    d["viral_alert"] = bool(d["viral_alert"])
    return d


def delete_competitor(comp_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM social_competitors WHERE id=?", (comp_id,)).rowcount
    return bool(deleted)


def list_signals(
    *,
    sentiment: str = "all",
    status: str = "all",
) -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if sentiment and sentiment != "all":
        clauses.append("s.sentiment = ?")
        params.append(sentiment)
    if status and status != "all":
        clauses.append("s.status = ?")
        params.append(status)
    where_sql = " AND ".join(clauses)
    with db.session() as conn:
        rows = conn.execute(
            f"""
            SELECT s.*, p.name AS profile_name
              FROM social_signals s
              LEFT JOIN profiles p ON p.id = s.profile_id
             WHERE {where_sql}
             ORDER BY
               CASE s.sentiment WHEN 'high_intent' THEN 0 WHEN 'negative' THEN 1 ELSE 2 END,
               s.captured_at DESC
             LIMIT 100
            """,
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def create_signal(payload: dict[str, Any]) -> dict[str, Any]:
    content = str(payload.get("content") or "").strip()
    if not content:
        raise ValueError("内容不能为空")
    platform = str(payload.get("platform") or "X").strip() or "X"
    sig_type, sentiment, auto_reply = classify_signal_intent(
        content,
        str(payload.get("sentiment") or ""),
        str(payload.get("signal_type") or ""),
    )
    reply = str(payload.get("ai_suggested_reply") or auto_reply).strip()
    sid = _new_id("sig")
    now_iso = db.now()
    profile_id = str(payload.get("profile_id") or "").strip() or None

    with db.session() as conn:
        conn.execute(
            """
            INSERT INTO social_signals (
              id, platform, profile_id, signal_type, sentiment, author_handle,
              keyword_matched, content, source_url, ai_suggested_reply, status, captured_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'unread', ?)
            """,
            (
                sid,
                platform,
                profile_id,
                sig_type,
                sentiment,
                str(payload.get("author_handle") or "@prospect").strip(),
                str(payload.get("keyword_matched") or "").strip(),
                content,
                str(payload.get("source_url") or "").strip(),
                reply,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM social_signals WHERE id=?", (sid,)).fetchone()
    return dict(row)


def update_signal_status(sig_id: str, status: str, reply_override: str | None = None) -> dict[str, Any]:
    if status not in ("unread", "replied", "followed_up", "archived"):
        raise ValueError("无效的处理状态")
    with db.session() as conn:
        cur = conn.execute("SELECT id FROM social_signals WHERE id=?", (sig_id,)).fetchone()
        if cur is None:
            raise KeyError("记录不存在")
        if reply_override is not None:
            conn.execute(
                "UPDATE social_signals SET status=?, ai_suggested_reply=? WHERE id=?",
                (status, reply_override.strip(), sig_id),
            )
        else:
            conn.execute("UPDATE social_signals SET status=? WHERE id=?", (status, sig_id))
        row = conn.execute("SELECT * FROM social_signals WHERE id=?", (sig_id,)).fetchone()
    return dict(row)
