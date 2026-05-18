from __future__ import annotations

import importlib.util
import inspect
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "dashboard_financeiro" / "app_dashboard_receber_v1.py"


class _FakeState(dict):
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __setattr__(self, name, value):
        self[name] = value

    def __contains__(self, key):
        return dict.__contains__(self, key)


class _FakeSidebar:
    def __init__(self, state: _FakeState):
        self.state = state
        self.selectbox_calls = []

    def markdown(self, *args, **kwargs):
        return None

    def caption(self, *args, **kwargs):
        return None

    def divider(self):
        return None

    def checkbox(self, label, key=None, **kwargs):
        if key is not None and key not in self.state:
            self.state[key] = False
        return bool(self.state.get(key, False))

    def date_input(self, label, key=None, **kwargs):
        value = self.state.get(key)
        if value is None:
            value = date.today()
            if key is not None:
                self.state[key] = value
        return value

    def selectbox(self, label, options, index=0, key=None, **kwargs):
        self.selectbox_calls.append(label)
        value = options[index] if options else None
        if key is not None:
            self.state[key] = value
        return value


class _FakeStreamlit:
    def __init__(self):
        self.session_state = _FakeState()
        self.sidebar = _FakeSidebar(self.session_state)
        self.cache_data = lambda **kwargs: (lambda fn: fn)

    def set_page_config(self, *args, **kwargs):
        return None

    def markdown(self, *args, **kwargs):
        return None

    def caption(self, *args, **kwargs):
        return None

    def write(self, *args, **kwargs):
        return None

    def info(self, *args, **kwargs):
        return None

    def error(self, *args, **kwargs):
        return None

    def metric(self, *args, **kwargs):
        return None

    def columns(self, spec, gap=None):
        class _Col:
            def __enter__(self_inner):
                return self_inner

            def __exit__(self_inner, exc_type, exc, tb):
                return False

            def markdown(self_inner, *args, **kwargs):
                return None

        count = spec if isinstance(spec, int) else len(spec)
        return [_Col() for _ in range(count)]

    def expander(self, *args, **kwargs):
        class _Expander:
            def __enter__(self_inner):
                return self_inner

            def __exit__(self_inner, exc_type, exc, tb):
                return False

        return _Expander()

    def dataframe(self, *args, **kwargs):
        return None

    def plotly_chart(self, *args, **kwargs):
        return None

    def stop(self):
        raise RuntimeError("stop() called unexpectedly")


def load_module():
    fake_streamlit = _FakeStreamlit()
    fake_db = SimpleNamespace(executar_query=lambda *args, **kwargs: pd.DataFrame())
    sys.modules["streamlit"] = fake_streamlit
    sys.modules["db"] = fake_db
    spec = importlib.util.spec_from_file_location("app_dashboard_receber_v1", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    module.st = fake_streamlit
    return module, fake_streamlit


def build_base(module, rows=292, current_month_rows=0):
    hoje = date.today()
    inicio_mes = hoje.replace(day=1)
    mes_anterior = inicio_mes.replace(day=1)
    if inicio_mes.month > 1:
        mes_anterior = inicio_mes.replace(month=inicio_mes.month - 1)
    data = []
    for idx in range(rows):
        vencimento = inicio_mes if idx < current_month_rows else mes_anterior
        saldo = 640.0 if idx < rows - 1 else 985.34
        data.append(
            {
                "codcontareceber": idx + 1,
                "codcliente": (idx % 7) + 1,
                "cliente_nome": f"Cliente {idx % 7}",
                "grupo_cliente": f"Grupo {idx % 3}",
                "numerotitulo": f"T{idx + 1}",
                "parcela": 1,
                "prefixo": "N",
                "data_vencimento": pd.Timestamp(vencimento),
                "valor_original": saldo,
                "valor_recebido": 0.0,
                "data_recebimento": pd.NaT,
                "saldo_aberto": saldo,
                "status_original": "A",
                "cliente_normalizado": module.normalizar_texto(f"Cliente {idx % 7}"),
                "status_normalizado": module.normalizar_texto("A"),
                "status_executivo": module.traduzir_status_receber("A"),
                "grupo_status": module.grupo_status_receber("A"),
                "em_aberto": True,
                "vencido": False,
                "a_vencer": True,
                "dias_em_atraso": 0,
            }
        )
    return pd.DataFrame(data)


def test_carga_total_carteira_ativa_e_kpi_basica():
    module, _ = load_module()
    base = build_base(module)
    carteira = module.obter_carteira_ativa(base)
    assert len(carteira) == 292
    assert module.formatar_brl(float(carteira["saldo_aberto"].sum())) == "R$ 187.225,34"

    kpis = module.calcular_kpis_receber(carteira, base, date.today().replace(day=1), date.today())
    assert abs(kpis["carteira_total"] - 187225.34) < 0.01
    assert kpis["titulo_count"] == 292


def test_periodo_completo_nao_reduz_carteira():
    module, _ = load_module()
    base = build_base(module)
    carteira = module.obter_carteira_ativa(base)
    filtros = {
        "data_inicio": date.today().replace(day=1),
        "data_final": date.today(),
        "periodo_rotacao": "Período completo",
        "grupo_cliente": "Todos os grupos",
        "cliente": "Todos os clientes",
        "status": "Todos os status",
        "status_codigo": None,
        "faixa": "Todas",
    }
    filtrada = module.aplicar_filtros_contas_receber(carteira, filtros)
    assert len(filtrada) == 292
    assert abs(float(filtrada["saldo_aberto"].sum()) - 187225.34) < 0.01


def test_mes_atual_filtra_corretamente():
    module, _ = load_module()
    base = build_base(module, rows=3, current_month_rows=2)
    carteira = module.obter_carteira_ativa(base)
    hoje = date.today()
    filtros = {
        "data_inicio": hoje.replace(day=1),
        "data_final": hoje,
        "periodo_rotacao": "Mês atual",
        "grupo_cliente": "Todos os grupos",
        "cliente": "Todos os clientes",
        "status": "Todos os status",
        "status_codigo": None,
        "faixa": "Todas",
    }
    filtrada = module.aplicar_filtros_contas_receber(carteira, filtros)
    assert len(filtrada) == 2
    assert all(pd.to_datetime(filtrada["data_vencimento"]).dt.month == hoje.month)


def test_textos_e_sidebar_sem_erro_de_encoding_ou_label_vazio():
    module, fake_st = load_module()
    base = build_base(module, rows=5, current_month_rows=2)
    carteira = module.obter_carteira_ativa(base)
    filtros = module.render_sidebar(base, carteira, pd.DataFrame(columns=["clientenome"]))

    all_text = "\n".join(
        [
            inspect.getsource(module.render_sidebar),
            inspect.getsource(module.render_visao_executiva),
            inspect.getsource(module.render_debug_auditoria),
        ]
    )
    assert "?" not in all_text

    for section in module.TEXTOS.values():
        for value in section.values():
            if isinstance(value, str):
                assert "?" not in value
            elif isinstance(value, list):
                assert all("?" not in item for item in value)

    assert all(label for label in fake_st.sidebar.selectbox_calls)
    assert filtros["periodo_rotacao"] in {"Mês atual", "Últimos 7 dias", "Últimos 30 dias", "Período completo", "Personalizado"}


if __name__ == "__main__":
    test_carga_total_carteira_ativa_e_kpi_basica()
    test_periodo_completo_nao_reduz_carteira()
    test_mes_atual_filtra_corretamente()
    test_textos_e_sidebar_sem_erro_de_encoding_ou_label_vazio()
    print("FIN-15 regression checks passed")
