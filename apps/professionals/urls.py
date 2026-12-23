from django.urls import path

from . import views

urlpatterns = [
    path("specialities/", views.SpecialityListView.as_view()),
    path("professionals/me/", views.MyProfileView.as_view()),
    path("admin/professionals/", views.ApplicationListView.as_view()),
    path("admin/professionals/<int:pk>/review/", views.ApplicationReviewView.as_view()),
    path("professionals/", views.ProfessionalDirectoryView.as_view()),
    path("professionals/<int:pk>/", views.ProfessionalDetailView.as_view()),
    path("professionals/<int:pk>/slots/", views.ProfessionalSlotsView.as_view()),
    path("professionals/apply/", views.ProfessionalApplyView.as_view()),
]