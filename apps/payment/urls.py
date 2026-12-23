from django.urls import path
from . import views

urlpatterns = [
    path("payments/initiate/", views.PaymentInitiateView.as_view()),
    path("payments/esewa/callback/", views.EsewaCallbackView.as_view()),
    path("payments/esewa/failure/", views.EsewaFailureCallbackView.as_view()),
    path("payments/khalti/callback/", views.KhaltiCallbackView.as_view()),
    path("payments/<uuid:pk>/", views.PaymentStatusView.as_view()),
]
