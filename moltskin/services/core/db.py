"""SQLite 数据层（标准库 sqlite3，单内核 Moltskin Chromium）。"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterable

from . import config

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS groups (
  id          TEXT PRIMARY KEY,
  name        TEXT NOT NULL,
  parent_id   TEXT REFERENCES groups(id) ON DELETE SET NULL,
  sort_order  INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS proxies (
  id              TEXT PRIMARY KEY,
  name            TEXT NOT NULL,
  protocol        TEXT NOT NULL CHECK (protocol IN ('http','https','socks5')),
  host            TEXT NOT NULL,
  port            INTEGER NOT NULL,
  username        TEXT,
  password        TEXT,
  exit_ip         TEXT,
  country         TEXT,
  timezone        TEXT,
  latitude        REAL,
  longitude       REAL,
  latency_ms      INTEGER,
  status          TEXT NOT NULL DEFAULT 'unchecked',
  last_checked_at TEXT,
  created_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profiles (
  id               TEXT PRIMARY KEY,
  name             TEXT NOT NULL UNIQUE,
  group_id         TEXT REFERENCES groups(id) ON DELETE SET NULL,
  proxy_id         TEXT REFERENCES proxies(id) ON DELETE SET NULL,
  tags             TEXT NOT NULL DEFAULT '[]',
  remark           TEXT NOT NULL DEFAULT '',
  os               TEXT NOT NULL DEFAULT 'native',
  engine           TEXT NOT NULL DEFAULT 'chromium' CHECK (engine IN ('chromium')),
  chromium_version TEXT NOT NULL DEFAULT '',
  chromium_user_agent TEXT NOT NULL DEFAULT '',
  preview_platform TEXT NOT NULL DEFAULT '',
  preview_platform_version TEXT NOT NULL DEFAULT '',
  preview_architecture TEXT NOT NULL DEFAULT '',
  local_fonts      TEXT NOT NULL DEFAULT 'standard' CHECK (local_fonts IN ('standard','restricted')),
  media_capture    TEXT NOT NULL DEFAULT 'standard' CHECK (media_capture IN ('standard','blocked')),
  geolocation      TEXT NOT NULL DEFAULT 'standard' CHECK (geolocation IN ('standard','blocked','auto','custom')),
  geolocation_latitude REAL,
  geolocation_longitude REAL,
  geolocation_accuracy REAL NOT NULL DEFAULT 0,
  webrtc_policy    TEXT NOT NULL DEFAULT 'standard' CHECK (webrtc_policy IN ('standard','proxy','disabled')),
  hardware_reporting TEXT NOT NULL DEFAULT 'standard' CHECK (hardware_reporting IN ('standard','limited')),
  canvas_readback  TEXT NOT NULL DEFAULT 'standard' CHECK (canvas_readback IN ('standard','blocked')),
  webgl_debug_info TEXT NOT NULL DEFAULT 'standard' CHECK (webgl_debug_info IN ('standard','blocked')),
  chromium_js_heap_mb INTEGER NOT NULL DEFAULT 0,
  chromium_mute_audio INTEGER NOT NULL DEFAULT 0,
  chromium_renderer_limit INTEGER NOT NULL DEFAULT 0,
  chromium_hardware_concurrency INTEGER NOT NULL DEFAULT 0,
  chromium_device_memory INTEGER NOT NULL DEFAULT 0,
  browser_language TEXT NOT NULL DEFAULT '',
  browser_timezone TEXT NOT NULL DEFAULT '',
  locale_auto      INTEGER NOT NULL DEFAULT 1 CHECK (locale_auto IN (0,1)),
  browser_window_size TEXT NOT NULL DEFAULT '',
  chromium_screen TEXT NOT NULL DEFAULT '',
  chromium_platform TEXT NOT NULL DEFAULT '',
  chromium_webgl TEXT NOT NULL DEFAULT '',
  chromium_canvas_noise INTEGER NOT NULL DEFAULT 0 CHECK (chromium_canvas_noise IN (0,1)),
  chromium_audio_noise INTEGER NOT NULL DEFAULT 0 CHECK (chromium_audio_noise IN (0,1)),
  startup_page     TEXT NOT NULL DEFAULT 'default' CHECK (startup_page IN ('default','dashboard','blank','restore','custom')),
  startup_urls     TEXT NOT NULL DEFAULT '[]',
  block_images     INTEGER NOT NULL DEFAULT 0 CHECK (block_images IN (0,1)),
  social_platform  TEXT NOT NULL DEFAULT '',
  account_username TEXT NOT NULL DEFAULT '',
  account_password TEXT NOT NULL DEFAULT '',
  totp_secret      TEXT NOT NULL DEFAULT '',
  cookie_robot_warmed_at TEXT,
  browser_version  TEXT,
  fingerprint      TEXT NOT NULL DEFAULT '{}',
  user_data_dir    TEXT NOT NULL,
  headless         INTEGER NOT NULL DEFAULT 0,
  status           TEXT NOT NULL DEFAULT 'draft',
  last_session_id  TEXT,
  last_opened_at   TEXT,
  open_count       INTEGER NOT NULL DEFAULT 0,
  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_profiles_status ON profiles(status);
CREATE INDEX IF NOT EXISTS idx_profiles_group  ON profiles(group_id);
CREATE INDEX IF NOT EXISTS idx_profiles_proxy  ON profiles(proxy_id);

CREATE TABLE IF NOT EXISTS trashed_profiles (
  id              TEXT PRIMARY KEY,
  name            TEXT NOT NULL,
  engine          TEXT NOT NULL,
  trashed_at      TEXT NOT NULL,
  purge_started   INTEGER NOT NULL DEFAULT 0 CHECK (purge_started IN (0,1)),
  profile_json    TEXT NOT NULL,
  sessions_json   TEXT NOT NULL,
  extensions_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profile_preset_drafts (
  id          TEXT NOT NULL,
  os          TEXT NOT NULL,
  preset      TEXT NOT NULL,
  created_at  TEXT NOT NULL,
  PRIMARY KEY (id, os)
);

CREATE TABLE IF NOT EXISTS sessions (
  id            TEXT PRIMARY KEY,
  profile_id    TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  browser_version TEXT,
  pid           INTEGER,
  state         TEXT NOT NULL,
  error_code    TEXT,
  error_message TEXT,
  started_at    TEXT NOT NULL,
  ended_at      TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_profile ON sessions(profile_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_state   ON sessions(state);

CREATE TABLE IF NOT EXISTS logs (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  actor      TEXT,
  action     TEXT NOT NULL,
  target_id  TEXT,
  detail     TEXT,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_logs_created ON logs(created_at DESC);

CREATE TABLE IF NOT EXISTS settings (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS extensions (
  id          TEXT PRIMARY KEY,
  name        TEXT NOT NULL,
  version     TEXT NOT NULL DEFAULT '',
  description TEXT NOT NULL DEFAULT '',
  filename    TEXT NOT NULL DEFAULT '',
  size        INTEGER NOT NULL DEFAULT 0,
  enabled     INTEGER NOT NULL DEFAULT 1,
  created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profile_extensions (
  profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  ext_id     TEXT NOT NULL REFERENCES extensions(id) ON DELETE CASCADE,
  PRIMARY KEY (profile_id, ext_id)
);

CREATE TABLE IF NOT EXISTS schedules (
  id               TEXT PRIMARY KEY,
  name             TEXT NOT NULL,
  action           TEXT NOT NULL CHECK (action IN ('launch','stop','warmup')),
  mode             TEXT NOT NULL DEFAULT 'daily',
  interval_minutes INTEGER NOT NULL DEFAULT 60,
  warmup_preset    TEXT NOT NULL DEFAULT 'social_global',
  time_of_day      TEXT NOT NULL,
  weekdays         TEXT NOT NULL DEFAULT '[1,2,3,4,5,6,7]',
  target_type      TEXT NOT NULL DEFAULT 'all',
  target_ids       TEXT NOT NULL DEFAULT '[]',
  enabled          INTEGER NOT NULL DEFAULT 1,
  last_run_at      TEXT,
  last_result      TEXT,
  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookmarks (
  id          TEXT PRIMARY KEY,
  title       TEXT NOT NULL,
  url         TEXT NOT NULL,
  folder      TEXT NOT NULL DEFAULT '',
  group_id    TEXT REFERENCES groups(id) ON DELETE CASCADE,
  sort_order  INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_bookmarks_group ON bookmarks(group_id, sort_order);

CREATE TABLE IF NOT EXISTS agent_window_memories (
  profile_id     TEXT PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
  persona        TEXT NOT NULL DEFAULT '',
  sop_playbook   TEXT NOT NULL DEFAULT '',
  sop_updated_at TEXT NOT NULL DEFAULT '',
  sop_runs_since INTEGER NOT NULL DEFAULT 0,
  facts_json     TEXT NOT NULL DEFAULT '[]',
  recent_json    TEXT NOT NULL DEFAULT '[]',
  last_url       TEXT NOT NULL DEFAULT '',
  updated_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_threads (
  id              TEXT PRIMARY KEY,
  title           TEXT NOT NULL DEFAULT '新对话',
  scope_profiles  TEXT NOT NULL DEFAULT '[]',
  messages_json   TEXT NOT NULL DEFAULT '[]',
  ui_events_json  TEXT NOT NULL DEFAULT '[]',
  created_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_agent_threads_updated ON agent_threads(updated_at DESC);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def today_start_utc() -> str:
    """本地“今天 0 点”对应的 UTC 时间。"""
    local_midnight = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    return local_midnight.astimezone(timezone.utc).isoformat()


def count_launches_since(conn: sqlite3.Connection, since: str) -> int:
    """Trashing an environment must not reset today's launch usage."""
    return conn.execute(
        "SELECT (SELECT COUNT(*) FROM sessions WHERE started_at >= ?) + "
        "(SELECT COUNT(*) FROM trashed_profiles t, json_each(t.sessions_json) h "
        "WHERE t.trashed_at >= ? AND json_extract(h.value, '$.started_at') >= ?)",
        (since, since, since),
    ).fetchone()[0]


def valid_archived_sessions(sessions: Any, profile_id: str) -> bool:
    return isinstance(sessions, list) and all(
        isinstance(session, dict) and session.get("profile_id") == profile_id
        and session.get("state") in ("stopped", "crashed", "failed", "killed")
        for session in sessions
    )


def local_date(iso: str | None):
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso).astimezone().date()
    except ValueError:
        return None


def connect() -> sqlite3.Connection:
    config.ensure_dirs()
    conn = sqlite3.connect(config.DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def session():
    """自动提交/回滚并关闭连接。"""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    config.ensure_dirs()
    with session() as conn:
        conn.executescript(SCHEMA)
        _migrate(conn)
        from .secret_store import encrypt, is_encrypted
        for row in conn.execute(
                "SELECT id, password FROM proxies WHERE password IS NOT NULL AND password != ''"):
            if not is_encrypted(row["password"]):
                conn.execute("UPDATE proxies SET password=? WHERE id=?",
                             (encrypt(row["password"]), row["id"]))
        for col in ("account_password", "totp_secret"):
            for row in conn.execute(
                f"SELECT id, {col} AS val FROM profiles WHERE {col} IS NOT NULL AND {col} != ''"
            ):
                if not is_encrypted(row["val"]):
                    conn.execute(
                        f"UPDATE profiles SET {col}=? WHERE id=?",
                        (encrypt(row["val"]), row["id"]),
                    )
        for key, value in config.DEFAULTS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
                (key, json.dumps(value)),
            )


def _migrate_trashed_profiles_to_chromium(conn: sqlite3.Connection) -> None:
    if not conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='trashed_profiles'"
    ).fetchone():
        return
    rows = conn.execute(
        "SELECT id, engine, profile_json FROM trashed_profiles WHERE engine != 'chromium'"
    ).fetchall()
    for row in rows:
        try:
            payload = json.loads(row["profile_json"])
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        payload["engine"] = "chromium"
        payload["os"] = "native"
        payload["fingerprint"] = "{}"
        conn.execute(
            "UPDATE trashed_profiles SET engine='chromium', profile_json=? WHERE id=?",
            (json.dumps(payload, ensure_ascii=False), row["id"]),
        )


def _migrate(conn: sqlite3.Connection) -> None:
    """给旧库补齐后加的列并平滑迁移到纯 Chromium 单内核，保持升级不丢数据。"""
    proxy_columns = {row["name"] for row in conn.execute("PRAGMA table_info(proxies)")}
    for name, ddl in (("latitude", "REAL"), ("longitude", "REAL")):
        if proxy_columns and name not in proxy_columns:
            conn.execute(f"ALTER TABLE proxies ADD COLUMN {name} {ddl}")

    columns = {row["name"] for row in conn.execute("PRAGMA table_info(profiles)")}
    additions = {
        "browser_version": "TEXT",
        "open_count": "INTEGER NOT NULL DEFAULT 0",
        "engine": "TEXT NOT NULL DEFAULT 'chromium' CHECK (engine IN ('chromium'))",
        "chromium_version": "TEXT NOT NULL DEFAULT ''",
        "chromium_user_agent": "TEXT NOT NULL DEFAULT ''",
        "preview_platform": "TEXT NOT NULL DEFAULT ''",
        "preview_platform_version": "TEXT NOT NULL DEFAULT ''",
        "preview_architecture": "TEXT NOT NULL DEFAULT ''",
        "local_fonts": "TEXT NOT NULL DEFAULT 'standard' CHECK (local_fonts IN ('standard','restricted'))",
        "media_capture": "TEXT NOT NULL DEFAULT 'standard' CHECK (media_capture IN ('standard','blocked'))",
        "geolocation": "TEXT NOT NULL DEFAULT 'standard' CHECK (geolocation IN ('standard','blocked','auto','custom'))",
        "geolocation_latitude": "REAL",
        "geolocation_longitude": "REAL",
        "geolocation_accuracy": "REAL NOT NULL DEFAULT 0",
        "webrtc_policy": "TEXT NOT NULL DEFAULT 'standard' CHECK (webrtc_policy IN ('standard','proxy','disabled'))",
        "hardware_reporting": "TEXT NOT NULL DEFAULT 'standard' CHECK (hardware_reporting IN ('standard','limited'))",
        "canvas_readback": "TEXT NOT NULL DEFAULT 'standard' CHECK (canvas_readback IN ('standard','blocked'))",
        "webgl_debug_info": "TEXT NOT NULL DEFAULT 'standard' CHECK (webgl_debug_info IN ('standard','blocked'))",
        "chromium_js_heap_mb": "INTEGER NOT NULL DEFAULT 0",
        "chromium_mute_audio": "INTEGER NOT NULL DEFAULT 0",
        "chromium_renderer_limit": "INTEGER NOT NULL DEFAULT 0",
        "chromium_hardware_concurrency": "INTEGER NOT NULL DEFAULT 0",
        "chromium_device_memory": "INTEGER NOT NULL DEFAULT 0",
        "chromium_screen": "TEXT NOT NULL DEFAULT ''",
        "chromium_platform": "TEXT NOT NULL DEFAULT ''",
        "chromium_webgl": "TEXT NOT NULL DEFAULT ''",
        "chromium_canvas_noise": "INTEGER NOT NULL DEFAULT 0 CHECK (chromium_canvas_noise IN (0,1))",
        "chromium_audio_noise": "INTEGER NOT NULL DEFAULT 0 CHECK (chromium_audio_noise IN (0,1))",
        "browser_language": "TEXT NOT NULL DEFAULT ''",
        "browser_timezone": "TEXT NOT NULL DEFAULT ''",
        "locale_auto": "INTEGER NOT NULL DEFAULT 1 CHECK (locale_auto IN (0,1))",
        "browser_window_size": "TEXT NOT NULL DEFAULT ''",
        "startup_page": "TEXT NOT NULL DEFAULT 'default' CHECK (startup_page IN ('default','dashboard','blank','restore','custom'))",
        "startup_urls": "TEXT NOT NULL DEFAULT '[]'",
        "block_images": "INTEGER NOT NULL DEFAULT 0 CHECK (block_images IN (0,1))",
        "social_platform": "TEXT NOT NULL DEFAULT ''",
        "account_username": "TEXT NOT NULL DEFAULT ''",
        "account_password": "TEXT NOT NULL DEFAULT ''",
        "totp_secret": "TEXT NOT NULL DEFAULT ''",
        "cookie_robot_warmed_at": "TEXT",
    }
    for name, ddl in additions.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE profiles ADD COLUMN {name} {ddl}")

    profile_ddl_row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='profiles'"
    ).fetchone()
    profile_ddl = (profile_ddl_row["sql"] if profile_ddl_row else "") or ""
    has_legacy_rows = bool(
        conn.execute(
            "SELECT 1 FROM profiles WHERE engine != 'chromium' OR os != 'native' LIMIT 1"
        ).fetchone()
    )
    if profile_ddl and (
        "camoufox" in profile_ddl
        or "'auto'" not in profile_ddl
        or "'restore'" not in profile_ddl
        or "DEFAULT 'windows'" in profile_ddl
        or has_legacy_rows
    ):
        conn.commit()
        conn.execute("PRAGMA foreign_keys=OFF")
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                CREATE TABLE profiles__new (
                  id               TEXT PRIMARY KEY,
                  name             TEXT NOT NULL UNIQUE,
                  group_id         TEXT REFERENCES groups(id) ON DELETE SET NULL,
                  proxy_id         TEXT REFERENCES proxies(id) ON DELETE SET NULL,
                  tags             TEXT NOT NULL DEFAULT '[]',
                  remark           TEXT NOT NULL DEFAULT '',
                  os               TEXT NOT NULL DEFAULT 'native',
                  engine           TEXT NOT NULL DEFAULT 'chromium' CHECK (engine IN ('chromium')),
                  chromium_version TEXT NOT NULL DEFAULT '',
                  chromium_user_agent TEXT NOT NULL DEFAULT '',
                  preview_platform TEXT NOT NULL DEFAULT '',
                  preview_platform_version TEXT NOT NULL DEFAULT '',
                  preview_architecture TEXT NOT NULL DEFAULT '',
                  local_fonts      TEXT NOT NULL DEFAULT 'standard' CHECK (local_fonts IN ('standard','restricted')),
                  media_capture    TEXT NOT NULL DEFAULT 'standard' CHECK (media_capture IN ('standard','blocked')),
                  geolocation      TEXT NOT NULL DEFAULT 'standard' CHECK (geolocation IN ('standard','blocked','auto','custom')),
                  geolocation_latitude REAL,
                  geolocation_longitude REAL,
                  geolocation_accuracy REAL NOT NULL DEFAULT 0,
                  webrtc_policy    TEXT NOT NULL DEFAULT 'standard' CHECK (webrtc_policy IN ('standard','proxy','disabled')),
                  hardware_reporting TEXT NOT NULL DEFAULT 'standard' CHECK (hardware_reporting IN ('standard','limited')),
                  canvas_readback  TEXT NOT NULL DEFAULT 'standard' CHECK (canvas_readback IN ('standard','blocked')),
                  webgl_debug_info TEXT NOT NULL DEFAULT 'standard' CHECK (webgl_debug_info IN ('standard','blocked')),
                  chromium_js_heap_mb INTEGER NOT NULL DEFAULT 0,
                  chromium_mute_audio INTEGER NOT NULL DEFAULT 0,
                  chromium_renderer_limit INTEGER NOT NULL DEFAULT 0,
                  chromium_hardware_concurrency INTEGER NOT NULL DEFAULT 0,
                  chromium_device_memory INTEGER NOT NULL DEFAULT 0,
                  browser_language TEXT NOT NULL DEFAULT '',
                  browser_timezone TEXT NOT NULL DEFAULT '',
                  locale_auto      INTEGER NOT NULL DEFAULT 1 CHECK (locale_auto IN (0,1)),
                  browser_window_size TEXT NOT NULL DEFAULT '',
                  chromium_screen TEXT NOT NULL DEFAULT '',
                  chromium_platform TEXT NOT NULL DEFAULT '',
                  chromium_webgl TEXT NOT NULL DEFAULT '',
                  chromium_canvas_noise INTEGER NOT NULL DEFAULT 0 CHECK (chromium_canvas_noise IN (0,1)),
                  chromium_audio_noise INTEGER NOT NULL DEFAULT 0 CHECK (chromium_audio_noise IN (0,1)),
                  startup_page     TEXT NOT NULL DEFAULT 'default' CHECK (startup_page IN ('default','dashboard','blank','restore','custom')),
                  startup_urls     TEXT NOT NULL DEFAULT '[]',
                  block_images     INTEGER NOT NULL DEFAULT 0 CHECK (block_images IN (0,1)),
                  social_platform  TEXT NOT NULL DEFAULT '',
                  account_username TEXT NOT NULL DEFAULT '',
                  account_password TEXT NOT NULL DEFAULT '',
                  totp_secret      TEXT NOT NULL DEFAULT '',
                  cookie_robot_warmed_at TEXT,
                  browser_version  TEXT,
                  fingerprint      TEXT NOT NULL DEFAULT '{}',
                  user_data_dir    TEXT NOT NULL,
                  headless         INTEGER NOT NULL DEFAULT 0,
                  status           TEXT NOT NULL DEFAULT 'draft',
                  last_session_id  TEXT,
                  last_opened_at   TEXT,
                  open_count       INTEGER NOT NULL DEFAULT 0,
                  created_at       TEXT NOT NULL,
                  updated_at       TEXT NOT NULL
                )
                """
            )
            existing_cols = [r["name"] for r in conn.execute("PRAGMA table_info(profiles)")]
            new_cols = {r["name"] for r in conn.execute("PRAGMA table_info(profiles__new)")}
            shared = [c for c in existing_cols if c in new_cols]
            quoted = ", ".join(f'"{c}"' for c in shared)
            select_exprs = []
            for col in shared:
                if col == "engine":
                    select_exprs.append("'chromium' AS \"engine\"")
                elif col == "os":
                    select_exprs.append("'native' AS \"os\"")
                elif col == "fingerprint":
                    select_exprs.append("CASE WHEN engine = 'chromium' THEN \"fingerprint\" ELSE '{}' END AS \"fingerprint\"")
                else:
                    select_exprs.append(f'"{col}"')
            conn.execute(
                f"INSERT INTO profiles__new ({quoted}) SELECT {', '.join(select_exprs)} FROM profiles"
            )
            conn.execute("DROP TABLE profiles")
            conn.execute("ALTER TABLE profiles__new RENAME TO profiles")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_profiles_status ON profiles(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_profiles_group  ON profiles(group_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_profiles_proxy  ON profiles(proxy_id)")
            _migrate_trashed_profiles_to_chromium(conn)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.execute("PRAGMA foreign_keys=ON")
    else:
        _migrate_trashed_profiles_to_chromium(conn)

    session_columns = {row["name"] for row in conn.execute("PRAGMA table_info(sessions)")}
    if "browser_version" not in session_columns:
        conn.execute("ALTER TABLE sessions ADD COLUMN browser_version TEXT")

    schedule_columns = {row["name"] for row in conn.execute("PRAGMA table_info(schedules)")}
    schedule_additions = {
        "mode": "TEXT NOT NULL DEFAULT 'daily'",
        "interval_minutes": "INTEGER NOT NULL DEFAULT 60",
        "warmup_preset": "TEXT NOT NULL DEFAULT 'social_global'",
    }
    for name, ddl in schedule_additions.items():
        if schedule_columns and name not in schedule_columns:
            conn.execute(f"ALTER TABLE schedules ADD COLUMN {name} {ddl}")

    sch_master = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='schedules'"
    ).fetchone()
    if sch_master and sch_master["sql"] and "'warmup'" not in sch_master["sql"]:
        conn.execute("DROP TABLE IF EXISTS schedules__new")
        conn.execute(
            """
            CREATE TABLE schedules__new (
              id               TEXT PRIMARY KEY,
              name             TEXT NOT NULL,
              action           TEXT NOT NULL CHECK (action IN ('launch','stop','warmup')),
              mode             TEXT NOT NULL DEFAULT 'daily',
              interval_minutes INTEGER NOT NULL DEFAULT 60,
              warmup_preset    TEXT NOT NULL DEFAULT 'social_global',
              time_of_day      TEXT NOT NULL,
              weekdays         TEXT NOT NULL DEFAULT '[1,2,3,4,5,6,7]',
              target_type      TEXT NOT NULL DEFAULT 'all',
              target_ids       TEXT NOT NULL DEFAULT '[]',
              enabled          INTEGER NOT NULL DEFAULT 1,
              last_run_at      TEXT,
              last_result      TEXT,
              created_at       TEXT NOT NULL,
              updated_at       TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO schedules__new (
              id, name, action, mode, interval_minutes, warmup_preset, time_of_day, weekdays,
              target_type, target_ids, enabled, last_run_at, last_result, created_at, updated_at
            )
            SELECT id, name, action, mode, interval_minutes, warmup_preset, time_of_day, weekdays,
                   target_type, target_ids, enabled, last_run_at, last_result, created_at, updated_at
            FROM schedules
            """
        )
        conn.execute("DROP TABLE schedules")
        conn.execute("ALTER TABLE schedules__new RENAME TO schedules")

    mem_columns = {row["name"] for row in conn.execute("PRAGMA table_info(agent_window_memories)")}
    mem_additions = {
        "sop_playbook": "TEXT NOT NULL DEFAULT ''",
        "sop_updated_at": "TEXT NOT NULL DEFAULT ''",
        "sop_runs_since": "INTEGER NOT NULL DEFAULT 0",
    }
    for name, ddl in mem_additions.items():
        if mem_columns and name not in mem_columns:
            conn.execute(f"ALTER TABLE agent_window_memories ADD COLUMN {name} {ddl}")

    if "locale_auto" not in columns:
        # Preserve manual overrides on pre-existing profiles whose timezone was set without matching their proxy.
        conn.execute(
            """
            UPDATE profiles
               SET locale_auto = 0
             WHERE COALESCE(browser_timezone, '') != ''
               AND (
                     proxy_id IS NULL
                     OR browser_timezone != COALESCE((SELECT timezone FROM proxies WHERE proxies.id = profiles.proxy_id), '')
                   )
            """
        )

    # Normalize any legacy impossible Apple Silicon core counts or Windows-only @1.25 scales on macOS profiles.
    conn.execute(
        "UPDATE profiles SET chromium_hardware_concurrency = 10 "
        "WHERE chromium_webgl LIKE 'Apple M1 Pro|%' AND chromium_hardware_concurrency = 12"
    )
    conn.execute(
        "UPDATE profiles SET chromium_hardware_concurrency = 8 "
        "WHERE chromium_webgl LIKE 'Apple M3|%' AND chromium_hardware_concurrency = 12"
    )
    conn.execute(
        "UPDATE profiles SET chromium_screen = '2560x1440x24@2' "
        "WHERE chromium_platform LIKE 'macos:%' AND chromium_screen = '2560x1440x24@1.25'"
    )


def get_setting(key: str, default: Any = None) -> Any:
    with session() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    if row is None:
        return config.DEFAULTS.get(key, default)
    try:
        return json.loads(row["value"])
    except json.JSONDecodeError:
        return default


def set_setting(key: str, value: Any) -> None:
    with session() as conn:
        conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )


def log(action: str, target_id: str | None = None, detail: Any = None, actor: str = "local") -> None:
    with session() as conn:
        conn.execute(
            "INSERT INTO logs(actor, action, target_id, detail, created_at) VALUES (?, ?, ?, ?, ?)",
            (actor, action, target_id, json.dumps(detail or {}, ensure_ascii=False), now()),
        )


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def available_profile_name(conn: sqlite3.Connection, base: str, suffix: str = "") -> str:
    """Allocate a display name while the caller holds the database write lock."""
    index = 1
    while True:
        ending = suffix if index == 1 else f"{suffix} ({index})"
        name = base[:120 - len(ending)] + ending
        if not conn.execute("SELECT 1 FROM profiles WHERE name=?", (name,)).fetchone():
            return name
        index += 1
