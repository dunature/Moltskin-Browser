"""Upper-Layer Social Media Operations Suite (Calendar, Analytics/Shadowban Check & Radar).

Designed as a vertical operations shell on top of Moltskin's anti-detect browser kernel
and `memory_governor` time-sliced memory pool, with domain-extensible task tables ready
for E-Commerce (`domain='ecommerce'`) and Data Scraping (`domain='scraper'`).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timedelta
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
            if task_type == "post" and not payload.get("force_override_lock"):
                lock_row = conn.execute(
                    "SELECT current_day, total_days, post_lock, status FROM social_warmup_plans WHERE profile_id=?",
                    (profile_id,),
                ).fetchone()
                if lock_row and lock_row["status"] == "active" and int(lock_row["post_lock"] or 0) == 1:
                    raise ValueError(
                        f"新号冷启动防呆锁拦截：窗口「{prof['name']}」当前处于阶梯养号 Day {lock_row['current_day']}/{lock_row['total_days']} 冷启动期，"
                        "前 3~4 天盲目发帖极易触发 0 播限流或封号。请先推进养号，或在阶梯养号页手动解除防呆锁。"
                    )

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
            snap = cdp.snapshot(profile_dir, max_elements=60, include_text=True)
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


# ---------------------------------------------------------------------------
# 4. Content Matrix Remix Studio & Pre-Flight Shadowban Keyword Scanner
# ---------------------------------------------------------------------------

_SHORTENER_DOMAINS = ("bit.ly/", "tinyurl.com/", "cutt.ly/", "is.gd/", "rebrand.ly/")
_HIGH_RISK_SPAM_TERMS = (
    "whatsapp",
    "telegram me",
    "100% guaranteed",
    "free money",
    "act now",
    "click the link below",
    "加微信",
    "免费领钱",
    "稳赚不赔",
)
_REDDIT_PROMO_TERMS = ("use my code", "buy now", "limited discount", "shop now", "order today")
_LINKEDIN_BAIT_TERMS = ("comment yes", "type interested", "drop a yes", "评论扣1")

_HOOK_STYLES: tuple[tuple[str, str, str], ...] = (
    ("反常识切入", "Most teams get this completely backwards:", "90% 的团队在这件事上踩过同一个坑："),
    ("实测数据流", "Tested this workflow across real production runs — raw numbers:", "实测跑了一周的真实对比数据，直接说结论："),
    ("痛点共鸣体", "If you're tired of wasting hours on repetitive setup, read this:", "如果你每天也在被重复切号和低效排期折磨："),
    ("极简三步清单", "3 small workflow upgrades that quietly doubled our consistency:", "分享 3 个立竿见影的效率细节改造："),
    ("社区深度复盘", "Sharing an honest teardown of what actually worked (and what failed):", "复盘一下最近实操踩出来的经验与取舍："),
)

_PLATFORM_DEFAULT_TAGS: dict[str, tuple[str, ...]] = {
    "TikTok": ("#creatorworkflow", "#techsetup", "#productivityhacks", "#buildinpublic", "#desksetup"),
    "X": ("#BuildInPublic", "#SaaS", "#DevTools", "#Growth"),
    "LinkedIn": ("#Operations", "#B2BGrowth", "#DigitalWorkflow", "#Productivity"),
    "Instagram": ("#minimalsetup", "#workspacegoals", "#creatorlife", "#dailyworkflow"),
    "YouTube": ("#TechReview", "#WorkflowSetup", "#Productivity"),
    "Reddit": (),
}


def _shingles(text: str, k: int = 3) -> set[str]:
    cleaned = re.sub(r"\s+", " ", (text or "").lower()).strip()
    if len(cleaned) < k:
        return {cleaned} if cleaned else set()
    return {cleaned[i : i + k] for i in range(len(cleaned) - k + 1)}


def _jaccard_pct(a: str, b: str) -> float:
    sa, sb = _shingles(a, 3), _shingles(b, 3)
    if not sa or not sb:
        return 0.0
    return round(len(sa & sb) / max(1, len(sa | sb)) * 100.0, 1)


def scan_content_compliance(platform: str, body: str, hashtags: str = "") -> tuple[str, list[str]]:
    """Scan social post draft for platform-specific shadowban, spam, or downrank triggers."""
    plat = (platform or "X").strip()
    plat_low = plat.lower()
    combined = f"{body or ''} {hashtags or ''}"
    low = combined.lower()
    flags: list[str] = []
    severity = "clean"

    def _escalate(level: str) -> None:
        nonlocal severity
        order = {"clean": 0, "caution": 1, "high_risk": 2}
        if order.get(level, 0) > order.get(severity, 0):
            severity = level

    for dom in _SHORTENER_DOMAINS:
        if dom in low:
            flags.append(f"含高危短链域名 ({dom.rstrip('/')})，极易被反垃圾系统静默吞帖")
            _escalate("high_risk")

    for term in _HIGH_RISK_SPAM_TERMS:
        if term in low:
            flags.append(f"命中站外导流/高危营销词「{term}」，易触发 0 播或冻结")
            _escalate("high_risk")

    tag_list = re.findall(r"#[A-Za-z0-9_\u4e00-\u9fa5]+", combined)
    has_raw_url = bool(re.search(r"https?://\S+", body or ""))

    if plat_low == "reddit":
        if tag_list:
            flags.append("Reddit 社区帖不建议带 #Hashtag，易被版主与版友识别为跨平台营销号")
            _escalate("caution")
        for rt in _REDDIT_PROMO_TERMS:
            if rt in low:
                flags.append(f"命中 Reddit 硬广敏感词「{rt}」，易触发 AutoModerator 秒删")
                _escalate("high_risk")
    elif plat_low in ("x", "twitter"):
        if len(tag_list) > 2:
            flags.append(f"X 推文当前含 {len(tag_list)} 个标签（建议 ≤2 个，过多会触发算法降权）")
            _escalate("caution")
        if has_raw_url:
            flags.append("X 主推文直接带 http 外链会降权约 30%~50%，建议移至首条自评（一楼）")
            _escalate("caution")
    elif plat_low == "tiktok":
        if has_raw_url:
            flags.append("TikTok 视频文案直带网址不生效且易卡审核，建议引导主页承接")
            _escalate("high_risk")
        if len(tag_list) > 6:
            flags.append("TikTok 标签超过 6 个会稀释垂直人群精准标签池")
            _escalate("caution")
    elif plat_low == "linkedin":
        for bt in _LINKEDIN_BAIT_TERMS:
            if bt in low:
                flags.append(f"命中 LinkedIn 诱导评论降权词「{bt}」")
                _escalate("caution")

    return (severity, flags)


def _compose_persona_variant(
    *,
    source_topic: str,
    platform: str,
    prof_name: str,
    handle: str,
    persona: str,
    variant_index: int,
    tone_hint: str = "",
) -> tuple[str, str, str]:
    """Compose a distinct platform-native, persona-flavored post `(hook_style, body, hashtags)`."""
    has_cjk = bool(re.search(r"[\u4e00-\u9fff]", source_topic))
    hook_label, hook_en, hook_zh = _HOOK_STYLES[variant_index % len(_HOOK_STYLES)]
    clean_src = source_topic.strip()

    # Extract persona hashtags if mentioned in persona text
    persona_tags = re.findall(r"#[A-Za-z0-9_\u4e00-\u9fa5]+", persona or "")
    persona_brief = (persona or "").split("。")[0].split(".")[0].strip()[:60]
    plat_low = platform.lower()

    if plat_low == "reddit":
        if has_cjk:
            body = (
                f"[经验讨论] {hook_zh}\n\n"
                f"{clean_src}\n\n"
                f"补充一点个人实测背景（{persona_brief or handle or prof_name}）：相比堆砌参数，稳定性和长期维护成本才是关键。"
                "大家在同类场景下目前用哪套方案？欢迎拍砖交流。"
            )
        else:
            body = (
                f"[Discussion] {hook_en}\n\n"
                f"{clean_src}\n\n"
                "Context from our own setup: keeping the workflow lightweight mattered way more than flashy features. "
                "Curious how others in this sub are handling this right now?"
            )
        return (hook_label, body, "")

    if plat_low in ("x", "twitter"):
        default_pool = _PLATFORM_DEFAULT_TAGS["X"]
        chosen_tags = persona_tags[:2] or [
            default_pool[variant_index % len(default_pool)],
            default_pool[(variant_index + 1) % len(default_pool)],
        ]
        if has_cjk:
            body = f"{hook_zh}\n{clean_src}\n\n—— 来自一线实操复盘{f'（{tone_hint}）' if tone_hint else ''}，越克制的工具链越稳。"
        else:
            body = f"{hook_en}\n\n{clean_src}\n\nLess bloat, tighter execution, compounding daily output."
        return (hook_label, body[:275], " ".join(chosen_tags[:2]))

    if plat_low == "tiktok":
        default_pool = _PLATFORM_DEFAULT_TAGS["TikTok"]
        chosen_tags = persona_tags[:3] or [
            default_pool[variant_index % len(default_pool)],
            default_pool[(variant_index + 2) % len(default_pool)],
            default_pool[(variant_index + 3) % len(default_pool)],
        ]
        if has_cjk:
            body = (
                f"【前3秒画面Hook】{hook_zh}\n"
                f"• 核心拆解：{clean_src}\n"
                f"• 实操体感：省掉繁琐切号动作后，把精力全留给选题本身。"
            )
        else:
            body = (
                f"POV: {hook_en}\n"
                f"→ {clean_src}\n"
                "Save this for your next batch session so you don't learn it the hard way."
            )
        return (hook_label, body, " ".join(chosen_tags[:4]))

    if plat_low == "linkedin":
        default_pool = _PLATFORM_DEFAULT_TAGS["LinkedIn"]
        chosen_tags = persona_tags[:3] or [
            default_pool[variant_index % len(default_pool)],
            default_pool[(variant_index + 1) % len(default_pool)],
        ]
        if has_cjk:
            body = (
                f"{hook_zh}\n\n"
                f"近期团队落地观察：\n{clean_src}\n\n"
                "真正的规模化效率，来自把标准化SOP沉淀到底座里，而不是靠人力堆时长。你们团队今年最提效的一项改动是什么？"
            )
        else:
            body = (
                f"{hook_en}\n\n"
                f"Key operational takeaway from our team:\n{clean_src}\n\n"
                "Sustainable scale comes from repeatable systems, not brute-force tab switching. How is your team approaching this?"
            )
        return (hook_label, body, " ".join(chosen_tags[:3]))

    default_pool = _PLATFORM_DEFAULT_TAGS.get(platform, _PLATFORM_DEFAULT_TAGS["Instagram"])
    chosen_tags = persona_tags[:3] or list(default_pool[:3])
    body = f"{hook_zh if has_cjk else hook_en}\n\n{clean_src}"
    return (hook_label, body, " ".join(chosen_tags[:3]))


def _hydrate_remix_row(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["risk_flags"] = json.loads(d.get("risk_flags") or "[]")
    return d


def list_remix_drafts(batch_id: str | None = None, limit: int = 80) -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if batch_id and batch_id != "all":
        clauses.append("d.batch_id = ?")
        params.append(batch_id)
    where_sql = " AND ".join(clauses)
    with db.session() as conn:
        rows = conn.execute(
            f"""
            SELECT d.*, p.name AS profile_name, p.account_username
              FROM social_remix_drafts d
              LEFT JOIN profiles p ON p.id = d.profile_id
             WHERE {where_sql}
             ORDER BY d.created_at DESC
             LIMIT ?
            """,
            (*params, max(1, min(int(limit), 300))),
        ).fetchall()
    return [_hydrate_remix_row(r) for r in rows]


def generate_matrix_remix(payload: dict[str, Any]) -> dict[str, Any]:
    """Generate differentiated, persona-adapted drafts across multiple social profiles."""
    source_topic = str(payload.get("source_topic") or "").strip()
    if not source_topic:
        raise ValueError("请输入母稿正文或核心产品卖点")

    raw_pids = payload.get("profile_ids")
    req_pids = [str(x).strip() for x in raw_pids if str(x).strip()] if isinstance(raw_pids, list) else []
    tone_hint = str(payload.get("tone_hint") or "").strip()

    with db.session() as conn:
        if req_pids:
            placeholders = ",".join("?" for _ in req_pids)
            profs = conn.execute(
                f"""
                SELECT p.*, m.persona
                  FROM profiles p
                  LEFT JOIN agent_window_memories m ON m.profile_id = p.id
                 WHERE p.id IN ({placeholders})
                """,
                tuple(req_pids),
            ).fetchall()
        else:
            profs = conn.execute(
                """
                SELECT p.*, m.persona
                  FROM profiles p
                  LEFT JOIN agent_window_memories m ON m.profile_id = p.id
                 WHERE COALESCE(p.store_guard_enabled, 0) = 0
                 ORDER BY p.created_at ASC LIMIT 4
                """
            ).fetchall()

        if not profs:
            raise ValueError("未找到可用于裂变分发的社媒窗口，请先创建或勾选目标窗口")

        batch_id = _new_id("rmx")
        now_iso = db.now()
        created_ids: list[str] = []
        previous_bodies: list[str] = []

        for idx, p in enumerate(profs):
            platform = _primary_platform(p["social_platform"])
            if platform in ("Web", "Amazon", "Shopify"):
                platform = "TikTok" if idx % 2 == 0 else "X"
            persona = str(p["persona"] or "").strip()
            hook_style, body, hashtags = _compose_persona_variant(
                source_topic=source_topic,
                platform=platform,
                prof_name=p["name"],
                handle=p["account_username"] or "",
                persona=persona,
                variant_index=idx,
                tone_hint=tone_hint,
            )
            # Measure max similarity against sibling variants so accounts don't collide
            sim = max([_jaccard_pct(body, prev) for prev in previous_bodies], default=_jaccard_pct(body, source_topic) * 0.55)
            previous_bodies.append(body)

            risk_level, risk_flags = scan_content_compliance(platform, body, hashtags)
            did = _new_id("drf")
            persona_summary = (persona.split("。")[0].split(".")[0].strip()[:70]) if persona else f"{platform} 默认原生风格"

            conn.execute(
                """
                INSERT INTO social_remix_drafts (
                  id, batch_id, source_topic, profile_id, platform, persona_summary,
                  hook_style, rewritten_body, hashtags, similarity_pct,
                  risk_level, risk_flags, pushed_task_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                (
                    did,
                    batch_id,
                    source_topic[:600],
                    p["id"],
                    platform,
                    persona_summary,
                    hook_style,
                    body,
                    hashtags,
                    round(min(sim, 99.0), 1),
                    risk_level,
                    json.dumps(risk_flags, ensure_ascii=False),
                    now_iso,
                    now_iso,
                ),
            )
            created_ids.append(did)

    drafts = [d for d in list_remix_drafts(batch_id=batch_id, limit=50) if d["id"] in created_ids]
    db.log("social.remix_generate", batch_id, {"count": len(drafts)})
    return {"batch_id": batch_id, "drafts": drafts}


def sanitize_remix_draft(draft_id: str) -> dict[str, Any]:
    """One-click clean sensitive words, excess hashtags, or raw URLs according to platform rules."""
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM social_remix_drafts WHERE id=?", (draft_id,)).fetchone()
        if cur is None:
            raise KeyError("裂变草稿不存在")
        plat = str(cur["platform"] or "X")
        body = str(cur["rewritten_body"] or "")
        tags = str(cur["hashtags"] or "")

        for dom in _SHORTENER_DOMAINS:
            body = re.sub(rf"https?://{re.escape(dom)}\S*", "[主页置顶链接]", body, flags=re.IGNORECASE)
        for term in _HIGH_RISK_SPAM_TERMS:
            body = re.sub(re.escape(term), "", body, flags=re.IGNORECASE)

        if plat.lower() == "reddit":
            body = re.sub(r"#[A-Za-z0-9_\u4e00-\u9fa5]+", "", body)
            for rt in _REDDIT_PROMO_TERMS:
                body = re.sub(re.escape(rt), "check the benchmark notes", body, flags=re.IGNORECASE)
            tags = ""
        elif plat.lower() in ("x", "twitter"):
            body = re.sub(r"https?://(\S+)", r"[链接见评论区一楼]", body)
            tag_tokens = re.findall(r"#[A-Za-z0-9_\u4e00-\u9fa5]+", tags)
            tags = " ".join(tag_tokens[:2])
        elif plat.lower() == "tiktok":
            body = re.sub(r"https?://\S+", "", body)
            tag_tokens = re.findall(r"#[A-Za-z0-9_\u4e00-\u9fa5]+", tags)
            tags = " ".join(tag_tokens[:5])

        body = re.sub(r"[ \t]{2,}", " ", body).strip()
        risk_level, risk_flags = scan_content_compliance(plat, body, tags)
        conn.execute(
            "UPDATE social_remix_drafts SET rewritten_body=?, hashtags=?, risk_level=?, risk_flags=?, updated_at=? WHERE id=?",
            (body, tags, risk_level, json.dumps(risk_flags, ensure_ascii=False), db.now(), draft_id),
        )
        row = conn.execute(
            "SELECT d.*, p.name AS profile_name, p.account_username "
            "FROM social_remix_drafts d LEFT JOIN profiles p ON p.id = d.profile_id WHERE d.id=?",
            (draft_id,),
        ).fetchone()
    return _hydrate_remix_row(row)


def delete_remix_draft(draft_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM social_remix_drafts WHERE id=?", (draft_id,)).rowcount
    return bool(deleted)


def push_remix_drafts_to_calendar(payload: dict[str, Any]) -> dict[str, Any]:
    """Batch-schedule selected remix variants into `ops_calendar_tasks` with staggered intervals."""
    raw_ids = payload.get("draft_ids")
    draft_ids = [str(x).strip() for x in raw_ids if str(x).strip()] if isinstance(raw_ids, list) else []
    if not draft_ids:
        raise ValueError("请先勾选要批量排期的裂变草稿")

    stagger_min = max(5, min(int(payload.get("stagger_minutes") or 35), 720))
    jitter_min = max(0, min(int(payload.get("jitter_minutes") if payload.get("jitter_minutes") is not None else 12), 120))
    swap_after = bool(payload.get("swap_out_after", True))
    raw_start = str(payload.get("start_time") or "").strip()
    try:
        base_dt = datetime.fromisoformat(raw_start) if raw_start else (datetime.now().astimezone() + timedelta(minutes=30))
    except ValueError:
        base_dt = datetime.now().astimezone() + timedelta(minutes=30)

    placeholders = ",".join("?" for _ in draft_ids)
    with db.session() as conn:
        rows = conn.execute(
            f"SELECT * FROM social_remix_drafts WHERE id IN ({placeholders}) ORDER BY created_at ASC",
            tuple(draft_ids),
        ).fetchall()

    scheduled_tasks: list[dict[str, Any]] = []
    skipped_locked: list[str] = []

    for idx, r in enumerate(rows):
        if r["pushed_task_id"]:
            continue
        slot_dt = base_dt + timedelta(minutes=idx * stagger_min)
        full_content = f"{r['rewritten_body']}\n{r['hashtags']}".strip()
        first_line = r["rewritten_body"].splitlines()[0][:48] if r["rewritten_body"] else r["source_topic"][:48]
        try:
            task = create_calendar_task(
                {
                    "domain": "social",
                    "profile_id": r["profile_id"],
                    "platform": r["platform"],
                    "task_type": "post",
                    "title": f"[{r['platform']} 矩阵裂变] {first_line}",
                    "content_body": full_content,
                    "scheduled_at": slot_dt.strftime("%Y-%m-%dT%H:%M"),
                    "jitter_minutes": jitter_min,
                    "slice_duration_min": 8,
                    "swap_out_after": swap_after,
                }
            )
            scheduled_tasks.append(task)
            with db.session() as conn:
                conn.execute(
                    "UPDATE social_remix_drafts SET pushed_task_id=?, updated_at=? WHERE id=?",
                    (task["id"], db.now(), r["id"]),
                )
        except ValueError as exc:
            skipped_locked.append(str(exc))

    return {
        "scheduled_count": len(scheduled_tasks),
        "skipped_locked": skipped_locked,
        "tasks": scheduled_tasks,
    }


# ---------------------------------------------------------------------------
# 5. 7/14-Day Escalating Account Warmup Playbooks & Cold-Start Post Lock
# ---------------------------------------------------------------------------

WARMUP_PLAYBOOKS: dict[str, dict[str, Any]] = {
    "tiktok_7d": {
        "key": "tiktok_7d",
        "platform": "TikTok",
        "label": "TikTok 美区/英区新号 7 天破冷启动剧本",
        "total_days": 7,
        "cold_start_days": 3,
        "default_minutes": 12,
        "phases": [
            "Day 1–3 冷启动打标签期（开启发帖防呆锁）：搜索垂直赛道关键词刷 For You，模拟 85%+ 完播停留，0 发帖 0 改外链",
            "Day 4–5 同频互动驯化期（自动解除发帖锁）：对垂直腰部视频随机点赞 2~4 次、收藏 1~2 次，固化受众人群池",
            "Day 6–7 原生破冰首投期：发布首条无硬广垂直内容，测试 300~800 基础自然流池是否正常放量",
        ],
    },
    "reddit_karma_14d": {
        "key": "reddit_karma_14d",
        "platform": "Reddit",
        "label": "Reddit 14 天 CQS 信誉分与 Comment Karma 养成剧本",
        "total_days": 14,
        "cold_start_days": 4,
        "default_minutes": 15,
        "phases": [
            "Day 1–4 潜水上浮期（严禁发主帖 Post Lock）：加入 5~8 个垂直 Subreddit，自然阅读长帖并随机 Upvote 3~5 次",
            "Day 5–10 Comment Karma 积累期：在 Rising/New 帖子下留纯干货回复攒够 50+ 评论 Karma，严禁带任何链接",
            "Day 11–14 高信誉解锁期：账号 CQS 达标，解锁深度讨论主帖与软性经验复盘权限",
        ],
    },
    "x_authority_7d": {
        "key": "x_authority_7d",
        "platform": "X",
        "label": "X (Twitter) 7 天防冻结与 Reply-Guy 权重孵化剧本",
        "total_days": 7,
        "cold_start_days": 3,
        "default_minutes": 10,
        "phases": [
            "Day 1–3 静默关注期（开启发帖锁）：关注赛道内 10~15 位头部创作者，阅读长推 Thread 并添加书签",
            "Day 4–5 高价值神评期：在头部推文评论区输出带数据/观点的补充回复，借势大 V 流量涨首批精准粉",
            "Day 6–7 原创发布期：开启每日 1~2 条原创短推，外链统一放一楼自评防降权",
        ],
    },
    "linkedin_ssi_14d": {
        "key": "linkedin_ssi_14d",
        "platform": "LinkedIn",
        "label": "LinkedIn B2B 14 天 SSI 指数与高管号预热剧本",
        "total_days": 14,
        "cold_start_days": 4,
        "default_minutes": 10,
        "phases": [
            "Day 1–4 档案静置与动态浏览：完善职业履历，每日自然阅读行业 Feed 8~10 分钟",
            "Day 5–9 行业互动期：给目标决策人动态点赞并留专业见解评论，每日连接请求 ≤5 人",
            "Day 10–14 B2B 获客投产期：开启行业洞察图文排期与每日 ≤15 人精准破冰建联",
        ],
    },
    "instagram_7d": {
        "key": "instagram_7d",
        "platform": "Instagram",
        "label": "Instagram Reels / 视觉种草号 7 天审美标签预热剧本",
        "total_days": 7,
        "cold_start_days": 3,
        "default_minutes": 10,
        "phases": [
            "Day 1–3 Explore 视觉完播期（开启发帖锁）：浏览同调性穿搭/桌面美学账号并收藏灵感帖",
            "Day 4–5 Story 停留与轻互动：完整观看关注列表 Story 并随机点赞同赛道 Reels",
            "Day 6–7 4:5 轮播图/Reels 首发期：解锁日常视觉排期",
        ],
    },
}


def _stage_and_note_for_day(tpl: dict[str, Any], day: int) -> tuple[str, int, str]:
    total = int(tpl["total_days"])
    cold = int(tpl["cold_start_days"])
    phases = tpl["phases"]
    if day <= cold:
        return ("cold_start", 1, phases[0])
    if day < total - 1:
        return ("engagement_build", 0, phases[1])
    if day < total:
        return ("post_ready", 0, phases[2])
    return ("graduated", 0, "已完成全周期阶梯养号，账号权重成熟可正常排期与挂载转化")


def _hydrate_warmup_row(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["post_lock"] = bool(d.get("post_lock", 0))
    tpl = WARMUP_PLAYBOOKS.get(d.get("template_key") or "tiktok_7d") or WARMUP_PLAYBOOKS["tiktok_7d"]
    d["template_label"] = tpl["label"]
    d["phases"] = tpl["phases"]
    d["hibernated"] = bool(d.get("hibernated_at"))
    return d


def list_warmup_plans() -> dict[str, Any]:
    with db.session() as conn:
        rows = conn.execute(
            """
            SELECT w.*, p.name AS profile_name, p.account_username, p.status AS profile_status,
                   p.hibernated_at, px.country AS proxy_country
              FROM social_warmup_plans w
              JOIN profiles p ON p.id = w.profile_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
             ORDER BY w.created_at DESC
            """
        ).fetchall()
    plans = [_hydrate_warmup_row(r) for r in rows]
    cold_locked = sum(1 for x in plans if x["post_lock"] and x["status"] == "active")
    graduated = sum(1 for x in plans if x["stage"] in ("post_ready", "graduated"))
    avg_trust = round(sum(int(x["trust_score"] or 0) for x in plans) / len(plans)) if plans else 0
    return {
        "summary": {
            "total_plans": len(plans),
            "cold_locked_count": cold_locked,
            "graduated_count": graduated,
            "avg_trust_score": avg_trust,
        },
        "playbooks": list(WARMUP_PLAYBOOKS.values()),
        "plans": plans,
    }


def enroll_warmup_plan(payload: dict[str, Any]) -> dict[str, Any]:
    raw_pids = payload.get("profile_ids")
    if isinstance(raw_pids, list) and raw_pids:
        pids = [str(x).strip() for x in raw_pids if str(x).strip()]
    elif payload.get("profile_id"):
        pids = [str(payload["profile_id"]).strip()]
    else:
        pids = []
    if not pids:
        raise ValueError("请选择要加入阶梯养号剧本的窗口")

    template_key = str(payload.get("template_key") or "tiktok_7d").strip()
    tpl = WARMUP_PLAYBOOKS.get(template_key) or WARMUP_PLAYBOOKS["tiktok_7d"]
    niche = str(payload.get("niche_keywords") or "").strip()
    daily_min = max(3, min(int(payload.get("daily_minutes") or tpl["default_minutes"]), 60))
    start_day = max(1, min(int(payload.get("current_day") or 1), int(tpl["total_days"])))
    stage, post_lock, note = _stage_and_note_for_day(tpl, start_day)
    init_trust = min(95, 20 + start_day * (70 // int(tpl["total_days"])))

    enrolled: list[dict[str, Any]] = []
    now_iso = db.now()
    with db.session() as conn:
        for pid in pids:
            prof = conn.execute("SELECT * FROM profiles WHERE id=?", (pid,)).fetchone()
            if prof is None:
                continue
            plat = tpl["platform"] or _primary_platform(prof["social_platform"])
            existing = conn.execute("SELECT id FROM social_warmup_plans WHERE profile_id=?", (pid,)).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE social_warmup_plans
                       SET platform=?, template_key=?, total_days=?, current_day=?, stage=?,
                           post_lock=?, niche_keywords=?, daily_minutes=?, trust_score=?,
                           progress_note=?, status='active', updated_at=?
                     WHERE profile_id=?
                    """,
                    (
                        plat, tpl["key"], tpl["total_days"], start_day, stage,
                        post_lock, niche, daily_min, init_trust, note, now_iso, pid,
                    ),
                )
            else:
                wid = _new_id("wmp")
                conn.execute(
                    """
                    INSERT INTO social_warmup_plans (
                      id, profile_id, platform, template_key, total_days, current_day,
                      stage, post_lock, niche_keywords, daily_minutes, trust_score,
                      progress_note, runs_completed, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'active', ?, ?)
                    """,
                    (
                        wid, pid, plat, tpl["key"], tpl["total_days"], start_day,
                        stage, post_lock, niche, daily_min, init_trust, note, now_iso, now_iso,
                    ),
                )
            row = conn.execute(
                """
                SELECT w.*, p.name AS profile_name, p.account_username, p.status AS profile_status,
                       p.hibernated_at, px.country AS proxy_country
                  FROM social_warmup_plans w
                  JOIN profiles p ON p.id = w.profile_id
                  LEFT JOIN proxies px ON px.id = p.proxy_id
                 WHERE w.profile_id = ?
                """,
                (pid,),
            ).fetchone()
            enrolled.append(_hydrate_warmup_row(row))
    db.log("social.warmup_enroll", None, {"template_key": tpl["key"], "count": len(enrolled)})
    return {"enrolled_count": len(enrolled), "plans": enrolled}


def update_warmup_plan(plan_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM social_warmup_plans WHERE id=?", (plan_id,)).fetchone()
        if cur is None:
            raise KeyError("养号计划不存在")
        post_lock = (1 if payload["post_lock"] else 0) if "post_lock" in payload else int(cur["post_lock"])
        status = str(payload.get("status") or cur["status"]).strip()
        if status not in ("active", "paused", "completed"):
            status = cur["status"]
        conn.execute(
            "UPDATE social_warmup_plans SET post_lock=?, status=?, updated_at=? WHERE id=?",
            (post_lock, status, db.now(), plan_id),
        )
        row = conn.execute(
            """
            SELECT w.*, p.name AS profile_name, p.account_username, p.status AS profile_status,
                   p.hibernated_at, px.country AS proxy_country
              FROM social_warmup_plans w
              JOIN profiles p ON p.id = w.profile_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
             WHERE w.id = ?
            """,
            (plan_id,),
        ).fetchone()
    return _hydrate_warmup_row(row)


def advance_warmup_day(plan_id: str, *, auto_launch_slice: bool = False) -> dict[str, Any]:
    """Execute one daily warmup wave (optional live browser time-slice + RAM swap) and advance maturity day."""
    from . import launcher

    with db.session() as conn:
        cur = conn.execute("SELECT * FROM social_warmup_plans WHERE id=?", (plan_id,)).fetchone()
        if cur is None:
            raise KeyError("养号计划不存在")
        prof = conn.execute("SELECT * FROM profiles WHERE id=?", (cur["profile_id"],)).fetchone()
        sess = conn.execute(
            "SELECT id FROM sessions WHERE profile_id=? AND state IN ('starting','running') LIMIT 1",
            (cur["profile_id"],),
        ).fetchone()

    pid = cur["profile_id"]
    was_running = sess is not None
    launched_temp = False

    if (was_running or auto_launch_slice) and prof is not None:
        try:
            if not was_running and auto_launch_slice:
                memory_governor.acquire_lease(pid, f"warmup:{plan_id}")
                memory_governor.ensure_capacity_for_launch(pid, force_evict_idle=True)
                launcher.launch(pid, actor="warmup_playbook", background=True)
                launched_temp = True
                time.sleep(0.8)
            profile_dir = config.stored_profile_directory(pid, prof["user_data_dir"])
            feed_url = PLATFORM_HOME_URLS.get(cur["platform"], "https://www.tiktok.com/explore")
            cdp.navigate(profile_dir, feed_url, wait_until="domcontentloaded", timeout=15.0)
            for _ in range(2):
                cdp.scroll(profile_dir, delta_y=520.0, humanize_input=True)
                time.sleep(0.25)
        except Exception:  # noqa: BLE001
            pass
        finally:
            if launched_temp:
                memory_governor.release_lease(pid)
                if not int(prof["pinned_resident"] or 0):
                    try:
                        memory_governor.hibernate_profile(pid, reason="warmup_slice_done", force=False)
                    except Exception:  # noqa: BLE001
                        pass

    tpl = WARMUP_PLAYBOOKS.get(cur["template_key"]) or WARMUP_PLAYBOOKS["tiktok_7d"]
    total = int(cur["total_days"] or tpl["total_days"])
    next_day = min(total, int(cur["current_day"] or 1) + 1)
    runs = int(cur["runs_completed"] or 0) + 1
    stage, auto_lock, note = _stage_and_note_for_day(tpl, next_day)
    step_gain = max(6, round(75 / max(1, total)))
    new_trust = min(100, int(cur["trust_score"] or 25) + step_gain)
    new_status = "completed" if stage == "graduated" and runs >= total else "active"
    now_iso = db.now()

    with db.session() as conn:
        conn.execute(
            """
            UPDATE social_warmup_plans
               SET current_day=?, stage=?, post_lock=?, trust_score=?, progress_note=?,
                   runs_completed=?, last_run_at=?, status=?, updated_at=?
             WHERE id=?
            """,
            (next_day, stage, auto_lock, new_trust, note, runs, now_iso, new_status, now_iso, plan_id),
        )
        conn.execute("UPDATE profiles SET cookie_robot_warmed_at=?, updated_at=? WHERE id=?", (now_iso, now_iso, pid))
        row = conn.execute(
            """
            SELECT w.*, p.name AS profile_name, p.account_username, p.status AS profile_status,
                   p.hibernated_at, px.country AS proxy_country
              FROM social_warmup_plans w
              JOIN profiles p ON p.id = w.profile_id
              LEFT JOIN proxies px ON px.id = p.proxy_id
             WHERE w.id = ?
            """,
            (plan_id,),
        ).fetchone()
    return _hydrate_warmup_row(row)


def generate_warmup_calendar_tasks(plan_id: str, days_ahead: int = 5) -> dict[str, Any]:
    """Populate the next N days of daily time-sliced `warmup` tasks into `#/social-calendar`."""
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM social_warmup_plans WHERE id=?", (plan_id,)).fetchone()
    if cur is None:
        raise KeyError("养号计划不存在")

    tpl = WARMUP_PLAYBOOKS.get(cur["template_key"]) or WARMUP_PLAYBOOKS["tiktok_7d"]
    total = int(cur["total_days"] or tpl["total_days"])
    start_day = int(cur["current_day"] or 1)
    span = max(1, min(int(days_ahead), total - start_day + 1, 14))
    base_dt = datetime.now().astimezone().replace(hour=10, minute=30, second=0, microsecond=0)

    created: list[dict[str, Any]] = []
    for offset in range(span):
        day_num = min(total, start_day + offset)
        _stg, _lck, phase_desc = _stage_and_note_for_day(tpl, day_num)
        sched_dt = base_dt + timedelta(days=offset)
        task = create_calendar_task(
            {
                "domain": "social",
                "profile_id": cur["profile_id"],
                "platform": cur["platform"],
                "task_type": "warmup",
                "title": f"[Day {day_num}/{total} 阶梯养号] {cur['platform']} 垂直刷流互动",
                "content_body": f"{phase_desc}" + (f" · 兴趣词：{cur['niche_keywords']}" if cur["niche_keywords"] else ""),
                "scheduled_at": sched_dt.strftime("%Y-%m-%dT%H:%M"),
                "jitter_minutes": 18,
                "slice_duration_min": int(cur["daily_minutes"] or 10),
                "swap_out_after": True,
            }
        )
        created.append(task)
    return {"created_count": len(created), "tasks": created}


def delete_warmup_plan(plan_id: str) -> bool:
    with db.session() as conn:
        deleted = conn.execute("DELETE FROM social_warmup_plans WHERE id=?", (plan_id,)).rowcount
    return bool(deleted)
