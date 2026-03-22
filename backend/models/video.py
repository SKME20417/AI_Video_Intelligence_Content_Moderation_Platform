from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import BigInteger, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class VideoStatus(str, Enum):
    PENDING = "pending"
    INGESTING = "ingesting"
    EXTRACTING = "extracting"
    INFERRING = "inferring"
    MODERATING = "moderating"
    APPROVED = "approved"
    REJECTED = "rejected"
    PENDING_REVIEW = "pending_review"
    FAILED = "failed"


class VideoSource(str, Enum):
    UPLOAD = "upload"
    LIVE_STREAM = "live_stream"
    API = "api"
    S3_TRIGGER = "s3_trigger"


class Video(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "videos"

    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    uploader_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)

    # Metadata
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, default=VideoSource.UPLOAD.value)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default=VideoStatus.PENDING.value, index=True)

    # File info
    original_filename: Mapped[str | None] = mapped_column(String(512), nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fps: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Storage keys (S3/MinIO)
    s3_key_raw: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    s3_key_hls_manifest: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    s3_key_thumbnail: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Processing stats
    frames_extracted: Mapped[int | None] = mapped_column(Integer, nullable=True)
    audio_segments: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    processing_completed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    # Fingerprints
    phash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    # External source metadata
    external_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    moderation_decision: Mapped["ModerationDecision | None"] = relationship(
        "ModerationDecision", back_populates="video", uselist=False
    )
    inference_results: Mapped[list["InferenceResult"]] = relationship(
        "InferenceResult", back_populates="video"
    )
    stream_session: Mapped["StreamSession | None"] = relationship(
        "StreamSession", back_populates="video", uselist=False
    )

    def __repr__(self) -> str:
        return f"<Video id={self.id} status={self.status}>"


class StreamSession(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "stream_sessions"

    video_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    stream_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active", index=True)

    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)

    segments_processed: Mapped[int] = mapped_column(Integer, default=0)
    detections_count: Mapped[int] = mapped_column(Integer, default=0)
    suspension_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    video: Mapped["Video"] = relationship("Video", back_populates="stream_session")
