from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.forms import BaseUserCreationForm, UserChangeForm as DjangoUserChangeForm

from .models import OnboardingResponse, User


class AdminUserCreationForm(BaseUserCreationForm):
    class Meta(BaseUserCreationForm.Meta):
        model = User
        fields = ("email", "role", "is_staff", "is_superuser")


class AdminUserChangeForm(DjangoUserChangeForm):
    class Meta(DjangoUserChangeForm.Meta):
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    form = AdminUserChangeForm
    add_form = AdminUserCreationForm
    ordering = ("email",)
    list_display = (
        "email", "first_name", "last_name", "role", "preferred_language",
        "is_onboarded", "is_active", "is_staff",
    )
    list_filter = ("role", "preferred_language", "is_onboarded", "is_active", "is_staff")
    search_fields = ("email", "first_name", "last_name", "phone")
    readonly_fields = ("last_login", "date_joined")
    filter_horizontal = ("groups", "user_permissions")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal information", {
            "fields": ("first_name", "last_name", "phone", "preferred_language"),
        }),
        ("Account", {"fields": ("role", "is_onboarded")}),
        ("Permissions", {
            "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"),
        }),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "role", "is_staff", "is_superuser", "password1", "password2"),
        }),
    )


@admin.register(OnboardingResponse)
class OnboardingResponseAdmin(admin.ModelAdmin):
    list_display = (
        "user", "primary_need", "relationship_status", "budget",
        "preferred_professional_gender", "created_at",
    )
    list_filter = ("primary_need", "relationship_status", "budget", "created_at")
    search_fields = ("user__email", "user__phone", "primary_need")
    readonly_fields = ("created_at", "updated_at")
    autocomplete_fields = ("user",)
