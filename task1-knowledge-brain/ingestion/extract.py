"""Turn saved HTML pages into clean JSON: title, text, headings, links, images."""

import argparse
import json
import logging
from pathlib import Path
from urllib.parse import urljoin

from app.config import ARTICLES_DIR, HTML_DIR
from bs4 import BeautifulSoup

from ingestion.database import connect

logger = logging.getLogger(__name__)

# Tried in order, because help-center themes name these differently.
BODY_SELECTORS = [
    "#article-body",
    "article.article-body",
    ".article-body",
    "[itemprop='articleBody']",
    ".article__body",
]
TITLE_SELECTORS = ["h2.heading", "h1.heading", ".article-title", "h1"]
CRUMB_SELECTORS = [".breadcrumb a", ".breadcrumbs a"]
BLOCK_TAGS = ["p", "div", "li", "tr", "h1", "h2", "h3", "h4", "pre", "blockquote"]


def clean(text: str) -> str:
    """Collapse repeated spaces."""
    return " ".join(text.split())


def first_match(soup, selectors: list[str]):
    for selector in selectors:
        found = soup.select_one(selector)
        if found:
            return found
    return None


def extract_article(html: str, url: str) -> dict | None:
    """Return the article's content, or None if the body cannot be found."""
    soup = BeautifulSoup(html, "html.parser")
    body = first_match(soup, BODY_SELECTORS)
    if body is None:
        return None

    title_tag = first_match(soup, TITLE_SELECTORS) or soup.title
    title = clean(title_tag.get_text(" ")) if title_tag else ""

    breadcrumbs = []
    for selector in CRUMB_SELECTORS:
        breadcrumbs = [clean(a.get_text(" ")) for a in soup.select(selector)]
        if breadcrumbs:
            break

    for tag in body(["script", "style"]):
        tag.decompose()

    headings = [clean(h.get_text(" ")) for h in body(["h1", "h2", "h3", "h4"])]
    links = [
        urljoin(url, a["href"])
        for a in body.find_all("a", href=True)
        if not a["href"].startswith(("#", "mailto:", "javascript:"))
    ]

    images: list[dict[str, str | int]] = []
    for img in body.find_all("img"):
        src = img.get("src", "")
        if not src or src.startswith("data:"):
            img.decompose()
            continue
        images.append(
            {
                "number": len(images) + 1,
                "url": urljoin(url, src),
                "alt": img.get("alt", ""),
            }
        )
        # A marker keeps each image next to the text that talks about it.
        img.replace_with(f" [IMAGE {len(images)}] ")

    for tag in body.find_all(BLOCK_TAGS + ["br"]):
        tag.insert_after("\n")
    lines = (clean(line) for line in body.get_text().split("\n"))
    text = "\n".join(line for line in lines if line)

    return {
        "url": url,
        "title": title,
        "breadcrumbs": breadcrumbs,
        "headings": [h for h in headings if h],
        "text": text,
        "links": list(dict.fromkeys(links)),  # no repeats, same order
        "images": images,
    }


def extract_all(conn, html_dir: Path, out_dir: Path, limit: int | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {"extracted": 0, "no_body": 0, "deleted": 0}

    # Removed articles must not stay in the brain.
    for (article_id,) in conn.execute(
        "SELECT article_id FROM articles WHERE status IN ('removed', 'missing')"
    ):
        old_file = out_dir / f"{article_id}.json"
        if old_file.exists():
            old_file.unlink()
            counts["deleted"] += 1

    rows = conn.execute(
        "SELECT article_id, url, lastmod FROM articles "
        "WHERE status = 'fetched' ORDER BY article_id"
    ).fetchall()
    for article_id, url, lastmod in rows[:limit]:
        html = (html_dir / f"{article_id}.html").read_text(encoding="utf-8")
        article = extract_article(html, url)
        if article is None:
            logger.warning("No article body found: %s", url)
            counts["no_body"] += 1
            continue
        article = {"article_id": article_id, "lastmod": lastmod, **article}
        (out_dir / f"{article_id}.json").write_text(
            json.dumps(article, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        counts["extracted"] += 1
    return counts


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    parser = argparse.ArgumentParser(description="Extract saved articles")
    parser.add_argument("--limit", type=int, help="only process this many")
    args = parser.parse_args()

    conn = connect()
    try:
        logger.info(
            "Finished: %s", extract_all(conn, HTML_DIR, ARTICLES_DIR, args.limit)
        )
    finally:
        conn.close()


if __name__ == "__main__":
    main()
