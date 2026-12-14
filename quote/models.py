"""Quote data model. Money is Decimal (MON-1); timestamps are UTC (ARCH-5.2)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum

from .money import Money


class Cover(str, Enum):
    CYBER = "CYBER"
    PI = "PI"  # professional indemnity
    ML = "ML"  # management liability


class QuoteStatus(str, Enum):
    QUOTED = "QUOTED"
    REFERRED = "REFERRED"
    DECLINED = "DECLINED"
    BOUND = "BOUND"


@dataclass(frozen=True)
class Risk:
    insured_name: str
    industry: str
    annual_revenue: Decimal
    cover: Cover
    limit: Decimal


@dataclass
class Quote:
    quote_id: str
    broker_id: str
    risk: Risk
    created_at: datetime
    expires_at: datetime
    rating_table_version: str
    premium: Money | None = None
    status: QuoteStatus = QuoteStatus.QUOTED
    referral_reasons: list[str] = field(default_factory=list)
    history: list[tuple[datetime, str]] = field(default_factory=list)
    # Internal decline reason codes and the broker-facing sentence, fixed at decision time (DEMO-5).
    decline_reasons: list[str] = field(default_factory=list)
    broker_decline_message: str | None = None
