from django.contrib import admin

from .models import CrisisResource


@admin.register(CrisisResource)
class CrisisResourceAdmin(admin.ModelAdmin):
    list_display = ("name", "region", "phone", "alt_phone", "is_24_7", "priority", "is_active")
    list_filter = ("region", "is_24_7", "is_active")
    search_fields = ("name", "region", "phone", "alt_phone")
    ordering = ("priority",)
