from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import OnboardingResponse, User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ("id", "email", "phone", "preferred_language", "password")

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "phone", "role", "preferred_language", "is_onboarded", "date_joined")
        read_only_fields = ("id", "role", "is_onboarded", "date_joined")


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=False, allow_blank=True, trim_whitespace=False)


class OnboardingSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnboardingResponse
        fields = ("primary_need", "relationship_status", "concerns",
                  "preferred_professional_gender", "budget")

    def update(self, instance, validated_data):
        obj = super().update(instance, validated_data)
        obj.user.is_onboarded = True
        obj.user.save(update_fields=["is_onboarded"])
        return obj