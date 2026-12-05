import datetime

from django import template
from django.utils import timezone

from activity.models import Activity

register = template.Library()


@register.simple_tag
def recent_activity():
    tz = timezone.get_default_timezone()
    now = timezone.now()
    first_day = timezone.localdate(now, tz) - datetime.timedelta(days=6)
    start = datetime.datetime.combine(first_day, datetime.time.min, tzinfo=tz)
    counts = dict(
        Activity.objects.counts_by_day()
        .filter(created__gte=start, created__lte=now)
        .values_list("activity_date", "activities")
    )
    days = (first_day + datetime.timedelta(days=i) for i in range(7))
    return [{"activity_date": day, "activities": counts.get(day, 0)} for day in days]
