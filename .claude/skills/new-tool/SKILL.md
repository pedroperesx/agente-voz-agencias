---
name: new-tool
description: Checklist para criar ou alterar uma tool do agente de voz (hoje só buscar_agencias_por_cep). Use ao mexer em funções com @function_tool em src/agente_voz/agent/, no caso de uso em application/, nos adaptadores em infrastructure/, ou quando o usuário pedir "o agente poderia também ...".
---

# Criar ou alterar uma tool

## 0. Precisa de uma tool nova?

O projeto tem **uma** tool de propósito. Antes de criar outra, veja se o caso é resolvido pelas
instruções (comportamento) ou ampliando o retorno da tool existente. Cada tool nova aumenta a
chance de o LLM escolher errado — numa ligação, isso custa segundos de silêncio.

## Ordem (de dentro para fora)

1. **Domínio** (`domain/`): tipos, validação de entrada e formatação para fala. Puro, testado.
2. **Porta** (`domain/ports.py`): `Protocol` com o que o caso de uso precisa do mundo.
3. **Adaptador** (`infrastructure/`): implementa a porta com `httpx.AsyncClient` injetado,
   timeout da config, e converte falhas em exceções **do domínio** (`LookupUnavailable` etc.).
4. **Caso de uso** (`application/`): orquestra portas e devolve um resultado tipado.
5. **Tool** (`agent/assistant.py`): `@function_tool`, docstring clara, valida/normaliza a entrada,
   chama o caso de uso e devolve **uma frase pronta para fala** para cada resultado possível.
6. **Instruções** (`agent/instructions.md`): quando usar a tool, o que dizer antes dela, como
   reagir a cada tipo de resposta.
7. **Ligação** (`main.py`): instanciar o adaptador e injetar no caso de uso.

## Contrato de retorno

Toda tool devolve `str` e cobre explicitamente:

| Situação | Exemplo de retorno |
|---|---|
| Sucesso | "Encontrei três agências em Campinas, mais próximas pelo CEP. Primeira: ..." |
| Entrada inválida (sem rede) | "O CEP precisa ter oito dígitos. Peça para a pessoa repetir, dígito por dígito." |
| Não encontrado | "Não encontrei esse CEP. Confirme os dígitos com a pessoa." |
| Serviço fora | "Não consegui consultar agora. Peça desculpas e sugira tentar em instantes." |

Retornos de falha falam **com o LLM** (o que fazer), não com a pessoa.

## Testes obrigatórios

- Domínio: validação e formatação (casos de borda).
- Adaptador: `httpx.MockTransport` com resposta real reduzida, erro HTTP, timeout, JSON inválido.
- Caso de uso: com fakes das portas.
- Tool: uma linha da tabela acima por teste.
- Eval (`tests/evals/`, `@pytest.mark.llm`): o LLM chama a tool no momento certo e não inventa dados.

## Definição de pronto

`make verify` verde (confira a contagem de testes) e os 7 passos feitos.
