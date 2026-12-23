from django.utils import timezone

from .models import Booking, CounsellingSession


def complete_expired_bookings(bookings):
    now = timezone.now()
    return bookings.filter(
        end__lte=now,
        status__in=(Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS),
    ).update(status=Booking.Status.COMPLETED, updated_at=now)


def confirm_booking(booking):
    """Called after successful payment: confirms booking and provisions the online room."""
    booking.status = Booking.Status.CONFIRMED
    booking.save(update_fields=["status", "updated_at"])
    CounsellingSession.objects.get_or_create(booking=booking)