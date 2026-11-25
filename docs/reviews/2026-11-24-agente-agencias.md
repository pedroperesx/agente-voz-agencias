# Revisão — agente de agências por CEP (tarefas 1–7)

**Data:** 2026-11-24
**Escopo:** `dac1891..eaecf5e` — `src/` inteiro, instruções, configuração e testes.
**Método:** skill [`review`](../../.claude/skills/review/SKILL.md). Busca em 7 ângulos (A–G) → 13
candidatos → verificação por teste escrito **antes** da correção, ou por consulta às APIs reais →
6 confirmados, 2 plausíveis, 5 descartados.

Legenda: 🔴 crítico · 🟠 alto · 🟡 médio · 🔵 baixo

Regressões em [`tests/test_review_2026_11_24.py`](../../tests/test_review_2026_11_24.py): todos os
casos falhavam antes das correções (9 de R1–R4, 19 de R5–R6).

---

## Confirmados (todos corrigidos)

### 🟠 R1. O agente dizia "encontrei três agências" numa cidade com 239

**Ângulo:** D (honestidade) · **Arquivo:** `src/agente_voz/domain/speech.py`

A tool devolve só as N mais próximas. São Paulo tem 239 agências do Banco do Brasil na base, e a
frase começava com "Encontrei três agências do Banco do Brasil em São Paulo". Quem ouve entende
que a cidade tem três agências.

**Correção:** "Estas são as três agências do Banco do Brasil mais próximas pelo CEP …, em São
Paulo." (e a forma no singular). Os testes antigos que conferiam a frase anterior foram ajustados.

### 🟠 R2. CEP falado por extenso caía num laço de "CEP inválido"

**Ângulo:** A (entrada falada) · **Arquivo:** `src/agente_voz/domain/cep.py`

O Deepgram, com `numerals=False` (o padrão), transcreve "zero um três um um…" por extenso. Se o
LLM repassasse a transcrição para a tool, `normalize_cep` só via dígitos e respondia "CEP
inválido". O agente pedia para repetir, a pessoa repetia igual, e a conversa entrava em laço.

**Correção:** `normalize_cep` também aceita números por extenso, com e sem acento, inclusive
**"meia" = 6** (comum ao ditar números no Brasil). O limite de exatamente oito dígitos continua
sendo a barreira contra entradas sem sentido.

### 🔵 R3. Telefone com quatro dígitos ou menos saía embaralhado

**Ângulo:** C (fala) · **Arquivo:** `src/agente_voz/domain/speech.py`

`spoken_phone("11", "123")` produzia `"1 1, 1 2, 3"`. `spoken_phone("", "4003")` produzia
`", 4 0 0 3"`, com uma vírgula solta que o TTS lê como pausa estranha. A divisão "prefixo + quatro
últimos" assumia mais de quatro dígitos.

**Correção:** número curto é lido inteiro.

### 🟠 R4. `make evals` nunca rodava, mesmo com a chave real no `.env`

**Ângulo:** G (a verificação roda de verdade?) · **Arquivo:** `tests/evals/`

A condição de skip lia só o ambiente do processo, e nada carregava o `.env`. Com a chave real no
`.env`, como o README orienta, as três evals eram puladas, e o resultado "3 skipped" parecia
normal.

**Correção:** `tests/evals/gate.py` carrega o `.env` (sem sobrescrever o ambiente) e decide pela
chave. Mesmo padrão de lição do projeto irmão: confira **o que** a verificação executou, não só
se ela passou.

---

### 🔴 R5. As agências "mais próximas" não atendiam o público

**Ângulo:** D (honestidade) / G (testes) · **Arquivos:** `domain/branches.py`, `application/find_branches.py`

**Como apareceu:** a fixture do Banco Central tinha uma linha que eu mesmo montei ("PAULISTA"). Ao
trocá-la por linhas reais da API, as três agências "mais próximas" do CEP da Avenida Paulista eram
**CIB ULTRA 3064**, **LARGE CORPORATE 3070** e **ESCRITÓRIO WEALTH MANAGEMENT**: segmentos
corporate e de alta renda, que não atendem quem liga. Em São Paulo, 111 das 239 agências da base
são de segmento. Todos os testes passavam, porque a fixture inventada não tinha esse caso.

**Correção:** o caso de uso descarta agências de segmento antes do ranking.
`serves_general_public` reconhece as palavras de segmento levantadas nos nomes reais de São Paulo,
Campinas e Porto Alegre (ESTILO, EMPRESA, ESCR.EXC, CORP BANK, CIB, LARGE, WEALTH, CSA, GECEX,
SETOR PUBLICO…). É **heurística por nome**: a base não tem campo com o tipo de atendimento, e isso
está registrado no código. Resultado real: Trianon, Brigadeiro Luís Antônio e Avenida Paulista.

**Lição registrada na skill `testing`:** fixture reduzida de resposta real tem que ter **conteúdo**
real, não só formato real.

### 🟡 R6. Bairro abreviado na base quebrava a regra "mesmo bairro primeiro"

**Ângulo:** C (fala) / D · **Arquivos:** `domain/branches.py`, `domain/speech.py`

A base traz `B VISTA`, `VL MARIANA`, `JD PAULISTANO`, enquanto o ViaCEP traz "Bela Vista". A
comparação exata nunca casava, então agências do mesmo bairro perdiam prioridade. E o TTS lia
"bê Vista".

**Correção:** `same_neighborhood` compara palavra a palavra, aceitando abreviações de até 3 letras
que começam a palavra completa (`B`→Bela, `VL`→Vila, `JD`→Jardim). Na fala, quando é o mesmo
bairro, usa o nome completo e acentuado do ViaCEP.

## Plausíveis (registrados, não corrigidos)

- **P1. Proximidade por CEP pode errar** em cidades onde CEPs vizinhos numericamente ficam longe
  (CEP por logradouro em vias longas). Está declarado na fala ("mais próximas pelo CEP") e na
  spec. A correção real seria geocodificar só as ~10 primeiras candidatas, o que exige um serviço
  com chave.
- **P2. Duas consultas simultâneas da mesma cidade com o cache vazio** fazem duas requisições ao
  Banco Central. É inofensivo numa ligação (as chamadas de tool são sequenciais) e só pesa com
  muitas ligações ao mesmo tempo. Correção: um lock por município no cache.

## Descartados

- **Paginação da API Olinda cortando a lista:** sem filtro de município, a mesma consulta devolveu
  3.910 agências do BB, e com `$top=100000` São Paulo continuou com 239. Não há corte. Verificado
  na API real.
- **CNPJ-base `00000000` pegando outra instituição:** todas as linhas retornadas têm
  `NomeIf = "BANCO DO BRASIL S.A."`. Verificado na API real.
- **Injeção na expressão OData via código IBGE:** o adaptador só aceita 7 dígitos antes de montar
  a URL. Coberto em `test_adapters.py`.
- **CEP da pessoa vazando no log de falha:** o log leva só serviço e motivo. Coberto em
  `test_tool.py`.
- **Cliente HTTP fechado antes da ligação acabar:** o fechamento está em
  `ctx.add_shutdown_callback`, não num `async with` que terminaria logo após `session.start`.

## Estado após correções

`make verify` verde: ruff, formatação, 4 contratos do import-linter, mypy estrito e 107 testes.
Com `make evals`, as 3 evals ficam puladas com motivo explícito (chaves fictícias). A tool também
foi rodada de ponta a ponta nas APIs reais com três CEPs (Paulista, Paulista por extenso e Unicamp),
com resultados coerentes.
