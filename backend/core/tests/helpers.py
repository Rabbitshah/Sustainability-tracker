from datetime import date, timedelta

from django.contrib.auth.models import User
from rest_framework.test import APIClient

from core.conversions import CATEGORIES
from core.models import Company

PASSWORD = "Test-pass-98765"
CAT = next(iter(CATEGORIES))
UNIT = CATEGORIES[CAT]["unit"]


def make_user(email):
    """Same shape as register_user: lowercase email as username + one Company."""
    user = User.objects.create_user(username=email, email=email, password=PASSWORD)
    Company.objects.create(owner=user, name=f"{email.split('@')[0]}'s Company")
    return user


def client_for(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c


def last_month_day():
    return date.today().replace(day=1) - timedelta(days=1)


def post_record(client, value="10", when=None):
    return client.post(
        "/api/emissions/",
        {"date": (when or date.today()).isoformat(), "category": CAT, "value": value, "unit": UNIT},
        format="json",
    )
