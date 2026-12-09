"""CPF behaviour: validation, normalization, formatting and generation."""

from __future__ import annotations

import random

import pytest

from br_docs_validator import CPF, InvalidDocumentError, Reason, cpf

# Synthetic numbers computed from the public algorithm; they identify nobody.
VALID = ["12345678909", "00000000191", "98765432100", "10000000019"]


@pytest.mark.parametrize("value", VALID)
def test_valid_bare(value: str) -> None:
    assert cpf.is_valid(value)


@pytest.mark.parametrize("value", ["123.456.789-09", " 123.456.789-09 ", "\t12345678909\n"])
def test_valid_masked_or_padded(value: str) -> None:
    assert cpf.is_valid(value)
    assert cpf.normalize(value) == "12345678909"


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("12345678908", Reason.CHECK_DIGITS),  # DV2 wrong
        ("12345678919", Reason.CHECK_DIGITS),  # DV1 wrong, DV2 kept
        ("1234567890", Reason.FORMAT),  # 10 digits
        ("123456789091", Reason.FORMAT),  # 12 digits
        ("", Reason.FORMAT),
        ("...-", Reason.FORMAT),
        ("123.456.789.09", Reason.FORMAT),  # wrong separator
        ("123456789-09", Reason.FORMAT),  # partial mask
        ("1234567890A", Reason.CHARACTERS),  # letters are never valid in a CPF
        ("1234567890a", Reason.CHARACTERS),
        ("1234567890²", Reason.CHARACTERS),  # superscript two: isdigit() is True
        ("".join(chr(0x0660 + int(d)) for d in "12345678909"), Reason.CHARACTERS),  # Arabic-Indic
        ("".join(chr(0xFF10 + int(d)) for d in "12345678909"), Reason.CHARACTERS),  # fullwidth
        ("1234567890\x00", Reason.CHARACTERS),
    ],
)
def test_invalid(value: str, reason: Reason) -> None:
    assert not cpf.is_valid(value)
    with pytest.raises(InvalidDocumentError) as excinfo:
        cpf.normalize(value)
    assert excinfo.value.reason is reason
    assert excinfo.value.document_type == "CPF"


@pytest.mark.parametrize("digit", "0123456789")
def test_repeated_sequences_are_rejected(digit: str) -> None:
    # Every one of these passes the mod-11 arithmetic, but none is a real CPF.
    value = digit * 11
    assert not cpf.is_valid(value)
    with pytest.raises(InvalidDocumentError) as excinfo:
        cpf.normalize(value)
    assert excinfo.value.reason is Reason.REPEATED


def test_format() -> None:
    assert cpf.format("12345678909") == "123.456.789-09"
    assert cpf.format("123.456.789-09") == "123.456.789-09"


def test_format_rejects_invalid() -> None:
    with pytest.raises(InvalidDocumentError):
        cpf.format("12345678900")


def test_generate_is_valid_and_reproducible() -> None:
    first = cpf.generate(rng=random.Random(42))
    assert first == cpf.generate(rng=random.Random(42))
    assert cpf.is_valid(first)
    assert len(first) == 11
    assert first.isascii()
    assert first.isdigit()


def test_generate_formatted() -> None:
    value = cpf.generate(formatted=True, rng=random.Random(7))
    assert len(value) == 14
    assert cpf.format(value) == value


def test_generate_never_returns_repeated_sequence() -> None:
    class AlwaysSeven(random.Random):
        """Yields 7 first, forcing the generator to retry past 777.777.777-77."""

        calls = 0

        def choice(self, seq):  # type: ignore[no-untyped-def]
            self.calls += 1
            return seq[7] if self.calls <= 9 else super().choice(seq)

    assert cpf.is_valid(cpf.generate(rng=AlwaysSeven(1)))


def test_known_blind_spot_of_the_algorithm() -> None:
    # Remainders 0 and 1 both yield check digit 0, and weight 11 vanishes mod 11,
    # so a few single-digit changes go unnoticed. Found by property-based testing.
    assert cpf.is_valid("660.487.647-07")
    assert cpf.is_valid("560.487.647-07")


def test_default_instance_is_a_cpf() -> None:
    assert isinstance(cpf, CPF)
