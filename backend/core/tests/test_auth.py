from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import Company
from .helpers import PASSWORD, make_user


class RegisterTests(TestCase):
    def setUp(self):
        self.c = APIClient()

    def register(self, email, password=PASSWORD):
        return self.c.post("/api/accounts/register/", {"email": email, "password": password}, format="json")

    def test_register_returns_tokens_and_creates_a_company(self):
        r = self.register("new@example.com")
        self.assertEqual(r.status_code, 201)
        self.assertIn("access", r.data)
        self.assertIn("refresh", r.data)
        self.assertTrue(Company.objects.filter(owner__email="new@example.com").exists())

    def test_duplicate_email_is_rejected_even_with_different_case(self):
        self.register("dup@example.com")
        self.assertEqual(self.register("dup@example.com").status_code, 400)
        self.assertEqual(self.register("DUP@Example.com").status_code, 400)
        self.assertEqual(User.objects.filter(email__iexact="dup@example.com").count(), 1)

    def test_weak_password_is_rejected_with_a_password_field_error(self):
        r = self.register("weak@example.com", "1")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.data)
        self.assertFalse(User.objects.filter(email="weak@example.com").exists())

    def test_email_is_stored_lowercase(self):
        self.register("MiXed@Example.com")
        self.assertTrue(User.objects.filter(username="mixed@example.com").exists())


class LoginTests(TestCase):
    def setUp(self):
        self.c = APIClient()
        make_user("login@example.com")

    def login(self, username, password=PASSWORD, path="/api/auth/login/"):
        return self.c.post(path, {"username": username, "password": password}, format="json")

    def test_login_works_with_email_in_any_case_on_both_routes(self):
        for path in ("/api/auth/login/", "/api/accounts/login/"):
            for name in ("login@example.com", "LOGIN@Example.COM"):
                with self.subTest(path=path, name=name):
                    r = self.login(name, path=path)
                    self.assertEqual(r.status_code, 200)
                    self.assertIn("refresh", r.data)

    def test_wrong_password_returns_401(self):
        self.assertEqual(self.login("login@example.com", "wrong-pass").status_code, 401)

    def test_refresh_token_returns_a_new_access_token(self):
        refresh = self.login("login@example.com").data["refresh"]
        r = self.c.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)


class AnonymousAccessTests(TestCase):
    def test_anonymous_requests_to_protected_endpoints_return_401(self):
        c = APIClient()
        for path in ("/api/emissions/", "/api/files/", "/api/companies/", "/api/kpis/total/",
                     "/api/kpis/category/", "/api/kpis/monthly/", "/api/kpis/ai_advice/", "/api/kpis/comparison/",
                     "/api/kpis/download_report/"):
            with self.subTest(path=path):
                self.assertEqual(c.get(path).status_code, 401)

    def test_categories_endpoint_requires_login(self):
        # Documents today's behavior: it is NOT public (default IsAuthenticated applies).
        c = APIClient()
        self.assertEqual(c.get("/api/categories/").status_code, 401)
        c.force_authenticate(user=make_user("cat@example.com"))
        self.assertEqual(c.get("/api/categories/").status_code, 200)
