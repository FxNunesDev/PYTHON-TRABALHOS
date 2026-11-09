# Instruções para agentes — Cashtrack

Guia de trabalho para qualquer IA (ou pessoa) que for alterar ou evoluir este projeto.
Leia tudo antes de tocar em qualquer arquivo.

## 1. Leitura obrigatória antes de alterar qualquer arquivo

- `README.md` — visão geral do projeto, fluxo, configuração e execução
- `cashtrack_ai_operacional/specs/SPEC_cashtrack_fluxo_ofx.md` — comportamento esperado do fluxo
- `cashtrack_ai_operacional/specs/SPEC_cashtrack_dropdowns.md` — regras dos dropdowns da tela
- `cashtrack_ai_operacional/skills/SKILL_yaml_classificacao_cashtrack.md` — como o matching por YAML funciona
- `cashtrack_ai_operacional/skills/SKILL_insercao_regra_cashtrack.md` — como inserir uma regra nova do jeito certo
- `cashtrack_ai_operacional/skills/SKILL_validacao_pre_salvar.md` — validação antes de salvar
- `cashtrack_ai_operacional/skills/SKILL_debug_dropdown_cashtrack.md` — como depurar falhas de dropdown
- `cashtrack_ai_operacional/skills/SKILL_logs_diagnosticos.md` — padrão de logs e onde ficam as evidências

## 2. Visão rápida do projeto

Automação em Python que importa arquivos OFX no sistema Cashtrack e classifica cada lançamento
usando regras YAML, com validação antes do salvamento e trilha de auditoria completa.

Fluxo resumido:

```text
OFX → limpeza → importação no Cashtrack → linha a linha:
   regra YAML encontrada → preenche campos → valida → salva
   sem regra            → fica pendente → aprendizado manual (preencher → Salvar → ENTER)
```

## 3. Estrutura e arquivos importantes

| Caminho | Função |
| --- | --- |
| `rpa/playwright_cashtrack.py` | Entrada principal (importa `main` do v5) |
| `rpa/selenium_cashtrack_v5.py` | Todo o fluxo: login, importação, classificação, salvamento e auditoria |
| `engine_regras/matcher_regras.py` | Motor de matching de regras (usado em testes/CLI) |
| `engine_regras/normalizacao.py` | Limpeza de textos e geração de tokens para as regras |
| `engine_regras/coletor_aprendizado.py` | CSVs de aprendizado em `aprendizado/` |
| `Regras/regras_auto.yaml` | Base principal de regras (carregada via `.env`) |
| `Regras/regras_aprendidas_auto.yaml` | Regras aprendidas automaticamente |
| `Regras/regras_manual.yaml` | **Não é carregado pelo sistema** — não usar para regras novas |
| `diagnostics/session_*/` | Logs, evidências e auditoria de cada execução |

## 4. Como inserir uma regra nova (resumo)

> O detalhe completo está em `SKILL_insercao_regra_cashtrack.md`.

- **Jeito recomendado:** deixar o sistema aprender. Na linha sem regra, preencher os campos,
  clicar em **Salvar** no Cashtrack e pressionar **ENTER** no terminal. O sistema recupera os IDs
  (do formulário ou do estado Livewire), valida e grava em `regras_aprendidas_auto.yaml` e `regras_auto.yaml`.
- **Jeito manual:** editar `Regras/regras_auto.yaml`, inserir a regra **antes do bloco `meta:`**
  (nunca depois), com `id` único, tokens `when_all` maiúsculos/sem acento presentes na descrição limpa,
  e os 5 campos obrigatórios no `set` (`tipo_id`, `categoria_id`, `fornecedor_id`, `centro_id`, `forma_pagamento`).

## 5. Onde ficam os logs e a auditoria

Cada execução gera uma pasta `diagnostics/session_<data_hora>/`:

| Arquivo | Conteúdo |
| --- | --- |
| `audit.jsonl` | **Trilha de auditoria** (linhas sem regra, regras aprendidas/rejeitadas, capturas) |
| `timeline.jsonl` | Linha do tempo técnica dos eventos |
| `summary.json` | Resumo do lote (linhas salvas, status, tempos, regras que mais falharam) |
| `replay_cases.jsonl` | Casos para reproduzir falhas |
| `artifacts/` | Screenshots, HTML e JSON de diagnóstico |

Além disso, `aprendizado/` guarda CSVs: `aprendizado_ofx.csv`, `fila_sem_regra.csv`, `fila_manual_confirmado.csv`.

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

- Sintaxe Python: `python -m py_compile rpa\selenium_cashtrack_v5.py`
- Integridade do YAML: `python -c "import yaml; d=yaml.safe_load(open(r'Regras\regras_auto.yaml',encoding='utf-8')); print('OK', len(d.get('rules') or []), 'regras')"`
- Execução real: `python rpa/playwright_cashtrack.py`
