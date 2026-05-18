# Raio-X PostgreSQL Data7

Data da coleta: 2026-04-23  
Padrão de conexão: [`db.py`](../db.py) + `.env` do projeto  
Escopo: inventário estrutural, mapa funcional, testes de relacionamento e auditoria de qualidade

## 1. Objetivo

Levantar a estrutura real do PostgreSQL do Data7 com evidência funcional para orientar o dashboard, as análises e as próximas sprints sem inferência.

## 2. Inventário estrutural

### 2.1 Schemas existentes

Foram encontrados 24 schemas não sistêmicos:

- `agente`
- `agricultura`
- `ativofixo`
- `compra`
- `contabil`
- `customizado`
- `datachef`
- `dbo`
- `dicionario`
- `escritafiscal`
- `estoque`
- `financeiro`
- `folhalite`
- `forcavenda`
- `frenteloja`
- `geral`
- `hotel`
- `pcp`
- `pecuaria`
- `public`
- `receituario`
- `registradora`
- `replicacao`
- `venda`

### 2.2 Tabelas e views relevantes

#### Tabelas principais do domínio Data7

| Objeto | Tipo | Linhas aproximadas | Papel funcional |
|---|---|---:|---|
| `dbo.ordemservico` | tabela | 6.127 | base operacional de OS |
| `dbo.cliente` | tabela | 74 | cadastro de cliente |
| `dbo.grupocliente` | tabela | 2 | catálogo de grupos |
| `dbo.tipoordemservico` | tabela | 1 | classificação operacional |
| `venda.venda` | tabela | 5.169 | venda comercial / chave `numero_venda` |
| `venda.notafiscalservicovenda` | tabela | 4.827 | ponte venda -> NFS-e |
| `venda.notafiscalvenda` | tabela | 1.257 | ponte venda -> NF-e |
| `escritafiscal.notafiscalservico` | tabela | 4.826 | nota fiscal de serviço |
| `escritafiscal.notafiscal` | tabela | 1.302 | nota fiscal de produto |

#### Views encontradas no domínio de negócio

| View | Uso observado |
|---|---|
| `dbo.customizado_relatorio_notas_emitidas` | base histórica de relatório de notas emitidas |
| `dbo.totalizador_situacao_ordemservico` | totalização por situação de OS |
| `dbo.parcelavendanfe` | apoio a parcelas de venda/NF-e |
| `dbo.vendarapidamodelo5` | view de apoio comercial/geral |

### 2.3 Colunas e tipos relevantes

#### `dbo.ordemservico`

Tabela extensa com 176 colunas. As colunas relevantes para o contrato canônico são:

| Coluna | Tipo | Uso |
|---|---|---|
| `codempresa` | integer | parte da PK |
| `codordemservico` | integer | chave operacional da OS |
| `codcliente` | integer | vínculo com cliente |
| `data` | timestamp | data de abertura/registro operacional |
| `datafaturamento` | timestamp | data operacional de faturamento |
| `datafechamento` | timestamp | data de fechamento operacional |
| `status` | character varying | situação operacional |
| `valorservico` | numeric | valor operacional de serviço |
| `valorproduto` | numeric | valor operacional de produto |
| `valortotal` | numeric | total operacional da OS |
| `valortotalfaturado` | numeric | total faturado operacional |
| `placa` | character varying | placa informada na OS |
| `nomecliente` | character varying | nome operacional do cliente |
| `vendaid` | bigint | vínculo com venda |
| `codtipoordemservico` | integer | tipo de OS |
| `informacoescomplementares` | character varying | apoio para extração de placa |

#### `dbo.cliente`

Tabela com 164 colunas. Relevantes:

| Coluna | Tipo | Uso |
|---|---|---|
| `codcliente` | integer | PK do cliente |
| `nome` | character varying | nome cadastral |
| `nomefantasia` | character varying | nome fantasia |
| `codgrupocliente` | character varying | vínculo com grupo |
| `codcategoriacliente` | character varying | apoio cadastral |
| `codconceitocliente` | character varying | apoio cadastral |

#### `dbo.grupocliente`

| Coluna | Tipo | Uso |
|---|---|---|
| `codgrupocliente` | character varying | PK do grupo |
| `nome` | character varying | nome do grupo |

#### `dbo.tipoordemservico`

| Coluna | Tipo | Uso |
|---|---|---|
| `codtipoordemservico` | integer | PK do tipo de OS |
| `descricao` | character varying | descrição operacional |

#### `venda.venda`

Tabela com 27 colunas. Relevantes:

| Coluna | Tipo | Uso |
|---|---|---|
| `id` | bigint | PK da venda |
| `datavenda` | date | data comercial da venda |
| `situacao` | character varying | situação comercial |
| `valortotalprodutos` | numeric | total de produtos |
| `valortotalservicos` | numeric | total de serviços |
| `valortotalvenda` | numeric | total da venda |
| `codcliente` | integer | vínculo com cliente |
| `dataemissaonfe` | date | apoio fiscal/comercial |

#### `venda.notafiscalservicovenda`

| Coluna | Tipo | Uso |
|---|---|---|
| `vendaid` | bigint | vínculo com venda |
| `notafiscalservicoid` | bigint | vínculo com nota de serviço |

#### `venda.notafiscalvenda`

| Coluna | Tipo | Uso |
|---|---|---|
| `vendaid` | bigint | vínculo com venda |
| `notafiscalid` | bigint | vínculo com nota de produto |

#### `escritafiscal.notafiscalservico`

Tabela com 30 colunas. Relevantes:

| Coluna | Tipo | Uso |
|---|---|---|
| `id` | bigint | PK da NFS-e |
| `dataemissao` | date | data oficial da nota de serviço |
| `situacao` | character varying | situação fiscal |
| `valortotalnota` | numeric | valor total fiscal |
| `valortotalservico` | numeric | valor total de serviço |

#### `escritafiscal.notafiscal`

Tabela com 102 colunas. Relevantes:

| Coluna | Tipo | Uso |
|---|---|---|
| `id` | bigint | PK da NF-e |
| `dataemissao` | date | data oficial da nota de produto |
| `situacao` | character varying | situação fiscal |
| `valortotalnotafiscal` | numeric | valor total fiscal |
| `valorproduto` | numeric | valor de produto |
| `valorservico` | numeric | valor de serviço |

## 3. Chaves, relacionamentos e índices relevantes

### 3.1 Chaves primárias observadas

- `dbo.ordemservico`: PK composta por `codempresa + codordemservico`
- `dbo.cliente`: PK `codcliente`
- `dbo.grupocliente`: PK `codgrupocliente`
- `dbo.tipoordemservico`: PK `codtipoordemservico`
- `venda.venda`: PK `id`
- `venda.notafiscalservicovenda`: PK composta `vendaid + notafiscalservicoid`
- `venda.notafiscalvenda`: PK composta `vendaid + notafiscalid`
- `escritafiscal.notafiscalservico`: PK `id`
- `escritafiscal.notafiscal`: PK `id`

### 3.2 Chaves estrangeiras e vínculos observados

- `dbo.ordemservico.codcliente -> dbo.cliente.codcliente`
- `dbo.ordemservico.codtipoordemservico -> dbo.tipoordemservico.codtipoordemservico`
- `dbo.ordemservico.vendaid -> venda.venda.id`
- `dbo.cliente.codgrupocliente -> dbo.grupocliente.codgrupocliente`
- `venda.notafiscalservicovenda.vendaid -> venda.venda.id`
- `venda.notafiscalservicovenda.notafiscalservicoid -> escritafiscal.notafiscalservico.id`
- `venda.notafiscalvenda.vendaid -> venda.venda.id`
- `venda.notafiscalvenda.notafiscalid -> escritafiscal.notafiscal.id`

### 3.3 Índices relevantes

- `dbo.ordemservico`: índice em `vendaid`
- `dbo.cliente`: índices de filial e tabela de preço
- `venda.venda`: índice em `codcliente`
- `venda.notafiscalservicovenda`: índices em `vendaid` e `notafiscalservicoid`
- `venda.notafiscalvenda`: índices em `vendaid` e `notafiscalid`
- `escritafiscal.notafiscalservico`: índice em `codtiponotafiscalservico`
- `escritafiscal.notafiscal`: vários índices fiscais e de autorização

## 4. Mapa funcional das entidades principais

### Ordem de serviço

- Entidade operacional central.
- Fonte de status OS, placa, abertura, faturamento operacional e vínculo com venda.
- Data operacional principal: `datafaturamento`, com apoio de `data` e `datafechamento`.

### Venda

- Entidade de ponte entre a operação e o fiscal.
- Chave de cruzamento: `venda.venda.id`.
- Fonte de vínculo para NFS-e e NF-e.

### Nota fiscal de serviço

- Origem fiscal oficial de serviço.
- Data oficial: `dataemissao`.
- Valor oficial: `valortotalservico` ou `valortotalnota`.

### Nota fiscal de produto

- Origem fiscal oficial de produto.
- Data oficial: `dataemissao`.
- Valor oficial: `valortotalnotafiscal` ou `valorproduto`.

### Cliente

- Origem do cadastro comercial e fiscal.
- Chave principal: `codcliente`.

### Grupo

- Catálogo curto e controlado.
- Chave principal: `codgrupocliente`.

### Placa

- Origem operacional, recuperada da OS.
- Apoio de vínculo via `numero_venda -> placa_final`.

### Datas

- Operacional: `data`, `datafaturamento`, `datafechamento`
- Fiscal: `dataemissao`

## 5. Testes de relacionamento reais

### 5.1 OS -> venda

- OS total: `6.127`
- OS com `vendaid`: `5.168`
- OS com venda junta: `5.168`

### 5.2 Venda -> nota fiscal de serviço

- Linhas de relação: `4.825`
- Vendas com NFS-e: `4.799`
- NFS-e distintas: `4.825`
- Join completo nas linhas: `4.825`

### 5.3 Venda -> nota fiscal de produto

- Linhas de relação: `1.257`
- Vendas com NF-e: `1.255`
- NF-e distintas: `1.257`
- Join completo nas linhas: `1.257`

### 5.4 Nota -> cliente / grupo

- Notas testadas: `6.084`
- Notas com cliente: `6.082`
- Notas com cliente join: `6.082`
- Notas com grupo join: `6.082`

### 5.5 Venda -> placa

- Vendas com OS: `5.168`
- Vendas com placa válida via OS: cobertura observada na base preparada, sem vínculo direto fiscal

### 5.6 OS -> placa

- Na base preparada do projeto, `placa_final` válida aparece em `5.915` de `6.127` linhas.
- A origem da placa deve ser tratada como operacional e normalizada.

## 6. Auditoria de qualidade dos dados

### 6.1 Base operacional preparada

Coleta sobre a base preparada pela v6:

- linhas totais: `6.127`
- `numero_venda` nulos: `959`
- `placa_final` válidas: `5.915`
- `data_base` nulas: `0`

### 6.2 Base fiscal preparada

Coleta no período testado `01/04/2026` a `23/04/2026`:

- linhas totais: `375`
- `numero_venda` nulos: `0`
- `placa_final` válidas: `346`
- `placa_final` nulas: `2`
- `data_emissao` nulas: `0`
- `valor_total`: `201703.76`

### 6.3 Inconsistências e ausências observadas

- OS sem nota no corte testado: `970`
- Nota sem OS: `2`
- Venda sem cliente: `0`
- Grupo divergente entre bases, por venda comparável: `0`
- `os_datafaturamento` nulas: `959`
- `nfs.dataemissao` nulas no cruzamento: `2`
- `nf.dataemissao` nulas no cruzamento: `0`
- Vendas sem OS no corte testado: `1`

## 7. Leitura funcional do que é confiável

### Confiável

- `dbo.ordemservico` como base operacional.
- `venda.venda` como ponte entre OS e fiscal.
- `escritafiscal.notafiscalservico` e `escritafiscal.notafiscal` como verdade fiscal.
- `dataemissao` como data oficial fiscal.
- `numero_venda` como cruzamento oficial entre operação e fiscal.
- `cliente` e `grupo` como dimensões derivadas do cadastro.
- `placa_final` como apoio de vínculo operacional.

### Arriscado

- assumir que grupo operacional e fiscal são taxonomicamente idênticos.
- assumir que toda OS tem nota.
- assumir que toda nota tem OS.
- assumir que placa é sempre preenchida no bruto.
- usar `contains` sem controle para cliente e grupo.

### O que deve virar regra fixa

- a base fiscal oficial é a verdade do faturamento;
- a base operacional é a verdade da OS;
- `numero_venda` é o cruzamento principal;
- `placa_final` é apoio, nunca origem de receita;
- o período fiscal usa `dataemissao`;
- ausência de correspondência deve ser logada, não inferida.

### O que não deve mais ser inferido

- vínculo de grupo por aproximação textual sem controle;
- faturamento operacional como substituto do fiscal;
- placa como origem fiscal;
- data operacional como substituto da `dataemissao` fiscal;
- relação direta entre OS e nota sem passar pela venda.

## 8. Riscos técnicos para próximas sprints

1. Taxonomia de grupo pode variar entre áreas.
2. Cliente em filtros pode gerar correspondência larga se o match não for controlado.
3. OS sem nota é um comportamento estrutural, não um erro de dashboard.
4. Notas sem OS existem em número pequeno e exigem tratamento documental.
5. A placa é altamente dependente da qualidade da entrada operacional.

## 9. Direção recomendada

1. Centralizar regras no contrato canônico antes de mexer em qualquer KPI.
2. Se houver dúvida entre leitura operacional e fiscal, priorizar a fiscal para faturamento.
3. Usar a base operacional apenas como apoio de vínculo e de leitura da OS.
4. Manter logs de filtro e de carga sempre que a base zerar ou divergir.
5. Não criar novas regras sem evidência de query.

