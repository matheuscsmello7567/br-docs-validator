# br-docs-validator

[![CI](https://github.com/matheuscsmello7567/br-docs-validator/actions/workflows/ci.yml/badge.svg)](https://github.com/matheuscsmello7567/br-docs-validator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Typed](https://img.shields.io/badge/typing-strict-informational)

> **A typed, zero-dependency Python library that validates, normalizes, formats and generates Brazilian CPF and CNPJ numbers, including the new alphanumeric CNPJ that the Receita Federal started issuing in July 2026.**

Most validators in the wild still reject `12.ABC.345/01DE-35`. This one accepts it, alongside every existing numeric CNPJ.

## Demo

The block below is executed by the test suite (`pytest --doctest-glob=README.md`), so it cannot drift from the code:

```python
>>> from br_docs_validator import cnpj, cpf

>>> cnpj.is_valid("12.ABC.345/01DE-35")        # alphanumeric CNPJ, official example
True
>>> cnpj.normalize(" 12.abc.345/01de-35 ")     # trims, uppercases, drops the mask
'12ABC34501DE35'
>>> cnpj.format("11222333000181")              # numeric CNPJs keep working
'11.222.333/0001-81'

>>> cpf.is_valid("123.456.789-09")
True
>>> cpf.is_valid("111.111.111-11")             # passes mod 11, but is a known fake
False
>>> cpf.is_valid(12345678909)                  # wrong type: False, never an exception
False

>>> cpf.normalize("123.456.789-00")
Traceback (most recent call last):
    ...
br_docs_validator.exceptions.InvalidDocumentError: invalid CPF: check digits do not match

>>> import random                              # synthetic numbers for tests and fixtures
>>> cpf.generate(formatted=True, rng=random.Random(2026))
'158.813.998-03'
>>> cnpj.generate(alphanumeric=True, formatted=True, rng=random.Random(2026))
'7K.WW6.EZQ/ZVSF-04'

```

The error message never contains the rejected value, and `err.reason` gives a machine-readable cause (`Reason.CHECK_DIGITS`, `Reason.REPEATED`, `Reason.FORMAT`, ...).

## API

| Call | Returns | On bad input |
| --- | --- | --- |
| `is_valid(value: object)` | `bool` | `False` (any type, never raises) |
| `normalize(value: str)` | bare, uppercase string | `InvalidDocumentError` / `TypeError` |
| `format(value: str)` | masked string | `InvalidDocumentError` / `TypeError` |
| `generate(*, formatted=False, rng=None)` | synthetic valid document | n/a |

`cpf` and `cnpj` are ready-made instances. `CNPJ(alphanumeric=False)` restricts validation to the legacy all-digit format, for systems that cannot store letters yet; `cnpj.generate(alphanumeric=True)` produces letters in the body. Both classes satisfy the `DocumentValidator` protocol, so application code can depend on the protocol instead of a concrete type.

## Stack

- Python 3.10+ standard library only: no runtime dependencies to audit or update.
- Tests: pytest + [Hypothesis](https://hypothesis.readthedocs.io/) (property-based), 100% line coverage enforced in CI · Lint: ruff · Types: mypy `--strict` with `py.typed` · CI: GitHub Actions with uv on Python 3.10 to 3.14.

## Run

```bash
uv run --with git+https://github.com/matheuscsmello7567/br-docs-validator python -c "from br_docs_validator import cnpj; print(cnpj.format('12abc34501de35'))"
```

Prerequisite: [uv](https://docs.astral.sh/uv/). To use it in a project: `uv add git+https://github.com/matheuscsmello7567/br-docs-validator`.

## Test

```bash
uv run pytest        # unit, security, property-based and README doctests
uv run mypy          # strict type check
uv run ruff check . # lint
```

## How the check digits work

Both documents use modulo 11. Each character is multiplied by a weight, the products are summed, and the remainder `r` of the division by 11 gives the digit: `0` when `r < 2`, otherwise `11 - r`. The second check digit repeats the process including the first.

- **CPF**: 9 digits, weights 10..2 for the first check digit and 11..2 for the second.
- **CNPJ**: 12 characters, weights 2..9 applied from right to left and restarting after 9. Since the alphanumeric format, each character is worth **its ASCII code minus 48**: digits keep their value and `A`..`Z` become 17..42. The two check digits remain numeric, and every existing CNPJ keeps validating unchanged.

Source: Receita Federal, [*Cálculo dos dígitos verificadores de CNPJ alfanumérico*](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj/manual-dv-cnpj.pdf), [Perguntas e respostas: CNPJ alfanumérico](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/cnpj/cnpj-alfanumerico.pdf) and the [announcement](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2024/outubro/cnpj-tera-letras-e-numeros-a-partir-de-julho-de-2026) of IN RFB nº 2.229/2024. The official worked example, `12.ABC.345/01DE` → sum 459, remainder 8, check digits `35`, is a test case in [`tests/test_core.py`](tests/test_core.py).

## Technical decisions

- **One validator per document behind a `Protocol`.** `CPF` and `CNPJ` only declare what differs (mask, allowed characters, weights); the pipeline type → length → charset → mask → repetition → check digits lives once in a small base class. Adding another document type does not touch the existing ones. A plugin registry was rejected as over-engineering for two types.
- **No regular expressions.** Input is capped at 64 characters *before* any processing and then scanned once against explicit ASCII sets. There is nothing to backtrack, so no ReDoS, and a 10 MB payload is rejected in constant time (there is a test for that).
- **ASCII sets, never `str.isdigit()`.** `isdigit()` is true for `²`, Arabic-Indic and fullwidth digits. The ASCII check also runs *before* `upper()`, because the Turkish dotless `ı` uppercases to `I`.
- **Strict masks.** A value is accepted bare or with every separator exactly where the mask puts it. Partial or misplaced separators (`123456789-09`, `12.ABC.345-01DE/35`) are rejected instead of being silently stripped.
- **Errors without personal data.** CPF and CNPJ numbers are personal data under the LGPD, and exception text ends up in logs. Messages are fixed strings plus a `Reason` enum; a test asserts that no fragment of the input appears in `str`, `repr` or `args`.
- **Repeated sequences are rejected.** `000.000.000-00` and `00.000.000/0000-00` satisfy the arithmetic but are well-known fakes. This is a library convention, not a rule from the Receita.
- **Lowercase is accepted and normalized.** The Receita issues uppercase letters; users type whatever they type. `normalize()` returns the canonical uppercase form.
- **Injectable randomness for generators.** `generate()` uses `random.SystemRandom` by default and accepts any `random.Random`, so tests can pin a seed; a broken source raises instead of looping forever. Generated numbers are random, not looked up anywhere, so they may coincide with a real person or company: use them only as test data.
- **Only plain spaces are trimmed.** `str.strip()` would also remove tabs, newlines and control bytes such as ``, so `is_valid(raw)` could be `True` while `raw` still carries them into a database key or a log line. Those inputs are rejected instead. Subclasses of `str` are copied to a plain `str` first, so overridden methods cannot bypass the checks.
- **Keep tracebacks lean.** The library never puts the value in an error, but the rejected value still lives in the caller's stack frame. Avoid error reporters configured to capture local variables (`pytest --showlocals`, Sentry `include_local_variables`) around code that handles documents.

### A limitation found by property-based testing

Modulo 11 does not catch every single-character typo, and this is a property of the official algorithm, not of this library:

- In the **CPF**, remainders 0 and 1 both map to check digit 0, so `660.487.647-07` and `560.487.647-07` are both valid.
- In the **alphanumeric CNPJ**, characters whose values differ by a multiple of 11 are interchangeable: `C` (19) and `8` (8) give the same check digits, so `12.ABC.345/01DE-35` and `12.AB8.345/01DE-35` are both valid.

Check digits catch most typing mistakes; they do not prove that a document exists. Only a lookup at the Receita does that.

## License

[MIT](LICENSE)
