from datetime import time, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Availability, Professional


class ProfessionalIntegerIdTests(APITestCase):
    def setUp(self):
        user = User.objects.create_user(email="professional@example.com", password="test-pass")
        self.professional = Professional.objects.create(
            user=user,
            display_name="Test Professional",
            headline={"en": "Counsellor"},
            bio={"en": "Test profile"},
            verification_status=Professional.Verification.VERIFIED,
        )

    def test_detail_and_slots_accept_integer_id(self):
        future_date = timezone.localdate() + timedelta(days=2)
        Availability.objects.create(
            professional=self.professional,
            day_of_week=future_date.weekday(),
            start_time=time(10),
            end_time=time(12),
        )

        detail_response = self.client.get(f"/api/professionals/{self.professional.pk}/")
        slots_response = self.client.get(
            f"/api/professionals/{self.professional.pk}/slots/",
            {"date": future_date.isoformat()},
        )

        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.data["id"], self.professional.pk)
        self.assertEqual(slots_response.status_code, 200)
        self.assertTrue(slots_response.data["slots"])
