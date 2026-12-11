"""HTTP mapping layer (ARCH-2.3). No business rules here. Money is serialised as a string (API-3)."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from .errors import DomainError, NotFoundError, StateError, ValidationError
from .models import Cover, Risk
from .service import QuoteService


def _quote_json(q, service: QuoteService) -> dict[str, Any]:
    body = {
        "quote_id": q.quote_id,
        "status": q.status.value,
        "premium": str(q.premium.amount) if q.premium else None,
        "currency": q.premium.currency if q.premium else None,
        "rating_table_version": q.rating_table_version,
        "referral_reasons": list(q.referral_reasons),
        "expires_at": q.expires_at.isoformat(),
    }
    detail = service.underwriter_detail(q)
    if detail is not None:
        body["underwriter_detail"] = detail
    return body


def _status_for(err: DomainError) -> int:
    if isinstance(err, NotFoundError):
        return 404
    if isinstance(err, StateError):
        return 409
    if isinstance(err, ValidationError):
        return 422
    return 400


def _risk(body: dict) -> Risk:
    try:
        return Risk(body["insured_name"], body["industry"], Decimal(str(body["annual_revenue"])),
                    Cover(body["cover"]), Decimal(str(body["limit"])))
    except (KeyError, ValueError, InvalidOperation) as exc:
        raise ValidationError("invalid_request", str(exc)) from None


def handle(service: QuoteService, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    """Dispatch a request to the service and return (status, json_body)."""
    body = body or {}
    parts = [p for p in path.strip("/").split("/") if p]
    try:
        if method == "POST" and parts == ["v1", "quotes"]:
            return 201, _quote_json(service.create_quote(body.get("broker_id", ""), _risk(body)), service)
        if method == "GET" and len(parts) == 3 and parts[:2] == ["v1", "quotes"]:
            return 200, _quote_json(service.get(parts[2]), service)
        if method == "POST" and len(parts) == 4 and parts[:2] == ["v1", "quotes"] and parts[3] == "bind":
            return 200, _quote_json(service.bind(parts[2]), service)
        return 404, {"error": "route_not_found"}
    except DomainError as err:
        return _status_for(err), {"error": err.code, "message": err.message}
