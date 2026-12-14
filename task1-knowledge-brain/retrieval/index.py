"""Turn chunks into embeddings (lists of numbers) and store them."""

import hashlib
import json
import logging
from pathlib import Path

import numpy as np
from app.config import ARTICLES_DIR, EMBEDDING_MODEL
from ingestion.database import connect

from retrieval.chunking import chunk_article

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    article_id TEXT NOT NULL,
    position   INTEGER NOT NULL,
    title      TEXT,
    url        TEXT,
    text       TEXT NOT NULL,
    hash       TEXT NOT NULL,
    vector     BLOB NOT NULL,
    PRIMARY KEY (article_id, position)
);
"""


def load_model():
    from fastembed import TextEmbedding  # slow to import, so done only here

    return TextEmbedding(EMBEDDING_MODEL)


def build_index(conn, model, articles_dir: Path) -> dict:
    """Embed new or changed articles and drop deleted ones."""
    conn.execute(SCHEMA)
    counts = {"indexed": 0, "unchanged": 0, "deleted": 0}
    files = {path.stem: path for path in articles_dir.glob("*.json")}
    stored = dict(conn.execute("SELECT article_id, hash FROM chunks"))

    with conn:
        for article_id in set(stored) - set(files):
            conn.execute("DELETE FROM chunks WHERE article_id = ?", (article_id,))
            counts["deleted"] += 1

    for number, (article_id, path) in enumerate(sorted(files.items()), start=1):
        article = json.loads(path.read_text(encoding="utf-8"))
        chunks = chunk_article(article)
        digest = hashlib.sha256("\n".join(chunks).encode()).hexdigest()
        if stored.get(article_id) == digest:
            counts["unchanged"] += 1
        else:
            vectors = list(model.embed(chunks)) if chunks else []
            with conn:  # one article at a time, so a restart resumes
                conn.execute("DELETE FROM chunks WHERE article_id = ?", (article_id,))
                for position, (text, vector) in enumerate(zip(chunks, vectors)):
                    conn.execute(
                        "INSERT INTO chunks VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            article_id,
                            position,
                            article["title"],
                            article["url"],
                            text,
                            digest,
                            np.asarray(vector, dtype=np.float32).tobytes(),
                        ),
                    )
            counts["indexed"] += 1
        if number % 50 == 0:
            logger.info("Progress %s/%s", number, len(files))
    return counts


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    conn = connect()
    try:
        logger.info("Finished: %s", build_index(conn, load_model(), ARTICLES_DIR))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
