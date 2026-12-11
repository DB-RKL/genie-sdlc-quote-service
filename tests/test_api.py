import unittest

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


if __name__ == "__main__":
    unittest.main()
