from django.urls import path

from . import views

urlpatterns = [
    path("professionals/", views.ProfessionalDirectoryView.as_view()),
    path("professionals/<uuid:pk>/", views.ProfessionalDetailView.as_view()),
    path("professionals/<uuid:pk>/slots/", views.ProfessionalSlotsView.as_view()),
    path("professionals/apply/", views.ProfessionalApplyView.as_view()),
]