"""The public contract and the shared validation pipeline."""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import ClassVar, Protocol, runtime_checkable

from ._core import MAX_INPUT_LENGTH, apply_mask, strip_mask
from .exceptions import InvalidDocumentError, Reason

_SYSTEM_RANDOM = random.SystemRandom()
#: A sane random source needs one or two tries; a broken one must not hang us.
_MAX_GENERATION_ATTEMPTS = 1_000


@runtime_checkable
class DocumentValidator(Protocol):
    """What every document type offers. Depend on this, not on a concrete class."""

    def is_valid(self, value: object) -> bool:
        """Return whether ``value`` is a valid document. Never raises."""
        ...

    def normalize(self, value: str) -> str:
        """Return the canonical form (no mask, uppercase) or raise."""
        ...

    def format(self, value: str) -> str:
        """Return the masked form or raise."""
        ...

    def generate(self, *, formatted: bool = False, rng: random.Random | None = None) -> str:
        """Return a synthetic, valid document for tests and fixtures."""
        ...


class _Document(ABC):
    """Template method: subclasses declare their shape and check digits only."""

    name: ClassVar[str]
    mask: ClassVar[str]

    def is_valid(self, value: object) -> bool:
        if not isinstance(value, str):
            return False
        try:
            self.normalize(value)
        except InvalidDocumentError:
            return False
        return True

    def normalize(self, value: str) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{self.name} must be a str, not {type(value).__name__}")
        # Work on an exact str: a subclass could override len(), strip(), upper()...
        value = str.__str__(value)
        # Bound the work before touching the content (OWASP: input validation, DoS).
        if len(value) > MAX_INPUT_LENGTH:
            raise self._error(Reason.TOO_LONG)
        # Only plain spaces are forgiven. str.strip() would also eat tabs, newlines
        # and control bytes that the caller may still hold in the raw value.
        value = value.strip(" ")
        # Check ASCII *before* upper(): the dotless i (U+0131) uppercases to "I"
        # and the long s (U+017F) to "S", which would smuggle non-ASCII input in.
        if not value.isascii():
            raise self._error(Reason.CHARACTERS)
        bare = strip_mask(value.upper(), self.mask)
        if bare is None:
            raise self._error(Reason.FORMAT)
        if not self._has_allowed_characters(bare):
            raise self._error(Reason.CHARACTERS)
        if len(set(bare)) == 1:
            raise self._error(Reason.REPEATED)
        if self._with_check_digits(bare[:-2]) != bare:
            raise self._error(Reason.CHECK_DIGITS)
        return bare

    def format(self, value: str) -> str:
        return apply_mask(self.normalize(value), self.mask)

    def _generate(
        self, alphabet: str, length: int, *, formatted: bool, rng: random.Random | None
    ) -> str:
        source = _SYSTEM_RANDOM if rng is None else rng
        for _ in range(_MAX_GENERATION_ATTEMPTS):
            body = "".join(source.choice(alphabet) for _ in range(length))
            if len(set(body)) > 1:
                document = self._with_check_digits(body)
                return apply_mask(document, self.mask) if formatted else document
        raise RuntimeError("the random source keeps producing repeated sequences")

    def _error(self, reason: Reason) -> InvalidDocumentError:
        return InvalidDocumentError(self.name, reason)

    @abstractmethod
    def _has_allowed_characters(self, bare: str) -> bool:
        """Whether every character of the unmasked value is allowed in its position."""

    @staticmethod
    @abstractmethod
    def _with_check_digits(body: str) -> str:
        """Return ``body`` followed by its two check digits."""
