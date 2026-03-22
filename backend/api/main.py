from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app

from backend.api.middleware import CorrelationIDMiddleware, RequestLoggingMiddleware
from backend.api.routers import analytics, auth, health, moderation, videos
from backend.core.config import get_settings
from backend.core.exceptions import VIPBaseException
from backend.core.logging import configure_logging, get_logger

settings = get_settings()
configure_logging(log_level=settings.log_level, json_logs=not settings.debug)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger.info("application_starting", version=settings.app_version, env=settings.app_env)

    # Startup: warm up DB connection pool
    from backend.db.session import get_engine
    engine = get_engine()
    async with engine.connect():
        pass
    logger.info("database_pool_ready")

    # Startup: start Kafka producer
    from backend.services.kafka_producer import get_kafka_producer
    try:
        await get_kafka_producer()
        logger.info("kafka_producer_ready")
    except Exception as exc:
        logger.warning("kafka_producer_unavailable", error=str(exc))

    # Startup: Sentry
    if settings.sentry_enabled and settings.sentry_dsn != "PLACEHOLDER_SENTRY_DSN":
        import sentry_sdk
        sentry_sdk.init(dsn=settings.sentry_dsn, environment=settings.app_env)
        logger.info("sentry_initialized")

    yield

    # Shutdown: close resources
    from backend.services.kafka_producer import close_kafka_producer
    await close_kafka_producer()

    from backend.db.session import close_db
    await close_db()

    logger.info("application_shutdown")


app = FastAPI(
    title="AI Video Intelligence & Content Moderation Platform",
    description=(
        "Enterprise-grade platform for video content analysis, "
        "real-time moderation, and AI-powered safety decisions."
    ),
    version=settings.app_version,
    docs_url="/api/docs" if not settings.is_production else None,
    redoc_url="/api/redoc" if not settings.is_production else None,
    openapi_url="/api/openapi.json" if not settings.is_production else None,
    lifespan=lifespan,
)

# ── Middleware (order matters — outermost wraps all) ──────────────────────────
app.add_middleware(CorrelationIDMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Correlation-ID"],
)

# ── Prometheus metrics endpoint ───────────────────────────────────────────────
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(videos.router, prefix="/api/v1")
app.include_router(moderation.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")


# ── Global exception handlers ─────────────────────────────────────────────────


@app.exception_handler(VIPBaseException)
async def vip_exception_handler(request: Request, exc: VIPBaseException) -> JSONResponse:
    logger.warning(
        "domain_exception",
        error_code=exc.error_code,
        message=exc.message,
        path=request.url.path,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error_code": exc.error_code,
            "message": exc.message,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error_code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred.",
        },
    )
