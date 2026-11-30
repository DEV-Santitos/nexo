from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("inicio/", views.dashboard, name="dashboard"),
    path("terminos/", TemplateView.as_view(template_name="core/terms.html"), name="terms"),
    path("privacidad/", TemplateView.as_view(template_name="core/privacy.html"), name="privacy"),
    path("correo-simulado/", views.simulated_inbox, name="inbox"),
    path("panel/", views.admin_panel, name="admin_panel"),
    path("panel/actividad/", views.activity, name="activity"),
    path("panel/empresas/<int:pk>/revisar/", views.review_company, name="review_company"),
]
