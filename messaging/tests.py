from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.testutils import base_data, make_company, make_student

from .models import Conversation, Interview


class MessagingTests(TestCase):
    def setUp(self):
        base_data()
        self.student = make_student()

    def test_contacto_requiere_pro(self):
        self.client.force_login(make_company())
        r = self.client.get(reverse("messaging:start", args=[self.student.pk]))
        self.assertRedirects(r, reverse("subscriptions:plans"))

    def test_flujo_completo_contacto_y_entrevista(self):
        co = make_company(premium=True)
        self.client.force_login(co)
        self.client.post(reverse("messaging:start", args=[self.student.pk]), {"subject": "Hola", "body": "Nos interesa tu perfil"})
        conv = Conversation.objects.get()
        r = self.client.get(reverse("messaging:conversation", args=[conv.pk]))
        self.assertNotContains(r, self.student.email)  # privado hasta que responda
        self.client.force_login(self.student)
        self.client.post(reverse("messaging:conversation", args=[conv.pk]), {"body": "¡Claro!"})
        self.client.force_login(co)
        r = self.client.get(reverse("messaging:conversation", args=[conv.pk]))
        self.assertContains(r, self.student.email)
        when = (timezone.localtime() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        self.client.post(reverse("messaging:interview_create", args=[conv.pk]),
                         {"scheduled_at": when, "duration_minutes": 30, "mode": "video", "location": "https://meet.google.com/x"})
        interview = Interview.objects.get()
        self.client.force_login(self.student)
        self.client.post(reverse("messaging:interview_reply", args=[interview.pk]), {"action": "accept", "reply": "Ahí estaré"})
        interview.refresh_from_db()
        self.assertEqual(interview.status, "accepted")

    def test_tercero_no_ve_conversacion(self):
        co = make_company(premium=True)
        conv = Conversation.objects.create(company=co, student=self.student, subject="x")
        self.client.force_login(make_student("intruso@utectulancingo.edu.mx"))
        self.assertRedirects(self.client.get(reverse("messaging:conversation", args=[conv.pk])), reverse("messaging:inbox"))
