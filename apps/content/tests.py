from cryptography.fernet import Fernet
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import TalkRequest


class TalkRequestThrottleTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="client@example.com",
            password="test-pass",
        )
        self.client.force_authenticate(user=self.user)

    def test_talk_request_creation_is_throttled_per_user(self):
        responses = [
            self.client.post("/api/talk-requests/", {}, format="json")
            for _ in range(6)
        ]

        self.assertEqual(responses[-1].status_code, 429)


@override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode())
class TalkRequestMessageEncryptionTests(TestCase):
    def test_talk_request_messages_are_encrypted_at_rest(self):
        user = User.objects.create_user(email="client@example.com", password="test-pass")
        message = "Private request details."
        talk_request = TalkRequest.objects.create(user=user, message=message)

        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT message FROM {TalkRequest._meta.db_table} WHERE id = %s",
                [talk_request.pk],
            )
            stored_message = cursor.fetchone()[0]

        self.assertTrue(stored_message.startswith("gAAAA"))
        self.assertEqual(TalkRequest.objects.get(pk=talk_request.pk).message, message)
