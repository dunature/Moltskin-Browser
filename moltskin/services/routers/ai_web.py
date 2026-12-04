"""AI 网页环境一致性工作台与五项体检 API 路由。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..core import ai_web_ops

router = APIRouter(tags=["ai-web"])


@router.get("/api/v1/ai-web")
def api_list_ai_web(platform: str = "all", grade: str = "all"):
    return {"data": ai_web_ops.list_dashboard(platform=platform, grade_filter=grade)}


@router.post("/api/v1/ai-web", status_code=201)
def api_create_ai_web(payload: dict[str, Any]):
    try:
        return {"data": ai_web_ops.create_stable_window(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@router.patch("/api/v1/ai-web/{profile_id}")
def api_update_ai_web(profile_id: str, payload: dict[str, Any]):
    try:
        return {"data": ai_web_ops.update_guard_settings(profile_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@router.post("/api/v1/ai-web/check-all")
def api_check_all_ai_web(payload: dict[str, Any] | None = None):
    body = payload or {}
    return {"data": ai_web_ops.check_all_ai_windows(platform=str(body.get("platform") or "all"))}


@router.post("/api/v1/ai-web/{profile_id}/check")
def api_check_ai_web(profile_id: str):
    try:
        return {"data": ai_web_ops.check_ai_window(profile_id)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@router.post("/api/v1/ai-web/{profile_id}/harden")
def api_harden_ai_web(profile_id: str, payload: dict[str, Any] | None = None):
    try:
        return {"data": ai_web_ops.harden_window(profile_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@router.delete("/api/v1/ai-web/{profile_id}")
def api_delete_ai_web(profile_id: str):
    ok = ai_web_ops.remove_from_ai_guard(profile_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "窗口不存在"}})
    return {"data": {"deleted": True, "profile_id": profile_id}}
