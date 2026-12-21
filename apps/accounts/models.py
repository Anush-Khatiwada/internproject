import uuid

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True, role="admin")
        return self.create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        USER = "user", "User"
        PROFESSIONAL = "professional", "Professional"
        ADMIN = "admin", "Admin"

    class Language(models.TextChoices):
        ENGLISH = "en", "English"
        NEPALI = "ne", "Nepali"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=16, blank=True)  # e.g. +97798XXXXXXXX
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)
    preferred_language = models.CharField(max_length=2, choices=Language.choices, default=Language.ENGLISH)
    is_onboarded = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    def __str__(self):
        return self.email


class OnboardingResponse(models.Model):
    class PrimaryNeed(models.TextChoices):
        RELATIONSHIP = "relationship", "Relationship support"
        JUST_TALK = "just_talk", "I just want to talk to someone"
        STRESS = "stress", "Stress or anxiety"
        LOW_MOOD = "low_mood", "Feeling low or sad"
        CRISIS = "crisis", "I need urgent help"
        NOT_SURE = "not_sure", "I am not sure yet"

    class RelationshipStatus(models.TextChoices):
        SINGLE = "single", ""
        IN_RELATIONSHIP = "in_relationship", ""
        MARRIED = "married", ""
        SEPARATED = "separated", ""
        DIVORCED = "divorced", ""
        COMPLICATED = "complicated", ""

    class Budget(models.TextChoices):
        FREE = "free", ""
        LOW_COST = "low_cost", ""
        ANY = "any", ""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="onboarding")
    primary_need = models.CharField(max_length=20, choices=PrimaryNeed.choices)
    relationship_status = models.CharField(max_length=20, choices=RelationshipStatus.choices, blank=True)
    concerns = models.JSONField(default=list, blank=True)
    preferred_professional_gender = models.CharField(max_length=10, blank=True)  # any/male/female
    budget = models.CharField(max_length=10, choices=Budget.choices, default=Budget.ANY)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)