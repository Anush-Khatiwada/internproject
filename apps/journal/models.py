from django.db import models

# Create your models here.
from cryptography.fernet import Fernet
from django.conf import settings



class EncryptedTextField(models.TextField):
    """Transparently encrypts content at rest using Fernet (key from settings)."""

    def _fernet(self):
        return Fernet(str(settings.FIELD_ENCRYPTION_KEY).encode())

    def get_prep_value(self, value):
        if value in (None, ""):
            return value
        return self._fernet().encrypt(str(value).encode()).decode()

    def from_db_value(self, value, expression, connection):
        if value in (None, ""):
            return value
        try:
            return self._fernet().decrypt(value.encode()).decode()
        except Exception:
            return value  # e.g. pre-encryption rows


class JournalEntry(models.Model):
    class Mood(models.TextChoices):
        GREAT = "great", ""; GOOD = "good", ""; OKAY = "okay", ""
        LOW = "low", ""; BAD = "bad", ""; AWFUL = "awful", ""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="journal_entries")
    title = models.CharField(max_length=200, blank=True)
    content = EncryptedTextField()
    mood = models.CharField(max_length=10, choices=Mood.choices, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]