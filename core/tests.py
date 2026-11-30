"""Recorrido de humo: todas las páginas responden para cada rol."""
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from challenges.models import Challenge
from messaging.models import Conversation
from projects.models import Project


class SmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        import io
        call_command("seed_demo", stdout=io.StringIO())

    def assert_ok(self, urls):
        for url in urls:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, f"{url} devolvió {r.status_code}")

    def test_paginas_publicas(self):
        self.assert_ok([reverse("core:home"), reverse("accounts:choose_login"), reverse("accounts:student_start"),
                        reverse("accounts:company_login"), reverse("accounts:company_register"),
                        reverse("accounts:password_reset"), reverse("core:inbox")])

    def test_paginas_estudiante(self):
        u = User.objects.get(email="estudiante@utectulancingo.edu.mx")
        self.client.force_login(u)
        p = Project.objects.filter(owner=u).first()
        c = Challenge.objects.last()
        conv = Conversation.objects.filter(student=u).first()
        self.assert_ok([
            reverse("core:dashboard"), reverse("projects:feed"), reverse("projects:mine"), reverse("projects:create"),
            reverse("projects:invitations"), p.get_absolute_url(), reverse("projects:edit", args=[p.pk]),
            reverse("projects:gallery", args=[p.pk]), reverse("projects:stages", args=[p.pk]), reverse("projects:team", args=[p.pk]),
            reverse("projects:delete", args=[p.pk]), reverse("challenges:board"), c.get_absolute_url(),
            reverse("challenges:my_applications"), reverse("challenges:apply", args=[Challenge.objects.first().pk]),
            reverse("messaging:inbox"), reverse("messaging:conversation", args=[conv.pk]), reverse("messaging:interviews"),
            reverse("notifications:index"), reverse("accounts:profile_edit"), reverse("subscriptions:plans"),
            reverse("accounts:student_public", args=[u.student_profile.pk]),
            reverse("accounts:company_public", args=[c.company.company_profile.pk]),
            reverse("projects:feed") + "?q=sade&status=prototipo",
        ])

    def test_paginas_empresa_pro(self):
        u = User.objects.get(email="pro@demo.com")
        self.client.force_login(u)
        p = Project.objects.first()
        c = u.challenges.first()
        conv = Conversation.objects.filter(company=u).first()
        student = User.objects.get(email="estudiante@utectulancingo.edu.mx")
        self.assert_ok([
            reverse("core:dashboard"), reverse("projects:feed"), reverse("projects:saved"), p.get_absolute_url(),
            reverse("challenges:mine"), reverse("challenges:create"), reverse("challenges:edit", args=[c.pk]),
            reverse("challenges:applications", args=[c.pk]), reverse("subscriptions:plans"), reverse("subscriptions:mine"),
            reverse("subscriptions:checkout", args=["anual"]), reverse("messaging:inbox"),
            reverse("messaging:conversation", args=[conv.pk]), reverse("messaging:interview_create", args=[conv.pk]),
            reverse("messaging:start", args=[student.pk]), reverse("accounts:company_verification"),
            reverse("accounts:profile_edit"), reverse("notifications:index"), "/api/proyectos/", "/api/retos/",
        ])

    def test_paginas_empresa_gratis_y_admin(self):
        self.client.force_login(User.objects.get(email="empresa@demo.com"))
        self.assert_ok([reverse("core:dashboard"), reverse("projects:feed"), Project.objects.first().get_absolute_url(),
                        reverse("challenges:create"), reverse("subscriptions:checkout", args=["mensual"])])
        self.client.force_login(User.objects.get(email="admin@nexo.local"))
        self.assert_ok([reverse("core:admin_panel"), reverse("core:activity"), "/admin/", "/admin/projects/project/",
                        "/admin/accounts/user/", "/admin/accounts/institution/"])
        self.assertRedirects(self.client.get(reverse("core:dashboard")), reverse("core:admin_panel"))
