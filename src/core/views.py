from django.shortcuts import get_object_or_404, render

from core.models import PageTag, TaggablePage
from core.utilities import paginate


def tagged_pages(request, tag_slug):
    tag = get_object_or_404(PageTag, slug=tag_slug)
    taggable_pages = (
        TaggablePage.objects.filter(tags__slug=tag_slug)
        .live()
        .public()
        .defer_streamfields()
        .specific()
        .order_by("-first_published_at")
        .prefetch_related("tags")
    )
    page_number = request.GET.get("page", 1)
    page, page_range = paginate(page_number, taggable_pages)
    title = f'Items tagged: "{tag.name}"'
    context = {
        "canonical_path": request.path,
        "pagination_page": page,
        "page_range": page_range,
        "tag": tag,
        "og_title": title,
        "breadcrumb_title": title,
    }
    return render(request, "patterns/pages/core/tagged_pages.html", context)
