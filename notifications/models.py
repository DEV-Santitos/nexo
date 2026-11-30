from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        VIEW = "view", "Visualización"
        SAVE = "save", "Guardado"
        COMMENT = "comment", "Comentario"
        MESSAGE = "message", "Mensaje"
        INTERVIEW = "interview", "Entrevista"
        APPLICATION = "application", "Postulación"
        TEAM = "team", "Equipo"
        ACCOUNT = "account", "Cuenta"
        SUBSCRIPTION = "subscription", "Suscripción"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=15, choices=Kind.choices)
    message = models.CharField(max_length=255)
    url = models.CharField(max_length=255, blank=True)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "notificación"
        verbose_name_plural = "notificaciones"

    def __str__(self):
        return self.message

    @property
    def icon(self):
        return {
            "view": "bi-eye", "save": "bi-bookmark-star", "comment": "bi-chat-left-text",
            "message": "bi-envelope", "interview": "bi-calendar-event", "application": "bi-send-check",
            "team": "bi-people", "account": "bi-shield-check", "subscription": "bi-stars",
        }.get(self.kind, "bi-bell")
