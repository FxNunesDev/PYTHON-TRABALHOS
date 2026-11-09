# Referência de módulos

> Somente módulos relevantes. Funções listadas são as que importam para entender
> ou alterar o fluxo. Assinaturas completas estão no código.

## 1. Entradas (`rpa/`)

### `rpa/playwright_cashtrack.py` — ativo
Wrapper fino do fluxo principal.

- `main()`: adiciona `--aplicar` se nenhuma flag de ação foi passada; adiciona
  `--corrigir-texto` se ausente; delega para
  `src.cashtrack.conciliar_ofx_numera.main`.
- Uso: `python rpa/playwright_cashtrack.py`.

### `rpa/playwright_cashtrack_nero.py` — ativo
Wrapper para a conta **SICOOB NERO** (OpenFinance).

- Fixa `--banco-id 3457`, força `--pular-importacao` (o extrato já chega ao
  conciliador) e `--sem-a-pagar`; adiciona `--corrigir-texto`.
- O fluxo nunca importa OFX nesta conta.

### `_backup/legado_20261109/rpa/selenium_cashtrack_v3_detalhes_corrigido.py`, `v4`, `v5` — legado
Fluxo Selenium/Livewire completo (login, importação, dropdowns, salvamento,
aprendizado manual). **Não usar em código novo.** `v5` tem ~7.091 linhas.

### `_backup/legado_20261109/rpa/playwright_compat.py` — legado
Camada de compatibilidade usada apenas por `selenium_cashtrack_v4/v5`.

### `_backup/legado_20261109/rpa/seletores.py` — vazio
0 bytes. Não referenciar.

---

## 2. Orquestração (`src/cashtrack/`)

### `src/cashtrack/conciliar_ofx_numera.py` — CLI principal
Responsável por toda a sequência operacional.

| Função | Papel |
| --- | --- |
| `achar_ofx_mais_recente(pasta)` | escolhe o `.ofx` com maior `mtime` (recursivo) |
| `resolver_banco(sessao, nome, banco_id)` | resolve `bank_account_id` por ID ou nome |
| `_caminhos_regras(args)` | `--regras` ou `CASH_RULES_YAML` + `CASH_RULES_APRENDIDAS_YAML` + `regras_aprendidas_numera.yaml` |
| `_periodos_a_pagar(resumo)` | períodos do card `a_pagar` a partir das datas do OFX |
| `_dia_do_lote(...)` | âncora do fim de semana (`--dia-lote` → OFX → pendentes → hoje) |
| `_carregar_mapa(args)` | carrega `Regras/mapa_numera.json` |
| `_preparar_ofx(args, diag)` | encontra o OFX bruto e gera o tratado |
| `executar(args)` | pipeline `[1/5]` a `[5/5]` |
| `montar_parser()` | flags do CLI |
| `main(argv)` | entrada |

Etapas do `executar`:
1. **Preparação** — carrega regras e catálogo/mapa.
2. **Sessão Numera** — login e abertura.
3. **Importação OFX** — `preview` ou `importar`.
3.5. **A pagar** — propostas e baixa opcional.
3.8. **Retirada sócios** — fim de semana.
4. **Classificação** — plano + `bulk-classify`.
5. **Resumo** — `summary.json`, auditoria e logs.

---

## 3. Integração Numera (`src/numera/`)

### `sessao_numera.py` — conector base
- Classe `SessaoNumera`: abre Playwright com perfil persistente, autentica,
  extrai CSRF e expõe HTTP.
- `abrir()`, `fechar()`, context manager.
- `props(url)` / `props_completas(url)`: estado Inertia (`data-page`).
- `get_json`, `post_json`, `post_multipart`, `put_json`.
- `listar_transacoes(filtros)`, `pagina_transacoes`.
- `edit_data(id)`, `atualizar_transacao(id, campos)`, `criar_transacao`.
- `settle(...)`, `desfazer_conciliacao(ids)`.
- `listar_bancos()`, `buscar_texto`, `buscar_nota`.
- `garantir_temp_playwright(log)`: contorna `%TEMP%` sem escrita em sandbox.
- Constantes de rota: `ROTA_OFX_*`, `ROTA_BULK_CLASSIFY`, `ROTA_BAIXAR` (em
  `a_pagar`), `STATUS_SUCESSO`.
- Erro controlado: `NumeraErro`.

### `importar_ofx.py`
- `ler_arquivo_ofx(caminho)` → `(nome, bytes)` com fallback de encoding.
- `preview(sessao, banco, bytes, nome)`.
- `store(...)` → `batch_id`.
- `status(sessao, batch_id)`, `aguardar(...)`.
- `importar(...)`: `preview → store → aguardar`; aborta se `new_count == 0`
  e sem `--permitir-duplicados`.
- `desembrulhar(corpo)`: aceita resposta `{data:{...}}`.

### `classificador_numera.py`
- `carregar_regras(caminhos)`: carrega e deduplica YAMLs.
- `inferir_forma_pagamento(*textos)`: PIX=10 / Boleto=11.
- `mapear_regra(set_dict, mapa, catalogo)`: `set` YAML → campos Numera.
- `validar_campos(campos, catalogo)`: evita enviar ID inexistente (422).
- `listar_pendentes(...)`: card do conciliador; fallback por `/transactions`.
- `e_receita(row)`, `e_transferencia(row)`.
- `normalizar_item(row)`.
- `match_regra_por_documento(...)`: CNPJ/CPF explícito na regra.
- `match_regra_inteligente(...)`: match mais flexível que o estrito.
- `candidatos_para(...)`: “quase casou” para diagnóstico.
- `planejar(...)`: produz `grupos`, `sem_regra`, `invalidas`, `transferencias`.
- `aplicar(...)`: `POST /conciliador/bulk-classify`.
- `classificar(...)`: pipeline completo e resumo.
- Alias CNPJ → nome: `ALIASES_DOCUMENTO_MATCH`.

### `a_pagar.py`
- `escolher_candidato(ofx)`: exige `delta ≈ 0` e nome em comum; rejeita empate.
- `listar_propostas(...)`: lê card `a_pagar` (somente leitura).
- `aplicar(...)`: `POST /conciliador/baixar` com `pairs`.
- Fonte única da lógica; `scripts/conciliar_a_pagar_numera.py` usa este módulo.

### `corrigir_texto.py`
- `limpar_texto_movimentacao(texto)`: limpeza forte de descrição concatenada.
- `planejar_correcao(transacoes)`: decide o que mudar.
- `corrigir_periodo(...)`: `GET edit-data` + `PUT` + reclassificação opcional.
- Preserva campos de classificação e reaplica via `bulk-classify`.

### `migrar_regras.py`
- `catalogo_do_numera(sessao)`: categorias, contatos, centros, formas, DRE.
- `construir_mapa(...)`: vota de/para IDs antigos → novos.
- `salvar_mapa`, `carregar_mapa`.
- `resolver_set(set_antigo, mapa, catalogo)`: usado por `classificador.mapear_regra`.

### `calendario_financeiro.py`
- `e_dia_util`, `ultimo_dia_util_antes`, `dias_nao_uteis_entre`.
- `tem_fim_de_semana_antes`, `fim_de_semana_antes`.
- `parse_data` aceita `DD-MM-YYYY`, `DD/MM/YYYY`, ISO, `YYYYMMDD`.

### `fim_de_semana.py`
- `e_sem_dados(descricao)`: só PIX + documento, sem texto útil.
- `selecionar_candidatos(sem_regra)`.
- `DESCRICAO_RETIRADA = "RETIRADA SOCIOS"`.

### `diagnostico.py`
- Classe `Diagnostico`: cria `diagnostics/session_<ts>_<nome>/`.
- `log`, `auditoria`, `replay`, `evento`, `salvar_summary`, `salvar_json`.

---

## 4. Motor de regras (`engine_regras/`)

### `tratador_ofx.py`
- `tratar_descricao_ofx(txt)` / `tratar_arquivo_ofx(bruto, pasta_saida)`.
- Extratores: `extrair_texto_pagamento_pix`, `extrair_texto_pix_emitido*`,
  `extrair_texto_deb_tit_compe`.
- `padronizar_transferencia(txt)`: remove ruído de transferência e mantém o
  trecho humano a partir de `TRANSF`.
- `limpar_memo_pix_marker`, `padronizar_descricao_conhecida`.
- `substituir_tags_ofx`: processa `<NAME>` e `<MEMO>`.
- `encontrar_ofx_mais_recente`, `montar_caminhos`, `main`.
- **Atenção:** `INPUT_DIR_DEFAULT`/`OUTPUT_DIR_DEFAULT` são caminhos absolutos.

### `normalizacao.py`
- `normalizar_texto`: maiúsculas, sem acento, espaços normalizados.
- `remover_documentos`.
- `extrair_nome_pix`, `extrair_descricao_usuario`, `limpar_descricao_para_exibicao`.
- `tokens_para_regra`, `tokens_texto`, `tokens_nome`.
- `stem_token`, `tokens_texto_stems`.
- Listas: `STOPWORDS_REGRAS`, `TOKENS_GENERICOS`; `e_token_especifico`.

### `matcher_regras.py`
- `carregar_yaml_regras(path)`: normaliza `when_all`/`set` e ordena por
  `(nº de tokens, stats.n)`.
- `match_regra(detalhes, regras)`: matching estrito; score prioriza tokens
  específicos, depois quantidade, contexto e `stats.n`; documento cadastrado vence.
- `build_valores_por_regra(...)`.

### `_backup/legado_20261109/engine_regras/coletor_aprendizado.py` — legado
CSVs `aprendizado_ofx.csv`, `fila_sem_regra.csv`, `fila_manual_confirmado.csv`.
Só é usado pelo fluxo Selenium antigo e por `_backup/legado_20261109/teste_coletor.py`.

### `_backup/legado_20261109/engine_regras/regras.py` — legado/não usado
`SimpleMatcher` alternativo. Nenhum módulo ativo importa.

---

## 5. Rotinas auxiliares (`scripts/`)

| Script | Papel | Escreve? |
| --- | --- | --- |
| `aprender_da_conciliacao.py` | propõe regras a partir de lançamentos já classificados | só com `--aplicar` |
| `conciliar_a_pagar_numera.py` | relatório/casamento de títulos “a pagar” | só com `--aplicar` |
| `corrigir_contact_salarios.py` | troca `fornecedor_id` → `contact_id` em regras de salário | com backup |
| `auditar_salarios_numera.py` | auditoria somente leitura de salários x colaboradores | não |
| `adequar_contatos_salarios_numera.py` | corrige contato de lançamentos de salário | sim (Numera) |
| `arquivar_regras_orfa_salario.py` | arquiva regras de ex-colaboradores | sim (YAML, com backup) |
| `extrator_vales_cashtrack.py` | preenche planilha de vales a partir de adiantamentos | planilha |

Ver o docstring de cada script para flags e pré-condições.
