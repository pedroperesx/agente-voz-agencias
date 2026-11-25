---
name: testing
description: Convenções de teste (pytest + pytest-asyncio, fakes de porta, httpx.MockTransport, evals marcados com llm). Use ao escrever ou revisar arquivos em tests/ ou ao implementar uma tarefa do plano.
---

# Testes

| Camada | Pasta | Como |
|---|---|---|
| `domain/` | `tests/domain/` | Funções puras, `pytest.mark.parametrize` para tabelas de casos. |
| `infrastructure/` | `tests/infrastructure/` | `httpx.AsyncClient(transport=httpx.MockTransport(handler))`. O handler confere a URL pedida e devolve fixture de `tests/fixtures/`. **Nunca rede real.** |
| `application/` | `tests/application/` | Fakes das portas (`tests/fakes.py`), escritos à mão. |
| `agent/` (tool) | `tests/agent/` | Chamar a tool com o caso de uso montado sobre fakes; asserir a frase devolvida. |
| Conversa | `tests/evals/` | `@pytest.mark.llm`, LLM real, pulado sem `ANTHROPIC_API_KEY` real. |

## Regras

1. **Fakes > mocks.** `FakeCepLookup` com respostas programadas é melhor que `MagicMock`: quebra
   quando o contrato da porta muda.
2. **Fixtures reduzidas a partir de respostas reais**, com os mesmos nomes de campo e formatos
   (`"Cep": "01011-100"`, endereços abreviados). Não invente formato.
3. **Assira o que vai ser falado** (a string da tool), não detalhes internos.
4. **Sem tempo real:** o cache recebe um relógio injetável.
5. **Teste o erro tão bem quanto o acerto:** status 500, timeout, JSON inválido, lista vazia.
6. **Evals não rodam no `make verify`** (`addopts = -m 'not llm'`): custam dinheiro e são
   não determinísticos. Rode com `make evals` quando mexer em instruções ou tool.
