# SKILL — Validação Pré-Salvar

## Objetivo
Garantir que uma linha só seja salva quando estiver de fato corretamente preenchida.

## Checklist obrigatório
Antes de salvar:
- detalhes do formulário conferem com a linha
- valor do formulário confere com a linha
- tipo de gasto preenchido
- categoria preenchida
- fornecedor preenchido quando aplicável
- forma de pagamento preenchida quando aplicável
- centro de custo preenchido
- botão salvar habilitado

## Regra principal
Se qualquer validação falhar:
- não salvar
- registrar motivo
- seguir com tratamento seguro

## Anti-erro
A presença do botão salvar não é prova de consistência.
O botão habilitado sem confirmação de campos não deve ser suficiente.
