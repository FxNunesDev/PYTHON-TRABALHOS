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

    titulo("TABELAS QUE POSSUEM codordemservico E codveiculo")

    cur.execute("""
        SELECT
            c1.table_schema,
            c1.table_name
        FROM information_schema.columns c1
        JOIN information_schema.columns c2
          ON c1.table_schema = c2.table_schema
         AND c1.table_name = c2.table_name
        WHERE c1.column_name = 'codordemservico'
          AND c2.column_name = 'codveiculo'
        ORDER BY c1.table_schema, c1.table_name
    """)

    tabelas = cur.fetchall()
    print(f"Total encontradas: {len(tabelas)}")
    print("-" * 100)
    for t in tabelas:
        print(t)

    for schema, tabela in tabelas:
        titulo(f"COLUNAS DA TABELA {schema}.{tabela}")

        cur.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = %s
            ORDER BY ordinal_position
        """, (schema, tabela))

        for row in cur.fetchall():
            print(row)

        titulo(f"AMOSTRA DA TABELA {schema}.{tabela}")

        try:
            cur.execute(f'SELECT * FROM "{schema}"."{tabela}" LIMIT 20')
            rows = cur.fetchall()
            for row in rows:
                print(row)
        except Exception as e:
            print(f"Erro ao ler amostra: {e}")

    cur.close()
    conn.close()

    titulo("FIM")
    

if __name__ == "__main__":
    main()