import json
import re

from django.conf import settings
from wagtail.api.rich_text import APIRichText


def front_matter(fields):
    # JSON double-quoted strings are also valid YAML scalars.
    lines = [
        f"{key}: {json.dumps(value, ensure_ascii=False)}"
        for key, value in fields.items()
        if value
    ]
    return "\n".join(["---", *lines, "---"])


def richtext_markdown(value, *, features=None, editor="default"):
    if not value:
        return ""
    if features is None:
        options = settings.WAGTAILADMIN_RICH_TEXT_EDITORS[editor].get("OPTIONS", {})
        features = options.get("features")
    return APIRichText.serialize(
        getattr(value, "source", value),
        format=APIRichText.resolve_format("markdown"),
        features=features,
    ).strip("\n")


def markdown_text(value):
    """Keep plain text fields on one line and escape inline Markdown syntax."""
    return re.sub(r"([\\`*_{}\[\]<>#~])", r"\\\1", " ".join(value.splitlines()))
