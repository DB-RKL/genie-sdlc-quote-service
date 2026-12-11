import unittest
from decimal import Decimal

from quote.errors import ValidationError
from quote.models import Cover
from quote.rating import rate
from tests.helpers import risk


class RatingTests(unittest.TestCase):
    def test_cyber_premium_is_decimal_and_rounded(self):
        # 2,000,000 / 1000 * 1.20 * 1.00 * 1.10 = 2640.00
        self.assertEqual(rate(risk()).amount, Decimal("2640.00"))

    def test_minimum_premium_applies(self):
        self.assertEqual(rate(risk(annual_revenue=Decimal("50000"), cover=Cover.ML)).amount, Decimal("250.00"))

    def test_unsupported_limit_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            rate(risk(limit=Decimal("3000000")))
        self.assertEqual(ctx.exception.code, "unsupported_limit")


if __name__ == "__main__":
    unittest.main()
