# SPEC — Dropdowns do Cashtrack

## Objetivo
Definir o comportamento esperado dos dropdowns do formulário de classificação.

## Campos críticos
- tipo de gasto
- categoria
- fornecedor
- forma de pagamento
- centro de custo

## Comportamento esperado
Cada dropdown deve obedecer este ciclo:
1. abrir
2. aguardar opções renderizadas
3. localizar opção correta
4. clicar na opção correta
5. confirmar valor exibido no componente após seleção

## Regra de confirmação
A seleção só é válida quando:
- o texto visível do componente mudou para o valor esperado
- o menu foi fechado após a seleção
- não ficou valor vazio ou placeholder

## Falha comum
- menu abre e fecha sem selecionar
- clique acerta wrapper mas não a opção
- componente re-renderiza e perde o valor
- código segue adiante assumindo sucesso sem confirmação real

## Critério obrigatório
Nunca prosseguir para o salvar apenas porque o clique foi executado.
Só prosseguir quando a seleção estiver confirmada.
