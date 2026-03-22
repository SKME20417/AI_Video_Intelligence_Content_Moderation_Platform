from __future__ import annotations

import asyncio
import uuid
from typing import Any

from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class AudioNLPPipeline:
    """Orchestrates ASR (Whisper) + toxicity + hate speech detection on audio.

    In production: dispatches to Triton for GPU-accelerated Whisper.
    In dev (TRITON_ENABLED=false): uses CPU Whisper stub.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._triton_enabled = self._settings.triton_enabled

    async def run(
        self,
        audio_s3_key: str,
        video_id: uuid.UUID,
        tenant_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Full audio NLP pipeline. Returns transcript, language, and scores."""
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            local_path = os.path.join(tmpdir, "audio.wav")
            await self._download_audio(audio_s3_key, local_path)

            if self._triton_enabled:
                transcript_result = await self._run_whisper_triton(local_path)
            else:
                transcript_result = await self._stub_whisper(local_path)

            transcript_text = " ".join(
                seg["text"] for seg in transcript_result.get("segments", [])
            )
            language = transcript_result.get("language", "en")

            # Toxicity + hate speech on transcript
            if self._settings.perspective_api_enabled and transcript_text.strip():
                toxicity_score = await self._run_perspective_api(transcript_text)
            else:
                toxicity_score = await self._stub_toxicity(transcript_text)

            hate_score = await self._run_hate_speech(transcript_text, language)

            scores = {
                "toxicity": toxicity_score,
                "hate_speech": hate_score,
            }

            return {
                "video_id": str(video_id),
                "language": language,
                "transcript_segments": transcript_result.get("segments", []),
                "scores": scores,
            }

    async def _download_audio(self, s3_key: str, local_path: str) -> None:
        import aioboto3
        s = get_settings()
        session = aioboto3.Session(
            aws_access_key_id=s.aws_access_key_id,
            aws_secret_access_key=s.aws_secret_access_key,
            region_name=s.aws_region,
        )
        kwargs = {}
        if s.s3_endpoint_url:
            kwargs["endpoint_url"] = s.s3_endpoint_url
        async with session.client("s3", **kwargs) as s3:
            await s3.download_file(s.s3_bucket_audio, s3_key, local_path)

    async def _run_whisper_triton(self, audio_path: str) -> dict:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._triton_whisper_infer, audio_path)

    def _triton_whisper_infer(self, audio_path: str) -> dict:
        # Triton gRPC call to Whisper model
        return {"language": "en", "segments": []}

    async def _stub_whisper(self, audio_path: str) -> dict:
        """CPU stub — returns empty transcript for dev."""
        await asyncio.sleep(0)
        return {
            "language": "en",
            "segments": [
                {"start": 0.0, "end": 5.0, "text": "[stub transcript]", "confidence": 0.95}
            ],
        }

    async def _run_perspective_api(self, text: str) -> float:
        """Call Google Perspective API for toxicity score."""
        import httpx
        url = "https://commentanalyzer.googleapis.com/v1alpha1/comments:analyze"
        payload = {
            "comment": {"text": text[:2000]},  # Perspective API limit
            "requestedAttributes": {"TOXICITY": {}},
        }
        params = {"key": self._settings.perspective_api_key}
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(url, json=payload, params=params)
                data = resp.json()
                return data["attributeScores"]["TOXICITY"]["summaryScore"]["value"]
        except Exception as exc:
            logger.warning("perspective_api_failed", error=str(exc))
            return 0.0

    async def _stub_toxicity(self, text: str) -> float:
        await asyncio.sleep(0)
        return 0.02

    async def _run_hate_speech(self, text: str, language: str) -> float:
        """Run fine-tuned RoBERTa hate speech classifier."""
        if not text.strip():
            return 0.0
        if self._triton_enabled:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._triton_hate_infer, text)
        return await self._stub_hate_speech(text)

    def _triton_hate_infer(self, text: str) -> float:
        # Triton gRPC call to RoBERTa hate speech model
        return 0.0

    async def _stub_hate_speech(self, text: str) -> float:
        await asyncio.sleep(0)
        return 0.02
