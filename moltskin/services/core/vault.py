"""Encrypted multi-account credential vault (Fernet at rest + RFC 6238 TOTP + biometric autofill)."""

from __future__ import annotations

import secrets
import string
import uuid
from typing import Any

from . import db, secret_store, social_accounts


def _ensure_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS vault_items (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            platform TEXT NOT NULL DEFAULT '',
            site_url TEXT NOT NULL DEFAULT '',
            username TEXT NOT NULL DEFAULT '',
            password_enc TEXT NOT NULL DEFAULT '',
            totp_secret_enc TEXT NOT NULL DEFAULT '',
            profile_id TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )


def _serialize_row(row, profile_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    has_pw = bool(row["password_enc"])
    has_totp = bool(row["totp_secret_enc"])
    totp_code = ""
    totp_remaining = 0
    if has_totp:
        try:
            raw_totp = secret_store.decrypt(row["totp_secret_enc"]) or ""
            if raw_totp:
                t = social_accounts.generate_totp(raw_totp)
                totp_code = str(t.get("code") or "")
                totp_remaining = int(t.get("remaining_seconds") or 0)
        except Exception:  # noqa: BLE001
            totp_code = ""
            totp_remaining = 0
    pid = row["profile_id"] or ""
    pinfo = profile_map.get(pid) or {}
    return {
        "id": row["id"],
        "title": row["title"],
        "platform": row["platform"] or "",
        "site_url": row["site_url"] or "",
        "username": row["username"] or "",
        "has_password": has_pw,
        "has_totp": has_totp,
        "totp_code": totp_code,
        "totp_remaining": totp_remaining,
        "profile_id": pid,
        "profile_name": pinfo.get("name") or "",
        "profile_status": pinfo.get("status") or "",
        "notes": row["notes"] or "",
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _load_profile_map(conn) -> dict[str, dict[str, Any]]:
    rows = conn.execute("SELECT id, name, status FROM profiles").fetchall()
    return {r["id"]: {"name": r["name"], "status": r["status"]} for r in rows}


def list_items(
    *,
    q: str = "",
    profile_id: str = "",
    platform: str = "",
) -> list[dict[str, Any]]:
    query = (q or "").strip().lower()
    pid_filter = (profile_id or "").strip()
    plat_filter = (platform or "").strip().lower()
    with db.session() as conn:
        _ensure_table(conn)
        pmap = _load_profile_map(conn)
        rows = conn.execute("SELECT * FROM vault_items ORDER BY updated_at DESC, created_at DESC").fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        item = _serialize_row(r, pmap)
        if pid_filter and item["profile_id"] != pid_filter:
            continue
        if plat_filter and item["platform"].lower() != plat_filter:
            continue
        if query:
            hay = " ".join(
                [item["title"], item["platform"], item["site_url"], item["username"], item["profile_name"], item["notes"]]
            ).lower()
            if query not in hay:
                continue
        out.append(item)
    return out


def create_item(
    *,
    title: str,
    platform: str = "",
    site_url: str = "",
    username: str = "",
    password: str = "",
    totp_secret: str = "",
    profile_id: str = "",
    notes: str = "",
) -> dict[str, Any]:
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("凭证名称不能为空")
    item_id = f"vt_{uuid.uuid4().hex[:12]}"
    now = db.now()
    pw_enc = secret_store.encrypt(password) if password else ""
    totp_clean = (totp_secret or "").strip()
    if totp_clean:
        social_accounts.generate_totp(totp_clean)
    totp_enc = secret_store.encrypt(totp_clean) if totp_clean else ""
    with db.session() as conn:
        _ensure_table(conn)
        conn.execute(
            """
            INSERT INTO vault_items
                (id, title, platform, site_url, username, password_enc, totp_secret_enc, profile_id, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                clean_title[:120],
                (platform or "").strip()[:48],
                (site_url or "").strip()[:300],
                (username or "").strip()[:200],
                pw_enc or "",
                totp_enc or "",
                (profile_id or "").strip()[:64],
                (notes or "").strip()[:500],
                now,
                now,
            ),
        )
        pmap = _load_profile_map(conn)
        row = conn.execute("SELECT * FROM vault_items WHERE id = ?", (item_id,)).fetchone()
    db.log("vault.create", item_id, {"title": clean_title})
    return _serialize_row(row, pmap)


def update_item(item_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    with db.session() as conn:
        _ensure_table(conn)
        row = conn.execute("SELECT * FROM vault_items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise KeyError("凭证不存在")
        title = str(patch.get("title", row["title"])).strip()
        if not title:
            raise ValueError("凭证名称不能为空")
        platform = str(patch.get("platform", row["platform"])).strip()[:48]
        site_url = str(patch.get("site_url", row["site_url"])).strip()[:300]
        username = str(patch.get("username", row["username"])).strip()[:200]
        profile_id = str(patch.get("profile_id", row["profile_id"])).strip()[:64]
        notes = str(patch.get("notes", row["notes"])).strip()[:500]

        pw_enc = row["password_enc"]
        if "password" in patch and patch["password"] is not None:
            raw_pw = str(patch["password"])
            if raw_pw != "":
                pw_enc = secret_store.encrypt(raw_pw) or ""
        if patch.get("clear_password"):
            pw_enc = ""

        totp_enc = row["totp_secret_enc"]
        if "totp_secret" in patch and patch["totp_secret"] is not None:
            raw_totp = str(patch["totp_secret"]).strip()
            if raw_totp != "":
                social_accounts.generate_totp(raw_totp)
                totp_enc = secret_store.encrypt(raw_totp) or ""
        if patch.get("clear_totp"):
            totp_enc = ""

        now = db.now()
        conn.execute(
            """
            UPDATE vault_items
            SET title=?, platform=?, site_url=?, username=?, password_enc=?, totp_secret_enc=?,
                profile_id=?, notes=?, updated_at=?
            WHERE id=?
            """,
            (title[:120], platform, site_url, username, pw_enc, totp_enc, profile_id, notes, now, item_id),
        )
        pmap = _load_profile_map(conn)
        updated = conn.execute("SELECT * FROM vault_items WHERE id = ?", (item_id,)).fetchone()
    db.log("vault.update", item_id, {"title": title})
    return _serialize_row(updated, pmap)


def delete_item(item_id: str) -> None:
    with db.session() as conn:
        _ensure_table(conn)
        cur = conn.execute("DELETE FROM vault_items WHERE id = ?", (item_id,))
        if cur.rowcount == 0:
            raise KeyError("凭证不存在")
    db.log("vault.delete", item_id)


def reveal_secret(item_id: str) -> dict[str, Any]:
    with db.session() as conn:
        _ensure_table(conn)
        row = conn.execute("SELECT * FROM vault_items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise KeyError("凭证不存在")
    pw = secret_store.decrypt(row["password_enc"]) if row["password_enc"] else ""
    totp_code = ""
    totp_remaining = 0
    if row["totp_secret_enc"]:
        raw_totp = secret_store.decrypt(row["totp_secret_enc"]) or ""
        if raw_totp:
            t = social_accounts.generate_totp(raw_totp)
            totp_code = str(t.get("code") or "")
            totp_remaining = int(t.get("remaining_seconds") or 0)
    db.log("vault.reveal", item_id, {"title": row["title"]})
    return {
        "id": item_id,
        "username": row["username"] or "",
        "password": pw or "",
        "totp_code": totp_code,
        "totp_remaining": totp_remaining,
    }


def autofill_item(item_id: str, profile_id: str = "", *, submit: bool = False) -> dict[str, Any]:
    with db.session() as conn:
        _ensure_table(conn)
        row = conn.execute("SELECT * FROM vault_items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise KeyError("凭证不存在")
        target_pid = (profile_id or row["profile_id"] or "").strip()
        if not target_pid:
            raise ValueError("请先为该凭证绑定浏览器窗口，或选择目标运行中窗口")
        prof = conn.execute("SELECT id, name, status, user_data_dir FROM profiles WHERE id = ?", (target_pid,)).fetchone()
        if prof is None:
            raise KeyError("目标浏览器窗口不存在")
        if prof["status"] != "running":
            raise ValueError(f"窗口「{prof['name']}」尚未启动，请先打开窗口后再填入")
    pw = secret_store.decrypt(row["password_enc"]) if row["password_enc"] else ""
    totp = secret_store.decrypt(row["totp_secret_enc"]) if row["totp_secret_enc"] else ""
    result = social_accounts.autofill_credentials(
        str(prof["user_data_dir"]),
        username=row["username"] or "",
        password=pw or "",
        totp_secret=totp or "",
        submit=submit,
    )
    db.log("vault.autofill", item_id, {"profile_id": target_pid, "filled": result.get("filled_fields", [])})
    return result


def import_from_profiles() -> dict[str, int]:
    imported = 0
    skipped = 0
    now = db.now()
    with db.session() as conn:
        _ensure_table(conn)
        existing = {
            (r["profile_id"], r["platform"].lower(), r["username"].lower())
            for r in conn.execute("SELECT profile_id, platform, username FROM vault_items").fetchall()
        }
        profiles = conn.execute(
            "SELECT id, name, social_platform, account_username, account_password, totp_secret FROM profiles"
        ).fetchall()
        for p in profiles:
            uname = (p["account_username"] or "").strip()
            has_sec = bool(p["account_password"] or p["totp_secret"])
            if not uname and not has_sec:
                continue
            plat = (p["social_platform"] or "").strip()
            key = (p["id"], plat.lower(), uname.lower())
            if key in existing:
                skipped += 1
                continue
            item_id = f"vt_{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO vault_items
                    (id, title, platform, site_url, username, password_enc, totp_secret_enc, profile_id, notes, created_at, updated_at)
                VALUES (?, ?, ?, '', ?, ?, ?, ?, '', ?, ?)
                """,
                (
                    item_id,
                    p["name"],
                    plat,
                    uname,
                    p["account_password"] or "",
                    p["totp_secret"] or "",
                    p["id"],
                    now,
                    now,
                ),
            )
            existing.add(key)
            imported += 1
    if imported:
        db.log("vault.import", None, {"imported": imported, "skipped": skipped})
    return {"imported": imported, "skipped": skipped}


def generate_password(length: int = 18) -> str:
    n = max(12, min(48, int(length or 18)))
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*-_=+"
    while True:
        pw = "".join(secrets.choice(alphabet) for _ in range(n))
        if (
            any(c.islower() for c in pw)
            and any(c.isupper() for c in pw)
            and any(c.isdigit() for c in pw)
            and any(c in "!@#$%^&*-_=+" for c in pw)
        ):
            return pw
