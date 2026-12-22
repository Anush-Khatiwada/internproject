from django.db import models

import uuid

from django.conf import settings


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
    notes = models.TextField(blank=True)
    confirmation_email_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} → {self.professional} @ {self.start}"


class CounsellingSession(models.Model):  # MVP #7 — MVP choice: free Jitsi rooms (no API key)
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="counselling_session")
    meeting_url = models.URLField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.meeting_url:
            self.meeting_url = f"https://meet.jit.si/mvp-session-{uuid.uuid4().hex[:16]}"
        super().save(*args, **kwargs)