from datetime import UTC, datetime

import pytest

from article.models import ArticlePage, TILPage
from book.models import Author, BookAuthor, BookPage
from core.models import SocialMediaLinks
from home.models import HomePage


@pytest.mark.django_db
def test_markdown_home(client, root_page, site, monkeypatch):
    monkeypatch.setattr(HomePage, "per_page", 3)
    home = root_page.add_child(
        instance=HomePage(
            title="Field notes",
            intro="<p>Writing about <b>Python</b> &amp; databases.</p>",
            sidebar=[
                (
                    "text",
                    {"title": "About", "text": "<p>I build tools for developers.</p>"},
                ),
                ("search", {"title": "Search"}),
                ("social", {"title": "Elsewhere"}),
                ("activity", {"title": "Activity"}),
                ("tag", {"title": "Topics"}),
            ],
        )
    )
    SocialMediaLinks.objects.create(
        site=site,
        links=[
            (
                "link",
                {
                    "display": "GitHub",
                    "type": "github",
                    "url": "https://github.com/lasse-cs",
                },
            )
        ],
    )
    for i in range(3):
        home.add_child(
            instance=ArticlePage(
                title=f"Older note {i}",
                first_published_at=datetime(2025, 1, i + 1, tzinfo=UTC),
            )
        )
    book = home.add_child(
        instance=BookPage(
            title="Designing Data-Intensive Applications",
            progress=60,
            intro="<p>Notes on replication and consistency.</p>",
            first_published_at=datetime(2026, 4, 1, tzinfo=UTC),
        )
    )
    BookAuthor.objects.create(
        book=book, author=Author.objects.create(name="Martin Kleppmann")
    )
    home.add_child(
        instance=TILPage(
            title="Batching iterables",
            intro="<p>Splitting a stream with <code>itertools.batched</code>.</p>",
            first_published_at=datetime(2026, 4, 3, tzinfo=UTC),
        )
    )
    article = home.add_child(
        instance=ArticlePage(
            title="Building a task scheduler",
            intro="<p>How to run independent tasks concurrently.</p>",
            first_published_at=datetime(2026, 4, 10, tzinfo=UTC),
        )
    )
    article.tags.add("Python")
    article.save()
    first = client.get(home.url, headers={"Accept": "text/markdown"}).content.decode()
    assert "Writing about **Python** & databases." in first
    assert (
        first.index("## About") < first.index("## Elsewhere") < first.index("## Topics")
    )
    assert "## About" in first
    assert "## Search" not in first and "## Activity" not in first
    assert "[GitHub](https://github.com/lasse-cs)" in first
    assert "[Python](" in first
    assert "Book by Martin Kleppmann · 60% read" in first
    assert "2026-04-03 · TIL" in first
    assert "2026-04-10 · Article" in first
    assert "[Older posts](?page=2&format=md)" in first
    second = client.get(home.url, {"page": 2, "format": "md"}).content.decode()
    assert "[Newer posts](?page=1&format=md)" in second
    assert "Older note" in second
    assert "## About" not in second and "Writing about" not in second


@pytest.mark.django_db
def test_empty_home(client, root_page):
    home = root_page.add_child(
        instance=HomePage(
            title="Notes",
            intro="<p>Welcome</p>",
            sidebar=[("tag", {"title": "Topics"}), ("social", {"title": "Links"})],
        )
    )
    assert (
        client.get(home.url, {"format": "md"})
        .content.decode()
        .split("---\n", 2)[2]
        .rsplit("```json", 1)[0]
        .strip()
        == "# Notes\n\nWelcome\n\n## Recent posts\n\nNo posts found."
    )
