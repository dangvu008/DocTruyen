"""Database repository — CRUD operations for NarrateStudio."""

import os
from pathlib import Path
from typing import Optional

from sqlmodel import Session, SQLModel, create_engine, select

from .models import AudioCache, Book, Chapter, Character, VoiceProfile

DB_DIR = Path.home() / ".narrate-studio"
DB_PATH = DB_DIR / "library.db"

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        DB_DIR.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
        SQLModel.metadata.create_all(_engine)
    return _engine


def get_session() -> Session:
    return Session(get_engine())


# ── Books ──


def create_book(
    title: str,
    author: Optional[str] = None,
    source_type: Optional[str] = None,
    source_url: Optional[str] = None,
) -> Book:
    with get_session() as session:
        book = Book(title=title, author=author, source_type=source_type, source_url=source_url)
        session.add(book)
        session.commit()
        session.refresh(book)
        return book


def list_books() -> list[Book]:
    with get_session() as session:
        return list(session.exec(select(Book).order_by(Book.created_at.desc())).all())


def get_book(book_id: str) -> Optional[Book]:
    with get_session() as session:
        return session.get(Book, book_id)


def update_book_position(book_id: str, position: str):
    with get_session() as session:
        book = session.get(Book, book_id)
        if book:
            book.last_position = position
            session.add(book)
            session.commit()


def delete_book(book_id: str):
    with get_session() as session:
        book = session.get(Book, book_id)
        if book:
            # Delete related chapters and characters
            chapters = session.exec(select(Chapter).where(Chapter.book_id == book_id)).all()
            for ch in chapters:
                session.delete(ch)
            characters = session.exec(select(Character).where(Character.book_id == book_id)).all()
            for c in characters:
                session.delete(c)
            session.delete(book)
            session.commit()


# ── Chapters ──


def add_chapter(
    book_id: str,
    chapter_num: int,
    title: Optional[str] = None,
    raw_text: Optional[str] = None,
) -> Chapter:
    with get_session() as session:
        chapter = Chapter(
            book_id=book_id, chapter_num=chapter_num, title=title, raw_text=raw_text
        )
        session.add(chapter)
        session.commit()
        session.refresh(chapter)
        return chapter


def get_chapters(book_id: str) -> list[Chapter]:
    with get_session() as session:
        return list(
            session.exec(
                select(Chapter)
                .where(Chapter.book_id == book_id)
                .order_by(Chapter.chapter_num)
            ).all()
        )


def get_chapter(chapter_id: str) -> Optional[Chapter]:
    with get_session() as session:
        return session.get(Chapter, chapter_id)


def update_chapter_parsed(chapter_id: str, parsed_json: str):
    with get_session() as session:
        chapter = session.get(Chapter, chapter_id)
        if chapter:
            chapter.parsed_json = parsed_json
            session.add(chapter)
            session.commit()


# ── Characters ──


def add_character(
    book_id: str,
    name: str,
    aliases: Optional[str] = None,
    appearance_count: int = 0,
) -> Character:
    with get_session() as session:
        char = Character(
            book_id=book_id, name=name, aliases=aliases, appearance_count=appearance_count
        )
        session.add(char)
        session.commit()
        session.refresh(char)
        return char


def get_characters(book_id: str) -> list[Character]:
    with get_session() as session:
        return list(
            session.exec(
                select(Character)
                .where(Character.book_id == book_id)
                .order_by(Character.appearance_count.desc())
            ).all()
        )


def assign_voice(character_id: str, voice_profile_id: str):
    with get_session() as session:
        char = session.get(Character, character_id)
        if char:
            char.voice_profile_id = voice_profile_id
            session.add(char)
            session.commit()


# ── Voice Profiles ──


def create_voice_profile(
    name: str,
    ref_audio_path: Optional[str] = None,
    default_emotion: Optional[str] = None,
) -> VoiceProfile:
    with get_session() as session:
        vp = VoiceProfile(name=name, ref_audio_path=ref_audio_path, default_emotion=default_emotion)
        session.add(vp)
        session.commit()
        session.refresh(vp)
        return vp


def list_voice_profiles() -> list[VoiceProfile]:
    with get_session() as session:
        return list(session.exec(select(VoiceProfile)).all())


def get_voice_profile(profile_id: str) -> Optional[VoiceProfile]:
    with get_session() as session:
        return session.get(VoiceProfile, profile_id)


# ── Audio Cache ──


def get_cached_audio(hash_key: str) -> Optional[AudioCache]:
    with get_session() as session:
        return session.get(AudioCache, hash_key)


def store_audio_cache(hash_key: str, audio_path: str, duration_ms: Optional[int] = None):
    with get_session() as session:
        entry = AudioCache(hash=hash_key, audio_path=audio_path, duration_ms=duration_ms)
        session.add(entry)
        session.commit()
