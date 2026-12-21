from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("support-topics", views.SupportTopicViewSet, basename="support-topics")
router.register("exercises", views.ExerciseViewSet, basename="exercises")

urlpatterns = [
    path("", include(router.urls)),
    path("talk-requests/", views.TalkRequestListCreate.as_view()),
    path("exercise-completions/", views.ExerciseCompletionListCreate.as_view()),
]