"""Moltskin 本地服务（纯自研 Moltskin Chromium 单内核）。

启动：
    .venv/bin/uvicorn moltskin.services.core.main:app --host 127.0.0.1 --port 8765
"""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, asynccontextmanager, contextmanager
from datetime import datetime, timedelta, timezone
from html import escape
import hmac
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import time
from threading import Event, Thread
from typing import Annotated, Any, Literal
from urllib.parse import quote
from uuid import UUID

from fastapi import Body, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import AfterValidator, BaseModel, Field, ValidationError, model_validator
from starlette.background import BackgroundTask

from chromium import native as chromium_native
from moltskin import __version__
from platforms import current as host_platform

from . import backup as backup_store
from . import (
    agent as side_agent,
    ai_web_ops,
    bookmarks_warmup,
    cdp,
    chromium_presets,
    config,
    cookies as cookie_store,
    db,
    ecommerce_ops,
    extensions,
    geoip,
    jobs,
    launcher,
    live_view,
    memory_governor,
    observation,
    platform_preview,
    proxy_checker,
    proxy_parser,
    recycle,
    scheduler,
    scraper_ops,
    selftest,
    social_accounts,
    social_ops,
    state_sync,
    updater,
    vault as secret_vault,
    window_manager,
    workbench_location,
    workspace_defaults,
)
from .proxy_settings import chromium_proxy_server, normalize_host
from .secret_store import decrypt, encrypt
from .security import (
    get_token,
    is_allowed_host,
    is_allowed_origin,
    verify_token_constant_time,
    workbench_signature,
)

# ---------------------------------------------------------------------------
# 模型
# ---------------------------------------------------------------------------

Engine = Literal["chromium"]
FontPolicy = Literal["standard", "restricted"]
AccessPolicy = Literal["standard", "blocked"]
GeolocationPolicy = Literal["standard", "blocked", "auto", "custom"]
WebrtcPolicy = Literal["standard", "proxy", "disabled"]
StartupPage = Literal["default", "dashboard", "blank", "restore", "custom"]
PROFILE_FORMAT_VERSION = 17


class PlatformPreviewSettings(BaseModel):
    preview_platform: config.PreviewPlatform | Literal[""] = ""
    preview_architecture: config.PreviewArchitecture | Literal[""] = ""
    preview_platform_version: str = Field(default="", pattern=r"^(?:[0-9]{1,5}(?:\.[0-9]{1,5}){0,2})?$")


class ChromiumWindowSettings(PlatformPreviewSettings):
    media_capture: AccessPolicy = "standard"
    geolocation: GeolocationPolicy = "standard"
    geolocation_latitude: float | None = None
    geolocation_longitude: float | None = None
    geolocation_accuracy: float = 0.0
    webrtc_policy: WebrtcPolicy = "standard"
    hardware_reporting: Literal["standard", "limited"] = "standard"
    canvas_readback: AccessPolicy = "standard"
    webgl_debug_info: AccessPolicy = "standard"
    chromium_user_agent: Annotated[str, AfterValidator(config.validate_chromium_user_agent)] = ""
    chromium_version: str = Field(default="", pattern=rf"^(?:{chromium_native.VERSION_PATTERN})?$")
    chromium_js_heap_mb: int = Field(default=0, strict=True)
    chromium_mute_audio: bool = Field(default=False, strict=True)
    chromium_renderer_limit: int = Field(default=0, strict=True)
    chromium_hardware_concurrency: int = Field(default=0, strict=True)
    chromium_device_memory: int = Field(default=0, strict=True)
    browser_language: str = ""
    browser_timezone: str = ""
    browser_window_size: str = ""
    chromium_screen: str = ""
    chromium_platform: str = ""
    chromium_webgl: str = ""
    chromium_canvas_noise: bool = Field(default=False, strict=True)
    chromium_audio_noise: bool = Field(default=False, strict=True)


class ProfileCreate(ChromiumWindowSettings):
    engine: Engine = "chromium"
    local_fonts: FontPolicy = "standard"
    startup_page: StartupPage = "default"
    startup_urls: Annotated[list[str], AfterValidator(config.validate_startup_urls)] = Field(default_factory=list)
    block_images: bool = False
    social_platform: str = Field(default="", max_length=160)
    social_platforms: list[str] | None = None
    account_username: str = Field(default="", max_length=160)
    account_password: str = Field(default="", max_length=512)
    totp_secret: str = Field(default="", max_length=512)
    platform_credentials: list[dict[str, Any]] | None = None
    name: str = Field(min_length=1, max_length=120)
    group_id: str | None = None
    proxy_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    remark: str = ""
    os: str = "native"
    headless: bool = False
    fingerprint: dict[str, Any] = Field(default_factory=dict)


class ProfileUpdate(ChromiumWindowSettings):
    engine: Engine | None = None
    local_fonts: FontPolicy | None = None
    startup_page: StartupPage = "default"
    startup_urls: Annotated[list[str], AfterValidator(config.validate_startup_urls)] | None = None
    block_images: bool = False
    social_platform: str | None = Field(default=None, max_length=160)
    social_platforms: list[str] | None = None
    account_username: str | None = Field(default=None, max_length=160)
    account_password: str | None = Field(default=None, max_length=512)
    totp_secret: str | None = Field(default=None, max_length=512)
    platform_credentials: list[dict[str, Any]] | None = None
    name: str | None = None
    group_id: str | None = None
    proxy_id: str | None = None
    tags: list[str] | None = None
    remark: str | None = None
    os: str | None = None
    headless: bool | None = None
    fingerprint: dict[str, Any] | None = None


class NewProfile(ProfileCreate):
    preset_draft_id: UUID | None = None


class PresetPreviewRequest(BaseModel):
    os: Literal["auto", "mobile", "windows", "macos", "linux", "android", "ios"] = "auto"
    draft_id: UUID
    chromium_version: str = Field(default="", pattern=rf"^(?:{chromium_native.VERSION_PATTERN})?$")


class ChromiumPresetRequest(BaseModel):
    os_family: Literal["auto", "mobile", "macos", "windows", "linux", "android", "ios"] = "auto"
    chromium_version: str = Field(default="", pattern=rf"^(?:{chromium_native.VERSION_PATTERN})?$")
    seed: int | None = None
    proxy_id: str | None = None


class ProxyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    protocol: str = "http"
    host: str = Field(min_length=1)
    port: int = Field(gt=0, lt=65536)
    username: str | None = None
    password: str | None = None


class ProxyUpdate(BaseModel):
    name: str | None = None
    protocol: str | None = None
    host: str | None = None
    port: int | None = None
    username: str | None = None
    password: str | None = None


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    parent_id: str | None = None


class GroupUpdate(BaseModel):
    name: str | None = None
    parent_id: str | None = None


class BatchRequest(BaseModel):
    action: str
    ids: list[str] = Field(min_length=1)
    group_id: str | None = None
    tags: list[str] | None = None
    delete_data: bool = True


class ImportRequest(BaseModel):
    version: int = PROFILE_FORMAT_VERSION
    profiles: list[Any] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def read_file(cls, value: Any) -> Any:
        if isinstance(value, list):
            return {"profiles": value}
        if not isinstance(value, dict):
            raise HTTPException(422, detail={"code": "INVALID_PROFILE_FILE", "message": "配置文件应包含环境列表。"})
        envelopes = [value]
        if value.get("profiles") is None and isinstance(value.get("data"), dict):
            envelopes.append(value["data"])
        for envelope in envelopes:
            version = envelope.get("version", PROFILE_FORMAT_VERSION)
            if type(version) is not int:
                raise HTTPException(422, detail={
                    "code": "INVALID_PROFILE_FORMAT_VERSION", "message": "配置文件的 version 必须是整数。",
                })
            if not 1 <= version <= PROFILE_FORMAT_VERSION:
                raise HTTPException(422, detail={
                    "code": "UNSUPPORTED_PROFILE_FORMAT_VERSION",
                    "message": f"此配置文件的格式版本为 {version}，当前支持 1 至 {PROFILE_FORMAT_VERSION}。此次未导入任何环境。",
                })
        data = envelopes[-1]
        if "profiles" in data and not isinstance(data["profiles"], list):
            raise HTTPException(422, detail={"code": "INVALID_PROFILE_FILE", "message": "配置文件中的 profiles 必须是列表。"})
        return data


class ImportedProxy(BaseModel):
    name: str | None = None
    protocol: Literal["http", "https", "socks5"] = "http"
    host: str = Field(min_length=1)
    port: int = Field(gt=0, lt=65536)
    username: str | None = None
    password: str | None = Field(default=None, exclude=True, repr=False)


class ImportedProfile(ProfileCreate):
    group: str | None = None
    proxy: ImportedProxy | None = None


class ProfileSelection(BaseModel):
    ids: list[str] = Field(min_length=1)


class CookiePayload(BaseModel):
    cookies: Any = None
    mode: str = "merge"
    text: str | None = None


class ScheduleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    action: str = "launch"
    mode: str = "daily"
    interval_minutes: int = 60
    warmup_preset: str = "social_global"
    time_of_day: str = "09:00"
    weekdays: list[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5, 6, 7])
    target_type: str = "all"
    target_ids: list[str] = Field(default_factory=list)
    task_config: dict[str, Any] = Field(default_factory=dict)
    permissions: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class ScheduleUpdate(BaseModel):
    name: str | None = None
    action: str | None = None
    mode: str | None = None
    interval_minutes: int | None = None
    warmup_preset: str | None = None
    time_of_day: str | None = None
    weekdays: list[int] | None = None
    target_type: str | None = None
    target_ids: list[str] | None = None
    task_config: dict[str, Any] | None = None
    permissions: dict[str, Any] | None = None
    enabled: bool | None = None


class ProxyParseRequest(BaseModel):
    model_config = {"extra": "forbid"}
    text: str = Field(min_length=1, max_length=4096)


class ProxyTestRequest(BaseModel):
    model_config = {"extra": "forbid"}
    text: str | None = Field(default=None, max_length=4096)
    protocol: str = "http"
    host: str | None = Field(default=None, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = None
    password: str | None = None
    channel: Literal["ipinfo", "decodo", "ipapi", "ipify"] = "ipinfo"


class ProfileProxyAssignRequest(BaseModel):
    model_config = {"extra": "forbid"}
    mode: Literal["direct", "pool", "custom"]
    proxy_id: str | None = None
    text: str | None = Field(default=None, max_length=4096)
    name: str | None = Field(default=None, max_length=80)
    protocol: str = "http"
    host: str | None = Field(default=None, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = None
    password: str | None = None
    channel: Literal["ipinfo", "decodo", "ipapi", "ipify"] = "ipinfo"
    auto_check: bool = True


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------


def new_id(prefix: str) -> str:
    return f"{prefix}_{os.urandom(6).hex()}"


def profile_query() -> str:
    return """
        SELECT p.*,
               g.name  AS group_name,
               px.name AS proxy_name,
               px.exit_ip AS proxy_exit_ip,
               px.country AS proxy_country,
               px.timezone AS proxy_timezone,
               px.latitude AS proxy_latitude,
               px.longitude AS proxy_longitude,
               px.latency_ms AS proxy_latency,
               px.status AS proxy_status
        FROM profiles p
        LEFT JOIN groups g ON g.id = p.group_id
        LEFT JOIN proxies px ON px.id = p.proxy_id
    """


def _js_platform_for_preset(chromium_platform: str) -> tuple[str | None, str | None]:
    if not chromium_platform:
        return None, None
    parts = chromium_platform.split(":")
    family = parts[0] if parts else ""
    arch = parts[2] if len(parts) > 2 else "x86_64"
    if family == "windows":
        return "windows", "Win32"
    if family == "macos":
        return "macos", "MacIntel"
    if family == "linux":
        return "linux", ("Linux aarch64" if arch == "arm64" else "Linux x86_64")
    return None, None


def _parse_chromium_screen(spec: str) -> tuple[str | None, int | None]:
    if not spec:
        return None, None
    main_part = spec.split("|", 1)[0].split("@", 1)[0]
    pieces = main_part.split("x")
    if len(pieces) >= 2 and pieces[0].isdigit() and pieces[1].isdigit():
        depth = int(pieces[2]) if len(pieces) >= 3 and pieces[2].isdigit() else 24
        return f"{pieces[0]}x{pieces[1]}", depth
    return None, None


def _parse_chromium_webgl(spec: str) -> tuple[str | None, str | None]:
    if not spec or "|" not in spec:
        return None, None
    parts = spec.split("|", 2)
    if len(parts) == 3:
        return parts[1] or None, parts[2] or None
    return None, None


def _preview_from_fields(data: dict[str, Any]) -> dict[str, Any] | None:
    ua = data.get("chromium_user_agent") or ""
    plat_spec = data.get("chromium_platform") or ""
    screen_spec = data.get("chromium_screen") or ""
    webgl_spec = data.get("chromium_webgl") or ""
    cores = int(data.get("chromium_hardware_concurrency") or 0)
    memory = int(data.get("chromium_device_memory") or 0)

    if not (ua or plat_spec or screen_spec or webgl_spec or cores or memory):
        return None

    os_family, js_platform = _js_platform_for_preset(plat_spec)
    if not os_family:
        os_family = _ua_os(ua) or host_platform.family
    screen_wh, color_depth = _parse_chromium_screen(screen_spec)
    webgl_vendor, webgl_renderer = _parse_chromium_webgl(webgl_spec)

    return {
        "os": os_family,
        "user_agent": ua or None,
        "platform": js_platform,
        "hardware_concurrency": cores or None,
        "device_memory": memory or None,
        "screen": screen_wh,
        "color_depth": color_depth,
        "webgl_vendor": webgl_vendor,
        "webgl_renderer": webgl_renderer,
    }


def chromium_fingerprint_preview(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any] | None:
    return _preview_from_fields(dict(row))


def serialize_profile(row: sqlite3.Row) -> dict[str, Any]:
    raw_sp = row["social_platform"] if "social_platform" in row.keys() else ""
    plats = social_accounts.parse_platforms(raw_sp)
    plat_accounts = secret_vault.profile_platform_accounts_summary(row)
    missing_pw_plats = [pk for pk in plats if not (plat_accounts.get(pk) or {}).get("has_password")]
    row_has_pw = bool(row["account_password"]) if "account_password" in row.keys() else False
    row_has_totp = bool(row["totp_secret"]) if "totp_secret" in row.keys() else False
    has_all_pw = (len(missing_pw_plats) == 0) if plats else (row_has_pw or any(v.get("has_password") for v in plat_accounts.values()))
    has_any_totp = row_has_totp or any(v.get("has_totp") for v in plat_accounts.values())
    return {
        "id": row["id"],
        "name": row["name"],
        "engine": row["engine"],
        "browser_version": row["browser_version"],
        "chromium_version": row["chromium_version"],
        "chromium_user_agent": row["chromium_user_agent"],
        "preview_platform": row["preview_platform"],
        "preview_platform_version": row["preview_platform_version"],
        "preview_architecture": row["preview_architecture"],
        "local_fonts": row["local_fonts"],
        "media_capture": row["media_capture"],
        "geolocation": row["geolocation"],
        "geolocation_latitude": row["geolocation_latitude"],
        "geolocation_longitude": row["geolocation_longitude"],
        "geolocation_accuracy": float(row["geolocation_accuracy"] or 0),
        "webrtc_policy": row["webrtc_policy"],
        "hardware_reporting": row["hardware_reporting"],
        "canvas_readback": row["canvas_readback"],
        "webgl_debug_info": row["webgl_debug_info"],
        "chromium_js_heap_mb": row["chromium_js_heap_mb"],
        "chromium_mute_audio": bool(row["chromium_mute_audio"]),
        "chromium_renderer_limit": row["chromium_renderer_limit"],
        "chromium_hardware_concurrency": row["chromium_hardware_concurrency"],
        "chromium_device_memory": row["chromium_device_memory"],
        "browser_language": row["browser_language"],
        "browser_timezone": row["browser_timezone"],
        "browser_window_size": row["browser_window_size"],
        "chromium_screen": row["chromium_screen"],
        "chromium_platform": row["chromium_platform"],
        "chromium_webgl": row["chromium_webgl"],
        "chromium_canvas_noise": bool(row["chromium_canvas_noise"]),
        "chromium_audio_noise": bool(row["chromium_audio_noise"]),
        "startup_page": row["startup_page"],
        "startup_urls": json.loads(row["startup_urls"] or "[]"),
        "block_images": bool(row["block_images"]),
        "social_platform": raw_sp,
        "social_platforms": plats,
        "account_username": row["account_username"] if "account_username" in row.keys() else "",
        "has_account_password": has_all_pw,
        "has_totp": has_any_totp,
        "platform_accounts": plat_accounts,
        "missing_password_platforms": missing_pw_plats,
        "cookie_robot_warmed_at": row["cookie_robot_warmed_at"] if "cookie_robot_warmed_at" in row.keys() else None,
        "pinned_resident": bool(row["pinned_resident"]) if "pinned_resident" in row.keys() else False,
        "hibernated_at": row["hibernated_at"] if "hibernated_at" in row.keys() else None,
        "hibernated_tabs": json.loads(row["hibernated_tabs"] or "[]") if "hibernated_tabs" in row.keys() else [],
        "store_guard_enabled": bool(row["store_guard_enabled"]) if "store_guard_enabled" in row.keys() else False,
        "bound_exit_ip": row["bound_exit_ip"] if "bound_exit_ip" in row.keys() else "",
        "group": {"id": row["group_id"], "name": row["group_name"]} if row["group_id"] else None,
        "tags": json.loads(row["tags"] or "[]"),
        "remark": row["remark"],
        "os": row["os"],
        "headless": bool(row["headless"]),
        "status": row["status"],
        "fingerprint_preview": chromium_fingerprint_preview(row),
        "user_data_dir": row["user_data_dir"],
        "proxy": (
            {
                "id": row["proxy_id"],
                "name": row["proxy_name"],
                "exit_ip": row["proxy_exit_ip"],
                "country": row["proxy_country"],
                "timezone": row["proxy_timezone"],
                "latitude": row["proxy_latitude"],
                "longitude": row["proxy_longitude"],
                "latency_ms": row["proxy_latency"],
                "status": row["proxy_status"],
            }
            if row["proxy_id"]
            else None
        ),
        "last_session_id": row["last_session_id"],
        "last_opened_at": row["last_opened_at"],
        "open_count": row["open_count"] if "open_count" in row.keys() else 0,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def serialize_proxy(row: sqlite3.Row) -> dict[str, Any]:
    try:
        chromium_proxy_server(row)
        compatible = True
    except ValueError:
        compatible = False
    return {
        "id": row["id"],
        "name": row["name"],
        "protocol": row["protocol"],
        "host": row["host"],
        "port": row["port"],
        "username": row["username"],
        "has_password": bool(row["password"]),
        "chromium_compatible": compatible,
        "exit_ip": row["exit_ip"],
        "country": row["country"],
        "timezone": row["timezone"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "latency_ms": row["latency_ms"],
        "status": row["status"],
        "last_checked_at": row["last_checked_at"],
        "created_at": row["created_at"],
    }


def get_profile_row(profile_id: str) -> sqlite3.Row:
    with db.session() as conn:
        row = conn.execute(profile_query() + " WHERE p.id=?", (profile_id,)).fetchone()
    if row is None:
        raise HTTPException(404, detail={"code": "PROFILE_NOT_FOUND", "message": "环境不存在"})
    return row


def _check_chromium_proxy(conn: sqlite3.Connection, proxy_id: str) -> None:
    row = conn.execute("SELECT * FROM proxies WHERE id=?", (proxy_id,)).fetchone()
    if row is None:
        raise HTTPException(422, detail={"code": "PROXY_NOT_FOUND", "message": "所选代理不存在"})
    try:
        chromium_proxy_server(row)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_CHROMIUM_PROXY", "message": str(exc)}) from exc


def _check_engine_options(engine: str, local_fonts: str, fingerprint: Any, window: ChromiumWindowSettings) -> None:
    if engine != "chromium" or local_fonts not in ("standard", "restricted"):
        message = "不支持的浏览器内核或字体访问设置"
    elif window.geolocation_latitude is not None and (
        not math.isfinite(window.geolocation_latitude) or not -90.0 <= window.geolocation_latitude <= 90.0
    ):
        message = "定位纬度必须在 -90 到 90 之间"
    elif window.geolocation_longitude is not None and (
        not math.isfinite(window.geolocation_longitude) or not -180.0 <= window.geolocation_longitude <= 180.0
    ):
        message = "定位经度必须在 -180 到 180 之间"
    elif window.geolocation_accuracy and (
        not math.isfinite(window.geolocation_accuracy) or not 0.0 <= window.geolocation_accuracy <= 100000.0
    ):
        message = "定位精度必须在 0 到 100000 米之间"
    elif window.geolocation == "custom" and (
        window.geolocation_latitude is None or window.geolocation_longitude is None
    ):
        message = "自定义定位模式必须同时填写纬度和经度"
    elif window.chromium_js_heap_mb and window.chromium_js_heap_mb not in config.CHROMIUM_JS_HEAP_LIMITS:
        message = "不支持的 JavaScript 堆内存设置"
    elif window.chromium_renderer_limit and window.chromium_renderer_limit not in config.CHROMIUM_RENDERER_LIMITS:
        message = "不支持的渲染进程数量"
    elif window.chromium_hardware_concurrency and window.chromium_hardware_concurrency not in config.CHROMIUM_HARDWARE_CONCURRENCY_VALUES:
        message = "不支持的逻辑处理器数量"
    elif window.chromium_device_memory and window.chromium_device_memory not in config.CHROMIUM_DEVICE_MEMORY_VALUES:
        message = "不支持的设备内存容量"
    elif window.browser_language and window.browser_language not in config.CHROMIUM_BROWSER_LANGUAGES:
        message = "不支持的 Chromium 语言"
    elif window.browser_timezone and not config.valid_browser_timezone(window.browser_timezone):
        message = "不支持的 Chromium 时区"
    elif window.browser_window_size and window.browser_window_size not in config.CHROMIUM_BROWSER_WINDOW_SIZES:
        message = "不支持的 Chromium 启动窗口大小"
    elif window.chromium_screen and window.chromium_screen not in config.CHROMIUM_SCREEN_PRESETS:
        message = "不支持的 Chromium 屏幕预设"
    elif window.chromium_platform and window.chromium_platform not in config.CHROMIUM_PLATFORM_PRESETS:
        message = "不支持的 Chromium 平台预设"
    elif window.chromium_webgl and window.chromium_webgl not in config.CHROMIUM_WEBGL_PRESETS:
        message = "不支持的 Chromium 显卡预设"
    elif fingerprint:
        message = "Moltskin Chromium 请使用原生指纹字段而非旧版 fingerprint 对象"
    elif window.chromium_version:
        try:
            build = chromium_native.resolve_build(window.chromium_version)
            chromium_native.check_access_policies(
                build.capabilities, window.media_capture, window.geolocation, window.webgl_debug_info, window.canvas_readback,
                window.hardware_reporting, window.webrtc_policy,
            )
            if window.chromium_screen and chromium_native.SCREEN_METRICS_CAPABILITY not in build.capabilities:
                raise ValueError("当前内核缺少 moltskin-screen-metrics 补丁，请更新内核以使用屏幕预设")
            if window.chromium_platform and chromium_native.PLATFORM_CAPABILITY not in build.capabilities:
                raise ValueError("当前内核缺少 moltskin-platform 补丁，请更新内核以使用平台预设")
            if window.chromium_webgl and chromium_native.WEBGL_INFO_CAPABILITY not in build.capabilities:
                raise ValueError("当前内核缺少 moltskin-webgl-info 补丁，请更新内核以使用显卡预设")
            if window.chromium_canvas_noise and chromium_native.CANVAS_NOISE_CAPABILITY not in build.capabilities:
                raise ValueError("当前内核缺少 moltskin-canvas-noise 补丁，请更新内核以使用像素噪声")
            if window.chromium_audio_noise and chromium_native.AUDIO_NOISE_CAPABILITY not in build.capabilities:
                raise ValueError("当前内核缺少 moltskin-audio-noise 补丁，请更新内核以使用音频噪声")
            if ((window.chromium_hardware_concurrency or window.chromium_device_memory)
                    and chromium_native.HARDWARE_PROFILE_CAPABILITY not in build.capabilities):
                raise ValueError("当前内核缺少 moltskin-hardware-profile 补丁，请更新内核以配置硬件参数")
        except ValueError as exc:
            message = str(exc)
        else:
            return
    else:
        return
    raise HTTPException(422, detail={"code": "ENGINE_OPTIONS", "message": message})


def raise_launch_error(exc: launcher.LaunchError) -> None:
    raise HTTPException(exc.status, detail={"code": exc.code, "message": exc.message})


# ---------------------------------------------------------------------------
# 应用
# ---------------------------------------------------------------------------


def reap_loop(stop_event: Event) -> None:
    while not stop_event.wait(15):
        try:
            cleaned = launcher.reap_stale()
            if cleaned:
                db.log("session.reap", None, {"count": cleaned})
        except Exception:  # noqa: BLE001 - 后台巡检不能影响服务
            pass


def proxy_health_loop(stop_event: Event) -> None:
    """Periodically re-check proxies that have gone stale."""
    while not stop_event.wait(30):
        minutes = int(db.get_setting("proxy_health_check_minutes", 30) or 0)
        if minutes <= 0:
            continue
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
        with db.session() as conn:
            rows = conn.execute(
                "SELECT * FROM proxies WHERE last_checked_at IS NULL OR last_checked_at < ?",
                (cutoff,),
            ).fetchall()
        for row in rows:
            if stop_event.is_set():
                break
            try:
                proxy_checker.check_and_save(dict(row))
            except Exception:  # noqa: BLE001 - 后台巡检失败不应影响服务
                pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    config.ensure_dirs()
    db.init_db()
    if os.environ.get("MOLTSKIN_SEED_DEFAULTS") == "1":
        workspace_defaults.ensure_default_workspace()
    get_token()
    launcher.cleanup_orphans()
    launcher.cleanup_browser_orphans()
    stop_event = Event()
    health_thread = Thread(target=proxy_health_loop, args=(stop_event,), daemon=True)
    health_thread.start()
    Thread(target=reap_loop, args=(stop_event,), daemon=True).start()
    scheduler.start(stop_event)
    memory_governor.start()
    try:
        yield
    finally:
        stop_event.set()
        memory_governor.stop()
        if not os.environ.get("PYTEST_CURRENT_TEST"):
            try:
                launcher.stop_all_active(actor="daemon-shutdown")
            except Exception:  # noqa: BLE001
                pass


app = FastAPI(title="Moltskin", version=__version__, lifespan=lifespan)


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    path = request.url.path
    expected_tok = get_token()
    auth = request.headers.get("authorization", "")
    query_tok = (
        request.query_params.get("token", "")
        if request.method in ("GET", "HEAD") and path.startswith("/api/v1/social-ops/media/")
        else ""
    )
    has_valid_auth = (
        verify_token_constant_time(auth, f"Bearer {expected_tok}")
        or verify_token_constant_time(query_tok, expected_tok)
    )

    # 1. Anti-DNS-Rebinding Host header validation
    host_header = request.headers.get("host", "")
    if not is_allowed_host(host_header, authenticated_api=path.startswith("/api/v1") and has_valid_auth):
        return JSONResponse(
            status_code=403,
            content={"error": {"code": "HOST_NOT_ALLOWED", "message": "非法的 Host 请求头"}},
        )

    # 2. Cross-origin protection for browser-initiated requests
    origin_header = request.headers.get("origin", "")
    if origin_header and not is_allowed_origin(origin_header):
        return JSONResponse(
            status_code=403,
            content={"error": {"code": "ORIGIN_NOT_ALLOWED", "message": "禁止跨站 Origin 访问本地服务"}},
        )

    # 3. Constant-time Bearer token gate for /api/v1/*
    if path.startswith("/api/v1") and path != "/api/v1/health":
        if not has_valid_auth:
            return JSONResponse(
                status_code=401,
                content={"error": {"code": "UNAUTHORIZED", "message": "token 无效"}},
            )

    response = await call_next(request)
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    if path == "/" or path.startswith("/api/v1"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail:
        error = detail
    else:
        error = {"code": "HTTP_ERROR", "message": str(detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": error})


@app.exception_handler(cookie_store.CookieImportError)
async def cookie_import_error_handler(request: Request, exc: cookie_store.CookieImportError):
    return JSONResponse(status_code=422, content={"error": {"code": "INVALID_COOKIES", "message": str(exc)}})


@app.get("/", response_class=HTMLResponse)
def index():
    html = (config.WEB_DIR / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html.replace("__MOLTSKIN_TOKEN__", get_token()), headers={"Cache-Control": "no-store"})


@app.post("/api/v1/system/prepare-quit")
def prepare_system_quit():
    return {"data": launcher.stop_all_active(actor="app-quit")}


@app.get("/api/v1/system/update/status")
def get_system_update_status():
    return {"data": updater.manager.current_info()}


@app.post("/api/v1/system/update/check")
def check_system_update():
    try:
        return {"data": updater.manager.check_for_updates()}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            502,
            detail={"code": "UPDATE_CHECK_FAILED", "message": f"检查新版本失败，请确认网络可访问 GitHub（{exc}）"},
        ) from exc


@app.post("/api/v1/system/update/install")
def install_system_update():
    try:
        return {"data": updater.manager.start_install()}
    except ValueError as exc:
        raise HTTPException(409, detail={"code": "UPDATE_NOT_AVAILABLE", "message": str(exc)}) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, detail={"code": "UPDATE_INSTALL_FAILED", "message": str(exc)}) from exc


@app.get("/runtime.html", response_class=HTMLResponse)
def runtime_page(request: Request):
    template = (config.WEB_DIR / "runtime.html").read_text(encoding="utf-8")
    http_ua = request.headers.get("user-agent") or "请求未提供"
    return HTMLResponse(template.replace("__HTTP_USER_AGENT__", escape(http_ua)), headers={
        "Cache-Control": "no-store",
        "Vary": "User-Agent",
        "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                   "img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        "Referrer-Policy": "no-referrer",
    })


WORKBENCH_UNAVAILABLE = "此工作台链接无效或会话已结束，请从当前环境重新打开。"


def _active_workbench_session(session_id: str, signature: str) -> sqlite3.Row | None:
    if (not re.fullmatch(r"ss_[0-9a-f]{12}", session_id) or not re.fullmatch(r"[0-9a-f]{64}", signature)
            or not hmac.compare_digest(signature, workbench_signature(session_id))):
        return None
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        return conn.execute(
            "SELECT p.id, p.name, COALESCE(g.name, '') AS group_name, p.remark, p.engine, "
            "p.social_platform, p.account_username, "
            "CASE WHEN COALESCE(p.totp_secret, '') != '' THEN 1 ELSE 0 END AS has_totp, "
            "s.id AS session_id, s.started_at, s.browser_version, COALESCE(px.name, '系统网络') AS proxy_label "
            "FROM sessions s JOIN profiles p ON p.id=s.profile_id "
            "LEFT JOIN groups g ON g.id=p.group_id LEFT JOIN proxies px ON px.id=p.proxy_id "
            "WHERE s.id=? AND s.id=p.last_session_id AND s.state IN ('starting','running')",
            (session_id,),
        ).fetchone()


@app.get("/workbench/{session_id}/{signature}", response_class=HTMLResponse)
def session_workbench(session_id: str, signature: str):
    headers = {
        "Cache-Control": "no-store",
        "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                   "img-src 'self'; font-src 'self'; connect-src 'self' https://ipinfo.io https://api64.ipify.org; "
                                   "frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    }
    row = _active_workbench_session(session_id, signature)
    if row is None:
        return HTMLResponse(WORKBENCH_UNAVAILABLE, status_code=404, headers=headers)
    ctx_dict = dict(row)
    with db.session() as conn:
        store_gate = ecommerce_ops.build_workbench_store_gate_context(conn, str(row["id"]))
    if store_gate is not None:
        ctx_dict["store_gate"] = store_gate
    (_, _, def_totp), plat_map = secret_vault.resolve_profile_credentials_map(str(row["id"]))
    if def_totp or any(t for (_, _, t) in plat_map.values()):
        ctx_dict["has_totp"] = 1
    context = json.dumps(ctx_dict, ensure_ascii=True).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    template = (config.WEB_DIR / "workbench.html").read_text(encoding="utf-8")
    return HTMLResponse(template.replace("__WORKBENCH_CONTEXT__", context), headers=headers)


class WorkbenchLocationRequest(BaseModel):
    model_config = {"extra": "forbid"}
    ip: Annotated[str, Field(max_length=45), AfterValidator(workbench_location.public_address)]


@app.post("/workbench/{session_id}/{signature}/location")
def session_workbench_location(session_id: str, signature: str, payload: WorkbenchLocationRequest):
    headers = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}
    if _active_workbench_session(session_id, signature) is None:
        return JSONResponse({"error": {"message": WORKBENCH_UNAVAILABLE}}, status_code=404, headers=headers)
    return JSONResponse({"data": workbench_location.lookup(payload.ip)}, headers=headers)


@app.get("/workbench/{session_id}/{signature}/totp")
def session_workbench_totp(session_id: str, signature: str):
    headers = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}
    session_row = _active_workbench_session(session_id, signature)
    if session_row is None:
        return JSONResponse({"error": {"message": WORKBENCH_UNAVAILABLE}}, status_code=404, headers=headers)
    (_, _, def_totp), plat_map = secret_vault.resolve_profile_credentials_map(str(session_row["id"]))
    raw_totp = def_totp or next((t for (_, _, t) in plat_map.values() if t), "")
    if not raw_totp:
        return JSONResponse({"error": {"message": "未绑定 2FA 密钥"}}, status_code=404, headers=headers)
    try:
        return JSONResponse({"data": social_accounts.generate_totp(raw_totp)}, headers=headers)
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({"error": {"message": str(exc)}}, status_code=422, headers=headers)


class PlatformPreviewRequest(PlatformPreviewSettings):
    model_config = {"extra": "forbid"}
    chromium_version: str = Field(default="", pattern=rf"^(?:{chromium_native.VERSION_PATTERN})?$")


@app.post("/api/v1/chromium/platform-preview")
def preview_chromium_platform(payload: PlatformPreviewRequest):
    try:
        readings = platform_preview.measure(platform=payload.preview_platform,
                                            platform_version=payload.preview_platform_version,
                                            architecture=payload.preview_architecture,
                                            chromium_version=payload.chromium_version)
    except platform_preview.PreviewBusy as exc:
        raise HTTPException(429, detail={"code": "PLATFORM_PREVIEW_BUSY", "message": "本地预览正在运行，请稍后重试。"}) from exc
    except ValueError as exc:
        raise HTTPException(503, detail={"code": "CHROMIUM_UNAVAILABLE", "message": str(exc)}) from exc
    except (cdp.CDPError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(503, detail={"code": "PLATFORM_PREVIEW_FAILED", "message": "无法在本机内核读取预览，请检查所选 Chromium 是否可用。"}) from exc
    return {"data": readings}


@app.get("/favicon.ico")
def favicon():
    return FileResponse(config.WEB_DIR / "favicon-32.png", media_type="image/png")


@app.get("/logo.svg")
def logo():
    return FileResponse(config.WEB_DIR / "logo.svg", media_type="image/svg+xml")


@app.get("/i18n.js")
def i18n_js():
    return FileResponse(
        config.WEB_DIR / "i18n.js",
        media_type="application/javascript; charset=utf-8",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/browser-favicon.svg")
@app.get("/browser-icon.svg")
def browser_svg(request: Request):
    name = request.url.path.rsplit("/", 1)[-1]
    return FileResponse(config.WEB_DIR / name, media_type="image/svg+xml")


@app.get("/logo.png")
def logo_png():
    return FileResponse(config.WEB_DIR / "logo.png", media_type="image/png")


@app.get("/logo-browser.png")
def logo_browser_png():
    return FileResponse(config.WEB_DIR / "logo-browser.png", media_type="image/png")


@app.get("/chameleon-canopy.webp")
@app.get("/chameleon-scales.webp")
def workspace_image(request: Request):
    return FileResponse(config.WEB_DIR / request.url.path.rsplit("/", 1)[-1], media_type="image/webp")


ILLUSTRATIONS = frozenset({
    "home-hero", "empty-windows", "empty-proxies", "empty-extensions",
    "empty-schedules", "empty-logs", "empty-groups", "agent-hero",
})


@app.get("/illustrations/{name}.webp")
def illustration(name: str):
    if name not in ILLUSTRATIONS:
        raise HTTPException(404)
    return FileResponse(config.WEB_DIR / "illustrations" / f"{name}.webp", media_type="image/webp",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/apple-touch-icon.png")
def apple_touch_icon():
    return FileResponse(config.WEB_DIR / "apple-touch-icon.png", media_type="image/png")


@app.get("/favicon-16.png")
@app.get("/favicon-32.png")
def favicon_png(request: Request):
    name = request.url.path.lstrip("/")
    return FileResponse(config.WEB_DIR / name, media_type="image/png")


@app.get("/fonts/{name}")
def font(name: str):
    path = config.WEB_DIR / "fonts" / name
    if not path.is_file():
        raise HTTPException(404, detail={"code": "FONT_NOT_FOUND", "message": "字体不存在"})
    return FileResponse(path, media_type="font/woff2")


# ---------------------------------------------------------------------------
# 健康 / 统计 / 设置 / 导入导出
# ---------------------------------------------------------------------------


@app.get("/api/v1/health")
def health(panel_challenge: str | None = None):
    result = {"status": "ok", "version": __version__}
    if panel_challenge and re.fullmatch(r"[0-9a-f]{32}", panel_challenge):
        message = b"moltskin-panel-v1\x00" + panel_challenge.encode("ascii")
        result["panel_proof"] = hmac.digest(get_token().strip().encode(), message, "sha256").hex()
    return result


@app.get("/api/v1/mobile/pair-info")
def mobile_pair_info(request: Request):
    host_header = request.headers.get("host") or f"127.0.0.1:{config.PORT}"
    scheme = request.url.scheme or "http"
    base_url = f"{scheme}://{host_header}"
    token = get_token().strip()
    from urllib.parse import quote
    pair_uri = f"moltskin://pair?url={quote(base_url, safe='')}&token={quote(token, safe='')}"
    return {
        "data": {
            "version": __version__,
            "base_url": base_url,
            "token": token,
            "pair_uri": pair_uri,
        }
    }


@app.get("/api/v1/export/profiles")
def export_profiles():
    return _profile_export()


@app.post("/api/v1/export/profiles")
def export_selected_profiles(selection: ProfileSelection):
    return _profile_export(selection.ids)


def _profile_export(ids: list[str] | None = None):
    query = """
        SELECT p.*, g.name AS group_name, px.name AS proxy_name,
               px.protocol, px.host, px.port, px.username
        FROM profiles p
        LEFT JOIN groups g ON g.id = p.group_id
        LEFT JOIN proxies px ON px.id = p.proxy_id
    """
    params = ()
    if ids is not None:
        query += " WHERE p.id IN (SELECT value FROM json_each(?))"
        params = (json.dumps(ids),)
    with db.session() as conn:
        rows = conn.execute(query + " ORDER BY p.created_at, p.id", params).fetchall()
    if ids is not None:
        missing = sorted(set(ids) - {row["id"] for row in rows})
        if missing:
            raise HTTPException(409, detail={
                "code": "PROFILE_SELECTION_CHANGED", "missing_ids": missing,
                "message": f"选中的环境有 {len(missing)} 个已不存在，请刷新后重新选择",
            })
    items = []
    for row in rows:
        fingerprint = json.loads(row["fingerprint"] or "{}")
        items.append({
            "name": row["name"],
            "engine": row["engine"],
            "chromium_version": row["chromium_version"],
            "chromium_user_agent": row["chromium_user_agent"],
            "preview_platform": row["preview_platform"],
            "preview_platform_version": row["preview_platform_version"],
            "preview_architecture": row["preview_architecture"],
            "local_fonts": row["local_fonts"],
            "media_capture": row["media_capture"],
            "geolocation": row["geolocation"],
            "geolocation_latitude": row["geolocation_latitude"],
            "geolocation_longitude": row["geolocation_longitude"],
            "geolocation_accuracy": float(row["geolocation_accuracy"] or 0),
            "webrtc_policy": row["webrtc_policy"],
            "hardware_reporting": row["hardware_reporting"],
            "canvas_readback": row["canvas_readback"],
            "webgl_debug_info": row["webgl_debug_info"],
            "chromium_js_heap_mb": row["chromium_js_heap_mb"],
            "chromium_mute_audio": bool(row["chromium_mute_audio"]),
            "chromium_renderer_limit": row["chromium_renderer_limit"],
            "chromium_hardware_concurrency": row["chromium_hardware_concurrency"],
            "chromium_device_memory": row["chromium_device_memory"],
            "browser_language": row["browser_language"],
            "browser_timezone": row["browser_timezone"],
            "browser_window_size": row["browser_window_size"],
            "chromium_screen": row["chromium_screen"],
            "chromium_platform": row["chromium_platform"],
            "chromium_webgl": row["chromium_webgl"],
            "chromium_canvas_noise": bool(row["chromium_canvas_noise"]),
            "chromium_audio_noise": bool(row["chromium_audio_noise"]),
            "startup_page": row["startup_page"],
            "startup_urls": json.loads(row["startup_urls"] or "[]"),
            "block_images": bool(row["block_images"]),
            "group": row["group_name"],
            "tags": json.loads(row["tags"] or "[]"),
            "remark": row["remark"],
            "os": row["os"],
            "headless": bool(row["headless"]),
            "fingerprint": fingerprint,
            "proxy": {
                "name": row["proxy_name"], "protocol": row["protocol"], "host": row["host"],
                "port": row["port"], "username": row["username"],
            } if row["proxy_name"] is not None else None,
        })
    version = 1
    if any(
        item["geolocation"] in ("auto", "custom")
        or item["geolocation_latitude"] is not None
        or item["geolocation_longitude"] is not None
        or item["geolocation_accuracy"]
        or item["webrtc_policy"] != "standard"
        or item["startup_page"] in ("restore", "custom")
        or item["startup_urls"]
        for item in items
    ):
        version = 17
    elif any(item["chromium_hardware_concurrency"] or item["chromium_device_memory"] for item in items):
        version = 16
    elif any(item["chromium_audio_noise"] for item in items):
        version = 15
    elif any(item["chromium_canvas_noise"] for item in items):
        version = 14
    elif any(item["chromium_webgl"] for item in items):
        version = 13
    elif any(item["chromium_platform"] for item in items):
        version = 12
    elif any(item["chromium_screen"] for item in items):
        version = 11
    elif any(item["hardware_reporting"] == "limited" for item in items):
        version = 10
    elif any(item["canvas_readback"] == "blocked" or item["webgl_debug_info"] == "blocked" for item in items):
        version = 9
    elif any(item["proxy"] for item in items):
        version = 8
    elif any(item["preview_platform"] or item["preview_platform_version"] or item["preview_architecture"] for item in items):
        version = 7
    elif any(item["chromium_user_agent"] for item in items):
        version = 6
    elif any(item["chromium_mute_audio"] or item["chromium_renderer_limit"] or item["chromium_js_heap_mb"]
             or item["chromium_version"] for item in items):
        version = 5
    elif any(item["browser_language"] or item["browser_timezone"] or item["browser_window_size"] for item in items):
        version = 4
    elif any(item["geolocation"] == "blocked" for item in items):
        version = 3
    elif any(item["media_capture"] == "blocked" for item in items):
        version = 2
    payload = {"version": version, "exported_at": db.now(), "profiles": items}
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return Response(
        content=body,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="moltskin-profiles.json"'},
    )


def _read_import_profile(raw: Any) -> ImportedProfile:
    item = ImportedProfile.model_validate(raw)
    item.name = item.name.strip()
    if not item.name:
        raise ValueError("名称为空")
    if item.startup_page == "custom" and not item.startup_urls:
        raise ValueError("自定义启动页模式请至少填写一个网址")
    _check_engine_options(item.engine, item.local_fonts, item.fingerprint, item)
    if item.proxy:
        chromium_proxy_server({**item.proxy.model_dump(), "password": item.proxy.password})
    elif item.proxy_id:
        raise ValueError("导入 Chromium 代理需要包含代理的协议、主机和端口")
    if "os" in item.model_fields_set and item.os != "native":
        raise ValueError("Chromium 使用本机操作系统")
    item.os = "native"
    return item


def _store_import_profile(item: ImportedProfile) -> str:
    ts = db.now()
    profile_id = new_id("pf")
    user_data_dir = config.PROFILES_DIR / profile_id
    with ExitStack() as cleanup:
        with db.session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            name = db.available_profile_name(conn, item.name)

            group_id = None
            group_name = (item.group or "").strip()
            if group_name:
                group = conn.execute("SELECT id FROM groups WHERE name=?", (group_name,)).fetchone()
                if group:
                    group_id = group["id"]
                else:
                    group_id = new_id("grp")
                    conn.execute(
                        "INSERT INTO groups(id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
                        (group_id, group_name, ts, ts),
                    )

            proxy_id = None
            proxy = item.proxy
            if proxy is not None:
                match = conn.execute(
                    "SELECT id FROM proxies WHERE protocol=? AND host=? AND port=? AND COALESCE(username,'')=? "
                    "ORDER BY (name=?) DESC, id LIMIT 1",
                    (proxy.protocol, proxy.host, proxy.port, proxy.username or "", proxy.name or proxy.host),
                ).fetchone()
                if match:
                    proxy_id = match["id"]
                else:
                    proxy_id = new_id("px")
                    conn.execute(
                        "INSERT INTO proxies(id, name, protocol, host, port, username, password, status, created_at, updated_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, '', 'unchecked', ?, ?)",
                        (proxy_id, proxy.name or proxy.host, proxy.protocol, proxy.host, proxy.port, proxy.username, ts, ts),
                    )

            if proxy_id:
                _check_chromium_proxy(conn, proxy_id)
            conn.execute(
                "INSERT INTO profiles(id, name, group_id, proxy_id, tags, remark, os, fingerprint, "
                "user_data_dir, headless, status, created_at, updated_at, engine, chromium_version, local_fonts, media_capture, "
                "geolocation, geolocation_latitude, geolocation_longitude, geolocation_accuracy, webrtc_policy, "
                "startup_page, startup_urls, block_images, chromium_js_heap_mb, chromium_mute_audio, chromium_renderer_limit, "
                "chromium_hardware_concurrency, chromium_device_memory, "
                "browser_language, browser_timezone, browser_window_size, chromium_screen, chromium_platform, chromium_webgl, chromium_canvas_noise, chromium_audio_noise, chromium_user_agent, "
                "preview_platform, preview_platform_version, preview_architecture, canvas_readback, webgl_debug_info, hardware_reporting) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ready', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (profile_id, name, group_id, proxy_id, json.dumps(item.tags, ensure_ascii=False), item.remark,
                 "native", json.dumps(item.fingerprint, ensure_ascii=False), str(user_data_dir),
                 int(item.headless), ts, ts, "chromium", item.chromium_version, item.local_fonts, item.media_capture, item.geolocation,
                 item.geolocation_latitude, item.geolocation_longitude, float(item.geolocation_accuracy or 0), item.webrtc_policy,
                 item.startup_page, json.dumps(item.startup_urls, ensure_ascii=False), int(item.block_images), item.chromium_js_heap_mb, int(item.chromium_mute_audio),
                 item.chromium_renderer_limit, item.chromium_hardware_concurrency, item.chromium_device_memory,
                 item.browser_language, item.browser_timezone, item.browser_window_size,
                 item.chromium_screen, item.chromium_platform, item.chromium_webgl, int(item.chromium_canvas_noise), int(item.chromium_audio_noise), item.chromium_user_agent, item.preview_platform, item.preview_platform_version, item.preview_architecture,
                 item.canvas_readback, item.webgl_debug_info, item.hardware_reporting),
            )
            user_data_dir.mkdir(mode=0o700)
            cleanup.callback(user_data_dir.rmdir)
        cleanup.pop_all()
    return name


@app.post("/api/v1/import/profiles")
def import_profiles(payload: ImportRequest):
    if not payload.profiles:
        raise HTTPException(422, detail={"code": "NOTHING_TO_IMPORT", "message": "没有可导入的环境"})
    created = 0
    renamed = []
    skipped = []
    for index, raw in enumerate(payload.profiles, start=1):
        try:
            item = _read_import_profile(raw)
            name = _store_import_profile(item)
        except ValidationError as exc:
            fields = [".".join(map(str, err["loc"])) or "环境" for err in exc.errors()]
            reason = f"格式不正确的字段：{'、'.join(fields)}"
        except HTTPException as exc:
            reason = exc.detail["message"]
        except ValueError as exc:
            reason = str(exc)
        except (OSError, sqlite3.Error) as exc:
            reason = f"无法保存环境：{exc}"
        else:
            created += 1
            if name != item.name:
                renamed.append({"from": item.name, "to": name})
            continue
        label = raw.get("name") if isinstance(raw, dict) else None
        skipped.append({"row": index, "name": label if isinstance(label, str) else "", "reason": reason})

    db.log("profiles.import", None, {"created": created, "renamed": len(renamed), "skipped": len(skipped)})
    return {"data": {"created": created, "renamed": renamed, "skipped": skipped}}


@app.get("/api/v1/stats")
def stats():
    launcher.reap_stale()
    today_start = db.today_start_utc()
    with db.session() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM profiles").fetchone()["n"]
        running = conn.execute(
            "SELECT COUNT(*) AS n FROM profiles WHERE status='running'"
        ).fetchone()["n"]
        crashed = conn.execute(
            "SELECT COUNT(*) AS n FROM profiles WHERE status='crashed'"
        ).fetchone()["n"]
        today_opened = db.count_launches_since(conn, today_start)
        opened = conn.execute(
            "SELECT COUNT(*) AS n FROM profiles WHERE last_opened_at IS NOT NULL"
        ).fetchone()["n"]
        proxy_rows = conn.execute(
            "SELECT status, COUNT(*) AS n FROM proxies GROUP BY status"
        ).fetchall()
        groups = conn.execute("SELECT COUNT(*) AS n FROM groups").fetchone()["n"]
        tags = conn.execute(
            "SELECT COUNT(DISTINCT value) AS n FROM profiles, json_each(profiles.tags)"
        ).fetchone()["n"]
    proxy_stats = {"ok": 0, "slow": 0, "failed": 0, "unchecked": 0}
    for row in proxy_rows:
        if row["status"] in proxy_stats:
            proxy_stats[row["status"]] = row["n"]
    proxy_total = sum(proxy_stats.values())
    return {
        "data": {
            "profiles_total": total,
            "profiles_running": running,
            "profiles_crashed": crashed,
            "profiles_opened": opened,
            "today_opened": today_opened,
            "max_concurrent": db.get_setting("max_concurrent", 10),
            "profile_limit": db.get_setting("profile_limit", 200),
            "daily_open_limit": db.get_setting("daily_open_limit", 20000),
            "groups_total": groups,
            "tags_total": tags,
            "proxies_total": proxy_total,
            "proxies_ok": proxy_stats["ok"] + proxy_stats["slow"],
            "proxies_failed": proxy_stats["failed"],
        }
    }


def _host_os_label() -> str:
    return host_platform.host_os_label()


def _chromium_policy_support(capabilities: frozenset[str]) -> dict[str, bool]:
    return {
        "supports_media_capture_policy": chromium_native.MEDIA_CAPTURE_CAPABILITY in capabilities,
        "supports_geolocation_policy": chromium_native.GEOLOCATION_CAPABILITY in capabilities,
        "supports_geolocation_spoof_policy": chromium_native.GEOLOCATION_SPOOF_CAPABILITY in capabilities,
        "supports_webrtc_ip_policy": chromium_native.WEBRTC_IP_CAPABILITY in capabilities,
        "supports_webgl_debug_info_policy": chromium_native.WEBGL_DEBUG_INFO_CAPABILITY in capabilities,
        "supports_hardware_reporting_policy": chromium_native.HARDWARE_REPORTING_CAPABILITY in capabilities,
        "supports_canvas_readback_policy": chromium_native.CANVAS_READBACK_CAPABILITY in capabilities,
        "supports_canvas_noise_policy": chromium_native.CANVAS_NOISE_CAPABILITY in capabilities,
        "supports_audio_noise_policy": chromium_native.AUDIO_NOISE_CAPABILITY in capabilities,
    }


@app.get("/api/v1/engine")
def engine():
    """Report installed Moltskin Chromium builds and supported capabilities."""
    builds, chromium_version, problem = chromium_native.build_catalog()
    installed_versions = [
        {"version": build.version, **_chromium_policy_support(build.capabilities)}
        for build in builds.values()
    ]
    default_capabilities = builds[chromium_version].capabilities if chromium_version else frozenset()
    return {
        "data": {
            "dashboard_startup_available": config.OPEN_MANAGER,
            "chromium": {
                "available": bool(builds),
                "version": chromium_version,
                "message": problem,
                "installed_versions": installed_versions,
                "supports_custom_user_agent": True,
                "supports_session_workbench": True,
                "preview_platforms": config.PREVIEW_PLATFORMS,
                "preview_architectures": config.PREVIEW_ARCHITECTURES,
                "chromium_js_heap_limits": config.CHROMIUM_JS_HEAP_LIMITS,
                "chromium_renderer_limits": config.CHROMIUM_RENDERER_LIMITS,
                "chromium_hardware_concurrency_values": config.CHROMIUM_HARDWARE_CONCURRENCY_VALUES,
                "chromium_device_memory_values": config.CHROMIUM_DEVICE_MEMORY_VALUES,
                "browser_languages": config.CHROMIUM_BROWSER_LANGUAGES,
                "host_os": _host_os_label(),
                "host_arch": host_platform.host_arch(),
                "browser_timezones": config.CHROMIUM_BROWSER_TIMEZONES,
                "browser_window_sizes": config.CHROMIUM_BROWSER_WINDOW_SIZES,
                "chromium_screen_presets": config.CHROMIUM_SCREEN_PRESETS,
                "chromium_platform_presets": config.CHROMIUM_PLATFORM_PRESETS,
                "chromium_webgl_presets": config.CHROMIUM_WEBGL_PRESETS,
                **_chromium_policy_support(default_capabilities),
            },
        }
    }


@app.get("/api/v1/settings")
def get_settings():
    with db.session() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    data = {
        row["key"]: json.loads(row["value"])
        for row in rows
        if row["key"] != side_agent.SETTING_API_KEY and not row["key"].startswith("agent_")
    }
    data["data_dir"] = str(config.DATA_DIR)
    return {"data": data}


@app.put("/api/v1/settings")
def put_settings(payload: dict[str, Any]):
    allowed = set(config.DEFAULTS)
    for key, value in payload.items():
        if key in allowed:
            db.set_setting(key, value)
    return get_settings()


# ---------------------------------------------------------------------------
# 环境
# ---------------------------------------------------------------------------


@app.get("/api/v1/profiles")
def list_profiles(q: str = "", status: str = "", group_id: str = "",
                  tag: str = "", opened: str = "", field: str = "all",
                  op: str = "contains", sort: str = "last_opened", order: str = "desc",
                  page: int = 1, page_size: int = 50):
    """环境列表：支持关键词 + 字段/运算符、分组、标签、打开状态、排序与分页。"""
    launcher.reap_stale()
    where, params = [], []

    if q:
        like = f"%{q}%"
        if op == "equals":
            expr = "= ?"
            operand = q
        elif op == "not_contains":
            expr = "NOT LIKE ?"
            operand = like
        else:
            expr = "LIKE ?"
            operand = like
        if field == "name":
            where.append(f"p.name {expr}")
            params.append(operand)
        elif field == "remark":
            where.append(f"p.remark {expr}")
            params.append(operand)
        elif field == "proxy":
            where.append(f"COALESCE(px.exit_ip,'') {expr}")
            params.append(operand)
        elif field == "group":
            where.append(f"COALESCE(g.name,'') {expr}")
            params.append(operand)
        else:
            where.append(
                f"(p.name {expr} OR p.remark {expr} OR COALESCE(px.exit_ip,'') {expr} "
                f"OR COALESCE(g.name,'') {expr})"
            )
            params += [operand] * 4

    if status == "opened":
        where.append("p.last_opened_at IS NOT NULL")
    elif status == "unopened":
        where.append("p.last_opened_at IS NULL")
    elif status == "stopped":
        where.append("p.status <> 'running'")
    elif status:
        where.append("p.status = ?")
        params.append(status)

    if group_id == "__none__":
        where.append("p.group_id IS NULL")
    elif group_id:
        where.append("p.group_id = ?")
        params.append(group_id)

    if tag:
        where.append("EXISTS (SELECT 1 FROM json_each(p.tags) WHERE value = ?)")
        params.append(tag)

    clause = (" WHERE " + " AND ".join(where)) if where else ""
    offset = max(page - 1, 0) * page_size

    sort_map = {
        "seq": "p.created_at",
        "name": "p.name",
        "group": "COALESCE(g.name,'')",
        "proxy": "COALESCE(px.exit_ip,'')",
        "status": "p.status",
        "created_at": "p.created_at",
        "last_opened": "COALESCE(p.last_opened_at, p.created_at)",
        "open_count": "COALESCE(p.open_count, 0)",
    }
    order_sql = "DESC" if str(order).lower() != "asc" else "ASC"
    sort_sql = sort_map.get(sort, sort_map["last_opened"])
    if sort == "status":
        sort_sql = "(p.status = 'running')"

    with db.session() as conn:
        total = conn.execute(
            "SELECT COUNT(*) AS n FROM profiles p "
            "LEFT JOIN groups g ON g.id = p.group_id "
            "LEFT JOIN proxies px ON px.id = p.proxy_id" + clause,
            params,
        ).fetchone()["n"]
        rows = conn.execute(
            profile_query() + clause +
            f" ORDER BY {sort_sql} {order_sql}, p.name ASC LIMIT ? OFFSET ?",
            (*params, page_size, offset),
        ).fetchall()

    return {
        "data": {
            "items": [serialize_profile(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }
    }


def _draft_cutoff() -> str:
    return (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()


@app.post("/api/v1/profile-preset-preview")
def preview_profile_preset(payload: PresetPreviewRequest):
    resolved_os = chromium_presets.resolve_os_family(payload.os)
    key = (str(payload.draft_id), resolved_os)
    with db.session() as conn:
        conn.execute("DELETE FROM profile_preset_drafts WHERE created_at < ?", (_draft_cutoff(),))
        row = conn.execute("SELECT preset FROM profile_preset_drafts WHERE id=? AND os=?", key).fetchone()
        if row:
            preset = json.loads(row["preset"])
        else:
            preset = chromium_presets.generate_chromium_preset(
                resolved_os, chromium_version=payload.chromium_version
            )
            conn.execute(
                "INSERT INTO profile_preset_drafts(id, os, preset, created_at) VALUES (?, ?, ?, ?)",
                (*key, json.dumps(preset, ensure_ascii=False), db.now()),
            )
    return {
        "data": {
            "draft_id": key[0],
            "preset": preset,
            "preview": _preview_from_fields(preset),
        }
    }


@app.post("/api/v1/chromium/fingerprint-preset")
def create_chromium_fingerprint_preset(payload: ChromiumPresetRequest = Body(default_factory=ChromiumPresetRequest)):
    px_country = ""
    px_timezone = ""
    if payload.proxy_id:
        with db.session() as conn:
            p_geo = conn.execute("SELECT country, timezone FROM proxies WHERE id=?", (payload.proxy_id,)).fetchone()
        if p_geo is not None:
            px_country = p_geo["country"] or ""
            px_timezone = p_geo["timezone"] or ""
    try:
        preset = chromium_presets.generate_chromium_preset(
            payload.os_family,
            chromium_version=payload.chromium_version,
            seed=payload.seed,
            proxy_country=px_country,
            proxy_timezone=px_timezone,
        )
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_PRESET_REQUEST", "message": str(exc)}) from exc
    return {"data": preset}


@app.post("/api/v1/profiles", status_code=201)
def create_profile(payload: NewProfile):
    if payload.startup_page == "custom" and not payload.startup_urls:
        raise HTTPException(422, detail={"code": "INVALID_STARTUP_URLS", "message": "自定义启动页模式请至少填写一个网址"})
    if "os" in payload.model_fields_set and payload.os != "native":
        raise HTTPException(422, detail={"code": "ENGINE_OPTIONS", "message": "Chromium 使用本机操作系统"})
    if payload.preset_draft_id and payload.fingerprint:
        raise HTTPException(422, detail={
            "code": "ENGINE_OPTIONS", "message": "预览配置不能与旧版 fingerprint 对象同时传入",
        })

    effective = payload
    limit = int(db.get_setting("profile_limit", 200) or 0)
    profile_id = new_id("pf")
    user_data_dir = config.PROFILES_DIR / profile_id
    ts = db.now()
    with ExitStack() as cleanup:
        with db.session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if payload.preset_draft_id:
                draft_id = str(payload.preset_draft_id)
                draft_row = conn.execute(
                    "SELECT preset FROM profile_preset_drafts WHERE id=? AND created_at>=? ORDER BY created_at DESC LIMIT 1",
                    (draft_id, _draft_cutoff()),
                ).fetchone()
                if draft_row is None:
                    raise HTTPException(409, detail={
                        "code": "PRESET_DRAFT_EXPIRED", "message": "这份预览已失效，请重新生成配置。",
                    })
                draft_bundle = json.loads(draft_row["preset"])
                preset_updates = {
                    k: draft_bundle[k]
                    for k in (
                        "chromium_platform",
                        "chromium_user_agent",
                        "chromium_webgl",
                        "chromium_screen",
                        "browser_window_size",
                        "chromium_hardware_concurrency",
                        "chromium_device_memory",
                        "chromium_canvas_noise",
                        "chromium_audio_noise",
                        "geolocation",
                        "webrtc_policy",
                    )
                    if k in draft_bundle and k not in payload.model_fields_set
                }
                effective = payload.model_copy(update=preset_updates)
                conn.execute("DELETE FROM profile_preset_drafts WHERE id=?", (draft_id,))

            _check_engine_options(effective.engine, effective.local_fonts, effective.fingerprint, effective)
            if effective.proxy_id:
                _check_chromium_proxy(conn, effective.proxy_id)
            if limit > 0 and conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] >= limit:
                raise HTTPException(409, detail={
                    "code": "PROFILE_LIMIT", "message": f"环境数量已达上限（{limit}），可在设置中调整",
                })
            try:
                raw_sp = effective.social_platforms if effective.social_platforms is not None else effective.social_platform
                norm_plat = social_accounts.normalize_platform(raw_sp)
                clean_totp = ""
                if effective.totp_secret and effective.totp_secret.strip():
                    social_accounts.parse_totp_input(effective.totp_secret)
                    clean_totp = encrypt(effective.totp_secret.strip()) or ""
            except (ValueError, social_accounts.TOTPError) as exc:
                raise HTTPException(422, detail={"code": "INVALID_SOCIAL_ACCOUNT", "message": str(exc)}) from exc
            enc_acc_pwd = encrypt(effective.account_password) or "" if effective.account_password else ""
            can_auto_webrtc_ip = True
            try:
                cat_builds, cat_def, _ = chromium_native.build_catalog()
                sel_build = cat_builds.get(effective.chromium_version or cat_def or "")
                if sel_build is not None and chromium_native.WEBRTC_IP_CAPABILITY not in sel_build.capabilities:
                    can_auto_webrtc_ip = False
            except Exception:  # noqa: BLE001
                pass
            effective_webrtc = (
                "proxy"
                if (effective.proxy_id and effective.webrtc_policy == "standard" and can_auto_webrtc_ip)
                else effective.webrtc_policy
            )
            has_manual_locale = bool((effective.browser_timezone or "").strip() or (effective.browser_language or "").strip())
            locale_auto_val = 0 if has_manual_locale else 1
            eff_lang = effective.browser_language
            eff_tz = effective.browser_timezone
            if effective.proxy_id:
                p_geo = conn.execute("SELECT timezone, country FROM proxies WHERE id=?", (effective.proxy_id,)).fetchone()
                if p_geo is not None:
                    px_tz = p_geo["timezone"] or ""
                    px_lang = geoip.locale_for_country(p_geo["country"]) or ""
                    if locale_auto_val == 1:
                        eff_tz = px_tz
                        eff_lang = px_lang
                    elif (not eff_tz or eff_tz == px_tz) and (not eff_lang or eff_lang == px_lang):
                        locale_auto_val = 1
            try:
                conn.execute(
                    "INSERT INTO profiles(id, name, group_id, proxy_id, tags, remark, os, "
                    "fingerprint, user_data_dir, headless, status, created_at, updated_at, "
                    "engine, chromium_version, local_fonts, media_capture, geolocation, "
                    "geolocation_latitude, geolocation_longitude, geolocation_accuracy, webrtc_policy, "
                    "startup_page, startup_urls, block_images, "
                    "social_platform, account_username, account_password, totp_secret, "
                    "chromium_js_heap_mb, chromium_mute_audio, chromium_renderer_limit, "
                    "chromium_hardware_concurrency, chromium_device_memory, "
                    "browser_language, browser_timezone, locale_auto, browser_window_size, chromium_screen, chromium_platform, chromium_webgl, chromium_canvas_noise, chromium_audio_noise, chromium_user_agent, "
                    "preview_platform, preview_platform_version, preview_architecture, canvas_readback, webgl_debug_info, hardware_reporting) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ready', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (profile_id, effective.name.strip(), effective.group_id or None, effective.proxy_id or None,
                     json.dumps(effective.tags, ensure_ascii=False), effective.remark,
                     "native",
                     "{}", str(user_data_dir), int(effective.headless),
                     ts, ts, "chromium", effective.chromium_version, effective.local_fonts, effective.media_capture, effective.geolocation,
                     effective.geolocation_latitude, effective.geolocation_longitude, float(effective.geolocation_accuracy or 0), effective_webrtc,
                     effective.startup_page, json.dumps(effective.startup_urls, ensure_ascii=False), int(effective.block_images),
                     norm_plat, (effective.account_username or "").strip(), enc_acc_pwd, clean_totp,
                     effective.chromium_js_heap_mb,
                     int(effective.chromium_mute_audio), effective.chromium_renderer_limit,
                     effective.chromium_hardware_concurrency, effective.chromium_device_memory,
                     eff_lang,
                     eff_tz, locale_auto_val, effective.browser_window_size, effective.chromium_screen, effective.chromium_platform, effective.chromium_webgl, int(effective.chromium_canvas_noise), int(effective.chromium_audio_noise), effective.chromium_user_agent,
                     effective.preview_platform, effective.preview_platform_version, effective.preview_architecture,
                     effective.canvas_readback, effective.webgl_debug_info, effective.hardware_reporting),
                )
            except sqlite3.IntegrityError as exc:
                raise HTTPException(409, detail={"code": "PROFILE_NAME_EXISTS", "message": "环境名称已存在"}) from exc
            user_data_dir.mkdir(mode=0o700)
            cleanup.callback(user_data_dir.rmdir)
        cleanup.pop_all()
    if effective.platform_credentials:
        try:
            secret_vault.sync_profile_platform_credentials(
                profile_id, effective.name.strip(), effective.platform_credentials
            )
        except (ValueError, social_accounts.TOTPError) as exc:
            raise HTTPException(422, detail={"code": "INVALID_SOCIAL_ACCOUNT", "message": str(exc)}) from exc
    db.log("profile.create", profile_id, {"name": effective.name})
    return {"data": serialize_profile(get_profile_row(profile_id))}


@app.get("/api/v1/profiles/{profile_id}")
def get_profile(profile_id: str):
    return {"data": serialize_profile(get_profile_row(profile_id))}


@app.patch("/api/v1/profiles/{profile_id}")
def update_profile(profile_id: str, payload: ProfileUpdate):
    row = get_profile_row(profile_id)
    provided = payload.model_dump(exclude_unset=True)
    if "engine" in provided and provided["engine"] != row["engine"]:
        raise HTTPException(409, detail={"code": "ENGINE_IMMUTABLE", "message": "环境创建后不能更换内核"})
    policy_fields = (
        "chromium_version", "media_capture", "geolocation", "geolocation_latitude",
        "geolocation_longitude", "geolocation_accuracy", "webrtc_policy",
        "webgl_debug_info", "canvas_readback", "hardware_reporting",
    )
    window = payload
    if provided.keys() & set(policy_fields):
        window = payload.model_copy(update={key: row[key] for key in policy_fields if key not in provided})
    effective_startup_page = provided.get("startup_page", row["startup_page"])
    effective_startup_urls = (
        provided["startup_urls"]
        if "startup_urls" in provided and provided["startup_urls"] is not None
        else json.loads(row["startup_urls"] or "[]")
    )
    if effective_startup_page == "custom" and not effective_startup_urls:
        raise HTTPException(422, detail={"code": "INVALID_STARTUP_URLS", "message": "自定义启动页模式请至少填写一个网址"})
    _check_engine_options(row["engine"], provided.get("local_fonts", row["local_fonts"]),
                          provided.get("fingerprint"), window)
    if "os" in provided and provided["os"] != "native":
        raise HTTPException(422, detail={"code": "ENGINE_OPTIONS", "message": "Chromium 使用本机操作系统"})
    fields: dict[str, Any] = {}
    runtime_fields = ("chromium_version", "chromium_user_agent", "chromium_js_heap_mb", "chromium_mute_audio", "chromium_renderer_limit",
                      "chromium_hardware_concurrency", "chromium_device_memory",
                      "local_fonts", "media_capture", "geolocation", "geolocation_latitude", "geolocation_longitude", "geolocation_accuracy", "webrtc_policy",
                      "canvas_readback", "webgl_debug_info", "hardware_reporting",
                      "browser_language", "browser_timezone", "browser_window_size", "chromium_screen", "chromium_platform", "chromium_webgl",
                      "chromium_canvas_noise", "chromium_audio_noise",
                      "preview_platform", "preview_platform_version", "preview_architecture")
    for key in runtime_fields:
        if key in provided and provided[key] != row[key]:
            fields[key] = provided[key]
    for key in ("name", "group_id", "proxy_id", "remark", "os", "headless", "startup_page", "block_images"):
        if key in provided:
            value = provided[key]
            if key in ("group_id", "proxy_id") and value == "":
                value = None
            fields[key] = value
    if fields.get("proxy_id") and "webrtc_policy" not in provided and row["webrtc_policy"] == "standard":
        fields["webrtc_policy"] = "proxy"
    row_locale_auto = int(row["locale_auto"]) if "locale_auto" in row.keys() and row["locale_auto"] is not None else 1
    if "browser_timezone" in fields or "browser_language" in fields:
        next_tz = fields.get("browser_timezone", row["browser_timezone"]) or ""
        next_lang = fields.get("browser_language", row["browser_language"]) or ""
        fields["locale_auto"] = 1 if (not next_tz and not next_lang) else 0
    elif "proxy_id" in fields and fields["proxy_id"] != row["proxy_id"] and row_locale_auto == 1:
        if fields["proxy_id"]:
            with db.session() as conn:
                p_geo = conn.execute("SELECT timezone, country FROM proxies WHERE id=?", (fields["proxy_id"],)).fetchone()
            if p_geo is not None:
                fields["browser_timezone"] = p_geo["timezone"] or ""
                fields["browser_language"] = geoip.locale_for_country(p_geo["country"]) or ""
        else:
            fields["browser_timezone"] = ""
            fields["browser_language"] = ""
    if ("social_platforms" in provided and provided["social_platforms"] is not None) or (
        "social_platform" in provided and provided["social_platform"] is not None
    ):
        try:
            raw_sp = provided["social_platforms"] if provided.get("social_platforms") is not None else provided["social_platform"]
            fields["social_platform"] = social_accounts.normalize_platform(raw_sp)
        except ValueError as exc:
            raise HTTPException(422, detail={"code": "INVALID_SOCIAL_ACCOUNT", "message": str(exc)}) from exc
    if "account_username" in provided and provided["account_username"] is not None:
        fields["account_username"] = provided["account_username"].strip()
    if "account_password" in provided and provided["account_password"] is not None:
        raw_pwd = provided["account_password"]
        fields["account_password"] = (encrypt(raw_pwd) or "") if raw_pwd else ""
    if "totp_secret" in provided and provided["totp_secret"] is not None:
        raw_totp = provided["totp_secret"].strip()
        if raw_totp:
            try:
                social_accounts.parse_totp_input(raw_totp)
            except social_accounts.TOTPError as exc:
                raise HTTPException(422, detail={"code": "INVALID_TOTP_SECRET", "message": str(exc)}) from exc
            fields["totp_secret"] = encrypt(raw_totp) or ""
        else:
            fields["totp_secret"] = ""
    if "startup_urls" in provided and payload.startup_urls is not None:
        fields["startup_urls"] = json.dumps(payload.startup_urls, ensure_ascii=False)
    if "tags" in provided and payload.tags is not None:
        fields["tags"] = json.dumps(payload.tags, ensure_ascii=False)
    if payload.fingerprint is not None:
        if row["status"] == "running":
            raise HTTPException(
                409, detail={"code": "PROFILE_RUNNING", "message": "运行中的环境不能修改指纹"}
            )
        fields["fingerprint"] = json.dumps(payload.fingerprint, ensure_ascii=False)
    has_plat_creds = "platform_credentials" in provided and payload.platform_credentials is not None
    if has_plat_creds:
        try:
            for item in payload.platform_credentials or []:
                if isinstance(item, dict) and str(item.get("totp_secret") or "").strip():
                    social_accounts.parse_totp_input(str(item["totp_secret"]))
        except (ValueError, social_accounts.TOTPError) as exc:
            raise HTTPException(422, detail={"code": "INVALID_TOTP_SECRET", "message": str(exc)}) from exc

    if not fields and not has_plat_creds:
        return {"data": serialize_profile(row)}

    if fields:
        fields["updated_at"] = db.now()
        assignments = ", ".join(f"{key}=?" for key in fields)
        try:
            with db.session() as conn:
                conn.execute("BEGIN IMMEDIATE")
                needs_stopped_profile = bool(fields.keys() & set(runtime_fields))
                if "proxy_id" in fields:
                    if fields["proxy_id"]:
                        _check_chromium_proxy(conn, fields["proxy_id"])
                    current = conn.execute("SELECT proxy_id FROM profiles WHERE id=?", (profile_id,)).fetchone()
                    if current and current["proxy_id"] != fields["proxy_id"]:
                        needs_stopped_profile = True
                if needs_stopped_profile and launcher._active_session(conn, profile_id):
                    raise HTTPException(409, detail={"code": "PROFILE_RUNNING", "message": "请先关闭环境再修改内核设置"})
                where = "id=?"
                expected = [profile_id]
                if fields.keys() & set(policy_fields):
                    for key in policy_fields:
                        if row[key] is None:
                            where += f" AND {key} IS NULL"
                        else:
                            where += f" AND {key}=?"
                            expected.append(row[key])
                if conn.execute(f"UPDATE profiles SET {assignments} WHERE {where}",
                                (*fields.values(), *expected)).rowcount == 0:
                    raise HTTPException(409, detail={"code": "PROFILE_CHANGED", "message": "环境设置已变更，请刷新后重试。"})
        except sqlite3.IntegrityError:
            raise HTTPException(409, detail={"code": "PROFILE_NAME_EXISTS", "message": "环境名称已存在"})

    if has_plat_creds:
        eff_name = str(fields.get("name") or row["name"]).strip()
        secret_vault.sync_profile_platform_credentials(
            profile_id, eff_name, payload.platform_credentials or []
        )
    db.log("profile.update", profile_id, {"fields": list(fields) + (["platform_credentials"] if has_plat_creds else [])})
    return {"data": serialize_profile(get_profile_row(profile_id))}


@app.post("/api/v1/profiles/{profile_id}/randomize-chromium")
def randomize_chromium_profile(
    profile_id: str,
    payload: ChromiumPresetRequest = Body(default_factory=ChromiumPresetRequest),
):
    row = get_profile_row(profile_id)
    px_country = ""
    px_timezone = ""
    bound_proxy_id = payload.proxy_id or row["proxy_id"]
    if bound_proxy_id:
        with db.session() as conn:
            p_geo = conn.execute("SELECT country, timezone FROM proxies WHERE id=?", (bound_proxy_id,)).fetchone()
        if p_geo is not None:
            px_country = p_geo["country"] or ""
            px_timezone = p_geo["timezone"] or ""
    try:
        preset = chromium_presets.generate_chromium_preset(
            payload.os_family,
            chromium_version=row["chromium_version"],
            seed=payload.seed,
            proxy_country=px_country,
            proxy_timezone=px_timezone,
        )
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_PRESET_REQUEST", "message": str(exc)}) from exc
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if row["status"] == "running" or launcher._active_session(conn, profile_id):
            raise HTTPException(409, detail={"code": "PROFILE_RUNNING", "message": "请先关闭环境再重新生成画像"})
        next_locale_auto = 1 if (px_country or px_timezone) else 0
        conn.execute(
            "UPDATE profiles SET chromium_platform=?, chromium_user_agent=?, chromium_webgl=?, "
            "chromium_screen=?, browser_window_size=?, browser_language=?, browser_timezone=?, locale_auto=?, "
            "chromium_hardware_concurrency=?, chromium_device_memory=?, chromium_canvas_noise=?, "
            "chromium_audio_noise=?, geolocation=?, webrtc_policy=?, updated_at=? WHERE id=?",
            (
                preset["chromium_platform"],
                preset["chromium_user_agent"],
                preset["chromium_webgl"],
                preset["chromium_screen"],
                preset["browser_window_size"],
                preset["browser_language"],
                preset["browser_timezone"],
                next_locale_auto,
                preset["chromium_hardware_concurrency"],
                preset["chromium_device_memory"],
                int(preset["chromium_canvas_noise"]),
                int(preset["chromium_audio_noise"]),
                preset["geolocation"],
                preset["webrtc_policy"],
                db.now(),
                profile_id,
            ),
        )
    db.log("profile.randomize_chromium", profile_id, {"template": preset["template_label"]})
    return {"data": serialize_profile(get_profile_row(profile_id))}


@app.post("/api/v1/profiles/{profile_id}/reset-fingerprint")
def reset_fingerprint(
    profile_id: str,
    payload: ChromiumPresetRequest = Body(default_factory=ChromiumPresetRequest),
):
    """重新生成 Moltskin Chromium 自洽指纹画像（Cookie 与登录态保留）。"""
    return randomize_chromium_profile(profile_id, payload)


@app.get("/api/v1/trash/profiles")
def list_trashed_profiles():
    return {"data": recycle.list_profiles()}


@app.post("/api/v1/profiles/{profile_id}/trash")
def trash_profile(profile_id: str):
    return {"data": recycle.archive(profile_id)}


@app.post("/api/v1/trash/profiles/{profile_id}/restore")
def restore_trashed_profile(profile_id: str):
    recycle.restore(profile_id)
    return {"data": serialize_profile(get_profile_row(profile_id))}


@app.delete("/api/v1/trash/profiles/{profile_id}")
def purge_trashed_profile(profile_id: str):
    recycle.purge(profile_id)
    return {"data": {"id": profile_id, "deleted": True}}


@app.delete("/api/v1/profiles/{profile_id}")
def delete_profile(profile_id: str, delete_data: bool = False):
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        directory = recycle.remove_profile_record(conn, profile_id, delete_data)
    if directory is not None:
        shutil.rmtree(directory, ignore_errors=True)
    db.log("profile.delete", profile_id, {"delete_data": delete_data})
    return {"data": {"id": profile_id, "deleted": True}}


@app.post("/api/v1/profiles/{profile_id}/duplicate")
def duplicate_profile(profile_id: str):
    new_profile_id = new_id("pf")
    user_data_dir = config.PROFILES_DIR / new_profile_id
    ts = db.now()
    with ExitStack() as cleanup:
        with db.session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
            if row is None:
                raise HTTPException(404, detail={"code": "PROFILE_NOT_FOUND", "message": "环境不存在"})
            name = db.available_profile_name(conn, row["name"], " 副本")
            conn.execute(
                "INSERT INTO profiles(id, name, group_id, proxy_id, tags, remark, os, "
                "fingerprint, user_data_dir, headless, status, created_at, updated_at, engine, chromium_version, local_fonts, media_capture, "
                "geolocation, geolocation_latitude, geolocation_longitude, geolocation_accuracy, webrtc_policy, "
                "startup_page, startup_urls, block_images, chromium_js_heap_mb, chromium_mute_audio, chromium_renderer_limit, "
                "chromium_hardware_concurrency, chromium_device_memory, "
                "browser_language, browser_timezone, browser_window_size, chromium_screen, chromium_platform, chromium_webgl, chromium_canvas_noise, chromium_audio_noise, chromium_user_agent, "
                "preview_platform, preview_platform_version, preview_architecture, canvas_readback, webgl_debug_info, hardware_reporting) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ready', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (new_profile_id, name, row["group_id"], row["proxy_id"], row["tags"], row["remark"], "native",
                 "{}", str(user_data_dir), row["headless"], ts, ts,
                 "chromium", row["chromium_version"], row["local_fonts"], row["media_capture"], row["geolocation"],
                 row["geolocation_latitude"], row["geolocation_longitude"], row["geolocation_accuracy"], row["webrtc_policy"],
                 row["startup_page"], row["startup_urls"], row["block_images"], row["chromium_js_heap_mb"], row["chromium_mute_audio"],
                 row["chromium_renderer_limit"], row["chromium_hardware_concurrency"], row["chromium_device_memory"],
                 row["browser_language"], row["browser_timezone"], row["browser_window_size"],
                 row["chromium_screen"], row["chromium_platform"], row["chromium_webgl"], row["chromium_canvas_noise"], row["chromium_audio_noise"], row["chromium_user_agent"], row["preview_platform"], row["preview_platform_version"], row["preview_architecture"],
                 row["canvas_readback"], row["webgl_debug_info"], row["hardware_reporting"]),
            )
            user_data_dir.mkdir(mode=0o700)
            cleanup.callback(user_data_dir.rmdir)
        cleanup.pop_all()
    db.log("profile.duplicate", new_profile_id, {"from": profile_id})
    return {"data": serialize_profile(get_profile_row(new_profile_id))}


@app.post("/api/v1/profiles/batch")
def batch_profiles(payload: BatchRequest):
    if len(payload.ids) > 500:
        raise HTTPException(422, detail={"code": "BATCH_TOO_LARGE", "message": "一次最多操作 500 个环境"})
    action = payload.action
    if action not in ("launch", "stop", "delete", "trash", "move", "tag"):
        raise HTTPException(422, detail={"code": "INVALID_ACTION", "message": "不支持的操作"})

    results: list[dict[str, Any]] = []

    if action == "launch":
        workers = max(1, int(db.get_setting("batch_concurrency", 5)))

        def run(profile_id: str) -> dict[str, Any]:
            try:
                launcher.launch(profile_id)
                return {"id": profile_id, "ok": True}
            except launcher.LaunchError as exc:
                return {"id": profile_id, "ok": False, "error": {"code": exc.code, "message": exc.message}}
            except Exception as exc:  # noqa: BLE001
                return {"id": profile_id, "ok": False, "error": {"code": "INTERNAL", "message": str(exc)}}

        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(run, payload.ids))

    elif action == "stop":
        for profile_id in payload.ids:
            with db.session() as conn:
                session = conn.execute(
                    "SELECT id FROM sessions WHERE profile_id=? AND state IN ('starting','running','stopping') "
                    "ORDER BY started_at DESC LIMIT 1",
                    (profile_id,),
                ).fetchone()
            if session is None:
                results.append({"id": profile_id, "ok": False,
                                "error": {"code": "NOT_RUNNING", "message": "该环境未在运行"}})
                continue
            try:
                launcher.stop(session["id"])
                results.append({"id": profile_id, "ok": True})
            except launcher.LaunchError as exc:
                results.append({"id": profile_id, "ok": False,
                                "error": {"code": exc.code, "message": exc.message}})

    elif action == "move":
        target_gid = (payload.group_id or "").strip() or None
        with db.session() as conn:
            if target_gid and not conn.execute("SELECT 1 FROM groups WHERE id=?", (target_gid,)).fetchone():
                raise HTTPException(404, detail={"code": "GROUP_NOT_FOUND", "message": "目标分组不存在"})
            for profile_id in payload.ids:
                conn.execute(
                    "UPDATE profiles SET group_id=?, updated_at=? WHERE id=?",
                    (target_gid, db.now(), profile_id),
                )
                results.append({"id": profile_id, "ok": True})

    elif action == "tag":
        with db.session() as conn:
            for profile_id in payload.ids:
                conn.execute(
                    "UPDATE profiles SET tags=?, updated_at=? WHERE id=?",
                    (json.dumps(payload.tags or [], ensure_ascii=False), db.now(), profile_id),
                )
                results.append({"id": profile_id, "ok": True})

    elif action == "trash":
        for profile_id in payload.ids:
            try:
                recycle.archive(profile_id)
            except HTTPException as exc:
                results.append({"id": profile_id, "ok": False, "error": exc.detail})
            else:
                results.append({"id": profile_id, "ok": True})

    elif action == "delete":
        with db.session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            for profile_id in payload.ids:
                try:
                    directory = recycle.remove_profile_record(conn, profile_id, payload.delete_data)
                except HTTPException as exc:
                    results.append({"id": profile_id, "ok": False, "error": exc.detail})
                else:
                    if directory is not None:
                        shutil.rmtree(directory, ignore_errors=True)
                    results.append({"id": profile_id, "ok": True})

    db.log("profiles.batch", None, {"action": action, "count": len(payload.ids), "ok": sum(1 for r in results if r["ok"])})
    return {"data": {"results": results, "ok": sum(1 for r in results if r["ok"]), "failed": sum(1 for r in results if not r["ok"])}}


@app.post("/api/v1/profiles/{profile_id}/launch")
def launch_profile(profile_id: str, payload: dict[str, Any] | None = Body(default=None)):
    get_profile_row(profile_id)
    background = bool((payload or {}).get("background", False))
    try:
        result = launcher.launch(profile_id, background=background)
    except launcher.LaunchError as exc:
        raise_launch_error(exc)
    return {"data": result}


@app.post("/api/v1/profiles/{profile_id}/stop")
def stop_profile(profile_id: str):
    with db.session() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE profile_id=? AND state IN ('starting','running','stopping') "
            "ORDER BY started_at DESC LIMIT 1",
            (profile_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(409, detail={"code": "NOT_RUNNING", "message": "该环境未在运行"})
    live_view.live_manager.stop(profile_id)
    try:
        result = launcher.stop(row["id"])
    except launcher.LaunchError as exc:
        raise_launch_error(exc)
    return {"data": result}


@app.get("/api/v1/profiles/{profile_id}/status")
def profile_status(profile_id: str):
    try:
        return {"data": launcher.status(profile_id)}
    except launcher.LaunchError as exc:
        raise_launch_error(exc)


def _ua_os(user_agent: str) -> str | None:
    ua = user_agent or ""
    if "Windows" in ua:
        return "windows"
    if "Macintosh" in ua or "Mac OS X" in ua:
        return "macos"
    if "Linux" in ua or "X11" in ua:
        return "linux"
    return None


def _runtime_checks(preview: dict, values: dict) -> list[dict]:
    fields = (
        ("user_agent", "User-Agent"), ("platform", "平台"), ("hardware_concurrency", "CPU 核数"),
        ("screen", "屏幕尺寸"), ("color_depth", "色深"), ("webgl_vendor", "WebGL 厂商"),
        ("webgl_renderer", "WebGL 渲染器"),
    )
    checks = []
    for key, name in fields:
        expected, observed = preview.get(key), values.get(key)
        if expected in (None, "") or observed in (None, ""):
            status, ok = "unverified", None
        elif str(expected) == str(observed):
            status, ok = "match", True
        else:
            status, ok = "mismatch", False
        checks.append({
            "name": name, "source": "runtime", "status": status, "ok": ok,
            "expected": expected, "observed": observed,
            "detail": f"预设 {expected if expected not in (None, '') else '—'} / "
                      f"实测 {observed if observed not in (None, '') else '未取得'}",
        })
    return checks


@app.post("/api/v1/profiles/{profile_id}/verify")
def verify_profile(profile_id: str):
    row = get_profile_row(profile_id)
    preview = chromium_fingerprint_preview(row)
    sample = observation.read_current(row)
    if sample is None and row["status"] == "running" and row["last_session_id"]:
        try:
            profile_dir = config.stored_profile_directory(row["id"], row["user_data_dir"])
            sample = observation.capture_chromium(profile_dir, row, row["last_session_id"], timeout=3.0)
        except Exception:  # noqa: BLE001
            sample = None
    checks = _runtime_checks(preview or {}, sample["values"] if sample else {})
    warnings: list[str] = []

    if preview:
        if preview.get("user_agent"):
            ua_os = _ua_os(preview["user_agent"])
            ok = ua_os == preview["os"]
            checks.append({
                "name": "系统 / UA",
                "source": "configuration",
                "ok": ok,
                "detail": f"画像系统 {preview['os']}，UA 系统为 {ua_os or '未知'}",
            })
            if not ok:
                warnings.append("自定义 UA 与平台画像系统不一致")
        else:
            checks.append({
                "name": "系统 / UA",
                "source": "configuration",
                "ok": True,
                "detail": f"画像系统 {preview['os']}（使用内核默认 UA）",
            })
    else:
        checks.append({"name": "指纹", "source": "configuration", "ok": False, "detail": "尚未配置自洽指纹画像"})
        warnings.append("尚未配置自洽指纹画像")

    proxy_result = None
    if not row["proxy_id"]:
        checks.append({"name": "代理", "source": "configuration", "ok": False, "detail": "环境未绑定代理"})
        warnings.append("环境未绑定代理")
    else:
        with db.session() as conn:
            proxy = conn.execute("SELECT * FROM proxies WHERE id=?", (row["proxy_id"],)).fetchone()
        if proxy is None:
            checks.append({"name": "代理", "source": "configuration", "ok": False, "detail": "代理记录不存在"})
            warnings.append("绑定的代理不存在")
        else:
            proxy_result = proxy_checker.check_and_save(dict(proxy))
            ok = proxy_result["status"] not in ("failed", "mismatch")
            detail = (
                f"{proxy_result.get('exit_ip')} · {proxy_result.get('country') or '?'} · "
                f"{proxy_result.get('latency_ms') or '?'}ms"
                if ok else f"不可用：{proxy_result.get('error') or proxy_result['status']}"
            )
            checks.append({"name": "代理连通", "source": "proxy", "ok": ok, "detail": detail})
            if not ok:
                warnings.append(f"代理不可用：{proxy_result.get('error') or proxy_result['status']}")

            explicit_tz = row["browser_timezone"] or ""
            proxy_tz = proxy_result.get("timezone")
            if explicit_tz and proxy_tz and explicit_tz != proxy_tz:
                checks.append({"name": "时区", "source": "proxy", "ok": False,
                               "detail": f"手动 {explicit_tz} / 代理 {proxy_tz}"})
                warnings.append("手动设置的时区与代理出口不一致")
            elif proxy_tz:
                checks.append({"name": "时区", "source": "proxy", "ok": True, "detail": f"代理出口时区 {proxy_tz}"})

            if proxy_result.get("locale"):
                checks.append({"name": "国家 / 语言", "source": "proxy", "ok": True,
                               "detail": f"{proxy_result.get('country') or '?'} · {proxy_result['locale']}"})

    ok = all(bool(check["ok"]) for check in checks)
    return {
        "data": {
            "profile_id": profile_id,
            "ok": ok,
            "measured_at": sample["measured_at"] if sample else None,
            "checks": checks,
            "warnings": warnings,
            "preview": preview,
            "proxy": proxy_result,
        }
    }


@app.post("/api/v1/profiles/{profile_id}/self-test")
def self_test(profile_id: str):
    with recycle.reserve_profile(profile_id):
        row = get_profile_row(profile_id)
        if row["status"] == "running":
            raise HTTPException(409, detail={"code": "PROFILE_RUNNING", "message": "请先关闭环境再运行自检"})
        proxy = None
        if row["proxy_id"]:
            with db.session() as conn:
                proxy_row = conn.execute("SELECT * FROM proxies WHERE id=?", (row["proxy_id"],)).fetchone()
            proxy = dict(proxy_row) if proxy_row else None
        try:
            result = selftest.run(dict(row), proxy)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(500, detail={"code": "SELF_TEST_FAILED", "message": str(exc)})
        db.log("profile.selftest", profile_id, {"image": result["image"]})
        return {"data": {**result, "image_url": f"/selftest/{result['image']}"}}


@app.get("/selftest/{name}")
def selftest_file(name: str):
    if "/" in name or ".." in name:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "文件不存在"})
    path = config.SELFTEST_DIR / name
    if not path.is_file():
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": "文件不存在"})
    media = "image/png" if name.endswith(".png") else "application/json"
    return FileResponse(path, media_type=media)


# ---------------------------------------------------------------------------
# 分组
# ---------------------------------------------------------------------------


@app.get("/api/v1/groups")
def list_groups():
    with db.session() as conn:
        rows = conn.execute(
            "SELECT g.*, COUNT(p.id) AS profile_count FROM groups g "
            "LEFT JOIN profiles p ON p.group_id = g.id "
            "GROUP BY g.id ORDER BY g.sort_order, g.created_at"
        ).fetchall()
    return {"data": [dict(row) for row in rows]}


@app.post("/api/v1/groups", status_code=201)
def create_group(payload: GroupCreate):
    group_id = new_id("grp")
    ts = db.now()
    with db.session() as conn:
        conn.execute(
            "INSERT INTO groups(id, name, parent_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (group_id, payload.name, payload.parent_id, ts, ts),
        )
    db.log("group.create", group_id, {"name": payload.name})
    return {"data": {"id": group_id, "name": payload.name}}


@app.patch("/api/v1/groups/{group_id}")
def update_group(group_id: str, payload: GroupUpdate):
    fields = payload.model_dump(exclude_unset=True)
    if fields:
        fields["updated_at"] = db.now()
        assignments = ", ".join(f"{k}=?" for k in fields)
        with db.session() as conn:
            conn.execute(f"UPDATE groups SET {assignments} WHERE id=?", (*fields.values(), group_id))
    return {"data": {"id": group_id}}


@app.delete("/api/v1/groups/{group_id}")
def delete_group(group_id: str):
    with db.session() as conn:
        conn.execute("UPDATE profiles SET group_id=NULL WHERE group_id=?", (group_id,))
        conn.execute("DELETE FROM groups WHERE id=?", (group_id,))
    db.log("group.delete", group_id, {})
    return {"data": {"id": group_id, "deleted": True}}


@app.put("/api/v1/groups/{group_id}/members")
def set_group_members(group_id: str, payload: dict[str, Any]):
    raw_ids = payload.get("profile_ids")
    if not isinstance(raw_ids, list):
        raise HTTPException(422, detail={"code": "INVALID_PROFILE_IDS", "message": "profile_ids 须为数组"})
    clean_ids = list(dict.fromkeys(str(x).strip() for x in raw_ids if str(x).strip()))
    ts = db.now()
    with db.session() as conn:
        grp = conn.execute("SELECT id, name FROM groups WHERE id=?", (group_id,)).fetchone()
        if not grp:
            raise HTTPException(404, detail={"code": "GROUP_NOT_FOUND", "message": "分组不存在"})
        conn.execute(
            "UPDATE profiles SET group_id=NULL, updated_at=? WHERE group_id=?",
            (ts, group_id),
        )
        if clean_ids:
            placeholders = ",".join("?" for _ in clean_ids)
            conn.execute(
                f"UPDATE profiles SET group_id=?, updated_at=? WHERE id IN ({placeholders})",
                (group_id, ts, *clean_ids),
            )
        cnt = conn.execute("SELECT COUNT(*) AS c FROM profiles WHERE group_id=?", (group_id,)).fetchone()["c"]
    db.log("group.members", group_id, {"count": cnt})
    return {"data": {"id": group_id, "name": grp["name"], "profile_count": cnt}}


@app.get("/api/v1/tags")
def list_tags():
    """所有标签及使用次数，用于筛选项。"""
    with db.session() as conn:
        rows = conn.execute(
            "SELECT value AS tag, COUNT(*) AS count FROM profiles, json_each(profiles.tags) "
            "GROUP BY value ORDER BY count DESC, value ASC"
        ).fetchall()
    return {"data": [dict(row) for row in rows]}


# ---------------------------------------------------------------------------
# 代理
# ---------------------------------------------------------------------------


@app.get("/api/v1/proxies")
def list_proxies():
    with db.session() as conn:
        rows = conn.execute(
            "SELECT px.*, (SELECT COUNT(*) FROM profiles p WHERE p.proxy_id = px.id) AS used_by "
            "FROM proxies px ORDER BY px.created_at DESC"
        ).fetchall()
    data = []
    for row in rows:
        item = serialize_proxy(row)
        item["used_by"] = row["used_by"]
        data.append(item)
    return {"data": data}


@app.post("/api/v1/proxies", status_code=201)
def create_proxy(payload: ProxyCreate):
    if payload.protocol not in ("http", "https", "socks5"):
        raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": "协议必须是 http/https/socks5"})
    proxy_id = new_id("px")
    ts = db.now()
    with db.session() as conn:
        conn.execute(
            "INSERT INTO proxies(id, name, protocol, host, port, username, password, "
            "status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'unchecked', ?, ?)",
            (proxy_id, payload.name, payload.protocol, payload.host, payload.port,
             payload.username, encrypt(payload.password), ts, ts),
        )
    db.log("proxy.create", proxy_id, {"name": payload.name})
    return {"data": {"id": proxy_id, "name": payload.name, "status": "unchecked"}}


def _bulk_proxy_fields(item: Any) -> dict:
    if not isinstance(item, dict):
        raise ValueError("代理条目必须为对象")
    protocol = item.get("protocol", "http")
    if not isinstance(protocol, str) or protocol.lower() not in ("http", "https", "socks5"):
        raise ValueError("协议必须是 HTTP、HTTPS 或 SOCKS5")
    protocol = protocol.lower()
    host = normalize_host(item.get("host"))
    port = item.get("port")
    if isinstance(port, str) and re.fullmatch(r"[0-9]{1,5}", port.strip()):
        port = int(port.strip())
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("端口应为 1 至 65535 的整数")
    name, username, password = (item.get(k) for k in ("name", "username", "password"))
    for value in (name, username, password):
        if value is not None and (not isinstance(value, str) or re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]", value)):
            raise ValueError("名称或凭据含无效字符")
    if password and not username:
        raise ValueError("提供密码时需要填写用户名")
    if username and ":" in username and protocol != "socks5":
        raise ValueError("HTTP 代理用户名不能包含冒号")
    return {"name": name or f"{host}:{port}", "protocol": protocol, "host": host,
            "port": port, "username": username or None, "password": password or None}


@app.post("/api/v1/proxies/bulk")
def bulk_create_proxies(payload: Any = Body(default=None)):
    """Import up to 500 proxy rows and report individual failures without exposing credentials."""
    items = payload.get("proxies") if isinstance(payload, dict) else None
    if not isinstance(items, list) or not items:
        raise HTTPException(422, detail={"code": "INVALID_PAYLOAD", "message": "proxies 不能为空"})
    if len(items) > 500:
        raise HTTPException(422, detail={"code": "PROXY_BATCH_LIMIT", "message": "每次最多导入 500 条代理"})
    created, skipped = [], []
    ts = db.now()
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        existing = set()
        for row in conn.execute("SELECT protocol, host, port FROM proxies"):
            try:
                host = normalize_host(row["host"])
            except ValueError:
                continue
            existing.add((row["protocol"], host, row["port"]))
        for index, item in enumerate(items, start=1):
            line = item.get("line") if isinstance(item, dict) else None
            if type(line) is not int or line < 1:
                line = index
            try:
                values = _bulk_proxy_fields(item)
            except ValueError as exc:
                skipped.append({"line": line, "status": "invalid", "reason": str(exc)})
                continue
            key = (values["protocol"], values["host"], values["port"])
            if key in existing:
                skipped.append({"line": line, "status": "duplicate", "reason": "已存在"})
                continue
            proxy_id = new_id("px")
            conn.execute(
                "INSERT INTO proxies(id, name, protocol, host, port, username, password, "
                "status, created_at, updated_at) VALUES (:id, :name, :protocol, :host, :port, "
                ":username, :password, 'unchecked', :ts, :ts)",
                {**values, "id": proxy_id, "ts": ts,
                 "password": encrypt(values["password"])},
            )
            existing.add(key)
            created.append({"id": proxy_id, "name": values["name"], "line": line})
    if created:
        db.log("proxy.bulk_create", None, {"count": len(created)})
    return {"data": {"created": len(created), "items": created, "skipped": skipped}}


@app.patch("/api/v1/proxies/{proxy_id}")
def update_proxy(proxy_id: str, payload: ProxyUpdate):
    fields = payload.model_dump(exclude_unset=True)
    if "password" in fields:
        fields["password"] = encrypt(fields["password"])
    if fields:
        fields["updated_at"] = db.now()
        fields["status"] = "unchecked"
        assignments = ", ".join(f"{k}=?" for k in fields)
        with db.session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM proxies WHERE id=?", (proxy_id,)).fetchone()
            if row is None:
                raise HTTPException(404, detail={"code": "PROXY_NOT_FOUND", "message": "代理不存在"})
            endpoint_changed = any(k in fields and fields[k] != row[k] for k in
                                   ("host", "port", "protocol", "username", "password"))
            if endpoint_changed and _chromium_proxy_in_use(conn, proxy_id):
                try:
                    chromium_proxy_server({**dict(row), **fields})
                except ValueError as exc:
                    raise HTTPException(422, detail={"code": "INVALID_CHROMIUM_PROXY", "message": str(exc)}) from exc
                if conn.execute(
                    "SELECT 1 FROM profiles WHERE proxy_id=? AND status='running'",
                    (proxy_id,),
                ).fetchone():
                    raise HTTPException(409, detail={"code": "PROFILE_RUNNING", "message": "请先关闭使用此代理的浏览器窗口"})
            conn.execute(f"UPDATE proxies SET {assignments} WHERE id=?", (*fields.values(), proxy_id))
    return {"data": {"id": proxy_id}}


def _chromium_proxy_in_use(conn: sqlite3.Connection, proxy_id: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM profiles WHERE proxy_id=? UNION ALL "
        "SELECT 1 FROM trashed_profiles WHERE purge_started=0 "
        "AND json_extract(profile_json, '$.proxy_id')=? LIMIT 1", (proxy_id, proxy_id),
    ).fetchone() is not None


@app.delete("/api/v1/proxies/{proxy_id}")
def delete_proxy(proxy_id: str):
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if _chromium_proxy_in_use(conn, proxy_id):
            raise HTTPException(409, detail={
                "code": "PROXY_IN_USE", "message": "请先解绑使用此代理的环境。回收站内的环境可先恢复后解绑。",
            })
        conn.execute("UPDATE profiles SET proxy_id=NULL WHERE proxy_id=?", (proxy_id,))
        conn.execute("DELETE FROM proxies WHERE id=?", (proxy_id,))
    return {"data": {"id": proxy_id, "deleted": True}}


@app.post("/api/v1/proxies/{proxy_id}/check")
def check_proxy(proxy_id: str, channel: str | None = None):
    with db.session() as conn:
        row = conn.execute("SELECT * FROM proxies WHERE id=?", (proxy_id,)).fetchone()
    if row is None:
        raise HTTPException(404, detail={"code": "PROXY_NOT_FOUND", "message": "代理不存在"})
    result = proxy_checker.check_and_save(dict(row), channel=channel)
    db.log("proxy.check", proxy_id, {"status": result["status"]})
    return {"data": result}


@app.post("/api/v1/proxies/parse")
def parse_proxy_input(payload: ProxyParseRequest):
    try:
        parsed = proxy_parser.parse_proxy_text(payload.text)
    except proxy_parser.ProxyParseError as exc:
        raise HTTPException(422, detail={"code": "INVALID_PROXY_TEXT", "message": str(exc)}) from exc
    return {"data": parsed}


@app.post("/api/v1/proxies/test")
def test_proxy_endpoint(payload: ProxyTestRequest):
    if payload.text and payload.text.strip() and not payload.host:
        try:
            parsed = proxy_parser.parse_proxy_text(payload.text)
        except proxy_parser.ProxyParseError as exc:
            raise HTTPException(422, detail={"code": "INVALID_PROXY_TEXT", "message": str(exc)}) from exc
        protocol = parsed["protocol"]
        host = parsed["host"]
        port = parsed["port"]
        username = parsed["username"]
        password = parsed["password"]
    else:
        if not payload.host or not payload.port:
            raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": "请填写代理主机和端口"})
        protocol = (payload.protocol or "http").strip().lower()
        if protocol == "socks5h":
            protocol = "socks5"
        if protocol not in ("http", "https", "socks5"):
            raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": "协议必须是 http/https/socks5"})
        try:
            host = normalize_host(payload.host)
        except ValueError as exc:
            raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": str(exc)}) from exc
        port = int(payload.port)
        username = (payload.username or "").strip() or None
        password = payload.password if payload.password else None

    result = proxy_checker.check_proxy(
        protocol,
        host,
        port,
        username,
        encrypt(password) if password else None,
        channel=payload.channel,
    )
    return {"data": result}


@app.get("/api/v1/network/direct-ip")
def get_direct_ip(refresh: bool = False, channel: str = "ipinfo"):
    return {"data": proxy_checker.check_direct_ip(channel=channel, force_refresh=refresh)}


def _upsert_custom_proxy(
    conn: sqlite3.Connection,
    *,
    name: str | None,
    protocol: str,
    host: str,
    port: int,
    username: str | None,
    password: str | None,
) -> str:
    clean_proto = (protocol or "http").strip().lower()
    if clean_proto == "socks5h":
        clean_proto = "socks5"
    try:
        clean_host = normalize_host(host)
        chromium_proxy_server({"protocol": clean_proto, "host": clean_host, "port": int(port)})
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_CHROMIUM_PROXY", "message": str(exc)}) from exc

    clean_user = (username or "").strip() or None
    clean_pass = password if password else None
    if clean_pass and not clean_user:
        raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": "提供代理密码时必须填写用户名"})
    if clean_user and ":" in clean_user and clean_proto != "socks5":
        raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": "HTTP/HTTPS 代理用户名不能包含冒号"})

    # Reuse an existing proxy record if protocol + host + port + username + password match
    candidates = conn.execute(
        "SELECT * FROM proxies WHERE protocol=? AND LOWER(host)=? AND port=?",
        (clean_proto, clean_host.lower(), int(port)),
    ).fetchall()
    for row in candidates:
        row_user = row["username"] or None
        try:
            row_pass = decrypt(row["password"]) if row["password"] else None
        except ValueError:
            row_pass = None
        if row_user == clean_user and row_pass == clean_pass:
            if name and name.strip() and row["name"] == f"{clean_host}:{port}":
                conn.execute("UPDATE proxies SET name=?, updated_at=? WHERE id=?", (name.strip()[:80], db.now(), row["id"]))
            return row["id"]

    proxy_id = new_id("px")
    ts = db.now()
    final_name = (name or "").strip()[:80] or proxy_parser._build_smart_name("", clean_host, int(port), clean_user)
    conn.execute(
        "INSERT INTO proxies(id, name, protocol, host, port, username, password, status, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, 'unchecked', ?, ?)",
        (proxy_id, final_name, clean_proto, clean_host, int(port), clean_user, encrypt(clean_pass), ts, ts),
    )
    return proxy_id


@app.put("/api/v1/profiles/{profile_id}/proxy")
def assign_profile_proxy(profile_id: str, payload: ProfileProxyAssignRequest):
    check_res: dict[str, Any] | None = None
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        profile = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if profile is None:
            raise HTTPException(404, detail={"code": "PROFILE_NOT_FOUND", "message": "环境不存在"})
        if profile["status"] == "running" or launcher._active_session(conn, profile_id):
            raise HTTPException(409, detail={"code": "PROFILE_RUNNING", "message": "请先关闭该浏览器窗口再修改代理"})

        if payload.mode == "direct":
            target_proxy_id = None
        elif payload.mode == "pool":
            if not payload.proxy_id:
                target_proxy_id = None
            else:
                px = conn.execute("SELECT * FROM proxies WHERE id=?", (payload.proxy_id,)).fetchone()
                if px is None:
                    raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": "所选代理不存在"})
                try:
                    chromium_proxy_server(px)
                except ValueError as exc:
                    raise HTTPException(422, detail={"code": "INVALID_CHROMIUM_PROXY", "message": str(exc)}) from exc
                target_proxy_id = payload.proxy_id
        else:
            if payload.text and payload.text.strip() and not payload.host:
                try:
                    parsed = proxy_parser.parse_proxy_text(payload.text)
                except proxy_parser.ProxyParseError as exc:
                    raise HTTPException(422, detail={"code": "INVALID_PROXY_TEXT", "message": str(exc)}) from exc
                target_proxy_id = _upsert_custom_proxy(
                    conn,
                    name=payload.name or parsed["name"],
                    protocol=parsed["protocol"],
                    host=parsed["host"],
                    port=parsed["port"],
                    username=parsed["username"],
                    password=parsed["password"],
                )
            else:
                if not payload.host or not payload.port:
                    raise HTTPException(422, detail={"code": "INVALID_PROXY", "message": "请填写代理主机和端口"})
                target_proxy_id = _upsert_custom_proxy(
                    conn,
                    name=payload.name,
                    protocol=payload.protocol,
                    host=payload.host,
                    port=int(payload.port),
                    username=payload.username,
                    password=payload.password,
                )

        conn.execute(
            "UPDATE profiles SET proxy_id=?, updated_at=? WHERE id=?",
            (target_proxy_id, db.now(), profile_id),
        )

    if target_proxy_id and payload.auto_check:
        with db.session() as conn:
            px_row = conn.execute("SELECT * FROM proxies WHERE id=?", (target_proxy_id,)).fetchone()
        if px_row is not None and (payload.mode == "custom" or px_row["status"] == "unchecked"):
            check_res = proxy_checker.check_and_save(dict(px_row), channel=payload.channel)

    db.log("profile.proxy_assign", profile_id, {"mode": payload.mode, "proxy_id": target_proxy_id})
    updated = get_profile_row(profile_id)
    return {"data": {"profile": serialize_profile(updated), "check": check_res}}


@app.post("/api/v1/profiles/{profile_id}/align-proxy")
def align_profile_proxy(profile_id: str):
    with db.session() as conn:
        profile = conn.execute("SELECT * FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if profile is None:
            raise HTTPException(404, detail={"code": "PROFILE_NOT_FOUND", "message": "环境不存在"})
        if not profile["proxy_id"]:
            raise HTTPException(422, detail={"code": "NO_PROXY", "message": "环境未绑定代理"})
        proxy = conn.execute("SELECT * FROM proxies WHERE id=?", (profile["proxy_id"],)).fetchone()
    if proxy is None:
        raise HTTPException(422, detail={"code": "PROXY_FAILED", "message": "绑定的代理不存在"})
    result = proxy_checker.check_and_save(dict(proxy))
    if result["status"] in ("failed", "mismatch"):
        raise HTTPException(422, detail={
            "code": "PROXY_UNAVAILABLE",
            "message": result.get("error") or "代理不可用",
        })
    timezone_val = result.get("timezone") or ""
    language = geoip.locale_for_country(result.get("country"), result.get("locale"))
    if not timezone_val or not language:
        raise HTTPException(422, detail={
            "code": "GEOIP_UNAVAILABLE",
            "message": "代理出口地区缺少可用的时区或语言",
        })
    with db.session() as conn:
        conn.execute(
            "UPDATE profiles SET browser_timezone=?, browser_language=?, locale_auto=1, updated_at=? WHERE id=?",
            (timezone_val, language, db.now(), profile_id),
        )
    db.log("profile.align_proxy", profile_id,
           {"country": result.get("country"), "timezone": timezone_val, "language": language})
    return {"data": {
        "profile_id": profile_id,
        "country": result.get("country"),
        "exit_ip": result.get("exit_ip"),
        "latitude": result.get("latitude"),
        "longitude": result.get("longitude"),
        "browser_timezone": timezone_val,
        "browser_language": language,
    }}


@app.post("/api/v1/proxies/check-batch")
def check_proxies(payload: dict[str, Any]):
    ids = payload.get("ids") or []
    workers = int(db.get_setting("batch_concurrency", 5))

    def run(proxy_id: str) -> dict:
        with db.session() as conn:
            row = conn.execute("SELECT * FROM proxies WHERE id=?", (proxy_id,)).fetchone()
        if row is None:
            return {"id": proxy_id, "status": "failed", "error": "not found"}
        return proxy_checker.check_and_save(dict(row))

    if not ids:
        return {"data": []}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return {"data": list(pool.map(run, ids))}


# ---------------------------------------------------------------------------
# 会话 / 日志
# ---------------------------------------------------------------------------


@app.get("/api/v1/sessions")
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


@app.get("/api/v1/sessions/{session_id}")
def get_session(session_id: str):
    with db.session() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    if row is None:
        raise HTTPException(404, detail={"code": "SESSION_NOT_FOUND", "message": "会话不存在"})
    return {"data": dict(row)}


@app.post("/api/v1/sessions/{session_id}/stop")
def stop_session(session_id: str):
    try:
        return {"data": launcher.stop(session_id)}
    except launcher.LaunchError as exc:
        raise_launch_error(exc)


@app.get("/api/v1/logs")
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


# ---------------------------------------------------------------------------
# Cookie
# ---------------------------------------------------------------------------


@contextmanager
def _cookie_write_target(profile_id: str, action: str):
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = get_profile_row(profile_id)
        if row["status"] == "running" or launcher._active_session(conn, profile_id):
            raise HTTPException(
                409, detail={"code": "PROFILE_RUNNING", "message": f"请先关闭环境再{action} Cookie"}
            )
        directory = str(config.stored_profile_directory(row["id"], row["user_data_dir"]))
        yield directory, row["engine"]


def _read_profile_cookies(row: sqlite3.Row, domain: str = "") -> list[dict[str, Any]]:
    if row["status"] == "running":
        try:
            live = cdp.export_live_cookies(
                config.stored_profile_directory(row["id"], row["user_data_dir"])
            )
            cookie_store.save_portable_chromium_cookies(row["user_data_dir"], live)
            if domain:
                needle = domain.lower().lstrip(".")
                return [c for c in live if needle in c["domain"].lower()]
            return live
        except Exception:  # noqa: BLE001
            pass
    try:
        return cookie_store.read_cookies(row["user_data_dir"], domain, engine="chromium")
    except FileNotFoundError:
        return []


@app.get("/api/v1/profiles/{profile_id}/cookies")
def list_cookies(profile_id: str, domain: str = ""):
    row = get_profile_row(profile_id)
    items = _read_profile_cookies(row, domain)
    return {"data": {"cookies": items, "total": len(items)}}


@app.get("/api/v1/profiles/{profile_id}/cookies/export")
def export_cookies(profile_id: str, format: str = "json"):
    row = get_profile_row(profile_id)
    items = _read_profile_cookies(row)
    safe_name = re.sub(r"[^\w\-.]+", "_", row["name"])[:40] or profile_id
    if format == "netscape":
        try:
            body = cookie_store.to_netscape(items)
        except cookie_store.CookieScopeExportError as exc:
            raise HTTPException(422, detail={"code": "UNSUPPORTED_COOKIE_SCOPE", "message": str(exc)}) from exc
        media, suffix = "text/plain", "txt"
    else:
        body = json.dumps({"cookies": items, "exported_at": db.now()}, ensure_ascii=False, indent=2)
        media, suffix = "application/json", "json"
    filename = f"cookies-{safe_name}.{suffix}"
    fallback = filename if filename.isascii() else f"cookies-{row['id']}.{suffix}"
    return Response(
        content=body,
        media_type=media,
        headers={
            "Content-Disposition": f"""attachment; filename="{fallback}"; filename*=UTF-8''{quote(filename)}"""
        },
    )


@app.put("/api/v1/profiles/{profile_id}/cookies")
def import_cookies(profile_id: str, payload: CookiePayload):
    with _cookie_write_target(profile_id, "导入") as (directory, engine):
        raw = payload.cookies if payload.cookies is not None else payload.text
        if raw is None:
            raise HTTPException(422, detail={"code": "EMPTY_PAYLOAD", "message": "没有 Cookie 内容"})
        items, source = cookie_store.parse_payload(raw)
        if not items:
            raise HTTPException(422, detail={"code": "NO_COOKIES", "message": "文件中没有 Cookie。如需清空，请使用清除操作"})
        mode = "replace" if payload.mode == "replace" else "merge"
        result = cookie_store.write_cookies(directory, items, mode, engine=engine)
    db.log("profile.cookies_import", profile_id, {"count": result["applied"], "mode": mode, "source": source})
    return {"data": {**result, "parsed": len(items), "source": source}}


@app.post("/api/v1/profiles/{profile_id}/cookies/copy-from/{source_id}")
def copy_cookies(profile_id: str, source_id: str, mode: str = "merge"):
    with _cookie_write_target(profile_id, "导入") as (directory, target_engine):
        source = get_profile_row(source_id)
        items = cookie_store.read_cookies(source["user_data_dir"], engine="chromium")
        if not items:
            raise HTTPException(422, detail={"code": "NO_COOKIES", "message": "源环境没有 Cookie"})
        result = cookie_store.write_cookies(directory, items, mode, engine=target_engine)
    db.log("profile.cookies_copy", profile_id, {"from": source_id, "count": result["applied"]})
    return {"data": result}


@app.delete("/api/v1/profiles/{profile_id}/cookies")
def clear_cookies(profile_id: str):
    with _cookie_write_target(profile_id, "清除") as (directory, engine):
        result = cookie_store.write_cookies(directory, [], mode="replace", engine=engine)
    db.log("profile.cookies_clear", profile_id, {})
    return {"data": result}


# ---------------------------------------------------------------------------
# 扩展
# ---------------------------------------------------------------------------


def _serialize_extension(row: sqlite3.Row) -> dict[str, Any]:
    meta = extensions.metadata(row["id"], row["filename"])
    return {
        "id": row["id"],
        "name": row["name"],
        "version": row["version"],
        "description": row["description"],
        "filename": row["filename"],
        "size": row["size"],
        "enabled": bool(row["enabled"]),
        "created_at": row["created_at"],
        "icon": extensions.icon_data_url(row["id"]),
        "profiles": row["profiles"] if "profiles" in row.keys() else 0,
        **meta,
    }


@app.get("/api/v1/extensions")
def list_extensions():
    with db.session() as conn:
        rows = conn.execute(
            "SELECT e.*, (SELECT COUNT(*) FROM profile_extensions pe WHERE pe.ext_id = e.id) AS profiles "
            "FROM extensions e ORDER BY e.created_at DESC"
        ).fetchall()
        pe_rows = conn.execute("SELECT ext_id, profile_id FROM profile_extensions").fetchall()
    by_ext: dict[str, list[str]] = {}
    for pr in pe_rows:
        by_ext.setdefault(pr["ext_id"], []).append(pr["profile_id"])
    return {
        "data": [
            {**_serialize_extension(row), "profile_ids": by_ext.get(row["id"], [])}
            for row in rows
        ]
    }


@app.post("/api/v1/extensions", status_code=201)
def upload_extension(payload: dict[str, Any]):
    filename = str(payload.get("filename") or "extension.zip")
    content = payload.get("content") or payload.get("content_base64")
    if not content:
        raise HTTPException(422, detail={"code": "EMPTY_FILE", "message": "没有文件内容"})
    try:
        import base64

        archive = base64.b64decode(content.split(",")[-1])
    except Exception:  # noqa: BLE001
        raise HTTPException(422, detail={"code": "BAD_BASE64", "message": "文件内容无法解码"})
    ext_id = new_id("ext")
    try:
        info = extensions.install(ext_id, archive, filename)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "BAD_EXTENSION", "message": str(exc)})
    ts = db.now()
    with db.session() as conn:
        conn.execute(
            "INSERT INTO extensions(id, name, version, description, filename, size, enabled, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
            (ext_id, info["name"], info["version"], info["description"], filename,
             extensions.size_of(ext_id), ts),
        )
    db.log("extension.upload", ext_id, {"name": info["name"]})
    with db.session() as conn:
        row = conn.execute("SELECT * FROM extensions WHERE id=?", (ext_id,)).fetchone()
    return {"data": _serialize_extension(row)}


@app.patch("/api/v1/extensions/{ext_id}")
def update_extension(ext_id: str, payload: dict[str, Any]):
    if "enabled" in payload:
        with db.session() as conn:
            conn.execute(
                "UPDATE extensions SET enabled=? WHERE id=?",
                (1 if payload["enabled"] else 0, ext_id),
            )
    return {"data": {"id": ext_id}}


@app.delete("/api/v1/extensions/{ext_id}")
def delete_extension(ext_id: str):
    extensions.remove(ext_id)
    with db.session() as conn:
        conn.execute("DELETE FROM profile_extensions WHERE ext_id=?", (ext_id,))
        conn.execute("DELETE FROM extensions WHERE id=?", (ext_id,))
    db.log("extension.delete", ext_id, {})
    return {"data": {"id": ext_id, "deleted": True}}


@app.put("/api/v1/extensions/{ext_id}/profiles")
def assign_extension_profiles(ext_id: str, payload: dict[str, Any]):
    """Non-destructively set which browser profiles mount `ext_id`, preserving other extensions."""
    raw_ids = [str(x).strip() for x in (payload.get("profile_ids") or []) if str(x).strip()]
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        ext_row = conn.execute("SELECT id, name FROM extensions WHERE id=?", (ext_id,)).fetchone()
        if ext_row is None:
            raise HTTPException(404, detail={"code": "EXTENSION_NOT_FOUND", "message": "扩展不存在"})
        prev_ids = {
            r["profile_id"]
            for r in conn.execute("SELECT profile_id FROM profile_extensions WHERE ext_id=?", (ext_id,)).fetchall()
        }
        valid_rows = (
            conn.execute(
                f"SELECT id, status FROM profiles WHERE id IN ({','.join('?' for _ in raw_ids)})", raw_ids
            ).fetchall()
            if raw_ids
            else []
        )
        valid_ids = {r["id"] for r in valid_rows}
        changed_ids = prev_ids ^ valid_ids
        running_affected = 0
        if changed_ids:
            running_affected = conn.execute(
                f"SELECT COUNT(*) FROM profiles WHERE status='running' AND id IN ({','.join('?' for _ in changed_ids)})",
                tuple(changed_ids),
            ).fetchone()[0]
        conn.execute("DELETE FROM profile_extensions WHERE ext_id=?", (ext_id,))
        for pid in sorted(valid_ids):
            conn.execute(
                "INSERT INTO profile_extensions(profile_id, ext_id) VALUES (?, ?)",
                (pid, ext_id),
            )
    db.log("extension.assign", ext_id, {"count": len(valid_ids)})
    return {
        "data": {
            "ext_id": ext_id,
            "profile_ids": sorted(valid_ids),
            "running_affected": int(running_affected),
        }
    }


@app.get("/api/v1/profiles/{profile_id}/extensions")
def profile_extensions(profile_id: str):
    get_profile_row(profile_id)
    with db.session() as conn:
        ids = [
            row["ext_id"]
            for row in conn.execute(
                "SELECT ext_id FROM profile_extensions WHERE profile_id=?", (profile_id,)
            ).fetchall()
        ]
    return {"data": {"ids": ids}}


@app.put("/api/v1/profiles/{profile_id}/extensions")
def set_profile_extensions(profile_id: str, payload: dict[str, Any]):
    row = get_profile_row(profile_id)
    if row["status"] == "running":
        raise HTTPException(
            409, detail={"code": "PROFILE_RUNNING", "message": "请先关闭环境再修改扩展"}
        )
    ids = [str(x) for x in (payload.get("ids") or [])]
    with db.session() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if launcher._active_session(conn, profile_id):
            raise HTTPException(
                409, detail={"code": "PROFILE_RUNNING", "message": "请先关闭环境再修改扩展"}
            )
        valid = {
            item["id"]
            for item in conn.execute(
                f"SELECT id FROM extensions WHERE id IN ({','.join('?' for _ in ids)})", ids
            ).fetchall()
        } if ids else set()
        conn.execute("DELETE FROM profile_extensions WHERE profile_id=?", (profile_id,))
        for ext_id in valid:
            conn.execute(
                "INSERT INTO profile_extensions(profile_id, ext_id) VALUES (?, ?)",
                (profile_id, ext_id),
            )
    db.log("profile.extensions", profile_id, {"ids": sorted(valid)})
    return {"data": {"ids": sorted(valid)}}


# ---------------------------------------------------------------------------
# 批量任务进度
# ---------------------------------------------------------------------------


@app.get("/api/v1/jobs")
def list_jobs():
    return {"data": jobs.latest(8)}


@app.get("/api/v1/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(404, detail={"code": "JOB_NOT_FOUND", "message": "任务不存在或已过期"})
    return {"data": job}


@app.post("/api/v1/profiles/batch-async")
def batch_async(payload: BatchRequest):
    """批量打开/关闭并返回 job_id，前端轮询进度。"""
    if payload.action not in ("launch", "stop"):
        raise HTTPException(422, detail={"code": "INVALID_ACTION", "message": "只有打开/关闭支持进度"})
    names = {}
    with db.session() as conn:
        rows = conn.execute(
            f"SELECT id, name FROM profiles WHERE id IN ({','.join('?' for _ in payload.ids)})",
            payload.ids,
        ).fetchall()
        names = {row["id"]: row["name"] for row in rows}
    items = [{"id": pid, "name": names.get(pid, pid)} for pid in payload.ids]

    def worker(profile_id: str) -> None:
        if payload.action == "launch":
            launcher.launch(profile_id)
        else:
            launcher.stop_profile(profile_id)

    workers = max(1, int(db.get_setting("batch_concurrency", 5)))
    job = jobs.create(payload.action, items, worker, workers=workers)
    return {"data": job}


# ---------------------------------------------------------------------------
# 定时任务
# ---------------------------------------------------------------------------


def _serialize_schedule(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    action = str(data.get("action") or "launch")
    data["weekdays"] = json.loads(data.get("weekdays") or "[]")
    data["target_ids"] = json.loads(data.get("target_ids") or "[]")
    data.setdefault("mode", "daily")
    data.setdefault("interval_minutes", 60)
    data["warmup_preset"] = data.get("warmup_preset") or "social_global"
    data["task_config"] = scheduler.normalize_task_config(data.get("task_config"), action)
    data["permissions"] = scheduler.normalize_permissions(data.get("permissions"), action)
    data["enabled"] = bool(data["enabled"])
    try:
        data["last_result"] = json.loads(data["last_result"]) if data.get("last_result") else None
    except json.JSONDecodeError:
        data["last_result"] = None
    data["next_run_at"] = scheduler.next_run(data) if data["enabled"] else None
    return data


def _validate_schedule(fields: dict[str, Any]) -> None:
    act = fields.get("action")
    if act is not None and act not in scheduler.SCHEDULE_ACTIONS:
        raise HTTPException(
            422,
            detail={"code": "INVALID_ACTION", "message": f"不支持的任务动作：{act}"},
        )
    if "warmup_preset" in fields and fields["warmup_preset"] not in (*bookmarks_warmup.WARMUP_PRESETS.keys(), "custom"):
        raise HTTPException(422, detail={"code": "INVALID_WARMUP_PRESET", "message": "无效的养号预设"})
    if "time_of_day" in fields:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(fields["time_of_day"])):
            raise HTTPException(422, detail={"code": "INVALID_TIME", "message": "时间格式应为 HH:MM"})
    if "target_type" in fields and fields["target_type"] not in ("all", "group", "ids"):
        raise HTTPException(422, detail={"code": "INVALID_TARGET", "message": "目标类型无效"})
    if "mode" in fields and fields["mode"] not in scheduler.SCHEDULE_MODES:
        raise HTTPException(422, detail={"code": "INVALID_MODE", "message": "触发方式无效"})
    if "interval_minutes" in fields:
        try:
            minutes = int(fields["interval_minutes"])
        except (TypeError, ValueError):
            raise HTTPException(422, detail={"code": "INVALID_INTERVAL", "message": "间隔必须是数字"})
        if not 1 <= minutes <= 1440:
            raise HTTPException(422, detail={"code": "INVALID_INTERVAL", "message": "间隔范围 1–1440 分钟"})

    cfg = fields.get("task_config")
    if isinstance(cfg, dict):
        if cfg.get("custom_urls"):
            raw_u = cfg["custom_urls"]
            u_list = (
                [x.strip() for x in raw_u.replace(",", "\n").splitlines() if x.strip()]
                if isinstance(raw_u, str)
                else [str(x).strip() for x in raw_u if str(x).strip()]
            )
            try:
                config.validate_startup_urls(u_list[:10])
            except ValueError as exc:
                raise HTTPException(422, detail={"code": "INVALID_CUSTOM_URLS", "message": str(exc)}) from exc
        if cfg.get("run_times"):
            rt_raw = cfg["run_times"]
            rt_list = (
                [t.strip() for t in rt_raw.replace("，", ",").split(",") if t.strip()]
                if isinstance(rt_raw, str)
                else [str(t).strip() for t in rt_raw if str(t).strip()]
            )
            for hm in rt_list:
                if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hm):
                    raise HTTPException(422, detail={"code": "INVALID_RUN_TIMES", "message": f"多时段格式错误：{hm}（应为 HH:MM）"})
        if act == "ai_agent" and not str(cfg.get("agent_prompt") or "").strip():
            raise HTTPException(422, detail={"code": "MISSING_AGENT_PROMPT", "message": "请填写 AI 智能体定时指令内容"})
        if act == "custom_flow":
            raw_u = cfg.get("custom_urls") or []
            has_u = bool(raw_u.strip()) if isinstance(raw_u, str) else bool(len(raw_u))
            if not has_u:
                raise HTTPException(422, detail={"code": "MISSING_CUSTOM_URLS", "message": "请至少填写 1 个目标网址"})
    elif act in ("ai_agent", "custom_flow"):
        raise HTTPException(422, detail={"code": "MISSING_TASK_CONFIG", "message": "请完善定制任务参数"})


@app.get("/api/v1/schedules")
def list_schedules():
    with db.session() as conn:
        rows = conn.execute("SELECT * FROM schedules ORDER BY time_of_day, created_at").fetchall()
    return {"data": [_serialize_schedule(row) for row in rows]}


@app.post("/api/v1/schedules", status_code=201)
def create_schedule(payload: ScheduleCreate):
    fields = payload.model_dump()
    _validate_schedule(fields)
    schedule_id = new_id("sch")
    ts = db.now()
    act = fields["action"]
    norm_cfg = scheduler.normalize_task_config(fields.get("task_config"), act)
    norm_perms = scheduler.normalize_permissions(fields.get("permissions"), act)
    with db.session() as conn:
        conn.execute(
            "INSERT INTO schedules(id, name, action, mode, interval_minutes, warmup_preset, time_of_day, weekdays, "
            "target_type, target_ids, task_config, permissions, enabled, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                schedule_id,
                fields["name"],
                act,
                fields.get("mode", "daily"),
                int(fields.get("interval_minutes", 60)),
                fields.get("warmup_preset") or "social_global",
                fields["time_of_day"],
                json.dumps(sorted(set(fields["weekdays"] or [1, 2, 3, 4, 5, 6, 7]))),
                fields["target_type"],
                json.dumps(fields["target_ids"] or []),
                json.dumps(norm_cfg, ensure_ascii=False),
                json.dumps(norm_perms, ensure_ascii=False),
                1 if fields["enabled"] else 0,
                ts,
                ts,
            ),
        )
    db.log("schedule.create", schedule_id, {"name": fields["name"], "action": act})
    with db.session() as conn:
        row = conn.execute("SELECT * FROM schedules WHERE id=?", (schedule_id,)).fetchone()
    return {"data": _serialize_schedule(row)}


@app.patch("/api/v1/schedules/{schedule_id}")
def update_schedule(schedule_id: str, payload: ScheduleUpdate):
    fields = {k: v for k, v in payload.model_dump().items() if v is not None}
    _validate_schedule(fields)
    if not fields:
        raise HTTPException(422, detail={"code": "EMPTY_PAYLOAD", "message": "没有要更新的字段"})
    with db.session() as conn:
        cur = conn.execute("SELECT * FROM schedules WHERE id=?", (schedule_id,)).fetchone()
        if cur is None:
            raise HTTPException(404, detail={"code": "SCHEDULE_NOT_FOUND", "message": "定时任务不存在"})
        eff_action = str(fields.get("action") or cur["action"])
        if "weekdays" in fields:
            fields["weekdays"] = json.dumps(sorted(set(fields["weekdays"])))
        if "target_ids" in fields:
            fields["target_ids"] = json.dumps(fields["target_ids"])
        if "task_config" in fields:
            fields["task_config"] = json.dumps(
                scheduler.normalize_task_config(fields["task_config"], eff_action),
                ensure_ascii=False,
            )
        if "permissions" in fields:
            fields["permissions"] = json.dumps(
                scheduler.normalize_permissions(fields["permissions"], eff_action),
                ensure_ascii=False,
            )
        if "enabled" in fields:
            fields["enabled"] = 1 if fields["enabled"] else 0
        fields["updated_at"] = db.now()
        assignments = ", ".join(f"{key}=?" for key in fields)
        conn.execute(
            f"UPDATE schedules SET {assignments} WHERE id=?", (*fields.values(), schedule_id)
        )
        row = conn.execute("SELECT * FROM schedules WHERE id=?", (schedule_id,)).fetchone()
    return {"data": _serialize_schedule(row)}


@app.delete("/api/v1/schedules/{schedule_id}")
def delete_schedule(schedule_id: str):
    with db.session() as conn:
        conn.execute("DELETE FROM schedules WHERE id=?", (schedule_id,))
    db.log("schedule.delete", schedule_id, {})
    return {"data": {"id": schedule_id, "deleted": True}}


@app.post("/api/v1/schedules/{schedule_id}/run")
def run_schedule_now(schedule_id: str):
    with db.session() as conn:
        row = conn.execute("SELECT * FROM schedules WHERE id=?", (schedule_id,)).fetchone()
    if row is None:
        raise HTTPException(404, detail={"code": "SCHEDULE_NOT_FOUND", "message": "定时任务不存在"})
    schedule = _serialize_schedule(row)
    result = scheduler.run_schedule(schedule)
    return {"data": result}


# ---------------------------------------------------------------------------
# 环境同步
# ---------------------------------------------------------------------------


@app.get("/api/v1/profiles/{profile_id}/state-size")
def profile_state_size(profile_id: str):
    row = get_profile_row(profile_id)
    return {"data": state_sync.size_of(row["user_data_dir"], engine="chromium")}


@app.post("/api/v1/profiles/{profile_id}/sync-from/{source_id}")
def sync_profile_state(profile_id: str, source_id: str, parts: str = "cookies,storage"):
    """把源环境的 Cookie / LocalStorage / IndexedDB 覆盖到目标环境（两个都要先关闭）。"""
    target = get_profile_row(profile_id)
    source = get_profile_row(source_id)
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


# ---------------------------------------------------------------------------
# 备份 / 恢复
# ---------------------------------------------------------------------------


@app.get("/api/v1/backup")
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


@app.post("/api/v1/backup/restore")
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


# ---------------------------------------------------------------------------
# 页面级控制（运行中的 Chromium 会话）
# ---------------------------------------------------------------------------


def _running_chromium_dir(profile_id: str) -> Path:
    launcher.reap_stale()
    row = get_profile_row(profile_id)
    with db.session() as conn:
        session = launcher._active_session(conn, profile_id)
    if session is None or session["state"] != "running":
        raise HTTPException(
            409, detail={"code": "NOT_RUNNING", "message": "该环境尚未启动，请先启动环境"}
        )
    try:
        return config.stored_profile_directory(row["id"], row["user_data_dir"])
    except (ValueError, OSError, RuntimeError) as exc:
        raise HTTPException(
            409, detail={"code": "INVALID_PROFILE_DIRECTORY", "message": "环境目录异常"}
        ) from exc


def _raise_cdp_error(exc: cdp.CDPError):
    raise HTTPException(exc.status, detail={"code": exc.code, "message": exc.message}) from exc


@app.get("/api/v1/profiles/{profile_id}/pages")
def list_profile_pages(profile_id: str):
    directory = _running_chromium_dir(profile_id)
    try:
        return {"data": {"pages": cdp.list_pages(directory)}}
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages", status_code=201)
def create_profile_page(profile_id: str, payload: dict[str, Any] | None = None):
    directory = _running_chromium_dir(profile_id)
    url = str((payload or {}).get("url") or "about:blank")
    try:
        return {"data": cdp.new_page(directory, url=url)}
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.delete("/api/v1/profiles/{profile_id}/pages/{target_id}")
def close_profile_page(profile_id: str, target_id: str):
    directory = _running_chromium_dir(profile_id)
    try:
        return {"data": cdp.close_page(directory, target_id)}
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/navigate")
def navigate_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        return {
            "data": cdp.navigate(
                directory,
                str(payload.get("url") or ""),
                target_id=str(payload.get("target_id") or ""),
                wait_until=str(payload.get("wait_until") or "load"),
                timeout=float(payload.get("timeout") or 30.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/snapshot")
def snapshot_profile_page(profile_id: str, payload: dict[str, Any] | None = None):
    directory = _running_chromium_dir(profile_id)
    body = payload or {}
    try:
        return {
            "data": cdp.snapshot(
                directory,
                target_id=str(body.get("target_id") or ""),
                max_elements=int(body.get("max_elements") or 120),
                include_text=bool(body.get("include_text", True)),
                text_offset=body.get("text_offset", 0),
                requested_fields=body.get("requested_fields"),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/click")
def click_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    selector = payload.get("selector")
    x = payload.get("x")
    y = payload.get("y")
    try:
        return {
            "data": cdp.click(
                directory,
                str(selector) if selector is not None else None,
                x=float(x) if x is not None else None,
                y=float(y) if y is not None else None,
                target_id=str(payload.get("target_id") or ""),
                button=str(payload.get("button") or "left"),
                click_count=int(payload.get("click_count") or 1),
                humanize_input=bool(payload.get("humanize", True)),
                speed=float(payload.get("speed") or 1.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/fill")
def fill_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        return {
            "data": cdp.fill(
                directory,
                str(payload.get("selector") or ""),
                str(payload.get("value") if payload.get("value") is not None else ""),
                target_id=str(payload.get("target_id") or ""),
                clear=bool(payload.get("clear", True)),
                submit=bool(payload.get("submit", False)),
                humanize_input=bool(payload.get("humanize", True)),
                speed=float(payload.get("speed") or 1.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/upload")
def upload_profile_page_files(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    raw_files = payload.get("files") or payload.get("file_paths") or []
    if isinstance(raw_files, str):
        raw_files = [raw_files]
    resolved_files: list[str] = []
    for item in raw_files:
        s = str(item or "").strip()
        if not s:
            continue
        if s.startswith("/api/v1/social-ops/media/"):
            resolved_files.extend(social_ops.resolve_media_local_paths([s]))
        else:
            resolved_files.append(s)
    try:
        return {
            "data": cdp.set_file_input(
                directory,
                resolved_files,
                selector=str(payload.get("selector") or "input[type='file']"),
                target_id=str(payload.get("target_id") or ""),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/press")
def press_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        return {
            "data": cdp.press_key(
                directory,
                str(payload.get("key") or ""),
                target_id=str(payload.get("target_id") or ""),
                humanize_input=bool(payload.get("humanize", True)),
                speed=float(payload.get("speed") or 1.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/evaluate")
def evaluate_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        return {
            "data": cdp.evaluate(
                directory,
                str(payload.get("expression") or ""),
                target_id=str(payload.get("target_id") or ""),
                isolated=bool(payload.get("isolated", False)),
                await_promise=bool(payload.get("await_promise", True)),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/screenshot")
def screenshot_profile_page(profile_id: str, payload: dict[str, Any] | None = None):
    directory = _running_chromium_dir(profile_id)
    body = payload or {}
    try:
        return {
            "data": cdp.screenshot(
                directory,
                target_id=str(body.get("target_id") or ""),
                full_page=bool(body.get("full_page", False)),
                image_format=str(body.get("format") or "png"),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/move")
def move_profile_mouse(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    if payload.get("x") is None or payload.get("y") is None:
        raise HTTPException(422, detail={"code": "MISSING_COORDS", "message": "move 需要提供 x 和 y 坐标"})
    try:
        return {
            "data": cdp.move_mouse(
                directory,
                float(payload["x"]),
                float(payload["y"]),
                target_id=str(payload.get("target_id") or ""),
                humanize_input=bool(payload.get("humanize", True)),
                speed=float(payload.get("speed") or 1.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/live/session")
def create_profile_live_ws_session(profile_id: str, payload: dict[str, Any] | None = Body(default=None)):
    directory = _running_chromium_dir(profile_id)
    body = payload or {}
    target_id = str(body.get("target_id") or "")
    stage_width = int(body.get("width") or 0)
    stage_height = int(body.get("height") or 0)
    passive = bool(body.get("passive", False))
    try:
        data = live_view.live_manager.create_ws_session(
            profile_id,
            directory,
            target_id=target_id,
            stage_width=stage_width,
            stage_height=stage_height,
            passive=passive,
        )
        return {"data": data}
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.get("/api/v1/profiles/{profile_id}/live/stream")
def stream_profile_live_view(profile_id: str, request: Request, target_id: str = ""):
    directory = _running_chromium_dir(profile_id)
    try:
        relay = live_view.live_manager.get_or_create(profile_id, directory, target_id=target_id)
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)

    def _event_stream():
        last_seq = 0
        last_meta_push = 0.0
        try:
            init_state = relay.snapshot_state()
            yield f"event: meta\ndata: {json.dumps(init_state, ensure_ascii=False)}\n\n"
            while relay.is_alive:
                frame = relay.wait_frame(last_seq, timeout=0.6)
                if frame is not None:
                    last_seq = frame["seq"]
                    yield f"event: frame\ndata: {json.dumps(frame, ensure_ascii=False)}\n\n"
                now = time.monotonic()
                if now - last_meta_push >= 2.0:
                    last_meta_push = now
                    try:
                        state = relay.snapshot_state()
                        yield f"event: meta\ndata: {json.dumps(state, ensure_ascii=False)}\n\n"
                    except cdp.CDPError:
                        break
        except GeneratorExit:
            pass
        finally:
            if not relay.is_alive:
                live_view.live_manager.stop(profile_id)

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/v1/profiles/{profile_id}/live/input")
def relay_profile_live_input(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        relay = live_view.live_manager.get_or_create(
            profile_id,
            directory,
            target_id=str(payload.get("target_id") or ""),
        )
        events = payload.get("events")
        if not isinstance(events, list):
            events = [payload]
        sent = relay.dispatch_events(events)
        return {"data": {"sent": sent, "target_id": relay.target_id}}
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/live/control")
def control_profile_live_view(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    action = str(payload.get("action") or "").strip()
    if not action:
        raise HTTPException(422, detail={"code": "MISSING_ACTION", "message": "缺少控制动作"})
    try:
        relay = live_view.live_manager.get_or_create(
            profile_id,
            directory,
            target_id=str(payload.get("target_id") or ""),
        )
        state = relay.control(action, payload)
        return {"data": state}
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.delete("/api/v1/profiles/{profile_id}/live")
def stop_profile_live_view(profile_id: str, force: bool = False):
    if force:
        live_view.live_manager.stop(profile_id)
    else:
        live_view.live_manager.stop_if_idle(profile_id)
    return {"data": {"stopped": True}}


@app.post("/api/v1/profiles/{profile_id}/pages/hover")
def hover_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    selector = payload.get("selector")
    x = payload.get("x")
    y = payload.get("y")
    try:
        return {
            "data": cdp.hover(
                directory,
                str(selector) if selector is not None else None,
                x=float(x) if x is not None else None,
                y=float(y) if y is not None else None,
                target_id=str(payload.get("target_id") or ""),
                humanize_input=bool(payload.get("humanize", True)),
                speed=float(payload.get("speed") or 1.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/drag")
def drag_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    src_sel = payload.get("source_selector")
    tgt_sel = payload.get("target_selector")
    sx, sy = payload.get("source_x"), payload.get("source_y")
    tx, ty = payload.get("target_x"), payload.get("target_y")
    try:
        return {
            "data": cdp.drag(
                directory,
                source_selector=str(src_sel) if src_sel else None,
                target_selector=str(tgt_sel) if tgt_sel else None,
                source_x=float(sx) if sx is not None else None,
                source_y=float(sy) if sy is not None else None,
                target_x=float(tx) if tx is not None else None,
                target_y=float(ty) if ty is not None else None,
                target_id=str(payload.get("target_id") or ""),
                humanize_input=bool(payload.get("humanize", True)),
                speed=float(payload.get("speed") or 1.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/scroll")
def scroll_profile_page(profile_id: str, payload: dict[str, Any] | None = None):
    directory = _running_chromium_dir(profile_id)
    body = payload or {}
    selector = body.get("selector")
    x = body.get("x")
    y = body.get("y")
    try:
        return {
            "data": cdp.scroll(
                directory,
                delta_x=float(body.get("delta_x", 0.0)),
                delta_y=float(body.get("delta_y", 600.0)),
                selector=str(selector) if selector else None,
                x=float(x) if x is not None else None,
                y=float(y) if y is not None else None,
                target_id=str(body.get("target_id") or ""),
                humanize_input=bool(body.get("humanize", True)),
                speed=float(body.get("speed") or 1.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/wait")
def wait_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        return {
            "data": cdp.wait_for(
                directory,
                selector=str(payload.get("selector") or ""),
                text=str(payload.get("text") or ""),
                url_contains=str(payload.get("url_contains") or ""),
                state=str(payload.get("state") or "visible"),
                timeout=float(payload.get("timeout") or 15.0),
                target_id=str(payload.get("target_id") or ""),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


@app.post("/api/v1/profiles/{profile_id}/pages/history")
def history_profile_page(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        return {
            "data": cdp.navigate_history(
                directory,
                str(payload.get("action") or "back"),
                target_id=str(payload.get("target_id") or ""),
                timeout=float(payload.get("timeout") or 15.0),
            )
        }
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)


# ---------------------------------------------------------------------------
# 社媒运营套件（账密/2FA 自动填充 · 仿真输入 · 多窗口同步与排列 · 书签 · Cookie Robot）
# ---------------------------------------------------------------------------


@app.get("/api/v1/social/platforms")
def list_social_platforms():
    return {
        "data": {
            "platforms": list(social_accounts.SOCIAL_PLATFORMS.values()),
            "warmup_presets": bookmarks_warmup.WARMUP_PRESETS,
        }
    }


@app.post("/api/v1/totp/generate")
def preview_totp_code(payload: dict[str, Any]):
    secret = str(payload.get("secret") or "")
    try:
        return {"data": social_accounts.generate_totp(secret)}
    except social_accounts.TOTPError as exc:
        raise HTTPException(422, detail={"code": "INVALID_TOTP_SECRET", "message": str(exc)}) from exc


@app.get("/api/v1/profiles/{profile_id}/totp")
def get_profile_totp(profile_id: str, platform: str = ""):
    row = get_profile_row(profile_id)
    (_, _, default_totp), plat_map = secret_vault.resolve_profile_credentials_map(profile_id)
    raw_secret = ""
    if platform:
        try:
            plist = social_accounts.parse_platforms(platform)
        except ValueError:
            plist = []
        if plist and plist[0] in plat_map:
            raw_secret = plat_map[plist[0]][2]
    if not raw_secret:
        raw_secret = default_totp or next((t for (_, _, t) in plat_map.values() if t), "")
    if not raw_secret and row["totp_secret"]:
        try:
            raw_secret = decrypt(row["totp_secret"]) or ""
        except ValueError:
            raw_secret = ""
    if not raw_secret:
        raise HTTPException(404, detail={"code": "NO_TOTP_SECRET", "message": "该平台尚未配置 2FA 密钥"})
    try:
        return {"data": social_accounts.generate_totp(raw_secret)}
    except (ValueError, social_accounts.TOTPError) as exc:
        raise HTTPException(422, detail={"code": "INVALID_TOTP_SECRET", "message": str(exc)}) from exc


@app.get("/api/v1/profiles/{profile_id}/credentials")
def get_profile_credentials(profile_id: str):
    row = get_profile_row(profile_id)
    try:
        password = decrypt(row["account_password"]) or "" if row["account_password"] else ""
    except ValueError:
        password = ""
    return {
        "data": {
            "profile_id": profile_id,
            "social_platform": row["social_platform"] or "",
            "account_username": row["account_username"] or "",
            "account_password": password,
            "has_totp": bool(row["totp_secret"]),
        }
    }


@app.post("/api/v1/profiles/{profile_id}/autofill")
def autofill_profile_login(profile_id: str, payload: dict[str, Any] | None = None):
    get_profile_row(profile_id)
    directory = _running_chromium_dir(profile_id)
    body = payload or {}
    (username, password, totp_secret), plat_map = secret_vault.resolve_profile_credentials_map(profile_id)
    req_plat = str(body.get("platform") or "").strip().lower()
    if not req_plat and plat_map:
        try:
            with cdp.CDPBrowserSession(str(directory), timeout=3.0) as session:
                _, active_t = session.attach_page(str(body.get("target_id") or ""))
                req_plat = social_accounts.match_platform_for_url(str(active_t.get("url") or ""))
        except Exception:  # noqa: BLE001
            req_plat = ""
    if req_plat and req_plat in plat_map:
        username, password, totp_secret = plat_map[req_plat]
    if not (username or password or totp_secret):
        raise HTTPException(422, detail={"code": "NO_CREDENTIALS", "message": "该环境尚未保存账号、密码或 2FA 密钥"})
    try:
        res = social_accounts.autofill_credentials(
            str(directory),
            username=username,
            password=password,
            totp_secret=totp_secret,
            target_id=str(body.get("target_id") or ""),
            submit=bool(body.get("submit", False)),
            speed=float(body.get("speed") or 1.15),
        )
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)
    db.log("profile.autofill", profile_id, {"filled": res["filled_fields"]})
    return {"data": res}


@app.post("/api/v1/profiles/{profile_id}/paste-human")
def paste_human_profile(profile_id: str, payload: dict[str, Any]):
    directory = _running_chromium_dir(profile_id)
    try:
        res = social_accounts.paste_as_human_typing(
            str(directory),
            str(payload.get("text") or ""),
            selector=str(payload.get("selector") or ""),
            clear=bool(payload.get("clear", False)),
            submit=bool(payload.get("submit", False)),
            target_id=str(payload.get("target_id") or ""),
            speed=float(payload.get("speed") or 1.2),
        )
    except cdp.CDPError as exc:
        _raise_cdp_error(exc)
    return {"data": res}


def _resolve_running_dir_if_alive(profile_id: str) -> Path | None:
    try:
        return _running_chromium_dir(profile_id)
    except HTTPException:
        return None


def _collect_running_targets(requested_ids: list[str] | None = None) -> list[tuple[str, Path]]:
    launcher.reap_stale()
    with db.session() as conn:
        if requested_ids:
            placeholders = ",".join("?" for _ in requested_ids)
            rows = conn.execute(
                f"SELECT id, user_data_dir, headless FROM profiles WHERE id IN ({placeholders}) AND status='running'",
                requested_ids,
            ).fetchall()
            by_id = {r["id"]: r for r in rows}
            ordered = [by_id[pid] for pid in requested_ids if pid in by_id]
        else:
            ordered = conn.execute(
                "SELECT id, user_data_dir, headless FROM profiles WHERE status='running' AND headless=0 ORDER BY last_opened_at ASC"
            ).fetchall()
    targets: list[tuple[str, Path]] = []
    for r in ordered:
        try:
            targets.append((r["id"], config.stored_profile_directory(r["id"], r["user_data_dir"])))
        except Exception:  # noqa: BLE001
            continue
    return targets


@app.post("/api/v1/windows/arrange")
def arrange_windows_endpoint(payload: dict[str, Any] | None = None):
    body = payload or {}
    raw_ids = body.get("profile_ids")
    targets = _collect_running_targets(list(raw_ids) if isinstance(raw_ids, list) and raw_ids else None)
    if not targets:
        raise HTTPException(409, detail={"code": "NO_RUNNING_WINDOWS", "message": "当前没有正在运行的桌面浏览器窗口可排列"})
    arranged = window_manager.arrange_browser_windows(
        targets,
        layout=str(body.get("layout") or "grid"),
        screen_x=int(body.get("screen_x") or 0),
        screen_y=int(body.get("screen_y") if body.get("screen_y") is not None else 28),
        screen_width=int(body.get("screen_width") or 1728),
        screen_height=int(body.get("screen_height") or 1040),
        gap=int(body.get("gap") if body.get("gap") is not None else 8),
        columns=int(body.get("columns") or 0),
    )
    ok_count = sum(1 for item in arranged if item.get("ok"))
    db.log("windows.arrange", None, {"count": ok_count, "layout": body.get("layout") or "grid"})
    return {"data": {"count": ok_count, "items": arranged}}


@app.get("/api/v1/synchronizer/status")
def synchronizer_status():
    return {"data": window_manager.synchronizer.status()}


@app.post("/api/v1/synchronizer/start")
def synchronizer_start(payload: dict[str, Any]):
    master_id = str(payload.get("master_profile_id") or "")
    follower_ids = [str(x) for x in (payload.get("follower_profile_ids") or []) if x]
    if _resolve_running_dir_if_alive(master_id) is None:
        raise HTTPException(409, detail={"code": "MASTER_NOT_RUNNING", "message": "主控窗口尚未运行，请先打开主控窗口"})
    valid_followers = [fid for fid in follower_ids if _resolve_running_dir_if_alive(fid) is not None]
    if not valid_followers:
        raise HTTPException(409, detail={"code": "NO_RUNNING_FOLLOWERS", "message": "请至少选择 1 个正在运行的被控窗口"})
    try:
        state_obj = window_manager.synchronizer.start(
            master_id,
            valid_followers,
            _resolve_running_dir_if_alive,
            sync_url=bool(payload.get("sync_url", True)),
            sync_clicks=bool(payload.get("sync_clicks", True)),
            sync_scroll=bool(payload.get("sync_scroll", True)),
            sync_keyboard=bool(payload.get("sync_keyboard", True)),
        )
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_SYNC_CONFIG", "message": str(exc)}) from exc

    arrange_layout = str(payload.get("arrange_layout") or "")
    if arrange_layout in ("grid", "horizontal", "cascade"):
        targets = _collect_running_targets([master_id, *valid_followers])
        window_manager.arrange_browser_windows(targets, layout=arrange_layout)
    db.log("synchronizer.start", master_id, {"followers": len(valid_followers)})
    return {"data": state_obj}


@app.post("/api/v1/synchronizer/stop")
def synchronizer_stop():
    state_obj = window_manager.synchronizer.stop()
    db.log("synchronizer.stop", None, {})
    return {"data": state_obj}


@app.post("/api/v1/synchronizer/broadcast")
def synchronizer_broadcast(payload: dict[str, Any]):
    ids = [str(x) for x in (payload.get("profile_ids") or []) if x]
    targets = _collect_running_targets(ids or None)
    if not targets:
        raise HTTPException(409, detail={"code": "NO_RUNNING_WINDOWS", "message": "没有正在运行的目标窗口"})
    action = str(payload.get("action") or "navigate")
    results = window_manager.broadcast_action(
        targets,
        action=action,
        url=str(payload.get("url") or ""),
        text=str(payload.get("text") or ""),
        texts_per_window=[str(s) for s in (payload.get("texts_per_window") or []) if str(s).strip()],
        selector=str(payload.get("selector") or ""),
        delta_y=float(payload.get("delta_y") if payload.get("delta_y") is not None else 500.0),
        clear=bool(payload.get("clear", False)),
        submit=bool(payload.get("submit", False)),
        speed=float(payload.get("speed") or 1.3),
    )
    ok_count = sum(1 for r in results if r.get("ok"))
    db.log("synchronizer.broadcast", None, {"action": action, "ok": ok_count, "total": len(results)})
    return {"data": {"ok": ok_count, "failed": len(results) - ok_count, "results": results}}


@app.get("/api/v1/bookmarks")
def list_bookmarks(group_id: str = ""):
    with db.session() as conn:
        if group_id:
            rows = conn.execute(
                "SELECT b.*, g.name AS group_name FROM bookmarks b LEFT JOIN groups g ON g.id=b.group_id "
                "WHERE b.group_id IS NULL OR b.group_id=? ORDER BY b.sort_order, b.created_at",
                (group_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT b.*, g.name AS group_name FROM bookmarks b LEFT JOIN groups g ON g.id=b.group_id "
                "ORDER BY b.sort_order, b.created_at"
            ).fetchall()
    return {"data": [dict(r) for r in rows]}


@app.post("/api/v1/bookmarks", status_code=201)
def create_bookmark(payload: dict[str, Any]):
    title = str(payload.get("title") or "").strip()[:80]
    raw_url = str(payload.get("url") or "").strip()
    folder = str(payload.get("folder") or "").strip()[:50]
    group_id = str(payload.get("group_id") or "").strip() or None
    if not title:
        raise HTTPException(422, detail={"code": "INVALID_BOOKMARK", "message": "请填写书签名称"})
    try:
        url = bookmarks_warmup.validate_bookmark_url(raw_url)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_BOOKMARK", "message": str(exc)}) from exc
    bm_id = new_id("bm")
    ts = db.now()
    with db.session() as conn:
        if group_id and not conn.execute("SELECT 1 FROM groups WHERE id=?", (group_id,)).fetchone():
            raise HTTPException(404, detail={"code": "GROUP_NOT_FOUND", "message": "所选分组不存在"})
        order_val = conn.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM bookmarks").fetchone()[0]
        conn.execute(
            "INSERT INTO bookmarks(id, title, url, folder, group_id, sort_order, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (bm_id, title, url, folder, group_id, order_val, ts),
        )
    db.log("bookmark.create", bm_id, {"title": title, "url": url})
    return {"data": {"id": bm_id, "title": title, "url": url, "folder": folder, "group_id": group_id, "created_at": ts}}


@app.post("/api/v1/bookmarks/bulk")
def bulk_import_bookmarks(payload: dict[str, Any]):
    raw_text = str(payload.get("text") or "")
    folder = str(payload.get("folder") or "").strip()[:50]
    group_id = str(payload.get("group_id") or "").strip() or None
    parsed = bookmarks_warmup.parse_bookmarks_import(raw_text)
    if not parsed:
        raise HTTPException(422, detail={"code": "EMPTY_BOOKMARKS", "message": "未识别到有效书签，支持 HTML 书签文件或「名称 | https://...」格式"})
    ts = db.now()
    created: list[dict[str, Any]] = []
    with db.session() as conn:
        order_val = conn.execute("SELECT COALESCE(MAX(sort_order), 0) FROM bookmarks").fetchone()[0]
        for item in parsed:
            order_val += 1
            bm_id = new_id("bm")
            conn.execute(
                "INSERT INTO bookmarks(id, title, url, folder, group_id, sort_order, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (bm_id, item["title"], item["url"], folder, group_id, order_val, ts),
            )
            created.append({"id": bm_id, "title": item["title"], "url": item["url"]})
    db.log("bookmark.bulk_import", None, {"count": len(created)})
    return {"data": {"created": len(created), "items": created}}


@app.delete("/api/v1/bookmarks/{bookmark_id}")
def delete_bookmark(bookmark_id: str):
    with db.session() as conn:
        conn.execute("DELETE FROM bookmarks WHERE id=?", (bookmark_id,))
    db.log("bookmark.delete", bookmark_id, {})
    return {"data": {"id": bookmark_id, "deleted": True}}


def _execute_profile_warmup(
    profile_id: str,
    urls: list[str],
    *,
    dwell_seconds: float = 2.0,
    scroll_rounds: int = 2,
) -> dict[str, Any]:
    row = get_profile_row(profile_id)
    already_running = _resolve_running_dir_if_alive(profile_id) is not None
    launched_temp = False
    orig_headless = int(row["headless"])
    try:
        if not already_running:
            if not orig_headless:
                with db.session() as conn:
                    conn.execute("UPDATE profiles SET headless=1 WHERE id=?", (profile_id,))
            launcher.launch(profile_id)
            launched_temp = True
        directory = _running_chromium_dir(profile_id)
        report = bookmarks_warmup.run_cookie_robot_on_directory(
            directory,
            urls,
            dwell_seconds=dwell_seconds,
            scroll_rounds=scroll_rounds,
        )
    finally:
        if launched_temp:
            try:
                launcher.stop_profile(profile_id)
            except Exception:  # noqa: BLE001
                pass
            if not orig_headless:
                with db.session() as conn:
                    conn.execute("UPDATE profiles SET headless=0 WHERE id=?", (profile_id,))

    warmed_at = db.now()
    with db.session() as conn:
        conn.execute(
            "UPDATE profiles SET cookie_robot_warmed_at=?, updated_at=? WHERE id=?",
            (warmed_at, warmed_at, profile_id),
        )
    db.log("profile.warmup", profile_id, {"visited": report["visited_total"], "ok": report["succeeded"]})
    return {"profile_id": profile_id, "warmed_at": warmed_at, **report}


@app.post("/api/v1/profiles/{profile_id}/warmup")
def warmup_single_profile(profile_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    preset_key = str(body.get("preset") or "social_global")
    raw_urls = body.get("urls")
    urls = [str(u).strip() for u in raw_urls if str(u).strip()] if isinstance(raw_urls, list) and raw_urls else list(
        bookmarks_warmup.WARMUP_PRESETS.get(preset_key, bookmarks_warmup.WARMUP_PRESETS["social_global"])
    )
    try:
        for u in urls:
            bookmarks_warmup.validate_bookmark_url(u)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_WARMUP_URL", "message": str(exc)}) from exc
    try:
        result = _execute_profile_warmup(
            profile_id,
            urls,
            dwell_seconds=float(body.get("dwell_seconds") or 2.0),
            scroll_rounds=int(body.get("scroll_rounds") or 2),
        )
    except launcher.LaunchError as exc:
        raise_launch_error(exc)
    return {"data": result}


@app.post("/api/v1/warmup/batch")
def warmup_batch_profiles(payload: dict[str, Any]):
    ids = [str(x) for x in (payload.get("ids") or []) if x]
    if not ids:
        raise HTTPException(422, detail={"code": "EMPTY_IDS", "message": "请至少选择 1 个环境"})
    preset_key = str(payload.get("preset") or "social_global")
    raw_urls = payload.get("urls")
    urls = [str(u).strip() for u in raw_urls if str(u).strip()] if isinstance(raw_urls, list) and raw_urls else list(
        bookmarks_warmup.WARMUP_PRESETS.get(preset_key, bookmarks_warmup.WARMUP_PRESETS["social_global"])
    )
    try:
        for u in urls:
            bookmarks_warmup.validate_bookmark_url(u)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_WARMUP_URL", "message": str(exc)}) from exc
    dwell = float(payload.get("dwell_seconds") or 2.0)
    rounds = int(payload.get("scroll_rounds") or 2)

    with db.session() as conn:
        rows = conn.execute(
            f"SELECT id, name FROM profiles WHERE id IN ({','.join('?' for _ in ids)})", ids
        ).fetchall()
        names = {r["id"]: r["name"] for r in rows}
    items = [{"id": pid, "name": names.get(pid, pid)} for pid in ids]
    workers = max(1, min(4, int(db.get_setting("batch_concurrency", 3))))
    job = jobs.create(
        "warmup",
        items,
        lambda pid: _execute_profile_warmup(pid, urls, dwell_seconds=dwell, scroll_rounds=rounds),
        workers=workers,
    )
    return {"data": job}


# ---------------------------------------------------------------------------
# DeepSeek AI 中控 Side Agent（配置、连通测试、SSE 实时操控流与交互确认）
# ---------------------------------------------------------------------------


@app.get("/api/v1/agent/config")
def get_side_agent_config():
    return {"data": side_agent.get_agent_config()}


@app.put("/api/v1/agent/config")
def put_side_agent_config(payload: dict[str, Any]):
    try:
        return {"data": side_agent.update_agent_config(payload)}
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_AGENT_CONFIG", "message": str(exc)}) from exc


@app.post("/api/v1/agent/test")
def test_side_agent_connection(payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        res = side_agent.test_deepseek_connection(
            api_key_override=str(body.get("api_key") or ""),
            model_override=str(body.get("model") or ""),
            provider_override=str(body.get("provider") or ""),
            base_url_override=str(body.get("base_url") or ""),
        )
        return {"data": res}
    except side_agent.AgentError as exc:
        raise HTTPException(422, detail={"code": "AGENT_TEST_FAILED", "message": str(exc)}) from exc


@app.post("/api/v1/agent/fetch-models")
def fetch_side_agent_models(payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        res = side_agent.fetch_provider_models(
            provider_override=str(body.get("provider") or ""),
            base_url_override=str(body.get("base_url") or ""),
            api_key_override=str(body.get("api_key") or ""),
        )
        return {"data": res}
    except side_agent.AgentError as exc:
        raise HTTPException(422, detail={"code": "AGENT_FETCH_MODELS_FAILED", "message": str(exc)}) from exc


@app.post("/api/v1/agent/transcribe")
def transcribe_side_agent_voice(payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        res = side_agent.transcribe_audio_base64(
            str(body.get("audio_base64") or ""),
            mime_type=str(body.get("mime_type") or "audio/webm"),
            lang=str(body.get("lang") or "zh-CN"),
        )
        return {"data": res}
    except side_agent.AgentError as exc:
        raise HTTPException(422, detail={"code": "AGENT_TRANSCRIBE_FAILED", "message": str(exc)}) from exc


@app.post("/api/v1/agent/reset")
def reset_side_agent_session(payload: dict[str, Any] | None = None):
    sid = str((payload or {}).get("session_id") or "")
    return {"data": side_agent.orchestrator.reset_session(sid)}


@app.post("/api/v1/agent/stop")
def stop_side_agent_session(payload: dict[str, Any]):
    sid = str(payload.get("session_id") or "")
    return {"data": side_agent.orchestrator.stop_session(sid)}


@app.get("/api/v1/agent/memories")
def list_side_agent_memories():
    return {"data": side_agent.list_window_memories()}


@app.get("/api/v1/agent/memories/{profile_id}")
def get_side_agent_memory(profile_id: str):
    get_profile_row(profile_id)
    return {"data": side_agent.get_window_memory(profile_id)}


@app.put("/api/v1/agent/memories/{profile_id}")
def put_side_agent_memory(profile_id: str, payload: dict[str, Any]):
    get_profile_row(profile_id)
    facts_raw = payload.get("facts")
    facts = facts_raw if isinstance(facts_raw, list) else None
    persona = str(payload["persona"]) if "persona" in payload and payload["persona"] is not None else None
    sop_playbook = (
        str(payload["sop_playbook"])
        if "sop_playbook" in payload and payload["sop_playbook"] is not None
        else None
    )
    mem = side_agent.upsert_window_memory(
        profile_id,
        persona=persona,
        sop_playbook=sop_playbook,
        facts=facts,
        fact_key=str(payload.get("key") or ""),
        fact_value=str(payload.get("value") or ""),
    )
    return {"data": mem}


@app.delete("/api/v1/agent/memories/{profile_id}")
def delete_side_agent_memory(profile_id: str):
    return {"data": side_agent.clear_window_memory(profile_id)}


@app.get("/api/v1/agent/threads")
def list_side_agent_threads():
    return {"data": side_agent.list_agent_threads()}


@app.get("/api/v1/agent/threads/{thread_id}")
def get_side_agent_thread(thread_id: str):
    item = side_agent.get_agent_thread(thread_id)
    if item is None:
        raise HTTPException(404, detail={"code": "THREAD_NOT_FOUND", "message": "对话记录不存在"})
    return {"data": item}


@app.patch("/api/v1/agent/threads/{thread_id}")
def patch_side_agent_thread(thread_id: str, payload: dict[str, Any]):
    title = payload.get("title") if "title" in payload else None
    pinned = bool(payload["pinned"]) if "pinned" in payload and payload["pinned"] is not None else None
    try:
        item = side_agent.update_agent_thread(
            thread_id,
            title=str(title) if title is not None else None,
            pinned=pinned,
        )
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_TITLE", "message": str(exc)}) from exc
    if item is None:
        raise HTTPException(404, detail={"code": "THREAD_NOT_FOUND", "message": "对话记录不存在"})
    return {"data": item}


@app.delete("/api/v1/agent/threads/{thread_id}")
def delete_side_agent_thread(thread_id: str):
    return {"data": side_agent.delete_agent_thread(thread_id)}


@app.post("/api/v1/agent/preview/{profile_id}")
def capture_side_agent_window_preview(profile_id: str):
    img = side_agent._capture_preview_jpeg(profile_id)
    if not img:
        raise HTTPException(409, detail={"code": "NOT_RUNNING", "message": "该浏览器窗口未运行或暂无法截图"})
    prof = side_agent._strip_dir(side_agent._profile_brief(profile_id))
    return {"data": {"profile": prof, "preview_image": img}}


@app.post("/api/v1/agent/chat")
def chat_side_agent_stream(payload: dict[str, Any]):
    message = str(payload.get("message") or "").strip()
    if not message:
        raise HTTPException(422, detail={"code": "EMPTY_MESSAGE", "message": "请输入对话指令"})
    session_id = str(payload.get("session_id") or "")
    mode = str(payload.get("mode") or "")
    model = str(payload.get("model") or "")
    raw_pinned = payload.get("pinned_profile_ids")
    pinned = [str(x) for x in raw_pinned if x] if isinstance(raw_pinned, list) else None
    return StreamingResponse(
        side_agent.orchestrator.stream_user_turn(
            user_message=message,
            session_id=session_id,
            mode=mode,
            model=model,
            pinned_profile_ids=pinned,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/v1/agent/confirm")
def confirm_side_agent_stream(payload: dict[str, Any]):
    session_id = str(payload.get("session_id") or "")
    confirm_id = str(payload.get("confirm_id") or "")
    approved = bool(payload.get("approved", False))
    mode = str(payload.get("mode") or "")
    raw_sel = payload.get("selected_profile_ids")
    selected_ids = [str(x) for x in raw_sel if x] if isinstance(raw_sel, list) else None
    raw_drafts = payload.get("draft_overrides")
    draft_overrides = {str(k): str(v) for k, v in raw_drafts.items()} if isinstance(raw_drafts, dict) else None
    if not session_id or not confirm_id:
        raise HTTPException(422, detail={"code": "INVALID_CONFIRM", "message": "缺少会话或确认标识"})
    return StreamingResponse(
        side_agent.orchestrator.stream_confirmation(
            session_id=session_id,
            confirm_id=confirm_id,
            approved=approved,
            mode_override=mode,
            selected_profile_ids=selected_ids,
            draft_overrides=draft_overrides,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/v1/usage/summary")
def get_usage_summary(days: int = 7):
    n_days = 30 if int(days or 7) >= 30 else 7
    tokens = side_agent.get_token_usage_summary(days=n_days)
    dates = side_agent._recent_utc_dates(n_days)
    since_iso = f"{dates[0]}T00:00:00"
    date_idx = {d: i for i, d in enumerate(dates)}
    today_since = db.today_start_utc()
    daily_limit = int(db.get_setting("daily_launch_limit", 20000) or 20000)
    with db.session() as conn:
        today_launches = db.count_launches_since(conn, today_since)
        total_launches = int(conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] or 0)
        running_count = int(
            conn.execute("SELECT COUNT(*) FROM sessions WHERE state IN ('starting', 'running')").fetchone()[0] or 0
        )
        rows = conn.execute(
            """
            SELECT s.profile_id,
                   COALESCE(p.name, s.profile_id) AS name,
                   COUNT(*) AS total_launches,
                   SUM(CASE WHEN s.started_at >= ? THEN 1 ELSE 0 END) AS today_launches,
                   MAX(CASE WHEN s.state IN ('starting', 'running') THEN 1 ELSE 0 END) AS is_running,
                   MAX(s.started_at) AS last_started_at
            FROM sessions s
            LEFT JOIN profiles p ON p.id = s.profile_id
            GROUP BY s.profile_id
            ORDER BY total_launches DESC, last_started_at DESC
            LIMIT 8
            """,
            (today_since,),
        ).fetchall()
        daily_win_rows = conn.execute(
            """
            SELECT substr(s.started_at, 1, 10) AS day,
                   s.profile_id,
                   COALESCE(p.name, s.profile_id) AS name,
                   COALESCE(p.social_platform, '') AS social_platform,
                   COUNT(*) AS cnt
            FROM sessions s
            LEFT JOIN profiles p ON p.id = s.profile_id
            WHERE s.started_at >= ?
            GROUP BY day, s.profile_id
            """,
            (since_iso,),
        ).fetchall()

    prof_map: dict[str, dict[str, Any]] = {}
    plat_map: dict[str, dict[str, Any]] = {}
    range_total = 0
    for r in daily_win_rows:
        idx = date_idx.get(str(r["day"] or ""))
        if idx is None:
            continue
        cnt = int(r["cnt"] or 0)
        range_total += cnt
        pid = str(r["profile_id"] or "")
        pname = str(r["name"] or pid)
        pe = prof_map.setdefault(pid, {"key": pid, "label": pname, "total": 0, "values": [0] * n_days})
        pe["values"][idx] += cnt
        pe["total"] += cnt

        raw_plat = str(r["social_platform"] or "").strip()
        plats = social_accounts.parse_platforms(raw_plat)
        primary_plat = plats[0] if plats else ""
        plat_key = primary_plat or "other"
        plat_info = social_accounts.SOCIAL_PLATFORMS.get(primary_plat) if primary_plat else None
        plat_label = plat_info["label"] if plat_info else (raw_plat.upper() if raw_plat else "未分类")
        ple = plat_map.setdefault(plat_key, {"key": plat_key, "label": plat_label, "total": 0, "values": [0] * n_days})
        ple["values"][idx] += cnt
        ple["total"] += cnt

    def _top_series(items: list[dict[str, Any]], limit: int = 5) -> list[dict[str, Any]]:
        ordered = sorted(items, key=lambda x: x["total"], reverse=True)
        if len(ordered) <= limit:
            return ordered
        head = ordered[:limit]
        other_vals = [0] * n_days
        other_tot = 0
        for ex in ordered[limit:]:
            other_tot += ex["total"]
            for i, v in enumerate(ex["values"]):
                other_vals[i] += v
        head.append({"key": "_other", "label": "其他", "total": other_tot, "values": other_vals})
        return head

    return {
        "data": {
            "days": n_days,
            "dates": dates,
            "updated_at": db.now(),
            "tokens": tokens,
            "windows": {
                "today_launches": today_launches,
                "daily_limit": daily_limit,
                "total_launches": total_launches,
                "range_total": range_total,
                "running_count": running_count,
                "daily_by_profile": _top_series(list(prof_map.values()), 5),
                "daily_by_platform": _top_series(list(plat_map.values()), 5),
                "by_profile": [
                    {
                        "profile_id": r["profile_id"],
                        "name": r["name"],
                        "total_launches": int(r["total_launches"] or 0),
                        "today_launches": int(r["today_launches"] or 0),
                        "is_running": bool(r["is_running"]),
                        "last_started_at": r["last_started_at"] or "",
                    }
                    for r in rows
                ],
            },
        }
    }


@app.post("/api/v1/usage/reset-tokens")
def reset_usage_tokens():
    side_agent.reset_token_usage()
    return {"data": side_agent.get_token_usage_summary()}


@app.get("/api/v1/vault")
def list_vault_items(q: str = "", profile_id: str = "", platform: str = ""):
    return {"data": secret_vault.list_items(q=q, profile_id=profile_id, platform=platform)}


@app.post("/api/v1/vault", status_code=201)
def create_vault_item(payload: dict[str, Any]):
    try:
        item = secret_vault.create_item(
            title=str(payload.get("title") or ""),
            platform=str(payload.get("platform") or ""),
            site_url=str(payload.get("site_url") or ""),
            username=str(payload.get("username") or ""),
            password=str(payload.get("password") or ""),
            totp_secret=str(payload.get("totp_secret") or ""),
            profile_id=str(payload.get("profile_id") or ""),
            notes=str(payload.get("notes") or ""),
        )
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_VAULT_ITEM", "message": str(exc)}) from exc
    return {"data": item}


@app.patch("/api/v1/vault/{item_id}")
def update_vault_item(item_id: str, payload: dict[str, Any]):
    try:
        item = secret_vault.update_item(item_id, payload)
    except KeyError as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "INVALID_VAULT_ITEM", "message": str(exc)}) from exc
    return {"data": item}


@app.delete("/api/v1/vault/{item_id}")
def delete_vault_item(item_id: str):
    try:
        secret_vault.delete_item(item_id)
    except KeyError as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": str(exc)}) from exc
    return {"data": {"deleted": item_id}}


@app.post("/api/v1/vault/{item_id}/reveal")
def reveal_vault_item(item_id: str):
    try:
        return {"data": secret_vault.reveal_secret(item_id)}
    except KeyError as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": str(exc)}) from exc


@app.post("/api/v1/vault/{item_id}/autofill")
def autofill_vault_item(item_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        res = secret_vault.autofill_item(
            item_id,
            profile_id=str(body.get("profile_id") or ""),
            submit=bool(body.get("submit", False)),
        )
    except KeyError as exc:
        raise HTTPException(404, detail={"code": "NOT_FOUND", "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "VAULT_AUTOFILL_ERROR", "message": str(exc)}) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, detail={"code": "VAULT_AUTOFILL_FAILED", "message": str(exc)}) from exc
    return {"data": res}


@app.post("/api/v1/vault/import-from-profiles")
def import_vault_from_profiles():
    return {"data": secret_vault.import_from_profiles()}


@app.get("/api/v1/vault/generate-password")
def generate_vault_password(length: int = 18):
    return {"data": {"password": secret_vault.generate_password(length)}}


_SAFE_CACHE_RELPATHS = (
    ("Default", "Cache"),
    ("Default", "Code Cache"),
    ("Default", "GPUCache"),
    ("Default", "DawnGraphiteCache"),
    ("Default", "DawnWebGPUCache"),
    ("ShaderCache",),
    ("GrShaderCache",),
    ("GraphiteDawnCache",),
)


def _dir_size_bytes(path: Path) -> int:
    total = 0
    try:
        for root, _dirs, files in os.walk(path):
            for fname in files:
                try:
                    total += (Path(root) / fname).stat().st_size
                except OSError:
                    pass
    except OSError:
        pass
    return total


@app.get("/api/v1/proxies/conflicts")
def list_proxy_conflicts():
    """Detect same-platform profiles sharing a proxy or identical exit IP (anti-association guard)."""
    with db.session() as conn:
        proxy_rows = conn.execute("SELECT id, name, exit_ip FROM proxies").fetchall()
        proxies = {r["id"]: {"id": r["id"], "name": r["name"], "exit_ip": (r["exit_ip"] or "").strip()} for r in proxy_rows}
        profiles = conn.execute(
            "SELECT id, name, proxy_id, social_platform FROM profiles WHERE COALESCE(proxy_id, '') != ''"
        ).fetchall()

    # Group by (platform, ip_or_proxy_key)
    buckets: dict[tuple[str, str], list[dict[str, str]]] = {}
    for p in profiles:
        pid = p["proxy_id"]
        if pid not in proxies:
            continue
        raw_plats = [
            social_accounts.normalize_platform(x)
            for x in str(p["social_platform"] or "").split(",")
            if x.strip()
        ]
        plats = [x for x in raw_plats if x and x != "custom"]
        if not plats:
            continue
        exit_ip = proxies[pid]["exit_ip"]
        net_key = f"ip:{exit_ip}" if exit_ip else f"proxy:{pid}"
        for plat in plats:
            buckets.setdefault((plat, net_key), []).append(
                {"id": p["id"], "name": p["name"], "proxy_id": pid, "exit_ip": exit_ip}
            )

    conflicts: list[dict[str, Any]] = []
    by_proxy: dict[str, list[dict[str, Any]]] = {}
    for (plat, net_key), members in buckets.items():
        if len(members) < 2:
            continue
        proxy_ids = sorted({m["proxy_id"] for m in members})
        exit_ip = members[0]["exit_ip"]
        item = {
            "platform": plat,
            "platform_label": social_accounts.SOCIAL_PLATFORMS.get(plat, {}).get("label", plat),
            "net_key": net_key,
            "exit_ip": exit_ip,
            "proxy_ids": proxy_ids,
            "profiles": [{"id": m["id"], "name": m["name"], "proxy_id": m["proxy_id"]} for m in members],
        }
        conflicts.append(item)
        for px_id in proxy_ids:
            by_proxy.setdefault(px_id, []).append(item)
    return {"data": {"conflicts": conflicts, "by_proxy": by_proxy}}


@app.post("/api/v1/profiles/clear-cache")
def clear_profiles_cache(payload: dict[str, Any] | None = None):
    """Safely delete disposable Chromium disk caches for stopped profiles while preserving Cookies & logins."""
    body = payload or {}
    req_ids = body.get("profile_ids")
    target_ids = {str(x).strip() for x in req_ids if str(x).strip()} if isinstance(req_ids, list) and req_ids else None

    with db.session() as conn:
        rows = conn.execute("SELECT id, name, status, user_data_dir FROM profiles").fetchall()

    cleaned_profiles = 0
    skipped_running = 0
    freed_bytes = 0

    for r in rows:
        if target_ids is not None and r["id"] not in target_ids:
            continue
        if r["status"] in ("running", "starting"):
            skipped_running += 1
            continue
        udir = Path(r["user_data_dir"] or "")
        if not udir.is_dir():
            continue
        profile_freed = 0
        for rel in _SAFE_CACHE_RELPATHS:
            target_dir = udir.joinpath(*rel)
            if target_dir.is_dir():
                profile_freed += _dir_size_bytes(target_dir)
                shutil.rmtree(target_dir, ignore_errors=True)
        freed_bytes += profile_freed
        cleaned_profiles += 1

    db.log(
        "profiles.clear_cache",
        None,
        {"cleaned_profiles": cleaned_profiles, "skipped_running": skipped_running, "freed_bytes": freed_bytes},
    )
    return {
        "data": {
            "cleaned_profiles": cleaned_profiles,
            "skipped_running": skipped_running,
            "freed_bytes": freed_bytes,
            "freed_mb": round(freed_bytes / (1024 * 1024), 2),
        }
    }


# ---------------------------------------------------------------------------
# 全局智能内存池、闲置休眠换出与时间片调度 API
# ---------------------------------------------------------------------------

@app.get("/api/v1/memory-pool")
def get_memory_pool():
    launcher.reap_stale()
    return {"data": memory_governor.pool_status()}


@app.post("/api/v1/profiles/{profile_id}/hibernate")
def hibernate_profile_endpoint(profile_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    res = memory_governor.hibernate_profile(
        profile_id,
        reason=str(body.get("reason") or "manual"),
        force=bool(body.get("force", True)),
    )
    return {"data": res}


@app.post("/api/v1/profiles/{profile_id}/pin-resident")
def pin_profile_resident_endpoint(profile_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    pinned = bool(body.get("pinned_resident", True))
    return {"data": memory_governor.set_pinned_resident(profile_id, pinned)}


@app.post("/api/v1/memory-pool/reclaim")
def reclaim_idle_memory_endpoint(payload: dict[str, Any] | None = None):
    body = payload or {}
    min_idle = float(body.get("min_idle_sec") or 0.0)
    return {"data": memory_governor.reclaim_all_idle(min_idle_sec=min_idle)}


# ---------------------------------------------------------------------------
# 社媒运营管理壳子 API（排期月历 · 账号数据与限流检测 · 竞品与商机雷达）
# ---------------------------------------------------------------------------

@app.get("/api/v1/social-ops/calendar")
def api_list_calendar_tasks(
    domain: str = "social",
    month: str | None = None,
    profile_id: str | None = None,
    status: str | None = None,
):
    return {
        "data": social_ops.list_calendar_tasks(
            domain=domain, month=month, profile_id=profile_id, status=status
        )
    }


@app.post("/api/v1/social-ops/calendar", status_code=201)
def api_create_calendar_task(payload: dict[str, Any]):
    try:
        return {"data": social_ops.create_calendar_task(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.post("/api/v1/social-ops/calendar/batch", status_code=201)
def api_batch_create_calendar_tasks(payload: dict[str, Any]):
    try:
        return {"data": social_ops.batch_create_calendar_tasks(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.post("/api/v1/social-ops/media", status_code=201)
async def api_upload_social_media(request: Request, filename: str = ""):
    ctype = (request.headers.get("content-type") or "").lower()
    try:
        if "application/json" in ctype:
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError("请求体须为 JSON 对象")
            file_path = str(body.get("file_path") or "").strip()
            if file_path:
                return {"data": social_ops.ingest_local_media_file(file_path)}
            b64 = str(body.get("data_base64") or "").strip()
            fname = str(body.get("filename") or filename or "media.mp4").strip()
            if not b64:
                raise ValueError("请提供 file_path 或 data_base64")
            raw_bytes = base64.b64decode(b64)
            return {"data": social_ops.save_media_bytes(fname, raw_bytes)}
        fname = (filename or request.headers.get("x-filename") or "upload.mp4").strip()
        raw_bytes = await request.body()
        return {"data": social_ops.save_media_bytes(fname, raw_bytes)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_MEDIA", "message": str(exc)}})


@app.get("/api/v1/social-ops/media/{asset_id}")
def api_get_social_media_asset(asset_id: str):
    try:
        target, mime = social_ops.get_media_file_path(asset_id)
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    return FileResponse(target, media_type=mime)


@app.patch("/api/v1/social-ops/calendar/{task_id}")
def api_update_calendar_task(task_id: str, payload: dict[str, Any]):
    try:
        return {"data": social_ops.update_calendar_task(task_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/social-ops/calendar/{task_id}")
def api_delete_calendar_task(task_id: str):
    ok = social_ops.delete_calendar_task(task_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "任务不存在"}})
    return {"data": {"deleted": True, "id": task_id}}


@app.post("/api/v1/social-ops/calendar/{task_id}/run")
def api_run_calendar_task(task_id: str):
    try:
        return {"data": social_ops.execute_calendar_task(task_id)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.get("/api/v1/social-ops/analytics")
def api_get_social_analytics(platform: str = "all"):
    launcher.reap_stale()
    return {"data": social_ops.get_analytics_dashboard(platform_filter=platform)}


@app.get("/api/v1/social-ops/analytics/export.csv")
def api_export_social_analytics_csv():
    from fastapi.responses import Response

    csv_text = "\ufeff" + social_ops.export_analytics_csv()
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="moltskin-social-analytics.csv"'},
    )


@app.post("/api/v1/social-ops/accounts/{profile_id}/snapshot", status_code=201)
def api_record_account_snapshot(profile_id: str, payload: dict[str, Any]):
    try:
        return {"data": social_ops.record_account_snapshot(profile_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/social-ops/accounts/{profile_id}/inspect")
def api_inspect_social_account(profile_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        return {
            "data": social_ops.inspect_profile_health_and_metrics(
                profile_id, auto_launch_slice=bool(body.get("auto_launch_slice", False))
            )
        }
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/social-ops/accounts/inspect-all")
def api_inspect_all_social_accounts(payload: dict[str, Any] | None = None):
    body = payload or {}
    auto_slice = bool(body.get("auto_launch_slice", False))
    with db.session() as conn:
        rows = conn.execute("SELECT id FROM profiles ORDER BY created_at ASC").fetchall()
    inspected: list[dict[str, Any]] = []
    for r in rows:
        try:
            inspected.append(
                social_ops.inspect_profile_health_and_metrics(r["id"], auto_launch_slice=auto_slice)
            )
        except Exception:  # noqa: BLE001
            pass
    return {"data": {"inspected_count": len(inspected), "snapshots": inspected}}


@app.get("/api/v1/social-ops/competitors")
def api_list_competitors(platform: str = "all"):
    return {"data": social_ops.list_competitors(platform=platform)}


@app.post("/api/v1/social-ops/competitors", status_code=201)
def api_create_competitor(payload: dict[str, Any]):
    try:
        return {"data": social_ops.create_competitor(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/social-ops/competitors/{comp_id}")
def api_delete_competitor(comp_id: str):
    ok = social_ops.delete_competitor(comp_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "竞品记录不存在"}})
    return {"data": {"deleted": True, "id": comp_id}}


@app.get("/api/v1/social-ops/signals")
def api_list_signals(sentiment: str = "all", status: str = "all"):
    return {"data": social_ops.list_signals(sentiment=sentiment, status=status)}


@app.post("/api/v1/social-ops/signals", status_code=201)
def api_create_signal(payload: dict[str, Any]):
    try:
        return {"data": social_ops.create_signal(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.patch("/api/v1/social-ops/signals/{sig_id}")
def api_update_signal(sig_id: str, payload: dict[str, Any]):
    try:
        return {
            "data": social_ops.update_signal_status(
                sig_id,
                str(payload.get("status") or "followed_up"),
                payload.get("ai_suggested_reply"),
            )
        }
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


# ---------------------------------------------------------------------------
# 数据采集工作台 API（号池轮转 · 隔离世界提取 · 频控熔断 · 一键转入社媒商机）
# ---------------------------------------------------------------------------

@app.get("/api/v1/scraper-ops/dashboard")
def api_scraper_dashboard(job_id: str | None = None):
    return {"data": scraper_ops.get_scraper_dashboard(job_id=job_id)}


@app.get("/api/v1/scraper-ops/jobs")
def api_list_scraper_jobs():
    return {"data": scraper_ops.list_jobs()}


@app.post("/api/v1/scraper-ops/jobs", status_code=201)
def api_create_scraper_job(payload: dict[str, Any]):
    try:
        return {"data": scraper_ops.create_job(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/scraper-ops/jobs/{job_id}")
def api_delete_scraper_job(job_id: str):
    ok = scraper_ops.delete_job(job_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "采集任务不存在"}})
    return {"data": {"deleted": True, "id": job_id}}


@app.post("/api/v1/scraper-ops/jobs/{job_id}/run")
def api_run_scraper_job(job_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    reset_prog = bool(body.get("reset_progress", False))
    if bool(body.get("async_run", False)):
        Thread(
            target=scraper_ops.execute_scraper_job,
            args=(job_id,),
            kwargs={"reset_progress": reset_prog},
            daemon=True,
        ).start()
        return {"data": {"job_id": job_id, "status": "running", "async": True}}
    try:
        return {"data": scraper_ops.execute_scraper_job(job_id, reset_progress=reset_prog)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.get("/api/v1/scraper-ops/records")
def api_list_scraper_records(job_id: str | None = None, limit: int = 200):
    return {"data": scraper_ops.list_records(job_id=job_id, limit=limit)}


@app.post("/api/v1/scraper-ops/capture-live")
def api_capture_live_scraper_window(payload: dict[str, Any]):
    try:
        return {"data": scraper_ops.capture_live_window_page(payload or {})}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.post("/api/v1/scraper-ops/jobs/{job_id}/records", status_code=201)
def api_create_scraper_record(job_id: str, payload: dict[str, Any]):
    try:
        return {"data": scraper_ops.create_record_manual(job_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/scraper-ops/records/{record_id}")
def api_delete_scraper_record(record_id: str):
    ok = scraper_ops.delete_record(record_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "结果记录不存在"}})
    return {"data": {"deleted": True, "id": record_id}}


@app.post("/api/v1/scraper-ops/records/push-to-social")
def api_push_scraper_records_to_social(payload: dict[str, Any]):
    try:
        record_ids = payload.get("record_ids") if isinstance(payload.get("record_ids"), list) else []
        target_pid = str(payload.get("target_profile_id") or "").strip() or None
        return {
            "data": scraper_ops.push_records_to_social_signals(
                record_ids,
                target_profile_id=target_pid,
            )
        }
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.get("/api/v1/scraper-ops/records/export.csv")
def api_export_scraper_records_csv(job_id: str | None = None):
    csv_text = "\ufeff" + scraper_ops.export_records_csv(job_id=job_id)
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="moltskin-scraper-records.csv"'},
    )


@app.get("/api/v1/scraper-ops/records/export.jsonl")
def api_export_scraper_records_jsonl(job_id: str | None = None):
    jsonl_text = scraper_ops.export_records_jsonl(job_id=job_id)
    return Response(
        content=jsonl_text.encode("utf-8"),
        media_type="application/x-ndjson; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="moltskin-scraper-records.jsonl"'},
    )


@app.get("/api/v1/scraper-ops/records/export.md")
def api_export_scraper_records_markdown(job_id: str | None = None):
    md_text = scraper_ops.export_records_markdown(job_id=job_id)
    return Response(
        content=md_text.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="moltskin-scraper-records.md"'},
    )


@app.get("/api/v1/scraper-ops/screenshots/{shot_name}")
def api_get_scraper_screenshot(shot_name: str):
    if not re.fullmatch(r"shot_[a-f0-9]{12}\.png", shot_name or ""):
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "截图不存在"}})
    shot_path = config.DATA_DIR / "scraper_shots" / shot_name
    if not shot_path.is_file():
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "截图文件不存在"}})
    return Response(content=shot_path.read_bytes(), media_type="image/png")


# ---------------------------------------------------------------------------
# 跨境电商多店铺工作台 API（防关联铁闸 · 只读静默巡店 · 防跟卖监控）
# ---------------------------------------------------------------------------

@app.get("/api/v1/ecommerce-ops/dashboard")
def api_ecommerce_dashboard(platform: str = "all"):
    launcher.reap_stale()
    return {"data": ecommerce_ops.get_ecommerce_dashboard(platform=platform)}


@app.get("/api/v1/ecommerce-ops/stores/export.csv")
def api_export_ecommerce_stores_csv():
    csv_text = "\ufeff" + ecommerce_ops.export_stores_csv()
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="moltskin-ecommerce-stores.csv"'},
    )


@app.post("/api/v1/ecommerce-ops/stores", status_code=201)
def api_upsert_ecommerce_store(payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.upsert_store(payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/ecommerce-ops/stores/{store_id}")
def api_delete_ecommerce_store(store_id: str):
    ok = ecommerce_ops.delete_store(store_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "店铺记录不存在"}})
    return {"data": {"deleted": True, "id": store_id}}


@app.post("/api/v1/ecommerce-ops/profiles/{profile_id}/store-guard")
def api_configure_store_guard(profile_id: str, payload: dict[str, Any] | None = None):
    try:
        return {"data": ecommerce_ops.configure_store_guard(profile_id, payload or {})}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/ecommerce-ops/stores/{profile_id}/preflight")
def api_preflight_ecommerce_store(profile_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        return {
            "data": ecommerce_ops.run_store_preflight(
                profile_id,
                align_environment=bool(body.get("align_environment", True)),
            )
        }
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/ecommerce-ops/stores/preflight-all")
def api_preflight_all_ecommerce_stores():
    return {"data": ecommerce_ops.run_all_stores_preflight()}


@app.post("/api/v1/ecommerce-ops/proxy-probe")
def api_ecommerce_proxy_probe(payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.probe_candidate_proxy_for_ecommerce(payload or {})}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_PROXY", "message": str(exc)}})


@app.post("/api/v1/ecommerce-ops/stores/{profile_id}/bind-proxy")
def api_ecommerce_bind_store_proxy(profile_id: str, payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.bind_probed_proxy_to_store(profile_id, payload or {})}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.post("/api/v1/ecommerce-ops/stores/{profile_id}/patrol")
def api_patrol_ecommerce_store(profile_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        return {
            "data": ecommerce_ops.patrol_store(
                profile_id,
                auto_launch_slice=bool(body.get("auto_launch_slice", False)),
            )
        }
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/ecommerce-ops/stores/patrol-all")
def api_patrol_all_ecommerce_stores(payload: dict[str, Any] | None = None):
    body = payload or {}
    return {
        "data": ecommerce_ops.patrol_all_stores(
            auto_launch_slice=bool(body.get("auto_launch_slice", False))
        )
    }


@app.get("/api/v1/ecommerce-ops/listings")
def api_list_ecommerce_listings(platform: str = "all"):
    return {"data": ecommerce_ops.list_listing_monitors(platform=platform)}


@app.post("/api/v1/ecommerce-ops/listings", status_code=201)
def api_create_ecommerce_listing(payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.create_listing_monitor(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.patch("/api/v1/ecommerce-ops/listings/{item_id}")
def api_update_ecommerce_listing(item_id: str, payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.update_listing_monitor(item_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/ecommerce-ops/listings/{item_id}")
def api_delete_ecommerce_listing(item_id: str):
    ok = ecommerce_ops.delete_listing_monitor(item_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "监控商品不存在"}})
    return {"data": {"deleted": True, "id": item_id}}


@app.post("/api/v1/ecommerce-ops/listings/{item_id}/warning-letter")
def api_ecommerce_hijack_letter(item_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        return {
            "data": ecommerce_ops.generate_hijack_warning_letter(
                item_id, str(body.get("brand_name") or "Our Registered Brand")
            )
        }
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/ecommerce-ops/listings/{item_id}/scrape-reviews", status_code=201)
def api_ecommerce_scrape_reviews(item_id: str):
    try:
        return {"data": ecommerce_ops.dispatch_listing_review_scrape(item_id)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.post("/api/v1/ecommerce-ops/profit/calculate")
def api_calculate_ecommerce_profit(payload: dict[str, Any]):
    return {"data": ecommerce_ops.calculate_unit_economics(payload)}


@app.get("/api/v1/ecommerce-ops/profit-models")
def api_list_ecommerce_profit_models(stage: str = "all"):
    return {"data": ecommerce_ops.list_profit_models(stage=stage)}


@app.post("/api/v1/ecommerce-ops/profit-models", status_code=201)
def api_create_ecommerce_profit_model(payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.create_profit_model(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.patch("/api/v1/ecommerce-ops/profit-models/{model_id}")
def api_update_ecommerce_profit_model(model_id: str, payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.update_profit_model_stage(model_id, str(payload.get("stage") or "evaluating"))}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/ecommerce-ops/profit-models/{model_id}")
def api_delete_ecommerce_profit_model(model_id: str):
    ok = ecommerce_ops.delete_profit_model(model_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "选品测算记录不存在"}})
    return {"data": {"deleted": True, "id": model_id}}


@app.get("/api/v1/ecommerce-ops/voc")
def api_list_ecommerce_voc(status: str = "all"):
    return {"data": ecommerce_ops.list_voc_tickets(status=status)}


@app.post("/api/v1/ecommerce-ops/voc", status_code=201)
def api_create_ecommerce_voc(payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.create_voc_ticket(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.patch("/api/v1/ecommerce-ops/voc/{ticket_id}")
def api_update_ecommerce_voc(ticket_id: str, payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.update_voc_ticket(ticket_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/ecommerce-ops/voc/{ticket_id}")
def api_delete_ecommerce_voc(ticket_id: str):
    ok = ecommerce_ops.delete_voc_ticket(ticket_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "售后工单不存在"}})
    return {"data": {"deleted": True, "id": ticket_id}}


@app.get("/api/v1/ecommerce-ops/affiliates")
def api_list_ecommerce_affiliates(stage: str = "all"):
    return {"data": ecommerce_ops.list_affiliate_seeds(stage=stage)}


@app.post("/api/v1/ecommerce-ops/affiliates", status_code=201)
def api_create_ecommerce_affiliate(payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.create_affiliate_seed(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.patch("/api/v1/ecommerce-ops/affiliates/{seed_id}")
def api_update_ecommerce_affiliate(seed_id: str, payload: dict[str, Any]):
    try:
        return {"data": ecommerce_ops.update_affiliate_seed(seed_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/ecommerce-ops/affiliates/{seed_id}")
def api_delete_ecommerce_affiliate(seed_id: str):
    ok = ecommerce_ops.delete_affiliate_seed(seed_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "达人寄样记录不存在"}})
    return {"data": {"deleted": True, "id": seed_id}}


# ---------------------------------------------------------------------------
# 社媒扩展：新号 7/14 天阶梯养号剧本库 API
# ---------------------------------------------------------------------------

@app.get("/api/v1/social-ops/warmup")
def api_list_social_warmup():
    return {"data": social_ops.list_warmup_plans()}


@app.post("/api/v1/social-ops/warmup", status_code=201)
def api_enroll_social_warmup(payload: dict[str, Any]):
    try:
        return {"data": social_ops.enroll_warmup_plan(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.post("/api/v1/social-ops/warmup/templates", status_code=201)
def api_create_custom_warmup_template(payload: dict[str, Any]):
    try:
        return {"data": social_ops.save_custom_warmup_template(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.put("/api/v1/social-ops/warmup/templates/{tpl_key}")
def api_update_custom_warmup_template(tpl_key: str, payload: dict[str, Any]):
    try:
        return {"data": social_ops.save_custom_warmup_template(payload, tpl_key=tpl_key)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.delete("/api/v1/social-ops/warmup/templates/{tpl_key}")
def api_delete_custom_warmup_template(tpl_key: str):
    try:
        ok = social_ops.delete_custom_warmup_template(tpl_key)
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "自定义模版不存在"}})
    return {"data": {"deleted": True, "key": tpl_key}}


@app.patch("/api/v1/social-ops/warmup/{plan_id}")
def api_update_social_warmup(plan_id: str, payload: dict[str, Any]):
    try:
        return {"data": social_ops.update_warmup_plan(plan_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/social-ops/warmup/{plan_id}/advance")
def api_advance_social_warmup(plan_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        return {
            "data": social_ops.advance_warmup_day(
                plan_id, auto_launch_slice=bool(body.get("auto_launch_slice", False))
            )
        }
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/social-ops/warmup/{plan_id}/schedule-week", status_code=201)
def api_schedule_warmup_week(plan_id: str, payload: dict[str, Any] | None = None):
    body = payload or {}
    try:
        return {
            "data": social_ops.generate_warmup_calendar_tasks(
                plan_id, days_ahead=int(body.get("days_ahead") or 5)
            )
        }
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.delete("/api/v1/social-ops/warmup/{plan_id}")
def api_delete_social_warmup(plan_id: str):
    ok = social_ops.delete_warmup_plan(plan_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "养号计划不存在"}})
    return {"data": {"deleted": True, "id": plan_id}}


# ---------------------------------------------------------------------------
# AI 防封稳定窗口生成与体检 API
# ---------------------------------------------------------------------------

@app.get("/api/v1/ai-web")
def api_list_ai_web(platform: str = "all", grade: str = "all"):
    return {"data": ai_web_ops.list_dashboard(platform=platform, grade_filter=grade)}


@app.post("/api/v1/ai-web", status_code=201)
def api_create_ai_web(payload: dict[str, Any]):
    try:
        return {"data": ai_web_ops.create_stable_window(payload)}
    except ValueError as exc:
        return JSONResponse(status_code=422, content={"error": {"code": "INVALID_INPUT", "message": str(exc)}})


@app.patch("/api/v1/ai-web/{profile_id}")
def api_update_ai_web(profile_id: str, payload: dict[str, Any]):
    try:
        return {"data": ai_web_ops.update_guard_settings(profile_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/ai-web/check-all")
def api_check_all_ai_web(payload: dict[str, Any] | None = None):
    body = payload or {}
    return {"data": ai_web_ops.check_all_ai_windows(platform=str(body.get("platform") or "all"))}


@app.post("/api/v1/ai-web/{profile_id}/check")
def api_check_ai_web(profile_id: str):
    try:
        return {"data": ai_web_ops.check_ai_window(profile_id)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.post("/api/v1/ai-web/{profile_id}/harden")
def api_harden_ai_web(profile_id: str, payload: dict[str, Any] | None = None):
    try:
        return {"data": ai_web_ops.harden_window(profile_id, payload)}
    except KeyError as exc:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": str(exc)}})


@app.delete("/api/v1/ai-web/{profile_id}")
def api_delete_ai_web(profile_id: str):
    ok = ai_web_ops.remove_from_ai_guard(profile_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "窗口不存在"}})
    return {"data": {"deleted": True, "profile_id": profile_id}}
