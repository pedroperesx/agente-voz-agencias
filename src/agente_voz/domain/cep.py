"""CEP falado ou digitado → oito dígitos."""

import re
import unicodedata

# O STT pode transcrever os dígitos por extenso. "Meia" é seis no português do Brasil
# ("meia meia" = 66), muito comum ao ditar números.
_DIGIT_WORDS = {
    "zero": "0",
    "um": "1",
    "uma": "1",
    "dois": "2",
    "duas": "2",
    "tres": "3",
    "quatro": "4",
    "cinco": "5",
    "seis": "6",
    "meia": "6",
    "sete": "7",
    "oito": "8",
    "nove": "9",
}
_TOKEN = re.compile(r"\d|[^\W\d_]+")


def normalize_cep(raw: str) -> str | None:
    """Devolve o CEP só com os oito dígitos, ou ``None`` se não houver exatamente oito.

    Aceita as formas que aparecem na transcrição de voz e na digitação: ``01311-000``,
    ``01311 000``, ``01.311-000``, ``0 1 3 1 1 0 0 0`` e por extenso
    (``zero um três um um, traço, zero zero zero``). Outras palavras ("cep", "traço") são
    ignoradas; o limite de exatamente oito dígitos é o que barra entradas sem sentido.
    """
    digits: list[str] = []
    for token in _TOKEN.findall(_fold(raw)):
        if token.isdigit():
            digits.append(token)
        elif token in _DIGIT_WORDS:
            digits.append(_DIGIT_WORDS[token])
    cep = "".join(digits)
    return cep if len(cep) == 8 else None


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))
