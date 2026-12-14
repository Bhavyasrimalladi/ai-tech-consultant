import json

from ingestion.database import connect
from retrieval.chunking import chunk_article
from retrieval.index import build_index
from retrieval.search import search


class FakeModel:
    """Stands in for the real model: counts two words."""

    def embed(self, texts):
        return [
            [t.lower().count("refund"), t.lower().count("email"), 0.1] for t in texts
        ]

    def query_embed(self, text):
        return self.embed([text])


def article(title, text):
    return {
        "title": title,
        "url": f"https://example.com/{title}",
        "breadcrumbs": ["Home"],
        "text": text,
    }


def test_long_text_is_split():
    chunks = chunk_article(article("A", "word " * 600), size=500)
    assert len(chunks) > 1
    assert all(chunk.startswith("Home > A") for chunk in chunks)


def test_index_search_and_delete(tmp_path):
    conn = connect(tmp_path / "test.db")
    (tmp_path / "1.json").write_text(json.dumps(article("Refunds", "refund refund")))
    (tmp_path / "2.json").write_text(json.dumps(article("Email", "email email")))

    assert build_index(conn, FakeModel(), tmp_path)["indexed"] == 2
    assert build_index(conn, FakeModel(), tmp_path)["unchanged"] == 2
    assert search(conn, FakeModel(), "refund")[0]["title"] == "Refunds"

    (tmp_path / "1.json").unlink()
    assert build_index(conn, FakeModel(), tmp_path)["deleted"] == 1
    conn.close()
