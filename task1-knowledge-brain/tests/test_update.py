import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ingestion.database import connect
from ingestion.update import run_update


class FakeModel:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


def page(request):
    if request.url.path == "/robots.txt":
        return httpx.Response(404)
    return httpx.Response(
        200, text="<h1>T</h1><article id='article-body'><p>Hi</p></article>"
    )


def test_removed_article_leaves_the_index(tmp_path):
    conn = connect(tmp_path / "test.db")
    client = httpx.Client(transport=httpx.MockTransport(page))
    entries = [
        {"article_id": i, "url": f"https://example.com/articles/{i}", "lastmod": "x"}
        for i in ("100", "200")
    ]
    args = (tmp_path / "html", tmp_path / "articles")

    run_update(conn, client, FakeModel(), entries, *args, delay=0)
    report = run_update(conn, client, FakeModel(), entries[:1], *args, delay=0)

    assert report["sitemap"]["removed"] == 1
    ids = conn.execute("SELECT DISTINCT article_id FROM chunks").fetchall()
    assert ids == [("100",)]
    conn.close()
