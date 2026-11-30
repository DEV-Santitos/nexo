import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone


class Plan(models.Model):
    class Interval(models.TextChoices):
        MONTHLY = "monthly", "Mensual"
        YEARLY = "yearly", "Anual"

    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)
    interval = models.CharField(max_length=10, choices=Interval.choices)
    price = models.DecimalField("precio (MXN)", max_digits=8, decimal_places=2)
    description = models.CharField(max_length=200, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["price"]
        verbose_name = "plan"
        verbose_name_plural = "planes"

    def __str__(self):
        return f"{self.name} (${self.price} MXN)"

    @property
    def duration_days(self):
        return 365 if self.interval == self.Interval.YEARLY else 30


class Subscription(models.Model):
    """Suscripción Pro de una empresa. El cobro es SIMULADO (no hay pasarela real)."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Activa"
        CANCELLED = "cancelled", "Cancelada (sin renovación)"
        EXPIRED = "expired", "Vencida"

    company = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "suscripción"
        verbose_name_plural = "suscripciones"

    def __str__(self):
        return f"{self.company} — {self.plan.name} ({self.get_status_display()})"

    @property
    def is_current(self):
        """Activa o cancelada pero aún dentro del periodo pagado."""
        return self.status in (self.Status.ACTIVE, self.Status.CANCELLED) and self.end_date >= timezone.now()

    @property
    def days_left(self):
        return max((self.end_date - timezone.now()).days, 0)


class Payment(models.Model):
    """Pago SIMULADO. No se guardan datos bancarios (RS-06)."""

    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    reference = models.CharField(max_length=30, unique=True)
    concept = models.CharField(max_length=60, default="Suscripción")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "pago (simulado)"
        verbose_name_plural = "pagos (simulados)"

    @staticmethod
    def new_reference():
        return "SIM-" + secrets.token_hex(5).upper()
