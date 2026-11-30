from django.test import TestCase

from core.testutils import PASSWORD, base_data, make_company, make_project, make_student


class ApiTests(TestCase):
    def setUp(self):
        base_data()
        make_project(make_student())

    def token(self, email):
        r = self.client.post("/api/token/", {"email": email, "password": PASSWORD})
        self.assertEqual(r.status_code, 200)
        return r.json()["access"]

    def test_requiere_autenticacion(self):
        self.assertEqual(self.client.get("/api/proyectos/").status_code, 401)

    def test_empresa_gratis_no_recibe_ficha(self):
        make_company()
        r = self.client.get("/api/proyectos/", HTTP_AUTHORIZATION=f"Bearer {self.token('empresa@test.com')}")
        item = r.json()["results"][0]
        self.assertNotIn("architecture", item)
        self.assertNotIn("repo_url", item)

    def test_empresa_pro_recibe_ficha(self):
        make_company(premium=True)
        r = self.client.get("/api/proyectos/", HTTP_AUTHORIZATION=f"Bearer {self.token('empresa@test.com')}")
        self.assertEqual(r.json()["results"][0]["architecture"], "ARQUITECTURA_SECRETA")
        me = self.client.get("/api/yo/", HTTP_AUTHORIZATION=f"Bearer {self.token('empresa@test.com')}").json()
        self.assertTrue(me["premium"])
