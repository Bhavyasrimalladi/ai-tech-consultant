from ingestion.database import connect, sync_articles
from ingestion.sitemap import parse_articles

SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.com/support/solutions/folders/1</loc></url>
  <url><loc>https://example.com/support/solutions/articles/100-refunds</loc>
       <lastmod>2026-01-01</lastmod></url>
  <url><loc>https://example.com/support/solutions/articles/200-emails</loc>
       <lastmod>2026-01-01</lastmod></url>
</urlset>"""


def test_only_articles_are_parsed():
    ids = [a["article_id"] for a in parse_articles(SAMPLE)]
    assert ids == ["100", "200"]


def test_sync_detects_changes(tmp_path):
    conn = connect(tmp_path / "test.db")
    articles = parse_articles(SAMPLE)

    assert sync_articles(conn, articles)["added"] == 2
    assert sync_articles(conn, articles)["unchanged"] == 2

    articles[0]["lastmod"] = "2026-02-02"
    result = sync_articles(conn, articles[:1])
    assert result["updated"] == 1
    assert result["removed"] == 1
    conn.close()
