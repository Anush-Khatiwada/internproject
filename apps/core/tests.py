from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.journal.models import JournalEntry


class AdminTrailingSlashTests(TestCase):
    def test_admin_path_without_trailing_slash_redirects(self):
        response = self.client.get("/admin", follow=False)

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/admin/")


class AdminApiTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.admin = users.create_user(email="a@example.com", password="x", role="admin")
        self.user = users.create_user(email="u@example.com", password="x")
        self.client = APIClient()

    def test_admin_only(self):
        self.client.force_authenticate(self.user)
        for path in ("users", "talk-requests", "content/topics", "content/exercises", "content/crisis"):
            self.assertEqual(self.client.get(f"/api/admin/{path}/").status_code, 403, path)

    def test_deactivate_user_but_not_admin(self):
        self.client.force_authenticate(self.admin)
        url = "/api/admin/users/{}/"
        self.assertEqual(self.client.patch(url.format(self.user.pk), {"is_active": False}, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url.format(self.admin.pk), {"is_active": False}, format="json").status_code, 404)

    def test_content_needs_english_text(self):
        self.client.force_authenticate(self.admin)
        data = {"section": "self_help", "title": {"en": "T"}, "body": {"ne": "x"}}
        self.assertEqual(self.client.post("/api/admin/content/topics/", data, format="json").status_code, 400)
        data["body"] = {"en": "B"}
        self.assertEqual(self.client.post("/api/admin/content/topics/", data, format="json").status_code, 201)

    def test_journal_is_not_in_django_admin(self):
        self.assertNotIn(JournalEntry, admin.site._registry)
