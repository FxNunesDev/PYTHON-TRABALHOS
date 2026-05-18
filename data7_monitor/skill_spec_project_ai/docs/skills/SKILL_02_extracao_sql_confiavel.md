# SKILL 02 — Extração SQL Confiável

## Objetivo
Executar consultas SQL com lógica auditável e retorno confiável.

## Entradas
- query SQL
- engine
- parâmetros do período

## Saídas
- DataFrame válido
- colunas entendidas
- amostra auditável

## Regras obrigatórias
- entender a origem de cada coluna
- documentar joins críticos
- evitar duplicidade sem tratamento
- conferir tipos monetários e datas

## Validação
- totais batem com amostra manual
- período está correto
- agrupamentos fazem sentido
