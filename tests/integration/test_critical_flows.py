import base64
import json
from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.booking.models import Booking
from apps.payment.models import Payment
from apps.payment.services import build_esewa_payload
from apps.payment.tasks import process_esewa_callback
from apps.professionals.models import Availability, Professional
from apps.professionals.services import KTM
from apps.video.models import VideoRoom
from apps.video.tasks import process_zoom_event


@pytest.fixture
def client_user():
    return User.objects.create_user(
        email="client@example.com",
        password="Strong-test-password-123!",
    )


@pytest.fixture
def professional():
    professional_user = User.objects.create_user(
        email="professional@example.com",
        password="Strong-test-password-123!",
    )
    return Professional.objects.create(
        user=professional_user,
        display_name="Test Professional",
        headline={"en": "Counsellor"},
        bio={"en": "Integration-test profile"},
        verification_status=Professional.Verification.VERIFIED,
        session_rate=Decimal("1000.00"),
    )


def create_booking(client_user, professional, status=Booking.Status.PENDING_PAYMENT):
    start = timezone.now() + timedelta(days=1)
    return Booking.objects.create(
        user=client_user,
        professional=professional,
        start=start,
        end=start + timedelta(minutes=50),
        amount=professional.session_rate,
        status=status,
    )


@pytest.mark.django_db
def test_user_can_register_and_log_in():
    client = APIClient()
    credentials = {
        "email": "new-client@example.com",
        "password": "Strong-test-password-123!",
    }

    registration = client.post("/api/auth/register/", credentials, format="json")
    login = client.post("/api/auth/token/", credentials, format="json")

    assert registration.status_code == 201
    assert User.objects.filter(email=credentials["email"]).exists()
    assert login.status_code == 200
    assert login.data["access"]
    assert login.data["refresh"]


@pytest.mark.django_db
def test_user_can_book_a_professional_and_create_esewa_payment(client_user, professional):
    start_date = timezone.localdate() + timedelta(days=2)
    Availability.objects.create(
        professional=professional,
        day_of_week=start_date.weekday(),
        start_time=time(10),
        end_time=time(12),
    )
    start = datetime.combine(
        start_date,
        time(10),
        tzinfo=KTM,
    )
    client = APIClient()
    client.force_authenticate(user=client_user)

    booking_response = client.post(
        "/api/bookings/create/",
        {
            "professional_id": professional.pk,
            "start": start.isoformat(),
            "session_type": "video",
        },
        format="json",
    )
    assert booking_response.status_code == 201, booking_response.data

    booking_id = booking_response.data["id"]
    payment_response = client.post(
        "/api/payments/initiate/",
        {"booking_id": booking_id, "provider": "esewa"},
        format="json",
    )

    assert payment_response.status_code == 200
    payment = Payment.objects.get(pk=payment_response.data["payment_id"])
    booking = Booking.objects.get(pk=booking_id)
    assert payment.booking_id == booking.pk
    assert payment.amount == booking.amount == professional.session_rate
    assert payment.status == Payment.Status.INITIATED
    assert booking.status == Booking.Status.PENDING_PAYMENT


@pytest.mark.django_db
def test_esewa_callback_and_worker_confirm_booking(client_user, professional):
    booking = create_booking(client_user, professional)
    payment = Payment.objects.create(
        user=client_user,
        booking=booking,
        provider=Payment.Provider.ESEWA,
        amount=booking.amount,
    )
    callback_data = build_esewa_payload(
        payment,
        "https://frontend.example/payments/success",
        "https://frontend.example/payments/failure",
    )
    encoded_callback = base64.b64encode(
        json.dumps(callback_data).encode()
    ).decode()
    client = APIClient()

    def run_task(payment_id, payload):
        return process_esewa_callback.apply(
            args=(payment_id, payload),
            throw=True,
        )

    with (
        patch(
            "apps.payment.tasks.verify_esewa",
            return_value=(True, {"transaction_status": "COMPLETE"}),
        ),
        patch("apps.payment.views.process_esewa_callback.delay", side_effect=run_task),
        patch("apps.payment.tasks.send_booking_confirmation_email.delay"),
    ):
        response = client.get(
            "/api/payments/esewa/callback/",
            {"data": encoded_callback},
        )

    payment.refresh_from_db()
    booking.refresh_from_db()
    assert response.status_code == 302
    assert payment.status == Payment.Status.COMPLETED
    assert booking.status == Booking.Status.CONFIRMED


@pytest.mark.django_db
def test_zoom_meeting_ended_webhook_is_processed_by_worker(client_user, professional):
    booking = create_booking(client_user, professional, status=Booking.Status.IN_PROGRESS)
    room = VideoRoom.objects.create(booking=booking, zoom_meeting_id=123456)
    payload = {
        "event": "meeting.ended",
        "payload": {"object": {"id": room.zoom_meeting_id}},
    }

    def run_task(event_id):
        return process_zoom_event.apply(args=(event_id,), throw=True)

    with (
        patch("apps.video.views.verify_webhook_signature", return_value=True),
        patch("apps.video.views.process_zoom_event.delay", side_effect=run_task),
    ):
        response = APIClient().post(
            "/api/video/webhooks/zoom/",
            payload,
            format="json",
        )

    room.refresh_from_db()
    booking.refresh_from_db()
    assert response.status_code == 200
    assert room.status == VideoRoom.Status.ENDED
    assert booking.status == Booking.Status.COMPLETED


@pytest.mark.django_db
def test_only_booking_participants_can_get_the_video_join_link(client_user, professional):
    booking = create_booking(client_user, professional, status=Booking.Status.CONFIRMED)
    join_url = "https://zoom.us/j/123456789"
    VideoRoom.objects.create(
        booking=booking,
        zoom_meeting_id=123456,
        provider_meta={
            "registrants": {
                client_user.email: {
                    "registrant_id": "registrant-1",
                    "join_url": join_url,
                }
            }
        },
    )
    client = APIClient()
    client.force_authenticate(user=client_user)

    allowed = client.get(f"/api/video/rooms/{booking.pk}/")
    client.force_authenticate(
        user=User.objects.create_user(
            email="other@example.com",
            password="Strong-test-password-123!",
        )
    )
    denied = client.get(f"/api/video/rooms/{booking.pk}/")

    assert allowed.status_code == 200
    assert allowed.data == {"role": "participant", "url": join_url}
    assert denied.status_code == 403
