import json
import logging

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking

from .models import VideoEvent, VideoRoom
from .services import VideoProvisioningError, end_room, join_payload
from .zoom_client import encrypted_token_for_validation, verify_webhook_signature

logger = logging.getLogger(__name__)


def _participant_booking(request, booking_id):
    booking = get_object_or_404(Booking.objects.select_related("professional__user"),
                                pk=booking_id)
    if request.user not in (booking.user, booking.professional.user):
        raise PermissionDenied()
    return booking


class VideoRoomView(APIView):
    """GET /api/video/rooms/<booking_id>/ → this participant's unique Zoom link."""

    def get(self, request, booking_id):
        booking = _participant_booking(request, booking_id)
        if booking.status not in (Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS):
            return Response({"detail": "Booking is not confirmed."}, status=409)
        try:
            return Response(join_payload(booking, request.user))
        except VideoProvisioningError:
            logger.exception("Video room provisioning failed for booking %s", booking.pk)
            return Response(
                {"detail": "Video session is temporarily unavailable. Please try again."},
                status=502,
            )


class VideoRoomEndView(APIView):
    def post(self, request, booking_id):
        booking = _participant_booking(request, booking_id)
        if request.user != booking.professional.user:
            raise PermissionDenied("Only the professional can end the session.")
        end_room(booking)
        return Response({"detail": "Session ended."})


class ZoomWebhookView(APIView):
    """
    POST /api/video/webhooks/zoom/
    Raw-body HMAC verification; handles the one-time endpoint.url_validation
    handshake plus meeting lifecycle events. Responds fast (Zoom requires <3s).
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        raw_body = request.body  # raw bytes, read BEFORE any JSON parsing
        signature = request.headers.get("x-zm-signature", "")
        timestamp = (request.headers.get("x-zm-request-timestamp")
                     or request.headers.get("x-zm-timestamp", ""))

        try:
            event = json.loads(raw_body)
        except ValueError:
            return Response({"detail": "invalid json"}, status=400)

        if event.get("event") == "endpoint.url_validation":
            # Sent once by Zoom when you save the endpoint URL in the Marketplace.
            plain = event.get("payload", {}).get("plainToken", "")
            return Response({"plainToken": plain,
                            "encryptedToken": encrypted_token_for_validation(plain)})

        if not verify_webhook_signature(raw_body, signature, timestamp):
            logger.warning("Zoom webhook rejected: bad signature")
            return Response({"detail": "invalid signature"}, status=401)

        event_name = event.get("event", "")
        obj = event.get("payload", {}).get("object", {})
        room = self._find_room(obj)
        if room is None:
            return Response({"ok": True})  # unknown meeting / duplicate delivery

        VideoEvent.objects.create(room=room, event_type=event_name, payload=event)

        if event_name == "meeting.started" and room.started_at is None:
            room.started_at = timezone.now()
            room.status = VideoRoom.Status.ACTIVE
            room.save(update_fields=["started_at", "status"])
        elif event_name == "meeting.ended":
            room.ended_at = room.ended_at or timezone.now()
            room.status = VideoRoom.Status.ENDED
            room.save(update_fields=["ended_at", "status"])
            if room.booking.status in (Booking.Status.CONFIRMED,
                                       Booking.Status.IN_PROGRESS):
                room.booking.status = Booking.Status.COMPLETED
                room.booking.save(update_fields=["status", "updated_at"])
        elif event_name == "recording.completed":
            # auto_recording is disabled — this is an incident, investigate.
            logger.error("Recording detected on meeting %s", room.zoom_meeting_id)

        return Response({"ok": True})

    @staticmethod
    def _find_room(obj):
        room = None
        meeting_id = obj.get("id")
        try:
            room = VideoRoom.objects.get(zoom_meeting_id=int(meeting_id))
        except (TypeError, ValueError, VideoRoom.DoesNotExist):
            pass
        if room is None and obj.get("uuid"):
            room = (VideoRoom.objects
                    .filter(provider_meta__meeting_uuid=obj["uuid"]).first())
        return room