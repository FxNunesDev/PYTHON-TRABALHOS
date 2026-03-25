import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg2


def carregar_env():
    caminho_env = Path(__file__).resolve().parent / ".env"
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


def print_titulo(texto):
    print("\n" + "=" * 100)
    print(texto)
    print("=" * 100)


def main():
    try:
        conn = conectar()
        cur = conn.cursor()

        cur.execute("SELECT current_database(), current_user;")
        banco, usuario = cur.fetchone()

        print_titulo("ANÁLISE INICIAL DA TABELA dbo.ordemservico")
        print(f"Banco   : {banco}")
        print(f"Usuário : {usuario}")

        # 1) Status existentes
        print_titulo("1. STATUS EXISTENTES NA TABELA")
        cur.execute("""
            SELECT status, COUNT(*) AS quantidade
            FROM dbo.ordemservico
            GROUP BY status
            ORDER BY quantidade DESC;
        """)
        for status, qtd in cur.fetchall():
            print(f"Status: {status} | Quantidade: {qtd}")

        # 2) Últimas OS cadastradas
        print_titulo("2. ÚLTIMAS 10 OS")
        cur.execute("""
            SELECT
                codordemservico,
                data,
                datafaturamento,
                datafechamento,
                status,
                nomecliente,
                placa,
                valorservico,
                valorproduto,
                valortotal,
                valortotalfaturado
            FROM dbo.ordemservico
            ORDER BY codordemservico DESC
            LIMIT 10;
        """)
        linhas = cur.fetchall()
        for linha in linhas:
            print(linha)

        # 3) Resumo geral
        print_titulo("3. RESUMO GERAL")
        cur.execute("""
            SELECT
                COUNT(*) AS total_os,
                COUNT(datafaturamento) AS os_com_datafaturamento,
                COUNT(datafechamento) AS os_com_datafechamento,
                COUNT(DISTINCT placa) AS placas_distintas,
                COUNT(DISTINCT codcliente) AS clientes_distintos,
                COALESCE(SUM(valortotalfaturado), 0) AS soma_total_faturado,
                COALESCE(AVG(valortotalfaturado), 0) AS ticket_medio_os
            FROM dbo.ordemservico;
        """)
        resultado = cur.fetchone()

        print(f"Total de OS                : {resultado[0]}")
        print(f"OS com data de faturamento : {resultado[1]}")
        print(f"OS com data de fechamento  : {resultado[2]}")
        print(f"Placas distintas           : {resultado[3]}")
        print(f"Clientes distintos         : {resultado[4]}")
        print(f"Soma total faturado        : {resultado[5]}")
        print(f"Ticket médio por OS        : {resultado[6]}")

        # 4) Faturamento por data
        print_titulo("4. FATURAMENTO POR DATA")
        cur.execute("""
            SELECT
                DATE(datafaturamento) AS dt,
                COUNT(*) AS qtd_os,
                COALESCE(SUM(valortotalfaturado), 0) AS faturamento,
                COALESCE(AVG(valortotalfaturado), 0) AS ticket_medio
            FROM dbo.ordemservico
            WHERE datafaturamento IS NOT NULL
              AND valortotalfaturado > 0
            GROUP BY DATE(datafaturamento)
            ORDER BY dt DESC
            LIMIT 20;
        """)
        for linha in cur.fetchall():
            print(linha)

        # 5) Ticket médio por placa
        print_titulo("5. TOP 20 PLACAS POR FATURAMENTO")
        cur.execute("""
            SELECT
                placa,
                COUNT(*) AS qtd_os,
                COALESCE(SUM(valortotalfaturado), 0) AS faturamento_total,
                COALESCE(AVG(valortotalfaturado), 0) AS ticket_medio_os
            FROM dbo.ordemservico
            WHERE placa IS NOT NULL
              AND TRIM(placa) <> ''
              AND valortotalfaturado > 0
            GROUP BY placa
            ORDER BY faturamento_total DESC
            LIMIT 20;
        """)
        for linha in cur.fetchall():
            print(linha)

        # 6) Top clientes
        print_titulo("6. TOP 20 CLIENTES POR FATURAMENTO")
        cur.execute("""
            SELECT
                codcliente,
                nomecliente,
                COUNT(*) AS qtd_os,
                COALESCE(SUM(valortotalfaturado), 0) AS faturamento_total,
                COALESCE(AVG(valortotalfaturado), 0) AS ticket_medio_os
            FROM dbo.ordemservico
            WHERE valortotalfaturado > 0
            GROUP BY codcliente, nomecliente
            ORDER BY faturamento_total DESC
            LIMIT 20;
        """)
        for linha in cur.fetchall():
            print(linha)

        # 7) Tempo entre abertura e faturamento
        print_titulo("7. TEMPO MÉDIO ENTRE ABERTURA E FATURAMENTO")
        cur.execute("""
            SELECT
                COUNT(*) AS qtd,
                AVG(datafaturamento - data) AS tempo_medio
            FROM dbo.ordemservico
            WHERE data IS NOT NULL
              AND datafaturamento IS NOT NULL
              AND datafaturamento >= data;
        """)
        qtd, tempo_medio = cur.fetchone()
        print(f"Quantidade de OS válidas: {qtd}")
        print(f"Tempo médio            : {tempo_medio}")

        cur.close()
        conn.close()

        print("\n" + "=" * 100)
        print("ANÁLISE FINALIZADA")
        print("=" * 100)

    except Exception as e:
        print("\nERRO NA EXECUÇÃO:")
        print(type(e).__name__, "-", e)


if __name__ == "__main__":
    main()