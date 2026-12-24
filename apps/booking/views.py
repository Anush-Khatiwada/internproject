from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.professionals.models import Professional

from .services import (
    complete_expired_bookings,
    expire_pending_bookings,
    is_session_joinable,
)
from .models import Booking
from .serializers import BookingSerializer, CreateBookingSerializer


class MyBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer

    def get_queryset(self):
        bookings = Booking.objects.filter(user=self.request.user)
        expire_pending_bookings(bookings)
        complete_expired_bookings(bookings)
        return bookings.select_related("professional").order_by("-start")


class ProfessionalBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer

    def get_queryset(self):
        professional = get_object_or_404(Professional, user=self.request.user)
        bookings = Booking.objects.filter(professional=professional)
        expire_pending_bookings(bookings)
        complete_expired_bookings(bookings)
        return bookings.order_by("-start")


class BookingCreateView(generics.CreateAPIView):
    serializer_class = CreateBookingSerializer

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        response.data["next_step"] = {
            "action": "POST /api/payments/initiate/",
            "body": {"booking_id": response.data["id"], "provider": "esewa | khalti"},
        }
        return response


class BookingCancelView(APIView):
    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk, user=request.user)
        if booking.status not in (Booking.Status.PENDING_PAYMENT, Booking.Status.CONFIRMED):
            return Response({"detail": f"Cannot cancel a booking in '{booking.status}' state."}, status=400)
        if (booking.status == Booking.Status.CONFIRMED
                and booking.start - timezone.now() < timedelta(hours=24)):
            return Response({"detail": "Bookings can be cancelled up to 24 hours before the session."}, status=400)
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status", "updated_at"])
        return Response({
            "detail": "Booking cancelled. Payments are non-refundable.",
        })


class CounsellingSessionView(APIView):
    """GET: meeting link (both participants). POST {"action": "start"|"end"}."""

    def _booking(self, request, booking_id):
        booking = get_object_or_404(Booking.objects.select_related("professional__user"), pk=booking_id)
        if request.user not in (booking.user, booking.professional.user):
            raise PermissionDenied()
        complete_expired_bookings(Booking.objects.filter(pk=booking.pk))
        booking.refresh_from_db(fields=["status"])
        return booking

    def get(self, request, booking_id):
        booking = self._booking(request, booking_id)
        if booking.status not in (Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS):
            return Response({"detail": "Booking is not confirmed."}, status=409)
        if not is_session_joinable(booking):
            return Response(
                {"detail": "Session links are available only near the session time."},
                status=403,
            )
        from apps.video.services import VideoProvisioningError, join_payload

        try:
            return Response(join_payload(booking, request.user))
        except VideoProvisioningError:
            return Response(
                {"detail": "Video session is temporarily unavailable. Please try again."},
                status=502,
            )

    def post(self, request, booking_id):
        booking = self._booking(request, booking_id)
        if booking.status not in (Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS):
            return Response({"detail": "Booking is not confirmed."}, status=409)
        if request.user != booking.professional.user:
            raise PermissionDenied("Only the professional can start or end the session.")
        if not is_session_joinable(booking):
            return Response(
                {"detail": "Sessions can only be started or ended near the session time."},
                status=403,
            )
        action = request.data.get("action")
        if action not in ("start", "end"):
            return Response({"detail": "action must be 'start' or 'end'."}, status=400)
        from apps.video.services import VideoProvisioningError, end_room, join_payload

        if action == "start":
            try:
                result = join_payload(booking, request.user)
            except VideoProvisioningError:
                return Response(
                    {"detail": "Video session is temporarily unavailable. Please try again."},
                    status=502,
                )
            booking.status = Booking.Status.IN_PROGRESS
        else:
            end_room(booking)
            booking.status = Booking.Status.COMPLETED
            result = {"detail": "Session ended."}
        booking.save(update_fields=["status", "updated_at"])
        return Response(result)