# Esse script procura tabelas relacionadas ao grupo/categoria/conceito.

from db import conectar, garantir_pasta
import pandas as pd


PALAVRAS = [
    "grupo",
    "categoria",
    "conceito",
    "cliente"
]


def main():
    conn = conectar()
    cur = conn.cursor()

    print("=" * 100)
    print("DESCOBRIR DIMENSÕES DE CLIENTE")
    print("=" * 100)

    cur.execute("""
        SELECT
            table_schema,
            table_name,
            column_name,
            data_type
        FROM information_schema.columns
        WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
        ORDER BY table_schema, table_name, ordinal_position;
    """)

    linhas = cur.fetchall()

    encontrados = []
    for schema, tabela, coluna, tipo in linhas:
        texto = f"{schema} {tabela} {coluna}".lower()
        if any(p in texto for p in PALAVRAS):
            encontrados.append((schema, tabela, coluna, tipo))

    df = pd.DataFrame(
        encontrados,
        columns=["schema", "tabela", "coluna", "tipo"]
    )

    print(df.head(200).to_string(index=False))

    pasta_saida = garantir_pasta("diagnostico")
    df.to_csv(
        pasta_saida / "dimensoes_cliente_encontradas.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    cur.close()
    conn.close()

    print("\nArquivo gerado:")
    print(pasta_saida / "dimensoes_cliente_encontradas.csv")


if __name__ == "__main__":
    main()