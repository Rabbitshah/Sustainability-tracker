"""The server's day is Asia/Kolkata (UTC+5:30). Clock is moved with time.time, so the real
TIME_ZONE setting decides the day, not a mocked date class."""
import os
from contextlib import contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from core.management.commands.seed_demo import DEMO_EMAIL
from core.models import Company, EmissionRecord
from core.utils import month_comparison

from .helpers import client_for, make_user, post_record


@contextmanager
def utc_now(*args):
    with mock.patch("time.time", return_value=datetime(*args, tzinfo=timezone.utc).timestamp()):
        yield


class ServerDayTests(TestCase):
    def test_day_flips_at_18_30_utc(self):
        with utc_now(2026, 6, 10, 18, 29):
            self.assertEqual(date.today(), date(2026, 6, 10))  # 23:59 IST
        with utc_now(2026, 6, 10, 18, 30):
            self.assertEqual(date.today(), date(2026, 6, 11))  # 00:00 IST

    def test_month_flips_at_18_30_utc_on_the_30th(self):
        company = Company.objects.get(owner=make_user("m@example.com"))
        for d in (date(2026, 11, 20), date(2026, 12, 1)):
            EmissionRecord.objects.create(
                company=company, date=d, category="energy", value=1, unit="kWh", co2e_impact=Decimal(d.day)
            )
        with utc_now(2026, 11, 30, 18, 29):  # 23:59 IST on 30 Nov
            c = month_comparison(company)
            self.assertEqual(c["this_month_total"], 20.0)
            self.assertEqual(float(c["avg_daily_this_month"]), 20.0 / 30)
        with utc_now(2026, 11, 30, 18, 30):  # 00:00 IST on 1 Dec
            c = month_comparison(company)
            self.assertEqual(c["this_month_total"], 1.0)
            self.assertEqual(float(c["avg_daily_this_month"]), 1.0)  # day count is 1
            self.assertEqual(c["last_month_total"], 20.0)

    def test_validation_still_accepts_one_day_ahead_of_utc(self):
        client = client_for(make_user("v@example.com"))
        fixed = datetime(2026, 6, 10, 18, 30, tzinfo=timezone.utc)  # IST date is 11 June
        with mock.patch("core.serializers.datetime") as dt, utc_now(2026, 6, 10, 18, 30):
            dt.now.return_value = fixed
            self.assertEqual(post_record(client, when=date(2026, 6, 11)).status_code, 201)  # IST today
            self.assertEqual(post_record(client, when=date(2026, 6, 12)).status_code, 400)  # 2 days ahead

    def test_seed_after_ist_midnight_has_today_and_8_last_month_days(self):
        with override_settings(SEED_DEMO=True), mock.patch.dict(os.environ, {"DEMO_PASSWORD": "x-Demo-Only-1"}):
            with utc_now(2026, 11, 30, 18, 30):  # 1 Dec IST
                call_command("seed_demo", stdout=StringIO())
        rows = EmissionRecord.objects.filter(company__owner__username=DEMO_EMAIL)
        self.assertEqual(rows.order_by("-date").first().date, date(2026, 12, 1))
        nov = rows.filter(date__year=2026, date__month=11).values("date").distinct().count()
        self.assertGreaterEqual(nov, 8)
        with utc_now(2026, 11, 30, 18, 30):
            c = month_comparison(Company.objects.get(owner__username=DEMO_EMAIL))
        self.assertTrue(c["comparable"])
