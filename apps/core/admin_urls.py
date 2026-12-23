from django.urls import path
from rest_framework.routers import SimpleRouter

from . import admin_api as api

router = SimpleRouter()
router.register("admin/content/topics", api.TopicViewSet, basename="admin-topics")
router.register("admin/content/exercises", api.ExerciseViewSet, basename="admin-exercises")
router.register("admin/content/crisis", api.CrisisViewSet, basename="admin-crisis")

urlpatterns = [
    path("admin/users/", api.UserListView.as_view()),
    path("admin/users/<uuid:pk>/", api.UserDetailView.as_view()),
    path("admin/talk-requests/", api.TalkListView.as_view()),
    path("admin/talk-requests/<int:pk>/match/", api.TalkMatchView.as_view()),
    *router.urls,
]
