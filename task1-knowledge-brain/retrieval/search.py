"""Find the chunks whose meaning is closest to a question."""

import sys

import numpy as np
from ingestion.database import connect

from retrieval.index import load_model


def search(conn, model, question: str, top_k: int = 5) -> list[dict]:
    rows = conn.execute("SELECT title, url, text, vector FROM chunks").fetchall()
    if not rows:
        return []
    matrix = np.stack([np.frombuffer(row[3], dtype=np.float32) for row in rows])
    query = np.asarray(next(iter(model.query_embed(question))), dtype=np.float32)

    # Cosine similarity: closer to 1 means closer in meaning.
    scores = matrix @ query / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(query))
    best = np.argsort(scores)[::-1][:top_k]
    return [
        {
            "score": float(scores[i]),
            "title": rows[i][0],
            "url": rows[i][1],
            "text": rows[i][2],
        }
        for i in best
    ]


def main() -> None:
    question = " ".join(sys.argv[1:]) or "How do refunds work?"
    conn = connect()
    try:
        for result in search(conn, load_model(), question):
            print(f"{result['score']:.2f}  {result['title']}\n      {result['url']}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
