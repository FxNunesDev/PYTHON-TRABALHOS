# Raio-X Financeiro Data7

Data da coleta: 2026-04-24  
Fonte: PostgreSQL do projeto `data7_monitor`, acessado pelo padrão oficial `db.py` + `.env`

## 1. Objetivo

Mapear o módulo financeiro do Data7 com base na origem real do PostgreSQL, identificando as tabelas oficiais, os relacionamentos mais confiáveis, os indicadores úteis para gestão e os riscos de uso indevido.

## 2. Visão geral do módulo financeiro

O módulo financeiro do Data7 não está concentrado em um único schema. A estrutura real observada se divide em:

- **núcleo de títulos e cobrança em `dbo`**
- **camada de apoio, eventos, renegociação, remessa e integração em `financeiro`**
- **cadastros e parâmetros de apoio em `dbo`, `dicionario`, `geral` e `agente`**

### 2.1 Tabelas com maior relevância funcional

| Objeto | Linhas atuais | Papel funcional |
|---|---:|---|
| `dbo.contareceber` | 6.028 | títulos a receber oficiais |
| `dbo.contapagar` | 1.251 | títulos a pagar oficiais |
| `dbo.classificacaocobranca` | 6.028 | classificação de cobrança |
| `dbo.contafinanceira` | 10 | contas financeiras / bancos / caixas |
| `dbo.formapagamento` | 20 | formas de pagamento |
| `dbo.banco` | 245 | cadastro bancário |
| `dbo.caixaoperador` | 18 | parâmetros de operação de caixa |
| `financeiro.roteirotelecobranca` | 3 | roteiros de telecobrança |
| `financeiro.gruporoteirotelecobranca` | 1 | agrupamento de roteiros |
| `financeiro.faturamentocontareceber` | 0 | faturamento financeiro de recebíveis |
| `financeiro.faturamentocontapagar` | 0 | faturamento financeiro de pagáveis |
| `financeiro.renegociacaocontareceber` | 0 | renegociação de recebíveis |
| `financeiro.renegociacaocontapagar` | 0 | renegociação de pagáveis |
| `financeiro.borderopagamento` | 0 | borderô de pagamento |
| `financeiro.reconciliacaobancaria` | 0 | conciliação bancária |
| `financeiro.movimentopix` | 0 | movimentação PIX |
| `financeiro.contareceberocorrenciabancaria` | 0 | ocorrências bancárias de recebíveis |
| `financeiro.contapagarocorrenciabancaria` | 0 | ocorrências bancárias de pagáveis |

## 3. Contas a Receber

### 3.1 Tabelas oficiais

- `dbo.contareceber`
- `dbo.classificacaocobranca`
- `dbo.eventocobranca`
- `dbo.cobrador`
- `financeiro.contareceberocorrenciabancaria`

### 3.2 Campos principais

#### `dbo.contareceber`

Campos mais úteis observados:

- `codempresa`
- `codcontareceber`
- `numerotitulo`
- `parcela`
- `codtipotitulo`
- `prefixo`
- `codcliente`
- `dataemissao`
- `datavencimento`
- `valor`
- `historico`
- `moeda`
- `numeropedido`
- `percentualdesconto`
- `percentualjuro`
- `diadesconto`
- `taxapermanencia`
- `tipodesconto`
- `status`
- `observacao`
- `codcontafinanceira`
- `codtipocobranca`

#### `dbo.classificacaocobranca`

- `numerotitulo`
- `parcela`
- `prefixo`
- `codcliente`
- `clientenome`
- `codcobrador`
- `dataemissao`
- `datavencimento`
- `valorclassificar`
- `valorjuros`
- `valormulta`
- `valor`
- `valorrecebido`
- `saldoreceber`
- `taxapermanencia`
- `percentualjuro`
- `percentualmulta`
- `decrescimo`
- `acrescimo`
- `historico`
- `moeda`
- `codcontafinanceira`

#### `dbo.eventocobranca`

- `valor`
- `codcontacontabil`
- `codeventocobranca`
- `moeda`
- `tipo`
- `descricao`

#### `dbo.cobrador`

- `codcobrador`
- `nome`
- `percentualcomissao`
- `ativo`
- `nomereduzido`
- `numerobanco`
- `numeroagencia`

### 3.3 Relacionamentos observados

- `dbo.contareceber.codcliente -> dbo.cliente.codcliente`
- `dbo.contareceber.codcontafinanceira -> dbo.contafinanceira.codcontafinanceira`
- `dbo.contareceber.codtipocobranca -> classificação/cobrança por tipo de cobrança`
- `dbo.classificacaocobranca.codcliente -> dbo.cliente.codcliente`
- `dbo.classificacaocobranca.codcobrador -> dbo.cobrador.codcobrador`
- `dbo.contareceber` e `dbo.classificacaocobranca` têm a mesma cardinalidade observada no snapshot atual: 6.028 linhas

### 3.4 Indicadores de alto valor

- saldo em aberto
- aging por vencimento
- vencidos por faixa
- recebidos x em aberto
- taxa de recebimento
- carteira por cobrador
- carteira por tipo de cobrança
- impacto de desconto, juro e multa

### 3.5 Riscos

- usar `valor` bruto como recebido sem considerar `valorrecebido` ou `saldoreceber`
- usar `contains` amplo em cliente sem controle
- misturar recebível oficial com movimentação bancária de apoio

## 4. Contas a Pagar

### 4.1 Tabelas oficiais

- `dbo.contapagar`
- `financeiro.contapagarocorrenciabancaria`
- `financeiro.borderopagamento`
- `financeiro.retornoremessapagamento`

### 4.2 Campos principais

#### `dbo.contapagar`

- `codcontapagar`
- `numerotitulo`
- `parcela`
- `codtipotitulo`
- `prefixo`
- `codfornecedor`
- `dataemissao`
- `datavencimento`
- `valor`
- `historico`
- `moeda`
- `numeropedido`
- `percentualdesconto`
- `diadesconto`
- `taxapermanencia`
- `tipodesconto`
- `status`
- `observacao`
- `valorpago`
- `datapagamento`
- `acrescimo`
- `decrescimo`

### 4.3 Relacionamentos observados

- `dbo.contapagar.codfornecedor -> dbo.fornecedor.codfornecedor`
- `dbo.contapagar.codcontafinanceira -> dbo.contafinanceira.codcontafinanceira`
- `dbo.contapagar` é a base mestre de títulos a pagar no snapshot atual

### 4.4 Indicadores de alto valor

- contas a pagar em aberto
- vencidos por faixa
- pagos no período
- saldo a pagar
- pagamento por fornecedor
- impacto de desconto, acréscimo e decrescimo

### 4.5 Riscos

- tratar `valorpago` como saldo sem considerar o status do título
- confundir `datavencimento` com `datapagamento`
- usar borderô como título mestre

## 5. Cobrança

### 5.1 Classificação de cobrança

Base oficial observada:

- `dbo.classificacaocobranca`
- apoio em `dbo.cobrador`
- apoio em `dbo.eventocobranca`

Uso:
- classificação por cliente
- carteira por responsável
- apoio ao aging e priorização

### 5.2 Telecobrança

Bases observadas:

- `financeiro.roteirotelecobranca`
- `financeiro.gruporoteirotelecobranca`

Situação atual:
- `financeiro.roteirotelecobranca`: 3 linhas
- `financeiro.gruporoteirotelecobranca`: 1 linha

Uso:
- roteiros
- ordenação
- segmentação de cobrança

### 5.3 Renegociação

Bases observadas:

- `financeiro.renegociacaocontareceber`
- `financeiro.renegociacaocontapagar`

Campos importantes:

- `valororiginal`
- `valorbaixado`
- `valoraberto`
- `totalrenegociado`
- `numeroparcelas`
- `intervaloparcela`
- `datarenegociacao`

Uso:
- renegociação de carteira
- redução de inadimplência
- leitura de descontos e alongamento

## 6. Fluxo financeiro: previsto, realizado, caixa e bancos

### 6.1 Previsto

Tabelas e campos úteis:

- `dbo.contareceber`
- `dbo.contapagar`
- `dbo.formapagamento`
- `dbo.contafinanceira`
- `financeiro.faturamentocontareceber`
- `financeiro.faturamentocontapagar`

### 6.2 Realizado

Tabelas e campos úteis:

- `dbo.contareceber` com `valorrecebido` / `saldoreceber`
- `dbo.contapagar` com `valorpago` / `datapagamento`
- `financeiro.movimentopix`
- `financeiro.reconciliacaobancaria`
- `financeiro.itemreconciliado`

### 6.3 Caixa

Tabelas e campos úteis:

- `dbo.caixaoperador`
- `dbo.depositobancario`
- `dbo.depositobancariodinheiro`
- `dbo.depositobancariochequecliente`
- `dbo.depositobancariochequeempresa`

### 6.4 Bancos

Tabelas e campos úteis:

- `dbo.contafinanceira`
- `dbo.banco`
- `dbo.chequerecebido`
- `dbo.chequeemitido`

### 6.5 Risco de leitura

- vários objetos da camada `financeiro` estão zerados no snapshot atual;
- a fonte mestre de títulos continua sendo `dbo.contareceber` e `dbo.contapagar`;
- não usar conciliação ou remessa como substituto de título.

## 7. Relacionamentos confiáveis para análise financeira

- `dbo.contareceber.codcliente -> dbo.cliente.codcliente`
- `dbo.contapagar.codfornecedor -> dbo.fornecedor.codfornecedor`
- `dbo.contareceber.codcontafinanceira -> dbo.contafinanceira.codcontafinanceira`
- `dbo.contapagar.codcontafinanceira -> dbo.contafinanceira.codcontafinanceira`
- `dbo.classificacaocobranca.codcliente -> dbo.cliente.codcliente`
- `dbo.classificacaocobranca.codcobrador -> dbo.cobrador.codcobrador`
- `dbo.formapagamento.codcontafinanceira -> conta financeira de apoio`
- `financeiro.borderopagamento` e `financeiro.reconciliacaobancaria` como apoio de fluxo, não como origem do título

## 8. Indicadores financeiros de alto valor

### Contas a Receber

- saldo em aberto
- títulos vencidos
- títulos a vencer
- recebimentos no período
- aging
- desconto, juro e multa
- performance por cobrador
- classificação de cobrança

### Contas a Pagar

- saldo a pagar
- vencidos
- pagos no período
- pagamentos por fornecedor
- fluxo de caixa projetado

### Cobrança

- carteira por rota
- carteira por cobrador
- telecobrança por prioridade
- renegociação por faixa

### Fluxo

- previsto x realizado
- caixa x bancos
- PIX x conciliação
- remessa x retorno

## 9. O que não deve ser inferido

- Que `financeiro.*` seja sempre a base mestre do financeiro.
- Que um registro de remessa represente título.
- Que um registro de conciliação represente receita.
- Que saldo bancário represente faturamento.
- Que todo registro do financeiro tenha equivalência 1:1 com cliente e fornecedor em todas as versões.

## 10. Conclusão

O módulo financeiro do Data7 é confiável quando lido como um conjunto:

- `dbo.contareceber` e `dbo.contapagar` como títulos mestres,
- `dbo.classificacaocobranca` e `dbo.cobrador` como camada de cobrança,
- `financeiro.*` como apoio de integração, renegociação, remessa e conciliação,
- `dbo.contafinanceira`, `dbo.banco` e `dbo.depositobancario` como apoio de caixa e bancos.

Para dashboard, os indicadores de maior valor são os de títulos em aberto, vencimento, realização, renegociação, telecobrança, caixa e bancos.

