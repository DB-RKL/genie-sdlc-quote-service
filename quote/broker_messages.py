"""Broker-facing decline message (DEMO-5). Pure service-layer rule (ARCH-2.2)."""
from __future__ import annotations

from . import settings


def broker_decline_message(codes: list[str]) -> str:
    """Return the one-line message a broker sees for a declined quote.

    Internal-only or unmapped codes give the generic message, so a raw or
    internal reason code is never shown to a broker.
    """
    if not codes:
        raise ValueError("codes must not be empty")
    if any(code in settings.BROKER_INTERNAL_DECLINE_CODES for code in codes):
        return settings.BROKER_GENERIC_DECLINE_MESSAGE
    if all(code in settings.BROKER_DECLINE_MESSAGES for code in codes):
        return settings.BROKER_DECLINE_MESSAGES[codes[0]]
    return settings.BROKER_GENERIC_DECLINE_MESSAGE
