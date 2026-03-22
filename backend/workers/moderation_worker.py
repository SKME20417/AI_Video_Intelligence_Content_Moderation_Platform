from __future__ import annotations

import asyncio
import uuid

from backend.core.logging import get_logger
from backend.workers.app import celery_app

logger = get_logger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    name="backend.workers.moderation_worker.run_moderation_evaluation",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
    queue="moderation",
)
def run_moderation_evaluation(
    self,
    video_id: str,
    tenant_id: str,
    vision_scores: dict | None = None,
    audio_scores: dict | None = None,
) -> dict:
    """Merge vision + audio scores and apply moderation policy."""
    logger.info("moderation_evaluation_started", video_id=video_id)
    try:
        return _run_async(
            _run_moderation_async(video_id, tenant_id, vision_scores, audio_scores)
        )
    except Exception as exc:
        logger.error("moderation_evaluation_failed", video_id=video_id, error=str(exc))
        raise self.retry(exc=exc)


async def _run_moderation_async(
    video_id: str,
    tenant_id: str,
    vision_scores: dict | None,
    audio_scores: dict | None,
) -> dict:
    from backend.core.config import get_settings
    from backend.db.session import get_db_context
    from backend.models.video import VideoStatus
    from backend.repositories.moderation_repository import (
        AlertRepository,
        ModerationDecisionRepository,
        PolicyRepository,
        ReviewQueueRepository,
    )
    from backend.repositories.video_repository import VideoRepository
    from backend.services.kafka_producer import VideoEventProducer
    from backend.services.moderation_service import ModerationService

    settings = get_settings()
    video_uuid = uuid.UUID(video_id)
    tenant_uuid = uuid.UUID(tenant_id)

    # Merge scores — take the max score per category across vision and audio
    merged_scores: dict[str, float] = {}
    for scores in (vision_scores or {}, audio_scores or {}):
        for category, score in scores.items():
            merged_scores[category] = max(merged_scores.get(category, 0.0), score)

    async with get_db_context() as session:
        svc = ModerationService(
            decision_repo=ModerationDecisionRepository(session),
            queue_repo=ReviewQueueRepository(session),
            policy_repo=PolicyRepository(session),
            alert_repo=AlertRepository(session),
            video_repo=VideoRepository(session),
            kafka_producer=VideoEventProducer(),
        )

        decision = await svc.apply_moderation_decision(
            video_id=video_uuid,
            tenant_id=tenant_uuid,
            scores=merged_scores,
            model_versions={"pipeline_version": str(settings.default_model_version)},
        )

        # Update video status
        video_repo = VideoRepository(session)
        await video_repo.update_status(video_uuid, VideoStatus(decision.outcome))

    logger.info(
        "moderation_evaluation_completed",
        video_id=video_id,
        outcome=decision.outcome,
    )
    return {"video_id": video_id, "outcome": decision.outcome, "scores": merged_scores}
