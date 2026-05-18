# SPEC 004 — Separar Visão Financeira vs Operacional

## Problema atual
Indicadores financeiros e operacionais podem estar misturados na mesma lógica.

## Impacto no negócio
Leitura gerencial confusa e métricas sem definição clara.

## Escopo
### Entra
- definir base financeira
- definir base operacional
- separar KPIs
- documentar a diferença

### Não entra
- reformulação completa de layout

## Fonte de dados
- Data7
- dashboard
- consultas SQL

## Regra de negócio
Financeiro deve refletir nota/recebimento conforme regra aprovada. Operacional deve refletir OS/placa/produtividade.

## Critério de pronto
- KPIs separados
- documentação atualizada
- usuário entende a diferença

## Evidência de validação
- comparativo antes/depois
- checklist de KPI

## Arquivos impactados
- dashboard
- docs de KPI
- SQL

## Riscos técnicos
- base híbrida
- nomenclatura confusa
- duplicidade de indicadores

## Status
backlog
