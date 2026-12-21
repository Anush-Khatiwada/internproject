from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import JournalEntryViewSet

router = DefaultRouter()
router.register("journal", JournalEntryViewSet, basename="journal")
urlpatterns = [path("", include(router.urls))]