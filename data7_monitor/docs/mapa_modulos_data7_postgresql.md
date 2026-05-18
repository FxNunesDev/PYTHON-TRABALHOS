# Mapa Oficial dos Módulos do Data7 no PostgreSQL

Data da coleta: 2026-04-23  
Base de evidência: PostgreSQL do projeto `data7_monitor` via `db.py` e `.env` oficial  
Escopo: módulos funcionais, schemas, tabelas/views relevantes, campos úteis, usos seguros e riscos

## 1. Premissas oficiais

- Não inferir propriedade de módulo sem evidência em tabela, view, campo ou relacionamento.
- Base fiscal oficial continua sendo a verdade do faturamento.
- Base operacional continua sendo a verdade da OS.
- `numero_venda` segue como ponte confiável entre operação e fiscal.
- `placa_final` é apoio de vínculo, não origem de faturamento.

## 2. Resumo estrutural do banco por domínio

Os módulos visíveis do Data7 não aparecem sempre como schema exclusivo. Em vários casos, o módulo funcional é sustentado por mais de um schema.

### 2.1 Principais schemas com papel funcional observado

- `dbo`: núcleo operacional, cadastro, OS, apoio fiscal e gerencial.
- `venda`: camada comercial e de integração com notas.
- `escritafiscal`: camada fiscal oficial.
- `compra`: domínio de compras.
- `estoque`: domínio de estrutura de estoque.
- `financeiro`: domínio de apoio financeiro, conciliação e remessas.
- `folhalite`: domínio de pessoal / folha.
- `contabil`: regras contábeis e rateios.
- `agente`, `forcavenda`, `dicionario`, `geral`, `customizado`: configurações, automações, parâmetros, regras e apoio funcional.

## 3. Mapa oficial por módulo

### 3.1 Módulo Vendas

**O que controla**
- Venda comercial, itens, parcelas, integrações de canal, documentos relacionados e vínculo com notas.

**Schemas relacionados**
- `venda`
- apoio em `dbo` e `replicacao`

**Tabelas/views mais relevantes**

| Objeto | Linha aproximada | Papel funcional |
|---|---:|---|
| `venda.venda` | 5.169 | cabeçalho comercial da venda |
| `venda.itemvenda` | n/a no inventário resumido | itens da venda |
| `venda.parcelavenda` | n/a no inventário resumido | parcelas e meios de pagamento |
| `venda.notafiscalservicovenda` | 4.827 | ponte venda -> NFS-e |
| `venda.notafiscalvenda` | 1.257 | ponte venda -> NF-e |
| `venda.clientevenda` | n/a | snapshot cadastral do cliente da venda |
| `venda.dadosfretevenda` | n/a | apoio de frete |
| `venda.documentoreferenciadovenda` | n/a | documentos referenciados |
| `venda.vendadadosnotafiscal` | n/a | XML / apoio fiscal |
| `venda.pedidocanalvenda` | n/a | integração de canais |
| `venda.pagamentocanalvenda` | n/a | pagamentos por canal |

**Campos úteis**
- `venda.venda.id`
- `venda.venda.datavenda`
- `venda.venda.situacao`
- `venda.venda.valortotalvenda`
- `venda.venda.codcliente`
- `venda.venda.dataemissaonfe`
- `venda.itemvenda.vendaid`
- `venda.itemvenda.quantidade`
- `venda.itemvenda.valortotal`
- `venda.parcelavenda.vendaid`
- `venda.parcelavenda.valor`
- `venda.parcelavenda.datavencimento`

**O que pode alimentar dashboard**
- Volume de vendas
- Ticket médio por venda
- Conversão comercial
- Parcelamento
- Integrações por canal

**O que não deve ser usado sem validação**
- Tratar item de venda como faturamento fiscal oficial.
- Usar snapshot de cliente de venda como cadastro mestre sem conferência.
- Usar canal de venda como proxy de grupo fiscal.

**Riscos de uso indevido**
- Misturar venda comercial com faturamento fiscal.
- Somar parcelas como receita.
- Inferir nota fiscal apenas pela existência da venda.

### 3.2 Módulo Serviços

**O que controla**
- Ordem de serviço, execução operacional, status, placa, faturamento operacional e apoio de vínculo com venda.

**Schemas relacionados**
- `dbo`
- apoio em `customizado`
- apoio fiscal em `venda` e `escritafiscal`

**Tabelas/views mais relevantes**

| Objeto | Linha aproximada | Papel funcional |
|---|---:|---|
| `dbo.ordemservico` | 6.127 | base operacional oficial |
| `dbo.tipoordemservico` | 1 | classificação operacional |
| `dbo.cliente` | 74 | cliente operacional |
| `dbo.grupocliente` | 2 | grupo operacional |
| `dbo.totalizador_situacao_ordemservico` | view | totalização de OS por situação |
| `dbo.customizado_relatorio_notas_emitidas` | view | apoio histórico de notas emitidas |
| `customizado.faturamentoospecasservicos` | base auxiliar | apoio histórico/fiscal customizado |

**Campos úteis**
- `dbo.ordemservico.codempresa`
- `dbo.ordemservico.codordemservico`
- `dbo.ordemservico.codcliente`
- `dbo.ordemservico.data`
- `dbo.ordemservico.datafaturamento`
- `dbo.ordemservico.datafechamento`
- `dbo.ordemservico.status`
- `dbo.ordemservico.valorservico`
- `dbo.ordemservico.valorproduto`
- `dbo.ordemservico.valortotal`
- `dbo.ordemservico.valortotalfaturado`
- `dbo.ordemservico.placa`
- `dbo.ordemservico.vendaid`
- `dbo.ordemservico.codtipoordemservico`

**O que pode alimentar dashboard**
- OS no período
- OS em aberto
- Valor operacional em aberto
- Ticket médio por OS
- Cobertura operacional

**O que não deve ser usado sem validação**
- Usar `datafaturamento` operacional como data fiscal.
- Usar placa como origem de faturamento.
- Tratar OS como receita fiscal sem passar pela camada fiscal oficial.

**Riscos de uso indevido**
- Confundir faturamento operacional com faturamento fiscal.
- Misturar status operacional com situação fiscal.
- Presumir correspondência 1:1 entre OS, venda e nota.

### 3.3 Módulo Compras

**O que controla**
- Cotação, solicitação, compra, conferência, devolução, faturamento de compra e itens de entrada.

**Schemas relacionados**
- `compra`

**Tabelas/views mais relevantes**

| Objeto | Linha aproximada | Papel funcional |
|---|---:|---|
| `compra.compra` | 669 | cabeçalho da compra |
| `compra.itemcompra` | 1.121 | itens da compra |
| `compra.cotacaocompra` | n/a | cotação |
| `compra.solicitacaocompra` | n/a | solicitação de compra |
| `compra.faturamentocompra` | 668 | faturamento da compra |
| `compra.devolucaocompra` | n/a | devolução |
| `compra.conferenciacega` | n/a | conferência cega |
| `compra.itemfaturamentocompra` | n/a | itens de faturamento |

**Campos úteis**
- `compra.compra.id`
- `compra.compra.codfornecedor`
- `compra.compra.datainclusao`
- `compra.compra.valortotalcompra`
- `compra.itemcompra.compraid`
- `compra.itemcompra.codproduto`
- `compra.itemcompra.quantidade`
- `compra.itemcompra.valortotal`
- `compra.faturamentocompra.data`
- `compra.faturamentocompra.valortotal`

**O que pode alimentar dashboard**
- Volume de compras
- Ticket médio de compra
- Evolução de entrada
- Devoluções
- Compras por fornecedor

**O que não deve ser usado sem validação**
- Usar compra como proxy de faturamento da empresa.
- Usar valor de compra como receita.

**Riscos de uso indevido**
- Misturar custo de aquisição com faturamento.
- Dupla contagem entre compra e faturamento de compra.

### 3.4 Módulo Estoque

**O que controla**
- Estruturas de estoque, código de barras, transferências e saldos de apoio.

**Schemas relacionados**
- `estoque`
- apoio em `dbo`
- apoio em `replicacao`

**Tabelas/views mais relevantes**

| Objeto | Linha aproximada | Papel funcional |
|---|---:|---|
| `estoque.codigobarraproduto` | 0 | vínculo código de barras -> produto |
| `estoque.composicaoproduto` | n/a | composição |
| `estoque.desagregacaoproduto` | n/a | desagregação |
| `estoque.transferenciaestoqueemlote` | 0 | transferência de estoque em lote |
| `dbo.saldoestoque` | 1.381 | saldo operacional consolidado |
| `dbo.acumuladorestoque` | 0 | acumulador de estoque |
| `dbo.contagemestoque` | 0 | contagem de estoque |
| `replicacao.saldoestoque` | 103.031 | réplica/snapshot de saldo |

**Campos úteis**
- `estoque.codigobarraproduto.codproduto`
- `estoque.codigobarraproduto.codigobarra`
- `estoque.transferenciaestoqueemlote.codlocalarmazenagemorigem`
- `estoque.transferenciaestoqueemlote.codlocalarmazenagemdestino`
- `dbo.saldoestoque` como saldo consolidado

**O que pode alimentar dashboard**
- Cobertura de estoque
- Movimentação
- Transferências
- Saldos
- Rastreamento por código de barras

**O que não deve ser usado sem validação**
- Usar saldo de estoque como receita.
- Usar réplica sem confirmar a camada oficial de consolidação.

**Riscos de uso indevido**
- Duplicar saldo entre `dbo` e `replicacao`.
- Tratar transferência como venda.

### 3.5 Módulo Financeiro

**O que controla**
- Títulos a receber, títulos a pagar, renegociação, faturamento financeiro, conciliação, remessa, PIX, telecobrança e apoio bancário.

**Schemas relacionados**
- `dbo`
- `financeiro`
- apoio em `customizado`
- apoio em `geral`

#### 3.5.1 Contas a Receber

**Bases mais importantes**
- `dbo.contareceber`
- `dbo.classificacaocobranca`
- `dbo.eventocobranca`
- `dbo.cobrador`
- `financeiro.contareceberocorrenciabancaria`
- `customizado.vendascontareceber`

**Campos úteis**
- `codcontareceber`
- `numerotitulo`
- `parcela`
- `codcliente`
- `dataemissao`
- `datavencimento`
- `valor`
- `historico`
- `codcobrador`
- `valorrecebido`
- `saldoreceber`

**Uso seguro**
- contas em aberto
- vencidos
- classificação de cobrança
- carteira de recebíveis

#### 3.5.2 Recebimento de Títulos

**Bases mais importantes**
- `financeiro.faturamentocontareceber`
- `financeiro.reconciliacaobancaria`
- `financeiro.movimentopix`
- `dbo.formapagamento`

**Campos úteis**
- `datafaturamento`
- `totalfaturado`
- `totaltitulos`
- `status`
- `valor`
- `dataextrato`
- `saldoinicial`
- `saldofinal`

**Uso seguro**
- faturamento financeiro
- conciliação
- recebimentos
- meios de pagamento

#### 3.5.3 Renegociação de Título

**Bases mais importantes**
- `financeiro.renegociacaocontareceber`
- `financeiro.renegociacaocontapagar`
- `dbo.acessoregraanaliserenegociacaocontareceber`
- `dbo.acessoregraanaliserenegociacaocontapagar`

**Campos úteis**
- `valororiginal`
- `valorbaixado`
- `valoraberto`
- `totalrenegociado`
- `numeroparcelas`
- `datarenegociacao`

**Uso seguro**
- renegociação
- evolução de carteira
- descontos e encargos

#### 3.5.4 Faturamento de Título

**Bases mais importantes**
- `financeiro.faturamentocontareceber`
- `financeiro.faturamentocontapagar`
- `financeiro.faturamentocontarecebergerada`
- `financeiro.faturamentocontapagargerada`

**Uso seguro**
- leitura gerencial de faturamento financeiro
- acompanhamento de títulos gerados

#### 3.5.5 Telecobrança

**Bases mais importantes**
- `financeiro.roteirotelecobranca`
- `financeiro.gruporoteirotelecobranca`
- `dbo.classificacaocobranca`
- `dbo.cobrador`

**Campos úteis**
- `descricao`
- `tipo`
- `ordem`
- `ativo`

**Uso seguro**
- régua de cobrança
- segmentação de carteira

#### 3.5.6 Classificação de Cobrança

**Bases mais importantes**
- `dbo.classificacaocobranca`

**Campos úteis**
- `numerotitulo`
- `parcela`
- `prefixo`
- `codcliente`
- `clientenome`
- `codcobrador`
- `valorclassificar`
- `valorrecebido`
- `saldoreceber`

**Uso seguro**
- aging de cobrança
- priorização de carteira

#### 3.5.7 Contas a Pagar

**Bases mais importantes**
- `dbo.contapagar`
- `financeiro.contapagarocorrenciabancaria`
- `financeiro.borderopagamento`
- `financeiro.retornoremessapagamento`

**Campos úteis**
- `codcontapagar`
- `numerotitulo`
- `parcela`
- `codfornecedor`
- `dataemissao`
- `datavencimento`
- `valor`
- `status`

**Uso seguro**
- títulos a pagar
- remessas
- borderôs

#### 3.5.8 Remessa Bancária

**Bases mais importantes**
- `financeiro.borderopagamento`
- `financeiro.contratobancariopagamento`
- `financeiro.contratobancariocobranca`
- `dbo.contafinanceira`
- `dbo.banco`

**Campos úteis**
- `codborderopagamento`
- `valortotal`
- `situacao`
- `dataremessa`
- `nomearquivoremessa`
- `codcontafinanceira`
- `numerobanco`

**Uso seguro**
- remessa
- retorno
- liquidação

**Riscos gerais do módulo financeiro**
- O schema `financeiro` contém muitas tabelas de apoio e integração; a fonte mestre de títulos operacionais continua em `dbo.contareceber` e `dbo.contapagar`.
- Não inferir receita diretamente de tabelas de remessa, conciliação ou renegociação.
- Não tratar Pix, borderô ou conciliação como faturamento.

### 3.6 Módulo Pessoal

**O que controla**
- Funcionários, folha, lançamentos, cargos, funções, férias e situações funcionais.

**Schemas relacionados**
- `folhalite`

**Tabelas/views mais relevantes**

| Objeto | Linha aproximada | Papel funcional |
|---|---:|---|
| `folhalite.funcionario` | 0 | cadastro de funcionário |
| `folhalite.lancamento` | 0 | lançamentos da folha |
| `folhalite.folha` | 0 | competências de folha |
| `folhalite.cargo` | 0 | cargo |
| `folhalite.funcao` | 0 | função |
| `folhalite.setor` | 0 | setor |

**Campos úteis**
- `codfuncionario`
- `codempresa`
- `codfilial`
- `codfuncao`
- `codcentrocusto`
- `dataadmissao`
- `datademissao`
- `valor`
- `data`
- `codfolha`

**O que pode alimentar dashboard**
- Headcount
- Admissões e desligamentos
- Folha
- Lançamentos

**O que não deve ser usado sem validação**
- Usar folha como receita.
- Misturar custo de pessoal com faturamento.

**Riscos de uso indevido**
- Interpretar lançamento de folha como evento comercial.

### 3.7 Módulo DRE

**O que controla**
- Estrutura gerencial, regras, fórmulas, projeções e apuração de resultado.

**Schemas relacionados**
- `dbo`
- apoio em `customizado`

**Tabelas/views mais relevantes**

| Objeto | Linha aproximada | Papel funcional |
|---|---:|---|
| `dbo.visaogerencial` | 0 | visão gerencial |
| `dbo.calculovisaogerencial` | 0 | cálculo/fórmula da visão |
| `dbo.formulavisaogerencial` | 0 | fórmula |
| `dbo.itemvisaogerencial` | 0 | itens da visão |
| `dbo.apuracaoresultado` | 0 | apuração de resultado |
| `dbo.valorapuracaoresultado` | 0 | valores apurados |
| `dbo.previsaodre` | 2 | previsão de DRE |
| `customizado.relatoriogerencial` | 0 | apoio gerencial customizado |

**Campos úteis**
- `codvisaogerencial`
- `itemvisaogerencial`
- `descricao`
- `formula`
- `instrucaosql`
- `valor`
- `mes`
- `ano`

**O que pode alimentar dashboard**
- DRE gerencial
- margem
- previsão
- resultado por item

**O que não deve ser usado sem validação**
- Usar DRE como fonte primária de faturamento bruto.
- Reutilizar fórmula sem entender a regra de composição.

**Riscos de uso indevido**
- DRE vazio ou parcialmente carregado gerar conclusões erradas.
- Fórmulas dependentes de parâmetros externos sem validação.

### 3.8 Módulo Fiscal

**O que controla**
- Notas fiscais de serviço e produto, itens fiscais, tomadores, eventos fiscais, tributações e vínculos com venda.

**Schemas relacionados**
- `escritafiscal`
- apoio em `venda`
- apoio histórico em `dbo`

**Tabelas/views mais relevantes**

| Objeto | Linha aproximada | Papel funcional |
|---|---:|---|
| `escritafiscal.notafiscalservico` | 4.826 | NFS-e oficial |
| `escritafiscal.notafiscal` | 1.302 | NF-e oficial |
| `escritafiscal.itemnotafiscal` | n/a | itens fiscais de produto |
| `escritafiscal.itemnotafiscalservico` | n/a | itens fiscais de serviço |
| `escritafiscal.tomadorservicoconhecimentotransporte` | n/a | tomador de transporte |
| `venda.notafiscalservicovenda` | 4.827 | ponte venda -> NFS-e |
| `venda.notafiscalvenda` | 1.257 | ponte venda -> NF-e |
| `dbo.customizado_relatorio_notas_emitidas` | view | relatório histórico de notas emitidas |
| `dbo.totalizador_situacao_ordemservico` | view | apoio de totalização operacional/fiscal |

**Campos úteis**
- `escritafiscal.notafiscalservico.id`
- `escritafiscal.notafiscalservico.dataemissao`
- `escritafiscal.notafiscalservico.situacao`
- `escritafiscal.notafiscalservico.valortotalnota`
- `escritafiscal.notafiscal.id`
- `escritafiscal.notafiscal.dataemissao`
- `escritafiscal.notafiscal.situacao`
- `escritafiscal.notafiscal.valortotalnotafiscal`
- `escritafiscal.notafiscal.valorproduto`
- `escritafiscal.notafiscal.valorservico`

**O que pode alimentar dashboard**
- Faturamento fiscal oficial
- Número de vendas
- Clientes faturados reais
- Ticket médio por venda
- Ticket médio por placa
- Notas emitidas

**O que não deve ser usado sem validação**
- Usar data operacional como data fiscal.
- Usar placa como origem do faturamento.
- Usar view histórica customizada como substituta da base fiscal oficial sem validar a query atual.

**Riscos de uso indevido**
- Misturar NFS-e e NF-e sem distinguir origem.
- Tratar nota emitida como OS emitida.

### 3.9 Módulo Configurações

**O que controla**
- Parâmetros, regras, integrações, tarefas automáticas, perfis e comportamentos de aplicativo.

**Schemas relacionados**
- `agente`
- `forcavenda`
- `dicionario`
- `geral`
- `customizado`

**Tabelas/views mais relevantes**

| Objeto | Papel funcional |
|---|---|
| `agente.tarefa` | tarefa/automação |
| `agente.etapatarefa` | etapas de tarefa |
| `agente.configuracaotelegram` | integração Telegram |
| `agente.configuracaoenviosms` | integração SMS |
| `agente.configuracaoenviadoremail` | integração e-mail |
| `forcavenda.configuracao` | parâmetros do frente de venda |
| `forcavenda.parametro` | parâmetros do módulo |
| `forcavenda.regraanalisepedido` | regra de análise de pedido |
| `dicionario.parametroconsultasql` | parâmetros de consulta SQL |
| `dicionario.opcoesparametroconsultasql` | opções de parâmetros SQL |
| `geral.parametroapi` | configuração de API |
| `geral.listatabela` | catálogo de tabelas listadas |
| `customizado.configuracaocotacao` | configuração de cotação |
| `customizado.parametrousuario` | parâmetros por usuário |
| `customizado.perfil` | perfil de acesso |

**Campos úteis**
- `descricao`
- `ativo`
- `ordem`
- `valor`
- `nome`
- `tipo`
- `clientid`
- `clientsecret`
- `applicationkey`

**O que pode alimentar dashboard**
- Estado de integração
- Parâmetros de comportamento
- Configurações de automação
- Catálogo de parâmetros

**O que não deve ser usado sem validação**
- Usar parâmetro de configuração como indicador de negócio.
- Inferir regra funcional apenas por nome de parâmetro.

**Riscos de uso indevido**
- Misturar metadados de configuração com dado analítico.

## 4. Relações oficiais principais

- `dbo.ordemservico.vendaid -> venda.venda.id`
- `venda.notafiscalservicovenda.vendaid -> venda.venda.id`
- `venda.notafiscalservicovenda.notafiscalservicoid -> escritafiscal.notafiscalservico.id`
- `venda.notafiscalvenda.vendaid -> venda.venda.id`
- `venda.notafiscalvenda.notafiscalid -> escritafiscal.notafiscal.id`
- `dbo.ordemservico.codcliente -> dbo.cliente.codcliente`
- `dbo.cliente.codgrupocliente -> dbo.grupocliente.codgrupocliente`

## 5. O que pode alimentar dashboard com segurança

- Operação:
  - OS no período
  - OS em aberto
  - valor operacional em aberto
  - ticket médio por OS
- Vendas:
  - volume de vendas
  - ticket médio por venda
  - parcelas e meios de pagamento
- Fiscal:
  - faturamento fiscal oficial
  - número de vendas
  - clientes faturados reais
  - ticket médio por placa
- Financeiro:
  - títulos a receber
  - títulos a pagar
  - renegociação
  - conciliação
  - telecobrança
- Estoque:
  - saldo
  - movimento
  - código de barras
- Pessoal:
  - headcount
  - folha
- DRE:
  - visão gerencial
  - previsão
  - apuração

## 6. O que não deve ser presumido

- Que todo grupo operacional exista literalmente na camada fiscal.
- Que toda OS tenha nota.
- Que toda nota tenha OS.
- Que placa seja origem de faturamento.
- Que custo seja receita.
- Que configuração seja dado analítico.

## 7. Próximas análises recomendadas

1. Mapear com mais detalhe a taxonomia de grupos entre operacional e fiscal.
2. Auditar os principais campos de status em `dbo.ordemservico`, `venda.venda` e `escritafiscal.notafiscal*`.
3. Detalhar os subfluxos financeiros com foco em títulos e cobrança.
4. Validar a camada de estoque para evitar dupla contagem entre `dbo` e `replicacao`.
5. Revisar o uso de DRE antes de transformá-lo em indicador de dashboard.

