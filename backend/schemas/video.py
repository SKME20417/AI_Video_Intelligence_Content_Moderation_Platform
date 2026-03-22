from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class VideoStatusEnum(str, Enum):
    PENDING = "pending"
    INGESTING = "ingesting"
    EXTRACTING = "extracting"
    INFERRING = "inferring"
    MODERATING = "moderating"
    APPROVED = "approved"
    REJECTED = "rejected"
    PENDING_REVIEW = "pending_review"
    FAILED = "failed"


class VideoUploadMetadata(BaseModel):
    title: str | None = Field(default=None, max_length=512)
    description: str | None = Field(default=None, max_length=4096)


class VideoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    title: str | None
    status: str
    source: str
    original_filename: str | None
    mime_type: str | None
    file_size_bytes: int | None
    duration_seconds: float | None
    width: int | None
    height: int | None
    fps: float | None
    frames_extracted: int | None
    s3_key_thumbnail: str | None
    created_at: datetime
    updated_at: datetime


class VideoDetailResponse(VideoResponse):
    s3_key_raw: str | None
    s3_key_hls_manifest: str | None
    processing_started_at: datetime | None
    processing_completed_at: datetime | None
    audio_segments: int | None
    phash: str | None


class VideoListResponse(BaseModel):
    items: list[VideoResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class VideoStatusUpdate(BaseModel):
    status: VideoStatusEnum


class VideoPresignedURLResponse(BaseModel):
    video_id: uuid.UUID
    stream_url: str
    thumbnail_url: str | None
    expires_in: int
