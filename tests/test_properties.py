"""Property-based tests: invariants that must hold for any input."""

from __future__ import annotations

import random

from hypothesis import given, settings
from hypothesis import strategies as st

from br_docs_validator import cnpj, cpf

# No per-example deadline: a cold CI runner must not turn into a flaky failure.
settings.register_profile("ci", deadline=None)
settings.load_profile("ci")

seeds = st.integers(min_value=0, max_value=2**32 - 1)


@given(st.text(max_size=100))
def test_is_valid_never_raises_on_arbitrary_text(value: str) -> None:
    assert isinstance(cpf.is_valid(value), bool)
    assert isinstance(cnpj.is_valid(value), bool)


@given(
    st.one_of(
        st.none(),
        st.booleans(),
        st.integers(),
        st.floats(),
        st.binary(max_size=30),
        st.lists(st.text(max_size=3), max_size=3),
        st.dictionaries(st.text(max_size=3), st.integers(), max_size=3),
    )
)
def test_is_valid_never_raises_on_arbitrary_objects(value: object) -> None:
    cpf.is_valid(value)
    cnpj.is_valid(value)


@given(seeds)
def test_generated_cpf_round_trips(seed: int) -> None:
    value = cpf.generate(rng=random.Random(seed))
    assert cpf.is_valid(value)
    assert cpf.normalize(cpf.format(value)) == value
    assert cpf.normalize(value) == cpf.normalize(cpf.normalize(value))


@given(seeds, st.booleans())
def test_generated_cnpj_round_trips(seed: int, alphanumeric: bool) -> None:
    value = cnpj.generate(alphanumeric=alphanumeric, rng=random.Random(seed))
    assert cnpj.is_valid(value)
    assert cnpj.normalize(cnpj.format(value)) == value
    assert cnpj.normalize(value.lower()) == value
