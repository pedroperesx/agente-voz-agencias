import pytest

from agente_voz.domain.branches import Branch, Location, rank_branches
from agente_voz.domain.cep import normalize_cep


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("01311-000", "01311000"),
        ("01311 000", "01311000"),
        ("01.311-000", "01311000"),
        ("0 1 3 1 1 0 0 0", "01311000"),
        (" cep 01311000 ", "01311000"),
        ("0131100", None),
        ("013110000", None),
        ("", None),
        ("um três", None),
    ],
)
def test_normalize_cep(raw: str, expected: str | None) -> None:
    assert normalize_cep(raw) == expected


def _branch(name: str, cep: str, neighborhood: str = "Centro") -> Branch:
    return Branch(
        name=name,
        address="R.EXEMPLO",
        number="1",
        neighborhood=neighborhood,
        cep=cep,
        city="SAO PAULO",
        uf="SP",
        ddd="11",
        phone="40033001",
    )


ORIGIN = Location(
    cep="01311000",
    street="Avenida Paulista",
    neighborhood="Bela Vista",
    city="São Paulo",
    uf="SP",
    ibge_code="3550308",
)


def test_mesmo_bairro_vem_antes_de_cep_mais_proximo() -> None:
    longe_mesmo_bairro = _branch("BELA VISTA", "01399-000", "BELA VISTA")
    perto_outro_bairro = _branch("CENTRO", "01311-100", "CENTRO")
    ranked = rank_branches([perto_outro_bairro, longe_mesmo_bairro], ORIGIN, limit=3)
    assert [b.name for b in ranked] == ["BELA VISTA", "CENTRO"]


def test_ordena_por_distancia_numerica_do_cep() -> None:
    branches = [_branch("C", "04046-000"), _branch("A", "01310-100"), _branch("B", "01011-100")]
    assert [b.name for b in rank_branches(branches, ORIGIN, limit=3)] == ["A", "B", "C"]


def test_respeita_o_limite() -> None:
    branches = [_branch(str(i), f"0131{i}-000") for i in range(6)]
    assert len(rank_branches(branches, ORIGIN, limit=3)) == 3
    assert rank_branches(branches, ORIGIN, limit=0) == []


def test_agencia_com_cep_invalido_vai_para_o_fim() -> None:
    branches = [_branch("SEM CEP", ""), _branch("LONGE", "08000-000")]
    assert [b.name for b in rank_branches(branches, ORIGIN, limit=3)] == ["LONGE", "SEM CEP"]


def test_empate_e_deterministico_pelo_nome() -> None:
    branches = [_branch("B", "01311-000"), _branch("A", "01311-000")]
    assert [b.name for b in rank_branches(branches, ORIGIN, limit=3)] == ["A", "B"]
