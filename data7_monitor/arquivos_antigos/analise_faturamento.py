#Ele vai analisar o CSV gerado.
#Sem acessar o banco.
#Isso traz vantagens:
#muito mais rápido
#menos carga no servidor
#fácil para Power BI
#fácil para Excel
#fácil para Python

# O QUE ESSE SCRIPT TRAZ:
#GERA APENAS RESUMOS    

from pathlib import Path
import pandas as pd
from db import garantir_pasta


def localizar_csv_mais_recente():
    pasta = Path(__file__).resolve().parent / "saida"
    arquivos = list(pasta.glob("base_faturamento_os_*.csv"))

    if not arquivos:
        raise FileNotFoundError("Nenhum CSV base encontrado na pasta 'saida'.")

    return max(arquivos, key=lambda f: f.stat().st_mtime)


def main():
    print("=" * 100)
    print("ANÁLISE DE FATURAMENTO")
    print("=" * 100)

    arquivo = localizar_csv_mais_recente()
    print("Arquivo base utilizado:")
    print(arquivo)

    df = pd.read_csv(arquivo, sep=";")

    # Conversões
    df["datafaturamento"] = pd.to_datetime(df["datafaturamento"], errors="coerce")
    df["data_abertura"] = pd.to_datetime(df["data_abertura"], errors="coerce")
    df["valortotalfaturado"] = pd.to_numeric(df["valortotalfaturado"], errors="coerce").fillna(0)

    # Campos auxiliares
    df["ano"] = df["datafaturamento"].dt.year
    df["mes_num"] = df["datafaturamento"].dt.month
    df["mes"] = df["datafaturamento"].dt.strftime("%m/%Y")
    df["dia"] = df["datafaturamento"].dt.strftime("%d/%m/%Y")

    print("\nINDICADORES GERAIS")
    print("-" * 100)

    qtd_os = len(df)
    faturamento_total = df["valortotalfaturado"].sum()
    ticket_medio = df["valortotalfaturado"].mean()
    clientes_distintos = df["codcliente"].nunique()

    indicadores = pd.DataFrame([{
        "qtd_os_faturadas": qtd_os,
        "faturamento_total": faturamento_total,
        "ticket_medio_os": ticket_medio,
        "clientes_distintos": clientes_distintos
    }])

    print(indicadores.to_string(index=False))

    print("\nRESUMO MENSAL")
    print("-" * 100)

    resumo_mensal = (
        df.groupby(["ano", "mes_num", "mes"], dropna=False)
        .agg(
            qtd_os=("codordemservico", "count"),
            faturamento_total=("valortotalfaturado", "sum"),
            ticket_medio=("valortotalfaturado", "mean")
        )
        .reset_index()
        .sort_values(["ano", "mes_num"])
    )

    print(resumo_mensal[["mes", "qtd_os", "faturamento_total", "ticket_medio"]].to_string(index=False))

    print("\nRESUMO DIÁRIO")
    print("-" * 100)

    resumo_diario = (
        df.groupby(["datafaturamento", "dia"], dropna=False)
        .agg(
            qtd_os=("codordemservico", "count"),
            faturamento_total=("valortotalfaturado", "sum"),
            ticket_medio=("valortotalfaturado", "mean")
        )
        .reset_index()
        .sort_values("datafaturamento")
    )

    print(resumo_diario[["dia", "qtd_os", "faturamento_total", "ticket_medio"]].tail(20).to_string(index=False))

    # Exportar apenas RESUMOS
    pasta_saida = garantir_pasta("saida")

    indicadores.to_csv(
        pasta_saida / "indicadores_faturamento.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    resumo_mensal[["mes", "qtd_os", "faturamento_total", "ticket_medio"]].to_csv(
        pasta_saida / "resumo_faturamento_mensal.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    resumo_diario[["dia", "qtd_os", "faturamento_total", "ticket_medio"]].to_csv(
        pasta_saida / "resumo_faturamento_diario.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nARQUIVOS GERADOS")
    print("-" * 100)
    print(pasta_saida / "indicadores_faturamento.csv")
    print(pasta_saida / "resumo_faturamento_mensal.csv")
    print(pasta_saida / "resumo_faturamento_diario.csv")

    print("\n" + "=" * 100)
    print("ANÁLISE FINALIZADA")
    print("=" * 100)


if __name__ == "__main__":
    main()