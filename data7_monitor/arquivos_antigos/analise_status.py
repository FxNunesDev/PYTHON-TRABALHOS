#Analise de Status das OS - Data7 Monitor

from db import conectar, garantir_pasta
import pandas as pd


def main():
    conn = conectar()
    cur = conn.cursor()

    print("=" * 100)
    print("ANÁLISE DE STATUS DAS OS")
    print("=" * 100)

    cur.execute("""
        SELECT
            status,
            COUNT(*) AS quantidade,
            COALESCE(SUM(valortotalfaturado), 0) AS faturamento_total
        FROM dbo.ordemservico
        GROUP BY status
        ORDER BY quantidade DESC;
    """)

    linhas = cur.fetchall()
    df = pd.DataFrame(linhas, columns=["status", "quantidade", "faturamento_total"])

    print(df.to_string(index=False))

    pasta_saida = garantir_pasta("saida")
    df.to_csv(
        pasta_saida / "resumo_status_os.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    cur.close()
    conn.close()

    print("\nArquivo gerado:")
    print(pasta_saida / "resumo_status_os.csv")

    print("\n" + "=" * 100)
    print("ANÁLISE DE STATUS FINALIZADA")
    print("=" * 100)


if __name__ == "__main__":
    main()