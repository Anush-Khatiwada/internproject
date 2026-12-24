import base64
import binascii
import json
import logging
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.db import transaction
from django.http import HttpResponseRedirect
from kombu.exceptions import OperationalError as BrokerOperationalError
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking
from apps.booking.services import expire_pending_bookings

from .models import Payment
from .serializers import PaymentSerializer
from .services import (
    build_esewa_payload,
    esewa_signature_is_valid,
    khalti_initiate,
)
from .tasks import process_esewa_callback, process_khalti_callback

logger = logging.getLogger(__name__)


class PaymentInitiateView(APIView):
    """POST {"booking_id": "...", "provider": "esewa"|"khalti"}"""

    def post(self, request):
        provider = request.data.get("provider")
        if provider not in (Payment.Provider.ESEWA, Payment.Provider.KHALTI):
            return Response({"detail": "provider must be 'esewa' or 'khalti'."}, status=400)
        booking_queryset = Booking.objects.filter(
            pk=request.data.get("booking_id"),
            user=request.user,
            status=Booking.Status.PENDING_PAYMENT,
        )
        expire_pending_bookings(booking_queryset)
        with transaction.atomic():
            booking = booking_queryset.select_for_update().first()
            if booking is None:
                return Response({"detail": "Booking is not awaiting payment."}, status=404)
            expire_pending_bookings(Booking.objects.filter(pk=booking.pk))
            booking.refresh_from_db(fields=["status"])
            if booking.status != Booking.Status.PENDING_PAYMENT:
                return Response({"detail": "Booking is not awaiting payment."}, status=404)
            if booking.payments.filter(status=Payment.Status.INITIATED).exists():
                return Response(
                    {"detail": "A payment attempt is already in progress."},
                    status=409,
                )
            payment = Payment.objects.create(
                user=request.user,
                booking=booking,
                provider=provider,
                amount=booking.amount,
            )
        base = request.build_absolute_uri("/").rstrip("/")
        if provider == Payment.Provider.ESEWA:
            payload = build_esewa_payload(
                payment,
                f"{base}/api/payments/esewa/callback/",
                f"{base}/api/payments/esewa/failure/",
            )
            # Frontend renders a form that POSTs `fields` to `form_url`
            return Response({"payment_id": payment.id, "provider": "esewa",
                             "form_url": settings.ESEWA_FORM_URL, "fields": payload})
        # Khalti
        try:
            url, pidx = khalti_initiate(payment, f"{base}/api/payments/khalti/callback/", request.user)
        except requests.RequestException as e:
            payment.status = Payment.Status.FAILED
            payment.gateway_response = {"error": str(e)}
            payment.save()
            return Response({"detail": "Payment initiation failed."}, status=502)
        payment.gateway_ref = pidx
        payment.save()
        return Response({"payment_id": payment.id, "provider": "khalti", "payment_url": url})


def _redirect(payment):
    qs = urlencode({
        "status": payment.status,
        "booking_status": payment.booking.status,
    })
    return HttpResponseRedirect(f"{settings.FRONTEND_URL}/payments/{payment.id}?{qs}")


class EsewaCallbackView(APIView):
    """Browser redirect from eSewa with base64 `data` query param."""
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            data = json.loads(base64.b64decode(request.query_params.get("data", "")))
        except (binascii.Error, ValueError, TypeError):
            return Response({"detail": "Invalid callback payload."}, status=400)
        if not isinstance(data, dict):
            return Response({"detail": "Invalid callback payload."}, status=400)
        payment = Payment.objects.filter(
            transaction_uuid=data.get("transaction_uuid", ""),
            provider=Payment.Provider.ESEWA,
        ).first()
        if payment is None:
            return Response({"detail": "Unknown transaction."}, status=404)
        if not esewa_signature_is_valid(data):
            return Response({"detail": "Invalid callback signature."}, status=400)
        if payment.status != Payment.Status.INITIATED:
            return _redirect(payment)
        try:
            process_esewa_callback.delay(str(payment.pk), data)
        except BrokerOperationalError:
            logger.exception("Could not queue eSewa verification for payment %s", payment.pk)
            return Response(
                {"detail": "Payment verification is temporarily unavailable."},
                status=503,
            )
        return _redirect(payment)


class KhaltiCallbackView(APIView):
    """Browser redirect from Khalti with the `pidx` query param."""
    permission_classes = [AllowAny]

    def get(self, request):
        pidx = request.query_params.get("pidx", "")
        payment = Payment.objects.filter(gateway_ref=pidx).first()
        if payment is None:
            return Response({"detail": "Unknown transaction."}, status=404)
        if payment.provider != Payment.Provider.KHALTI:
            return Response({"detail": "Unknown transaction."}, status=404)
        if payment.status != Payment.Status.INITIATED:
            return _redirect(payment)
        try:
            process_khalti_callback.delay(str(payment.pk), pidx)
        except BrokerOperationalError:
            logger.exception("Could not queue Khalti verification for payment %s", payment.pk)
            return Response(
                {"detail": "Payment verification is temporarily unavailable."},
                status=503,
            )
        return _redirect(payment)


class EsewaFailureCallbackView(APIView):
    """Browser redirect from eSewa when the transaction failed or was cancelled.

    A signed callback is verified against eSewa's status API. The user is
    redirected with the current payment state rather than a presumed failure.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            data = json.loads(base64.b64decode(request.query_params.get("data", "")))
        except (binascii.Error, ValueError, TypeError):
            return HttpResponseRedirect(f"{settings.FRONTEND_URL}/bookings")
        if not isinstance(data, dict):
            return HttpResponseRedirect(f"{settings.FRONTEND_URL}/bookings")

        payment = Payment.objects.filter(
            transaction_uuid=data.get("transaction_uuid", ""),
            provider=Payment.Provider.ESEWA,
        ).first()
        if payment is None or not esewa_signature_is_valid(data):
            return HttpResponseRedirect(f"{settings.FRONTEND_URL}/bookings")
        if payment.status != Payment.Status.INITIATED:
            return _redirect(payment)

        try:
            process_esewa_callback.delay(str(payment.pk), data)
        except BrokerOperationalError:
            logger.exception(
                "Could not queue eSewa failure verification for payment %s",
                payment.pk,
            )
            return Response(
                {"detail": "Payment verification is temporarily unavailable."},
                status=503,
            )
        return _redirect(payment)


class PaymentStatusView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)
