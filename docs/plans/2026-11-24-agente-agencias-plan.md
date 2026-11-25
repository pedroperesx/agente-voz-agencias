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

- [ ] `cep.py`: aceita "01311-000", "01311 000", "0 1 3 1 1 0 0 0", "01.311-000"; recusa 7/9
      dígitos e vazio.
- [ ] `branches.py`: ranking (mesmo bairro → menor distância numérica de CEP → nome), limite N,
      ignora agência com CEP inválido no fim da lista.
- [ ] `speech.py`: expande `R.`, `AV.`, `PCA`, `AL.`, `TV.`, `EST.`, `ROD.`; caixa de título com
      preposições minúsculas; telefone e CEP em grupos de dígitos; frase de resultado.
- [ ] `ports.py`: Protocols e erros (`CepNotFound`, `LookupUnavailable`).
- [ ] Testes parametrizados de cada regra.

### Tarefa 3 — Adaptadores

- [ ] `viacep.py`: URL, `{"erro": true}` → `CepNotFound`, status/timeout/JSON → `LookupUnavailable`.
- [ ] `bcb.py`: `$filter` com `%20`, `$select` só dos campos usados; tolera lixo após o JSON;
      erros → `LookupUnavailable`.
- [ ] `cache.py`: TTL com relógio injetável; não guarda falhas.
- [ ] Testes com `httpx.MockTransport` e fixtures reduzidas de respostas reais.

### Tarefa 4 — Caso de uso

- [ ] `find_branches.py`: CEP válido → localidade → agências do município → ranking → resultado
      tipado (`Found`, `NoBranches`); repassa `CepNotFound`/`LookupUnavailable`.
- [ ] Testes com fakes.

### Tarefa 5 — Agente e tool

- [ ] `instructions.md` seguindo `voice-prompting` (identidade, limites, fluxo, confirmação do CEP).
- [ ] `assistant.py`: `@function_tool buscar_agencias_por_cep(cep)`; uma frase por situação do
      contrato (`new-tool`).
- [ ] Testes da tool para cada linha do contrato.

### Tarefa 6 — Configuração e entrypoint

- [ ] `config.py`: Pydantic, provedores restritos aos suportados, arquivo de instruções existente.
- [ ] `main.py`: monta STT/LLM/TTS/VAD a partir da config; `AgentServer` + `cli.run_app`.
- [ ] Testes: config válida carrega; provedor desconhecido e arquivo ausente falham com mensagem clara;
      montagem dos componentes com chaves fictícias não faz rede.

### Tarefa 7 — Evals de conversa

- [ ] `tests/evals/test_conversa.py` (`llm`): saudação pede o CEP sem markdown; com CEP falado o
      agente chama a tool; pedido fora do escopo é recusado com educação.

### Tarefa 8 — Documentação

- [ ] `docs/arquitetura.md`, `README.md` (com "Como este projeto foi construído").

### Tarefa 9 — Revisão

- [ ] Revisão com a skill `review`; relatório em `docs/reviews/`; confirmados corrigidos com
      teste de regressão.
