# Instruções para agentes — Cashtrack

Antes de alterar qualquer arquivo, leia obrigatoriamente:

- README.md
- cashtrack_ai_operacional/SPEC_cashtrack_fluxo_ofx.md
- cashtrack_ai_operacional/SPEC_cashtrack_dropdowns.md
- cashtrack_ai_operacional/SKILL_debug_dropdown_cashtrack.md
- cashtrack_ai_operacional/SKILL_validacao_pre_salvar.md
- cashtrack_ai_operacional/SKILL_logs_diagnosticos.md
- cashtrack_ai_operacional/SKILL_yaml_classificacao_cashtrack.md

## Regras obrigatórias

- Não alterar `.env`.
- Não expor credenciais.
- Não salvar linha sem centro de custo confirmado.
- Não prosseguir apenas porque o clique foi executado.
- Confirmar visualmente ou por DOM todos os campos críticos.
- Não forçar classificação sem regra YAML confiável.
- Receitas devem ser puladas.
- Transferências devem ter tratamento próprio.
- Toda correção deve ter logs claros.
- Toda alteração deve ter validação no terminal.

## Antes de editar

O agente deve informar:

1. arquivos que pretende alterar;
2. causa provável;
3. plano curto;
4. validação que será executada.

## Depois de editar

O agente deve informar:

1. arquivos alterados;
2. resumo da mudança;
3. comando executado;
4. resultado do teste;
5. pendências restantes.