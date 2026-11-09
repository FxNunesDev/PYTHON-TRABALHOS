# SKILL — Classificação por YAML no Cashtrack

## Objetivo
Aplicar regras YAML de forma confiável com base nos detalhes tratados, sem forçar
classificação quando não há regra confiável.

## Como o matching funciona

1. A descrição da linha é **limpa** (`limpar_descricao_para_exibicao`):
   - remove prefixos bancários ("PAGAMENTO PIX EMITIDO...");
   - remove sufixos como "- PIX";
   - remove documentos (CPF/CNPJ/chaves Pix);
   - normaliza para MAIÚSCULO e sem acento.
2. Os tokens da regra (`when_all`) são normalizados da mesma forma.
3. A regra só casa se **todos** os tokens aparecerem no texto limpo.
4. Vence a regra com maior pontuação, nesta ordem de prioridade:
   - **quantidade de tokens específicos** (nome do fornecedor/pessoa, ex.: `AILTON`,
     `CIGANO`, `GT`, `CENTRO`) — token específico sempre vence token genérico;
   - número total de tokens (mais tokens = mais específica);
   - tokens de contexto (`exemplo_detalhes`/`description`) presentes no texto;
   - número de usos `stats.n` como desempate final.

### Tokens genéricos x específicos
- **Genéricos** (não identificam fornecedor): `PECAS`, `PRODUTO(S)`, `MATERIAL`,
  `LAVA`, `JATO`, `CARTAO`, `MERCADO`, `LIVRE`, `STG`, `CD`, `ABASTECIMENTO`,
  `SERVICO(S)`, `DIARIA(S)`, `RETIRADA`, etc. — lista em `TOKENS_GENERICOS`.
- **Específicos**: nomes de fornecedor/pessoa (`AILTON`, `CIGANO`, `GT`, `CENTRO`,
  `OESTE`, `WERLEY`...) e demais termos que não estão na lista genérica.
- Uma regra feita só de tokens genéricos (ex.: `[PECAS]`, `[PRODUTO, LAVA, JATO]`)
  **nunca** vence uma regra ancorada em nome. Por isso `AILTON PRODUTOS LAVA JATO`
  vai para Ailton, e `CIGANO ... PECAS` vai para Cigano.

### Casamento de token (evita falsos positivos)
- O token da regra casa de forma **exata** no texto (sem substring), com
  normalização leve de plural (`DUCHA` casa `DUCHAS`, `PRODUTO` casa `PRODUTOS`).
- Tokens de 4+ letras também casam por **substring** para cobrir abreviações
  (`SERV` casa `SERVICO`, `PARC` casa `PARCIAL`).
- Tokens curtos (ex.: `GT`) **não** casam por substring — assim `GT` não casa em `STG`.
- Tokens puramente numéricos são ignorados no `when_all`.

### Regras de token para `when_all`
- maiúsculos, sem acento;
- 3 ou mais letras (nomes de fornecedor podem ter 2, ex.: `GT`, `GK`);
- presentes na descrição limpa;
- não usar stopwords: `PIX`, `PAGTO`, `ADIANTAMENTO`, `SEMANAL`, `PARC`, `TRANSF`,
  `PAGAMENTO`, `RECEBIMENTO`, `CONTA`, `BANCO`, `CHAVE`, `CNPJ`, `CPF`, `LTDA` etc.
- não usar números puros nem CNPJ inteiro.
- **padrão de peças:** use `[NOME, PECAS]` ou `[PECAS, NOME]` (ex.: `GT` + `PECAS`,
  `CENTRO` + `OESTE` + `PECAS`), nunca `[PECAS]` sozinho.


## Regras do processo
- trabalhar com texto limpo e normalizado;
- priorizar tokens relevantes (nome do fornecedor > contexto genérico);
- categoria depende do tipo: regra com `categoria_id` sem `tipo_id` é rejeitada;
- se não houver regra confiável, **não forçar** classificação;
- receitas devem ser puladas;
- transferências entre contas devem receber tratamento próprio (não virar gasto).

## Boas práticas
- registrar a regra aplicada (em `audit.jsonl` e `timeline.jsonl`);
- registrar quando nenhuma regra foi encontrada;
- evitar falsas classificações por token genérico;
- preferir segurança à agressividade.

## Onde as regras vivem
- `Regras/regras_auto.yaml` — base principal (`CASH_RULES_YAML`);
- `Regras/regras_aprendidas_auto.yaml` — regras aprendidas (`CASH_RULES_APRENDIDAS_YAML`);
- `Regras/regras_manual.yaml` — **não é carregado**, não usar.

> Para inserir regra nova, veja `SKILL_insercao_regra_cashtrack.md`.
