from pathlib import Path
from datetime import datetime
import pandas as pd
import re


# ============================================================
# CONFIGURAÇÃO
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
PASTA_DASHBOARD = BASE_DIR / "dashboard_os"
PASTA_SAIDA = BASE_DIR / "saida"

PASTA_SAIDA.mkdir(parents=True, exist_ok=True)


# ============================================================
# LOG
# ============================================================

def log(msg: str):
    agora = datetime.now().strftime("%H:%M:%S")
    print(f"[{agora}] {msg}")


# ============================================================
# LOCALIZAR CSV MAIS RECENTE
# ============================================================

def localizar_csv_mais_recente() -> Path:
    pastas_busca = [
        BASE_DIR,
        PASTA_DASHBOARD,
        PASTA_SAIDA,
        PASTA_DASHBOARD / "saida",
    ]

    arquivos = []
    for pasta in pastas_busca:
        if pasta.exists():
            arquivos.extend(pasta.glob("base_faturamento_os_*.csv"))

    if not arquivos:
        raise FileNotFoundError(
            "Nenhum arquivo no padrão 'base_faturamento_os_*.csv' foi encontrado."
        )

    arquivo_mais_recente = max(arquivos, key=lambda p: p.stat().st_mtime)
    return arquivo_mais_recente


# ============================================================
# NORMALIZAÇÃO
# ============================================================

def limpar_cnpj(valor):
    if pd.isna(valor):
        return ""
    valor = str(valor)
    return re.sub(r"\D", "", valor)


def normalizar_texto(valor):
    if pd.isna(valor):
        return ""
    return str(valor).strip()


def converter_valor_brasil(v):
    if pd.isna(v):
        return 0.0

    if isinstance(v, (int, float)):
        return float(v)

    s = str(v).strip()

    if not s:
        return 0.0

    s = s.replace("R$", "").replace(" ", "")

    # Caso brasileiro: 1.234,56
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
        try:
            return float(s)
        except Exception:
            return 0.0

    # Caso simples: 1234.56
    try:
        return float(s)
    except Exception:
        pass

    # Fallback por limpeza
    s_limpo = re.sub(r"[^0-9\.\-]", "", s)
    try:
        return float(s_limpo)
    except Exception:
        return 0.0


def escolher_coluna_existente(df: pd.DataFrame, candidatos: list[str]) -> str | None:
    for c in candidatos:
        if c in df.columns:
            return c
    return None


# ============================================================
# CARGA
# ============================================================

def carregar_base() -> tuple[pd.DataFrame, Path]:
    arquivo = localizar_csv_mais_recente()
    log(f"CSV localizado: {arquivo}")

    df = pd.read_csv(arquivo, sep=None, engine="python", encoding="utf-8")
    log(f"Base carregada com {len(df):,} linhas e {len(df.columns)} colunas.")

    return df, arquivo


# ============================================================
# PREPARAÇÃO
# ============================================================

def preparar_base(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    col_codcliente = escolher_coluna_existente(df, ["codcliente"])
    col_nomecliente = escolher_coluna_existente(df, ["nomecliente_os", "nomecliente"])
    col_nomecadastro = escolher_coluna_existente(df, ["nome_cliente_cadastro", "nomefantasia"])
    col_grupo = escolher_coluna_existente(df, ["codgrupocliente"])
    col_cnpj = escolher_coluna_existente(df, ["cnpj", "cpfcnpj", "cnpjcliente"])
    col_os = escolher_coluna_existente(df, ["codordemservico", "idordemservico"])
    col_placa = escolher_coluna_existente(df, ["placa_final", "placa_os", "placa"])
    col_valor = escolher_coluna_existente(df, ["valortotalfaturado", "valortotal"])

    obrigatorias = {
        "codcliente": col_codcliente,
        "nomecliente": col_nomecliente,
        "grupo": col_grupo,
        "os": col_os,
        "valor": col_valor,
    }

    faltando = [k for k, v in obrigatorias.items() if v is None]
    if faltando:
        raise ValueError(f"Colunas obrigatórias não encontradas: {faltando}")

    df["codcliente_ref"] = df[col_codcliente]
    df["cliente_nome_ref"] = df[col_nomecliente].apply(normalizar_texto)
    df["cliente_cadastro_ref"] = (
        df[col_nomecadastro].apply(normalizar_texto) if col_nomecadastro else ""
    )
    df["codgrupocliente_ref"] = df[col_grupo]
    df["cnpj_ref"] = df[col_cnpj].apply(limpar_cnpj) if col_cnpj else ""
    df["os_ref"] = df[col_os]
    df["placa_ref"] = df[col_placa].apply(normalizar_texto) if col_placa else ""
    df["valor_ref"] = df[col_valor].apply(converter_valor_brasil)

    return df


# ============================================================
# CONSOLIDAR CLIENTES
# ============================================================

def consolidar_clientes(df: pd.DataFrame) -> pd.DataFrame:
    agrupado = (
        df.groupby(
            [
                "codcliente_ref",
                "cliente_nome_ref",
                "cliente_cadastro_ref",
                "codgrupocliente_ref",
                "cnpj_ref",
            ],
            dropna=False,
            as_index=False,
        )
        .agg(
            faturamento_total=("valor_ref", "sum"),
            qtd_os=("os_ref", "nunique"),
            qtd_placas=("placa_ref", lambda s: s.replace("", pd.NA).dropna().nunique()),
            qtd_linhas=("os_ref", "count"),
        )
    )

    agrupado["faturamento_total"] = agrupado["faturamento_total"].round(2)

    # coluna para você preencher manualmente
    agrupado["grupo_economico_manual"] = ""

    # sugestão automática inicial pelo grupo
    mapa_grupo = {
        4: "UNIDAS",
        5: "CS BRASIL",
        6: "MOVIDA",
    }

    def sugerir_grupo(row):
        grupo = row["codgrupocliente_ref"]
        try:
            grupo_int = int(grupo)
        except Exception:
            grupo_int = None

        if grupo_int in mapa_grupo:
            return mapa_grupo[grupo_int]

        return ""

    agrupado["sugestao_regra"] = agrupado.apply(sugerir_grupo, axis=1)

    agrupado = agrupado.sort_values(
        by=["faturamento_total", "qtd_os"], ascending=[False, False]
    ).reset_index(drop=True)

    return agrupado


# ============================================================
# EXPORTAR
# ============================================================

def exportar_resultados(df_clientes: pd.DataFrame):
    arquivo_csv = PASTA_SAIDA / "clientes_pente_fino.csv"
    arquivo_xlsx = PASTA_SAIDA / "clientes_pente_fino.xlsx"
    arquivo_sem_regra = PASTA_SAIDA / "clientes_sem_regra.csv"

    df_clientes.to_csv(arquivo_csv, index=False, encoding="utf-8-sig")
    log(f"CSV gerado: {arquivo_csv}")

    try:
        df_clientes.to_excel(arquivo_xlsx, index=False)
        log(f"Excel gerado: {arquivo_xlsx}")
    except Exception as e:
        log(f"Não foi possível gerar XLSX: {e}")

    df_sem_regra = df_clientes[
        (df_clientes["grupo_economico_manual"].astype(str).str.strip() == "") &
        (df_clientes["sugestao_regra"].astype(str).str.strip() == "")
    ].copy()

    df_sem_regra.to_csv(arquivo_sem_regra, index=False, encoding="utf-8-sig")
    log(f"Clientes sem regra gerados: {arquivo_sem_regra}")

    return arquivo_csv, arquivo_xlsx, arquivo_sem_regra


# ============================================================
# MAIN
# ============================================================

def main():
    log("Iniciando auditoria de clientes...")
    df, arquivo = carregar_base()
    df = preparar_base(df)
    df_clientes = consolidar_clientes(df)
    exportar_resultados(df_clientes)

    log("")
    log("Resumo final:")
    log(f"Arquivo analisado: {arquivo.name}")
    log(f"Total de clientes consolidados: {len(df_clientes):,}")
    log(f"Faturamento total da base consolidada: R$ {df_clientes['faturamento_total'].sum():,.2f}")


if __name__ == "__main__":
    main()