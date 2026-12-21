from rest_framework import serializers
from apps.core.serializers import LocalizedSerializerMixin
from .models import CrisisResource


class CrisisResourceSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    localized_fields = ("description",)

    class Meta:
        model = CrisisResource
        fields = ("id", "name", "phone", "alt_phone", "description", "region", "is_24_7")