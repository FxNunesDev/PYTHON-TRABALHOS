# Handoff — Numera OS (novo CashTrack) + fluxo OFX

> Documento de handoff da migração. Para o mapa atual do projeto, comece em
> `docs/INDICE_PROJETO.md`.
>
> **Domínio oficial confirmado:** `https://www.cashtrack.com.br`.
> O host antigo `os.numera.co` responde com redirect para o domínio atual; o
> código adota a origem canônica depois do login
> (`SessaoNumera._adotar_origem_canonica`).

## Contexto

O CashTrack migrou para o **Numera OS** (`https://www.cashtrack.com.br`), app **Laravel +
Inertia/Vue**, sem Livewire. Todos os seletores antigos
(`selectedLancamentos`, `salvarRecebimentoBatch`, TomSelect etc.) **nao valem mais**.

O fluxo OFX antigo (Selenium/Livewire) foi movido para
`_backup/legado_20261109/`. O fluxo atual vive em `src/numera/` e fala com a API
JSON autenticada por sessao.

## Arquitetura criada

| Arquivo | Papel |
| --- | --- |
| `src/numera/sessao_numera.py` | Conector: login e-mail/senha (perfil persistente Playwright), `_props`, CSRF, GET/POST/PUT, `listar_transacoes`, `settle`, `atualizar_transacao` |
| `src/numera/importar_ofx.py` | `preview` / `store` / `aguardar` / `importar` |
| `src/numera/classificador_numera.py` | Le pendentes do conciliador, aplica YAML e chama `conciliador/bulk-classify` |
| `src/numera/diagnostico.py` | `diagnostics/session_<ts>_ofx_numera/` (timeline.jsonl + summary.json) |
| `src/cashtrack/conciliar_ofx_numera.py` | CLI que orquestra tudo |

## Configuracao (.env — nunca versionar)

```env
NUMERA_URL=https://www.cashtrack.com.br
CASHTRACK_USUARIO=...
CASHTRACK_SENHA=...
CASHTRACK_PERFIL_PLAYWRIGHT=.perfis_playwright/cashtrack
NUMERA_HEADLESS=true
NUMERA_BANCO_ID=            # ou use --banco "SICOOB WAGNER"
CASH_RULES_YAML=C:\...\Regras\regras_auto.yaml
CASH_RULES_APRENDIDAS_YAML=C:\...\Regras\regras_aprendidas_auto.yaml
```

`CASH_EMAIL`/`CASH_SENHA` continuam aceitos como fallback.

## Rotas confirmadas (Ziggy embutido na pagina `/login`)

| Nome | Metodo | URI |
| --- | --- | --- |
| `transactions.import.ofx.preview` | POST | `/transactions/import/ofx/preview` |
| `transactions.import.ofx.store` | POST | `/transactions/import/ofx` |
| `transactions.import.ofx.status` | GET | `/transactions/import/ofx/{batch}/status` |
| `conciliador` | GET | `/conciliador` |
| `conciliador.bulk-classify` | POST | `/conciliador/bulk-classify` |
| `conciliador.bulk-resolve` | POST | `/conciliador/bulk-resolve` |
| `conciliador.baixar` | POST | `/conciliador/baixar` |
| `conciliador.confirm-suggestions` | POST | `/conciliador/confirm-suggestions` |
| `conciliador.recognition-status` | GET | `/conciliador/recognition-status` |
| `transactions.index` | GET | `/transactions` |
| `transactions.edit-data` | GET | `/transactions/{transaction}/edit-data` |
| `transactions.update` | PUT | `/transactions/{transaction}` |
| `transactions.classify` | POST | `/transactions/{transaction}/classify` |
| `transactions.desfazer-conciliacao` | POST | `/transactions/desfazer-conciliacao` (`{transaction_ids:[...]}` devolve para "A conciliar") |

## OFX (`OfxImportModal-CwaMtAsI.js`)

Multipart:

| Campo | Obrigatorio | Observacao |
| --- | --- | --- |
| `bank_account_id` | sim | id da conta |
| `ofx_file` | sim | arquivo |
| `allow_duplicates` = `1` | nao | subir mesmo com duplicados |
| `trazer_tirados_de_vez` = `1` | nao | retomar o que foi "tirado de vez" |

Respostas (corpo direto, nao envelopado — mas o conector aceita `{data:{...}}`):

- **preview** → `{status:'ok'|'empty', total, new_count, duplicate_count,
  ignored_metadata_count, tirados_de_vez_count, existing_in[], caixa{entradas,
  saidas,diferenca_cents}, bank_mismatch, detected_bank, before_anchor,
  anchor_date, period{from,to}}`
- **store** → `{batch_id}`
- **status** → `{status:'done'|'failed', imported_count, ignored_count,
  tirados_de_vez_count, caixa, first_tx_date, last_tx_date, error?}`

Seguranca: `importar()` nao sobe nada quando `new_count == 0` e
`--permitir-duplicados` nao foi passado.

## Classificacao (`TransactionFormModal-C97CEZf1.js`)

`POST /conciliador/bulk-classify` (JSON):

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

Cards do conciliador: `todos`, `agrupados`, `conhecidos`, `nao_conhecidos`,
`a_pagar`, `a_receber`, `checagem`. O card **`todos`** lista o que veio do extrato
e ainda nao foi classificado.

Linhas (`todos.rows[]`) tem: `id`, `source_table` (`tx`/`card`), `v` (valor em
centavos, negativo = saida), `desc`, `meta`, `pgto`, `tab`, `document_number`.

## Correcao do texto (description)

O texto visivel na tela (coluna DETALHES) e o campo **`description`** — o input
"Observacoes" da tela de edicao grava nele (`TransactionFormModal`:
`onUpdate:modelValue => B.description`). O import cria o lancamento com o texto
bruto do extrato e a correcao e feita depois:

```
GET /transactions/{id}/edit-data   (Accept: application/json)  -> form completo
PUT /transactions/{id}             com description = texto limpo
```

Se o OFX for importado **ja tratado** (padrao da CLI), o texto chega limpo e
normalmente nao ha o que corrigir. A etapa `--corrigir-texto` existe para
extratos que ja subiram sujos; ela usa `limpar_texto_movimentacao`
(`src/numera/corrigir_texto.py`), que remove marcadores concatenados como
`PIX EMITIDO OUTRA IF`, `DEB.TRANSF.CONTAS DIF.TIT.INTERCREDIS`, documentos e
sufixos `- PIX`.

Mapeamento YAML → Numera (`classificador_numera.mapear_regra`):

| Regra antiga | Campo Numera |
| --- | --- |
| `categoria_id` | `category_id` |
| `tipo_id` / `tipo_gasto_id` | `dre_group_id` |
| `fornecedor_id` | `contact_id` |
| `forma_pagamento` | `payment_method_id` |
| `centro_id` | `cost_center_id` |

As chaves novas tambem sao aceitas direto no `set` da regra.

## Como executar

```powershell
# diagnostico (nao altera nada)
python -m src.cashtrack.conciliar_ofx_numera --somente-diagnostico --mostrar-navegador

# previa do OFX + plano de classificacao (nao grava)
python -m src.cashtrack.conciliar_ofx_numera --dry-run

# executa (importa tratado + classifica)
python -m src.cashtrack.conciliar_ofx_numera --aplicar

# corrige o texto de lancamentos ja subidos (periodo YYYY-MM ou range:...)
python -m src.cashtrack.conciliar_ofx_numera --pular-importacao --sem-classificar ^
    --corrigir-texto --periodo "range:2026-09-16:2026-09-16"
```

## Politica de classificacao

- **So classificar quando houver regra YAML.** Linha sem regra fica **pendente**
  ("A conciliar") para o operador.
- Nao inferir classificacao por semelhanca/historico e aplicar direto: pode
  gerar erro. Se for para usar historico, gerar/atualizar a **regra YAML** primeiro.
- `POST /transactions/desfazer-conciliacao` com `{transaction_ids:[...]}` devolve
  a(s) linha(s) para "A conciliar" (usar para reverter aplicacao indevida).

## Gotchas

1. Login e simples (e-mail/senha, sem 2FA); a sessao persiste no perfil.
2. CSRF: `X-XSRF-TOKEN` = cookie `XSRF-TOKEN` (url-decoded).
3. Escrita: use `max_redirects=0`; sucesso = 200/201/204/302. Seguir o 302 da 405.
4. `settle` nao aceita historico: gravar depois via `PUT /transactions/{id}`.
5. IDs de categorias/contatos/centros mudaram na migracao — as regras antigas
   provavelmente apontam para IDs legados e precisam ser atualizadas.
6. Nunca reprocessar baixa apos request financeiro (idempotencia).

## Pendencias

- Validar o card certo do conciliador por tipo de conta (despesa x receita).
- Confirmar se `bulk-classify` aceita campos nulos como no modal.
- Atualizar IDs das regras YAML para os IDs do Numera.
- `bulk-classify` nao envia `entry_type` ("Tipo de lancamento": Gastos x Especial);
  transferencias (`Especial`) exigem tratamento proprio.
- "Tipo do gasto" no novo app = `dre_group_id` (Imposto/Venda/Estrutura/Pessoal/
  Financeiro); a nomenclatura `tipo_id` das regras antigas precisa ser revisada.
- Aprendizado automatico de regras (Read/Write do `regras_aprendidas_auto.yaml`).
