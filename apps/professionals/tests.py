from datetime import time, timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Availability, Professional, Speciality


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


class ProfessionalApplyTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="applicant@example.com",
            password="test-pass",
        )
        self.client.force_authenticate(user=self.user)
        self.speciality = Speciality.objects.create(
            slug="anxiety",
            name={"en": "Anxiety"},
        )

    def test_application_saves_professional_specialities(self):
        response = self.client.post(
            "/api/professionals/apply/",
            {
                "display_name": "Test Counsellor",
                "headline": {"en": "Counsellor"},
                "bio": {"en": "Support for anxiety"},
                "specialities": [self.speciality.pk],
                "languages": ["en"],
                "years_experience": 2,
                "license_number": "TEST-123",
                "session_rate": "1500.00",
                "session_types": ["video"],
                "offers_free_intro": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        professional = Professional.objects.get(user=self.user)
        self.assertEqual(
            list(professional.specialities.all()),
            [self.speciality],
        )
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.PROFESSIONAL)
