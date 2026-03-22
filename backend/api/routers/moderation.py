from __future__ import annotations

import math
import uuid

from fastapi import APIRouter, Query, status

from backend.api.dependencies import AdminUser, CurrentUser, DBSession, ReviewerUser
from backend.repositories.moderation_repository import (
    AlertRepository,
    ModerationDecisionRepository,
    PolicyRepository,
    ReviewQueueRepository,
)
from backend.repositories.video_repository import VideoRepository
from backend.schemas.moderation import (
    AlertResponse,
    HumanReviewRequest,
    ModerationDecisionResponse,
    PolicyCreateRequest,
    PolicyResponse,
    ReviewQueueItemResponse,
)
from backend.schemas.common import PaginatedResponse
from backend.services.kafka_producer import VideoEventProducer
from backend.services.moderation_service import ModerationService

router = APIRouter(prefix="/moderation", tags=["Moderation"])


@router.get(
    "/queue",
    response_model=PaginatedResponse[ReviewQueueItemResponse],
    summary="Get human review queue",
)
async def get_review_queue(
    session: DBSession,
    current_user: ReviewerUser,
    severity: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedResponse[ReviewQueueItemResponse]:
    repo = ReviewQueueRepository(session)
    offset = (page - 1) * page_size
    items, total = await repo.get_queued_items(
        tenant_id=current_user.tenant_id,
        severity=severity,
        offset=offset,
        limit=page_size,
    )
    return PaginatedResponse(
        items=[ReviewQueueItemResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total > 0 else 0,
    )


@router.post(
    "/queue/{item_id}/assign",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Assign a review queue item to the current reviewer",
)
async def assign_queue_item(
    item_id: uuid.UUID,
    session: DBSession,
    current_user: ReviewerUser,
) -> None:
    repo = ReviewQueueRepository(session)
    await repo.assign_to_reviewer(item_id, current_user.user_id)


@router.post(
    "/videos/{video_id}/review",
    response_model=ModerationDecisionResponse,
    summary="Submit a human review decision for a video",
)
async def submit_review(
    video_id: uuid.UUID,
    body: HumanReviewRequest,
    session: DBSession,
    current_user: ReviewerUser,
) -> ModerationDecisionResponse:
    svc = ModerationService(
        decision_repo=ModerationDecisionRepository(session),
        queue_repo=ReviewQueueRepository(session),
        policy_repo=PolicyRepository(session),
        alert_repo=AlertRepository(session),
        video_repo=VideoRepository(session),
        kafka_producer=VideoEventProducer(),
    )
    decision = await svc.submit_human_review(
        video_id=video_id,
        tenant_id=current_user.tenant_id,
        reviewer_id=current_user.user_id,
        outcome=body.outcome.value,
        notes=body.notes,
    )
    return ModerationDecisionResponse.model_validate(decision)


@router.get(
    "/videos/{video_id}/decision",
    response_model=ModerationDecisionResponse,
    summary="Get the moderation decision for a video",
)
async def get_decision(
    video_id: uuid.UUID,
    session: DBSession,
    current_user: CurrentUser,
) -> ModerationDecisionResponse:
    from backend.core.exceptions import ModerationDecisionNotFoundError
    repo = ModerationDecisionRepository(session)
    decision = await repo.get_by_video_id(video_id)
    if not decision:
        raise ModerationDecisionNotFoundError(video_id=str(video_id))
    return ModerationDecisionResponse.model_validate(decision)


@router.get(
    "/alerts",
    response_model=list[AlertResponse],
    summary="Get active alerts for the tenant",
)
async def get_alerts(
    session: DBSession,
    current_user: ReviewerUser,
    severity: str | None = Query(default=None),
) -> list[AlertResponse]:
    repo = AlertRepository(session)
    alerts = await repo.get_active_alerts(
        tenant_id=current_user.tenant_id, severity=severity
    )
    return [AlertResponse.model_validate(a) for a in alerts]


@router.post(
    "/alerts/{alert_id}/acknowledge",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Acknowledge a moderation alert",
)
async def acknowledge_alert(
    alert_id: uuid.UUID,
    session: DBSession,
    current_user: ReviewerUser,
) -> None:
    from datetime import datetime, timezone
    from backend.core.exceptions import VIPBaseException
    from backend.repositories.moderation_repository import AlertRepository
    repo = AlertRepository(session)
    alert = await repo.get_by_id(alert_id)
    if not alert:
        raise VIPBaseException("Alert not found")
    await repo.update(
        alert,
        acknowledged=True,
        acknowledged_by=current_user.user_id,
        acknowledged_at=datetime.now(tz=timezone.utc),
    )


# ── Policy Management ─────────────────────────────────────────────────────────


@router.get(
    "/policies/active",
    response_model=PolicyResponse,
    summary="Get the active moderation policy for this tenant",
)
async def get_active_policy(
    session: DBSession,
    current_user: CurrentUser,
) -> PolicyResponse:
    from backend.core.exceptions import PolicyNotFoundError
    repo = PolicyRepository(session)
    policy = await repo.get_active_policy(current_user.tenant_id)
    if not policy:
        raise PolicyNotFoundError()
    return PolicyResponse.model_validate(policy)


@router.post(
    "/policies",
    response_model=PolicyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new moderation policy version (admin only)",
)
async def create_policy(
    body: PolicyCreateRequest,
    session: DBSession,
    current_user: AdminUser,
) -> PolicyResponse:
    from backend.models.moderation import ModerationPolicy
    from sqlalchemy import update
    # Deactivate existing active policy
    await session.execute(
        update(ModerationPolicy)
        .where(
            ModerationPolicy.tenant_id == current_user.tenant_id,
            ModerationPolicy.is_active == True,
        )
        .values(is_active=False)
    )
    # Get next version number
    repo = PolicyRepository(session)
    existing, _ = await repo.get_all(
        filters=[ModerationPolicy.tenant_id == current_user.tenant_id]
    )
    next_version = max((p.version for p in existing), default=0) + 1

    policy = ModerationPolicy(
        tenant_id=current_user.tenant_id,
        name=body.name,
        version=next_version,
        is_active=True,
        thresholds={k: v.model_dump() for k, v in body.thresholds.items()},
        changed_by=current_user.user_id,
        change_reason=body.change_reason,
    )
    created = await repo.create(policy)
    return PolicyResponse.model_validate(created)
