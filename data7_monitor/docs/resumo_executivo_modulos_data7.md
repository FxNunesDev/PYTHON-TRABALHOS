# Resumo Executivo - Mapa dos Módulos do Data7

Data da coleta: 2026-04-23

## Visão geral

O PostgreSQL do Data7 mostra um modelo funcional segmentado por domínios, mas nem sempre por schema único. O mapa real indica:

- `dbo` como núcleo operacional e gerencial.
- `venda` como camada comercial e de ponte para notas.
- `escritafiscal` como base fiscal oficial.
- `compra`, `estoque`, `financeiro`, `folhalite`, `contabil`, `agente`, `forcavenda`, `dicionario`, `geral` e `customizado` como domínios e apoios específicos.

## O que é confiável

- A OS oficial está em `dbo.ordemservico`.
- A venda oficial está em `venda.venda`.
- A nota fiscal oficial está em `escritafiscal.notafiscalservico` e `escritafiscal.notafiscal`.
- `numero_venda` é a ponte mais segura entre operação e fiscal.
- `dataemissao` é a data oficial do faturamento fiscal.
- `placa_final` é apoio de vínculo, não origem de receita.
- `dbo.contareceber` e `dbo.contapagar` são as bases mestres de títulos observadas.
- `dbo.visaogerencial` / `dbo.calculovisaogerencial` / `dbo.previsaodre` formam a camada gerencial/DRE disponível.

## O que é arriscado

- Inferir que grupo operacional e grupo fiscal são iguais em todos os casos.
- Usar `contains` amplo para cliente sem controle.
- Tratar placa como receita.
- Usar data operacional no lugar de `dataemissao` para fiscal.
- Considerar `financeiro.*` como base mestre de títulos sem validar o papel de apoio.
- Misturar custo de compra, custo de estoque e receita fiscal.

## O que deve virar regra fixa

- Fiscal sempre usa `escritafiscal`.
- Operação sempre usa `dbo.ordemservico`.
- Venda sempre é ponte comercial.
- Placa sempre é apoio de vínculo.
- Grupo só pode ser filtrado com regra explícita e validada.
- Cliente exige correspondência controlada.
- Qualquer filtro sem correspondência deve ser logado, não inventado.

## O que não deve mais ser inferido

- Toda OS tem nota.
- Toda nota tem OS.
- Toda venda é faturamento fiscal.
- Toda tabela de configuração é fonte analítica.
- Toda réplica representa a origem oficial.

## Módulos com maior potencial de dashboard

1. **Serviços**
   - OS no período
   - OS em aberto
   - ticket médio por OS
   - cobertura operacional

2. **Fiscal**
   - faturamento fiscal oficial
   - número de vendas
   - clientes faturados reais
   - ticket médio por venda
   - ticket médio por placa

3. **Financeiro**
   - títulos a receber
   - títulos a pagar
   - renegociação
   - remessa
   - telecobrança

4. **Vendas**
   - vendas
   - itens
   - parcelas
   - frete
   - integrações de canal

5. **Estoque**
   - saldo
   - transferência
   - códigos de barras

6. **Pessoal**
   - funcionários
   - folha
   - lançamentos

7. **DRE**
   - visão gerencial
   - apuração
   - previsão

8. **Compras**
   - compra
   - solicitação
   - cotação
   - faturamento de compra

9. **Configurações**
   - parâmetros
   - tarefas
   - perfis
   - integrações

## Resumo por módulo

- **Vendas**: módulo comercial e de integração; útil para ticket, parcelas, canais e vínculo com fiscal.
- **Serviços**: módulo operacional central; útil para OS, status, placa e faturamento operacional.
- **Compras**: módulo de abastecimento/custos; útil para análise de entrada e fornecedor.
- **Estoque**: módulo de movimentação e saldo; útil para cobertura e rastreabilidade.
- **Financeiro**: módulo de títulos, conciliação, cobrança e remessa; útil para contas e cobrança.
- **Pessoal**: módulo de folha e RH; útil para headcount e custo de pessoal.
- **DRE**: módulo gerencial; útil apenas com validação das fórmulas e da carga.
- **Fiscal**: verdade do faturamento; base obrigatória para receita oficial.
- **Configurações**: suporte técnico e operacional; não deve ser tratado como dado analítico.

## Próximas ações recomendadas

1. Consolidar os indicadores de dashboard só sobre bases oficiais já validadas.
2. Separar com mais rigor a leitura fiscal da leitura operacional.
3. Validar cada novo filtro diretamente no PostgreSQL antes de virar regra de interface.
4. Tratar o módulo financeiro por subdomínio, principalmente títulos, cobrança e remessa.
5. Rever a camada de DRE antes de expor qualquer indicador gerencial na tela.

