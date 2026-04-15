# SKILL — Classificação por YAML no Cashtrack

## Objetivo
Aplicar regras YAML de forma confiável com base nos detalhes tratados.

## Regras
- trabalhar com texto limpo e normalizado
- priorizar tokens relevantes
- categoria depende do tipo
- se não houver regra confiável, não forçar classificação
- receitas devem ser puladas
- transferências entre contas devem receber tratamento próprio

## Boas práticas
- registrar a regra aplicada
- registrar quando nenhuma regra foi encontrada
- evitar falsas classificações por token genérico
- preferir segurança à agressividade
