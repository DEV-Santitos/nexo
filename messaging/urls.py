from django.urls import path

from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.inbox, name="inbox"),
    path("contactar/<int:student_id>/", views.start, name="start"),
    path("<int:pk>/", views.conversation, name="conversation"),
    path("<int:pk>/entrevista/", views.interview_create, name="interview_create"),
    path("entrevistas/", views.interviews, name="interviews"),
    path("entrevistas/<int:pk>/responder/", views.interview_reply, name="interview_reply"),
    path("entrevistas/<int:pk>/cancelar/", views.interview_cancel, name="interview_cancel"),
]
