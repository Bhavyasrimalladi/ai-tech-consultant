from ingestion.extract import extract_article

PAGE = """<html><body>
<div class="breadcrumb"><a href="/">Home</a><a href="/c">Billing</a></div>
<h2 class="heading">How Refunds Work</h2>
<article class="article-body" id="article-body">
  <h3>Steps</h3>
  <p>Open <b>Finance</b>, then click Refund.</p>
  <img src="/img/a.png" alt="Refund button">
  <a href="/other">Related</a>
</article></body></html>"""


def test_extracts_text_and_images():
    article = extract_article(PAGE, "https://example.com/articles/1")
    assert article["title"] == "How Refunds Work"
    assert article["breadcrumbs"] == ["Home", "Billing"]
    assert "Open Finance, then click Refund." in article["text"]
    assert "[IMAGE 1]" in article["text"]
    assert article["images"][0]["url"] == "https://example.com/img/a.png"


def test_page_without_body_is_rejected():
    assert extract_article("<h1>Login</h1>", "https://example.com") is None
