from django.conf import settings


def nexo(request):
    ctx = {"SIMULATED_INBOX_ENABLED": settings.SIMULATED_INBOX_ENABLED}
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated):
        return ctx
    from messaging.models import Message
    from subscriptions.utils import current_subscription

    ctx["unread_notifications"] = user.notifications.filter(read=False).count()
    ctx["unread_messages"] = (
        Message.objects.filter(read=False)
        .exclude(sender=user)
        .filter(conversation__in=(user.company_conversations.all() if user.is_company else user.student_conversations.all()))
        .count()
    )
    if user.is_company:
        sub = current_subscription(user)
        ctx["current_subscription"] = sub
        ctx["is_premium"] = sub is not None
    if user.is_student:
        profile = getattr(user, "student_profile", None)
        ctx["student_profile"] = profile
        ctx["pending_invites"] = user.memberships.filter(status="pending").count()
    return ctx
