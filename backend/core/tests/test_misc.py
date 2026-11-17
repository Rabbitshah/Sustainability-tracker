from django.test import TestCase
from rest_framework.test import APIClient

from core.conversions import CATEGORIES
from .helpers import client_for, make_user


class MiscEndpointTests(TestCase):
    def test_unknown_api_url_returns_json_404_with_detail(self):
        r = APIClient().get("/api/this-route-does-not-exist/")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r["Content-Type"], "application/json")
        self.assertIn("detail", r.json())

    def test_health_is_public(self):
        r = APIClient().get("/api/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"status": "ok"})

    def test_categories_lists_every_category_with_unit_and_factor(self):
        rows = {x["key"]: x for x in client_for(make_user("m@example.com")).get("/api/categories/").data}
        self.assertEqual(set(rows), set(CATEGORIES))
        for key, spec in CATEGORIES.items():
            self.assertEqual(rows[key]["unit"], spec["unit"])
            self.assertEqual(rows[key]["factor"], float(spec["factor"]))
