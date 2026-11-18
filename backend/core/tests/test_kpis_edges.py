import re
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase

from core.conversions import CATEGORIES
from core.models import Company, EmissionRecord
from core.utils import NO_DATA_MESSAGE, NO_HISTORY_MESSAGE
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

    def test_no_data_returns_one_plain_sentence_without_numbers(self):
        a = self.advice()
        self.assertEqual(a["message"], NO_DATA_MESSAGE)
        self.assertFalse(re.search(r"\d", a["message"]))

    def test_only_this_month_data_says_there_is_nothing_to_compare_without_numbers(self):
        add(self.user, date(2026, 3, 10), "100")
        a = self.advice()
        self.assertEqual(a["message"], NO_HISTORY_MESSAGE)
        self.assertFalse(re.search(r"\d", a["message"]))

    def test_higher_daily_rate_than_last_month_warns_with_figures_from_the_data(self):
        add(self.user, date(2026, 2, 10), "280")   # last month: 10 kg/day over 28 days
        add(self.user, date(2026, 3, 10), "300")   # this month: 20 kg/day over 15 days
        a = self.advice()
        self.assertEqual(a["status"], "warning")
        self.assertIn("100.0% higher", a["message"])
        self.assertIn("20.00 vs 10.00 kg CO2e per day", a["message"])

    def test_lower_daily_rate_than_last_month_reports_the_reduction_neutrally(self):
        add(self.user, date(2026, 2, 10), "280")   # 10 kg/day
        add(self.user, date(2026, 3, 10), "15")    # 1 kg/day
        a = self.advice()
        self.assertEqual(a["status"], "success")
        self.assertIn("90.0% lower", a["message"])
        self.assertIn("1.00 vs 10.00 kg CO2e per day", a["message"])

    def test_equal_daily_rate_says_the_same(self):
        add(self.user, date(2026, 2, 10), "280")   # 10 kg/day
        add(self.user, date(2026, 3, 10), "150")   # 10 kg/day over 15 days
        self.assertIn("the same as last month", self.advice()["message"])

    def test_insight_text_makes_no_claim_beyond_the_users_own_numbers(self):
        # Invented advice/claims used to be in this text (electricity tip, praise).
        add(self.user, date(2026, 2, 10), "280")
        for this_month in ("300", "15", "150"):
            EmissionRecord.objects.filter(date__year=2026, date__month=3).delete()
            add(self.user, date(2026, 3, 10), this_month)
            msg = self.advice()["message"].lower()
            for banned in ("electricity", "tree", "average person", "great", "difference", "!"):
                self.assertNotIn(banned, msg)

    def test_last_month_average_uses_the_real_number_of_days_in_that_month(self):
        # February 2026 has 28 days: 280 / 28 = 10 kg/day. This month: 157.5 / 15 = 10.5 kg/day.
        # Correct: 5.0% higher. Dividing February by 30 would give 9.33 kg/day and "12.5% higher".
        add(self.user, date(2026, 2, 10), "280")
        add(self.user, date(2026, 3, 10), "157.5")
        self.assertIn("5.0% higher", self.advice()["message"])


class ReportWithDataTests(TestCase):
    def test_report_with_records_returns_a_pdf_attachment(self):
        user = make_user("pdf@example.com")
        add(user, date(2026, 2, 10), "12.5")
        add(user, date.today(), "3")
        r = client_for(user).get("/api/kpis/download_report/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(b"".join(r.streaming_content).startswith(b"%PDF"))
