# SPEC 007 — Evolução Controlada das Regras YAML

## Problema atual
Novas classificações dependem de inclusão manual sem um fluxo padronizado de sugestão.

## Impacto no negócio
Retrabalho manual e crescimento lento da automação.

## Escopo
### Entra
- identificar linhas sem regra
- sugerir tokens
- registrar exemplos reais
- preparar fluxo de aprovação

### Não entra
- autoaplicação cega em produção

## Fonte de dados
- descrições tratadas
- histórico de execuções
- `regras_auto.yaml`

## Regra de negócio
Toda sugestão deve ser rastreável e revisável antes de entrar no YAML oficial.

## Critério de pronto
- sugestão gerada
- evidência anexada
- regra revisável

## Evidência de validação
- CSV de sugestões
- exemplos reais
- histórico de acerto esperado

## Arquivos impactados
- engine de regras
- YAML
- docs de skill

## Riscos técnicos
- falso agrupamento
- token fraco
- regra ampla demais

## Status
backlog
