"""Persistence layer. In-memory implementation for tests and the demo."""
from __future__ import annotations

from .errors import NotFoundError
from .models import Quote


class InMemoryQuoteRepository:
    """Stores quotes in a dict keyed by quote_id."""

    def __init__(self) -> None:
        self._quotes: dict[str, Quote] = {}

    def add(self, quote: Quote) -> None:
        self._quotes[quote.quote_id] = quote

    def get(self, quote_id: str) -> Quote:
        try:
            return self._quotes[quote_id]
        except KeyError:
            raise NotFoundError("quote_not_found", f"quote {quote_id} not found") from None

    def list_for_broker(self, broker_id: str) -> list[Quote]:
        return sorted((q for q in self._quotes.values() if q.broker_id == broker_id), key=lambda q: q.created_at)
