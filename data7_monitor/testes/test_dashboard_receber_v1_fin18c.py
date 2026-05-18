from __future__ import annotations

from datetime import date

import pandas as pd

from test_dashboard_receber_v1_fin17 import load_module


def build_movida_april_base(module):
    return pd.DataFrame(
        [
            {
                "codcontareceber": 1,
                "codcliente": 100,
                "cliente_nome": "Movida",
                "grupo_cliente": "Movida",
                "numerotitulo": "T-ATRA",
                "parcela": 1,
                "prefixo": "N",
                "data_vencimento": pd.Timestamp("2026-04-10"),
                "valor_original": 954.00,
                "valor_recebido": 0.0,
                "data_recebimento": pd.NaT,
                "saldo_aberto": 954.00,
                "status_original": "A",
                "cliente_normalizado": module.normalizar_texto("Movida"),
                "status_normalizado": module.normalizar_texto("A"),
                "status_executivo": module.traduzir_status_receber("A"),
                "grupo_status": module.grupo_status_receber("A"),
                "em_aberto": True,
                "vencido": True,
                "a_vencer": False,
                "dias_em_atraso": 15,
            },
            {
                "codcontareceber": 2,
                "codcliente": 100,
                "cliente_nome": "Movida",
                "grupo_cliente": "Movida",
                "numerotitulo": "T-VENC",
                "parcela": 1,
                "prefixo": "N",
                "data_vencimento": pd.Timestamp("2026-04-28"),
                "valor_original": 1000.00,
                "valor_recebido": 0.0,
                "data_recebimento": pd.NaT,
                "saldo_aberto": 1000.00,
                "status_original": "A",
                "cliente_normalizado": module.normalizar_texto("Movida"),
                "status_normalizado": module.normalizar_texto("A"),
                "status_executivo": module.traduzir_status_receber("A"),
                "grupo_status": module.grupo_status_receber("A"),
                "em_aberto": True,
                "vencido": False,
                "a_vencer": True,
                "dias_em_atraso": 0,
            },
            {
                "codcontareceber": 3,
                "codcliente": 100,
                "cliente_nome": "Movida",
                "grupo_cliente": "Movida",
                "numerotitulo": "R-001",
                "parcela": 1,
                "prefixo": "N",
                "data_vencimento": pd.Timestamp("2026-03-20"),
                "valor_original": 105735.26,
                "valor_recebido": 105735.26,
                "data_recebimento": pd.Timestamp("2026-04-25"),
                "saldo_aberto": 0.0,
                "status_original": "B",
                "cliente_normalizado": module.normalizar_texto("Movida"),
                "status_normalizado": module.normalizar_texto("B"),
                "status_executivo": module.traduzir_status_receber("B"),
                "grupo_status": module.grupo_status_receber("B"),
                "em_aberto": False,
                "vencido": False,
                "a_vencer": False,
                "dias_em_atraso": 0,
            },
        ]
    )


def test_mes_atual_separa_periodos_de_carteira_e_recebidos():
    module, _ = load_module()
    base = build_movida_april_base(module)
    carteira = module.obter_carteira_ativa(base)
    filtros = {
        "data_inicio": date(2026, 4, 1),
        "data_final": date(2026, 4, 25),
        "data_inicio_carteira": date(2026, 4, 1),
        "data_final_carteira": date(2026, 4, 30),
        "data_inicio_recebidos": date(2026, 4, 1),
        "data_final_recebidos": date(2026, 4, 25),
        "periodo_rotacao": "Mês atual",
        "grupo_cliente": "Movida",
        "cliente": "Todos os clientes",
        "status": "Todos os status",
        "status_codigo": None,
        "faixa": "Todas",
    }

    carteira_filtrada = module.aplicar_filtros_contas_receber(carteira, filtros)
    recebidos = module.aplicar_filtros_recebidos_periodo(base, filtros)
    kpis = module.calcular_kpis_receber(carteira_filtrada, base, filtros["data_inicio_carteira"], filtros["data_final_carteira"], recebidos)

    assert len(carteira_filtrada) == 2
    assert abs(kpis["carteira_total"] - 1954.00) < 0.01
    assert abs(kpis["vencidos"] - 954.00) < 0.01
    assert abs(kpis["a_vencer"] - 1000.00) < 0.01
    assert abs(kpis["recebidos_periodo"] - 105735.26) < 0.01


def test_helper_obtem_periodos_mes_atual_fechado_para_carteira():
    module, _ = load_module()
    periodo_carteira, periodo_recebidos = module.obter_periodos_receber(
        "Mês atual",
        (date(2026, 4, 1), date(2026, 4, 25)),
        date(2026, 4, 1),
        date(2026, 4, 25),
    )
    assert periodo_carteira == (date(2026, 4, 1), date(2026, 4, 30))
    assert periodo_recebidos == (date(2026, 4, 1), date(2026, 4, 25))


if __name__ == "__main__":
    test_mes_atual_separa_periodos_de_carteira_e_recebidos()
    test_helper_obtem_periodos_mes_atual_fechado_para_carteira()
    print("FIN-18C regression checks passed")
