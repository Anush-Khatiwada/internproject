import base64
import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import requests
from django.test import TestCase
from django.utils import timezone
from kombu.exceptions import OperationalError as BrokerOperationalError

from apps.accounts.models import User
from apps.booking.models import Booking
from apps.professionals.models import Professional

from .models import Payment
from .tasks import process_esewa_callback, process_khalti_callback


class PaymentVerificationTaskTests(TestCase):
    def setUp(self):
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
            status=Booking.Status.PENDING_PAYMENT,
        )
        payment = Payment.objects.create(
            user=user,
            booking=booking,
            provider=Payment.Provider.ESEWA,
            amount=booking.amount,
        )
        self.booking = booking
        self.payment = payment

    def test_esewa_callback_queues_verification_and_redirects_pending(self):
        callback_data = {
            "transaction_uuid": str(self.payment.transaction_uuid),
            "total_amount": str(self.payment.amount),
            "signed_field_names": "transaction_uuid,total_amount",
            "signature": "test-signature",
        }
        encoded_data = base64.b64encode(
            json.dumps(callback_data).encode()
        ).decode()

        with (
            patch("apps.payment.views.esewa_signature_is_valid", return_value=True),
            patch("apps.payment.views.process_esewa_callback.delay") as enqueue,
        ):
            response = self.client.get(
                "/api/payments/esewa/callback/",
                {"data": encoded_data},
            )

        self.assertEqual(response.status_code, 302)
        self.assertIn("status=initiated", response["Location"])
        enqueue.assert_called_once_with(str(self.payment.pk), callback_data)

    def test_esewa_callback_reports_unavailable_broker(self):
        callback_data = {
            "transaction_uuid": str(self.payment.transaction_uuid),
            "total_amount": str(self.payment.amount),
            "signed_field_names": "transaction_uuid,total_amount",
            "signature": "test-signature",
        }
        encoded_data = base64.b64encode(
            json.dumps(callback_data).encode()
        ).decode()

        with (
            patch("apps.payment.views.esewa_signature_is_valid", return_value=True),
            patch(
                "apps.payment.views.process_esewa_callback.delay",
                side_effect=BrokerOperationalError("Redis is unavailable"),
            ),
        ):
            response = self.client.get(
                "/api/payments/esewa/callback/",
                {"data": encoded_data},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.data,
            {"detail": "Payment verification is temporarily unavailable."},
        )

    def test_esewa_verification_completes_payment_and_queues_confirmation(self):
        with (
            patch(
                "apps.payment.tasks.verify_esewa",
                return_value=(True, {"transaction_status": "COMPLETE"}),
            ),
            patch("apps.payment.tasks.send_booking_confirmation_email.delay") as send_email,
        ):
            process_esewa_callback.apply(
                args=(
                    str(self.payment.pk),
                    {"total_amount": str(self.payment.amount)},
                ),
                throw=True,
            )

        self.payment.refresh_from_db()
        self.booking.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.COMPLETED)
        self.assertEqual(self.booking.status, Booking.Status.CONFIRMED)
        send_email.assert_called_once_with(str(self.booking.pk))

    def test_retries_exhausted_marks_payment_failed(self):
        with patch(
            "apps.payment.tasks.verify_esewa",
            side_effect=requests.Timeout("gateway timed out"),
        ):
            process_esewa_callback.apply(
                args=(str(self.payment.pk), {"total_amount": str(self.payment.amount)}),
                retries=5,
                throw=False,
            )

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.FAILED)
        self.assertEqual(
            self.payment.gateway_response,
            {"error": "Payment verification failed after retries."},
        )

    def test_khalti_verification_completes_payment(self):
        self.payment.provider = Payment.Provider.KHALTI
        self.payment.gateway_ref = "khalti-pidx"
        self.payment.save(update_fields=["provider", "gateway_ref"])

        with (
            patch(
                "apps.payment.tasks.khalti_lookup",
                return_value={"status": "Completed"},
            ),
            patch("apps.payment.tasks.send_booking_confirmation_email.delay"),
        ):
            process_khalti_callback.apply(
                args=(str(self.payment.pk), "khalti-pidx"),
                throw=True,
            )

        self.payment.refresh_from_db()
        self.booking.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.COMPLETED)
        self.assertEqual(self.booking.status, Booking.Status.CONFIRMED)
