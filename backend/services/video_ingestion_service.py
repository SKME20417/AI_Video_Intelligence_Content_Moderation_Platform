from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from io import BytesIO

import magic
from fastapi import UploadFile

from backend.core.config import get_settings
from backend.core.exceptions import (
    UnsupportedVideoFormatError,
    VideoDurationLimitExceededError,
    VideoSizeLimitExceededError,
    VideoUploadError,
    VideoValidationError,
)
from backend.core.logging import get_logger
from backend.models.video import Video, VideoSource, VideoStatus
from backend.repositories.video_repository import VideoRepository
from backend.services.kafka_producer import VideoEventProducer
from backend.services.storage_service import StorageService

logger = get_logger(__name__)

ALLOWED_MIME_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/x-msvideo",
    "video/x-matroska",
    "video/webm",
    "video/mpeg",
    "video/3gpp",
}

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".mpeg", ".3gp"}


class VideoIngestionService:
    def __init__(
        self,
        video_repo: VideoRepository,
        storage_service: StorageService,
        kafka_producer: VideoEventProducer,
    ) -> None:
        self._video_repo = video_repo
        self._storage = storage_service
        self._kafka = kafka_producer
        self._settings = get_settings()

    async def ingest_upload(
        self,
        upload_file: UploadFile,
        tenant_id: uuid.UUID,
        uploader_id: uuid.UUID,
        title: str | None = None,
        description: str | None = None,
    ) -> Video:
        """Validate, store, and register a video upload. Dispatches processing pipeline."""
        video_id = uuid.uuid4()

        logger.info(
            "video_ingest_started",
            video_id=str(video_id),
            tenant_id=str(tenant_id),
            filename=upload_file.filename,
        )

        # --- Read file into memory for validation (max 10 MB header check) ---
        header_bytes = await upload_file.read(1024 * 1024)  # 1 MB for MIME detection
        await upload_file.seek(0)

        # --- Validate MIME type via magic bytes ---
        detected_mime = magic.from_buffer(header_bytes, mime=True)
        if detected_mime not in ALLOWED_MIME_TYPES:
            raise UnsupportedVideoFormatError(
                f"Detected MIME type '{detected_mime}' is not supported.",
                detected_mime=detected_mime,
            )

        # --- Validate file size ---
        content_length = upload_file.size
        if content_length and content_length > self._settings.max_video_size_mb * 1024 * 1024:
            raise VideoSizeLimitExceededError(
                f"File exceeds maximum size of {self._settings.max_video_size_mb} MB.",
                size_bytes=content_length,
            )

        # --- Create DB record ---
        video = Video(
            id=video_id,
            tenant_id=tenant_id,
            uploader_id=uploader_id,
            title=title or upload_file.filename,
            description=description,
            source=VideoSource.UPLOAD.value,
            status=VideoStatus.INGESTING.value,
            original_filename=upload_file.filename,
            mime_type=detected_mime,
            file_size_bytes=content_length,
        )
        await self._video_repo.create(video)

        # --- Upload to S3 ---
        try:
            s3_key = await self._storage.upload_video(
                file_obj=upload_file.file,
                video_id=video_id,
                filename=upload_file.filename or f"{video_id}.mp4",
                content_type=detected_mime,
                tenant_id=tenant_id,
            )
        except Exception as exc:
            await self._video_repo.update_status(video_id, VideoStatus.FAILED)
            raise VideoUploadError(f"S3 upload failed: {exc}") from exc

        # --- Update record with S3 key ---
        await self._video_repo.update(
            video,
            s3_key_raw=s3_key,
            status=VideoStatus.EXTRACTING.value,
            processing_started_at=datetime.now(tz=timezone.utc),
        )

        # --- Publish Kafka event to trigger processing pipeline ---
        await self._kafka.publish_video_ingested(
            video_id=video_id,
            tenant_id=tenant_id,
            s3_key=s3_key,
            duration_seconds=None,  # Unknown until FFmpeg probe
            source=VideoSource.UPLOAD.value,
        )

        logger.info(
            "video_ingest_completed",
            video_id=str(video_id),
            s3_key=s3_key,
        )
        return video
