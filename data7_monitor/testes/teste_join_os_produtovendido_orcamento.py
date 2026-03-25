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

    titulo("TESTE JOIN OS -> PRODUTOVENDIDO -> ORCAMENTOBALCAO")

    cur.execute("""
        SELECT
            os.codordemservico,
            os.codcliente,
            os.datafaturamento,
            os.valortotalfaturado,

            pv.codprodutovendido,
            pv.origem,
            pv.codorigem,

            ob.codorcamento,
            ob.codprodutovendido,
            ob.placa,
            ob.marca,
            ob.modelo,
            ob.km,
            ob.motorista,
            ob.nomecliente

        FROM dbo.ordemservico os
        LEFT JOIN dbo.produtovendido pv
            ON pv.codorigem = os.codordemservico
           AND pv.origem = 'OS'
        LEFT JOIN dbo.orcamentobalcao ob
            ON ob.codprodutovendido = pv.codprodutovendido

        WHERE os.status = 'F'
          AND os.datafaturamento IS NOT NULL
          AND os.valortotalfaturado > 0

        ORDER BY os.datafaturamento DESC, os.codordemservico DESC
        LIMIT 80
    """)

    rows = cur.fetchall()
    for row in rows:
        print(row)

    titulo("RESUMO DE PREENCHIMENTO DA PLACA VIA ORCAMENTOBALCAO")

    cur.execute("""
        SELECT
            COUNT(*) AS total_os,
            COUNT(CASE WHEN pv.codprodutovendido IS NOT NULL THEN 1 END) AS os_com_produtovendido,
            COUNT(CASE WHEN ob.codorcamento IS NOT NULL THEN 1 END) AS os_com_orcamento,
            COUNT(CASE WHEN ob.placa IS NOT NULL AND TRIM(ob.placa) <> '' THEN 1 END) AS os_com_placa_orcamento
        FROM dbo.ordemservico os
        LEFT JOIN dbo.produtovendido pv
            ON pv.codorigem = os.codordemservico
           AND pv.origem = 'OS'
        LEFT JOIN dbo.orcamentobalcao ob
            ON ob.codprodutovendido = pv.codprodutovendido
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