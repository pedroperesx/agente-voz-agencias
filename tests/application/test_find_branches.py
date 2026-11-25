import pytest
from tests.fakes import SAO_PAULO, FakeBranchDirectory, FakeCepLookup, branch

from agente_voz.application.find_branches import FindNearestBranches, Found, NoBranches
from agente_voz.domain.ports import CepNotFound, LookupUnavailable


async def test_encontra_e_ordena_as_mais_proximas_no_municipio_do_cep() -> None:
    ceps = FakeCepLookup()
    directory = FakeBranchDirectory(
        [branch("LONGE", "08000-000"), branch("PERTO", "01311-100"), branch("MEIO", "01400-000")]
    )
    result = await FindNearestBranches(ceps, directory, max_results=2)("01311000")

    assert ceps.calls == ["01311000"]
    assert directory.calls == ["3550308"]
    assert isinstance(result, Found)
    assert [b.name for b in result.branches] == ["PERTO", "MEIO"]
    assert result.origin == SAO_PAULO


async def test_municipio_sem_agencia() -> None:
    result = await FindNearestBranches(FakeCepLookup(), FakeBranchDirectory([]), 3)("01311000")
    assert result == NoBranches(SAO_PAULO)


@pytest.mark.parametrize(
    ("ceps", "directory", "error"),
    [
        (FakeCepLookup(CepNotFound("x")), FakeBranchDirectory([]), CepNotFound),
        (
            FakeCepLookup(LookupUnavailable("ViaCEP", "500")),
            FakeBranchDirectory([]),
            LookupUnavailable,
        ),
        (
            FakeCepLookup(),
            FakeBranchDirectory(LookupUnavailable("Banco Central", "500")),
            LookupUnavailable,
        ),
    ],
)
async def test_repassa_erros_das_portas(
    ceps: FakeCepLookup, directory: FakeBranchDirectory, error: type[Exception]
) -> None:
    with pytest.raises(error):
        await FindNearestBranches(ceps, directory, 3)("01311000")


async def test_nao_consulta_agencias_se_o_cep_nao_existe() -> None:
    directory = FakeBranchDirectory([])
    with pytest.raises(CepNotFound):
        await FindNearestBranches(FakeCepLookup(CepNotFound("x")), directory, 3)("99999999")
    assert directory.calls == []
