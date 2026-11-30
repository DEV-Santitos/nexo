from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.decorators import company_required, member_required
from core.utils import log_activity, send_platform_email
from notifications.utils import notify
from projects.models import Project
from subscriptions.utils import has_premium

from .forms import (
    CodeForm, CompanyLoginForm, CompanyProfileForm, CompanyRegisterForm,
    CompanyVerificationForm, StudentEmailForm, StudentProfileForm,
)
from .models import CompanyProfile, EmailCode, Institution, StudentProfile, User

BACKEND = "django.contrib.auth.backends.ModelBackend"
SESSION_KEY = "student_login_email"


def _send_code(email, purpose):
    code = EmailCode.issue(email, purpose)
    send_platform_email(
        email,
        f"Tu código de acceso: {code.code}",
        f"Hola,\n\nTu código para entrar a nexo. es:\n\n    {code.code}\n\n"
        f"Vence en 15 minutos. Si no lo solicitaste, ignora este correo.\n\n— Equipo nexo.",
    )
    return code


def choose_login(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return render(request, "accounts/choose_login.html")


# ---------------------------------------------------------------------------
# Estudiantes: correo institucional + código (simula "Continuar con Google")
# ---------------------------------------------------------------------------

def student_start(request):
    if request.user.is_authenticated and not request.user.is_student:
        return redirect("core:dashboard")
    form = StudentEmailForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        _send_code(email, EmailCode.Purpose.STUDENT_LOGIN)
        request.session[SESSION_KEY] = email
        log_activity(request, "codigo_estudiante", email)
        messages.success(request, f"Enviamos un código a {email}.")
        return redirect("accounts:student_code")
    institutions = Institution.objects.filter(active=True)
    return render(request, "accounts/student_start.html", {"form": form, "institutions": institutions})


def student_code(request):
    email = request.session.get(SESSION_KEY)
    if not email:
        return redirect("accounts:student_start")

    if request.method == "POST" and "resend" in request.POST:
        _send_code(email, EmailCode.Purpose.STUDENT_LOGIN)
        messages.info(request, "Te enviamos un código nuevo.")
        return redirect("accounts:student_code")

    form = CodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ok, error = EmailCode.verify(email, EmailCode.Purpose.STUDENT_LOGIN, form.cleaned_data["code"])
        if not ok:
            form.add_error("code", error)
        else:
            institution = Institution.match_email(email)
            if institution is None:
                messages.error(request, "Tu universidad ya no está en la lista blanca.")
                return redirect("accounts:student_start")
            with transaction.atomic():
                user, created = User.objects.get_or_create(
                    email=email, defaults={"role": User.Role.STUDENT, "email_verified": True}
                )
                if created:
                    user.set_unusable_password()
                    user.save()
                profile, _ = StudentProfile.objects.get_or_create(user=user, defaults={"institution": institution})
                profile.verified_at = timezone.now()  # revalidación cada 6 meses (RT-13)
                profile.institution = institution
                profile.save(update_fields=["verified_at", "institution"])
            login(request, user, backend=BACKEND)
            request.session.pop(SESSION_KEY, None)
            log_activity(request, "login_estudiante", "nuevo" if created else "existente")
            if created:
                notify(user, "account", "¡Bienvenido a nexo.! Ya tienes la insignia de Estudiante Verificado.", reverse("accounts:profile_edit"))
                messages.success(request, "¡Cuenta creada! Completa tu perfil para que las empresas te encuentren.")
                return redirect("accounts:profile_edit")
            if not profile.is_complete:
                messages.info(request, "Completa tu perfil académico.")
                return redirect("accounts:profile_edit")
            messages.success(request, f"¡Hola de nuevo, {profile.full_name.split(' ')[0]}!")
            return redirect("core:dashboard")
    return render(request, "accounts/student_code.html", {"form": form, "email": email})


@login_required
def revalidate(request):
    """Revalidación periódica del alumno (cada 6 meses)."""
    if not request.user.is_student:
        return redirect("core:dashboard")
    profile = request.user.student_profile
    if request.method == "POST":
        _send_code(request.user.email, EmailCode.Purpose.STUDENT_LOGIN)
        request.session[SESSION_KEY] = request.user.email
        messages.success(request, "Te enviamos un código a tu correo institucional.")
        return redirect("accounts:student_code")
    return render(request, "accounts/revalidate.html", {"profile": profile})


# ---------------------------------------------------------------------------
# Empresas: correo + contraseña, verificación de correo, recuperación
# ---------------------------------------------------------------------------

def company_register(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = CompanyRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        with transaction.atomic():
            user = User.objects.create_user(email=d["email"], password=d["password1"], role=User.Role.COMPANY)
            CompanyProfile.objects.create(user=user, name=d["name"], kind=d["kind"])
        _send_code(user.email, EmailCode.Purpose.COMPANY_VERIFY)
        login(request, user, backend=BACKEND)
        log_activity(request, "registro_empresa", user.email)
        messages.success(request, "Cuenta creada. Revisa tu correo para confirmarlo.")
        return redirect("accounts:company_verify")
    return render(request, "accounts/company_register.html", {"form": form})


@login_required
def company_verify(request):
    user = request.user
    if not user.is_company:
        return redirect("core:dashboard")
    if user.email_verified:
        return redirect("core:dashboard")
    if request.method == "POST" and "resend" in request.POST:
        _send_code(user.email, EmailCode.Purpose.COMPANY_VERIFY)
        messages.info(request, "Te enviamos un código nuevo.")
        return redirect("accounts:company_verify")
    form = CodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ok, error = EmailCode.verify(user.email, EmailCode.Purpose.COMPANY_VERIFY, form.cleaned_data["code"])
        if ok:
            user.email_verified = True
            user.save(update_fields=["email_verified"])
            notify(user, "account", "Correo confirmado. Ya puedes explorar proyectos y publicar tu primer reto gratis.", reverse("challenges:create"))
            log_activity(request, "verificacion_correo_empresa", user.email)
            messages.success(request, "¡Correo confirmado! Bienvenido a nexo.")
            return redirect("core:dashboard")
        form.add_error("code", error)
    return render(request, "accounts/company_verify.html", {"form": form})


def company_login(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    form = CompanyLoginForm(request, request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.user, backend=BACKEND)
        log_activity(request, "login_" + form.user.role, form.user.email)
        nxt = request.GET.get("next")
        if nxt and nxt.startswith("/") and not nxt.startswith("//"):
            return redirect(nxt)
        return redirect("core:dashboard")
    return render(request, "accounts/company_login.html", {"form": form})


@require_POST
def logout_view(request):
    if request.user.is_authenticated:
        log_activity(request, "logout")
    logout(request)
    messages.info(request, "Cerraste sesión.")
    return redirect("core:home")


# ---------------------------------------------------------------------------
# Perfiles
# ---------------------------------------------------------------------------

@login_required
def profile_edit(request):
    user = request.user
    if user.is_student:
        profile = user.student_profile
        form = StudentProfileForm(request.POST or None, request.FILES or None, instance=profile)
    elif user.is_company:
        profile = user.company_profile
        form = CompanyProfileForm(request.POST or None, request.FILES or None, instance=profile)
    else:
        return redirect("core:admin_panel")
    if request.method == "POST" and form.is_valid():
        form.save()
        log_activity(request, "perfil_actualizado")
        messages.success(request, "Perfil actualizado.")
        return redirect("accounts:student_public" if user.is_student else "accounts:company_public", pk=profile.pk)
    return render(request, "accounts/profile_edit.html", {"form": form, "profile": profile})


@company_required
def company_verification(request):
    profile = request.user.company_profile
    form = CompanyVerificationForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.verification_status = CompanyProfile.Verification.PENDING
        obj.verification_note = ""
        obj.save()
        for admin in User.objects.filter(is_staff=True, is_active=True):
            notify(admin, "account", f"{profile.name} solicitó la verificación de empresa.", reverse("core:admin_panel"))
        log_activity(request, "solicitud_verificacion_empresa", profile.rfc)
        messages.success(request, "Solicitud enviada. Un administrador revisará tus datos.")
        return redirect("core:dashboard")
    return render(request, "accounts/company_verification.html", {"form": form, "profile": profile})


@member_required
def student_public(request, pk):
    profile = get_object_or_404(StudentProfile.objects.select_related("user", "institution", "career"), pk=pk)
    projects = (
        Project.objects.filter(members__student=profile.user, members__status="accepted", is_published=True)
        .select_related("category").distinct()
    )
    if request.user == profile.user:
        projects = Project.objects.filter(members__student=profile.user, members__status="accepted").select_related("category").distinct()
    memberships = {m.project_id: m for m in profile.user.memberships.filter(status="accepted")}
    for p in projects:
        p.my_role = memberships.get(p.id)
    return render(request, "accounts/student_public.html", {
        "profile": profile, "projects": projects,
        "can_contact": has_premium(request.user),
    })


@member_required
def company_public(request, pk):
    profile = get_object_or_404(CompanyProfile.objects.select_related("user"), pk=pk)
    challenges = profile.user.challenges.filter(status="open")
    return render(request, "accounts/company_public.html", {"profile": profile, "challenges": challenges})
