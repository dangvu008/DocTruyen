"""EPUB parser — extract chapters and metadata from .epub files."""

import os
import re
from typing import Optional

try:
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup

    HAS_EBOOKLIB = True
except ImportError:
    HAS_EBOOKLIB = False


def parse_epub(file_path: str) -> dict:
    """Parse an EPUB file into structured chapters.

    Returns:
        {
            "title": str,
            "author": str | None,
            "cover_path": str | None,
            "chapters": [{"num": int, "title": str, "text": str}, ...]
        }
    """
    if not HAS_EBOOKLIB:
        raise ImportError("ebooklib and beautifulsoup4 are required. Install with: pip install ebooklib beautifulsoup4")

    book = epub.read_epub(file_path, options={"ignore_ncx": False})

    title = book.get_metadata("DC", "title")
    title = title[0][0] if title else os.path.basename(file_path)

    author = book.get_metadata("DC", "creator")
    author = author[0][0] if author else None

    cover_path = _extract_cover(book, file_path)
    chapters = _extract_chapters(book)

    return {
        "title": title,
        "author": author,
        "cover_path": cover_path,
        "chapters": chapters,
    }


def _extract_cover(book: "epub.EpubBook", file_path: str) -> Optional[str]:
    """Try to extract cover image from EPUB."""
    try:
        cover_dir = os.path.join(os.path.dirname(file_path), ".covers")
        os.makedirs(cover_dir, exist_ok=True)

        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_COVER or "cover" in (item.get_name() or "").lower():
                if any(item.get_name().lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png"]):
                    ext = os.path.splitext(item.get_name())[1]
                    cover_file = os.path.join(cover_dir, f"cover_{hash(file_path) % 10000}{ext}")
                    with open(cover_file, "wb") as f:
                        f.write(item.get_content())
                    return cover_file
    except Exception:
        pass
    return None


def _extract_chapters(book: "epub.EpubBook") -> list[dict]:
    """Extract text content from EPUB spine items."""
    chapters = []
    num = 0

    for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
        content = item.get_content().decode("utf-8", errors="replace")
        soup = BeautifulSoup(content, "html.parser")

        # Skip empty or navigation-only pages
        text = soup.get_text(separator="\n", strip=True)
        if len(text.strip()) < 50:
            continue

        num += 1

        # Try to find chapter title from headings
        title = None
        for tag in ["h1", "h2", "h3", "title"]:
            heading = soup.find(tag)
            if heading:
                title = heading.get_text(strip=True)
                break

        if not title:
            title = f"Chương {num}"

        # Clean up text: normalize whitespace, remove excessive blank lines
        text = _clean_text(text)

        chapters.append({"num": num, "title": title, "text": text})

    return chapters


def _clean_text(text: str) -> str:
    """Clean extracted HTML text."""
    # Normalize line breaks
    text = re.sub(r"\r\n?", "\n", text)
    # Collapse 3+ newlines to 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove leading/trailing whitespace per line
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(lines).strip()
