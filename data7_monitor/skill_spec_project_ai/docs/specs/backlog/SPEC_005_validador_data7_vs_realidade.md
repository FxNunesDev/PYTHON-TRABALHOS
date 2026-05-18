# SPEC 005 — Criar Validador Data7 vs Realidade

## Problema atual
Falta um validador recorrente para conferir se os números do sistema batem com a realidade conferida.

## Impacto no negócio
Alto risco de erro acumulado em relatórios e dashboards.

## Escopo
### Entra
- criar rotina de conferência
- gerar saída comparativa
- apontar divergências

### Não entra
- integração com sistemas externos neste momento

## Fonte de dados
- Data7
- base manual de conferência ou números fechados

## Regra de negócio
Toda métrica crítica deve poder ser auditada por comparação.

## Critério de pronto
- rotina roda
- divergências são identificadas
- arquivo de validação é gerado

## Evidência de validação
- CSV / Excel / log de comparação

## Arquivos impactados
- `scripts/validacoes/`
- `sql/validacoes/`
- `saida/validacoes/`

## Riscos técnicos
- fonte manual inconsistente
- regra de comparação indefinida

## Status
backlog
