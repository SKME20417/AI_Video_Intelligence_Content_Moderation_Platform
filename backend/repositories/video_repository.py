from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import and_, func, select, update

from backend.models.video import Video, VideoStatus
from backend.repositories.base import BaseRepository


class VideoRepository(BaseRepository[Video]):
    def __init__(self, session) -> None:
        super().__init__(Video, session)

    async def get_by_id_and_tenant(
        self, video_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> Video | None:
        result = await self.session.execute(
            select(Video).where(
                and_(Video.id == video_id, Video.tenant_id == tenant_id, Video.deleted_at.is_(None))
            )
        )
        return result.scalar_one_or_none()

    async def get_videos_by_tenant(
        self,
        tenant_id: uuid.UUID,
        status: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Video], int]:
        filters = [Video.tenant_id == tenant_id, Video.deleted_at.is_(None)]
        if status:
            filters.append(Video.status == status)
        return await self.get_all(offset=offset, limit=limit, filters=filters)

    async def update_status(
        self, video_id: uuid.UUID, status: VideoStatus, **extra_fields
    ) -> None:
        values = {"status": status.value, **extra_fields}
        await self.session.execute(
            update(Video).where(Video.id == video_id).values(**values)
        )

    async def get_processing_stats(self, tenant_id: uuid.UUID) -> dict:
        result = await self.session.execute(
            select(Video.status, func.count(Video.id).label("count"))
            .where(Video.tenant_id == tenant_id)
            .group_by(Video.status)
        )
        return {row.status: row.count for row in result}

    async def get_by_phash(
        self, phash: str, tenant_id: uuid.UUID
    ) -> list[Video]:
        result = await self.session.execute(
            select(Video).where(
                and_(
                    Video.phash == phash,
                    Video.tenant_id == tenant_id,
                    Video.deleted_at.is_(None),
                )
            )
        )
        return list(result.scalars().all())
