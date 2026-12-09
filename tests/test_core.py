"""Check-digit arithmetic and mask handling shared by every document type."""

from __future__ import annotations

import pytest

from br_docs_validator._core import apply_mask, char_value, mod11_check_digit, strip_mask

CNPJ_WEIGHTS_1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
CNPJ_WEIGHTS_2 = (6, *CNPJ_WEIGHTS_1)


@pytest.mark.parametrize(
    ("char", "expected"),
    [("0", 0), ("9", 9), ("A", 17), ("B", 18), ("Z", 42)],
)
def test_char_value_is_ascii_code_minus_48(char: str, expected: int) -> None:
    assert char_value(char) == expected


def test_official_alphanumeric_example_from_receita_federal() -> None:
    # Manual "Cálculo dos dígitos verificadores de CNPJ alfanumérico" (RFB/Serpro):
    # 12.ABC.345/01DE -> first sum 459, remainder 8, DV1 = 3; then DV2 = 5.
    assert mod11_check_digit("12ABC34501DE", CNPJ_WEIGHTS_1) == 3
    assert mod11_check_digit("12ABC34501DE3", CNPJ_WEIGHTS_2) == 5


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("0", 0),  # remainder 0 -> 0
        ("1", 0),  # remainder 1 -> 0 (11 - 1 would be two digits)
        ("2", 9),  # remainder 2 -> 11 - 2
        ("A", 5),  # 17 % 11 = 6 -> 5
        ("Z", 2),  # 42 % 11 = 9 -> 2
    ],
)
def test_mod11_remainder_rule(body: str, expected: int) -> None:
    assert mod11_check_digit(body, (1,)) == expected


def test_mod11_rejects_mismatched_weights() -> None:
    with pytest.raises(ValueError, match="weights"):
        mod11_check_digit("123", (1, 2))


MASK = "###.###-##"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("12345678", "12345678"),  # bare
        ("123.456-78", "12345678"),  # exact mask
        ("123-456.78", None),  # separators swapped
        ("1234.56-78", None),  # separator out of place
        ("123.45678", None),  # partial mask
        ("1234567", None),  # too short
        ("123456789", None),  # too long
        ("", None),
    ],
)
def test_strip_mask(value: str, expected: str | None) -> None:
    assert strip_mask(value, MASK) == expected


def test_apply_mask_round_trips() -> None:
    assert apply_mask("12345678", MASK) == "123.456-78"
    assert strip_mask(apply_mask("12345678", MASK), MASK) == "12345678"
