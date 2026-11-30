from django.conf import settings
from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import CompanyProfile, Institution, StudentProfile, User
from challenges.models import Application, Challenge
from messaging.models import Conversation, Interview
from notifications.utils import notify
from projects.models import Category, Project, ProjectMember, ProjectView, SavedProject
from subscriptions.models import Payment, Subscription
from subscriptions.utils import current_subscription

from .decorators import member_required, staff_required
from .models import ActivityLog, SimulatedEmail
from .utils import log_activity, send_platform_email


def home(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    stats = {
        "projects": Project.objects.filter(is_published=True).count(),
        "students": StudentProfile.objects.count(),
        "companies": CompanyProfile.objects.count(),
        "challenges": Challenge.objects.filter(status="open").count(),
    }
    featured = Project.objects.filter(is_published=True).select_related(
        "category", "owner__student_profile__institution"
    )[:3]
    return render(request, "core/home.html", {"stats": stats, "featured": featured})


@member_required
def dashboard(request):
    user = request.user
    if user.is_staff and not (user.is_student or user.is_company):
        return redirect("core:admin_panel")
    if user.is_student:
        profile = user.student_profile
        my_projects = Project.objects.filter(members__student=user, members__status="accepted").distinct()
        ctx = {
            "profile": profile,
            "my_projects": my_projects.select_related("category")[:4],
            "n_projects": my_projects.count(),
            "n_views": ProjectView.objects.filter(project__in=my_projects).count(),
            "n_saves": SavedProject.objects.filter(project__in=my_projects).count(),
            "applications": Application.objects.filter(Q(student=user) | Q(team=user)).select_related("challenge").distinct()[:5],
            "invites": user.memberships.filter(status="pending").select_related("project"),
            "challenges": Challenge.objects.filter(status="open", deadline__gte=timezone.localdate()).select_related("company__company_profile")[:4],
            "interviews": Interview.objects.filter(conversation__student=user, scheduled_at__gte=timezone.now()).exclude(status__in=["declined", "cancelled"])[:3],
            "notifications": user.notifications.all()[:5],
        }
        return render(request, "core/dashboard_student.html", ctx)
    profile = user.company_profile
    ctx = {
        "profile": profile,
        "subscription": current_subscription(user),
        "saved": user.saved_projects.select_related("project__category")[:4],
        "n_saved": user.saved_projects.count(),
        "challenges": user.challenges.annotate(n_apps=Count("applications"))[:4],
        "n_challenges": user.challenges.count(),
        "n_conversations": Conversation.objects.filter(company=user).count(),
        "interviews": Interview.objects.filter(conversation__company=user, scheduled_at__gte=timezone.now()).exclude(status__in=["declined", "cancelled"])[:3],
        "recent_projects": Project.objects.filter(is_published=True).select_related("category", "owner__student_profile__institution")[:3],
        "notifications": user.notifications.all()[:5],
        "saved_ids": set(user.saved_projects.values_list("project_id", flat=True)),
    }
    return render(request, "core/dashboard_company.html", ctx)


def simulated_inbox(request):
    """Bandeja de correo SIMULADA: aquí llegan los códigos y avisos de la demo."""
    if not settings.SIMULATED_INBOX_ENABLED:
        raise Http404
    to = request.GET.get("para", "").strip().lower()
    emails = SimulatedEmail.objects.all()
    if to:
        emails = emails.filter(to=to)
    recipients = SimulatedEmail.objects.values_list("to", flat=True).distinct().order_by("to")
    return render(request, "core/inbox.html", {"emails": emails[:50], "to": to, "recipients": recipients})


@staff_required
def admin_panel(request):
    """Panel de administración y estadísticas (RF-37, RF-38)."""
    today = timezone.now()
    stats = {
        "students": StudentProfile.objects.count(),
        "companies": CompanyProfile.objects.count(),
        "verified_companies": CompanyProfile.objects.filter(verification_status="verified").count(),
        "projects": Project.objects.count(),
        "published": Project.objects.filter(is_published=True).count(),
        "challenges_open": Challenge.objects.filter(status="open").count(),
        "challenges": Challenge.objects.count(),
        "applications": Application.objects.count(),
        "active_subs": Subscription.objects.filter(status__in=["active", "cancelled"], end_date__gte=today).count(),
        "revenue": Payment.objects.aggregate(total=Sum("amount"))["total"] or 0,
        "views": ProjectView.objects.count(),
        "conversations": Conversation.objects.count(),
    }
    by_category = Category.objects.annotate(n=Count("projects")).filter(n__gt=0).order_by("-n")
    by_institution = Institution.objects.annotate(n=Count("students")).order_by("-n")
    by_status = Project.objects.values("status").annotate(n=Count("id")).order_by("-n")
    status_labels = dict(Project.Status.choices)
    for row in by_status:
        row["label"] = status_labels.get(row["status"], row["status"])
    pending = CompanyProfile.objects.filter(verification_status="pending").select_related("user")
    return render(request, "core/admin_panel.html", {
        "stats": stats, "by_category": by_category, "by_institution": by_institution, "by_status": by_status,
        "pending": pending, "activity": ActivityLog.objects.select_related("user")[:15],
        "max_cat": max([c.n for c in by_category] or [1]),
    })


@staff_required
@require_POST
def review_company(request, pk):
    profile = get_object_or_404(CompanyProfile, pk=pk)
    approve = request.POST.get("action") == "approve"
    note = request.POST.get("note", "")[:255]
    profile.verification_status = CompanyProfile.Verification.VERIFIED if approve else CompanyProfile.Verification.REJECTED
    profile.verification_note = note
    profile.verified_at = timezone.now() if approve else None
    profile.save(update_fields=["verification_status", "verification_note", "verified_at"])
    msg = "¡Tu empresa fue verificada! Ya muestras la insignia «Empresa Verificada»." if approve else f"Tu solicitud de verificación fue rechazada. {note}"
    notify(profile.user, "account", msg, reverse("accounts:company_public", args=[profile.pk]))
    send_platform_email(profile.user.email, "Resultado de verificación", msg)
    log_activity(request, "verificacion_" + ("aprobada" if approve else "rechazada"), profile.name)
    messages.success(request, f"{profile.name}: {'verificada' if approve else 'rechazada'}.")
    return redirect("core:admin_panel")


@staff_required
def activity(request):
    return render(request, "core/activity.html", {"logs": ActivityLog.objects.select_related("user")[:300]})
