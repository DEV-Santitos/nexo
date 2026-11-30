import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone

from core.validators import IMAGE_VALIDATORS, PDF_VALIDATORS


class UserManager(BaseUserManager):
    """El correo es el identificador del usuario (no hay 'username')."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("El correo es obligatorio")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra)
        if password:
            user.set_password(password)
        else:
            # Los estudiantes entran con correo institucional + código, sin contraseña.
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.ADMIN)
        extra.setdefault("email_verified", True)
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Estudiante"
        COMPANY = "company", "Empresa / Reclutador / Inversionista"
        ADMIN = "admin", "Administrador"

    username = None
    email = models.EmailField("correo electrónico", unique=True)
    role = models.CharField("rol", max_length=10, choices=Role.choices, default=Role.STUDENT)
    email_verified = models.BooleanField("correo verificado", default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.email

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_company(self):
        return self.role == self.Role.COMPANY

    @property
    def display_name(self):
        if self.is_student and hasattr(self, "student_profile"):
            return self.student_profile.full_name or self.email
        if self.is_company and hasattr(self, "company_profile"):
            return self.company_profile.name or self.email
        return self.get_full_name() or self.email


class Institution(models.Model):
    """Lista blanca de universidades y su dominio de correo institucional."""

    name = models.CharField("nombre", max_length=150)
    short_name = models.CharField("siglas", max_length=30, blank=True)
    domain = models.CharField(
        "dominio de correo", max_length=100, unique=True,
        help_text="Ej. utectulancingo.edu.mx (sin @). También acepta subdominios.",
    )
    active = models.BooleanField("activa", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "institución"
        verbose_name_plural = "instituciones (lista blanca)"

    def __str__(self):
        return self.short_name or self.name

    @classmethod
    def match_email(cls, email):
        """Devuelve la institución cuyo dominio coincide con el correo, o None."""
        if not email or "@" not in email:
            return None
        domain = email.rsplit("@", 1)[1].lower().strip()
        for inst in cls.objects.filter(active=True):
            d = inst.domain.lower().lstrip("@").strip()
            if domain == d or domain.endswith("." + d):
                return inst
        return None


class Career(models.Model):
    name = models.CharField("carrera", max_length=150, unique=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "carrera"
        verbose_name_plural = "carreras"

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    class TermType(models.TextChoices):
        CUATRIMESTRE = "cuatrimestre", "Cuatrimestre"
        SEMESTRE = "semestre", "Semestre"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_profile")
    full_name = models.CharField("nombre completo", max_length=150, blank=True)
    photo = models.ImageField("foto de perfil", upload_to="perfiles/", blank=True, validators=IMAGE_VALIDATORS)
    institution = models.ForeignKey(Institution, on_delete=models.PROTECT, related_name="students", verbose_name="universidad")
    career = models.ForeignKey(Career, on_delete=models.SET_NULL, null=True, blank=True, related_name="students", verbose_name="carrera")
    term_type = models.CharField("tipo de periodo", max_length=15, choices=TermType.choices, default=TermType.CUATRIMESTRE)
    term = models.PositiveSmallIntegerField("cuatrimestre / semestre", null=True, blank=True)
    headline = models.CharField("titular", max_length=120, blank=True, help_text="Ej. Desarrollador backend | Python y Django")
    bio = models.TextField("acerca de mí", blank=True)
    skills = models.CharField("habilidades técnicas", max_length=300, blank=True, help_text="Separadas por comas: Python, Django, SQL")
    phone = models.CharField("teléfono (privado)", max_length=20, blank=True, help_text="No es público. Solo se comparte en una conversación que tú respondas.")
    github_url = models.URLField("GitHub", blank=True)
    linkedin_url = models.URLField("LinkedIn", blank=True)
    verified_at = models.DateTimeField("verificado el", null=True, blank=True)
    graduated = models.BooleanField("egresado", default=False)

    class Meta:
        verbose_name = "perfil de estudiante"
        verbose_name_plural = "perfiles de estudiantes"

    def __str__(self):
        return self.full_name or self.user.email

    @property
    def is_verified(self):
        return self.verified_at is not None

    @property
    def needs_revalidation(self):
        if self.graduated or not self.verified_at:
            return False
        days = settings.NEXO["REVALIDATION_DAYS"]
        return timezone.now() - self.verified_at > timedelta(days=days)

    @property
    def revalidation_due(self):
        if not self.verified_at:
            return None
        return self.verified_at + timedelta(days=settings.NEXO["REVALIDATION_DAYS"])

    @property
    def skills_list(self):
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    @property
    def is_complete(self):
        return bool(self.full_name and self.career_id and self.term)

    @property
    def badge(self):
        if self.graduated:
            return "Egresado"
        return "Estudiante Verificado" if self.is_verified else "Sin verificar"


class CompanyProfile(models.Model):
    class Verification(models.TextChoices):
        UNVERIFIED = "unverified", "Sin verificar"
        PENDING = "pending", "En revisión"
        VERIFIED = "verified", "Empresa Verificada"
        REJECTED = "rejected", "Rechazada"

    class Kind(models.TextChoices):
        COMPANY = "empresa", "Empresa"
        RECRUITER = "reclutador", "Reclutador"
        INVESTOR = "inversionista", "Inversionista"
        BUSINESS = "negocio", "Negocio local"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="company_profile")
    name = models.CharField("nombre comercial", max_length=150)
    kind = models.CharField("tipo", max_length=15, choices=Kind.choices, default=Kind.COMPANY)
    sector = models.CharField("giro / sector", max_length=100, blank=True)
    description = models.TextField("descripción", blank=True)
    logo = models.ImageField("logo", upload_to="logos/", blank=True, validators=IMAGE_VALIDATORS)
    website = models.URLField("sitio web", blank=True)
    contact_phone = models.CharField("teléfono de contacto", max_length=20, blank=True)
    city = models.CharField("ciudad", max_length=80, blank=True)
    rfc = models.CharField("RFC", max_length=13, blank=True)
    tax_document = models.FileField(
        "Constancia de Situación Fiscal (PDF)", upload_to="constancias/", blank=True, validators=PDF_VALIDATORS
    )
    verification_status = models.CharField(
        "verificación", max_length=12, choices=Verification.choices, default=Verification.UNVERIFIED
    )
    verification_note = models.CharField("nota de revisión", max_length=255, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "perfil de empresa"
        verbose_name_plural = "perfiles de empresas"

    def __str__(self):
        return self.name

    @property
    def is_verified(self):
        return self.verification_status == self.Verification.VERIFIED


class EmailCode(models.Model):
    """Código de 6 dígitos enviado por correo (simulado) para entrar o verificar."""

    class Purpose(models.TextChoices):
        STUDENT_LOGIN = "student_login", "Acceso de estudiante"
        COMPANY_VERIFY = "company_verify", "Verificación de correo de empresa"

    email = models.EmailField(db_index=True)
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "código de verificación"
        verbose_name_plural = "códigos de verificación"

    def __str__(self):
        return f"{self.email} ({self.get_purpose_display()})"

    @classmethod
    def issue(cls, email, purpose):
        email = email.lower()
        cls.objects.filter(email=email, purpose=purpose, used=False).update(used=True)
        code = f"{secrets.randbelow(1_000_000):06d}"
        return cls.objects.create(email=email, purpose=purpose, code=code)

    @property
    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=settings.NEXO["CODE_MINUTES"])

    @classmethod
    def verify(cls, email, purpose, code):
        """Valida el código. Devuelve (ok, mensaje_error)."""
        obj = cls.objects.filter(email=email.lower(), purpose=purpose, used=False).first()
        if obj is None:
            return False, "No hay un código pendiente. Solicita uno nuevo."
        if obj.is_expired:
            obj.used = True
            obj.save(update_fields=["used"])
            return False, "El código expiró. Solicita uno nuevo."
        if obj.attempts >= settings.NEXO["CODE_MAX_ATTEMPTS"]:
            obj.used = True
            obj.save(update_fields=["used"])
            return False, "Demasiados intentos. Solicita un código nuevo."
        if not secrets.compare_digest(obj.code, (code or "").strip()):
            obj.attempts += 1
            obj.save(update_fields=["attempts"])
            return False, "El código no es correcto."
        obj.used = True
        obj.save(update_fields=["used"])
        return True, ""
