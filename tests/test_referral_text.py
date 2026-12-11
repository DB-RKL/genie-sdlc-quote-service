import json
import unittest
from decimal import Decimal
from unittest import mock

from quote import settings
from quote.referral_text import GENERIC_SENTENCE, build_sentences, format_amount
from tests.helpers import risk

REVENUE = "revenue_above_referral_threshold"
LIMIT = "limit_above_referral_threshold"


class ReferralTextTests(unittest.TestCase):
    def test_revenue_sentence_states_value_and_threshold(self):
        # AC-1
        result = build_sentences(risk(annual_revenue=Decimal("62000000")), [REVENUE])
        self.assertEqual(result, ["Annual revenue 62,000,000 is above the referral threshold of 50,000,000."])

    def test_limit_sentence_states_value_and_threshold(self):
        # AC-2
        result = build_sentences(risk(limit=Decimal("5000000")), [LIMIT])
        self.assertEqual(result, ["Requested limit 5,000,000 is above the referral threshold of 2,000,000."])

    def test_both_reasons_give_two_sentences_in_order(self):
        # AC-3
        result = build_sentences(risk(annual_revenue=Decimal("62000000"), limit=Decimal("5000000")), [REVENUE, LIMIT])
        self.assertEqual(result, [
            "Annual revenue 62,000,000 is above the referral threshold of 50,000,000.",
            "Requested limit 5,000,000 is above the referral threshold of 2,000,000.",
        ])

    def test_unknown_code_gives_generic_sentence(self):
        # AC-6
        self.assertEqual(build_sentences(risk(), ["something_new"]), [GENERIC_SENTENCE])
        self.assertEqual(build_sentences(risk(), [None]), [GENERIC_SENTENCE])
        self.assertEqual(GENERIC_SENTENCE, "Referred for underwriter review")

    def test_empty_reasons_on_referred_gives_one_generic_sentence(self):
        self.assertEqual(build_sentences(risk(), []), [GENERIC_SENTENCE])
        self.assertEqual(build_sentences(risk(), None), [GENERIC_SENTENCE])

    def test_missing_value_falls_back_for_that_reason_only(self):
        # AC-7
        result = build_sentences(risk(annual_revenue=None, limit=Decimal("5000000")), [REVENUE, LIMIT])
        self.assertEqual(result, [
            GENERIC_SENTENCE,
            "Requested limit 5,000,000 is above the referral threshold of 2,000,000.",
        ])

    def test_missing_threshold_falls_back(self):
        # AC-7
        with mock.patch.object(settings, "REFER_REVENUE_ABOVE", None):
            result = build_sentences(risk(annual_revenue=Decimal("62000000")), [REVENUE])
        self.assertEqual(result, [GENERIC_SENTENCE])

    def test_float_value_falls_back(self):
        # AC-7: money is never float
        self.assertEqual(build_sentences(risk(annual_revenue=62000000.0), [REVENUE]), [GENERIC_SENTENCE])

    def test_thresholds_follow_settings(self):
        with mock.patch.object(settings, "REFER_REVENUE_ABOVE", Decimal("1000000")), \
                mock.patch.object(settings, "REFER_LIMIT_ABOVE", Decimal("750000")):
            result = build_sentences(risk(annual_revenue=Decimal("2000000"), limit=Decimal("1000000")), [REVENUE, LIMIT])
        self.assertEqual(result, [
            "Annual revenue 2,000,000 is above the referral threshold of 1,000,000.",
            "Requested limit 1,000,000 is above the referral threshold of 750,000.",
        ])

    def test_failure_log_has_only_quote_id_and_reason_code(self):
        with self.assertLogs("quote.referral_text", level="WARNING") as logs:
            build_sentences(risk(annual_revenue=None), [REVENUE], "Q-00007")
        payload = json.loads(logs.records[0].getMessage())
        self.assertEqual(payload, {"event": "referral_sentence_failed", "quote_id": "Q-00007", "reason_code": REVENUE})
        self.assertNotIn("Example Analytics", logs.output[0])

    def test_format_amount(self):
        self.assertEqual(format_amount(Decimal("50000000")), "50,000,000")
        self.assertEqual(format_amount(Decimal("5E+7")), "50,000,000")
        self.assertEqual(format_amount(Decimal("1234.50")), "1,234.50")
        self.assertEqual(format_amount(Decimal("1000.00")), "1,000")
        with self.assertRaises(ValueError):
            format_amount(1000.0)


if __name__ == "__main__":
    unittest.main()
