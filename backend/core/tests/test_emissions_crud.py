from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase

from core.conversions import CATEGORIES, calculate_co2e
from core.models import EmissionRecord
from .helpers import CAT, UNIT, client_for, make_user, post_record

# Test-only category with a factor far from the real ones, so a recalculation is always visible.
OTHER = {"unit": UNIT, "factor": Decimal("100")}
EXPECTED_FIELDS = {"id", "company", "date", "category", "value", "unit", "created_at", "co2e_impact"}


class EmissionCrudTests(TestCase):
    def setUp(self):
        self.user = make_user("crud@example.com")
        self.c = client_for(self.user)

    def test_owner_can_create_list_retrieve_update_and_delete(self):
        created = post_record(self.c, "10")
        self.assertEqual(created.status_code, 201)
        rid = created.data["id"]
        self.assertEqual(Decimal(str(created.data["co2e_impact"])), calculate_co2e(CAT, "10"))

        listing = self.c.get("/api/emissions/").data
        self.assertEqual([r["id"] for r in listing], [rid])
        self.assertEqual(self.c.get(f"/api/emissions/{rid}/").status_code, 200)

        put = self.c.put(f"/api/emissions/{rid}/", {"date": created.data["date"], "category": CAT,
                                                    "value": "20", "unit": UNIT}, format="json")
        self.assertEqual(put.status_code, 200, put.data)
        self.assertEqual(Decimal(str(put.data["co2e_impact"])), calculate_co2e(CAT, "20"))

        self.assertEqual(self.c.delete(f"/api/emissions/{rid}/").status_code, 204)
        self.assertEqual(self.c.get(f"/api/emissions/{rid}/").status_code, 404)
        self.assertFalse(EmissionRecord.objects.filter(pk=rid).exists())

    def test_patching_category_recalculates_co2e_with_the_new_factor(self):
        with patch.dict(CATEGORIES, {"testcat": OTHER}):
            rid = post_record(self.c, "10").data["id"]
            before = EmissionRecord.objects.get(pk=rid).co2e_impact
            r = self.c.patch(f"/api/emissions/{rid}/", {"category": "testcat"}, format="json")
            self.assertEqual(r.status_code, 200, r.data)
            after = EmissionRecord.objects.get(pk=rid).co2e_impact
            self.assertEqual(after, Decimal("1000.0000"))
            self.assertNotEqual(after, before)

    def test_responses_expose_only_record_fields_and_only_the_callers_records(self):
        other = client_for(make_user("other@example.com"))
        post_record(other, "99")
        mine = post_record(self.c, "10")
        self.assertEqual(set(mine.data), EXPECTED_FIELDS)
        listing = self.c.get("/api/emissions/").data
        self.assertEqual([r["id"] for r in listing], [mine.data["id"]])
        self.assertTrue(all(set(r) == EXPECTED_FIELDS for r in listing))


class EmissionOrderingTests(TestCase):
    def test_list_is_newest_date_first_then_highest_id_first(self):
        from datetime import date
        from core.models import Company
        user = make_user("order@example.com")
        company = Company.objects.get(owner=user)
        make = lambda d: EmissionRecord.objects.create(
            company=company, date=d, category=CAT, value=Decimal("1"), unit=UNIT, co2e_impact=Decimal("1"))
        # inserted out of order on purpose; two records share the newest day
        older, newest_a, middle, newest_b = (make(date(2026, 1, 1)), make(date(2026, 3, 1)),
                                             make(date(2026, 2, 1)), make(date(2026, 3, 1)))
        ids = [r["id"] for r in client_for(user).get("/api/emissions/").data]
        self.assertEqual(ids, [newest_b.id, newest_a.id, middle.id, older.id])
