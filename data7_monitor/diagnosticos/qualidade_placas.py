#Vai destrinchar a coluna placa, pois esta inconsistente.
#Placa fica dentro da consulta por LookUp (Consulta) buscando outra tabela, onde tem a placa correta.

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
    print("QUALIDADE DE PLACAS")
    print("=" * 100)

    arquivo = localizar_csv_mais_recente()
    print("Arquivo base utilizado:")
    print(arquivo)

    df = pd.read_csv(arquivo, sep=";")

    df["placa"] = df["placa"].astype(str).str.strip()
    df["placa"] = df["placa"].replace({"": None, "nan": None, "None": None})

    df["placa_extraida_info"] = df["informacoescomplementares"].apply(extrair_placa)

    df["placa_final"] = df["placa"].fillna(df["placa_extraida_info"])

    total = len(df)
    placa_original = df["placa"].notna().sum()
    placa_extraida = df["placa_extraida_info"].notna().sum()
    placa_final = df["placa_final"].notna().sum()
    sem_placa = df["placa_final"].isna().sum()
    placas_distintas = df["placa_final"].nunique(dropna=True)

    print(f"Total de OS faturadas            : {total}")
    print(f"Placa preenchida na coluna placa : {placa_original}")
    print(f"Placa recuperada do texto        : {placa_extraida}")
    print(f"Placa final válida               : {placa_final}")
    print(f"Sem placa após tratamento        : {sem_placa}")
    print(f"Placas distintas                 : {placas_distintas}")

    amostra = df[
        ["codordemservico", "placa", "placa_extraida_info", "placa_final", "informacoescomplementares"]
    ].copy()

    pasta_saida = garantir_pasta("saida")
    amostra.to_csv(
        pasta_saida / "qualidade_placas_amostra.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    resumo = pd.DataFrame([{
        "total_os_faturadas": total,
        "placa_coluna": placa_original,
        "placa_extraida_texto": placa_extraida,
        "placa_final_valida": placa_final,
        "sem_placa": sem_placa,
        "placas_distintas": placas_distintas
    }])

    resumo.to_csv(
        pasta_saida / "qualidade_placas_resumo.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nArquivos gerados:")
    print(pasta_saida / "qualidade_placas_resumo.csv")
    print(pasta_saida / "qualidade_placas_amostra.csv")

    print("\n" + "=" * 100)
    print("QUALIDADE DE PLACAS FINALIZADA")
    print("=" * 100)


if __name__ == "__main__":
    main()