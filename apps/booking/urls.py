from django.urls import path

from . import views

urlpatterns = [
    path("bookings/", views.MyBookingsView.as_view()),
    path("bookings/professional/", views.ProfessionalBookingsView.as_view()),
    path("bookings/<uuid:pk>/cancel/", views.BookingCancelView.as_view()),
    path("counselling/<uuid:booking_id>/", views.CounsellingSessionView.as_view()),
    path("bookings/create/", views.BookingCreateView.as_view()),
]