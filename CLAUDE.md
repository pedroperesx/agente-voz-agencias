@AGENTS.md

## Específico do Claude Code

- Skills em `.claude/skills/` carregam sob demanda: `voice-prompting` antes de mexer em
  `agent/instructions.md` ou em qualquer texto que vira fala; `livekit-agents` antes de mexer em
  `agent/` ou `main.py`; `new-tool` antes de criar ou alterar uma tool; `testing` ao escrever
  testes; `review` antes de fechar uma tarefa.
- `.claude/settings.json` libera os comandos de verificação sem pedir permissão — rode `make verify`
  sempre antes de dizer que algo está pronto, e confira na saída que os testes realmente rodaram
  (contagem de testes), não só o código de saída.
- Ao terminar uma tarefa do plano, marque o checkbox correspondente em `docs/plans/`.
