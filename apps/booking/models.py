import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.journal.models import EncryptedTextField
from apps.professionals.models import Professional


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", ""
        CONFIRMED = "confirmed", ""
        IN_PROGRESS = "in_progress", ""
        COMPLETED = "completed", ""
        CANCELLED = "cancelled", ""
        NO_SHOW = "no_show", ""

    class SessionType(models.TextChoices):
        VIDEO = "video", ""
        AUDIO = "audio", ""
        CHAT = "chat", ""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    professional = models.ForeignKey(Professional, on_delete=models.CASCADE, related_name="bookings")
    start = models.DateTimeField()
    end = models.DateTimeField()
    session_type = models.CharField(max_length=10, choices=SessionType.choices, default=SessionType.VIDEO)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING_PAYMENT)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    notes = EncryptedTextField(blank=True)
    confirmation_email_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("professional", "start"),
                condition=Q(status__in=("pending_payment", "confirmed", "in_progress")),
                name="uniq_active_prof_start",
            ),
        ]

    def __str__(self):
        return f"{self.user} → {self.professional} @ {self.start}"


class CounsellingSession(models.Model):  # Legacy metadata; active room access uses registered Zoom links.
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="counselling_session")
    meeting_url = models.URLField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)