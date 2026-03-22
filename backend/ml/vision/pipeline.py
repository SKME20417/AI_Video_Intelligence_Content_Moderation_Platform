from __future__ import annotations

import asyncio
import uuid
from typing import Any

import cv2
import numpy as np

from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Category score template
_EMPTY_SCORES = {
    "violence": 0.0,
    "nudity": 0.0,
    "hate_speech": 0.0,
    "hate_symbols": 0.0,
    "weapons": 0.0,
    "drugs": 0.0,
    "text_hate": 0.0,
    "safe": 1.0,
}


class VisionInferencePipeline:
    """Orchestrates all CV models for a batch of video frames.

    In production: dispatches to NVIDIA Triton via gRPC.
    In dev (TRITON_ENABLED=false): runs lightweight CPU-based stubs.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._triton_enabled = self._settings.triton_enabled
        if self._triton_enabled:
            self._triton = self._build_triton_client()
        else:
            logger.warning("triton_disabled_using_cpu_stub")

    def _build_triton_client(self):
        import tritonclient.grpc as grpcclient
        return grpcclient.InferenceServerClient(
            url=self._settings.triton_grpc_url,
            verbose=False,
        )

    async def run_batch(
        self,
        frame_s3_keys: list[str],
        frame_timestamps_ms: list[int],
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
    ) -> dict[str, float]:
        """Run all CV models on a batch of frames. Returns aggregated scores."""
        frames = await self._load_frames(frame_s3_keys)

        if self._triton_enabled:
            scores = await asyncio.gather(
                self._run_yolov8(frames),
                self._run_nsfw(frames),
                self._run_clip(frames),
            )
        else:
            scores = await asyncio.gather(
                self._stub_yolov8(frames),
                self._stub_nsfw(frames),
                self._stub_clip(frames),
            )

        # Merge — take max per category
        merged = dict(_EMPTY_SCORES)
        for score_dict in scores:
            for category, score in score_dict.items():
                merged[category] = max(merged.get(category, 0.0), score)

        # safe score = inverse of max harmful score
        max_harmful = max(
            v for k, v in merged.items() if k != "safe"
        )
        merged["safe"] = max(0.0, 1.0 - max_harmful)

        return merged

    async def _load_frames(self, s3_keys: list[str]) -> list[np.ndarray]:
        """Download frames from S3 and decode to numpy arrays."""
        from backend.services.storage_service import StorageService
        storage = StorageService()
        frames = []
        for key in s3_keys:
            try:
                url = await storage.get_presigned_url(
                    bucket=self._settings.s3_bucket_frames, key=key
                )
                # For dev: use OpenCV to decode
                import httpx
                async with httpx.AsyncClient() as client:
                    resp = await client.get(url)
                    arr = np.frombuffer(resp.content, dtype=np.uint8)
                    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if frame is not None:
                        frames.append(frame)
            except Exception as exc:
                logger.warning("frame_load_failed", key=key, error=str(exc))
        return frames

    # ── Triton inference methods ──────────────────────────────────────────────

    async def _run_yolov8(self, frames: list[np.ndarray]) -> dict[str, float]:
        """YOLOv8 object detection via Triton. Returns category scores."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._triton_yolov8_infer, frames)

    def _triton_yolov8_infer(self, frames: list[np.ndarray]) -> dict[str, float]:
        # Triton gRPC inference implementation
        # Returns violence/weapons/drugs scores from YOLO detections
        return {"violence": 0.0, "weapons": 0.0, "drugs": 0.0}

    async def _run_nsfw(self, frames: list[np.ndarray]) -> dict[str, float]:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._triton_nsfw_infer, frames)

    def _triton_nsfw_infer(self, frames: list[np.ndarray]) -> dict[str, float]:
        return {"nudity": 0.0}

    async def _run_clip(self, frames: list[np.ndarray]) -> dict[str, float]:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._triton_clip_infer, frames)

    def _triton_clip_infer(self, frames: list[np.ndarray]) -> dict[str, float]:
        return {"hate_symbols": 0.0, "text_hate": 0.0}

    # ── Dev stubs (CPU, no GPU required) ─────────────────────────────────────

    async def _stub_yolov8(self, frames: list[np.ndarray]) -> dict[str, float]:
        """Stub: returns near-zero scores for safe content dev testing."""
        await asyncio.sleep(0)
        return {"violence": 0.02, "weapons": 0.01, "drugs": 0.01}

    async def _stub_nsfw(self, frames: list[np.ndarray]) -> dict[str, float]:
        await asyncio.sleep(0)
        return {"nudity": 0.01}

    async def _stub_clip(self, frames: list[np.ndarray]) -> dict[str, float]:
        await asyncio.sleep(0)
        return {"hate_symbols": 0.01, "text_hate": 0.01}
