"""Regressões da revisão de 2026-11-24 (docs/reviews/2026-11-24-agente-agencias.md).

Cada teste reproduz um achado CONFIRMADO; o id no nome liga ao relatório.
"""

from pathlib import Path

import pytest

from agente_voz.domain.branches import Branch
from agente_voz.domain.cep import normalize_cep
from agente_voz.domain.speech import found_message, spoken_phone
from tests.fakes import SAO_PAULO, branch


def test_r1_resultado_nao_diz_que_encontrou_so_tres_quando_a_cidade_tem_centenas() -> None:
    # A tool devolve as N mais próximas de uma cidade com 239 agências. "Encontrei três
    # agências em São Paulo" é falso; a frase precisa dizer que são as mais próximas.
    message = found_message(SAO_PAULO, [branch("A", "01310-100"), branch("B", "01311-100")])
    assert not message.startswith("Encontrei")
    assert message.startswith(
        "Estas são as duas agências do Banco do Brasil mais próximas pelo CEP 0 1 3 1 1, 0 0 0, "
        "em São Paulo."
    )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("zero um três um um zero zero zero", "01311000"),
        ("zero um três um um, traço, zero zero zero", "01311000"),
        ("meia meia zero um zero dois zero zero", "66010200"),  # "meia" = seis, no Brasil
        ("Zero Um Tres Um Um Zero Zero Zero", "01311000"),
        ("01311 zero zero zero", "01311000"),
        ("duas casas", None),
    ],
)
def test_r2_cep_falado_por_extenso_tambem_e_aceito(raw: str, expected: str | None) -> None:
    # O STT (Deepgram com numerals=False, o padrão) transcreve dígitos por extenso. Se o LLM
    # repassar a transcrição, a tool respondia "CEP inválido" e a pessoa ficava num laço.
    assert normalize_cep(raw) == expected


@pytest.mark.parametrize(
    ("ddd", "phone", "expected"),
    [
        ("11", "123", "1 1, 1 2 3"),
        ("", "4003", "4 0 0 3"),
    ],
)
def test_r3_telefone_curto_nao_embaralha_os_digitos(ddd: str, phone: str, expected: str) -> None:
    assert spoken_phone(ddd, phone) == expected


def test_r4_evals_enxergam_a_chave_do_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # `make evals` com a chave real só no .env pulava todas as evals: nada carregava o .env.
    from tests.evals.gate import real_anthropic_key

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("ANTHROPIC_API_KEY=sk-ant-chave-de-verdade\n", encoding="utf-8")
    assert real_anthropic_key(env_file) is True

    env_file.write_text("ANTHROPIC_API_KEY=sk-ant-ficticia-000\n", encoding="utf-8")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert real_anthropic_key(env_file) is False


# --- R5 e R6: encontrados ao trocar uma linha inventada da fixture por dados reais da API ---


def _real_branches() -> list["Branch"]:
    import json

    from agente_voz.infrastructure.bcb import _to_branch

    raw = (Path(__file__).parent / "fixtures" / "bcb_agencias_sp.json").read_text(encoding="utf-8")
    return [_to_branch(row) for row in json.loads(raw)["value"]]


async def test_r5_agencias_de_segmento_nao_sao_indicadas_ao_publico() -> None:
    # Na base real, as "mais próximas" da Av. Paulista eram CIB ULTRA, LARGE CORPORATE e um
    # escritório de wealth management — nenhuma atende o público geral.
    from agente_voz.application.find_branches import FindNearestBranches, Found
    from tests.fakes import FakeBranchDirectory, FakeCepLookup

    result = await FindNearestBranches(FakeCepLookup(), FakeBranchDirectory(_real_branches()), 3)(
        "01311000"
    )
    assert isinstance(result, Found)
    assert [b.name for b in result.branches] == [
        "TRIANON",
        "AV.BRIG.LUIZ ANTONIO",
        "AVENIDA PAULISTA",
    ]


@pytest.mark.parametrize(
    "name",
    [
        "CIB ULTRA 3064",
        "LARGE CORPORATE 3070",
        "ESCRITÓRIO WEALTH MANAGEMENT",
        "ESTILO VILA MARIANA",
        "EMPRESA PCA ARVORE",
        "ESCR.EXC.VILA MARIA",
        "EST.INV.BOM RETIRO",
        "CORP BANK LESTE SP",
        "CSA SAO PAULO I",
        "GECEX CAMPINAS",
        "ESC SETOR PUBLICO RS",
    ],
)
def test_r5_nomes_de_segmento_reais_sao_reconhecidos(name: str) -> None:
    from agente_voz.domain.branches import serves_general_public

    assert serves_general_public(branch(name, "01310-000")) is False


@pytest.mark.parametrize("name", ["TRIANON", "AVENIDA PAULISTA", "VILA MARIA", "UNICAMP", "LUZ"])
def test_r5_agencias_de_atendimento_geral_continuam(name: str) -> None:
    from agente_voz.domain.branches import serves_general_public

    assert serves_general_public(branch(name, "01310-000")) is True


def test_r6_bairro_abreviado_na_base_conta_como_mesmo_bairro() -> None:
    from agente_voz.domain.branches import rank_branches

    # "B VISTA" (base do Banco Central) é "Bela Vista" (ViaCEP): mesmo bairro, vem primeiro.
    abreviado = branch("A", "01399-999", neighborhood="B VISTA")
    perto_outro_bairro = branch("B", "01311-001", neighborhood="CERQUEIRA CESAR")
    assert [b.name for b in rank_branches([perto_outro_bairro, abreviado], SAO_PAULO, 2)] == [
        "A",
        "B",
    ]


def test_r6_bairro_abreviado_e_falado_por_extenso() -> None:
    from agente_voz.domain.speech import found_message

    message = found_message(SAO_PAULO, [branch("A", "01310-901", neighborhood="B VISTA")])
    assert "bairro Bela Vista" in message  # usa o nome completo do ViaCEP quando é o mesmo bairro
    other = found_message(SAO_PAULO, [branch("A", "01310-901", neighborhood="VL MARIANA")])
    assert "bairro Vila Mariana" in other
