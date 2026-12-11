import unittest
from decimal import Decimal

from quote.errors import StateError
from quote.models import QuoteStatus
from tests.helpers import make_service, risk


class QuoteServiceTests(unittest.TestCase):
    def test_in_appetite_risk_is_quoted(self):
        svc, _ = make_service()
        q = svc.create_quote("B-1", risk())
        self.assertEqual(q.status, QuoteStatus.QUOTED)
        self.assertEqual(q.rating_table_version, "RT-2026.1")

    def test_large_limit_is_referred(self):
        svc, _ = make_service()
        q = svc.create_quote("B-1", risk(limit=Decimal("5000000")))
        self.assertEqual(q.status, QuoteStatus.REFERRED)
        self.assertIn("limit_above_referral_threshold", q.referral_reasons)

    def test_out_of_appetite_industry_is_declined(self):
        svc, _ = make_service()
        q = svc.create_quote("B-1", risk(industry="gambling"))
        self.assertEqual((q.status, q.premium), (QuoteStatus.DECLINED, None))

    def test_bind_quoted(self):
        svc, _ = make_service()
        q = svc.create_quote("B-1", risk())
        self.assertEqual(svc.bind(q.quote_id).status, QuoteStatus.BOUND)

    def test_cannot_bind_expired_quote(self):
        svc, clock = make_service()
        q = svc.create_quote("B-1", risk())
        clock.advance(days=31)
        with self.assertRaises(StateError) as ctx:
            svc.bind(q.quote_id)
        self.assertEqual(ctx.exception.code, "quote_expired")

    def test_cannot_bind_referred_quote(self):
        svc, _ = make_service()
        q = svc.create_quote("B-1", risk(limit=Decimal("5000000")))
        with self.assertRaises(StateError):
            svc.bind(q.quote_id)


if __name__ == "__main__":
    unittest.main()
