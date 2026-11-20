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

    def test_categories_lists_every_category_with_label_unit_and_factor(self):
        rows = {x["key"]: x for x in client_for(make_user("m@example.com")).get("/api/categories/").data}
        self.assertEqual(set(rows), set(CATEGORIES))
        for key, spec in CATEGORIES.items():
            self.assertEqual(rows[key]["label"], spec["label"])
            self.assertEqual(rows[key]["unit"], spec["unit"])
            self.assertEqual(rows[key]["factor"], float(spec["factor"]))
            self.assertEqual(rows[key]["source"], spec["source"])
            self.assertEqual(rows[key]["source_url"], spec["source_url"])

    def test_every_category_has_a_non_empty_display_label(self):
        # The frontend keeps no label map: a missing label would show a blank card.
        for key, spec in CATEGORIES.items():
            with self.subTest(category=key):
                self.assertTrue(spec["label"].strip())

    def test_every_category_has_a_source_and_https_source_url(self):
        rows = client_for(make_user("src@example.com")).get("/api/categories/").data
        for row in rows:
            with self.subTest(category=row["key"]):
                self.assertTrue(row["source"].strip())
                self.assertTrue(row["source_url"].startswith("https://"))
