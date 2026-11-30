from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.testutils import base_data, make_company, make_student

from .models import Payment, Subscription
from .utils import has_premium


class SubscriptionTests(TestCase):
    def setUp(self):
        base_data()
        self.co = make_company()
        self.client.force_login(self.co)

    def test_compra_simulada(self):
        self.assertFalse(has_premium(self.co))
        r = self.client.post(reverse("subscriptions:checkout", args=["mensual"]))
        pay = Payment.objects.get()
        self.assertRedirects(r, reverse("subscriptions:success", args=[pay.reference]))
        self.assertTrue(has_premium(self.co))
        self.assertTrue(pay.reference.startswith("SIM-"))

    def test_renovar_suma_periodo(self):
        self.client.post(reverse("subscriptions:checkout", args=["mensual"]))
        end1 = Subscription.objects.get().end_date
        self.client.post(reverse("subscriptions:checkout", args=["mensual"]))
        self.assertEqual(Subscription.objects.count(), 1)
        self.assertEqual((Subscription.objects.get().end_date - end1).days, 30)

    def test_cambio_de_plan(self):
        self.client.post(reverse("subscriptions:checkout", args=["mensual"]))
        self.client.post(reverse("subscriptions:checkout", args=["anual"]))
        self.assertEqual(Subscription.objects.filter(status="active").get().plan.slug, "anual")

    def test_cancelar_conserva_hasta_fin_de_periodo(self):
        self.client.post(reverse("subscriptions:checkout", args=["mensual"]))
        self.client.post(reverse("subscriptions:cancel"))
        sub = Subscription.objects.get()
        self.assertEqual(sub.status, "cancelled")
        self.assertTrue(has_premium(self.co))
        sub.end_date = timezone.now() - timedelta(minutes=1)
        sub.save()
        self.assertFalse(has_premium(self.co))

    def test_estudiante_no_puede_pagar(self):
        self.client.force_login(make_student())
        self.assertRedirects(self.client.get(reverse("subscriptions:checkout", args=["mensual"])), reverse("core:dashboard"))
