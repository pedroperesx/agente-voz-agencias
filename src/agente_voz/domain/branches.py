"""Agências e o ranking de proximidade por CEP."""

import unicodedata
from dataclasses import dataclass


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
    origin_neighborhood = _fold(origin.neighborhood)

    def key(branch: Branch) -> tuple[int, int, str]:
        same_neighborhood = (
            bool(origin_neighborhood) and _fold(branch.neighborhood) == origin_neighborhood
        )
        branch_cep = _cep_number(branch.cep)
        distance = (
            abs(branch_cep - origin_cep)
            if branch_cep is not None and origin_cep is not None
            else 10**9
        )
        return (0 if same_neighborhood else 1, distance, branch.name)

    return sorted(branches, key=key)[: max(limit, 0)]


def _cep_number(cep: str) -> int | None:
    digits = "".join(ch for ch in cep if ch.isdigit())
    return int(digits) if len(digits) == 8 else None


def _fold(text: str) -> str:
    """Minúsculas, sem acento e sem espaços extras — "Bela Vista" e "BELA VISTA" comparam igual."""
    decomposed = unicodedata.normalize("NFKD", text)
    return " ".join(
        "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower().split()
    )
