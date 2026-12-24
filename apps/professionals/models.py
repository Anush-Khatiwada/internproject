import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import LocalizedField


class Speciality(models.Model):
    slug = models.SlugField(unique=True)
    name = LocalizedField()

    def __str__(self):
        return self.slug


class Professional(models.Model):
    class Verification(models.TextChoices):
        PENDING = "pending", "Pending"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="professional_profile")
    display_name = models.CharField(max_length=120)
    photo = models.ImageField(upload_to="professionals/", null=True, blank=True)
    headline = LocalizedField()
    bio = LocalizedField()
    specialities = models.ManyToManyField(Speciality, related_name="professionals", blank=True)
    languages = models.JSONField(default=list)          # ["en", "ne"]
    years_experience = models.PositiveSmallIntegerField(default=0)
    session_rate = models.DecimalField(max_digits=8, decimal_places=2, default=0)  # NPR
    offers_free_intro = models.BooleanField(default=False)
    session_types = models.JSONField(default=list)      # ["video", "audio", "chat"]
    license_number = models.CharField(max_length=60, blank=True)
    documents = models.JSONField(default=list, blank=True)  # URLs to credential files
    verification_status = models.CharField(max_length=10, choices=Verification.choices,
                                           default=Verification.PENDING)
    verified_at = models.DateTimeField(null=True, blank=True)
    is_accepting_clients = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        previous_verified_at = self.verified_at
        if self.verification_status == self.Verification.VERIFIED:
            self.verified_at = self.verified_at or timezone.now()
        else:
            self.verified_at = None

        update_fields = kwargs.get("update_fields")
        if update_fields is not None and self.verified_at != previous_verified_at:
            kwargs["update_fields"] = set(update_fields) | {"verified_at"}

        super().save(*args, **kwargs)

    def __str__(self):
        return self.display_name


class Availability(models.Model):
    class Weekday(models.IntegerChoices):
        MON = 0; TUE = 1; WED = 2; THU = 3; FRI = 4; SAT = 5; SUN = 6

    professional = models.ForeignKey(Professional, on_delete=models.CASCADE, related_name="availability")
    day_of_week = models.SmallIntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        unique_together = ("professional", "day_of_week", "start_time")