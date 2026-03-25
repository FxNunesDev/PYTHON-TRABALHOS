#VAMOS RODAR ESSE SCRIPT DE SQL PARA ANALISE DAS PLACAS DE VEICULOS

import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")


def conectar():
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )
    return conn


def sql1_ordem_servico(cur):
    print("\n==============================")
    print("TESTE 1 - ORDEM DE SERVIÇO")
    print("==============================")

    cur.execute("""
    SELECT
        codordemservico,
        codcliente,
        placa,
        codveiculo,
        codcontroleveiculo,
        datafaturamento,
        valortotalfaturado
    FROM dbo.ordemservico
    WHERE status = 'F'
    AND datafaturamento IS NOT NULL
    AND valortotalfaturado > 0
    LIMIT 30
    """)

    for row in cur.fetchall():
        print(row)


def sql2_tabelas_veiculo(cur):
    print("\n==============================")
    print("TESTE 2 - TABELAS RELACIONADAS")
    print("==============================")

    cur.execute("""
    SELECT table_schema, table_name
    FROM information_schema.tables
    WHERE table_name ILIKE '%veiculo%'
       OR table_name ILIKE '%controle%'
       OR table_name ILIKE '%placa%'
    ORDER BY table_name
    """)

    for row in cur.fetchall():
        print(row)


def main():
    conn = conectar()
    cur = conn.cursor()

    print("CONEXÃO OK")

    sql1_ordem_servico(cur)
    sql2_tabelas_veiculo(cur)

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()