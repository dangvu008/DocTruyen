"""Voice profile API routes — manage voice profiles and assignments."""

import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from engine.db import repository as repo

router = APIRouter(prefix="/api/voices", tags=["voices"])

VOICE_DIR = Path.home() / ".narrate-studio" / "voices"
VOICE_DIR.mkdir(parents=True, exist_ok=True)


class VoiceProfileResponse(BaseModel):
    id: str
    name: str
    ref_audio_path: Optional[str]
    speed: float
    volume: float
    default_emotion: Optional[str]


class AssignVoiceRequest(BaseModel):
    character_id: str
    voice_profile_id: str


@router.get("/", response_model=list[VoiceProfileResponse])
def list_voices():
    profiles = repo.list_voice_profiles()
    return [
        VoiceProfileResponse(
            id=p.id, name=p.name, ref_audio_path=p.ref_audio_path,
            speed=p.speed, volume=p.volume, default_emotion=p.default_emotion,
        )
        for p in profiles
    ]


@router.get("/{profile_id}", response_model=VoiceProfileResponse)
def get_voice(profile_id: str):
    p = repo.get_voice_profile(profile_id)
    if not p:
        raise HTTPException(404, "Voice profile not found")
    return VoiceProfileResponse(
        id=p.id, name=p.name, ref_audio_path=p.ref_audio_path,
        speed=p.speed, volume=p.volume, default_emotion=p.default_emotion,
    )


@router.post("/", response_model=VoiceProfileResponse)
async def create_voice(
    name: str = Form(...),
    default_emotion: Optional[str] = Form(None),
    ref_audio: Optional[UploadFile] = File(None),
):
    """Create a new voice profile, optionally with reference audio."""
    ref_path = None

    if ref_audio and ref_audio.filename:
        # Save reference audio
        ext = os.path.splitext(ref_audio.filename)[1] or ".wav"
        audio_data = await ref_audio.read()
        ref_file = VOICE_DIR / f"{name.replace(' ', '_')}{ext}"
        with open(ref_file, "wb") as f:
            f.write(audio_data)
        ref_path = str(ref_file)

    profile = repo.create_voice_profile(
        name=name, ref_audio_path=ref_path, default_emotion=default_emotion,
    )

    return VoiceProfileResponse(
        id=profile.id, name=profile.name, ref_audio_path=profile.ref_audio_path,
        speed=profile.speed, volume=profile.volume, default_emotion=profile.default_emotion,
    )


@router.post("/assign")
def assign_voice(req: AssignVoiceRequest):
    """Assign a voice profile to a character."""
    repo.assign_voice(req.character_id, req.voice_profile_id)
    return {"ok": True}


@router.post("/create-defaults")
def create_default_voices():
    """Create a set of default voice profiles."""
    defaults = [
        ("Narrator", "(calm)"),
        ("Giọng nam trẻ", "(confident)"),
        ("Giọng nam già", "(calm)"),
        ("Giọng nữ trẻ", "(soft tone)"),
        ("Giọng nữ già", "(calm)"),
        ("Generic 1", None),
        ("Generic 2", None),
        ("Generic 3", None),
    ]

    existing = {p.name for p in repo.list_voice_profiles()}
    created = []

    for name, emotion in defaults:
        if name not in existing:
            p = repo.create_voice_profile(name=name, default_emotion=emotion)
            created.append(p.name)

    return {"created": created}
