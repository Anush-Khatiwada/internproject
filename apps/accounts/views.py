from django.shortcuts import render

from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.core.throttles import LoginRateThrottle, RegistrationRateThrottle, TokenRefreshRateThrottle
from .models import OnboardingResponse, User
from .onboarding_questions import ONBOARDING_QUESTIONS
from .serializers import LogoutSerializer, OnboardingSerializer, RegisterSerializer, UserSerializer

# Maps onboarding answers → app sections the frontend should show
RECOMMENDATIONS = {
    "relationship": ["support-topics:relationship", "exercises", "professionals:directory"],
    "just_talk": ["talk-requests:create", "support-topics:just_talk", "professionals:directory"],
    "stress": ["support-topics:self_help", "exercises", "professionals:directory"],
    "low_mood": ["support-topics:self_help", "journal", "professionals:directory"],
    "crisis": ["crisis:resources", "professionals:directory"],
    "not_sure": ["support-topics:all", "professionals:directory"],
}


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    throttle_classes = [RegistrationRateThrottle]


class LoginView(TokenObtainPairView):
    throttle_classes = [LoginRateThrottle]


class RefreshTokenView(TokenRefreshView):
    throttle_classes = [TokenRefreshRateThrottle]


class LogoutView(generics.GenericAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = LogoutSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh = serializer.validated_data.get("refresh")
        if refresh:
            try:
                RefreshToken(refresh).blacklist()
            except TokenError:
                return Response(status=204)
        return Response(status=204)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class OnboardingQuestionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"questions": ONBOARDING_QUESTIONS})


class OnboardingView(generics.RetrieveUpdateAPIView):
    serializer_class = OnboardingSerializer

    def get_object(self):
        obj, _ = OnboardingResponse.objects.get_or_create(user=self.request.user)
        return obj

    def _with_recommendations(self, data, instance):
        data["recommended_sections"] = RECOMMENDATIONS.get(
            instance.primary_need, RECOMMENDATIONS["not_sure"]
        )
        return data

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return Response(self._with_recommendations(self.get_serializer(instance).data, instance))

    def update(self, request, *args, **kwargs):
        kwargs.setdefault("partial", True)
        response = super().update(request, *args, **kwargs)
        return Response(self._with_recommendations(response.data, self.get_object()))