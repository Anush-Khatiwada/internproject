from django.db import models

# Create your models here.
import uuid

from django.conf import settings
from django.db import models

from apps.booking.models import Booking


class Payment(models.Model):
    class Provider(models.TextChoices):
        ESEWA = "esewa", "eSewa"
        KHALTI = "khalti", "Khalti"

    class Status(models.TextChoices):
        INITIATED = "initiated", ""
        COMPLETED = "completed", ""
        FAILED = "failed", ""
        REFUNDED = "refunded", ""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments")
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="payments")
    provider = models.CharField(max_length=10, choices=Provider.choices)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    currency = models.CharField(max_length=3, default="NPR")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.INITIATED)
    transaction_uuid = models.UUIDField(default=uuid.uuid4, unique=True)
    gateway_ref = models.CharField(max_length=100, blank=True)   # Khalti pidx / eSewa ref
    gateway_response = models.JSONField(default=dict, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)