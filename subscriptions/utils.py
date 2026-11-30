from datetime import timedelta

from django.utils import timezone

from .models import Payment, Subscription


def current_subscription(user):
    if not (user and user.is_authenticated and user.is_company):
        return None
    return (
        Subscription.objects.filter(
            company=user,
            status__in=[Subscription.Status.ACTIVE, Subscription.Status.CANCELLED],
            end_date__gte=timezone.now(),
        )
        .select_related("plan")
        .first()
    )


def has_premium(user):
    return current_subscription(user) is not None


def activate_plan(user, plan, concept="Contratación"):
    """Contrata, renueva o cambia de plan con un pago SIMULADO.

    - Mismo plan vigente: se reactiva y se suma un periodo al final.
    - Plan distinto: se cierra el actual y empieza el nuevo hoy.
    """
    now = timezone.now()
    current = current_subscription(user)
    if current and current.plan_id == plan.id:
        current.end_date = current.end_date + timedelta(days=plan.duration_days)
        current.status = Subscription.Status.ACTIVE
        current.save(update_fields=["end_date", "status"])
        sub = current
    else:
        if current:
            current.status = Subscription.Status.EXPIRED
            current.end_date = now
            current.save(update_fields=["status", "end_date"])
        sub = Subscription.objects.create(
            company=user, plan=plan, start_date=now, end_date=now + timedelta(days=plan.duration_days)
        )
    payment = Payment.objects.create(subscription=sub, amount=plan.price, reference=Payment.new_reference(), concept=concept)
    return sub, payment
