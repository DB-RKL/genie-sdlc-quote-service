import unittest
from unittest import mock

from quote import settings
from quote.broker_messages import broker_decline_message

# Synthetic internal-only code used only by these tests.
INTERNAL = frozenset({"sanctions_screening_match"})


class BrokerDeclineMessageTests(unittest.TestCase):
    def test_ac1_settings_define_flag_catalogue_internal_list_and_generic_message(self):
        # AC-1: configuration keys exist and the flag defaults to OFF.
        self.assertIs(settings.FF_BROKER_DECLINE_REASON, False)
        self.assertIn("industry_out_of_appetite", settings.BROKER_DECLINE_MESSAGES)
        self.assertIsInstance(settings.BROKER_INTERNAL_DECLINE_CODES, frozenset)
        self.assertEqual(settings.BROKER_GENERIC_DECLINE_MESSAGE, "We are unable to offer terms for this risk")

    def test_ac2_mapped_code_returns_catalogue_message(self):
        # AC-2
        self.assertEqual(broker_decline_message(["industry_out_of_appetite"]),
                         settings.BROKER_DECLINE_MESSAGES["industry_out_of_appetite"])

    def test_ac2_internal_code_returns_generic_message(self):
        # AC-2
        with mock.patch.object(settings, "BROKER_INTERNAL_DECLINE_CODES", INTERNAL):
            self.assertEqual(broker_decline_message(["sanctions_screening_match"]),
                             settings.BROKER_GENERIC_DECLINE_MESSAGE)

    def test_ac2_internal_code_mixed_with_public_returns_generic_message(self):
        # AC-2
        with mock.patch.object(settings, "BROKER_INTERNAL_DECLINE_CODES", INTERNAL):
            self.assertEqual(broker_decline_message(["industry_out_of_appetite", "sanctions_screening_match"]),
                             settings.BROKER_GENERIC_DECLINE_MESSAGE)

    def test_ac2_unmapped_code_returns_generic_message(self):
        # AC-2
        self.assertEqual(broker_decline_message(["unmapped_decline_code"]), settings.BROKER_GENERIC_DECLINE_MESSAGE)

    def test_ac2_empty_codes_raises(self):
        # AC-2
        with self.assertRaises(ValueError):
            broker_decline_message([])

    def test_ac5_every_configured_message_is_one_line_without_digits(self):
        # AC-5: wording rule from the business owner (one line, no numbers).
        messages = list(settings.BROKER_DECLINE_MESSAGES.values()) + [settings.BROKER_GENERIC_DECLINE_MESSAGE]
        for message in messages:
            with self.subTest(message=message):
                self.assertTrue(message.strip())
                self.assertNotIn("\n", message)
                self.assertFalse(any(ch.isdigit() for ch in message))


if __name__ == "__main__":
    unittest.main()
