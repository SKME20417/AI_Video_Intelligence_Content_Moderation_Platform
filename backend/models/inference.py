from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import BigInteger, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class InferenceType(str, Enum):
    VISION = "vision"
    AUDIO = "audio"
    OCR = "ocr"
    FINGERPRINT = "fingerprint"


class InferenceResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Stores raw inference output per video per model."""

    __tablename__ = "inference_results"

    video_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    inference_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)

    # Frame-level or segment-level reference
    frame_timestamp_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    segment_id: Mapped[str | None] = mapped_column(String(256), nullable=True)

    # Scores per category
    scores: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    # Raw detections (bboxes, labels, etc.)
    detections: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    # Performance metrics
    inference_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    batch_size: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Aggregated max scores across all frames/segments (for quick queries)
    max_score: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    top_category: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    video: Mapped["Video"] = relationship("Video", back_populates="inference_results")  # noqa: F821

    def __repr__(self) -> str:
        return (
            f"<InferenceResult video={self.video_id} "
            f"model={self.model_name} type={self.inference_type}>"
        )


class VideoFingerprint(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Stores perceptual and semantic fingerprints for duplicate detection."""

    __tablename__ = "video_fingerprints"

    video_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, unique=True, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    # Perceptual hash (hex string of 64-bit hash)
    phash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    audio_fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)

    # CLIP embedding stored as vector — uses pgvector
    # Actual vector column added via Alembic migration with pgvector type
    clip_embedding_json: Mapped[list | None] = mapped_column(JSONB, nullable=True)


class SimilarityMatch(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Records when a video matches another (duplicate or similar content)."""

    __tablename__ = "similarity_matches"

    video_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    matched_video_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    match_type: Mapped[str] = mapped_column(String(64), nullable=False)
    phash_distance: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clip_similarity: Mapped[float | None] = mapped_column(Float, nullable=True)
    audio_similarity: Mapped[float | None] = mapped_column(Float, nullable=True)

    is_flagged_content_match: Mapped[bool] = mapped_column(default=False, index=True)
