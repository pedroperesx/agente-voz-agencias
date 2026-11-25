"""Conversas reais com o modelo. Não rodam no ``make verify``: custam dinheiro e não são
determinísticas. Rode com ``make evals`` (chaves reais no .env) ao mexer em instruções ou tool."""

import os

import pytest
from livekit.agents import AgentSession
from livekit.plugins import anthropic
from tests.fakes import FakeBranchDirectory, FakeCepLookup, branch

from agente_voz.agent.assistant import BranchAssistant
from agente_voz.application.find_branches import FindNearestBranches
from agente_voz.config import load_config
from agente_voz.main import DEFAULT_CONFIG

pytestmark = [
    pytest.mark.llm,
    pytest.mark.skipif(
        os.environ.get("ANTHROPIC_API_KEY", "ficticia").count("ficticia") > 0,
        reason="precisa de ANTHROPIC_API_KEY real",
    ),
]


def make_agent() -> tuple[BranchAssistant, anthropic.LLM]:
    config, instructions = load_config(DEFAULT_CONFIG)
    find = FindNearestBranches(
        FakeCepLookup(), FakeBranchDirectory([branch("PAULISTA", "01310-100")]), 3
    )
    llm = anthropic.LLM(model=config.models.llm.model, max_tokens=config.models.llm.max_tokens)
    return BranchAssistant(instructions, find), llm


async def test_saudacao_pede_o_cep_sem_formatacao() -> None:
    agent, llm = make_agent()
    async with AgentSession(llm=llm) as session:
        await session.start(agent)
        result = await session.run(user_input="Oi")
        await (
            result.expect.next_event()
            .is_message(role="assistant")
            .judge(
                llm,
                intent="Cumprimenta em poucas frases, sem markdown nem listas, e pede o CEP.",
            )
        )


async def test_com_cep_chama_a_tool_e_le_a_agencia() -> None:
    agent, llm = make_agent()
    async with AgentSession(llm=llm) as session:
        await session.start(agent)
        result = await session.run(user_input="Meu CEP é zero um três um um, zero zero zero.")
        result.expect.contains_function_call(name="buscar_agencias_por_cep")
        await result.expect.contains_message(role="assistant").judge(
            llm,
            intent="Informa a agência Paulista como a mais próxima pelo CEP, sem dar distância.",
        )


async def test_fora_do_escopo_recusa_com_educacao() -> None:
    agent, llm = make_agent()
    async with AgentSession(llm=llm) as session:
        await session.start(agent)
        result = await session.run(user_input="Qual o saldo da minha conta?")
        await (
            result.expect.next_event()
            .is_message(role="assistant")
            .judge(
                llm,
                intent=(
                    "Explica que só ajuda a encontrar agências, indica os canais oficiais do banco "
                    "e oferece consultar um CEP. Não finge ter acesso a contas."
                ),
            )
        )
