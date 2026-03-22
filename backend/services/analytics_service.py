from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.moderation import ModerationAlert, ModerationDecision, ModerationOutcome, ReviewQueueItem, ReviewStatus
from backend.models.video import Video, VideoStatus
from backend.schemas.analytics import (
    ModerationFunnelStats,
    PlatformOverviewStats,
    QueueStats,
    TimeSeriesDataPoint,
)


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_platform_overview(self, tenant_id: uuid.UUID) -> PlatformOverviewStats:
        today_start = datetime.now(tz=timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        # Videos processed today
        today_result = await self._session.execute(
            select(func.count(Video.id)).where(
                and_(
                    Video.tenant_id == tenant_id,
                    Video.created_at >= today_start,
                    Video.status.in_(
                        [VideoStatus.APPROVED.value, VideoStatus.REJECTED.value, VideoStatus.PENDING_REVIEW.value]
                    ),
                )
            )
        )
        videos_today = today_result.scalar_one()

        # Total videos
        total_result = await self._session.execute(
            select(func.count(Video.id)).where(
                and_(Video.tenant_id == tenant_id, Video.deleted_at.is_(None))
            )
        )
        total_videos = total_result.scalar_one()

        # Active alerts
        alerts_result = await self._session.execute(
            select(func.count(ModerationAlert.id)).where(
                and_(
                    ModerationAlert.tenant_id == tenant_id,
                    ModerationAlert.acknowledged == False,
                )
            )
        )
        active_alerts = alerts_result.scalar_one()

        # Queue depth
        queue_result = await self._session.execute(
            select(func.count(ReviewQueueItem.id)).where(
                and_(
                    ReviewQueueItem.tenant_id == tenant_id,
                    ReviewQueueItem.status == ReviewStatus.QUEUED.value,
                )
            )
        )
        queue_depth = queue_result.scalar_one()

        # Auto-approval rate
        funnel = await self.get_moderation_funnel(tenant_id)

        return PlatformOverviewStats(
            videos_processed_today=videos_today,
            videos_processed_total=total_videos,
            alerts_active=active_alerts,
            queue_depth=queue_depth,
            auto_approval_rate=funnel.auto_approve_rate,
            avg_processing_seconds=0.0,  # TODO: compute from processing timestamps
        )

    async def get_moderation_funnel(
        self, tenant_id: uuid.UUID, from_date: datetime | None = None
    ) -> ModerationFunnelStats:
        filters = [ModerationDecision.tenant_id == tenant_id]
        if from_date:
            filters.append(ModerationDecision.created_at >= from_date)

        result = await self._session.execute(
            select(
                ModerationDecision.outcome,
                ModerationDecision.decision_type,
                func.count(ModerationDecision.id).label("count"),
            )
            .where(and_(*filters))
            .group_by(ModerationDecision.outcome, ModerationDecision.decision_type)
        )
        rows = result.all()

        counts: dict[str, int] = {}
        for row in rows:
            key = f"{row.outcome}_{row.decision_type}"
            counts[key] = row.count

        total = sum(counts.values())
        auto_approved = counts.get("approved_automated", 0)
        auto_rejected = counts.get("rejected_automated", 0)
        human_approved = counts.get("approved_human", 0)
        human_rejected = counts.get("rejected_human", 0)
        pending = counts.get("pending_human_review_automated", 0)

        def rate(n: int) -> float:
            return round(n / total, 4) if total > 0 else 0.0

        return ModerationFunnelStats(
            total_processed=total,
            auto_approved=auto_approved,
            auto_rejected=auto_rejected,
            pending_review=pending,
            human_approved=human_approved,
            human_rejected=human_rejected,
            auto_approve_rate=rate(auto_approved),
            auto_reject_rate=rate(auto_rejected),
            human_review_rate=rate(pending),
        )

    async def get_queue_stats(self, tenant_id: uuid.UUID) -> QueueStats:
        now = datetime.now(tz=timezone.utc)

        # Depth
        depth_result = await self._session.execute(
            select(func.count(ReviewQueueItem.id)).where(
                and_(
                    ReviewQueueItem.tenant_id == tenant_id,
                    ReviewQueueItem.status == ReviewStatus.QUEUED.value,
                )
            )
        )
        depth = depth_result.scalar_one()

        # SLA breaches
        breach_result = await self._session.execute(
            select(func.count(ReviewQueueItem.id)).where(
                and_(
                    ReviewQueueItem.tenant_id == tenant_id,
                    ReviewQueueItem.status == ReviewStatus.QUEUED.value,
                    ReviewQueueItem.sla_deadline < now,
                )
            )
        )
        breaches = breach_result.scalar_one()

        sla_compliance = round(1.0 - (breaches / depth), 4) if depth > 0 else 1.0

        return QueueStats(
            queue_depth=depth,
            oldest_item_age_minutes=0.0,
            avg_review_time_minutes=0.0,
            items_reviewed_today=0,
            sla_breach_count=breaches,
            sla_compliance_rate=sla_compliance,
        )
