import os
from datetime import date, timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from core.conversions import CATEGORIES, calculate_co2e
from core.management.commands.seed_demo import DEMO_EMAIL
from core.models import Company, EmissionRecord
from core.utils import month_comparison

from .helpers import last_month_day, make_user

DEMO_PW = "Demo-Only-Pass-4321"


def seed(flag=True, password=DEMO_PW):
    env = {"DEMO_PASSWORD": password} if password is not None else {}
    out = StringIO()
    with override_settings(SEED_DEMO=flag), mock.patch.dict(os.environ, env, clear=False):
        if password is None:
            os.environ.pop("DEMO_PASSWORD", None)
        call_command("seed_demo", stdout=out)
    return out.getvalue()


def demo_rows():
    return sorted(
        EmissionRecord.objects.filter(company__owner__username=DEMO_EMAIL)
        .values_list("date", "category", "value", "co2e_impact")
    )


class SeedDemoTests(TestCase):
    def test_does_nothing_without_the_flag(self):
        out = seed(flag=False)
        self.assertIn("nothing to do", out)
        self.assertFalse(User.objects.filter(username=DEMO_EMAIL).exists())
        self.assertEqual(EmissionRecord.objects.count(), 0)

    def test_refuses_without_password(self):
        with self.assertRaises(CommandError):
            seed(password=None)
        with self.assertRaises(CommandError):
            seed(password="")
        self.assertFalse(User.objects.filter(username=DEMO_EMAIL).exists())

    def test_creates_demo_user_and_never_prints_password(self):
        out = seed()
        user = User.objects.get(username=DEMO_EMAIL)
        self.assertEqual(user.email, DEMO_EMAIL)
        self.assertTrue(user.check_password(DEMO_PW))
        self.assertEqual(Company.objects.filter(owner=user).count(), 1)
        self.assertNotIn(DEMO_PW, out)

    def test_every_record_uses_calculate_co2e(self):
        seed()
        rows = demo_rows()
        self.assertGreater(len(rows), 50)
        for d, cat, value, impact in rows:
            self.assertEqual(impact, calculate_co2e(cat, value))
            self.assertLessEqual(d, date.today())
            self.assertEqual(
                EmissionRecord.objects.filter(category=cat).first().unit, CATEGORIES[cat]["unit"]
            )

    def test_idempotent_same_shape_no_duplicate_user(self):
        seed()
        first = demo_rows()
        seed()
        self.assertEqual(demo_rows(), first)
        self.assertEqual(User.objects.filter(username=DEMO_EMAIL).count(), 1)
        self.assertEqual(Company.objects.filter(owner__username=DEMO_EMAIL).count(), 1)

    def test_rerun_removes_visitor_edits_on_the_demo_account(self):
        seed()
        company = Company.objects.get(owner__username=DEMO_EMAIL)
        EmissionRecord.objects.create(
            company=company, date=date.today(), category="energy", value=1, unit="kWh", co2e_impact=1
        )
        before = len(demo_rows())
        seed()
        self.assertEqual(len(demo_rows()), before - 1)

    def test_other_users_are_untouched(self):
        other = make_user("someone@example.com")
        oc = Company.objects.get(owner=other)
        EmissionRecord.objects.create(
            company=oc, date=last_month_day(), category="water", value=2, unit="m3",
            co2e_impact=calculate_co2e("water", 2),
        )
        lookalike = make_user("demo2@example.com")
        EmissionRecord.objects.create(
            company=Company.objects.get(owner=lookalike), date=date.today(), category="fuel", value=3,
            unit="L", co2e_impact=calculate_co2e("fuel", 3),
        )
        snapshot = lambda: sorted(  # noqa: E731
            EmissionRecord.objects.exclude(company__owner__username=DEMO_EMAIL)
            .values_list("company_id", "date", "category", "value", "co2e_impact")
        )
        before, users_before = snapshot(), sorted(User.objects.values_list("username", "password"))
        seed()
        seed()
        self.assertEqual(snapshot(), before)
        others = sorted(u for u in User.objects.values_list("username", "password") if u[0] != DEMO_EMAIL)
        self.assertEqual(others, [u for u in users_before if u[0] != DEMO_EMAIL])  # users_before is sorted

    def test_last_month_is_comparable_with_all_categories(self):
        seed()
        company = Company.objects.get(owner__username=DEMO_EMAIL)
        last_end = date.today().replace(day=1)
        last_month = EmissionRecord.objects.filter(
            company=company, date__lt=last_end,
            date__gte=last_month_day().replace(day=1),
        )
        self.assertGreaterEqual(last_month.values("date").distinct().count(), 8)
        self.assertEqual(set(last_month.values_list("category", flat=True)), set(CATEGORIES))
        c = month_comparison(company)
        self.assertTrue(c["comparable"])
        self.assertIsNotNone(c["change_pct"])

    def test_password_follows_the_env_var(self):
        seed()
        seed(password="Another-Demo-Pass-777")
        self.assertTrue(User.objects.get(username=DEMO_EMAIL).check_password("Another-Demo-Pass-777"))


def fixed_today(day):
    class FixedDate(date):
        @classmethod
        def today(cls):
            return day
    return FixedDate


class SeedOnAwkwardDaysTests(TestCase):
    # The 1st, a 28th, a leap-day 29th, a 31st after a 28-day February, and March 1.
    DAYS = [date(2026, 11, 1), date(2026, 2, 28), date(2028, 2, 29), date(2026, 3, 31), date(2026, 3, 1)]

    def test_last_month_has_8_logged_days_and_is_comparable(self):
        for day in self.DAYS:
            with self.subTest(today=day.isoformat()):
                fake = fixed_today(day)
                with mock.patch("core.management.commands.seed_demo.date", fake), mock.patch("core.utils.date", fake):
                    seed()
                    company = Company.objects.get(owner__username=DEMO_EMAIL)
                    last_end = day.replace(day=1) - timedelta(days=1)
                    logged = (
                        EmissionRecord.objects.filter(
                            company=company, date__year=last_end.year, date__month=last_end.month
                        ).values("date").distinct().count()
                    )
                    self.assertGreaterEqual(logged, 8)
                    c = month_comparison(company)
                    self.assertEqual(c["last_month_days_logged"], logged)
                    self.assertTrue(c["comparable"])
                    self.assertIsNotNone(c["change_pct"])
