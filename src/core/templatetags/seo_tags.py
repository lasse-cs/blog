import json
from urllib.parse import urljoin

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def canonical_url(context, site):
    request = context["request"]
    page = context.get("page")
    if not site or getattr(request, "is_preview", False):
        return ""
    if page:
        url = getattr(page, "canonical_url", "") or page.get_full_url(request=request)
    elif canonical_path := context.get("canonical_path"):
        url = site.root_url + canonical_path
    else:
        # Search results and error responses have no stable content identity.
        return ""

    pagination = context.get("pagination_page")
    if url and pagination and pagination.number > 1:
        return f"{url}?page={pagination.number}"
    return url or ""


@register.simple_tag
def social_image_url(site, rendition):
    if site and rendition and rendition.url:
        return urljoin(site.root_url, rendition.url)
    return ""


def post_node(page, url):
    post = {
        "@type": "BlogPosting",
        "@id": f"{url}#post",
        "mainEntityOfPage": {"@id": url},
        "headline": page.title,
    }
    if page.first_published_at:
        post["datePublished"] = page.first_published_at.isoformat()
    if page.last_published_at:
        post["dateModified"] = page.last_published_at.isoformat()
    if page.owner and (name := page.owner.get_full_name().strip()):
        post["author"] = {"@type": "Person", "name": name}
    return post


def build_structured_data(page, site, url, image_url="", breadcrumbs=()):
    if not url or (not page and not breadcrumbs):
        return None

    node = {
        "@type": "WebPage",
        "@id": url,
        "url": url,
        "name": page.title if page else breadcrumbs[-1].name,
    }
    if page and page.search_description:
        node["description"] = page.search_description
    graph = [node]
    kind = getattr(page, "schema_type", None)
    if kind == "WebSite" and site.site_name and "?" not in url:
        website = {
            "@type": "WebSite",
            "@id": f"{url}#website",
            "name": site.site_name,
            "url": url,
        }
        node["isPartOf"] = {"@id": website["@id"]}
        graph.append(website)
    elif kind == "BlogPosting":
        post = post_node(page, url)
        if image_url:
            post["image"] = image_url
        graph.append(post)

    if breadcrumbs:
        breadcrumb_id = f"{url}#breadcrumb"
        node["breadcrumb"] = {"@id": breadcrumb_id}
        graph.append(
            {
                "@type": "BreadcrumbList",
                "@id": breadcrumb_id,
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i,
                        "name": item.name,
                        "item": item.url,
                    }
                    for i, item in enumerate(breadcrumbs, start=1)
                ],
            }
        )

    return {"@context": "https://schema.org", "@graph": graph}


@register.simple_tag
def structured_data(page, site, url, image_url="", breadcrumbs=()):
    graph = build_structured_data(page, site, url, image_url, breadcrumbs)
    if not graph:
        return ""
    # Escape HTML delimiters before embedding JSON in a script raw-text element.
    data = json.dumps(graph)
    escaped = data.translate(
        str.maketrans({"<": r"\u003C", ">": r"\u003E", "&": r"\u0026"})
    )
    return format_html(
        '<script type="application/ld+json">{}</script>', mark_safe(escaped)
    )
