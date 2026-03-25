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
    print("\n" + "=" * 110)
    print(txt)
    print("=" * 110)


def main():
    conn = conectar()
    cur = conn.cursor()

    titulo("TESTE FINAL - OS -> PRODUTOVENDIDO -> ORCAMENTOBALCAO -> VEICULO")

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
            ob.codprodutovendido AS ob_codprodutovendido,
            ob.codequipamentoouveiculo,
            ob.placa AS placa_orcamento,
            ob.marca,
            ob.modelo,

            v.codveiculo,
            v.placa AS placa_veiculo,
            v.nome AS nome_veiculo,
            v.modelo AS modelo_veiculo

        FROM dbo.ordemservico os
        LEFT JOIN dbo.produtovendido pv
            ON pv.codorigem = os.codordemservico
           AND pv.origem = 'OS'
        LEFT JOIN dbo.orcamentobalcao ob
            ON ob.codprodutovendido = pv.codprodutovendido
        LEFT JOIN dbo.veiculo v
            ON v.codveiculo = ob.codequipamentoouveiculo

        WHERE os.status = 'F'
          AND os.datafaturamento IS NOT NULL
          AND os.valortotalfaturado > 0
        ORDER BY os.datafaturamento DESC, os.codordemservico DESC
        LIMIT 80
    """)

    rows = cur.fetchall()
    for row in rows:
        print(row)

    titulo("RESUMO")

    cur.execute("""
        SELECT
            COUNT(*) AS total_os,
            COUNT(CASE WHEN pv.codprodutovendido IS NOT NULL THEN 1 END) AS os_com_produtovendido,
            COUNT(CASE WHEN ob.codorcamento IS NOT NULL THEN 1 END) AS os_com_orcamento,
            COUNT(CASE WHEN ob.codequipamentoouveiculo IS NOT NULL THEN 1 END) AS os_com_codequipamentoouveiculo,
            COUNT(CASE WHEN v.codveiculo IS NOT NULL THEN 1 END) AS os_com_join_veiculo,
            COUNT(CASE WHEN v.placa IS NOT NULL AND TRIM(v.placa) <> '' THEN 1 END) AS os_com_placa_veiculo
        FROM dbo.ordemservico os
        LEFT JOIN dbo.produtovendido pv
            ON pv.codorigem = os.codordemservico
           AND pv.origem = 'OS'
        LEFT JOIN dbo.orcamentobalcao ob
            ON ob.codprodutovendido = pv.codprodutovendido
        LEFT JOIN dbo.veiculo v
            ON v.codveiculo = ob.codequipamentoouveiculo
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