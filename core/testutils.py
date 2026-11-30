"""Ayudantes para las pruebas automatizadas."""
from datetime import timedelta

from django.utils import timezone

from accounts.models import Career, CompanyProfile, Institution, StudentProfile, User
from projects.models import Category, Project, ProjectMember
from subscriptions.models import Plan

PASSWORD = "ClaveSegura123!"


def base_data():
    inst = Institution.objects.create(name="UTEC Tulancingo", short_name="UTEC", domain="utectulancingo.edu.mx")
    career = Career.objects.create(name="TI e Innovación Digital")
    cat = Category.objects.create(name="Software web")
    Plan.objects.create(name="Pro Mensual", slug="mensual", interval="monthly", price=499)
    Plan.objects.create(name="Pro Anual", slug="anual", interval="yearly", price=4990)
    return inst, career, cat


def make_student(email="alumno@utectulancingo.edu.mx", name="Alumno Prueba"):
    inst = Institution.objects.first()
    u = User.objects.create_user(email, role=User.Role.STUDENT, email_verified=True)
    StudentProfile.objects.create(user=u, full_name=name, institution=inst, career=Career.objects.first(), term=4,
                                  verified_at=timezone.now())
    return u


def make_company(email="empresa@test.com", premium=False, name="Empresa Test"):
    u = User.objects.create_user(email, PASSWORD, role=User.Role.COMPANY, email_verified=True)
    CompanyProfile.objects.create(user=u, name=name)
    if premium:
        from subscriptions.utils import activate_plan
        activate_plan(u, Plan.objects.get(slug="mensual"))
    return u


def make_project(owner, **kw):
    data = dict(
        owner=owner, title="Proyecto Demo", category=Category.objects.first(), summary="Resumen corto",
        problem="Problema", objective="Objetivo", justification="Porque sí", technologies="Django, Python",
        architecture="ARQUITECTURA_SECRETA", repo_url="https://github.com/demo/repo",
    )
    data.update(kw)
    p = Project.objects.create(**data)
    ProjectMember.objects.create(project=p, student=owner, role="lider", status="accepted")
    return p


def old(days):
    return timezone.now() - timedelta(days=days)
