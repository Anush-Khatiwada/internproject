from django.test import TestCase

# Create your tests here.
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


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
