from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.decorators import member_required

from .models import Notification


@member_required
def index(request):
    items = request.user.notifications.all()[:100]
    return render(request, "notifications/index.html", {"items": items})


@member_required
def open_notification(request, pk):
    n = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not n.read:
        n.read = True
        n.save(update_fields=["read"])
    if n.url.startswith("/") and not n.url.startswith("//"):
        return redirect(n.url)
    return redirect("notifications:index")


@member_required
@require_POST
def mark_all_read(request):
    request.user.notifications.filter(read=False).update(read=True)
    return redirect("notifications:index")
