# Agente de agências por CEP — plano de implementação

> **Para agentes:** execute tarefa a tarefa, na ordem. Cada tarefa termina com `make verify` verde
> (confira a contagem de testes na saída) e o checkbox marcado. Desvios: corrija o plano com uma
> nota (o quê e por quê). Skills: `testing` em todas; `new-tool` nas 2–5; `voice-prompting` nas
> 2 e 5; `livekit-agents` nas 5–6.

**Spec:** [`docs/specs/2026-11-24-agente-agencias-design.md`](../specs/2026-11-24-agente-agencias-design.md)

## Restrições globais

- `domain/` sem I/O nem framework; contratos do `import-linter` em `pyproject.toml`.
- Modelos e limites só em `config/agent.yaml`. Nenhum `model="..."` no código.
- Não passar `temperature`/`top_k` ao `anthropic.LLM`.
- Toda rede: `httpx.AsyncClient` injetado, timeout da config, falha convertida em exceção do domínio.
- Retornos da tool: frase pronta para fala, sem markdown nem JSON.
- Testes sem rede, sem chave, sem relógio real. Evals marcados `llm`.

## Mapa de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `domain/cep.py` | Normalizar e validar CEP falado/digitado. |
| `domain/branches.py` | `Branch`, `Location`, ranking por proximidade de CEP. |
| `domain/speech.py` | Endereço, telefone e CEP em forma falável; frase final da tool. |
| `domain/ports.py` | `CepLookup`, `BranchDirectory` (Protocols) e erros do domínio. |
| `infrastructure/viacep.py` | Adaptador ViaCEP. |
| `infrastructure/bcb.py` | Adaptador Banco Central (Olinda) com query montada à mão. |
| `infrastructure/cache.py` | Cache TTL por município com relógio injetável. |
| `application/find_branches.py` | Caso de uso CEP → agências mais próximas. |
| `agent/instructions.md` | Instruções do agente em pt-BR. |
| `agent/assistant.py` | `Agent` com a tool `buscar_agencias_por_cep`. |
| `config.py` | Carrega e valida `config/agent.yaml`. |
| `main.py` | Composition root, `AgentSession`, entrypoint. |

---

### Tarefa 1 — Ferramentas e configuração do repositório

- [x] `pyproject.toml` (deps, ruff, mypy estrito, pytest, contratos do import-linter), `Makefile`
      (`verify`), `.env.example` fictício, `config/agent.yaml`, `.claude/settings.json`.
- [x] Provar que os contratos do import-linter falham com uma violação proposital.

### Tarefa 2 — Domínio

- [x] `cep.py`: aceita "01311-000", "01311 000", "0 1 3 1 1 0 0 0", "01.311-000"; recusa 7/9
      dígitos e vazio.
- [x] `branches.py`: ranking (mesmo bairro → menor distância numérica de CEP → nome), limite N,
      ignora agência com CEP inválido no fim da lista.
- [x] `speech.py`: expande `R.`, `AV.`, `PCA`, `AL.`, `TV.`, `EST.`, `ROD.`; caixa de título com
      preposições minúsculas; telefone e CEP em grupos de dígitos; frase de resultado.
- [x] `ports.py`: Protocols e erros (`CepNotFound`, `LookupUnavailable`).
- [x] Testes parametrizados de cada regra.

### Tarefa 3 — Adaptadores

- [x] `viacep.py`: URL, `{"erro": true}` → `CepNotFound`, status/timeout/JSON → `LookupUnavailable`.
- [x] `bcb.py`: `$filter` com `%20`, `$select` só dos campos usados; tolera lixo após o JSON;
      erros → `LookupUnavailable`.
- [x] `cache.py`: TTL com relógio injetável; não guarda falhas.
- [x] Testes com `httpx.MockTransport` e fixtures reduzidas de respostas reais.

### Tarefa 4 — Caso de uso

- [x] `find_branches.py`: CEP válido → localidade → agências do município → ranking → resultado
      tipado (`Found`, `NoBranches`); repassa `CepNotFound`/`LookupUnavailable`.
- [x] Testes com fakes.

### Tarefa 5 — Agente e tool

- [x] `instructions.md` seguindo `voice-prompting` (identidade, limites, fluxo, confirmação do CEP).
- [x] `assistant.py`: `@function_tool buscar_agencias_por_cep(cep)`; uma frase por situação do
      contrato (`new-tool`).
- [x] Testes da tool para cada linha do contrato.

### Tarefa 6 — Configuração e entrypoint

- [x] `config.py`: Pydantic, provedores restritos aos suportados, arquivo de instruções existente.
- [x] `main.py`: monta STT/LLM/TTS/VAD a partir da config; `AgentServer` + `cli.run_app`.
- [x] Testes: config válida carrega; provedor desconhecido e arquivo ausente falham com mensagem clara;
      montagem dos componentes com chaves fictícias não faz rede.

> **Desvios (tarefa 6):** (1) o teste monta os plugins (`build_plugins`), não a `AgentSession`:
> construí-la dispara um aquecimento do LLM com chamada de rede. (2) Sem detector de turno por
> modelo no MVP — VAD (Silero) + endpointing do STT; o detector do LiveKit Inference fica como
> próximo passo. (3) `word_timestamps` da Cartesia desligado por config: os modelos `sonic` não
> suportam em pt-BR e só avisam no log.

### Tarefa 7 — Evals de conversa

- [x] `tests/evals/test_conversa.py` (`llm`): saudação pede o CEP sem markdown; com CEP falado o
      agente chama a tool; pedido fora do escopo é recusado com educação.

> **Nota (tarefa 7):** as evals estão escritas e coletadas pelo pytest, mas **não foram executadas**
> — as chaves do projeto são fictícias. Rodar com `make evals` quando houver chave real.

### Tarefa 8 — Documentação

- [x] `docs/arquitetura.md`, `README.md` (com "Como este projeto foi construído").

### Tarefa 9 — Revisão

- [x] Revisão com a skill `review`; relatório em `docs/reviews/`; confirmados corrigidos com
      teste de regressão. → [`docs/reviews/2026-11-24-agente-agencias.md`](../reviews/2026-11-24-agente-agencias.md):
      4 confirmados e corrigidos, 2 plausíveis registrados.
