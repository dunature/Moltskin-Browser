"""浏览器会话历史与操作日志 API 路由。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ..core import db, launcher

router = APIRouter(tags=["sessions-logs"])


@router.get("/api/v1/sessions")
def list_sessions(profile_id: str = "", page: int = 1, page_size: int = 50):
    where, params = "", []
    if profile_id:
        where = " WHERE profile_id=?"
        params.append(profile_id)
    offset = max(page - 1, 0) * page_size
    with db.session() as conn:
        rows = conn.execute(
            f"SELECT * FROM sessions{where} ORDER BY started_at DESC LIMIT ? OFFSET ?",
            (*params, page_size, offset),
        ).fetchall()
    return {"data": [dict(row) for row in rows]}


@router.get("/api/v1/sessions/{session_id}")
def get_session(session_id: str):
    with db.session() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    if row is None:
        raise HTTPException(404, detail={"code": "SESSION_NOT_FOUND", "message": "会话不存在"})
    return {"data": dict(row)}


@router.post("/api/v1/sessions/{session_id}/stop")
def stop_session(session_id: str):
    from ..core import main as _main

    try:
        return {"data": launcher.stop(session_id)}
    except launcher.LaunchError as exc:
        _main.raise_launch_error(exc)


@router.get("/api/v1/logs")
def list_logs(response: Response, page: int = 1, page_size: int = 50, action: str = ""):
    where, params = "", []
    if action:
        where = " WHERE action LIKE ?"
        params.append(f"%{action}%")
    offset = max(page - 1, 0) * page_size
    with db.session() as conn:
        total = conn.execute(f"SELECT COUNT(*) AS n FROM logs{where}", params).fetchone()["n"]
        rows = conn.execute(
            f"SELECT * FROM logs{where} ORDER BY id DESC LIMIT ? OFFSET ?",
            (*params, page_size, offset),
        ).fetchall()
    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Page"] = str(page)
    response.headers["X-Page-Size"] = str(page_size)
    return {"data": [dict(row) for row in rows]}
