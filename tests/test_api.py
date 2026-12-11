import unittest
from decimal import Decimal
from unittest import mock

from quote import settings
from quote.api import handle
from tests.helpers import make_service

BODY = {"broker_id": "B-1", "insured_name": "Example Analytics Ltd", "industry": "technology",
        "annual_revenue": "2000000", "cover": "CYBER", "limit": "1000000"}

REVENUE_SENTENCE = "Annual revenue 62,000,000 is above the referral threshold of 50,000,000."
LIMIT_SENTENCE = "Requested limit 5,000,000 is above the referral threshold of 2,000,000."
GENERIC = "Referred for underwriter review"


class ApiTests(unittest.TestCase):
    def test_create_and_get_quote(self):
        svc, _ = make_service()
        status, body = handle(svc, "POST", "/v1/quotes", BODY)
        self.assertEqual((status, body["premium"]), (201, "2640.00"))
        self.assertEqual(handle(svc, "GET", f"/v1/quotes/{body['quote_id']}")[0], 200)

    def test_unknown_quote_is_404(self):
        svc, _ = make_service()
        self.assertEqual(handle(svc, "GET", "/v1/quotes/Q-99999")[0], 404)

    def test_bind_referred_is_409(self):
        svc, _ = make_service()
        _, body = handle(svc, "POST", "/v1/quotes", {**BODY, "limit": "5000000"})
        self.assertEqual(handle(svc, "POST", f"/v1/quotes/{body['quote_id']}/bind")[0], 409)

    def test_invalid_cover_is_422(self):
        svc, _ = make_service()
        self.assertEqual(handle(svc, "POST", "/v1/quotes", {**BODY, "cover": "MARINE"})[0], 422)


class UnderwriterDetailTests(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(settings, "FF_UNDERWRITER_DETAIL", True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _create_and_get(self, svc, overrides):
        status, created = handle(svc, "POST", "/v1/quotes", {**BODY, **overrides})
        got_status, got = handle(svc, "GET", f"/v1/quotes/{created['quote_id']}")
        return status, created, got_status, got

    def test_referred_revenue_only_has_underwriter_detail(self):
        # AC-1
        svc, _ = make_service()
        status, created, got_status, got = self._create_and_get(svc, {"annual_revenue": "62000000"})
        self.assertEqual((status, got_status), (201, 200))
        self.assertEqual(created["status"], "REFERRED")
        self.assertEqual(created["underwriter_detail"], [REVENUE_SENTENCE])
        self.assertEqual(got["underwriter_detail"], [REVENUE_SENTENCE])

    def test_referred_limit_only_has_underwriter_detail(self):
        # AC-2
        svc, _ = make_service()
        _, created, _, got = self._create_and_get(svc, {"limit": "5000000"})
        self.assertEqual(created["underwriter_detail"], [LIMIT_SENTENCE])
        self.assertEqual(got["underwriter_detail"], [LIMIT_SENTENCE])

    def test_referred_both_reasons_two_sentences(self):
        # AC-3
        svc, _ = make_service()
        _, created, _, got = self._create_and_get(svc, {"annual_revenue": "62000000", "limit": "5000000"})
        self.assertEqual(created["underwriter_detail"], [REVENUE_SENTENCE, LIMIT_SENTENCE])
        self.assertEqual(got["underwriter_detail"], [REVENUE_SENTENCE, LIMIT_SENTENCE])

    def test_referral_reasons_unchanged(self):
        # AC-4
        svc, _ = make_service()
        _, created, _, got = self._create_and_get(svc, {"annual_revenue": "62000000", "limit": "5000000"})
        expected = ["revenue_above_referral_threshold", "limit_above_referral_threshold"]
        self.assertEqual(created["referral_reasons"], expected)
        self.assertEqual(got["referral_reasons"], expected)
        _, only_limit, _, _ = self._create_and_get(svc, {"limit": "5000000"})
        self.assertEqual(only_limit["referral_reasons"], ["limit_above_referral_threshold"])

    def test_quoted_has_no_underwriter_detail(self):
        # AC-5
        svc, _ = make_service()
        _, created, _, got = self._create_and_get(svc, {})
        self.assertEqual(created["status"], "QUOTED")
        self.assertNotIn("underwriter_detail", created)
        self.assertNotIn("underwriter_detail", got)

    def test_declined_has_no_underwriter_detail(self):
        # AC-5, second negative case
        svc, _ = make_service()
        _, created, _, got = self._create_and_get(svc, {"industry": "gambling"})
        self.assertEqual(created["status"], "DECLINED")
        self.assertNotIn("underwriter_detail", created)
        self.assertNotIn("underwriter_detail", got)

    def test_builder_failure_still_returns_201_and_200(self):
        # AC-7: the builder itself raises on create
        svc, _ = make_service()
        with mock.patch("quote.service.build_sentences", side_effect=RuntimeError("boom")):
            status, created = handle(svc, "POST", "/v1/quotes", {**BODY, "annual_revenue": "62000000"})
        self.assertEqual(status, 201)
        self.assertEqual(created["underwriter_detail"], [GENERIC])
        # AC-7: a missing threshold affects only its own reason on get
        status, created = handle(svc, "POST", "/v1/quotes", {**BODY, "annual_revenue": "62000000", "limit": "5000000"})
        with mock.patch.object(settings, "REFER_LIMIT_ABOVE", None):
            got_status, got = handle(svc, "GET", f"/v1/quotes/{created['quote_id']}")
        self.assertEqual(got_status, 200)
        self.assertEqual(got["status"], "REFERRED")
        self.assertEqual(got["underwriter_detail"], [REVENUE_SENTENCE, GENERIC])

    def test_unknown_reason_code_gives_generic_and_no_error(self):
        # AC-6
        svc, _ = make_service()
        _, created = handle(svc, "POST", "/v1/quotes", {**BODY, "annual_revenue": "62000000"})
        svc.get(created["quote_id"]).referral_reasons = ["something_new"]
        status, got = handle(svc, "GET", f"/v1/quotes/{created['quote_id']}")
        self.assertEqual(status, 200)
        self.assertEqual(got["underwriter_detail"], [GENERIC])

    def test_create_and_get_detail_identical(self):
        # AC-8
        svc, _ = make_service()
        _, created, _, got = self._create_and_get(svc, {"annual_revenue": "62000000", "limit": "5000000"})
        self.assertEqual(created["underwriter_detail"], got["underwriter_detail"])

    def test_flag_off_omits_field(self):
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_UNDERWRITER_DETAIL", False):
            _, created, _, got = self._create_and_get(svc, {"annual_revenue": "62000000"})
        self.assertEqual(created["status"], "REFERRED")
        self.assertNotIn("underwriter_detail", created)
        self.assertNotIn("underwriter_detail", got)


if __name__ == "__main__":
    unittest.main()
