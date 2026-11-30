from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """Contacto directo empresa ↔ estudiante (RF-28)."""

    company = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="company_conversations")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_conversations")
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.SET_NULL, related_name="conversations")
    subject = models.CharField("asunto", max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "conversación"
        verbose_name_plural = "conversaciones"

    def __str__(self):
        return self.subject

    def other(self, user):
        return self.student if user == self.company else self.company

    def unread_for(self, user):
        return self.messages.filter(read=False).exclude(sender=user).count()


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField("mensaje", max_length=3000)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "mensaje"
        verbose_name_plural = "mensajes"


class Interview(models.Model):
    """Solicitud de entrevista (RF-29)."""

    class Mode(models.TextChoices):
        VIDEO = "video", "Videollamada"
        ONSITE = "presencial", "Presencial"
        PHONE = "telefono", "Llamada telefónica"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente de respuesta"
        ACCEPTED = "accepted", "Confirmada"
        DECLINED = "declined", "Rechazada"
        CANCELLED = "cancelled", "Cancelada"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="interviews")
    scheduled_at = models.DateTimeField("fecha y hora")
    duration_minutes = models.PositiveSmallIntegerField("duración (min)", default=30)
    mode = models.CharField("modalidad", max_length=12, choices=Mode.choices, default=Mode.VIDEO)
    location = models.CharField("lugar o enlace", max_length=255, blank=True)
    notes = models.TextField("notas", blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    student_reply = models.CharField("respuesta del estudiante", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_at"]
        verbose_name = "entrevista"
        verbose_name_plural = "entrevistas"
