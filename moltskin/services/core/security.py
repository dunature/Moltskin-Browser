"""本地 API token、细粒度 Scope 授权与每环境 ACL 及回环安全边界校验。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
from typing import Any
from urllib.parse import urlparse

from . import config, db

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

VALID_SCOPES: frozenset[str] = frozenset({
    "read-only",
    "browser-control",
    "cookies",
    "evaluate",
    "vault",
    "update",
    "admin",
})

_PROFILE_ID_RE = re.compile(r"^/api/v1/profiles/(pf_[A-Za-z0-9_-]+)(?:/|$)")


@dataclass(frozen=True)
class AuthContext:
    """Resolved authentication & authorization context for an API request."""

    is_master: bool
    token_id: str
    name: str
    scopes: frozenset[str]
    profile_ids: frozenset[str] = frozenset()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_iso(dt: datetime | None = None) -> str:
    return (dt or _utc_now()).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_iso(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def ensure_api_tokens_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS api_tokens (
            id            TEXT PRIMARY KEY,
            name          TEXT NOT NULL,
            token_prefix  TEXT NOT NULL,
            token_hash    TEXT NOT NULL UNIQUE,
            scopes        TEXT NOT NULL DEFAULT '["read-only"]',
            profile_ids   TEXT NOT NULL DEFAULT '[]',
            expires_at    TEXT,
            revoked_at    TEXT,
            last_used_at  TEXT,
            created_at    TEXT NOT NULL
        )
        """
    )


def create_scoped_token(
    name: str,
    scopes: list[str],
    *,
    profile_ids: list[str] | None = None,
    expires_in_seconds: int | None = None,
) -> dict[str, Any]:
    """Mint a new short-lived / revocable scoped API token (plaintext returned once)."""
    clean_name = (name or "").strip()[:80]
    if not clean_name:
        raise ValueError("token 名称不能为空")
    norm_scopes = sorted({str(s).strip() for s in scopes if str(s).strip()})
    if not norm_scopes:
        raise ValueError("至少需要指定一个权限 scope")
    invalid = [s for s in norm_scopes if s not in VALID_SCOPES]
    if invalid:
        raise ValueError(f"不支持的权限 scope: {', '.join(invalid)}")
    norm_profiles = sorted({str(p).strip() for p in (profile_ids or []) if str(p).strip()})
    if expires_in_seconds is not None and expires_in_seconds <= 0:
        raise ValueError("expires_in_seconds 必须大于 0")

    now = _utc_now()
    expires_at = _utc_iso(now + timedelta(seconds=expires_in_seconds)) if expires_in_seconds else None
    created_at = _utc_iso(now)
    token_id = f"tok_{secrets.token_hex(6)}"
    raw_token = f"msk_{secrets.token_urlsafe(32)}"
    token_prefix = raw_token[:12]
    token_hash = _hash_token(raw_token)

    with db.session() as conn:
        ensure_api_tokens_table(conn)
        conn.execute(
            """
            INSERT INTO api_tokens(
                id, name, token_prefix, token_hash, scopes, profile_ids, expires_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                token_id,
                clean_name,
                token_prefix,
                token_hash,
                json.dumps(norm_scopes),
                json.dumps(norm_profiles),
                expires_at,
                created_at,
            ),
        )
    return {
        "id": token_id,
        "name": clean_name,
        "token": raw_token,
        "token_prefix": token_prefix,
        "scopes": norm_scopes,
        "profile_ids": norm_profiles,
        "expires_at": expires_at,
        "created_at": created_at,
    }


def list_scoped_tokens() -> list[dict[str, Any]]:
    """List issued scoped tokens without exposing plaintext or hashes."""
    with db.session() as conn:
        ensure_api_tokens_table(conn)
        rows = conn.execute(
            """
            SELECT id, name, token_prefix, scopes, profile_ids, expires_at, revoked_at, last_used_at, created_at
            FROM api_tokens
            ORDER BY created_at DESC
            """
        ).fetchall()
    now = _utc_now()
    out: list[dict[str, Any]] = []
    for row in rows:
        exp = _parse_iso(row["expires_at"])
        expired = bool(exp and exp <= now)
        revoked = bool(row["revoked_at"])
        out.append({
            "id": row["id"],
            "name": row["name"],
            "token_prefix": row["token_prefix"],
            "scopes": json.loads(row["scopes"] or "[]"),
            "profile_ids": json.loads(row["profile_ids"] or "[]"),
            "expires_at": row["expires_at"],
            "revoked_at": row["revoked_at"],
            "last_used_at": row["last_used_at"],
            "created_at": row["created_at"],
            "active": not revoked and not expired,
            "expired": expired,
        })
    return out


def revoke_scoped_token(token_id: str) -> bool:
    """Revoke a scoped token by id. Returns True if a token row was updated."""
    now_iso = _utc_iso()
    with db.session() as conn:
        ensure_api_tokens_table(conn)
        cur = conn.execute(
            "UPDATE api_tokens SET revoked_at = COALESCE(revoked_at, ?) WHERE id = ?",
            (now_iso, token_id),
        )
        return cur.rowcount > 0


def resolve_bearer_token(auth_header: str) -> tuple[AuthContext | None, str | None]:
    """Validate Authorization: Bearer <token> against master token or scoped DB tokens."""
    raw_hdr = (auth_header or "").strip()
    if not raw_hdr.startswith("Bearer "):
        return None, "UNAUTHORIZED"
    provided = raw_hdr[7:].strip()
    if not provided:
        return None, "UNAUTHORIZED"

    expected_master = get_token()
    if verify_token_constant_time(provided, expected_master):
        return AuthContext(
            is_master=True,
            token_id="master",
            name="master",
            scopes=frozenset({"admin"}),
            profile_ids=frozenset(),
        ), None

    if not provided.startswith("msk_"):
        return None, "UNAUTHORIZED"

    token_hash = _hash_token(provided)
    try:
        with db.session() as conn:
            ensure_api_tokens_table(conn)
            row = conn.execute(
                """
                SELECT id, name, token_hash, scopes, profile_ids, expires_at, revoked_at
                FROM api_tokens
                WHERE token_hash = ?
                """,
                (token_hash,),
            ).fetchone()
            if row is None or not hmac.compare_digest(str(row["token_hash"]), token_hash):
                return None, "UNAUTHORIZED"
            if row["revoked_at"]:
                return None, "TOKEN_REVOKED"
            exp = _parse_iso(row["expires_at"])
            if exp and exp <= _utc_now():
                return None, "TOKEN_EXPIRED"
            conn.execute(
                "UPDATE api_tokens SET last_used_at = ? WHERE id = ?",
                (_utc_iso(), row["id"]),
            )
    except Exception:  # noqa: BLE001
        return None, "UNAUTHORIZED"

    return AuthContext(
        is_master=False,
        token_id=str(row["id"]),
        name=str(row["name"]),
        scopes=frozenset(json.loads(row["scopes"] or "[]")),
        profile_ids=frozenset(json.loads(row["profile_ids"] or "[]")),
    ), None


def required_scope_for_request(method: str, path: str) -> str:
    """Map an API (method, path) to the minimum required scope (fail-closed -> 'admin')."""
    m = (method or "GET").upper()
    is_read = m in ("GET", "HEAD")

    # 1. Token management & critical system lifecycle -> admin only
    if path.startswith("/api/v1/auth/tokens") or path == "/api/v1/system/prepare-quit":
        return "admin"

    # 2. Updater & backup/restore/team-sync -> update
    if (
        path.startswith("/api/v1/system/update")
        or path.startswith("/api/v1/backup")
        or path.startswith("/api/v1/sync")
    ):
        return "update"

    # 3. Vault, credentials, TOTP, email/SMS OTP -> vault
    if (
        path.startswith("/api/v1/vault")
        or path.startswith("/api/v1/email-otp")
        or path.startswith("/api/v1/sms-inbox")
        or "/credentials" in path
        or "/totp" in path
    ):
        return "vault"

    # 4. Cookies & session state sync -> cookies
    if "/cookies" in path or path.endswith("/state") or "/state/" in path:
        return "cookies"

    # 5. Arbitrary JS evaluation & raw CDP commands -> evaluate
    if path.endswith("/page/evaluate") or "/page/evaluate/" in path or path.endswith("/pages/cdp"):
        return "evaluate"

    # 6. Read-only access to non-secret endpoints
    if is_read:
        if path.startswith("/api/v1/export/"):
            return "admin"
        return "read-only"

    # 7. Kernel mutations -> update
    if path.startswith("/api/v1/kernels"):
        return "update"

    # 8. Browser control, BitBrowser compat ops, social-ops, schedules, scraper, ai-web, ecommerce, proxies, groups
    if path.startswith("/api/v1/compat/bitbrowser/"):
        if path == "/api/v1/compat/bitbrowser/config":
            return "admin"
        return "browser-control"

    if path.startswith((
        "/api/v1/profiles",
        "/api/v1/social-ops",
        "/api/v1/schedules",
        "/api/v1/scraper",
        "/api/v1/ai-web",
        "/api/v1/ecommerce",
        "/api/v1/proxies",
        "/api/v1/groups",
        "/api/v1/memory-pool",
        "/api/v1/agent",
    )):
        return "browser-control"

    # Default fail-closed for any other mutating route (settings, imports, etc.)
    return "admin"


def extract_profile_id_from_path(path: str) -> str | None:
    match = _PROFILE_ID_RE.match(path or "")
    return match.group(1) if match else None


def authorize_api_request(
    auth_ctx: AuthContext,
    method: str,
    path: str,
) -> tuple[bool, str, str, str]:
    """Enforce scope & per-profile ACL. Returns (allowed, code, message, required_scope)."""
    if auth_ctx.is_master or "admin" in auth_ctx.scopes:
        return True, "", "", ""

    # Per-profile ACL check
    if auth_ctx.profile_ids:
        target_pid = extract_profile_id_from_path(path)
        if target_pid and target_pid not in auth_ctx.profile_ids:
            return (
                False,
                "PROFILE_ACL_DENIED",
                f"当前 token 无权访问环境 {target_pid}（受限范围：{len(auth_ctx.profile_ids)} 个指定环境）",
                "profile-acl",
            )

    req_scope = required_scope_for_request(method, path)
    if req_scope in auth_ctx.scopes:
        return True, "", "", req_scope

    # Convenience: browser-control implies read-only on non-secret GET/HEAD endpoints
    if req_scope == "read-only" and "browser-control" in auth_ctx.scopes:
        return True, "", "", req_scope

    return (
        False,
        "SCOPE_DENIED",
        f"当前 token 缺少所需权限 scope: {req_scope}",
        req_scope,
    )


def get_token() -> str:
    config.ensure_dirs()
    if config.TOKEN_PATH.exists():
        token = config.TOKEN_PATH.read_text(encoding="utf-8").strip()
        if token:
            return token
    token = secrets.token_urlsafe(32)
    config.TOKEN_PATH.write_text(token, encoding="utf-8")
    config.TOKEN_PATH.chmod(0o600)
    return token


def workbench_signature(session_id: str) -> str:
    message = ("moltskin:session-workbench:" + session_id).encode("utf-8")
    return hmac.digest(get_token().encode("utf-8"), message, "sha256").hex()


def extract_hostname(host_header: str) -> str:
    """Extract normalized lowercase hostname (without port or IPv6 brackets) from a Host header."""
    raw = (host_header or "").strip().lower()
    if not raw:
        return ""
    if raw.startswith("["):
        end = raw.find("]")
        return raw[1:end] if end > 1 else ""
    return raw.split(":", 1)[0]


def _extra_allowed_hosts() -> set[str]:
    raw = os.environ.get("MOLTSKIN_ALLOWED_HOSTS", "")
    return {
        extract_hostname(item)
        for item in raw.split(",")
        if item.strip()
    }


def _is_private_ip(hostname: str) -> bool:
    try:
        ip = ipaddress.ip_address(hostname)
        return ip.is_loopback or ip.is_private
    except ValueError:
        return False


def is_allowed_host(host_header: str, *, authenticated_api: bool = False) -> bool:
    """Reject DNS Rebinding hostnames (e.g. ``evil.com:8765``).

    - Always allows loopback hosts (``127.0.0.1``, ``localhost``, ``::1``) and
      explicit ``MOLTSKIN_ALLOWED_HOSTS`` entries.
    - Allows Starlette ``testserver`` only under ``PYTEST_CURRENT_TEST``.
    - Allows private LAN IP literals on authenticated ``/api/v1/*`` calls so
      paired iOS/Android companions can connect over LAN without exposing
      unauthenticated ``GET /`` to arbitrary hostnames.
    """
    hostname = extract_hostname(host_header)
    if not hostname:
        return False
    if hostname in LOOPBACK_HOSTS:
        return True
    if os.environ.get("PYTEST_CURRENT_TEST") and hostname == "testserver":
        return True
    if hostname in _extra_allowed_hosts():
        return True
    if authenticated_api and _is_private_ip(hostname):
        return True
    return False


def is_allowed_origin(origin_header: str) -> bool:
    """Allow requests without Origin, or with loopback / explicitly allowed Origin."""
    raw = (origin_header or "").strip()
    if not raw:
        return True
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"}:
        return False
    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        return False
    if hostname in LOOPBACK_HOSTS:
        return True
    if os.environ.get("PYTEST_CURRENT_TEST") and hostname == "testserver":
        return True
    return hostname in _extra_allowed_hosts()


def verify_token_constant_time(provided: str, expected: str) -> bool:
    if not provided or not expected:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))
