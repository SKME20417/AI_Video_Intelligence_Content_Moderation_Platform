from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ModerationOutcomeEnum(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    PENDING_HUMAN_REVIEW = "pending_human_review"
    ESCALATED = "escalated"


class AlertSeverityEnum(str, Enum):
    INFO = "info"
    WARNING = "warning"
    HIGH = "high"
    CRITICAL = "critical"


class CategoryScores(BaseModel):
    violence: float = 0.0
    nudity: float = 0.0
    hate_speech: float = 0.0
    hate_symbols: float = 0.0
    weapons: float = 0.0
    drugs: float = 0.0
    toxicity: float = 0.0
    text_hate: float = 0.0
    harassment: float = 0.0
    self_harm: float = 0.0
    extremism: float = 0.0


class ModerationDecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    video_id: uuid.UUID
    outcome: str
    decision_type: str
    scores: dict
    trigger_reason: str | None
    policy_version: int | None
    model_versions: dict | None
    reviewer_id: uuid.UUID | None
    reviewer_notes: str | None
    reviewed_at: datetime | None
    is_appealed: bool
    appeal_outcome: str | None
    created_at: datetime


class HumanReviewRequest(BaseModel):
    outcome: ModerationOutcomeEnum
    notes: str | None = Field(default=None, max_length=4096)


class ReviewQueueItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    video_id: uuid.UUID
    status: str
    severity: str
    priority: int
    assigned_to: uuid.UUID | None
    assigned_at: datetime | None
    sla_deadline: datetime | None
    trigger_summary: dict | None
    created_at: datetime


class PolicyThresholdConfig(BaseModel):
    auto_approve: float = Field(ge=0.0, le=1.0)
    auto_reject: float = Field(ge=0.0, le=1.0)

    def model_post_init(self, __context: object) -> None:
        if self.auto_approve >= self.auto_reject:
            raise ValueError("auto_approve must be less than auto_reject")


class PolicyCreateRequest(BaseModel):
    name: str = Field(max_length=256)
    thresholds: dict[str, PolicyThresholdConfig]
    change_reason: str | None = Field(default=None, max_length=1024)


class PolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    version: int
    is_active: bool
    thresholds: dict
    changed_by: uuid.UUID | None
    change_reason: str | None
    created_at: datetime


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    video_id: uuid.UUID
    severity: str
    category: str
    score: float
    message: str
    acknowledged: bool
    created_at: datetime
