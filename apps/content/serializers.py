from rest_framework import serializers

from apps.core.serializers import LocalizedSerializerMixin

from .models import Exercise, ExerciseCompletion, SupportTopic, TalkRequest


class SupportTopicSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    localized_fields = ("title", "body")

    class Meta:
        model = SupportTopic
        fields = ("id", "section", "title", "body")


class ExerciseSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    localized_fields = ("title", "description", "steps")

    class Meta:
        model = Exercise
        fields = ("id", "category", "title", "description", "steps", "duration_minutes")


class ExerciseCompletionSerializer(serializers.ModelSerializer):
    exercise = serializers.PrimaryKeyRelatedField(queryset=Exercise.objects.filter(is_active=True))

    class Meta:
        model = ExerciseCompletion
        fields = ("id", "exercise", "notes", "created_at")


class TalkRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = TalkRequest
        fields = ("id", "message", "preferred_language", "status", "created_at")
        read_only_fields = ("id", "status", "created_at")