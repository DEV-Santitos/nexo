from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from core.decorators import member_required, premium_required, student_required
from core.utils import log_activity, send_platform_email
from notifications.utils import notify
from projects.models import Project
from subscriptions.utils import has_premium

from .forms import InterviewForm, InterviewReplyForm, MessageForm, StartConversationForm
from .models import Conversation, Interview, Message


def _conversations_for(user):
    if user.is_company:
        return Conversation.objects.filter(company=user)
    return Conversation.objects.filter(student=user)


@member_required
def inbox(request):
    convs = _conversations_for(request.user).select_related(
        "company__company_profile", "student__student_profile", "project"
    )
    for c in convs:
        c.unread = c.unread_for(request.user)
        c.last = c.messages.last()
        c.other_user = c.other(request.user)
    return render(request, "messaging/inbox.html", {"conversations": convs})


@premium_required
def start(request, student_id):
    """Contacto directo: solo empresas Pro (RF-28)."""
    student = get_object_or_404(User, pk=student_id, role=User.Role.STUDENT)
    project = None
    if request.GET.get("proyecto"):
        project = Project.objects.filter(pk=request.GET["proyecto"]).first()
    existing = Conversation.objects.filter(company=request.user, student=student, project=project).first()
    if existing:
        return redirect("messaging:conversation", pk=existing.pk)
    initial = {"subject": f"Interés en «{project.title}»" if project else "Oportunidad de colaboración"}
    form = StartConversationForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        conv = Conversation.objects.create(company=request.user, student=student, project=project, subject=form.cleaned_data["subject"])
        Message.objects.create(conversation=conv, sender=request.user, body=form.cleaned_data["body"])
        url = reverse("messaging:conversation", args=[conv.pk])
        notify(student, "message", f"{request.user.display_name} quiere contactarte: {conv.subject}", url)
        send_platform_email(student.email, "Una empresa quiere contactarte",
                            f"{request.user.display_name} te escribió en nexo.: «{conv.subject}».\nEntra a tu bandeja para responder.")
        log_activity(request, "contacto_directo", student.email)
        messages.success(request, "Mensaje enviado. El estudiante recibirá una notificación.")
        return redirect(url)
    return render(request, "messaging/start.html", {"form": form, "student": student, "project": project})


@member_required
def conversation(request, pk):
    conv = get_object_or_404(
        Conversation.objects.select_related("company__company_profile", "student__student_profile", "project"), pk=pk
    )
    user = request.user
    if user not in (conv.company, conv.student):
        messages.error(request, "No tienes acceso a esta conversación.")
        return redirect("messaging:inbox")
    conv.messages.filter(read=False).exclude(sender=user).update(read=True)
    can_write = user == conv.student or has_premium(user)
    form = MessageForm(request.POST or None)
    if request.method == "POST":
        if not can_write:
            messages.error(request, "Tu suscripción Pro venció. Renueva para seguir escribiendo.")
            return redirect("subscriptions:plans")
        if form.is_valid():
            msg = form.save(commit=False)
            msg.conversation = conv
            msg.sender = user
            msg.save()
            conv.save(update_fields=["updated_at"])
            other = conv.other(user)
            notify(other, "message", f"Nuevo mensaje de {user.display_name}: {conv.subject}", reverse("messaging:conversation", args=[pk]))
            return redirect(reverse("messaging:conversation", args=[pk]) + "#fin")
    student_replied = conv.messages.filter(sender=conv.student).exists()
    return render(request, "messaging/conversation.html", {
        "conv": conv, "msgs": conv.messages.select_related("sender"), "form": form, "can_write": can_write,
        "interviews": conv.interviews.all(), "reply_form": InterviewReplyForm(),
        "show_contact": user == conv.company and student_replied,
        "other_user": conv.other(user),
    })


@premium_required
def interview_create(request, pk):
    conv = get_object_or_404(Conversation, pk=pk, company=request.user)
    form = InterviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        interview = form.save(commit=False)
        interview.conversation = conv
        interview.save()
        when = timezone.localtime(interview.scheduled_at)
        notify(conv.student, "interview", f"{request.user.display_name} te propone una entrevista el {when:%d/%m/%Y a las %H:%M}.", reverse("messaging:conversation", args=[pk]))
        send_platform_email(conv.student.email, "Solicitud de entrevista",
                            f"{request.user.display_name} te propone una entrevista ({interview.get_mode_display()}) el {when:%d/%m/%Y %H:%M}.\nConfírmala en nexo.")
        log_activity(request, "entrevista_solicitada", conv.student.email)
        messages.success(request, "Solicitud de entrevista enviada.")
        return redirect("messaging:conversation", pk=pk)
    return render(request, "messaging/interview_form.html", {"form": form, "conv": conv})


@student_required
@require_POST
def interview_reply(request, pk):
    interview = get_object_or_404(Interview.objects.select_related("conversation"), pk=pk, conversation__student=request.user)
    form = InterviewReplyForm(request.POST)
    if form.is_valid() and interview.status == Interview.Status.PENDING:
        accepted = form.cleaned_data["action"] == "accept"
        interview.status = Interview.Status.ACCEPTED if accepted else Interview.Status.DECLINED
        interview.student_reply = form.cleaned_data["reply"]
        interview.save(update_fields=["status", "student_reply"])
        when = timezone.localtime(interview.scheduled_at)
        verb = "confirmó" if accepted else "rechazó"
        notify(interview.conversation.company, "interview", f"{request.user.display_name} {verb} la entrevista del {when:%d/%m/%Y %H:%M}.",
               reverse("messaging:conversation", args=[interview.conversation_id]))
        messages.success(request, "Respuesta enviada.")
    return redirect("messaging:conversation", pk=interview.conversation_id)


@premium_required
@require_POST
def interview_cancel(request, pk):
    interview = get_object_or_404(Interview, pk=pk, conversation__company=request.user)
    if interview.status in (Interview.Status.PENDING, Interview.Status.ACCEPTED):
        interview.status = Interview.Status.CANCELLED
        interview.save(update_fields=["status"])
        notify(interview.conversation.student, "interview", f"{request.user.display_name} canceló una entrevista.",
               reverse("messaging:conversation", args=[interview.conversation_id]))
        messages.info(request, "Entrevista cancelada.")
    return redirect("messaging:conversation", pk=interview.conversation_id)


@member_required
def interviews(request):
    user = request.user
    qs = Interview.objects.filter(Q(conversation__company=user) | Q(conversation__student=user)).select_related(
        "conversation__company__company_profile", "conversation__student__student_profile"
    )
    now = timezone.now()
    return render(request, "messaging/interviews.html", {
        "upcoming": qs.filter(scheduled_at__gte=now).exclude(status__in=["declined", "cancelled"]),
        "past": qs.exclude(scheduled_at__gte=now, status__in=["pending", "accepted"]).order_by("-scheduled_at"),
    })
