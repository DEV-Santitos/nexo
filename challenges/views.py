from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.decorators import company_required, member_required, student_required
from core.utils import log_activity
from notifications.utils import notify
from subscriptions.utils import has_premium

from .forms import ApplicationForm, ChallengeFilterForm, ChallengeForm, ReviewForm
from .models import Application, Challenge


def can_publish(user):
    """El primer reto es gratis; los siguientes requieren nexo Pro."""
    return has_premium(user) or not user.challenges.exists()


@member_required
def board(request):
    form = ChallengeFilterForm(request.GET or None)
    show_closed = request.GET.get("cerrados") == "1"
    qs = Challenge.objects.select_related("company__company_profile").annotate(n_apps=Count("applications"))
    if not show_closed:
        qs = qs.filter(status=Challenge.Status.OPEN)
    if form.is_valid():
        if form.cleaned_data.get("q"):
            q = form.cleaned_data["q"]
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(skills_required__icontains=q))
        if form.cleaned_data.get("modality"):
            qs = qs.filter(modality=form.cleaned_data["modality"])
    applied = set()
    if request.user.is_student:
        applied = set(request.user.applications.values_list("challenge_id", flat=True))
    return render(request, "challenges/board.html", {"form": form, "challenges": qs, "applied": applied, "show_closed": show_closed})


@member_required
def detail(request, pk):
    challenge = get_object_or_404(Challenge.objects.select_related("company__company_profile"), pk=pk)
    my_application = None
    if request.user.is_student:
        my_application = Application.objects.filter(challenge=challenge).filter(
            Q(student=request.user) | Q(team=request.user)
        ).distinct().first()
    return render(request, "challenges/detail.html", {
        "challenge": challenge, "my_application": my_application,
        "is_owner": challenge.company_id == request.user.id,
        "n_apps": challenge.applications.count(),
    })


@company_required
def create(request):
    if not can_publish(request.user):
        messages.info(request, "Ya usaste tu reto gratuito. Con nexo Pro publicas retos ilimitados.")
        return redirect("subscriptions:plans")
    is_free = not has_premium(request.user)
    form = ChallengeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        challenge = form.save(commit=False)
        challenge.company = request.user
        challenge.is_free = is_free
        challenge.save()
        log_activity(request, "reto_publicado", challenge.title)
        messages.success(request, "¡Reto publicado! Los estudiantes ya pueden postularse.")
        return redirect("challenges:detail", pk=challenge.pk)
    return render(request, "challenges/form.html", {"form": form, "is_free": is_free, "creating": True})


@company_required
def edit(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk, company=request.user)
    form = ChallengeForm(request.POST or None, instance=challenge)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Reto actualizado.")
        return redirect("challenges:detail", pk=pk)
    return render(request, "challenges/form.html", {"form": form, "challenge": challenge, "creating": False})


@company_required
@require_POST
def toggle_status(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk, company=request.user)
    challenge.status = Challenge.Status.CLOSED if challenge.status == Challenge.Status.OPEN else Challenge.Status.OPEN
    challenge.save(update_fields=["status"])
    messages.info(request, f"Reto {challenge.get_status_display().lower()}.")
    return redirect("challenges:detail", pk=pk)


@company_required
def mine(request):
    challenges = request.user.challenges.annotate(
        n_apps=Count("applications"),
        n_pending=Count("applications", filter=Q(applications__status=Application.Status.PENDING)),
    )
    return render(request, "challenges/mine.html", {"challenges": challenges, "can_publish": can_publish(request.user)})


@company_required
def applications(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk, company=request.user)
    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            app = get_object_or_404(Application, pk=form.cleaned_data["application"], challenge=challenge)
            accepted = form.cleaned_data["action"] == "accept"
            app.status = Application.Status.ACCEPTED if accepted else Application.Status.REJECTED
            app.company_note = form.cleaned_data["note"]
            app.save(update_fields=["status", "company_note"])
            msg = (f"¡Tu equipo fue seleccionado para el reto «{challenge.title}»!" if accepted
                   else f"Tu postulación a «{challenge.title}» no fue seleccionada esta vez.")
            for student in [app.student, *app.team.all()]:
                notify(student, "application", msg, reverse("challenges:my_applications"))
            log_activity(request, "postulacion_" + ("aceptada" if accepted else "rechazada"), challenge.title)
            messages.success(request, "Respuesta enviada al equipo.")
        return redirect("challenges:applications", pk=pk)
    apps = challenge.applications.select_related(
        "student__student_profile__institution", "student__student_profile__career", "related_project"
    ).prefetch_related("team__student_profile")
    return render(request, "challenges/applications.html", {"challenge": challenge, "apps": apps})


@student_required
def apply(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk)
    if not challenge.is_accepting:
        messages.error(request, "Este reto ya no recibe postulaciones.")
        return redirect("challenges:detail", pk=pk)
    already = Application.objects.filter(challenge=challenge).filter(Q(student=request.user) | Q(team=request.user)).exists()
    if already:
        messages.info(request, "Ya estás en una postulación para este reto.")
        return redirect("challenges:detail", pk=pk)
    form = ApplicationForm(request.POST or None, student=request.user, challenge=challenge)
    if request.method == "POST" and form.is_valid():
        app = form.save(commit=False)
        app.challenge = challenge
        app.student = request.user
        app.save()
        app.team.set(form.team_users)
        for mate in form.team_users:
            notify(mate, "application", f"{request.user.display_name} te incluyó en su postulación a «{challenge.title}».", reverse("challenges:my_applications"))
        notify(challenge.company, "application", f"Nueva postulación de {request.user.display_name} a «{challenge.title}».", reverse("challenges:applications", args=[pk]))
        log_activity(request, "postulacion_enviada", challenge.title)
        messages.success(request, "¡Postulación enviada! Te avisaremos cuando la empresa responda.")
        return redirect("challenges:my_applications")
    return render(request, "challenges/apply.html", {"challenge": challenge, "form": form})


@student_required
def my_applications(request):
    apps = (
        Application.objects.filter(Q(student=request.user) | Q(team=request.user))
        .select_related("challenge__company__company_profile", "student__student_profile")
        .prefetch_related("team__student_profile").distinct()
    )
    return render(request, "challenges/my_applications.html", {"apps": apps})
