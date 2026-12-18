import pytest

from activity.models import Activity, ActivityActions
from activity.test.factories import (
    ActivityTrackedModelFactory,
    ActivityTrackedPageFactory,
    ActivityUntrackedPageFactory,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("site"),
]


def test_publishing_page_creates_activity():
    tracked_page = ActivityTrackedPageFactory()
    tracked_page.save_revision().publish()
    activity = Activity.objects.get()
    assert activity.content_object == tracked_page
    assert activity.action == ActivityActions.PUBLISHED


def test_publishing_model_creates_activity():
    tracked_model = ActivityTrackedModelFactory()
    tracked_model.save_revision().publish()
    activity = Activity.objects.get()
    assert activity.content_object == tracked_model
    assert activity.action == ActivityActions.PUBLISHED


@pytest.mark.parametrize(
    "factory", [ActivityTrackedPageFactory, ActivityTrackedModelFactory]
)
def test_republishing_records_update(factory):
    item = factory()
    item.save_revision().publish()
    item.refresh_from_db()
    item.save_revision().publish()

    update, publication = Activity.objects.all()
    assert publication.action == ActivityActions.PUBLISHED
    assert update.action == ActivityActions.UPDATED
    assert update.get_activity_description() == f"Updated: {item}"


def test_publishing_untracked_page_creates_no_activity():
    untracked_page = ActivityUntrackedPageFactory()
    untracked_page.save_revision().publish()
    assert Activity.objects.count() == 0
