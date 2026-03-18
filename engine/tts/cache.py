"""Audio cache — SHA256-based caching of TTS outputs."""

import hashlib
import os
from pathlib import Path
from typing import Optional

from engine.db.repository import get_cached_audio, store_audio_cache
from .fish_client import TTSResponse

CACHE_DIR = Path.home() / ".narrate-studio" / "audio_cache"


class AudioCacheManager:
    """Manages cached TTS audio files using SHA256(text + voice_id) keys."""

    def __init__(self, cache_dir: Optional[Path] = None):
        self.cache_dir = cache_dir or CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def compute_hash(text: str, voice_id: str) -> str:
        """Compute cache key from text and voice profile."""
        content = f"{text}:{voice_id}"
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    async def get(self, text: str, voice_id: str) -> Optional[TTSResponse]:
        """Look up cached audio. Returns TTSResponse if found."""
        hash_key = self.compute_hash(text, voice_id)

        entry = get_cached_audio(hash_key)
        if entry and os.path.exists(entry.audio_path):
            try:
                with open(entry.audio_path, "rb") as f:
                    audio_data = f.read()
                return TTSResponse(
                    audio_data=audio_data,
                    duration_ms=entry.duration_ms or 0,
                    format="wav",
                )
            except OSError:
                pass

        return None

    async def store(self, text: str, voice_id: str, response: TTSResponse):
        """Store audio in cache."""
        hash_key = self.compute_hash(text, voice_id)
        audio_path = str(self.cache_dir / f"{hash_key}.wav")

        try:
            with open(audio_path, "wb") as f:
                f.write(response.audio_data)

            store_audio_cache(
                hash_key=hash_key,
                audio_path=audio_path,
                duration_ms=response.duration_ms,
            )
        except OSError as e:
            import logging
            logging.getLogger(__name__).error(f"Failed to cache audio: {e}")

    def clear(self):
        """Clear all cached audio files."""
        for f in self.cache_dir.glob("*.wav"):
            try:
                f.unlink()
            except OSError:
                pass
