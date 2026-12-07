"""Bug #146: reopen any Full ride that already lost an accepted rider."""

from django.db import migrations
from django.db.models import Count, F, Q


def reopen_stuck_full_rides(apps, schema_editor):
    RidePost = apps.get_model("rides", "RidePost")
    stuck_ids = list(
        RidePost.objects.filter(status="full")
        .annotate(accepted=Count("interests", filter=Q(interests__status="accepted")))
        .filter(accepted__lt=F("seats"))
        .values_list("pk", flat=True)
    )
    if stuck_ids:
        RidePost.objects.filter(pk__in=stuck_ids).update(status="open")


class Migration(migrations.Migration):

    dependencies = [
        ("rides", "0007_content_moderation"),
    ]

    operations = [
        migrations.RunPython(reopen_stuck_full_rides, migrations.RunPython.noop),
    ]
