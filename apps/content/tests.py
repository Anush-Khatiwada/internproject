from django.core.cache import cache
from rest_framework.test import APITestCase

from apps.accounts.models import User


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
