#Vai verificar os casos atravves de regras especificas qual a situação e porque foi gerado sem placa

from pathlib import Path
import pandas as pd
import re
from db import garantir_pasta
from db import executar_query
from queries_data7 import QUERY_BASE_FATURAMENTO_OS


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


def classificar_sem_placa(row):

    situacao = row.get("codtipoordemservico")
    info = str(row.get("informacoescomplementares", "")).upper()

    # Situações onde placa não é obrigatória
    if situacao in [5, 6]:
        return "SEM_PLACA_ESPERADA_PARQUEAMENTO"

    if situacao == 7:
        return "SEM_PLACA_ESPERADA_ATACADO"

    if situacao == 3:
        return "SEM_PLACA_ORCAMENTACAO"

    # análise textual
    if "PATIO" in info or "PÁTIO" in info:
        return "SEM_PLACA_PATIO"

    if "DIARIA" in info or "DIÁRIA" in info:
        return "SEM_PLACA_DIARIA"

    if "EXTRA" in info:
        return "SEM_PLACA_SERVICO_EXTRA"

    # caso suspeito
    return "SEM_PLACA_ANALISAR"


def main():
    print("=" * 100)
    print("ANÁLISE DE OS SEM PLACA")
    print("=" * 100)

    print("Carregando base do Data7 via SQL...")    
    df = executar_query(QUERY_BASE_FATURAMENTO_OS)

    print(f"Total de registros carregados: {len(df)}")
    print(f"Total de colunas carregadas: {len(df.columns)}")

    df["valortotalfaturado"] = pd.to_numeric(df["valortotalfaturado"], errors="coerce").fillna(0)

    df["placa"] = df["placa"].astype(str).str.strip()
    df["placa"] = df["placa"].replace({"": None, "nan": None, "None": None})

    df["placa_extraida_info"] = df["informacoescomplementares"].apply(extrair_placa)
    df["placa_final"] = df["placa"].fillna(df["placa_extraida_info"])

    sem_placa = df[df["placa_final"].isna()].copy()

    if sem_placa.empty:
        print("Nenhuma OS sem placa encontrada.")
        return

    sem_placa["classificacao_sem_placa"] = sem_placa.apply(classificar_sem_placa, axis=1)

    print("\nRESUMO GERAL")
    print("-" * 100)
    print(f"Qtd. OS sem placa       : {len(sem_placa)}")
    print(f"Faturamento sem placa   : {sem_placa['valortotalfaturado'].sum():,.2f}")

    print("\nRESUMO POR CLASSIFICAÇÃO")
    print("-" * 100)
    resumo_classificacao = (
        sem_placa.groupby("classificacao_sem_placa", dropna=False)
        .agg(
            qtd_os=("codordemservico", "count"),
            faturamento_total=("valortotalfaturado", "sum"),
            ticket_medio=("valortotalfaturado", "mean")
        )
        .reset_index()
        .sort_values("faturamento_total", ascending=False)
    )
    print(resumo_classificacao.to_string(index=False))

    print("\nRESUMO POR TIPO DE ORDEM DE SERVIÇO")
    print("-" * 100)
    resumo_tipo = (
        sem_placa.groupby("codtipoordemservico", dropna=False)
        .agg(
            qtd_os=("codordemservico", "count"),
            faturamento_total=("valortotalfaturado", "sum")
        )
        .reset_index()
        .sort_values("faturamento_total", ascending=False)
    )
    print(resumo_tipo.to_string(index=False))

    print("\nTOP CLIENTES SEM PLACA")
    print("-" * 100)
    top_clientes = (
        sem_placa.groupby(["codcliente", "nome_cliente_cadastro"], dropna=False)
        .agg(
            qtd_os=("codordemservico", "count"),
            faturamento_total=("valortotalfaturado", "sum")
        )
        .reset_index()
        .sort_values("faturamento_total", ascending=False)
        .head(20)
    )
    print(top_clientes.to_string(index=False))

    pasta_saida = garantir_pasta("saida")

    resumo_classificacao.to_csv(
        pasta_saida / "resumo_os_sem_placa_classificacao.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    resumo_tipo.to_csv(
        pasta_saida / "resumo_os_sem_placa_tipo.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    sem_placa.to_csv(
        pasta_saida / "os_sem_placa_detalhado.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nARQUIVOS GERADOS")
    print("-" * 100)
    print(pasta_saida / "resumo_os_sem_placa_classificacao.csv")
    print(pasta_saida / "resumo_os_sem_placa_tipo.csv")
    print(pasta_saida / "os_sem_placa_detalhado.csv")

    print("\n" + "=" * 100)
    print("ANÁLISE DE OS SEM PLACA FINALIZADA")
    print("=" * 100)


if __name__ == "__main__":
    main()