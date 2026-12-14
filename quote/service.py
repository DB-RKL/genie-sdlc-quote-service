"""Quote and bind business rules (ARCH-2.2). Time is injected (ARCH-2.5)."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

from . import settings
from .appetite import declined_reasons, referral_reasons
from .broker_messages import broker_decline_message
from .errors import StateError
from .models import Quote, QuoteStatus, Risk
from .rating import rate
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
            # referral_reasons keeps the decline codes for one release (expand phase, ARCH-5.3).
            quote.status, quote.referral_reasons = QuoteStatus.DECLINED, declined
            if settings.FF_BROKER_DECLINE_REASON:
                quote.decline_reasons = list(declined)
                quote.broker_decline_message = broker_decline_message(declined)
        else:
            quote.premium = rate(risk)
            refer = referral_reasons(risk)
            if refer:
                quote.status, quote.referral_reasons = QuoteStatus.REFERRED, refer
        quote.history.append((now, quote.status.value))
        if quote.decline_reasons:
            # Record the reason codes that fired with the decision (AUD-1, AUD-3).
            quote.history.append((now, "decline_reasons:" + ",".join(quote.decline_reasons)))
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
