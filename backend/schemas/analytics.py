from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class TimeGranularity(str, Enum):
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


class ModerationFunnelStats(BaseModel):
    total_processed: int
    auto_approved: int
    auto_rejected: int
    pending_review: int
    human_approved: int
    human_rejected: int
    auto_approve_rate: float
    auto_reject_rate: float
    human_review_rate: float


class CategoryDetectionStats(BaseModel):
    category: str
    count: int
    avg_score: float
    max_score: float
    flagging_rate: float


class ProcessingLatencyStats(BaseModel):
    p50_seconds: float
    p95_seconds: float
    p99_seconds: float
    avg_seconds: float


class ModelPerformanceStats(BaseModel):
    model_name: str
    model_version: str
    inference_count: int
    avg_latency_ms: float
    p95_latency_ms: float
    avg_confidence: float
    error_rate: float


class QueueStats(BaseModel):
    queue_depth: int
    oldest_item_age_minutes: float
    avg_review_time_minutes: float
    items_reviewed_today: int
    sla_breach_count: int
    sla_compliance_rate: float


class PlatformOverviewStats(BaseModel):
    videos_processed_today: int
    videos_processed_total: int
    alerts_active: int
    queue_depth: int
    auto_approval_rate: float
    avg_processing_seconds: float


class TimeSeriesDataPoint(BaseModel):
    timestamp: datetime
    value: float
    label: str | None = None


class AnalyticsTimeSeriesResponse(BaseModel):
    metric: str
    granularity: str
    series: list[TimeSeriesDataPoint]
    from_date: datetime
    to_date: datetime
