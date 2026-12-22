import logging

from celery import shared_task
from django.db import DatabaseError, transaction
from django.utils import timezone

from apps.booking.models import Booking

from .models import VideoEvent, VideoRoom

logger = logging.getLogger(__name__)


@shared_task(
    autoretry_for=(DatabaseError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def process_zoom_event(event_id):
    with transaction.atomic():
        event = VideoEvent.objects.select_related("room").get(pk=event_id)
        room = VideoRoom.objects.select_for_update().get(pk=event.room_id)

        if event.event_type == "meeting.started" and room.started_at is None:
            room.started_at = timezone.now()
            room.status = VideoRoom.Status.ACTIVE
            room.save(update_fields=["started_at", "status"])
        elif event.event_type == "meeting.ended":
            room.ended_at = room.ended_at or timezone.now()
            room.status = VideoRoom.Status.ENDED
            room.save(update_fields=["ended_at", "status"])

            booking = Booking.objects.select_for_update().get(pk=room.booking_id)
            if booking.status in (Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS):
                booking.status = Booking.Status.COMPLETED
                booking.save(update_fields=["status", "updated_at"])
        elif event.event_type == "recording.completed":
            logger.error("Recording detected on meeting %s", room.zoom_meeting_id)
