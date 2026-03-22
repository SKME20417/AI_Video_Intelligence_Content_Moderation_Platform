from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import and_, func, select, update

from backend.models.moderation import (
    ModerationAlert,
    ModerationDecision,
    ModerationPolicy,
    ReviewQueueItem,
    ReviewStatus,
)
from backend.repositories.base import BaseRepository


class ModerationDecisionRepository(BaseRepository[ModerationDecision]):
    def __init__(self, session) -> None:
        super().__init__(ModerationDecision, session)

    async def get_by_video_id(self, video_id: uuid.UUID) -> ModerationDecision | None:
        result = await self.session.execute(
            select(ModerationDecision).where(ModerationDecision.video_id == video_id)
        )
        return result.scalar_one_or_none()

    async def get_decisions_by_tenant(
        self,
        tenant_id: uuid.UUID,
        outcome: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[ModerationDecision], int]:
        filters = [ModerationDecision.tenant_id == tenant_id]
        if outcome:
            filters.append(ModerationDecision.outcome == outcome)
        return await self.get_all(offset=offset, limit=limit, filters=filters)


class ReviewQueueRepository(BaseRepository[ReviewQueueItem]):
    def __init__(self, session) -> None:
        super().__init__(ReviewQueueItem, session)

    async def get_queued_items(
        self,
        tenant_id: uuid.UUID,
        severity: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[ReviewQueueItem], int]:
        filters = [
            ReviewQueueItem.tenant_id == tenant_id,
            ReviewQueueItem.status.in_([ReviewStatus.QUEUED.value, ReviewStatus.IN_REVIEW.value]),
        ]
        if severity:
            filters.append(ReviewQueueItem.severity == severity)
        return await self.get_all(offset=offset, limit=limit, filters=filters)

    async def assign_to_reviewer(
        self, item_id: uuid.UUID, reviewer_id: uuid.UUID
    ) -> None:
        await self.session.execute(
            update(ReviewQueueItem)
            .where(ReviewQueueItem.id == item_id)
            .values(
                assigned_to=reviewer_id,
                assigned_at=datetime.now(tz=timezone.utc),
                status=ReviewStatus.IN_REVIEW.value,
            )
        )

    async def complete_review(self, item_id: uuid.UUID) -> None:
        await self.session.execute(
            update(ReviewQueueItem)
            .where(ReviewQueueItem.id == item_id)
            .values(
                status=ReviewStatus.COMPLETED.value,
                completed_at=datetime.now(tz=timezone.utc),
            )
        )

    async def get_queue_depth(self, tenant_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count(ReviewQueueItem.id)).where(
                and_(
                    ReviewQueueItem.tenant_id == tenant_id,
                    ReviewQueueItem.status == ReviewStatus.QUEUED.value,
                )
            )
        )
        return result.scalar_one()


class PolicyRepository(BaseRepository[ModerationPolicy]):
    def __init__(self, session) -> None:
        super().__init__(ModerationPolicy, session)

    async def get_active_policy(self, tenant_id: uuid.UUID) -> ModerationPolicy | None:
        result = await self.session.execute(
            select(ModerationPolicy)
            .where(
                and_(
                    ModerationPolicy.tenant_id == tenant_id,
                    ModerationPolicy.is_active == True,
                )
            )
            .order_by(ModerationPolicy.version.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()


class AlertRepository(BaseRepository[ModerationAlert]):
    def __init__(self, session) -> None:
        super().__init__(ModerationAlert, session)

    async def get_active_alerts(
        self, tenant_id: uuid.UUID, severity: str | None = None
    ) -> list[ModerationAlert]:
        filters = [
            ModerationAlert.tenant_id == tenant_id,
            ModerationAlert.acknowledged == False,
        ]
        if severity:
            filters.append(ModerationAlert.severity == severity)
        items, _ = await self.get_all(filters=filters, limit=100)
        return items
