import pytest

from agente_voz.domain.branches import Branch, Location
from agente_voz.domain.speech import (
    found_message,
    spoken_address,
    spoken_digits,
    spoken_phone,
    spoken_text,
)


def _branch(**overrides: str) -> Branch:
    fields = {
        "name": "SAO PAULO",
        "address": "R.SAO BENTO",
        "number": "",
        "neighborhood": "CENTRO",
        "cep": "01011-100",
        "city": "SAO PAULO",
        "uf": "SP",
        "ddd": "11",
        "phone": "40033001",
    }
    fields.update(overrides)
    return Branch(**fields)


@pytest.mark.parametrize(
    ("address", "number", "expected"),
    [
        ("R.SAO BENTO", "", "Rua São Bento"),
        ("AV.JABAQUARA,424", "", "Avenida Jabaquara, 424"),
        ("AV PAULISTA", "1230", "Avenida Paulista, 1230"),
        ("AL. SANTOS", "2", "Alameda Santos, 2"),
        ("PCA DA SE", "S/N", "Praça da Se"),
        ("ROD. PRES. DUTRA", "KM 10", "Rodovia Presidente Dutra, KM 10"),
        ("RUA DR. JOAO DE BARROS", "15", "Rua Doutor João de Barros, 15"),
        ("ESTRADA DO CAMPO LIMPO", "", "Estrada do Campo Limpo"),
    ],
)
def test_spoken_address(address: str, number: str, expected: str) -> None:
    assert spoken_address(_branch(address=address, number=number)) == expected


def test_spoken_text_preposicoes_minusculas_exceto_no_inicio() -> None:
    assert spoken_text("DE OLHO NA PRACA DA SE") == "De Olho Na Praca da Se"
    assert spoken_text("EMPRESA PCA ARVORE") == "Empresa Praça Arvore"


@pytest.mark.parametrize(
    ("digits", "groups", "expected"),
    [
        ("01311000", (5, 3), "0 1 3 1 1, 0 0 0"),
        ("01311-000", (5, 3), "0 1 3 1 1, 0 0 0"),
        ("123", (5, 3), "1 2 3"),
        ("123456789", (5, 3), "1 2 3 4 5, 6 7 8, 9"),
    ],
)
def test_spoken_digits(digits: str, groups: tuple[int, ...], expected: str) -> None:
    assert spoken_digits(digits, groups) == expected


def test_spoken_phone() -> None:
    assert spoken_phone("11", "40033001") == "1 1, 4 0 0 3, 3 0 0 1"
    assert spoken_phone("", "32878900") == "3 2 8 7, 8 9 0 0"
    assert spoken_phone("11", "") is None


ORIGIN = Location(
    cep="01311000",
    street="Avenida Paulista",
    neighborhood="Bela Vista",
    city="São Paulo",
    uf="SP",
    ibge_code="3550308",
)


def test_found_message_anuncia_quantidade_e_le_uma_por_vez() -> None:
    message = found_message(
        ORIGIN,
        [
            _branch(name="PAULISTA", address="AV.PAULISTA,1230", neighborhood="BELA VISTA"),
            _branch(phone=""),
        ],
    )
    assert message == (
        # Frase de abertura revisada no achado R1 (docs/reviews/2026-11-24-agente-agencias.md).
        "Estas são as duas agências do Banco do Brasil mais próximas pelo CEP "
        "0 1 3 1 1, 0 0 0, em São Paulo. "
        "Primeira: agência Paulista. Endereço: Avenida Paulista, 1230, bairro Bela Vista. "
        "Telefone 1 1, 4 0 0 3, 3 0 0 1. "
        "Segunda: agência São Paulo. Endereço: Rua São Bento, bairro Centro. "
        "Telefone não informado na base."
    )


def test_found_message_singular() -> None:
    assert found_message(ORIGIN, [_branch()]).startswith(
        "Esta é a agência do Banco do Brasil mais próxima pelo CEP"
    )


def test_found_message_nao_tem_markdown_nem_json() -> None:
    message = found_message(ORIGIN, [_branch(), _branch(name="B")])
    for forbidden in ("*", "#", "{", "}", "[", "]", "_", "`"):
        assert forbidden not in message
