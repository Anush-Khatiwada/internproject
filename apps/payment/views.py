import base64
import json
from decimal import Decimal
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking

from .models import Payment
from .serializers import PaymentSerializer
from .services import build_esewa_payload, complete_payment, khalti_initiate, khalti_lookup, verify_esewa


class PaymentInitiateView(APIView):
    """POST {"booking_id": "...", "provider": "esewa"|"khalti"}"""

    def post(self, request):
        provider = request.data.get("provider")
        if provider not in (Payment.Provider.ESEWA, Payment.Provider.KHALTI):
            return Response({"detail": "provider must be 'esewa' or 'khalti'."}, status=400)
        booking = get_object_or_404(
            Booking, id=request.data.get("booking_id"),
            user=request.user, status=Booking.Status.PENDING_PAYMENT,
        )
        payment = Payment.objects.create(
            user=request.user, booking=booking, provider=provider, amount=booking.amount,
        )
        base = request.build_absolute_uri("/").rstrip("/")
        if provider == Payment.Provider.ESEWA:
            payload = build_esewa_payload(
                payment,
                f"{base}/api/payments/esewa/callback/",
                f"{base}/api/payments/esewa/callback/",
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
    qs = urlencode({"status": payment.status})
    return HttpResponseRedirect(f"{settings.FRONTEND_URL}/payments/{payment.id}?{qs}")


class EsewaCallbackView(APIView):
    """Browser redirect from eSewa with base64 `data` query param."""
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            data = json.loads(base64.b64decode(request.query_params.get("data", "")))
        except Exception:
            return Response({"detail": "Invalid callback payload."}, status=400)
        payment = Payment.objects.filter(transaction_uuid=data.get("transaction_uuid", "")).first()
        if payment is None:
            return Response({"detail": "Unknown transaction."}, status=404)
        ok, gateway = verify_esewa(data)
        payment.gateway_response = {"callback": data, "status_api": gateway}
        if ok and Decimal(data.get("total_amount", "0")) == payment.amount:
            complete_payment(payment)
        else:
            payment.status = Payment.Status.FAILED
        payment.save()
        return _redirect(payment)


class KhaltiCallbackView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        pidx = request.query_params.get("pidx", "")
        payment = Payment.objects.filter(gateway_ref=pidx).first()
        if payment is None:
            return Response({"detail": "Unknown transaction."}, status=404)
        try:
            result = khalti_lookup(pidx)
        except requests.RequestException as e:
            payment.gateway_response = {"error": str(e)}
            payment.save()
            return _redirect(payment)
        payment.gateway_response = result
        if result.get("status") == "Completed":
            complete_payment(payment)
        else:
            payment.status = Payment.Status.FAILED
        payment.save()
        return _redirect(payment)


class PaymentStatusView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)