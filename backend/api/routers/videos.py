from __future__ import annotations

import math
import uuid

from fastapi import APIRouter, File, Form, Query, UploadFile, status

from backend.api.dependencies import CurrentUser, DBSession, ReviewerUser
from backend.repositories.video_repository import VideoRepository
from backend.schemas.video import (
    VideoDetailResponse,
    VideoListResponse,
    VideoPresignedURLResponse,
    VideoResponse,
    VideoUploadMetadata,
)
from backend.services.kafka_producer import VideoEventProducer
from backend.services.storage_service import StorageService
from backend.services.video_ingestion_service import VideoIngestionService

router = APIRouter(prefix="/videos", tags=["Videos"])


@router.post(
    "/upload",
    response_model=VideoResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a video for moderation analysis",
)
async def upload_video(
    session: DBSession,
    current_user: CurrentUser,
    file: UploadFile = File(..., description="Video file (MP4, MOV, AVI, MKV, WebM)"),
    title: str | None = Form(default=None),
    description: str | None = Form(default=None),
) -> VideoResponse:
    svc = VideoIngestionService(
        video_repo=VideoRepository(session),
        storage_service=StorageService(),
        kafka_producer=VideoEventProducer(),
    )
    video = await svc.ingest_upload(
        upload_file=file,
        tenant_id=current_user.tenant_id,
        uploader_id=current_user.user_id,
        title=title,
        description=description,
    )
    return VideoResponse.model_validate(video)


@router.get(
    "",
    response_model=VideoListResponse,
    summary="List videos for the current tenant",
)
async def list_videos(
    session: DBSession,
    current_user: CurrentUser,
    status: str | None = Query(default=None, description="Filter by video status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> VideoListResponse:
    repo = VideoRepository(session)
    offset = (page - 1) * page_size
    videos, total = await repo.get_videos_by_tenant(
        tenant_id=current_user.tenant_id,
        status=status,
        offset=offset,
        limit=page_size,
    )
    return VideoListResponse(
        items=[VideoResponse.model_validate(v) for v in videos],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total > 0 else 0,
    )


@router.get(
    "/{video_id}",
    response_model=VideoDetailResponse,
    summary="Get detailed video information",
)
async def get_video(
    video_id: uuid.UUID,
    session: DBSession,
    current_user: CurrentUser,
) -> VideoDetailResponse:
    from backend.core.exceptions import VideoNotFoundError
    repo = VideoRepository(session)
    video = await repo.get_by_id_and_tenant(video_id, current_user.tenant_id)
    if not video:
        raise VideoNotFoundError(video_id=str(video_id))
    return VideoDetailResponse.model_validate(video)


@router.get(
    "/{video_id}/stream",
    response_model=VideoPresignedURLResponse,
    summary="Get presigned streaming URL for video playback",
)
async def get_stream_url(
    video_id: uuid.UUID,
    session: DBSession,
    current_user: CurrentUser,
) -> VideoPresignedURLResponse:
    from backend.core.config import get_settings
    from backend.core.exceptions import VideoNotFoundError
    repo = VideoRepository(session)
    video = await repo.get_by_id_and_tenant(video_id, current_user.tenant_id)
    if not video:
        raise VideoNotFoundError(video_id=str(video_id))

    storage = StorageService()
    settings = get_settings()

    stream_url = ""
    if video.s3_key_hls_manifest:
        stream_url = await storage.get_presigned_url(
            bucket=settings.s3_bucket_videos_hls,
            key=video.s3_key_hls_manifest,
        )
    elif video.s3_key_raw:
        stream_url = await storage.get_presigned_url(
            bucket=settings.s3_bucket_videos_raw,
            key=video.s3_key_raw,
        )

    thumbnail_url = None
    if video.s3_key_thumbnail:
        thumbnail_url = await storage.get_presigned_url(
            bucket=settings.s3_bucket_thumbnails,
            key=video.s3_key_thumbnail,
        )

    return VideoPresignedURLResponse(
        video_id=video_id,
        stream_url=stream_url,
        thumbnail_url=thumbnail_url,
        expires_in=settings.s3_presigned_url_ttl,
    )


@router.delete(
    "/{video_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft delete a video",
)
async def delete_video(
    video_id: uuid.UUID,
    session: DBSession,
    current_user: ReviewerUser,
) -> None:
    from backend.core.exceptions import VideoNotFoundError
    repo = VideoRepository(session)
    video = await repo.get_by_id_and_tenant(video_id, current_user.tenant_id)
    if not video:
        raise VideoNotFoundError(video_id=str(video_id))
    await repo.soft_delete(video)
