from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import IO, BinaryIO

import aioboto3
from botocore.exceptions import ClientError

from backend.core.config import get_settings
from backend.core.exceptions import StorageError, StorageObjectNotFoundError
from backend.core.logging import get_logger

logger = get_logger(__name__)


class StorageService:
    """Async S3/MinIO object storage service."""

    def __init__(self) -> None:
        self._settings = get_settings()

    def _get_session(self) -> aioboto3.Session:
        return aioboto3.Session(
            aws_access_key_id=self._settings.aws_access_key_id,
            aws_secret_access_key=self._settings.aws_secret_access_key,
            region_name=self._settings.aws_region,
        )

    def _get_client_kwargs(self) -> dict:
        kwargs: dict = {}
        if self._settings.s3_endpoint_url:
            kwargs["endpoint_url"] = self._settings.s3_endpoint_url
        return kwargs

    async def upload_video(
        self,
        file_obj: BinaryIO,
        video_id: uuid.UUID,
        filename: str,
        content_type: str,
        tenant_id: uuid.UUID,
    ) -> str:
        """Upload raw video to S3. Returns S3 key."""
        key = f"{tenant_id}/videos/raw/{video_id}/{filename}"
        try:
            session = self._get_session()
            async with session.client("s3", **self._get_client_kwargs()) as s3:
                await s3.upload_fileobj(
                    file_obj,
                    self._settings.s3_bucket_videos_raw,
                    key,
                    ExtraArgs={"ContentType": content_type},
                )
            logger.info("video_uploaded", video_id=str(video_id), key=key)
            return key
        except ClientError as exc:
            logger.error("video_upload_failed", video_id=str(video_id), error=str(exc))
            raise StorageError(f"Failed to upload video: {exc}") from exc

    async def upload_frame(
        self,
        frame_data: bytes,
        video_id: uuid.UUID,
        timestamp_ms: int,
        tenant_id: uuid.UUID,
    ) -> str:
        """Upload an extracted frame. Returns S3 key."""
        key = f"{tenant_id}/frames/{video_id}/{timestamp_ms:010d}.jpg"
        try:
            session = self._get_session()
            async with session.client("s3", **self._get_client_kwargs()) as s3:
                await s3.put_object(
                    Bucket=self._settings.s3_bucket_frames,
                    Key=key,
                    Body=frame_data,
                    ContentType="image/jpeg",
                )
            return key
        except ClientError as exc:
            raise StorageError(f"Failed to upload frame: {exc}") from exc

    async def upload_audio_segment(
        self,
        audio_data: bytes,
        video_id: uuid.UUID,
        segment_id: str,
        tenant_id: uuid.UUID,
    ) -> str:
        """Upload an audio segment. Returns S3 key."""
        key = f"{tenant_id}/audio/{video_id}/{segment_id}.wav"
        try:
            session = self._get_session()
            async with session.client("s3", **self._get_client_kwargs()) as s3:
                await s3.put_object(
                    Bucket=self._settings.s3_bucket_audio,
                    Key=key,
                    Body=audio_data,
                    ContentType="audio/wav",
                )
            return key
        except ClientError as exc:
            raise StorageError(f"Failed to upload audio segment: {exc}") from exc

    async def get_presigned_url(
        self,
        bucket: str,
        key: str,
        expires_in: int | None = None,
    ) -> str:
        """Generate a presigned URL for object access."""
        ttl = expires_in or self._settings.s3_presigned_url_ttl
        try:
            session = self._get_session()
            async with session.client("s3", **self._get_client_kwargs()) as s3:
                url = await s3.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": bucket, "Key": key},
                    ExpiresIn=ttl,
                )
            return url
        except ClientError as exc:
            raise StorageError(f"Failed to generate presigned URL: {exc}") from exc

    async def get_video_stream_url(
        self, video_id: uuid.UUID, tenant_id: uuid.UUID, hls_manifest_key: str
    ) -> str:
        """Generate presigned HLS manifest URL for video playback."""
        return await self.get_presigned_url(
            bucket=self._settings.s3_bucket_videos_hls,
            key=hls_manifest_key,
        )

    async def delete_object(self, bucket: str, key: str) -> None:
        try:
            session = self._get_session()
            async with session.client("s3", **self._get_client_kwargs()) as s3:
                await s3.delete_object(Bucket=bucket, Key=key)
        except ClientError as exc:
            raise StorageError(f"Failed to delete object: {exc}") from exc

    async def object_exists(self, bucket: str, key: str) -> bool:
        try:
            session = self._get_session()
            async with session.client("s3", **self._get_client_kwargs()) as s3:
                await s3.head_object(Bucket=bucket, Key=key)
            return True
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "404":
                return False
            raise StorageError(f"Failed to check object existence: {exc}") from exc
