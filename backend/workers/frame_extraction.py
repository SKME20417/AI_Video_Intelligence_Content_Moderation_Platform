from __future__ import annotations

import asyncio
import io
import os
import tempfile
import uuid
from pathlib import Path

import cv2
import ffmpeg
import imagehash
import numpy as np
from PIL import Image

from backend.core.config import get_settings
from backend.core.logging import get_logger
from backend.models.video import VideoStatus
from backend.workers.app import celery_app

logger = get_logger(__name__)
settings = get_settings()


def _run_async(coro):
    """Run async coroutine from a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    name="backend.workers.frame_extraction.extract_frames",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    queue="frame_extraction",
)
def extract_frames(
    self,
    video_id: str,
    tenant_id: str,
    s3_key: str,
) -> dict:
    """Download video from S3, extract frames and audio, upload back to S3."""
    logger.info("frame_extraction_started", video_id=video_id, s3_key=s3_key)

    try:
        return _run_async(_extract_frames_async(video_id, tenant_id, s3_key))
    except Exception as exc:
        logger.error("frame_extraction_failed", video_id=video_id, error=str(exc))
        raise self.retry(exc=exc)


async def _extract_frames_async(video_id: str, tenant_id: str, s3_key: str) -> dict:
    from backend.db.session import get_db_context
    from backend.repositories.video_repository import VideoRepository
    from backend.services.kafka_producer import VideoEventProducer
    from backend.services.storage_service import StorageService

    storage = StorageService()
    kafka = VideoEventProducer()

    video_uuid = uuid.UUID(video_id)
    tenant_uuid = uuid.UUID(tenant_id)

    with tempfile.TemporaryDirectory() as tmpdir:
        # --- Download video from S3 ---
        local_video_path = os.path.join(tmpdir, "input.mp4")
        await _download_from_s3(storage, s3_key, local_video_path)

        # --- Probe video metadata ---
        probe = ffmpeg.probe(local_video_path)
        video_stream = next(
            (s for s in probe["streams"] if s["codec_type"] == "video"), None
        )
        audio_stream = next(
            (s for s in probe["streams"] if s["codec_type"] == "audio"), None
        )

        duration = float(probe["format"].get("duration", 0))
        width = int(video_stream.get("width", 0)) if video_stream else 0
        height = int(video_stream.get("height", 0)) if video_stream else 0
        fps_str = video_stream.get("r_frame_rate", "25/1") if video_stream else "25/1"
        fps_num, fps_den = map(int, fps_str.split("/"))
        fps = fps_num / fps_den if fps_den else 25.0

        # --- Check duration limit ---
        if duration > settings.max_video_duration_seconds:
            raise ValueError(
                f"Video duration {duration:.1f}s exceeds limit {settings.max_video_duration_seconds}s"
            )

        # --- Extract frames ---
        frames_dir = os.path.join(tmpdir, "frames")
        os.makedirs(frames_dir, exist_ok=True)

        (
            ffmpeg
            .input(local_video_path)
            .filter("fps", fps=settings.frame_extraction_fps)
            .filter("select", "gt(scene,0.3)")
            .output(os.path.join(frames_dir, "%08d.jpg"), q=2)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )

        frame_files = sorted(Path(frames_dir).glob("*.jpg"))

        # --- Compute perceptual hash from first frame ---
        phash_value = None
        if frame_files:
            img = Image.open(frame_files[0])
            phash_value = str(imagehash.phash(img))

        # --- Upload frames to S3 ---
        frame_s3_keys = []
        frame_timestamps_ms = []
        for i, frame_path in enumerate(frame_files):
            timestamp_ms = int(i * (1000 / settings.frame_extraction_fps))
            with open(frame_path, "rb") as f:
                frame_data = f.read()
            s3_frame_key = await storage.upload_frame(
                frame_data=frame_data,
                video_id=video_uuid,
                timestamp_ms=timestamp_ms,
                tenant_id=tenant_uuid,
            )
            frame_s3_keys.append(s3_frame_key)
            frame_timestamps_ms.append(timestamp_ms)

        # --- Extract audio ---
        audio_s3_keys = []
        if audio_stream:
            audio_dir = os.path.join(tmpdir, "audio")
            os.makedirs(audio_dir, exist_ok=True)
            audio_path = os.path.join(audio_dir, "audio.wav")

            (
                ffmpeg
                .input(local_video_path)
                .output(audio_path, ar=16000, ac=1, format="wav")
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )

            with open(audio_path, "rb") as f:
                audio_data = f.read()
            audio_s3_key = await storage.upload_audio_segment(
                audio_data=audio_data,
                video_id=video_uuid,
                segment_id="full",
                tenant_id=tenant_uuid,
            )
            audio_s3_keys.append(audio_s3_key)

        # --- Update video record in DB ---
        async with get_db_context() as session:
            repo = VideoRepository(session)
            video = await repo.get_by_id(video_uuid)
            if video:
                await repo.update(
                    video,
                    status=VideoStatus.INFERRING.value,
                    frames_extracted=len(frame_files),
                    audio_segments=len(audio_s3_keys),
                    duration_seconds=duration,
                    width=width,
                    height=height,
                    fps=fps,
                    phash=phash_value,
                )

        # --- Publish Kafka events ---
        if frame_s3_keys:
            await kafka.publish_frames_extracted(
                video_id=video_uuid,
                tenant_id=tenant_uuid,
                frame_s3_keys=frame_s3_keys,
                frame_timestamps_ms=frame_timestamps_ms,
            )

        logger.info(
            "frame_extraction_completed",
            video_id=video_id,
            frames=len(frame_s3_keys),
            duration_seconds=duration,
        )

        return {
            "video_id": video_id,
            "frames_extracted": len(frame_s3_keys),
            "audio_segments": len(audio_s3_keys),
            "duration_seconds": duration,
            "phash": phash_value,
        }


async def _download_from_s3(storage: "StorageService", s3_key: str, local_path: str) -> None:
    import aioboto3
    from backend.core.config import get_settings
    s = get_settings()
    session = aioboto3.Session(
        aws_access_key_id=s.aws_access_key_id,
        aws_secret_access_key=s.aws_secret_access_key,
        region_name=s.aws_region,
    )
    kwargs = {}
    if s.s3_endpoint_url:
        kwargs["endpoint_url"] = s.s3_endpoint_url
    async with session.client("s3", **kwargs) as s3_client:
        await s3_client.download_file(s.s3_bucket_videos_raw, s3_key, local_path)
