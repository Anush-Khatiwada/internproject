from django.contrib import admin

from .models import Exercise, ExerciseCompletion, SupportTopic, TalkRequest


@admin.register(SupportTopic)
class SupportTopicAdmin(admin.ModelAdmin):
    list_display = ("title", "section", "order", "is_active")
    list_filter = ("section", "is_active")
    search_fields = ("section",)
    ordering = ("order",)


@admin.register(TalkRequest)
class TalkRequestAdmin(admin.ModelAdmin):
    list_display = (
        "user", "status", "preferred_language", "matched_professional", "created_at",
    )
    list_filter = ("status", "preferred_language", "created_at")
    search_fields = ("user__email", "matched_professional__display_name")
    autocomplete_fields = ("user", "matched_professional")
    readonly_fields = ("created_at",)


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "duration_minutes", "order", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("category",)
    ordering = ("order",)


@admin.register(ExerciseCompletion)
class ExerciseCompletionAdmin(admin.ModelAdmin):
    list_display = ("user", "exercise", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__email", "exercise__category")
    autocomplete_fields = ("user", "exercise")
    readonly_fields = ("created_at",)
