"""Validate, normalize, format and generate Brazilian CPF and CNPJ numbers.

>>> from br_docs_validator import cnpj
>>> cnpj.format("12abc34501de35")
'12.ABC.345/01DE-35'
"""

from __future__ import annotations

from ._base import DocumentValidator
from ._cnpj import CNPJ
from ._core import MAX_INPUT_LENGTH
from ._cpf import CPF
from .exceptions import InvalidDocumentError, Reason

#: Ready-to-use instances. ``cnpj`` accepts both numeric and alphanumeric CNPJs.
cpf = CPF()
cnpj = CNPJ()

__all__ = [
    "CNPJ",
    "CPF",
    "MAX_INPUT_LENGTH",
    "DocumentValidator",
    "InvalidDocumentError",
    "Reason",
    "cnpj",
    "cpf",
]
__version__ = "0.1.0"
