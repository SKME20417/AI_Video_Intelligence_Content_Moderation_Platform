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
    name="backend.workers.audio_inference.run_audio_inference",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    queue="audio_inference",
)
def run_audio_inference(
    self,
    video_id: str,
    tenant_id: str,
    audio_s3_key: str,
) -> dict:
    """Run Whisper ASR + hate speech / toxicity detection on audio segment."""
    logger.info("audio_inference_started", video_id=video_id, audio_key=audio_s3_key)
    try:
        return _run_async(_run_audio_inference_async(video_id, tenant_id, audio_s3_key))
    except Exception as exc:
        logger.error("audio_inference_failed", video_id=video_id, error=str(exc))
        raise self.retry(exc=exc)


async def _run_audio_inference_async(
    video_id: str, tenant_id: str, audio_s3_key: str
) -> dict:
    from backend.core.config import get_settings
    from backend.db.session import get_db_context
    from backend.ml.audio.pipeline import AudioNLPPipeline
    from backend.models.inference import InferenceResult

    settings = get_settings()
    video_uuid = uuid.UUID(video_id)
    tenant_uuid = uuid.UUID(tenant_id)

    pipeline = AudioNLPPipeline()
    result_data = await pipeline.run(
        audio_s3_key=audio_s3_key,
        video_id=video_uuid,
        tenant_id=tenant_uuid,
    )

    async with get_db_context() as session:
        result = InferenceResult(
            video_id=video_uuid,
            tenant_id=tenant_uuid,
            inference_type="audio",
            model_name="audio_nlp_pipeline",
            model_version=str(settings.default_model_version),
            scores=result_data.get("scores", {}),
            detections=result_data.get("transcript_segments"),
            max_score=max(result_data.get("scores", {0: 0.0}).values())
            if result_data.get("scores")
            else 0.0,
        )
        session.add(result)

    logger.info(
        "audio_inference_completed",
        video_id=video_id,
        scores=result_data.get("scores"),
        language=result_data.get("language"),
    )
    return result_data
