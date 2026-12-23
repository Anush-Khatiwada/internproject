
from django.contrib import admin
from django.urls import path,include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.core.admin_urls")),
    path("api/", include("apps.content.urls")),
    path("api/", include("apps.professionals.urls")),
    path("api/", include("apps.booking.urls")),
    path("api/", include("apps.journal.urls")),
    path("api/", include("apps.crisis.urls")),
    path("api/", include("apps.payment.urls")),
    path("api/", include("apps.video.urls")),
    path("api/schema/", SpectacularAPIView.as_view()),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
