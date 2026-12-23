from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdminRole, IsProfessional

from .models import Professional, Speciality
from .serializers import (ProfessionalApplySerializer, ProfessionalDetailSerializer,
                          ProfessionalListSerializer, ApplicationSerializer,
                          MyProfileSerializer, SpecialitySerializer)
from .services import available_slots


class ProfessionalDirectoryView(generics.ListAPIView):
    """Public, verified-only directory. Filters: ?speciality=slug&language=en&search=name"""
    serializer_class = ProfessionalListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = (Professional.objects
              .filter(verification_status=Professional.Verification.VERIFIED, is_accepting_clients=True)
              .prefetch_related("specialities"))
        if spec := self.request.query_params.get("speciality"):
            qs = qs.filter(specialities__slug=spec)
        if lang := self.request.query_params.get("language"):
            qs = qs.filter(id__in=[p.id for p in qs if lang in (p.languages or [])])
        return qs.distinct()


class ProfessionalDetailView(generics.RetrieveAPIView):
    queryset = Professional.objects.filter(verification_status=Professional.Verification.VERIFIED)
    serializer_class = ProfessionalDetailSerializer
    permission_classes = [AllowAny]


class ProfessionalSlotsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        professional = get_object_or_404(
            Professional, pk=pk, verification_status=Professional.Verification.VERIFIED
        )
        date = parse_date(request.query_params.get("date", ""))
        if date is None:
            return Response({"detail": "Use ?date=YYYY-MM-DD"}, status=400)
        return Response({"date": date, "slots": available_slots(professional, date)})


class ProfessionalApplyView(generics.CreateAPIView):
    """Professionals apply; admin verifies in Django admin (verification_status → verified)."""
    serializer_class = ProfessionalApplySerializer


class SpecialityListView(generics.ListAPIView):
    queryset = Speciality.objects.order_by("slug")
    serializer_class = SpecialitySerializer
    permission_classes = [AllowAny]
    pagination_class = None


class MyProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = MyProfileSerializer
    permission_classes = [IsProfessional]
    http_method_names = ["get", "patch", "options"]

    def get_object(self):
        return get_object_or_404(Professional, user=self.request.user)


class ApplicationListView(generics.ListAPIView):
    serializer_class = ApplicationSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        return (Professional.objects.filter(verification_status=Professional.Verification.PENDING)
                .select_related("user").prefetch_related("specialities").order_by("created_at"))


class ApplicationReviewView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        professional = get_object_or_404(Professional, pk=pk)
        decision = request.data.get("decision")
        if decision not in (Professional.Verification.VERIFIED, Professional.Verification.REJECTED):
            return Response({"detail": "decision must be 'verified' or 'rejected'."}, status=400)
        professional.verification_status = decision
        professional.verified_at = timezone.now() if decision == "verified" else None
        professional.save(update_fields=["verification_status", "verified_at"])
        return Response(ApplicationSerializer(professional).data)
