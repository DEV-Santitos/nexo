from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.decorators import company_required, member_required
from core.utils import log_activity, send_platform_email
from notifications.utils import notify

from .models import Payment, Plan, Subscription
from .utils import activate_plan, current_subscription


@member_required
def plans(request):
    return render(request, "subscriptions/plans.html", {
        "plans": Plan.objects.filter(active=True),
        "current": current_subscription(request.user),
    })


@company_required
def checkout(request, slug):
    """Pago SIMULADO: no se piden ni guardan datos de tarjeta."""
    plan = get_object_or_404(Plan, slug=slug, active=True)
    current = current_subscription(request.user)
    if request.method == "POST":
        concept = "Renovación" if current and current.plan_id == plan.id else ("Cambio de plan" if current else "Contratación")
        sub, payment = activate_plan(request.user, plan, concept)
        notify(request.user, "subscription", f"¡nexo Pro activo! Plan {plan.name} vigente hasta el {sub.end_date:%d/%m/%Y}.", reverse("subscriptions:mine"))
        send_platform_email(
            request.user.email, f"Recibo {payment.reference}",
            f"Gracias por tu pago (SIMULADO).\n\nPlan: {plan.name}\nMonto: ${payment.amount} MXN\n"
            f"Referencia: {payment.reference}\nVigencia: hasta {sub.end_date:%d/%m/%Y}\n\n— nexo.",
        )
        log_activity(request, "pago_simulado", f"{plan.slug} {payment.reference}")
        return redirect("subscriptions:success", reference=payment.reference)
    return render(request, "subscriptions/checkout.html", {"plan": plan, "current": current})


@company_required
def success(request, reference):
    payment = get_object_or_404(Payment.objects.select_related("subscription__plan"), reference=reference, subscription__company=request.user)
    return render(request, "subscriptions/success.html", {"payment": payment})


@company_required
def mine(request):
    return render(request, "subscriptions/mine.html", {
        "current": current_subscription(request.user),
        "history": request.user.subscriptions.select_related("plan"),
        "payments": Payment.objects.filter(subscription__company=request.user).select_related("subscription__plan"),
    })


@company_required
@require_POST
def cancel(request):
    sub = current_subscription(request.user)
    if sub and sub.status == Subscription.Status.ACTIVE:
        sub.status = Subscription.Status.CANCELLED
        sub.save(update_fields=["status"])
        log_activity(request, "suscripcion_cancelada", sub.plan.slug)
        messages.info(request, f"Cancelaste la renovación. Conservas Pro hasta el {sub.end_date:%d/%m/%Y}.")
    return redirect("subscriptions:mine")


@company_required
@require_POST
def reactivate(request):
    sub = current_subscription(request.user)
    if sub and sub.status == Subscription.Status.CANCELLED:
        sub.status = Subscription.Status.ACTIVE
        sub.save(update_fields=["status"])
        log_activity(request, "suscripcion_reactivada", sub.plan.slug)
        messages.success(request, "Renovación automática reactivada.")
    return redirect("subscriptions:mine")
