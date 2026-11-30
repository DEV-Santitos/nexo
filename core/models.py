from django.conf import settings
from django.db import models


class SimulatedEmail(models.Model):
    """Correo 'enviado' por la plataforma (bandeja simulada)."""

    to = models.EmailField("para", db_index=True)
    subject = models.CharField("asunto", max_length=255)
    body = models.TextField("contenido")
    html_body = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "correo simulado"
        verbose_name_plural = "correos simulados"

    def __str__(self):
        return f"{self.to} — {self.subject}"


class ActivityLog(models.Model):
    """Bitácora de acciones importantes (RT-24, RS-09)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField("acción", max_length=60, db_index=True)
    detail = models.CharField("detalle", max_length=255, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "registro de actividad"
        verbose_name_plural = "registro de actividad"

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.user} {self.action}"
