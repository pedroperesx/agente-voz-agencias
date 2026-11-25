"""Configuração do agente: ``config/agent.yaml`` validado na inicialização.

Modelos e limites vivem só no YAML. Um provedor ou campo errado falha ao subir o worker, com a
lista de problemas — nunca no meio de uma ligação.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SttConfig(_Strict):
    provider: Literal["deepgram"]
    model: str = Field(min_length=1)


class LlmConfig(_Strict):
    provider: Literal["anthropic"]
    model: str = Field(min_length=1)
    max_tokens: int = Field(gt=0, le=4096)


class TtsConfig(_Strict):
    provider: Literal["cartesia"]
    model: str = Field(min_length=1)
    voice: str = Field(min_length=1)
    # Os modelos "sonic" só têm marcação de tempo por palavra em en/de/es/fr; em pt-BR, desligado.
    word_timestamps: bool = False


class ModelsConfig(_Strict):
    stt: SttConfig
    llm: LlmConfig
    tts: TtsConfig


class BranchesConfig(_Strict):
    # Até 5: é o que a fala consegue anunciar ("Primeira" ... "Quinta") sem cansar quem ouve.
    max_results: int = Field(ge=1, le=5)
    cache_ttl_seconds: float = Field(gt=0)


class HttpConfig(_Strict):
    timeout_seconds: float = Field(gt=0, le=30)


class AgentConfig(_Strict):
    language: str = Field(pattern=r"^[a-z]{2}-[A-Z]{2}$")
    instructions_file: Path
    models: ModelsConfig
    branches: BranchesConfig
    http: HttpConfig

    @property
    def tts_language(self) -> str:
        """A Cartesia usa só o idioma (``pt``), o Deepgram usa idioma e região (``pt-BR``)."""
        return self.language.split("-")[0]


class ConfigError(Exception):
    pass


def load_config(path: Path) -> tuple[AgentConfig, str]:
    """Carrega e valida a configuração. Devolve a config e o texto das instruções.

    ``instructions_file`` é relativo ao diretório do YAML.
    """
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ConfigError(f"não consegui ler {path}: {error}") from error
    try:
        config = AgentConfig.model_validate(raw)
    except ValidationError as error:
        raise ConfigError(f"{path} inválido:\n{error}") from error

    instructions_path = (path.parent / config.instructions_file).resolve()
    try:
        instructions = instructions_path.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise ConfigError(f"arquivo de instruções não encontrado: {instructions_path}") from error
    if not instructions:
        raise ConfigError(f"arquivo de instruções vazio: {instructions_path}")
    return config, instructions
