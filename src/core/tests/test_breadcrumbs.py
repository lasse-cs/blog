import json

import pytest
from bs4 import BeautifulSoup
from wagtail.models import Page

from core.breadcrumbs import Breadcrumb, build_breadcrumbs
from core.models import PageTag
from core.templatetags.breadcrumb_tags import breadcrumb_items
from core.templatetags.seo_tags import structured_data

pytestmark = pytest.mark.django_db


def test_site_root_and_missing_site(rf, site):
    request = rf.get("/")
    assert not build_breadcrumbs(request, site, site.root_page, site.root_url)
    assert not build_breadcrumbs(request, None, None, "", title="Search")


def test_extra_crumb(rf, site, monkeypatch):
    page = Page(title="Example", slug="example")
    site.root_page.add_child(instance=page)
    request = rf.get(page.url)
    extra = Breadcrumb("Archive", page.full_url + "archive/")
    monkeypatch.setattr(
        page, "get_extra_breadcrumb", lambda request: extra, raising=False
    )
    trail = build_breadcrumbs(request, site, page, extra.url)
    assert trail == (
        Breadcrumb("Home", site.root_url + "/"),
        Breadcrumb(page.title, page.full_url),
        extra,
    )


def test_explicit_override_and_suppression(site):
    url = site.root_url + "/about/"
    custom = (Breadcrumb("Home", site.root_url + "/"), Breadcrumb("About", url))
    assert breadcrumb_items({"breadcrumbs": custom}, site, url) == custom
    assert breadcrumb_items({"breadcrumbs": []}, site, url) == []
    assert structured_data(None, site, url, breadcrumbs=[]) == ""


def test_view_trails_match_schema(client, site):
    tag = PageTag.objects.create(name="Django", slug="django")
    for path, title in [
        (tag.get_absolute_url(), 'Items tagged: "Django"'),
        ("/activity/", "Activity"),
    ]:
        soup = BeautifulSoup(client.get(path).content, "html.parser")
        current = soup.select_one('nav[aria-label="Breadcrumb"] [aria-current="page"]')
        assert current.get_text(strip=True) == title
        script = soup.select_one('script[type="application/ld+json"]')
        graph = json.loads(script.string)["@graph"]
        trail = next(node for node in graph if node["@type"] == "BreadcrumbList")
        assert [item["name"] for item in trail["itemListElement"]] == ["Home", title]
        assert trail["itemListElement"][-1]["item"] == site.root_url + path


def test_search_has_navigation_only(client, site):
    soup = BeautifulSoup(client.get("/search/").content, "html.parser")
    current = soup.select_one('nav[aria-label="Breadcrumb"] [aria-current="page"]')
    assert current.get_text(strip=True) == "Search"
    assert not soup.select('script[type="application/ld+json"]')
