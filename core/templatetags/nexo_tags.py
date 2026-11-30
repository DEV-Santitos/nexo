from django import template

register = template.Library()

STATUS_CLASS = {"desarrollo": "status-dev", "prototipo": "status-proto", "finalizado": "status-done"}


@register.filter
def initials(value):
    parts = [p for p in str(value or "").replace("@", " ").split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "N"


@register.filter
def status_class(value):
    return STATUS_CLASS.get(value, "status-dev")


@register.filter
def percent(value, total):
    try:
        return int(round(100 * float(value) / float(total)))
    except (TypeError, ValueError, ZeroDivisionError):
        return 0
