from django.conf import settings
from django.core.mail import send_mail


def client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_activity(request, action, detail="", user=None):
    """Guarda una acción en la bitácora. Nunca rompe el flujo si falla."""
    from .models import ActivityLog

    try:
        if user is None and request is not None and request.user.is_authenticated:
            user = request.user
        ActivityLog.objects.create(user=user, action=action, detail=str(detail)[:255], ip=client_ip(request))
    except Exception:  # pragma: no cover - la bitácora no debe tumbar la app
        pass


def send_platform_email(to, subject, body):
    """Envía un correo con el backend configurado (simulado por defecto)."""
    send_mail(f"[nexo.] {subject}", body, settings.DEFAULT_FROM_EMAIL, [to], fail_silently=True)
