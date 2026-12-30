from django.db import models
from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField
from wagtail.images import get_image_model
from wagtail.models import Page
from wagtail.search import index

from core.models import AnchorPageMixin, MarkdownPageMixin
from search.models import SearchItemPageMixin


class ListingPage(MarkdownPageMixin, Page):
    track_activity = True

    intro = RichTextField(blank=True)

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
    ]
    parent_page_types = ["home.HomePage"]
    subpage_types = ["listing.ListingItemPage"]
    template = "patterns/pages/listing/listing_page.html"
    markdown_template = "non_patterns/pages/listing/listing_page.md"

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["items"] = (
            ListingItemPage.objects.child_of(self)
            .live()
            .public()
            .select_related("image")
            .prefetch_related("image__renditions")
            .order_by("-first_published_at", "path")
        )
        return context


class ListingItemPage(AnchorPageMixin, SearchItemPageMixin, Page):
    track_activity = True

    image = models.ForeignKey(
        get_image_model(),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    description = RichTextField()
    external_url = models.URLField(blank=True)
    link_text = models.CharField(max_length=80, default="View")

    content_panels = Page.content_panels + [
        FieldPanel("image"),
        FieldPanel("description"),
        FieldPanel("external_url"),
        FieldPanel("link_text"),
    ]
    search_fields = Page.search_fields + [
        index.SearchField("description"),
    ]
    parent_page_types = ["listing.ListingPage"]
    subpage_types = []
    search_summary_template = "patterns/components/listing/item.html"
    summary_prefetch_related = ("image__renditions",)
    preview_modes = [*Page.DEFAULT_PREVIEW_MODES, ("markdown", "Markdown")]

    def serve_preview(self, request, mode_name):
        listing = self.get_parent().specific
        response = listing.serve_preview(request, mode_name)
        # Replace the live card or insert a new one without saving the draft.
        siblings = response.context_data["items"].exclude(pk=self.pk)

        def preview_order(item):
            published = item.first_published_at
            return (-published.timestamp() if published else float("-inf"), item.path)

        response.context_data["items"] = sorted([*siblings, self], key=preview_order)
        return response
