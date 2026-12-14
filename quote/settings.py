"""Configuration (ARCH-1.5). All values are SYNTHETIC demo figures, not real rates."""
from __future__ import annotations

from decimal import Decimal

RATING_TABLE_VERSION = "RT-2026.1"
QUOTE_VALIDITY_DAYS = 30
MINIMUM_PREMIUM = Decimal("250.00")

# Base rate per 1,000 of annual revenue, by cover (synthetic).
BASE_RATE_PER_1K = {"CYBER": Decimal("1.20"), "PI": Decimal("0.90"), "ML": Decimal("0.60")}
# Limit factors keyed by limit of indemnity (synthetic).
LIMIT_FACTORS = {Decimal("1000000"): Decimal("1.00"), Decimal("2000000"): Decimal("1.45"), Decimal("5000000"): Decimal("2.10")}
# Industry factors (synthetic); industries missing here are out of appetite.
INDUSTRY_FACTORS = {"technology": Decimal("1.10"), "professional_services": Decimal("1.00"), "retail": Decimal("1.25"), "manufacturing": Decimal("1.05")}

# Appetite and referral thresholds (REF-1, synthetic).
DECLINED_INDUSTRIES = {"gambling", "crypto_exchange"}
REFER_REVENUE_ABOVE = Decimal("50000000")
REFER_LIMIT_ABOVE = Decimal("2000000")

# Broker-facing decline reasons (DEMO-5).
# Feature flag ff_broker_decline_reason, default OFF in PROD (ARCH-1.6).
FF_BROKER_DECLINE_REASON = False
# One plain-English line per broker-safe decline code, no numbers.
# DRAFT wording: pending approval by the head of broker support.
BROKER_DECLINE_MESSAGES: dict[str, str] = {
    "industry_out_of_appetite": "This type of business is outside our current underwriting appetite.",
}
# Decline codes that must never be shown to brokers (internal screening or sanctions).
BROKER_INTERNAL_DECLINE_CODES: frozenset[str] = frozenset()
# Shown when a reason is internal-only or has no configured message.
BROKER_GENERIC_DECLINE_MESSAGE = "We are unable to offer terms for this risk"
