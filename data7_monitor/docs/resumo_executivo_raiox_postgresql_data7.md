# Resumo Executivo - Raio-X PostgreSQL Data7

## O que é confiável

- A base operacional oficial é `dbo.ordemservico`.
- A base fiscal oficial vem de `venda.notafiscalservicovenda -> escritafiscal.notafiscalservico` e `venda.notafiscalvenda -> escritafiscal.notafiscal`.
- `numero_venda` é a chave mais confiável para cruzar operação e fiscal.
- `dataemissao` é a data oficial do faturamento fiscal.
- `placa_final` é apoio operacional de vínculo, não origem de faturamento.
- `cliente` e `grupo` são consistentes na maior parte dos registros comparáveis.

## O que é arriscado

- Filtro de grupo por aproximação textual sem controle.
- Filtro de cliente com match amplo demais.
- Usar placa como origem da receita.
- Usar data operacional como substituta da fiscal.
- Assumir cobertura total de OS com nota.

## O que deve virar regra fixa

- Faturamento oficial sempre fiscal.
- OS sempre operacional.
- `numero_venda` sempre como ponte principal.
- `placa_final` sempre como apoio.
- Divergência entre bases sempre documentada.
- Filtro que não tiver correspondência deve ser logado.

## O que não deve mais ser inferido

- Grupo operacional = grupo fiscal em todos os casos.
- Toda OS tem nota.
- Toda nota tem OS.
- Placa é origem de faturamento.
- `contains` amplo é seguro para cliente.

## Próximas ações recomendadas

1. Usar o contrato canônico como referência obrigatória nas próximas sprints.
2. Manter o dashboard focado em leitura fiscal oficial e vínculo operacional.
3. Refatorar qualquer filtro novo somente após validar na origem PostgreSQL.
4. Revisar indicadores que dependem de placa para deixar claro que são apoio analítico.
5. Registrar qualquer nova descoberta estrutural no raio-x do banco antes de alterar código.

