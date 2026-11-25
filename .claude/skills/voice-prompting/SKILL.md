---
name: voice-prompting
description: Como escrever texto que vira fala — instruções do agente (src/agente_voz/agent/instructions.md), mensagens devolvidas pela tool e qualquer string em domain/speech.py. Use sempre que mexer nesses arquivos, ao ajustar o tom do agente, ou quando o usuário disser que o agente "fala estranho", "fala demais" ou "lê errado".
---

# Escrever para ser ouvido

Texto de tela e texto de voz falham de jeitos diferentes. O que funciona num chat (listas,
negrito, tabelas, parágrafos longos) vira ruído ou silêncio constrangedor na voz.

## Regras para as instruções do agente

1. **Frases curtas, uma ideia por frase.** A pessoa não consegue "voltar e reler".
2. **Sem markdown, emoji ou símbolos** na fala. Diga isso explicitamente nas instruções: o LLM
   escreve markdown por hábito, e o TTS lê "asterisco" ou engole o trecho.
3. **No máximo uma pergunta por turno**, sempre no fim da fala.
4. **Listas faladas:** anuncie a quantidade ("Encontrei três agências.") e leia um item por vez,
   oferecendo continuar. Nunca despeje todos de uma vez.
5. **Números:** CEP e telefone dígito a dígito, em grupos ("zero um três, onze, zero zero zero").
   Números de endereço por extenso só se curtos. Datas por extenso.
6. **Confirmação antes de agir em dado ouvido com ruído:** repita o CEP antes de consultar.
7. **Identidade e limites** no topo das instruções: quem o agente é, o que **não** faz, e o que
   dizer quando pedem algo fora do escopo (uma frase, sem sermão).
8. **Escreva as instruções no idioma da conversa** (pt-BR). Exemplos de fala em pt-BR natural,
   sem estrangeirismos que o TTS pronuncie mal.

## Regras para mensagens da tool

- A tool devolve **frases prontas**, não JSON: o LLM tende a ler campos crus em voz alta.
- Comece pelo resultado ("Encontrei duas agências em Campinas."), depois os itens.
- Mensagens de falha dizem **o que a pessoa pode fazer** ("Pode repetir o CEP, dígito por dígito?").
- Endereços da base vêm abreviados e em maiúsculas: sempre passe por `domain/speech.py`
  (expande `R.` → Rua, `AV.` → Avenida, ajusta caixa).

## Como verificar

- Leia o texto em voz alta. Se você tropeça, o TTS também tropeça.
- Testes de `domain/speech.py` cobrem cada abreviação expandida.
- Testes de comportamento (`tests/evals/`, com chave) checam: uma pergunta por turno, sem
  markdown, CEP confirmado antes da consulta, recusa educada fora do escopo.
