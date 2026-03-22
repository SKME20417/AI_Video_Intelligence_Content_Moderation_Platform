from __future__ import annotations

from celery import Celery
from celery.signals import worker_init, worker_shutdown

from backend.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "vip_workers",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "backend.workers.frame_extraction",
        "backend.workers.vision_inference",
        "backend.workers.audio_inference",
        "backend.workers.moderation_worker",
        "backend.workers.fingerprint_worker",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_time_limit=settings.celery_task_time_limit,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "backend.workers.frame_extraction.*": {"queue": "frame_extraction"},
        "backend.workers.vision_inference.*": {"queue": "vision_inference"},
        "backend.workers.audio_inference.*": {"queue": "audio_inference"},
        "backend.workers.moderation_worker.*": {"queue": "moderation"},
        "backend.workers.fingerprint_worker.*": {"queue": "frame_extraction"},
    },
    task_default_queue="moderation",
    broker_connection_retry_on_startup=True,
)


@worker_init.connect
def on_worker_init(**kwargs) -> None:
    import structlog
    from backend.core.logging import configure_logging
    configure_logging(log_level=settings.log_level, json_logs=not settings.debug)
    logger = structlog.get_logger()
    logger.info("celery_worker_initialized")


@worker_shutdown.connect
def on_worker_shutdown(**kwargs) -> None:
    import structlog
    logger = structlog.get_logger()
    logger.info("celery_worker_shutdown")
