from django.contrib import admin

from .models import Booking, CounsellingSession


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id", "user", "professional", "start", "end",
        "session_type", "status", "amount",
    )
    list_filter = ("status", "session_type", "start")
    search_fields = ("id", "user__email", "professional__display_name")
    autocomplete_fields = ("user", "professional")
    date_hierarchy = "start"
    list_select_related = ("user", "professional")
    readonly_fields = ("id", "created_at", "updated_at")
    fieldsets = (
        ("Participants", {"fields": ("user", "professional")}),
        ("Session", {"fields": ("start", "end", "session_type", "status", "notes")}),
        ("Payment", {"fields": ("amount",)}),
        ("Dates", {"fields": ("id", "created_at", "updated_at")}),
    )


@admin.register(CounsellingSession)
class CounsellingSessionAdmin(admin.ModelAdmin):
    list_display = ("booking", "started_at", "ended_at", "meeting_url")
    search_fields = ("booking__id", "booking__user__email", "meeting_url")
    autocomplete_fields = ("booking",)
    readonly_fields = ("started_at", "ended_at")
