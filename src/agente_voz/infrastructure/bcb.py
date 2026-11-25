"""Adaptador da API de dados abertos do Banco Central (Olinda, ``Informes_Agencias``).

Duas armadilhas desta API, ambas cobertas por teste:

1. O ``$filter`` precisa de espaços como ``%20``. Com ``+`` (o padrão de form-encoding de
   ``params=``), a API responde 400 com um erro que parece de tipo, não de encoding. Por isso a
   query string é montada aqui, à mão.
2. Respostas de erro vêm embrulhadas em ``/* ... */``; nunca confie no corpo sem checar o status.
"""

import json
import re
from typing import Any
from urllib.parse import quote

import httpx

from agente_voz.domain.branches import Branch
from agente_voz.domain.ports import LookupUnavailable

SERVICE = "Banco Central"
BANCO_DO_BRASIL_CNPJ_BASE = "00000000"
_FIELDS = (
    "NomeAgencia",
    "Endereco",
    "Numero",
    "Bairro",
    "Cep",
    "Municipio",
    "UF",
    "DDD",
    "Telefone",
)
_IBGE_CODE = re.compile(r"^\d{7}$")
DEFAULT_BASE_URL = (
    "https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/Agencias"
)


class BcbBranchDirectory:
    def __init__(self, client: httpx.AsyncClient, base_url: str = DEFAULT_BASE_URL) -> None:
        self._client = client
        self._base_url = base_url

    async def branches_in(self, ibge_code: str) -> list[Branch]:
        url = self.url_for(ibge_code)
        try:
            response = await self._client.get(url)
        except httpx.HTTPError as error:
            raise LookupUnavailable(SERVICE, type(error).__name__) from error
        if response.status_code != 200:
            raise LookupUnavailable(SERVICE, f"status {response.status_code}")
        return [_to_branch(row) for row in _rows(response.text)]

    def url_for(self, ibge_code: str) -> str:
        # O código entra entre aspas numa expressão OData: só 7 dígitos, sem aspas nem operadores.
        if not _IBGE_CODE.fullmatch(ibge_code):
            raise LookupUnavailable(SERVICE, f"código IBGE inválido: {ibge_code!r}")
        odata_filter = (
            f"CnpjBase eq '{BANCO_DO_BRASIL_CNPJ_BASE}' and MunicipioIbge eq '{ibge_code}'"
        )
        query = "&".join(
            [
                f"$filter={quote(odata_filter, safe="'")}",
                f"$select={','.join(_FIELDS)}",
                "$format=json",
            ]
        )
        return f"{self._base_url}?{query}"


def _rows(text: str) -> list[dict[str, Any]]:
    end = text.rfind("}")
    if end < 0:
        raise LookupUnavailable(SERVICE, "resposta não é JSON")
    try:
        payload: Any = json.loads(text[: end + 1])
    except ValueError as error:
        raise LookupUnavailable(SERVICE, "resposta não é JSON") from error
    rows = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise LookupUnavailable(SERVICE, "resposta sem a lista 'value'")
    return [row for row in rows if isinstance(row, dict)]


def _to_branch(row: dict[str, Any]) -> Branch:
    def field(name: str) -> str:
        value = row.get(name)
        return str(value).strip() if value is not None else ""

    return Branch(
        name=field("NomeAgencia"),
        address=field("Endereco"),
        number=field("Numero"),
        neighborhood=field("Bairro"),
        cep=field("Cep"),
        city=field("Municipio"),
        uf=field("UF"),
        ddd=field("DDD"),
        phone=field("Telefone"),
    )
