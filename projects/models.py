import re

from django.conf import settings
from django.db import models
from django.urls import reverse

from core.validators import IMAGE_VALIDATORS, PDF_VALIDATORS, VIDEO_VALIDATORS


class Category(models.Model):
    name = models.CharField("categoría", max_length=80, unique=True)
    icon = models.CharField("ícono Bootstrap", max_length=40, default="bi-lightbulb", help_text="Ej. bi-cpu")

    class Meta:
        ordering = ["name"]
        verbose_name = "categoría"
        verbose_name_plural = "categorías"

    def __str__(self):
        return self.name


class Project(models.Model):
    class Status(models.TextChoices):
        DEVELOPMENT = "desarrollo", "En desarrollo"
        PROTOTYPE = "prototipo", "Prototipo"
        FINISHED = "finalizado", "Finalizado"

    class Visibility(models.TextChoices):
        PUBLIC = "publico", "Público (todos los usuarios)"
        PREMIUM = "premium", "Solo empresas Pro"
        PRIVATE = "privado", "Privado (solo mi equipo)"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_projects", verbose_name="autor")
    title = models.CharField("título", max_length=150)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="projects", verbose_name="categoría")
    status = models.CharField("estado", max_length=12, choices=Status.choices, default=Status.DEVELOPMENT)
    summary = models.CharField("resumen", max_length=300, help_text="Lo que verá cualquiera en el feed (máx. 300 caracteres).")

    # "Qué, para qué y por qué funciona" (RF-11)
    problem = models.TextField("¿Qué es? / problemática", help_text="Qué problema resuelve.")
    objective = models.TextField("¿Para qué? / objetivo")
    justification = models.TextField("¿Por qué funciona? / justificación")
    how_it_works = models.TextField("funcionamiento", blank=True)
    technologies = models.CharField("tecnologías utilizadas", max_length=300, help_text="Separadas por comas: Django, PostgreSQL, Bootstrap")

    # Multimedia (RF-13)
    cover_image = models.ImageField("imagen de portada", upload_to="proyectos/portadas/", blank=True, validators=IMAGE_VALIDATORS)
    video_file = models.FileField("video demo (archivo)", upload_to="proyectos/videos/", blank=True, validators=VIDEO_VALIDATORS)
    video_url = models.URLField("video demo (YouTube)", blank=True)

    # Ficha técnica completa (Premium, RF-25)
    architecture = models.TextField("arquitectura", blank=True)
    technical_requirements = models.TextField("requerimientos técnicos", blank=True)
    impact_metrics = models.TextField("métricas de impacto", blank=True)
    documentation = models.TextField("documentación", blank=True)
    documentation_file = models.FileField("documentación (PDF)", upload_to="proyectos/docs/", blank=True, validators=PDF_VALIDATORS)
    repo_url = models.URLField("repositorio (GitHub / GitLab)", blank=True)
    demo_url = models.URLField("demo en vivo", blank=True)

    # Privacidad controlada por el estudiante (RS-04, RT-23)
    technical_visibility = models.CharField(
        "¿quién ve la ficha técnica y la línea de tiempo?", max_length=10,
        choices=[(Visibility.PUBLIC, Visibility.PUBLIC.label), (Visibility.PREMIUM, Visibility.PREMIUM.label)],
        default=Visibility.PREMIUM,
    )
    links_visibility = models.CharField(
        "¿quién ve el repositorio y la demo?", max_length=10, choices=Visibility.choices, default=Visibility.PREMIUM
    )
    is_published = models.BooleanField("publicado", default=True, help_text="Desmárcalo para guardarlo como borrador.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "proyecto"
        verbose_name_plural = "proyectos"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.pk])

    @property
    def technologies_list(self):
        return [t.strip() for t in self.technologies.split(",") if t.strip()]

    @property
    def accepted_members(self):
        return self.members.filter(status=ProjectMember.Status.ACCEPTED).select_related("student__student_profile")

    @property
    def youtube_embed_url(self):
        if not self.video_url:
            return ""
        m = re.search(r"(?:v=|youtu\.be/|embed/|shorts/)([A-Za-z0-9_-]{11})", self.video_url)
        return f"https://www.youtube-nocookie.com/embed/{m.group(1)}" if m else ""

    @property
    def has_technical_content(self):
        return any([self.architecture, self.technical_requirements, self.impact_metrics, self.documentation, self.documentation_file])


class ProjectImage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField("imagen", upload_to="proyectos/galeria/", validators=IMAGE_VALIDATORS)
    caption = models.CharField("descripción", max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "imagen de proyecto"
        verbose_name_plural = "galería de proyectos"


class ProjectStage(models.Model):
    """Etapa de la línea de tiempo / bitácora del proyecto (RF-26)."""

    class Kind(models.TextChoices):
        IDEATION = "ideacion", "Ideación"
        DESIGN = "diseno", "Diseño"
        DEVELOPMENT = "desarrollo", "Desarrollo"
        TESTING = "pruebas", "Pruebas"
        DEPLOYMENT = "despliegue", "Despliegue"
        OTHER = "otro", "Otro avance"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="stages")
    kind = models.CharField("etapa", max_length=12, choices=Kind.choices)
    title = models.CharField("título", max_length=120)
    description = models.TextField("qué se hizo")
    date = models.DateField("fecha")

    class Meta:
        ordering = ["date", "id"]
        verbose_name = "etapa"
        verbose_name_plural = "línea de tiempo"

    def __str__(self):
        return f"{self.get_kind_display()}: {self.title}"


class ProjectMember(models.Model):
    """Integrante de un proyecto colaborativo (RF-35, RF-36, RS-10)."""

    class Role(models.TextChoices):
        LEADER = "lider", "Líder de proyecto"
        FRONTEND = "frontend", "Frontend"
        BACKEND = "backend", "Backend"
        FULLSTACK = "fullstack", "Full stack"
        DESIGN = "diseno", "Diseño UX/UI"
        DATABASE = "bd", "Base de datos"
        MOBILE = "movil", "Desarrollo móvil"
        HARDWARE = "hardware", "Hardware / IoT"
        DOCS = "documentacion", "Documentación"
        BUSINESS = "negocio", "Negocio / Marketing"
        OTHER = "otro", "Otro"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        ACCEPTED = "accepted", "Aceptada"
        REJECTED = "rejected", "Rechazada"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="members")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField("rol", max_length=15, choices=Role.choices, default=Role.OTHER)
    responsibilities = models.CharField("responsabilidades", max_length=200, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("project", "student")
        ordering = ["created_at"]
        verbose_name = "integrante"
        verbose_name_plural = "integrantes"

    def __str__(self):
        return f"{self.student} en {self.project} ({self.get_role_display()})"


class SavedProject(models.Model):
    company = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_projects")
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="saves")
    note = models.CharField("nota privada", max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("company", "project")
        ordering = ["-created_at"]
        verbose_name = "proyecto guardado"
        verbose_name_plural = "proyectos guardados"


class ProjectView(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="views")
    viewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="project_views")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "visualización"
        verbose_name_plural = "visualizaciones"


class Comment(models.Model):
    """Comentarios y retroalimentación técnica (RF-30)."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies")
    body = models.TextField("comentario", max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "comentario"
        verbose_name_plural = "comentarios"
