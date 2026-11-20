from decimal import ROUND_HALF_UP, Decimal
from unittest.mock import patch

from django.test import SimpleTestCase

from core.conversions import CATEGORIES, calculate_co2e

# Test-only category so exact numbers do not depend on the real factors.
TEST_CAT = {"unit": "u", "factor": Decimal("0.333335")}


class CalculateCo2eTests(SimpleTestCase):
    def test_result_is_value_times_factor_for_every_category(self):
        for key, spec in CATEGORIES.items():
            with self.subTest(category=key):
                expected = (Decimal("7.5") * spec["factor"]).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP)
                self.assertEqual(calculate_co2e(key, "7.5"), expected)

    def test_rounding_is_half_up_to_five_decimals(self):
        with patch.dict(CATEGORIES, {"testcat": TEST_CAT}):
            # 3 x 0.333335 = 1.000005: half-up gives 1.00001, banker's rounding would give 1.00000
            self.assertEqual(calculate_co2e("testcat", "3"), Decimal("1.00001"))
            self.assertEqual(calculate_co2e("testcat", "1"), Decimal("0.33334"))

    def test_unknown_category_raises_value_error(self):
        with self.assertRaises(ValueError):
            calculate_co2e("banana", 5)

    def test_category_is_case_insensitive_and_trimmed(self):
        key = next(iter(CATEGORIES))
        base = calculate_co2e(key, 10)
        self.assertEqual(calculate_co2e(f"  {key.upper()} ", 10), base)

    def test_zero_and_tiny_values_do_not_crash(self):
        key = next(iter(CATEGORIES))
        self.assertEqual(calculate_co2e(key, 0), Decimal("0.00000"))
        self.assertGreaterEqual(calculate_co2e(key, "0.0001"), Decimal("0"))
