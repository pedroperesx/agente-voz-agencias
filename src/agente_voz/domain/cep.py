"""CEP falado ou digitado → oito dígitos."""

import re

_NON_DIGIT = re.compile(r"\D")


def normalize_cep(raw: str) -> str | None:
    """Devolve o CEP só com os oito dígitos, ou ``None`` se não houver exatamente oito.

    Aceita as formas que aparecem na transcrição de voz e na digitação:
    ``01311-000``, ``01311 000``, ``01.311-000``, ``0 1 3 1 1 0 0 0``.
    """
    digits = _NON_DIGIT.sub("", raw)
    return digits if len(digits) == 8 else None
