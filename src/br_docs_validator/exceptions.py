"""Errors raised by the validators.

Messages are fixed strings: they never echo the value that was rejected, because
a CPF or CNPJ is personal data (LGPD) and exception text tends to end up in logs.
"""

from __future__ import annotations

from enum import Enum


class Reason(str, Enum):
    """Why a value was rejected. Stable, machine-readable, free of user data."""

    TOO_LONG = "input exceeds the maximum accepted length"
    FORMAT = "unexpected length or mask"
    CHARACTERS = "contains characters that are not allowed"
    REPEATED = "repeated-character sequence"
    CHECK_DIGITS = "check digits do not match"


class InvalidDocumentError(ValueError):
    """Raised when a value is not a valid document of the expected type."""

    def __init__(self, document_type: str, reason: Reason) -> None:
        self.document_type = document_type
        self.reason = reason
        super().__init__(f"invalid {document_type}: {reason.value}")
