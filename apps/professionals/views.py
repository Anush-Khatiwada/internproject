from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Professional
from .serializers import (ProfessionalApplySerializer, ProfessionalDetailSerializer,
                          ProfessionalListSerializer)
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
        if search := self.request.query_params.get("search", "").strip():
            qs = qs.filter(
                Q(display_name__icontains=search)
                | Q(headline__en__icontains=search)
                | Q(headline__ne__icontains=search)
                | Q(specialities__name__en__icontains=search)
                | Q(specialities__name__ne__icontains=search)
            )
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

    def get(self, request, *args, **kwargs):
        application = Professional.objects.filter(user=request.user).only("verification_status").first()
        return Response({
            "verification_status": application.verification_status if application else None,
        })