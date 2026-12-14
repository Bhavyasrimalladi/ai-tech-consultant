"""Download the sitemap, pick out the articles and save them."""

import logging
import re
import time
import xml.etree.ElementTree as ET

import httpx
from app.config import MAX_RETRIES, REQUEST_TIMEOUT_SECONDS, SITEMAP_URL, USER_AGENT

from ingestion.database import connect, sync_articles

logger = logging.getLogger(__name__)

NAMESPACE = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
ARTICLE_PATTERN = re.compile(r"/support/solutions/articles/(\d+)")


def download_sitemap(url: str = SITEMAP_URL) -> bytes:
    """Fetch the sitemap, waiting longer after each failed attempt."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = httpx.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=REQUEST_TIMEOUT_SECONDS,
                follow_redirects=True,
            )
            response.raise_for_status()
            return response.content
        except httpx.HTTPError as error:
            logger.warning("Attempt %s failed: %s", attempt, error)
            if attempt == MAX_RETRIES:
                raise
            time.sleep(2**attempt)  # 2 seconds, then 4
    raise RuntimeError("No attempts were made to download the sitemap")


def parse_articles(xml_bytes: bytes) -> list[dict]:
    """Return one dictionary per article found in the sitemap."""
    root = ET.fromstring(xml_bytes)
    articles = []
    for url_tag in root.findall("sm:url", NAMESPACE):
        url = url_tag.findtext("sm:loc", default="", namespaces=NAMESPACE).strip()
        match = ARTICLE_PATTERN.search(url)
        if not match:
            continue  # home, category and folder pages are skipped
        articles.append(
            {
                "article_id": match.group(1),
                "url": url,
                "lastmod": url_tag.findtext(
                    "sm:lastmod", default="", namespaces=NAMESPACE
                ),
            }
        )
    return articles


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    articles = parse_articles(download_sitemap())
    logger.info("Found %s articles in the sitemap", len(articles))

    conn = connect()
    try:
        logger.info("Changes: %s", sync_articles(conn, articles))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
