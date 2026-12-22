from decimal import Decimal, InvalidOperation

import requests
from celery import Task, shared_task
from django.db import transaction
from kombu.exceptions import OperationalError as BrokerOperationalError

from apps.booking.tasks import send_booking_confirmation_email

from .models import Payment
from .services import complete_payment, khalti_lookup, verify_esewa


class PaymentVerificationTask(Task):
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        if isinstance(exc, (requests.RequestException, ValueError)) and args:
            Payment.objects.filter(
                pk=args[0],
                status=Payment.Status.INITIATED,
            ).update(
                status=Payment.Status.FAILED,
                gateway_response={
                    "error": "Payment verification failed after retries."
                },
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
    try:
        amount_matches = (
            Decimal(callback_data.get("total_amount", "0")) == payment.amount
        )
    except (InvalidOperation, TypeError, ValueError):
        amount_matches = False

    _finalize_payment(
        payment_id,
        verified and amount_matches,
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
    _finalize_payment(
        payment_id,
        gateway_response.get("status") == "Completed",
        gateway_response,
    )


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
                complete_payment(payment)
                booking_id = str(payment.booking_id)
            else:
                payment.status = Payment.Status.FAILED
            payment.save()

    if booking_id:
        send_booking_confirmation_email.delay(booking_id)
