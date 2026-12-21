from django.urls import path
from .views import CrisisResourceListView

urlpatterns = [path("crisis/resources/", CrisisResourceListView.as_view())]