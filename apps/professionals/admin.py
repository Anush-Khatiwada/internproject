from django.contrib import admin
from django.utils import timezone

from .models import Availability, Professional, Speciality


class AvailabilityInline(admin.TabularInline):
    model = Availability
    extra = 0


@admin.register(Speciality)
class SpecialityAdmin(admin.ModelAdmin):
    list_display = ("slug", "name")
    search_fields = ("slug",)
    ordering = ("slug",)


@admin.register(Professional)
class ProfessionalAdmin(admin.ModelAdmin):
    list_display = (
        "display_name", "user", "verification_status", "is_accepting_clients",
        "session_rate", "years_experience", "created_at",
    )
    list_filter = ("verification_status", "is_accepting_clients", "offers_free_intro")
    search_fields = ("display_name", "user__email", "license_number")
    autocomplete_fields = ("user",)
    filter_horizontal = ("specialities",)
    inlines = (AvailabilityInline,)
    readonly_fields = ("created_at",)
    fieldsets = (
        ("Profile", {"fields": ("user", "display_name", "photo", "headline", "bio")}),
        ("Professional details", {
            "fields": (
                "specialities", "languages", "years_experience", "session_rate",
                "offers_free_intro", "session_types", "license_number", "documents",
            ),
        }),
        ("Verification and availability", {
            "fields": (
                "verification_status", "verified_at", "is_accepting_clients", "created_at",
            ),
        }),
    )

    def save_model(self, request, obj, form, change):
        if obj.verification_status == Professional.Verification.VERIFIED:
            obj.verified_at = obj.verified_at or timezone.now()
        else:
            obj.verified_at = None
        super().save_model(request, obj, form, change)

        user = obj.user
        if user.role == user.Role.ADMIN:
            return
        role = (
            user.Role.PROFESSIONAL
            if obj.verification_status == Professional.Verification.VERIFIED
            else user.Role.USER
        )
        if user.role != role:
            user.role = role
            user.save(update_fields=["role"])


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ("professional", "day_of_week", "start_time", "end_time")
    list_filter = ("day_of_week",)
    search_fields = ("professional__display_name", "professional__user__email")
    autocomplete_fields = ("professional",)
