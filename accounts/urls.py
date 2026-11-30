from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

app_name = "accounts"

urlpatterns = [
    path("entrar/", views.choose_login, name="choose_login"),
    # Estudiantes (correo institucional + código)
    path("estudiante/", views.student_start, name="student_start"),
    path("estudiante/codigo/", views.student_code, name="student_code"),
    path("estudiante/revalidar/", views.revalidate, name="revalidate"),
    # Empresas
    path("empresa/registro/", views.company_register, name="company_register"),
    path("empresa/entrar/", views.company_login, name="company_login"),
    path("empresa/confirmar-correo/", views.company_verify, name="company_verify"),
    path("empresa/verificacion/", views.company_verification, name="company_verification"),
    path("salir/", views.logout_view, name="logout"),
    # Perfiles
    path("perfil/editar/", views.profile_edit, name="profile_edit"),
    path("estudiantes/<int:pk>/", views.student_public, name="student_public"),
    path("empresas/<int:pk>/", views.company_public, name="company_public"),
    # Recuperación de contraseña (solo cuentas con contraseña = empresas)
    path("recuperar/", auth_views.PasswordResetView.as_view(
        template_name="accounts/password_reset_form.html",
        email_template_name="accounts/emails/password_reset_email.txt",
        subject_template_name="accounts/emails/password_reset_subject.txt",
        success_url=reverse_lazy("accounts:password_reset_done"),
    ), name="password_reset"),
    path("recuperar/enviado/", auth_views.PasswordResetDoneView.as_view(
        template_name="accounts/password_reset_done.html"), name="password_reset_done"),
    path("recuperar/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="accounts/password_reset_confirm.html",
        success_url=reverse_lazy("accounts:password_reset_complete"),
    ), name="password_reset_confirm"),
    path("recuperar/listo/", auth_views.PasswordResetCompleteView.as_view(
        template_name="accounts/password_reset_complete.html"), name="password_reset_complete"),
]
