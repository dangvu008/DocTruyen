"""PDF parser — extract text from PDF files using PyMuPDF."""

import os
import re
from typing import Optional

try:
    import fitz  # PyMuPDF

    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False


def parse_pdf(file_path: str) -> dict:
    """Parse a PDF file into structured chapters.

    Returns:
        {
            "title": str,
            "author": str | None,
            "chapters": [{"num": int, "title": str, "text": str}, ...]
        }
    """
    if not HAS_PYMUPDF:
        raise ImportError("PyMuPDF is required. Install with: pip install PyMuPDF")

    doc = fitz.open(file_path)

    title = doc.metadata.get("title") or os.path.basename(file_path).rsplit(".", 1)[0]
    author = doc.metadata.get("author") or None

    # Extract all text with page boundaries
    pages_text = []
    for page in doc:
        pages_text.append(page.get_text("text"))

    full_text = "\n\n".join(pages_text)
    chapters = _detect_chapters(full_text)

    if not chapters:
        # No chapter markers — split by pages into groups
        chapters = _split_by_pages(pages_text)

    doc.close()
    return {"title": title, "author": author, "chapters": chapters}


CHAPTER_RE = re.compile(
    r"^(Chương|CHƯƠNG|Chapter|CHAPTER|Hồi|HỒI)\s+(\d+)[^\n]*",
    re.MULTILINE | re.IGNORECASE,
)


def _detect_chapters(text: str) -> list[dict]:
    """Detect chapter headings by font size or patterns."""
    matches = list(CHAPTER_RE.finditer(text))
    if len(matches) < 2:
        return []

    chapters = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        chapter_text = text[start:end].strip()
        title_line = chapter_text.split("\n", 1)[0].strip()
        body = chapter_text.split("\n", 1)[1].strip() if "\n" in chapter_text else ""

        chapters.append({"num": i + 1, "title": title_line, "text": body})

    return chapters


def _split_by_pages(pages_text: list[str], pages_per_chapter: int = 10) -> list[dict]:
    """Fallback: group pages into pseudo-chapters."""
    chapters = []
    for i in range(0, len(pages_text), pages_per_chapter):
        chunk = "\n\n".join(pages_text[i : i + pages_per_chapter]).strip()
        if chunk:
            chapters.append({
                "num": len(chapters) + 1,
                "title": f"Phần {len(chapters) + 1}",
                "text": chunk,
            })
    return chapters
