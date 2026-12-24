from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):

    dependencies = [
        ("booking", "0002_booking_confirmation_email_sent_at"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.UniqueConstraint(
                fields=("professional", "start"),
                condition=Q(status__in=("pending_payment", "confirmed", "in_progress")),
                name="uniq_active_prof_start",
            ),
        ),
    ]
