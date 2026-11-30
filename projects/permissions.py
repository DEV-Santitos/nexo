"""Reglas de acceso a la información de un proyecto (RT-17, RT-23, RS-04, RS-05).

Todo se valida en el servidor: las plantillas solo muestran lo que
estas funciones permiten.
"""
from subscriptions.utils import has_premium

from .models import Project, ProjectMember


def is_owner(user, project):
    return user.is_authenticated and project.owner_id == user.id


def is_team(user, project):
    if not user.is_authenticated:
        return False
    if project.owner_id == user.id:
        return True
    return project.members.filter(student=user, status=ProjectMember.Status.ACCEPTED).exists()


def can_edit(user, project):
    return is_owner(user, project) or (user.is_authenticated and user.is_staff)


def can_view(user, project):
    return project.is_published or is_team(user, project) or user.is_staff


def can_see_technical(user, project):
    """Ficha técnica completa + línea de tiempo + comentarios."""
    if project.technical_visibility == Project.Visibility.PUBLIC:
        return True
    return is_team(user, project) or user.is_staff or has_premium(user)


def can_see_links(user, project):
    if project.links_visibility == Project.Visibility.PUBLIC:
        return True
    if project.links_visibility == Project.Visibility.PRIVATE:
        return is_team(user, project) or user.is_staff
    return is_team(user, project) or user.is_staff or has_premium(user)


def can_comment(user, project):
    return is_team(user, project) or user.is_staff or has_premium(user)
