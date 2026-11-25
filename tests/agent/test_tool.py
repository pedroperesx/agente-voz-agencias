"""Uma linha da tabela de contrato da tool (skill new-tool) por teste."""

import logging

import pytest
from tests.fakes import FakeBranchDirectory, FakeCepLookup, branch

from agente_voz.agent.assistant import (
    INVALID_CEP,
    UNAVAILABLE,
    BranchAssistant,
    answer_for_cep,
)
from agente_voz.application.find_branches import FindNearestBranches
from agente_voz.domain.ports import CepNotFound, LookupUnavailable


def find(
    ceps: FakeCepLookup | None = None, directory: FakeBranchDirectory | None = None
) -> FindNearestBranches:
    return FindNearestBranches(
        ceps or FakeCepLookup(),
        directory or FakeBranchDirectory([branch("PAULISTA", "01310-100")]),
        3,
    )


async def test_sucesso_devolve_frase_pronta_para_fala() -> None:
    answer = await answer_for_cep(find(), "01311-000")
    assert answer.startswith(
        "Esta é a agência do Banco do Brasil mais próxima pelo CEP 0 1 3 1 1, 0 0 0, em São Paulo."
    )
    assert "Primeira: agência Paulista. Endereço: Avenida Paulista, 1000" in answer


@pytest.mark.parametrize("raw", ["0131100", "013110000", "", "não sei"])
async def test_cep_invalido_nao_chama_a_rede(raw: str) -> None:
    ceps = FakeCepLookup()
    assert await answer_for_cep(find(ceps), raw) == INVALID_CEP
    assert ceps.calls == []


async def test_cep_inexistente_le_os_digitos_para_confirmar() -> None:
    answer = await answer_for_cep(find(FakeCepLookup(CepNotFound("x"))), "99999 999")
    assert answer.startswith("Não existe CEP 9 9 9 9 9, 9 9 9 na base consultada.")


async def test_cidade_sem_agencia() -> None:
    answer = await answer_for_cep(find(directory=FakeBranchDirectory([])), "01311000")
    assert answer.startswith(
        "Não há agência do Banco do Brasil de atendimento ao público registrada em São Paulo"
    )


@pytest.mark.parametrize(
    ("ceps", "directory"),
    [
        (FakeCepLookup(LookupUnavailable("ViaCEP", "status 500")), None),
        (None, FakeBranchDirectory(LookupUnavailable("Banco Central", "ReadTimeout"))),
    ],
)
async def test_servico_fora_do_ar_vira_orientacao_e_log_sem_o_cep(
    ceps: FakeCepLookup | None,
    directory: FakeBranchDirectory | None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger="agente_voz.tool"):
        assert await answer_for_cep(find(ceps, directory), "01311000") == UNAVAILABLE
    assert len(caplog.records) == 1
    assert "01311000" not in caplog.text
    assert all("01311000" not in str(value) for value in vars(caplog.records[0]).values())


async def test_tool_registrada_no_agente_e_chamavel() -> None:
    agent = BranchAssistant("instruções", find())
    assert [tool.id for tool in agent.tools] == ["buscar_agencias_por_cep"]
    assert (await agent.buscar_agencias_por_cep("01311000")).startswith("Esta é a agência")
