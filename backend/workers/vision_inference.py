from __future__ import annotations

import asyncio
import uuid
from typing import Any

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
    name="backend.workers.vision_inference.run_vision_inference",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    queue="vision_inference",
)
def run_vision_inference(
    self,
    video_id: str,
    tenant_id: str,
    frame_s3_keys: list[str],
    frame_timestamps_ms: list[int],
) -> dict:
    """Run CV models on extracted frames via Triton Inference Server."""
    logger.info(
        "vision_inference_started",
        video_id=video_id,
        frame_count=len(frame_s3_keys),
    )
    try:
        return _run_async(
            _run_vision_inference_async(video_id, tenant_id, frame_s3_keys, frame_timestamps_ms)
        )
    except Exception as exc:
        logger.error("vision_inference_failed", video_id=video_id, error=str(exc))
        raise self.retry(exc=exc)


async def _run_vision_inference_async(
    video_id: str,
    tenant_id: str,
    frame_s3_keys: list[str],
    frame_timestamps_ms: list[int],
) -> dict:
    from backend.core.config import get_settings
    from backend.db.session import get_db_context
    from backend.ml.vision.pipeline import VisionInferencePipeline
    from backend.models.inference import InferenceResult
    from backend.models.video import VideoStatus
    from backend.repositories.video_repository import VideoRepository

    settings = get_settings()
    video_uuid = uuid.UUID(video_id)
    tenant_uuid = uuid.UUID(tenant_id)

    pipeline = VisionInferencePipeline()

    # Process frames in batches
    batch_size = settings.frame_batch_size
    all_scores: dict[str, list[float]] = {}

    for batch_start in range(0, len(frame_s3_keys), batch_size):
        batch_keys = frame_s3_keys[batch_start : batch_start + batch_size]
        batch_timestamps = frame_timestamps_ms[batch_start : batch_start + batch_size]

        batch_results = await pipeline.run_batch(
            frame_s3_keys=batch_keys,
            frame_timestamps_ms=batch_timestamps,
            video_id=video_uuid,
            tenant_id=tenant_uuid,
        )

        # Aggregate scores across batches
        for category, score in batch_results.items():
            all_scores.setdefault(category, []).append(score)

    # Compute max score per category across all batches
    aggregated_scores = {
        category: max(scores) for category, scores in all_scores.items()
    }

    # Store inference result in DB
    async with get_db_context() as session:
        from backend.repositories.base import BaseRepository
        result = InferenceResult(
            video_id=video_uuid,
            tenant_id=tenant_uuid,
            inference_type="vision",
            model_name="multi_cv_pipeline",
            model_version=str(settings.default_model_version),
            scores=aggregated_scores,
            max_score=max(aggregated_scores.values()) if aggregated_scores else 0.0,
            top_category=max(aggregated_scores, key=aggregated_scores.get)
            if aggregated_scores
            else None,
        )
        session.add(result)

        # Trigger moderation evaluation
        run_moderation_evaluation.delay(
            video_id=video_id,
            tenant_id=tenant_id,
            vision_scores=aggregated_scores,
        )

    logger.info(
        "vision_inference_completed",
        video_id=video_id,
        scores=aggregated_scores,
    )
    return {"video_id": video_id, "scores": aggregated_scores}


# Import here to avoid circular imports
from backend.workers.moderation_worker import run_moderation_evaluation  # noqa: E402
