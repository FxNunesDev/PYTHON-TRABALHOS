# Glossário

| Termo | Significado no projeto |
| --- | --- |
| **Cashtrack** | Nome histórico do sistema financeiro. Hoje o produto é o **Numera OS**. |
| **Numera OS** | App Laravel + Inertia/Vue usado atualmente; API JSON com sessão Playwright. |
| **OFX** | Formato de extrato bancário (Open Financial Exchange). Entrada do fluxo. |
| **OFX tratado** | Cópia do OFX com `<NAME>`/`<MEMO>` limpos, gerada em `01_EntradaOFX/ofx_tratado/`. |
| **Regra YAML** | Regra declarativa com `when_all` (tokens) e `set` (IDs de classificação). |
| **`when_all`** | Lista de tokens que precisam estar na descrição limpa para a regra casar. |
| **`set`** | Campos que a regra aplica: tipo, categoria, fornecedor, forma, centro. |
| **Match estrito** | `match_regra`: todos os tokens precisam estar presentes. |
| **Match inteligente** | `match_regra_inteligente`: aceita subconjunto forte (primeiro token + 2 + 50%). |
| **Token específico** | Token que identifica fornecedor/pessoa (ex.: `AILTON`), fora de `TOKENS_GENERICOS`. |
| **Token genérico** | Termo de processo (ex.: `PECAS`, `LAVA`, `JATO`, `STG`). Não deve ancorar regra sozinho. |
| **Stopword** | Termo removido da normalização (`PIX`, `PAGAMENTO`, `PARC`, `TRANSF`...). |
| **Stem** | Normalização leve de plural (`DUCHAS` → `DUCHA`). |
| **Pendente** | Lançamento no conciliador ainda sem classificação. |
| **Conciliador** | Tela/rota que lista pendentes por cards (`todos`, `a_pagar`, etc.). |
| **Card** | Aba/filtro do conciliador (`todos`, `a_pagar`, `a_receber`, `conhecidos`...). |
| **`bulk-classify`** | Endpoint que aplica classificação em lote. |
| **`bulk-resolve` / `baixar`** | Endpoints de baixa/casamento de títulos. |
| **A pagar** | Título previsto que pode ser casado com uma linha do extrato. |
| **Retirada sócios** | Linha “sem dados” em lote pós-fim de semana, renomeada para `RETIRADA SOCIOS`. |
| **OpenFinance** | Integração bancária que entrega o extrato direto no conciliador (caso NERO). |
| **SICOOB WAGNER** | Conta cujo OFX é importado manualmente pelo fluxo principal. |
| **SICOOB NERO** | Conta OpenFinance (`bank_account_id=3457`); fluxo não importa OFX. |
| **DRE / `dre_group_id`** | Grupo de resultado (Imposto/Venda/Estrutura/Pessoal/Financeiro); antes `tipo_id`. |
| **Contato / `contact_id`** | Fornecedor ou colaborador; antes `fornecedor_id`. |
| **Centro de custo** | `cost_center_id`; antes `centro_id`. |
| **Forma de pagamento** | `payment_method_id`; antes `forma_pagamento` (1=PIX, 2=Boleto...). |
| **Mapa Numera** | `Regras/mapa_numera.json` com de/para de IDs legados → novos. |
| **Dry-run** | Simulação: lê e planeja, não grava. |
| **Aplicar** | Flag que autoriza escrita no sistema financeiro. |
| **Replay case** | Caso registrado para reproduzir um match/falha. |
| **Auditoria** | `audit.jsonl`: decisões de regra e execução. |
| **Timeline** | `timeline.jsonl`: eventos técnicos e tempos. |
| **Sessão Playwright** | Perfil persistente com cookies autenticados usado pelo conector HTTP. |
| **CSRF / XSRF** | Token exigido nas escritas; vem do cookie `XSRF-TOKEN`. |
| **Legado** | Fluxo Selenium/Livewire, mantido apenas como histórico. |
