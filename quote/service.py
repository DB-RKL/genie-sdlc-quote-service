"""Quote and bind business rules (ARCH-2.2). Time is injected (ARCH-2.5)."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

from . import settings
from .appetite import declined_reasons, referral_reasons
from .errors import StateError
from .models import Quote, QuoteStatus, Risk
from .rating import rate
from .referral_text import GENERIC_SENTENCE, build_sentences
from .repository import InMemoryQuoteRepository

Clock = Callable[[], datetime]


class QuoteService:
    """Quote lifecycle: quote, refer or decline, bind."""

    def __init__(self, repo: InMemoryQuoteRepository, clock: Clock) -> None:
        self.repo = repo
        self.clock = clock
        self._seq = 0

    def _next_id(self) -> str:
        self._seq += 1
        return f"Q-{self._seq:05d}"

    def create_quote(self, broker_id: str, risk: Risk) -> Quote:
        """Apply appetite rules, rate the risk and store the quote."""
        now = self.clock()
        quote = Quote(self._next_id(), broker_id, risk, now, now + timedelta(days=settings.QUOTE_VALIDITY_DAYS),
                      settings.RATING_TABLE_VERSION)
        declined = declined_reasons(risk)
        if declined:
            quote.status, quote.referral_reasons = QuoteStatus.DECLINED, declined
        else:
            quote.premium = rate(risk)
            refer = referral_reasons(risk)
            if refer:
                quote.status, quote.referral_reasons = QuoteStatus.REFERRED, refer
        quote.history.append((now, quote.status.value))
        self.repo.add(quote)
        return quote

    def bind(self, quote_id: str) -> Quote:
        """Bind a QUOTED, unexpired quote."""
        quote = self.repo.get(quote_id)
        if quote.status != QuoteStatus.QUOTED:
            raise StateError("not_bindable", f"cannot bind a {quote.status.value} quote")
        now = self.clock()
        if now > quote.expires_at:
            raise StateError("quote_expired", "quote validity period has passed")
        quote.status = QuoteStatus.BOUND
        quote.history.append((now, QuoteStatus.BOUND.value))
        return quote

    def get(self, quote_id: str) -> Quote:
        return self.repo.get(quote_id)

    def underwriter_detail(self, quote: Quote) -> list[str] | None:
        """Read-only. Plain-English referral sentences, or None unless the quote is REFERRED and the flag is on.

        Never raises: any failure falls back to the generic sentence.
        """
        if quote.status != QuoteStatus.REFERRED or not settings.FF_UNDERWRITER_DETAIL:
            return None
        try:
            return build_sentences(quote.risk, quote.referral_reasons, quote.quote_id)
        except Exception:  # noqa: BLE001 - the explanation must never fail the quote response
            return [GENERIC_SENTENCE for _ in (quote.referral_reasons or [None])]
