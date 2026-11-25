# agente-voz-agencias — orientação para agentes

Lido por qualquer agente de código (Claude Code via `CLAUDE.md`, Codex, Copilot, Cursor). Aqui
fica o que muda devagar: propósito, princípios, arquitetura, comandos e fluxo de trabalho. Para
detalhes que mudam rápido (assinaturas, nomes de função), confie no código.

## Idioma

Converse com o usuário em **português (Brasil)**. Documentação e instruções do agente de voz em
português; identificadores de código em inglês.

## O que é

Um **agente de voz** que atende uma pessoa, pede o CEP dela e informa as **agências do Banco do
Brasil mais próximas** — nome, endereço e telefone. Construído com LiveKit Agents em pipeline:
fala → texto (Deepgram), raciocínio (Claude), texto → fala (Cartesia). Os modelos ficam fixos em
`config/agent.yaml`; o código não escolhe modelo.

Fontes de dados públicas:

- **CEP → município:** ViaCEP (devolve o código IBGE do município).
- **Agências:** dados abertos do **Banco Central** (API Olinda, `Informes_Agencias`), filtradas pelo
  CNPJ-base do Banco do Brasil e pelo código IBGE.

O agente é um **assistente independente que consulta dados públicos**. Ele **nunca** se apresenta
como o Banco do Brasil nem fala em nome dele (não abre conta, não consulta saldo, não promete
atendimento).

## Princípios (não violar)

1. **Domínio sem I/O.** `src/agente_voz/domain/` não importa `httpx`, `livekit` nem
   `infrastructure`. Regra **verificada** pelo `import-linter` (`lint-imports`).
2. **Uma tool, contrato estreito.** O LLM chama `buscar_agencias_por_cep(cep)`. A tool valida o
   CEP **antes** de qualquer rede e devolve texto pronto para fala — o modelo não recebe JSON cru
   das APIs.
3. **Falha é resposta, não exceção.** CEP inválido, CEP inexistente, API fora do ar ou cidade sem
   agência viram mensagens curtas que o agente consegue falar. Nenhuma exceção chega ao LLM.
4. **Escrito para ser ouvido.** Tudo que vira fala é curto, sem markdown, com números e
   abreviações por extenso quando necessário (ver skill `voice-prompting`).
5. **"Mais próxima" é aproximação honesta.** A base do Banco Central não tem coordenadas: o ranking
   é por mesmo município → mesmo bairro → menor distância numérica entre CEPs. O agente diz
   "mais próximas pelo CEP", nunca "a X metros".
6. **Sem segredo no repositório.** Chaves só por variável de ambiente; `.env.example` tem valores
   fictícios. Testes nunca precisam de chave nem de rede.

## Arquitetura

```
src/agente_voz/
├── domain/          # PURO: CEP, Agency, ranking, formatação para fala, portas (Protocols)
├── infrastructure/  # adaptadores HTTP: ViaCEP, Banco Central (com cache), implementam as portas
├── application/     # caso de uso: CEP → agências mais próximas (orquestra portas)
├── agent/           # LiveKit: Agent, a tool e as instruções (instructions.md)
├── config.py        # carrega config/agent.yaml + variáveis de ambiente
└── main.py          # composition root e entrypoint do worker
```

**Regra de dependência:** `main → agent → application → domain`; `infrastructure → domain`.
Só `main.py` liga infraestrutura ao caso de uso. Verificada por `lint-imports` (`.importlinter`).

## Comandos

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
make verify                 # ruff + lint-imports + mypy + pytest — a definição de pronto
pytest tests/domain -q      # uma pasta
pytest -k cep               # filtra por nome
python -m agente_voz.main console   # conversa pelo terminal (precisa de chaves reais)
```

## Fluxo de trabalho

1. Mudança não trivial começa por uma spec em `docs/specs/`.
2. Spec aprovada vira plano em `docs/plans/` (tarefas com checkbox; desvios registrados com nota).
3. Implemente tarefa a tarefa, com testes juntos; `make verify` ao fim de cada uma.
4. Revise com a skill `review`; relatório em `docs/reviews/`, achados confirmados viram teste.
5. **Nunca faça commit por conta própria.** Só com pedido explícito na mensagem atual.

## Armadilhas conhecidas

- **API Olinda do Banco Central: espaço no `$filter` tem que ser `%20`.** Se a biblioteca
  codificar como `+` (padrão de form-encoding), a API responde
  `400 "The types 'Edm.Boolean' and 'Edm.String' are not compatible"` — erro que parece de tipo,
  não de encoding. O adaptador monta a query string à mão por isso.
- **A resposta da Olinda pode vir com lixo depois do JSON** em erros (`/*{...}*/`). Nunca assuma
  `response.json()` sem checar o status.
- **Metade das agências da base não atende o público.** São segmentos (ESTILO, EMPRESA, CORP BANK,
  CIB, WEALTH...). Em São Paulo, 111 de 239. O caso de uso filtra por nome
  (`serves_general_public`). Se aparecer uma palavra de segmento nova, adicione-a ali, com teste.
- **Bairros da base vêm abreviados** (`B VISTA`, `VL MARIANA`): compare com `same_neighborhood`,
  nunca com igualdade de texto.
- **Endereços da base vêm abreviados e em maiúsculas** (`R.SAO BENTO`, `AV.JABAQUARA,424`). Lidos
  como estão, soam errados na fala — passe por `domain/speech.py`.

## Onde olhar

- `docs/arquitetura.md` — camadas, fluxo de uma chamada, decisões.
- `docs/specs/`, `docs/plans/`, `docs/reviews/` — histórico do processo.
- `.claude/skills/` — `voice-prompting`, `livekit-agents`, `new-tool`, `testing`, `review`.
