# SKILL — Debug de Dropdown Cashtrack

## Objetivo
Corrigir falhas de abertura, seleção e confirmação dos dropdowns do Cashtrack.

## Modo de pensar
Sempre assumir que:
- a UI pode re-renderizar
- o clique pode abrir o menu sem selecionar nada
- o DOM pode mudar depois da abertura
- elementos podem ficar stale
- menus podem aparecer fora do container original

## Estratégia padrão
1. localizar o rótulo correto do campo
2. localizar o wrapper clicável do componente
3. abrir com clique normal
4. se falhar, tentar JS click
5. aguardar opções renderizadas
6. buscar a opção por texto normalizado
7. clicar na opção
8. disparar eventos input/change/blur
9. confirmar que o valor exibido foi alterado
10. só então seguir

## Regras de robustez
- nunca confiar em elemento capturado antes da abertura
- recapturar elementos após renderização do menu
- sempre usar timeout curto com retries controlados
- registrar tempo de cada tentativa
- salvar evidências quando falhar

## Evidências mínimas em falha
- nome do campo
- valor esperado
- valor exibido após tentativa
- HTML do wrapper
- screenshot da tela
- etapa em que falhou

## Critério de saída
A correção deve sempre incluir:
- validação pós-seleção
- log objetivo
- prevenção de falso sucesso
