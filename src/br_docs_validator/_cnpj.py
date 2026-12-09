"""CNPJ (Cadastro Nacional da Pessoa Jurídica), numeric and alphanumeric.

Since IN RFB nº 2.229/2024 the first 12 positions may hold ``0-9`` or ``A-Z``; the
two check digits stay numeric and keep the modulo-11 rule, with each character
worth its ASCII code minus 48. Existing numeric CNPJs remain valid unchanged.
"""

from __future__ import annotations

import random
from typing import ClassVar

from ._base import _Document
from ._core import ALPHANUMERIC, DIGITS, mod11_check_digit

_BODY_LENGTH = 12
_DIGIT_ALPHABET = "0123456789"
_ALPHANUMERIC_ALPHABET = _DIGIT_ALPHABET + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Weights run 2..9 from right to left, restarting after 9.
_WEIGHTS_1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_WEIGHTS_2 = (6, *_WEIGHTS_1)


class CNPJ(_Document):
    """Validate, normalize, format and generate CNPJ numbers.

    ``alphanumeric=False`` restricts the validator to the legacy all-digit format,
    for systems that cannot store letters yet.
    """

    name: ClassVar[str] = "CNPJ"
    mask: ClassVar[str] = "##.###.###/####-##"

    def __init__(self, *, alphanumeric: bool = True) -> None:
        self.alphanumeric = alphanumeric

    def generate(
        self,
        *,
        formatted: bool = False,
        rng: random.Random | None = None,
        alphanumeric: bool = False,
    ) -> str:
        """Return a random CNPJ that satisfies the algorithm, for tests and fixtures.

        ``alphanumeric=True`` allows letters in the body. The number is not looked up
        anywhere and may coincide with a registered company.
        """
        if alphanumeric and not self.alphanumeric:
            raise ValueError("this validator only accepts numeric CNPJs; alphanumeric is off")
        alphabet = _ALPHANUMERIC_ALPHABET if alphanumeric else _DIGIT_ALPHABET
        return self._generate(alphabet, _BODY_LENGTH, formatted=formatted, rng=rng)

    def _has_allowed_characters(self, bare: str) -> bool:
        body_alphabet = ALPHANUMERIC if self.alphanumeric else DIGITS
        body, check_digits = bare[:_BODY_LENGTH], bare[_BODY_LENGTH:]
        return body_alphabet.issuperset(body) and DIGITS.issuperset(check_digits)

    @staticmethod
    def _with_check_digits(body: str) -> str:
        first = mod11_check_digit(body, _WEIGHTS_1)
        second = mod11_check_digit(f"{body}{first}", _WEIGHTS_2)
        return f"{body}{first}{second}"
