"""Composition root e entrypoint do worker.

Único lugar que conhece as implementações concretas: lê a configuração, cria os plugins de
voz a partir dela e liga os adaptadores HTTP ao caso de uso.

    python -m agente_voz.main console   # conversa pelo terminal (chaves reais no .env)
    python -m agente_voz.main dev       # conecta ao servidor LiveKit do .env
"""

import os
from dataclasses import dataclass
from pathlib import Path

import httpx
from dotenv import load_dotenv
from livekit.agents import AgentServer, AgentSession, JobContext, JobProcess, cli
from livekit.plugins import anthropic, cartesia, deepgram, silero

from agente_voz.agent.assistant import BranchAssistant
from agente_voz.application.find_branches import FindNearestBranches
from agente_voz.config import AgentConfig, load_config
from agente_voz.infrastructure.bcb import BcbBranchDirectory
from agente_voz.infrastructure.cache import CachedBranchDirectory
from agente_voz.infrastructure.viacep import ViaCepLookup

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "agent.yaml"
GREETING = "Cumprimente em uma frase, diga o que você faz e peça o CEP."


@dataclass(frozen=True)
class VoicePlugins:
    stt: deepgram.STT
    llm: anthropic.LLM
    tts: cartesia.TTS


def build_plugins(config: AgentConfig) -> VoicePlugins:
    """Cria STT/LLM/TTS **só** a partir da configuração. Chaves vêm do ambiente."""
    models = config.models
    return VoicePlugins(
        stt=deepgram.STT(model=models.stt.model, language=config.language),
        # Sem temperature/top_k: a API atual do Claude recusa parâmetros de amostragem.
        llm=anthropic.LLM(model=models.llm.model, max_tokens=models.llm.max_tokens),
        tts=cartesia.TTS(
            model=models.tts.model,
            voice=models.tts.voice,
            language=config.tts_language,
            word_timestamps=models.tts.word_timestamps,
        ),
    )


def build_find_branches(config: AgentConfig, client: httpx.AsyncClient) -> FindNearestBranches:
    directory = CachedBranchDirectory(
        BcbBranchDirectory(client), ttl_seconds=config.branches.cache_ttl_seconds
    )
    return FindNearestBranches(ViaCepLookup(client), directory, config.branches.max_results)


def prewarm(proc: JobProcess) -> None:
    # O VAD carrega um modelo local: uma vez por processo, não por ligação.
    proc.userdata["vad"] = silero.VAD.load()


server = AgentServer(setup_fnc=prewarm)


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    config, instructions = load_config(Path(os.environ.get("AGENT_CONFIG", DEFAULT_CONFIG)))
    client = httpx.AsyncClient(timeout=config.http.timeout_seconds)
    # O cliente HTTP vive enquanto a ligação durar; fecha quando o job encerra.
    ctx.add_shutdown_callback(client.aclose)

    plugins = build_plugins(config)
    session: AgentSession[None] = AgentSession(
        stt=plugins.stt, llm=plugins.llm, tts=plugins.tts, vad=ctx.proc.userdata["vad"]
    )
    agent = BranchAssistant(instructions, build_find_branches(config, client))
    await session.start(agent=agent, room=ctx.room)
    await session.generate_reply(instructions=GREETING)


if __name__ == "__main__":
    load_dotenv()
    cli.run_app(server)
