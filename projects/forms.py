from django import forms

from accounts.models import Career, Institution, User
from core.forms import BootstrapFormMixin

from .models import Category, Comment, Project, ProjectImage, ProjectMember, ProjectStage


class ProjectForm(BootstrapFormMixin, forms.ModelForm):
    my_role = forms.ChoiceField(label="Tu rol en el proyecto", choices=ProjectMember.Role.choices, initial=ProjectMember.Role.LEADER)

    class Meta:
        model = Project
        fields = [
            "title", "category", "status", "summary", "problem", "objective", "justification", "how_it_works",
            "technologies", "cover_image", "video_url", "video_file",
            "architecture", "technical_requirements", "impact_metrics", "documentation", "documentation_file",
            "repo_url", "demo_url", "technical_visibility", "links_visibility", "is_published",
        ]
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 2, "maxlength": 300}),
            "problem": forms.Textarea(attrs={"rows": 3}),
            "objective": forms.Textarea(attrs={"rows": 3}),
            "justification": forms.Textarea(attrs={"rows": 3}),
            "how_it_works": forms.Textarea(attrs={"rows": 4}),
            "architecture": forms.Textarea(attrs={"rows": 4, "placeholder": "Capas, componentes, diagrama explicado…"}),
            "technical_requirements": forms.Textarea(attrs={"rows": 3}),
            "impact_metrics": forms.Textarea(attrs={"rows": 3, "placeholder": "Ej. Reduce 40% el tiempo de registro…"}),
            "documentation": forms.Textarea(attrs={"rows": 4}),
        }
        help_texts = {
            "video_url": "Pega el enlace de YouTube; se mostrará incrustado.",
            "repo_url": "GitHub o GitLab.",
        }

    def __init__(self, *args, editing=False, **kwargs):
        super().__init__(*args, **kwargs)
        if editing:
            self.fields.pop("my_role")


class ProjectFilterForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(label="Buscar", required=False, widget=forms.TextInput(attrs={"placeholder": "Título, tecnología, palabra clave…"}))
    career = forms.ModelChoiceField(label="Carrera", queryset=Career.objects.filter(active=True), required=False, empty_label="Todas las carreras")
    institution = forms.ModelChoiceField(label="Universidad", queryset=Institution.objects.filter(active=True), required=False, empty_label="Todas las universidades")
    category = forms.ModelChoiceField(label="Categoría", queryset=Category.objects.all(), required=False, empty_label="Todas las categorías")
    status = forms.ChoiceField(label="Estado", required=False, choices=[("", "Cualquier estado")] + list(Project.Status.choices))


class ProjectImageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProjectImage
        fields = ["image", "caption"]


class ProjectStageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProjectStage
        fields = ["kind", "title", "date", "description"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"}), "description": forms.Textarea(attrs={"rows": 3})}


class InviteMemberForm(BootstrapFormMixin, forms.Form):
    email = forms.EmailField(label="Correo institucional del compañero")
    role = forms.ChoiceField(label="Rol", choices=ProjectMember.Role.choices)
    responsibilities = forms.CharField(label="Responsabilidades", max_length=200, required=False)

    def __init__(self, *args, project=None, **kwargs):
        self.project = project
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        student = User.objects.filter(email=email, role=User.Role.STUDENT).first()
        if student is None:
            raise forms.ValidationError("No hay un estudiante registrado con ese correo. Pídele que entre primero a nexo.")
        if self.project and self.project.members.filter(student=student).exists():
            raise forms.ValidationError("Esa persona ya está en el equipo o tiene una invitación pendiente.")
        self.student = student
        return email


class CommentForm(BootstrapFormMixin, forms.ModelForm):
    parent_id = forms.IntegerField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Comment
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 2, "placeholder": "Pregunta técnica o retroalimentación…"})}
        labels = {"body": ""}
