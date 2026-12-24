from django.urls import path

from . import views

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view()),
    path("auth/token/", views.LoginView.as_view()),        # {"email": "...", "password": "..."}
    path("auth/token/refresh/", views.RefreshTokenView.as_view()),
    path("auth/logout/", views.LogoutView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    path("onboarding/questions/", views.OnboardingQuestionsView.as_view()),
    path("onboarding/", views.OnboardingView.as_view()),
]