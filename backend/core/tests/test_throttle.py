"""Login, refresh and register are rate limited (DRF ScopedRateThrottle). The limit 10 is hard-coded
here on purpose: if the production rate is raised, these tests fail."""
import time
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from .helpers import PASSWORD, make_user

LIMIT = 10


class ThrottleTestBase(TestCase):
    def setUp(self):
        cache.clear()
        self.c = APIClient()

    def tearDown(self):
        cache.clear()

    def login(self, password, path="/api/auth/login/"):
        return self.c.post(path, {"username": "thr@example.com", "password": password}, format="json")

    def register(self, n):
        return self.c.post("/api/accounts/register/",
                           {"email": f"new{n}@example.com", "password": PASSWORD}, format="json")


class LoginThrottleTests(ThrottleTestBase):
    def setUp(self):
        super().setUp()
        make_user("thr@example.com")

    def test_eleventh_wrong_login_in_a_minute_is_429(self):
        for i in range(10):
            self.assertEqual(self.login("wrong-pass").status_code, 401, i)
        self.assertEqual(self.login("wrong-pass").status_code, 429)

    def test_correct_login_works_again_after_the_window(self):
        for _ in range(10):
            self.login("wrong-pass")
        self.assertEqual(self.login(PASSWORD).status_code, 429)  # locked out, even with the right password
        with patch.object(ScopedRateThrottle, "timer", return_value=time.time() + 61):
            self.assertEqual(self.login(PASSWORD).status_code, 200)

    def test_both_login_routes_share_one_counter(self):
        for i in range(10):
            path = "/api/auth/login/" if i % 2 else "/api/accounts/login/"
            self.assertEqual(self.login("wrong-pass", path=path).status_code, 401)
        self.assertEqual(self.login("wrong-pass", path="/api/auth/login/").status_code, 429)
        self.assertEqual(self.login("wrong-pass", path="/api/accounts/login/").status_code, 429)

    def test_refresh_is_limited_on_its_own_counter(self):
        refresh = self.login(PASSWORD).data["refresh"]
        for i in range(10):
            r = self.c.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
            self.assertEqual(r.status_code, 200, i)
        r = self.c.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(r.status_code, 429)
        self.assertEqual(self.login(PASSWORD).status_code, 200)  # login counter is separate


class RegisterThrottleTests(ThrottleTestBase):
    def test_eleventh_register_in_a_minute_is_429(self):
        for n in range(10):
            self.assertEqual(self.register(n).status_code, 201, n)
        self.assertEqual(self.register(10).status_code, 429)

    def test_register_does_not_use_the_login_counter(self):
        make_user("thr@example.com")
        for n in range(10):
            self.register(n)
        self.assertEqual(self.login(PASSWORD).status_code, 200)
