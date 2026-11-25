"""Transforma dados da base em texto que o TTS lê bem.

A base do Banco Central traz endereços abreviados, em maiúsculas e sem acento
(``R.SAO BENTO``, ``AV.JABAQUARA,424``). Lidos como estão, soam errados.
"""

import re

from agente_voz.domain.branches import Branch, Location, same_neighborhood

# Tipo de logradouro no início do endereço.
_STREET_TYPES = {
    "R": "Rua",
    "RUA": "Rua",
    "AV": "Avenida",
    "AVENIDA": "Avenida",
    "AL": "Alameda",
    "PCA": "Praça",
    "PC": "Praça",
    "PRACA": "Praça",
    "TV": "Travessa",
    "EST": "Estrada",
    "ROD": "Rodovia",
    "LGO": "Largo",
    "LG": "Largo",
}

# Palavras abreviadas ou sem acento no meio do texto.
_WORDS = {
    "DR": "Doutor",
    "PROF": "Professor",
    "PRES": "Presidente",
    "GAL": "General",
    "GEN": "General",
    "CEL": "Coronel",
    "STA": "Santa",
    "STO": "Santo",
    "SRA": "Senhora",
    "PCA": "Praça",
    "AV": "Avenida",
    "BRIG": "Brigadeiro",
    "VL": "Vila",
    "JD": "Jardim",
    "PQ": "Parque",
    "SAO": "São",
    "JOAO": "João",
    "JOSE": "José",
    "CONCEICAO": "Conceição",
    "ESTACAO": "Estação",
}

_LOWERCASE = {"de", "da", "do", "das", "dos", "e"}

_STREET_TYPE_PREFIX = re.compile(r"^\s*([A-Za-z]+)\.?\s*(?=\S)")
_TOKEN = re.compile(r"[A-Za-zÀ-ÿ]+\.?|\d+|[^\sA-Za-zÀ-ÿ\d]")

_NUMBER_WORDS = {1: "uma", 2: "duas", 3: "três", 4: "quatro", 5: "cinco"}
_ORDINALS = ["Primeira", "Segunda", "Terceira", "Quarta", "Quinta"]


def spoken_text(raw: str, *, starts_phrase: bool = True) -> str:
    """Expande abreviações e ajusta a caixa: ``"EMPRESA PCA ARVORE"`` → ``"Empresa Praça Arvore"``.

    ``starts_phrase=False`` quando o texto continua algo já dito ("Praça" + "DA SE" → "da Se").
    """
    words: list[str] = []
    for index, token in enumerate(_TOKEN.findall(raw)):
        bare = token.rstrip(".").upper()
        if bare in _WORDS:
            words.append(_WORDS[bare])
        elif token[0].isalpha():
            lower = bare.lower()
            keep_lower = (index > 0 or not starts_phrase) and lower in _LOWERCASE
            words.append(lower if keep_lower else lower.capitalize())
        else:
            words.append(token)
    return _join(words)


def spoken_address(branch: Branch) -> str:
    """``AV.JABAQUARA,424`` + número vazio → ``"Avenida Jabaquara, 424"``."""
    street, _, embedded_number = branch.address.partition(",")
    number = branch.number.strip() or embedded_number.strip()

    match = _STREET_TYPE_PREFIX.match(street)
    prefix = ""
    if match and match.group(1).upper() in _STREET_TYPES:
        prefix = _STREET_TYPES[match.group(1).upper()] + " "
        street = street[match.end() :]

    text = prefix + spoken_text(street, starts_phrase=not prefix)
    return f"{text}, {number}" if number and number.upper() not in {"S/N", "SN"} else text


def spoken_digits(digits: str, groups: tuple[int, ...]) -> str:
    """Dígito a dígito, em grupos: ``spoken_digits("01311000", (5, 3))`` → ``"0 1 3 1 1, 0 0 0"``.

    Espaços entre dígitos fazem o TTS ler um a um em vez de "um milhão trezentos e onze mil".
    """
    only = "".join(ch for ch in digits if ch.isdigit())
    parts: list[str] = []
    start = 0
    for size in groups:
        if start >= len(only):
            break
        parts.append(" ".join(only[start : start + size]))
        start += size
    if start < len(only):
        parts.append(" ".join(only[start:]))
    return ", ".join(parts)


def spoken_phone(ddd: str, phone: str) -> str | None:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if not digits:
        return None
    # Número curto (ramal, serviço) é lido inteiro; senão, prefixo + quatro últimos.
    body = spoken_digits(digits, (len(digits),) if len(digits) <= 4 else (len(digits) - 4, 4))
    area = "".join(ch for ch in ddd if ch.isdigit())
    return f"{' '.join(area)}, {body}" if area else body


def spoken_neighborhood(raw: str, origin: Location) -> str:
    """Bairro falável. Se for o mesmo bairro do CEP, usa o nome completo e acentuado do ViaCEP
    (a base traz "B VISTA"); senão expande as abreviações conhecidas ("VL MARIANA")."""
    if not raw.strip():
        return ""
    if origin.neighborhood.strip() and same_neighborhood(raw, origin.neighborhood):
        return origin.neighborhood.strip()
    first, _, rest = raw.strip().partition(" ")
    if first.rstrip(".").upper() == "V" and rest:
        return "Vila " + spoken_text(rest, starts_phrase=False)
    return spoken_text(raw)


def found_message(origin: Location, branches: list[Branch]) -> str:
    """Frase devolvida pela tool quando há agências. Anuncia a quantidade e lista uma por vez.

    São as N mais próximas de uma cidade que pode ter centenas: nunca "encontrei N agências".
    """
    count = len(branches)
    noun = "agência" if count == 1 else "agências"
    amount = _NUMBER_WORDS.get(count, str(count))
    intro = "Esta é a" if count == 1 else f"Estas são as {amount}"
    closest = "mais próxima" if count == 1 else "mais próximas"
    parts = [
        f"{intro} {noun} do Banco do Brasil {closest} pelo CEP "
        f"{spoken_digits(origin.cep, (5, 3))}, em {origin.city}."
    ]
    for ordinal, branch in zip(_ORDINALS, branches, strict=False):
        # "Endereço:" evita errar o gênero ("na Rua", mas "no Largo").
        sentence = (
            f"{ordinal}: agência {spoken_text(branch.name)}. Endereço: {spoken_address(branch)}"
        )
        neighborhood = spoken_neighborhood(branch.neighborhood, origin)
        if neighborhood:
            sentence += f", bairro {neighborhood}"
        phone = spoken_phone(branch.ddd, branch.phone)
        sentence += f". Telefone {phone}." if phone else ". Telefone não informado na base."
        parts.append(sentence)
    return " ".join(parts)


def _join(words: list[str]) -> str:
    text = " ".join(words)
    return re.sub(r"\s+([,.;:])", r"\1", text).strip()
