"""BitBrowser Local API compatibility routes & opt-in 127.0.0.1:54345 bridge config."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, HTTPException, Request

from ..core import bitbrowser_compat, db, security

router = APIRouter(tags=["compat-bitbrowser"])


def _allowed_profiles(request: Request) -> frozenset[str] | None:
    return security.allowed_profile_ids_for_auth(getattr(request.state, "auth", None))


def _check_update_payload_scopes(request: Request, payload: dict[str, Any] | None) -> None:
    auth_ctx = getattr(request.state, "auth", None)
    if auth_ctx is None or auth_ctx.is_master or "admin" in auth_ctx.scopes:
        return
    body = payload if isinstance(payload, dict) else {}
    if body.get("cookie") not in (None, "", []) and "cookies" not in auth_ctx.scopes:
        raise HTTPException(
            403,
            detail={
                "code": "SCOPE_DENIED",
                "message": "当前 token 缺少所需权限 scope: cookies",
                "required_scope": "cookies",
            },
        )
    if (body.get("password") or body.get("faSecretKey")) and "vault" not in auth_ctx.scopes:
        raise HTTPException(
            403,
            detail={
                "code": "SCOPE_DENIED",
                "message": "当前 token 缺少所需权限 scope: vault",
                "required_scope": "vault",
            },
        )


def _run_compat(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except bitbrowser_compat.ProfileACLDeniedError as exc:
        raise HTTPException(
            403,
            detail={
                "code": "PROFILE_ACL_DENIED",
                "message": str(exc),
                "required_scope": "profile-acl",
            },
        ) from exc


@router.get("/api/v1/compat/bitbrowser/status")
def bitbrowser_compat_status():
    """查看 BitBrowser 兼容模式配置与本地兼容端口（127.0.0.1:54345）运行状态。"""
    return {"data": bitbrowser_compat.bridge.status()}


@router.put("/api/v1/compat/bitbrowser/config")
def update_bitbrowser_compat_config(payload: dict[str, Any] = Body(default_factory=dict)):
    """开启或关闭本地回环 BitBrowser 兼容端口（严格绑定 127.0.0.1，默认关闭）。"""
    current = bitbrowser_compat.load_bridge_config()
    enabled = bool(payload.get("enabled", current["enabled"]))
    try:
        port = int(payload.get("port", current["port"]))
    except (TypeError, ValueError) as exc:
        raise HTTPException(422, detail={"code": "INVALID_PORT", "message": "端口必须是有效整数"}) from exc

    if not (1024 <= port <= 65535):
        raise HTTPException(422, detail={"code": "INVALID_PORT", "message": "兼容端口必须在 1024-65535 之间"})

    if enabled:
        try:
            bitbrowser_compat.bridge.start(port)
        except ValueError as exc:
            raise HTTPException(409, detail={"code": "BRIDGE_BIND_FAILED", "message": str(exc)}) from exc
    else:
        bitbrowser_compat.bridge.stop()

    bitbrowser_compat.save_bridge_config(enabled, port)
    db.log("compat.bitbrowser.config", None, {"enabled": enabled, "port": port})
    return {"data": bitbrowser_compat.bridge.status()}


@router.post("/api/v1/compat/bitbrowser/health")
def compat_bb_health(payload: dict[str, Any] | None = Body(default=None)):
    return bitbrowser_compat.op_health(payload)


@router.post("/api/v1/compat/bitbrowser/browser/list")
def compat_bb_browser_list(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(bitbrowser_compat.op_browser_list, payload, allowed_profile_ids=_allowed_profiles(request))


@router.post("/api/v1/compat/bitbrowser/browser/detail")
def compat_bb_browser_detail(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(bitbrowser_compat.op_browser_detail, payload, allowed_profile_ids=_allowed_profiles(request))


@router.post("/api/v1/compat/bitbrowser/browser/open")
def compat_bb_browser_open(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(bitbrowser_compat.op_browser_open, payload, allowed_profile_ids=_allowed_profiles(request))


@router.post("/api/v1/compat/bitbrowser/browser/close")
def compat_bb_browser_close(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(bitbrowser_compat.op_browser_close, payload, allowed_profile_ids=_allowed_profiles(request))


@router.post("/api/v1/compat/bitbrowser/browser/update")
def compat_bb_browser_update(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    _check_update_payload_scopes(request, payload)
    return _run_compat(
        bitbrowser_compat.op_browser_update,
        payload,
        partial=False,
        allowed_profile_ids=_allowed_profiles(request),
    )


@router.post("/api/v1/compat/bitbrowser/browser/update/partial")
def compat_bb_browser_update_partial(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    _check_update_payload_scopes(request, payload)
    return _run_compat(
        bitbrowser_compat.op_browser_update,
        payload,
        partial=True,
        allowed_profile_ids=_allowed_profiles(request),
    )


@router.post("/api/v1/compat/bitbrowser/browser/delete")
def compat_bb_browser_delete(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(bitbrowser_compat.op_browser_delete, payload, allowed_profile_ids=_allowed_profiles(request))


@router.post("/api/v1/compat/bitbrowser/browser/pids")
def compat_bb_browser_pids(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(
        bitbrowser_compat.op_browser_pids,
        payload,
        alive_only=False,
        allowed_profile_ids=_allowed_profiles(request),
    )


@router.post("/api/v1/compat/bitbrowser/browser/pids/alive")
def compat_bb_browser_pids_alive(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(
        bitbrowser_compat.op_browser_pids,
        payload,
        alive_only=True,
        allowed_profile_ids=_allowed_profiles(request),
    )


@router.post("/api/v1/compat/bitbrowser/windowbounds")
def compat_bb_windowbounds(request: Request, payload: dict[str, Any] | None = Body(default=None)):
    return _run_compat(bitbrowser_compat.op_windowbounds, payload, allowed_profile_ids=_allowed_profiles(request))
