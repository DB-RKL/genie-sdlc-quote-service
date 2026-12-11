from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from quote.models import Cover, Risk
from quote.repository import InMemoryQuoteRepository
from quote.service import QuoteService


class FixedClock:
    """Deterministic clock for tests (TEST-2)."""

    def __init__(self, start: datetime | None = None) -> None:
        self.now = start or datetime(2026, 1, 15, 9, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs) -> None:
        self.now = self.now + timedelta(**kwargs)


def make_service():
    clock = FixedClock()
    return QuoteService(InMemoryQuoteRepository(), clock), clock


def risk(**overrides) -> Risk:
    values = dict(insured_name="Example Analytics Ltd", industry="technology", annual_revenue=Decimal("2000000"),
                  cover=Cover.CYBER, limit=Decimal("1000000"))
    values.update(overrides)
    return Risk(**values)
