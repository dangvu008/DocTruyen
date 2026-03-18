"""Audio queue — pre-generate and manage TTS audio segments."""

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

from .fish_client import FishSpeechClient, TTSRequest, TTSResponse
from .cache import AudioCacheManager

logger = logging.getLogger(__name__)

PRE_GEN_AHEAD = 2  # Number of segments to pre-generate


@dataclass
class QueuedSegment:
    index: int
    text: str
    voice_id: Optional[str] = None
    ref_audio_path: Optional[str] = None
    emotion_tags: Optional[str] = None
    audio: Optional[TTSResponse] = None
    is_ready: bool = False
    error: Optional[str] = None


class AudioQueue:
    """Manages a queue of TTS segments with pre-generation."""

    def __init__(
        self,
        client: FishSpeechClient,
        cache: AudioCacheManager,
        pre_gen_count: int = PRE_GEN_AHEAD,
    ):
        self.client = client
        self.cache = cache
        self.pre_gen_count = pre_gen_count
        self._segments: list[QueuedSegment] = []
        self._current_index: int = 0
        self._gen_tasks: dict[int, asyncio.Task] = {}
        self._lock = asyncio.Lock()

    def load_segments(self, segments: list[dict]):
        """Load a list of text segments to be synthesized.

        Each segment dict should have: text, voice_id, ref_audio_path, emotion_tags
        """
        self._segments = [
            QueuedSegment(
                index=i,
                text=seg["text"],
                voice_id=seg.get("voice_id"),
                ref_audio_path=seg.get("ref_audio_path"),
                emotion_tags=seg.get("emotion_tags"),
            )
            for i, seg in enumerate(segments)
        ]
        self._current_index = 0

    async def start_pregeneration(self):
        """Start pre-generating audio for upcoming segments."""
        for i in range(self._current_index, min(
            self._current_index + self.pre_gen_count, len(self._segments)
        )):
            await self._ensure_generated(i)

    async def get_current(self) -> Optional[QueuedSegment]:
        """Get the current segment (generate if needed)."""
        if self._current_index >= len(self._segments):
            return None

        await self._ensure_generated(self._current_index)
        return self._segments[self._current_index]

    async def advance(self) -> Optional[QueuedSegment]:
        """Move to next segment and trigger pre-generation."""
        self._current_index += 1
        if self._current_index >= len(self._segments):
            return None

        # Trigger pre-generation for segments ahead
        asyncio.create_task(self._pregen_ahead())

        return await self.get_current()

    async def go_to(self, index: int) -> Optional[QueuedSegment]:
        """Jump to a specific segment."""
        if 0 <= index < len(self._segments):
            self._current_index = index
            asyncio.create_task(self._pregen_ahead())
            return await self.get_current()
        return None

    async def _pregen_ahead(self):
        """Pre-generate upcoming segments."""
        for i in range(self._current_index, min(
            self._current_index + self.pre_gen_count + 1, len(self._segments)
        )):
            await self._ensure_generated(i)

    async def _ensure_generated(self, index: int):
        """Ensure a segment has audio generated."""
        if index >= len(self._segments):
            return

        seg = self._segments[index]
        if seg.is_ready:
            return

        # Check cache first
        cached = await self.cache.get(seg.text, seg.voice_id or "default")
        if cached:
            seg.audio = cached
            seg.is_ready = True
            return

        # Generate if not already being generated
        async with self._lock:
            if index not in self._gen_tasks or self._gen_tasks[index].done():
                self._gen_tasks[index] = asyncio.create_task(
                    self._generate(index)
                )

        await self._gen_tasks[index]

    async def _generate(self, index: int):
        """Generate audio for a segment."""
        seg = self._segments[index]
        try:
            request = TTSRequest(
                text=seg.text,
                ref_audio_path=seg.ref_audio_path,
                emotion_tags=seg.emotion_tags,
            )
            response = await self.client.synthesize(request)
            seg.audio = response
            seg.is_ready = True

            # Store in cache
            await self.cache.store(seg.text, seg.voice_id or "default", response)

            logger.info(f"Generated audio for segment {index}: {len(response.audio_data)} bytes")
        except Exception as e:
            seg.error = str(e)
            logger.error(f"Failed to generate segment {index}: {e}")

    @property
    def current_index(self) -> int:
        return self._current_index

    @property
    def total_segments(self) -> int:
        return len(self._segments)

    def reset(self):
        """Reset queue state."""
        for task in self._gen_tasks.values():
            task.cancel()
        self._gen_tasks.clear()
        self._current_index = 0
        self._segments.clear()
