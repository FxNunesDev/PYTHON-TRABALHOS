# SPEC 003 — Validar Ranking de Clientes

## Problema atual
Cliente com pouca representatividade pode aparecer como maior faturador por erro de base.

## Impacto no negócio
A análise comercial e financeira fica comprometida.

## Escopo
### Entra
- revisar agrupamento por cliente
- revisar duplicidade
- revisar regra de grupo/cliente

### Não entra
- revisão de carteira comercial inteira

## Fonte de dados
- base consolidada do dashboard
- cadastro/grupo de clientes

## Regra de negócio
O ranking deve refletir a consolidação correta por cliente ou grupo, conforme definição aprovada.

## Critério de pronto
- top 5 coerente
- clientes pequenos não aparecem inflados
- amostra manual bate

## Evidência de validação
- planilha de conferência
- saída SQL consolidada

## Arquivos impactados
- SQL base
- dashboard
- scripts de auditoria

## Riscos técnicos
- cliente duplicado
- agrupamento em chave errada
- mistura entre cliente e grupo

## Status
backlog
