"""Modular FastAPI APIRouter package extracted from ``moltskin.services.core.main``."""

from __future__ import annotations

from .ai_web import router as ai_web_router
from .ecommerce_ops import router as ecommerce_ops_router
from .memory_pool import router as memory_pool_router
from .scraper_ops import router as scraper_ops_router
from .social_ops import router as social_ops_router

ALL_ROUTERS = (
    memory_pool_router,
    social_ops_router,
    scraper_ops_router,
    ecommerce_ops_router,
    ai_web_router,
)

__all__ = [
    "ALL_ROUTERS",
    "ai_web_router",
    "ecommerce_ops_router",
    "memory_pool_router",
    "scraper_ops_router",
    "social_ops_router",
]
