"""环境登录态同步与全量备份/恢复 API 路由。"""

from __future__ import annotations

from datetime import datetime
import shutil

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from ..core import backup as backup_store, config, db, state_sync
from .common import get_profile_basic

router = APIRouter(tags=["backup-sync"])


@router.get("/api/v1/profiles/{profile_id}/state-size")
def profile_state_size(profile_id: str):
    row = get_profile_basic(profile_id)
    return {"data": state_sync.size_of(row["user_data_dir"], engine="chromium")}


@router.post("/api/v1/profiles/{profile_id}/sync-from/{source_id}")
def sync_profile_state(profile_id: str, source_id: str, parts: str = "cookies,storage"):
    """把源环境的 Cookie / LocalStorage / IndexedDB 覆盖到目标环境（两个都要先关闭）。"""
    target = get_profile_basic(profile_id)
    source = get_profile_basic(source_id)
    if profile_id == source_id:
        raise HTTPException(422, detail={"code": "SAME_PROFILE", "message": "不能从自己同步"})
    for row, label in ((target, "目标"), (source, "源")):
        if row["status"] == "running":
            raise HTTPException(
                409,
                detail={"code": "PROFILE_RUNNING", "message": f"请先关闭{label}环境「{row['name']}」"},
            )
    wanted = [part.strip() for part in (parts or "").split(",") if part.strip()]
    if not wanted:
        wanted = ["cookies"]
    target_dir = str(config.stored_profile_directory(target["id"], target["user_data_dir"]))
    source_dir = str(config.stored_profile_directory(source["id"], source["user_data_dir"]))
    result = state_sync.sync(target_dir, source_dir, wanted, engine="chromium")
    db.log("profile.sync", profile_id, {"from": source_id, **result})
    return {"data": result}


@router.get("/api/v1/backup")
def download_backup(include_profiles: bool = False):
    if include_profiles:
        with db.session() as conn:
            running = conn.execute(
                "SELECT COUNT(*) AS n FROM profiles WHERE status='running'"
            ).fetchone()["n"]
        if running:
            raise HTTPException(
                409,
                detail={
                    "code": "PROFILES_RUNNING",
                    "message": f"还有 {running} 个环境在运行，请先关闭再导出登录态",
                },
            )
    try:
        path = backup_store.create(include_profiles=include_profiles)
    except ValueError as exc:
        raise HTTPException(409, detail={"code": "INVALID_PROFILE_DIRECTORY", "message": str(exc)}) from exc
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    db.log("backup.create", None, {"include_profiles": include_profiles})
    return FileResponse(
        path,
        media_type="application/zip",
        filename=f"moltskin-backup-{stamp}.zip",
        background=BackgroundTask(lambda: shutil.rmtree(path.parent, ignore_errors=True)),
    )


@router.post("/api/v1/backup/restore")
def restore_backup(file: UploadFile = File(...)):
    with db.session() as conn:
        running = conn.execute("SELECT COUNT(*) AS n FROM profiles WHERE status='running'").fetchone()["n"]
    if running:
        raise HTTPException(
            409, detail={"code": "PROFILES_RUNNING", "message": f"还有 {running} 个环境在运行，请先关闭"}
        )
    archive = file.file.read()
    if len(archive) > 2 * 1024 * 1024 * 1024:
        raise HTTPException(413, detail={"code": "TOO_LARGE", "message": "备份文件过大"})
    try:
        result = backup_store.restore(archive)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "BAD_BACKUP", "message": str(exc)})
    db.init_db()
    db.log("backup.restore", None, {"profiles": result["profiles"]})
    return {"data": result}
