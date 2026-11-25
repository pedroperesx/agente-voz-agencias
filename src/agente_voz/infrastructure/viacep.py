"""Adaptador ViaCEP (https://viacep.com.br): CEP → localidade e código IBGE do município."""

from typing import Any

import httpx

from agente_voz.domain.branches import Location
from agente_voz.domain.ports import CepNotFound, LookupUnavailable

SERVICE = "ViaCEP"


class ViaCepLookup:
    def __init__(
        self, client: httpx.AsyncClient, base_url: str = "https://viacep.com.br/ws"
    ) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")

    async def lookup(self, cep: str) -> Location:
        if len(cep) != 8 or not cep.isdigit():
            # Defesa em profundidade: a tool já normaliza, mas o adaptador nunca monta URL com lixo.
            raise CepNotFound(cep)
        try:
            response = await self._client.get(f"{self._base_url}/{cep}/json/")
        except httpx.HTTPError as error:
            raise LookupUnavailable(SERVICE, type(error).__name__) from error

        if response.status_code != 200:
            raise LookupUnavailable(SERVICE, f"status {response.status_code}")
        try:
            data: Any = response.json()
        except ValueError as error:
            raise LookupUnavailable(SERVICE, "resposta não é JSON") from error
        if not isinstance(data, dict):
            raise LookupUnavailable(SERVICE, "formato inesperado")
        # O ViaCEP sinaliza CEP inexistente com {"erro": true} (já veio também como "true").
        if data.get("erro") in (True, "true"):
            raise CepNotFound(cep)

        ibge = str(data.get("ibge", ""))
        city = str(data.get("localidade", "")).strip()
        if not (ibge.isdigit() and len(ibge) == 7 and city):
            raise LookupUnavailable(SERVICE, "resposta sem município ou código IBGE")

        return Location(
            cep=cep,
            street=str(data.get("logradouro", "")).strip(),
            neighborhood=str(data.get("bairro", "")).strip(),
            city=city,
            uf=str(data.get("uf", "")).strip(),
            ibge_code=ibge,
        )
