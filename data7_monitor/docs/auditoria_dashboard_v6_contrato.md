# Auditoria do Dashboard v6 baseada no Contrato Canônico Data7

Data da auditoria: 2026-04-23  
Arquivo auditado: `dashboard_os/app_dashboard_os_v6.py`

## 1. Escopo

Auditoria funcional e semântica do dashboard v6 com base exclusiva em:
- `docs/contrato_canonico_data7.md`
- `docs/instrucoes_codex_data7.md`

Objetivo:
- mapear KPIs, filtros, cruzamentos, datas e textos da v6;
- separar o que está aderente do que está arriscado ou incorreto;
- apontar prioridades reais de refatoração.

## 2. Mapa do fluxo real da v6

Fluxo principal observado:
1. `carregar_base_real()`
2. `render_sidebar(base)`
3. `main()`
4. `aplicar_filtros_centrais(base, filtros)`
5. `render_evidence(base_visao_geral, filtros)`
6. `obter_base_fiscal_visao_geral(base_visao_geral, filtros)`
7. `render_visao_geral(base_visao_geral, filtros, base_fiscal)`
8. `render_debug_panel(...)` opcional
9. `render_operacional()` ou `render_financeiro()`

## 3. Auditoria de KPIs

### 3.1 KPIs operacionais

| KPI | Função | Base usada hoje | Campo(s) | Agregação | Aderência ao contrato |
|---|---|---|---|---|---|
| OS no período | `calcular_kpis_visao_geral` | Operacional | `codordemservico` | `nunique` | Aderente |
| OS em aberto | `calcular_kpis_visao_geral` | Operacional | `status`, `datafaturamento`, `valortotalfaturado` | deduplicação + contagem | Aderente |
| Valor operacional em aberto | `calcular_kpis_visao_geral` | Operacional | `valortotalfaturado` | soma | Aderente |
| Ticket médio por OS | `calcular_kpis_visao_geral` | Operacional | `valortotalfaturado` / `codordemservico` | média derivada | Aderente |

### 3.2 KPIs fiscais oficiais

| KPI | Função | Base usada hoje | Campo(s) | Agregação | Aderência ao contrato |
|---|---|---|---|---|---|
| Faturamento fiscal oficial | `calcular_kpis_fiscais_oficiais` | Fiscal oficial | `valor_total` | soma | Aderente |
| Número de vendas | `calcular_kpis_fiscais_oficiais` | Fiscal oficial | `numero_venda` | `nunique` | Aderente |
| Clientes faturados reais | `calcular_kpis_fiscais_oficiais` | Fiscal oficial | `cliente_nome` | `nunique` | Aderente |
| Ticket médio por venda | `calcular_kpis_fiscais_oficiais` | Fiscal oficial | `valor_total` / `numero_venda` | média derivada | Aderente |

### 3.3 KPIs de apoio com placa

| KPI | Função | Base usada hoje | Campo(s) | Agregação | Aderência ao contrato |
|---|---|---|---|---|---|
| Ticket médio por placa | `calcular_kpis_fiscais_oficiais` | Fiscal oficial com apoio operacional | `valor_total`, `placa_final` | média derivada | Aderente, com risco de cobertura |
| Placas distintas | `calcular_kpis_fiscais_oficiais` | Apoio operacional/fiscal | `placa_final` | `nunique` | Aderente |
| Vendas com placa | `calcular_kpis_fiscais_oficiais` | Apoio operacional/fiscal | `numero_venda`, `placa_final` | `nunique` | Aderente |
| Notas emitidas | `calcular_kpis_fiscais_oficiais` | Fiscal oficial | linhas fiscais | contagem | Aderente |

### 3.4 Indicadores latentes ou pouco usados

Itens calculados mas não exibidos como KPI principal na tela atual:
- `ticket_medio_venda` dentro da estrutura operacional
- `qtd_vendas` dentro da estrutura operacional

Esses campos não violam o contrato, mas merecem revisão para evitar confusão entre leitura operacional e fiscal.

## 4. Auditoria dos filtros

### 4.1 `render_sidebar(base)`

**Base de atuação hoje**
- opções de grupo e cliente derivadas da base operacional já filtrada por período;
- período inicial/final lido da base operacional;
- situação da OS, placa e granularidade apenas como estado de navegação/filtro.

**Aderência ao contrato**
- período: aderente;
- grupo em foco: aderente como filtro operacional, mas depende de taxonomia operacional derivada;
- cliente em foco: aderente;
- status OS: aderente;
- placa: aderente como apoio;
- granularidade: aderente.

**Risco**
- a lista de grupos depende da taxonomia derivada da base operacional, não da dimensão oficial de grupo.
- isso é aceitável se for tratado como regra explícita, mas não pode ser presumido como mesma taxonomia fiscal.

### 4.2 `aplicar_filtros_centrais(base, filtros)`

**Base de atuação hoje**
- operacional.

**Regras**
- filtra por `data_base`
- filtra por `grupo_cliente`
- filtra por `cliente_nome`
- filtra por `status`
- filtra por `tem_placa`

**Aderência ao contrato**
- aderente para o bloco operacional.

### 4.3 `aplicar_filtros_fiscais(base, filtros, base_referencia)`

**Base de atuação hoje**
- fiscal oficial.

**Regras**
- filtra por `data_emissao`
- tenta mapear `grupo_foco` via referência operacional
- filtra `cliente_nome`
- filtra `placa_final`
- não aplica `status` na base fiscal

**Aderência ao contrato**
- período fiscal: aderente;
- cliente: aderente;
- placa: aderente como apoio;
- status: aderente ao não ser aplicado;
- grupo: aderente com ressalva, porque depende de ponte operacional.

**Risco**
- o filtro de grupo pode ignorar correspondência quando o grupo não existir na base fiscal.
- isso deve continuar sendo logado explicitamente para não parecer erro silencioso.

## 5. Auditoria de cruzamentos

### 5.1 `numero_venda`

**Uso oficial**
- chave de cruzamento entre operação e fiscal.

**Aderência**
- aderente no contrato e no código.

### 5.2 `placa_final`

**Uso oficial**
- apoio de vínculo.
- origem operacional.

**Aderência**
- aderente.

**Risco**
- o bloco de placas ainda contém um card de `Notas emitidas`, o que mistura apoio de placa com métrica fiscal pura.

### 5.3 cliente

**Uso oficial**
- cliente operacional e fiscal vêm de `dbo.cliente` via `venda.venda.codcliente`.

**Aderência**
- aderente.

### 5.4 grupo

**Uso oficial**
- grupo operacional é derivado na base master.
- grupo fiscal vem de `dbo.cliente` / `dbo.grupocliente`.

**Aderência**
- aderente com ressalva de taxonomia não 1:1.

## 6. Auditoria de datas

### 6.1 Operacional

Campos usados:
- `data`
- `datafaturamento`
- `datafechamento`

Na prática da v6:
- `data_base` é montada com `datafaturamento`;
- se ausente, cai para `data_abertura`.

**Aderência**
- funcional, mas é uma escolha operacional derivada e não uma data fiscal.

### 6.2 Fiscal

Campo oficial:
- `data_emissao`

**Aderência**
- aderente ao contrato.

### 6.3 Período exibido

Atual:
- `render_filters_summary`
- `render_evidence`
- `render_debug_panel`

**Aderência**
- aderente como leitura do filtro ativo.

**Risco**
- `ultima_data_base` em `render_evidence` vem da base operacional filtrada; isso é correto como dado separado, mas pode ser interpretado como faixa fiscal se o texto não for lido com atenção.

## 7. Auditoria de textos e semântica

### 7.1 Itens corretos

- `OS no período`
- `OS em aberto`
- `Valor operacional em aberto`
- `Ticket médio por OS`
- `Faturamento fiscal oficial`
- `Ticket médio por venda`
- `Cruzamento fiscal / placa`
- `Vínculo de placa`
- `Granularidade temporal`
- `Período efetivo`

### 7.2 Itens incorretos ou arriscados

| Item | Situação | Observação |
|---|---|---|
| `Notas emitidas` dentro de `render_cards_placas_visao_geral` | Arriscado / incorreto semanticamente | Métrica fiscal pura dentro de bloco de placa |
| `base_grupo = ... grupo_cliente == grupo_foco` no sidebar | Arriscado | Depende de taxonomia derivada operacional |
| `cliente_foco` com `contains` em fiscal | Arriscado | Pode gerar correspondência ampla demais |
| `ticket_medio_venda` e `qtd_vendas` operacionais não exibidos | Neutro, mas confuso para manutenção | Podem levar a duplicidade de interpretação |

### 7.3 Itens que precisam refatoração imediata

1. Remover `Notas emitidas` do bloco de placas e mantê-lo apenas no bloco fiscal.
2. Extrair as regras de derivação de grupo para helper explícito e documentado.
3. Revisar o filtro de cliente fiscal para reduzir falsa correspondência por `contains`.
4. Criar uma pequena estrutura central de rótulos da UI para reduzir reaparecimento de texto antigo.

## 8. Classificação final

### 8.1 Itens corretos

- base fiscal oficial como verdade do faturamento;
- base operacional como verdade da OS;
- `numero_venda` como cruzamento principal;
- `placa_final` como apoio;
- período fiscal por `data_emissao`;
- KPIs fiscais principais;
- KPIs operacionais principais;
- debug opcional e oculto por padrão;
- launchers apontando para a v6 atual.

### 8.2 Itens incorretos

- `Notas emitidas` dentro do bloco de placa.

### 8.3 Itens arriscados

- grupo fiscal depender de ponte operacional;
- cliente fiscal usar match amplo;
- `ultima_data_base` operacional poder ser confundida com faixa fiscal;
- indicadores operacionais latentes coexistindo com a leitura fiscal sem destaque claro.

### 8.4 Itens que precisam refatoração imediata

- separação semântica final dos blocos fiscal x placa;
- helper explícito para regra de grupo;
- helper explícito para texto central da UI;
- revisão do filtro fiscal de cliente.

## 9. Prioridade de próximas correções

1. Ajustar a semântica do bloco de placa para remover qualquer métrica fiscal que não pertença ao vínculo.
2. Centralizar textos da interface em um mapa simples de rótulos.
3. Tornar a regra de grupo um helper documentado e auditável.
4. Revisar o filtro fiscal de cliente para reduzir falsos positivos.
5. Manter a auditoria de período e de filtro como parte do fluxo padrão da v6.

