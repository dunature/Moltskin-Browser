"""定时任务：按天在指定时间，或按固定间隔批量打开/关闭环境。"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta
from typing import Any

from . import bookmarks_warmup, config, db, launcher

CHECK_INTERVAL = 20  # 秒
GRACE_MINUTES = 10  # 服务重启后，错过不久的任务仍然补跑


def _today() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d")


def _now_hm() -> tuple[int, int]:
    now = datetime.now().astimezone()
    return now.hour, now.minute


def _due_daily(schedule: dict[str, Any]) -> bool:
    try:
        hour, minute = (int(part) for part in str(schedule["time_of_day"]).split(":"))
    except (ValueError, AttributeError):
        return False
    if db.local_date(schedule.get("last_run_at")) == datetime.now().astimezone().date():
        return False
    weekdays = schedule.get("weekdays") or [1, 2, 3, 4, 5, 6, 7]
    if datetime.now().astimezone().isoweekday() not in weekdays:
        return False
    now_h, now_m = _now_hm()
    scheduled = hour * 60 + minute
    current = now_h * 60 + now_m
    return 0 <= current - scheduled <= GRACE_MINUTES


def _due_interval(schedule: dict[str, Any]) -> bool:
    try:
        minutes = int(schedule.get("interval_minutes") or 0)
    except (TypeError, ValueError):
        return False
    if minutes <= 0:
        return False
    last = schedule.get("last_run_at")
    if not last:
        # 新建的间隔任务从下一个完整周期开始，避免保存后立刻触发
        return False
    try:
        last_dt = datetime.fromisoformat(last)
    except ValueError:
        return False
    return datetime.now(timezone_from(last_dt)) - last_dt >= timedelta(minutes=minutes)


def timezone_from(dt: datetime) -> Any:
    return dt.tzinfo or datetime.now().astimezone().tzinfo


def _due(schedule: dict[str, Any]) -> bool:
    if not schedule["enabled"]:
        return False
    if schedule.get("mode") == "interval":
        return _due_interval(schedule)
    return _due_daily(schedule)


def resolve_profiles(schedule: dict[str, Any]) -> list[dict[str, Any]]:
    with db.session() as conn:
        if schedule["target_type"] == "ids":
            ids = schedule.get("target_ids") or []
            if not ids:
                return []
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(
                f"SELECT id, name, status, headless, user_data_dir FROM profiles WHERE id IN ({placeholders})", ids
            ).fetchall()
        elif schedule["target_type"] == "group":
            ids = schedule.get("target_ids") or []
            if not ids:
                return []
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(
                f"SELECT id, name, status, headless, user_data_dir FROM profiles WHERE group_id IN ({placeholders})",
                ids,
            ).fetchall()
        else:
            rows = conn.execute("SELECT id, name, status, headless, user_data_dir FROM profiles").fetchall()
    return [dict(row) for row in rows]


def _warmup_scheduled_profile(profile: dict[str, Any], urls: list[str]) -> None:
    pid = profile["id"]
    was_running = profile.get("status") == "running"
    orig_headless = int(profile.get("headless") or 0)
    launched_temp = False
    try:
        if not was_running:
            if not orig_headless:
                with db.session() as conn:
                    conn.execute("UPDATE profiles SET headless=1 WHERE id=?", (pid,))
            launcher.launch(pid, background=True)
            launched_temp = True
        with db.session() as conn:
            row = conn.execute("SELECT user_data_dir FROM profiles WHERE id=?", (pid,)).fetchone()
        raw_dir = row["user_data_dir"] if row else profile.get("user_data_dir")
        directory = config.stored_profile_directory(pid, raw_dir)
        report = bookmarks_warmup.run_cookie_robot_on_directory(
            directory,
            urls,
            dwell_seconds=1.8,
            scroll_rounds=2,
        )
    finally:
        if launched_temp:
            try:
                launcher.stop_profile(pid)
            except Exception:  # noqa: BLE001
                pass
            if not orig_headless:
                with db.session() as conn:
                    conn.execute("UPDATE profiles SET headless=0 WHERE id=?", (pid,))
    warmed_at = db.now()
    with db.session() as conn:
        conn.execute(
            "UPDATE profiles SET cookie_robot_warmed_at=?, updated_at=? WHERE id=?",
            (warmed_at, warmed_at, pid),
        )
    db.log("profile.warmup", pid, {"visited": report["visited_total"], "ok": report["succeeded"], "source": "schedule"})


def run_schedule(schedule: dict[str, Any]) -> dict[str, Any]:
    profiles = resolve_profiles(schedule)
    action = schedule["action"]
    preset_key = str(schedule.get("warmup_preset") or "social_global")
    warmup_urls = list(
        bookmarks_warmup.WARMUP_PRESETS.get(preset_key, bookmarks_warmup.WARMUP_PRESETS["social_global"])
    )
    ok, failed, skipped = 0, 0, 0
    errors: list[str] = []
    for profile in profiles:
        try:
            if action == "launch":
                if profile["status"] == "running":
                    skipped += 1
                    continue
                launcher.launch(profile["id"], background=True)
            elif action == "warmup":
                _warmup_scheduled_profile(profile, warmup_urls)
            else:
                if profile["status"] != "running":
                    skipped += 1
                    continue
                launcher.stop_profile(profile["id"])
            ok += 1
        except Exception as exc:  # noqa: BLE001 - 单条失败要记录下来
            failed += 1
            errors.append(f"{profile['name']}: {exc}"[:160])

    result = {"ok": ok, "failed": failed, "skipped": skipped, "errors": errors[:5]}
    with db.session() as conn:
        conn.execute(
            "UPDATE schedules SET last_run_at=?, last_result=?, updated_at=? WHERE id=?",
            (db.now(), json.dumps(result, ensure_ascii=False), db.now(), schedule["id"]),
        )
    db.log("schedule.run", schedule["id"], {"action": action, **result})
    return result


def _tick() -> None:
    with db.session() as conn:
        rows = conn.execute("SELECT * FROM schedules WHERE enabled=1").fetchall()
    for row in rows:
        schedule = dict(row)
        schedule["weekdays"] = json.loads(schedule.get("weekdays") or "[]")
        schedule["target_ids"] = json.loads(schedule.get("target_ids") or "[]")
        if not _due(schedule):
            continue
        try:
            run_schedule(schedule)
        except Exception as exc:  # noqa: BLE001 - 调度线程不能退出
            db.log("schedule.error", schedule["id"], {"error": str(exc)[:300]})


def loop(stop_event: threading.Event) -> None:
    stop_event.wait(5)
    while not stop_event.is_set():
        try:
            _tick()
        except Exception:  # noqa: BLE001 - 保持调度线程存活
            pass
        stop_event.wait(CHECK_INTERVAL)


def next_run(schedule: dict[str, Any]) -> str | None:
    """给 UI 用：算出下一次触发时间。"""
    if schedule.get("mode") == "interval":
        minutes = int(schedule.get("interval_minutes") or 0)
        if minutes <= 0:
            return None
        last = schedule.get("last_run_at")
        base = datetime.now().astimezone()
        if last:
            try:
                base = datetime.fromisoformat(last)
            except ValueError:
                base = datetime.now().astimezone()
        candidate = base + timedelta(minutes=minutes)
        now = datetime.now().astimezone()
        if candidate <= now:
            return now.isoformat()
        return candidate.isoformat()

    try:
        hour, minute = (int(part) for part in str(schedule["time_of_day"]).split(":"))
    except (ValueError, AttributeError):
        return None
    now = datetime.now().astimezone()
    weekdays = schedule.get("weekdays") or [1, 2, 3, 4, 5, 6, 7]
    for offset in range(0, 8):
        candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(days=offset)
        if candidate <= now:
            continue
        if candidate.isoweekday() in weekdays:
            return candidate.isoformat()
    return None


def start(stop_event: threading.Event) -> threading.Thread:
    thread = threading.Thread(target=loop, args=(stop_event,), name="moltskin-scheduler", daemon=True)
    thread.start()
    return thread


__all__ = ["start", "run_schedule", "resolve_profiles", "next_run"]
