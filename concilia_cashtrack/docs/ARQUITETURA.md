# Arquitetura

## 1. Visão em camadas

```text
┌──────────────────────────────────────────────────────────────────┐
│ ENTRADAS (rpa/)                                                  │
│  playwright_cashtrack.py ───────┐                                │
│  playwright_cashtrack_nero.py ──┼──> src/cashtrack/              │
│  scripts/*.py ──────────────────┘     conciliar_ofx_numera.py    │
├──────────────────────────────────────────────────────────────────┤
│ ORQUESTRAÇÃO (src/cashtrack/)                                   │
│  CLI: prepara OFX, importa, casa "a pagar", retirada de sócios,  │
│       classifica, corrige texto e grava diagnóstico              │
├──────────────────────────────────────────────────────────────────┤
│ DOMÍNIO / INTEGRAÇÃO (src/numera/)                              │
│  sessao_numera  → login Playwright + HTTP JSON (CSRF)            │
│  importar_ofx   → preview/store/status                          │
│  classificador  → pendentes, matching, plano, bulk-classify      │
│  a_pagar        → casa títulos previstos com o extrato           │
│  corrigir_texto → limpa description via GET edit-data + PUT      │
│  migrar_regras  → de/para de IDs legados → Numera               │
│  calendario/fim_de_semana → regra de dias úteis                  │
│  diagnostico    → timeline/audit/replay/summary/execucao.txt     │
├──────────────────────────────────────────────────────────────────┤
│ MOTOR DE REGRAS (engine_regras/)                                │
│  tratador_ofx   → limpeza de NAME/MEMO do OFX                   │
│  normalizacao   → maiúsculas, sem acento, tokens, stems          │
│  matcher_regras → carregar YAML + escolher regra                │
├──────────────────────────────────────────────────────────────────┤
│ DADOS                                           (locais/privados) │
│  Regras/*.yaml · 01_EntradaOFX/ · 02_Processado/ · 03_Saidas/    │
│  aprendizado/ · diagnostics/ · .perfis_playwright/               │
└──────────────────────────────────────────────────────────────────┘
```

## 2. Duas gerações convivem

### Geração ativa — Numera OS via API JSON

- O CashTrack foi para o **Numera OS** (Laravel + Inertia/Vue, sem Livewire).
- A automação abre um navegador Playwright com perfil persistente, faz login
  e-mail/senha, e usa o `APIRequestContext` do próprio contexto para chamar rotas
  JSON com os cookies da sessão.
- Não há clique em dropdown na tela para classificar; a classificação é feita em
  lote por `POST /conciliador/bulk-classify`.
- Arquivos: `src/numera/*.py`, `src/cashtrack/conciliar_ofx_numera.py`,
  `rpa/playwright_cashtrack.py`, `rpa/playwright_cashtrack_nero.py`.

### Geração legada — Selenium + Livewire

- Automação de tela: abria o formulário de gasto, selecionava Tipo/Categoria/
  Fornecedor/Forma/Centro em dropdowns VSComp/Alpine e clicava em Salvar.
- Aprendizado manual detectava o "Salvar" via estado Livewire e gravava regra.
- Arquivos: `_backup/legado_20261109/rpa/selenium_cashtrack_v3_detalhes_corrigido.py`,
  `_backup/legado_20261109/rpa/selenium_cashtrack_v4.py`, `_backup/legado_20261109/rpa/selenium_cashtrack_v5.py` (7.091 linhas),
  `_backup/legado_20261109/rpa/playwright_compat.py`, `_backup/legado_20261109/engine_regras/coletor_aprendizado.py`,
  `_backup/legado_20261109/engine_regras/regras.py`, `_backup/legado_20261109/teste_coletor.py`.
- **Não é importado pelo fluxo ativo.** Mantido como histórico. Os docs em
  `cashtrack_ai_operacional/specs|skills` descrevem essa geração.

## 3. Dependências entre pacotes

```text
rpa/*                  → src/cashtrack, src/numera
src/cashtrack/*        → engine_regras, src/numera
src/numera/*           → engine_regras (matcher/tratador/normalização)
engine_regras/*        → stdlib + PyYAML
scripts/*              → engine_regras, src/numera
```

Regra prática: `engine_regras` **não** deve importar `src/numera` nem `rpa`.
`src/numera` pode importar `engine_regras`. `src/cashtrack` orquestra os dois.

## 4. Sessão HTTP (por que não é Selenium)

`SessaoNumera`:

1. garante um `%TEMP%` gravável para o driver Playwright (fallback
   `diagnostics/_tmp_playwright`);
2. abre Chromium com perfil persistente (`.perfis_playwright/cashtrack`);
3. se necessário, autentica com e-mail/senha;
4. extrai `XSRF-TOKEN` do cookie e monta `X-XSRF-TOKEN`;
5. faz `GET/POST/PUT` com `Accept: application/json`;
6. em escrita, usa `max_redirects=0` — sucesso é `200/201/204/302`; seguir o 302
   vira 405.

## 5. Modelo de segurança do fluxo

- **Leitura por padrão:** `--somente-diagnostico` e `--dry-run` não gravam.
- **Escrita só com `--aplicar`:** importação, `bulk-classify`, `baixar` e correção
  de texto exigem essa flag (exceto `--corrigir-texto`, que grava quando não é
  dry-run).
- **Importação protegida:** se a prévia indica `new_count == 0` e
  `--permitir-duplicados` não foi passado, nada é enviado.
- **Receitas:** são removidas da lista de pendentes (baixa vem de planilha).
- **Transferências:** não são classificadas sem `permite_transferencia` explícito
  na regra.
- **Sem regra confiável:** a linha fica pendente; não há classificação por
  semelhança aplicada direto.

## 6. O que o projeto NÃO tem hoje

- Suíte de testes configurada (`pytest`/`pytest.ini` ausentes).
- Lint/tipos/auditoria de dependências instalados.
- Environment virtual próprio dentro de `concilia_cashtrack`.
- Pipeline de CI.
- `regras_manual.yaml` funcional (arquivo vazio e não carregado).

Ver `docs/ESTADO_ATUAL_E_RISCOS.md`.
