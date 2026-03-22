from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError

from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)

_producer: AIOKafkaProducer | None = None


async def get_kafka_producer() -> AIOKafkaProducer:
    global _producer
    if _producer is None:
        settings = get_settings()
        _producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
            acks="all",
            enable_idempotence=True,
            compression_type="gzip",
        )
        await _producer.start()
        logger.info("kafka_producer_started")
    return _producer


async def close_kafka_producer() -> None:
    global _producer
    if _producer is not None:
        await _producer.stop()
        _producer = None
        logger.info("kafka_producer_closed")


class VideoEventProducer:
    """Produces video pipeline events to Kafka topics."""

    def __init__(self) -> None:
        self._settings = get_settings()

    def _base_event(self, video_id: uuid.UUID, tenant_id: uuid.UUID) -> dict[str, Any]:
        return {
            "video_id": str(video_id),
            "tenant_id": str(tenant_id),
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "correlation_id": str(uuid.uuid4()),
        }

    async def publish_video_ingested(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        s3_key: str,
        duration_seconds: float | None,
        source: str,
    ) -> None:
        producer = await get_kafka_producer()
        payload = {
            **self._base_event(video_id, tenant_id),
            "event": "video.ingested",
            "s3_key": s3_key,
            "duration_seconds": duration_seconds,
            "source": source,
        }
        try:
            await producer.send_and_wait(
                topic=self._settings.kafka_topic_video_ingested,
                value=payload,
                key=str(video_id),
            )
            logger.info("kafka_event_published", event="video.ingested", video_id=str(video_id))
        except KafkaError as exc:
            logger.error("kafka_publish_failed", event="video.ingested", error=str(exc))
            raise

    async def publish_frames_extracted(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        frame_s3_keys: list[str],
        frame_timestamps_ms: list[int],
    ) -> None:
        producer = await get_kafka_producer()
        payload = {
            **self._base_event(video_id, tenant_id),
            "event": "video.frames.extracted",
            "frame_count": len(frame_s3_keys),
            "frame_s3_keys": frame_s3_keys,
            "frame_timestamps_ms": frame_timestamps_ms,
        }
        try:
            await producer.send_and_wait(
                topic=self._settings.kafka_topic_frames_extracted,
                value=payload,
                key=str(video_id),
            )
        except KafkaError as exc:
            logger.error("kafka_publish_failed", event="frames.extracted", error=str(exc))
            raise

    async def publish_moderation_decision(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        outcome: str,
        scores: dict[str, float],
        decision_type: str,
    ) -> None:
        producer = await get_kafka_producer()
        payload = {
            **self._base_event(video_id, tenant_id),
            "event": "moderation.decision",
            "outcome": outcome,
            "scores": scores,
            "decision_type": decision_type,
        }
        try:
            await producer.send_and_wait(
                topic=self._settings.kafka_topic_moderation_decisions,
                value=payload,
                key=str(video_id),
            )
            logger.info(
                "kafka_event_published",
                event="moderation.decision",
                video_id=str(video_id),
                outcome=outcome,
            )
        except KafkaError as exc:
            logger.error("kafka_publish_failed", event="moderation.decision", error=str(exc))
            raise

    async def publish_alert(
        self,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
        severity: str,
        category: str,
        score: float,
        message: str,
    ) -> None:
        producer = await get_kafka_producer()
        payload = {
            **self._base_event(video_id, tenant_id),
            "event": "alert.flagged",
            "severity": severity,
            "category": category,
            "score": score,
            "message": message,
        }
        try:
            await producer.send_and_wait(
                topic=self._settings.kafka_topic_alerts_flagged,
                value=payload,
                key=str(video_id),
            )
        except KafkaError as exc:
            logger.error("kafka_publish_failed", event="alert.flagged", error=str(exc))
            raise
