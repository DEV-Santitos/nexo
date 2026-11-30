from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Challenge(models.Model):
    """Reto empresarial / de Integradora publicado por una empresa (RF-31)."""

    class Modality(models.TextChoices):
        INTEGRADORA = "integradora", "Integradora"
        ESTADIA = "estadia", "Estadía"
        PRACTICAS = "practicas", "Prácticas profesionales"
        FREELANCE = "freelance", "Freelance"
        EMPLEO = "empleo", "Empleo"

    class Status(models.TextChoices):
        OPEN = "open", "Abierto"
        CLOSED = "closed", "Cerrado"

    company = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="challenges")
    title = models.CharField("título", max_length=150)
    description = models.TextField("descripción del problema")
    objectives = models.TextField("objetivos / entregables esperados")
    skills_required = models.CharField("habilidades requeridas", max_length=300, help_text="Separadas por comas")
    modality = models.CharField("modalidad", max_length=12, choices=Modality.choices)
    team_size = models.PositiveSmallIntegerField("tamaño máximo del equipo", default=4)
    deadline = models.DateField("fecha límite de postulación")
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OPEN)
    is_free = models.BooleanField("publicado con el reto gratuito", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "reto"
        verbose_name_plural = "retos"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("challenges:detail", args=[self.pk])

    @property
    def skills_list(self):
        return [s.strip() for s in self.skills_required.split(",") if s.strip()]

    @property
    def is_accepting(self):
        return self.status == self.Status.OPEN and self.deadline >= timezone.localdate()


class Application(models.Model):
    """Postulación de un estudiante o equipo a un reto (RF-33, RF-34)."""

    class Status(models.TextChoices):
        PENDING = "pending", "En revisión"
        ACCEPTED = "accepted", "Aceptada"
        REJECTED = "rejected", "No seleccionada"

    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="applications")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications")
    team = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="team_applications", verbose_name="equipo")
    proposal = models.TextField("propuesta de solución")
    related_project = models.ForeignKey(
        "projects.Project", null=True, blank=True, on_delete=models.SET_NULL, verbose_name="proyecto relacionado (opcional)"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    company_note = models.CharField("mensaje de la empresa", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("challenge", "student")
        ordering = ["-created_at"]
        verbose_name = "postulación"
        verbose_name_plural = "postulaciones"

    def __str__(self):
        return f"{self.student} → {self.challenge}"
