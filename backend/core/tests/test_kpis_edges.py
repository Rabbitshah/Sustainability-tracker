from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase

from core.conversions import CATEGORIES
from core.models import Company, EmissionRecord
from .helpers import client_for, make_user

# core.utils asks date.today() for "now". Freezing it makes the month maths exact on any run date.
TODAY = date(2026, 3, 15)  # last month = February 2026 = 28 days


class FrozenDate(date):
    @classmethod
    def today(cls):
        return TODAY


def add(user, when, co2e, category=None):
    """Insert a record with an exact co2e so expected totals do not depend on factors."""
    category = category or next(iter(CATEGORIES))
    return EmissionRecord.objects.create(
        company=Company.objects.get(owner=user), date=when, category=category,
        value=Decimal("1"), unit=CATEGORIES[category]["unit"], co2e_impact=Decimal(co2e),
    )


class KpiGroupingTests(TestCase):
    def setUp(self):
        self.user = make_user("k@example.com")
        self.c = client_for(self.user)
        cats = list(CATEGORIES)
        add(self.user, date(2026, 1, 5), "10", cats[0])
        add(self.user, date(2026, 1, 20), "5", cats[1])
        add(self.user, date(2026, 2, 3), "7", cats[0])

    def test_monthly_groups_by_calendar_month(self):
        data = {d["month"]: Decimal(str(d["value"])) for d in self.c.get("/api/kpis/monthly/").data}
        self.assertEqual(data, {"2026-01-01": Decimal("15"), "2026-02-01": Decimal("7")})

    def test_category_groups_across_months_and_sorts_largest_first(self):
        data = self.c.get("/api/kpis/category/").data
        cats = list(CATEGORIES)
        self.assertEqual([d["category"] for d in data][:2], [cats[0], cats[1]])
        self.assertEqual(Decimal(str(data[0]["value"])), Decimal("17"))
        self.assertEqual(Decimal(str(data[1]["value"])), Decimal("5"))


@patch("core.utils.date", FrozenDate)
class AiAdviceTests(TestCase):
    def setUp(self):
        self.user = make_user("ai@example.com")
        self.c = client_for(self.user)

    def advice(self):
        return self.c.get("/api/kpis/ai_advice/").data

    def test_no_data_returns_the_welcome_message(self):
        self.assertIn("Welcome", self.advice()["message"])

    def test_only_this_month_data_has_nothing_to_compare_so_welcome(self):
        add(self.user, date(2026, 3, 10), "100")
        self.assertIn("Welcome", self.advice()["message"])

    def test_higher_daily_rate_than_last_month_warns(self):
        add(self.user, date(2026, 2, 10), "280")   # last month: 10 kg/day over 28 days
        add(self.user, date(2026, 3, 10), "300")   # this month: 20 kg/day over 15 days
        a = self.advice()
        self.assertEqual(a["status"], "warning")
        self.assertIn("up by", a["message"])

    def test_lower_daily_rate_than_last_month_reports_a_reduction(self):
        add(self.user, date(2026, 2, 10), "280")   # 10 kg/day
        add(self.user, date(2026, 3, 10), "15")    # 1 kg/day
        a = self.advice()
        self.assertEqual(a["status"], "success")
        self.assertIn("lower", a["message"])

    def test_last_month_average_uses_the_real_number_of_days_in_that_month(self):
        # February 2026 has 28 days: 280 / 28 = 10 kg/day. This month: 157.5 / 15 = 10.5 kg/day.
        # Correct: up 5.0%. Dividing February by 30 would give 9.33 kg/day and "up by 12.5%".
        add(self.user, date(2026, 2, 10), "280")
        add(self.user, date(2026, 3, 10), "157.5")
        self.assertIn("up by 5.0%", self.advice()["message"])


class ReportWithDataTests(TestCase):
    def test_report_with_records_returns_a_pdf_attachment(self):
        user = make_user("pdf@example.com")
        add(user, date(2026, 2, 10), "12.5")
        add(user, date.today(), "3")
        r = client_for(user).get("/api/kpis/download_report/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(b"".join(r.streaming_content).startswith(b"%PDF"))
