from django import template

from core.breadcrumbs import build_breadcrumbs

register = template.Library()


@register.simple_tag(takes_context=True)
def breadcrumb_items(context, site, canonical):
    # An explicit empty sequence disables both the navigation and its schema.
    override = context.get("breadcrumbs")
    if override is not None:
        return override
    return build_breadcrumbs(
        context["request"],
        site,
        context.get("page"),
        canonical,
        title=context.get("breadcrumb_title", ""),
    )


@register.inclusion_tag("patterns/components/breadcrumbs/breadcrumbs.html")
def render_breadcrumbs(breadcrumbs):
    return {"breadcrumbs": breadcrumbs}
