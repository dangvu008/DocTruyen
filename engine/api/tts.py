"""TTS API routes — generate and stream audio."""

import json
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from engine.db import repository as repo
from engine.tts.cache import AudioCacheManager
from engine.tts.fish_client import FishSpeechClient, TTSRequest

router = APIRouter(prefix="/api/tts", tags=["tts"])

# Shared instances (initialized in main.py lifespan)
fish_client: Optional[FishSpeechClient] = None
cache_manager: Optional[AudioCacheManager] = None


def init_tts(client: FishSpeechClient, cache: AudioCacheManager):
    global fish_client, cache_manager
    fish_client = client
    cache_manager = cache


class SynthesizeRequest(BaseModel):
    text: str
    voice_profile_id: Optional[str] = None
    emotion_tags: Optional[str] = None
    speed: float = 1.0


class SynthesizeResponse(BaseModel):
    duration_ms: int
    cached: bool


@router.get("/health")
async def tts_health():
    """Check if Fish Speech server is available."""
    if not fish_client:
        return {"available": False, "reason": "TTS client not initialized"}
    is_healthy = await fish_client.health_check()
    return {"available": is_healthy}


@router.post("/synthesize")
async def synthesize(req: SynthesizeRequest):
    """Generate audio for a text segment. Returns WAV audio."""
    if not fish_client or not cache_manager:
        raise HTTPException(503, "TTS service not available")

    # Resolve voice profile
    ref_audio_path = None
    if req.voice_profile_id:
        profile = repo.get_voice_profile(req.voice_profile_id)
        if profile:
            ref_audio_path = profile.ref_audio_path

    voice_key = req.voice_profile_id or "default"

    # Check cache
    cached = await cache_manager.get(req.text, voice_key)
    if cached:
        return Response(
            content=cached.audio_data,
            media_type="audio/wav",
            headers={
                "X-Duration-Ms": str(cached.duration_ms),
                "X-Cached": "true",
            },
        )

    # Generate via Fish Speech
    tts_req = TTSRequest(
        text=req.text,
        ref_audio_path=ref_audio_path,
        speed=req.speed,
        emotion_tags=req.emotion_tags,
    )

    try:
        response = await fish_client.synthesize(tts_req)
    except Exception as e:
        raise HTTPException(502, f"TTS generation failed: {e}")

    # Cache the result
    await cache_manager.store(req.text, voice_key, response)

    return Response(
        content=response.audio_data,
        media_type="audio/wav",
        headers={
            "X-Duration-Ms": str(response.duration_ms),
            "X-Cached": "false",
        },
    )


@router.post("/synthesize-chapter/{book_id}/{chapter_id}")
async def synthesize_chapter_segments(book_id: str, chapter_id: str):
    """Pre-generate audio for all segments in a chapter."""
    chapter = repo.get_chapter(chapter_id)
    if not chapter or chapter.book_id != book_id:
        raise HTTPException(404, "Chapter not found")

    if not chapter.parsed_json:
        raise HTTPException(400, "Chapter not yet analyzed. Run NLP analysis first.")

    segments = json.loads(chapter.parsed_json)
    generated = 0
    errors = 0

    for seg in segments:
        try:
            voice_key = seg.get("speaker", "narrator")
            cached = await cache_manager.get(seg["text"], voice_key)
            if not cached:
                tts_req = TTSRequest(
                    text=seg["text"],
                    emotion_tags=seg.get("emotion"),
                )
                response = await fish_client.synthesize(tts_req)
                await cache_manager.store(seg["text"], voice_key, response)
            generated += 1
        except Exception as e:
            errors += 1

    return {
        "chapter_id": chapter_id,
        "total_segments": len(segments),
        "generated": generated,
        "errors": errors,
    }
