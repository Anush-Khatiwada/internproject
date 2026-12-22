from django.db import models

# Create your models here.
import uuid

from django.db import models

from apps.booking.models import Booking


class VideoRoom(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", ""
        ACTIVE = "active", ""
        ENDED = "ended", ""
        FAILED = "failed", ""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE,
                                  related_name="video_room")
    zoom_meeting_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices,
                              default=Status.CREATED)
    # Holds: meeting_uuid, registration_url (NEVER exposed), and per-email
    # {registrant_id, join_url} for the two participants.
    provider_meta = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Zoom meeting {self.zoom_meeting_id} (booking {self.booking_id})"


class VideoEvent(models.Model):
    """Audit trail of Zoom webhook events for this room."""
    room = models.ForeignKey(VideoRoom, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=60)
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)