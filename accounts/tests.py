import re

from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import SimulatedEmail
from core.testutils import PASSWORD, base_data, make_company, make_student, old

from .models import EmailCode, User


def last_code(email):
    body = SimulatedEmail.objects.filter(to=email).first().body
    return re.search(r"\b(\d{6})\b", body).group(1)


DB_EMAIL = override_settings(EMAIL_BACKEND="core.email_backend.DatabaseEmailBackend")


@DB_EMAIL
class StudentAccessTests(TestCase):
    def setUp(self):
        base_data()

    def test_rechaza_correo_personal(self):
        r = self.client.post(reverse("accounts:student_start"), {"email": "alguien@gmail.com"})
        self.assertContains(r, "correos personales no se aceptan")
        self.assertEqual(EmailCode.objects.count(), 0)

    def test_rechaza_dominio_fuera_de_lista_blanca(self):
        r = self.client.post(reverse("accounts:student_start"), {"email": "x@otrauni.edu.mx"})
        self.assertContains(r, "no está en la lista")

    def test_registro_completo_con_codigo(self):
        email = "nuevo@utectulancingo.edu.mx"
        r = self.client.post(reverse("accounts:student_start"), {"email": email})
        self.assertRedirects(r, reverse("accounts:student_code"))
        code = last_code(email)
        r = self.client.post(reverse("accounts:student_code"), {"code": code})
        self.assertRedirects(r, reverse("accounts:profile_edit"))
        user = User.objects.get(email=email)
        self.assertTrue(user.is_student)
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.student_profile.is_verified)

    def test_subdominio_valido(self):
        r = self.client.post(reverse("accounts:student_start"), {"email": "a@alumnos.utectulancingo.edu.mx"})
        self.assertRedirects(r, reverse("accounts:student_code"))

    def test_codigo_incorrecto_y_limite_de_intentos(self):
        email = "nuevo@utectulancingo.edu.mx"
        self.client.post(reverse("accounts:student_start"), {"email": email})
        for _ in range(5):
            r = self.client.post(reverse("accounts:student_code"), {"code": "000000"})
        r = self.client.post(reverse("accounts:student_code"), {"code": last_code(email)})
        self.assertContains(r, "Demasiados intentos")
        self.assertFalse(User.objects.filter(email=email).exists())

    def test_revalidacion_despues_de_6_meses(self):
        u = make_student()
        u.student_profile.verified_at = old(200)
        u.student_profile.save()
        self.client.force_login(u)
        r = self.client.get(reverse("projects:feed"))
        self.assertRedirects(r, reverse("accounts:revalidate"))
        # El egresado conserva acceso sin revalidar
        u.student_profile.graduated = True
        u.student_profile.save()
        self.assertEqual(self.client.get(reverse("projects:feed")).status_code, 200)


@DB_EMAIL
class CompanyAccessTests(TestCase):
    def setUp(self):
        base_data()

    def test_registro_y_confirmacion_de_correo(self):
        r = self.client.post(reverse("accounts:company_register"), {
            "name": "Mi Pyme", "kind": "negocio", "email": "pyme@correo.com",
            "password1": PASSWORD, "password2": PASSWORD, "accept_terms": "on",
        })
        self.assertRedirects(r, reverse("accounts:company_verify"))
        # Sin confirmar no puede explorar
        self.assertRedirects(self.client.get(reverse("projects:feed")), reverse("accounts:company_verify"))
        r = self.client.post(reverse("accounts:company_verify"), {"code": last_code("pyme@correo.com")})
        self.assertRedirects(r, reverse("core:dashboard"))
        self.assertEqual(self.client.get(reverse("projects:feed")).status_code, 200)

    def test_login_y_estudiante_no_usa_contrasena(self):
        make_company()
        r = self.client.post(reverse("accounts:company_login"), {"email": "empresa@test.com", "password": PASSWORD})
        self.assertRedirects(r, reverse("core:dashboard"))
        self.client.logout()
        make_student()
        r = self.client.post(reverse("accounts:company_login"), {"email": "alumno@utectulancingo.edu.mx", "password": "x"})
        self.assertContains(r, "sin contraseña")

    def test_recuperacion_de_contrasena(self):
        make_company()
        self.client.post(reverse("accounts:password_reset"), {"email": "empresa@test.com"})
        body = SimulatedEmail.objects.get(to="empresa@test.com").body
        link = re.search(r"http://testserver(/\S+)", body).group(1)
        r = self.client.get(link, follow=True)
        self.assertContains(r, "Crea una contraseña nueva")
        r = self.client.post(r.redirect_chain[-1][0], {"new_password1": "OtraClave987!", "new_password2": "OtraClave987!"})
        self.assertRedirects(r, reverse("accounts:password_reset_complete"))
        self.assertTrue(self.client.login(email="empresa@test.com", password="OtraClave987!"))

    def test_solicitud_de_verificacion_y_aprobacion(self):
        co = make_company()
        admin = User.objects.create_superuser("admin@test.com", PASSWORD)
        self.client.force_login(co)
        r = self.client.post(reverse("accounts:company_verification"), {"rfc": "abc", "website": ""})
        self.assertContains(r, "formato válido")
        self.client.post(reverse("accounts:company_verification"), {"rfc": "TVA200101AB1", "website": "https://a.com"})
        co.company_profile.refresh_from_db()
        self.assertEqual(co.company_profile.verification_status, "pending")
        self.client.force_login(admin)
        self.client.post(reverse("core:review_company", args=[co.company_profile.pk]), {"action": "approve"})
        co.company_profile.refresh_from_db()
        self.assertTrue(co.company_profile.is_verified)
