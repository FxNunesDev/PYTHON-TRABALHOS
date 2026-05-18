# SPEC 002 — Corrigir Datas Incorretas no Dashboard

## Problema atual
O dashboard está exibindo períodos incorretos e meses/anos futuros indevidos.

## Impacto no negócio
Comparações históricas e filtros ficam inviáveis.

## Escopo
### Entra
- revisar parsing de datas
- revisar timezone e formato
- revisar filtros por ano/mês/semana

### Não entra
- alteração estética de gráficos

## Fonte de dados
- Data7
- dataframe do dashboard

## Regra de negócio
Datas devem refletir o período real do evento financeiro/operacional escolhido.

## Critério de pronto
- sem meses futuros indevidos
- agrupamentos por período coerentes
- filtros funcionando corretamente

## Evidência de validação
- amostra manual do período
- conferência no app

## Arquivos impactados
- `dashboard_os/app.py`
- funções utilitárias de data

## Riscos técnicos
- coluna string mal convertida
- timezone
- data errada na origem

## Status
backlog
