# Agente de voz — agências próximas pelo CEP — design

**Data:** 2026-11-24
**Status:** aprovado

## Objetivo

Uma pessoa fala com o agente, informa o CEP e ouve as até 3 agências do Banco do Brasil mais
próximas, com nome, endereço e telefone, podendo pedir para repetir ou consultar outro CEP.

**Critério de sucesso:** com as APIs simuladas, a tool devolve o texto falado correto para CEP
válido, CEP inválido, CEP inexistente, cidade sem agência e API fora do ar; a configuração carrega
os modelos do YAML; `make verify` verde. Testes de comportamento do agente com LLM existem e rodam
quando houver chave (ficam pulados sem chave).

## Fora de escopo

- Telefonia (SIP, discador), transferência de chamada, gravação, painel.
- Vários agentes, troca de modelo em tempo de execução, fallback entre provedores.
- Geolocalização real (rota, distância em metros). Ver "Proximidade".
- Qualquer operação bancária ou dado de cliente. O agente **não representa** o Banco do Brasil.
- Rodar de fato: as chaves do `.env.example` são fictícias.

## Contexto

O projeto de referência (privado) é uma plataforma com vários agentes, fábricas de provedores,
integrações internas e modos de pipeline. Este projeto mantém só a espinha: **um agente, um
pipeline, uma tool**, e investe no que o original tinha pouco — instruções para agentes de
código, skills, spec/plano/revisão e fronteiras verificadas.

## Fluxo da conversa

1. Saudação curta: quem é (assistente que consulta dados públicos) e o que faz. Pede o CEP.
2. A pessoa fala o CEP (oito dígitos, às vezes com pausas ou "traço"). O LLM junta os dígitos e
   chama a tool.
3. Se a tool disser que o CEP é inválido: pede de novo, dígito a dígito.
4. Antes de chamar a tool com CEP ouvido com ruído, confirma repetindo os dígitos.
5. Lê no máximo 3 agências, uma por vez: nome, endereço, telefone. Oferece repetir ou outro CEP.
6. Encerra cordialmente quando a pessoa agradece ou se despede.

## Tool `buscar_agencias_por_cep(cep: str)`

1. Normaliza: mantém só dígitos; exige exatamente 8 → senão "CEP inválido" (sem rede).
2. ViaCEP: `GET https://viacep.com.br/ws/{cep}/json/` → `localidade`, `uf`, `bairro`, `ibge`.
   `{"erro": true}` → "CEP não encontrado".
3. Banco Central: `Informes_Agencias/versao/v1/odata/Agencias` com
   `$filter=CnpjBase eq '00000000' and MunicipioIbge eq '{ibge}'` e `$select` dos campos usados.
   Cache em memória por município (TTL 6 h) — a base é atualizada diariamente.
4. Ranking (puro) e formatação para fala (pura) → texto devolvido ao LLM.

Erros de rede/timeout/5xx em qualquer API → "não consegui consultar agora, tente em instantes".
Timeout por requisição: 5 s (a pessoa está esperando em silêncio).

## Proximidade

**Decisão:** ordenar por (1) mesmo bairro do CEP informado, (2) menor `|CEP agência − CEP pessoa|`,
dentro do mesmo município. CEPs são atribuídos por região e numericamente próximos tendem a ser
geograficamente próximos, mas não sempre — por isso o agente fala "mais próximas pelo CEP".

**Alternativa descartada:** geocodificar CEPs para coordenadas — exigiria um terceiro serviço
(com chave e cota) e uma chamada por agência (São Paulo tem ~240). Desproporcional para a demo.

## Configuração

`config/agent.yaml` define os modelos (STT, LLM, TTS), idioma, voz, o arquivo de instruções e os
limites (máximo de agências, timeouts). **Decisão:** modelos só na configuração, validada com
Pydantic na inicialização — um nome de provedor errado falha ao subir, não no meio da chamada.

LLM: `claude-opus-5-5` (padrão recomendado). Voz é sensível a latência: trocar por um modelo
menor é uma linha no YAML, decisão de produto registrada na seção "Riscos".

## Riscos e próximos passos

- Latência do LLM em conversa por voz: medir tempo até o primeiro token; avaliar modelo menor ou
  esforço mais baixo via config.
- Ranking por CEP pode errar em cidades com CEP por logradouro muito espalhado: próximo passo seria
  geocodificar só as 10 primeiras candidatas.
- Dependência de duas APIs públicas sem SLA: cache e mensagens de falha já previstos.
