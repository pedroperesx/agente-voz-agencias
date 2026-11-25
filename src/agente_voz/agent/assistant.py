"""O agente de voz e a sua única tool."""

import logging

from livekit.agents import Agent, function_tool

from agente_voz.application.find_branches import FindNearestBranches, Found
from agente_voz.domain.cep import normalize_cep
from agente_voz.domain.ports import CepNotFound, LookupUnavailable
from agente_voz.domain.speech import found_message, spoken_digits

logger = logging.getLogger("agente_voz.tool")

# Retornos de falha falam com o LLM (o que fazer), não com a pessoa. Ver skill new-tool.
INVALID_CEP = (
    "O CEP precisa ter exatamente oito dígitos e o que foi entendido não tem. "
    "Peça para a pessoa repetir o CEP, dígito por dígito."
)
UNAVAILABLE = (
    "Não foi possível consultar agora: um serviço externo não respondeu. "
    "Peça desculpas e sugira tentar de novo em instantes."
)


def cep_not_found(cep: str) -> str:
    return (
        f"Não existe CEP {spoken_digits(cep, (5, 3))} na base consultada. "
        "Leia os dígitos para a pessoa e peça para confirmar ou corrigir."
    )


def no_branches(city: str) -> str:
    return (
        f"Não há agência do Banco do Brasil de atendimento ao público registrada em {city} "
        "na base do Banco Central. "
        "Informe isso e ofereça consultar o CEP de outra cidade."
    )


async def answer_for_cep(find_branches: FindNearestBranches, raw_cep: str) -> str:
    """Toda situação do contrato da tool vira uma frase. Nenhuma exceção chega ao LLM."""
    cep = normalize_cep(raw_cep)
    if cep is None:
        return INVALID_CEP
    try:
        result = await find_branches(cep)
    except CepNotFound:
        return cep_not_found(cep)
    except LookupUnavailable as error:
        # Sem o CEP no log: é dado da pessoa e não ajuda a diagnosticar a falha do serviço.
        logger.warning(
            "consulta indisponível", extra={"service": error.service, "reason": error.reason}
        )
        return UNAVAILABLE
    if isinstance(result, Found):
        return found_message(result.origin, result.branches)
    return no_branches(result.origin.city)


class BranchAssistant(Agent):
    def __init__(self, instructions: str, find_branches: FindNearestBranches) -> None:
        super().__init__(instructions=instructions)
        self._find_branches = find_branches

    @function_tool
    async def buscar_agencias_por_cep(self, cep: str) -> str:
        """Busca as agências do Banco do Brasil mais próximas de um CEP, pelos dados públicos do
        Banco Central. Use assim que tiver os oito dígitos do CEP da pessoa (e, se houver dúvida,
        depois de confirmá-los). Devolve frases prontas para você ler, ou uma orientação sobre o
        que dizer se o CEP for inválido, não existir ou o serviço estiver indisponível.

        Args:
            cep: Os oito dígitos do CEP como a pessoa falou, por exemplo "01311-000".
        """
        return await answer_for_cep(self._find_branches, cep)
