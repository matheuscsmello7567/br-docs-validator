"""Building blocks shared by every document type.

Nothing here uses regular expressions: inputs are bounded in length and scanned
once, character by character, so there is no backtracking to exploit (ReDoS).
"""

from __future__ import annotations

from collections.abc import Sequence

DIGITS = frozenset("0123456789")
UPPERCASE_LETTERS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
ALPHANUMERIC = DIGITS | UPPERCASE_LETTERS

#: Longest input accepted before any processing. A masked CNPJ has 18 characters;
#: the margin covers surrounding whitespace without letting a huge payload through.
MAX_INPUT_LENGTH = 64

_MASK_SLOT = "#"


def char_value(char: str) -> int:
    """Return the value a character contributes to the check digit.

    The Receita Federal defines it as the ASCII code minus 48, so ``"0"``..``"9"``
    keep their face value and ``"A"``..``"Z"`` map to 17..42.
    """
    return ord(char) - 48


def mod11_check_digit(body: str, weights: Sequence[int]) -> int:
    """Compute one modulo-11 check digit for ``body`` using ``weights``.

    A remainder of 0 or 1 yields 0; any other remainder ``r`` yields ``11 - r``.
    """
    if len(body) != len(weights):
        raise ValueError("body and weights must have the same length")
    total = sum(char_value(char) * weight for char, weight in zip(body, weights, strict=True))
    remainder = total % 11
    return 0 if remainder < 2 else 11 - remainder


def strip_mask(value: str, mask: str) -> str | None:
    """Return ``value`` without its mask, or ``None`` if it does not fit ``mask``.

    Two shapes are accepted: the bare characters, or the exact mask with every
    separator in its place. Partial or misplaced separators are rejected rather
    than silently dropped, so ``"1.2.3"``-style garbage never normalizes.
    """
    slots = mask.count(_MASK_SLOT)
    if len(value) == slots:
        return value
    if len(value) != len(mask):
        return None
    kept: list[str] = []
    for char, slot in zip(value, mask, strict=True):
        if slot == _MASK_SLOT:
            kept.append(char)
        elif char != slot:
            return None
    return "".join(kept)


def apply_mask(bare: str, mask: str) -> str:
    """Fill the ``#`` slots of ``mask`` with the characters of ``bare``."""
    chars = iter(bare)
    return "".join(next(chars) if slot == _MASK_SLOT else slot for slot in mask)
