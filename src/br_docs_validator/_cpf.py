"""CPF (Cadastro de Pessoas Físicas): 9 digits plus 2 modulo-11 check digits."""

from __future__ import annotations

import random
from typing import ClassVar

from ._base import _Document
from ._core import DIGITS, mod11_check_digit

_DIGIT_ALPHABET = "0123456789"
_WEIGHTS_1 = tuple(range(10, 1, -1))  # 10..2
_WEIGHTS_2 = tuple(range(11, 1, -1))  # 11..2


class CPF(_Document):
    """Validate, normalize, format and generate CPF numbers."""

    name: ClassVar[str] = "CPF"
    mask: ClassVar[str] = "###.###.###-##"

    def generate(self, *, formatted: bool = False, rng: random.Random | None = None) -> str:
        """Return a random CPF that satisfies the algorithm, for tests and fixtures.

        It is not looked up anywhere, so it may coincide with a real person's CPF:
        never use generated numbers outside test data.
        """
        return self._generate(_DIGIT_ALPHABET, 9, formatted=formatted, rng=rng)

    def _has_allowed_characters(self, bare: str) -> bool:
        return DIGITS.issuperset(bare)

    @staticmethod
    def _with_check_digits(body: str) -> str:
        first = mod11_check_digit(body, _WEIGHTS_1)
        second = mod11_check_digit(f"{body}{first}", _WEIGHTS_2)
        return f"{body}{first}{second}"
