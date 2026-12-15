import json

import pytest
from bs4 import BeautifulSoup
from django.core.exceptions import ValidationError
from django.utils import timezone

from article.factories import ArticleIndexPageFactory, ArticlePageFactory
from article.models import ArticlePage, TILPage
from core.models import PageTag
from home.factories import HomePageFactory

pytestmark = pytest.mark.django_db


def metadata(client, page, params=None):
    response = client.get(page.url, params)
    assert response.status_code == 200
    head = BeautifulSoup(response.content, "html.parser").head
    (link,) = head.select('link[rel="canonical"]')
    assert head.select_one('meta[property="og:url"]')["content"] == link["href"]
    (script,) = head.select('script[type="application/ld+json"]')
    return link["href"], json.loads(script.string)["@graph"]


def test_article(client, root_page, django_user_model):
    owner = django_user_model.objects.create(username="private", first_name="Lasse")
    article = ArticlePageFactory(
        parent=ArticleIndexPageFactory(parent=root_page),
        title="A </script><script>alert(1)</script> & B",
        slug="safe",
        owner=owner,
        first_published_at=timezone.now(),
        last_published_at=timezone.now(),
    )
    url, (page, post, trail) = metadata(client, article, {"utm_source": "feed"})
    assert trail["@type"] == "BreadcrumbList"
    assert page["breadcrumb"] == {"@id": trail["@id"]}
    items = trail["itemListElement"]
    assert [item["position"] for item in items] == [1, 2, 3]
    assert [item["name"] for item in items] == [
        "Home",
        article.get_parent().title,
        article.title,
    ]
    assert items[-1]["item"] == url
    soup = BeautifulSoup(client.get(article.url).content, "html.parser")
    crumbs = soup.select('header.site-header nav[aria-label="Breadcrumb"] > ol > li')
    assert [li.get_text(strip=True) for li in crumbs] == [i["name"] for i in items]
    assert [li.a["href"] for li in crumbs[:-1]] == [i["item"] for i in items[:-1]]
    assert crumbs[-1].select_one('span[aria-current="page"]') is not None
    assert crumbs[-1].a is None
    assert url == page["@id"] == article.full_url
    assert post["mainEntityOfPage"]["@id"] == url
    assert post["@type"] == "BlogPosting"
    assert post["headline"] == article.title
    assert post["datePublished"] == article.first_published_at.isoformat()
    assert post["dateModified"] == article.last_published_at.isoformat()
    assert post["author"] == {"@type": "Person", "name": "Lasse"}
    assert "image" not in post


def test_til_override(client, root_page):
    url = "https://example.org/post/?a=1&b=2"
    til = TILPage(title="Tip", slug="tip", canonical_url=url)
    root_page.add_child(instance=til)
    canonical, (_, post, trail) = metadata(client, til)
    assert trail["itemListElement"][-1]["item"] == url
    assert canonical == url
    assert post["@id"] == url + "#post"


@pytest.mark.parametrize(
    "value", ["/relative", "ftp://example.org", "https://example.org/#x"]
)
def test_invalid_canonical(value):
    with pytest.raises(ValidationError):
        ArticlePage._meta.get_field("canonical_url").clean(value, None)


def test_home(client, site):
    site.site_name = "Example"
    site.root_page = HomePageFactory(parent=site.root_page)
    site.save()
    url, (page, website) = metadata(client, site.root_page, {"page": "1"})
    assert url == site.root_url + "/"
    assert website["@type"] == "WebSite"
    assert page["isPartOf"]["@id"] == website["@id"]


def test_index_pagination(client, root_page):
    index = ArticleIndexPageFactory(parent=root_page)
    for i in range(index.per_page + 3):
        ArticlePageFactory(parent=index, title=f"Post {i}")
    url, (page, trail) = metadata(client, index, {"page": "999", "utm_source": "x"})
    assert trail["itemListElement"][-1]["item"] == url
    assert page["url"] == url == index.full_url + "?page=2"


def test_non_page_views(client, site):
    tag = PageTag.objects.create(name="Django", slug="django")
    for path in [tag.get_absolute_url(), "/activity/"]:
        response = client.get(path, {"utm_source": "test"})
        assert response.status_code == 200
        head = BeautifulSoup(response.content, "html.parser").head
        assert head.select_one('link[rel="canonical"]')["href"] == site.root_url + path
    for path in ["/search/", "/tags/unknown-tag/"]:
        head = BeautifulSoup(client.get(path).content, "html.parser").head
        assert not head.select(
            'link[rel="canonical"], script[type="application/ld+json"]'
        )
