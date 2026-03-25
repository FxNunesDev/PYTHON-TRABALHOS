# Análise de Placas - Data7 Monitor

from pathlib import Path
import pandas as pd
import re
from db import garantir_pasta


def localizar_csv_mais_recente():
    pasta = Path(__file__).resolve().parent / "saida"
    arquivos = list(pasta.glob("base_faturamento_os_*.csv"))
    if not arquivos:
        raise FileNotFoundError("Nenhum CSV base encontrado na pasta 'saida'.")
    return max(arquivos, key=lambda f: f.stat().st_mtime)


def extrair_placa(texto):
    if pd.isna(texto):
        return None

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
            return m.group(1)

    return None


def main():
    print("=" * 100)
    print("ANÁLISE DE PLACAS")
    print("=" * 100)

    arquivo = localizar_csv_mais_recente()
    print("Arquivo base utilizado:")
    print(arquivo)

    df = pd.read_csv(arquivo, sep=";")

    df["valortotalfaturado"] = pd.to_numeric(df["valortotalfaturado"], errors="coerce").fillna(0)

    df["placa"] = df["placa"].astype(str).str.strip()
    df["placa"] = df["placa"].replace({"": None, "nan": None, "None": None})

    df["placa_extraida_info"] = df["informacoescomplementares"].apply(extrair_placa)
    df["placa_final"] = df["placa"].fillna(df["placa_extraida_info"])
    df["placa_final"] = df["placa_final"].fillna("SEM_PLACA")

    ranking_placas = (
        df.groupby("placa_final", dropna=False)
        .agg(
            qtd_os=("codordemservico", "count"),
            faturamento_total=("valortotalfaturado", "sum"),
            ticket_medio_os=("valortotalfaturado", "mean"),
            clientes_distintos=("codcliente", "nunique")
        )
        .reset_index()
        .sort_values("faturamento_total", ascending=False)
    )

    ranking_placas_validas = ranking_placas[ranking_placas["placa_final"] != "SEM_PLACA"].copy()

    print("\nTOP 20 PLACAS POR FATURAMENTO")
    print("-" * 100)
    print(ranking_placas_validas.head(20).to_string(index=False))

    print("\nRESUMO GERAL DE PLACAS")
    print("-" * 100)
    print(f"Total de placas válidas  : {ranking_placas_validas['placa_final'].nunique()}")
    print(f"Faturamento total placas : {ranking_placas_validas['faturamento_total'].sum():,.2f}")

    pasta_saida = garantir_pasta("saida")

    ranking_placas.to_csv(
        pasta_saida / "ranking_placas_completo.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    ranking_placas_validas.to_csv(
        pasta_saida / "ranking_placas_validas.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nArquivos gerados:")
    print(pasta_saida / "ranking_placas_completo.csv")
    print(pasta_saida / "ranking_placas_validas.csv")

    print("\n" + "=" * 100)
    print("ANÁLISE DE PLACAS FINALIZADA")
    print("=" * 100)


if __name__ == "__main__":
    main()