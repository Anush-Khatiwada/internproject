import json
import logging

from django.shortcuts import get_object_or_404
from kombu.exceptions import OperationalError as BrokerOperationalError
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking
from apps.booking.services import complete_expired_bookings, is_session_joinable

from .models import VideoEvent, VideoRoom
from .services import VideoProvisioningError, end_room, join_payload
from .tasks import process_zoom_event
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
        complete_expired_bookings(Booking.objects.filter(pk=booking.pk))
        booking.refresh_from_db(fields=["status"])
        if booking.status not in (Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS):
            return Response({"detail": "Booking is not confirmed."}, status=409)
        if not is_session_joinable(booking):
            return Response(
                {"detail": "Session links are available only near the session time."},
                status=403,
            )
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
        if booking.status not in (Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS):
            return Response({"detail": "Booking is not confirmed."}, status=409)
        if not is_session_joinable(booking):
            return Response(
                {"detail": "Sessions can only be ended near the session time."},
                status=403,
            )
        end_room(booking)
        booking.status = Booking.Status.COMPLETED
        booking.save(update_fields=["status", "updated_at"])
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

        # Verify the signature FIRST, before touching the payload — Zoom signs
        # endpoint.url_validation requests too. Answering the handshake without
        # verification would let a stranger make us HMAC arbitrary text
        # (a signing oracle for our webhook secret).
        if not verify_webhook_signature(raw_body, signature, timestamp):
            logger.warning("Zoom webhook rejected: bad signature")
            return Response({"detail": "invalid signature"}, status=401)

        try:
            event = json.loads(raw_body)
        except ValueError:
            return Response({"detail": "invalid json"}, status=400)
        if not isinstance(event, dict):
            return Response({"detail": "invalid json"}, status=400)

        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            return Response({"detail": "invalid event payload"}, status=400)

        if event.get("event") == "endpoint.url_validation":
            # Sent once by Zoom when you save the endpoint URL in the Marketplace.
            plain = payload.get("plainToken", "")
            return Response({"plainToken": plain,
                            "encryptedToken": encrypted_token_for_validation(plain)})

        event_name = event.get("event", "")
        obj = payload.get("object", {})
        if not isinstance(obj, dict):
            return Response({"detail": "invalid event object"}, status=400)
        room = self._find_room(obj)
        if room is None:
            return Response({"ok": True})  # unknown meeting / duplicate delivery

        video_event = VideoEvent.objects.create(
            room=room, event_type=event_name, payload=event
        )
        try:
            process_zoom_event.delay(video_event.pk)
        except BrokerOperationalError:
            logger.exception("Could not queue Zoom event %s", event_name)
            return Response(
                {"detail": "Webhook processing is temporarily unavailable."},
                status=503,
            )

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
