from django.test import TestCase

# Create your tests here.
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase


class UserAdminTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin_user = user_model.objects.create_superuser(
            email="admin@example.com",
            password="Admin-test-pass-123!",
        )
        self.client.force_login(self.admin_user)

    def test_admin_can_create_email_user_without_username(self):
        response = self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "email": "new-user@example.com",
                "role": "user",
                "password1": "Strong-test-pass-123!",
                "password2": "Strong-test-pass-123!",
                "_save": "Save",
            },
        )

        self.assertEqual(response.status_code, 302)
        created_user = get_user_model().objects.get(email="new-user@example.com")
        self.assertTrue(created_user.check_password("Strong-test-pass-123!"))


class AuthenticationThrottleTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_login_is_throttled_after_five_attempts_per_minute(self):
        responses = [
            self.client.post(
                "/api/auth/token/",
                {"email": "unknown@example.com", "password": "incorrect"},
                format="json",
            )
            for _ in range(6)
        ]

        self.assertEqual(responses[-1].status_code, 429)

    def test_registration_is_throttled_after_five_attempts_per_hour(self):
        responses = [
            self.client.post("/api/auth/register/", {}, format="json")
            for _ in range(6)
        ]

        self.assertEqual(responses[-1].status_code, 429)
