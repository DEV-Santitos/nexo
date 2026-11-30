from django import forms
from django.utils import timezone

from accounts.models import User
from core.forms import BootstrapFormMixin
from projects.models import Project

from .models import Application, Challenge


class ChallengeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Challenge
        fields = ["title", "modality", "description", "objectives", "skills_required", "team_size", "deadline"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Ej. Necesitamos un sistema de inventario para nuestra tienda…"}),
            "objectives": forms.Textarea(attrs={"rows": 3}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_deadline(self):
        deadline = self.cleaned_data["deadline"]
        if deadline < timezone.localdate():
            raise forms.ValidationError("La fecha límite no puede estar en el pasado.")
        return deadline

    def clean_team_size(self):
        size = self.cleaned_data["team_size"]
        if not 1 <= size <= 10:
            raise forms.ValidationError("El equipo debe ser de 1 a 10 personas.")
        return size


class ChallengeFilterForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(required=False, label="Buscar", widget=forms.TextInput(attrs={"placeholder": "Palabra clave o habilidad…"}))
    modality = forms.ChoiceField(required=False, label="Modalidad", choices=[("", "Todas las modalidades")] + list(Challenge.Modality.choices))


class ApplicationForm(BootstrapFormMixin, forms.ModelForm):
    team_emails = forms.CharField(
        label="Correos institucionales de tu equipo (opcional)", required=False,
        help_text="Separados por comas. Deben tener cuenta en nexo.",
        widget=forms.TextInput(attrs={"placeholder": "companero1@utectulancingo.edu.mx, companero2@…"}),
    )

    class Meta:
        model = Application
        fields = ["proposal", "related_project"]
        widgets = {"proposal": forms.Textarea(attrs={"rows": 5, "placeholder": "¿Cómo lo resolverían? ¿Qué tecnologías usarían? ¿En cuánto tiempo?"})}

    def __init__(self, *args, student=None, challenge=None, **kwargs):
        self.student = student
        self.challenge = challenge
        super().__init__(*args, **kwargs)
        self.fields["related_project"].queryset = Project.objects.filter(
            members__student=student, members__status="accepted"
        ).distinct()
        self.fields["related_project"].empty_label = "Ninguno"

    def clean_team_emails(self):
        raw = self.cleaned_data.get("team_emails", "")
        emails = {e.strip().lower() for e in raw.replace(";", ",").split(",") if e.strip()}
        emails.discard(self.student.email)
        users = list(User.objects.filter(email__in=emails, role=User.Role.STUDENT))
        missing = emails - {u.email for u in users}
        if missing:
            raise forms.ValidationError("Estos correos no tienen cuenta de estudiante: " + ", ".join(sorted(missing)))
        if self.challenge and len(users) + 1 > self.challenge.team_size:
            raise forms.ValidationError(f"El reto acepta equipos de máximo {self.challenge.team_size} personas.")
        self.team_users = users
        return raw


class ReviewForm(BootstrapFormMixin, forms.Form):
    application = forms.IntegerField(widget=forms.HiddenInput)
    action = forms.ChoiceField(choices=[("accept", "Aceptar"), ("reject", "No seleccionar")], widget=forms.HiddenInput)
    note = forms.CharField(required=False, max_length=255, label="Mensaje para el equipo")
