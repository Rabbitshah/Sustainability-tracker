import re
import zlib
from base64 import a85decode
from decimal import Decimal

from django.test import TestCase

from core.models import Company, EmissionRecord
from core.utils import NO_DATA_MESSAGE
from .helpers import CAT, UNIT, client_for, last_month_day, make_user, post_record


def rows(response):
    data = response.data
    return data["results"] if isinstance(data, dict) and "results" in data else data


def pdf_text(content):
    """Decode reportlab's ASCII85+Flate streams so we can search the text drawn on the page."""
    out = b""
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", content, re.S):
        raw = m.group(1).strip()
        try:
            out += zlib.decompress(a85decode(raw[:-2])) if raw.endswith(b"~>") else raw
        except Exception:
            out += raw
    return out.decode("latin-1")


class IsolationTestBase(TestCase):
    def setUp(self):
        self.a_user, self.b_user = make_user("a@example.com"), make_user("b@example.com")
        self.a, self.b = client_for(self.a_user), client_for(self.b_user)
        self.rec = post_record(self.a, "100").data  # A's record


class RecordIsolationTests(IsolationTestBase):
    def test_b_cannot_read_update_or_delete_a_record(self):
        url = f"/api/emissions/{self.rec['id']}/"
        self.assertEqual(self.b.get(url).status_code, 404)
        self.assertEqual(self.b.patch(url, {"value": "1"}, format="json").status_code, 404)
        self.assertEqual(self.b.delete(url).status_code, 404)
        self.assertEqual(EmissionRecord.objects.get(pk=self.rec["id"]).value, Decimal("100"))

    def test_b_list_does_not_contain_a_records(self):
        self.assertEqual(len(rows(self.b.get("/api/emissions/"))), 0)
        self.assertEqual(len(rows(self.a.get("/api/emissions/"))), 1)

    def test_client_cannot_set_company_or_co2e_on_create(self):
        b_company = Company.objects.get(owner=self.b_user).id
        r = self.a.post("/api/emissions/", {"date": "2024-01-01", "category": CAT, "value": "10",
                                            "unit": UNIT, "company": b_company, "co2e_impact": "0"}, format="json")
        self.assertEqual(r.status_code, 201)
        rec = EmissionRecord.objects.get(pk=r.data["id"])
        self.assertEqual(rec.company.owner, self.a_user)
        self.assertGreater(rec.co2e_impact, 0)
        self.assertEqual(len(rows(self.b.get("/api/emissions/"))), 0)

    def test_client_cannot_set_company_or_co2e_on_patch(self):
        url = f"/api/emissions/{self.rec['id']}/"
        before = EmissionRecord.objects.get(pk=self.rec["id"])
        b_company = Company.objects.get(owner=self.b_user).id
        self.a.patch(url, {"company": b_company, "co2e_impact": "0"}, format="json")
        after = EmissionRecord.objects.get(pk=self.rec["id"])
        self.assertEqual(after.company_id, before.company_id)
        self.assertEqual(after.co2e_impact, before.co2e_impact)

    def test_patching_value_recalculates_co2e(self):
        url = f"/api/emissions/{self.rec['id']}/"
        old = EmissionRecord.objects.get(pk=self.rec["id"]).co2e_impact
        self.assertEqual(self.a.patch(url, {"value": "200"}, format="json").status_code, 200)
        self.assertEqual(EmissionRecord.objects.get(pk=self.rec["id"]).co2e_impact, old * 2)

    def test_b_cannot_see_or_open_a_company(self):
        a_company = Company.objects.get(owner=self.a_user).id
        self.assertEqual(self.b.get(f"/api/companies/{a_company}/").status_code, 404)
        self.assertEqual([c["id"] for c in rows(self.b.get("/api/companies/"))],
                         [Company.objects.get(owner=self.b_user).id])


class KpiIsolationTests(IsolationTestBase):
    def setUp(self):
        super().setUp()
        post_record(self.b, "5")  # B has smaller own data so "empty" is not the only case
        self.a_total = EmissionRecord.objects.get(pk=self.rec["id"]).co2e_impact
        self.b_total = EmissionRecord.objects.get(company__owner=self.b_user).co2e_impact

    def test_total_returns_only_the_callers_sum(self):
        self.assertEqual(Decimal(str(self.b.get("/api/kpis/total/").data["total_emissions"])), self.b_total)
        self.assertEqual(Decimal(str(self.a.get("/api/kpis/total/").data["total_emissions"])), self.a_total)

    def test_category_returns_only_the_callers_sum(self):
        data = self.b.get("/api/kpis/category/").data
        self.assertEqual(sum(Decimal(str(d["value"])) for d in data), self.b_total)

    def test_monthly_returns_only_the_callers_sum(self):
        data = self.b.get("/api/kpis/monthly/").data
        self.assertEqual(sum(Decimal(str(d["value"])) for d in data), self.b_total)


class InsightAndReportIsolationTests(IsolationTestBase):
    def test_ai_advice_for_b_is_not_influenced_by_a_data(self):
        post_record(self.a, "100", when=last_month_day())
        a_msg = self.a.get("/api/kpis/ai_advice/").data["message"]
        b_msg = self.b.get("/api/kpis/ai_advice/").data["message"]
        self.assertIn("too few logged days (1)", a_msg)  # control: A's own last-month entry is counted
        self.assertEqual(b_msg, NO_DATA_MESSAGE)     # B has none of A's data

    def test_report_download_is_scoped_to_the_caller(self):
        r = self.b.get("/api/kpis/download_report/")
        self.assertEqual(r.status_code, 200)
        content = b"".join(r.streaming_content)
        self.assertTrue(content.startswith(b"%PDF"))
        self.assertIn("b's Company", r["Content-Disposition"])
        a_total = f"{EmissionRecord.objects.get(pk=self.rec['id']).co2e_impact:.2f}"
        text = pdf_text(content)
        self.assertIn("Total Carbon Footprint: 0.00", text)
        self.assertNotIn(a_total, text)
