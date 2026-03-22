from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ModerationOutcome(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    PENDING_HUMAN_REVIEW = "pending_human_review"
    ESCALATED = "escalated"


class ModerationDecisionType(str, Enum):
    AUTOMATED = "automated"
    HUMAN = "human"
    APPEAL = "appeal"
    OVERRIDE = "override"


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    HIGH = "high"
    CRITICAL = "critical"


class ReviewStatus(str, Enum):
    QUEUED = "queued"
    IN_REVIEW = "in_review"
    COMPLETED = "completed"
    ESCALATED = "escalated"
    SKIPPED = "skipped"


class ModerationDecision(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "moderation_decisions"

    video_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False, unique=True, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    outcome: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    decision_type: Mapped[str] = mapped_column(String(50), nullable=False, default=ModerationDecisionType.AUTOMATED.value)

    # Scores per category (0.0 – 1.0)
    scores: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    # Which rule/threshold triggered this decision
    trigger_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    policy_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_versions: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Human review fields
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    review_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Appeal
    is_appealed: Mapped[bool] = mapped_column(Boolean, default=False)
    appeal_outcome: Mapped[str | None] = mapped_column(String(50), nullable=True)

    video: Mapped["Video"] = relationship("Video", back_populates="moderation_decision")

    def __repr__(self) -> str:
        return f"<ModerationDecision video={self.video_id} outcome={self.outcome}>"


class ReviewQueueItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "review_queue_items"

    video_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    status: Mapped[str] = mapped_column(String(50), nullable=False, default=ReviewStatus.QUEUED.value, index=True)
    severity: Mapped[str] = mapped_column(String(50), nullable=False, default=AlertSeverity.WARNING.value, index=True)
    priority: Mapped[int] = mapped_column(Integer, default=0, index=True)

    assigned_to: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    assigned_at: Mapped[datetime | None] = mapped_column(nullable=True)
    sla_deadline: Mapped[datetime | None] = mapped_column(nullable=True)

    # Snapshot of trigger data for reviewer context
    trigger_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)


class ModerationPolicy(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "moderation_policies"

    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Category thresholds: {category: {auto_approve: float, auto_reject: float}}
    thresholds: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    # Policy metadata
    changed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ModerationAlert(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "moderation_alerts"

    video_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    severity: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(128), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(nullable=True)
