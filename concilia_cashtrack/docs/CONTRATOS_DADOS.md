# Contratos de dados

## 1. OFX

- Entrada bruta: `01_EntradaOFX/ofx/**/*.ofx` (recursivo; vence o maior `mtime`).
- Tratado: `01_EntradaOFX/ofx_tratado/<nome>_tratado.ofx`.
- O tratamento mexe **somente** em `<NAME>` e `<MEMO>`; a estrutura OFX é mantida.
- Encodings tentados na leitura: `utf-8`, `latin-1`, `cp1252`.
- Saída sempre em UTF-8.

Limpezas aplicadas (ordem em `tratar_descricao_ofx`):
1. transferência entre contas → `TRANSF ...` humano;
2. `Pagamento Pix <documento> <texto>` → `<texto>`;
3. `PIX EMITIDO OUTRA IF ...` → texto final;
4. `DEB. TIT.COMPE EFETIVADO ...` → texto final;
5. fallback conservador (só normaliza espaços/bordas).
6. aliases de fornecedor (`LINQTELECOM ...` → `INTERNET ...`).

Recebimentos (`RECEBIMENTO PIX`) só recebem limpeza leve.

## 2. Regra YAML

Arquivo:

```yaml
rules:
  - id: R001
    when_all:
      - FORNECEDOR
      - MANUTENCAO
    set:
      tipo_id: "1"
      categoria_id: "130950"
      fornecedor_id: "15338"
      centro_id: "1626"
      forma_pagamento: "1"
    stats:
      n: 75
    exemplo_detalhes: FORNECEDOR MANUTENCAO - PIX
meta:
  # ...
```

### Campos aceitos

| Campo | Obrigatório | Papel |
| --- | --- | --- |
| `id` | sim (único) | identificação e auditoria |
| `when_all` | sim | tokens que precisam estar no texto limpo |
| `set.tipo_id` / `tipo_gasto_id` | sim | grupo DRE no Numera |
| `set.categoria_id` | sim | categoria |
| `set.fornecedor_id` | sim | contato |
| `set.centro_id` | sim | centro de custo |
| `set.forma_pagamento` | sim | forma de pagamento |
| `stats.n` | recomendado | desempate por uso |
| `exemplo_detalhes` | opcional | melhora desempate por contexto |
| `documentos` / `cnpjs` | opcional | casa por CNPJ/CPF |
| `permite_transferencia` | opcional | libera classificar transferência |
| `forma_pagamento_default` | opcional | fallback quando não infere |

### Nomenclatura nova também aceita

`category_id`, `dre_group_id`, `contact_id`, `payment_method_id`,
`cost_center_id`.

### Forma de pagamento (decisão vigente)

Se a regra não define `forma_pagamento`/`payment_method_id`, o classificador
infere pelo texto (`PIX` → 10, `BOLETO`/`BOL` → 11). Se não conseguir inferir,
usa **PIX (10)** como fallback. **Decisão do responsável:** manter esse
comportamento; revisar apenas se houver necessidade futura.

### Regras de token (`when_all`)

- maiúsculo, sem acento;
- 3+ letras em geral (nomes podem ter 2: `GT`, `GK`);
- presente na descrição **limpa**;
- não usar stopwords (`PIX`, `PAGAMENTO`, `PARC`, `TRANSF`, `CNPJ`...);
- não usar número puro nem CNPJ inteiro;
- token genérico isolado (`PECAS`) não deve virar regra;
- casamento exato + plural (`DUCHA`↔`DUCHAS`); 4+ letras também por prefixo;
- documento cadastrado tem prioridade máxima no score.

### Política de matching (oficial)

O fluxo usa três camadas, nesta ordem:

1. **Documento** (`match_regra_por_documento`): se a regra declara `documentos`/
   `cnpjs` e o CNPJ/CPF aparece na descrição, essa regra vence.
2. **Estrito** (`match_regra`): todos os tokens da regra precisam estar no texto.
   Score prioriza tokens específicos, depois quantidade de tokens, contexto e
   `stats.n`.
3. **Inteligente** (`match_regra_inteligente`): usado quando o estrito não casa.
   Aceita:
   - todos os tokens presentes **ou**
   - primeiro token presente + pelo menos 2 tokens + 50% da regra.

`--rigoroso` desliga a camada inteligente e exige o match estrito. Esse é o
padrão definido e deve ser mantido até nova decisão do responsável.

### Onde inserir regra manual

**Antes do bloco `meta:`**, nunca depois. Regra depois de `meta:` quebra o YAML e
o sistema carrega 0 regras em silêncio.

Arquivos carregados pelo fluxo ativo (ordem):
1. `CASH_RULES_YAML` (normalmente `Regras/regras_auto.yaml`);
2. `CASH_RULES_APRENDIDAS_YAML` (normalmente `Regras/regras_aprendidas_auto.yaml`);
3. `Regras/regras_aprendidas_numera.yaml`.

`Regras/regras_manual.yaml` está vazio e **não é carregado**.

## 3. De/para de IDs (legado → Numera)

| YAML antigo | Campo Numera | Símbolo no mapa |
| --- | --- | --- |
| `categoria_id` | `category_id` | `cat` |
| `tipo_id` / `tipo_gasto_id` | `dre_group_id` | `dre` |
| `fornecedor_id` | `contact_id` | `con` |
| `centro_id` | `cost_center_id` | `cen` |
| `forma_pagamento` | `payment_method_id` | `pm` |

- `Regras/mapa_numera.json` guarda o de/para votado.
- Se o ID já existir no catálogo, é usado direto.
- Se não existir e houver mapa, aplica o mapa.
- Sem mapa, usa o ID antigo como está (risco de 422).

## 4. Payloads da API

### Importação OFX (multipart)

`POST /transactions/import/ofx/preview`

| Campo | Obrigatório |
| --- | --- |
| `bank_account_id` | sim |
| `ofx_file` | sim |
| `allow_duplicates=1` | não |
| `trazer_tirados_de_vez=1` | não |

Resposta de prévia:
`{status, total, new_count, duplicate_count, ignored_metadata_count,
tirados_de_vez_count, existing_in[], caixa, bank_mismatch, detected_bank,
before_anchor, anchor_date, period{from,to}}`

`POST /transactions/import/ofx` → `{batch_id}`.
`GET /transactions/import/ofx/{batch}/status` →
`{status: done|failed, imported_count, ignored_count, tirados_de_vez_count,
caixa, first_tx_date, last_tx_date, error?}`.

### Classificação em lote

`POST /conciliador/bulk-classify`

```json
{
  "category_id": 135911,
  "dre_group_id": 123,
  "contact_id": 94780,
  "payment_method_id": 10,
  "cost_center_id": 6780,
  "transaction_ids": [1, 2, 3],
  "card_transaction_ids": [9],
  "append_note": "opcional"
}
```

### Casamento “a pagar”

`POST /conciliador/baixar`

```json
{"pairs": [{"ofx_ids": [123], "previstos": [{"id": 456, "close_remainder": false}]}]}
```

### Correção de descrição

- `GET /transactions/{id}/edit-data` (`Accept: application/json`)
- `PUT /transactions/{id}` com o formulário completo e `description` nova.
- Datas `date`/`paid_at` devem ir como `YYYY-MM-DD` (não ISO com hora).

## 5. Linhas do conciliador

`todos.rows[]` traz:

| Campo | Significado |
| --- | --- |
| `id` | id da transação |
| `source_table` | `tx` (extrato) ou `card` |
| `v` | valor em centavos; negativo = saída |
| `desc` | descrição |
| `meta` | conta/banco |
| `pgto` | data de pagamento |
| `tab` | aba/estado |
| `document_number` | documento |

## 6. CSVs de aprendizado (legado)

Produzidos por `_backup/legado_20261109/engine_regras/coletor_aprendizado.py`, usado apenas pelo fluxo
Selenium antigo. Separador `;`, encoding `utf-8-sig`, colunas em `COLUNAS_PADRAO`:

```text
data_processamento; origem; arquivo_ofx; txid; data_lancamento; valor; conta;
descricao_original; descricao_limpa; descricao_normalizada; nome_pix_extraido;
tokens_sugeridos; rule_id; tipo_id; categoria_id; fornecedor_id; centro_id;
forma_pagamento; teve_match; status; acao_usuario; observacao
```

Arquivos:
- `aprendizado/aprendizado_ofx.csv` — histórico geral;
- `aprendizado/fila_sem_regra.csv` — `status=sem_regra`;
- `aprendizado/fila_manual_confirmado.csv` — `status=manual_confirmado`.

## 7. Diagnóstico

`diagnostics/session_<YYYYMMDD_HHMMSS>_<nome>/`

| Arquivo | Formato | Conteúdo |
| --- | --- | --- |
| `execucao.txt` | texto | espelho do terminal, com timestamp |
| `timeline.jsonl` | JSONL | eventos técnicos |
| `audit.jsonl` | JSONL | decisões de regra e execução |
| `replay_cases.jsonl` | JSONL | casos para reproduzir |
| `summary.json` | JSON | resumo final |
| `*.json` | JSON | dumps auxiliares (`salvar_json`) |

O fluxo legado também gerava `artifacts/` com screenshot/HTML/contexto. O fluxo
ativo **não** cria `artifacts/`.
