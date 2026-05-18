# -*- coding: utf-8 -*-
from __future__ import annotations

from datetime import date
import inspect
from pathlib import Path
import sys
import unicodedata

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import executar_query


st.set_page_config(
    page_title="Data7 Financeiro | Contas a Receber",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)


PAGINA_VISAO_EXECUTIVA = "Visão Executiva"
PAGINA_CONTAS_RECEBER = "Contas a Receber"
PAGINA_AGING = "Aging"
PAGINA_CLIENTES_CRITICOS = "Clientes Críticos"
PAGINA_COBRANCA = "Cobrança"
PAGINA_DEBUG = "Debug/Auditoria"
PAGINA_ENTRADA_DIARIA = "Entrada Diária"

PAGINAS = [
    PAGINA_VISAO_EXECUTIVA,
    PAGINA_CONTAS_RECEBER,
    PAGINA_AGING,
    PAGINA_CLIENTES_CRITICOS,
    PAGINA_ENTRADA_DIARIA,
    PAGINA_COBRANCA,
    PAGINA_DEBUG,
]

TEXTOS = {
    "header": {
        "eyebrow": "Data7 Financeiro",
        "title": "Contas a Receber",
        "subtitle": "Leitura financeira separada da operação e do faturamento fiscal, usando dbo.contareceber como base mestre.",
        "badges": [
            "Base oficial dbo.contareceber",
            "MVP financeiro separado",
            "Sem misturar OS e fiscal",
        ],
    },
    "sidebar": {
        "title": "Navegação",
        "caption": "Filtros globais e acesso às páginas do MVP financeiro.",
        "filters_title": "Filtros globais",
        "filters_caption": "Os filtros abaixo influenciam todas as páginas do app.",
        "source_value": "dbo.contareceber",
        "page_label": "Página",
        "period_label": "Período rápido",
        "custom_period_label": "Período personalizado",
        "group_label": "Grupo de clientes",
        "client_label": "Cliente",
        "status_label": "Status",
        "faixa_label": "Situação da carteira",
        "debug_label": "Modo de depuração",
        "status_hint": "Selecione pelo nome executivo; o código original aparece no debug.",
        "classification_hint": "Classificação de cobrança ainda não tem rótulo confiável para filtro nesta MVP.",
    },
    "executive": {
        "title": "Visão Executiva",
        "caption": "Resumo da carteira de recebíveis com foco em saldo, atraso e realização.",
    },
    "receber": {
        "title": "Contas a Receber",
        "caption": "Títulos filtrados diretamente da base mestre dbo.contareceber.",
    },
    "aging": {
        "title": "Aging",
        "caption": "Faixas de atraso da carteira em aberto.",
    },
    "clientes": {
        "title": "Clientes Críticos",
        "caption": "Ranking dos clientes com maior saldo em atraso e maior atraso.",
    },
    "cobranca": {
        "title": "Cobrança",
        "caption": "Leitura de classificação, telecobrança e apoio de cobrança.",
    },
    "debug": {
        "title": "Debug / Auditoria",
        "caption": "Auditoria da carga, dos filtros e das somas principais.",
    },
    "entrada": {
        "title": "Entrada Diária",
        "caption": "Recebimentos consolidados por data de baixa / recebimento.",
    },
}


def normalizar_texto(valor):
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    texto = str(valor).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
    return " ".join(texto.split())


def formatar_brl(valor):
    if valor is None or pd.isna(valor):
        return "R$ 0,00"
    return f"R$ {float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_decimal_br(valor):
    if valor is None or pd.isna(valor):
        return "0,00"
    return f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_numero(valor):
    if valor is None or pd.isna(valor):
        return "0"
    return f"{int(round(float(valor))):,}".replace(",", ".")


def formatar_data_br(data_valor):
    if data_valor is None or pd.isna(data_valor):
        return ""
    if isinstance(data_valor, pd.Timestamp):
        data_valor = data_valor.to_pydatetime().date()
    if hasattr(data_valor, "strftime"):
        return data_valor.strftime("%d-%m-%Y")
    return str(data_valor)


def normalizar_periodo_receber(periodo, data_min, data_max):
    if pd.isna(data_min):
        data_min = date.today()
    if pd.isna(data_max):
        data_max = date.today()
    data_min = pd.to_datetime(data_min).date()
    data_max = pd.to_datetime(data_max).date()

    if periodo is None:
        return data_min, data_max

    if isinstance(periodo, (list, tuple)):
        valores = [p for p in periodo if p is not None]
        if not valores:
            return data_min, data_max
        if len(valores) == 1:
            valor = valores[0]
            if isinstance(valor, (list, tuple)):
                return normalizar_periodo_receber(valor, data_min, data_max)
            try:
                data_unica = pd.to_datetime(valor).date()
            except Exception:
                return data_min, data_max
            return data_unica, data_unica
        inicio, fim = valores[0], valores[-1]
    else:
        inicio = fim = periodo

    try:
        data_inicio = pd.to_datetime(inicio).date()
    except Exception:
        data_inicio = data_min
    try:
        data_final = pd.to_datetime(fim).date()
    except Exception:
        data_final = data_max

    if data_inicio > data_final:
        data_inicio, data_final = data_final, data_inicio

    data_inicio = max(data_min, min(data_inicio, data_max))
    data_final = max(data_min, min(data_final, data_max))
    data_final = min(data_final, date.today())
    if data_inicio > data_final:
        data_inicio = data_final
    return data_inicio, data_final


def formatar_percentual(valor):
    if valor is None or pd.isna(valor):
        return "0,0%"
    return f"{float(valor) * 100:.1f}%".replace(".", ",")


STATUS_RECEBER_MAP = {
    "A": {"label": "Em aberto", "grupo": "Carteira aberta"},
    "P": {"label": "Parcial", "grupo": "Carteira aberta"},
    "B": {"label": "Baixado", "grupo": "Quitado"},
    "C": {"label": "Cancelado", "grupo": "Encerrado"},
    "R": {"label": "Renegociado", "grupo": "Encerrado"},
}

# A = Em aberto
# P = Parcial
# B = Baixado
# C = Cancelado
# R = Renegociado (se confirmado)


def traduzir_status_receber(codigo):
    if codigo is None or (isinstance(codigo, float) and pd.isna(codigo)):
        return "Sem status"
    codigo = str(codigo).strip().upper()
    info = STATUS_RECEBER_MAP.get(codigo)
    if info:
        return info["label"]
    if not codigo:
        return "Sem status"
    return f"Status desconhecido ({codigo})"


def grupo_status_receber(codigo):
    if codigo is None or (isinstance(codigo, float) and pd.isna(codigo)):
        return "Sem grupo"
    codigo = str(codigo).strip().upper()
    info = STATUS_RECEBER_MAP.get(codigo)
    if info:
        return info["grupo"]
    return "Desconhecido"


def status_receber_para_codigo(rotulo):
    if rotulo is None:
        return None
    rotulo = str(rotulo).strip()
    if rotulo in {"Todos os status", ""}:
        return None
    for codigo, info in STATUS_RECEBER_MAP.items():
        if rotulo == info["label"]:
            return codigo
    if rotulo.startswith("Status desconhecido (") and rotulo.endswith(")"):
        return rotulo[len("Status desconhecido (") : -1].strip().upper()
    if len(rotulo) == 1:
        return rotulo.upper()
    return None


def obter_carteira_ativa(base: pd.DataFrame) -> pd.DataFrame:
    if base.empty:
        return base.copy()
    carteira = base[base["status_original"].isin(["A", "P"])].copy()
    if "saldo_aberto" in carteira.columns:
        carteira = carteira[pd.to_numeric(carteira["saldo_aberto"], errors="coerce").fillna(0) > 0]
    return carteira.copy()


def obter_recebidos_periodo(base: pd.DataFrame, data_inicio: date, data_final: date) -> pd.DataFrame:
    if base.empty:
        return base.copy()
    df = base.copy()
    data_recebimento = pd.to_datetime(df["data_recebimento"], errors="coerce")
    periodo = data_recebimento.between(pd.Timestamp(data_inicio), pd.Timestamp(data_final), inclusive="both")
    df = df[(df["status_original"] == "B") & periodo & (pd.to_numeric(df["valor_recebido"], errors="coerce").fillna(0) > 0)].copy()
    return filtrar_recebidos_validos(df)


def _normalizar_texto_booleano(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    return normalizar_texto(valor)


def _valor_booleano_fiscal(series: pd.Series) -> pd.Series:
    if series.empty:
        return pd.Series(dtype=bool, index=series.index)
    if series.dtype == bool:
        return series.fillna(False)
    texto = series.astype(str).str.strip().str.lower()
    return texto.isin({"1", "t", "true", "sim", "s", "cancelada", "cancelado"})


def _tem_vinculo_fiscal(df: pd.DataFrame) -> pd.Series:
    candidatos = [
        "origem_vinculo_fiscal",
        "origem_fiscal",
        "numero_nota",
        "numero_nota_fiscal",
        "notafiscalid",
        "notafiscalservicoid",
        "codfaturamento",
        "codvenda",
        "vendaid",
        "numero_venda",
        "status_fiscal_nota",
        "situacao_fiscal_nota",
        "situacao_fiscal",
    ]
    presentes = [col for col in candidatos if col in df.columns]
    if not presentes:
        return pd.Series(False, index=df.index)
    mascara = pd.Series(False, index=df.index)
    for coluna in presentes:
        valores = df[coluna]
        if pd.api.types.is_bool_dtype(valores):
            mascara = mascara | valores.fillna(False)
        else:
            texto = valores.astype(str).str.strip().str.lower()
            mascara = mascara | valores.notna() & texto.ne("") & texto.ne("nan") & texto.ne("none")
    return mascara.fillna(False)


def _nf_cancelada_fiscal(df: pd.DataFrame) -> pd.Series:
    candidatos = [
        "nf_cancelada",
        "cancelada",
        "status_fiscal_nota",
        "situacao_fiscal_nota",
        "situacao_fiscal",
    ]
    presentes = [col for col in candidatos if col in df.columns]
    if not presentes:
        return pd.Series(False, index=df.index)
    mascara = pd.Series(False, index=df.index)
    for coluna in presentes:
        valores = df[coluna]
        if pd.api.types.is_bool_dtype(valores):
            mascara = mascara | valores.fillna(False)
        else:
            texto = valores.astype(str).map(normalizar_texto)
            mascara = mascara | texto.str.contains("cancel", na=False)
    return mascara.fillna(False)


def classificar_recebidos_fiscais(df_recebidos: pd.DataFrame) -> pd.DataFrame:
    if df_recebidos.empty:
        df = df_recebidos.copy()
        for coluna, default in [
            ("tem_vinculo_fiscal", False),
            ("nf_cancelada", False),
            ("grupo_validacao_fiscal", "sem_vinculo_fiscal"),
            ("motivo_validacao_fiscal", "sem vínculo fiscal confirmado"),
        ]:
            df[coluna] = pd.Series(dtype=object if isinstance(default, str) else bool, index=df.index)
        return df

    df = df_recebidos.copy()
    df["tem_vinculo_fiscal"] = _tem_vinculo_fiscal(df)
    df["nf_cancelada"] = _nf_cancelada_fiscal(df) & df["tem_vinculo_fiscal"]
    df["grupo_validacao_fiscal"] = np.select(
        [
            df["nf_cancelada"],
            ~df["tem_vinculo_fiscal"],
        ],
        [
            "nf_cancelada",
            "sem_vinculo_fiscal",
        ],
        default="recebido_valido",
    )
    df["motivo_validacao_fiscal"] = np.select(
        [
            df["nf_cancelada"],
            ~df["tem_vinculo_fiscal"],
        ],
        [
            "nf cancelada",
            "sem vínculo fiscal confirmado",
        ],
        default="vínculo fiscal confirmado",
    )
    return df


def filtrar_recebidos_validos(df_recebidos: pd.DataFrame) -> pd.DataFrame:
    df = classificar_recebidos_fiscais(df_recebidos)
    if df.empty:
        return df
    return df[~df["nf_cancelada"]].copy()


def aplicar_filtros_recebidos_periodo(base: pd.DataFrame, filtros: dict) -> pd.DataFrame:
    if base.empty:
        return base.copy()

    df = base.copy()
    data_inicio = filtros.get("data_inicio_recebidos", filtros["data_inicio"])
    data_final = filtros.get("data_final_recebidos", filtros["data_final"])

    if "data_recebimento" not in df.columns:
        log_financeiro("[RECEBIDOS] coluna data_recebimento ausente")
        return pd.DataFrame(columns=df.columns)

    df["data_recebimento"] = pd.to_datetime(df["data_recebimento"], errors="coerce")
    periodo = df["data_recebimento"].dt.date.between(data_inicio, data_final, inclusive="both")
    if "valor_recebido" in df.columns:
        valor_base = pd.to_numeric(df["valor_recebido"], errors="coerce").fillna(0)
    else:
        valor_base = pd.Series(0, index=df.index)
    valor_ok = valor_base > 0
    df = df[(df["status_original"] == "B") & periodo & valor_ok].copy()
    if df.empty:
        log_financeiro(
            f"[RECEBIDOS] {formatar_data_br(data_inicio)}-{formatar_data_br(data_final)} | resultado=vazio"
        )
        return df

    grupo_cliente = filtros.get("grupo_cliente", "Todos os grupos")
    if grupo_cliente and grupo_cliente != "Todos os grupos" and "grupo_cliente" in df.columns:
        grupo_norm = normalizar_texto(grupo_cliente)
        df = df[df["grupo_cliente"].map(normalizar_texto) == grupo_norm]

    cliente = filtros.get("cliente", "Todos os clientes")
    if cliente and cliente != "Todos os clientes" and "cliente_normalizado" in df.columns:
        cliente_norm = normalizar_texto(cliente)
        exatas = df[df["cliente_normalizado"] == cliente_norm]
        if len(exatas) >= 1:
            df = exatas
        else:
            candidatos = df[df["cliente_normalizado"].str.contains(cliente_norm, na=False)]
            if len(candidatos) == 1:
                df = candidatos

    df = filtrar_recebidos_validos(df)
    log_financeiro(
        f"[RECEBIDOS] {formatar_data_br(data_inicio)}-{formatar_data_br(data_final)} | linhas={len(df)}"
    )
    return df


def resumir_entrada_diaria(base: pd.DataFrame, data_inicio: date, data_final: date) -> pd.DataFrame:
    df = obter_recebidos_periodo(base, data_inicio, data_final)
    if df.empty:
        return pd.DataFrame(columns=["Data", "Títulos recebidos", "Valor recebido"])
    agrupado = (
        df.assign(Data=pd.to_datetime(df["data_recebimento"], errors="coerce").dt.date)
        .groupby("Data", dropna=False)
        .agg(
            **{
                "Títulos recebidos": ("codcontareceber", "count"),
                "Valor recebido": ("valor_recebido", "sum"),
            }
        )
        .reset_index()
        .sort_values("Data")
    )
    return agrupado


def log_financeiro(mensagem: str):
    print(f"[FIN RECEBER] {mensagem}", flush=True)


@st.cache_data(show_spinner=False)
def obter_periodo_referencia(base_carteira: pd.DataFrame):
    if base_carteira.empty:
        hoje = date.today()
        return hoje, hoje
    datas_vencimento = pd.to_datetime(base_carteira.get("data_vencimento"), errors="coerce").dropna()
    if datas_vencimento.empty:
        hoje = date.today()
        return hoje, hoje
    data_minima = datas_vencimento.min()
    data_maxima = datas_vencimento.max()
    if pd.isna(data_minima):
        data_minima = date.today()
    if pd.isna(data_maxima):
        data_maxima = date.today()
    data_minima = pd.to_datetime(data_minima).date()
    data_maxima = min(pd.to_datetime(data_maxima).date(), date.today())
    if data_maxima < data_minima:
        data_maxima = data_minima
    return data_minima, data_maxima


def _ultimo_dia_mes(data_base: date) -> date:
    if data_base.month == 12:
        return date(data_base.year, 12, 31)
    proximo_mes = date(data_base.year + (1 if data_base.month == 12 else 0), 1 if data_base.month == 12 else data_base.month + 1, 1)
    return (pd.Timestamp(proximo_mes) - pd.Timedelta(days=1)).date()


def obter_periodos_receber(periodo_rotacao: str, periodo_bruto: tuple[date, date], periodo_min: date, periodo_max: date) -> tuple[tuple[date, date], tuple[date, date]]:
    hoje = date.today()
    if periodo_rotacao == "Mês atual":
        inicio = hoje.replace(day=1)
        fim_carteira = _ultimo_dia_mes(hoje)
        return (inicio, fim_carteira), (inicio, hoje)
    if periodo_rotacao in {"Últimos 7 dias", "Últimos 15 dias", "Últimos 30 dias"}:
        inicio, fim = periodo_bruto
        inicio = max(inicio, periodo_min)
        fim = min(fim, periodo_max)
        return (inicio, fim), (inicio, fim)
    if periodo_rotacao == "Período completo":
        return (periodo_min, periodo_max), (periodo_min, periodo_max)
    inicio, fim = periodo_bruto
    if inicio > fim:
        inicio, fim = fim, inicio
    return (inicio, fim), (inicio, fim)


def aplicar_recorte_periodo_receber(base: pd.DataFrame, data_inicio: date, data_final: date, periodo_rotacao: str) -> pd.DataFrame:
    if base.empty:
        return base.copy()
    if periodo_rotacao == "Período completo":
        log_financeiro(f"[PERÍODO] completo sem recorte | linhas={len(base)}")
        return base.copy()
    df = base.copy()
    periodo = df["data_vencimento"].dt.date.between(data_inicio, data_final, inclusive="both")
    df = df[periodo].copy()
    if df.empty:
        log_financeiro(f"[PERÍODO] {formatar_data_br(data_inicio)}-{formatar_data_br(data_final)} | resultado=vazio")
    else:
        log_financeiro(f"[PERÍODO] {formatar_data_br(data_inicio)}-{formatar_data_br(data_final)} | linhas={len(df)}")
    return df


@st.cache_data(show_spinner=False)
def carregar_base_contas_receber():
    sql = """
        select
            cr.codempresa,
            cr.codcontareceber,
            cr.numerotitulo,
            cr.parcela,
            cr.codtipotitulo,
            cr.prefixo,
            cr.codcliente,
            coalesce(c.nomefantasia, c.nome, concat('Cliente ', cr.codcliente::text)) as cliente_nome,
            c.nomefantasia as cliente_fantasia,
            c.codgrupocliente,
            gc.nome as grupo_cliente,
            cr.dataemissao::date as data_emissao,
            cr.datavencimento::date as data_vencimento,
            cr.valor as valor_original,
            cr.valorrecebido,
            cr.datarecebimento::date as data_recebimento,
            cr.saldoreceber,
            coalesce(cr.saldoreceber, cr.valor - coalesce(cr.valorrecebido, 0)) as saldo_aberto,
            cr.status,
            cr.codcontafinanceira,
            cf.nome as conta_financeira_nome,
            cr.codcobrador,
            cob.nome as cobrador_nome,
            cr.codclassificacao,
            cr.dataclassificacao::date as data_classificacao,
            cr.codcondicaopagamento,
            cr.observacao,
            cr.historico,
            cr.codordemservico,
            cr.codtipooperacaovenda,
            cr.codvendabalcao,
            cr.codorigem,
            cr.codadmfinanceira
        from dbo.contareceber cr
        left join dbo.cliente c on c.codcliente = cr.codcliente
        left join dbo.grupocliente gc on gc.codgrupocliente = c.codgrupocliente
        left join dbo.contafinanceira cf on cf.codcontafinanceira = cr.codcontafinanceira
        left join dbo.cobrador cob on cob.codcobrador = cr.codcobrador
        order by cr.datavencimento, cr.numerotitulo, cr.parcela
    """
    df = executar_query(sql)
    if df.empty:
        return df

    df = df.copy()
    for coluna in ["data_emissao", "data_vencimento", "data_recebimento", "data_classificacao"]:
        if coluna in df.columns:
            df[coluna] = pd.to_datetime(df[coluna], errors="coerce")

    for coluna in ["valor_original", "valorrecebido", "saldo_aberto", "saldoreceber"]:
        if coluna in df.columns:
            df[coluna] = pd.to_numeric(df[coluna], errors="coerce")

    df["valor_original"] = df["valor_original"].fillna(0)
    df["valor_recebido"] = df["valorrecebido"].fillna(0)
    df["saldo_aberto"] = df["saldo_aberto"].fillna(df["valor_original"] - df["valor_recebido"]).fillna(0)
    df["saldo_aberto"] = df["saldo_aberto"].clip(lower=0)
    df["cliente_nome"] = df["cliente_nome"].fillna("Cliente sem nome")
    df["cliente_normalizado"] = df["cliente_nome"].map(normalizar_texto)
    df["status_original"] = df["status"].fillna("Sem status").astype(str).str.strip().str.upper()
    df["status_normalizado"] = df["status_original"].map(normalizar_texto)
    df["status_executivo"] = df["status_original"].map(traduzir_status_receber)
    df["grupo_status"] = df["status_original"].map(grupo_status_receber)
    df["em_aberto"] = df["saldo_aberto"] > 0
    hoje = pd.Timestamp(date.today())
    df["vencido"] = df["em_aberto"] & (df["data_vencimento"] < hoje)
    df["a_vencer"] = df["em_aberto"] & (df["data_vencimento"] >= hoje)
    df["dias_em_atraso"] = np.where(
        df["vencido"],
        (hoje - df["data_vencimento"]).dt.days,
        0,
    )
    df["faixa_aging"] = df.apply(classificar_faixa_aging, axis=1)
    return df


@st.cache_data(show_spinner=False)
def carregar_base_classificacao_cobranca():
    sql = """
        select
            cc.numerotitulo,
            cc.parcela,
            cc.prefixo,
            cc.codcliente,
            cc.clientenome,
            c.codgrupocliente,
            gc.nome as grupo_cliente,
            cc.codcobrador,
            cc.dataemissao::date as data_emissao,
            cc.datavencimento::date as data_vencimento,
            cc.valorclassificar,
            cc.valorjuros,
            cc.valormulta,
            cc.valor,
            cc.valorrecebido,
            cc.saldoreceber,
            cc.taxapermanencia,
            cc.percentualjuro,
            cc.percentualmulta,
            cc.decrescimo,
            cc.acrescimo,
            cc.historico,
            cc.moeda,
            cc.codcontafinanceira
        from dbo.classificacaocobranca cc
        left join dbo.cliente c on c.codcliente = cc.codcliente
        left join dbo.grupocliente gc on gc.codgrupocliente = c.codgrupocliente
        order by cc.datavencimento, cc.numerotitulo, cc.parcela
    """
    df = executar_query(sql)
    if df.empty:
        return df
    df = df.copy()
    for coluna in ["data_emissao", "data_vencimento"]:
        df[coluna] = pd.to_datetime(df[coluna], errors="coerce")
    for coluna in ["valorclassificar", "valorjuros", "valormulta", "valor", "valorrecebido", "saldoreceber", "decrescimo", "acrescimo"]:
        df[coluna] = pd.to_numeric(df[coluna], errors="coerce")
    df["clientenome"] = df["clientenome"].fillna("Cliente sem nome")
    df["cliente_normalizado"] = df["clientenome"].map(normalizar_texto)
    df["grupo_cliente"] = df.get("grupo_cliente", pd.Series(index=df.index, dtype=object)).fillna("Sem grupo")
    return df


@st.cache_data(show_spinner=False)
def carregar_roteiros_telecobranca():
    sql = """
        select
            codroteirotelecobranca,
            descricao,
            tipo,
            codgruporoteirotelecobranca,
            ordem,
            ativo
        from financeiro.roteirotelecobranca
        order by ordem, descricao
    """
    return executar_query(sql)


def classificar_faixa_aging(row):
    if not row.get("vencido", False):
        return "A vencer"
    dias = int(row.get("dias_em_atraso", 0) or 0)
    if dias <= 7:
        return "0 a 7 dias"
    if dias <= 15:
        return "8 a 15 dias"
    if dias <= 30:
        return "16 a 30 dias"
    return "Acima de 30 dias"


def preparar_base_contas_receber(base: pd.DataFrame) -> pd.DataFrame:
    if base.empty:
        return base.copy()
    df = base.copy()
    for coluna in ["data_emissao", "data_vencimento", "data_recebimento", "data_classificacao"]:
        if coluna in df.columns:
            df[coluna] = pd.to_datetime(df[coluna], errors="coerce")
    for coluna in ["valor_original", "valor_recebido", "saldo_aberto", "saldoreceber"]:
        if coluna in df.columns:
            df[coluna] = pd.to_numeric(df[coluna], errors="coerce")
    df["valor_original"] = df["valor_original"].fillna(0)
    df["valor_recebido"] = df["valor_recebido"].fillna(0)
    df["saldo_aberto"] = df["saldo_aberto"].fillna(df["valor_original"] - df["valor_recebido"]).fillna(0).clip(lower=0)
    df["cliente_nome"] = df["cliente_nome"].fillna("Cliente sem nome")
    df["cliente_normalizado"] = df["cliente_nome"].map(normalizar_texto)
    df["status_original"] = df["status_original"].fillna("Sem status")
    df["status_normalizado"] = df["status_original"].map(normalizar_texto)
    df["status_executivo"] = df["status_original"].map(traduzir_status_receber)
    df["grupo_status"] = df["status_original"].map(grupo_status_receber)
    df["em_aberto"] = df["status_original"].isin(["A", "P"]) & (df["saldo_aberto"] > 0)
    hoje = pd.Timestamp(date.today())
    df["vencido"] = df["em_aberto"] & (df["data_vencimento"] < hoje)
    df["a_vencer"] = df["em_aberto"] & (df["data_vencimento"] >= hoje)
    df["dias_em_atraso"] = np.where(
        df["vencido"],
        (hoje - df["data_vencimento"]).dt.days,
        0,
    )
    df["faixa_aging"] = df.apply(classificar_faixa_aging, axis=1)
    return df


def aplicar_filtros_contas_receber(base: pd.DataFrame, filtros: dict) -> pd.DataFrame:
    if base.empty:
        return base.copy()

    df = base.copy()
    total_original = float(pd.to_numeric(df["valor_original"], errors="coerce").fillna(0).sum())
    total_aberto = float(pd.to_numeric(df["saldo_aberto"], errors="coerce").fillna(0).sum())
    log_financeiro(
        f"[CARGA] linhas={len(df)} | valor_original={formatar_decimal_br(total_original)} | saldo={formatar_decimal_br(total_aberto)}"
    )

    data_inicio = filtros.get("data_inicio_carteira", filtros["data_inicio"])
    data_final = filtros.get("data_final_carteira", filtros["data_final"])

    etapa_anterior = df
    df = aplicar_recorte_periodo_receber(df, data_inicio, data_final, filtros.get("periodo_rotacao", ""))
    if df.empty:
        return df

    grupo_cliente = filtros.get("grupo_cliente", "Todos os grupos")
    if grupo_cliente and grupo_cliente != "Todos os grupos":
        etapa_anterior = df
        if "grupo_cliente" in df.columns:
            grupo_norm = normalizar_texto(grupo_cliente)
            df = df[df["grupo_cliente"].map(normalizar_texto) == grupo_norm]
            if df.empty:
                log_financeiro(f"[GRUPO] {grupo_cliente} | resultado=vazio")
                return df
            log_financeiro(f"[GRUPO] {grupo_cliente} | linhas={len(df)}")
        else:
            log_financeiro(f"[GRUPO] coluna ausente")

    cliente = filtros.get("cliente", "Todos os clientes")
    if cliente and cliente != "Todos os clientes":
        cliente_norm = normalizar_texto(cliente)
        exatas = df[df["cliente_normalizado"] == cliente_norm]
        if len(exatas) >= 1:
            df = exatas
            if df.empty:
                log_financeiro(f"[CLIENTE] {cliente} | resultado=vazio")
                return df
            log_financeiro(f"[CLIENTE] {cliente} | linhas={len(df)}")
        else:
            candidatos = df[df["cliente_normalizado"].str.contains(cliente_norm, na=False)]
            if len(candidatos) == 1:
                df = candidatos
                log_financeiro(f"[CLIENTE] {cliente} | linhas={len(df)}")
            elif len(candidatos) > 1:
                log_financeiro(f"[CLIENTE] {cliente} | ignorado (ambíguo)")
            else:
                log_financeiro(f"[CLIENTE] {cliente} | ignorado (não encontrado)")
        if df.empty and cliente != "Todos os clientes":
            return df

    status = filtros.get("status", "Todos os status")
    status_codigo = filtros.get("status_codigo")
    if status and status != "Todos os status":
        if status_codigo:
            df = df[df["status_original"] == status_codigo]
        else:
            status_norm = normalizar_texto(status)
            df = df[df["status_normalizado"] == status_norm]
        if df.empty:
            log_financeiro(f"[STATUS] {status} | resultado=vazio")
            return df
        log_financeiro(f"[STATUS] {status} | linhas={len(df)}")

    faixa = filtros.get("faixa", "Todas")
    if faixa and faixa != "Todas":
        log_financeiro(f"[SITUAÇÃO CARTEIRA] {faixa} | antes={len(df)}")
        if faixa in {"Vencidos", "Em atraso"}:
            df = df[df["vencido"]]
        elif faixa == "A vencer":
            df = df[df["a_vencer"]]
        elif faixa == "Recebidos":
            log_financeiro("[SITUAÇÃO RECEBIDOS] ignorado para carteira")
            return df
        if df.empty:
            log_financeiro(f"[SITUAÇÃO CARTEIRA] {faixa} | resultado=vazio")
            return df
        log_financeiro(f"[SITUAÇÃO CARTEIRA] {faixa} | linhas={len(df)}")

    return df


def calcular_kpis_receber(
    carteira_ativa: pd.DataFrame,
    base_ampla: pd.DataFrame,
    data_inicio: date,
    data_final: date,
    recebidos_periodo: pd.DataFrame | None = None,
) -> dict:
    if recebidos_periodo is None:
        recebidos = obter_recebidos_periodo(base_ampla, data_inicio, data_final)
    else:
        recebidos = recebidos_periodo
    recebidos_periodo_valor = pd.to_numeric(recebidos["valor_recebido"], errors="coerce").fillna(0) if not recebidos.empty else pd.Series(dtype=float)

    if carteira_ativa.empty:
        saldo_total = 0.0
        vencido_total = 0.0
        a_vencer_total = 0.0
        percentual_vencido = 0.0
        titulo_count = 0
        clientes_distintos = 0
        dias_atraso_max = 0
        dias_atraso_medio = 0.0
    else:
        saldo = pd.to_numeric(carteira_ativa["saldo_aberto"], errors="coerce").fillna(0)
        vencidos = carteira_ativa["vencido"]
        a_vencer = carteira_ativa["a_vencer"]
        saldo_total = float(saldo.sum())
        vencido_total = float(saldo[vencidos].sum())
        a_vencer_total = float(saldo[a_vencer].sum())
        percentual_vencido = (vencido_total / saldo_total) if saldo_total else 0.0
        dias_atraso = carteira_ativa.loc[vencidos, "dias_em_atraso"].fillna(0)
        titulo_count = int(len(carteira_ativa))
        clientes_distintos = int(carteira_ativa["codcliente"].nunique())
        dias_atraso_max = int(dias_atraso.max()) if not dias_atraso.empty else 0
        dias_atraso_medio = float(dias_atraso.mean()) if not dias_atraso.empty else 0.0
    return {
        "carteira_total": saldo_total,
        "vencidos": vencido_total,
        "a_vencer": a_vencer_total,
        "recebidos_periodo": float(recebidos_periodo_valor.sum()),
        "percentual_vencido": percentual_vencido,
        "titulo_count": titulo_count,
        "clientes_distintos": clientes_distintos,
        "dias_atraso_max": dias_atraso_max,
        "dias_atraso_medio": dias_atraso_medio,
    }


def preparar_tabela_titulos(base: pd.DataFrame) -> pd.DataFrame:
    if base.empty:
        return base.copy()
    tabela = base[
        [
            "cliente_nome",
            "grupo_cliente",
            "numerotitulo",
            "parcela",
            "prefixo",
            "data_vencimento",
            "valor_original",
            "saldo_aberto",
            "status_executivo",
            "grupo_status",
            "dias_em_atraso",
            "valor_recebido",
            "data_recebimento",
        ]
    ].copy()
    tabela["data_vencimento"] = tabela["data_vencimento"].map(formatar_data_br)
    tabela["data_recebimento"] = tabela["data_recebimento"].map(formatar_data_br)
    tabela["valor_original"] = tabela["valor_original"].map(formatar_brl)
    tabela["saldo_aberto"] = tabela["saldo_aberto"].map(formatar_brl)
    tabela["valor_recebido"] = tabela["valor_recebido"].map(formatar_brl)
    tabela = tabela.rename(
        columns={
            "cliente_nome": "Cliente",
            "grupo_cliente": "Grupo",
            "numerotitulo": "Título",
            "parcela": "Parcela",
            "prefixo": "Prefixo",
            "data_vencimento": "Vencimento",
            "valor_original": "Valor original",
            "saldo_aberto": "Saldo",
            "status_executivo": "Status",
            "grupo_status": "Grupo do status",
            "dias_em_atraso": "Dias em atraso",
            "valor_recebido": "Valor recebido",
            "data_recebimento": "Data recebimento",
        }
    )
    return tabela


def resumir_aging(base: pd.DataFrame) -> pd.DataFrame:
    if base.empty:
        return pd.DataFrame(columns=["Faixa", "Títulos", "Saldo"])
    frame = base.copy()
    frame = frame[frame["em_aberto"]]
    agrupado = (
        frame.groupby("faixa_aging", dropna=False)
        .agg(Títulos=("codcontareceber", "count"), Saldo=("saldo_aberto", "sum"))
        .reset_index()
    )
    agrupado = agrupado.rename(columns={"faixa_aging": "Faixa"})
    ordem = ["A vencer", "0 a 7 dias", "8 a 15 dias", "16 a 30 dias", "Acima de 30 dias"]
    agrupado["ordem"] = agrupado["Faixa"].apply(lambda x: ordem.index(x) if x in ordem else len(ordem))
    agrupado = agrupado.sort_values("ordem").drop(columns=["ordem"])
    return agrupado


def criticos_clientes(base: pd.DataFrame) -> pd.DataFrame:
    if base.empty:
        return pd.DataFrame(
            columns=["Cliente", "Saldo em atraso", "Títulos em atraso", "Maior atraso", "Participação"]
        )
    vencidos = base[base["vencido"]].copy()
    if vencidos.empty:
        return pd.DataFrame(
            columns=["Cliente", "Saldo em atraso", "Títulos em atraso", "Maior atraso", "Participação"]
        )
    total_vencido = float(vencidos["saldo_aberto"].sum())
    ranking = (
        vencidos.groupby(["codcliente", "cliente_nome"])
        .agg(
            saldo_vencido=("saldo_aberto", "sum"),
            titulos_vencidos=("codcontareceber", "count"),
            maior_atraso=("dias_em_atraso", "max"),
        )
        .reset_index()
    )
    ranking["Participação"] = ranking["saldo_vencido"].apply(
        lambda v: (float(v) / total_vencido) if total_vencido else 0.0
    )
    ranking = ranking.sort_values(["saldo_vencido", "maior_atraso"], ascending=[False, False]).head(10)
    ranking = ranking.rename(columns={"codcliente": "Código", "cliente_nome": "Cliente"})
    ranking["Código"] = ranking["Código"].astype(int)
    ranking["Saldo em atraso"] = ranking["saldo_vencido"].map(formatar_brl)
    ranking["Títulos em atraso"] = ranking["titulos_vencidos"].map(formatar_numero)
    ranking["Maior atraso"] = ranking["maior_atraso"].astype(int).astype(str) + " dias"
    ranking["Participação"] = ranking["Participação"].map(formatar_percentual)
    return ranking[["Código", "Cliente", "Saldo em atraso", "Títulos em atraso", "Maior atraso", "Participação"]]


def render_metric_cards(metricas: list[tuple[str, str, str]]):
    cols = st.columns(len(metricas))
    for coluna, (titulo, valor, ajuda) in zip(cols, metricas):
        with coluna:
            st.metric(titulo, valor, help=ajuda)


def _obter_coluna_segura(frame: pd.DataFrame, candidatos: list[str], default=0):
    for nome in candidatos:
        if nome in frame.columns:
            return frame[nome]
    return pd.Series([default] * len(frame), index=frame.index)


def _normalizar_status_df(frame: pd.DataFrame) -> pd.DataFrame:
    df = frame.copy()
    df = df.rename(
        columns={
            "Titulos": "titulos",
            "Títulos": "titulos",
            "Status": "status",
            "Grupo": "grupo",
            "Saldo": "saldo",
            "Código": "codigo",
        }
    )
    df["status"] = _obter_coluna_segura(df, ["status", "Status"], default="Sem status")
    df["grupo"] = _obter_coluna_segura(df, ["grupo", "Grupo", "grupo_status", "Grupo do status"], default="Sem grupo")
    df["titulos"] = pd.to_numeric(
        _obter_coluna_segura(df, ["titulos", "Titulos", "Títulos", "qtd_titulos", "qtd", "total_titulos"], default=0),
        errors="coerce",
    ).fillna(0)
    df["saldo"] = pd.to_numeric(_obter_coluna_segura(df, ["saldo", "Saldo"], default=0), errors="coerce").fillna(0)
    return df[["status", "grupo", "titulos", "saldo"]]


def render_section_banner(titulo: str, caption: str, etiqueta: str | None = None):
    etiqueta_html = (
        f'<div class="dcc-section-pill">{etiqueta}</div>' if etiqueta else ""
    )
    st.markdown(
        f"""
        <div class="dcc-section-shell">
            <div class="dcc-section-head">
                <div>
                    {etiqueta_html}
                    <div class="dcc-section-title">{titulo}</div>
                    <div class="dcc-section-caption">{caption}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header():
    texto = TEXTOS["header"]
    st.markdown(
        f"""
        <div class="dcc-hero">
            <div class="dcc-hero-eyebrow">{texto["eyebrow"]}</div>
            <div class="dcc-hero-title">{texto["title"]}</div>
            <div class="dcc-hero-subtitle">{texto["subtitle"]}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    badges = "".join(
        f'<span class="dcc-badge">{badge}</span>'
        for badge in texto["badges"]
    )
    st.markdown(f"<div class='dcc-badge-row'>{badges}</div>", unsafe_allow_html=True)


def render_sidebar(base_ampla: pd.DataFrame, base_ativa: pd.DataFrame, base_classificacao: pd.DataFrame) -> dict:
    periodo_min, periodo_max = obter_periodo_referencia(base_ativa)

    if "receber_init_done" not in st.session_state:
        st.session_state.receber_periodo = (date.today().replace(day=1), date.today())
        st.session_state.receber_rotacao = "Mês atual"
        st.session_state.receber_cliente = "Todos os clientes"
        st.session_state.receber_grupo = "Todos os grupos"
        st.session_state.receber_status = "Todos os status"
        st.session_state.receber_faixa = "Todas"
        st.session_state.receber_pagina = PAGINA_VISAO_EXECUTIVA
        st.session_state.receber_debug = False
        st.session_state.receber_init_done = True
    if "receber_periodo" not in st.session_state:
        st.session_state.receber_periodo = (date.today().replace(day=1), date.today())
    if "receber_cliente" not in st.session_state:
        st.session_state.receber_cliente = "Todos os clientes"
    if "receber_grupo" not in st.session_state:
        st.session_state.receber_grupo = "Todos os grupos"
    if "receber_status" not in st.session_state:
        st.session_state.receber_status = "Todos os status"
    if "receber_faixa" not in st.session_state:
        st.session_state.receber_faixa = "Todas"
    if "receber_pagina" not in st.session_state:
        st.session_state.receber_pagina = PAGINA_VISAO_EXECUTIVA
    if "receber_debug" not in st.session_state:
        st.session_state.receber_debug = False
    if st.session_state.receber_pagina not in PAGINAS:
        st.session_state.receber_pagina = PAGINA_VISAO_EXECUTIVA

    side = TEXTOS["sidebar"]
    st.sidebar.markdown(f"### {side['title']}")
    st.sidebar.caption(side["caption"])
    st.sidebar.markdown(f"#### {side['filters_title']}")
    st.sidebar.caption(side["filters_caption"])
    st.sidebar.caption(f"Fonte oficial: {side['source_value']}")
    st.sidebar.divider()

    st.sidebar.markdown(f"#### {side['page_label']}")
    pagina = st.sidebar.selectbox(
        side["page_label"],
        PAGINAS,
        index=PAGINAS.index(st.session_state.receber_pagina),
        key="receber_pagina",
        label_visibility="collapsed",
    )

    opcoes_periodo = ["Mês atual", "Últimos 7 dias", "Últimos 15 dias", "Últimos 30 dias", "Período completo", "Personalizado"]
    if "receber_rotacao" not in st.session_state:
        st.session_state.receber_rotacao = "Mês atual"
    if st.session_state.receber_rotacao not in opcoes_periodo:
        st.session_state.receber_rotacao = "Mês atual"
    st.sidebar.markdown(f"#### {side['period_label']}")
    periodo_rotacao = st.sidebar.selectbox(
        side["period_label"],
        opcoes_periodo,
        index=opcoes_periodo.index(st.session_state.receber_rotacao),
        key="receber_rotacao",
        label_visibility="collapsed",
    )
    hoje = date.today()
    if periodo_rotacao == "Mês atual":
        inicio_mes = hoje.replace(day=1)
        periodo_bruto = (inicio_mes, hoje)
    elif periodo_rotacao == "Últimos 7 dias":
        periodo_bruto = (hoje - pd.Timedelta(days=6), hoje)
    elif periodo_rotacao == "Últimos 15 dias":
        periodo_bruto = (hoje - pd.Timedelta(days=14), hoje)
    elif periodo_rotacao == "Últimos 30 dias":
        periodo_bruto = (hoje - pd.Timedelta(days=29), hoje)
    elif periodo_rotacao == "Período completo":
        periodo_bruto = (periodo_min, periodo_max)
    else:
        if "receber_data_inicio" not in st.session_state:
            st.session_state.receber_data_inicio = periodo_min
        if "receber_data_final" not in st.session_state:
            st.session_state.receber_data_final = periodo_max
        st.sidebar.markdown(f"##### {side['custom_period_label']}")
        date_input_kwargs = {}
        try:
            if "format" in inspect.signature(st.sidebar.date_input).parameters:
                date_input_kwargs["format"] = "DD-MM-YYYY"
        except Exception:
            pass
        data_inicio_personalizada = st.sidebar.date_input(
            side["custom_period_label"] + " - início",
            key="receber_data_inicio",
            **date_input_kwargs,
        )
        data_final_personalizada = st.sidebar.date_input(
            side["custom_period_label"] + " - fim",
            key="receber_data_final",
            **date_input_kwargs,
        )
        periodo_bruto = (data_inicio_personalizada, data_final_personalizada)

    periodo_carteira, periodo_recebidos = obter_periodos_receber(periodo_rotacao, periodo_bruto, periodo_min, periodo_max)
    data_inicio_carteira, data_final_carteira = periodo_carteira
    data_inicio_recebidos, data_final_recebidos = periodo_recebidos
    st.session_state.receber_periodo = periodo_carteira
    st.session_state.receber_periodo_carteira = periodo_carteira
    st.session_state.receber_periodo_recebidos = periodo_recebidos
    log_financeiro(
        f"[PERÍODO CARTEIRA] {periodo_rotacao} -> {formatar_data_br(data_inicio_carteira)} a {formatar_data_br(data_final_carteira)}"
    )
    log_financeiro(
        f"[PERÍODO RECEBIDOS] {periodo_rotacao} -> {formatar_data_br(data_inicio_recebidos)} a {formatar_data_br(data_final_recebidos)}"
    )
    st.sidebar.caption(f"Período ativo da carteira: {formatar_data_br(data_inicio_carteira)} a {formatar_data_br(data_final_carteira)}")
    st.sidebar.caption(f"Período ativo dos recebidos: {formatar_data_br(data_inicio_recebidos)} a {formatar_data_br(data_final_recebidos)}")
    st.sidebar.caption("Datas exibidas em DD-MM-YYYY")
    st.sidebar.divider()

    base_filtros = base_ativa if not base_ativa.empty else base_ampla
    grupos = sorted([g for g in base_filtros["grupo_cliente"].dropna().unique().tolist() if g])
    grupos = ["Todos os grupos"] + grupos
    if st.session_state.receber_grupo not in grupos:
        st.session_state.receber_grupo = "Todos os grupos"
    st.sidebar.markdown(f"#### {side['group_label']}")
    grupo_cliente = st.sidebar.selectbox(
        side["group_label"],
        grupos,
        index=grupos.index(st.session_state.receber_grupo),
        key="receber_grupo",
        label_visibility="collapsed",
    )

    clientes = sorted([c for c in base_filtros["cliente_nome"].dropna().unique().tolist() if c])
    clientes = ["Todos os clientes"] + clientes
    if st.session_state.receber_cliente not in clientes:
        st.session_state.receber_cliente = "Todos os clientes"
    st.sidebar.markdown(f"#### {side['client_label']}")
    cliente = st.sidebar.selectbox(
        side["client_label"],
        clientes,
        index=clientes.index(st.session_state.receber_cliente),
        key="receber_cliente",
        label_visibility="collapsed",
    )

    status_codes_brutos = [s for s in base_filtros["status_original"].dropna().unique().tolist() if s]
    ordem_executiva = ["A", "P", "B", "C", "R"]
    status_codes = [c for c in ordem_executiva if c in status_codes_brutos] + [
        c for c in sorted(status_codes_brutos) if c not in ordem_executiva
    ]
    status_values = ["Todos os status"] + [traduzir_status_receber(c) for c in status_codes]
    if st.session_state.receber_status not in status_values:
        if st.session_state.receber_status in status_codes:
            st.session_state.receber_status = traduzir_status_receber(st.session_state.receber_status)
        else:
            st.session_state.receber_status = "Todos os status"
    st.sidebar.markdown(f"#### {side['status_label']}")
    status = st.sidebar.selectbox(
        side["status_label"],
        status_values,
        index=status_values.index(st.session_state.receber_status),
        key="receber_status",
        help=side["status_hint"],
        label_visibility="collapsed",
    )

    faixas = ["Todas", "Em atraso", "A vencer", "Recebidos"]
    if st.session_state.receber_faixa not in faixas:
        st.session_state.receber_faixa = "Todas"
    st.sidebar.markdown(f"#### {side['faixa_label']}")
    faixa = st.sidebar.selectbox(
        side["faixa_label"],
        faixas,
        index=faixas.index(st.session_state.receber_faixa),
        key="receber_faixa",
        label_visibility="collapsed",
    )

    st.sidebar.markdown(f"#### {side['debug_label']}")
    st.sidebar.checkbox(side["debug_label"], key="receber_debug")

    if base_classificacao.empty or base_classificacao["clientenome"].dropna().empty:
        st.sidebar.caption(TEXTOS["sidebar"]["classification_hint"])

    filtros = {
        "pagina": pagina,
        "data_inicio": data_inicio_carteira,
        "data_final": data_final_carteira,
        "data_inicio_carteira": data_inicio_carteira,
        "data_final_carteira": data_final_carteira,
        "data_inicio_recebidos": data_inicio_recebidos,
        "data_final_recebidos": data_final_recebidos,
        "periodo_rotacao": periodo_rotacao,
        "grupo_cliente": grupo_cliente,
        "cliente": cliente,
        "status": status,
        "status_codigo": status_receber_para_codigo(status),
        "faixa": faixa,
        "debug": bool(st.session_state.receber_debug),
        "granularidade": "Diária",
    }
    return filtros

def render_visao_executiva(base: pd.DataFrame, kpis: dict):
    texto = TEXTOS["executive"]
    render_section_banner(texto["title"], texto["caption"], "Painel executivo")

    render_metric_cards(
        [
            ("Carteira ativa", formatar_brl(kpis["carteira_total"]), "Saldo total da carteira ativa."),
            ("Em atraso", formatar_brl(kpis["vencidos"]), "Saldo com vencimento anterior à data atual."),
            ("A vencer", formatar_brl(kpis["a_vencer"]), "Saldo com vencimento futuro ou no dia atual."),
            (
                "Recebidos no período",
                formatar_brl(kpis["recebidos_periodo"]),
                "Recebimentos com data_recebimento dentro do período selecionado.",
            ),
            (
                "% em atraso",
                formatar_percentual(kpis["percentual_vencido"]),
                "Participação do saldo em atraso sobre a carteira ativa.",
            ),
        ]
    )

    st.write("")
    col1, col2 = st.columns([1.15, 0.85], gap="large")
    with col1:
        st.markdown('<div class="dcc-subtitle">Composição da carteira</div>', unsafe_allow_html=True)
        comp = pd.DataFrame(
            {
                "Status": ["Carteira ativa", "Em atraso", "A vencer"],
                "Saldo": [kpis["carteira_total"], kpis["vencidos"], kpis["a_vencer"]],
            }
        )
        fig = go.Figure(
            data=[
                go.Bar(
                    x=comp["Status"],
                    y=comp["Saldo"],
                    marker=dict(color=["#72d6c9", "#ff7a7a", "#8fb4ff"]),
                    text=[formatar_brl(v) for v in comp["Saldo"]],
                    textposition="outside",
                    cliponaxis=False,
                )
            ]
        )
        fig.update_layout(
            height=340,
            margin=dict(l=10, r=10, t=10, b=30),
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            yaxis=dict(title="Saldo", tickformat=",.0f", rangemode="tozero"),
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})


    with col2:
        st.markdown('<div class="dcc-subtitle">Status executivo</div>', unsafe_allow_html=True)
        try:
            status_df_base = (
                base.groupby(["status_original", "status_executivo", "grupo_status"], dropna=False)
                .agg(
                    status=("status_executivo", "first"),
                    grupo=("grupo_status", "first"),
                    titulos=("codcontareceber", "count"),
                    saldo=("saldo_aberto", "sum"),
                )
                .reset_index(drop=True)
            )
            status_df = _normalizar_status_df(status_df_base)
            if not st.session_state.get("receber_status_df_logado"):
                log_financeiro(f"[STATUS_DF COLUNAS] colunas={list(status_df.columns)}")
                st.session_state.receber_status_df_logado = True
            with st.expander("Resumo técnico de status", expanded=False):
                if status_df.empty:
                    st.info("Sem status para exibir.")
                else:
                    exibir = status_df.copy()
                    exibir["Títulos"] = exibir["titulos"].map(formatar_numero)
                    exibir["Saldo"] = exibir["saldo"].map(formatar_brl)
                    st.dataframe(
                        exibir[["status", "grupo", "Títulos", "Saldo"]].rename(
                            columns={"status": "Status", "grupo": "Grupo"}
                        ),
                        width="stretch",
                        hide_index=True,
                    )
        except Exception as exc:
            log_financeiro(f"[STATUS_DF] erro={exc.__class__.__name__}")
            if st.session_state.get("receber_debug"):
                st.caption("Tabela de status indisponível nesta sessão.")

    st.caption(f"Linhas no recorte atual: {formatar_numero(len(base))}")

    st.markdown("##### Resumo por grupo")
    resumo = (
        base.groupby("grupo_cliente", dropna=False)
        .agg(Saldo=("saldo_aberto", "sum"), Titulos=("codcontareceber", "count"))
        .reset_index()
        .rename(columns={"grupo_cliente": "Grupo"})
        .sort_values("Saldo", ascending=False)
        .head(10)
    )
    if resumo.empty:
        st.info("Sem grupos para exibir.")
    else:
        st.dataframe(
            resumo.assign(
                Saldo=resumo["Saldo"].map(formatar_brl),
                Titulos=resumo["Titulos"].map(formatar_numero),
            ),
            width="stretch",
            hide_index=True,
        )


def render_contas_receber(base: pd.DataFrame):
    texto = TEXTOS["receber"]
    render_section_banner(texto["title"], texto["caption"], "Base mestre")

    tabela = preparar_tabela_titulos(base)
    st.caption(f"Linhas no recorte atual: {formatar_numero(len(base))}")
    if tabela.empty:
        st.info("Sem títulos para exibir no recorte atual.")
        return

    st.dataframe(tabela, width="stretch", hide_index=True)


def render_aging(base: pd.DataFrame):
    texto = TEXTOS["aging"]
    render_section_banner(texto["title"], texto["caption"], "Atraso")

    resumo = resumir_aging(base)
    if resumo.empty:
        st.info("Sem saldo em aberto para calcular aging.")
        return

    col1, col2 = st.columns([1, 1])
    with col1:
        st.dataframe(
            resumo.assign(
                Saldo=resumo["Saldo"].map(formatar_brl),
                Títulos=resumo["Títulos"].map(formatar_numero),
            ),
            width="stretch",
            hide_index=True,
        )

    with col2:
        grafico_df = resumo[resumo["Faixa"] != "A vencer"].copy()
        if grafico_df.empty:
            st.info("Aging sem títulos vencidos no recorte atual.")
        else:
            fig = go.Figure(
                data=[
                    go.Bar(
                        x=grafico_df["Faixa"],
                        y=grafico_df["Saldo"],
                        marker=dict(color="#72d6c9"),
                        text=[formatar_brl(v) for v in grafico_df["Saldo"]],
                        textposition="outside",
                        cliponaxis=False,
                    )
                ]
            )
            fig.update_layout(
                height=360,
                margin=dict(l=10, r=10, t=10, b=30),
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
                yaxis=dict(title="Saldo em atraso", tickformat=",.0f", rangemode="tozero"),
            )
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})

    a_vencer = base[base["a_vencer"]]
    vencidos = base[base["vencido"]]
    col3, col4 = st.columns(2)
    with col3:
        st.metric("Títulos a vencer", formatar_numero(len(a_vencer)), help="Títulos em aberto com vencimento futuro ou no dia atual.")
    with col4:
        st.metric("Títulos em atraso", formatar_numero(len(vencidos)), help="Títulos em aberto com vencimento anterior à data de hoje.")


def render_clientes_criticos(base: pd.DataFrame):
    texto = TEXTOS["clientes"]
    render_section_banner(texto["title"], texto["caption"], "Risco")

    ranking = criticos_clientes(base)
    if ranking.empty:
        st.info("NÃ£o hÃ¡ clientes em atraso no recorte atual.")
        return

    vencidos = base[base["vencido"]].copy()
    total_clientes = int(vencidos["codcliente"].nunique()) if not vencidos.empty else 0
    saldo_total_vencido = float(pd.to_numeric(vencidos["saldo_aberto"], errors="coerce").fillna(0).sum()) if not vencidos.empty else 0.0
    maior_atraso = int(vencidos["dias_em_atraso"].max()) if not vencidos.empty else 0
    ticket_medio = (saldo_total_vencido / total_clientes) if total_clientes else 0.0

    render_metric_cards(
        [
            ("Clientes críticos", formatar_numero(total_clientes), "Clientes com títulos vencidos no recorte atual."),
            ("Saldo em atraso", formatar_brl(saldo_total_vencido), "Soma do saldo em atraso da carteira ativa."),
            ("Maior atraso", f"{maior_atraso} dias", "Maior atraso observado entre os clientes em atraso."),
            ("Média por cliente", formatar_brl(ticket_medio), "Saldo em atraso médio por cliente crítico."),
        ]
    )

    st.write("")
    col1, col2 = st.columns([1, 1.2])
    with col1:
        st.markdown('<div class="dcc-subtitle">Ranking executivo</div>', unsafe_allow_html=True)
        st.dataframe(ranking, width="stretch", hide_index=True)
    with col2:
        st.markdown('<div class="dcc-subtitle">Concentração de risco</div>', unsafe_allow_html=True)
        ranking_plot = (
            vencidos.groupby("cliente_nome", as_index=False)["saldo_aberto"]
            .sum()
            .sort_values("saldo_aberto", ascending=True)
            .tail(10)
        )
        fig = go.Figure(
            data=[
                go.Bar(
                    x=ranking_plot["saldo_aberto"],
                    y=ranking_plot["cliente_nome"],
                    orientation="h",
                    marker=dict(color="#ff7a7a"),
                    text=[formatar_brl(v) for v in ranking_plot["saldo_aberto"]],
                    textposition="outside",
                    cliponaxis=False,
                )
            ]
        )
        fig.update_layout(
            height=420,
            margin=dict(l=20, r=50, t=10, b=30),
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            xaxis=dict(title="Saldo em atraso", tickformat=",.0f", rangemode="tozero"),
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})


def render_entrada_diaria(base_recebidos: pd.DataFrame, filtros: dict):
    texto = TEXTOS["entrada"]
    render_section_banner(texto["title"], texto["caption"], "Realizado")

    base_recorte = base_recebidos.copy()
    if not base_recorte.empty:
        base_recorte["data_recebimento"] = pd.to_datetime(base_recorte["data_recebimento"], errors="coerce")

    diaria = resumir_entrada_diaria(base_recorte, filtros["data_inicio"], filtros["data_final"])
    recebidos = base_recorte.copy()

    if diaria.empty:
        st.info("Não há recebimentos no período selecionado.")
        return

    col1, col2 = st.columns([1, 1.2])
    with col1:
        st.metric("Títulos recebidos", formatar_numero(len(recebidos)), help="Títulos baixados com recebimento no período.")
        st.metric("Valor recebido no período", formatar_brl(float(recebidos["valor_recebido"].sum())), help="Soma do valor recebido considerando status baixado confirmado.")
    with col2:
        fig = go.Figure(
            data=[
                go.Bar(
                    x=diaria["Data"].map(formatar_data_br),
                    y=diaria["Valor recebido"],
                    marker=dict(color="#8fb4ff"),
                    text=[formatar_brl(v) for v in diaria["Valor recebido"]],
                    textposition="outside",
                    cliponaxis=False,
                )
            ]
        )
        fig.update_layout(
            height=340,
            margin=dict(l=10, r=10, t=10, b=30),
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            yaxis=dict(title="Valor recebido", tickformat=",.0f", rangemode="tozero"),
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})

    st.write("")
    tabela = diaria.rename(
        columns={
            "Data": "Data",
            "Títulos recebidos": "Títulos recebidos",
            "Valor recebido": "Valor recebido",
        }
    ).copy()
    tabela["Data"] = pd.to_datetime(tabela["Data"], errors="coerce").map(formatar_data_br)
    tabela["Valor recebido"] = tabela["Valor recebido"].map(formatar_brl)
    st.dataframe(tabela, width="stretch", hide_index=True)


def render_cobranca(base_receber: pd.DataFrame, base_classificacao: pd.DataFrame, roteiros: pd.DataFrame, filtros: dict):
    texto = TEXTOS["cobranca"]
    render_section_banner(texto["title"], texto["caption"], "Apoio")

    if base_receber.empty:
        st.info("Não há títulos no recorte atual para apoiar a leitura de cobrança.")
    elif base_classificacao.empty:
        st.info("Base auxiliar de cobrança vazia no snapshot atual.")
    else:
        df = base_classificacao.copy()
        coluna_vencimento = "data_vencimento" if "data_vencimento" in df.columns else "datavencimento" if "datavencimento" in df.columns else None
        if coluna_vencimento is None:
            st.info("Base auxiliar de cobrança sem coluna de vencimento padronizada no snapshot atual.")
            return
        df[coluna_vencimento] = pd.to_datetime(df[coluna_vencimento], errors="coerce")
        data_min = base_receber["data_vencimento"].dt.date.min()
        data_max = base_receber["data_vencimento"].dt.date.max()
        df = df[df[coluna_vencimento].dt.date.between(data_min, data_max, inclusive="both")]

        grupo_selecionado = filtros.get("grupo_cliente", "Todos os grupos")
        if grupo_selecionado != "Todos os grupos" and "grupo_cliente" in df.columns:
            grupo_norm = normalizar_texto(grupo_selecionado)
            df = df[df["grupo_cliente"].map(normalizar_texto) == grupo_norm]

        if "cliente_normalizado" in base_receber.columns and "cliente_normalizado" in df.columns:
            clientes_validos = set(base_receber["cliente_normalizado"].dropna().unique().tolist())
            df = df[df["cliente_normalizado"].isin(clientes_validos)]

        saldo_total = float(pd.to_numeric(df["saldoreceber"], errors="coerce").fillna(0).sum()) if not df.empty else 0.0
        recebido_total = float(pd.to_numeric(df["valorrecebido"], errors="coerce").fillna(0).sum()) if not df.empty else 0.0
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Registros de cobrança", formatar_numero(len(df)))
        with col2:
            st.metric("Saldo a receber", formatar_brl(saldo_total))
        with col3:
            st.metric("Valor recebido", formatar_brl(recebido_total))

        st.write("")
        col4, col5 = st.columns([1, 1])
        with col4:
            if "codcontafinanceira" in df.columns:
                resumo_conta = (
                    df.groupby("codcontafinanceira", dropna=False)
                    .agg(Titulos=("numerotitulo", "count"), Saldo=("saldoreceber", "sum"), Recebido=("valorrecebido", "sum"))
                    .reset_index()
                    .rename(columns={"codcontafinanceira": "Conta financeira"})
                )
                if resumo_conta.empty:
                    st.info("Sem agrupamento por conta financeira.")
                else:
                    st.dataframe(
                        resumo_conta.assign(
                            Saldo=resumo_conta["Saldo"].map(formatar_brl),
                            Recebido=resumo_conta["Recebido"].map(formatar_brl),
                            Titulos=resumo_conta["Titulos"].map(formatar_numero),
                        ),
                        width="stretch",
                        hide_index=True,
                    )
            else:
                st.info("Coluna de conta financeira não disponível.")
        with col5:
            if roteiros.empty:
                st.info("Telecobrança não cadastrada no snapshot atual.")
            else:
                st.dataframe(roteiros, width="stretch", hide_index=True)

        st.write("")
        st.markdown("#### Amostra da base auxiliar de cobrança")
        colunas_esperadas = [
            "clientenome",
            coluna_vencimento,
            "valor",
            "valorrecebido",
            "saldoreceber",
            "codcontafinanceira",
        ]
        colunas_existentes = [c for c in colunas_esperadas if c in df.columns]
        faltantes = [c for c in colunas_esperadas if c not in df.columns]
        if faltantes:
            st.info("Colunas ausentes na base auxiliar de cobrança: " + ", ".join(faltantes))
        amostra = df[colunas_existentes].copy().head(50)
        if coluna_vencimento in amostra.columns:
            amostra[coluna_vencimento] = amostra[coluna_vencimento].map(formatar_data_br)
        for coluna in ["valor", "valorrecebido", "saldoreceber"]:
            if coluna in amostra.columns:
                amostra[coluna] = amostra[coluna].map(formatar_brl)
        amostra = amostra.rename(
            columns={
                "clientenome": "Cliente",
                coluna_vencimento: "Vencimento",
                "valor": "Valor",
                "valorrecebido": "Valor recebido",
                "saldoreceber": "Saldo",
                "codcontafinanceira": "Conta financeira",
            }
        )
        st.dataframe(amostra, width="stretch", hide_index=True)

    st.caption("Nota: Coluna de cobrador não está preenchida de forma confiável na base atual, logo não foi usada como filtro.")

def render_debug_auditoria(base_original: pd.DataFrame, base_filtrada: pd.DataFrame, filtros: dict, kpis: dict, base_classificacao: pd.DataFrame):
    texto = TEXTOS["debug"]
    render_section_banner(texto["title"], texto["caption"], "Auditoria")

    with st.expander("Auditoria da carga financeira", expanded=False):
        base_ampla = base_original.copy()
        carteira_ativa = obter_carteira_ativa(base_ampla)
        cancelados = base_ampla[base_ampla["status_original"] == "C"].copy()
        baixados = base_ampla[base_ampla["status_original"] == "B"].copy()
        recebidos_brutos = base_ampla[
            (base_ampla["status_original"] == "B")
            & pd.to_datetime(base_ampla["data_recebimento"], errors="coerce").between(
                pd.Timestamp(filtros["data_inicio"]), pd.Timestamp(filtros["data_final"]), inclusive="both"
            )
            & (pd.to_numeric(base_ampla["valor_recebido"], errors="coerce").fillna(0) > 0)
        ].copy()
        recebidos_classificados = classificar_recebidos_fiscais(recebidos_brutos)
        recebidos_periodo = filtrar_recebidos_validos(recebidos_brutos)

        total_original = float(pd.to_numeric(base_ampla["valor_original"], errors="coerce").fillna(0).sum()) if not base_ampla.empty else 0.0
        saldo_amplo = float(pd.to_numeric(base_ampla["saldo_aberto"], errors="coerce").fillna(0).sum()) if not base_ampla.empty else 0.0
        saldo_carteira = float(pd.to_numeric(carteira_ativa["saldo_aberto"], errors="coerce").fillna(0).sum()) if not carteira_ativa.empty else 0.0
        saldo_cancelado = float(pd.to_numeric(cancelados["saldo_aberto"], errors="coerce").fillna(0).sum()) if not cancelados.empty else 0.0
        saldo_baixado = float(pd.to_numeric(baixados["saldo_aberto"], errors="coerce").fillna(0).sum()) if not baixados.empty else 0.0
        saldo_excluido = max(saldo_amplo - saldo_carteira, 0.0)
        valor_recebido_periodo = float(pd.to_numeric(recebidos_periodo["valor_recebido"], errors="coerce").fillna(0).sum()) if not recebidos_periodo.empty else 0.0
        recebidos_nf_cancelada = recebidos_classificados[recebidos_classificados["grupo_validacao_fiscal"] == "nf_cancelada"]
        recebidos_sem_vinculo = recebidos_classificados[recebidos_classificados["grupo_validacao_fiscal"] == "sem_vinculo_fiscal"]
        recebidos_validos = recebidos_classificados[recebidos_classificados["grupo_validacao_fiscal"] == "recebido_valido"]
        log_financeiro(
            f"[RECEBIDOS AUDITORIA] total_bruto={formatar_numero(len(recebidos_brutos))} | "
            f"nf_cancelada={formatar_numero(len(recebidos_nf_cancelada))} | "
            f"sem_vinculo_fiscal={formatar_numero(len(recebidos_sem_vinculo))} | "
            f"total_valido={formatar_numero(len(recebidos_validos))}"
        )

        sec1, sec2 = st.columns(2)
        with sec1:
            st.markdown("##### Período")
            st.write(f"Data inicial aplicada: `{formatar_data_br(filtros['data_inicio'])}`")
            st.write(f"Data final aplicada: `{formatar_data_br(filtros['data_final'])}`")
            st.write(
                f"Período exibido: `{formatar_data_br(filtros['data_inicio'])} a {formatar_data_br(filtros['data_final'])}`"
            )
            st.write(f"Granularidade: `{filtros.get('granularidade', 'Mensal')}`")
        with sec2:
            st.markdown("##### Filtros ativos")
            st.write(f"Página: `{filtros['pagina']}`")
            st.write(f"Grupo de cliente: `{filtros.get('grupo_cliente', 'Todos os grupos')}`")
            st.write(f"Cliente: `{filtros['cliente']}`")
            st.write(
                f"Status: `{filtros['status']}`"
                + (f" | Código: `{filtros.get('status_codigo')}`" if filtros.get("status_codigo") else "")
            )
            st.write(f"Situação da carteira: `{filtros['faixa']}`")
            st.write(f"Modo de depuração: `{filtros['debug']}`")

        st.markdown("##### Comparativo de carteira")
        comparativo = pd.DataFrame(
            [
                {"Base": "Ampla", "Linhas": len(base_ampla), "Saldo aberto": saldo_amplo, "Valor original": total_original},
                {"Base": "Carteira ativa", "Linhas": len(carteira_ativa), "Saldo aberto": saldo_carteira, "Valor original": float(pd.to_numeric(carteira_ativa["valor_original"], errors="coerce").fillna(0).sum()) if not carteira_ativa.empty else 0.0},
                {"Base": "Cancelados", "Linhas": len(cancelados), "Saldo aberto": saldo_cancelado, "Valor original": float(pd.to_numeric(cancelados["valor_original"], errors="coerce").fillna(0).sum()) if not cancelados.empty else 0.0},
                {"Base": "Baixados", "Linhas": len(baixados), "Saldo aberto": saldo_baixado, "Valor original": float(pd.to_numeric(baixados["valor_original"], errors="coerce").fillna(0).sum()) if not baixados.empty else 0.0},
                {"Base": "Excluída", "Linhas": len(base_ampla) - len(carteira_ativa), "Saldo aberto": saldo_excluido, "Valor original": total_original - float(pd.to_numeric(carteira_ativa["valor_original"], errors="coerce").fillna(0).sum()) if not carteira_ativa.empty else total_original},
                {"Base": "Recebidos no período", "Linhas": len(recebidos_periodo), "Saldo aberto": 0.0, "Valor original": valor_recebido_periodo},
            ]
        )
        st.dataframe(
            comparativo.assign(
                Linhas=comparativo["Linhas"].map(formatar_numero),
                **{
                    "Saldo aberto": comparativo["Saldo aberto"].map(formatar_decimal_br),
                    "Valor original": comparativo["Valor original"].map(formatar_decimal_br),
                },
            ),
            width="stretch",
            hide_index=True,
        )

        st.markdown("##### Auditoria fiscal dos recebidos")
        auditoria_recebidos = pd.DataFrame(
            [
                {
                    "Grupo": "Recebidos válidos",
                    "Linhas": len(recebidos_validos),
                    "Valor recebido": valor_recebido_periodo,
                },
                {
                    "Grupo": "Recebidos com NF cancelada",
                    "Linhas": len(recebidos_nf_cancelada),
                    "Valor recebido": float(pd.to_numeric(recebidos_nf_cancelada["valor_recebido"], errors="coerce").fillna(0).sum()) if not recebidos_nf_cancelada.empty else 0.0,
                },
                {
                    "Grupo": "Recebidos sem vínculo fiscal confirmado",
                    "Linhas": len(recebidos_sem_vinculo),
                    "Valor recebido": float(pd.to_numeric(recebidos_sem_vinculo["valor_recebido"], errors="coerce").fillna(0).sum()) if not recebidos_sem_vinculo.empty else 0.0,
                },
            ]
        )
        st.dataframe(
            auditoria_recebidos.assign(
                Linhas=auditoria_recebidos["Linhas"].map(formatar_numero),
                **{"Valor recebido": auditoria_recebidos["Valor recebido"].map(formatar_brl)},
            ),
            width="stretch",
            hide_index=True,
        )
        if not recebidos_brutos.empty:
            st.dataframe(
                recebidos_classificados[
                    [
                        "cliente_nome",
                        "numerotitulo",
                        "data_recebimento",
                        "valor_recebido",
                        "grupo_validacao_fiscal",
                        "motivo_validacao_fiscal",
                    ]
                ]
                .assign(
                    data_recebimento=recebidos_classificados["data_recebimento"].map(formatar_data_br),
                    valor_recebido=recebidos_classificados["valor_recebido"].map(formatar_brl),
                )
                .rename(
                    columns={
                        "cliente_nome": "Cliente",
                        "numerotitulo": "Título",
                        "data_recebimento": "Recebimento",
                        "valor_recebido": "Valor recebido",
                        "grupo_validacao_fiscal": "Grupo fiscal",
                        "motivo_validacao_fiscal": "Motivo",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

        st.markdown("##### Base mestre")
        st.write("Origem oficial: `dbo.contareceber`")
        st.write(f"Linhas carregadas: `{formatar_numero(len(base_ampla))}`")
        st.write(f"Linhas após filtros: `{formatar_numero(len(base_filtrada))}`")
        st.write(f"Total original: `{formatar_decimal_br(total_original)}`")
        st.write(f"Saldo amplo: `{formatar_decimal_br(saldo_amplo)}`")
        st.write(f"Carteira ativa: `{formatar_decimal_br(saldo_carteira)}`")
        st.write(f"Total cancelado: `{formatar_decimal_br(saldo_cancelado)}`")
        st.write(f"Total baixado: `{formatar_decimal_br(saldo_baixado)}`")
        st.write(f"Diferença excluída da carteira: `{formatar_brl(saldo_excluido)}`")
        st.write(f"Recebidos no período: `{formatar_brl(valor_recebido_periodo)}`")
        st.write(f"Base auxiliar de cobrança: `{formatar_numero(len(base_classificacao))}` linhas")

        st.markdown("##### Leitura rápida")
        resumo = pd.DataFrame(
            {
                "Indicador": [
                    "Carteira ativa",
                    "Em atraso",
                    "A vencer",
                    "Recebidos no período",
                    "% em atraso",
                    "Clientes distintos",
                    "Títulos",
                    "Maior atraso",
                ],
                "Valor": [
                    formatar_decimal_br(kpis["carteira_total"]),
                    formatar_decimal_br(kpis["vencidos"]),
                    formatar_decimal_br(kpis["a_vencer"]),
                    formatar_decimal_br(kpis["recebidos_periodo"]),
                    formatar_percentual(kpis["percentual_vencido"]),
                    formatar_numero(kpis["clientes_distintos"]),
                    formatar_numero(kpis["titulo_count"]),
                    f"{kpis['dias_atraso_max']} dias",
                ],
            }
        )
        st.dataframe(resumo, width="stretch", hide_index=True)

        status_auditoria = (
            base_ampla.groupby(["status_original", "status_executivo", "grupo_status"], dropna=False)
            .agg(
                Linhas=("codcontareceber", "count"),
                Valor_original=("valor_original", "sum"),
                Valor_recebido=("valor_recebido", "sum"),
                Saldo=("saldo_aberto", "sum"),
                Primeiro_vencimento=("data_vencimento", "min"),
                Ultimo_vencimento=("data_vencimento", "max"),
            )
            .reset_index()
            .rename(columns={"status_original": "Código", "status_executivo": "Status", "grupo_status": "Grupo"})
            .sort_values("Saldo", ascending=False)
        )
        st.markdown("##### Status originais encontrados")
        if status_auditoria.empty:
            st.info("Nenhum status encontrado.")
        else:
            st.dataframe(
                status_auditoria.assign(
                    Saldo=status_auditoria["Saldo"].map(formatar_brl),
                    Valor_original=status_auditoria["Valor_original"].map(formatar_brl),
                    Valor_recebido=status_auditoria["Valor_recebido"].map(formatar_brl),
                    Linhas=status_auditoria["Linhas"].map(formatar_numero),
                    Primeiro_vencimento=pd.to_datetime(status_auditoria["Primeiro_vencimento"], errors="coerce").map(formatar_data_br),
                    Ultimo_vencimento=pd.to_datetime(status_auditoria["Ultimo_vencimento"], errors="coerce").map(formatar_data_br),
                ),
                width="stretch",
                hide_index=True,
            )
            desconhecidos = status_auditoria[status_auditoria["Grupo"] == "Desconhecido"]["Código"].dropna().tolist()
            if desconhecidos:
                st.info(
                    "Status desconhecido encontrado na base: " + ", ".join(sorted({str(x) for x in desconhecidos}))
                )


def aplicar_layout():
    st.markdown(
        """
        <style>
            .block-container { padding-top: 1.15rem; padding-bottom: 2rem; }
            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(82, 120, 180, 0.16), transparent 28%),
                    radial-gradient(circle at 85% 10%, rgba(67, 208, 164, 0.10), transparent 24%),
                    linear-gradient(180deg, #08111f 0%, #0b1220 26%, #0d1627 100%);
                color: #e8eef8;
            }
            section[data-testid="stSidebar"] {
                background: linear-gradient(180deg, #09111d 0%, #0b1524 100%);
                border-right: 1px solid rgba(142, 162, 190, 0.18);
            }
            .dcc-hero {
                padding: 1rem 1.1rem 0.95rem 1.1rem;
                margin-bottom: 0.35rem;
                border: 1px solid rgba(142, 162, 190, 0.18);
                border-radius: 18px;
                background: linear-gradient(135deg, rgba(20, 31, 47, 0.9), rgba(11, 18, 32, 0.96));
                box-shadow: 0 14px 35px rgba(0, 0, 0, 0.22);
            }
            .dcc-hero-eyebrow {
                font-size: 0.76rem;
                letter-spacing: 0.16em;
                text-transform: uppercase;
                color: #8ea2be;
                margin-bottom: 0.2rem;
            }
            .dcc-hero-title {
                font-size: 2.15rem;
                line-height: 1.05;
                font-weight: 800;
                color: #f2f6fc;
            }
            .dcc-hero-subtitle {
                font-size: 0.98rem;
                color: #c1ccda;
                margin-top: 0.35rem;
                max-width: 980px;
            }
            .dcc-badge-row {
                margin: 0.55rem 0 0.2rem 0;
            }
            .dcc-badge {
                display: inline-block;
                margin: 0.25rem 0.4rem 0 0;
                padding: 0.34rem 0.72rem;
                border-radius: 999px;
                border: 1px solid rgba(79, 172, 254, 0.28);
                background: rgba(79, 172, 254, 0.12);
                color: #dcecff;
                font-size: 0.8rem;
                box-shadow: 0 6px 18px rgba(9, 16, 31, 0.18);
            }
            .dcc-section-shell {
                padding: 0.6rem 0.8rem 0.4rem 0.8rem;
                margin: 0.55rem 0 0.45rem 0;
                border-left: 4px solid rgba(114, 214, 201, 0.75);
                border-radius: 14px;
                background: rgba(8, 16, 29, 0.55);
                border: 1px solid rgba(142, 162, 190, 0.14);
            }
            .dcc-section-pill {
                display: inline-block;
                margin-bottom: 0.35rem;
                padding: 0.22rem 0.6rem;
                border-radius: 999px;
                background: rgba(143, 180, 255, 0.14);
                color: #c8d9ff;
                font-size: 0.72rem;
                letter-spacing: 0.06em;
                text-transform: uppercase;
            }
            .dcc-section-title {
                font-size: 1.18rem;
                font-weight: 700;
                color: #f2f6fc;
                line-height: 1.1;
            }
            .dcc-section-caption {
                color: #b9c5d3;
                font-size: 0.92rem;
                margin-top: 0.16rem;
            }
            .dcc-subtitle {
                font-size: 1.02rem;
                font-weight: 700;
                color: #e8eef8;
                margin: 0.4rem 0 0.5rem 0;
            }
            div[data-testid="stMetric"] {
                background: rgba(11, 20, 35, 0.78);
                border: 1px solid rgba(142, 162, 190, 0.18);
                border-radius: 18px;
                padding: 0.9rem 1rem;
                box-shadow: 0 10px 24px rgba(0, 0, 0, 0.16);
            }
            div[data-testid="stMetric"] label {
                color: #97a8bb !important;
                font-size: 0.84rem !important;
            }
            div[data-testid="stMetric"] [data-testid="stMetricValue"] {
                color: #f4f7fc !important;
                font-size: 1.65rem !important;
                font-weight: 800 !important;
            }
            div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
                color: #dcecff !important;
            }
            .stDataFrame, .stDataEditor {
                border-radius: 16px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main():
    aplicar_layout()
    render_header()

    base_original = carregar_base_contas_receber()
    base_classificacao = carregar_base_classificacao_cobranca()
    roteiros = carregar_roteiros_telecobranca()

    if base_original.empty:
        st.error("A base mestre dbo.contareceber está vazia no snapshot atual.")
        return

    base = preparar_base_contas_receber(base_original)
    carteira_ativa = obter_carteira_ativa(base)
    if "cliente_normalizado" not in base_classificacao.columns and not base_classificacao.empty:
        base_classificacao = base_classificacao.copy()
        base_classificacao["cliente_normalizado"] = base_classificacao["clientenome"].map(normalizar_texto)
        base_classificacao["valor"] = pd.to_numeric(base_classificacao["valor"], errors="coerce")
        base_classificacao["valorrecebido"] = pd.to_numeric(base_classificacao["valorrecebido"], errors="coerce")
        base_classificacao["saldoreceber"] = pd.to_numeric(base_classificacao["saldoreceber"], errors="coerce")
        base_classificacao["data_vencimento"] = pd.to_datetime(base_classificacao["data_vencimento"], errors="coerce")

    filtros = render_sidebar(base, carteira_ativa, base_classificacao)
    periodo_carteira = (
        filtros.get("data_inicio_carteira", filtros["data_inicio"]),
        filtros.get("data_final_carteira", filtros["data_final"]),
    )

    base_filtrada = aplicar_filtros_contas_receber(carteira_ativa, filtros)
    if not base_classificacao.empty:
        base_classificacao = base_classificacao[
            base_classificacao["data_vencimento"].dt.date.between(
                periodo_carteira[0], periodo_carteira[1], inclusive="both"
            )
        ]
        if filtros.get("grupo_cliente") and filtros["grupo_cliente"] != "Todos os grupos" and "grupo_cliente" in base_classificacao.columns:
            grupo_norm = normalizar_texto(filtros["grupo_cliente"])
            base_classificacao = base_classificacao[base_classificacao["grupo_cliente"].map(normalizar_texto) == grupo_norm]
        if filtros["cliente"] != "Todos os clientes":
            cliente_norm = normalizar_texto(filtros["cliente"])
            base_classificacao = base_classificacao[base_classificacao["cliente_normalizado"] == cliente_norm]

    base_recebidos = aplicar_filtros_recebidos_periodo(base, filtros)
    kpis = calcular_kpis_receber(base_filtrada, base, periodo_carteira[0], periodo_carteira[1], base_recebidos)

    log_financeiro(
        f"[RESUMO] página={filtros['pagina']} | linhas={len(base_filtrada)} | "
        f"carteira={formatar_decimal_br(kpis['carteira_total'])} | vencidos={formatar_decimal_br(kpis['vencidos'])} | "
        f"recebidos={formatar_decimal_br(kpis['recebidos_periodo'])}"
    )

    if filtros["pagina"] == PAGINA_VISAO_EXECUTIVA:
        render_visao_executiva(base_filtrada, kpis)
    elif filtros["pagina"] == PAGINA_CONTAS_RECEBER:
        render_contas_receber(base_filtrada)
    elif filtros["pagina"] == PAGINA_AGING:
        render_aging(base_filtrada)
    elif filtros["pagina"] == PAGINA_CLIENTES_CRITICOS:
        render_clientes_criticos(base_filtrada)
    elif filtros["pagina"] == PAGINA_ENTRADA_DIARIA:
        render_entrada_diaria(base_recebidos, filtros)
    elif filtros["pagina"] == PAGINA_COBRANCA:
        render_cobranca(base_filtrada, base_classificacao, roteiros, filtros)
    elif filtros["pagina"] == PAGINA_DEBUG:
        render_debug_auditoria(base, base_filtrada, filtros, kpis, base_classificacao)

    st.caption(
        "Base mestre: dbo.contareceber. A base fiscal oficial, a operação e o contas a pagar ficam fora deste MVP."
    )


if __name__ == "__main__":
    main()
