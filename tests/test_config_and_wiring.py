from pathlib import Path

import pytest

from agente_voz.config import ConfigError, load_config
from agente_voz.main import DEFAULT_CONFIG, build_plugins

VALID = """
language: pt-BR
instructions_file: instr.md
models:
  stt: {provider: deepgram, model: nova-3}
  llm: {provider: anthropic, model: claude-opus-5-5, max_tokens: 1024}
  tts: {provider: cartesia, model: sonic-3, voice: v-1}
branches: {max_results: 3, cache_ttl_seconds: 60}
http: {timeout_seconds: 5}
"""


def write(tmp_path: Path, yaml_text: str, instructions: str | None = "Olá") -> Path:
    if instructions is not None:
        (tmp_path / "instr.md").write_text(instructions, encoding="utf-8")
    path = tmp_path / "agent.yaml"
    path.write_text(yaml_text, encoding="utf-8")
    return path


def test_config_do_repositorio_carrega() -> None:
    config, instructions = load_config(DEFAULT_CONFIG)
    assert config.models.llm.model == "claude-opus-5-5"
    assert config.tts_language == "pt"
    assert instructions.startswith("# Identidade")


def test_config_valida(tmp_path: Path) -> None:
    config, instructions = load_config(write(tmp_path, VALID))
    assert config.branches.max_results == 3
    assert config.models.tts.word_timestamps is False
    assert instructions == "Olá"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (("provider: anthropic", "provider: openai"), "llm.provider"),
        (("max_results: 3", "max_results: 9"), "max_results"),
        (("language: pt-BR", "language: portugues"), "language"),
        (("http: {timeout_seconds: 5}", "http: {timeout_seconds: 5, retries: 3}"), "retries"),
    ],
)
def test_config_invalida_falha_com_o_campo(
    tmp_path: Path, change: tuple[str, str], message: str
) -> None:
    with pytest.raises(ConfigError, match=message):
        load_config(write(tmp_path, VALID.replace(*change)))


@pytest.mark.parametrize("instructions", [None, "   "])
def test_instrucoes_ausentes_ou_vazias(tmp_path: Path, instructions: str | None) -> None:
    with pytest.raises(ConfigError, match="instruções"):
        load_config(write(tmp_path, VALID, instructions))


def test_plugins_saem_da_config(monkeypatch: pytest.MonkeyPatch) -> None:
    # Chaves fictícias: construir os plugins não faz rede. A AgentSession não é criada aqui
    # porque ela "aquece" o LLM com uma chamada de rede ao ser construída.
    for key in ("DEEPGRAM_API_KEY", "ANTHROPIC_API_KEY", "CARTESIA_API_KEY"):
        monkeypatch.setenv(key, "ficticia")
    config, _ = load_config(DEFAULT_CONFIG)

    plugins = build_plugins(config)

    assert plugins.stt.model == "nova-3"
    assert plugins.llm.model == "claude-opus-5-5"
    assert plugins.tts.model == "sonic-3"
