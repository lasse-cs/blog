from django.db.models import Exists, OuterRef
from django.template import Library

from core.models import PageTag, TaggablePage

register = Library()


@register.simple_tag
def tag_list():
    pages = (
        TaggablePage.objects.live()
        .public()
        .filter(
            tags__pk=OuterRef("pk"),
        )
    )
    return PageTag.objects.filter(Exists(pages))
