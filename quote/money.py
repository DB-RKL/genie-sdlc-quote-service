"""Money helpers. Money is Decimal with an ISO-4217 currency, rounded half-up to 2 dp (MON-1, MON-2)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

TWO_DP = Decimal("0.01")


def round_money(value: Decimal) -> Decimal:
    """Round a Decimal amount to 2 dp using ROUND_HALF_UP (MON-2)."""
    if not isinstance(value, Decimal):
        raise TypeError("money must be Decimal, never float (MON-1)")
    return value.quantize(TWO_DP, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str = "GBP"

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", round_money(self.amount))

    def __add__(self, other: "Money") -> "Money":
        if other.currency != self.currency:
            raise ValueError("currency mismatch")
        return Money(self.amount + other.amount, self.currency)
