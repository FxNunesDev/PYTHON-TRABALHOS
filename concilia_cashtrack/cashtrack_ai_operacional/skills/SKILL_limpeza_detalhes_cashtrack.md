# SKILL — Limpeza de Detalhes Cashtrack

## Objetivo
Garantir que o campo Detalhes receba apenas o texto final limpo e sem duplicação.

## Regras
- remover prefixos bancários e ruído técnico
- remover sufixos como "- PIX"
- remover duplicações como "X - PIX X"
- priorizar o texto útil digitado pelo usuário
- nunca concatenar texto bruto com texto já limpo

## Critério de sucesso
O valor final no campo Detalhes deve ser curto, limpo, único e pronto para classificação/auditoria.