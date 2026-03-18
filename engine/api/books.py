"""Book API routes — import, list, and manage books."""

import json
import os
import tempfile
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from engine.content.epub_parser import parse_epub
from engine.content.pdf_parser import parse_pdf
from engine.content.txt_parser import parse_txt
from engine.db import repository as repo

router = APIRouter(prefix="/api/books", tags=["books"])


class BookResponse(BaseModel):
    id: str
    title: str
    author: Optional[str]
    source_type: Optional[str]
    cover_path: Optional[str]
    last_position: Optional[str]
    chapter_count: int = 0


class ChapterResponse(BaseModel):
    id: str
    chapter_num: int
    title: Optional[str]
    has_text: bool
    has_parsed: bool


class ChapterDetailResponse(BaseModel):
    id: str
    chapter_num: int
    title: Optional[str]
    raw_text: Optional[str]
    segments: list[dict] = []


@router.get("/", response_model=list[BookResponse])
def list_books():
    books = repo.list_books()
    result = []
    for b in books:
        chapters = repo.get_chapters(b.id)
        result.append(BookResponse(
            id=b.id,
            title=b.title,
            author=b.author,
            source_type=b.source_type,
            cover_path=b.cover_path,
            last_position=b.last_position,
            chapter_count=len(chapters),
        ))
    return result


@router.get("/{book_id}", response_model=BookResponse)
def get_book(book_id: str):
    book = repo.get_book(book_id)
    if not book:
        raise HTTPException(404, "Book not found")
    chapters = repo.get_chapters(book_id)
    return BookResponse(
        id=book.id,
        title=book.title,
        author=book.author,
        source_type=book.source_type,
        cover_path=book.cover_path,
        last_position=book.last_position,
        chapter_count=len(chapters),
    )


@router.delete("/{book_id}")
def delete_book(book_id: str):
    book = repo.get_book(book_id)
    if not book:
        raise HTTPException(404, "Book not found")
    repo.delete_book(book_id)
    return {"ok": True}


@router.get("/{book_id}/chapters", response_model=list[ChapterResponse])
def list_chapters(book_id: str):
    chapters = repo.get_chapters(book_id)
    return [
        ChapterResponse(
            id=ch.id,
            chapter_num=ch.chapter_num,
            title=ch.title,
            has_text=bool(ch.raw_text),
            has_parsed=bool(ch.parsed_json),
        )
        for ch in chapters
    ]


@router.get("/{book_id}/chapters/{chapter_id}", response_model=ChapterDetailResponse)
def get_chapter(book_id: str, chapter_id: str):
    chapter = repo.get_chapter(chapter_id)
    if not chapter or chapter.book_id != book_id:
        raise HTTPException(404, "Chapter not found")
    return ChapterDetailResponse(
        id=chapter.id,
        chapter_num=chapter.chapter_num,
        title=chapter.title,
        raw_text=chapter.raw_text,
        segments=chapter.get_segments(),
    )


@router.post("/import/file")
async def import_file(file: UploadFile = File(...)):
    """Import a book from an uploaded file (EPUB, PDF, TXT)."""
    filename = file.filename or "unknown"
    ext = os.path.splitext(filename)[1].lower()

    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        if ext == ".epub":
            parsed = parse_epub(tmp_path)
        elif ext == ".pdf":
            parsed = parse_pdf(tmp_path)
        elif ext == ".txt":
            text = content.decode("utf-8", errors="replace")
            parsed = parse_txt(text, filename)
        else:
            raise HTTPException(400, f"Unsupported file type: {ext}")

        # Create book record
        book = repo.create_book(
            title=parsed["title"],
            author=parsed.get("author"),
            source_type=ext.lstrip("."),
        )

        # Create chapters
        for ch_data in parsed["chapters"]:
            repo.add_chapter(
                book_id=book.id,
                chapter_num=ch_data["num"],
                title=ch_data.get("title"),
                raw_text=ch_data.get("text"),
            )

        chapters = repo.get_chapters(book.id)
        return BookResponse(
            id=book.id,
            title=book.title,
            author=book.author,
            source_type=book.source_type,
            cover_path=parsed.get("cover_path"),
            last_position=None,
            chapter_count=len(chapters),
        )
    finally:
        os.unlink(tmp_path)


@router.post("/import/text")
def import_text(title: str = Form(...), text: str = Form(...), author: Optional[str] = Form(None)):
    """Import a book from pasted text."""
    parsed = parse_txt(text, title)

    book = repo.create_book(title=title, author=author, source_type="manual")

    for ch_data in parsed["chapters"]:
        repo.add_chapter(
            book_id=book.id,
            chapter_num=ch_data["num"],
            title=ch_data.get("title"),
            raw_text=ch_data.get("text"),
        )

    chapters = repo.get_chapters(book.id)
    return BookResponse(
        id=book.id,
        title=book.title,
        author=book.author,
        source_type="manual",
        cover_path=None,
        last_position=None,
        chapter_count=len(chapters),
    )


@router.put("/{book_id}/position")
def update_position(book_id: str, position: str = Form(...)):
    repo.update_book_position(book_id, position)
    return {"ok": True}
