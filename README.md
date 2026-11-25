# agente-voz-agencias

Agente de voz que atende uma pessoa, pede o CEP e informa as **agências do Banco do Brasil mais
próximas**, com nome, endereço e telefone, usando **dados públicos**: ViaCEP para o CEP e a API de
dados abertos do **Banco Central** para as agências.

Python + [LiveKit Agents](https://docs.livekit.io/agents/), em pipeline de voz: Deepgram (fala →
texto), Claude (conversa e uso da tool), Cartesia (texto → fala). Os modelos ficam fixos em
[`config/agent.yaml`](config/agent.yaml).

> **Este repositório é sobretudo um estudo de caso de desenvolvimento assistido por IA.** Ele foi
> construído com o Claude Code seguindo um processo explícito, com todos os artefatos versionados:
> instruções para agentes, skills, spec → plano → implementação → revisão. Veja
> [Como este projeto foi construído](#como-este-projeto-foi-construído).
>
> O agente é um assistente independente que consulta dados públicos. Ele não representa o Banco
> do Brasil. As chaves em `.env.example` são fictícias.

## Como uma conversa acontece

```text
Agente:  Olá! Eu ajudo a encontrar agências do Banco do Brasil perto de um CEP. Qual é o seu CEP?
Pessoa:  É zero um três um um, zero zero zero.
Agente:  Um instante, vou consultar.
         [tool buscar_agencias_por_cep("01311000")]
Agente:  Estas são as três agências do Banco do Brasil mais próximas pelo CEP 0 1 3 1 1, 0 0 0,
         em São Paulo. Primeira: agência Trianon. Endereço: Avenida Paulista, 542/548, bairro
         Bela Vista. Telefone 1 1, 4 0 0 3, 3 0 0 1. …  Quer ouvir de novo ou consultar outro CEP?
```

A frase da tool, que é a saída real da tool rodando contra as APIs públicas, é montada pelo
código, e não pelo LLM. Os endereços da base vêm como `AV.PAULISTA,542/548`, com bairro
`B VISTA`, e precisam virar "Avenida Paulista, 542/548, bairro Bela Vista" antes de chegar ao TTS.
As falas do agente em volta são ilustrativas: as chaves deste repositório são fictícias.

## Rodar

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
make verify                          # ruff + contratos de import + mypy estrito + 107 testes
cp .env.example .env                 # troque pelas suas chaves reais
python -m agente_voz.main console    # conversa pelo terminal
make evals                           # conversas reais avaliadas por LLM (gasta crédito)
```

## Destaques técnicos

- **Uma tool, contrato estreito.** Cada situação vira uma frase: sucesso, CEP inválido (sem
  rede), CEP inexistente, cidade sem agência, serviço fora do ar. Nenhuma exceção chega ao LLM.
- **Entrada falada de verdade.** O CEP é aceito com traço, pontos, espaços ou por extenso, e
  "meia" vale seis.
- **Honestidade embutida no texto.** Sempre "mais próximas pelo CEP", nunca uma distância, porque
  a base oficial não tem coordenadas.
- **Só agências que atendem o público.** Em São Paulo, 111 das 239 agências da base são de
  segmento (corporate, alta renda, empresas) e são descartadas antes do ranking.
- **Fronteiras verificadas.** Quatro contratos do `import-linter`: o domínio não importa
  `httpx`/`livekit`, e o agente não conhece os adaptadores.
- **Config que falha cedo.** Pydantic com `extra="forbid"` e provedores restritos.
- **Testes sem rede e sem chave.** `httpx.MockTransport` com fixtures reduzidas de respostas
  reais, e fakes das portas. As evals de conversa ficam separadas e marcadas.

Arquitetura, diagrama de sequência e decisões em [`docs/arquitetura.md`](docs/arquitetura.md).

## Como este projeto foi construído

Ele parte de um agente de voz profissional mais antigo (privado), em que o uso de IA no
desenvolvimento era raso: um `AGENTS.md` genérico e instruções para o Copilot. Esta versão é muito
mais simples no produto e muito mais completa no processo.

| Artefato | Onde | O que mostra |
|---|---|---|
| Instruções para agentes | [`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md) | Princípios invioláveis, arquitetura e **armadilhas descobertas nas APIs reais** (o `%20` da Olinda), escritos antes do código. |
| Skills | [`.claude/skills/`](.claude/skills/) | `voice-prompting` (escrever para ser ouvido), `livekit-agents` ("confira a assinatura instalada, não a memória"), `new-tool` (contrato de retorno), `testing`, `review`. |
| Guard-rails | [`pyproject.toml`](pyproject.toml), [`.claude/settings.json`](.claude/settings.json) | Contratos de import provados com violação proposital; o agente tem os comandos de verificação liberados e `git push`, `console` e `evals` (que gastam crédito real) negados. |
| Spec e plano | [`docs/specs/`](docs/specs/), [`docs/plans/`](docs/plans/) | Fluxo da conversa, contrato da tool, decisões com alternativas e **desvios registrados** (por que os testes montam os plugins, e não a sessão). |
| Revisão | [`docs/reviews/`](docs/reviews/) | 13 candidatos → 6 confirmados por teste antes da correção, 2 plausíveis, 5 descartados (dois deles **verificados na API real**). |
| Histórico | `git log` | Um commit por etapa, com coautoria da IA. |

Três achados da revisão que mostram o valor do processo:

- **R5**: com todos os testes verdes, as agências "mais próximas" da Avenida Paulista eram CIB
  ULTRA, LARGE CORPORATE e um escritório de wealth management, que não atendem o público. O
  problema só apareceu quando uma linha inventada da fixture foi trocada por dados reais.
- **R1**: o agente dizia "encontrei três agências em São Paulo" numa cidade com 239.
- **R4**: `make evals` com a chave real no `.env` pulava todas as evals em silêncio. "3 skipped"
  parecia normal.

O processo completo, com templates, está no
[ai-dev-playbook](https://github.com/pedroperesx/ai-dev-playbook). Outro projeto feito com o mesmo
processo: [fluxo-engine](https://github.com/pedroperesx/fluxo-engine).

## Próximos passos

- Detector de turno por modelo (LiveKit Inference).
- Geocodificar só as ~10 primeiras candidatas para um ranking por distância real.
- Medir latência até o primeiro áudio e ajustar o modelo do LLM pela config.

## Licença

[MIT](LICENSE). Dados: ViaCEP e Banco Central do Brasil (dados abertos).
