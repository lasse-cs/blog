from django.core.validators import RegexValidator, URLValidator
from django.db import models
from wagtail.admin.panels import FieldPanel
from wagtail.contrib.routable_page.models import RoutablePageMixin
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Page
from wagtail.search import index

from core.blocks import ContentBlock
from core.models import FeedItemMixin, FeedMixin, TableOfContentsMixin, TaggablePage
from search.models import SearchItemPageMixin


class ArticleIndexPage(FeedMixin, RoutablePageMixin, Page):
    subpage_types = ["article.ArticlePage"]

    template = "patterns/pages/article/article_index_page.html"

    def get_context(self, request):
        context = super().get_context(request)
        page_number = request.GET.get("page", 1)
        page, page_range = self.get_paginated_feed_items(page_number)
        context["pagination_page"] = page
        context["page_range"] = page_range
        return context


class ArticlePage(
    TableOfContentsMixin, FeedItemMixin, SearchItemPageMixin, TaggablePage
):
    schema_type = "BlogPosting"
    canonical_url = models.URLField(
        max_length=2048,
        blank=True,
        validators=[
            URLValidator(schemes=["http", "https"]),
            RegexValidator("#", inverse_match=True, message="Remove the URL fragment."),
        ],
        help_text=(
            "Leave blank to use this page’s URL. For a republished post, enter "
            "the full URL of the original, including https://."
        ),
    )
    promote_panels = TaggablePage.promote_panels + [FieldPanel("canonical_url")]

    intro = RichTextField(
        help_text="Intro text for the article page.",
        default="Article intro content.",
    )
    body = StreamField(
        ContentBlock,
        help_text="Main body content for the article page.",
    )

    content_panels = (
        Page.content_panels
        + FeedItemMixin.panels
        + [
            FieldPanel("body"),
        ]
    )

    search_fields = (
        Page.search_fields
        + FeedItemMixin.search_fields
        + [
            index.SearchField("body"),
        ]
    )

    parent_page_types = ["article.ArticleIndexPage"]
    subpage_types = []

    summary_template = "patterns/components/article/article_summary.html"
    summary_prefetch_related = ("tags",)
    template = "patterns/pages/article/article_page.html"
    track_activity = True
    toc_source_fields = ["body"]


class TILIndexPage(ArticleIndexPage):
    subpage_types = ["article.TILPage"]
    template = "patterns/pages/article/article_index_page.html"


class TILPage(ArticlePage):
    parent_page_types = ["article.TILIndexPage"]
    summary_template = "patterns/components/article/til_summary.html"
    template = "patterns/pages/article/article_page.html"
