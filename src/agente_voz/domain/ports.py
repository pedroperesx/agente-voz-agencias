"""Portas: o que o caso de uso precisa do mundo externo. Implementações em ``infrastructure/``."""

from typing import Protocol

from agente_voz.domain.branches import Branch, Location


class CepNotFound(Exception):
    """O CEP tem formato válido, mas não existe na base consultada."""


class LookupUnavailable(Exception):
    """Serviço externo fora do ar, lento demais ou com resposta inesperada."""

    def __init__(self, service: str, reason: str) -> None:
        super().__init__(f"{service}: {reason}")
        self.service = service
        self.reason = reason


class CepLookup(Protocol):
    async def lookup(self, cep: str) -> Location:
        """Recebe CEP com 8 dígitos. Lança ``CepNotFound`` ou ``LookupUnavailable``."""
        ...


class BranchDirectory(Protocol):
    async def branches_in(self, ibge_code: str) -> list[Branch]:
        """Agências do Banco do Brasil no município. Lança ``LookupUnavailable``."""
        ...
