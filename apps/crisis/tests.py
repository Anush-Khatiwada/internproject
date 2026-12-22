from django.core.cache import cache
from rest_framework.test import APITestCase


class CrisisResourceThrottleTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_public_crisis_resources_are_throttled_per_ip(self):
        responses = [
            self.client.get("/api/crisis/resources/")
            for _ in range(61)
        ]

        self.assertEqual(responses[-1].status_code, 429)
