"""What the React frontend sends and reads today. If one of these fails, either the backend
changed under the UI or the UI must be updated. Keep in sync with the files named in comments."""
from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.conversions import CATEGORIES, calculate_co2e
from .helpers import client_for, make_user

# keep in sync with Logs.tsx `categoryToBackend` (UI "Travel" is sent as "Transport")
LOGS_TSX_CATEGORIES = ["Transport", "Energy", "Waste"]
VALUE = 8.68  # Logs.tsx sends a JSON number rounded to 2 decimals


def logs_tsx_payload(category, value=VALUE):
    # keep in sync with Logs.tsx handleSave: category, value, date (YYYY-MM-DD). No unit, no company.
    return {"category": category, "value": value, "date": date.today().isoformat()}


class LogsPayloadContractTests(TestCase):
    def setUp(self):
        self.user = make_user("ui@example.com")
        self.c = client_for(self.user)

    def test_every_ui_category_is_saved_with_server_derived_unit_and_co2e(self):
        for name in LOGS_TSX_CATEGORIES:
            with self.subTest(ui_category=name):
                key = name.lower()
                self.assertIn(key, CATEGORIES)
                r = self.c.post("/api/emissions/", logs_tsx_payload(name), format="json")
                self.assertEqual(r.status_code, 201, r.data)
                self.assertEqual(r.data["category"], key)
                self.assertEqual(r.data["unit"], CATEGORIES[key]["unit"])
                self.assertEqual(Decimal(r.data["co2e_impact"]), calculate_co2e(key, str(VALUE)))

    def test_zero_value_from_bike_walk_is_rejected_today(self):
        # Logs.tsx sends value 0 for "Bike/Walk" (and distance 0). The API rejects it (value > 0).
        # Known mismatch, see bugs.md "Frontend contract audit"; the UI must handle it in a later day.
        r = self.c.post("/api/emissions/", logs_tsx_payload("Transport", 0), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("value", r.data)

    def test_record_decimals_are_json_strings_so_the_ui_must_convert_them(self):
        # Logs.tsx calls .toFixed() on these without Number(): that only works if they are numbers.
        r = self.c.post("/api/emissions/", logs_tsx_payload("Energy"), format="json")
        row = self.c.get("/api/emissions/").data[0]
        self.assertIsInstance(row["value"], str)
        self.assertIsInstance(row["co2e_impact"], str)
        self.assertEqual(r.status_code, 201)

    def test_categories_endpoint_has_the_keys_logs_tsx_reads(self):
        # keep in sync with services/emissions.ts CategoryInfo and Logs.tsx / Dashboard.tsx
        rows = self.c.get("/api/categories/").data
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(set(row), {"key", "label", "unit", "factor", "source", "source_url"})
            self.assertIsInstance(row["factor"], float)


class DashboardKpiContractTests(TestCase):
    def setUp(self):
        self.c = client_for(make_user("dash@example.com"))
        for name in LOGS_TSX_CATEGORIES:
            self.c.post("/api/emissions/", logs_tsx_payload(name), format="json")

    def test_total_has_total_emissions(self):  # Dashboard.tsx TotalKpiResponse
        self.assertIn("total_emissions", self.c.get("/api/kpis/total/").data)

    def test_category_rows_have_category_and_numeric_value(self):  # Dashboard.tsx CategoryKpiResponse
        rows = self.c.get("/api/kpis/category/").data
        self.assertEqual({r["category"] for r in rows}, {n.lower() for n in LOGS_TSX_CATEGORIES})
        for r in rows:
            self.assertEqual(set(r), {"category", "value"})
            float(r["value"])

    def test_monthly_rows_have_a_yyyy_mm_dd_month_and_value(self):  # Dashboard.tsx uses month.slice(0, 7)
        rows = self.c.get("/api/kpis/monthly/").data
        self.assertEqual(set(rows[0]), {"month", "value"})
        self.assertRegex(rows[0]["month"], r"^\d{4}-\d{2}-\d{2}$")

    def test_ai_advice_has_a_message_string(self):  # Dashboard.tsx AdviceResponse, AIInsights.tsx
        self.assertIsInstance(self.c.get("/api/kpis/ai_advice/").data["message"], str)
