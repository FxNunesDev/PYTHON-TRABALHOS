# Fluxos operacionais

Todos os fluxos ativos partem de um CLI em `src/cashtrack/conciliar_ofx_numera.py`.
As flags variam por entrada (`rpa/playwright_cashtrack.py` e
`rpa/playwright_cashtrack_nero.py`).

## 1. Fluxo principal (SICOOB WAGNER / OFX)

Entrada: `python rpa/playwright_cashtrack.py [flags]`

Como o wrapper injeta flags:

| Situação | Flags adicionadas |
| --- | --- |
| Nenhuma flag de ação | `--aplicar` |
| Sem `--corrigir-texto` | `--corrigir-texto` |

Cadeia:

```text
main()
 └─ executar(args)
     ├─ Diagnostico(nome="ofx_numera")
     ├─ classificador.carregar_regras([...])
     ├─ SessaoNumera(...).abrir()
     ├─ migrar_regras.catalogo_do_numera(sessao)
     ├─ migrar_regras.carregar_mapa(Regras/mapa_numera.json)
     ├─ [se --construir-mapa] construir_mapa + salvar_mapa
     ├─ [se --somente-diagnostico] listar_bancos + listar_pendentes → fim
     ├─ resolver_banco()
     ├─ [se não --pular-importacao]
     │    ├─ _preparar_ofx()  (tratador_ofx.tratar_arquivo_ofx)
     │    └─ importar_ofx.importar() ou preview()
     ├─ [se não --sem-a-pagar]
     │    ├─ a_pagar.listar_propostas()
     │    └─ [se --aplicar e não dry-run] a_pagar.aplicar()
     ├─ [se não --sem-retirada-socios]
     │    ├─ listar_pendentes()
     │    ├─ calendario.fim_de_semana_antes()
     │    └─ fim_de_semana.selecionar_candidatos() + PUT description
     ├─ [se não --sem-classificar]
     │    └─ classificador.classificar()
     ├─ [se --corrigir-texto]
     │    └─ corrigir_texto.corrigir_periodo()
     └─ diag.salvar_summary() + auditoria fim_execucao
```

### 1.1 Leitura de pendentes

`classificador.listar_pendentes`:
1. tenta `/conciliador?card=<card>&page=<n>&per_page=<n>&banks=<id>`;
2. extrai o estado Inertia e procura o card/`rows`;
3. se o conciliador falhar (ex.: HTTP 500), cai para `/transactions` por período,
   considerando pendente o que tem `import_source` de OFX, sem categoria e
   `classification_state == pending`;
4. remove receitas (`e_receita`).

### 1.2 Planejamento da classificação

Para cada linha:

```text
normalizar_item()
  ├─ e_transferencia?
  ├─ alias de CNPJ? (ALIASES_DOCUMENTO_MATCH)
  ├─ texto_match = alias ou limpar_texto_movimentacao(desc)
  ├─ match_regra_por_documento(desc, regras)   # documento explícito
  ├─ match_regra(texto_match, regras)          # estrito
  ├─ match_regra_inteligente(texto_match)      # se não rigoroso
  ├─ sem regra → transferencias[] ou sem_regra[]
  └─ com regra → mapear_regra() → validar campos
```

Regras de bloqueio:
- `is_transfer` sem `permite_transferencia` → `transferencias[]`;
- `category_id` ausente → `invalidas[]`;
- campo inexistente no catálogo → `invalidas[]`.

### 1.3 Aplicação

Agrupa por `rule_id` e envia:

```json
POST /conciliador/bulk-classify
{
  "category_id": 0,
  "dre_group_id": 0,
  "contact_id": 0,
  "payment_method_id": 0,
  "cost_center_id": 0,
  "transaction_ids": [],
  "card_transaction_ids": []
}
```

Falha em um grupo não interrompe os demais; a linha permanece pendente.

### 1.4 Casamento “a pagar”

1. `a_pagar.listar_propostas` lê `/conciliador?card=a_pagar&period=YYYY-MM`.
2. `escolher_candidato` exige `delta ≈ 0` **e** interseção de tokens
   específicos entre extrato e título; empate é rejeitado.
3. `a_pagar.aplicar` envia `POST /conciliador/baixar` com `pairs`.
4. Os `tx_id` casados são excluídos da classificação posterior (`excluir_ids`).

### 1.5 Retirada de sócios (fim de semana)

Condição: lote ancorado em dia útil imediatamente após fim de semana/feriado.

1. `calendario.tem_fim_de_semana_antes(dia_lote)`.
2. Entre os `sem_regra` do plano, seleciona os “sem dados”
   (`fim_de_semana.e_sem_dados`).
3. Somente `source_table == "tx"`.
4. Renomeia a descrição para `RETIRADA SOCIOS` via
   `GET edit-data` + `PUT /transactions/{id}`.
5. Isso permite a regra `R113` classificar na etapa seguinte.

### 1.6 Correção de texto

Padrão ligada pelo wrapper. Lê transações do período (`--periodo`, default mês
atual), planeja descrições com lixo bancário e, se não for dry-run:
`GET /transactions/{id}/edit-data` → `PUT /transactions/{id}` → reaplica
classificação original via `bulk-classify` quando necessário.

> Como o wrapper sempre adiciona `--corrigir-texto`, toda execução também roda
> essa varredura do mês atual. Use `--periodo` para mirar outro intervalo.

## 2. Fluxo SICOOB NERO (OpenFinance)

Entrada: `python rpa/playwright_cashtrack_nero.py [flags]`

Flags fixas:

```text
--banco-id 3457
--pular-importacao
--sem-a-pagar
--corrigir-texto
```

Diferenças:
- o extrato já chega ao conciliador pelo OpenFinance; **nunca importa OFX**;
- não mexe no card `a_pagar`;
- a data do lote, quando `--dia-lote` não é informado, vem dos pendentes do
  conciliador;
- o restante (classificação, retirada de sócios, correção) é igual ao fluxo
  principal.

## 3. Fluxos de diagnóstico e simulação

| Comando | Efeito |
| --- | --- |
| `--somente-diagnostico` | login, lista bancos e pendentes; não altera nada |
| `--dry-run` | prévia do OFX + plano de classificação; não grava |
| `--sem-classificar` | importa (ou não) sem classificar |
| `--pular-importacao` | usa o que já está no conciliador |
| `--sem-a-pagar` | não casa títulos previstos |
| `--sem-retirada-socios` | não trata “sem dados” como retirada |
| `--nao-tratar` | importa o OFX bruto, sem limpar descrições |

## 4. Construção do mapa de IDs (migração)

```powershell
python -m src.cashtrack.conciliar_ofx_numera --construir-mapa --periodos 2026-09 2026-08
```

1. Lê transações já classificadas por período.
2. Casa a descrição com as regras YAML antigas.
3. Vota o de/para de cada campo (`cat`, `con`, `cen`, `pm`, `dre`).
4. Salva `Regras/mapa_numera.json` (ignorado pelo Git).

Sem mapa, `resolver_set` usa o ID antigo como está — pode gerar 422 se o ID não
existir no Numera. Por isso `validar_campos` bloqueia IDs fora do catálogo.

## 5. Aprendizado de regras

- **Fluxo ativo:** o “aprendizado” operacional é o script
  `scripts/aprender_da_conciliacao.py`, que lê lançamentos já classificados e
  propõe regras; só grava com `--aplicar`.
- **Fluxo legado:** o RPA Selenium detectava o Salvar manual via Livewire e
  gravava regra automaticamente. Isso **não existe** no fluxo Numera atual.

## 6. Ordem obrigatória de classificação (regra de negócio)

```text
Tipo de gasto (dre_group_id)
  → Categoria (category_id)
  → Fornecedor/contato (contact_id)
  → Forma de pagamento (payment_method_id)
  → Centro de custo (cost_center_id)
  → Salvar/classificar
```

Nunca salvar sem centro de custo confirmado; nunca classificar receita como
gasto; nunca classificar transferência como despesa sem regra explícita.
