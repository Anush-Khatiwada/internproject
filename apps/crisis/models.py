from django.db import models

# Create your models here.
from apps.core.models import LocalizedField


class CrisisResource(models.Model):
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    alt_phone = models.CharField(max_length=30, blank=True)
    description = LocalizedField()
    region = models.CharField(max_length=80, blank=True)
    is_24_7 = models.BooleanField(default=True)
    priority = models.PositiveSmallIntegerField(default=10)  # lower = shown first
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["priority"]