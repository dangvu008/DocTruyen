"""Web scraper — fetch story chapters from online sources.

Phase 2+ implementation. Currently provides a basic HTTP-based scraper.
Full Playwright-based scraper to be added later.
"""

import re
from typing import Optional

try:
    import httpx
    from bs4 import BeautifulSoup

    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False


async def scrape_chapter(url: str) -> dict:
    """Scrape a single chapter page.

    Returns:
        {"title": str, "text": str, "next_url": str | None}
    """
    if not HAS_DEPS:
        raise ImportError("httpx and beautifulsoup4 are required.")

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=30.0,
        headers={"User-Agent": "NarrateStudio/1.0"},
    ) as client:
        resp = await client.get(url)
        resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    # Try common Vietnamese story site selectors
    title = _extract_title(soup)
    text = _extract_content(soup)
    next_url = _find_next_link(soup, url)

    return {"title": title, "text": text, "next_url": next_url}


def _extract_title(soup: BeautifulSoup) -> str:
    for selector in ["h1.chapter-title", "h2.chapter-title", ".chapter-name", "h1"]:
        el = soup.select_one(selector)
        if el:
            return el.get_text(strip=True)
    return "Untitled"


def _extract_content(soup: BeautifulSoup) -> str:
    """Extract main story text from page."""
    # Common content selectors for Vietnamese story sites
    for selector in [
        "#chapter-content",
        ".chapter-content",
        "#content",
        ".content-text",
        ".box-chap",
        "#chapter-c",
        "article",
    ]:
        el = soup.select_one(selector)
        if el and len(el.get_text(strip=True)) > 100:
            # Remove ads and scripts
            for tag in el.find_all(["script", "style", "ins", ".ads", ".quangcao"]):
                tag.decompose()
            text = el.get_text(separator="\n", strip=True)
            return _clean_scraped_text(text)

    return ""


def _find_next_link(soup: BeautifulSoup, current_url: str) -> Optional[str]:
    """Find the 'next chapter' link."""
    for selector in [
        "a#next_chap",
        "a.next-chap",
        "a[rel='next']",
        "a:has(> .fa-chevron-right)",
    ]:
        el = soup.select_one(selector)
        if el and el.get("href"):
            href = el["href"]
            if href.startswith("/"):
                from urllib.parse import urljoin
                return urljoin(current_url, href)
            return href
    return None


def _clean_scraped_text(text: str) -> str:
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()
