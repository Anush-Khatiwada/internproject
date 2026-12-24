from django.db import IntegrityError, transaction
from rest_framework import serializers

from apps.core.serializers import LocalizedSerializerMixin

from .models import Availability, Professional, Speciality


class SpecialitySerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    localized_fields = ("name",)

    class Meta:
        model = Speciality
        fields = ("id", "slug", "name")


class AvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Availability
        fields = ("id", "day_of_week", "start_time", "end_time")


class ProfessionalListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    localized_fields = ("headline",)
    specialities = SpecialitySerializer(many=True, read_only=True)

    class Meta:
        model = Professional
        fields = ("id", "display_name", "photo", "headline", "specialities", "languages",
                  "years_experience", "session_rate", "offers_free_intro", "session_types")


class ProfessionalDetailSerializer(ProfessionalListSerializer):
    localized_fields = ("headline", "bio")
    availability = AvailabilitySerializer(many=True, read_only=True)

    class Meta(ProfessionalListSerializer.Meta):
        fields = ProfessionalListSerializer.Meta.fields + ("bio", "availability", "is_accepting_clients")


class ProfessionalApplySerializer(serializers.ModelSerializer):
    specialities = serializers.PrimaryKeyRelatedField(queryset=Speciality.objects.all(), many=True)

    class Meta:
        model = Professional
        fields = ("display_name", "headline", "bio", "specialities", "languages",
                  "years_experience", "license_number", "session_rate", "session_types", "offers_free_intro")

    def validate(self, attrs):
        user = self.context["request"].user
        if Professional.objects.filter(user=user).exists():
            raise serializers.ValidationError("You already have a professional application.")
        return attrs

    def create(self, validated_data):
        specialities = validated_data.pop("specialities")
        user = self.context["request"].user
        try:
            with transaction.atomic():
                professional = Professional.objects.create(user=user, **validated_data)
                professional.specialities.set(specialities)
        except IntegrityError:
            if Professional.objects.filter(user=user).exists():
                raise serializers.ValidationError(
                    "You already have a professional application."
                )
            raise
        return professional