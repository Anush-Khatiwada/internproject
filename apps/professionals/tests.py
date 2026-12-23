from apps.professionals.models import Professional, Speciality
from django.contrib.auth import get_user_model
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


class ProfileAndReviewApiTests(APITestCase):
    def setUp(self):
        users = get_user_model().objects
        self.admin = users.create_user(email="a@example.com", password="x", role="admin")
        self.pro = users.create_user(email="p@example.com", password="x", role="professional")
        self.spec = Speciality.objects.create(slug="stress", name={"en": "Stress"})
        self.profile = Professional.objects.create(
            user=self.pro, display_name="Test", headline={"en": "h"}, bio={"en": "b"})

    def test_only_admin_can_review(self):
        url = f"/api/admin/professionals/{self.profile.pk}/review/"
        self.client.force_authenticate(self.pro)
        self.assertEqual(self.client.post(url, {"decision": "verified"}).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/professionals/").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/admin/professionals/").data["count"], 1)
        self.assertEqual(self.client.post(url, {"decision": "verified"}).status_code, 200)
        self.profile.refresh_from_db()
        self.assertIsNotNone(self.profile.verified_at)

    def test_profile_update_cannot_self_verify_or_overlap_hours(self):
        self.client.force_authenticate(self.pro)
        url = "/api/professionals/me/"
        hours = [{"day_of_week": 0, "start_time": "09:00", "end_time": "12:00"}]
        ok = self.client.patch(url, {"availability": hours, "verification_status": "verified"}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data["verification_status"], "pending")
        bad = hours + [{"day_of_week": 0, "start_time": "11:00", "end_time": "13:00"}]
        self.assertEqual(self.client.patch(url, {"availability": bad}, format="json").status_code, 400)
        self.assertEqual(self.profile.availability.count(), 1)

    def test_existing_professional_cannot_apply_again(self):
        self.client.force_authenticate(self.pro)
        data = {"display_name": "x", "headline": {"en": "h"}, "bio": {"en": "b"},
                "specialities": [self.spec.pk]}
        response = self.client.post("/api/professionals/apply/", data, format="json")
        self.assertEqual(response.status_code, 400)

    def test_credential_edit_returns_listing_to_review(self):
        self.profile.verification_status = "verified"
        self.profile.save()
        self.client.force_authenticate(self.pro)
        url = "/api/professionals/me/"
        same = self.client.patch(url, {"headline": {"en": "h"}, "session_rate": "900"}, format="json")
        self.assertEqual(same.data["verification_status"], "verified")
        edited = self.client.patch(url, {"years_experience": 9}, format="json")
        self.assertEqual(edited.data["verification_status"], "pending")
