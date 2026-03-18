"""NLP API routes — analyze chapters, extract characters."""

import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from engine.db import repository as repo
from engine.nlp.character_graph import CharacterGraph
from engine.nlp.dialogue_detector import detect_segments
from engine.nlp.emotion_tagger import tag_emotion

router = APIRouter(prefix="/api/nlp", tags=["nlp"])


class AnalyzeResponse(BaseModel):
    chapter_id: str
    segment_count: int
    dialogue_count: int
    narration_count: int
    characters_found: list[dict]


class CharacterResponse(BaseModel):
    id: str
    name: str
    aliases: list[str]
    appearance_count: int
    voice_profile_id: str | None
    gender: str | None = None


@router.post("/analyze/{book_id}/{chapter_id}", response_model=AnalyzeResponse)
def analyze_chapter(book_id: str, chapter_id: str):
    """Run NLP analysis on a chapter: dialogue detection + character extraction."""
    chapter = repo.get_chapter(chapter_id)
    if not chapter or chapter.book_id != book_id:
        raise HTTPException(404, "Chapter not found")

    if not chapter.raw_text:
        raise HTTPException(400, "Chapter has no text content")

    # Step 1: Detect dialogue segments
    segments = detect_segments(chapter.raw_text)

    # Step 2: Tag emotions for dialogue segments
    for seg in segments:
        if seg.segment_type.value == "dialogue":
            emotion = tag_emotion(seg.text)
            seg.emotion = emotion.to_fish_tag()

    # Step 3: Extract characters
    graph = CharacterGraph()
    graph.analyze_text(chapter.raw_text)

    # Save parsed segments
    segment_dicts = [s.to_dict() for s in segments]
    repo.update_chapter_parsed(chapter_id, json.dumps(segment_dicts, ensure_ascii=False))

    # Save/update characters
    existing_chars = {c.name: c for c in repo.get_characters(book_id)}
    for char_info in graph.get_ranked(limit=20):
        if char_info.name in existing_chars:
            # Update count (could add repo method for this)
            pass
        else:
            repo.add_character(
                book_id=book_id,
                name=char_info.name,
                aliases=json.dumps(char_info.aliases, ensure_ascii=False) if char_info.aliases else None,
                appearance_count=char_info.count,
            )

    dialogue_count = sum(1 for s in segments if s.segment_type.value == "dialogue")
    narration_count = sum(1 for s in segments if s.segment_type.value == "narration")

    return AnalyzeResponse(
        chapter_id=chapter_id,
        segment_count=len(segments),
        dialogue_count=dialogue_count,
        narration_count=narration_count,
        characters_found=[c.to_dict() for c in graph.get_ranked(limit=10)],
    )


@router.post("/analyze-book/{book_id}")
def analyze_book(book_id: str):
    """Analyze all chapters in a book."""
    chapters = repo.get_chapters(book_id)
    if not chapters:
        raise HTTPException(404, "No chapters found")

    results = []
    for chapter in chapters:
        if chapter.raw_text:
            result = analyze_chapter(book_id, chapter.id)
            results.append(result)

    return {"book_id": book_id, "chapters_analyzed": len(results)}


@router.get("/characters/{book_id}", response_model=list[CharacterResponse])
def get_characters(book_id: str):
    """Get all characters for a book, ranked by frequency."""
    characters = repo.get_characters(book_id)
    return [
        CharacterResponse(
            id=c.id,
            name=c.name,
            aliases=c.get_aliases(),
            appearance_count=c.appearance_count,
            voice_profile_id=c.voice_profile_id,
        )
        for c in characters
    ]


@router.get("/voice-suggestions/{book_id}")
def suggest_voices(book_id: str):
    """Suggest voice assignments for characters in a book."""
    chapters = repo.get_chapters(book_id)
    full_text = "\n\n".join(ch.raw_text for ch in chapters if ch.raw_text)

    graph = CharacterGraph()
    graph.analyze_text(full_text)

    return {"suggestions": graph.suggest_voice_assignments()}
