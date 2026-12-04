"""本地 API token 与回环安全边界校验（防 DNS Rebinding / 跨站 Origin / 时序攻击）。"""

from __future__ import annotations

import hmac
import ipaddress
import os
import secrets
from urllib.parse import urlparse

from . import config

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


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
