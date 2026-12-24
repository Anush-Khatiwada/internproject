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


class RefreshTokenRotationTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.password = "Strong-test-pass-123!"
        self.user = get_user_model().objects.create_user(
            email="refresh@example.com",
            password=self.password,
        )

    def obtain_tokens(self):
        response = self.client.post(
            "/api/auth/token/",
            {"email": self.user.email, "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        return response.data

    def test_refresh_rotates_token_and_blacklists_the_previous_one(self):
        tokens = self.obtain_tokens()

        response = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.data["refresh"], tokens["refresh"])
        old_refresh_response = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(old_refresh_response.status_code, 401)

    def test_logout_blacklists_refresh_token(self):
        tokens = self.obtain_tokens()

        logout_response = self.client.post(
            "/api/auth/logout/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        refresh_response = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )

        self.assertEqual(logout_response.status_code, 204)
        self.assertEqual(refresh_response.status_code, 401)
