import logging
from decimal import Decimal, InvalidOperation

import requests
from celery import Task, shared_task
from django.db import transaction
from kombu.exceptions import OperationalError as BrokerOperationalError

from apps.booking.tasks import send_booking_confirmation_email

from .models import Payment
from .services import (
    complete_payment,
    esewa_check_status,
    esewa_transaction_is_open,
    khalti_lookup,
    khalti_transaction_is_open,
    verify_esewa,
)

logger = logging.getLogger(__name__)

# eSewa/Khalti usually resolve pending transactions within minutes; after
# 30 checks, keep the payment open for manual reconciliation rather than fail it.
PENDING_RECHECK_INTERVAL_SECONDS = 60
PENDING_RECHECK_MAX_ATTEMPTS = 30


class PaymentVerificationTask(Task):
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        if isinstance(
            exc, (requests.RequestException, BrokerOperationalError, ValueError)
        ) and args:
            payment_id = str(args[0])
            Payment.objects.filter(
                pk=payment_id,
                status=Payment.Status.INITIATED,
            ).update(
                gateway_response={
                    "error": (
                        "Payment verification failed after retries; "
                        "gateway status is unknown."
                    ),
                    "verification_pending": True,
                },
            )
            try:
                recheck_pending_payment.apply_async(
                    args=(payment_id, 0),
                    countdown=PENDING_RECHECK_INTERVAL_SECONDS,
                )
            except BrokerOperationalError:
                logger.exception(
                    "Could not queue payment reconciliation for payment %s",
                    payment_id,
                )
        return super().on_failure(exc, task_id, args, kwargs, einfo)


@shared_task(
    base=PaymentVerificationTask,
    autoretry_for=(requests.RequestException, BrokerOperationalError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def process_esewa_callback(payment_id, callback_data):
    payment = Payment.objects.get(pk=payment_id)
    if payment.status == Payment.Status.COMPLETED:
        send_booking_confirmation_email.delay(str(payment.booking_id))
        return
    if payment.status != Payment.Status.INITIATED:
        return

    verified, gateway_response = verify_esewa(callback_data)
    # eSewa formats amounts with thousands separators (docs show "1,000.0"),
    # so strip commas before the Decimal comparison.
    try:
        amount_matches = (
            Decimal(str(callback_data.get("total_amount", "0")).replace(",", ""))
            == payment.amount
        )
    except (InvalidOperation, TypeError, ValueError):
        amount_matches = False

    if verified and amount_matches:
        _finalize_payment(
            payment_id,
            True,
            {"callback": callback_data, "status_api": gateway_response},
        )
        return
    if esewa_transaction_is_open(gateway_response):
        # The gateway has not reached a verdict yet (e.g. PENDING right after
        # the redirect). Keep the payment open and poll the status API instead
        # of marking a possibly-successful payment as failed.
        _schedule_pending_recheck(str(payment.pk))
        return
    _finalize_payment(
        payment_id,
        False,
        {"callback": callback_data, "status_api": gateway_response},
    )


@shared_task(
    base=PaymentVerificationTask,
    autoretry_for=(requests.RequestException, BrokerOperationalError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def process_khalti_callback(payment_id, pidx):
    payment = Payment.objects.get(pk=payment_id)
    if payment.status == Payment.Status.COMPLETED:
        send_booking_confirmation_email.delay(str(payment.booking_id))
        return
    if payment.status != Payment.Status.INITIATED or payment.gateway_ref != pidx:
        return

    gateway_response = khalti_lookup(pidx)
    if gateway_response.get("status") == "Completed":
        _finalize_payment(payment_id, True, gateway_response)
        return
    if khalti_transaction_is_open(gateway_response):
        _schedule_pending_recheck(str(payment.pk))
        return
    _finalize_payment(payment_id, False, gateway_response)


def _schedule_pending_recheck(payment_id, attempt=0):
    recheck_pending_payment.apply_async(
        (str(payment_id), attempt),
        countdown=PENDING_RECHECK_INTERVAL_SECONDS,
    )


@shared_task(
    autoretry_for=(requests.RequestException, BrokerOperationalError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def recheck_pending_payment(payment_id, attempt=0):
    """Poll the gateway for a payment that was left open (PENDING).

    Deliberately NOT based on PaymentVerificationTask: a network outage while
    re-checking is not proof that the payment failed, so on exhausted retries
    the payment is left open rather than marked failed.
    """
    payment = Payment.objects.get(pk=payment_id)
    if payment.status != Payment.Status.INITIATED:
        return

    if payment.provider == Payment.Provider.ESEWA:
        result = esewa_check_status(payment)
        complete = result.get("transaction_status") == "COMPLETE"
        still_open = esewa_transaction_is_open(result)
    else:
        result = khalti_lookup(payment.gateway_ref)
        complete = result.get("status") == "Completed"
        still_open = khalti_transaction_is_open(result)

    if complete:
        _finalize_payment(payment_id, True, {"status_api": result})
        return
    response = dict(result)
    if still_open:
        if attempt + 1 < PENDING_RECHECK_MAX_ATTEMPTS:
            _schedule_pending_recheck(payment_id, attempt + 1)
            return

        response["error"] = "Still pending after repeated gateway status checks."
        Payment.objects.filter(
            pk=payment_id,
            status=Payment.Status.INITIATED,
        ).update(
            gateway_response={
                "status_api": response,
                "verification_pending": True,
            },
        )
        logger.error(
            "Payment %s remains pending after repeated gateway checks",
            payment_id,
        )
        return

    _finalize_payment(payment_id, False, {"status_api": response})


def _finalize_payment(payment_id, verified, gateway_response):
    booking_id = None
    with transaction.atomic():
        payment = (
            Payment.objects.select_for_update()
            .select_related("booking")
            .get(pk=payment_id)
        )
        if payment.status == Payment.Status.COMPLETED:
            booking_id = str(payment.booking_id)
        elif payment.status == Payment.Status.INITIATED:
            payment.gateway_response = gateway_response
            if verified:
                if complete_payment(payment):
                    booking_id = str(payment.booking_id)
            else:
                payment.status = Payment.Status.FAILED
            payment.save()

    if booking_id:
        send_booking_confirmation_email.delay(booking_id)
