# SPEC — Fluxo OFX Cashtrack

## Objetivo
Automatizar a importação e classificação de transações OFX no Cashtrack com validação antes do salvar.

## Escopo
Este documento define o comportamento esperado do projeto de automação Cashtrack.

## Entradas
- arquivo OFX mais recente
- regras YAML de classificação
- credenciais por `.env`
- banco selecionado para importação
- linhas exibidas na revisão do OFX

## Fluxo esperado
1. abrir login do Cashtrack
2. autenticar com e-mail e senha
3. acessar Lançamentos
4. acessar Importar
5. escolher Novo OFX
6. selecionar banco
7. localizar arquivo OFX mais recente
8. importar OFX
9. aguardar redirecionamento para revisão
10. processar linha por linha
11. linhas sem regra ficam pendentes para aprendizado manual:
    - operador preenche a linha na tela e clica em Salvar no Cashtrack;
    - o RPA detecta o Salvar automaticamente (via estado Livewire, sem ENTER);
    - o sistema captura os IDs (formulário aberto ou estado Livewire persistido),
      valida os 5 campos obrigatórios e grava a regra em
      `regras_aprendidas_auto.yaml` e `regras_auto.yaml`;
    - se houver SKIP ou timeout, a linha fica pendente sem criar regra.

## Regras principais de processamento
- trabalhar linha a linha
- identificar se a linha é gasto, receita, transferência ou caso não classificado
- receitas devem ser puladas
- transferências entre contas não devem ser tratadas como gasto
- gastos devem seguir ordem obrigatória de preenchimento:
  1. tipo de gasto
  2. categoria
  3. fornecedor
  4. forma de pagamento
  5. centro de custo
  6. salvar

## Regra de limpeza do campo Detalhes
Antes de salvar, o campo Detalhes deve conter apenas a descrição final limpa da movimentação.

Critérios:
- remover prefixos bancários e textos técnicos do OFX/OpenFinance
- remover sufixos como "- PIX"
- remover duplicações como "TEXTO - PIX TEXTO"
- não manter simultaneamente o texto bruto e o texto limpo
- o valor final exibido no formulário deve ser a versão limpa e única

## Regra crítica de consistência
A automação **não pode salvar** uma linha se:
- centro de custo não foi efetivamente selecionado
- qualquer campo obrigatório não foi confirmado
- houver divergência entre dados da linha e dados do formulário
- o botão salvar estiver indisponível sem confirmação de preenchimento completo

## Regra de confirmação de campos críticos
Os campos Tipo, Categoria, Fornecedor, Forma de Pagamento e Centro de Custo
devem ser confirmados após a seleção antes do clique em Salvar.

A confirmação deve considerar:
- valor visível no componente
- estado efetivamente aplicado no formulário
- bloqueio do salvar em caso de falha de confirmação

## Validação pré-salvar
Antes do clique em salvar:
- comparar detalhes da linha com o campo detalhes do formulário
- comparar valor da linha com o valor do formulário
- confirmar visualmente ou por DOM que cada dropdown foi realmente preenchido
- confirmar que o centro de custo exibido não está vazio
- confirmar que o botão salvar está habilitado

## Tratamento de erro esperado
Se o dropdown abrir e não selecionar:
- tentar novamente com estratégia secundária
- registrar log detalhado
- capturar evidências técnicas
- não salvar a linha
- manter a linha pendente para análise

## Observações de UI
- dropdowns podem re-renderizar
- menus podem aparecer fora da linha
- DOM pode mudar após seleção
- é obrigatório reconsultar elementos após abertura do menu

## Saída esperada
- linhas corretamente classificadas e salvas
- linhas não classificadas ficam pendentes sem salvar incorretamente
- logs claros por linha
- evidências técnicas em caso de falha

## Auditoria esperada
Cada execução deve gerar em `diagnostics/session_<data_hora>/`:
- `audit.jsonl` — trilha de auditoria com decisões de regras (sem regra, aprendidas,
  rejeitadas, origem da captura dos IDs, fim de execução);
- `timeline.jsonl` — eventos técnicos;
- `summary.json` — resumo do lote;
- `replay_cases.jsonl` — casos de falha reproduzíveis;
- `artifacts/` — screenshots, HTML e JSON.

E em `aprendizado/`: `aprendizado_ofx.csv`, `fila_sem_regra.csv`, `fila_manual_confirmado.csv`.

## Critérios de sucesso
- nenhuma linha deve ser salva sem centro de custo real
- nenhuma receita deve ser classificada como gasto
- nenhuma transferência deve cair em categoria errada
- falhas devem ser detectáveis via log
