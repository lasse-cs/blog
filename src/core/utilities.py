from collections import defaultdict

from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import prefetch_related_objects


def prefetch_summaries(items):
    """Django needs a homogeneous set of instances for each prefetch."""
    by_model = defaultdict(list)
    for item in items:
        by_model[type(item)].append(item)

    for model, instances in by_model.items():
        if lookups := getattr(model, "summary_prefetch_related", ()):
            prefetch_related_objects(instances, *lookups)


def paginate(page_number, items, per_page=10):
    orphans = min(per_page, 2)
    paginator = Paginator(items, per_page, orphans=orphans)
    try:
        page = paginator.page(page_number)
    except PageNotAnInteger:
        page = paginator.page(1)
    except EmptyPage:
        if int(page_number) <= 0:
            page = paginator.page(1)
        else:
            page = paginator.page(paginator.num_pages)
    return page, paginator.get_elided_page_range(page.number, on_each_side=1)
