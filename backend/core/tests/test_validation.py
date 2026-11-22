from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase

from core.conversions import CATEGORIES
from core.models import EmissionRecord
from .helpers import CAT, UNIT, client_for, make_user, post_record


def payload(**over):
    p = {"date": date.today().isoformat(), "category": CAT, "value": "10", "unit": UNIT}
    p.update(over)
    return p


class EmissionValidationTests(TestCase):
    """Every rule is checked on POST (create) and on PATCH (update of an existing record)."""

    def setUp(self):
        self.user = make_user("v@example.com")
        self.c = client_for(self.user)
        self.rec_id = post_record(self.c, "10").data["id"]
        self.url = f"/api/emissions/{self.rec_id}/"

    def post(self, **over):
        return self.c.post("/api/emissions/", payload(**over), format="json")

    def patch(self, **over):
        return self.c.patch(self.url, over, format="json")

    def assert_field_error(self, response, field):
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn(field, response.data)

    def test_value_zero_or_negative_is_rejected_with_a_value_error(self):
        for bad in ("0", "-5"):
            with self.subTest(value=bad):
                self.assert_field_error(self.post(value=bad), "value")
                self.assert_field_error(self.patch(value=bad), "value")

    def test_value_above_one_million_is_rejected_but_exactly_one_million_passes(self):
        self.assert_field_error(self.post(value="1000000.01"), "value")
        self.assert_field_error(self.patch(value="1000001"), "value")
        self.assertEqual(self.post(value="1000000").status_code, 201)
        self.assertEqual(self.patch(value="1000000").status_code, 200)

    def test_digit_limit_errors_say_the_same_as_the_one_million_limit(self):
        # "123456789" has 9 whole digits (max_whole_digits); "12345678.12345" has 13 digits (max_digits).
        for too_big in ("123456789", "12345678.12345"):
            for r in (self.post(value=too_big), self.patch(value=too_big)):
                self.assertEqual(r.status_code, 400)
                self.assertEqual(r.data["value"], ["Value must not exceed 1,000,000."])

    def test_too_many_decimal_places_has_a_plain_message(self):
        r = self.post(value="1.123456")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["value"], ["Value can have at most 4 decimal places."])

    def test_date_up_to_utc_tomorrow_is_accepted_and_later_is_rejected(self):
        utc_today = datetime.now(timezone.utc).date()
        for ok in (utc_today, utc_today + timedelta(days=1)):
            self.assertEqual(self.post(date=ok.isoformat()).status_code, 201)
            self.assertEqual(self.patch(date=ok.isoformat()).status_code, 200)
        for bad in (utc_today + timedelta(days=2), date(2099, 1, 1)):
            self.assert_field_error(self.post(date=bad.isoformat()), "date")
            self.assert_field_error(self.patch(date=bad.isoformat()), "date")

    def test_wrong_unit_for_the_category_is_rejected_with_a_unit_error(self):
        self.assert_field_error(self.post(unit="not-a-unit"), "unit")
        self.assert_field_error(self.patch(unit="not-a-unit"), "unit")

    def test_unknown_category_is_rejected_and_the_error_lists_allowed_categories(self):
        for r in (self.post(category="banana"), self.patch(category="banana")):
            self.assert_field_error(r, "category")
            for key in CATEGORIES:
                self.assertIn(key, str(r.data["category"]))

    def test_category_in_other_case_is_accepted_and_stored_lowercase(self):
        r = self.post(category=CAT.upper())
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(EmissionRecord.objects.get(pk=r.data["id"]).category, CAT)

    def test_omitted_unit_is_filled_from_the_category(self):
        body = payload()
        del body["unit"]
        r = self.c.post("/api/emissions/", body, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["unit"], UNIT)

    def test_rejected_requests_do_not_change_or_create_records(self):
        before = EmissionRecord.objects.count()
        self.post(value="-1")
        self.patch(value="-1")
        self.assertEqual(EmissionRecord.objects.count(), before)
        self.assertEqual(EmissionRecord.objects.get(pk=self.rec_id).value, Decimal("10"))
