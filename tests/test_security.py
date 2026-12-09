"""Hostile and malformed input: wrong types, oversized payloads, data leakage."""

from __future__ import annotations

import time

import pytest

from br_docs_validator import (
    CNPJ,
    CPF,
    MAX_INPUT_LENGTH,
    DocumentValidator,
    InvalidDocumentError,
    Reason,
    cnpj,
    cpf,
)

VALIDATORS = [pytest.param(cpf, id="cpf"), pytest.param(cnpj, id="cnpj")]


class StrSubclass(str):
    """A str subclass is still a str and must be handled like one."""


@pytest.mark.parametrize("validator", VALIDATORS)
@pytest.mark.parametrize(
    "value",
    [None, 12345678909, 1.5, True, b"12345678909", ["1"], {"cpf": "1"}, object()],
)
def test_non_strings_are_invalid_not_crashes(validator: DocumentValidator, value: object) -> None:
    assert validator.is_valid(value) is False
    with pytest.raises(TypeError, match="must be a str"):
        validator.normalize(value)  # type: ignore[arg-type]


def test_str_subclass_is_accepted() -> None:
    assert cpf.normalize(StrSubclass("123.456.789-09")) == "12345678909"


@pytest.mark.parametrize("validator", VALIDATORS)
def test_oversized_input_is_rejected_before_processing(validator: DocumentValidator) -> None:
    payload = "1" * 10_000_000
    started = time.perf_counter()
    assert not validator.is_valid(payload)
    assert time.perf_counter() - started < 0.05
    with pytest.raises(InvalidDocumentError) as excinfo:
        validator.normalize(payload)
    assert excinfo.value.reason is Reason.TOO_LONG


def test_length_limit_boundary() -> None:
    padded = "123.456.789-09".center(MAX_INPUT_LENGTH)
    assert len(padded) == MAX_INPUT_LENGTH
    assert cpf.is_valid(padded)
    with pytest.raises(InvalidDocumentError) as excinfo:
        cpf.normalize(padded + " ")
    assert excinfo.value.reason is Reason.TOO_LONG


@pytest.mark.parametrize(
    ("validator", "value"),
    [
        (cpf, "123.456.789-00"),
        (cpf, "12345678900"),
        (cnpj, "12.ABC.345/01DE-99"),
        (cnpj, "12ABC34501DE99"),
    ],
)
def test_error_messages_never_echo_the_input(validator: DocumentValidator, value: str) -> None:
    with pytest.raises(InvalidDocumentError) as excinfo:
        validator.normalize(value)
    rendered = f"{excinfo.value} {excinfo.value!r} {excinfo.value.args}"
    bare = value.replace(".", "").replace("-", "").replace("/", "")
    for fragment in (value, bare, bare[:9], bare[-4:]):
        assert fragment not in rendered


def test_type_error_names_only_the_type() -> None:
    secret = 12345678909
    with pytest.raises(TypeError) as excinfo:
        cpf.normalize(secret)  # type: ignore[arg-type]
    assert str(secret) not in str(excinfo.value)
    assert "int" in str(excinfo.value)


def test_concrete_classes_satisfy_the_protocol() -> None:
    for validator in (CPF(), CNPJ(), CNPJ(alphanumeric=False)):
        assert isinstance(validator, DocumentValidator)
