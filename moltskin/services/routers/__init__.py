"""Modular FastAPI APIRouter package extracted from ``moltskin.services.core.main``."""

from __future__ import annotations

from .ai_web import router as ai_web_router
from .backup_sync import router as backup_sync_router
from .cookies import router as cookies_router
from .ecommerce_ops import router as ecommerce_ops_router
from .extensions import router as extensions_router
from .groups import router as groups_router
from .jobs import router as jobs_router
from .memory_pool import router as memory_pool_router
from .proxies import router as proxies_router
from .schedules import router as schedules_router
from .scraper_ops import router as scraper_ops_router
from .sessions_logs import router as sessions_logs_router
from .social_ops import router as social_ops_router

ALL_ROUTERS = (
    groups_router,
    proxies_router,
    sessions_logs_router,
    cookies_router,
    extensions_router,
    jobs_router,
    schedules_router,
    backup_sync_router,
    memory_pool_router,
    social_ops_router,
    scraper_ops_router,
    ecommerce_ops_router,
    ai_web_router,
)

__all__ = [
    "ALL_ROUTERS",
    "ai_web_router",
    "backup_sync_router",
    "cookies_router",
    "ecommerce_ops_router",
    "extensions_router",
    "groups_router",
    "jobs_router",
    "memory_pool_router",
    "proxies_router",
    "schedules_router",
    "scraper_ops_router",
    "sessions_logs_router",
    "social_ops_router",
]
