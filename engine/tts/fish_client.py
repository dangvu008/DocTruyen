"""Fish Speech TTS client — call Fish Speech API for text-to-speech synthesis."""

import asyncio
import io
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator, Optional

import httpx

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "http://127.0.0.1:8080"


@dataclass
class TTSRequest:
    text: str
    voice_id: Optional[str] = None  # Reference audio identifier
    ref_audio_path: Optional[str] = None  # Path to reference .wav
    speed: float = 1.0
    emotion_tags: Optional[str] = None  # Fish Speech emotion markers


@dataclass
class TTSResponse:
    audio_data: bytes
    duration_ms: int = 0
    format: str = "wav"


class FishSpeechClient:
    """Async client for Fish Speech API."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout, connect=10.0),
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def health_check(self) -> bool:
        """Check if Fish Speech server is running."""
        try:
            client = await self._get_client()
            resp = await client.get("/v1/health", timeout=5.0)
            return resp.status_code == 200
        except Exception:
            return False

    async def synthesize(self, request: TTSRequest) -> TTSResponse:
        """Generate speech audio from text.

        Calls Fish Speech POST /v1/tts endpoint.
        """
        client = await self._get_client()

        # Prepare text with emotion tags
        text = request.text
        if request.emotion_tags:
            text = f"{request.emotion_tags} {text}"

        payload = {
            "text": text,
            "format": "wav",
            "streaming": False,
        }

        if request.speed != 1.0:
            payload["speed"] = request.speed

        # If reference audio is provided, send as multipart
        if request.ref_audio_path and Path(request.ref_audio_path).exists():
            files = {
                "reference_audio": (
                    "ref.wav",
                    open(request.ref_audio_path, "rb"),
                    "audio/wav",
                ),
            }
            resp = await self._post_with_retry("/v1/tts", data=payload, files=files)
        else:
            resp = await self._post_with_retry("/v1/tts", json=payload)

        return TTSResponse(
            audio_data=resp.content,
            duration_ms=_estimate_duration(resp.content),
            format="wav",
        )

    async def synthesize_stream(self, request: TTSRequest) -> AsyncIterator[bytes]:
        """Stream audio chunks as they're generated."""
        client = await self._get_client()

        text = request.text
        if request.emotion_tags:
            text = f"{request.emotion_tags} {text}"

        payload = {
            "text": text,
            "format": "wav",
            "streaming": True,
        }

        async with client.stream("POST", "/v1/tts", json=payload) as resp:
            resp.raise_for_status()
            async for chunk in resp.aiter_bytes(chunk_size=4096):
                yield chunk

    async def _post_with_retry(
        self, path: str, max_retries: int = 3, **kwargs
    ) -> httpx.Response:
        """POST with exponential backoff retry."""
        client = await self._get_client()
        last_error = None

        for attempt in range(max_retries):
            try:
                resp = await client.post(path, **kwargs)
                resp.raise_for_status()
                return resp
            except (httpx.HTTPStatusError, httpx.TransportError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait = 2 ** attempt
                    logger.warning(f"TTS request failed (attempt {attempt + 1}), retrying in {wait}s: {e}")
                    await asyncio.sleep(wait)

        raise last_error


def _estimate_duration(wav_data: bytes) -> int:
    """Estimate WAV duration in milliseconds from raw data."""
    if len(wav_data) < 44:
        return 0
    # WAV header: sample rate at bytes 24-27, data size = len - 44
    try:
        sample_rate = int.from_bytes(wav_data[24:28], "little")
        bits_per_sample = int.from_bytes(wav_data[34:36], "little")
        channels = int.from_bytes(wav_data[22:24], "little")
        data_size = len(wav_data) - 44
        if sample_rate > 0 and bits_per_sample > 0 and channels > 0:
            bytes_per_sec = sample_rate * channels * (bits_per_sample // 8)
            return int((data_size / bytes_per_sec) * 1000)
    except Exception:
        pass
    return 0
