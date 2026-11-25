from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from agente_voz.domain.branches import Branch
from agente_voz.domain.ports import CepNotFound, LookupUnavailable
from agente_voz.infrastructure.bcb import BcbBranchDirectory
from agente_voz.infrastructure.cache import CachedBranchDirectory
from agente_voz.infrastructure.viacep import ViaCepLookup

FIXTURES = Path(__file__).parent.parent / "fixtures"
Handler = Callable[[httpx.Request], httpx.Response]


def client(handler: Handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def fail_with(error: Exception) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        raise error

    return handler


# ---------- ViaCEP ----------


async def test_viacep_devolve_localidade_com_codigo_ibge() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text=fixture("viacep_01311000.json"))

    location = await ViaCepLookup(client(handler)).lookup("01311000")

    assert seen == ["https://viacep.com.br/ws/01311000/json/"]
    assert location.city == "São Paulo"
    assert location.ibge_code == "3550308"
    assert location.neighborhood == "Bela Vista"


@pytest.mark.parametrize("erro", [True, "true"])
async def test_viacep_cep_inexistente(erro: object) -> None:
    lookup = ViaCepLookup(client(lambda _: httpx.Response(200, json={"erro": erro})))
    with pytest.raises(CepNotFound):
        await lookup.lookup("99999999")


async def test_viacep_nao_monta_url_com_cep_mal_formado() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("não deveria chamar a rede")

    with pytest.raises(CepNotFound):
        await ViaCepLookup(client(handler)).lookup("01311/../")


@pytest.mark.parametrize(
    ("handler", "reason"),
    [
        (lambda _: httpx.Response(500), "status 500"),
        (lambda _: httpx.Response(200, text="<html>manutenção</html>"), "resposta não é JSON"),
        (lambda _: httpx.Response(200, json=["lista"]), "formato inesperado"),
        (lambda _: httpx.Response(200, json={"localidade": "X", "ibge": ""}), "sem município"),
        (fail_with(httpx.ConnectTimeout("lento")), "ConnectTimeout"),
    ],
)
async def test_viacep_falhas_viram_lookup_unavailable(handler: Handler, reason: str) -> None:
    with pytest.raises(LookupUnavailable, match=reason):
        await ViaCepLookup(client(handler)).lookup("01311000")


# ---------- Banco Central ----------


async def test_bcb_monta_filtro_com_percent_20_e_converte_linhas() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, text=fixture("bcb_agencias_sp.json"))

    branches = await BcbBranchDirectory(client(handler)).branches_in("3550308")

    raw_query = seen[0].url.query.decode()
    assert "%20" in raw_query
    assert "+" not in raw_query  # com "+" a API responde 400 (ver docstring do adaptador)
    assert "CnpjBase%20eq%20'00000000'%20and%20MunicipioIbge%20eq%20'3550308'" in raw_query
    assert "$select=NomeAgencia,Endereco" in raw_query
    # O adaptador devolve a base como ela é; o filtro de segmento é regra do caso de uso (R5).
    assert [b.name for b in branches] == [
        "SAO PAULO",
        "EMPRESA PCA ARVORE",
        "CIB ULTRA 3064",
        "ESCRITÓRIO WEALTH MANAGEMENT",
        "AVENIDA PAULISTA",
        "TRIANON",
        "AV.BRIG.LUIZ ANTONIO",
    ]
    assert branches[1] == Branch(
        name="EMPRESA PCA ARVORE",
        address="AV.JABAQUARA,424",
        number="",
        neighborhood="MIRANDOPOLIS",
        cep="04046-000",
        city="SAO PAULO",
        uf="SP",
        ddd="11",
        phone="28532500",
    )


async def test_bcb_tolera_lixo_depois_do_json() -> None:
    body = fixture("bcb_agencias_sp.json") + "\n/* fim */"
    directory = BcbBranchDirectory(client(lambda _: httpx.Response(200, text=body)))
    assert len(await directory.branches_in("3550308")) == 7


@pytest.mark.parametrize("ibge", ["355030", "35503080", "3550308' or '1'='1", ""])
async def test_bcb_recusa_codigo_ibge_invalido_sem_chamar_a_rede(ibge: str) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("não deveria chamar a rede")

    with pytest.raises(LookupUnavailable, match="código IBGE inválido"):
        await BcbBranchDirectory(client(handler)).branches_in(ibge)


@pytest.mark.parametrize(
    ("handler", "reason"),
    [
        (
            lambda _: httpx.Response(
                400, text='/*{ "codigo" : 400, "mensagem" : "The types are not compatible." }*/'
            ),
            "status 400",
        ),
        (lambda _: httpx.Response(200, text="manutenção programada"), "não é JSON"),
        (lambda _: httpx.Response(200, json={"sem": "value"}), "sem a lista"),
        (fail_with(httpx.ReadTimeout("lento")), "ReadTimeout"),
    ],
)
async def test_bcb_falhas_viram_lookup_unavailable(handler: Handler, reason: str) -> None:
    with pytest.raises(LookupUnavailable, match=reason):
        await BcbBranchDirectory(client(handler)).branches_in("3550308")


async def test_bcb_municipio_sem_agencia_devolve_lista_vazia() -> None:
    directory = BcbBranchDirectory(client(lambda _: httpx.Response(200, json={"value": []})))
    assert await directory.branches_in("1100015") == []


# ---------- Cache ----------


class CountingDirectory:
    def __init__(self, *results: list[Branch] | Exception) -> None:
        self.calls = 0
        self._results = list(results)

    async def branches_in(self, ibge_code: str) -> list[Branch]:
        self.calls += 1
        result = self._results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


async def test_cache_reaproveita_dentro_do_ttl_e_renova_depois() -> None:
    now = [0.0]
    inner = CountingDirectory([], [])
    cache = CachedBranchDirectory(inner, ttl_seconds=60, clock=lambda: now[0])

    await cache.branches_in("3550308")
    now[0] = 59
    await cache.branches_in("3550308")
    assert inner.calls == 1

    now[0] = 61
    await cache.branches_in("3550308")
    assert inner.calls == 2


async def test_cache_nao_guarda_falha() -> None:
    inner = CountingDirectory(LookupUnavailable("Banco Central", "status 503"), [])
    cache = CachedBranchDirectory(inner, ttl_seconds=60, clock=lambda: 0.0)

    with pytest.raises(LookupUnavailable):
        await cache.branches_in("3550308")
    assert await cache.branches_in("3550308") == []
    assert inner.calls == 2
