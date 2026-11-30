from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.testutils import base_data, make_company, make_student
from notifications.models import Notification

from .models import Application, Challenge


def challenge_data(**kw):
    d = {"title": "Inventario", "modality": "integradora", "description": "d", "objectives": "o",
         "skills_required": "Django", "team_size": 3, "deadline": (timezone.localdate() + timedelta(days=10)).isoformat()}
    d.update(kw)
    return d


class ChallengeTests(TestCase):
    def setUp(self):
        base_data()

    def test_primer_reto_gratis_luego_requiere_pro(self):
        co = make_company()
        self.client.force_login(co)
        self.client.post(reverse("challenges:create"), challenge_data())
        self.assertTrue(Challenge.objects.get().is_free)
        r = self.client.get(reverse("challenges:create"))
        self.assertRedirects(r, reverse("subscriptions:plans"))
        self.client.post(reverse("subscriptions:checkout", args=["mensual"]))
        self.client.post(reverse("challenges:create"), challenge_data(title="Segundo"))
        self.assertEqual(Challenge.objects.count(), 2)

    def test_fecha_pasada_invalida(self):
        self.client.force_login(make_company())
        r = self.client.post(reverse("challenges:create"), challenge_data(deadline="2020-01-01"))
        self.assertContains(r, "no puede estar en el pasado")

    def test_postulacion_en_equipo_y_respuesta(self):
        co = make_company()
        ch = Challenge.objects.create(company=co, **{k: v for k, v in challenge_data().items() if k != "deadline"},
                                      deadline=timezone.localdate() + timedelta(days=5))
        s1 = make_student()
        s2 = make_student("dos@utectulancingo.edu.mx", "Dos")
        self.client.force_login(s1)
        r = self.client.post(reverse("challenges:apply", args=[ch.pk]), {"proposal": "Lo resolvemos", "team_emails": "noexiste@x.com"})
        self.assertContains(r, "no tienen cuenta")
        self.client.post(reverse("challenges:apply", args=[ch.pk]), {"proposal": "Lo resolvemos", "team_emails": s2.email})
        app = Application.objects.get()
        self.assertIn(s2, app.team.all())
        self.assertTrue(Notification.objects.filter(recipient=co, kind="application").exists())
        # El compañero no puede postularse otra vez al mismo reto
        self.client.force_login(s2)
        self.assertRedirects(self.client.get(reverse("challenges:apply", args=[ch.pk])), reverse("challenges:detail", args=[ch.pk]))
        # La empresa acepta
        self.client.force_login(co)
        self.client.post(reverse("challenges:applications", args=[ch.pk]), {"application": app.pk, "action": "accept", "note": "¡Bienvenidos!"})
        app.refresh_from_db()
        self.assertEqual(app.status, "accepted")
        self.assertEqual(Notification.objects.filter(kind="application", recipient__in=[s1, s2]).count(), 3)

    def test_reto_cerrado_no_acepta(self):
        co = make_company()
        ch = Challenge.objects.create(company=co, title="x", description="d", objectives="o", skills_required="a",
                                      modality="empleo", deadline=timezone.localdate() + timedelta(days=5), status="closed")
        self.client.force_login(make_student())
        self.assertRedirects(self.client.get(reverse("challenges:apply", args=[ch.pk])), reverse("challenges:detail", args=[ch.pk]))
