"""Rating function (RATE-1). Pure and deterministic for a given rating table version (RATE-2)."""
from __future__ import annotations

from decimal import Decimal

from . import settings
from .errors import ValidationError
from .models import Risk
from .money import Money, round_money


def rate(risk: Risk) -> Money:
    """Return the technical premium for a risk using the current rating table."""
    if risk.annual_revenue <= 0:
        raise ValidationError("invalid_revenue", "annual revenue must be positive")
    base = settings.BASE_RATE_PER_1K.get(risk.cover.value)
    limit_factor = settings.LIMIT_FACTORS.get(risk.limit)
    industry_factor = settings.INDUSTRY_FACTORS.get(risk.industry)
    if limit_factor is None:
        raise ValidationError("unsupported_limit", f"limit {risk.limit} not in rating table")
    if base is None or industry_factor is None:
        raise ValidationError("unrated_risk", "cover or industry not in rating table")
    premium = (risk.annual_revenue / Decimal(1000)) * base * limit_factor * industry_factor
    return Money(max(round_money(premium), settings.MINIMUM_PREMIUM))
