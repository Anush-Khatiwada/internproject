from apps.core.models import LocalizedField
from django.conf import settings
from django.db import models

from apps.journal.models import EncryptedTextField


class SupportTopic(models.Model):
    class Section(models.TextChoices):
        RELATIONSHIP = "relationship", "Relationship support"   # MVP #3
        JUST_TALK = "just_talk", "I just want to talk"          # MVP #4
        SELF_HELP = "self_help", "Self help"

    section = models.CharField(max_length=20, choices=Section.choices)
    title = LocalizedField()
    body = LocalizedField()
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]


class TalkRequest(models.Model):
    """'I just want to talk' — queues a request to be connected with someone."""
    class Status(models.TextChoices):
        PENDING = "pending", ""
        MATCHED = "matched", ""
        COMPLETED = "completed", ""
        CANCELLED = "cancelled", ""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="talk_requests")
    message = EncryptedTextField(blank=True)
    preferred_language = models.CharField(max_length=2, default="en")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    matched_professional = models.ForeignKey("professionals.Professional", null=True, blank=True,
                                             on_delete=models.SET_NULL, related_name="talk_requests")
    created_at = models.DateTimeField(auto_now_add=True)


class Exercise(models.Model):  # MVP #9
    class Category(models.TextChoices):
        COMMUNICATION = "communication", ""
        CONFLICT_RESOLUTION = "conflict_resolution", ""
        TRUST = "trust", ""
        INTIMACY = "intimacy", ""
        SELF_CARE = "self_care", ""

    category = models.CharField(max_length=30, choices=Category.choices)
    title = LocalizedField()
    description = LocalizedField()
    steps = LocalizedField()  # {"en": ["Step 1", ...], "ne": [...]}
    duration_minutes = models.PositiveSmallIntegerField(default=10)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]


class ExerciseCompletion(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exercise_completions")
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="completions")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)