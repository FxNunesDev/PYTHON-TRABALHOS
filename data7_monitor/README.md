# Skill-Driven + Spec-Driven — Integração Data7 / PostgreSQL / Cashtrack

Este pacote cria uma base **100% operacional** para gerenciar o projeto com padrão único.

## Estrutura
- `docs/arquitetura/visao_geral.md`
- `docs/arquitetura/regras_do_projeto.md`
- `docs/skills/*.md`
- `docs/specs/*.md`
- `docs/templates/*.md`

## Como usar
1. Toda demanda nova começa por uma **SPEC**.
2. Toda rotina recorrente ou capacidade técnica vira uma **SKILL**.
3. Nenhuma alteração crítica vai para produção sem:
   - critério de pronto definido
   - validação com amostra real
   - evidência registrada

## Ordem recomendada de uso
1. Ler `docs/arquitetura/regras_do_projeto.md`
2. Ler `docs/arquitetura/visao_geral.md`
3. Usar `docs/templates/template_spec.md`
4. Priorizar:
   - `SPEC_001_corrigir_faturamento_dashboard.md`
   - `SPEC_002_corrigir_centro_custo_cashtrack.md`
