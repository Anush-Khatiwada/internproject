from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.professionals.models import Availability, Professional
from apps.professionals.services import KTM

from .models import Booking
from .tasks import send_booking_confirmation_email


class CreateBookingIntegerProfessionalIdTests(APITestCase):
    def test_booking_creation_accepts_integer_professional_id(self):
        user = User.objects.create_user(email="client@example.com", password="test-pass")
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
            session_rate=Decimal("1000.00"),
        )

        start_date = timezone.localdate() + timedelta(days=2)
        Availability.objects.create(
            professional=professional,
            day_of_week=start_date.weekday(),
            start_time=time(10),
            end_time=time(12),
        )
        start = datetime.combine(start_date, time(10), tzinfo=KTM)
        self.client.force_authenticate(user=user)

        response = self.client.post(
            "/api/bookings/create/",
            {
                "professional_id": professional.pk,
                "start": start.isoformat(),
                "session_type": "video",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        booking = Booking.objects.get(pk=response.data["id"])
        self.assertEqual(booking.professional_id, professional.pk)


class ExpiredBookingCompletionTests(APITestCase):
    def test_listing_completes_expired_sessions_but_preserves_future_sessions(self):
        user = User.objects.create_user(email="client@example.com", password="test-pass")
        professional_user = User.objects.create_user(
            email="professional@example.com",
            password="test-pass",
        )
        professional = Professional.objects.create(
            user=professional_user,
            display_name="Test Professional",
            headline={"en": "Counsellor"},
            bio={"en": "Test profile"},
        )
        now = timezone.now()
        expired = Booking.objects.create(
            user=user,
            professional=professional,
            start=now - timedelta(hours=2),
            end=now - timedelta(hours=1),
            amount=Decimal("1000.00"),
            status=Booking.Status.CONFIRMED,
        )
        future = Booking.objects.create(
            user=user,
            professional=professional,
            start=now + timedelta(hours=1),
            end=now + timedelta(hours=2),
            amount=Decimal("1000.00"),
            status=Booking.Status.CONFIRMED,
        )
        self.client.force_authenticate(user=user)

        response = self.client.get("/api/bookings/")

        self.assertEqual(response.status_code, 200)
        expired.refresh_from_db()
        future.refresh_from_db()
        self.assertEqual(expired.status, Booking.Status.COMPLETED)
        self.assertEqual(future.status, Booking.Status.CONFIRMED)


class BookingConfirmationEmailTaskTests(TestCase):
    def test_confirmation_email_is_sent_once(self):
        user = User.objects.create_user(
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
        )
        booking = Booking.objects.create(
            user=user,
            professional=professional,
            start=timezone.now() + timedelta(days=1),
            end=timezone.now() + timedelta(days=1, minutes=50),
            amount=Decimal("1000.00"),
            status=Booking.Status.CONFIRMED,
        )

        with patch("apps.booking.tasks.mailers") as mailers:
            mailers.__getitem__.return_value.send_messages.return_value = 1
            send_booking_confirmation_email.apply(
                args=(str(booking.pk),),
                throw=True,
            )
            send_booking_confirmation_email.apply(
                args=(str(booking.pk),),
                throw=True,
            )

        booking.refresh_from_db()
        self.assertIsNotNone(booking.confirmation_email_sent_at)
        mailers.__getitem__.assert_called_once_with("default")
        mailers.__getitem__.return_value.send_messages.assert_called_once()
