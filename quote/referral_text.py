"""Fixed underwriter-facing sentences for referral reasons. Underwriting owns the wording.

Pure functions: no I/O apart from a structured log line on failure. Money is Decimal, never float.
"""
from __future__ import annotations

import json
import logging
from decimal import Decimal

from . import settings
from .models import Risk

logger = logging.getLogger(__name__)

GENERIC_SENTENCE = "Referred for underwriter review"

# reason code -> (template, risk attribute holding the value, settings attribute holding the threshold)
_TEMPLATES: dict[str, tuple[str, str, str]] = {
    "revenue_above_referral_threshold": (
        "Annual revenue {value} is above the referral threshold of {threshold}.",
        "annual_revenue",
        "REFER_REVENUE_ABOVE",
    ),
    # Wording provisional until Underwriting confirms it.
    "limit_above_referral_threshold": (
        "Requested limit {value} is above the referral threshold of {threshold}.",
        "limit",
        "REFER_LIMIT_ABOVE",
    ),
}


def format_amount(amount: object) -> str:
    """Comma-separated digits, no currency symbol. Decimals shown only for a non-zero fractional part."""
    if not isinstance(amount, Decimal) or not amount.is_finite():
        raise ValueError("amount must be a finite Decimal")
    if amount == amount.to_integral_value():
        return format(amount, ",.0f")
    return format(amount, ",f")


def _sentence_for(risk: Risk, code: object) -> str:
    template, value_attr, threshold_attr = _TEMPLATES[code]  # type: ignore[index]
    value = getattr(risk, value_attr)
    threshold = getattr(settings, threshold_attr)
    return template.format(value=format_amount(value), threshold=format_amount(threshold))


def _log_failure(quote_id: str | None, code: object) -> None:
    # Only the quote id and reason code are logged: no insured name or contact details.
    logger.warning(json.dumps({"event": "referral_sentence_failed", "quote_id": quote_id, "reason_code": str(code)}))


def build_sentences(risk: Risk, reasons: list[str] | None, quote_id: str | None = None) -> list[str]:
    """One sentence per reason, in order. Never raises for a bad reason, value or threshold."""
    if not reasons:
        return [GENERIC_SENTENCE]
    sentences: list[str] = []
    for code in reasons:
        try:
            sentences.append(_sentence_for(risk, code))
        except Exception:  # noqa: BLE001 - the explanation must never fail the quote response
            if code in _TEMPLATES:
                _log_failure(quote_id, code)
            sentences.append(GENERIC_SENTENCE)
    return sentences
