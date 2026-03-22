from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ─────────────────────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = "development"
    app_name: str = "VIP Platform"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    secret_key: str = Field(..., min_length=32)

    # ── API ─────────────────────────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 1
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    # ── Database ─────────────────────────────────────────────────────
    database_url: str = Field(..., description="Async PostgreSQL URL")
    database_pool_size: int = 20
    database_max_overflow: int = 10

    # ── Redis ────────────────────────────────────────────────────────
    redis_url: str = Field(..., description="Redis connection URL")

    # ── Kafka ────────────────────────────────────────────────────────
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_schema_registry_url: str = "http://localhost:8081"
    kafka_consumer_group_id: str = "vip-platform"
    kafka_auto_offset_reset: str = "earliest"

    # Kafka Topics
    kafka_topic_video_ingested: str = "video.ingested"
    kafka_topic_frames_extracted: str = "video.frames.extracted"
    kafka_topic_audio_extracted: str = "audio.segments.extracted"
    kafka_topic_inference_vision: str = "inference.results.vision"
    kafka_topic_inference_audio: str = "inference.results.audio"
    kafka_topic_moderation_decisions: str = "moderation.decisions"
    kafka_topic_alerts_flagged: str = "alerts.flagged"

    # ── Object Storage ───────────────────────────────────────────────
    storage_backend: Literal["s3", "minio"] = "minio"
    aws_access_key_id: str = "PLACEHOLDER"
    aws_secret_access_key: str = "PLACEHOLDER"
    aws_region: str = "us-east-1"
    s3_endpoint_url: str | None = None
    s3_bucket_videos_raw: str = "vip-videos-raw"
    s3_bucket_videos_hls: str = "vip-videos-hls"
    s3_bucket_frames: str = "vip-frames"
    s3_bucket_audio: str = "vip-audio"
    s3_bucket_models: str = "vip-models"
    s3_bucket_training_data: str = "vip-training-data"
    s3_bucket_thumbnails: str = "vip-thumbnails"
    s3_presigned_url_ttl: int = 3600

    # ── Auth ─────────────────────────────────────────────────────────
    keycloak_server_url: str = "http://localhost:8080"
    keycloak_realm: str = "vip-platform"
    keycloak_client_id: str = "vip-api"
    keycloak_client_secret: str = "PLACEHOLDER"
    jwt_algorithm: str = "HS256"
    jwt_audience: str = "vip-api"
    jwt_secret_key: str = "PLACEHOLDER_JWT_SECRET"
    jwt_use_hs256_for_dev: bool = True

    # ── Celery ───────────────────────────────────────────────────────
    celery_broker_url: str = Field(..., description="Celery broker URL")
    celery_result_backend: str = Field(..., description="Celery result backend URL")
    celery_task_soft_time_limit: int = 120
    celery_task_time_limit: int = 180

    # ── Triton ───────────────────────────────────────────────────────
    triton_grpc_url: str = "localhost:8001"
    triton_http_url: str = "http://localhost:8002"
    triton_enabled: bool = False
    triton_max_retries: int = 3
    triton_timeout_seconds: int = 30

    # ── ML Models ────────────────────────────────────────────────────
    model_yolov8_name: str = "yolov8"
    model_clip_name: str = "clip"
    model_retinaface_name: str = "retinaface"
    model_nsfw_name: str = "nsfw_detector"
    model_whisper_name: str = "whisper"
    model_roberta_hate_name: str = "roberta_hate"
    model_paddleocr_name: str = "paddleocr"
    default_model_version: int = 1

    # ── Moderation Thresholds ─────────────────────────────────────────
    threshold_auto_approve: float = 0.2
    threshold_auto_reject: float = 0.85

    # ── Video Processing ─────────────────────────────────────────────
    max_video_size_mb: int = 2048
    max_video_duration_seconds: int = 14400
    frame_extraction_fps: int = 1
    frame_batch_size: int = 32
    audio_segment_duration_seconds: int = 30
    audio_segment_overlap_seconds: int = 2

    # ── Third-Party ──────────────────────────────────────────────────
    perspective_api_key: str = "PLACEHOLDER"
    perspective_api_enabled: bool = False

    # ── Notifications ─────────────────────────────────────────────────
    sendgrid_api_key: str = "PLACEHOLDER"
    sendgrid_from_email: str = "alerts@vip-platform.com"
    slack_webhook_url: str = "PLACEHOLDER"
    pagerduty_integration_key: str = "PLACEHOLDER"

    # ── Sentry ───────────────────────────────────────────────────────
    sentry_dsn: str = "PLACEHOLDER"
    sentry_enabled: bool = False

    # ── CDN ──────────────────────────────────────────────────────────
    cdn_base_url: str = "http://localhost:9000"
    cloudfront_distribution_id: str = "PLACEHOLDER"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
