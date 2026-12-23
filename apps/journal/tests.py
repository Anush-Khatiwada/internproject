from cryptography.fernet import Fernet, InvalidToken
from django.contrib import admin
from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import JournalEntry


@override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
class JournalEntryAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="journal@example.com", password="test-pass")
        self.client.force_authenticate(user=self.user)

    def test_create_list_update_and_delete_entry(self):
        response = self.client.post(
            "/api/journal/",
            {"title": "A good day", "content": "I felt supported.", "mood": "good"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        entry_id = response.data["id"]
        self.assertEqual(response.data["content"], "I felt supported.")

        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT content FROM {JournalEntry._meta.db_table} WHERE id = %s",
                [entry_id],
            )
            stored_content = cursor.fetchone()[0]
        self.assertNotEqual(stored_content, "I felt supported.")
        self.assertTrue(stored_content.startswith("gAAAA"))

        list_response = self.client.get("/api/journal/")
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(list_response.data["results"][0]["content"], "I felt supported.")

        update_response = self.client.patch(
            f"/api/journal/{entry_id}/",
            {"title": "An even better day", "content": "I felt understood.", "mood": "great"},
            format="json",
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.data["content"], "I felt understood.")

        delete_response = self.client.delete(f"/api/journal/{entry_id}/")
        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(
            self.client.get(f"/api/journal/{entry_id}/").status_code,
            404,
        )

    def test_journal_entries_are_not_registered_in_admin(self):
        self.assertNotIn(JournalEntry, admin.site._registry)

    def test_entry_is_private_to_its_owner(self):
        other_user = User.objects.create_user(email="other@example.com", password="test-pass")
        entry = JournalEntry.objects.create(
            user=other_user,
            title="Private",
            content="Only for the other user.",
            mood="okay",
        )

        self.assertEqual(self.client.get("/api/journal/").data["results"], [])
        self.assertEqual(self.client.get(f"/api/journal/{entry.pk}/").status_code, 404)

    def test_missing_encryption_key_fails_clearly(self):
        with override_settings(FIELD_ENCRYPTION_KEY=""):
            with self.assertRaises(ImproperlyConfigured):
                JournalEntry.objects.create(
                    user=self.user,
                    content="This must be encrypted.",
                )

    def test_wrong_encryption_key_does_not_return_ciphertext(self):
        entry = JournalEntry.objects.create(
            user=self.user,
            content="This is private.",
        )

        with override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode()):
            with self.assertRaises(InvalidToken):
                JournalEntry.objects.get(pk=entry.pk)
