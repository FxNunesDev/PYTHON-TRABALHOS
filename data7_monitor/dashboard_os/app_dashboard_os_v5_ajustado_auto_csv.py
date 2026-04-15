import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
from datetime import datetime, date
import re
import unicodedata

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
st.caption("Base extraída do Data7 com visão financeira, operacional e consolidada por grupo econômico")

BASE_DIR = Path(__file__).resolve().parent
PASTAS_BUSCA_CSV = [
    BASE_DIR,
    BASE_DIR / "saida",
    BASE_DIR.parent / "saida",
]
PADRAO_CSV = "base_faturamento_os_*.csv"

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
    "nome_cliente_cadastro",
    "nomefantasia",
    "placa_final",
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


# ======================================================
# LEITURA / PARSE
# ======================================================
def localizar_csv_mais_recente() -> Path:
    candidatos = []
    for pasta in PASTAS_BUSCA_CSV:
        if pasta.exists() and pasta.is_dir():
            encontrados = list(pasta.glob(PADRAO_CSV))
            if encontrados:
                log(f"CSV(s) encontrado(s) em {pasta}: {[arq.name for arq in encontrados]}")
            candidatos.extend(encontrados)

    if not candidatos:
        locais = " | ".join(str(p) for p in PASTAS_BUSCA_CSV)
        raise FileNotFoundError(
            f"Nenhum CSV encontrado com o padrão '{PADRAO_CSV}' nas pastas: {locais}"
        )

    arquivo_recente = max(candidatos, key=lambda arq: arq.stat().st_mtime)
    log(f"CSV mais recente selecionado: {arquivo_recente}")
    return arquivo_recente



def carregar_csv(caminho: Path | None = None) -> pd.DataFrame:
    caminho_final = caminho if caminho is not None else localizar_csv_mais_recente()
    log(f"Tentando carregar CSV padrão: {caminho_final}")
    if not caminho_final.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_final}")

    df = pd.read_csv(caminho_final, sep=None, engine="python", encoding="utf-8")
    log(f"CSV padrão carregado com sucesso | linhas={len(df)} | colunas={len(df.columns)}")
    return df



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
    s = s.replace(" ", "")

    # padrão brasileiro clássico: 1.234,56
    if "," in s:
        s_num = s.replace(".", "").replace(",", ".")
        try:
            return float(s_num), "virgula_decimal"
        except Exception:
            return 0.0, "erro_virgula"

    # inteiros puros
    if re.fullmatch(r"-?\d+", s):
        try:
            return float(s), "inteiro_puro"
        except Exception:
            return 0.0, "erro_inteiro"

    # formato com grupos por ponto, comum em exportações ruins do Data7
    # Ex.: 4.000.000.000.000 pode significar 400,00
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", s):
        negativo = s.startswith("-")
        digits = re.sub(r"\D", "", s)
        inteiro = int(digits) if digits else 0

        # gera alternativas e deixa a sanitização da coluna escolher a escala final
        candidatos = []
        for escala in [1, 1e2, 1e4, 1e6, 1e8, 1e10]:
            candidatos.append(inteiro / escala)
        # escolha inicial conservadora: maior escala para evitar explosão imediata
        val = candidatos[-1] if len(digits) >= 11 else candidatos[0]
        return (-val if negativo else val), "grupos_ponto_heuristico"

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



def sanitizar_escala_coluna(serie: pd.Series, col_num: str) -> tuple[pd.Series, int, dict]:
    serie = serie.astype(float).copy()
    positivos = serie[serie > 0]
    if positivos.empty:
        return serie, 0, {"acao": "sem_positivos"}

    p95 = float(positivos.quantile(0.95))
    mediana = float(positivos.median())
    fator = 0
    limite_superior = 500000.0 if col_num != "valorproduto" else 200000.0

    # Reduz escala se os valores estiverem incompatíveis com uma OS real
    while p95 > limite_superior and fator < 10:
        serie = serie / 10.0
        fator += 1
        positivos = serie[serie > 0]
        if positivos.empty:
            break
        p95 = float(positivos.quantile(0.95))
        mediana = float(positivos.median())

    return serie, fator, {"acao": "divisao_por_10" if fator else "mantido", "p95": p95, "mediana": mediana}



def converter_coluna_valor(base: pd.DataFrame, col_num: str) -> pd.DataFrame:
    log(f"Tratando coluna numérica: {col_num}")
    amostra_antes = base[col_num].head(5).tolist()
    log(f"{col_num} | amostra antes={amostra_antes}")

    parseados = base[col_num].apply(parse_valor_brasil)
    base[col_num] = parseados.apply(lambda x: x[0]).astype(float)
    origem = parseados.apply(lambda x: x[1])

    base[col_num], fator_ajuste, info_ajuste = sanitizar_escala_coluna(base[col_num], col_num)
    log(f"{col_num} | origens de parsing={origem.value_counts(dropna=False).to_dict()} | ajuste_escala={info_ajuste} | fator_div10={fator_ajuste}")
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
def consolidar_por_os(base: pd.DataFrame) -> pd.DataFrame:
    log("Consolidando base por OS para evitar duplicidade de soma...")
    if base.empty:
        return base.copy()

    base_ord = base.sort_values(["codordemservico", "data_base", "valortotalfaturado"], ascending=[True, False, False]).copy()
    agregada = (
        base_ord.groupby("codordemservico", as_index=False)
        .agg(
            data_base=("data_base", "max"),
            datafaturamento=("datafaturamento", "max"),
            data_abertura=("data_abertura", "min"),
            datafechamento=("datafechamento", "max"),
            status=("status", "last"),
            valorservico=("valorservico", "max"),
            valorproduto=("valorproduto", "max"),
            valortotal=("valortotal", "max"),
            valortotalfaturado=("valortotalfaturado", "max"),
            nome_cliente_cadastro=("nome_cliente_cadastro", "last"),
            nomefantasia=("nomefantasia", "last"),
            placa_final=("placa_final", "last"),
            cliente_nome=("cliente_nome", "last"),
            grupo_cliente=("grupo_cliente", "last"),
            tem_placa=("tem_placa", "last"),
            ano=("ano", "last"),
            mes=("mes", "last"),
            mes_nome=("mes_nome", "last"),
            data_dia=("data_dia", "last"),
            ano_semana=("ano_semana", "last"),
        )
    )
    agregada["os_unica"] = 1
    log(f"Base consolidada por OS | linhas_origem={len(base)} | os_unicas={len(agregada)}")
    return agregada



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

    for col_txt in ["status", "nome_cliente_cadastro", "nomefantasia", "placa_final"]:
        log(f"Tratando coluna texto: {col_txt}")
        base[col_txt] = limpar_texto(base[col_txt])
        log(f"{col_txt} | distintos={base[col_txt].nunique()}")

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

    ano_atual = datetime.now().year
    antes = len(base)
    base = base[(base["data_base"].dt.year >= 2020) & (base["data_base"].dt.year <= ano_atual)].copy()
    log(f"Removidos por ano fora da faixa 2020-{ano_atual}: {antes - len(base)}")

    # Remove datas futuras irreais que contaminam mês/ano no painel
    hoje = pd.Timestamp(date.today())
    antes = len(base)
    base = base[base["data_base"] <= hoje].copy()
    log(f"Removidos por data futura acima de hoje ({hoje.date()}): {antes - len(base)}")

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
    base["tem_placa"] = base["placa_final"].apply(lambda x: "Com placa" if x != "Não informado" else "Sem placa")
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


@st.cache_data
def carregar_dados(uploaded_file):
    log("Entrou em carregar_dados()")
    if uploaded_file is not None:
        log(f"Arquivo enviado pelo usuário: {uploaded_file.name}")
        df = pd.read_csv(uploaded_file, sep=None, engine="python")
        log(f"Upload lido com sucesso | linhas={len(df)} | colunas={len(df.columns)}")
        return preparar_base(df)

    log("Nenhum upload detectado, buscando automaticamente o CSV mais recente.")
    df = carregar_csv()
    return preparar_base(df)


# ======================================================
# SIDEBAR
# ======================================================
log("Montando sidebar...")
st.sidebar.header("Filtros")
upload = st.sidebar.file_uploader("Envie um CSV atualizado", type=["csv"])

try:
    base = carregar_dados(upload)
except Exception as e:
    log(f"Erro ao carregar base: {repr(e)}")
    st.error(f"Erro ao carregar a base: {e}")
    st.stop()

log("Calculando opções de filtros...")

anos = sorted(base["ano"].dropna().unique().tolist())
log(f"Anos disponíveis: {anos}")
anos_padrao = [max(anos)] if anos else []
log(f"Anos padrão: {anos_padrao}")

if "filtro_anos" not in st.session_state:
    st.session_state["filtro_anos"] = anos_padrao.copy()

anos_sel = st.sidebar.multiselect("Ano", anos, key="filtro_anos")
log(f"Anos selecionados no filtro: {anos_sel}")
if not anos_sel:
    anos_sel = anos.copy()
    log(f"Nenhum ano selecionado. Assumindo todos os anos: {anos_sel}")

meses = sorted(base.loc[base["ano"].isin(anos_sel), "mes_nome"].dropna().unique().tolist(), key=chave_mes_ano)
log(f"Meses disponíveis conforme anos selecionados: {meses}")

anos_assinatura = tuple(sorted(anos_sel))
meses_atuais_estado = st.session_state.get("filtro_meses", [])
meses_atuais_validos = [m for m in meses_atuais_estado if m in meses]
anos_assinatura_anterior = tuple(st.session_state.get("_anos_assinatura_meses", ()))

log(f"Assinatura atual dos anos: {anos_assinatura}")
log(f"Assinatura anterior dos anos: {anos_assinatura_anterior}")
log(f"Meses atuais no session_state: {meses_atuais_estado}")
log(f"Meses atuais válidos no session_state: {meses_atuais_validos}")

if anos_assinatura != anos_assinatura_anterior:
    st.session_state["filtro_meses"] = meses.copy()
    st.session_state["_anos_assinatura_meses"] = anos_assinatura
    log("Anos mudaram. Session_state de meses resetado para todos os meses disponíveis do novo conjunto de anos.")
else:
    if meses_atuais_estado != meses_atuais_validos:
        st.session_state["filtro_meses"] = meses_atuais_validos
        log("Session_state de meses saneado para remover meses inválidos.")
    elif "filtro_meses" not in st.session_state:
        st.session_state["filtro_meses"] = meses.copy()
        log("Session_state de meses não existia. Inicializado com todos os meses disponíveis.")

if not st.session_state.get("filtro_meses"):
    st.session_state["filtro_meses"] = meses.copy()
    log("Session_state de meses estava vazio. Recarregado com todos os meses disponíveis.")

meses_sel = st.sidebar.multiselect("Mês", meses, key="filtro_meses")
log(f"Meses selecionados no filtro: {meses_sel}")
if not meses_sel:
    meses_sel = meses.copy()
    st.session_state["filtro_meses"] = meses.copy()
    log(f"Nenhum mês selecionado. Assumindo todos os meses disponíveis: {meses_sel}")

base_filtro_inicial = base[base["ano"].isin(anos_sel) & base["mes_nome"].isin(meses_sel)].copy()

# Grupo econômico
lista_grupos = sorted(base_filtro_inicial["grupo_cliente"].dropna().unique().tolist())
if "filtro_grupos" not in st.session_state:
    st.session_state["filtro_grupos"] = lista_grupos.copy()

# saneamento
st.session_state["filtro_grupos"] = [g for g in st.session_state.get("filtro_grupos", []) if g in lista_grupos]
if not st.session_state["filtro_grupos"]:
    st.session_state["filtro_grupos"] = lista_grupos.copy()

grupos_sel = st.sidebar.multiselect("Grupo econômico", lista_grupos, key="filtro_grupos")
log(f"Grupos disponíveis={len(lista_grupos)} | selecionados={len(grupos_sel)}")
if not grupos_sel:
    grupos_sel = lista_grupos.copy()
    st.session_state["filtro_grupos"] = lista_grupos.copy()
    log("Nenhum grupo selecionado. Assumindo todos.")

base_pos_grupo = base_filtro_inicial[base_filtro_inicial["grupo_cliente"].isin(grupos_sel)].copy()

# Cliente específico dentro do grupo
lista_clientes = sorted(base_pos_grupo["cliente_nome"].dropna().unique().tolist())
if "filtro_clientes" not in st.session_state:
    st.session_state["filtro_clientes"] = lista_clientes.copy()

clientes_estado_validos = [c for c in st.session_state.get("filtro_clientes", []) if c in lista_clientes]
if clientes_estado_validos != st.session_state.get("filtro_clientes", []):
    st.session_state["filtro_clientes"] = clientes_estado_validos
if not st.session_state.get("filtro_clientes"):
    st.session_state["filtro_clientes"] = lista_clientes.copy()

clientes_sel = st.sidebar.multiselect("Cliente específico", lista_clientes, key="filtro_clientes")
log(f"Clientes específicos disponíveis={len(lista_clientes)} | selecionados={len(clientes_sel)}")
if not clientes_sel:
    clientes_sel = lista_clientes.copy()
    st.session_state["filtro_clientes"] = lista_clientes.copy()
    log("Nenhum cliente específico selecionado. Assumindo todos do grupo.")

status = sorted(base["status"].dropna().unique().tolist())
status_sel = st.sidebar.multiselect("Status", status, default=status)
log(f"Status disponíveis={len(status)} | selecionados={len(status_sel)}")
if not status_sel:
    status_sel = status.copy()
    log("Nenhum status selecionado. Assumindo todos.")

placas_opcoes = sorted(base["tem_placa"].dropna().unique().tolist())
placa_sel = st.sidebar.multiselect("Situação da placa", placas_opcoes, default=placas_opcoes)
log(f"Situação da placa disponíveis={placas_opcoes} | selecionadas={placa_sel}")
if not placa_sel:
    placa_sel = placas_opcoes.copy()
    log("Nenhuma situação de placa selecionada. Assumindo todas.")

log("Aplicando filtros na base...")
base_f = base[
    base["ano"].isin(anos_sel)
    & base["mes_nome"].isin(meses_sel)
    & base["grupo_cliente"].isin(grupos_sel)
    & base["cliente_nome"].isin(clientes_sel)
    & base["status"].isin(status_sel)
    & base["tem_placa"].isin(placa_sel)
].copy()
log(f"Base filtrada | linhas={len(base_f)}")

base_f_os = consolidar_por_os(base_f)
log(f"Base filtrada consolidada por OS | linhas={len(base_f_os)}")

if base_f_os.empty:
    st.warning("Nenhum registro encontrado com os filtros selecionados.")
    st.stop()

# ======================================================
# KPIs
# ======================================================
log("Calculando KPIs...")
faturamento_total = base_f_os["valortotalfaturado"].sum()
qtd_os = base_f_os["codordemservico"].nunique()
grupos_ativos = base_f_os["grupo_cliente"].nunique()
clientes_ativos = base_f_os["cliente_nome"].nunique()
placas_ativas = base_f_os.loc[base_f_os["placa_final"] != "Não informado", "placa_final"].nunique()
ticket_medio_os = faturamento_total / qtd_os if qtd_os else 0
ticket_medio_placa = faturamento_total / placas_ativas if placas_ativas else 0

log(
    f"KPIs | faturamento_total={faturamento_total} | qtd_os={qtd_os} | grupos_ativos={grupos_ativos} | "
    f"clientes_ativos={clientes_ativos} | placas_ativas={placas_ativas} | ticket_medio_os={ticket_medio_os} | "
    f"ticket_medio_placa={ticket_medio_placa}"
)

c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
c1.metric("Faturamento total", formatar_brl(faturamento_total))
c2.metric("Qtd. OS", f"{qtd_os:,}".replace(",", "."))
c3.metric("Ticket médio OS", formatar_brl(ticket_medio_os))
c4.metric("Ticket médio placa", formatar_brl(ticket_medio_placa))
c5.metric("Grupos ativos", f"{grupos_ativos:,}".replace(",", "."))
c6.metric("Clientes ativos", f"{clientes_ativos:,}".replace(",", "."))
c7.metric("Placas ativas", f"{placas_ativas:,}".replace(",", "."))

# ======================================================
# GRÁFICOS PRINCIPAIS
# ======================================================
log("Montando gráficos principais...")
col1, col2 = st.columns((2, 1))

with col1:
    serie_fat = base_f_os.groupby("data_dia", as_index=False)["valortotalfaturado"].sum().sort_values("data_dia")
    log(f"Série faturamento por dia | linhas={len(serie_fat)}")
    fig_fat_tempo = px.line(
        serie_fat,
        x="data_dia",
        y="valortotalfaturado",
        title="Faturamento por dia",
        markers=True,
    )
    fig_fat_tempo.update_layout(yaxis_title="Faturamento", xaxis_title="Data")
    st.plotly_chart(fig_fat_tempo, width="stretch")

with col2:
    top_grupos = (
        base_f_os.groupby("grupo_cliente", as_index=False)["valortotalfaturado"]
        .sum()
        .sort_values("valortotalfaturado", ascending=False)
        .head(10)
    )
    log(f"Top grupos | linhas={len(top_grupos)}")
    fig_top_grupos = px.bar(
        top_grupos,
        x="valortotalfaturado",
        y="grupo_cliente",
        orientation="h",
        title="Top grupos por faturamento",
        text_auto=".2s",
    )
    fig_top_grupos.update_layout(yaxis_title="", xaxis_title="Faturamento")
    st.plotly_chart(fig_top_grupos, width="stretch")

col3, col4 = st.columns(2)

with col3:
    mensal = (
        base_f_os.groupby("mes_nome", as_index=False)
        .agg(
            faturamento=("valortotalfaturado", "sum"),
            qtd_os=("codordemservico", "nunique"),
        )
        .sort_values("mes_nome", key=lambda s: s.map(chave_mes_ano))
    )
    mensal["ticket_medio"] = mensal["faturamento"] / mensal["qtd_os"].replace(0, 1)
    log(f"Resumo mensal: {mensal.to_dict(orient='records')}")

    fig_mensal = make_subplots(specs=[[{"secondary_y": True}]])
    fig_mensal.add_bar(x=mensal["mes_nome"], y=mensal["faturamento"], name="Faturamento")
    fig_mensal.add_scatter(
        x=mensal["mes_nome"], y=mensal["ticket_medio"], mode="lines+markers", name="Ticket médio", secondary_y=True
    )
    fig_mensal.update_layout(title="Evolução mensal: faturamento e ticket médio")
    fig_mensal.update_xaxes(title_text="Mês")
    fig_mensal.update_yaxes(title_text="Faturamento", secondary_y=False)
    fig_mensal.update_yaxes(title_text="Ticket médio", secondary_y=True)
    st.plotly_chart(fig_mensal, width="stretch")

with col4:
    serv_x_prod = pd.DataFrame(
        {
            "tipo": ["Serviços", "Produtos"],
            "valor": [base_f_os["valorservico"].sum(), base_f_os["valorproduto"].sum()],
        }
    )
    log(f"Receita serviços x produtos: {serv_x_prod.to_dict(orient='records')}")
    fig_serv_prod = px.bar(
        serv_x_prod,
        x="tipo",
        y="valor",
        title="Receita de serviços x produtos",
        text_auto=".2s",
    )
    fig_serv_prod.update_layout(xaxis_title="", yaxis_title="Valor")
    st.plotly_chart(fig_serv_prod, width="stretch")

# ======================================================
# LEITURA GERENCIAL
# ======================================================
log("Montando insights operacionais...")
st.subheader("Leitura gerencial")
col5, col6 = st.columns(2)

with col5:
    grupo_resumo = (
        base_f_os.groupby("grupo_cliente", as_index=False)
        .agg(
            faturamento=("valortotalfaturado", "sum"),
            qtd_os=("codordemservico", "nunique"),
            clientes=("cliente_nome", "nunique"),
        )
    )
    grupo_resumo["ticket_medio"] = grupo_resumo["faturamento"] / grupo_resumo["qtd_os"].replace(0, 1)
    grupo_resumo = grupo_resumo.sort_values("ticket_medio", ascending=False).head(10)
    log(f"Top ticket médio por grupo | linhas={len(grupo_resumo)}")

    fig_ticket = px.bar(
        grupo_resumo,
        x="ticket_medio",
        y="grupo_cliente",
        orientation="h",
        title="Top ticket médio por grupo",
        text_auto=".2s",
    )
    fig_ticket.update_layout(yaxis_title="", xaxis_title="Ticket médio")
    st.plotly_chart(fig_ticket, width="stretch")

with col6:
    if len(grupos_sel) == 1:
        top_clientes = (
            base_f_os.groupby("cliente_nome", as_index=False)["valortotalfaturado"]
            .sum()
            .sort_values("valortotalfaturado", ascending=False)
            .head(10)
        )
        titulo = f"Top clientes dentro de {grupos_sel[0]}"
        eixo = "cliente_nome"
        log(f"Top clientes no grupo selecionado | linhas={len(top_clientes)}")
        fig_rel = px.bar(
            top_clientes,
            x="valortotalfaturado",
            y=eixo,
            orientation="h",
            title=titulo,
            text_auto=".2s",
        )
    else:
        participacao = (
            base_f_os.groupby("grupo_cliente", as_index=False)["valortotalfaturado"]
            .sum()
            .sort_values("valortotalfaturado", ascending=False)
            .head(8)
        )
        titulo = "Participação dos grupos na receita"
        log(f"Participação grupos | linhas={len(participacao)}")
        fig_rel = px.pie(
            participacao,
            names="grupo_cliente",
            values="valortotalfaturado",
            title=titulo,
            hole=0.45,
        )
    st.plotly_chart(fig_rel, width="stretch")

col7, col8 = st.columns(2)
with col7:
    placa_status = base_f_os.groupby("tem_placa", as_index=False)["codordemservico"].nunique()
    log(f"Distribuição placa: {placa_status.to_dict(orient='records')}")
    fig_placa = px.pie(
        placa_status,
        names="tem_placa",
        values="codordemservico",
        title="OS com placa x sem placa",
    )
    st.plotly_chart(fig_placa, width="stretch")

with col8:
    conc = (
        base_f_os.groupby("grupo_cliente", as_index=False)["valortotalfaturado"]
        .sum()
        .sort_values("valortotalfaturado", ascending=False)
    )
    top1 = float(conc.head(1)["valortotalfaturado"].sum())
    top3 = float(conc.head(3)["valortotalfaturado"].sum())
    top5 = float(conc.head(5)["valortotalfaturado"].sum())
    base_conc = pd.DataFrame(
        {
            "faixa": ["Top 1 grupo", "Top 3 grupos", "Top 5 grupos"],
            "valor": [top1, top3, top5],
        }
    )
    log(f"Concentração de receita: {base_conc.to_dict(orient='records')}")
    fig_conc = px.bar(base_conc, x="faixa", y="valor", title="Concentração de receita por grupo", text_auto=".2s")
    fig_conc.update_layout(xaxis_title="", yaxis_title="Faturamento")
    st.plotly_chart(fig_conc, width="stretch")

# ======================================================
# TABELA RESUMO GERENCIAL
# ======================================================
st.subheader("Resumo por grupo")
resumo_grupo = (
    base_f_os.groupby("grupo_cliente", as_index=False)
    .agg(
        faturamento=("valortotalfaturado", "sum"),
        qtd_os=("codordemservico", "nunique"),
        clientes=("cliente_nome", "nunique"),
        placas=("placa_final", lambda s: s[s != "Não informado"].nunique()),
    )
    .sort_values("faturamento", ascending=False)
)
resumo_grupo["ticket_medio"] = resumo_grupo["faturamento"] / resumo_grupo["qtd_os"].replace(0, 1)
resumo_grupo_fmt = resumo_grupo.copy()
for col in ["faturamento", "ticket_medio"]:
    resumo_grupo_fmt[col] = resumo_grupo_fmt[col].map(formatar_brl)
st.dataframe(resumo_grupo_fmt, width="stretch", hide_index=True)

# ======================================================
# TABELA DETALHADA
# ======================================================
log("Montando tabela detalhada...")
st.subheader("Detalhamento das OS")

tabela = base_f_os[
    [
        "data_base",
        "codordemservico",
        "status",
        "grupo_cliente",
        "cliente_nome",
        "nome_cliente_cadastro",
        "placa_final",
        "valorservico",
        "valorproduto",
        "valortotalfaturado",
    ]
].copy()

tabela = tabela.sort_values(["data_base", "codordemservico"], ascending=[False, False])
tabela["data_base"] = tabela["data_base"].dt.strftime("%d/%m/%Y")
for col in ["valorservico", "valorproduto", "valortotalfaturado"]:
    tabela[col] = tabela[col].map(formatar_brl)

log(f"Tabela final | linhas={len(tabela)}")
st.dataframe(tabela, width="stretch", hide_index=True)

# ======================================================
# AUDITORIA DE BASE
# ======================================================
with st.expander("Auditoria da base e consistência de cliente"):
    st.markdown("**Colunas usadas pelo painel**")
    st.write(
        {
            "filtro_grupo": "grupo_cliente",
            "filtro_cliente": "cliente_nome",
            "top_grupos": "grupo_cliente",
            "detalhamento": ["grupo_cliente", "cliente_nome", "nome_cliente_cadastro"],
            "fonte_kpis_e_graficos": "base consolidada por OS",
        }
    )

    resumo_qualidade = pd.DataFrame([
        {
            "linhas_filtradas": len(base_f),
            "os_unicas": base_f["codordemservico"].nunique(),
            "linhas_excedentes": max(len(base_f) - base_f["codordemservico"].nunique(), 0),
            "faturamento_soma_linhas": formatar_brl(base_f["valortotalfaturado"].sum()),
            "faturamento_consolidado_os": formatar_brl(base_f_os["valortotalfaturado"].sum()),
            "maior_data_base": base_f_os["data_base"].max().strftime("%d/%m/%Y") if not base_f_os.empty else "-",
        }
    ])
    st.markdown("**Resumo de qualidade da base filtrada**")
    st.dataframe(resumo_qualidade, width="stretch", hide_index=True)

    auditoria_clientes = (
        base_f_os.groupby(["grupo_cliente", "cliente_nome", "nome_cliente_cadastro"], as_index=False)
        .agg(
            qtd_os=("codordemservico", "nunique"),
            faturamento=("valortotalfaturado", "sum"),
        )
        .sort_values("faturamento", ascending=False)
        .head(100)
    )
    auditoria_clientes["faturamento"] = auditoria_clientes["faturamento"].map(formatar_brl)
    st.markdown("**Amostra de cliente x grupo x faturamento**")
    st.dataframe(auditoria_clientes, width="stretch", hide_index=True)

    duplicidade_os = (
        base_f.groupby("codordemservico", as_index=False)
        .agg(
            qtd_linhas=("codordemservico", "size"),
            faturamento_soma_linhas=("valortotalfaturado", "sum"),
            faturamento_max_os=("valortotalfaturado", "max"),
            clientes=("cliente_nome", "nunique"),
            placas=("placa_final", lambda s: s[s != "Não informado"].nunique()),
        )
        .query("qtd_linhas > 1")
        .sort_values(["qtd_linhas", "faturamento_soma_linhas"], ascending=[False, False])
        .head(50)
    )
    if not duplicidade_os.empty:
        duplicidade_os["faturamento_soma_linhas"] = duplicidade_os["faturamento_soma_linhas"].map(formatar_brl)
        duplicidade_os["faturamento_max_os"] = duplicidade_os["faturamento_max_os"].map(formatar_brl)
        st.markdown("**OS com múltiplas linhas na base filtrada**")
        st.dataframe(duplicidade_os, width="stretch", hide_index=True)
        st.info("Nos gráficos e KPIs, o painel passa a usar a base consolidada por OS para evitar inflação por linhas repetidas.")
    else:
        st.success("Nenhuma OS repetida encontrada na base filtrada.")

# ======================================================
# RODAPÉ
# ======================================================
log("Renderizando rodapé...")
st.markdown("---")
st.markdown("### Próximo nível deste painel")
st.markdown(
    """
1. **Consolidar grupos econômicos** com uma tabela de mapeamento externa editável.  
2. **Cruzar OS com financeiro e fiscal** para validar faturamento por cliente e nota.  
3. **Separar visão por grupo e por cliente operacional** para análise mais precisa.  
4. **Adicionar metas e comparativos** mês a mês, cliente a cliente, ticket e produtividade.  
"""
)

log("App finalizado com sucesso.")
