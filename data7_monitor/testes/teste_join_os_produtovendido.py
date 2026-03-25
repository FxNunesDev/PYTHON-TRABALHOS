import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")


def conectar():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )


def titulo(txt):
    print("\n" + "=" * 100)
    print(txt)
    print("=" * 100)


def main():
    conn = conectar()
    cur = conn.cursor()

    titulo("TESTE JOIN ORDEMSERVICO x PRODUTOVENDIDO")

    cur.execute("""
        SELECT
            os.codordemservico,
            os.codcliente,
            os.datafaturamento,
            os.valortotalfaturado,
            pv.codprodutovendido,
            pv.origem,
            pv.codorigem,
            pv.placa,
            pv.km,
            pv.motorista,
            pv.nomecliente
        FROM dbo.ordemservico os
        LEFT JOIN dbo.produtovendido pv
            ON pv.codorigem = os.codordemservico
           AND pv.origem = 'OS'
        WHERE os.status = 'F'
          AND os.datafaturamento IS NOT NULL
          AND os.valortotalfaturado > 0
        ORDER BY os.datafaturamento DESC, os.codordemservico DESC
        LIMIT 50
    """)

    rows = cur.fetchall()
    for row in rows:
        print(row)

    titulo("RESUMO DE PREENCHIMENTO DA PLACA VIA PRODUTOVENDIDO")

    cur.execute("""
        SELECT
            COUNT(*) AS total_os,
            COUNT(CASE WHEN pv.codprodutovendido IS NOT NULL THEN 1 END) AS os_com_join_produtovendido,
            COUNT(CASE WHEN pv.placa IS NOT NULL AND TRIM(pv.placa) <> '' THEN 1 END) AS os_com_placa_produtovendido
        FROM dbo.ordemservico os
        LEFT JOIN dbo.produtovendido pv
            ON pv.codorigem = os.codordemservico
           AND pv.origem = 'OS'
        WHERE os.status = 'F'
          AND os.datafaturamento IS NOT NULL
          AND os.valortotalfaturado > 0
    """)

    print(cur.fetchone())

    cur.close()
    conn.close()

    titulo("FIM")


if __name__ == "__main__":
    main()