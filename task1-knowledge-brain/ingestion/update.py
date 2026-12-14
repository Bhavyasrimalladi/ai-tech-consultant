"""Daily job: find changes, then update only what changed."""

import logging

import httpx
from app.config import ARTICLES_DIR, HTML_DIR, REQUEST_TIMEOUT_SECONDS, USER_AGENT
from retrieval.index import build_index, load_model

from ingestion.crawler import crawl
from ingestion.database import connect, sync_articles
from ingestion.extract import extract_all
from ingestion.sitemap import download_sitemap, parse_articles

logger = logging.getLogger(__name__)


def run_update(conn, client, model, entries, html_dir, articles_dir, delay=1.0) -> dict:
    report = {"sitemap": sync_articles(conn, entries)}
    report["crawl"] = crawl(conn, client, html_dir, delay=delay)
    report["extract"] = extract_all(conn, html_dir, articles_dir)
    report["index"] = build_index(conn, model, articles_dir)
    return report


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    entries = parse_articles(download_sitemap())
    conn = connect()
    try:
        with httpx.Client(
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
        ) as client:
            report = run_update(
                conn, client, load_model(), entries, HTML_DIR, ARTICLES_DIR
            )
        logger.info("Daily update finished: %s", report)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
