"""CNPJ behaviour, numeric (legacy) and alphanumeric (IN RFB 2.229/2024)."""

from __future__ import annotations

import random
import string

import pytest

from br_docs_validator import CNPJ, InvalidDocumentError, Reason, cnpj
from br_docs_validator._core import char_value

OFFICIAL_EXAMPLE = "12.ABC.345/01DE-35"
NUMERIC = ["11222333000181", "11.222.333/0001-81"]
ALPHANUMERIC = [OFFICIAL_EXAMPLE, "12ABC34501DE35", "A1B2C3D4E5F668", "12abc34501de35"]


@pytest.mark.parametrize("value", NUMERIC + ALPHANUMERIC)
def test_valid(value: str) -> None:
    assert cnpj.is_valid(value)


def test_normalize_uppercases_and_strips_mask() -> None:
    assert cnpj.normalize(" 12.abc.345/01de-35 ") == "12ABC34501DE35"


def test_format() -> None:
    assert cnpj.format("12ABC34501DE35") == OFFICIAL_EXAMPLE
    assert cnpj.format("11222333000181") == "11.222.333/0001-81"


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("12ABC34501DE36", Reason.CHECK_DIGITS),
        ("12ABC34501DE45", Reason.CHECK_DIGITS),
        ("11222333000182", Reason.CHECK_DIGITS),
        ("12ABC34501DE3", Reason.FORMAT),  # 13 chars
        ("12ABC34501DE351", Reason.FORMAT),  # 15 chars
        ("12.ABC.345-01DE/35", Reason.FORMAT),  # separators swapped
        ("12ABC34501DE3A", Reason.CHARACTERS),  # check digits are always numeric
        ("12ABC34501D#35", Reason.CHARACTERS),
        ("12ABC34501DÉ35", Reason.CHARACTERS),  # E with acute accent
        ("12ABC34501D" + chr(0x131) + "35", Reason.CHARACTERS),  # dotless i -> "I"
    ],
)
def test_invalid(value: str, reason: Reason) -> None:
    assert not cnpj.is_valid(value)
    with pytest.raises(InvalidDocumentError) as excinfo:
        cnpj.normalize(value)
    assert excinfo.value.reason is reason
    assert excinfo.value.document_type == "CNPJ"


@pytest.mark.parametrize("position", range(14))
def test_single_character_changes_are_detected(position: int) -> None:
    bare = "12ABC34501DE35"
    alphabet = string.digits if position >= 12 else string.digits + string.ascii_uppercase
    for replacement in alphabet:
        if replacement == bare[position]:
            continue
        mutated = bare[:position] + replacement + bare[position + 1 :]
        # Blind spot of modulo 11 over the 0..42 value range (see next test).
        if (char_value(replacement) - char_value(bare[position])) % 11 == 0:
            continue
        assert not cnpj.is_valid(mutated), mutated


def test_known_blind_spot_of_the_official_algorithm() -> None:
    # "C" is worth 19 and "8" is worth 8: they differ by 11, so swapping one for
    # the other leaves both check digits unchanged. This is a property of the
    # algorithm the Receita Federal published, not of this library.
    assert cnpj.is_valid("12ABC34501DE35")
    assert cnpj.is_valid("12AB834501DE35")


@pytest.mark.parametrize("digit", string.digits)
def test_repeated_sequences_are_rejected(digit: str) -> None:
    # 00000000000000 even passes the mod-11 arithmetic; the rest fail it anyway,
    # but the library reports the more specific reason for all of them.
    with pytest.raises(InvalidDocumentError) as excinfo:
        cnpj.normalize(digit * 14)
    assert excinfo.value.reason is Reason.REPEATED


def test_numeric_only_mode_rejects_letters() -> None:
    legacy = CNPJ(alphanumeric=False)
    assert legacy.is_valid("11222333000181")
    assert not legacy.is_valid(OFFICIAL_EXAMPLE)
    with pytest.raises(InvalidDocumentError) as excinfo:
        legacy.normalize(OFFICIAL_EXAMPLE)
    assert excinfo.value.reason is Reason.CHARACTERS


def test_generate_numeric_by_default() -> None:
    value = cnpj.generate(rng=random.Random(1))
    assert value.isdigit()
    assert cnpj.is_valid(value)
    assert value == cnpj.generate(rng=random.Random(1))


def test_generate_alphanumeric() -> None:
    values = [cnpj.generate(alphanumeric=True, rng=random.Random(seed)) for seed in range(50)]
    assert all(cnpj.is_valid(v) for v in values)
    assert any(not v[:12].isdigit() for v in values)
    assert all(v[12:].isdigit() for v in values)


def test_generate_formatted() -> None:
    value = cnpj.generate(alphanumeric=True, formatted=True, rng=random.Random(3))
    assert len(value) == 18
    assert cnpj.format(value) == value


def test_numeric_only_mode_refuses_to_generate_alphanumeric() -> None:
    with pytest.raises(ValueError, match="alphanumeric"):
        CNPJ(alphanumeric=False).generate(alphanumeric=True)
