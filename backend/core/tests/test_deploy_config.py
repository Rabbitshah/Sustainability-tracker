from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core.models import UploadedFile
from .helpers import client_for, make_user


class ProductionSurfaceTests(TestCase):
    def test_admin_and_browsable_api_login_are_gone(self):
        c = APIClient()
        for path in ("/admin/", "/api-auth/login/"):
            with self.subTest(path=path):
                r = c.get(path)
                self.assertEqual(r.status_code, 404)
                self.assertEqual(r["Content-Type"], "application/json")

    def test_api_answers_json_even_if_a_browser_asks_for_html(self):
        c = client_for(make_user("json@example.com"))
        r = c.get("/api/categories/", HTTP_ACCEPT="text/html")
        self.assertEqual(r["Content-Type"], "application/json")
        r = c.get("/api/categories/", HTTP_ACCEPT="text/html,*/*;q=0.8")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/json")


class ImportDisabledTests(TestCase):
    @override_settings(CSV_IMPORT_ENABLED=False)
    def test_upload_answers_503_json_and_stores_nothing_when_import_is_off(self):
        c = client_for(make_user("noimport@example.com"))
        f = SimpleUploadedFile("data.csv", b"date,category,value,unit\n", content_type="text/csv")
        r = c.post("/api/files/", {"file": f}, format="multipart")
        self.assertEqual(r.status_code, 503)
        self.assertIn("not available", r.json()["detail"])
        self.assertEqual(UploadedFile.objects.count(), 0)

    @override_settings(CSV_IMPORT_ENABLED=False)
    def test_everything_else_still_works_when_import_is_off(self):
        c = client_for(make_user("noimport2@example.com"))
        self.assertEqual(c.get("/api/files/").status_code, 200)
        self.assertEqual(c.get("/api/emissions/").status_code, 200)
