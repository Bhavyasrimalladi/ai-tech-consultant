import httpx
from ingestion.crawler import crawl
from ingestion.database import connect, sync_articles


def fake_site(request):
    if request.url.path == "/robots.txt":
        return httpx.Response(404)
    if "200" in request.url.path:
        return httpx.Response(404)
    return httpx.Response(200, text="<h1>Refunds</h1>")


def test_crawl_saves_pages_and_resumes(tmp_path):
    conn = connect(tmp_path / "test.db")
    entries = [
        {"article_id": i, "url": f"https://example.com/articles/{i}", "lastmod": "x"}
        for i in ("100", "200", "300")
    ]
    sync_articles(conn, entries)
    client = httpx.Client(transport=httpx.MockTransport(fake_site))

    first = crawl(conn, client, tmp_path, limit=1, delay=0)
    assert first["fetched"] == 1
    assert (tmp_path / "100.html").exists()

    second = crawl(conn, client, tmp_path, delay=0)  # only the other two
    assert second["fetched"] == 1
    assert second["missing"] == 1
    conn.close()
