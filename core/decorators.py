"""Decoradores de control de acceso por rol (RT-12, RS-05)."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def _account_gate(request):
    """Revisa que la cuenta esté lista para usar la plataforma.

    Devuelve una redirección si falta algo, o None si todo está en orden.
    """
    user = request.user
    if user.is_student:
        profile = getattr(user, "student_profile", None)
        if profile is None:
            return redirect("accounts:student_start")
        if profile.needs_revalidation:
            messages.warning(request, "Han pasado más de 6 meses desde tu verificación. Confirma que sigues siendo alumno.")
            return redirect("accounts:revalidate")
    elif user.is_company and not user.email_verified:
        messages.info(request, "Primero confirma tu correo con el código que te enviamos.")
        return redirect("accounts:company_verify")
    return None


def member_required(view):
    """Usuario autenticado con la cuenta verificada (cualquier rol)."""

    @wraps(view)
    def _wrapped(request, *args, **kwargs):
        gate = _account_gate(request)
        return gate or view(request, *args, **kwargs)

    return login_required(_wrapped)


def role_required(role):
    def decorator(view):
        @wraps(view)
        def _wrapped(request, *args, **kwargs):
            if request.user.role != role:
                messages.error(request, "Esta sección no está disponible para tu tipo de cuenta.")
                return redirect("core:dashboard")
            gate = _account_gate(request)
            return gate or view(request, *args, **kwargs)

        return login_required(_wrapped)

    return decorator


student_required = role_required("student")
company_required = role_required("company")


def premium_required(view):
    """Solo empresas con suscripción Pro vigente."""

    @wraps(view)
    def _wrapped(request, *args, **kwargs):
        from subscriptions.utils import has_premium

        if not has_premium(request.user):
            messages.info(request, "Esta función es parte de nexo Pro. Activa tu suscripción para usarla.")
            return redirect("subscriptions:plans")
        return view(request, *args, **kwargs)

    return company_required(_wrapped)


def staff_required(view):
    @wraps(view)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, "Solo el equipo administrador puede entrar aquí.")
            return redirect("core:dashboard")
        return view(request, *args, **kwargs)

    return login_required(_wrapped)
