"""Domain error types for quote-service (ARCH-3.1)."""
from __future__ import annotations


class DomainError(Exception):
    """Base class for business rule violations. `code` is stable and machine-readable."""

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code
        self.message = message or code


class ValidationError(DomainError):
    """Input failed validation (HTTP 422)."""


class StateError(DomainError):
    """Operation conflicts with the current quote state (HTTP 409)."""


class NotFoundError(DomainError):
    """Entity does not exist (HTTP 404)."""
