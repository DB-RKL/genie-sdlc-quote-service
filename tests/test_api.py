import unittest
from unittest import mock

from quote import settings
from quote.api import handle
from tests.helpers import make_service

BODY = {"broker_id": "B-1", "insured_name": "Example Analytics Ltd", "industry": "technology",
        "annual_revenue": "2000000", "cover": "CYBER", "limit": "1000000"}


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

    def test_ac4_declined_quote_response_includes_decline_reason_message(self):
        # AC-4: POST and GET both return the broker message.
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_BROKER_DECLINE_REASON", True):
            status, body = handle(svc, "POST", "/v1/quotes", {**BODY, "industry": "gambling"})
        self.assertEqual((status, body["status"]), (201, "DECLINED"))
        expected = {"message": settings.BROKER_DECLINE_MESSAGES["industry_out_of_appetite"]}
        self.assertEqual(body["decline_reason"], expected)
        self.assertEqual(handle(svc, "GET", f"/v1/quotes/{body['quote_id']}")[1]["decline_reason"], expected)

    def test_ac4_quoted_response_decline_reason_is_null(self):
        # AC-4: negative case.
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_BROKER_DECLINE_REASON", True):
            _, body = handle(svc, "POST", "/v1/quotes", BODY)
        self.assertIsNone(body["decline_reason"])

    def test_ac4_decline_reason_never_contains_internal_code(self):
        # AC-4: an internal-only code gives the generic message, never the code.
        svc, _ = make_service()
        with mock.patch.object(settings, "FF_BROKER_DECLINE_REASON", True), \
                mock.patch.object(settings, "BROKER_INTERNAL_DECLINE_CODES", frozenset({"industry_out_of_appetite"})):
            _, body = handle(svc, "POST", "/v1/quotes", {**BODY, "industry": "gambling"})
        self.assertEqual(body["decline_reason"], {"message": settings.BROKER_GENERIC_DECLINE_MESSAGE})
        self.assertNotIn("industry_out_of_appetite", body["decline_reason"]["message"])

    def test_ac5_declined_response_unchanged_when_flag_off(self):
        # AC-5: flag off keeps existing fields; new field is null.
        svc, _ = make_service()
        _, body = handle(svc, "POST", "/v1/quotes", {**BODY, "industry": "gambling"})
        self.assertEqual(body["status"], "DECLINED")
        self.assertEqual(body["referral_reasons"], ["industry_out_of_appetite"])
        self.assertIsNone(body["decline_reason"])


if __name__ == "__main__":
    unittest.main()
