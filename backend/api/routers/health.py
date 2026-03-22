from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from backend.api.dependencies import DBSession
from backend.core.config import get_settings

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Health check")
async def health_check(session: DBSession) -> dict:
    settings = get_settings()

    # Check DB
    db_ok = False
    try:
        await session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    return {
        "status": "ok" if db_ok else "degraded",
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "version": settings.app_version,
        "environment": settings.app_env,
        "checks": {
            "database": "ok" if db_ok else "error",
        },
    }


@router.get("/ready", summary="Readiness probe")
async def readiness() -> dict:
    return {"ready": True}
