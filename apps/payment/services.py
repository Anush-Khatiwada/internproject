import base64
import hashlib
import hmac
import json
from decimal import Decimal

import requests
from django.conf import settings

from apps.booking.models import Booking
from apps.booking.services import confirm_booking


# ---------- eSewa (v2 ePay) ----------
def _esewa_signature(total_amount: str, transaction_uuid: str) -> str:
    message = f"total_amount={total_amount},transaction_uuid={transaction_uuid},product_code={settings.ESEWA_PRODUCT_CODE}"
    digest = hmac.new(settings.ESEWA_SECRET_KEY.encode(), message.encode(), hashlib.sha256).digest()
    return base64.b64encode(digest).decode()


def build_esewa_payload(payment, success_url: str, failure_url: str) -> dict:
    total = f"{payment.amount:.2f}"
    return {
        "amount": total,
        "tax_amount": "0",
        "total_amount": total,
        "transaction_uuid": str(payment.transaction_uuid),
        "product_code": settings.ESEWA_PRODUCT_CODE,
        "success_url": success_url,
        "failure_url": failure_url,
        "signed_field_names": "total_amount,transaction_uuid,product_code",
        "signature": _esewa_signature(total, str(payment.transaction_uuid)),
    }


def esewa_signature_is_valid(data: dict) -> bool:
    signed_field_names = data.get("signed_field_names")
    signature = data.get("signature")
    if not isinstance(signed_field_names, str) or not isinstance(signature, str):
        return False
    fields = signed_field_names.split(",")
    if not fields or any(not field for field in fields):
        return False
    message = ",".join(f"{f}={data.get(f, '')}" for f in fields)
    digest = hmac.new(settings.ESEWA_SECRET_KEY.encode(), message.encode(), hashlib.sha256).digest()
    return hmac.compare_digest(
        base64.b64encode(digest).decode(), signature
    )


def verify_esewa(data: dict) -> tuple[bool, dict]:
    """Check the redirect signature and confirm the transaction with eSewa."""
    if not esewa_signature_is_valid(data):
        return False, {"error": "signature mismatch"}
    resp = requests.get(
        settings.ESEWA_STATUS_URL,
        params={
            "product_code": settings.ESEWA_PRODUCT_CODE,
            "total_amount": data.get("total_amount"),
            "transaction_uuid": data.get("transaction_uuid"),
        },
        timeout=15,
    )
    resp.raise_for_status()
    result = resp.json()
    return result.get("transaction_status") == "COMPLETE", result


def esewa_check_status(payment) -> dict:
    """Ask eSewa's status API about a payment (used to re-check PENDING ones).
    The lookup is keyed on our own amount + uuid, so a COMPLETE answer is
    authoritative for this payment."""
    resp = requests.get(
        settings.ESEWA_STATUS_URL,
        params={
            "product_code": settings.ESEWA_PRODUCT_CODE,
            "total_amount": f"{payment.amount:.2f}",
            "transaction_uuid": str(payment.transaction_uuid),
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


# Gateway status values that are NOT final verdicts. eSewa reports PENDING for
# a short while after the redirect; Khalti lookup can briefly return Pending.
# Such payments must stay open (INITIATED) and be re-checked, never failed.
ESEWA_OPEN_STATUSES = {"PENDING", "INITIATED", "NOT_FOUND", "AMBIGUOUS"}
KHALTI_OPEN_STATUSES = {"Pending", "Not found"}


def esewa_transaction_is_open(result: dict) -> bool:
    """True when eSewa has not returned a final verdict for the transaction."""
    status = result.get("transaction_status")
    if not isinstance(status, str) or not status.strip():
        return True
    return status.strip().upper() in ESEWA_OPEN_STATUSES


def khalti_transaction_is_open(result: dict) -> bool:
    """True when Khalti has not returned a final verdict for the transaction."""
    status = result.get("status")
    if not isinstance(status, str) or not status.strip():
        return True
    return status.strip() in KHALTI_OPEN_STATUSES


# ---------- Khalti (ePayment API) ----------
def _khalti_headers():
    return {"Authorization": f"Key {settings.KHALTI_SECRET_KEY}"}


def khalti_initiate(payment, return_url: str, user) -> tuple[str, str]:
    resp = requests.post(
        f"{settings.KHALTI_BASE_URL}/epayment/initiate/",
        headers=_khalti_headers(),
        json={
            "return_url": return_url,
            "website_url": settings.FRONTEND_URL,
            "amount": int(payment.amount * 100),  # paisa
            "purchase_order_id": str(payment.transaction_uuid),
            "purchase_order_name": f"Counselling session {payment.booking_id}",
            "customer_info": {"name": user.get_full_name() or user.email,
                              "email": user.email, "phone": user.phone or ""},
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["payment_url"], data["pidx"]


def khalti_lookup(pidx: str) -> dict:
    resp = requests.post(
        f"{settings.KHALTI_BASE_URL}/epayment/lookup/",
        headers=_khalti_headers(), json={"pidx": pidx}, timeout=15,
    )
    resp.raise_for_status()
    return resp.json()  # {"status": "Completed", ...}


# ---------- shared ----------
def complete_payment(payment):
    payment.status = payment.Status.COMPLETED
    from django.utils import timezone

    payment.paid_at = timezone.now()
    booking = Booking.objects.select_for_update().get(pk=payment.booking_id)
    if booking.status == Booking.Status.PENDING_PAYMENT:
        confirm_booking(booking)
        return True

    payment.gateway_response = {
        **payment.gateway_response,
        "reservation_not_confirmed": True,
    }
    return False
