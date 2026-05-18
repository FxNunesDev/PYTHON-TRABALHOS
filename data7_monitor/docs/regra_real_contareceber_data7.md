# Regra real de Contas a Receber - Data7

## Objetivo
Descobrir a f?rmula real usada pelo Data7 para os indicadores **Em Aberto** e **Em Atraso** na base mestre `dbo.contareceber`, sem infer?ncia e com valida??o num?rica.

## Base oficial
- Tabela mestre: `dbo.contareceber`
- Base de apoio para nome do cliente: `dbo.cliente`
- Data usada para atraso nesta auditoria: `2026-04-24` (corte operacional para reproduzir o valor informado como refer?ncia em `23/04/2026`)

## Campos avaliados
- `valor`
- `valorrecebido`
- `saldoreceber`
- `datavencimento`
- `dataemissao`
- `datarecebimento`
- `status`
- `situacao`
- `codrenegociacaocontareceber`
- `codtitulorecebernegociado`
- `datacancelamento`
- `codmotivocancelamento`
- `codcobrador`
- `codclassificacao`
- `codtipocobranca`

## F?rmula que estava errada no dashboard
A l?gica antiga do MVP tratava como aberto todo t?tulo com saldo positivo, independentemente do status:

```sql
-- formula antiga (errada para o sistema real)
select sum(coalesce(saldoreceber, valor - coalesce(valorrecebido,0)))
from dbo.contareceber
where coalesce(saldoreceber, valor - coalesce(valorrecebido,0)) > 0;
```

### Resultado da f?rmula antiga
- **Em aberto:** `R$ 358,852.04`
- **Em atraso:** `R$ 239,984.48`

Essa regra inclu?a t?tulos com status que n?o fazem parte da carteira operacional aberta do sistema real, especialmente o status `C`.

## F?rmula real encontrada
### Em aberto
O valor real de **Em Aberto** bate exatamente com t?tulos em status `A` e `P`:

```sql
select sum(coalesce(saldoreceber, valor - coalesce(valorrecebido,0))) as em_aberto
from dbo.contareceber
where status in ('A','P');
```

### Resultado
- **Em aberto real:** `R$ 187,225.34`

### Em atraso
O valor real de **Em Atraso** bate com t?tulos em status `A` e `P`, com vencimento anterior ao corte de refer?ncia:

```sql
select sum(coalesce(saldoreceber, valor - coalesce(valorrecebido,0))) as em_atraso
from dbo.contareceber
where status in ('A','P')
  and datavencimento::date < date '2026-04-24';
```

### Resultado
- **Em atraso real:** `R$ 69,433.78`

## Regra final consolidada
- **Em aberto** = t?tulos com `status in ('A','P')`
- **Em atraso** = t?tulos com `status in ('A','P')` e `datavencimento` antes do corte
- **Saldo usado** = `coalesce(saldoreceber, valor - coalesce(valorrecebido,0))`
- **T?tulos cancelados / fora da carteira aberta** n?o entram no KPI de aberto nem no KPI de atraso

## Confer?ncia por status
### Em aberto por status
| status | linhas | saldo |
| --- | --- | --- |
| A | 284 | R$ 181.388,78 |
| P | 8 | R$ 5.836,56 |

### Em atraso por status
| status | linhas | saldo |
| --- | --- | --- |
| A | 101 | R$ 63.597,22 |
| P | 8 | R$ 5.836,56 |

## T?tulos que comp?em o Em Aberto
### Top 20 por saldo
| codcontareceber | numero_titulo | parcela | cliente | status | vencimento | saldo |
| --- | --- | --- | --- | --- | --- | --- |
| 5928 | 7921 | 1 | BRK AMBIENTAL | A | 20/04/2026 | R$ 16.265,00 |
| 5696 | 7729 | 1 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 | R$ 4.840,00 |
| 5693 | 7732 | 1 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 | R$ 3.620,00 |
| 5689 | 7727 | 1 | UNIDAS LOCAÇÃO | A | 06/05/2026 | R$ 3.530,00 |
| 5626 | 7669 | 2 | UNIDAS LOCAÇÃO | A | 30/04/2026 | R$ 3.315,00 |
| 5455 | 7537 | 2 | UNIDAS LOCAÇÃO | A | 19/04/2026 | R$ 3.220,00 |
| 5415 | 7506 | 1 | OURO VERDE LOCACAO E SERVICOS S.A | A | 19/04/2026 | R$ 3.090,00 |
| 5595 | 7655 | 1 | MOVIDA CD MOVIDA | A | 30/04/2026 | R$ 3.090,00 |
| 5893 | 7887 | 2 | UNIDAS LOCAÇÃO | A | 16/05/2026 | R$ 3.015,00 |
| 5822 | 7840 | 1 | UNIDAS LOCAÇÃO | A | 13/05/2026 | R$ 3.000,00 |
| 4902 | 7068 | 1 | UNIDAS LOCAÇÃO | P | 29/03/2026 | R$ 2.850,06 |
| 5694 | 7731 | 1 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 | R$ 2.620,00 |
| 5697 | 7728 | 1 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 | R$ 2.550,00 |
| 5695 | 7730 | 1 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 | R$ 2.440,00 |
| 5891 | 7888 | 2 | OURO VERDE LOCACAO E SERVICOS S.A | A | 16/05/2026 | R$ 2.215,00 |
| 5662 | 7701 | 2 | UNIDAS LOCAÇÃO | A | 02/05/2026 | R$ 2.136,00 |
| 5661 | 7701 | 1 | UNIDAS LOCAÇÃO | A | 02/05/2026 | R$ 2.078,00 |
| 5692 | 7726 | 2 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 | R$ 2.035,00 |
| 5602 | 7670 | 2 | OURO VERDE LOCACAO E SERVICOS S.A | A | 30/04/2026 | R$ 2.030,00 |
| 5644 | 7691 | 1 | BRK AMBIENTAL | A | 02/05/2026 | R$ 2.000,00 |

### Query para listar o conjunto completo
```sql
select
    cr.codcontareceber,
    cr.numerotitulo,
    cr.parcela,
    coalesce(c.nomefantasia, c.nome, concat('Cliente ', cr.codcliente::text)) as cliente,
    cr.status,
    cr.datavencimento::date as vencimento,
    coalesce(cr.saldoreceber, cr.valor - coalesce(cr.valorrecebido,0)) as saldo
from dbo.contareceber cr
left join dbo.cliente c on c.codcliente = cr.codcliente
where cr.status in ('A','P')
order by vencimento, saldo desc;
```

## T?tulos que comp?em o Em Atraso
### Top 20 por saldo
| codcontareceber | numero_titulo | parcela | cliente | status | vencimento | saldo |
| --- | --- | --- | --- | --- | --- | --- |
| 5928 | 7921 | 1 | BRK AMBIENTAL | A | 20/04/2026 | R$ 16.265,00 |
| 5455 | 7537 | 2 | UNIDAS LOCAÇÃO | A | 19/04/2026 | R$ 3.220,00 |
| 5415 | 7506 | 1 | OURO VERDE LOCACAO E SERVICOS S.A | A | 19/04/2026 | R$ 3.090,00 |
| 4902 | 7068 | 1 | UNIDAS LOCAÇÃO | P | 29/03/2026 | R$ 2.850,06 |
| 5447 | 7533 | 2 | UNIDAS LOCAÇÃO | A | 19/04/2026 | R$ 1.900,00 |
| 4486 | 6690 | 1 | MOVIDA CD MOVIDA | A | 07/03/2026 | R$ 1.800,00 |
| 5343 | 7446 | 2 | UNIDAS LOCAÇÃO | A | 16/04/2026 | R$ 1.795,00 |
| 5028 | 7171 | 2 | UNIDAS LOCAÇÃO | P | 04/04/2026 | R$ 1.602,50 |
| 3335 | 5656 | 1 | MOVIDA CD MOVIDA | A | 25/12/2025 | R$ 1.575,00 |
| 5347 | 7447 | 2 | UNIDAS LOCAÇÃO | A | 16/04/2026 | R$ 1.545,00 |
| 5416 | 7506 | 2 | OURO VERDE LOCACAO E SERVICOS S.A | A | 19/04/2026 | R$ 1.350,00 |
| 4763 | 6949 | 2 | PLANALTO TRATORES | A | 06/03/2026 | R$ 1.280,00 |
| 2533 | 4979 | 1 | MOVIDA CD MOVIDA | A | 14/11/2025 | R$ 1.080,00 |
| 4358 | 6574 | 1 | MOVIDA CD MOVIDA | A | 01/03/2026 | R$ 1.065,00 |
| 2667 | 5089 | 1 | MOVIDA CD MOVIDA | A | 21/11/2025 | R$ 1.050,00 |
| 4071 | 6322 | 1 | UNIDAS LOCAÇÃO | A | 14/02/2026 | R$ 1.039,22 |
| 5379 | 7480 | 1 | BRK AMBIENTAL | A | 18/04/2026 | R$ 1.030,00 |
| 4761 | 6950 | 1 | PLANALTO TRATORES | A | 06/03/2026 | R$ 1.000,00 |
| 4880 | 7052 | 1 | FULVIO VENICIUS MARCONE | A | 29/03/2026 | R$ 1.000,00 |
| 2727 | 5139 | 1 | MOVIDA CD MOVIDA | A | 23/11/2025 | R$ 860,00 |

### Query para listar o conjunto completo
```sql
select
    cr.codcontareceber,
    cr.numerotitulo,
    cr.parcela,
    coalesce(c.nomefantasia, c.nome, concat('Cliente ', cr.codcliente::text)) as cliente,
    cr.status,
    cr.datavencimento::date as vencimento,
    coalesce(cr.saldoreceber, cr.valor - coalesce(cr.valorrecebido,0)) as saldo
from dbo.contareceber cr
left join dbo.cliente c on c.codcliente = cr.codcliente
where cr.status in ('A','P')
  and cr.datavencimento::date < date '2026-04-24'
order by vencimento, saldo desc;
```

## Diferen?a objetiva entre a query antiga e a correta
| Indicador | Query antiga | Query correta | Diferen?a |
|---|---:|---:|---:|
| Em aberto | R$ 358,852.04 | R$ 187,225.34 | R$ 171,626.70 |
| Em atraso | R$ 239,984.48 | R$ 69,433.78 | R$ 170,550.70 |

## Conclus?o
A f?rmula correta do Data7 para a carteira de receb?veis n?o ? simplesmente ?saldo positivo?.
O sistema real considera a **situa??o do t?tulo** e s? admite na carteira aberta os status `A` e `P`.
Para atraso, al?m do status, aplica o corte de vencimento.
