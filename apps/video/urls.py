from django.urls import path
from . import views

urlpatterns = [
    path("video/rooms/<uuid:booking_id>/", views.VideoRoomView.as_view()),
    path("video/rooms/<uuid:booking_id>/end/", views.VideoRoomEndView.as_view()),
    path("video/webhooks/zoom/", views.ZoomWebhookView.as_view()),
]