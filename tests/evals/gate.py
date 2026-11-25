"""Decide se as evals podem rodar: precisa de ANTHROPIC_API_KEY real (ambiente ou .env)."""

import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]


def real_anthropic_key(env_file: Path = REPO_ROOT / ".env") -> bool:
    """Carrega o .env (sem sobrescrever o ambiente) e diz se a chave existe e não é fictícia."""
    load_dotenv(env_file, override=False)
    key = os.environ.get("ANTHROPIC_API_KEY") or dotenv_values(env_file).get("ANTHROPIC_API_KEY")
    return bool(key) and "ficticia" not in str(key)
