# Instruções Operacionais para o Codex - Data7

Este documento resume o padrão oficial do projeto `data7_monitor` para uso obrigatório em futuras sprints.

## O que pode usar

- PostgreSQL como fonte oficial de dados.
- `db.py` para conexão, seguindo o padrão já existente.
- `queries_data7.py` como catálogo de queries oficiais.
- `dashboard_os/app_dashboard_os_v6.py` como dashboard principal atual.
- O contrato canônico em [`contrato_canonico_data7.md`](./contrato_canonico_data7.md).
- Os logs e diagnósticos já presentes no projeto quando forem úteis para validação.

## O que não pode inferir

- Não inferir que base operacional e base fiscal têm a mesma taxonomia.
- Não inferir que toda OS possui nota fiscal.
- Não inferir que toda nota fiscal possui OS.
- Não inferir que placa é origem de faturamento.
- Não inferir novos vínculos sem evidência em query, log ou teste real.
- Não inferir regras de filtro quando a base não suportar o valor escolhido.

## Bases oficiais

### Base operacional
- Origem: `dbo.ordemservico`
- Uso: leitura de OS, status, placa, vínculo operacional, volume operacional.

### Base fiscal oficial
- Origem: `venda.notafiscalservicovenda -> escritafiscal.notafiscalservico`
- Origem: `venda.notafiscalvenda -> escritafiscal.notafiscal`
- Uso: faturamento oficial, notas emitidas, ticket médio fiscal, clientes faturados reais.

### Base de apoio para placa
- Origem: vínculo operacional consolidado por `numero_venda -> placa_final`
- Uso: enriquecimento analítico, ticket por placa, cobertura de placa.

## Regras que devem ser respeitadas sempre

1. O faturamento oficial vem da base fiscal, não da base operacional.
2. A base operacional serve para OS e contexto operacional.
3. `numero_venda` é a chave de cruzamento permitida entre operação e fiscal.
4. `placa_final` é apoio de vínculo, não origem de receita.
5. O período exibido ao usuário deve ser o mesmo período efetivamente aplicado na carga.
6. Se um filtro zerar a base, o motivo deve ser logado.
7. Textos da interface devem ser executivos, curtos e coerentes com a base usada.
8. Não usar fallback silencioso para esconder inconsistência de dados.
9. Qualquer alteração relevante deve preservar o preview da v6 e manter os launchers apontando para o arquivo atual.

## Fluxo de trabalho recomendado para o Codex

1. Ler este documento e o contrato canônico antes de mudar código.
2. Confirmar qual base é oficial para o indicador alvo.
3. Verificar o impacto do filtro em cada base.
4. Registrar logs antes de concluir a mudança.
5. Validar com `py_compile` quando houver alteração em Python.
6. Revisar os launchers `.bat` se a mudança afetar preview/execução.

## Regras de segurança e governança

- Não expor credenciais.
- Não alterar `db.py` nem `.env` sem necessidade clara.
- Não criar regras por aproximação.
- Não simplificar relacionamento sem evidência.
- Não mexer em versões antigas se o foco for a v6 atual.
- Não apontar launcher para arquivo antigo.

## Indicadores canônicos a privilegiar

- OS no período
- OS em aberto
- Valor operacional em aberto
- Ticket médio por OS
- Faturamento fiscal oficial
- Número de vendas
- Clientes faturados reais
- Ticket médio por venda
- Ticket médio por placa
- Placas distintas
- Vendas com placa
- Notas emitidas

## Como agir quando houver conflito

- Se a base fiscal e a base operacional divergirem, a base fiscal continua sendo a verdade do faturamento.
- Se o filtro de grupo não existir literalmente na base fiscal, logar o fato e não inventar correspondência.
- Se o período exibido e o período carregado divergirem, corrigir a origem do valor, não o texto.
- Se a placa não existir, tratar como ausência de vínculo, não como quebra do faturamento.

