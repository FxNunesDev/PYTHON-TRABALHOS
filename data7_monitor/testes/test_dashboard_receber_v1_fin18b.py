from __future__ import annotations

from datetime import date

import pandas as pd

from test_dashboard_receber_v1_fin17 import build_base, load_module


def build_movida_recebidos(module):
    hoje = pd.Timestamp(date.today())
    return pd.DataFrame(
        [
            {
                "codcontareceber": 11,
                "cliente_nome": "Movida",
                "grupo_cliente": "Movida",
                "cliente_normalizado": module.normalizar_texto("Movida"),
                "numerotitulo": "R100",
                "status_original": "B",
                "data_recebimento": hoje,
                "valor_recebido": 105735.26,
                "tem_vinculo_fiscal": True,
                "nf_cancelada": False,
                "status_fiscal_nota": "Autorizada",
            }
        ]
    )


def test_situacao_a_vencer_nao_zera_recebidos():
    module, _ = load_module()
    base = build_base(module, rows=292, current_month_rows=0)
    carteira = module.obter_carteira_ativa(base)
    filtros = {
        "data_inicio": date.today().replace(day=1),
        "data_final": date.today(),
        "periodo_rotacao": "Mês atual",
        "grupo_cliente": "Movida",
        "cliente": "Todos os clientes",
        "status": "Todos os status",
        "status_codigo": None,
        "faixa": "A vencer",
    }

    carteira_filtrada = module.aplicar_filtros_contas_receber(carteira, filtros)
    recebidos = build_movida_recebidos(module)
    recebidos_filtrados = module.aplicar_filtros_recebidos_periodo(recebidos, filtros)
    kpis = module.calcular_kpis_receber(carteira_filtrada, base, filtros["data_inicio"], filtros["data_final"], recebidos_filtrados)

    assert kpis["carteira_total"] == 0.0
    assert kpis["vencidos"] == 0.0
    assert kpis["a_vencer"] == 0.0
    assert abs(kpis["recebidos_periodo"] - 105735.26) < 0.01


def test_situacao_recebidos_nao_afeta_base_recebida():
    module, _ = load_module()
    recebidos = build_movida_recebidos(module)
    filtros = {
        "data_inicio": date.today().replace(day=1),
        "data_final": date.today(),
        "grupo_cliente": "Movida",
        "cliente": "Todos os clientes",
        "faixa": "Recebidos",
        "status": "Todos os status",
        "status_codigo": None,
        "periodo_rotacao": "Mês atual",
    }

    filtrados = module.aplicar_filtros_recebidos_periodo(recebidos, filtros)
    assert len(filtrados) == 1
    assert abs(float(filtrados["valor_recebido"].sum()) - 105735.26) < 0.01


if __name__ == "__main__":
    test_situacao_a_vencer_nao_zera_recebidos()
    test_situacao_recebidos_nao_afeta_base_recebida()
    print("FIN-18B regression checks passed")
