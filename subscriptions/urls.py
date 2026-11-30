from django.urls import path

from . import views

app_name = "subscriptions"

urlpatterns = [
    path("", views.plans, name="plans"),
    path("mi-suscripcion/", views.mine, name="mine"),
    path("cancelar/", views.cancel, name="cancel"),
    path("reactivar/", views.reactivate, name="reactivate"),
    path("pagar/<slug:slug>/", views.checkout, name="checkout"),
    path("recibo/<str:reference>/", views.success, name="success"),
]
