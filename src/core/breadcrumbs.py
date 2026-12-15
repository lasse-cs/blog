from dataclasses import dataclass

from django.http import HttpRequest
from wagtail.models import Page, Site


@dataclass(frozen=True, slots=True)
class Breadcrumb:
    name: str
    url: str


def build_breadcrumbs(
    request: HttpRequest,
    site: Site | None,
    page: Page | None,
    canonical: str,
    *,
    title: str = "",
) -> tuple[Breadcrumb, ...]:
    """Build the trail for a Wagtail page or an explicitly named Django view."""
    if not site or (not page and not title):
        return ()

    home = Breadcrumb("Home", site.root_url + "/")
    if not page:
        return home, Breadcrumb(title, canonical or site.root_url + request.path)

    root = site.root_page
    if page.pk == root.pk or not page.is_descendant_of(root):
        return ()

    items = [home]
    if page.depth > root.depth + 1:
        ancestors = page.get_ancestors().filter(depth__gt=root.depth).order_by("path")
        for ancestor in ancestors:
            if url := ancestor.get_full_url(request=request):
                items.append(Breadcrumb(ancestor.title, url))

    get_extra = getattr(page, "get_extra_breadcrumb", None)
    extra = get_extra(request) if get_extra else None
    if extra:
        items.append(Breadcrumb(page.title, page.get_full_url(request=request)))
        items.append(extra)
    else:
        url = canonical or page.get_full_url(request=request)
        items.append(Breadcrumb(page.title, url))
    return tuple(items)
