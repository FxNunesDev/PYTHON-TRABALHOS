import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg2
from psycopg2 import sql


TABELAS_ALVO = [
    ("dbo", "ordemservico"),
    ("dbo", "cliente"),
    ("dbo", "apontamentoservicoos"),
]


def carregar_env():
    caminho_env = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(dotenv_path=caminho_env)
    

def conectar():
    carregar_env()

    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        sslmode=os.getenv("DB_SSLMODE", "disable")
    )


def obter_colunas(cur, schema, tabela):
    cur.execute("""
        SELECT
            column_name,
            data_type,
            is_nullable,
            character_maximum_length
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position;
    """, (schema, tabela))
    return cur.fetchall()


def obter_amostra(cur, schema, tabela, limite=5):
    query = sql.SQL("SELECT * FROM {}.{} LIMIT {}").format(
        sql.Identifier(schema),
        sql.Identifier(tabela),
        sql.Literal(limite)
    )
    cur.execute(query)
    linhas = cur.fetchall()
    colunas = [desc[0] for desc in cur.description]
    return colunas, linhas


def main():
    try:
        conn = conectar()
        cur = conn.cursor()

        cur.execute("SELECT current_database(), current_user;")
        banco, usuario = cur.fetchone()

        print("=" * 100)
        print("INSPEÇÃO DE TABELAS DATA7")
        print(f"Banco   : {banco}")
        print(f"Usuário : {usuario}")
        print("=" * 100)

        for schema, tabela in TABELAS_ALVO:
            print(f"\n\nTABELA: {schema}.{tabela}")
            print("-" * 100)

            colunas = obter_colunas(cur, schema, tabela)

            if not colunas:
                print("Tabela não encontrada ou sem colunas.")
                continue

            print("\nCOLUNAS:")
            print(f"{'NOME':<40}{'TIPO':<30}{'NULO':<10}{'TAMANHO'}")
            print("-" * 100)

            for nome, tipo, nulo, tamanho in colunas:
                print(f"{nome:<40}{tipo:<30}{nulo:<10}{str(tamanho)}")

            print("\nAMOSTRA DE DADOS:")
            try:
                nomes_colunas, linhas = obter_amostra(cur, schema, tabela, limite=5)
                print("Colunas da amostra:")
                print(" | ".join(nomes_colunas))

                print("\nLinhas:")
                for i, linha in enumerate(linhas, start=1):
                    print(f"{i}. {linha}")

            except Exception as e:
                print(f"Erro ao buscar amostra: {e}")

        cur.close()
        conn.close()

        print("\n" + "=" * 100)
        print("INSPEÇÃO FINALIZADA")
        print("=" * 100)

    except Exception as e:
        print("\nERRO NA EXECUÇÃO:")
        print(type(e).__name__, "-", e)


if __name__ == "__main__":
    main()