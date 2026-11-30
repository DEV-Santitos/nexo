from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.decorators import company_required, member_required, student_required
from core.utils import log_activity
from notifications.utils import notify

from . import permissions as perms
from .forms import CommentForm, InviteMemberForm, ProjectFilterForm, ProjectForm, ProjectImageForm, ProjectStageForm
from .models import Comment, Project, ProjectImage, ProjectMember, ProjectStage, ProjectView, SavedProject


def _team_users(project, exclude=None):
    users = {project.owner}
    users.update(m.student for m in project.members.filter(status=ProjectMember.Status.ACCEPTED).select_related("student"))
    if exclude is not None:
        users.discard(exclude)
    return users


def _get_owned(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not perms.can_edit(request.user, project):
        return None
    return project


# ---------------------------------------------------------------------------
# Feed y búsqueda (RF-16, RF-17, RF-18)
# ---------------------------------------------------------------------------

@member_required
def feed(request):
    form = ProjectFilterForm(request.GET or None)
    qs = (
        Project.objects.filter(is_published=True)
        .select_related("category", "owner__student_profile__institution", "owner__student_profile__career")
        .annotate(n_saves=Count("saves", distinct=True))
        .order_by("-created_at")
    )
    if form.is_valid():
        d = form.cleaned_data
        if d.get("q"):
            q = d["q"]
            qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(technologies__icontains=q)
                           | Q(problem__icontains=q) | Q(category__name__icontains=q))
        if d.get("career"):
            qs = qs.filter(owner__student_profile__career=d["career"])
        if d.get("institution"):
            qs = qs.filter(owner__student_profile__institution=d["institution"])
        if d.get("category"):
            qs = qs.filter(category=d["category"])
        if d.get("status"):
            qs = qs.filter(status=d["status"])
    page = Paginator(qs, settings.NEXO["PAGE_SIZE"]).get_page(request.GET.get("page"))
    saved_ids = set()
    if request.user.is_company:
        saved_ids = set(request.user.saved_projects.values_list("project_id", flat=True))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "projects/feed.html", {
        "form": form, "page": page, "saved_ids": saved_ids, "querystring": params.urlencode(),
        "total": qs.count(),
    })


@member_required
def detail(request, pk):
    project = get_object_or_404(
        Project.objects.select_related("category", "owner__student_profile__institution", "owner__student_profile__career"), pk=pk
    )
    user = request.user
    if not perms.can_view(user, project):
        messages.error(request, "Este proyecto no está publicado.")
        return redirect("projects:feed")

    # Registro de visualización + notificación (RF-20). Máximo una por empresa al día.
    if user.is_company and not perms.is_team(user, project):
        today = timezone.localdate()
        if not ProjectView.objects.filter(project=project, viewer=user, created_at__date=today).exists():
            ProjectView.objects.create(project=project, viewer=user)
            for member in _team_users(project):
                notify(member, "view", f"{user.display_name} vio tu proyecto «{project.title}».", project.get_absolute_url())

    can_tech = perms.can_see_technical(user, project)
    comments = []
    if can_tech:
        comments = project.comments.filter(parent__isnull=True).select_related("author").prefetch_related("replies__author")
    context = {
        "project": project,
        "members": project.accepted_members,
        "images": project.images.all(),
        "stages": project.stages.all() if can_tech else [],
        "can_tech": can_tech,
        "can_links": perms.can_see_links(user, project),
        "can_comment": perms.can_comment(user, project),
        "can_edit": perms.can_edit(user, project),
        "is_team": perms.is_team(user, project),
        "is_saved": user.is_company and SavedProject.objects.filter(company=user, project=project).exists(),
        "comments": comments,
        "comment_form": CommentForm(),
        "views_count": project.views.count(),
        "saves_count": project.saves.count(),
    }
    return render(request, "projects/detail.html", context)


# ---------------------------------------------------------------------------
# CRUD de proyectos (RF-10 a RF-15)
# ---------------------------------------------------------------------------

@student_required
def create(request):
    form = ProjectForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            ProjectMember.objects.create(
                project=project, student=request.user, role=form.cleaned_data["my_role"], status=ProjectMember.Status.ACCEPTED
            )
        log_activity(request, "proyecto_creado", project.title)
        messages.success(request, "¡Proyecto publicado! Ahora agrega fotos, la línea de tiempo y a tu equipo.")
        return redirect("projects:detail", pk=project.pk)
    return render(request, "projects/form.html", {"form": form, "creating": True})


@student_required
def edit(request, pk):
    project = _get_owned(request, pk)
    if project is None:
        messages.error(request, "Solo el autor puede editar el proyecto.")
        return redirect("projects:detail", pk=pk)
    form = ProjectForm(request.POST or None, request.FILES or None, instance=project, editing=True)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_activity(request, "proyecto_editado", project.title)
        messages.success(request, "Cambios guardados.")
        return redirect("projects:detail", pk=project.pk)
    return render(request, "projects/form.html", {"form": form, "project": project, "creating": False})


@student_required
def delete(request, pk):
    project = _get_owned(request, pk)
    if project is None:
        messages.error(request, "Solo el autor puede eliminar el proyecto.")
        return redirect("projects:detail", pk=pk)
    if request.method == "POST":
        title = project.title
        project.delete()
        log_activity(request, "proyecto_eliminado", title)
        messages.success(request, f"Eliminaste «{title}».")
        return redirect("projects:mine")
    return render(request, "projects/confirm_delete.html", {"project": project})


@student_required
def mine(request):
    projects = (
        Project.objects.filter(members__student=request.user, members__status=ProjectMember.Status.ACCEPTED)
        .select_related("category")
        .annotate(n_views=Count("views", distinct=True), n_saves=Count("saves", distinct=True), n_comments=Count("comments", distinct=True))
        .distinct()
    )
    return render(request, "projects/mine.html", {"projects": projects})


# ---------------------------------------------------------------------------
# Galería, línea de tiempo y equipo
# ---------------------------------------------------------------------------

@student_required
def gallery(request, pk):
    project = _get_owned(request, pk)
    if project is None:
        return redirect("projects:detail", pk=pk)
    max_images = settings.NEXO["MAX_GALLERY_IMAGES"]
    form = ProjectImageForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if "delete" in request.POST:
            ProjectImage.objects.filter(project=project, pk=request.POST.get("delete")).delete()
            messages.info(request, "Imagen eliminada.")
            return redirect("projects:gallery", pk=pk)
        if project.images.count() >= max_images:
            messages.error(request, f"Máximo {max_images} imágenes por proyecto.")
        elif form.is_valid():
            img = form.save(commit=False)
            img.project = project
            img.save()
            messages.success(request, "Imagen agregada.")
            return redirect("projects:gallery", pk=pk)
    return render(request, "projects/gallery.html", {"project": project, "form": form, "max_images": max_images})


@student_required
def stages(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not perms.is_team(request.user, project):
        messages.error(request, "Solo el equipo del proyecto puede editar la línea de tiempo.")
        return redirect("projects:detail", pk=pk)
    form = ProjectStageForm(request.POST or None, initial={"date": timezone.localdate()})
    if request.method == "POST":
        if "delete" in request.POST:
            ProjectStage.objects.filter(project=project, pk=request.POST.get("delete")).delete()
            messages.info(request, "Etapa eliminada.")
            return redirect("projects:stages", pk=pk)
        if form.is_valid():
            stage = form.save(commit=False)
            stage.project = project
            stage.save()
            messages.success(request, "Etapa agregada a la línea de tiempo.")
            return redirect("projects:stages", pk=pk)
    return render(request, "projects/stages.html", {"project": project, "form": form, "stages": project.stages.all()})


@student_required
def team(request, pk):
    project = _get_owned(request, pk)
    if project is None:
        messages.error(request, "Solo el autor puede administrar el equipo.")
        return redirect("projects:detail", pk=pk)
    form = InviteMemberForm(request.POST or None, project=project)
    if request.method == "POST":
        if "remove" in request.POST:
            member = project.members.filter(pk=request.POST.get("remove")).exclude(student=project.owner).first()
            if member:
                member.delete()
                messages.info(request, "Integrante quitado del proyecto.")
            return redirect("projects:team", pk=pk)
        if form.is_valid():
            ProjectMember.objects.create(
                project=project, student=form.student, role=form.cleaned_data["role"],
                responsibilities=form.cleaned_data["responsibilities"],
            )
            notify(form.student, "team", f"{request.user.display_name} te invitó al proyecto «{project.title}».", reverse("projects:invitations"))
            messages.success(request, "Invitación enviada. Aparecerá en el equipo cuando la acepte.")
            return redirect("projects:team", pk=pk)
    return render(request, "projects/team.html", {"project": project, "form": form, "members": project.members.select_related("student__student_profile")})


@student_required
def invitations(request):
    if request.method == "POST":
        member = get_object_or_404(ProjectMember, pk=request.POST.get("membership"), student=request.user, status=ProjectMember.Status.PENDING)
        accept = request.POST.get("action") == "accept"
        member.status = ProjectMember.Status.ACCEPTED if accept else ProjectMember.Status.REJECTED
        member.save(update_fields=["status"])
        verb = "aceptó" if accept else "rechazó"
        notify(member.project.owner, "team", f"{request.user.display_name} {verb} unirse a «{member.project.title}».", member.project.get_absolute_url())
        log_activity(request, "invitacion_" + ("aceptada" if accept else "rechazada"), member.project.title)
        messages.success(request, "¡Ya formas parte del proyecto!" if accept else "Invitación rechazada.")
        return redirect("projects:invitations")
    pending = request.user.memberships.filter(status=ProjectMember.Status.PENDING).select_related("project__owner")
    return render(request, "projects/invitations.html", {"pending": pending})


# ---------------------------------------------------------------------------
# Guardar para después (RF-19, RF-21)
# ---------------------------------------------------------------------------

@company_required
@require_POST
def toggle_save(request, pk):
    project = get_object_or_404(Project, pk=pk, is_published=True)
    saved = SavedProject.objects.filter(company=request.user, project=project).first()
    if saved:
        saved.delete()
        messages.info(request, "Quitado de tu lista de seguimiento.")
    else:
        SavedProject.objects.create(company=request.user, project=project)
        for member in _team_users(project):
            notify(member, "save", f"{request.user.display_name} guardó «{project.title}» en su lista de seguimiento.", project.get_absolute_url())
        messages.success(request, "Guardado en tu lista de seguimiento.")
    nxt = request.POST.get("next", "")
    if nxt.startswith("/") and not nxt.startswith("//"):
        return redirect(nxt)
    return redirect("projects:detail", pk=pk)


@company_required
def saved(request):
    items = request.user.saved_projects.select_related("project__category", "project__owner__student_profile__institution")
    return render(request, "projects/saved.html", {"items": items, "saved_ids": {i.project_id for i in items}})


# ---------------------------------------------------------------------------
# Comentarios y retroalimentación técnica (RF-30)
# ---------------------------------------------------------------------------

@member_required
@require_POST
def comment(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not perms.can_comment(request.user, project):
        messages.error(request, "Los comentarios técnicos son para empresas Pro y el equipo del proyecto.")
        return redirect("projects:detail", pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        obj = form.save(commit=False)
        obj.project = project
        obj.author = request.user
        parent_id = form.cleaned_data.get("parent_id")
        if parent_id:
            obj.parent = Comment.objects.filter(pk=parent_id, project=project, parent__isnull=True).first()
        obj.save()
        url = project.get_absolute_url() + "#comentarios"
        recipients = _team_users(project, exclude=request.user)
        if obj.parent and obj.parent.author != request.user:
            recipients.add(obj.parent.author)
        for r in recipients:
            notify(r, "comment", f"{request.user.display_name} comentó en «{project.title}».", url)
        messages.success(request, "Comentario publicado.")
    else:
        messages.error(request, "Escribe un comentario.")
    return redirect(reverse("projects:detail", args=[pk]) + "#comentarios")


@member_required
@require_POST
def comment_delete(request, pk):
    obj = get_object_or_404(Comment, pk=pk)
    if obj.author == request.user or request.user.is_staff or obj.project.owner == request.user:
        obj.delete()
        messages.info(request, "Comentario eliminado.")
    return redirect(reverse("projects:detail", args=[obj.project_id]) + "#comentarios")
