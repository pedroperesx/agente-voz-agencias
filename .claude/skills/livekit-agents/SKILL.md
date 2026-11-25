---
name: livekit-agents
description: Convenções do LiveKit Agents (1.8) neste repositório — Agent, AgentSession, function_tool, AgentServer e plugins Deepgram/Anthropic/Cartesia. Use antes de mexer em src/agente_voz/agent/ ou src/agente_voz/main.py, ao trocar modelo ou provedor, ou quando algo do pipeline de voz não se comportar como esperado.
---

# LiveKit Agents neste repositório

Versão fixada: `livekit-agents~=1.8`. **Não confie na memória para a API** — ela mudou bastante
entre 0.x e 1.x e continua mudando. Antes de usar algo novo, confira a assinatura instalada:

```bash
python -c "import inspect; from livekit.agents import AgentSession; print(inspect.signature(AgentSession.__init__))"
```

## Onde cada coisa mora

| Peça | Arquivo | Regra |
|---|---|---|
| `Agent` (instruções + tools) | `agent/assistant.py` | Sem I/O direto: recebe o caso de uso pronto no construtor. |
| Instruções | `agent/instructions.md` | Texto em pt-BR para ser ouvido — use a skill `voice-prompting`. |
| `AgentSession` (STT/LLM/TTS/VAD) | `main.py` | Montada **só** a partir de `config/agent.yaml` via `config.py`. |
| Entrypoint | `main.py` | `AgentServer` + `@server.rtc_session()` + `cli.run_app(server)`. |

## Regras

1. **Modelos só na configuração.** Nunca escreva `model="..."` fora de `config/agent.yaml`.
2. **Não passe `temperature`/`top_k` ao `anthropic.LLM`.** A API atual do Claude recusa parâmetros
   de amostragem nos modelos recentes; o plugin aceita, a API não.
3. **Tools são métodos do `Agent` com `@function_tool`.** A docstring é a descrição que o LLM lê:
   escreva quando usar, o formato do argumento e o que volta. Argumentos com tipo simples (`str`).
4. **A tool nunca lança exceção para o LLM.** Converta falhas em frase falada (ver `new-tool`).
5. **Fala longa antes de I/O lento:** se uma tool pode demorar, o agente avisa antes ("Um instante,
   vou consultar"), em vez de silêncio. Está nas instruções; não implemente com `sleep`.
6. **Nada bloqueante no event loop.** Toda rede é `async` (`httpx.AsyncClient`).
7. **Chaves só por ambiente** (`.env`, nunca no YAML). Os plugins leem as variáveis padrão
   (`DEEPGRAM_API_KEY`, `ANTHROPIC_API_KEY`, `CARTESIA_API_KEY`, `LIVEKIT_*`).

## Rodar

```bash
python -m agente_voz.main console   # terminal, microfone local (chaves reais)
python -m agente_voz.main dev       # conecta ao servidor LiveKit do .env
```

Os dois comandos estão **negados** ao agente em `.claude/settings.json`: gastam crédito real e
precisam de chaves que o repositório não tem.

## Testes

- Comportamento determinístico (tool, caso de uso, formatação): testes normais, sem LLM.
- Conversa real: `tests/evals/` com `AgentSession.run(user_input=...)` e
  `result.expect.next_event().is_message(role="assistant").judge(llm, intent=...)`. Marcados
  `@pytest.mark.llm` e pulados sem chave real.
