from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from apps.booking.services import expire_pending_bookings
from apps.professionals.models import Professional
from apps.professionals.services import SLOT_MINUTES, KTM, is_slot_available

from .models import Booking, CounsellingSession


class ProfessionalBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Professional
        fields = ("id", "display_name", "session_rate")


class BookingSerializer(serializers.ModelSerializer):
    professional = ProfessionalBriefSerializer(read_only=True)

    class Meta:
        model = Booking
        fields = ("id", "professional", "start", "end", "session_type", "status",
                  "amount", "notes", "created_at")


class CreateBookingSerializer(serializers.ModelSerializer):
    professional_id = serializers.IntegerField(write_only=True)
    start = serializers.DateTimeField(default_timezone=KTM)
    session_type = serializers.ChoiceField(choices=Booking.SessionType.choices)

    class Meta:
        model = Booking
        fields = ("id", "professional_id", "start", "session_type", "notes", "status", "amount")
        read_only_fields = ("id", "status", "amount")

    def validate(self, attrs):
        professional = Professional.objects.filter(pk=attrs.pop("professional_id")).first()
        if not professional:
            raise serializers.ValidationError({"professional_id": "Not found."})
        if professional.verification_status != Professional.Verification.VERIFIED:
            raise serializers.ValidationError("This professional is not verified.")
        if not professional.is_accepting_clients:
            raise serializers.ValidationError("This professional is not accepting clients.")

        start = attrs["start"].astimezone(KTM)
        attrs["start"] = start
        if start <= timezone.now():
            raise serializers.ValidationError("Start time must be in the future.")

        if attrs["session_type"] not in (professional.session_types or []):
            raise serializers.ValidationError(
                {"session_type": "This professional does not offer that session type."}
            )

        end = start + timedelta(minutes=SLOT_MINUTES)
        if not is_slot_available(professional, start, end):
            raise serializers.ValidationError("Selected time is not available.")
        attrs.update(professional=professional, end=end, amount=professional.session_rate)
        return attrs

    def create(self, validated_data):
        professional = validated_data["professional"]
        start = validated_data["start"]
        try:
            with transaction.atomic():
                professional = Professional.objects.select_for_update().get(
                    pk=professional.pk
                )
                expire_pending_bookings(
                    Booking.objects.filter(professional=professional)
                )
                end = start + timedelta(minutes=SLOT_MINUTES)
                if not is_slot_available(professional, start, end):
                    raise serializers.ValidationError(
                        "Selected time is no longer available."
                    )
                validated_data["professional"] = professional
                validated_data["end"] = end
                validated_data["user"] = self.context["request"].user
                return super().create(validated_data)
        except IntegrityError:
            if Booking.objects.filter(
                professional=professional,
                start=start,
                status__in=(
                    Booking.Status.PENDING_PAYMENT,
                    Booking.Status.CONFIRMED,
                    Booking.Status.IN_PROGRESS,
                ),
            ).exists():
                raise serializers.ValidationError(
                    "Selected time is no longer available."
                )
            raise


class CounsellingSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CounsellingSession
        fields = ("booking", "meeting_url", "started_at", "ended_at")