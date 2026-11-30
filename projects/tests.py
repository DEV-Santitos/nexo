from django.test import TestCase
from django.urls import reverse

from core.testutils import base_data, make_company, make_project, make_student
from notifications.models import Notification

from .models import Project, ProjectMember


class ProjectTests(TestCase):
    def setUp(self):
        _, _, self.cat = base_data()
        self.student = make_student()
        self.project = make_project(self.student)

    def test_estudiante_publica_proyecto(self):
        self.client.force_login(self.student)
        r = self.client.post(reverse("projects:create"), {
            "title": "Nuevo", "category": self.cat.pk, "status": "prototipo", "summary": "Resumen",
            "problem": "p", "objective": "o", "justification": "j", "technologies": "Django",
            "technical_visibility": "premium", "links_visibility": "premium", "is_published": "on", "my_role": "backend",
        })
        p = Project.objects.get(title="Nuevo")
        self.assertRedirects(r, p.get_absolute_url())
        self.assertTrue(p.members.filter(student=self.student, role="backend", status="accepted").exists())

    def test_empresa_gratis_no_ve_ficha_tecnica_ni_repositorio(self):
        co = make_company()
        self.client.force_login(co)
        r = self.client.get(self.project.get_absolute_url())
        self.assertNotContains(r, "ARQUITECTURA_SECRETA")
        self.assertNotContains(r, "github.com/demo/repo")
        self.assertContains(r, "Desbloquear con Pro")

    def test_empresa_pro_ve_todo_y_se_notifica_la_vista(self):
        co = make_company(premium=True)
        self.client.force_login(co)
        r = self.client.get(self.project.get_absolute_url())
        self.assertContains(r, "ARQUITECTURA_SECRETA")
        self.assertContains(r, "github.com/demo/repo")
        self.assertEqual(Notification.objects.filter(recipient=self.student, kind="view").count(), 1)
        self.client.get(self.project.get_absolute_url())  # misma empresa el mismo día: no duplica
        self.assertEqual(Notification.objects.filter(recipient=self.student, kind="view").count(), 1)

    def test_enlaces_privados_ni_para_pro(self):
        self.project.links_visibility = "privado"
        self.project.save()
        self.client.force_login(make_company(premium=True))
        self.assertNotContains(self.client.get(self.project.get_absolute_url()), "github.com/demo/repo")

    def test_ficha_publica_la_ve_cualquiera(self):
        self.project.technical_visibility = "publico"
        self.project.save()
        self.client.force_login(make_company())
        self.assertContains(self.client.get(self.project.get_absolute_url()), "ARQUITECTURA_SECRETA")

    def test_guardar_para_despues_notifica(self):
        co = make_company()
        self.client.force_login(co)
        self.client.post(reverse("projects:toggle_save", args=[self.project.pk]))
        self.assertTrue(co.saved_projects.filter(project=self.project).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.student, kind="save").exists())
        self.client.post(reverse("projects:toggle_save", args=[self.project.pk]))
        self.assertFalse(co.saved_projects.exists())

    def test_borrador_no_visible_para_otros(self):
        self.project.is_published = False
        self.project.save()
        self.client.force_login(make_company(premium=True))
        self.assertRedirects(self.client.get(self.project.get_absolute_url()), reverse("projects:feed"))

    def test_solo_el_autor_edita(self):
        other = make_student("otro@utectulancingo.edu.mx")
        self.client.force_login(other)
        r = self.client.get(reverse("projects:edit", args=[self.project.pk]))
        self.assertRedirects(r, self.project.get_absolute_url())

    def test_equipo_invitacion_y_consentimiento(self):
        mate = make_student("mate@utectulancingo.edu.mx", "Compañero")
        self.client.force_login(self.student)
        self.client.post(reverse("projects:team", args=[self.project.pk]), {"email": mate.email, "role": "frontend"})
        m = ProjectMember.objects.get(student=mate)
        self.assertEqual(m.status, "pending")
        self.assertNotIn(mate, [x.student for x in self.project.accepted_members])
        self.client.force_login(mate)
        self.client.post(reverse("projects:invitations"), {"membership": m.pk, "action": "accept"})
        m.refresh_from_db()
        self.assertEqual(m.status, "accepted")
        # Aparece en el portafolio del compañero
        r = self.client.get(reverse("accounts:student_public", args=[mate.student_profile.pk]))
        self.assertContains(r, self.project.title)

    def test_comentarios_solo_pro_o_equipo(self):
        free = make_company()
        self.client.force_login(free)
        self.client.post(reverse("projects:comment", args=[self.project.pk]), {"body": "Hola"})
        self.assertEqual(self.project.comments.count(), 0)
        self.client.force_login(make_company("pro@test.com", premium=True))
        self.client.post(reverse("projects:comment", args=[self.project.pk]), {"body": "¿Qué base de datos usan?"})
        self.assertEqual(self.project.comments.count(), 1)
        self.assertTrue(Notification.objects.filter(recipient=self.student, kind="comment").exists())

    def test_filtros_del_feed(self):
        make_project(self.student, title="App de Kotlin", technologies="Kotlin", status="finalizado")
        self.client.force_login(self.student)
        r = self.client.get(reverse("projects:feed"), {"q": "kotlin"})
        self.assertContains(r, "App de Kotlin")
        self.assertNotContains(r, "Proyecto Demo")
        r = self.client.get(reverse("projects:feed"), {"status": "finalizado"})
        self.assertEqual(r.context["total"], 1)
