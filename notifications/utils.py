from .models import Notification


def notify(recipient, kind, message, url=""):
    if recipient is None:
        return None
    return Notification.objects.create(recipient=recipient, kind=kind, message=message[:255], url=url)
