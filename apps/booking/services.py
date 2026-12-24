from django.utils import timezone

from .constants import PENDING_PAYMENT_TIMEOUT, SESSION_EARLY_JOIN_WINDOW
from .models import Booking


def complete_expired_bookings(bookings):
    now = timezone.now()
    return bookings.filter(
        end__lte=now,
        status__in=(Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS),
    ).update(status=Booking.Status.COMPLETED, updated_at=now)


def expire_pending_bookings(bookings=None, now=None):
    now = now or timezone.now()
    queryset = bookings if bookings is not None else Booking.objects.all()
    return queryset.filter(
        status=Booking.Status.PENDING_PAYMENT,
        created_at__lte=now - PENDING_PAYMENT_TIMEOUT,
    ).exclude(
        payments__status="completed",
    ).update(status=Booking.Status.CANCELLED, updated_at=now)


def is_session_joinable(booking, now=None):
    now = now or timezone.now()
    return booking.start - SESSION_EARLY_JOIN_WINDOW <= now < booking.end


def confirm_booking(booking):
    """Called after successful payment: confirms booking; the room is provisioned on join."""
    booking.status = Booking.Status.CONFIRMED
    booking.save(update_fields=["status", "updated_at"])