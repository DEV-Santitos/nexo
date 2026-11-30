import re

from django import forms
from django.contrib.auth import authenticate, password_validation

from core.forms import BootstrapFormMixin

from .models import CompanyProfile, Institution, StudentProfile, User

PERSONAL_DOMAINS = {
    "gmail.com", "hotmail.com", "outlook.com", "live.com", "yahoo.com", "yahoo.com.mx",
    "icloud.com", "hotmail.es", "outlook.es", "live.com.mx", "protonmail.com", "aol.com",
}
RFC_REGEX = re.compile(r"^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}$")


class StudentEmailForm(BootstrapFormMixin, forms.Form):
    email = forms.EmailField(
        label="Correo institucional",
        widget=forms.EmailInput(attrs={"placeholder": "matricula@tuuniversidad.edu.mx", "autofocus": True}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        domain = email.rsplit("@", 1)[-1]
        if domain in PERSONAL_DOMAINS:
            raise forms.ValidationError("Los correos personales no se aceptan. Usa el correo que te dio tu universidad.")
        institution = Institution.match_email(email)
        if institution is None:
            raise forms.ValidationError(
                f"El dominio @{domain} no está en la lista de universidades aprobadas. Pide a tu universidad que se registre."
            )
        existing = User.objects.filter(email=email).first()
        if existing and not existing.is_student:
            raise forms.ValidationError("Este correo pertenece a una cuenta de empresa o administrador.")
        if existing and not existing.is_active:
            raise forms.ValidationError("Esta cuenta está desactivada. Contacta al administrador.")
        self.institution = institution
        return email


class CodeForm(BootstrapFormMixin, forms.Form):
    code = forms.CharField(
        label="Código de 6 dígitos", min_length=6, max_length=6,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code", "placeholder": "000000",
                                      "class": "text-center fs-4 letter-spaced", "autofocus": True}),
    )

    def clean_code(self):
        code = self.cleaned_data["code"].strip()
        if not code.isdigit():
            raise forms.ValidationError("El código solo tiene números.")
        return code


class CompanyRegisterForm(BootstrapFormMixin, forms.Form):
    name = forms.CharField(label="Nombre de la empresa o tu nombre", max_length=150)
    kind = forms.ChoiceField(label="Me registro como", choices=CompanyProfile.Kind.choices)
    email = forms.EmailField(label="Correo electrónico", help_text="Corporativo o personal.")
    password1 = forms.CharField(label="Contraseña", widget=forms.PasswordInput, help_text="Mínimo 8 caracteres, no solo números.")
    password2 = forms.CharField(label="Confirmar contraseña", widget=forms.PasswordInput)
    accept_terms = forms.BooleanField(
        label="Acepto los términos de uso y el aviso de privacidad",
        help_text="Consulta los términos en /terminos/ y el aviso en /privacidad/.",
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo.")
        return email

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Las contraseñas no coinciden.")
        if p1:
            try:
                password_validation.validate_password(p1, User(email=data.get("email", "")))
            except forms.ValidationError as e:
                self.add_error("password1", e)
        return data


class CompanyLoginForm(BootstrapFormMixin, forms.Form):
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput)

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        email, password = data.get("email", "").lower(), data.get("password")
        if email and password:
            candidate = User.objects.filter(email=email).first()
            if candidate and candidate.is_student:
                raise forms.ValidationError("Los estudiantes entran con su correo institucional, sin contraseña.")
            self.user = authenticate(self.request, email=email, password=password)
            if self.user is None:
                raise forms.ValidationError("Correo o contraseña incorrectos.")
        return data


class StudentProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ["full_name", "photo", "headline", "career", "term_type", "term", "skills", "bio",
                  "github_url", "linkedin_url", "phone", "graduated"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"graduated": "Si ya egresaste, conservas tu portafolio con la insignia «Egresado»."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ("full_name", "career", "term"):
            self.fields[f].required = True
        self.fields["term"].widget.attrs.update({"min": 1, "max": 12})


class CompanyProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = ["name", "kind", "logo", "sector", "city", "website", "contact_phone", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class CompanyVerificationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = ["rfc", "website", "tax_document"]
        help_texts = {
            "rfc": "12 caracteres (persona moral) o 13 (persona física).",
            "tax_document": "Opcional. PDF de máximo 10 MB.",
        }

    def clean_rfc(self):
        rfc = self.cleaned_data.get("rfc", "").strip().upper()
        if not rfc:
            raise forms.ValidationError("El RFC es obligatorio para solicitar la verificación.")
        if not RFC_REGEX.match(rfc):
            raise forms.ValidationError("El RFC no tiene un formato válido.")
        return rfc
