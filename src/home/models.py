from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Page

from core.models import (
    FeedItemMixin,
    MarkdownFeedPageMixin,
)
from home.blocks import HomePageSidebarBlock


class HomePage(MarkdownFeedPageMixin, Page):
    schema_type = "WebSite"

    intro = RichTextField(
        help_text="Intro text for the homepage.",
        default="Blog intro content.",
    )
    sidebar = StreamField(
        HomePageSidebarBlock,
        help_text="Sidebar content for the homepage.",
        blank=True,
    )

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        FieldPanel("sidebar"),
    ]

    parent_page_types = ["wagtailcore.Page"]

    max_count = 1

    template = "patterns/pages/home/home_page.html"
    markdown_template = "non_patterns/pages/home/home_page.md"
    track_activity = True

    def get_feed_items(self):
        return (
            Page.objects.type(FeedItemMixin)
            .live()
            .public()
            .defer_streamfields()
            .specific()
            .order_by("-first_published_at")
        )
