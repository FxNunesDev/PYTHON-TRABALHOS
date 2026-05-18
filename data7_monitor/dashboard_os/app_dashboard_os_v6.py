from datetime import date
import re
import unicodedata
from pathlib import Path
import sys
import calendar

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Garante imports do projeto quando o app roda a partir de dashboard_os
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import executar_query
from queries_data7 import (
    QUERY_BASE_FISCAL_OFICIAL_V16,
    QUERY_BASE_MASTER_DADOS_V6,
)


st.set_page_config(
    page_title="Data7 Control Center",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


PAGINA_VISAO_GERAL = "Visão Geral"
PAGINA_OPERACIONAL = "Operacional"
PAGINA_FINANCEIRO = "Financeiro"
PAGINAS = [PAGINA_VISAO_GERAL, PAGINA_OPERACIONAL, PAGINA_FINANCEIRO]
SITUACOES_OS = ["Todas as situa\u00e7\u00f5es", "Em aberto", "Faturada/fechada", "Cancelada"]
COBERTURA_PLACA = ["Todos", "Com placa v\u00e1lida", "Sem placa v\u00e1lida"]
VISOES_TEMPORAIS = ["Di\u00e1rio", "Semanal", "Mensal"]
COBERTURA_MINIMA_PLACA = 3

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

TEXTOS_UI = {
    "header": {
        "eyebrow": "Data7 Control Center",
        "title": "Visão executiva v6",
        "subtitle": "Leitura fiscal oficial, operação e financeiro no período filtrado, com base real do PostgreSQL e evolução incremental.",
        "badges": [
            "Base oficial PostgreSQL",
            "Atualização em tempo real",
            "v6 Premium",
        ],
    },
    "sidebar": {
        "nav_title": "Navegação",
        "nav_caption": "Acesso rápido às áreas principais do painel.",
        "filters_title": "Filtros",
        "filters_caption": "Filtros conectados à base oficial do PostgreSQL.",
        "source_label": "Fonte oficial",
        "source_value": "PostgreSQL",
        "page_label": "Página",
        "period_label": "Período rápido",
        "period_start_label": "Data inicial",
        "period_end_label": "Data final",
        "group_label": "Grupo em foco",
        "client_label": "Cliente em foco",
        "status_label": "Situação da OS",
        "plate_label": "Vínculo de placa",
        "granularity_label": "Granularidade temporal",
    },
    "filters": {
        "title": "Filtros aplicados",
        "period_label": "Período filtrado",
        "group_label": "Grupo em foco",
        "client_label": "Cliente em foco",
        "os_label": "OS",
        "plate_label": "Placa",
        "granularity_label": "Granularidade",
    },
    "evidence": {
        "lines_label": "Linhas filtradas",
        "clients_label": "Clientes distintos",
        "groups_label": "Grupos distintos",
        "period_title": "Período efetivo",
        "period_note": "Faixa aplicada nos filtros. A última data da base aparece abaixo, separada.",
        "evidence_line": "Base carregada do PostgreSQL. Registros após os filtros atuais: <strong>{linhas}</strong> | clientes distintos: <strong>{clientes}</strong> | grupos distintos: <strong>{grupos}</strong> | última data encontrada na base: <strong>{ultima_data}</strong>",
    },
    "general": {
        "title": "Visão Geral",
        "caption": "Leitura executiva do período filtrado, com base fiscal oficial e apoio da base operacional.",
    },
    "operacional": {
        "block_title": "Operacional",
        "block_caption": "Indicadores da base operacional de OS no período filtrado.",
        "page_title": "Operacional",
        "page_caption": "Leitura executiva da base operacional de OS no período filtrado.",
        "page_tags": ["OS", "Cobertura", "Produtividade"],
        "page_graficos": "Gráficos de OS",
        "page_detalhamento": "Detalhamento operacional",
        "page_alertas": "Alertas operacionais",
        "cards": {
            "os_periodo": {
                "label": "OS no período",
                "note": "Volume total de OS no recorte atual.",
                "grupo": "Operacional",
            },
            "os_aberto": {
                "label": "OS em aberto",
                "note": "Contagem deduplicada de OS abertas.",
                "grupo": "Operacional",
            },
            "valor_aberto": {
                "label": "Valor operacional em aberto",
                "note": "Base consolidada das OS abertas.",
                "grupo": "Operacional",
            },
            "ticket_os": {
                "label": "Ticket médio por OS",
                "note": "Faturamento dividido pelas OS válidas.",
                "grupo": "Eficiência",
            },
        },
    },
    "fiscal": {
        "block_title": "Faturamento fiscal oficial",
        "block_caption": "Base fiscal oficial de notas emitidas no período filtrado.",
        "chart_title": "Faturamento fiscal oficial diário",
        "chart_caption": "Base fiscal oficial de notas emitidas no período filtrado. Barras = faturamento diário; linha = ticket médio diário.",
        "chart_bar_label": "Faturamento diário",
        "chart_line_label": "Ticket médio diário",
        "chart_average_label": "Média do faturamento",
        "chart_x_title": "Data",
        "chart_y_title": "Faturamento fiscal diário",
        "chart_y2_title": "Ticket médio diário",
        "cards": {
            "faturamento_total": {
                "label": "Faturamento fiscal oficial",
                "note": "Valor total apurado na base fiscal oficial.",
                "grupo": "Fiscal",
            },
            "qtd_vendas": {
                "label": "Número de vendas",
                "note": "Vendas consolidadas pelo número da venda.",
                "grupo": "Fiscal",
            },
            "clientes_faturados": {
                "label": "Clientes faturados reais",
                "note": "Clientes distintos presentes na base fiscal oficial.",
                "grupo": "Fiscal",
            },
            "ticket_venda": {
                "label": "Ticket médio por venda",
                "note": "Faturamento fiscal oficial dividido pelas vendas válidas.",
                "grupo": "Fiscal",
            },
        },
    },
    "placa": {
        "block_title": "Cruzamento fiscal / placa",
        "block_caption": "Placas recuperadas pelo cruzamento com a OS, apenas para apoio de vínculo.",
        "cards": {
            "placas_distintas": {
                "label": "Placas distintas",
                "note": "Placas únicas recuperadas no período.",
                "grupo": "Placa",
            },
            "vendas_vinculadas": {
                "label": "Vendas vinculadas",
                "note": "Vendas fiscais com vínculo de placa.",
                "grupo": "Placa",
            },
            "taxa_vinculo": {
                "label": "Taxa de vínculo",
                "note": "Percentual de vendas fiscais com placa válida.",
                "grupo": "Placa",
            },
            "cobertura_operacional": {
                "label": "Cobertura operacional",
                "note": "Percentual de OS com placa válida na base operacional.",
                "grupo": "Operacional",
            },
        },
    },
    "pages": {
        "operacional": {
            "title": "Operacional",
            "caption": "Leitura executiva da base operacional de OS no período filtrado.",
            "tags": ["OS", "Cobertura", "Produtividade"],
            "graficos": "Gráficos de OS",
            "detalhamento": "Detalhamento operacional",
            "alertas": "Alertas operacionais",
        },
        "financeiro": {
            "title": "Financeiro",
            "caption": "Leitura executiva dos indicadores financeiros no período filtrado.",
            "tags": ["Faturamento", "Inadimplência", "Risco"],
            "graficos": "Gráficos financeiros oficiais",
            "detalhamento": "Detalhamento financeiro oficial",
            "alertas": "Resumo executivo financeiro",
        },
    },
    "reserve": {
        "tables_title": "Área de tabelas",
        "tables_caption": "Espaço reservado para tabelas resumidas e comparativos executivos.",
        "alerts_title": "Alertas / Resumo executivo",
        "alerts_caption": "Espaço reservado para alertas, destaques e resumo executivo da operação.",
    },
    "shell": {
        "graficos": "Gráficos",
        "detalhamento": "Detalhamento",
        "alertas": "Alertas",
    },
    "debug": {
        "title": "Auditoria da carga fiscal e operacional",
        "caption": "Painel opcional para validar período, carga e consistência visual.",
        "section_a": "Seção A - Período",
        "section_b": "Seção B - Fiscal oficial",
        "section_c": "Seção C - Operacional",
        "section_d": "Seção D - Consistência",
        "period_exhibited": "Período exibido",
        "period_applied": "Período exibido = período aplicado",
        "chart_sync": "Gráfico usa o mesmo recorte",
        "status_loaded": "base fiscal carregada",
        "status_empty": "base fiscal vazia",
    },
    "footer": "Data7 Control Center | v6 atual | Painel analítico premium",
}


def inject_theme() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(82, 199, 168, 0.14), transparent 32%),
                    radial-gradient(circle at top right, rgba(79, 163, 255, 0.12), transparent 30%),
                    linear-gradient(180deg, #0b0f17 0%, #0f1420 100%);
                color: #e8eef8;
            }

            .block-container {
                padding-top: 1.4rem;
                padding-bottom: 2rem;
            }

            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, #0e1320 0%, #0b0f17 100%);
                border-right: 1px solid rgba(255, 255, 255, 0.06);
            }

            [data-testid="stSidebar"] .stCaption,
            [data-testid="stSidebar"] .stMarkdown,
            [data-testid="stSidebar"] label {
                color: #d7dfec !important;
            }

            .dcc-hero {
                position: relative;
                overflow: hidden;
                padding: 1.35rem 1.55rem;
                border-radius: 28px;
                background:
                    radial-gradient(circle at top right, rgba(127, 216, 193, 0.12), transparent 28%),
                    radial-gradient(circle at bottom left, rgba(79, 163, 255, 0.10), transparent 26%),
                    linear-gradient(135deg, rgba(18, 24, 37, 0.99), rgba(11, 15, 23, 0.99));
                border: 1px solid rgba(255, 255, 255, 0.10);
                box-shadow: 0 24px 60px rgba(0, 0, 0, 0.34);
                margin-bottom: 1.15rem;
            }

            .dcc-hero::after {
                content: "";
                position: absolute;
                inset: 0;
                border-radius: 28px;
                background: linear-gradient(120deg, rgba(255, 255, 255, 0.06), transparent 35%);
                pointer-events: none;
            }

            .dcc-eyebrow {
                text-transform: uppercase;
                letter-spacing: 0.14em;
                font-size: 0.72rem;
                color: #7fd8c1;
                margin-bottom: 0.45rem;
            }

            .dcc-title {
                font-size: 2.35rem;
                font-weight: 800;
                line-height: 1.1;
                color: #f5f8ff;
                margin-bottom: 0.35rem;
            }

            .dcc-subtitle {
                color: #c6cfde;
                font-size: 0.96rem;
                max-width: 860px;
                line-height: 1.5;
            }

            .dcc-badges {
                display: flex;
                flex-wrap: wrap;
                gap: 0.52rem;
                margin-top: 1rem;
            }

            .dcc-badge {
                display: inline-flex;
                align-items: center;
                gap: 0.35rem;
                padding: 0.42rem 0.82rem;
                border-radius: 999px;
                border: 1px solid rgba(255, 255, 255, 0.12);
                background: rgba(255, 255, 255, 0.06);
                color: #dce6f7;
                font-size: 0.77rem;
                letter-spacing: 0.02em;
            }

            .dcc-badge-dot {
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background: #7fd8c1;
                box-shadow: 0 0 0 4px rgba(127, 216, 193, 0.12);
            }

            .dcc-sidebar-section {
                margin-top: 0.85rem;
                padding-top: 0.7rem;
                border-top: 1px solid rgba(255, 255, 255, 0.08);
            }

            [data-testid="stSidebar"] .stSelectbox,
            [data-testid="stSidebar"] .stDateInput,
            [data-testid="stSidebar"] .stMultiSelect {
                margin-bottom: 0.65rem;
            }

            [data-testid="stSidebar"] hr {
                border-color: rgba(255, 255, 255, 0.10);
                margin: 0.85rem 0;
            }

            [data-testid="stSidebar"] label {
                font-size: 0.92rem !important;
                font-weight: 600 !important;
                letter-spacing: 0.02em;
            }

            .dcc-section-title {
                font-size: 1.12rem;
                font-weight: 700;
                color: #eff4fb;
                margin: 0.35rem 0 0.35rem 0;
            }

            .dcc-panel {
                min-height: 120px;
                padding: 1rem 1rem;
                border-radius: 18px;
                border: 1px dashed rgba(255, 255, 255, 0.12);
                background: rgba(255, 255, 255, 0.03);
                color: #c9d4e4;
            }

            .dcc-panel strong {
                color: #ffffff;
            }

            .dcc-card {
                position: relative;
                padding: 1.25rem 1.15rem 1.1rem 1.15rem;
                border-radius: 20px;
                background:
                    radial-gradient(circle at top right, rgba(127, 216, 193, 0.08), transparent 34%),
                    linear-gradient(180deg, rgba(22, 28, 42, 0.99), rgba(12, 16, 25, 0.99));
                border: 1px solid rgba(255, 255, 255, 0.10);
                box-shadow: 0 16px 36px rgba(0, 0, 0, 0.24);
                min-height: 160px;
                transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease, filter 0.18s ease;
            }

            .dcc-card:hover {
                transform: translateY(-3px);
                border-color: rgba(127, 216, 193, 0.34);
                box-shadow: 0 22px 44px rgba(0, 0, 0, 0.30);
                filter: brightness(1.03);
            }

            .dcc-card-label {
                color: #91a0b8;
                font-size: 0.72rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                margin-bottom: 0.35rem;
            }

            .dcc-card-title {
                color: #ffffff;
                font-size: 0.92rem;
                font-weight: 700;
                margin-bottom: 0.25rem;
            }

            .dcc-card-value {
                color: #7fd8c1;
                font-size: 1.95rem;
                font-weight: 800;
                line-height: 1.2;
                letter-spacing: -0.02em;
            }

            .dcc-card-note {
                color: #b8c3d5;
                font-size: 0.82rem;
                margin-top: 0.4rem;
                line-height: 1.4;
            }

            .dcc-filter-summary {
                padding: 1rem 1.05rem;
                border-radius: 18px;
                border: 1px solid rgba(255, 255, 255, 0.07);
                background: rgba(255, 255, 255, 0.03);
                color: #dce6f7;
            }

            .dcc-filter-summary strong {
                color: #ffffff;
            }

            .dcc-period-shell {
                margin-top: 1rem;
                padding: 1.2rem 1.25rem;
                border-radius: 22px;
                border: 1px solid rgba(127, 216, 193, 0.24);
                background:
                    radial-gradient(circle at top right, rgba(127, 216, 193, 0.11), transparent 34%),
                    linear-gradient(135deg, rgba(255, 255, 255, 0.05), rgba(255, 255, 255, 0.025));
                box-shadow: 0 18px 40px rgba(0, 0, 0, 0.24);
            }

            .dcc-period-label {
                font-size: 0.75rem;
                text-transform: uppercase;
                letter-spacing: 0.10em;
                color: #9ab0c7;
                margin-bottom: 0.45rem;
            }

            .dcc-period-value {
                font-size: 1.65rem;
                font-weight: 900;
                line-height: 1.08;
                letter-spacing: -0.03em;
                color: #ffffff;
            }

            .dcc-period-note {
                margin-top: 0.45rem;
                color: #c7d2e2;
                font-size: 0.82rem;
                line-height: 1.4;
            }

            .dcc-evidence {
                padding: 1rem 1.05rem;
                border-radius: 18px;
                border: 1px solid rgba(255, 255, 255, 0.07);
                background: rgba(255, 255, 255, 0.03);
                color: #dce6f7;
                margin: 0.75rem 0 0.95rem 0;
            }

            .dcc-footer {
                margin-top: 1.15rem;
                padding: 0.9rem 1rem;
                border-radius: 16px;
                border: 1px solid rgba(255, 255, 255, 0.08);
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.04), rgba(255, 255, 255, 0.02));
                color: #90a0b8;
                font-size: 0.78rem;
                letter-spacing: 0.02em;
            }

            .dcc-shell {
                padding: 0.95rem 1rem 0.85rem 1rem;
                border-radius: 24px;
                border: 1px solid rgba(255, 255, 255, 0.08);
                background: rgba(255, 255, 255, 0.02);
                box-shadow: 0 14px 36px rgba(0, 0, 0, 0.18);
                margin-bottom: 1rem;
            }

            .dcc-shell-title {
                font-size: 1.18rem;
                font-weight: 800;
                color: #ffffff;
                margin-bottom: 0.2rem;
            }

            .dcc-shell-caption {
                color: #c6cfde;
                font-size: 0.88rem;
                line-height: 1.45;
                margin-bottom: 0.85rem;
            }

            .dcc-chart-shell {
                padding: 1rem 1rem 0.85rem 1rem;
                border-radius: 24px;
                border: 1px solid rgba(255, 255, 255, 0.08);
                background:
                    radial-gradient(circle at top right, rgba(79, 163, 255, 0.08), transparent 26%),
                    rgba(255, 255, 255, 0.02);
                box-shadow: 0 16px 42px rgba(0, 0, 0, 0.22);
                margin: 0.75rem 0 1rem 0;
            }

            .dcc-chart-head {
                display: flex;
                flex-direction: column;
                gap: 0.2rem;
                margin-bottom: 0.75rem;
            }

            .dcc-chart-title {
                color: #ffffff;
                font-size: 1.08rem;
                font-weight: 800;
            }

            .dcc-chart-caption {
                color: #c6cfde;
                font-size: 0.86rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def log(msg: str) -> None:
    print(msg)


def remover_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto))
    return "".join(ch for ch in texto if not unicodedata.combining(ch))


def normalizar_nome(texto: str) -> str:
    texto = remover_acentos(texto).upper().strip()
    return re.sub(r"\s+", " ", texto)


def limpar_texto(serie: pd.Series) -> pd.Series:
    return (
        serie.fillna("Não informado")
        .astype(str)
        .str.strip()
        .replace({"": "Não informado", "nan": "Não informado", "None": "Não informado"})
    )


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


def formatar_brl(valor) -> str:
    if valor is None or pd.isna(valor):
        return "N/D"
    s = f"{float(valor):,.2f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def formatar_numero(valor) -> str:
    if valor is None or pd.isna(valor):
        return "N/D"
    return f"{int(valor):,}".replace(",", ".")


def formatar_data_br(valor) -> str:
    if valor is None or pd.isna(valor):
        return "N/D"
    if isinstance(valor, pd.Timestamp):
        valor = valor.date()
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    convertido = pd.to_datetime(valor, errors="coerce")
    if pd.isna(convertido):
        return "N/D"
    return convertido.date().strftime("%d/%m/%Y")


def formatar_percentual(valor) -> str:
    if valor is None or pd.isna(valor):
        return "N/D"
    return f"{float(valor):.1f}%".replace(".", ",")


def calcular_ticket_medio(valor: float, quantidade: int, minimo_quantidade: int = 1):
    if quantidade is None or quantidade < minimo_quantidade:
        return None
    return valor / quantidade


def parse_valor_brasil(valor):
    raw = "" if pd.isna(valor) else str(valor).strip()
    if raw == "" or raw.lower() in {"nan", "none", "null"}:
        return 0.0

    s = raw.replace("R$", "").replace(" ", "")

    if "," in s:
        try:
            return float(s.replace(".", "").replace(",", "."))
        except Exception:
            return 0.0

    try:
        return float(s)
    except Exception:
        digits = re.sub(r"[^0-9-]", "", s)
        if digits in {"", "-"}:
            return 0.0
        try:
            return float(digits)
        except Exception:
            return 0.0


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

    return nome_cliente


def extrair_coluna_valor(df: pd.DataFrame, candidatos: list[str]) -> str | None:
    for coluna in candidatos:
        if coluna in df.columns:
            return coluna
    return None


def resolver_grupo_foco(grupo_foco: str, base_referencia: pd.DataFrame | None = None) -> dict:
    resultado = {
        "aplicar": False,
        "grupo_norm": normalizar_nome(grupo_foco),
        "clientes": [],
        "grupos_detectados": [],
        "ambiguidade": False,
        "motivo": "",
    }

    if grupo_foco == "Todos os grupos":
        resultado["motivo"] = "selecao padrao"
        return resultado

    if base_referencia is None or base_referencia.empty:
        resultado["motivo"] = "base de referencia vazia"
        return resultado

    if not {"grupo_cliente", "cliente_nome"}.issubset(base_referencia.columns):
        resultado["motivo"] = "colunas de grupo/cliente ausentes"
        return resultado

    referencia = base_referencia.copy()
    referencia["grupo_norm"] = referencia["grupo_cliente"].fillna("").astype(str).apply(normalizar_nome)
    mascara_grupo = referencia["grupo_norm"].eq(resultado["grupo_norm"])
    clientes = (
        referencia.loc[mascara_grupo, "cliente_nome"]
        .dropna()
        .astype(str)
        .str.strip()
        .tolist()
    )
    grupos_detectados = (
        referencia.loc[mascara_grupo, "grupo_cliente"]
        .dropna()
        .astype(str)
        .str.strip()
        .unique()
        .tolist()
    )

    resultado["clientes"] = sorted({cliente for cliente in clientes if cliente})
    resultado["grupos_detectados"] = sorted({grupo for grupo in grupos_detectados if grupo})
    resultado["aplicar"] = bool(resultado["clientes"])
    resultado["ambiguidade"] = len(resultado["grupos_detectados"]) > 1
    if resultado["aplicar"]:
        resultado["motivo"] = "clientes mapeados pela base operacional"
    else:
        resultado["motivo"] = "sem correspondencia na base operacional"
    return resultado


def conta_os_com_placa(base: pd.DataFrame) -> int:
    if base.empty or "placa_final" not in base.columns or "codordemservico" not in base.columns:
        return 0
    base_valida = base[base["placa_final"].apply(placa_valida)].copy()
    if base_valida.empty:
        return 0
    return int(base_valida["codordemservico"].nunique())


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


def converter_coluna_data(base: pd.DataFrame, col_data: str) -> pd.DataFrame:
    if col_data in base.columns:
        base[col_data] = pd.to_datetime(base[col_data], errors="coerce", dayfirst=True)
    return base


def converter_coluna_valor(base: pd.DataFrame, col_num: str) -> pd.DataFrame:
    if col_num in base.columns:
        base[col_num] = base[col_num].apply(parse_valor_brasil).astype(float)
    return base


def preparar_base(df: pd.DataFrame) -> pd.DataFrame:
    log("Preparando base real do PostgreSQL")

    base = df.copy()
    base.columns = [c.strip().lower().lstrip("\ufeff") for c in base.columns]

    if "valortotal" not in base.columns and "valor_os" in base.columns:
        base["valortotal"] = base["valor_os"]
    if "valortotalfaturado" not in base.columns and "valor_venda" in base.columns:
        base["valortotalfaturado"] = base["valor_venda"]

    faltantes = [c for c in COLUNAS_NECESSARIAS if c not in base.columns]
    if faltantes:
        raise ValueError(f"Colunas esperadas não encontradas: {faltantes}")

    for col_data in ["datafaturamento", "data_abertura", "datafechamento"]:
        base = converter_coluna_data(base, col_data)

    for col_num in [
        "valorservico",
        "valorproduto",
        "valortotal",
        "valortotalfaturado",
        "valor_os",
        "valor_venda",
        "valor_venda_produtos",
        "valor_venda_servicos",
        "valor_recebido",
        "saldo_receber",
        "saldo_atraso",
        "saldo_a_vencer",
    ]:
        base = converter_coluna_valor(base, col_num)

    for col_txt in ["status", "nome_cliente_cadastro", "nomefantasia", "placa_final", "placa_os", "informacoescomplementares"]:
        base[col_txt] = limpar_texto(base[col_txt])

    base["placa_os"] = base["placa_os"].apply(normalizar_placa)
    base["placa_extraida_info"] = base["informacoescomplementares"].apply(extrair_placa_do_texto)
    base["placa_final"] = base["placa_os"]
    base.loc[base["placa_final"].eq(""), "placa_final"] = base.loc[base["placa_final"].eq(""), "placa_extraida_info"]
    base["placa_final"] = base["placa_final"].apply(normalizar_placa)

    base["data_base"] = base["datafaturamento"]
    base.loc[base["data_base"].isna(), "data_base"] = base.loc[base["data_base"].isna(), "data_abertura"]
    base = base[base["data_base"].notna()].copy()
    base = base[(base["data_base"].dt.year >= 2020) & (base["data_base"].dt.year <= 2035)].copy()

    base["cliente_nome"] = [
        montar_nome_cliente(fantasia, cadastro)
        for fantasia, cadastro in zip(base["nomefantasia"], base["nome_cliente_cadastro"])
    ]
    base["grupo_cliente"] = base["cliente_nome"].apply(extrair_grupo_economico)
    base["tem_placa"] = base["placa_final"].apply(lambda x: "Com placa válida" if placa_valida(x) else "Sem placa válida")
    base["os_unica"] = 1
    base["data_dia"] = base["data_base"].dt.date
    return base


@st.cache_data(ttl=120)
def carregar_base_real() -> pd.DataFrame:
    log("Consultando base master no PostgreSQL")
    df = executar_query(QUERY_BASE_MASTER_DADOS_V6)
    return preparar_base(df)


@st.cache_data(ttl=120)
def carregar_base_fiscal_oficial(data_inicio: date, data_final: date) -> pd.DataFrame:
    log(
        f"[AUDITORIA FISCAL] carregar_base_fiscal_oficial(data_inicio={data_inicio:%d/%m/%Y}, "
        f"data_final={data_final:%d/%m/%Y})"
    )
    log("Consultando base fiscal oficial no PostgreSQL")
    df = executar_query(
        QUERY_BASE_FISCAL_OFICIAL_V16,
        {"data_inicio": data_inicio, "data_fim": data_final},
    )
    if df.empty:
        return df

    base = df.copy()
    if "data_emissao" in base.columns:
        base["data_emissao"] = pd.to_datetime(base["data_emissao"], errors="coerce")
    for col in ["valor_servico", "valor_peca", "valor_total"]:
        if col in base.columns:
            base[col] = pd.to_numeric(base[col], errors="coerce").fillna(0)
    if "numero_venda" in base.columns:
        base["numero_venda"] = pd.to_numeric(base["numero_venda"], errors="coerce").astype("Int64")
    return base


def aplicar_filtros_fiscais(base: pd.DataFrame, filtros: dict, base_referencia: pd.DataFrame | None = None) -> pd.DataFrame:
    if base.empty:
        return base.copy()

    filtrada = base.copy()
    valor_total_inicial = float(pd.to_numeric(filtrada["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in filtrada.columns else 0.0
    log(f"[AUDITORIA FILTROS] grupo_foco={filtros.get('grupo_foco', 'Todos os grupos')}")
    log(f"[AUDITORIA FILTROS] cliente_foco={filtros.get('cliente_foco', 'Todos os clientes')}")
    log(f"[AUDITORIA FILTROS] placa={filtros.get('cobertura_placa', 'Todos')}")
    log(f"[AUDITORIA FILTROS] status={filtros.get('situacao_os', 'Todas as situações')}")
    log(f"[AUDITORIA FILTROS] antes filtro data: linhas={len(filtrada)} valor_total={valor_total_inicial:.2f}")

    if "data_emissao" in filtrada.columns:
        data_inicio = filtros.get("data_inicio")
        data_final = filtros.get("data_final")
        if data_inicio is not None:
            filtrada = filtrada[filtrada["data_emissao"].dt.date >= data_inicio].copy()
        if data_final is not None:
            filtrada = filtrada[filtrada["data_emissao"].dt.date <= data_final].copy()
    valor_total_pos_data = float(pd.to_numeric(filtrada["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in filtrada.columns else 0.0
    log(f"[AUDITORIA FILTROS] apos filtro data: linhas={len(filtrada)} valor_total={valor_total_pos_data:.2f}")
    if filtrada.empty:
        log("[AUDITORIA FILTROS] base zerou na etapa de data.")

    grupo_foco = filtros.get("grupo_foco", "Todos os grupos")
    info_grupo = resolver_grupo_foco(grupo_foco, base_referencia)
    if grupo_foco != "Todos os grupos" and "grupo_cliente" in filtrada.columns:
        log(
            f"[AUDITORIA FILTROS] grupo_foco resolvido: aplicar={info_grupo['aplicar']} "
            f"clientes={len(info_grupo['clientes'])} grupos_detectados={len(info_grupo['grupos_detectados'])} "
            f"ambiguidade={info_grupo['ambiguidade']} motivo={info_grupo['motivo']}"
        )
        if info_grupo["aplicar"]:
            clientes_norm = {normalizar_nome(cliente) for cliente in info_grupo["clientes"]}
            cliente_series = filtrada["cliente_nome"].fillna("").astype(str).apply(normalizar_nome)
            filtrada = filtrada[cliente_series.isin(clientes_norm)].copy()
        else:
            log("[AUDITORIA FILTROS] grupo_foco nao aplicado na base fiscal; mantendo base sem filtro de grupo.")
    valor_total_pos_grupo = float(pd.to_numeric(filtrada["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in filtrada.columns else 0.0
    log(f"[AUDITORIA FILTROS] apos filtro grupo: linhas={len(filtrada)} valor_total={valor_total_pos_grupo:.2f}")
    if filtrada.empty:
        log("[AUDITORIA FILTROS] base zerou na etapa de grupo.")

    cliente_foco = filtros.get("cliente_foco", "Todos os clientes")
    if cliente_foco != "Todos os clientes" and "cliente_nome" in filtrada.columns:
        cliente_norm = normalizar_nome(cliente_foco)
        cliente_series = filtrada["cliente_nome"].fillna("").astype(str).apply(normalizar_nome)
        mascara_exata = cliente_series.eq(cliente_norm)
        if mascara_exata.any():
            filtrada = filtrada[mascara_exata].copy()
        else:
            candidatos_cliente = (
                filtrada.loc[cliente_series.str.contains(cliente_norm, na=False), "cliente_nome"]
                .dropna()
                .astype(str)
                .str.strip()
                .unique()
                .tolist()
            )
            if len(candidatos_cliente) == 1:
                candidato_norm = normalizar_nome(candidatos_cliente[0])
                mascara_cliente = cliente_series.eq(candidato_norm)
                filtrada = filtrada[mascara_cliente].copy()
            elif len(candidatos_cliente) > 1:
                log(
                    "[AUDITORIA FILTROS] cliente_foco ambiguo na base fiscal; "
                    f"candidatos={candidatos_cliente}. Filtro ignorado para evitar falso recorte."
                )
            else:
                log("[AUDITORIA FILTROS] cliente_foco nao encontrado na base fiscal; filtro ignorado para evitar base vazia.")
    valor_total_pos_cliente = float(pd.to_numeric(filtrada["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in filtrada.columns else 0.0
    log(f"[AUDITORIA FILTROS] apos filtro cliente: linhas={len(filtrada)} valor_total={valor_total_pos_cliente:.2f}")
    if filtrada.empty:
        log("[AUDITORIA FILTROS] base zerou na etapa de cliente.")

    placa_foco = filtros.get("cobertura_placa", "Todos")
    if placa_foco != "Todos" and "placa_final" in filtrada.columns:
        placa_series = filtrada["placa_final"].fillna("").astype(str).apply(normalizar_placa)
        placa_norm = normalizar_placa(placa_foco)
        mascara_placa = placa_series.eq(placa_norm)
        filtrada = filtrada[mascara_placa].copy()
    valor_total_pos_placa = float(pd.to_numeric(filtrada["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in filtrada.columns else 0.0
    log(f"[AUDITORIA FILTROS] apos filtro placa: linhas={len(filtrada)} valor_total={valor_total_pos_placa:.2f}")
    if filtrada.empty:
        log("[AUDITORIA FILTROS] base zerou na etapa de placa.")

    status_foco = filtros.get("situacao_os", "Todas as situações")
    log("[AUDITORIA FILTROS] filtro status nao aplicado na base fiscal oficial; usado apenas na base operacional.")
    valor_total_final = float(pd.to_numeric(filtrada["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in filtrada.columns else 0.0
    log(f"[AUDITORIA FILTROS] apos filtro status: linhas={len(filtrada)} valor_total={valor_total_final:.2f}")
    if filtrada.empty:
        log("[AUDITORIA FILTROS] base zerou na etapa final.")

    return filtrada


def enriquecer_base_fiscal_com_placa(base_fiscal: pd.DataFrame, base_master: pd.DataFrame) -> pd.DataFrame:
    if base_fiscal.empty or base_master.empty or "numero_venda" not in base_fiscal.columns or "numero_venda" not in base_master.columns:
        return base_fiscal.copy()

    mapa = base_master[["numero_venda", "codordemservico", "placa_final"]].copy()
    mapa = mapa[mapa["numero_venda"].notna()].copy()
    if mapa.empty:
        return base_fiscal.copy()

    mapa["numero_venda"] = pd.to_numeric(mapa["numero_venda"], errors="coerce").astype("Int64")
    if "data_base" in base_master.columns:
        mapa = base_master[["numero_venda", "codordemservico", "placa_final", "data_base"]].copy()
        mapa = mapa[mapa["numero_venda"].notna()].copy()
        mapa["numero_venda"] = pd.to_numeric(mapa["numero_venda"], errors="coerce").astype("Int64")
        mapa = mapa.sort_values(["numero_venda", "data_base"], ascending=[True, False])
        mapa = mapa.drop_duplicates(subset=["numero_venda"], keep="first")
    else:
        mapa = mapa.drop_duplicates(subset=["numero_venda"], keep="first")

    base = base_fiscal.copy()
    base["numero_venda"] = pd.to_numeric(base["numero_venda"], errors="coerce").astype("Int64")
    base = base.merge(mapa[["numero_venda", "codordemservico", "placa_final"]], on="numero_venda", how="left", suffixes=("", "_os"))
    return base


def calcular_kpis_fiscais_oficiais(base_fiscal: pd.DataFrame) -> dict:
    base = base_fiscal.copy()

    faturamento_total = float(pd.to_numeric(base["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in base.columns else 0.0
    notas_emitidas = int(len(base))
    qtd_vendas = int(base["numero_venda"].dropna().nunique()) if "numero_venda" in base.columns else 0
    clientes_faturados = int(base["cliente_nome"].dropna().nunique()) if "cliente_nome" in base.columns else 0

    ticket_medio_venda = calcular_ticket_medio(faturamento_total, qtd_vendas, 1)

    placas_validas = base[base["placa_final"].apply(placa_valida)].copy() if "placa_final" in base.columns else pd.DataFrame()
    placas_distintas = int(placas_validas["placa_final"].nunique()) if not placas_validas.empty else 0
    vendas_com_placa = int(placas_validas["numero_venda"].dropna().nunique()) if not placas_validas.empty and "numero_venda" in placas_validas.columns else 0
    ticket_medio_placa = calcular_ticket_medio(faturamento_total, placas_distintas, 1)

    valor_servico_total = float(pd.to_numeric(base["valor_servico"], errors="coerce").fillna(0).sum()) if "valor_servico" in base.columns else 0.0
    valor_peca_total = float(pd.to_numeric(base["valor_peca"], errors="coerce").fillna(0).sum()) if "valor_peca" in base.columns else 0.0

    return {
        "faturamento_total": faturamento_total,
        "notas_emitidas": notas_emitidas,
        "qtd_vendas": qtd_vendas,
        "clientes_faturados": clientes_faturados,
        "ticket_medio_venda": ticket_medio_venda,
        "ticket_medio_placa": ticket_medio_placa,
        "placas_distintas": placas_distintas,
        "vendas_com_placa": vendas_com_placa,
        "valor_servico_total": valor_servico_total,
        "valor_peca_total": valor_peca_total,
    }


def render_header() -> None:
    st.markdown(
        """
        <div class="dcc-hero">
            <div class="dcc-eyebrow">{eyebrow}</div>
            <div class="dcc-title">{title}</div>
            <div class="dcc-subtitle">
                {subtitle}
            </div>
            <div class="dcc-badges">
                {badges}
            </div>
        </div>
        """.format(
            eyebrow=TEXTOS_UI["header"]["eyebrow"],
            title=TEXTOS_UI["header"]["title"],
            subtitle=TEXTOS_UI["header"]["subtitle"],
            badges="".join(
                f'<span class="dcc-badge"><span class="dcc-badge-dot"></span>{badge}</span>'
                for badge in TEXTOS_UI["header"]["badges"]
            ),
        ),
        unsafe_allow_html=True,
    )


def _deduplicar_os_abertas(base: pd.DataFrame) -> pd.DataFrame:
    if base.empty:
        return pd.DataFrame()

    col_status = "status" if "status" in base.columns else None
    col_data_fat = "datafaturamento" if "datafaturamento" in base.columns else None
    col_valor = "valortotalfaturado" if "valortotalfaturado" in base.columns else None
    col_os = "codordemservico" if "codordemservico" in base.columns else None

    if not all([col_status, col_data_fat, col_valor, col_os]):
        return pd.DataFrame()

    base_pendentes = base[
        (base[col_status].astype(str).str.upper().ne("F"))
        | base[col_data_fat].isna()
        | (pd.to_numeric(base[col_valor], errors="coerce").fillna(0) <= 0)
    ].copy()
    if base_pendentes.empty:
        return base_pendentes

    ordem_cols = [col_os]
    if col_data_fat in base_pendentes.columns:
        ordem_cols.append(col_data_fat)
    if "data_base" in base_pendentes.columns:
        ordem_cols.append("data_base")

    base_pendentes = base_pendentes.sort_values(ordem_cols, na_position="last").drop_duplicates(subset=[col_os], keep="last")
    base_pendentes["valor_total_num"] = pd.to_numeric(base_pendentes[col_valor], errors="coerce").fillna(0)
    return base_pendentes


def _calcular_inadimplencia(base_referencia: pd.DataFrame, ar_detalhado: pd.DataFrame) -> tuple[int, float]:
    if ar_detalhado is None or ar_detalhado.empty:
        return 0, 0.0

    col_cliente_ar = extrair_coluna_valor(ar_detalhado, ["cliente", "nome_cliente_cadastro", "nomefantasia"])
    col_valor_ar = extrair_coluna_valor(ar_detalhado, ["valor_saldo_receber", "valor_aberto", "saldoreceber", "valor"])
    if col_cliente_ar is None or col_valor_ar is None:
        return 0, 0.0

    ar = ar_detalhado.copy()
    ar["valor_num"] = pd.to_numeric(ar[col_valor_ar], errors="coerce").fillna(0)
    ar["cliente_norm"] = ar[col_cliente_ar].apply(normalizar_nome)

    if not base_referencia.empty and {"cliente_nome", "grupo_cliente"}.issubset(base_referencia.columns):
        mapa_clientes = base_referencia[["cliente_nome", "grupo_cliente"]].drop_duplicates().copy()
        mapa_clientes["cliente_norm"] = mapa_clientes["cliente_nome"].apply(normalizar_nome)
        ar = ar.merge(mapa_clientes[["cliente_norm", "grupo_cliente"]], on="cliente_norm", how="left")

    if "grupo_cliente" not in ar.columns:
        ar["grupo_cliente"] = "SEM_GRUPO"
    ar["grupo_cliente"] = ar["grupo_cliente"].fillna("SEM_GRUPO")

    inadimplencia_count = int(ar["codcontareceber"].nunique()) if "codcontareceber" in ar.columns else len(ar)
    inadimplencia_total = float(ar["valor_num"].sum())
    return inadimplencia_count, inadimplencia_total


def calcular_kpis_visao_geral(base_filtrada: pd.DataFrame) -> dict:
    base = base_filtrada.copy()
    open_orders = _deduplicar_os_abertas(base)

    faturamento_total = float(pd.to_numeric(base["valortotalfaturado"], errors="coerce").fillna(0).sum()) if "valortotalfaturado" in base.columns else 0.0
    qtd_os = int(base["codordemservico"].nunique()) if "codordemservico" in base.columns else 0
    qtd_vendas = int(base["numero_venda"].dropna().nunique()) if "numero_venda" in base.columns else 0
    clientes_faturados = 0
    if {"cliente_nome", "valortotalfaturado"}.issubset(base.columns):
        base_faturada = base[pd.to_numeric(base["valortotalfaturado"], errors="coerce").fillna(0) > 0].copy()
        clientes_faturados = int(base_faturada["cliente_nome"].dropna().nunique())

    os_em_aberto = int(open_orders["codordemservico"].nunique()) if not open_orders.empty else 0
    valor_em_aberto = float(open_orders["valor_total_num"].sum()) if not open_orders.empty else 0.0
    inadimplencia_count = int(pd.to_numeric(base["titulos_em_atraso_qtd"], errors="coerce").fillna(0).sum()) if "titulos_em_atraso_qtd" in base.columns else 0
    inadimplencia_total = float(pd.to_numeric(base["saldo_atraso"], errors="coerce").fillna(0).sum()) if "saldo_atraso" in base.columns else 0.0
    titulos_recebidos_total = float(pd.to_numeric(base["valor_recebido"], errors="coerce").fillna(0).sum()) if "valor_recebido" in base.columns else None
    titulos_recebidos_count = int(pd.to_numeric(base["titulos_recebidos_qtd"], errors="coerce").fillna(0).sum()) if "titulos_recebidos_qtd" in base.columns else 0
    titulos_a_vencer_count = int(pd.to_numeric(base["titulos_a_vencer_qtd"], errors="coerce").fillna(0).sum()) if "titulos_a_vencer_qtd" in base.columns else 0
    titulos_a_vencer_total = float(pd.to_numeric(base["saldo_a_vencer"], errors="coerce").fillna(0).sum()) if "saldo_a_vencer" in base.columns else 0.0

    risco_total = valor_em_aberto + inadimplencia_total
    ticket_medio_os = calcular_ticket_medio(faturamento_total, qtd_os, 1)
    ticket_medio_venda = calcular_ticket_medio(faturamento_total, qtd_vendas, 1)
    qtd_os_com_placa = conta_os_com_placa(base)
    cobertura_placa_pct = (qtd_os_com_placa / qtd_os * 100) if qtd_os else 0.0
    ticket_medio_placa = None
    cobertura_placa_suficiente = qtd_os_com_placa >= COBERTURA_MINIMA_PLACA
    if cobertura_placa_suficiente:
        ticket_medio_placa = calcular_ticket_medio(faturamento_total, qtd_os_com_placa, 1)

    return {
        "faturamento_total": faturamento_total,
        "venda_faturada_total": faturamento_total,
        "qtd_os": qtd_os,
        "qtd_vendas": qtd_vendas,
        "clientes_faturados": clientes_faturados,
        "os_operacionais_total": qtd_os,
        "os_em_aberto": os_em_aberto,
        "valor_em_aberto": valor_em_aberto,
        "inadimplencia_count": inadimplencia_count,
        "inadimplencia_total": inadimplencia_total,
        "titulos_em_atraso_total": inadimplencia_total,
        "titulos_recebidos_total": titulos_recebidos_total,
        "titulos_recebidos_count": titulos_recebidos_count,
        "titulos_a_vencer_count": titulos_a_vencer_count,
        "titulos_a_vencer_total": titulos_a_vencer_total,
        "risco_total": risco_total,
        "ticket_medio_os": ticket_medio_os,
        "ticket_medio_venda": ticket_medio_venda,
        "ticket_medio_placa": ticket_medio_placa,
        "qtd_os_com_placa": qtd_os_com_placa,
        "cobertura_placa_pct": cobertura_placa_pct,
        "cobertura_placa_suficiente": cobertura_placa_suficiente,
    }

def montar_serie_faturamento(
    base_filtrada: pd.DataFrame,
    visao_temporal: str,
    coluna_data: str = "data_base",
    coluna_valor: str = "valortotalfaturado",
) -> pd.DataFrame:
    df = base_filtrada.copy()
    if df.empty or coluna_data not in df.columns or coluna_valor not in df.columns:
        return pd.DataFrame(columns=["periodo", "ordem", "faturamento", "qtd_os"])

    df = df[df[coluna_data].notna()].copy()
    if df.empty:
        return pd.DataFrame(columns=["periodo", "ordem", "faturamento", "qtd_os"])

    if visao_temporal == "Diário":
        df["periodo"] = df[coluna_data].dt.strftime("%d/%m/%Y")
        df["ordem"] = df[coluna_data].dt.floor("D")
    elif visao_temporal == "Semanal":
        semana_inicio = df[coluna_data].dt.normalize() - pd.to_timedelta(df[coluna_data].dt.weekday, unit="D")
        semana_fim = semana_inicio + pd.Timedelta(days=6)
        df["periodo"] = semana_inicio.dt.strftime("%d/%m") + " a " + semana_fim.dt.strftime("%d/%m")
        df["ordem"] = semana_inicio
    else:
        df["periodo"] = df[coluna_data].dt.strftime("%m/%Y")
        df["ordem"] = df[coluna_data].dt.year.astype(int) * 100 + df[coluna_data].dt.month.astype(int)

    serie = (
        df.groupby(["periodo", "ordem"], as_index=False)
        .agg(
            faturamento=(coluna_valor, "sum"),
            qtd_os=("codordemservico", "nunique"),
        )
        .sort_values("ordem")
    )
    return serie


def render_kpi_block(titulo: str, descricao: str, cards: list[tuple[str, str, str, str]]) -> None:
    st.markdown(
        f"""
        <div class="dcc-shell">
            <div class="dcc-shell-title">{titulo}</div>
            <div class="dcc-shell-caption">{descricao}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not cards:
        return

    st.markdown('<div style="height: 0.15rem;"></div>', unsafe_allow_html=True)
    cols = st.columns(len(cards))
    for col, (label, value, note, _grupo) in zip(cols, cards):
        with col:
            label_norm = str(label).strip()
            st.markdown(
                f"""
                <div class="dcc-card">
                    <div class="dcc-card-label">{label_norm}</div>
                    <div class="dcc-card-value">{value}</div>
                    <div class="dcc-card-note">{note}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_section_block(titulo: str, descricao: str, etiqueta: str) -> None:
    st.markdown(
        f"""
        <div class="dcc-panel">
            <div class="dcc-card-label">{etiqueta}</div>
            <div class="dcc-card-title">{titulo}</div>
            <div class="dcc-card-note">{descricao}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_shell(
    titulo: str,
    descricao: str,
    etiquetas: list[str],
    bloco_graficos: str,
    bloco_detalhamento: str,
    bloco_alertas: str,
) -> None:
    st.subheader(titulo)
    st.caption(descricao)

    if etiquetas:
        st.markdown(
            " ".join(
                f'<span style="display:inline-block;margin:0 0.4rem 0.35rem 0;padding:0.28rem 0.7rem;border-radius:999px;border:1px solid rgba(255,255,255,0.12);background:rgba(255,255,255,0.04);color:#dce6f7;font-size:0.82rem;">{etiqueta}</span>'
                for etiqueta in etiquetas
            ),
            unsafe_allow_html=True,
        )

    st.write("")
    render_section_block(TEXTOS_UI["shell"]["graficos"], bloco_graficos, "Visual")
    st.write("")
    render_section_block(TEXTOS_UI["shell"]["detalhamento"], bloco_detalhamento, "Tabela")
    st.write("")
    render_section_block(TEXTOS_UI["shell"]["alertas"], bloco_alertas, "Alertas")


def obter_base_fiscal_visao_geral(base_filtrada: pd.DataFrame, filtros: dict) -> pd.DataFrame:
    periodo_inicio, periodo_fim = formatar_periodo_filtrado(filtros)
    log(f"[AUDITORIA FISCAL] filtros recebidos: data_inicio={periodo_inicio}, data_final={periodo_fim}")
    try:
        data_inicio, data_final = obter_periodo_filtro_ativo(filtros)
        base_fiscal = carregar_base_fiscal_oficial(data_inicio, data_final)
    except Exception as e:
        st.error(f"Erro ao carregar a base fiscal oficial do PostgreSQL: {e}")
        return pd.DataFrame()

    if base_fiscal.empty:
        log("[AUDITORIA FISCAL] base fiscal carregada vazia")
        return base_fiscal

    base_fiscal = aplicar_filtros_fiscais(base_fiscal, filtros, base_filtrada)
    total_apos_filtros = float(pd.to_numeric(base_fiscal["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in base_fiscal.columns else 0.0
    log(
        f"[AUDITORIA FISCAL] apos aplicar_filtros_fiscais: linhas={len(base_fiscal)}, "
        f"valor_total={total_apos_filtros:.2f}"
    )
    base_fiscal = enriquecer_base_fiscal_com_placa(base_fiscal, base_filtrada)
    total_apos_placa = float(pd.to_numeric(base_fiscal["valor_total"], errors="coerce").fillna(0).sum()) if "valor_total" in base_fiscal.columns else 0.0
    log(
        f"[AUDITORIA FISCAL] apos enriquecer_base_fiscal_com_placa: linhas={len(base_fiscal)}, "
        f"valor_total={total_apos_placa:.2f}"
    )
    return base_fiscal


def render_cabecalho_visao_geral() -> None:
    st.subheader(TEXTOS_UI["general"]["title"])
    st.caption(TEXTOS_UI["general"]["caption"])


def render_cards_operacionais_visao_geral(kpis_operacionais: dict) -> None:
    render_kpi_block(
        TEXTOS_UI["operacional"]["block_title"],
        TEXTOS_UI["operacional"]["block_caption"],
        [
            (
                TEXTOS_UI["operacional"]["cards"]["os_periodo"]["label"],
                formatar_numero(kpis_operacionais["os_operacionais_total"]),
                TEXTOS_UI["operacional"]["cards"]["os_periodo"]["note"],
                TEXTOS_UI["operacional"]["cards"]["os_periodo"]["grupo"],
            ),
            (
                TEXTOS_UI["operacional"]["cards"]["os_aberto"]["label"],
                formatar_numero(kpis_operacionais["os_em_aberto"]),
                TEXTOS_UI["operacional"]["cards"]["os_aberto"]["note"],
                TEXTOS_UI["operacional"]["cards"]["os_aberto"]["grupo"],
            ),
            (
                TEXTOS_UI["operacional"]["cards"]["valor_aberto"]["label"],
                formatar_brl(kpis_operacionais["valor_em_aberto"]),
                TEXTOS_UI["operacional"]["cards"]["valor_aberto"]["note"],
                TEXTOS_UI["operacional"]["cards"]["valor_aberto"]["grupo"],
            ),
            (
                TEXTOS_UI["operacional"]["cards"]["ticket_os"]["label"],
                formatar_brl(kpis_operacionais["ticket_medio_os"]),
                TEXTOS_UI["operacional"]["cards"]["ticket_os"]["note"],
                TEXTOS_UI["operacional"]["cards"]["ticket_os"]["grupo"],
            ),
        ],
    )


def render_cards_fiscais_visao_geral(kpis_fiscais: dict) -> None:
    render_kpi_block(
        TEXTOS_UI["fiscal"]["block_title"],
        TEXTOS_UI["fiscal"]["block_caption"],
        [
            (
                TEXTOS_UI["fiscal"]["cards"]["faturamento_total"]["label"],
                formatar_brl(kpis_fiscais["faturamento_total"]),
                TEXTOS_UI["fiscal"]["cards"]["faturamento_total"]["note"],
                TEXTOS_UI["fiscal"]["cards"]["faturamento_total"]["grupo"],
            ),
            (
                TEXTOS_UI["fiscal"]["cards"]["qtd_vendas"]["label"],
                formatar_numero(kpis_fiscais["qtd_vendas"]) if kpis_fiscais["qtd_vendas"] else "N/D",
                TEXTOS_UI["fiscal"]["cards"]["qtd_vendas"]["note"],
                TEXTOS_UI["fiscal"]["cards"]["qtd_vendas"]["grupo"],
            ),
            (
                TEXTOS_UI["fiscal"]["cards"]["clientes_faturados"]["label"],
                formatar_numero(kpis_fiscais["clientes_faturados"]) if kpis_fiscais["clientes_faturados"] else "N/D",
                TEXTOS_UI["fiscal"]["cards"]["clientes_faturados"]["note"],
                TEXTOS_UI["fiscal"]["cards"]["clientes_faturados"]["grupo"],
            ),
            (
                TEXTOS_UI["fiscal"]["cards"]["ticket_venda"]["label"],
                formatar_brl(kpis_fiscais["ticket_medio_venda"]),
                TEXTOS_UI["fiscal"]["cards"]["ticket_venda"]["note"],
                TEXTOS_UI["fiscal"]["cards"]["ticket_venda"]["grupo"],
            ),
        ],
    )


def render_grafico_faturamento_fiscal(base_fiscal: pd.DataFrame, filtros: dict) -> None:
    data_inicio, data_final = obter_periodo_filtro_ativo(filtros)
    st.markdown(
        """
        <div class="dcc-chart-shell">
            <div class="dcc-chart-head">
                <div class="dcc-chart-title">{chart_title}</div>
                <div class="dcc-chart-caption">{chart_caption}</div>
            </div>
        """.format(
            chart_title=TEXTOS_UI["fiscal"]["chart_title"],
            chart_caption=TEXTOS_UI["fiscal"]["chart_caption"],
        ),
        unsafe_allow_html=True,
    )

    serie = montar_serie_faturamento(base_fiscal, "Diário", coluna_data="data_emissao", coluna_valor="valor_total")
    if serie.empty:
        st.info("Sem dados suficientes para desenhar o gráfico fiscal no período selecionado.")
    else:
        serie = serie.copy()
        serie["ordem"] = pd.to_datetime(serie["ordem"], errors="coerce")
        intervalo_completo = pd.DataFrame({"ordem": pd.date_range(data_inicio, data_final, freq="D")})
        serie = intervalo_completo.merge(serie, on="ordem", how="left")
        serie["periodo"] = serie["ordem"].dt.strftime("%d/%m/%Y")
        serie["faturamento"] = pd.to_numeric(serie["faturamento"], errors="coerce").fillna(0)
        serie["qtd_os"] = pd.to_numeric(serie["qtd_os"], errors="coerce").fillna(0).astype(int)
        serie["ticket_medio_dia"] = serie.apply(
            lambda row: row["faturamento"] / row["qtd_os"] if row["qtd_os"] else 0,
            axis=1,
        )
        media_faturamento = float(serie["faturamento"].mean()) if not serie.empty else 0.0
        idx_max_faturamento = int(serie["faturamento"].idxmax()) if not serie.empty else None
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=serie["periodo"],
                y=serie["faturamento"],
                name=TEXTOS_UI["fiscal"]["chart_bar_label"],
                marker=dict(
                    color="rgba(82, 199, 168, 0.90)",
                    line=dict(color="rgba(202, 244, 228, 0.30)", width=1.2),
                ),
                opacity=0.97,
                customdata=serie[["periodo", "qtd_os"]],
                hovertemplate=(
                    "Data: %{customdata[0]}<br>"
                    "Faturamento do dia: %{y:$,.2f}<br>"
                    "Quantidade de OS: %{customdata[1]}<extra></extra>"
                ),
                cliponaxis=False,
            )
        )
        if idx_max_faturamento is not None and idx_max_faturamento in serie.index:
            linha_max = serie.loc[idx_max_faturamento]
            fig.add_trace(
                go.Scatter(
                    x=[linha_max["periodo"]],
                    y=[linha_max["faturamento"]],
                    mode="markers",
                    name="Maior faturamento",
                    marker=dict(size=14, color="#ffd166", line=dict(width=2, color="#1b2230"), symbol="diamond"),
                    yaxis="y",
                    hovertemplate="Data: %{x}<br>Faturamento do dia: %{y:$,.2f}<extra></extra>",
                    showlegend=False,
                )
            )
        fig.add_trace(
            go.Scatter(
                x=serie["periodo"],
                y=serie["ticket_medio_dia"],
                name=TEXTOS_UI["fiscal"]["chart_line_label"],
                mode="lines+markers",
                line=dict(color="#8ecbff", width=3.0, shape="spline", smoothing=0.82),
                marker=dict(size=7, color="#8ecbff", line=dict(width=1, color="#0f1420")),
                yaxis="y2",
                customdata=serie[["periodo"]],
                hovertemplate=("Data: %{customdata[0]}<br>" "Ticket médio do dia: %{y:$,.2f}<extra></extra>"),
                cliponaxis=False,
            )
        )
        if media_faturamento:
            fig.add_hline(
                y=media_faturamento,
                line=dict(color="rgba(255,255,255,0.14)", width=1, dash="dot"),
                annotation_text=TEXTOS_UI["fiscal"]["chart_average_label"],
                annotation_position="top left",
                annotation_font=dict(color="#cfd9e8", size=10),
            )
        fig.update_layout(
            height=515,
            margin=dict(l=20, r=30, t=78, b=38),
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            bargap=0.28,
            barmode="overlay",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.08,
                xanchor="right",
                x=1,
                bgcolor="rgba(0,0,0,0)",
                bordercolor="rgba(0,0,0,0)",
                font=dict(size=10),
            ),
            title=dict(
                text=TEXTOS_UI["fiscal"]["chart_title"],
                x=0.02,
                xanchor="left",
                y=0.985,
                yanchor="top",
                font=dict(size=20),
            ),
            hovermode="x unified",
            yaxis=dict(
                title=TEXTOS_UI["fiscal"]["chart_y_title"],
                gridcolor="rgba(255,255,255,0.05)",
                zerolinecolor="rgba(255,255,255,0.09)",
                tickformat=",.0f",
                rangemode="tozero",
                automargin=True,
            ),
            yaxis2=dict(
                title=TEXTOS_UI["fiscal"]["chart_y2_title"],
                overlaying="y",
                side="right",
                showgrid=False,
                zerolinecolor="rgba(255,255,255,0.09)",
                tickformat=",.0f",
                automargin=True,
            ),
            font=dict(color="#e8eef8"),
            hoverlabel=dict(bgcolor="#0f1420", bordercolor="#20304a", font=dict(color="#e8eef8")),
        )
        fig.update_traces(
            selector=dict(type="bar"),
            marker_line_width=0,
            hoverlabel=dict(bgcolor="#0f1420", bordercolor="#20304a", font=dict(color="#e8eef8")),
        )
        fig.update_traces(
            selector=dict(type="scatter"),
            line=dict(width=2.8),
            marker=dict(size=6),
            hoverlabel=dict(bgcolor="#0f1420", bordercolor="#20304a", font=dict(color="#e8eef8")),
        )
        fig.update_xaxes(
            title_text=TEXTOS_UI["fiscal"]["chart_x_title"],
            tickangle=0,
            showgrid=False,
            tickfont=dict(size=11),
            automargin=True,
            nticks=min(8, len(serie)),
            tickformat="%d/%m",
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})
    st.markdown("</div>", unsafe_allow_html=True)


def render_grafico_faturamento_diario_por_cliente(base_fiscal: pd.DataFrame, filtros: dict) -> None:
    data_inicio, data_final = obter_periodo_filtro_ativo(filtros)
    st.markdown(
        """
        <div class="dcc-chart-shell">
            <div class="dcc-chart-head">
                <div class="dcc-chart-title">Evolução diária de faturamento</div>
                <div class="dcc-chart-caption">Barras lado a lado por agrupamento no período selecionado. A linha tracejada mostra a projeção acumulada com base na média diária do recorte.</div>
            </div>
        """,
        unsafe_allow_html=True,
    )

    agrupamento = st.selectbox(
        "Agrupamento do gráfico",
        ["Grupo de cliente", "Cliente"],
        index=0,
        key="grafico_faturamento_por_agrupamento",
        label_visibility="collapsed",
    )
    campo_agrupamento = "grupo_cliente" if agrupamento == "Grupo de cliente" else "cliente_nome"
    rotulo_agrupamento = "Grupo" if agrupamento == "Grupo de cliente" else "Cliente"

    if base_fiscal.empty or not {"data_emissao", "valor_total"}.issubset(base_fiscal.columns):
        st.info("Sem dados suficientes para desenhar a evolução no período selecionado.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    base = base_fiscal.copy()
    base = base[base["data_emissao"].notna()].copy()
    if base.empty:
        st.info("Sem dados suficientes para desenhar a evolução no período selecionado.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    if campo_agrupamento in base.columns:
        base["dimensao_rotulo"] = base[campo_agrupamento].fillna(f"Sem {rotulo_agrupamento.lower()}").astype(str)
    elif "cliente_nome" in base.columns:
        base["dimensao_rotulo"] = base["cliente_nome"].fillna("Sem cliente").astype(str)
    else:
        base["dimensao_rotulo"] = f"Sem {rotulo_agrupamento.lower()}"

    base["dia"] = pd.to_datetime(base["data_emissao"], errors="coerce").dt.floor("D")
    base = base[base["dia"].notna()].copy()
    if base.empty:
        st.info("Sem dados suficientes para desenhar a evolução no período selecionado.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    valor_total_por_dimensao = (
        base.groupby("dimensao_rotulo", as_index=False)["valor_total"]
        .sum()
        .sort_values("valor_total", ascending=False)
    )
    limite_series = 10 if agrupamento == "Cliente" else 8
    outros_label = f"Outros {rotulo_agrupamento.lower()}s"
    dimensoes_plot = valor_total_por_dimensao[valor_total_por_dimensao["valor_total"] > 0]["dimensao_rotulo"].tolist()[:limite_series]
    if not dimensoes_plot:
        dimensoes_plot = [f"Sem {rotulo_agrupamento.lower()}"]
    base["dimensao_plot"] = base["dimensao_rotulo"].where(base["dimensao_rotulo"].isin(dimensoes_plot), outros_label)

    dias = pd.date_range(data_inicio, data_final, freq="D")
    if dias.empty:
        st.info("Período inválido para desenhar a evolução.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    serie_dimensao = (
        base.groupby(["dia", "dimensao_plot"], as_index=False)
        .agg(
            faturamento=("valor_total", "sum"),
            qtd_os=("codordemservico", "nunique"),
        )
    )
    serie_dimensao = (
        serie_dimensao.pivot(index="dia", columns="dimensao_plot", values="faturamento")
        .reindex(dias, fill_value=0)
        .reset_index()
        .rename(columns={"index": "dia"})
    )
    serie_dimensao.columns.name = None

    total_diario = (
        base.groupby("dia", as_index=False)["valor_total"]
        .sum()
        .rename(columns={"valor_total": "faturamento_total"})
        .set_index("dia")
        .reindex(dias, fill_value=0)
        .reset_index()
        .rename(columns={"index": "dia"})
    )
    total_diario["periodo"] = total_diario["dia"].dt.strftime("%d/%m/%Y")
    total_diario["acumulado_real"] = total_diario["faturamento_total"].cumsum()

    data_referencia = min(pd.Timestamp(date.today()).normalize(), pd.Timestamp(data_final))
    base_para_projecao = total_diario[total_diario["dia"] <= data_referencia].copy()
    if base_para_projecao.empty:
        base_para_projecao = total_diario.head(1).copy()
    dias_ate_referencia = max((data_referencia - pd.Timestamp(data_inicio)).days + 1, 1)
    media_diaria = float(base_para_projecao["faturamento_total"].sum()) / dias_ate_referencia if dias_ate_referencia else 0.0
    total_dias_periodo = len(dias)
    total_projetado_periodo = media_diaria * total_dias_periodo
    total_diario["projecao_acumulada"] = [
        media_diaria * (idx + 1) for idx in range(total_dias_periodo)
    ]
    total_diario["projecao_acumulada"] = total_diario["projecao_acumulada"].clip(lower=0)

    if total_diario["faturamento_total"].sum() <= 0:
        st.info("Sem dados suficientes para desenhar a evolução no período selecionado.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    fig = go.Figure()
    palette = [
        "#6aa9ff",
        "#52c7a8",
        "#ffb347",
        "#d66bff",
        "#ff6b8a",
        "#8ecbff",
        "#7bd389",
        "#ffd166",
        "#ff9f1c",
    ]
    dimensao_cols = [col for col in serie_dimensao.columns if col != "dia"]
    dimensao_cols = [col for col in dimensao_cols if float(serie_dimensao[col].sum()) > 0]
    for idx, dimensao in enumerate(dimensao_cols):
        fig.add_trace(
            go.Bar(
                x=total_diario["periodo"],
                y=serie_dimensao[dimensao].fillna(0),
                name=dimensao,
                marker=dict(color=palette[idx % len(palette)], line=dict(color="rgba(255,255,255,0.12)", width=0.4)),
                customdata=pd.DataFrame(
                    {
                        "periodo": total_diario["periodo"],
                        "dimensao": dimensao,
                        "valor": serie_dimensao[dimensao].fillna(0),
                    }
                ),
                hovertemplate=(
                    "Data: %{customdata[0]}<br>"
                    f"{rotulo_agrupamento}: %{{customdata[1]}}<br>"
                    "Faturamento: %{customdata[2]:$,.2f}<extra></extra>"
                ),
                cliponaxis=False,
            )
        )

    fig.add_trace(
        go.Scatter(
            x=total_diario["periodo"],
            y=total_diario["acumulado_real"],
            name="Acumulado real",
            mode="lines+markers",
            line=dict(color="#ffffff", width=2.8, shape="spline", smoothing=0.82),
            marker=dict(size=5, color="#ffffff", line=dict(width=1, color="#1b2230")),
            customdata=total_diario[["periodo"]],
            hovertemplate="Data: %{customdata[0]}<br>Acumulado real: %{y:$,.2f}<extra></extra>",
            yaxis="y2",
            cliponaxis=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=total_diario["periodo"],
            y=total_diario["projecao_acumulada"],
            name="Projeção acumulada",
            mode="lines",
            line=dict(color="#ffb347", width=2.4, dash="dash"),
            customdata=total_diario[["periodo"]],
            hovertemplate="Data: %{customdata[0]}<br>Projeção acumulada: %{y:$,.2f}<extra></extra>",
            yaxis="y2",
            cliponaxis=False,
        )
    )
    fig.update_layout(
        height=620 if agrupamento == "Cliente" else 560,
        margin=dict(l=20, r=30, t=78, b=38),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        bargap=0.08 if agrupamento == "Cliente" else 0.06,
        barmode="group",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.08,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)",
            bordercolor="rgba(0,0,0,0)",
            font=dict(size=10),
        ),
        title=dict(
            text=f"Evolução diária por {rotulo_agrupamento.lower()}",
            x=0.02,
            xanchor="left",
            y=0.985,
            yanchor="top",
            font=dict(size=20),
        ),
        hovermode="x unified",
        yaxis=dict(
            title="Faturamento do dia",
            gridcolor="rgba(255,255,255,0.05)",
            zerolinecolor="rgba(255,255,255,0.09)",
            tickformat=",.0f",
            rangemode="tozero",
            automargin=True,
        ),
        yaxis2=dict(
            title="Acumulado / projeção",
            overlaying="y",
            side="right",
            showgrid=False,
            zerolinecolor="rgba(255,255,255,0.09)",
            tickformat=",.0f",
            automargin=True,
        ),
        font=dict(color="#e8eef8"),
        hoverlabel=dict(bgcolor="#0f1420", bordercolor="#20304a", font=dict(color="#e8eef8")),
    )
    fig.update_traces(
        selector=dict(type="bar"),
        hoverlabel=dict(bgcolor="#0f1420", bordercolor="#20304a", font=dict(color="#e8eef8")),
    )
    fig.update_traces(
        selector=dict(type="scatter"),
        hoverlabel=dict(bgcolor="#0f1420", bordercolor="#20304a", font=dict(color="#e8eef8")),
    )
    fig.update_xaxes(
        title_text="Dias do período",
        tickangle=0,
        showgrid=False,
        tickfont=dict(size=11),
        automargin=True,
        nticks=min(10, len(dias)),
        tickformat="%d/%m",
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})
    st.caption(
        f"Projeção acumulada estimada para o período: {formatar_brl(total_projetado_periodo)}. "
        f"{rotulo_agrupamento}s destacados nas barras: {len(dimensao_cols)}."
    )
    st.markdown("</div>", unsafe_allow_html=True)


def render_cards_placas_visao_geral(kpis_fiscais: dict, kpis_operacionais: dict) -> None:
    qtd_vendas = kpis_fiscais.get("qtd_vendas", 0) or 0
    vendas_vinculadas = kpis_fiscais.get("vendas_com_placa", 0) or 0
    taxa_vinculo = (vendas_vinculadas / qtd_vendas * 100) if qtd_vendas else None
    cobertura_operacional = kpis_operacionais.get("cobertura_placa_pct") if isinstance(kpis_operacionais, dict) else None
    render_kpi_block(
        TEXTOS_UI["placa"]["block_title"],
        TEXTOS_UI["placa"]["block_caption"],
        [
            (
                TEXTOS_UI["placa"]["cards"]["placas_distintas"]["label"],
                formatar_numero(kpis_fiscais["placas_distintas"]) if kpis_fiscais["placas_distintas"] else "N/D",
                TEXTOS_UI["placa"]["cards"]["placas_distintas"]["note"],
                TEXTOS_UI["placa"]["cards"]["placas_distintas"]["grupo"],
            ),
            (
                TEXTOS_UI["placa"]["cards"]["vendas_vinculadas"]["label"],
                formatar_numero(vendas_vinculadas) if vendas_vinculadas else "N/D",
                TEXTOS_UI["placa"]["cards"]["vendas_vinculadas"]["note"],
                TEXTOS_UI["placa"]["cards"]["vendas_vinculadas"]["grupo"],
            ),
            (
                TEXTOS_UI["placa"]["cards"]["taxa_vinculo"]["label"],
                formatar_percentual(taxa_vinculo),
                TEXTOS_UI["placa"]["cards"]["taxa_vinculo"]["note"],
                TEXTOS_UI["placa"]["cards"]["taxa_vinculo"]["grupo"],
            ),
            (
                TEXTOS_UI["placa"]["cards"]["cobertura_operacional"]["label"],
                formatar_percentual(cobertura_operacional),
                TEXTOS_UI["placa"]["cards"]["cobertura_operacional"]["note"],
                TEXTOS_UI["placa"]["cards"]["cobertura_operacional"]["grupo"],
            ),
        ],
    )


def render_blocos_reserva_visao_geral() -> None:
    st.write("")
    render_section_block(
        TEXTOS_UI["reserve"]["tables_title"],
        TEXTOS_UI["reserve"]["tables_caption"],
        "Tabelas",
    )
    st.write("")
    render_section_block(
        TEXTOS_UI["reserve"]["alerts_title"],
        TEXTOS_UI["reserve"]["alerts_caption"],
        "Alertas",
    )


def render_visao_geral(base_filtrada: pd.DataFrame, filtros: dict, base_fiscal: pd.DataFrame | None = None) -> None:
    kpis_operacionais = calcular_kpis_visao_geral(base_filtrada)
    if base_fiscal is None:
        base_fiscal = obter_base_fiscal_visao_geral(base_filtrada, filtros)
    kpis_fiscais = calcular_kpis_fiscais_oficiais(base_fiscal)

    # CHECKLIST DE REGRESSAO V6
    # [ ] filtros afetam KPIs operacionais
    # [ ] filtros afetam KPIs fiscais
    # [ ] gráfico usa o mesmo período filtrado
    # [ ] base fiscal oficial continua sendo a fonte do faturamento
    # [ ] cruzamento numero_venda -> placa_final preservado
    # [ ] textos da visão geral permanecem coerentes
    # [ ] ordem visual dos blocos preservada
    # [ ] launcher .bat revisado ao final da sprint

    render_cabecalho_visao_geral()
    render_cards_operacionais_visao_geral(kpis_operacionais)

    st.write("")
    render_cards_fiscais_visao_geral(kpis_fiscais)

    render_grafico_faturamento_fiscal(base_fiscal, filtros)
    st.write("")
    render_grafico_faturamento_diario_por_cliente(base_fiscal, filtros)

    st.write("")
    render_cards_placas_visao_geral(kpis_fiscais, kpis_operacionais)

    st.caption(
        "O faturamento exibido nesta seção vem da base fiscal oficial de notas emitidas. O cruzamento com a ordem de serviço serve apenas para recuperar placa."
    )

    render_blocos_reserva_visao_geral()


def render_operacional() -> None:
    render_page_shell(
        TEXTOS_UI["pages"]["operacional"]["title"],
        TEXTOS_UI["pages"]["operacional"]["caption"],
        TEXTOS_UI["pages"]["operacional"]["tags"],
        TEXTOS_UI["pages"]["operacional"]["graficos"],
        TEXTOS_UI["pages"]["operacional"]["detalhamento"],
        TEXTOS_UI["pages"]["operacional"]["alertas"],
    )


def render_financeiro() -> None:
    render_page_shell(
        TEXTOS_UI["pages"]["financeiro"]["title"],
        TEXTOS_UI["pages"]["financeiro"]["caption"],
        TEXTOS_UI["pages"]["financeiro"]["tags"],
        TEXTOS_UI["pages"]["financeiro"]["graficos"],
        TEXTOS_UI["pages"]["financeiro"]["detalhamento"],
        TEXTOS_UI["pages"]["financeiro"]["alertas"],
    )



def render_sidebar(base: pd.DataFrame) -> dict:
    st.sidebar.markdown(f"## {TEXTOS_UI['sidebar']['nav_title']}")
    st.sidebar.caption(TEXTOS_UI["sidebar"]["nav_caption"])
    pagina = st.sidebar.selectbox(TEXTOS_UI["sidebar"]["page_label"], PAGINAS, index=0, key="filtro_pagina")

    st.sidebar.markdown('<div class="dcc-sidebar-section"></div>', unsafe_allow_html=True)
    st.sidebar.markdown(f"## {TEXTOS_UI['sidebar']['filters_title']}")
    st.sidebar.caption(TEXTOS_UI["sidebar"]["filters_caption"])

    data_min_base = base["data_base"].min().date()
    data_max_base = base["data_base"].max().date()
    if "filtro_periodo_rapido" not in st.session_state:
        st.session_state["filtro_periodo_rapido"] = "Mês atual"
    if "filtro_data_inicio" not in st.session_state:
        st.session_state["filtro_data_inicio"] = max(data_min_base, date.today().replace(day=1))
    if "filtro_data_final" not in st.session_state:
        st.session_state["filtro_data_final"] = min(data_max_base, date.today())

    opcoes_periodo = ["Mês atual", "Últimos 7 dias", "Últimos 15 dias", "Últimos 30 dias", "Período completo", "Personalizado"]
    if st.session_state["filtro_periodo_rapido"] not in opcoes_periodo:
        st.session_state["filtro_periodo_rapido"] = "Mês atual"

    st.sidebar.markdown("#### Período rápido")
    periodo_rapido = st.sidebar.selectbox(
        TEXTOS_UI["sidebar"]["period_label"],
        opcoes_periodo,
        index=opcoes_periodo.index(st.session_state["filtro_periodo_rapido"]),
        key="filtro_periodo_rapido",
        label_visibility="collapsed",
    )

    if periodo_rapido == "Personalizado":
        st.sidebar.markdown("##### Período personalizado")
        data_inicio = st.sidebar.date_input(
            TEXTOS_UI["sidebar"]["period_start_label"],
            key="filtro_data_inicio",
            format="DD/MM/YYYY",
        )
        data_final = st.sidebar.date_input(
            TEXTOS_UI["sidebar"]["period_end_label"],
            key="filtro_data_final",
            format="DD/MM/YYYY",
        )
        if data_inicio > data_final:
            st.sidebar.error("A data inicial não pode ser maior que a data final.")
            st.stop()
    else:
        data_inicio, data_final = obter_periodo_rapido_os(periodo_rapido, data_min_base, data_max_base)
        st.session_state["filtro_data_inicio"] = data_inicio
        st.session_state["filtro_data_final"] = data_final

    base_periodo = base[(base["data_base"].dt.date >= data_inicio) & (base["data_base"].dt.date <= data_final)].copy()

    st.sidebar.caption(f"Período ativo: {formatar_data_br(data_inicio)} a {formatar_data_br(data_final)}")
    st.sidebar.caption("Datas exibidas em DD/MM/YYYY")
    st.sidebar.divider()

    grupos_disponiveis = sorted(base_periodo["grupo_cliente"].dropna().unique().tolist()) if not base_periodo.empty else []
    grupos_opcoes = ["Todos os grupos"] + grupos_disponiveis
    if "filtro_grupo" not in st.session_state or st.session_state["filtro_grupo"] not in grupos_opcoes:
        st.session_state["filtro_grupo"] = "Todos os grupos"
    grupo_foco = st.sidebar.selectbox(TEXTOS_UI["sidebar"]["group_label"], grupos_opcoes, key="filtro_grupo")

    base_grupo = base_periodo if grupo_foco == "Todos os grupos" else base_periodo[base_periodo["grupo_cliente"] == grupo_foco].copy()
    clientes_disponiveis = sorted(base_grupo["cliente_nome"].dropna().unique().tolist()) if not base_grupo.empty else []
    clientes_opcoes = ["Todos os clientes"] + clientes_disponiveis
    if "filtro_cliente" not in st.session_state or st.session_state["filtro_cliente"] not in clientes_opcoes:
        st.session_state["filtro_cliente"] = "Todos os clientes"
    cliente_foco = st.sidebar.selectbox(TEXTOS_UI["sidebar"]["client_label"], clientes_opcoes, key="filtro_cliente")

    if "filtro_situacao" not in st.session_state:
        st.session_state["filtro_situacao"] = "Todas as situações"
    situacao_os = st.sidebar.selectbox(TEXTOS_UI["sidebar"]["status_label"], SITUACOES_OS, key="filtro_situacao")

    if "filtro_cobertura" not in st.session_state:
        st.session_state["filtro_cobertura"] = "Todos"
    cobertura_placa = st.sidebar.selectbox(TEXTOS_UI["sidebar"]["plate_label"], COBERTURA_PLACA, key="filtro_cobertura")

    if "filtro_visao_temporal" not in st.session_state:
        st.session_state["filtro_visao_temporal"] = "Mensal"
    visao_temporal = st.sidebar.selectbox(TEXTOS_UI["sidebar"]["granularity_label"], VISOES_TEMPORAIS, key="filtro_visao_temporal")

    if "filtro_debug" not in st.session_state:
        st.session_state["filtro_debug"] = False
    modo_debug = st.sidebar.checkbox("Modo debug", key="filtro_debug")

    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**{TEXTOS_UI['sidebar']['source_label']}**  \n{TEXTOS_UI['sidebar']['source_value']}")

    log(f"[PERÍODO RÁPIDO OS] {periodo_rapido} -> {formatar_data_br(data_inicio)} a {formatar_data_br(data_final)}")
    log(f"[PERÍODO FISCAL OS] {periodo_rapido} -> {formatar_data_br(data_inicio)} a {formatar_data_br(data_final)}")
    log(f"[PERÍODO OPERACIONAL OS] {periodo_rapido} -> {formatar_data_br(data_inicio)} a {formatar_data_br(data_final)}")

    return {
        "pagina": pagina,
        "periodo_rapido": periodo_rapido,
        "data_inicio": data_inicio,
        "data_final": data_final,
        "grupo_foco": grupo_foco,
        "cliente_foco": cliente_foco,
        "situacao_os": situacao_os,
        "cobertura_placa": cobertura_placa,
        "visao_temporal": visao_temporal,
        "modo_debug": modo_debug,
    }

def aplicar_filtros(base: pd.DataFrame, filtros: dict) -> pd.DataFrame:
    return aplicar_filtros_centrais(base, filtros)


def _ultimo_dia_mes(data_base: date) -> date:
    return date(data_base.year, data_base.month, calendar.monthrange(data_base.year, data_base.month)[1])


def obter_periodo_rapido_os(periodo_rapido: str, periodo_min: date, periodo_max: date) -> tuple[date, date]:
    hoje = date.today()
    if periodo_rapido == "Mês atual":
        inicio = max(hoje.replace(day=1), periodo_min)
        fim = min(hoje, periodo_max)
        return inicio, fim
    if periodo_rapido == "Últimos 7 dias":
        inicio = max(hoje - pd.Timedelta(days=6), periodo_min)
        fim = min(hoje, periodo_max)
        return inicio, fim
    if periodo_rapido == "Últimos 15 dias":
        inicio = max(hoje - pd.Timedelta(days=14), periodo_min)
        fim = min(hoje, periodo_max)
        return inicio, fim
    if periodo_rapido == "Últimos 30 dias":
        inicio = max(hoje - pd.Timedelta(days=29), periodo_min)
        fim = min(hoje, periodo_max)
        return inicio, fim
    if periodo_rapido == "Período completo":
        return periodo_min, periodo_max
    return periodo_min, periodo_max


def obter_periodo_filtro_ativo(filtros: dict | None = None) -> tuple[date, date]:
    if filtros is not None:
        data_inicio = filtros.get("data_inicio")
        data_final = filtros.get("data_final")
        if isinstance(data_inicio, date) and isinstance(data_final, date):
            return data_inicio, data_final

    data_inicio = st.session_state.get("filtro_data_inicio")
    data_final = st.session_state.get("filtro_data_final")
    if isinstance(data_inicio, date) and isinstance(data_final, date):
        return data_inicio, data_final

    hoje = date.today()
    return hoje, hoje


def formatar_periodo_filtrado(filtros: dict | None = None) -> tuple[str, str]:
    data_inicio, data_final = obter_periodo_filtro_ativo(filtros)
    return (
        data_inicio.strftime("%d/%m/%Y"),
        data_final.strftime("%d/%m/%Y"),
    )


def aplicar_filtros_centrais(base: pd.DataFrame, filtros: dict) -> pd.DataFrame:
    if base.empty:
        return base.copy()

    filtrada = base.copy()

    if "data_base" in filtrada.columns:
        data_inicio = filtros.get("data_inicio")
        data_final = filtros.get("data_final")
        if data_inicio is not None:
            filtrada = filtrada[filtrada["data_base"].dt.date >= data_inicio].copy()
        if data_final is not None:
            filtrada = filtrada[filtrada["data_base"].dt.date <= data_final].copy()

    grupo_foco = filtros.get("grupo_foco", "Todos os grupos")
    if grupo_foco != "Todos os grupos" and "grupo_cliente" in filtrada.columns:
        filtrada = filtrada[filtrada["grupo_cliente"] == grupo_foco].copy()

    cliente_foco = filtros.get("cliente_foco", "Todos os clientes")
    if cliente_foco != "Todos os clientes" and "cliente_nome" in filtrada.columns:
        filtrada = filtrada[filtrada["cliente_nome"] == cliente_foco].copy()

    situacao_os = filtros.get("situacao_os", "Todas as situações")
    status_map = {
        "Em aberto": "A",
        "Faturada/fechada": "F",
        "Cancelada": "C",
    }
    if situacao_os != "Todas as situações" and "status" in filtrada.columns:
        status_alvo = status_map.get(situacao_os)
        if status_alvo:
            filtrada = filtrada[filtrada["status"].astype(str).str.upper().eq(status_alvo)].copy()

    cobertura_placa = filtros.get("cobertura_placa", "Todos")
    if cobertura_placa != "Todos" and "tem_placa" in filtrada.columns:
        filtrada = filtrada[filtrada["tem_placa"] == cobertura_placa].copy()

    return filtrada



def render_filters_summary(filtros: dict) -> None:
    st.markdown(f"### {TEXTOS_UI['filters']['title']}")
    periodo_inicio, periodo_fim = formatar_periodo_filtrado(filtros)
    st.markdown(
        f'''
        <div class="dcc-filter-summary">
            <strong>{TEXTOS_UI["sidebar"]["page_label"]}:</strong> {filtros["pagina"]}<br>
            <strong>{TEXTOS_UI["sidebar"]["period_label"]}:</strong> {filtros.get("periodo_rapido", "N/D")}<br>
            <strong>{TEXTOS_UI["filters"]["period_label"]}:</strong> {periodo_inicio} a {periodo_fim}<br>
            <strong>{TEXTOS_UI["filters"]["group_label"]}:</strong> {filtros["grupo_foco"]} | <strong>{TEXTOS_UI["filters"]["client_label"]}:</strong> {filtros["cliente_foco"]}<br>
            <strong>{TEXTOS_UI["filters"]["os_label"]}:</strong> {filtros["situacao_os"]} | <strong>{TEXTOS_UI["filters"]["plate_label"]}:</strong> {filtros["cobertura_placa"]} | <strong>{TEXTOS_UI["filters"]["granularity_label"]}:</strong> {filtros["visao_temporal"]}
        </div>
        ''',
        unsafe_allow_html=True,
    )


def render_evidence(base_filtrada: pd.DataFrame, filtros: dict) -> None:
    linhas = len(base_filtrada)
    clientes = int(base_filtrada["cliente_nome"].nunique()) if "cliente_nome" in base_filtrada.columns else 0
    grupos = int(base_filtrada["grupo_cliente"].nunique()) if "grupo_cliente" in base_filtrada.columns else 0
    periodo_inicio, periodo_fim = formatar_periodo_filtrado(filtros)
    if not base_filtrada.empty and "data_base" in base_filtrada.columns:
        ultima_data_base = base_filtrada["data_base"].max().strftime("%d/%m/%Y")
    else:
        ultima_data_base = "Sem registros"

    cards = [
        (TEXTOS_UI["evidence"]["lines_label"], formatar_numero(linhas), "Base efetiva após os filtros selecionados."),
        (TEXTOS_UI["evidence"]["clients_label"], formatar_numero(clientes), "Clientes únicos na base filtrada."),
        (TEXTOS_UI["evidence"]["groups_label"], formatar_numero(grupos), "Grupos únicos no recorte atual."),
    ]

    cols = st.columns([1, 1, 1])
    for col, (titulo, valor, nota) in zip(cols, cards):
        with col:
            st.markdown(
                f'''
                <div style="
                    min-height: 96px;
                    padding: 0.95rem 1rem;
                    border-radius: 18px;
                    border: 1px solid rgba(255, 255, 255, 0.08);
                    background: rgba(255, 255, 255, 0.03);
                    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.15);
                ">
                    <div style="font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.08em; color: #91a0b8; margin-bottom: 0.35rem;">{titulo}</div>
                    <div style="font-size: 1.55rem; font-weight: 800; line-height: 1.22; color: #ffffff; word-break: break-word; overflow-wrap: anywhere; white-space: normal;">{valor}</div>
                    <div style="font-size: 0.82rem; color: #b8c3d5; margin-top: 0.35rem;">{nota}</div>
                </div>
                ''',
                unsafe_allow_html=True,
            )

    st.markdown(
        f'''
        <div class="dcc-period-shell">
            <div class="dcc-period-label">{TEXTOS_UI["evidence"]["period_title"]}</div>
            <div class="dcc-period-value">{periodo_inicio}<br>a {periodo_fim}</div>
            <div class="dcc-period-note">{TEXTOS_UI["evidence"]["period_note"]}</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'''
        <div class="dcc-evidence">
            {TEXTOS_UI["evidence"]["evidence_line"].format(
                linhas=formatar_numero(linhas),
                clientes=formatar_numero(clientes),
                grupos=formatar_numero(grupos),
                ultima_data=ultima_data_base,
            )}
        </div>
        ''',
        unsafe_allow_html=True,
    )


def render_debug_panel(base_operacional: pd.DataFrame, base_fiscal: pd.DataFrame, filtros: dict, kpis_fiscais: dict) -> None:
    periodo_inicio, periodo_fim = formatar_periodo_filtrado(filtros)
    total_fiscal = float(pd.to_numeric(base_fiscal["valor_total"], errors="coerce").fillna(0).sum()) if not base_fiscal.empty and "valor_total" in base_fiscal.columns else 0.0
    status_carga = TEXTOS_UI["debug"]["status_loaded"] if not base_fiscal.empty else TEXTOS_UI["debug"]["status_empty"]
    periodo_sincronizado = periodo_inicio == filtros["data_inicio"].strftime("%d/%m/%Y") and periodo_fim == filtros["data_final"].strftime("%d/%m/%Y")
    sinal_consistencia = "✅ sincronizado" if periodo_sincronizado else "⚠ revisar divergência"
    kpis_operacionais = calcular_kpis_visao_geral(base_operacional)

    with st.expander(TEXTOS_UI["debug"]["title"], expanded=False):
        st.caption(TEXTOS_UI["debug"]["caption"])
        st.markdown(
            f"""
            <div class="dcc-evidence">
                <strong>{TEXTOS_UI["debug"]["section_a"]}</strong><br>
                Período rápido: <strong>{filtros.get("periodo_rapido", "N/D")}</strong><br>
                Data inicial aplicada: <strong>{filtros["data_inicio"].strftime("%d/%m/%Y")}</strong><br>
                Data final aplicada: <strong>{filtros["data_final"].strftime("%d/%m/%Y")}</strong><br>
                {TEXTOS_UI["debug"]["period_exhibited"]}: <strong>{periodo_inicio} a {periodo_fim}</strong><br>
                Granularidade atual: <strong>{filtros["visao_temporal"]}</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown(
            f"""
            <div class="dcc-evidence">
                <strong>{TEXTOS_UI["debug"]["section_b"]}</strong><br>
                Linhas base fiscal: <strong>{formatar_numero(len(base_fiscal))}</strong><br>
                Valor total fiscal: <strong>{formatar_brl(total_fiscal)}</strong><br>
                Notas emitidas: <strong>{formatar_numero(kpis_fiscais["notas_emitidas"])}</strong><br>
                Status da carga: <strong>{status_carga}</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown(
            f"""
            <div class="dcc-evidence">
                <strong>{TEXTOS_UI["debug"]["section_c"]}</strong><br>
                Linhas base operacional filtrada: <strong>{formatar_numero(len(base_operacional))}</strong><br>
                OS no período: <strong>{formatar_numero(kpis_operacionais["os_operacionais_total"])}</strong><br>
                OS em aberto: <strong>{formatar_numero(kpis_operacionais["os_em_aberto"])}</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        st.markdown(
            f"""
            <div class="dcc-evidence">
                <strong>{TEXTOS_UI["debug"]["section_d"]}</strong><br>
                {TEXTOS_UI["debug"]["period_applied"]}: <strong>{sinal_consistencia}</strong><br>
                {TEXTOS_UI["debug"]["chart_sync"]}: <strong>{sinal_consistencia}</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_footer() -> None:
    st.markdown(
        """
        <div class="dcc-footer">
            {footer}
        </div>
        """.format(footer=TEXTOS_UI["footer"]),
        unsafe_allow_html=True,
    )

def main() -> None:
    inject_theme()

    try:
        base = carregar_base_real()
    except Exception as e:
        st.error(f"Erro ao carregar a base real do PostgreSQL: {e}")
        st.stop()

    filtros = render_sidebar(base)
    log(
        "[AUDITORIA FILTROS] filtros ativos: "
        f"pagina={filtros['pagina']} | "
        f"periodo_rapido={filtros.get('periodo_rapido', 'N/D')} | "
        f"data_inicio={filtros['data_inicio']:%d/%m/%Y} | "
        f"data_final={filtros['data_final']:%d/%m/%Y} | "
        f"grupo_foco={filtros['grupo_foco']} | "
        f"cliente_foco={filtros['cliente_foco']} | "
        f"situacao_os={filtros['situacao_os']} | "
        f"cobertura_placa={filtros['cobertura_placa']} | "
        f"visao_temporal={filtros['visao_temporal']} | "
        f"modo_debug={filtros['modo_debug']}"
    )
    render_header()
    render_filters_summary(filtros)

    base_visao_geral = aplicar_filtros_centrais(base, filtros)
    render_evidence(base_visao_geral, filtros)

    pagina = filtros["pagina"]
    if pagina == PAGINA_VISAO_GERAL:
        base_fiscal_visao_geral = obter_base_fiscal_visao_geral(base_visao_geral, filtros)
        render_visao_geral(base_visao_geral, filtros, base_fiscal_visao_geral)
        if filtros.get("modo_debug"):
            st.write("")
            render_debug_panel(base_visao_geral, base_fiscal_visao_geral, filtros, calcular_kpis_fiscais_oficiais(base_fiscal_visao_geral))
    elif pagina == PAGINA_OPERACIONAL:
        render_operacional()
    elif pagina == PAGINA_FINANCEIRO:
        render_financeiro()
    else:
        st.error("Página não reconhecida.")

    render_footer()


if __name__ == "__main__":
    main()





