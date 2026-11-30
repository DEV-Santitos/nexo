from django import forms
from django.utils import timezone

from core.forms import BootstrapFormMixin

from .models import Interview, Message


class StartConversationForm(BootstrapFormMixin, forms.Form):
    subject = forms.CharField(label="Asunto", max_length=150)
    body = forms.CharField(label="Mensaje", widget=forms.Textarea(attrs={"rows": 5}), max_length=3000)


class MessageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        labels = {"body": ""}
        widgets = {"body": forms.Textarea(attrs={"rows": 2, "placeholder": "Escribe un mensaje…"})}


class InterviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Interview
        fields = ["scheduled_at", "duration_minutes", "mode", "location", "notes"]
        widgets = {
            "scheduled_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {"location": "Dirección o enlace de Meet/Teams/Zoom."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["scheduled_at"].input_formats = ["%Y-%m-%dT%H:%M"]

    def clean_scheduled_at(self):
        value = self.cleaned_data["scheduled_at"]
        if value <= timezone.now():
            raise forms.ValidationError("Elige una fecha futura.")
        return value


class InterviewReplyForm(BootstrapFormMixin, forms.Form):
    action = forms.ChoiceField(choices=[("accept", "Confirmar"), ("decline", "Rechazar")], widget=forms.HiddenInput)
    reply = forms.CharField(label="Mensaje (opcional)", max_length=255, required=False)
