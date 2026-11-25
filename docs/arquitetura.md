# Arquitetura

## Uma ligação, do áudio à resposta

```mermaid
sequenceDiagram
  actor P as Pessoa
  participant S as AgentSession (LiveKit)
  participant L as Claude
  participant T as Tool buscar_agencias_por_cep
  participant V as ViaCEP
  participant B as Banco Central (Olinda)

  P->>S: "meu CEP é zero um três um um..."
  S->>S: Deepgram (fala → texto)
  S->>L: transcrição + instruções
  L-->>S: "Um instante, vou consultar."
  L->>T: cep="01311000"
  T->>T: normalize_cep (sem rede se inválido)
  T->>V: GET /ws/01311000/json/
  V-->>T: localidade + código IBGE
  T->>B: agências BB no município (cache 6 h)
  B-->>T: 239 agências
  T->>T: descarta segmento (128 restam) + ranking por CEP + texto para fala
  T-->>L: "Estas são as três agências... mais próximas pelo CEP..."
  L-->>S: resposta
  S->>P: Cartesia (texto → fala)
```

## Camadas

| Camada | Pode importar | Não pode | Por quê |
|---|---|---|---|
| `domain/` | stdlib | `httpx`, `livekit`, `yaml`, `infrastructure`, `config` | Regras puras e testáveis: CEP, ranking, fala. |
| `infrastructure/` | `domain`, `httpx` | `application`, `agent`, `main`, `livekit` | Implementa portas; não sabe quem a usa. |
| `application/` | `domain` | `infrastructure`, `httpx` | Orquestra portas, sem implementação concreta. |
| `agent/` | `application`, `domain`, `livekit` | `infrastructure`, `httpx` | Conversa e a tool; recebe o caso de uso pronto. |
| `main.py` | tudo | — | Composition root: config → plugins → adaptadores → agente. |

Os contratos estão em `pyproject.toml` (`[tool.importlinter]`), e `make verify` falha se algum for
violado. Eles foram testados com uma violação proposital antes do primeiro commit de código.

## Decisões

| Decisão | Alternativa descartada | Motivo |
|---|---|---|
| Pipeline STT → LLM → TTS | Modelo de voz para voz (realtime) | Controle de cada etapa e modelos trocáveis por config; espelha o projeto de referência. |
| Uma tool que devolve **frase pronta** | Tool que devolve JSON para o LLM formatar | O LLM tende a ler campos crus; texto para voz é regra de domínio testável. |
| Falhas da tool como **orientação ao LLM** | Exceções | Exceção vira silêncio ou erro genérico na ligação. |
| Filtrar agências de segmento pelo nome | Mostrar todas | A base não diz o tipo de atendimento; sem filtro, o "mais próximo" da Paulista era um escritório corporate (revisão R5). |
| Proximidade por CEP (bairro → distância numérica) | Geocodificação | A base oficial não tem coordenadas; geocodificar exigiria outro serviço com chave. |
| ViaCEP | API dos Correios | A dos Correios exige contrato e credenciais. O ViaCEP devolve o código IBGE que liga às agências. |
| Query OData montada à mão | `params=` do httpx | A Olinda recusa `+` como espaço (ver `AGENTS.md`, armadilhas). |
| Config validada com `extra="forbid"` | Dicionário livre | Erro de digitação no YAML falha na subida, não no meio da ligação. |
| Testes montam plugins, não a `AgentSession` | Montar a sessão | A sessão "aquece" o LLM com uma chamada de rede ao ser criada. |

## Limites conhecidos

- Sem detector de turno por modelo: VAD (Silero) + endpointing do STT. O detector do LiveKit
  Inference é o próximo passo.
- Ranking por CEP é aproximado (P1 na [revisão](reviews/2026-11-24-agente-agencias.md)).
- Filtro de segmento é heurística por nome: uma agência de segmento com nome novo passaria.
- Evals de conversa escritas, mas não executadas neste repositório (chaves fictícias).
