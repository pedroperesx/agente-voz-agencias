"""Caso de uso: CEP (já normalizado) → agências do Banco do Brasil mais próximas."""

from dataclasses import dataclass

from agente_voz.domain.branches import Branch, Location, rank_branches, serves_general_public
from agente_voz.domain.ports import BranchDirectory, CepLookup


@dataclass(frozen=True, slots=True)
class Found:
    origin: Location
    branches: list[Branch]


@dataclass(frozen=True, slots=True)
class NoBranches:
    origin: Location


class FindNearestBranches:
    """Orquestra as portas. Repassa ``CepNotFound`` e ``LookupUnavailable`` sem traduzir:
    quem decide o que falar é a tool."""

    def __init__(self, ceps: CepLookup, directory: BranchDirectory, max_results: int) -> None:
        self._ceps = ceps
        self._directory = directory
        self._max_results = max_results

    async def __call__(self, cep: str) -> Found | NoBranches:
        origin = await self._ceps.lookup(cep)
        branches = await self._directory.branches_in(origin.ibge_code)
        # Agências de segmento (empresas, alta renda, corporate) não atendem quem liga: revisão R5.
        public = [branch for branch in branches if serves_general_public(branch)]
        nearest = rank_branches(public, origin, self._max_results)
        return Found(origin, nearest) if nearest else NoBranches(origin)
