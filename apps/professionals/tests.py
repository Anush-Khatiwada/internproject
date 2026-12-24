from datetime import time, timedelta

from django.contrib import admin
from django.test import RequestFactory
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .admin import ProfessionalAdmin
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

    def test_directory_search_matches_name_and_speciality(self):
        speciality = Speciality.objects.create(
            slug="anxiety",
            name={"en": "Anxiety"},
        )
        self.professional.specialities.add(speciality)

        name_response = self.client.get("/api/professionals/", {"search": "test professional"})
        speciality_response = self.client.get("/api/professionals/", {"search": "anxiety"})

        self.assertEqual(
            [p["id"] for p in name_response.data["results"]],
            [self.professional.pk],
        )
        self.assertEqual(
            [p["id"] for p in speciality_response.data["results"]],
            [self.professional.pk],
        )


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

    def test_verification_timestamp_is_saved_with_update_fields(self):
        professional = Professional.objects.create(
            user=self.user,
            display_name="Test Counsellor",
            headline={"en": "Counsellor"},
            bio={"en": "Test profile"},
        )

        professional.verification_status = Professional.Verification.VERIFIED
        professional.save(update_fields=["verification_status"])
        professional.refresh_from_db()

        self.assertIsNotNone(professional.verified_at)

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
        self.assertEqual(self.user.role, User.Role.USER)
        self.assertEqual(professional.verification_status, Professional.Verification.PENDING)

        status_response = self.client.get("/api/professionals/apply/")
        self.assertEqual(status_response.data["verification_status"], Professional.Verification.PENDING)

        duplicate_response = self.client.post(
            "/api/professionals/apply/",
            {
                "display_name": "Duplicate Application",
                "headline": {"en": "Counsellor"},
                "bio": {"en": "Duplicate"},
                "specialities": [],
                "languages": ["en"],
                "years_experience": 1,
                "license_number": "TEST-456",
                "session_rate": "1500.00",
                "session_types": ["video"],
                "offers_free_intro": False,
            },
            format="json",
        )
        self.assertEqual(duplicate_response.status_code, 400)

    def test_admin_approval_promotes_user_and_rejection_demotes_them(self):
        professional = Professional.objects.create(
            user=self.user,
            display_name="Test Counsellor",
            headline={"en": "Counsellor"},
            bio={"en": "Test profile"},
        )
        model_admin = ProfessionalAdmin(Professional, admin.site)
        request = RequestFactory().post("/admin/apps/professionals/professional/")

        professional.verification_status = Professional.Verification.VERIFIED
        model_admin.save_model(request, professional, None, change=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.PROFESSIONAL)
        self.assertIsNotNone(professional.verified_at)

        professional.verification_status = Professional.Verification.REJECTED
        model_admin.save_model(request, professional, None, change=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.USER)
        self.assertIsNone(professional.verified_at)

    def test_admin_applying_and_verifying_keeps_admin_role(self):
        admin_user = User.objects.create_user(
            email="admin-applicant@example.com",
            password="test-pass",
            role=User.Role.ADMIN,
        )
        self.client.force_authenticate(user=admin_user)
        response = self.client.post(
            "/api/professionals/apply/",
            {
                "display_name": "Admin Counsellor",
                "headline": {"en": "Counsellor"},
                "bio": {"en": "Test profile"},
                "specialities": [],
                "languages": ["en"],
                "years_experience": 2,
                "license_number": "ADMIN-123",
                "session_rate": "1500.00",
                "session_types": ["video"],
                "offers_free_intro": False,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)

        professional = Professional.objects.get(user=admin_user)
        professional.verification_status = Professional.Verification.VERIFIED
        model_admin = ProfessionalAdmin(Professional, admin.site)
        request = RequestFactory().post("/admin/apps/professionals/professional/")
        model_admin.save_model(request, professional, None, change=True)

        admin_user.refresh_from_db()
        professional.refresh_from_db()
        self.assertEqual(admin_user.role, User.Role.ADMIN)
        self.assertIsNotNone(professional.verified_at)
