from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import Booking


@shared_task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def send_booking_confirmation_email(booking_id):
    with transaction.atomic():
        booking = (
            Booking.objects.select_for_update()
            .select_related("user")
            .get(pk=booking_id)
        )
        if booking.confirmation_email_sent_at:
            return

        sent = send_mail(
            subject="Your appointment is confirmed",
            message=(
                "Your appointment has been confirmed. "
                "Sign in to Manko Sathi to view the appointment details."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.user.email],
            fail_silently=False,
        )
        if sent != 1:
            raise RuntimeError("The booking confirmation email was not accepted.")

        booking.confirmation_email_sent_at = timezone.now()
        booking.save(update_fields=["confirmation_email_sent_at"])
