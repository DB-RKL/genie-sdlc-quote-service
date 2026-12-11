"""Appetite and referral rules (REF-1, REF-2). Pure functions returning reasons, never raising."""
from __future__ import annotations

from . import settings
from .models import Risk


def declined_reasons(risk: Risk) -> list[str]:
    """Reasons the risk is outside appetite (decline)."""
    return ["industry_out_of_appetite"] if risk.industry in settings.DECLINED_INDUSTRIES else []


def referral_reasons(risk: Risk) -> list[str]:
    """Reasons the risk must be referred to an underwriter before binding."""
    reasons = []
    if risk.annual_revenue > settings.REFER_REVENUE_ABOVE:
        reasons.append("revenue_above_referral_threshold")
    if risk.limit > settings.REFER_LIMIT_ABOVE:
        reasons.append("limit_above_referral_threshold")
    return reasons
