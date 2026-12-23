from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.professionals.models import Professional

from .services import complete_expired_bookings
from .models import Booking
from .serializers import BookingSerializer, CounsellingSessionSerializer, CreateBookingSerializer


class MyBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer

    def get_queryset(self):
        bookings = Booking.objects.filter(user=self.request.user)
        complete_expired_bookings(bookings)
        return bookings.select_related("professional").order_by("-start")


class ProfessionalBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer

    def get_queryset(self):
        professional = get_object_or_404(Professional, user=self.request.user)
        bookings = Booking.objects.filter(professional=professional)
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
        # TODO: refund via gateway if a completed payment exists
        return Response({"detail": "Booking cancelled."})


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
        session = getattr(booking, "counselling_session", None)
        if session is None:
            return Response({"detail": "No session yet — payment pending."}, status=404)
        return Response(CounsellingSessionSerializer(session).data)

    def post(self, request, booking_id):
        booking = self._booking(request, booking_id)
        if booking.status not in (Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS):
            return Response({"detail": "Booking is not confirmed."}, status=409)
        action = request.data.get("action")
        if action not in ("start", "end"):
            return Response({"detail": "action must be 'start' or 'end'."}, status=400)
        from .models import CounsellingSession
        session, _ = CounsellingSession.objects.get_or_create(booking=booking)
        now = timezone.now()
        if action == "start":
            session.started_at = session.started_at or now
            booking.status = Booking.Status.IN_PROGRESS
        else:
            session.ended_at = now
            booking.status = Booking.Status.COMPLETED
        session.save()
        booking.save(update_fields=["status", "updated_at"])
        return Response(CounsellingSessionSerializer(session).data)