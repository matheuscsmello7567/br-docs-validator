"""Hostile and malformed input: wrong types, oversized payloads, data leakage."""

from __future__ import annotations

import random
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
    assert time.perf_counter() - started < 0.5  # microseconds in practice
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


@pytest.mark.parametrize("validator", VALIDATORS)
@pytest.mark.parametrize("wrapper", ["\x1f{}", "{}\n", "\t{}", "{}\r", "\v{}\f", "{}\x1c"])
def test_control_characters_around_the_value_are_rejected(
    validator: DocumentValidator, wrapper: str
) -> None:
    # str.strip() would remove these, letting a raw value with control bytes pass
    # is_valid() and then flow into a database key or a log line unchanged.
    value = wrapper.format(validator.generate(rng=random.Random(5)))
    assert not validator.is_valid(value)


class HostileStr(str):
    """Overrides the methods a naive validator would trust."""

    def __len__(self) -> int:
        raise RuntimeError("boom")

    def strip(self, chars: str | None = None) -> str:
        return self

    def upper(self) -> str:
        return self

    def isascii(self) -> bool:
        return True


def test_hostile_str_subclass_cannot_bypass_checks() -> None:
    assert cpf.is_valid(HostileStr("123.456.789-09"))
    result = cpf.normalize(HostileStr("123.456.789-09"))
    assert type(result) is str
    assert not cpf.is_valid(HostileStr("1" * 100))
    assert not cnpj.is_valid(HostileStr("12ABC34501D\u013135"))


class StuckRandom(random.Random):
    """A broken source of randomness that always returns the same symbol."""

    def choice(self, seq):  # type: ignore[no-untyped-def]
        return seq[5]


@pytest.mark.parametrize("validator", VALIDATORS)
def test_generate_gives_up_on_a_degenerate_rng(validator: DocumentValidator) -> None:
    with pytest.raises(RuntimeError, match="random"):
        validator.generate(rng=StuckRandom())
