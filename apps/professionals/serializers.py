from django.db import transaction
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
        if user.role != "user" or Professional.objects.filter(user=user).exists():
            raise serializers.ValidationError("This account cannot apply.")
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        professional = Professional.objects.create(user=user, **validated_data)
        user.role = "professional"
        user.save(update_fields=["role"])
        return professional


class MyProfileSerializer(serializers.ModelSerializer):
    specialities = serializers.PrimaryKeyRelatedField(
        queryset=Speciality.objects.all(), many=True, allow_empty=False)
    languages = serializers.ListField(child=serializers.ChoiceField(["en", "ne"]), allow_empty=False)
    session_types = serializers.ListField(
        child=serializers.ChoiceField(["video", "audio", "chat"]), allow_empty=False)
    session_rate = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=0)
    availability = AvailabilitySerializer(many=True, required=False)

    class Meta:
        model = Professional
        fields = ("id", "display_name", "headline", "bio", "specialities", "languages",
                  "years_experience", "session_rate", "session_types", "offers_free_intro",
                  "is_accepting_clients", "availability", "license_number", "verification_status")
        read_only_fields = ("license_number", "verification_status")

    @staticmethod
    def _clean(value):
        return {k: v for k, v in value.items() if v} if isinstance(value, dict) else value

    def _localized(self, value):
        if not isinstance(value, dict) or not str(value.get("en", "")).strip():
            raise serializers.ValidationError("English text is required.")
        return {k: str(value[k]) for k in ("en", "ne") if value.get(k)}

    validate_headline = validate_bio = _localized

    def validate_availability(self, rows):
        rows = sorted(rows, key=lambda r: (r["day_of_week"], r["start_time"]))
        if any(r["end_time"] <= r["start_time"] for r in rows):
            raise serializers.ValidationError("End time must be after start time.")
        if any(a["day_of_week"] == b["day_of_week"] and b["start_time"] < a["end_time"]
               for a, b in zip(rows, rows[1:])):
            raise serializers.ValidationError("Hours on the same day cannot overlap.")
        return rows

    @transaction.atomic
    def update(self, instance, validated_data):
        rows = validated_data.pop("availability", None)
        # Changing any public claim sends the listing back to review (and hides it until approved).
        changed = any(f in validated_data and self._clean(getattr(instance, f)) != self._clean(validated_data[f])
                      for f in ("display_name", "headline", "bio", "years_experience"))
        if "specialities" in validated_data:
            changed |= set(instance.specialities.all()) != set(validated_data["specialities"])
        if changed:
            validated_data.update(verification_status=Professional.Verification.PENDING, verified_at=None)
        instance = super().update(instance, validated_data)
        if rows is not None:
            instance.availability.all().delete()
            Availability.objects.bulk_create(Availability(professional=instance, **r) for r in rows)
        return instance


class ApplicationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    specialities = serializers.SlugRelatedField(slug_field="slug", many=True, read_only=True)

    class Meta:
        model = Professional
        fields = ("id", "email", "display_name", "headline", "bio", "specialities", "languages",
                  "years_experience", "license_number", "session_rate", "verification_status")
