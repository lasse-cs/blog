from django.dispatch import receiver
from wagtail.signals import published

from activity.models import Activity, ActivityActions


@receiver(published, dispatch_uid="activity_on_publish")
def add_activity_for_published(sender, instance, **kwargs):
    if not getattr(sender, "track_activity", False):
        return
    action = (
        ActivityActions.PUBLISHED
        if instance.first_published_at == instance.last_published_at
        else ActivityActions.UPDATED
    )
    Activity.objects.create(action=action, content_object=instance)
