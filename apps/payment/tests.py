import base64
import json
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import requests
from django.test import TestCase
from django.utils import timezone
from kombu.exceptions import OperationalError as BrokerOperationalError
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.booking.models import Booking
from apps.professionals.models import Professional

from .models import Payment
from .tasks import (
    PENDING_RECHECK_MAX_ATTEMPTS,
    process_esewa_callback,
    process_khalti_callback,
    recheck_pending_payment,
)


class PaymentInitiationViewTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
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
        self.booking = Booking.objects.create(
            user=self.user,
            professional=professional,
            start=timezone.now() + timedelta(days=1),
            end=timezone.now() + timedelta(days=1, minutes=60),
            amount=Decimal("1000.00"),
            status=Booking.Status.PENDING_PAYMENT,
        )
        self.client.force_authenticate(user=self.user)

    def initiate_esewa(self):
        return self.client.post(
            "/api/payments/initiate/",
            {"booking_id": str(self.booking.pk), "provider": "esewa"},
            format="json",
        )

    def test_failed_payment_can_be_retried(self):
        Payment.objects.create(
            user=self.user,
            booking=self.booking,
            provider=Payment.Provider.ESEWA,
            amount=self.booking.amount,
            status=Payment.Status.FAILED,
        )

        response = self.initiate_esewa()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["fields"])
        self.assertEqual(
            Payment.objects.filter(booking=self.booking, status=Payment.Status.INITIATED).count(),
            1,
        )

    def test_concurrent_initiated_payment_is_not_duplicated(self):
        Payment.objects.create(
            user=self.user,
            booking=self.booking,
            provider=Payment.Provider.ESEWA,
            amount=self.booking.amount,
            status=Payment.Status.INITIATED,
        )

        response = self.initiate_esewa()

        self.assertEqual(response.status_code, 409)

    def test_expired_booking_cannot_start_payment(self):
        Booking.objects.filter(pk=self.booking.pk).update(
            created_at=timezone.now() - timedelta(minutes=16)
        )

        response = self.initiate_esewa()

        self.assertEqual(response.status_code, 404)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CANCELLED)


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

    def test_esewa_failure_callback_redirects_to_pending_status(self):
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
                "/api/payments/esewa/failure/",
                {"data": encoded_data},
            )

        self.assertEqual(response.status_code, 302)
        self.assertIn("status=initiated", response["Location"])
        self.assertNotIn("status=failed", response["Location"])
        enqueue.assert_called_once_with(str(self.payment.pk), callback_data)

    def test_invalid_esewa_failure_callback_does_not_claim_payment_failed(self):
        callback_data = {
            "transaction_uuid": str(self.payment.transaction_uuid),
            "total_amount": str(self.payment.amount),
            "signed_field_names": "transaction_uuid,total_amount",
            "signature": "invalid",
        }
        encoded_data = base64.b64encode(
            json.dumps(callback_data).encode()
        ).decode()

        with (
            patch("apps.payment.views.esewa_signature_is_valid", return_value=False),
            patch("apps.payment.views.process_esewa_callback.delay") as enqueue,
        ):
            response = self.client.get(
                "/api/payments/esewa/failure/",
                {"data": encoded_data},
            )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/bookings", response["Location"])
        enqueue.assert_not_called()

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

    def test_late_payment_does_not_reconfirm_an_expired_booking(self):
        self.booking.status = Booking.Status.CANCELLED
        self.booking.save(update_fields=["status"])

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
        self.assertTrue(self.payment.gateway_response["reservation_not_confirmed"])
        self.assertEqual(self.booking.status, Booking.Status.CANCELLED)
        send_email.assert_not_called()

    def test_retries_exhausted_keeps_payment_open_and_schedules_reconciliation(self):
        with patch(
            "apps.payment.tasks.verify_esewa",
            side_effect=requests.Timeout("gateway timed out"),
        ), patch("apps.payment.tasks.recheck_pending_payment.apply_async") as recheck:
            process_esewa_callback.apply(
                args=(str(self.payment.pk), {"total_amount": str(self.payment.amount)}),
                retries=5,
                throw=False,
            )

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.INITIATED)
        self.assertEqual(
            self.payment.gateway_response,
            {
                "error": "Payment verification failed after retries; gateway status is unknown.",
                "verification_pending": True,
            },
        )
        recheck.assert_called_once()

    def test_pending_esewa_callback_stays_open_and_schedules_recheck(self):
        with (
            patch(
                "apps.payment.tasks.verify_esewa",
                return_value=(False, {"transaction_status": "PENDING"}),
            ),
            patch("apps.payment.tasks._schedule_pending_recheck") as schedule,
        ):
            process_esewa_callback.apply(
                args=(str(self.payment.pk), {"total_amount": str(self.payment.amount)}),
                throw=True,
            )

        self.payment.refresh_from_db()
        self.booking.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.INITIATED)
        self.assertEqual(self.booking.status, Booking.Status.PENDING_PAYMENT)
        schedule.assert_called_once_with(str(self.payment.pk))

    def test_maximum_pending_rechecks_do_not_fail_uncertain_payment(self):
        with (
            patch(
                "apps.payment.tasks.esewa_check_status",
                return_value={"transaction_status": "AMBIGUOUS"},
            ),
            patch("apps.payment.tasks._finalize_payment") as finalize,
        ):
            recheck_pending_payment.apply(
                args=(str(self.payment.pk), PENDING_RECHECK_MAX_ATTEMPTS - 1),
                throw=True,
            )

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.INITIATED)
        self.assertTrue(self.payment.gateway_response["verification_pending"])
        finalize.assert_not_called()

    def test_khalti_pending_callback_stays_open_and_schedules_recheck(self):
        self.payment.provider = Payment.Provider.KHALTI
        self.payment.gateway_ref = "khalti-pidx"
        self.payment.save(update_fields=["provider", "gateway_ref"])

        with (
            patch(
                "apps.payment.tasks.khalti_lookup",
                return_value={"status": "Pending"},
            ),
            patch("apps.payment.tasks._schedule_pending_recheck") as schedule,
        ):
            process_khalti_callback.apply(
                args=(str(self.payment.pk), "khalti-pidx"),
                throw=True,
            )

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.INITIATED)
        schedule.assert_called_once_with(str(self.payment.pk))

    def test_recheck_network_error_keeps_payment_open(self):
        with patch(
            "apps.payment.tasks.esewa_check_status",
            side_effect=requests.Timeout("gateway timed out"),
        ):
            recheck_pending_payment.apply(
                args=(str(self.payment.pk), 0),
                retries=5,
                throw=False,
            )

        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.INITIATED)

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
