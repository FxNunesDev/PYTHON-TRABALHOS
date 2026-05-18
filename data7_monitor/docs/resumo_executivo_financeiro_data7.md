# Resumo Executivo - Raio-X Financeiro Data7

Data da coleta: 2026-04-24

## O que foi identificado

O módulo financeiro do Data7 é híbrido:

- o núcleo dos títulos está em `dbo.contareceber` e `dbo.contapagar`;
- a cobrança aparece em `dbo.classificacaocobranca`, `dbo.cobrador` e `financeiro.roteirotelecobranca`;
- a parte de remessa, conciliação, PIX e renegociação aparece em `financeiro.*`;
- caixa e bancos estão em `dbo.contafinanceira`, `dbo.banco`, `dbo.depositobancario` e tabelas de cheque.

## O que é confiável

- `dbo.contareceber` é a base oficial dos títulos a receber.
- `dbo.contapagar` é a base oficial dos títulos a pagar.
- `dbo.classificacaocobranca` é a base oficial de classificação de cobrança.
- `dbo.contafinanceira` e `dbo.banco` são a base de apoio para conta financeira e banco.
- `dbo.contareceber.codcliente -> dbo.cliente.codcliente` é o vínculo mais seguro para AR.
- `dbo.contapagar.codfornecedor -> dbo.fornecedor.codfornecedor` é o vínculo mais seguro para AP.

## O que é arriscado

- Tratar `financeiro.*` como fonte mestra dos títulos.
- Considerar conciliação bancária como faturamento.
- Considerar borderô como título.
- Usar saldo bancário como receita.
- Usar `contains` amplo sem controle para cobrança por cliente.

## O que pode virar dashboard

### Contas a Receber
- saldo em aberto
- vencidos
- a vencer
- recebidos no período
- aging
- taxa de recebimento

### Contas a Pagar
- saldo a pagar
- vencidos
- pagos no período
- fluxo projetado

### Cobrança
- classificação
- telecobrança
- renegociação
- performance por cobrador

### Fluxo Financeiro
- previsto x realizado
- caixa x bancos
- PIX
- conciliação
- remessa e retorno

## O que deve virar regra fixa

- Título mestre de recebível sempre vem de `dbo.contareceber`.
- Título mestre de pagável sempre vem de `dbo.contapagar`.
- Classificação de cobrança sempre deve citar `dbo.classificacaocobranca`.
- Banco e conta financeira sempre devem ser tratados como apoio de fluxo.
- Qualquer integração financeira deve ser descrita como apoio, não como origem da receita.

## O que não deve mais ser inferido

- Que um registro em `financeiro.*` seja automaticamente o título mestre.
- Que PIX, remessa ou conciliação sejam indicadores de faturamento.
- Que a estrutura de cobrança dispense validação do título base.

## Próximos passos recomendados

1. Construir um dashboard financeiro separado em cima dos títulos mestres.
2. Priorizar indicadores de aging, inadimplência e realização.
3. Tratar cobrança, renegociação e conciliação como dimensões de apoio.
4. Validar a camada de caixa e bancos antes de expor saldo consolidado.
5. Evitar qualquer indicador financeiro sem amarração clara no título mestre.

