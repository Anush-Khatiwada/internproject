from django.shortcuts import render

# Create your views here.
from rest_framework import generics
from rest_framework.permissions import AllowAny

from apps.core.throttles import CrisisResourceRateThrottle

from .models import CrisisResource
from .serializers import CrisisResourceSerializer


class CrisisResourceListView(generics.ListAPIView):
    """Public: no auth required so it works even for someone in crisis without an account."""
    queryset = CrisisResource.objects.filter(is_active=True)
    serializer_class = CrisisResourceSerializer
    permission_classes = [AllowAny]
    throttle_classes = [CrisisResourceRateThrottle]
    pagination_class = None