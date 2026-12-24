from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.apps import apps
from django.db import connection
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.professionals.models import Availability, Professional
from apps.professionals.services import KTM

from apps.journal.encrypted_migrations import decrypt_field, encrypt_field

from .models import Booking
from .tasks import send_booking_confirmation_email


class CreateBookingIntegerProfessionalIdTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="client@example.com", password="test-pass")
        professional_user = User.objects.create_user(
            email="professional@example.com",
            password="test-pass",
        )
        self.professional = Professional.objects.create(
            user=professional_user,
            display_name="Test Professional",
            headline={"en": "Counsellor"},
            bio={"en": "Test profile"},
            verification_status=Professional.Verification.VERIFIED,
            session_rate=Decimal("1000.00"),
            session_types=["video"],
        )

        self.start_date = timezone.localdate() + timedelta(days=2)
        Availability.objects.create(
            professional=self.professional,
            day_of_week=self.start_date.weekday(),
            start_time=time(10),
            end_time=time(12),
        )
        self.start = datetime.combine(self.start_date, time(10), tzinfo=KTM)
        self.client.force_authenticate(user=self.user)

    def create_booking(self, start=None, session_type="video"):
        return self.client.post(
            "/api/bookings/create/",
            {
                "professional_id": self.professional.pk,
                "start": (start or self.start).isoformat(),
                "session_type": session_type,
            },
            format="json",
        )

    def test_booking_creation_accepts_integer_professional_id(self):
        response = self.create_booking()

        self.assertEqual(response.status_code, 201, response.data)
        booking = Booking.objects.get(pk=response.data["id"])
        self.assertEqual(booking.professional_id, self.professional.pk)

    def test_naive_datetime_is_interpreted_as_kathmandu_time(self):
        response = self.create_booking(
            datetime.combine(self.start_date, time(10))
        )

        self.assertEqual(response.status_code, 201, response.data)
        booking = Booking.objects.get(pk=response.data["id"])
        self.assertEqual(booking.start.astimezone(KTM).hour, 10)
        self.assertEqual(booking.start.astimezone(KTM).minute, 0)

    def test_booking_rejects_off_grid_start_and_unoffered_session_type(self):
        off_grid = self.start.replace(minute=17)
        off_grid_response = self.create_booking(off_grid)
        unsupported_type_response = self.create_booking(session_type="chat")

        self.assertEqual(off_grid_response.status_code, 400)
        self.assertEqual(unsupported_type_response.status_code, 400)

    def test_active_booking_constraint_rejects_duplicate_slot(self):
        self.assertEqual(self.create_booking().status_code, 201)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Booking.objects.create(
                    user=self.user,
                    professional=self.professional,
                    start=self.start,
                    end=self.start + timedelta(hours=1),
                    amount=Decimal("1000.00"),
                    status=Booking.Status.PENDING_PAYMENT,
                )


class PendingBookingExpiryTests(APITestCase):
    def test_old_unpaid_booking_expires_and_releases_its_slot(self):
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
        booking = Booking.objects.create(
            user=user,
            professional=professional,
            start=start,
            end=start + timedelta(hours=1),
            amount=Decimal("1000.00"),
            status=Booking.Status.PENDING_PAYMENT,
        )
        Booking.objects.filter(pk=booking.pk).update(
            created_at=timezone.now() - timedelta(minutes=16)
        )
        self.client.force_authenticate(user=user)

        slots_response = self.client.get(
            f"/api/professionals/{professional.pk}/slots/",
            {"date": start_date.isoformat()},
        )
        bookings_response = self.client.get("/api/bookings/")

        self.assertEqual(slots_response.status_code, 200)
        self.assertIn(start.isoformat(), slots_response.data["slots"])
        self.assertEqual(bookings_response.status_code, 200)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)


@override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
class BookingNoteEncryptionTests(TestCase):
    def test_booking_notes_are_encrypted_at_rest(self):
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
        note = "Private session details."
        booking = Booking.objects.create(
            user=user,
            professional=professional,
            start=timezone.now() + timedelta(days=1),
            end=timezone.now() + timedelta(days=1, hours=1),
            amount=Decimal("1000.00"),
        )

        with connection.cursor() as cursor:
            cursor.execute(
                f"UPDATE {Booking._meta.db_table} SET notes = %s WHERE id = %s",
                [note, booking.pk],
            )
        encrypt_field(apps, None, "booking", "Booking", "notes")

        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT notes FROM {Booking._meta.db_table} WHERE id = %s",
                [booking.pk],
            )
            stored_notes = cursor.fetchone()[0]

        self.assertTrue(stored_notes.startswith("gAAAA"))
        self.assertEqual(Booking.objects.get(pk=booking.pk).notes, note)

        with connection.schema_editor() as schema_editor:
            decrypt_field(apps, schema_editor, "booking", "Booking", "notes")

        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT notes FROM {Booking._meta.db_table} WHERE id = %s",
                [booking.pk],
            )
            self.assertEqual(cursor.fetchone()[0], note)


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
