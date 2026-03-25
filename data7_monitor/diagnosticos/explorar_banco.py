import os
from dotenv import load_dotenv
import psycopg2
from psycopg2 import sql


def conectar():
    load_dotenv()

    conn = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        sslmode=os.getenv("DB_SSLMODE", "disable")
    )
    return conn


def listar_tabelas(cur):
    cur.execute("""
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_type = 'BASE TABLE'
          AND table_schema NOT IN ('pg_catalog', 'information_schema')
        ORDER BY table_schema, table_name;
    """)
    return cur.fetchall()


def contar_registros(cur, schema, tabela):
    query = sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
        sql.Identifier(schema),
        sql.Identifier(tabela)
    )
    cur.execute(query)
    return cur.fetchone()[0]


def main():
    try:
        conn = conectar()
        cur = conn.cursor()

        cur.execute("SELECT current_database(), current_user;")
        banco, usuario = cur.fetchone()

        print("=" * 70)
        print("CONEXÃO OK")
        print(f"Banco   : {banco}")
        print(f"Usuário : {usuario}")
        print("=" * 70)

        tabelas = listar_tabelas(cur)

        if not tabelas:
            print("Nenhuma tabela encontrada.")
            return

        print(f"\nTotal de tabelas encontradas: {len(tabelas)}")
        print("-" * 70)

        resultados = []

        for schema, tabela in tabelas:
            try:
                qtd = contar_registros(cur, schema, tabela)
            except Exception as e:
                qtd = f"Erro: {e}"

            resultados.append((schema, tabela, qtd))

        resultados_ordenados = sorted(
            resultados,
            key=lambda x: x[2] if isinstance(x[2], int) else -1,
            reverse=True
        )

        print(f"\n{'SCHEMA':<20}{'TABELA':<35}{'REGISTROS'}")
        print("-" * 70)

        for schema, tabela, qtd in resultados_ordenados:
            print(f"{schema:<20}{tabela:<35}{qtd}")

        cur.close()
        conn.close()

        print("\n" + "=" * 70)
        print("FINALIZADO COM SUCESSO")
        print("=" * 70)

    except Exception as e:
        print("\nERRO NA EXECUÇÃO:")
        print(type(e).__name__, "-", e)


if __name__ == "__main__":
    main()