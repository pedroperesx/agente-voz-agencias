---
name: review
description: Revisão em múltiplos ângulos com verificação de cada achado por teste, gerando relatório em docs/reviews/. Use ao terminar uma tarefa ou feature, antes de abrir PR, ou quando o usuário pedir "revise".
---

# Revisão em ângulos + verificação

Separe **busca** (muitos ângulos, sem filtro) de **verificação** (cada achado provado por teste
antes da correção, ou descartado com justificativa).

## Ângulos deste projeto

| Ângulo | Pergunta |
|---|---|
| A. Entrada falada | CEP com espaços, "traço", 7 ou 9 dígitos, por extenso? Chega algo inválido à rede? |
| B. APIs externas | Encoding da query (Olinda exige `%20`), status ≠ 200, JSON inválido, lixo após o JSON, timeout? |
| C. Fala | Algum retorno da tool tem markdown, JSON, abreviação ou número que o TTS lê mal? |
| D. Honestidade | O agente pode afirmar distância, representar o banco ou inventar agência/telefone? |
| E. Latência | Alguma chamada sem timeout? Cache funcionando? Consulta repetida por município? |
| F. Configuração | Modelo/provedor inválido falha na subida? Algum segredo pode ir para log ou YAML? |
| G. Testes | A verificação roda de verdade (contagem)? Algum ramo sem teste? |

## Relatório

`docs/reviews/AAAA-MM-DD-<escopo>.md`: escopo (commits), método e números, achados por
severidade (🔴 🟠 🟡 🔵) com cenário concreto, correção e teste de regressão; plausíveis e
descartados com uma linha cada. Corrija os confirmados e rode `make verify`.
