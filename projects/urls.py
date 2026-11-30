from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("", views.feed, name="feed"),
    path("nuevo/", views.create, name="create"),
    path("mis-proyectos/", views.mine, name="mine"),
    path("guardados/", views.saved, name="saved"),
    path("invitaciones/", views.invitations, name="invitations"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/editar/", views.edit, name="edit"),
    path("<int:pk>/eliminar/", views.delete, name="delete"),
    path("<int:pk>/galeria/", views.gallery, name="gallery"),
    path("<int:pk>/linea-de-tiempo/", views.stages, name="stages"),
    path("<int:pk>/equipo/", views.team, name="team"),
    path("<int:pk>/guardar/", views.toggle_save, name="toggle_save"),
    path("<int:pk>/comentar/", views.comment, name="comment"),
    path("comentarios/<int:pk>/eliminar/", views.comment_delete, name="comment_delete"),
]
