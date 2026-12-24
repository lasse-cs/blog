import json

import pytest
from bs4 import BeautifulSoup

from article.models import ArticleIndexPage, ArticlePage, TILIndexPage, TILPage
from book.models import BookIndexPage, BookPage


@pytest.mark.django_db
@pytest.mark.parametrize(
    "index_type,item_type",
    [
        (ArticleIndexPage, ArticlePage),
        (TILIndexPage, TILPage),
        (BookIndexPage, BookPage),
    ],
)
def test_markdown_index(client, root_page, index_type, item_type, monkeypatch):
    monkeypatch.setattr(index_type, "per_page", 3)
    index = root_page.add_child(
        instance=index_type(title='Notes: "A & B"', search_description="Read & explore")
    )
    for i in range(6):
        index.add_child(
            instance=item_type(title=f"Entry {i}", intro="<p>Read <b>more</b>.</p>")
        )
    for number in (1, 2):
        params = {"page": number}
        response = client.get(index.url, params, headers={"Accept": "text/markdown"})
        assert response["Content-Type"] == "text/markdown; charset=utf-8"
        assert (
            client.get(index.url, dict(params, format="md")).content == response.content
        )
        html = BeautifulSoup(client.get(index.url, params).content, "html.parser")
        canonical = html.select_one('link[rel="canonical"]')["href"]
        assert canonical == index.full_url + ("?page=2" if number == 2 else "")
        header, body = response.content.decode().split("\n---\n", 1)
        assert header.startswith("---\n")
        fields = dict(line.split(": ", 1) for line in header.splitlines()[1:])
        assert json.loads(fields["url"]) == canonical
        assert json.loads(fields["title"]) == index.title
        assert json.loads(fields["description"]) == index.search_description
        text, footer = body.rsplit("\n```json\n", 1)
        assert footer.endswith("\n```\n")
        assert json.loads(footer.removesuffix("\n```\n")) == json.loads(
            html.select_one('script[type="application/ld+json"]').string
        )
        assert "Read **more**." in text
        assert ("?page=2&format=md" if number == 1 else "?page=1&format=md") in text
        if index_type is BookIndexPage:
            assert (index.intro in text) == (number == 1)
    for route in ("rss", "atom"):
        feed = client.get(f"{index.url}{route}/", {"format": "md"})
        assert feed.status_code == 200
        assert "xml" in feed["Content-Type"]
