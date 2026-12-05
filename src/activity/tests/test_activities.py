import datetime

import pytest

from activity.models import Activity
from activity.templatetags.activity_tags import recent_activity
from activity.test.factories import ActivityTrackedPageFactory


@pytest.mark.django_db
def test_activity_counts(root_page, time_machine):
    time_machine.move_to(datetime.datetime(2000, 1, 1, tzinfo=datetime.UTC))
    page = ActivityTrackedPageFactory(parent=root_page)
    page.save_revision().publish()
    time_machine.shift(datetime.timedelta(days=2))
    page.save_revision().publish()
    page.save_revision().publish()
    time_machine.shift(datetime.timedelta(days=4))
    page.save_revision().publish()

    expected = {
        datetime.date(2000, 1, 1): 1,
        datetime.date(2000, 1, 3): 2,
        datetime.date(2000, 1, 7): 1,
    }

    actual_list = Activity.objects.counts_by_day()
    actual = {a["activity_date"]: a["activities"] for a in actual_list}
    assert actual == expected


@pytest.mark.django_db
def test_recent_activities(root_page, time_machine, settings):
    settings.TIME_ZONE = "Europe/Copenhagen"
    # The first two publishes fall either side of midnight on January 3 locally.
    time_machine.move_to(datetime.datetime(2000, 1, 2, 22, 59, tzinfo=datetime.UTC))
    page = ActivityTrackedPageFactory(parent=root_page)
    page.save_revision().publish()
    time_machine.shift(datetime.timedelta(minutes=1))
    page.save_revision().publish()
    time_machine.move_to(datetime.datetime(2000, 1, 9, 20, tzinfo=datetime.UTC))
    page.save_revision().publish()

    assert recent_activity() == [
        {"activity_date": datetime.date(2000, 1, day), "activities": count}
        for day, count in enumerate([1, 0, 0, 0, 0, 0, 1], start=3)
    ]
