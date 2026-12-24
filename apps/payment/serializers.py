from rest_framework import serializers
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    booking_status = serializers.CharField(source="booking.status", read_only=True)

    class Meta:
        model = Payment
        fields = ("id", "booking", "provider", "amount", "currency", "status",
                  "transaction_uuid", "paid_at", "booking_status",
                  # Own-payment detail: lets the UI say "no money was charged"
                  # only when the gateway actually confirmed it.
                  "gateway_response")
