import unittest
from decimal import Decimal
from unittest import mock

from quote import settings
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

    def test_ac3_declined_quote_has_decline_reasons_and_broker_message(self):
        # AC-3 (flag on)
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_BROKER_DECLINE_REASON", True):
            q = svc.create_quote("B-1", risk(industry="gambling"))
        self.assertEqual(q.decline_reasons, ["industry_out_of_appetite"])
        self.assertEqual(q.broker_decline_message, settings.BROKER_DECLINE_MESSAGES["industry_out_of_appetite"])

    def test_ac3_declined_quote_still_populates_referral_reasons(self):
        # AC-3: expand-phase compatibility.
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_BROKER_DECLINE_REASON", True):
            q = svc.create_quote("B-1", risk(industry="gambling"))
        self.assertEqual(q.referral_reasons, ["industry_out_of_appetite"])

    def test_ac3_decline_reason_codes_appended_to_history(self):
        # AC-3: reason codes recorded with the decision.
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_BROKER_DECLINE_REASON", True):
            q = svc.create_quote("B-1", risk(industry="gambling"))
        self.assertEqual([entry for _, entry in q.history], ["DECLINED", "decline_reasons:industry_out_of_appetite"])

    def test_ac3_quoted_and_referred_quotes_have_no_broker_message(self):
        # AC-3: negative case.
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_BROKER_DECLINE_REASON", True):
            quoted = svc.create_quote("B-1", risk())
            referred = svc.create_quote("B-1", risk(limit=Decimal("5000000")))
        for q in (quoted, referred):
            with self.subTest(status=q.status):
                self.assertEqual(q.decline_reasons, [])
                self.assertIsNone(q.broker_decline_message)

    def test_ac5_declined_quote_unchanged_when_flag_off(self):
        # AC-5: flag off keeps existing behaviour.
        svc, _ = make_service()
        q = svc.create_quote("B-1", risk(industry="gambling"))
        self.assertEqual(q.referral_reasons, ["industry_out_of_appetite"])
        self.assertEqual(q.decline_reasons, [])
        self.assertIsNone(q.broker_decline_message)
        self.assertEqual([entry for _, entry in q.history], ["DECLINED"])


if __name__ == "__main__":
    unittest.main()
