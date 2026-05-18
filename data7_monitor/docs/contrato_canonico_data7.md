# Contrato Canônico Data7

Versão inicial oficial para orientar dashboard, rotinas de validação e futuras instruções do Codex.

## 1. Propósito

Este documento registra o padrão real observado no projeto `data7_monitor` a partir das queries oficiais, dos módulos de contexto já existentes e das validações executadas no PostgreSQL.

Regras-base:
- a base fiscal oficial é a verdade do faturamento;
- a base operacional é a verdade das OS;
- o cruzamento `numero_venda -> placa_final` é um vínculo de apoio, não a origem do faturamento;
- relacionamento sem evidência não deve ser presumido;
- filtro que não exista em uma base não deve gerar regra nova silenciosa.

## 2. Mapa oficial das fontes de dados

### 2.1 Base operacional oficial

**Fonte principal:** `QUERY_BASE_MASTER_DADOS_V6` em [`queries_data7.py`](../queries_data7.py)

**Tabela raiz:** `dbo.ordemservico`

**Campos operacionais relevantes**

| Campo | Origem | Uso oficial |
|---|---|---|
| `codordemservico` | `dbo.ordemservico` | Chave primária operacional da OS |
| `codcliente` | `dbo.ordemservico` | Vínculo com cliente |
| `data` | `dbo.ordemservico` | Data de abertura/registro operacional |
| `datafaturamento` | `dbo.ordemservico` | Data operacional de faturamento da OS |
| `datafechamento` | `dbo.ordemservico` | Data de encerramento da OS |
| `status` | `dbo.ordemservico` | Situação operacional da OS |
| `placa` / `placa_os` | `dbo.ordemservico` | Placa informada na OS |
| `placa_final` | normalização da placa da OS | Placa consolidada para análise |
| `nomecliente` | `dbo.ordemservico` | Nome operacional do cliente |
| `vendaid` | `dbo.ordemservico` | Vínculo com venda |
| `numero_venda` | `COALESCE(v.id, os.vendaid)` | Chave de cruzamento com a camada fiscal |
| `grupo_cliente` | `dbo.cliente` + `dbo.grupocliente` | Grupo operacional do cliente |

**Dimensões operacionais relacionadas**
- `dbo.cliente`
- `dbo.grupocliente`
- `dbo.tipoordemservico`
- `venda.venda`

### 2.2 Base fiscal oficial

**Fonte principal:** `QUERY_BASE_FISCAL_OFICIAL_V16` em [`queries_data7.py`](../queries_data7.py)

**Fontes fiscais raiz**
- `venda.notafiscalservicovenda -> escritafiscal.notafiscalservico`
- `venda.notafiscalvenda -> escritafiscal.notafiscal`

**Campos fiscais relevantes**

| Campo | Origem | Uso oficial |
|---|---|---|
| `numero_venda` | `COALESCE(v.id, nsv.vendaid)` / `COALESCE(v.id, nfv.vendaid)` | Chave fiscal de cruzamento |
| `data_emissao` | `nfs.dataemissao` / `nf.dataemissao` | Data oficial do faturamento fiscal |
| `codcliente` | `venda.venda` | Vínculo com cliente |
| `cliente_nome` | `dbo.cliente` | Nome usado na leitura fiscal |
| `nome_cliente_cadastro` | `dbo.cliente` | Nome cadastral do cliente |
| `nomefantasia` | `dbo.cliente` | Nome fantasia do cliente |
| `grupo_cliente` | `dbo.cliente` + `dbo.grupocliente` | Grupo fiscal do cliente |
| `situacao` | regra da query fiscal | Situação fiscal da nota |
| `situacao_operacional` | `dbo.ordemservico -> dbo.tipoordemservico` | Situação operacional associada à venda |
| `origem_fiscal` | regra da query fiscal | Identifica NFS-e ou NF-e |
| `valor_servico` | `nfs` | Valor de serviço |
| `valor_peca` | `nf` | Valor de peça |
| `valor_total` | `nfs` / `nf` | Verdade do faturamento fiscal |

**Bases fiscais de entrada**
- serviço: NFS-e
- peça: NF-e

### 2.3 Base de apoio para placa

**Fonte de apoio:** vínculo operacional já consolidado na base master e no espelho fiscal.

**Regra**
- a placa não é origem do faturamento fiscal;
- a placa serve para enriquecer análise e calcular ticket por placa;
- o cruzamento confiável é `numero_venda -> placa_final`, com apoio da OS consolidada.

## 3. Regras oficiais de relacionamento

### 3.1 OS e venda

**Regra oficial**
- a OS se relaciona com a venda por `vendaid`;
- `numero_venda` é a chave prática de cruzamento entre a camada operacional e a camada fiscal.

**Chaves confiáveis**
- `dbo.ordemservico.vendaid`
- `venda.venda.id`
- `numero_venda`

**Não presumir**
- que toda OS tenha nota fiscal;
- que toda nota fiscal venha de uma OS;
- que o mesmo grupo operacional exista literalmente na camada fiscal.

### 3.2 Venda e nota

**Regra oficial**
- venda com NFS-e: `venda.notafiscalservicovenda -> escritafiscal.notafiscalservico`
- venda com NF-e: `venda.notafiscalvenda -> escritafiscal.notafiscal`

**Data oficial**
- sempre `data_emissao`.

**Valor oficial**
- sempre `valor_total` da camada fiscal.

### 3.3 Nota, cliente e grupo

**Regra oficial**
- cliente e grupo são recuperados por `venda.venda.codcliente -> dbo.cliente -> dbo.grupocliente`.

**Observação**
- a taxonomia de grupos pode variar entre base operacional e base fiscal.
- por isso, filtro de grupo exige validação explícita de correspondência.

### 3.4 Placa

**Regra oficial**
- placa vem da operação;
- a placa consolidada é `placa_final`;
- o vínculo com a fiscal é por `numero_venda`.

**Uso permitido**
- análise de ticket por placa;
- cobertura de placa;
- enriquecimento da leitura fiscal.

**Uso proibido**
- usar placa como origem do faturamento;
- inferir faturamento a partir de placa.

## 4. Regras oficiais de filtro

### 4.1 Filtro de período

**Base operacional**
- atua sobre a base operacional da OS.

**Base fiscal**
- atua sobre `data_emissao` da base fiscal oficial.

**Regra**
- o período exibido ao usuário deve ser o mesmo período efetivamente enviado para a carga fiscal e operacional quando aplicável.

**Comportamento correto**
- a faixa exibida no summary/evidence é a faixa do filtro;
- a última data encontrada na base é um dado separado, não substituto da faixa.

### 4.2 Grupo em foco

**Base operacional**
- grupo atua diretamente onde a taxonomia é operacional.

**Base fiscal**
- grupo só deve ser aplicado com correspondência validada.

**Regra oficial**
- se o grupo selecionado não existir literalmente na base fiscal, não inventar regra nova;
- usar a ponte operacional para enriquecer/validar o cruzamento quando aplicável;
- se não houver correspondência confiável, isso deve ser logado.

### 4.3 Cliente em foco

**Base operacional**
- filtro atua naturalmente na base de OS.

**Base fiscal**
- filtro atua em `cliente_nome` / `nome_cliente_cadastro` / `nomefantasia`, conforme disponibilidade.

**Regra**
- se não houver correspondência confiável, registrar o caso em log.

### 4.4 Placa

**Base operacional**
- placa é nativa da OS.

**Base fiscal**
- placa é apoio de vínculo via `numero_venda -> placa_final`.

**Regra**
- não usar placa para redefinir origem do faturamento.

### 4.5 Status OS

**Base operacional**
- status OS é nativo da camada operacional.

**Base fiscal**
- status operacional só pode aparecer como leitura associada, nunca como substituto da natureza fiscal.

## 5. Dicionário canônico de indicadores

| Indicador | Base oficial | Origem | Campo(s) | Agregação | Observação |
|---|---|---|---|---|---|
| OS no período | Operacional | `dbo.ordemservico` | `codordemservico` | contagem distinta | Volume operacional filtrado |
| OS em aberto | Operacional | `dbo.ordemservico` | `status` | contagem distinta | Apenas leitura operacional |
| Valor operacional em aberto | Operacional | `dbo.ordemservico` | `valor_os`, `status` | soma | Indicador de apoio operacional |
| Ticket médio por OS | Operacional | `dbo.ordemservico` | `valortotal` / `codordemservico` | média derivada | Faturamento dividido por OS |
| Faturamento fiscal oficial | Fiscal oficial | `venda.notafiscalservicovenda`, `venda.notafiscalvenda` | `valor_total` | soma | Verdade do faturamento |
| Número de vendas | Fiscal oficial | `venda.venda` + notas | `numero_venda` | contagem distinta | Consolidado fiscal |
| Clientes faturados reais | Fiscal oficial | `dbo.cliente` | `cliente_nome` | contagem distinta | Clientes com nota válida |
| Ticket médio por venda | Fiscal oficial | `valor_total` / `numero_venda` | `valor_total` | média derivada | Faturamento oficial por venda |
| Ticket médio por placa | Fiscal oficial com apoio operacional | `valor_total` + `placa_final` | `valor_total`, `placa_final` | média derivada | Vínculo de placa não é origem fiscal |
| Placas distintas | Operacional / apoio fiscal | `placa_final` | `placa_final` | contagem distinta | Cobertura por placa |
| Vendas com placa | Operacional / apoio fiscal | `numero_venda` + `placa_final` | ambos | contagem distinta | Vendas com vínculo de placa |
| Notas emitidas | Fiscal oficial | `data_emissao` | `numero_venda` / notas | contagem | Linhas fiscais válidas |

## 6. Pontos ainda incertos

- A taxonomia de `grupo_cliente` entre operacional e fiscal não é 1:1 em todos os cenários.
- O significado de alguns rótulos operacionais pode mudar conforme a tabela de origem e a área de negócio.
- A existência de OS sem nota e de nota sem OS precisa sempre ser validada caso a caso, sem assumir cobertura total.

## 7. Regras de uso para próximas sprints

1. Nunca substituir a base fiscal oficial pela base operacional.
2. Nunca usar placa como origem de faturamento.
3. Sempre validar datas com `data_emissao` para fiscal e com a data operacional correta quando o bloco for operacional.
4. Se um filtro não existir em uma base, não inventar regra: logar e documentar.
5. Alteração de layout não pode quebrar a hierarquia fiscal/operacional.
6. Antes de mudar o dashboard, consultar este contrato canônico.

