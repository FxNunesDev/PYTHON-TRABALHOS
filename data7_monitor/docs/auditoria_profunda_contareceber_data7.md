# Auditoria profunda de dbo.contareceber - Data7

## Objetivo
Validar t?tulo a t?tulo a regra real da carteira de Contas a Receber do Data7 e identificar por que o dashboard antigo somava valores fora da carteira ativa.

## Refer?ncia num?rica validada
- Carteira em aberto esperada: **R$ 187.225,34**
- Em atraso esperado: **R$ 69.433,78**

## Regra confirmada
- Carteira ativa = `status in ('A', 'P')`
- Em atraso = carteira ativa com `datavencimento < date '2026-04-24'`
- Saldo usado = `coalesce(saldoreceber, valor - coalesce(valorrecebido, 0))`
- `status = C` e `status = B` n?o entram na carteira ativa

## Resumo por status da dbo.contareceber
| codigo | traducao executiva | grupo | linhas | valor original | valor recebido | saldo calculado | menor vencimento | maior vencimento | observacao operacional |
|---|---|---|---:|---:|---:|---:|---|---|---|
| A | Em aberto | Carteira aberta | 284 | R$ 181.388,78 | R$ 0,00 | R$ 181.388,78 | 31/08/2025 | 24/05/2026 | Carteira ativa. |
| B | Baixado | Quitado | 5657 | R$ 3.737.647,23 | R$ 3.730.937,19 | R$ 0,00 | 09/06/2025 | 23/05/2026 | Fora da carteira ativa. |
| C | Cancelado | Encerrado | 79 | R$ 171.626,70 | R$ 0,00 | R$ 171.626,70 | 26/06/2025 | 23/05/2026 | Fora da carteira ativa. |
| P | Parcial | Carteira aberta | 8 | R$ 13.289,52 | R$ 7.452,96 | R$ 5.836,56 | 06/02/2026 | 04/04/2026 | Carteira ativa com saldo residual. |

## Queries exatas que reproduzem os n?meros reais
```sql
select sum(coalesce(saldoreceber, valor - coalesce(valorrecebido,0))) as carteira_aberta
from dbo.contareceber
where status in ('A','P');
```
- Resultado esperado: `R$ 187.225,34`

```sql
select sum(coalesce(saldoreceber, valor - coalesce(valorrecebido,0))) as atraso
from dbo.contareceber
where status in ('A','P')
  and datavencimento::date < date '2026-04-24';
```
- Resultado esperado: `R$ 69.433,78`

## Diferen?a entre a f?rmula antiga e a f?rmula correta
| indicador | f?rmula antiga (saldo positivo) | f?rmula correta | diferen?a |
|---|---:|---:|---:|
| em aberto | R$ 358.852,04 | R$ 187.225,34 | R$ 171.626,70 |
| em atraso | R$ 239.984,48 | R$ 69.433,78 | R$ 170.550,70 |

## Amostras reais por cen?rio
### status_A
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5928 | 55 | BRK AMBIENTAL | A | 20/04/2026 |  | R$ 16.265,00 | R$ 0,00 | R$ 16.265,00 | R$ 16.265,00 | Carteira ativa. |
| 5696 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 |  | R$ 4.840,00 | R$ 0,00 | R$ 4.840,00 | R$ 4.840,00 | Carteira ativa. |
| 5693 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | A | 06/05/2026 |  | R$ 3.620,00 | R$ 0,00 | R$ 3.620,00 | R$ 3.620,00 | Carteira ativa. |
| 5689 | 5 | UNIDAS LOCAÇÃO | A | 06/05/2026 |  | R$ 3.530,00 | R$ 0,00 | R$ 3.530,00 | R$ 3.530,00 | Carteira ativa. |
| 5626 | 5 | UNIDAS LOCAÇÃO | A | 30/04/2026 |  | R$ 3.315,00 | R$ 0,00 | R$ 3.315,00 | R$ 3.315,00 | Carteira ativa. |
| 5455 | 5 | UNIDAS LOCAÇÃO | A | 19/04/2026 |  | R$ 3.220,00 | R$ 0,00 | R$ 3.220,00 | R$ 3.220,00 | Carteira ativa. |
| 5415 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | A | 19/04/2026 |  | R$ 3.090,00 | R$ 0,00 | R$ 3.090,00 | R$ 3.090,00 | Carteira ativa. |
| 5595 | 2 | MOVIDA CD MOVIDA | A | 30/04/2026 |  | R$ 3.090,00 | R$ 0,00 | R$ 3.090,00 | R$ 3.090,00 | Carteira ativa. |
| 5893 | 5 | UNIDAS LOCAÇÃO | A | 16/05/2026 |  | R$ 3.015,00 | R$ 0,00 | R$ 3.015,00 | R$ 3.015,00 | Carteira ativa. |
| 5822 | 5 | UNIDAS LOCAÇÃO | A | 13/05/2026 |  | R$ 3.000,00 | R$ 0,00 | R$ 3.000,00 | R$ 3.000,00 | Carteira ativa. |

### status_P
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4902 | 5 | UNIDAS LOCAÇÃO | P | 29/03/2026 | 16/03/2026 | R$ 2.950,06 | R$ 100,00 | R$ 2.850,06 | R$ 2.850,06 | Carteira ativa com saldo residual. |
| 5028 | 5 | UNIDAS LOCAÇÃO | P | 04/04/2026 | 13/02/2026 | R$ 4.010,00 | R$ 2.407,50 | R$ 1.602,50 | R$ 1.602,50 | Carteira ativa com saldo residual. |
| 3955 | 5 | UNIDAS LOCAÇÃO | P | 06/02/2026 | 13/02/2026 | R$ 1.315,00 | R$ 900,00 | R$ 415,00 | R$ 415,00 | Carteira ativa com saldo residual. |
| 4447 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | P | 21/03/2026 | 16/03/2026 | R$ 725,00 | R$ 340,00 | R$ 385,00 | R$ 385,00 | Carteira ativa com saldo residual. |
| 4748 | 5 | UNIDAS LOCAÇÃO | P | 20/03/2026 | 13/02/2026 | R$ 500,00 | R$ 250,00 | R$ 250,00 | R$ 250,00 | Carteira ativa com saldo residual. |
| 4904 | 5 | UNIDAS LOCAÇÃO | P | 29/03/2026 | 16/03/2026 | R$ 1.630,00 | R$ 1.430,00 | R$ 200,00 | R$ 200,00 | Carteira ativa com saldo residual. |
| 4939 | 5 | UNIDAS LOCAÇÃO | P | 01/04/2026 | 16/03/2026 | R$ 1.645,00 | R$ 1.545,00 | R$ 100,00 | R$ 100,00 | Carteira ativa com saldo residual. |
| 4338 | 5 | UNIDAS LOCAÇÃO | P | 28/02/2026 | 13/02/2026 | R$ 514,46 | R$ 480,46 | R$ 34,00 | R$ 34,00 | Carteira ativa com saldo residual. |

### status_B
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 646 | 12 | MOVIDA PARTICIPACOES S.A. | B | 23/07/2025 | 18/07/2025 | R$ 51.564,00 | R$ 51.564,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 355 | 12 | MOVIDA PARTICIPACOES S.A. | B | 23/06/2025 | 14/07/2025 | R$ 33.978,00 | R$ 33.978,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 523 | 3 | MOVIDA IMPLANTAÇÃO E DESMOBILIZAÇÃO | B | 26/07/2025 | 01/07/2025 | R$ 33.978,00 | R$ 33.978,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 1366 | 12 | MOVIDA PARTICIPACOES S.A. | B | 11/09/2025 | 16/09/2025 | R$ 28.512,00 | R$ 28.512,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 1450 | 7 | CS BRASIL | B | 17/09/2025 | 19/09/2025 | R$ 28.216,00 | R$ 28.216,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 3247 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | B | 05/01/2026 | 25/11/2025 | R$ 27.410,00 | R$ 27.410,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 692 | 7 | CS BRASIL | B | 09/08/2025 | 22/07/2025 | R$ 27.155,20 | R$ 27.155,20 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 3385 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | B | 09/01/2026 | 04/12/2025 | R$ 26.740,00 | R$ 26.740,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 695 | 7 | CS BRASIL | B | 17/07/2025 | 21/08/2025 | R$ 26.412,00 | R$ 26.412,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 2832 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | B | 15/12/2025 | 04/11/2025 | R$ 26.160,00 | R$ 26.160,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |

### status_C
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 370 | 7 | CS BRASIL | C | 16/07/2025 |  | R$ 27.155,20 | R$ 0,00 | R$ 27.155,20 | R$ 27.155,20 | Fora da carteira ativa. |
| 554 | 7 | CS BRASIL | C | 18/07/2025 |  | R$ 26.412,00 | R$ 0,00 | R$ 26.412,00 | R$ 26.412,00 | Fora da carteira ativa. |
| 922 | 2 | MOVIDA CD MOVIDA | C | 22/08/2025 |  | R$ 15.000,00 | R$ 0,00 | R$ 15.000,00 | R$ 15.000,00 | Fora da carteira ativa. |
| 4536 | 7 | CS BRASIL | C | 21/02/2026 |  | R$ 12.468,00 | R$ 0,00 | R$ 12.468,00 | R$ 12.468,00 | Fora da carteira ativa. |
| 5074 | 55 | BRK AMBIENTAL | C | 05/04/2026 |  | R$ 8.600,00 | R$ 0,00 | R$ 8.600,00 | R$ 8.600,00 | Fora da carteira ativa. |
| 4779 | 6 | FOCO ALUGUEL DE CARROS | C | 27/02/2026 |  | R$ 6.500,00 | R$ 0,00 | R$ 6.500,00 | R$ 6.500,00 | Fora da carteira ativa. |
| 1591 | 30096 | MASTERCARD CREDITO | C | 26/08/2025 |  | R$ 5.715,00 | R$ 0,00 | R$ 5.715,00 | R$ 5.715,00 | Fora da carteira ativa. |
| 556 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | C | 17/08/2025 |  | R$ 4.990,00 | R$ 0,00 | R$ 4.990,00 | R$ 4.990,00 | Fora da carteira ativa. |
| 557 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | C | 17/08/2025 |  | R$ 4.990,00 | R$ 0,00 | R$ 4.990,00 | R$ 4.990,00 | Fora da carteira ativa. |
| 558 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | C | 17/08/2025 |  | R$ 4.990,00 | R$ 0,00 | R$ 4.990,00 | R$ 4.990,00 | Fora da carteira ativa. |

### vencidos
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5928 | 55 | BRK AMBIENTAL | A | 20/04/2026 |  | R$ 16.265,00 | R$ 0,00 | R$ 16.265,00 | R$ 16.265,00 | Carteira ativa. |
| 5455 | 5 | UNIDAS LOCAÇÃO | A | 19/04/2026 |  | R$ 3.220,00 | R$ 0,00 | R$ 3.220,00 | R$ 3.220,00 | Carteira ativa. |
| 5415 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | A | 19/04/2026 |  | R$ 3.090,00 | R$ 0,00 | R$ 3.090,00 | R$ 3.090,00 | Carteira ativa. |
| 4902 | 5 | UNIDAS LOCAÇÃO | P | 29/03/2026 | 16/03/2026 | R$ 2.950,06 | R$ 100,00 | R$ 2.850,06 | R$ 2.850,06 | Carteira ativa com saldo residual. |
| 5447 | 5 | UNIDAS LOCAÇÃO | A | 19/04/2026 |  | R$ 1.900,00 | R$ 0,00 | R$ 1.900,00 | R$ 1.900,00 | Carteira ativa. |
| 4486 | 2 | MOVIDA CD MOVIDA | A | 07/03/2026 |  | R$ 1.800,00 | R$ 0,00 | R$ 1.800,00 | R$ 1.800,00 | Carteira ativa. |
| 5343 | 5 | UNIDAS LOCAÇÃO | A | 16/04/2026 |  | R$ 1.795,00 | R$ 0,00 | R$ 1.795,00 | R$ 1.795,00 | Carteira ativa. |
| 5028 | 5 | UNIDAS LOCAÇÃO | P | 04/04/2026 | 13/02/2026 | R$ 4.010,00 | R$ 2.407,50 | R$ 1.602,50 | R$ 1.602,50 | Carteira ativa com saldo residual. |
| 3335 | 2 | MOVIDA CD MOVIDA | A | 25/12/2025 |  | R$ 1.575,00 | R$ 0,00 | R$ 1.575,00 | R$ 1.575,00 | Carteira ativa. |
| 5347 | 5 | UNIDAS LOCAÇÃO | A | 16/04/2026 |  | R$ 1.545,00 | R$ 0,00 | R$ 1.545,00 | R$ 1.545,00 | Carteira ativa. |
| 5416 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | A | 19/04/2026 |  | R$ 1.350,00 | R$ 0,00 | R$ 1.350,00 | R$ 1.350,00 | Carteira ativa. |
| 4763 | 8 | PLANALTO TRATORES | A | 06/03/2026 |  | R$ 1.280,00 | R$ 0,00 | R$ 1.280,00 | R$ 1.280,00 | Carteira ativa. |

### a_vencer
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5502 | 6 | FOCO ALUGUEL DE CARROS | A | 24/04/2026 |  | R$ 119,00 | R$ 0,00 | R$ 119,00 | R$ 119,00 | Carteira ativa. |
| 5504 | 6 | FOCO ALUGUEL DE CARROS | A | 24/04/2026 |  | R$ 119,00 | R$ 0,00 | R$ 119,00 | R$ 119,00 | Carteira ativa. |
| 5503 | 6 | FOCO ALUGUEL DE CARROS | A | 24/04/2026 |  | R$ 40,00 | R$ 0,00 | R$ 40,00 | R$ 40,00 | Carteira ativa. |
| 5505 | 6 | FOCO ALUGUEL DE CARROS | A | 24/04/2026 |  | R$ 40,00 | R$ 0,00 | R$ 40,00 | R$ 40,00 | Carteira ativa. |
| 5506 | 68 | CONCEBRA | A | 24/04/2026 |  | R$ 40,00 | R$ 0,00 | R$ 40,00 | R$ 40,00 | Carteira ativa. |
| 5507 | 68 | CONCEBRA | A | 24/04/2026 |  | R$ 20,06 | R$ 0,00 | R$ 20,06 | R$ 20,06 | Carteira ativa. |
| 5514 | 2 | MOVIDA CD MOVIDA | B | 24/04/2026 | 30/03/2026 | R$ 965,00 | R$ 965,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5513 | 2 | MOVIDA CD MOVIDA | B | 24/04/2026 | 30/03/2026 | R$ 460,00 | R$ 460,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5511 | 2 | MOVIDA CD MOVIDA | B | 24/04/2026 | 30/03/2026 | R$ 390,00 | R$ 390,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5512 | 2 | MOVIDA CD MOVIDA | B | 24/04/2026 | 30/03/2026 | R$ 1.350,00 | R$ 1.350,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5510 | 2 | MOVIDA CD MOVIDA | B | 24/04/2026 | 30/03/2026 | R$ 30,00 | R$ 30,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5520 | 2 | MOVIDA CD MOVIDA | B | 24/04/2026 | 30/03/2026 | R$ 170,00 | R$ 170,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |

### recebidos
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5808 | 7 | CS BRASIL | B | 28/04/2026 | 24/04/2026 | R$ 1.904,00 | R$ 1.904,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5981 | 2 | MOVIDA CD MOVIDA | B | 23/05/2026 | 24/04/2026 | R$ 1.115,00 | R$ 1.115,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5809 | 7 | CS BRASIL | B | 28/04/2026 | 24/04/2026 | R$ 1.056,00 | R$ 1.056,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5807 | 7 | CS BRASIL | B | 28/04/2026 | 24/04/2026 | R$ 868,00 | R$ 868,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5983 | 2 | MOVIDA CD MOVIDA | B | 23/05/2026 | 24/04/2026 | R$ 485,00 | R$ 485,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5804 | 62 | CS BRASIL FROTAS S.A. | B | 28/04/2026 | 24/04/2026 | R$ 436,00 | R$ 436,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5971 | 3 | MOVIDA IMPLANTAÇÃO E DESMOBILIZAÇÃO | B | 22/05/2026 | 24/04/2026 | R$ 372,00 | R$ 372,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5810 | 7 | CS BRASIL | B | 28/04/2026 | 24/04/2026 | R$ 288,00 | R$ 288,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5976 | 2 | MOVIDA CD MOVIDA | B | 23/05/2026 | 24/04/2026 | R$ 230,00 | R$ 230,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 5963 | 2 | MOVIDA CD MOVIDA | B | 22/05/2026 | 24/04/2026 | R$ 230,00 | R$ 230,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |

### saldo_zero
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 646 | 12 | MOVIDA PARTICIPACOES S.A. | B | 23/07/2025 | 18/07/2025 | R$ 51.564,00 | R$ 51.564,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 355 | 12 | MOVIDA PARTICIPACOES S.A. | B | 23/06/2025 | 14/07/2025 | R$ 33.978,00 | R$ 33.978,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 523 | 3 | MOVIDA IMPLANTAÇÃO E DESMOBILIZAÇÃO | B | 26/07/2025 | 01/07/2025 | R$ 33.978,00 | R$ 33.978,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 1366 | 12 | MOVIDA PARTICIPACOES S.A. | B | 11/09/2025 | 16/09/2025 | R$ 28.512,00 | R$ 28.512,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 1450 | 7 | CS BRASIL | B | 17/09/2025 | 19/09/2025 | R$ 28.216,00 | R$ 28.216,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 3247 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | B | 05/01/2026 | 25/11/2025 | R$ 27.410,00 | R$ 27.410,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 692 | 7 | CS BRASIL | B | 09/08/2025 | 22/07/2025 | R$ 27.155,20 | R$ 27.155,20 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 3385 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | B | 09/01/2026 | 04/12/2025 | R$ 26.740,00 | R$ 26.740,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 695 | 7 | CS BRASIL | B | 17/07/2025 | 21/08/2025 | R$ 26.412,00 | R$ 26.412,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |
| 2832 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | B | 15/12/2025 | 04/11/2025 | R$ 26.160,00 | R$ 26.160,00 | R$ 0,00 | R$ 0,00 | Fora da carteira ativa. |

### saldo_positivo_fora_AP
| id_titulo | codcliente | cliente | status | vencimento | data_recebimento | valor_original | valor_recebido | saldoreceber | saldo_calculado | obs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 370 | 7 | CS BRASIL | C | 16/07/2025 |  | R$ 27.155,20 | R$ 0,00 | R$ 27.155,20 | R$ 27.155,20 | Fora da carteira ativa. |
| 554 | 7 | CS BRASIL | C | 18/07/2025 |  | R$ 26.412,00 | R$ 0,00 | R$ 26.412,00 | R$ 26.412,00 | Fora da carteira ativa. |
| 922 | 2 | MOVIDA CD MOVIDA | C | 22/08/2025 |  | R$ 15.000,00 | R$ 0,00 | R$ 15.000,00 | R$ 15.000,00 | Fora da carteira ativa. |
| 4536 | 7 | CS BRASIL | C | 21/02/2026 |  | R$ 12.468,00 | R$ 0,00 | R$ 12.468,00 | R$ 12.468,00 | Fora da carteira ativa. |
| 5074 | 55 | BRK AMBIENTAL | C | 05/04/2026 |  | R$ 8.600,00 | R$ 0,00 | R$ 8.600,00 | R$ 8.600,00 | Fora da carteira ativa. |
| 4779 | 6 | FOCO ALUGUEL DE CARROS | C | 27/02/2026 |  | R$ 6.500,00 | R$ 0,00 | R$ 6.500,00 | R$ 6.500,00 | Fora da carteira ativa. |
| 1591 | 30096 | MASTERCARD CREDITO | C | 26/08/2025 |  | R$ 5.715,00 | R$ 0,00 | R$ 5.715,00 | R$ 5.715,00 | Fora da carteira ativa. |
| 556 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | C | 17/08/2025 |  | R$ 4.990,00 | R$ 0,00 | R$ 4.990,00 | R$ 4.990,00 | Fora da carteira ativa. |
| 557 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | C | 17/08/2025 |  | R$ 4.990,00 | R$ 0,00 | R$ 4.990,00 | R$ 4.990,00 | Fora da carteira ativa. |
| 558 | 4 | OURO VERDE LOCACAO E SERVICOS S.A | C | 17/08/2025 |  | R$ 4.990,00 | R$ 0,00 | R$ 4.990,00 | R$ 4.990,00 | Fora da carteira ativa. |

## Campos corretos para cada conceito
| conceito | campo / regra correta | observa??o |
|---|---|---|
| saldo aberto | `coalesce(saldoreceber, valor - coalesce(valorrecebido,0))` com `status in ('A','P')` | saldo da carteira ativa |
| valor original | `valor` | valor bruto do t?tulo |
| valor recebido | `valorrecebido` | recebido parcial ou total |
| data de vencimento | `datavencimento` | base para atraso e aging |
| data de baixa/recebimento | `datarecebimento` | se preenchida, indica recebimento |
| cliente | `codcliente` + `dbo.cliente` | nome executivo vem do cadastro |
| t?tulo/parcela | `codcontareceber`, `numerotitulo`, `parcela` | identifica??o da cobran?a |

## O que est? errado no dashboard atual
- `calcular_kpis_receber(...)` usa `saldo_aberto` da base filtrada sem restringir a carteira ativa por status.
- `render_visao_executiva(...)` usa `kpis["carteira_total"]` para o card principal e para a composi??o da carteira.
- O gr?fico de composi??o herda a mesma base ampla e, por isso, tamb?m inclui t?tulos fora da carteira ativa.
- O resumo por status deve ficar apenas como auditoria/debug ou ser removido da vis?o executiva principal.

## Recomenda??o objetiva para a pr?xima sprint
1. Criar uma base derivada de **carteira ativa** (`status in ('A', 'P')`) antes dos KPIs principais.
2. Calcular `carteira_total`, `vencidos`, `a_vencer` e `percentual_vencido` somente sobre a carteira ativa.
3. Manter `status_original` e os c?digos no debug, mas n?o nos KPIs principais.
4. Manter `status B`, `status C` e demais estados fora da carteira aberta.
5. N?o usar ?saldo positivo? isolado como crit?rio de carteira ativa.