from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "nexo. — Administración"
admin.site.site_title = "nexo. admin"
admin.site.index_title = "Gestión de la plataforma"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("cuenta/", include("accounts.urls")),
    path("proyectos/", include("projects.urls")),
    path("retos/", include("challenges.urls")),
    path("planes/", include("subscriptions.urls")),
    path("mensajes/", include("messaging.urls")),
    path("notificaciones/", include("notifications.urls")),
    path("api/", include("api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
