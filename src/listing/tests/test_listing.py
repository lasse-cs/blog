from datetime import UTC, datetime

import pytest
from bs4 import BeautifulSoup
from wagtail_factories import ImageFactory

from activity.models import Activity, ActivityActions
from core.models import FeedItemMixin
from listing.factories import ListingItemPageFactory, ListingPageFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def listing(root_page):
    yield ListingPageFactory(
        parent=root_page, title="Games", intro="<p>Some <b>games</b>.</p>"
    )


@pytest.fixture
def item(listing):
    yield ListingItemPageFactory(
        parent=listing,
        title="Train Builder",
        first_published_at=datetime(2026, 1, 2, 12, tzinfo=UTC),
        description="<p>Build a <b>railway</b>.</p>",
        external_url="https://example.org/play",
        link_text="Play now",
    )


def test_listing(client, listing, item):
    ListingItemPageFactory(
        parent=listing,
        title="Older",
        first_published_at=datetime(2026, 1, 2, 10, tzinfo=UTC),
    )
    ListingItemPageFactory(parent=listing, title="Draft game", live=False)
    response = client.get(listing.url)
    assert response.status_code == 200
    soup = BeautifulSoup(response.content, "html.parser")
    assert [card["id"] for card in soup.select("main article")] == [
        "item-train-builder",
        "item-older",
    ]
    heading = soup.select_one("#item-train-builder h2")
    assert heading.get_text(strip=True) == item.title
    assert heading.find("a") is None
    assert (
        soup.select_one("#item-train-builder time").get_text(strip=True)
        == "Jan 2, 2026"
    )
    assert (
        soup.select_one("#item-train-builder a[href='https://example.org/play']").text
        == "Play now"
    )
    response = client.get(listing.url, headers={"Accept": "text/markdown"})
    assert response["Content-Type"] == "text/markdown; charset=utf-8"
    md = response.content.decode()
    assert "# Games\n\nSome **games**." in md
    assert "## Train Builder" in md.splitlines()
    assert "2026-01-02\n\nBuild a **railway**." in md
    assert "[Play now](<https://example.org/play>)" in md
    assert md.index("Train Builder") < md.index("Older")
    assert "Draft game" not in md
    assert client.get(listing.url, {"format": "md"}).content == response.content


def test_item_image(client, listing, item):
    item.image = ImageFactory(title="Railway map", file__width=1200, file__height=1600)
    item.save_revision().publish()
    soup = BeautifulSoup(client.get(listing.url).content, "html.parser")
    card = soup.select_one("#item-train-builder")
    image = card.find("img")
    assert image["alt"] == "Railway map"
    assert image["width"] == "960"
    assert image["height"] == "192"
    assert "480w" in image["srcset"]
    assert image.find_previous("h2") == card.h2
    assert image.find_next("p") == card.p
    md = client.get(listing.url, {"format": "md"}).content.decode()
    assert f"2026-01-02\n\n![Railway map](<{image['src']}>)\n\nBuild" in md


def test_routes_and_search(client, listing, item):
    assert item.url == f"{listing.url}#item-train-builder"
    assert item.get_sitemap_urls() == []
    assert not isinstance(item, FeedItemMixin)
    for path in ["train-builder/", "train-builder/?format=md", "rss/", "atom/"]:
        assert client.get(listing.url + path).status_code == 404
    item.save_revision().publish()
    response = client.get("/search/", {"query": "railway"})
    soup = BeautifulSoup(response.content, "html.parser")
    assert soup.select_one(f'main h2 a[href="{item.url}"]').text == item.title


def test_activity(listing):
    item = ListingItemPageFactory(parent=listing)
    for page in (listing, item):
        for action in (ActivityActions.PUBLISHED, ActivityActions.UPDATED):
            page.save_revision().publish()
            page.refresh_from_db()
            event = Activity.objects.first()
            assert event.content_object == page
            assert event.action == action
            assert event.get_activity_url() == page.url


def test_listing_preview(listing, item):
    response = listing.make_preview_request(preview_mode="markdown")
    assert b"## Train Builder" in response.content


@pytest.mark.parametrize("mode", ["", "markdown"])
def test_item_preview(client, listing, item, mode):
    ListingItemPageFactory(
        parent=listing,
        title="Puzzle",
        first_published_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    ListingItemPageFactory(parent=listing, title="Hidden draft", live=False)
    item.title = "New title"
    item.first_published_at = datetime(2025, 12, 31, tzinfo=UTC)
    assert item.preview_modes == listing.preview_modes
    response = item.make_preview_request(preview_mode=mode)
    assert response.status_code == 200
    content = response.content.decode()
    if mode == "markdown":
        assert "# Games" in content
        assert content.index("## Puzzle") < content.index("## New title")
    else:
        soup = BeautifulSoup(content, "html.parser")
        assert soup.select_one("main h1").get_text(strip=True) == "Games"
        assert [h.get_text(strip=True) for h in soup.select("main article h2")] == [
            "Puzzle",
            "New title",
        ]
    assert "Train Builder" not in content
    assert "Hidden draft" not in content
    live = client.get(listing.url).content
    assert b"Train Builder" in live and b"New title" not in live


@pytest.mark.parametrize("mode", ["", "markdown"])
def test_new_item_preview(listing, item, mode):
    draft = ListingItemPageFactory.build(parent=listing, title="New game")
    # Wagtail assigns a provisional tree path before previewing an unsaved page.
    draft.path = item._inc_path()
    draft.depth = item.depth
    draft.set_url_path(listing)
    response = draft.make_preview_request(preview_mode=mode)
    assert response.content.index(b"New game") < response.content.index(
        b"Train Builder"
    )
    assert draft.pk is None
