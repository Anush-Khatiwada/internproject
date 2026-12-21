from rest_framework import serializers
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ("id", "booking", "provider", "amount", "currency", "status",
                  "transaction_uuid", "paid_at")