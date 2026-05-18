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


def buscar_colunas_relacao(cur):
    titulo("TESTE 1 - TABELAS/COLUNAS QUE PODEM LIGAR OS COM VEÍCULO")

    cur.execute("""
        SELECT
            table_schema,
            table_name,
            column_name,
            data_type
        FROM information_schema.columns
        WHERE
            column_name ILIKE '%codordemservico%'
            OR column_name ILIKE '%ordemservico%'
            OR column_name ILIKE '%codveiculo%'
            OR column_name ILIKE '%placa%'
        ORDER BY table_schema, table_name, column_name
    """)

    rows = cur.fetchall()
    print(f"Total encontrado: {len(rows)}")
    print("-" * 100)
    for row in rows:
        print(row)


def buscar_tabelas_com_codordemservico(cur):
    titulo("TESTE 2 - TABELAS QUE POSSUEM codordemservico")

    cur.execute("""
        SELECT DISTINCT
            table_schema,
            table_name
        FROM information_schema.columns
        WHERE column_name ILIKE '%codordemservico%'
        ORDER BY table_schema, table_name
    """)

    rows = cur.fetchall()
    print(f"Total de tabelas: {len(rows)}")
    print("-" * 100)
    for row in rows:
        print(row)


def mostrar_colunas_tabela(cur, schema, tabela):
    titulo(f"COLUNAS DA TABELA {schema}.{tabela}")

    cur.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
    """, (schema, tabela))

    rows = cur.fetchall()
    if not rows:
        print("Nenhuma coluna encontrada.")
        return

    for nome, tipo in rows:
        print(f"{nome:<45} | {tipo}")


def amostra_tabela(cur, schema, tabela, limite=10):
    titulo(f"AMOSTRA DA TABELA {schema}.{tabela}")

    cur.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
        LIMIT 12
    """, (schema, tabela))

    colunas = [r[0] for r in cur.fetchall()]

    if not colunas:
        print("Tabela sem colunas.")
        return

    cols_sql = ", ".join([f'"{c}"' for c in colunas])
    query = f'SELECT {cols_sql} FROM "{schema}"."{tabela}" LIMIT {limite}'
    cur.execute(query)
    rows = cur.fetchall()

    print("Colunas exibidas:")
    print(colunas)
    print("-" * 100)

    for row in rows:
        print(row)


def testar_join_direto_os_veiculo(cur):
    titulo("TESTE 3 - JOIN DIRETO ORDEMSERVICO -> VEICULO")

    cur.execute("""
        SELECT
            os.codordemservico,
            os.codcliente,
            os.codveiculo,
            os.placa AS placa_os,
            v.codveiculo AS codveiculo_v,
            v.placa AS placa_veiculo,
            os.datafaturamento,
            os.valortotalfaturado
        FROM dbo.ordemservico os
        LEFT JOIN dbo.veiculo v
            ON os.codveiculo = v.codveiculo
        WHERE os.status = 'F'
          AND os.datafaturamento IS NOT NULL
          AND os.valortotalfaturado > 0
        ORDER BY os.datafaturamento DESC, os.codordemservico DESC
        LIMIT 30
    """)

    rows = cur.fetchall()
    for row in rows:
        print(row)


def contar_os_com_codveiculo(cur):
    titulo("TESTE 4 - QUANTAS OS FATURADAS TÊM codveiculo PREENCHIDO")

    cur.execute("""
        SELECT
            COUNT(*) AS total_os,
            COUNT(CASE WHEN codveiculo IS NOT NULL THEN 1 END) AS os_com_codveiculo,
            COUNT(CASE WHEN placa IS NOT NULL AND TRIM(placa) <> '' THEN 1 END) AS os_com_placa
        FROM dbo.ordemservico
        WHERE status = 'F'
          AND datafaturamento IS NOT NULL
          AND valortotalfaturado > 0
    """)

    row = cur.fetchone()
    print(row)


def main():
    conn = conectar()
    cur = conn.cursor()

    titulo("CONEXÃO OK")
    print(f"Banco   : {DB_NAME}")
    print(f"Usuário : {DB_USER}")

    buscar_colunas_relacao(cur)
    buscar_tabelas_com_codordemservico(cur)
    testar_join_direto_os_veiculo(cur)
    contar_os_com_codveiculo(cur)

    # Se aparecerem tabelas interessantes no TESTE 2,
    # depois a gente inspeciona essas tabelas específicas.
    # Por enquanto, já deixei duas fortes aqui embaixo se existirem:
    try:
        mostrar_colunas_tabela(cur, "dbo", "produtovendido")
        amostra_tabela(cur, "dbo", "produtovendido", limite=10)
    except Exception as e:
        print(f"Não foi possível ler dbo.produtovendido: {e}")

    try:
        mostrar_colunas_tabela(cur, "dbo", "orcamentobalcao")
        amostra_tabela(cur, "dbo", "orcamentobalcao", limite=10)
    except Exception as e:
        print(f"Não foi possível ler dbo.orcamentobalcao: {e}")

    cur.close()
    conn.close()

    titulo("FIM DO DIAGNÓSTICO")


if __name__ == "__main__":
    main()
