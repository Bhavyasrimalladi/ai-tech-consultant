"""Politely download every waiting article. Safe to stop and run again."""

import argparse
import logging
import time
from pathlib import Path
from urllib.robotparser import RobotFileParser

import httpx
from app.config import (
    BATCH_PAUSE_SECONDS,
    BATCH_SIZE,
    CRAWL_DELAY_SECONDS,
    HTML_DIR,
    MAX_FAILURES_IN_A_ROW,
    MAX_RETRIES,
    REQUEST_TIMEOUT_SECONDS,
    USER_AGENT,
)

from ingestion.database import connect

logger = logging.getLogger(__name__)


def load_robots(client: httpx.Client, any_url: str) -> RobotFileParser:
    """Read robots.txt, the site's rules for automated visitors."""
    response = client.get(str(httpx.URL(any_url).join("/robots.txt")))
    if response.status_code != 404:
        response.raise_for_status()
    robots = RobotFileParser()
    robots.parse(response.text.splitlines() if response.status_code == 200 else [])
    return robots


def fetch_article(client: httpx.Client, article_id: str, url: str) -> tuple[str, str]:
    """Return (status, html or error message) for one article."""
    error = "unknown error"
    for attempt in range(1, MAX_RETRIES + 1):
        wait = 2**attempt
        try:
            response = client.get(url)
            if response.status_code in (404, 410):
                return "missing", f"HTTP {response.status_code}"
            if response.status_code == 429:  # "slow down"
                retry_after = response.headers.get("Retry-After", "")
                wait = int(retry_after) if retry_after.isdigit() else 60
            response.raise_for_status()
            if article_id not in str(response.url):
                return "failed", f"Redirected to {response.url}"
            return "fetched", response.text
        except httpx.HTTPError as exc:
            error = str(exc)
            logger.warning("%s attempt %s failed: %s", article_id, attempt, error)
            if attempt < MAX_RETRIES:
                time.sleep(wait)
    return "failed", error


def crawl(
    conn,
    client: httpx.Client,
    html_dir: Path,
    limit: int | None = None,
    delay: float = CRAWL_DELAY_SECONDS,
) -> dict:
    """Download pending and previously failed articles, saving progress each time."""
    rows = conn.execute(
        "SELECT article_id, url FROM articles "
        "WHERE status IN ('pending', 'failed') ORDER BY article_id"
    ).fetchall()
    rows = rows[:limit]
    counts = {"fetched": 0, "failed": 0, "missing": 0, "blocked": 0}
    if not rows:
        return counts

    html_dir.mkdir(parents=True, exist_ok=True)
    robots = load_robots(client, rows[0][1])
    failures_in_a_row = 0

    for number, (article_id, url) in enumerate(rows, start=1):
        if robots.can_fetch(USER_AGENT, url):
            status, content = fetch_article(client, article_id, url)
        else:
            status, content = "blocked", "Disallowed by robots.txt"

        if status == "fetched":
            (html_dir / f"{article_id}.html").write_text(content, encoding="utf-8")
        else:
            logger.warning("%s: %s (%s)", article_id, status, content)

        with conn:  # saved straight away, so a restart continues from here
            conn.execute(
                "UPDATE articles SET status = ?, updated_at = CURRENT_TIMESTAMP "
                "WHERE article_id = ?",
                (status, article_id),
            )
        counts[status] += 1

        failures_in_a_row = failures_in_a_row + 1 if status == "failed" else 0
        if failures_in_a_row >= MAX_FAILURES_IN_A_ROW:
            logger.error("Too many failures in a row. Stopping; run again later.")
            break

        time.sleep(delay)
        if number % BATCH_SIZE == 0 and number < len(rows):
            logger.info("Progress %s/%s: %s", number, len(rows), counts)
            time.sleep(BATCH_PAUSE_SECONDS if delay else 0)

    return counts


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    parser = argparse.ArgumentParser(description="Download help articles")
    parser.add_argument("--limit", type=int, help="only download this many")
    args = parser.parse_args()

    conn = connect()
    try:
        with httpx.Client(
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
        ) as client:
            logger.info("Finished: %s", crawl(conn, client, HTML_DIR, args.limit))
    except KeyboardInterrupt:
        logger.info("Stopped. Run the same command again to continue.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
