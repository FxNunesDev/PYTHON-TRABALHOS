import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
from datetime import datetime
import re
import unicodedata
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import executar_query
from queries_data7 import (
    QUERY_BASE_FATURAMENTO_OS,
    QUERY_CONTAS_RECEBER_ABERTO_OFICIAL,
    QUERY_OS_PENDENTES_FATURAMENTO,
)

st.set_page_config(page_title="Dashboard Faturamento OS - Rede Service", layout="wide")

# ======================================================
# LOG / DEBUG
# ======================================================
def log(msg: str):
    agora = datetime.now().strftime("%H:%M:%S")
    print(f"[{agora}] {msg}")


# ======================================================
# CONFIGURAÇÃO GERAL
# ======================================================
log("Iniciando app Streamlit...")
st.title("Painel de controle de faturamento OS")
st.caption("Base operacional carregada ao vivo do PostgreSQL. Faturamento vem da emissão de notas e da operação em tempo real.")
st.caption("AR futuro representa caixa projetado. AR vencido representa inadimplência.")
st.caption("Visão financeira, operacional e consolidada por grupo econômico.")

COLUNAS_NECESSARIAS = [
    "codordemservico",
    "datafaturamento",
    "data_abertura",
    "datafechamento",
    "status",
    "valorservico",
    "valorproduto",
    "valortotal",
    "valortotalfaturado",
    "placa_os",
    "nome_cliente_cadastro",
    "nomefantasia",
    "placa_final",
    "informacoescomplementares",
]

GRUPOS_REGRAS = [
    ("CS BRASIL", "CS BRASIL"),
    ("MOVIDA", "MOVIDA"),
    ("UNIDAS", "UNIDAS"),
    ("OURO VERDE", "OURO VERDE"),
    ("LOCALIZA", "LOCALIZA"),
    ("BRK", "BRK AMBIENTAL"),
    ("ALLIANZ", "ALLIANZ"),
    ("FOCO ALUGUEL", "FOCO ALUGUEL DE CARROS"),
    ("PLANALTO", "PLANALTO TRATORES"),
    ("AEROPORTO", "UNIDAS AEROPORTO"),
    ("TRATOR", "PLANALTO TRATORES"),
]


# ======================================================
# FUNÇÕES UTILITÁRIAS
# ======================================================
def formatar_brl(valor: float) -> str:
    if valor is None or pd.isna(valor):
        return "N/D"
    s = f"{valor:,.2f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def limpar_texto(serie: pd.Series) -> pd.Series:
    return (
        serie.fillna("Não informado")
        .astype(str)
        .str.strip()
        .replace({"": "Não informado", "nan": "Não informado", "None": "Não informado"})
    )


def remover_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto))
    return "".join(ch for ch in texto if not unicodedata.combining(ch))


def normalizar_nome(texto: str) -> str:
    texto = remover_acentos(texto).upper().strip()
    texto = re.sub(r"\s+", " ", texto)
    return texto


def contar_placas_validas(serie: pd.Series) -> int:
    placas = (
        serie.fillna("Não informado")
        .astype(str)
        .str.strip()
        .str.upper()
        .replace({"": "NÃO INFORMADO", "NAN": "NÃO INFORMADO", "NONE": "NÃO INFORMADO"})
    )
    placas = placas[placas.ne("NÃO INFORMADO")]
    return int(placas.nunique()) if not placas.empty else 0


def contar_os_com_placa(df: pd.DataFrame) -> int:
    if df.empty or "placa_final" not in df.columns or "codordemservico" not in df.columns:
        return 0
    base = df[df["placa_final"].apply(placa_valida)].copy()
    if base.empty:
        return 0
    return int(base["codordemservico"].nunique())


def calcular_ticket_medio(valor: float, quantidade: int, minimo_quantidade: int = 1):
    if quantidade is None or quantidade < minimo_quantidade:
        return None
    return valor / quantidade


def parse_data_br(texto: str):
    try:
        return datetime.strptime(str(texto).strip(), "%d/%m/%Y").date()
    except Exception:
        return None


def normalizar_placa(valor) -> str:
    if pd.isna(valor):
        return ""
    bruto = str(valor).upper().strip()
    if bruto in {"", "NONE", "NAN", "NULL", "NÃO INFORMADO", "NAO INFORMADO", "SEM PLACA", "SEM_PLACA"}:
        return ""
    texto = re.sub(r"[^A-Z0-9]", "", bruto)
    if texto in {"", "NONE", "NAN", "NULL", "000000"}:
        return ""
    return texto


def extrair_placa_do_texto(texto) -> str:
    if pd.isna(texto):
        return ""

    texto = str(texto).upper()
    padroes = [
        r"PLACA[:\s\-]+([A-Z]{3}[0-9][A-Z0-9][0-9]{2})",
        r"PLACA[:\s\-]+([A-Z]{3}[0-9]{4})",
        r"\b([A-Z]{3}[0-9][A-Z0-9][0-9]{2})\b",
        r"\b([A-Z]{3}[0-9]{4})\b",
    ]

    for padrao in padroes:
        m = re.search(padrao, texto)
        if m:
            return normalizar_placa(m.group(1))

    return ""


def placa_valida(valor) -> bool:
    placa = normalizar_placa(valor)
    return bool(placa) and placa not in {"SEM_PLACA", "NÃO INFORMADO"}


def chave_mes_ano(valor):
    try:
        mes_txt, ano_txt = str(valor).split("/")
        return (int(ano_txt), int(mes_txt))
    except Exception:
        return (9999, 99)


def montar_nome_cliente(nomefantasia: str, nome_cadastro: str) -> str:
    fantasia = str(nomefantasia).strip()
    cadastro = str(nome_cadastro).strip()
    if fantasia and fantasia != "Não informado":
        return fantasia
    if cadastro and cadastro != "Não informado":
        return cadastro
    return "Não informado"


def extrair_grupo_economico(nome_cliente: str) -> str:
    nome_norm = normalizar_nome(nome_cliente)
    if nome_norm in {"", "NAO INFORMADO"}:
        return "Não informado"

    for padrao, grupo in GRUPOS_REGRAS:
        if padrao in nome_norm:
            return grupo

    # fallback conservador: mantém o próprio cliente
    return nome_cliente


def normalizar_data_input(valor) -> pd.Timestamp:
    if isinstance(valor, pd.Timestamp):
        return valor.normalize()
    return pd.Timestamp(valor).normalize()


def extrair_coluna_valor(df: pd.DataFrame, candidatos: list[str]) -> str | None:
    for coluna in candidatos:
        if coluna in df.columns:
            return coluna
    return None


def preparar_comparativos(
    base_referencia: pd.DataFrame | None = None,
    data_inicio: pd.Timestamp | None = None,
    data_fim: pd.Timestamp | None = None,
) -> dict:
    os_pendentes = None
    ar_detalhado = None

    if base_referencia is not None and not base_referencia.empty:
        col_grupo = "grupo_cliente" if "grupo_cliente" in base_referencia.columns else None
        col_status = "status" if "status" in base_referencia.columns else None
        col_data_fat = "datafaturamento" if "datafaturamento" in base_referencia.columns else None
        col_valor = "valortotalfaturado" if "valortotalfaturado" in base_referencia.columns else None
        col_os = "codordemservico" if "codordemservico" in base_referencia.columns else None
        if all([col_grupo, col_status, col_data_fat, col_valor, col_os]):
            base_pendentes = base_referencia[
                (base_referencia[col_status].astype(str).str.upper().ne("F"))
                | base_referencia[col_data_fat].isna()
                | (pd.to_numeric(base_referencia[col_valor], errors="coerce").fillna(0) <= 0)
            ].copy()
            if not base_pendentes.empty:
                base_pendentes = base_pendentes.sort_values([col_os, col_data_fat], na_position="last").drop_duplicates(subset=[col_os], keep="last")
                base_pendentes["valor_total_num"] = pd.to_numeric(base_pendentes[col_valor], errors="coerce").fillna(0)
                os_pendentes = base_pendentes
        else:
            os_pendentes = pd.DataFrame()

    if os_pendentes is None:
        try:
            os_pendentes = executar_query(QUERY_OS_PENDENTES_FATURAMENTO)
        except Exception as e:
            log(f"Falha ao consultar OS pendentes: {repr(e)}")
            os_pendentes = pd.DataFrame()

    if os_pendentes is not None and not os_pendentes.empty and "codordemservico" in os_pendentes.columns:
        ordem_cols = ["codordemservico"]
        if "datafaturamento" in os_pendentes.columns:
            ordem_cols.append("datafaturamento")
        os_pendentes = os_pendentes.sort_values(ordem_cols, na_position="last").drop_duplicates(subset=["codordemservico"], keep="last")

    try:
        ar_detalhado = executar_query(QUERY_CONTAS_RECEBER_ABERTO_OFICIAL)
    except Exception as e:
        log(f"Falha ao consultar contas a receber: {repr(e)}")
        ar_detalhado = pd.DataFrame()

    pendentes_count = int(os_pendentes["codordemservico"].nunique()) if os_pendentes is not None and "codordemservico" in os_pendentes.columns else 0
    os_pendentes_por_grupo = pd.DataFrame(columns=["grupo_cliente", "qtd_os_abertas", "valor_os_abertas", "clientes_abertos"])
    if os_pendentes is not None and not os_pendentes.empty and "grupo_cliente" in os_pendentes.columns:
        col_valor_os = extrair_coluna_valor(os_pendentes, ["valor_total_num", "valor_total_faturado", "valortotalfaturado", "valor_total"])
        if col_valor_os is not None:
            os_pendentes["valor_total_num"] = pd.to_numeric(os_pendentes[col_valor_os], errors="coerce").fillna(0)
            os_pendentes_por_grupo = (
                os_pendentes.groupby("grupo_cliente", dropna=False, as_index=False)
                .agg(
                    qtd_os_abertas=("codordemservico", "nunique"),
                    valor_os_abertas=("valor_total_num", "sum"),
                    clientes_abertos=("codcliente", "nunique"),
                )
                .sort_values("valor_os_abertas", ascending=False)
            )

    inadimplencia_count = 0
    inadimplencia_total = None
    inadimplencia_por_grupo = pd.DataFrame(columns=["grupo_cliente", "qtd_titulos_vencidos", "valor_inadimplencia", "clientes_ar"])
    if ar_detalhado is not None and not ar_detalhado.empty:
        col_cliente_ar = extrair_coluna_valor(ar_detalhado, ["cliente", "nome_cliente_cadastro", "nomefantasia"])
        col_valor_ar = extrair_coluna_valor(ar_detalhado, ["valor_saldo_receber", "valor_aberto", "saldoreceber", "valor"])
        if col_cliente_ar is not None and col_valor_ar is not None:
            ar_detalhado = ar_detalhado.copy()
            ar_detalhado["valor_num"] = pd.to_numeric(ar_detalhado[col_valor_ar], errors="coerce").fillna(0)
            ar_detalhado["cliente_norm"] = ar_detalhado[col_cliente_ar].apply(normalizar_nome)
            inadimplencia_count = int(ar_detalhado["codcontareceber"].nunique()) if "codcontareceber" in ar_detalhado.columns else len(ar_detalhado)
            inadimplencia_total = float(ar_detalhado["valor_num"].sum())
            if base_referencia is not None and {"cliente_nome", "grupo_cliente"}.issubset(base_referencia.columns):
                mapa_clientes = base_referencia[["cliente_nome", "grupo_cliente"]].drop_duplicates().copy()
                mapa_clientes["cliente_norm"] = mapa_clientes["cliente_nome"].apply(normalizar_nome)
                ar_detalhado = ar_detalhado.merge(
                    mapa_clientes[["cliente_norm", "grupo_cliente"]],
                    on="cliente_norm",
                    how="left",
                )
            if "grupo_cliente" not in ar_detalhado.columns:
                ar_detalhado["grupo_cliente"] = "SEM_GRUPO"
            ar_detalhado["grupo_cliente"] = ar_detalhado["grupo_cliente"].fillna("SEM_GRUPO")
            inadimplencia_por_grupo = (
                ar_detalhado.groupby("grupo_cliente", dropna=False, as_index=False)
                .agg(
                    qtd_titulos_vencidos=("valor_num", "size"),
                    valor_inadimplencia=("valor_num", "sum"),
                    clientes_ar=("cliente_norm", "nunique"),
                )
                .sort_values("valor_inadimplencia", ascending=False)
            )

    return {
        "pendentes_count": pendentes_count,
        "os_pendentes_por_grupo": os_pendentes_por_grupo,
        "inadimplencia_count": inadimplencia_count,
        "inadimplencia_total": inadimplencia_total,
        "inadimplencia_por_grupo": inadimplencia_por_grupo,
    }


def resumir_por_periodo(base: pd.DataFrame, granularidade: str) -> pd.DataFrame:
    df = base.copy()
    df = df[df["data_base"].notna()].copy()
    if df.empty:
        return pd.DataFrame(columns=["periodo", "faturamento", "valor_servico", "valor_produto", "qtd_os", "ticket_medio", "ordem"])

    if granularidade == "Diário":
        df["periodo"] = df["data_base"].dt.strftime("%d/%m/%Y")
        df["ordem"] = df["data_base"].dt.floor("D")
    elif granularidade == "Semanal":
        semana_inicio = df["data_base"].dt.normalize() - pd.to_timedelta(df["data_base"].dt.weekday, unit="D")
        semana_fim = semana_inicio + pd.Timedelta(days=6)
        df["periodo"] = semana_inicio.dt.strftime("%d/%m") + " a " + semana_fim.dt.strftime("%d/%m")
        df["ordem"] = semana_inicio
    elif granularidade == "Mensal":
        df["periodo"] = df["data_base"].dt.strftime("%m/%Y")
        df["ordem"] = df["data_base"].dt.year.astype(int) * 100 + df["data_base"].dt.month.astype(int)
    elif granularidade == "Trimestral":
        ano = df["data_base"].dt.year.astype(int)
        trimestre = df["data_base"].dt.quarter.astype(int)
        df["periodo"] = ano.astype(str) + "-T" + trimestre.astype(str)
        df["ordem"] = ano * 10 + trimestre
    elif granularidade == "Anual":
        df["periodo"] = df["data_base"].dt.year.astype(str)
        df["ordem"] = df["data_base"].dt.year.astype(int)
    else:
        df["periodo"] = df["data_base"].dt.strftime("%m/%Y")
        df["ordem"] = df["data_base"].dt.year.astype(int) * 100 + df["data_base"].dt.month.astype(int)

    resumo = (
        df.groupby(["periodo", "ordem"], as_index=False)
        .agg(
            faturamento=("valortotalfaturado", "sum"),
            valor_servico=("valorservico", "sum"),
            valor_produto=("valorproduto", "sum"),
            qtd_os=("codordemservico", "nunique"),
        )
        .sort_values("ordem")
    )
    resumo["ticket_medio"] = resumo.apply(lambda row: calcular_ticket_medio(float(row["faturamento"]), int(row["qtd_os"]), 1), axis=1)
    return resumo


def resumir_grupos_operacionais(base: pd.DataFrame) -> pd.DataFrame:
    if base.empty:
        return pd.DataFrame(
            columns=[
                "grupo_cliente",
                "faturamento",
                "qtd_os",
                "clientes",
                "placas_unicas",
                "qtd_os_com_placa",
                "cobertura_placa_pct",
                "ticket_medio_os",
                "ticket_medio_placa",
            ]
        )

    resumo = (
        base.groupby("grupo_cliente", dropna=False, as_index=False)
        .agg(
            faturamento=("valortotalfaturado", "sum"),
            qtd_os=("codordemservico", "nunique"),
            clientes=("cliente_nome", "nunique"),
            placas_unicas=("placa_final", contar_placas_validas),
        )
        .sort_values("faturamento", ascending=False)
    )
    resumo["ticket_medio_os"] = resumo.apply(lambda row: calcular_ticket_medio(float(row["faturamento"]), int(row["qtd_os"]), 1), axis=1)
    resumo["qtd_os_com_placa"] = base.groupby("grupo_cliente", dropna=False).apply(contar_os_com_placa).reindex(resumo["grupo_cliente"]).values
    resumo["cobertura_placa_pct"] = resumo.apply(
        lambda row: (float(row["qtd_os_com_placa"]) / float(row["qtd_os"]) * 100) if float(row["qtd_os"]) else 0.0,
        axis=1,
    )
    resumo["ticket_medio_placa"] = resumo.apply(lambda row: calcular_ticket_medio(float(row["faturamento"]), int(row["qtd_os_com_placa"]), 1), axis=1)
    return resumo


def converter_coluna_data(base: pd.DataFrame, bruto: pd.DataFrame, col_data: str) -> pd.DataFrame:
    log(f"Tratando coluna de data: {col_data}")
    base[col_data] = pd.to_datetime(base[col_data], errors="coerce", dayfirst=True)
    qtd_validas_texto = int(base[col_data].notna().sum())
    qtd_invalidas_texto = int(base[col_data].isna().sum())
    log(f"{col_data} | válidas após texto={qtd_validas_texto} | inválidas={qtd_invalidas_texto}")

    if col_data in bruto.columns:
        bruto_numerico = pd.to_numeric(bruto[col_data], errors="coerce")
        mascara_excel = base[col_data].isna() & bruto_numerico.notna()
        qtd_excel = int(mascara_excel.sum())
        log(f"{col_data} | candidatos a data Excel={qtd_excel}")
        if qtd_excel > 0:
            base.loc[mascara_excel, col_data] = pd.to_datetime(
                bruto_numerico[mascara_excel],
                unit="D",
                origin="1899-12-30",
                errors="coerce",
            )
            qtd_recuperadas = int(base.loc[mascara_excel, col_data].notna().sum())
            log(f"{col_data} | datas recuperadas via Excel={qtd_recuperadas}")

    qtd_final_validas = int(base[col_data].notna().sum())
    qtd_final_invalidas = int(base[col_data].isna().sum())
    ano_min = base[col_data].dt.year.min() if qtd_final_validas else None
    ano_max = base[col_data].dt.year.max() if qtd_final_validas else None
    log(
        f"{col_data} | válidas finais={qtd_final_validas} | inválidas finais={qtd_final_invalidas} | ano_min={ano_min} | ano_max={ano_max}"
    )
    return base



def parse_valor_brasil(valor):
    raw = "" if pd.isna(valor) else str(valor).strip()
    if raw == "" or raw.lower() in {"nan", "none", "null"}:
        return 0.0, "vazio"

    s = raw.replace("R$", "").replace(" ", "")

    if "," in s:
        s_num = s.replace(".", "").replace(",", ".")
        try:
            return float(s_num), "virgula_decimal"
        except Exception:
            return 0.0, "erro_virgula"

    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", s):
        negativo = s.startswith("-")
        digits = re.sub(r"\D", "", s)
        inteiro = int(digits) if digits else 0

        if len(digits) >= 11:
            val = inteiro / 1e10
            return (-val if negativo else val), "grupos_ponto_div1e10"

        return (-float(inteiro) if negativo else float(inteiro)), "grupos_ponto_inteiro"

    try:
        return float(s), "float_direto"
    except Exception:
        digits = re.sub(r"[^0-9-]", "", s)
        if digits in {"", "-"}:
            return 0.0, "erro_final"
        try:
            return float(digits), "somente_digitos"
        except Exception:
            return 0.0, "erro_final"



def converter_coluna_valor(base: pd.DataFrame, col_num: str) -> pd.DataFrame:
    log(f"Tratando coluna numérica: {col_num}")
    amostra_antes = base[col_num].head(5).tolist()
    log(f"{col_num} | amostra antes={amostra_antes}")

    parseados = base[col_num].apply(parse_valor_brasil)
    base[col_num] = parseados.apply(lambda x: x[0]).astype(float)
    origem = parseados.apply(lambda x: x[1])

    log(f"{col_num} | origens de parsing={origem.value_counts(dropna=False).to_dict()}")
    positivos = base.loc[base[col_num] > 0, col_num]
    p50 = float(positivos.median()) if not positivos.empty else 0.0
    p95 = float(positivos.quantile(0.95)) if not positivos.empty else 0.0
    log(
        f"{col_num} | nulos após conversão={int(base[col_num].isna().sum())} | "
        f"mín={base[col_num].min()} | máx={base[col_num].max()} | soma={base[col_num].sum()} | "
        f"mediana_pos={p50} | p95_pos={p95}"
    )

    exemplos = pd.DataFrame(
        {
            "raw": amostra_antes,
            "exemplo_convertido": [parse_valor_brasil(v)[0] for v in amostra_antes],
            "origem": [parse_valor_brasil(v)[1] for v in amostra_antes],
        }
    )
    log(f"{col_num} | amostra convertida={exemplos.to_dict(orient='records')}")
    return base


# ======================================================
# PREPARAÇÃO DA BASE
# ======================================================
def preparar_base(df: pd.DataFrame) -> pd.DataFrame:
    log("Iniciando preparação da base...")
    log(f"DataFrame bruto | linhas={len(df)} | colunas={len(df.columns)}")

    base = df.copy()
    base.columns = [c.strip().lower().lstrip("\ufeff") for c in base.columns]

    bruto = df.copy()
    bruto.columns = [c.strip().lower().lstrip("\ufeff") for c in bruto.columns]

    log(f"Colunas encontradas: {list(base.columns)}")
    faltantes = [c for c in COLUNAS_NECESSARIAS if c not in base.columns]
    if faltantes:
        log(f"ERRO: colunas obrigatórias faltantes: {faltantes}")
        raise ValueError(f"Colunas esperadas não encontradas: {faltantes}")

    log("Todas as colunas obrigatórias foram encontradas.")

    for col_data in ["datafaturamento", "data_abertura", "datafechamento"]:
        base = converter_coluna_data(base, bruto, col_data)

    for col_num in ["valorservico", "valorproduto", "valortotal", "valortotalfaturado"]:
        base = converter_coluna_valor(base, col_num)

    for col_txt in ["status", "nome_cliente_cadastro", "nomefantasia", "placa_final", "placa_os", "informacoescomplementares"]:
        log(f"Tratando coluna texto: {col_txt}")
        base[col_txt] = limpar_texto(base[col_txt])
        log(f"{col_txt} | distintos={base[col_txt].nunique()}")

    log("Extraindo placa válida da OS...")
    base["placa_os"] = base["placa_os"].apply(normalizar_placa)
    base["placa_extraida_info"] = base["informacoescomplementares"].apply(extrair_placa_do_texto)
    base["placa_final"] = base["placa_os"]
    mascara_placa_final = base["placa_final"].eq("")
    base.loc[mascara_placa_final, "placa_final"] = base.loc[mascara_placa_final, "placa_extraida_info"]
    base["placa_final"] = base["placa_final"].apply(normalizar_placa)
    base["origem_placa"] = "placa_os"
    base.loc[base["placa_os"].eq(""), "origem_placa"] = "informacoescomplementares"
    base.loc[base["placa_final"].eq(""), "origem_placa"] = "sem_placa"

    log("Montando data_base...")
    base["data_base"] = base["datafaturamento"]
    mascara_sem_fat = base["data_base"].isna()
    log(f"Registros sem datafaturamento válida={int(mascara_sem_fat.sum())}")
    base.loc[mascara_sem_fat, "data_base"] = base.loc[mascara_sem_fat, "data_abertura"]
    log(
        f"data_base após fallback | válidas={int(base['data_base'].notna().sum())} | inválidas={int(base['data_base'].isna().sum())}"
    )

    antes = len(base)
    base = base[base["data_base"].notna()].copy()
    log(f"Removidos por data_base nula: {antes - len(base)}")

    antes = len(base)
    base = base[(base["data_base"].dt.year >= 2020) & (base["data_base"].dt.year <= 2035)].copy()
    log(f"Removidos por ano fora da faixa 2020-2035: {antes - len(base)}")

    if base.empty:
        raise ValueError("A base ficou vazia após o tratamento das datas.")

    log("Criando colunas derivadas...")
    base["ano"] = base["data_base"].dt.year
    base["mes"] = base["data_base"].dt.month
    base["mes_nome"] = base["data_base"].dt.strftime("%m/%Y")
    base["data_dia"] = base["data_base"].dt.date
    base["ano_semana"] = (
        base["data_base"].dt.strftime("%Y")
        + "-S"
        + base["data_base"].dt.isocalendar().week.astype(str).str.zfill(2)
    )

    base["cliente_nome"] = [
        montar_nome_cliente(fantasia, cadastro)
        for fantasia, cadastro in zip(base["nomefantasia"], base["nome_cliente_cadastro"])
    ]
    base["grupo_cliente"] = base["cliente_nome"].apply(extrair_grupo_economico)
    base["tem_placa"] = base["placa_final"].apply(lambda x: "Com placa" if placa_valida(x) else "Sem placa")
    base["os_unica"] = 1

    log(
        f"Base pronta | linhas={len(base)} | anos={sorted(base['ano'].dropna().unique().tolist())} | "
        f"meses={sorted(base['mes_nome'].dropna().unique().tolist())[:12]}"
    )
    log(f"Grupos econômicos identificados={base['grupo_cliente'].nunique()} | clientes_nome={base['cliente_nome'].nunique()}")

    auditoria = base[
        ["codordemservico", "data_base", "grupo_cliente", "cliente_nome", "valorservico", "valorproduto", "valortotalfaturado"]
    ].copy()
    auditoria = auditoria.sort_values("valortotalfaturado", ascending=False).head(10)
    auditoria["data_base"] = auditoria["data_base"].dt.strftime("%d/%m/%Y")
    log(f"Top 10 OS por valor faturado após tratamento: {auditoria.to_dict(orient='records')}")
    return base


@st.cache_data(ttl=120)
def carregar_dados_postgres() -> pd.DataFrame:
    log("Consultando base operacional diretamente no PostgreSQL...")
    df = executar_query(QUERY_BASE_FATURAMENTO_OS)
    log(f"Base do PostgreSQL carregada com sucesso | linhas={len(df)} | colunas={len(df.columns)}")
    return preparar_base(df)


# ======================================================
# SIDEBAR
# ======================================================
log("Montando sidebar...")
st.sidebar.header("Filtros")

if st.sidebar.button("Atualizar dados do PostgreSQL"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.caption("Fonte ao vivo: PostgreSQL / dbo.vw_dashboard_faturamento_os")

try:
    base = carregar_dados_postgres()
except Exception as e:
    log(f"Erro ao carregar base: {repr(e)}")
    st.error(f"Erro ao carregar a base: {e}")
    st.stop()

log("Calculando opções de filtros...")

data_min_base = base["data_base"].min().date()
data_max_base = base["data_base"].max().date()
hoje = datetime.now().date()
data_inicio_padrao = max(data_min_base, hoje.replace(day=1))
data_fim_padrao = data_max_base
if data_inicio_padrao > data_fim_padrao:
    data_inicio_padrao = data_min_base
log(f"Intervalo padrão da base: {data_inicio_padrao} a {data_fim_padrao}")

if "filtro_data_inicio_txt" not in st.session_state:
    st.session_state["filtro_data_inicio_txt"] = data_inicio_padrao.strftime("%d/%m/%Y")
if "filtro_data_fim_txt" not in st.session_state:
    st.session_state["filtro_data_fim_txt"] = data_fim_padrao.strftime("%d/%m/%Y")

data_inicio_txt = st.sidebar.text_input("Data inicial", value=st.session_state["filtro_data_inicio_txt"], placeholder="dd/mm/aaaa")
data_fim_txt = st.sidebar.text_input("Data final", value=st.session_state["filtro_data_fim_txt"], placeholder="dd/mm/aaaa")
st.sidebar.caption("Ex.: 01/04 a 05/04, 01/03 a 31/03, 01/02 a 15/03")
data_inicio_sel = parse_data_br(data_inicio_txt)
data_fim_sel = parse_data_br(data_fim_txt)
if data_inicio_sel is None or data_fim_sel is None:
    st.sidebar.error("Use o formato dd/mm/aaaa nas duas datas.")
    st.stop()
if data_inicio_sel > data_fim_sel:
    st.sidebar.error("A data inicial não pode ser maior que a data final.")
    st.stop()

st.session_state["filtro_data_inicio_txt"] = data_inicio_sel.strftime("%d/%m/%Y")
st.session_state["filtro_data_fim_txt"] = data_fim_sel.strftime("%d/%m/%Y")
log(f"Período selecionado para análise: {data_inicio_sel} a {data_fim_sel}")

base_periodo = base[(base["data_base"].dt.date >= data_inicio_sel) & (base["data_base"].dt.date <= data_fim_sel)].copy()
log(f"Base inicial do período selecionado | linhas={len(base_periodo)}")

# Grupo econômico
lista_grupos = sorted(base_periodo["grupo_cliente"].dropna().unique().tolist())
grupos_display = ["Todos os grupos"] + lista_grupos if lista_grupos else ["Todos os grupos"]
if "filtro_grupos" not in st.session_state:
    st.session_state["filtro_grupos"] = "Todos os grupos"
if st.session_state["filtro_grupos"] not in grupos_display:
    st.session_state["filtro_grupos"] = "Todos os grupos"

grupo_foco = st.sidebar.selectbox("Grupo em foco", grupos_display, key="filtro_grupos")
log(f"Grupo em foco selecionado={grupo_foco}")

base_grupo = base_periodo.copy()
if grupo_foco == "Todos os grupos":
    base_grupo_foco = base_periodo.copy()
else:
    base_grupo_foco = base_periodo[base_periodo["grupo_cliente"] == grupo_foco].copy()

# Cliente específico dentro do grupo
lista_clientes = sorted(base_grupo_foco["cliente_nome"].dropna().unique().tolist())
if "filtro_clientes" not in st.session_state:
    st.session_state["filtro_clientes"] = "Todos os clientes"
opcoes_clientes = ["Todos os clientes"] + lista_clientes
if st.session_state["filtro_clientes"] not in opcoes_clientes:
    st.session_state["filtro_clientes"] = "Todos os clientes"

cliente_sel = st.sidebar.selectbox("Cliente em foco", opcoes_clientes, key="filtro_clientes")
log(f"Cliente selecionado={cliente_sel}")

status_map = {
    "A": "Em aberto",
    "C": "Cancelada",
    "F": "Faturada/fechada",
}
status_label_map_inv = {v: k for k, v in status_map.items()}
status_options = ["Todas as situações"] + list(status_map.values())
if "filtro_status" not in st.session_state:
    st.session_state["filtro_status"] = "Todas as situações"
if st.session_state["filtro_status"] not in status_options:
    st.session_state["filtro_status"] = "Todas as situações"
status_sel = st.sidebar.selectbox("Situação da OS", status_options, key="filtro_status")
log(f"Situação da OS selecionada={status_sel}")

placa_options = ["Todas as condições", "Com placa", "Sem placa"]
if "filtro_placa" not in st.session_state:
    st.session_state["filtro_placa"] = "Todas as condições"
if st.session_state["filtro_placa"] not in placa_options:
    st.session_state["filtro_placa"] = "Todas as condições"
placa_sel = st.sidebar.selectbox("Cobertura de placa", placa_options, key="filtro_placa")
log(f"Cobertura de placa selecionada={placa_sel}")

log("Aplicando filtros na base...")
if cliente_sel != "Todos os clientes":
    mascara_cliente = base_grupo_foco["cliente_nome"].eq(cliente_sel)
else:
    mascara_cliente = pd.Series(True, index=base_grupo_foco.index)

if status_sel == "Todas as situações":
    mascara_status = pd.Series(True, index=base_grupo_foco.index)
else:
    mascara_status = base_grupo_foco["status"].eq(status_label_map_inv[status_sel])

if placa_sel == "Todas as condições":
    mascara_placa = pd.Series(True, index=base_grupo_foco.index)
else:
    mascara_placa = base_grupo_foco["tem_placa"].eq(placa_sel)

base_f = base_grupo_foco[mascara_cliente & mascara_status & mascara_placa].copy()
log(f"Base filtrada | linhas={len(base_f)}")

if base_f.empty:
    st.warning("Nenhum registro encontrado com os filtros selecionados. Vou usar a base do grupo em foco.")
    base_f = base_grupo_foco.copy()

# ======================================================
# KPIs
# ======================================================
log("Calculando KPIs...")
comparativos = preparar_comparativos(base, pd.Timestamp(data_inicio_sel), pd.Timestamp(data_fim_sel))
resumo_grupos = resumir_grupos_operacionais(base_grupo)

if not comparativos["os_pendentes_por_grupo"].empty:
    resumo_grupos = resumo_grupos.merge(
        comparativos["os_pendentes_por_grupo"][["grupo_cliente", "qtd_os_abertas", "valor_os_abertas", "clientes_abertos"]],
        on="grupo_cliente",
        how="left",
    )
else:
    resumo_grupos["qtd_os_abertas"] = pd.NA
    resumo_grupos["valor_os_abertas"] = pd.NA
    resumo_grupos["clientes_abertos"] = pd.NA

if not comparativos["inadimplencia_por_grupo"].empty:
    resumo_grupos = resumo_grupos.merge(
        comparativos["inadimplencia_por_grupo"][["grupo_cliente", "qtd_titulos_vencidos", "valor_inadimplencia", "clientes_ar"]],
        on="grupo_cliente",
        how="left",
    )
else:
    resumo_grupos["qtd_titulos_vencidos"] = pd.NA
    resumo_grupos["valor_inadimplencia"] = pd.NA
    resumo_grupos["clientes_ar"] = pd.NA

for col in ["qtd_os_abertas", "valor_os_abertas", "clientes_abertos", "qtd_titulos_vencidos", "valor_inadimplencia", "clientes_ar"]:
    if col in resumo_grupos.columns:
        resumo_grupos[col] = pd.to_numeric(resumo_grupos[col], errors="coerce").fillna(0)

resumo_grupos["risco_total"] = resumo_grupos["valor_os_abertas"] + resumo_grupos["valor_inadimplencia"]
resumo_grupos["risco_pct"] = resumo_grupos.apply(
    lambda row: (float(row["risco_total"]) / float(row["faturamento"]) * 100) if float(row["faturamento"]) else 0.0,
    axis=1,
)
resumo_grupos = resumo_grupos.sort_values("faturamento", ascending=False)

if grupo_foco == "Todos os grupos":
    grupo_foco_df = pd.DataFrame(
        [
            {
                "grupo_cliente": "Todos os grupos",
                "qtd_os": int(base_grupo_foco["codordemservico"].nunique()),
                "valor_inadimplencia": float(resumo_grupos["valor_inadimplencia"].sum()),
                "qtd_os_abertas": int(resumo_grupos["qtd_os_abertas"].sum()),
                "valor_os_abertas": float(resumo_grupos["valor_os_abertas"].sum()),
                "risco_total": float(resumo_grupos["risco_total"].sum()),
            }
        ]
    )
else:
    grupo_foco_df = resumo_grupos[resumo_grupos["grupo_cliente"] == grupo_foco].copy()
grupo_foco_operacional = base_f.copy()
grupo_foco_abertas = base_f[
    (
        base_f["status"].astype(str).str.upper().ne("F")
        | base_f["datafaturamento"].isna()
        | (base_f["valortotalfaturado"] <= 0)
    )
].copy()
if not grupo_foco_abertas.empty:
    grupo_foco_abertas = grupo_foco_abertas.sort_values(["codordemservico", "data_base"], na_position="last").drop_duplicates(subset=["codordemservico"], keep="last")

faturamento_total = grupo_foco_operacional["valortotalfaturado"].sum()
qtd_os = grupo_foco_operacional["codordemservico"].nunique()
grupos_ativos = base_grupo_foco["grupo_cliente"].nunique()
clientes_ativos = grupo_foco_operacional["cliente_nome"].nunique()
placas_ativas = contar_placas_validas(grupo_foco_operacional["placa_final"])
os_com_placa = contar_os_com_placa(grupo_foco_operacional)
ticket_medio_os = faturamento_total / qtd_os if qtd_os else 0
ticket_medio_placa = faturamento_total / os_com_placa if os_com_placa else None
os_abertas_mes = int(grupo_foco_abertas["codordemservico"].nunique()) if not grupo_foco_abertas.empty else 0
valor_os_abertas = float(grupo_foco_abertas["valortotalfaturado"].sum()) if not grupo_foco_abertas.empty else 0.0
valor_inadimplencia_grupo = float(grupo_foco_df["valor_inadimplencia"].head(1).iloc[0]) if not grupo_foco_df.empty else 0.0
valor_os_abertas_pct = (valor_os_abertas / faturamento_total * 100) if faturamento_total else 0
valor_inadimplencia_pct = (valor_inadimplencia_grupo / faturamento_total * 100) if faturamento_total else 0
risco_total_pct = ((valor_os_abertas + valor_inadimplencia_grupo) / faturamento_total * 100) if faturamento_total else 0

log(
    f"KPIs | faturamento_total={faturamento_total} | qtd_os={qtd_os} | grupos_ativos={grupos_ativos} | "
    f"clientes_ativos={clientes_ativos} | placas_ativas={placas_ativas} | os_com_placa={os_com_placa} | ticket_medio_os={ticket_medio_os} | "
    f"ticket_medio_placa={ticket_medio_placa} | grupo_foco={grupo_foco} | os_abertas_mes={os_abertas_mes} | "
    f"valor_os_abertas={valor_os_abertas} | valor_inadimplencia_grupo={valor_inadimplencia_grupo}"
)

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Faturamento do grupo", formatar_brl(faturamento_total))
c2.metric("Ticket médio / OS", formatar_brl(ticket_medio_os))
c3.metric("Ticket médio / placa", formatar_brl(ticket_medio_placa) if ticket_medio_placa is not None else "N/D")
c4.metric("OS do foco", f"{qtd_os:,}".replace(",", "."))
c5.metric("OS em aberto", f"{os_abertas_mes:,}".replace(",", ".") + f" | {formatar_brl(valor_os_abertas)}")
c6.metric("Inadimplência", formatar_brl(valor_inadimplencia_grupo) + f" ({valor_inadimplencia_pct:.1f}%)")

st.caption(
    f"OS pendentes no período: {comparativos['pendentes_count']:,}".replace(",", ".")
    + " | "
    + f"AR vencido: {comparativos['inadimplencia_count']} títulos"
)
st.caption(
    f"Ticket por placa usa a base de OS com placa no período. Cobertura de placa no grupo foco: {os_com_placa}/{qtd_os} OS ({(os_com_placa / qtd_os * 100) if qtd_os else 0:.1f}%). "
    f"Risco total: {formatar_brl(valor_os_abertas + valor_inadimplencia_grupo)} ({risco_total_pct:.1f}% do faturamento)."
)

# ======================================================
# GRÁFICOS PRINCIPAIS
# ======================================================
log("Montando gráficos principais...")
st.subheader(f"Grupo em foco: {grupo_foco}")
base_ticket_sel = st.selectbox("Base do ticket", ["OS", "Placa"], index=0)
st.caption("Os indicadores abaixo seguem o grupo selecionado. O gráfico alterna o ticket por OS ou por placa.")
st.caption(f"Período selecionado: {data_inicio_sel:%d/%m/%Y} a {data_fim_sel:%d/%m/%Y}")

top_cards = resumo_grupos.head(4)
if not top_cards.empty:
    st.markdown("#### Grupos em destaque")
    cols_cards = st.columns(len(top_cards))
    paleta_cards = ["#62d2a2", "#4fa3ff", "#ffb547", "#b47cff"]
    for idx, (col, (_, row)) in enumerate(zip(cols_cards, top_cards.iterrows())):
        with col:
            cor = paleta_cards[idx % len(paleta_cards)]
            st.markdown(
                f"""
                <div style="
                    background:#11141b;
                    border:1px solid #2a303d;
                    border-radius:14px;
                    padding:14px 14px 12px 14px;
                    min-height:122px;
                    box-shadow:0 0 0 1px rgba(255,255,255,0.02) inset;">
                    <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
                        <div style="width:14px;height:14px;border-radius:4px;background:{cor};"></div>
                        <div style="color:#e8edf7;font-weight:700;font-size:14px;line-height:1.1;">{row["grupo_cliente"]}</div>
                    </div>
                    <div style="color:#8ea0bb;font-size:12px;margin-bottom:4px;">Faturamento</div>
                    <div style="color:#ffffff;font-size:26px;font-weight:800;line-height:1.05;">{formatar_brl(float(row["faturamento"]))}</div>
                    <div style="color:#a7b3c7;font-size:12px;margin-top:8px;">
                        OS {int(row["qtd_os"])} | OS c/ placa {int(row["qtd_os_com_placa"])} | Cobertura {float(row["cobertura_placa_pct"]):.1f}%
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

st.markdown("#### Ranking por grupo")
rank_exec = resumo_grupos[
    [
        "grupo_cliente",
        "faturamento",
        "ticket_medio_os",
        "ticket_medio_placa",
        "qtd_os",
        "qtd_os_com_placa",
        "cobertura_placa_pct",
        "qtd_os_abertas",
        "valor_os_abertas",
        "valor_inadimplencia",
        "risco_total",
        "risco_pct",
    ]
].copy()
for col in [
    "faturamento",
    "ticket_medio_os",
    "ticket_medio_placa",
    "valor_os_abertas",
    "valor_inadimplencia",
    "risco_total",
]:
    rank_exec[col] = rank_exec[col].map(formatar_brl)
for col in ["cobertura_placa_pct", "risco_pct"]:
    rank_exec[col] = rank_exec[col].apply(lambda v: "N/D" if pd.isna(v) else f"{float(v):.1f}%")
rank_exec["qtd_os"] = rank_exec["qtd_os"].astype(int)
rank_exec["qtd_os_com_placa"] = rank_exec["qtd_os_com_placa"].astype(int)
rank_exec["qtd_os_abertas"] = rank_exec["qtd_os_abertas"].astype(int)
st.dataframe(rank_exec.head(10), width="stretch", hide_index=True)
st.caption("Ticket por placa usa OS com placa no período. Risco total = OS abertas + inadimplência vencida. Risco % mostra quanto isso representa do faturamento.")

grupo_foco_operacional = base_grupo_foco.copy()
grupo_foco_historico = base_f.copy()

serie_dia = (
    grupo_foco_operacional.groupby("data_dia", as_index=False)
    .agg(
        faturamento=("valortotalfaturado", "sum"),
        qtd_os=("codordemservico", "nunique"),
    qtd_placas=("placa_final", contar_placas_validas),
    qtd_os_com_placa=("placa_final", lambda s: int(s.apply(placa_valida).sum())),
    )
    .sort_values("data_dia")
)
serie_dia["ticket_medio_os"] = serie_dia.apply(lambda row: calcular_ticket_medio(float(row["faturamento"]), int(row["qtd_os"]), 1), axis=1)
serie_dia["ticket_medio_placa"] = serie_dia.apply(lambda row: calcular_ticket_medio(float(row["faturamento"]), int(row["qtd_os_com_placa"]), 1), axis=1)
ticket_coluna = "ticket_medio_os" if base_ticket_sel == "OS" else "ticket_medio_placa"
ticket_rotulo = "Ticket médio por OS" if base_ticket_sel == "OS" else "Ticket médio por placa"
if not serie_dia.empty:
    log(f"Série diária ({base_ticket_sel}) | linhas={len(serie_dia)}")
    fig_periodo = make_subplots(specs=[[{"secondary_y": True}]])
    fig_periodo.add_trace(
        go.Bar(
            x=serie_dia["data_dia"],
            y=serie_dia["faturamento"],
            name="Faturamento diário",
            marker_color="#52c7a8",
            opacity=0.92,
            text=serie_dia["faturamento"].map(formatar_brl),
            textposition="outside",
            customdata=serie_dia[["qtd_os", "qtd_os_com_placa"]],
            hovertemplate="Data: %{x|%d/%m/%Y}<br>Faturamento: %{y:,.2f}<br>OS: %{customdata[0]}<br>OS com placa: %{customdata[1]}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig_periodo.add_trace(
        go.Scatter(
            x=serie_dia["data_dia"],
            y=serie_dia[ticket_coluna],
            mode="lines+markers",
            name=ticket_rotulo,
            line=dict(width=3, color="#ffb547"),
            marker=dict(size=7),
            customdata=serie_dia[["qtd_os", "qtd_os_com_placa"]],
            hovertemplate="Data: %{x|%d/%m/%Y}<br>" + ticket_rotulo + ": %{y:,.2f}<br>OS: %{customdata[0]}<br>OS com placa: %{customdata[1]}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig_periodo.update_layout(
        title=f"{grupo_foco} - faturamento diário e {ticket_rotulo.lower()}",
        legend_title_text="Legenda",
        barmode="overlay",
        bargap=0.25,
    )
    fig_periodo.update_xaxes(title_text="Data", tickformat="%d/%m")
    fig_periodo.update_yaxes(title_text="Faturamento", secondary_y=False)
    fig_periodo.update_yaxes(title_text=ticket_rotulo, secondary_y=True)
    st.plotly_chart(fig_periodo, width="stretch")

col_semana, col_mes = st.columns(2)
serie_semanal = resumir_por_periodo(grupo_foco_operacional, "Semanal")
serie_mensal = resumir_por_periodo(grupo_foco_historico, "Mensal")

with col_semana:
    st.markdown("#### Fechamento semanal")
    if not serie_semanal.empty:
        fig_semana = make_subplots(specs=[[{"secondary_y": True}]])
        fig_semana.add_trace(
            go.Bar(
                x=serie_semanal["periodo"],
                y=serie_semanal["faturamento"],
                name="Faturamento",
                marker_color="#4fa3ff",
                opacity=0.92,
                text=serie_semanal["faturamento"].map(formatar_brl),
                textposition="outside",
                hovertemplate="Semana: %{x}<br>Faturamento: %{y:,.2f}<extra></extra>",
            ),
            secondary_y=False,
        )
        fig_semana.add_trace(
            go.Scatter(
                x=serie_semanal["periodo"],
                y=serie_semanal["ticket_medio"],
                mode="lines+markers",
                name="Ticket médio",
                line=dict(color="#ffb547", width=3),
                marker=dict(size=7),
                hovertemplate="Semana: %{x}<br>Ticket médio: %{y:,.2f}<extra></extra>",
            ),
            secondary_y=True,
        )
        fig_semana.update_layout(height=420, margin=dict(l=10, r=10, t=40, b=20), template="plotly_dark", bargap=0.25)
        fig_semana.update_xaxes(title_text="Semana (dd/mm a dd/mm)")
        fig_semana.update_yaxes(title_text="Faturamento", secondary_y=False)
        fig_semana.update_yaxes(title_text="Ticket médio", secondary_y=True)
        st.plotly_chart(fig_semana, width="stretch")
    else:
        st.info("Sem dados para fechamento semanal neste grupo.")

with col_mes:
    st.markdown("#### Fechamento mensal")
    if not serie_mensal.empty:
        fig_mes = go.Figure()
        fig_mes.add_trace(
            go.Bar(
                x=serie_mensal["periodo"],
                y=serie_mensal["valor_servico"],
                name="Serviço",
                marker_color="#52c7a8",
                opacity=0.92,
                text=serie_mensal["valor_servico"].map(formatar_brl),
                textposition="outside",
                hovertemplate="Mês: %{x}<br>Serviço: %{y:,.2f}<extra></extra>",
            ),
        )
        fig_mes.add_trace(
            go.Bar(
                x=serie_mensal["periodo"],
                y=serie_mensal["valor_produto"],
                name="Produto",
                marker_color="#4fa3ff",
                opacity=0.92,
                text=serie_mensal["valor_produto"].map(formatar_brl),
                textposition="outside",
                hovertemplate="Mês: %{x}<br>Produto: %{y:,.2f}<extra></extra>",
            ),
        )
        fig_mes.update_layout(height=420, margin=dict(l=10, r=10, t=40, b=40), barmode="group", legend_title_text="Legenda", template="plotly_dark", bargap=0.3)
        fig_mes.update_xaxes(title_text="Mês")
        for _, row in serie_mensal.iterrows():
            fig_mes.add_annotation(
                x=row["periodo"],
                y=-max(float(row["valor_servico"]), float(row["valor_produto"])) * 0.05 if max(float(row["valor_servico"]), float(row["valor_produto"])) else 0,
                text=f"Total: {formatar_brl(float(row['faturamento']))}",
                showarrow=False,
                yanchor="top",
                font=dict(size=11, color="#dce6f7"),
            )
        st.plotly_chart(fig_mes, width="stretch")
    else:
        st.info("Sem dados para fechamento mensal neste grupo.")

st.markdown("### 3. Risco por grupo")
st.caption("Risco total = OS em aberto + inadimplência vencida. Quanto maior o valor, maior a atenção necessária.")
grupos_risco = resumo_grupos[
    ["grupo_cliente", "faturamento", "qtd_os_abertas", "valor_os_abertas", "qtd_titulos_vencidos", "valor_inadimplencia", "risco_total", "risco_pct"]
].copy()
grupos_risco = grupos_risco.sort_values(by="risco_total", ascending=False)
for col in ["faturamento", "valor_os_abertas", "valor_inadimplencia", "risco_total"]:
    grupos_risco[col] = grupos_risco[col].map(formatar_brl)
grupos_risco["risco_pct"] = grupos_risco["risco_pct"].apply(lambda v: "N/D" if pd.isna(v) else f"{float(v):.1f}%")
grupos_risco["qtd_os_abertas"] = grupos_risco["qtd_os_abertas"].astype(int)
grupos_risco["qtd_titulos_vencidos"] = grupos_risco["qtd_titulos_vencidos"].astype(int)
st.dataframe(
    grupos_risco.head(10),
    width="stretch",
    hide_index=True,
    column_config={
        "grupo_cliente": st.column_config.TextColumn("Grupo"),
        "faturamento": st.column_config.TextColumn("Faturamento"),
        "qtd_os_abertas": st.column_config.NumberColumn("OS abertas"),
        "valor_os_abertas": st.column_config.TextColumn("Valor OS abertas"),
        "qtd_titulos_vencidos": st.column_config.NumberColumn("Títulos vencidos"),
        "valor_inadimplencia": st.column_config.TextColumn("Valor inadimplência"),
        "risco_total": st.column_config.TextColumn("Risco total"),
        "risco_pct": st.column_config.TextColumn("% risco / faturamento"),
    },
)
st.caption("Risco total = valor das OS em aberto + valor da inadimplência vencida. É um indicador de atenção, não de faturamento.")

# ======================================================
# TABELA RESUMO GERENCIAL
# ======================================================

# ======================================================
# RODAPÉ
# ======================================================
log("Renderizando rodapé...")
st.markdown("---")
st.markdown("### Próximo nível deste painel")
st.markdown(
    """
1. **Consolidar grupos econômicos** com uma tabela de mapeamento externa editável.  
2. **Cruzar OS com financeiro e notas** para validar faturamento por cliente e operação.  
3. **Separar visão por grupo e por cliente operacional** para análise mais precisa.  
4. **Adicionar metas e comparativos** mês a mês, cliente a cliente, ticket e produtividade.  
"""
)

log("App finalizado com sucesso.")

