from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from backend.core.config import get_settings
from backend.core.exceptions import (
    ModerationDecisionNotFoundError,
    PolicyNotFoundError,
)
from backend.core.logging import get_logger
from backend.models.moderation import (
    AlertSeverity,
    ModerationAlert,
    ModerationDecision,
    ModerationDecisionType,
    ModerationOutcome,
    ModerationPolicy,
    ReviewQueueItem,
    ReviewStatus,
)
from backend.repositories.moderation_repository import (
    AlertRepository,
    ModerationDecisionRepository,
    PolicyRepository,
    ReviewQueueRepository,
)
from backend.repositories.video_repository import VideoRepository
from backend.services.kafka_producer import VideoEventProducer

logger = get_logger(__name__)

# SLA deadlines per severity (hours)
_SLA_HOURS: dict[str, int] = {
    AlertSeverity.CRITICAL.value: 1,
    AlertSeverity.HIGH.value: 4,
    AlertSeverity.WARNING.value: 24,
    AlertSeverity.INFO.value: 72,
}


class ModerationService:
    def __init__(
        self,
        decision_repo: ModerationDecisionRepository,
        queue_repo: ReviewQueueRepository,
        policy_repo: PolicyRepository,
        alert_repo: AlertRepository,
        video_repo: VideoRepository,
        kafka_producer: VideoEventProducer,
    ) -> None:
        self._decisions = decision_repo
        self._queue = queue_repo
        self._policies = policy_repo
        self._alerts = alert_repo
        self._videos = video_repo
        self._kafka = kafka_producer
        self._settings = get_settings()

    async def apply_moderation_decision(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        scores: dict[str, float],
        model_versions: dict[str, str],
        policy_version: int | None = None,
    ) -> ModerationDecision:
        """Apply moderation policy to inference scores and produce a decision."""
        policy = await self._policies.get_active_policy(tenant_id)

        outcome, trigger_reason, severity = self._evaluate_policy(scores, policy)

        decision = ModerationDecision(
            video_id=video_id,
            tenant_id=tenant_id,
            outcome=outcome.value,
            decision_type=ModerationDecisionType.AUTOMATED.value,
            scores=scores,
            trigger_reason=trigger_reason,
            policy_version=policy_version or (policy.version if policy else None),
            model_versions=model_versions,
        )
        await self._decisions.create(decision)

        if outcome == ModerationOutcome.PENDING_HUMAN_REVIEW:
            await self._create_review_queue_item(video_id, tenant_id, severity, scores)

        if severity in (AlertSeverity.HIGH.value, AlertSeverity.CRITICAL.value):
            top_category = max(scores, key=scores.get)
            await self._create_alert(
                video_id=video_id,
                tenant_id=tenant_id,
                severity=severity,
                category=top_category,
                score=scores[top_category],
            )

        await self._kafka.publish_moderation_decision(
            video_id=video_id,
            tenant_id=tenant_id,
            outcome=outcome.value,
            scores=scores,
            decision_type=ModerationDecisionType.AUTOMATED.value,
        )

        logger.info(
            "moderation_decision_applied",
            video_id=str(video_id),
            outcome=outcome.value,
            trigger=trigger_reason,
        )
        return decision

    def _evaluate_policy(
        self,
        scores: dict[str, float],
        policy: ModerationPolicy | None,
    ) -> tuple[ModerationOutcome, str, str]:
        """Evaluate scores against policy thresholds. Returns (outcome, trigger_reason, severity)."""
        max_score = max(scores.values()) if scores else 0.0
        top_category = max(scores, key=scores.get) if scores else "unknown"

        # Default thresholds if no policy configured
        auto_reject = self._settings.threshold_auto_reject
        auto_approve = self._settings.threshold_auto_approve

        if policy and policy.thresholds:
            cat_thresholds = policy.thresholds.get(top_category, {})
            auto_reject = cat_thresholds.get("auto_reject", auto_reject)
            auto_approve = cat_thresholds.get("auto_approve", auto_approve)

        if max_score >= auto_reject:
            return (
                ModerationOutcome.REJECTED,
                f"Auto-rejected: {top_category}={max_score:.3f} >= {auto_reject}",
                AlertSeverity.HIGH.value if max_score < 0.95 else AlertSeverity.CRITICAL.value,
            )
        elif max_score <= auto_approve:
            return (
                ModerationOutcome.APPROVED,
                f"Auto-approved: max_score={max_score:.3f} <= {auto_approve}",
                AlertSeverity.INFO.value,
            )
        else:
            return (
                ModerationOutcome.PENDING_HUMAN_REVIEW,
                f"Sent to review: {top_category}={max_score:.3f} in review band [{auto_approve}, {auto_reject}]",
                AlertSeverity.WARNING.value if max_score < 0.7 else AlertSeverity.HIGH.value,
            )

    async def _create_review_queue_item(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        severity: str,
        scores: dict[str, float],
    ) -> ReviewQueueItem:
        now = datetime.now(tz=timezone.utc)
        sla_hours = _SLA_HOURS.get(severity, 24)
        item = ReviewQueueItem(
            video_id=video_id,
            tenant_id=tenant_id,
            status=ReviewStatus.QUEUED.value,
            severity=severity,
            priority=10 if severity == AlertSeverity.CRITICAL.value else 5,
            sla_deadline=now + timedelta(hours=sla_hours),
            trigger_summary={"scores": scores, "queued_at": now.isoformat()},
        )
        return await self._queue.create(item)

    async def _create_alert(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        severity: str,
        category: str,
        score: float,
    ) -> ModerationAlert:
        alert = ModerationAlert(
            video_id=video_id,
            tenant_id=tenant_id,
            severity=severity,
            category=category,
            score=score,
            message=f"Content flagged for '{category}' with score {score:.3f} [{severity.upper()}]",
        )
        created = await self._alerts.create(alert)
        await self._kafka.publish_alert(
            video_id=video_id,
            tenant_id=tenant_id,
            severity=severity,
            category=category,
            score=score,
            message=alert.message,
        )
        return created

    async def submit_human_review(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        reviewer_id: uuid.UUID,
        outcome: str,
        notes: str | None,
    ) -> ModerationDecision:
        decision = await self._decisions.get_by_video_id(video_id)
        if not decision:
            raise ModerationDecisionNotFoundError(video_id=str(video_id))

        now = datetime.now(tz=timezone.utc)
        review_ms = int(
            (now - decision.created_at.replace(tzinfo=timezone.utc)).total_seconds() * 1000
        ) if decision.created_at else None

        await self._decisions.update(
            decision,
            outcome=outcome,
            decision_type=ModerationDecisionType.HUMAN.value,
            reviewer_id=reviewer_id,
            reviewer_notes=notes,
            reviewed_at=now,
            review_duration_ms=review_ms,
        )

        await self._kafka.publish_moderation_decision(
            video_id=video_id,
            tenant_id=tenant_id,
            outcome=outcome,
            scores=decision.scores,
            decision_type=ModerationDecisionType.HUMAN.value,
        )
        return decision
