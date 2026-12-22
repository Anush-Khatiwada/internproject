from rest_framework import generics, viewsets
from rest_framework.permissions import AllowAny

from apps.core.throttles import TalkRequestRateThrottle

from .models import Exercise, ExerciseCompletion, SupportTopic, TalkRequest
from .serializers import (ExerciseCompletionSerializer, ExerciseSerializer,
                          SupportTopicSerializer, TalkRequestSerializer)


class SupportTopicViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SupportTopic.objects.filter(is_active=True)
    serializer_class = SupportTopicSerializer
    permission_classes = [AllowAny]
    filterset_fields = ["section"]


class ExerciseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Exercise.objects.filter(is_active=True)
    serializer_class = ExerciseSerializer
    permission_classes = [AllowAny]
    filterset_fields = ["category"]


class TalkRequestListCreate(generics.ListCreateAPIView):
    serializer_class = TalkRequestSerializer

    def get_throttles(self):
        if self.request.method == "POST":
            return [TalkRequestRateThrottle()]
        return super().get_throttles()

    def get_queryset(self):
        return TalkRequest.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ExerciseCompletionListCreate(generics.ListCreateAPIView):
    serializer_class = ExerciseCompletionSerializer

    def get_queryset(self):
        return ExerciseCompletion.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)