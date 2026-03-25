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


def print_titulo(txt):
    print("\n" + "=" * 90)
    print(txt)
    print("=" * 90)


def listar_colunas(cur, schema, tabela):
    cur.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
    """, (schema, tabela))
    return cur.fetchall()


def procurar_colunas_relacionadas(cur):
    print_titulo("TESTE 1 - COLUNAS RELACIONADAS A PLACA / VEICULO / CONTROLE")

    cur.execute("""
        SELECT
            table_schema,
            table_name,
            column_name,
            data_type
        FROM information_schema.columns
        WHERE
            column_name ILIKE '%placa%'
            OR column_name ILIKE '%veiculo%'
            OR column_name ILIKE '%controle%'
        ORDER BY table_schema, table_name, column_name
    """)

    rows = cur.fetchall()
    print(f"Total de colunas encontradas: {len(rows)}")
    print("-" * 90)
    for row in rows:
        print(row)


def mostrar_colunas_tabela(cur, schema, tabela):
    print_titulo(f"TESTE 2 - COLUNAS DA TABELA {schema}.{tabela}")
    rows = listar_colunas(cur, schema, tabela)
    if not rows:
        print("Nenhuma coluna encontrada.")
        return

    for nome, tipo in rows:
        print(f"{nome:<40} | {tipo}")


def mostrar_amostra_tabela(cur, schema, tabela, limite=10):
    print_titulo(f"TESTE 3 - AMOSTRA DA TABELA {schema}.{tabela}")

    cur.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
        LIMIT 8
    """, (schema, tabela))

    colunas = [r[0] for r in cur.fetchall()]

    if not colunas:
        print("Tabela sem colunas encontradas.")
        return

    lista_cols = ", ".join(colunas)
    query = f'SELECT {lista_cols} FROM "{schema}"."{tabela}" LIMIT {limite}'
    cur.execute(query)
    rows = cur.fetchall()

    print("Colunas usadas na amostra:")
    print(colunas)
    print("-" * 90)

    for row in rows:
        print(row)


def testar_ordemservico_colunas(cur):
    print_titulo("TESTE 4 - COLUNAS DA dbo.ordemservico COM FOCO EM PLACA/VEICULO")

    cur.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'dbo'
          AND table_name = 'ordemservico'
          AND (
                column_name ILIKE '%placa%'
                OR column_name ILIKE '%veiculo%'
                OR column_name ILIKE '%controle%'
              )
        ORDER BY ordinal_position
    """)

    rows = cur.fetchall()
    for row in rows:
        print(row)


def procurar_tabelas_com_placa(cur):
    print_titulo("TESTE 5 - TABELAS QUE POSSUEM ALGUMA COLUNA COM 'placa'")

    cur.execute("""
        SELECT DISTINCT
            table_schema,
            table_name
        FROM information_schema.columns
        WHERE column_name ILIKE '%placa%'
        ORDER BY table_schema, table_name
    """)

    rows = cur.fetchall()
    print(f"Total de tabelas com coluna 'placa': {len(rows)}")
    print("-" * 90)
    for row in rows:
        print(row)


def main():
    conn = conectar()
    cur = conn.cursor()

    print_titulo("CONEXÃO OK")
    print(f"Banco   : {DB_NAME}")
    print(f"Usuário : {DB_USER}")

    procurar_colunas_relacionadas(cur)
    testar_ordemservico_colunas(cur)

    mostrar_colunas_tabela(cur, "dbo", "veiculo")
    mostrar_colunas_tabela(cur, "customizado", "controleveiculo")

    mostrar_amostra_tabela(cur, "dbo", "veiculo", limite=10)
    mostrar_amostra_tabela(cur, "customizado", "controleveiculo", limite=10)

    procurar_tabelas_com_placa(cur)

    cur.close()
    conn.close()

    print_titulo("FIM DO DIAGNÓSTICO")


if __name__ == "__main__":
    main()