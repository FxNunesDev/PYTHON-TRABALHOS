# Instruções para agentes — Cashtrack

Guia de trabalho para qualquer IA (ou pessoa) que for alterar ou evoluir este projeto.
Leia tudo antes de tocar em qualquer arquivo.

## 1. Leitura obrigatória antes de alterar qualquer arquivo

Ordem recomendada:

1. `docs/INDICE_PROJETO.md` — ponto de entrada; separa o fluxo **ativo** do **legado**.
2. `README.md` — visão geral, configuração e execução.
3. `docs/ARQUITETURA.md` — camadas, gerações e dependências.
4. `docs/MODULOS.md` — referência de módulos e funções.
5. `docs/FLUXOS.md` — passo a passo dos fluxos.
6. `docs/CONTRATOS_DADOS.md` — OFX, schema YAML, payloads e diagnóstico.
7. `docs/AMBIENTE_E_EXECUCAO.md` — variáveis, comandos e validação.
8. `docs/DIAGNOSTICO_E_AUDITORIA.md` — logs e investigação.
9. `docs/ESTADO_ATUAL_E_RISCOS.md` — pendências e riscos conhecidos.
10. `Regras/politica_regras_yaml_cashtrack.md` — política de criação de regras.
11. `cashtrack_ai_operacional/specs|skills` — **histórico** da fase Livewire; não descreve o fluxo atual.

**Hierarquia de verdade:** código ativo (`src/`, `engine_regras/`, `scripts/`) >
`docs/INDICE_PROJETO.md` e demais docs de `docs/` > `README.md` > `AGENTS.md` >
documentos históricos.

> O fluxo ativo é o **Numera OS** via API JSON (Playwright + `src/numera/`).
> `_backup/legado_20261109/rpa/selenium_cashtrack_v3/v4/v5.py`, `_backup/legado_20261109/rpa/playwright_compat.py`,
> `_backup/legado_20261109/engine_regras/coletor_aprendizado.py` e `_backup/legado_20261109/engine_regras/regras.py` são
> **legado** e não devem ser alterados para evoluir o fluxo atual.

## 2. Visão rápida do projeto

Automação em Python que importa arquivos OFX no sistema financeiro (hoje **Numera OS**, antigo
CashTrack) e classifica cada lançamento usando regras YAML, com validação antes da gravação e
trilha de auditoria completa.

Fluxo resumido (ativo):

```text
OFX bruto → limpeza de descrições → importação via API Numera
   → leitura das linhas pendentes no conciliador
   → regra YAML encontrada  → plano + validação de IDs → bulk-classify em lote
   → sem regra              → linha fica pendente + diagnóstico
   → etapas extras          → casamento "a pagar", retirada de sócios, correção de texto
```

O fluxo Selenium/Livewire antigo (preencher tela, Salvar, capturar IDs) é **legado**.

## 3. Estrutura e arquivos importantes

| Caminho | Função |
| --- | --- |
| `rpa/playwright_cashtrack.py` | Entrada principal ativa (SICOOB WAGNER/OFX) |
| `rpa/playwright_cashtrack_nero.py` | Entrada do SICOOB NERO (OpenFinance, não importa OFX) |
| `src/cashtrack/conciliar_ofx_numera.py` | CLI que orquestra todo o fluxo ativo |
| `src/numera/sessao_numera.py` | Sessão Playwright + chamadas JSON ao Numera |
| `src/numera/importar_ofx.py` | Prévia, importação e status do lote OFX |
| `src/numera/classificador_numera.py` | Pendentes, matching, plano e `bulk-classify` |
| `src/numera/a_pagar.py` | Casamento de títulos "a pagar" |
| `src/numera/corrigir_texto.py` | Correção do campo descrição |
| `engine_regras/matcher_regras.py` | Motor de matching de regras YAML |
| `engine_regras/normalizacao.py` | Limpeza de textos e geração de tokens para as regras |
| `engine_regras/tratador_ofx.py` | Limpeza de `NAME`/`MEMO` do OFX |
| `Regras/regras_auto.yaml` | Base principal de regras (carregada via `.env`) |
| `Regras/regras_aprendidas_auto.yaml` | Regras aprendidas |
| `Regras/regras_aprendidas_numera.yaml` | Regras específicas do Numera |
| `Regras/regras_manual.yaml` | **Vazio e não carregado** — não usar |
| `Regras/mapa_numera.json` | De/para de IDs legados → Numera (ignorado pelo Git) |
| `docs/INDICE_PROJETO.md` | Ponto de entrada da documentação para IA |
| `diagnostics/session_*/` | Logs e auditoria de cada execução |
| `_backup/legado_20261109/rpa/selenium_cashtrack_v5.py` | **Legado** Selenium/Livewire — não é o fluxo atual |

## 4. Como inserir uma regra nova (resumo)

> Detalhe completo em `docs/CONTRATOS_DADOS.md` (seção 2) e `Regras/politica_regras_yaml_cashtrack.md`.

- **Jeito recomendado (fluxo ativo):** rodar `scripts/aprender_da_conciliacao.py` para propor
  regras a partir de lançamentos já classificados no Numera. Só grava com `--aplicar`.
- **Jeito manual:** editar `Regras/regras_auto.yaml`, inserir a regra **antes do bloco `meta:`**
  (nunca depois), com `id` único, tokens `when_all` maiúsculos/sem acento presentes na descrição limpa,
  e os 5 campos obrigatórios no `set` (`tipo_id`, `categoria_id`, `fornecedor_id`, `centro_id`, `forma_pagamento`).
- **Aprendizado via tela (Livewire):** pertence ao fluxo **legado** Selenium e não existe no fluxo
  Numera atual.

## 5. Onde ficam os logs e a auditoria

Cada execução do fluxo ativo gera `diagnostics/session_<data_hora>_ofx_numera/`:

| Arquivo | Conteúdo |
| --- | --- |
| `audit.jsonl` | **Trilha de auditoria** (regras aplicadas, linhas sem regra/inválidas, fim da execução) |
| `timeline.jsonl` | Linha do tempo técnica dos eventos e tempos |
| `summary.json` | Resumo do lote (importação, plano, linhas salvas, falhas, correção) |
| `replay_cases.jsonl` | Casos para reproduzir falhas |
| `execucao.txt` | Espelho legível do terminal, com timestamp |

O fluxo **legado** também gerava `artifacts/` (screenshot/HTML/JSON); o fluxo ativo
**não** cria essa pasta. Os CSVs `aprendizado_ofx.csv`, `fila_sem_regra.csv` e
`fila_manual_confirmado.csv` em `aprendizado/` pertencem ao coletor legado.

## 6. Regras obrigatórias

- Não alterar `.env`.
- Não expor credenciais nem dados financeiros reais em saídas, commits ou documentação.
- Não salvar linha sem centro de custo confirmado.
- Não prosseguir apenas porque o clique foi executado — confirmar por DOM ou visualmente.
- Não forçar classificação sem regra YAML confiável.
- Receitas devem ser puladas.
- Transferências entre contas devem ter tratamento próprio (não virar gasto).
- Toda correção deve ter logs claros.
- **Padrão obrigatório de logs:** manter emojis e a construção visual etapa por etapa
  durante todo o fluxo, tanto no terminal quanto no arquivo TXT da execução.
- Cada etapa principal deve informar início, andamento, sucesso, alerta ou erro,
  preservando a sequência operacional do processo.
- O log TXT deve ser um espelho legível do terminal, sem substituir os arquivos
  estruturados de auditoria (`timeline.jsonl`, `audit.jsonl` e `replay_cases.jsonl`).
- Toda alteração deve ter validação no terminal.

## 7. Antes de editar

O agente deve informar:

1. arquivos que pretende alterar;
2. causa provável;
3. plano curto;
4. validação que será executada.

## 8. Depois de editar

O agente deve informar:

1. arquivos alterados;
2. resumo da mudança;
3. comando executado;
4. resultado do teste;
5. pendências restantes.

## 9. Como validar

```powershell
# Sintaxe do fluxo ativo
python -m py_compile src\numera\sessao_numera.py src\numera\importar_ofx.py src\numera\classificador_numera.py src\cashtrack\conciliar_ofx_numera.py engine_regras\tratador_ofx.py engine_regras\matcher_regras.py

# Integridade do YAML (esperado: "OK <N> regras")
python -c "import yaml; d=yaml.safe_load(open(r'Regras\regras_auto.yaml',encoding='utf-8')); print('OK', len(d.get('rules') or []), 'regras')"

# Testes unitarios (motor de regras e tratador OFX)
python -m unittest discover -s tests -v

# Somente leitura (não grava)
python -m src.cashtrack.conciliar_ofx_numera --somente-diagnostico --mostrar-navegador

# Simulação (não grava)
python -m src.cashtrack.conciliar_ofx_numera --dry-run

# Execução real (grava; exige autorização)
python rpa/playwright_cashtrack.py
```

`py_compile` só prova que compila; não prova comportamento nem integração real.
A suíte de `tests/` cobre apenas normalização, matching e tratamento OFX (25 testes);
não cobre o fluxo real contra o Numera.
