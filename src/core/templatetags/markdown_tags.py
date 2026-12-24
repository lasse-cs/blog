import json

from django import template
from wagtail.models import Site

from core.markdown import front_matter, markdown_text, richtext_markdown
from core.templatetags.breadcrumb_tags import breadcrumb_items
from core.templatetags.seo_tags import (
    build_structured_data,
    canonical_url,
    social_image_url,
)

register = template.Library()
register.filter(markdown_text)
register.simple_tag(richtext_markdown)


@register.simple_tag(takes_context=True)
def include_markdown(context, value):
    return value.stream_block.render_markdown(value, context=context.flatten())


@register.simple_block_tag(takes_context=True)
def markdown_document(context, content):
    page = context["page"]
    site = Site.find_for_request(context["request"])
    url = canonical_url(context, site)
    image = context["settings"]["core"]["SEOSettings"].og_image if site else None
    image_url = social_image_url(
        site, image.get_rendition("width-800") if image else None
    )
    fields = {
        "title": page.seo_title or page.title,
        "url": url,
        "description": page.search_description,
        "image": image_url,
    }
    document = f"{front_matter(fields)}\n\n{content.strip()}\n"
    if url:
        graph = build_structured_data(
            page, site, url, image_url, breadcrumb_items(context, site, url)
        )
        data = json.dumps(graph, ensure_ascii=False, indent=2)
        document += f"\n```json\n{data}\n```\n"
    return document.rstrip("\n")
