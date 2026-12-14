"""SQLite storage that remembers every article and its crawl status."""

import sqlite3
from pathlib import Path

from app.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    article_id  TEXT PRIMARY KEY,
    url         TEXT NOT NULL,
    lastmod     TEXT,
    status      TEXT NOT NULL DEFAULT 'pending',
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open the database, creating the file and table if needed."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(SCHEMA)
    return conn


def sync_articles(conn: sqlite3.Connection, entries: list[dict]) -> dict:
    """Compare the sitemap with the database and record what changed."""
    rows = conn.execute("SELECT article_id, lastmod, status FROM articles")
    known = {article_id: (lastmod, status) for article_id, lastmod, status in rows}
    active = {key for key, (_, status) in known.items() if status != "removed"}

    # Safety net: a broken or cut-off sitemap must not wipe out the brain.
    if not entries or len(entries) < len(active) * 0.5:
        raise ValueError(
            f"Sitemap has only {len(entries)} articles but the database has "
            f"{len(active)}. Nothing was changed."
        )

    counts = {"added": 0, "updated": 0, "removed": 0, "unchanged": 0}
    seen = set()

    with conn:  # one transaction: all changes are saved, or none
        for entry in entries:
            article_id = entry["article_id"]
            if article_id in seen:
                continue  # same article listed twice
            seen.add(article_id)

            old = known.get(article_id)
            if old is None:
                conn.execute(
                    "INSERT INTO articles (article_id, url, lastmod) VALUES (?, ?, ?)",
                    (article_id, entry["url"], entry["lastmod"]),
                )
                counts["added"] += 1
            elif old[0] != entry["lastmod"] or old[1] == "removed":
                conn.execute(
                    "UPDATE articles SET url = ?, lastmod = ?, status = 'pending', "
                    "updated_at = CURRENT_TIMESTAMP WHERE article_id = ?",
                    (entry["url"], entry["lastmod"], article_id),
                )
                counts["updated"] += 1
            else:
                counts["unchanged"] += 1

        for article_id in active - seen:
            conn.execute(
                "UPDATE articles SET status = 'removed', "
                "updated_at = CURRENT_TIMESTAMP WHERE article_id = ?",
                (article_id,),
            )
            counts["removed"] += 1

    return counts
