from django.urls import path

from . import views

app_name = "challenges"

urlpatterns = [
    path("", views.board, name="board"),
    path("nuevo/", views.create, name="create"),
    path("mis-retos/", views.mine, name="mine"),
    path("mis-postulaciones/", views.my_applications, name="my_applications"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/editar/", views.edit, name="edit"),
    path("<int:pk>/estado/", views.toggle_status, name="toggle_status"),
    path("<int:pk>/postulaciones/", views.applications, name="applications"),
    path("<int:pk>/postularme/", views.apply, name="apply"),
]
