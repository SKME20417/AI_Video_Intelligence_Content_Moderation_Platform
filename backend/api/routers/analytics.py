from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Query

from backend.api.dependencies import CurrentUser, DBSession
from backend.schemas.analytics import (
    ModerationFunnelStats,
    PlatformOverviewStats,
    QueueStats,
)
from backend.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/overview",
    response_model=PlatformOverviewStats,
    summary="Platform-level overview statistics",
)
async def get_overview(
    session: DBSession,
    current_user: CurrentUser,
) -> PlatformOverviewStats:
    svc = AnalyticsService(session)
    return await svc.get_platform_overview(current_user.tenant_id)


@router.get(
    "/moderation/funnel",
    response_model=ModerationFunnelStats,
    summary="Moderation funnel breakdown (auto-approve/reject/human review)",
)
async def get_moderation_funnel(
    session: DBSession,
    current_user: CurrentUser,
    days: int = Query(default=7, ge=1, le=90, description="Number of days to look back"),
) -> ModerationFunnelStats:
    svc = AnalyticsService(session)
    from_date = datetime.now(tz=timezone.utc) - timedelta(days=days)
    return await svc.get_moderation_funnel(current_user.tenant_id, from_date=from_date)


@router.get(
    "/queue/stats",
    response_model=QueueStats,
    summary="Human review queue statistics",
)
async def get_queue_stats(
    session: DBSession,
    current_user: CurrentUser,
) -> QueueStats:
    svc = AnalyticsService(session)
    return await svc.get_queue_stats(current_user.tenant_id)
