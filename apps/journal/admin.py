from django.contrib import admin

from .models import JournalEntry


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "mood", "created_at", "updated_at")
    list_filter = ("mood", "created_at")
    search_fields = ("user__email", "title")
    autocomplete_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Entry", {"fields": ("user", "title", "mood", "content")}),
        ("Dates", {"fields": ("created_at", "updated_at")}),
    )
