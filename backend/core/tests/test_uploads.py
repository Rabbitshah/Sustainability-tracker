import os
import shutil
import tempfile
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from kombu.exceptions import OperationalError

from core.conversions import CATEGORIES, calculate_co2e
from core.models import Company, EmissionRecord, UploadedFile
from core.tasks import process_uploaded_file
from .helpers import CAT, UNIT, client_for, make_user

_MEDIA = tempfile.mkdtemp()
TODAY = date.today().isoformat()
HEADER = "date,category,value,unit\n"


@override_settings(MEDIA_ROOT=_MEDIA, CELERY_TASK_ALWAYS_EAGER=True)
class UploadTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = make_user("up@example.com")
        self.c = client_for(self.user)

    def upload(self, content, name="data.csv", client=None, **extra):
        if isinstance(content, str):
            content = content.encode()
        f = SimpleUploadedFile(name, content, content_type="text/csv")
        return (client or self.c).post("/api/files/", {"file": f, **extra}, format="multipart")

    def fetch(self, response, client=None):
        """Eager mode runs the task during the POST; read the stored result back through the API."""
        return (client or self.c).get(f"/api/files/{response.data['id']}/").data

    def count(self):
        return EmissionRecord.objects.filter(company__owner=self.user).count()

    def assert_failed(self, content, expect, **kw):
        r = self.upload(content, **kw)
        self.assertEqual(r.status_code, 201, r.data)
        up = self.fetch(r)
        self.assertEqual(up["status"], "failed", up)
        self.assertIn(expect, up["error"])
        self.assertEqual(self.count(), 0, "a failed upload must import nothing")
        return up

    # ---- happy path
    def test_good_csv_imports_every_row_with_correct_co2e(self):
        rows = [f"{TODAY},{k},3.5,{v['unit']}" for k, v in CATEGORIES.items()]
        r = self.upload(HEADER + "\n".join(rows) + "\n")
        self.assertEqual(r.status_code, 201, r.data)
        up = self.fetch(r)
        self.assertEqual((up["status"], up["rows_imported"], up["error"]), ("processed", len(CATEGORIES), ""))
        for key in CATEGORIES:
            rec = EmissionRecord.objects.get(company__owner=self.user, category=key)
            self.assertEqual(rec.co2e_impact, calculate_co2e(key, "3.5"))

    def test_unit_column_is_optional_and_filled_from_the_category(self):
        self.upload(f"date,category,value\n{TODAY},{CAT},2\n")
        self.assertEqual(EmissionRecord.objects.get(company__owner=self.user).unit, UNIT)

    def test_header_case_bom_and_category_case_are_tolerated(self):
        self.upload("﻿Date, Category ,VALUE\n" + f"{TODAY},{CAT.upper()},2\n")
        self.assertEqual(EmissionRecord.objects.get(company__owner=self.user).category, CAT)

    # ---- all-or-nothing, same rules as the API
    def test_one_bad_row_imports_nothing_and_error_names_the_row(self):
        too_far = (datetime.now(timezone.utc).date() + timedelta(days=2)).isoformat()
        wrong_unit = "L" if UNIT != "L" else "kWh"
        bad_rows = {
            "negative value": f"{TODAY},{CAT},-5,{UNIT}",
            "zero value": f"{TODAY},{CAT},0,{UNIT}",
            "unknown category": f"{TODAY},banana,5,x",
            "wrong unit": f"{TODAY},{CAT},5,{wrong_unit}",
            "future date": f"{too_far},{CAT},5,{UNIT}",
            "bad date": f"not-a-date,{CAT},5,{UNIT}",
            "non-numeric value": f"{TODAY},{CAT},abc,{UNIT}",
        }
        for name, bad in bad_rows.items():
            with self.subTest(name):
                good = f"{TODAY},{CAT},1,{UNIT}"
                r = self.upload(HEADER + good + "\n" + good + "\n" + bad + "\n" + good + "\n")
                up = self.fetch(r)
                self.assertEqual(up["status"], "failed", up)
                self.assertIn("Row 4", up["error"])  # header = line 1, bad row = line 4
                self.assertEqual(self.count(), 0)

    def test_only_the_first_ten_row_errors_are_stored(self):
        up = self.assert_failed(HEADER + "".join(f"{TODAY},banana,1,x\n" for _ in range(15)), "15 invalid row(s)")
        self.assertEqual(up["error"].count("Row "), 10)
        self.assertIn("5 more", up["error"])

    # ---- content checks
    def test_missing_required_column_fails_with_a_clear_message(self):
        self.assert_failed(f"date,category,unit\n{TODAY},{CAT},{UNIT}\n", "Missing required column(s): value")

    def test_zero_byte_file_is_rejected_with_400(self):
        r = self.upload("")
        self.assertEqual(r.status_code, 400, r.data)
        self.assertIn("file", r.data)

    def test_file_with_only_blank_lines_fails_as_empty(self):
        self.assert_failed("\n\n\n", "File is empty")

    def test_header_only_file_fails(self):
        self.assert_failed(HEADER, "no data rows")

    def test_non_utf8_bytes_fail(self):
        self.assert_failed(b"date,category,value\n\xff\xfe\x00bad\n", "not valid UTF-8")

    def test_too_many_rows_fails(self):
        self.assert_failed(HEADER + f"{TODAY},{CAT},1,{UNIT}\n" * 5001, "Too many rows")

    def test_exactly_the_row_limit_is_accepted(self):
        r = self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n" * 5000)
        self.assertEqual(self.fetch(r)["status"], "processed")
        self.assertEqual(self.count(), 5000)

    # ---- request-level rejection
    def test_non_csv_extensions_are_rejected_with_a_file_error(self):
        for name in ("evil.exe", "bill.pdf", "data.csv.exe", "noext"):
            with self.subTest(name):
                r = self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n", name=name)
                self.assertEqual(r.status_code, 400, r.data)
                self.assertIn("file", r.data)
        self.assertEqual(UploadedFile.objects.count(), 0)

    def test_uppercase_csv_extension_is_accepted(self):
        self.assertEqual(self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n", name="DATA.CSV").status_code, 201)

    def test_oversize_file_is_rejected_with_400(self):
        big = HEADER + ("#" * 1000 + "\n") * 2100  # > 2 MB
        r = self.upload(big)
        self.assertEqual(r.status_code, 400, r.data)
        self.assertIn("file", r.data)
        self.assertEqual(UploadedFile.objects.count(), 0)

    def test_client_supplied_file_type_and_status_fields_are_ignored(self):
        r = self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n", file_type="pdf", status="processed",
                        rows_imported="99", error="hacked")
        self.assertEqual(r.status_code, 201, r.data)
        up = UploadedFile.objects.get(pk=r.data["id"])
        self.assertEqual(up.file_type, "csv")
        self.assertEqual((up.status, up.rows_imported, up.error), ("processed", 1, ""))  # real result, not client's

    # ---- task behaviour
    def test_running_the_task_twice_does_not_import_twice(self):
        r = self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n")
        self.assertEqual(self.count(), 1)
        process_uploaded_file(r.data["id"])
        process_uploaded_file(r.data["id"])
        self.assertEqual(self.count(), 1)

    def test_a_failed_upload_is_not_retried_by_a_second_run(self):
        r = self.upload(HEADER + f"{TODAY},banana,1,x\n")
        before = self.fetch(r)
        process_uploaded_file(r.data["id"])
        self.assertEqual(self.fetch(r), before)

    def test_task_for_a_missing_upload_does_not_raise(self):
        self.assertIsNone(process_uploaded_file(999999))

    def test_unexpected_crash_marks_the_upload_failed_instead_of_staying_pending(self):
        up = UploadedFile.objects.create(company=Company.objects.get(owner=self.user),
                                         file=SimpleUploadedFile("gone.csv", b"x"))
        up.file.delete(save=False)  # file vanished from disk: open() raises, not a UploadError
        process_uploaded_file(up.id)
        up.refresh_from_db()
        self.assertEqual(up.status, "failed")
        self.assertTrue(up.error)

    # ---- broker down (D-009)
    def test_broker_down_returns_503_with_a_detail_message(self):
        with patch("core.views.process_uploaded_file.delay", side_effect=OperationalError("broker down")):
            r = self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n")
        self.assertEqual(r.status_code, 503, r.data)
        self.assertTrue(r.data["detail"])

    def test_broker_down_leaves_no_upload_row_and_no_stored_file(self):
        with patch("core.views.process_uploaded_file.delay", side_effect=OperationalError("broker down")):
            self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n", name="orphan_check.csv")
        self.assertEqual(UploadedFile.objects.count(), 0)
        stored = [f for _, _, files in os.walk(_MEDIA) for f in files if f.startswith("orphan_check")]
        self.assertEqual(stored, [])
        self.assertEqual(self.count(), 0)

    # ---- isolation
    def test_b_cannot_see_a_upload_status_or_imported_rows(self):
        b = client_for(make_user("upb@example.com"))
        r = self.upload(HEADER + f"{TODAY},{CAT},1,{UNIT}\n")
        self.assertEqual(b.get(f"/api/files/{r.data['id']}/").status_code, 404)
        self.assertEqual(b.get("/api/files/").data, [])
        self.assertEqual(b.get("/api/emissions/").data, [])
