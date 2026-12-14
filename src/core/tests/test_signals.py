import pytest
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from wagtail_factories import PageFactory


@pytest.mark.django_db
def test_main_menu_cache_cleared_after_publish(site, settings):
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }
    cache_key = make_template_fragment_key("main_menu", [site.pk])
    cache.set(cache_key, "Something")
    assert cache.get(cache_key) == "Something"

    PageFactory(
        parent=site.root_page, title="Cache test page"
    ).save_revision().publish()

    assert cache.get(cache_key) is None
