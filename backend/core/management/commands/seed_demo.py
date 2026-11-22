import os
import random
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.conversions import CATEGORIES, calculate_co2e
from core.models import EmissionRecord
from core.views import get_or_create_user_company

DEMO_EMAIL = "demo@example.com"
WINDOW_DAYS = 42  # about 6 weeks
# Days of the previous month that always get entries, so the month comparison has enough data.
LAST_MONTH_DAYS = (3, 5, 8, 11, 14, 17, 20, 23, 26, 28)
# (low, high, decimal places) of a realistic single entry per category.
RANGES = {
    "energy": (7, 16, 1),     # kWh, household day
    "transport": (6, 48, 1),  # km by car
    "fuel": (3, 9, 1),        # L petrol
    "waste": (0.8, 3.2, 1),   # kg landfill
    "water": (0.3, 0.7, 2),   # m3
}


def demo_dates(today):
    dates = {today - timedelta(days=i) for i in range(WINDOW_DAYS) if i % 3 != 2}
    last_end = today.replace(day=1) - timedelta(days=1)
    dates |= {last_end.replace(day=d) for d in LAST_MONTH_DAYS}
    return sorted(dates)


def demo_entries(today):
    """(date, category, value) rows. Same shape every run: fixed seed, dates relative to today."""
    rng = random.Random(2026)
    cats = list(RANGES)
    rows = []
    for k, d in enumerate(demo_dates(today)):
        # Energy every logged day, plus two rotating categories: any 5 consecutive days cover all five.
        for cat in dict.fromkeys(["energy", cats[k % 5], cats[(k + 2) % 5]]):
            low, high, places = RANGES[cat]
            rows.append((d, cat, Decimal(str(round(rng.uniform(low, high), places)))))
    return rows


class Command(BaseCommand):
    help = "Rebuild the labelled demo account (demo@example.com) and its sample entries. Needs SEED_DEMO=True and DEMO_PASSWORD."

    def handle(self, *args, **options):
        if not settings.SEED_DEMO:
            self.stdout.write("SEED_DEMO is not True: nothing to do.")
            return
        password = os.environ.get("DEMO_PASSWORD", "")
        if not password:
            raise CommandError("DEMO_PASSWORD is not set; refusing to seed the demo account.")

        with transaction.atomic():
            user, created = User.objects.get_or_create(username=DEMO_EMAIL, defaults={"email": DEMO_EMAIL})
            if created or not user.check_password(password):
                user.set_password(password)
                user.save()
            company = get_or_create_user_company(user)
            # Only this user's records. Visitor edits to the demo account are lost on purpose.
            EmissionRecord.objects.filter(company__owner=user).delete()
            EmissionRecord.objects.bulk_create(
                EmissionRecord(
                    company=company,
                    date=d,
                    category=cat,
                    value=value,
                    unit=CATEGORIES[cat]["unit"],
                    co2e_impact=calculate_co2e(cat, value),
                )
                for d, cat, value in demo_entries(date.today())
            )
        count = EmissionRecord.objects.filter(company__owner=user).count()
        self.stdout.write(f"Demo account {DEMO_EMAIL} {'created' if created else 'refreshed'} with {count} entries.")
