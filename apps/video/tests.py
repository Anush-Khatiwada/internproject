import hashlib
import hmac
import json
import time
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import override_settings
from django.utils import timezone
from django.urls import resolve
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.booking.models import Booking
from apps.professionals.models import Professional

from .models import VideoEvent, VideoRoom
from .services import VideoProvisioningError
from .tasks import process_zoom_event
from .views import VideoRoomView


class VideoRoomEndpointTests(APITestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            email="client@example.com",
            password="test-pass",
        )
        professional_user = User.objects.create_user(
            email="professional@example.com",
            password="test-pass",
        )
        professional = Professional.objects.create(
            user=professional_user,
            display_name="Test Professional",
            headline={"en": "Counsellor"},
            bio={"en": "Test profile"},
            verification_status=Professional.Verification.VERIFIED,
        )
        self.booking = Booking.objects.create(
            user=self.client_user,
            professional=professional,
            start=timezone.now() + timedelta(days=1),
            end=timezone.now() + timedelta(days=1, minutes=50),
            amount=Decimal("1000.00"),
            status=Booking.Status.CONFIRMED,
        )
        self.client.force_authenticate(user=self.client_user)

    def test_video_room_route_returns_502_when_provisioning_fails(self):
        self.booking.start = timezone.now() + timedelta(minutes=5)
        self.booking.end = self.booking.start + timedelta(minutes=50)
        self.booking.save(update_fields=["start", "end"])

        with self.assertLogs("apps.video.views", level="ERROR"):
            with patch(
                "apps.video.views.join_payload",
                side_effect=VideoProvisioningError("provider unavailable"),
            ):
                response = self.client.get(f"/api/video/rooms/{self.booking.pk}/")

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.data,
            {"detail": "Video session is temporarily unavailable. Please try again."},
        )

    def test_expired_video_booking_is_completed_and_cannot_be_joined(self):
        self.booking.start = timezone.now() - timedelta(hours=1)
        self.booking.end = timezone.now() - timedelta(minutes=1)
        self.booking.save(update_fields=["start", "end"])

        response = self.client.get(f"/api/video/rooms/{self.booking.pk}/")

        self.assertEqual(response.status_code, 409)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.COMPLETED)

    def test_legacy_counselling_endpoint_rejects_unpaid_booking(self):
        self.booking.status = Booking.Status.PENDING_PAYMENT
        self.booking.save(update_fields=["status"])

        response = self.client.post(
            f"/api/counselling/{self.booking.pk}/",
            {"action": "start"},
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertFalse(hasattr(self.booking, "counselling_session"))

    def test_video_join_link_is_unavailable_before_join_window(self):
        with patch("apps.video.views.join_payload") as join_payload:
            response = self.client.get(f"/api/video/rooms/{self.booking.pk}/")

        self.assertEqual(response.status_code, 403)
        join_payload.assert_not_called()

    def test_client_cannot_start_or_end_the_session(self):
        self.booking.start = timezone.now() + timedelta(minutes=5)
        self.booking.end = self.booking.start + timedelta(minutes=50)
        self.booking.save(update_fields=["start", "end"])

        for action in ("start", "end"):
            with self.subTest(action=action):
                response = self.client.post(
                    f"/api/counselling/{self.booking.pk}/",
                    {"action": action},
                    format="json",
                )
                self.assertEqual(response.status_code, 403)

        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CONFIRMED)

    def test_professional_can_end_session_near_its_scheduled_time(self):
        self.booking.start = timezone.now() + timedelta(minutes=5)
        self.booking.end = self.booking.start + timedelta(minutes=50)
        self.booking.save(update_fields=["start", "end"])
        self.client.force_authenticate(user=self.booking.professional.user)

        with patch("apps.video.views.end_room") as end_room:
            response = self.client.post(
                f"/api/video/rooms/{self.booking.pk}/end/",
                {},
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        end_room.assert_called_once_with(self.booking)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.COMPLETED)

    def test_video_route_is_mounted(self):
        match = resolve(f"/api/video/rooms/{self.booking.pk}/")

        self.assertIs(match.func.view_class, VideoRoomView)

    def test_local_frontend_origin_is_allowed_by_cors(self):
        response = self.client.options(
            f"/api/video/rooms/{self.booking.pk}/",
            HTTP_ORIGIN="http://localhost:5173",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
        )

        self.assertEqual(
            response["Access-Control-Allow-Origin"],
            "http://localhost:5173",
        )

    def test_meeting_ended_event_completes_booking_in_background_task(self):
        room = VideoRoom.objects.create(
            booking=self.booking,
            zoom_meeting_id=123456,
        )
        event = VideoEvent.objects.create(
            room=room,
            event_type="meeting.ended",
            payload={"event": "meeting.ended"},
        )

        process_zoom_event.apply(args=(event.pk,), throw=True)

        room.refresh_from_db()
        self.booking.refresh_from_db()
        self.assertEqual(room.status, VideoRoom.Status.ENDED)
        self.assertEqual(self.booking.status, Booking.Status.COMPLETED)

    def test_verified_webhook_queues_event_processing(self):
        room = VideoRoom.objects.create(
            booking=self.booking,
            zoom_meeting_id=123456,
        )
        payload = {
            "event": "meeting.ended",
            "payload": {"object": {"id": room.zoom_meeting_id}},
        }

        with (
            patch("apps.video.views.verify_webhook_signature", return_value=True),
            patch("apps.video.views.process_zoom_event.delay") as enqueue,
        ):
            response = self.client.post(
                "/api/video/webhooks/zoom/",
                payload,
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        enqueue.assert_called_once()
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CONFIRMED)

    @override_settings(ZOOM_WEBHOOK_SECRET_TOKEN="test-webhook-secret")
    def test_zoom_url_validation_rejects_unsigned_request(self):
        timestamp = str(int(time.time()))
        body = json.dumps({
            "event": "endpoint.url_validation",
            "payload": {"plainToken": "probe"},
        }).encode()

        response = self.client.generic(
            "POST",
            "/api/video/webhooks/zoom/",
            body,
            content_type="application/json",
            HTTP_X_ZM_SIGNATURE="v0=invalid",
            HTTP_X_ZM_REQUEST_TIMESTAMP=timestamp,
        )

        self.assertEqual(response.status_code, 401)

    @override_settings(ZOOM_WEBHOOK_SECRET_TOKEN="test-webhook-secret")
    def test_zoom_url_validation_accepts_signed_request(self):
        timestamp = str(int(time.time()))
        secret = "test-webhook-secret"
        body = json.dumps({
            "event": "endpoint.url_validation",
            "payload": {"plainToken": "probe"},
        }).encode()
        message = f"v0:{timestamp}:".encode() + body
        signature = "v0=" + hmac.new(
            secret.encode(),
            message,
            hashlib.sha256,
        ).hexdigest()

        response = self.client.generic(
            "POST",
            "/api/video/webhooks/zoom/",
            body,
            content_type="application/json",
            HTTP_X_ZM_SIGNATURE=signature,
            HTTP_X_ZM_REQUEST_TIMESTAMP=timestamp,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["plainToken"], "probe")
        self.assertEqual(
            response.data["encryptedToken"],
            hmac.new(secret.encode(), b"probe", hashlib.sha256).hexdigest(),
        )
