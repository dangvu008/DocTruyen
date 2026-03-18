"""SQLModel database models for NarrateStudio."""

import json
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlmodel import Field, Relationship, SQLModel, create_engine, Session, JSON, Column


def generate_uuid() -> str:
    return str(uuid4())


class Book(SQLModel, table=True):
    __tablename__ = "books"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    title: str
    author: Optional[str] = None
    source_type: Optional[str] = None  # 'epub' | 'pdf' | 'txt' | 'web' | 'manual'
    source_url: Optional[str] = None
    cover_path: Optional[str] = None
    last_position: Optional[str] = None  # chapter_id + para_index
    created_at: datetime = Field(default_factory=datetime.utcnow)

    chapters: list["Chapter"] = Relationship(back_populates="book")
    characters: list["Character"] = Relationship(back_populates="book")


class Chapter(SQLModel, table=True):
    __tablename__ = "chapters"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    book_id: str = Field(foreign_key="books.id")
    chapter_num: int
    title: Optional[str] = None
    raw_text: Optional[str] = None
    parsed_json: Optional[str] = None  # JSON string of NLP segments

    book: Optional[Book] = Relationship(back_populates="chapters")

    def get_segments(self) -> list[dict]:
        if self.parsed_json:
            return json.loads(self.parsed_json)
        return []

    def set_segments(self, segments: list[dict]):
        self.parsed_json = json.dumps(segments, ensure_ascii=False)


class VoiceProfile(SQLModel, table=True):
    __tablename__ = "voice_profiles"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    name: str
    ref_audio_path: Optional[str] = None  # .wav 10-30s reference
    speed: float = 1.0
    volume: float = 1.0
    default_emotion: Optional[str] = None  # "(calm)" | "(confident)" etc.

    characters: list["Character"] = Relationship(back_populates="voice_profile")


class Character(SQLModel, table=True):
    __tablename__ = "characters"

    id: str = Field(default_factory=generate_uuid, primary_key=True)
    book_id: str = Field(foreign_key="books.id")
    name: str
    aliases: Optional[str] = None  # JSON array: ["ông ấy", "lão", "tiền bối"]
    appearance_count: int = 0
    voice_profile_id: Optional[str] = Field(
        default=None, foreign_key="voice_profiles.id"
    )

    book: Optional[Book] = Relationship(back_populates="characters")
    voice_profile: Optional[VoiceProfile] = Relationship(back_populates="characters")

    def get_aliases(self) -> list[str]:
        if self.aliases:
            return json.loads(self.aliases)
        return []

    def set_aliases(self, alias_list: list[str]):
        self.aliases = json.dumps(alias_list, ensure_ascii=False)


class AudioCache(SQLModel, table=True):
    __tablename__ = "audio_cache"

    hash: str = Field(primary_key=True)  # sha256(text + voice_id)
    audio_path: str
    duration_ms: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
