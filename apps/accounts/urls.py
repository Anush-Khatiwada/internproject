from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view()),
    path("auth/token/", TokenObtainPairView.as_view()),        # {"email": "...", "password": "..."}
    path("auth/token/refresh/", TokenRefreshView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    path("onboarding/questions/", views.OnboardingQuestionsView.as_view()),
    path("onboarding/", views.OnboardingView.as_view()),
]