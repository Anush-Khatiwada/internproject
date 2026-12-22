from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id", "user", "booking", "provider", "status", "amount",
        "currency", "created_at",
    )
    list_filter = ("provider", "status", "currency", "created_at")
    search_fields = ("id", "transaction_uuid", "gateway_ref", "user__email", "booking__id")
    autocomplete_fields = ("user", "booking")
    date_hierarchy = "created_at"
    list_select_related = ("user", "booking")
    readonly_fields = ("id", "transaction_uuid", "gateway_response", "paid_at", "created_at")
    fieldsets = (
        ("Payment", {"fields": ("user", "booking", "provider", "status", "amount", "currency")}),
        ("Gateway", {"fields": ("transaction_uuid", "gateway_ref", "gateway_response", "paid_at")}),
        ("Dates", {"fields": ("id", "created_at")}),
    )
