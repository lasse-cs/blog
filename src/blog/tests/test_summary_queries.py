import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from pytest_django.asserts import assertContains

from article.factories import ArticleIndexPageFactory, ArticlePageFactory
from book.factories import BookIndexPageFactory, BookPageWithAuthorFactory
from home.factories import HomePageFactory


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/", "/search/?query=Example"])
def test_mixed_summaries_batch_queries(client, site, path):
    home = HomePageFactory(parent=site.root_page)
    site.root_page = home
    site.save()
    articles = ArticleIndexPageFactory(parent=home, slug="articles")
    books = BookIndexPageFactory(parent=home, slug="books")

    def add_pair(number):
        ArticlePageFactory(
            parent=articles, title=f"Example article {number}", tags=[f"Tag {number}"]
        )
        BookPageWithAuthorFactory(
            parent=books,
            title=f"Example book {number}",
            author__author__name=f"Author {number}",
        )

    def query_count(number):
        client.get(path)  # Generate cover renditions before measuring.
        with CaptureQueriesContext(connection) as queries:
            response = client.get(path)
        assertContains(response, f"Tag {number}")
        assertContains(response, f"Author {number}")
        return len(queries)

    add_pair(1)
    baseline = query_count(1)
    add_pair(2)
    assert query_count(2) == baseline
