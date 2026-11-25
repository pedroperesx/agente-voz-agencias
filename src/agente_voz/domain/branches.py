"""Agências e o ranking de proximidade por CEP."""

import re
import unicodedata
from dataclasses import dataclass

# Palavras que, no nome da agência, indicam atendimento de segmento (empresas, alta renda,
# corporate, setor público, câmbio) e não ao público geral. Levantadas nos nomes reais da base
# do Banco Central (São Paulo, Campinas, Porto Alegre) — ver revisão R5. É heurística por nome:
# a base não tem um campo que diga o tipo de atendimento.
_SEGMENT_WORDS = frozenset(
    {
        "ESTILO", "EMPRESA", "EMPRESAS", "ESCR", "ESCRITORIO", "EXC", "CORP", "CORPORATE",
        "LARGE", "CIB", "ULTRA", "BANK", "INV", "GOVERNO", "PRIVATE", "WEALTH", "CSA",
        "SETOR", "PUBLICO", "AGRO", "AGRONEGOCIO", "GECEX",
    }
)  # fmt: skip

# Abreviações de bairro vistas na base ("VL MARIANA", "JD PAULISTANO", "B VISTA").
_NEIGHBORHOOD_ABBREVIATIONS = {
    "VL": "VILA",
    "JD": "JARDIM",
    "PQ": "PARQUE",
    "STO": "SANTO",
    "STA": "SANTA",
}


@dataclass(frozen=True, slots=True)
class Location:
    """Onde fica o CEP informado pela pessoa."""

    cep: str
    street: str
    neighborhood: str
    city: str
    uf: str
    ibge_code: str


@dataclass(frozen=True, slots=True)
class Branch:
    """Uma agência como vem da base do Banco Central (endereço ainda abreviado)."""

    name: str
    address: str
    number: str
    neighborhood: str
    cep: str
    city: str
    uf: str
    ddd: str
    phone: str


def rank_branches(branches: list[Branch], origin: Location, limit: int) -> list[Branch]:
    """Ordena por proximidade **aproximada**: mesmo bairro, depois CEP numericamente mais perto.

    A base do Banco Central não tem coordenadas. CEPs numericamente próximos costumam ser
    geograficamente próximos, mas não sempre — por isso quem fala o resultado diz
    "mais próximas pelo CEP", nunca uma distância.
    """
    origin_cep = _cep_number(origin.cep)
    origin_neighborhood = origin.neighborhood.strip()

    def key(branch: Branch) -> tuple[int, int, str]:
        same = bool(origin_neighborhood) and same_neighborhood(
            branch.neighborhood, origin.neighborhood
        )
        branch_cep = _cep_number(branch.cep)
        distance = (
            abs(branch_cep - origin_cep)
            if branch_cep is not None and origin_cep is not None
            else 10**9
        )
        return (0 if same else 1, distance, branch.name)

    return sorted(branches, key=key)[: max(limit, 0)]


def serves_general_public(branch: Branch) -> bool:
    """``False`` para agências de segmento, como ``CIB ULTRA 3064`` ou ``ESTILO MOOCA``."""
    return not (_SEGMENT_WORDS & set(re.findall(r"[A-Z]+", _fold(branch.name).upper())))


def same_neighborhood(a: str, b: str) -> bool:
    """Compara bairros tolerando abreviações da base: ``"B VISTA"`` == ``"Bela Vista"``.

    Palavra a palavra: iguais, ou uma é abreviação (até 3 letras) que começa a outra.
    """
    left, right = _neighborhood_words(a), _neighborhood_words(b)
    if not left or len(left) != len(right):
        return False
    return all(
        x == y or (len(x) <= 3 and y.startswith(x)) or (len(y) <= 3 and x.startswith(y))
        for x, y in zip(left, right, strict=True)
    )


def _neighborhood_words(text: str) -> list[str]:
    words = re.findall(r"[A-Z0-9]+", _fold(text).upper())
    return [_NEIGHBORHOOD_ABBREVIATIONS.get(word, word) for word in words]


def _cep_number(cep: str) -> int | None:
    digits = "".join(ch for ch in cep if ch.isdigit())
    return int(digits) if len(digits) == 8 else None


def _fold(text: str) -> str:
    """Minúsculas, sem acento e sem espaços extras — "Bela Vista" e "BELA VISTA" comparam igual."""
    decomposed = unicodedata.normalize("NFKD", text)
    return " ".join(
        "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower().split()
    )
