from .models import CounsellingSession,Booking


def confirm_booking(booking):
    """Called after successful payment: confirms booking and provisions the online room."""
    booking.status = Booking.Status.CONFIRMED
    booking.save(update_fields=["status", "updated_at"])
    CounsellingSession.objects.get_or_create(booking=booking)