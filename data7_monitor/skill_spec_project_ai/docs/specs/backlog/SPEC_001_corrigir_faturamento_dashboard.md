# SPEC 001 — Corrigir Faturamento Inflado no Dashboard

## Problema atual
O dashboard apresenta faturamento inflado, distorcendo a leitura gerencial.

## Impacto no negócio
Risco de decisão errada e perda de confiança nos números.

## Escopo
### Entra
- revisar query base
- revisar joins
- revisar tratamento monetário
- revisar agregação final

### Não entra
- redesign visual completo do dashboard

## Fonte de dados
- PostgreSQL / Data7
- query ou view base do dashboard

## Regra de negócio
A visão financeira precisa refletir faturamento confiável, preferencialmente amarrado à nota válida conforme regra final do projeto.

## Critério de pronto
- total mensal confere com amostra real
- sem inflação numérica
- top clientes coerente

## Evidência de validação
- comparação SQL bruto x pandas x dashboard

## Arquivos impactados
- `dashboard_os/app.py`
- `sql/...`
- `scripts/validacoes/...`

## Riscos técnicos
- duplicidade de join
- tipo monetário incorreto
- mistura de bases operacionais e financeiras

## Status
backlog
