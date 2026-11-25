"""Fakes das portas, escritos à mão (ver skill testing: fakes > mocks)."""

from agente_voz.domain.branches import Branch, Location
from agente_voz.domain.ports import CepNotFound, LookupUnavailable

SAO_PAULO = Location(
    cep="01311000",
    street="Avenida Paulista",
    neighborhood="Bela Vista",
    city="São Paulo",
    uf="SP",
    ibge_code="3550308",
)


def branch(name: str, cep: str, neighborhood: str = "CENTRO", phone: str = "40033001") -> Branch:
    return Branch(
        name=name,
        address="AV PAULISTA",
        number="1000",
        neighborhood=neighborhood,
        cep=cep,
        city="SAO PAULO",
        uf="SP",
        ddd="11",
        phone=phone,
    )


class FakeCepLookup:
    def __init__(self, result: Location | Exception = SAO_PAULO) -> None:
        self.result = result
        self.calls: list[str] = []

    async def lookup(self, cep: str) -> Location:
        self.calls.append(cep)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


class FakeBranchDirectory:
    def __init__(self, result: list[Branch] | Exception) -> None:
        self.result = result
        self.calls: list[str] = []

    async def branches_in(self, ibge_code: str) -> list[Branch]:
        self.calls.append(ibge_code)
        if isinstance(self.result, Exception):
            raise self.result
        return list(self.result)


__all__ = [
    "SAO_PAULO",
    "CepNotFound",
    "FakeBranchDirectory",
    "FakeCepLookup",
    "LookupUnavailable",
    "branch",
]
