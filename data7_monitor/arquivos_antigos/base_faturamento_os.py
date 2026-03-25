#Esse script vai:
#1-ler o .env
#2-conectar no PostgreSQL
#3-buscar OS faturadas
#4-juntar com a tabela dbo.cliente
#5-trazer o grupo do cliente
#6-exportar para CSV
#7-trazer o grupo do cliente
#8-exportar para CSV

import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg2
import csv
from datetime import datetime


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


def garantir_pasta_saida():
    pasta_saida = Path(__file__).resolve().parent / "saida"
    pasta_saida.mkdir(exist_ok=True)
    return pasta_saida


def buscar_base(cur):
    cur.execute("""
        SELECT
            os.codempresa,
            os.codordemservico,
            os.codcliente,
            os.data AS data_abertura,
            os.datafaturamento,
            os.datafechamento,
            os.status,
            os.placa,
            os.nomecliente AS nomecliente_os,
            os.valorservico,
            os.valorproduto,
            os.valortotal,
            os.valortotalfaturado,

            c.nome AS nome_cliente_cadastro,
            c.nomefantasia,
            c.codgrupocliente,
            c.codcategoriacliente,
            c.codconceitocliente,
            c.tipocliente

        FROM dbo.ordemservico os
        LEFT JOIN dbo.cliente c
            ON os.codcliente = c.codcliente
        WHERE os.status = 'F'
          AND os.datafaturamento IS NOT NULL
          AND os.valortotalfaturado > 0
        ORDER BY os.datafaturamento DESC, os.codordemservico DESC;
    """)
    return cur.fetchall(), [desc[0] for desc in cur.description]


def salvar_csv(colunas, linhas, caminho_arquivo):
    with open(caminho_arquivo, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(colunas)
        writer.writerows(linhas)


def main():
    try:
        conn = conectar()
        cur = conn.cursor()

        print("=" * 100)
        print("GERAÇÃO DA BASE DE FATURAMENTO DE OS")
        print("=" * 100)

        cur.execute("SELECT current_database(), current_user;")
        banco, usuario = cur.fetchone()
        print(f"Banco   : {banco}")
        print(f"Usuário : {usuario}")

        linhas, colunas = buscar_base(cur)

        print(f"Total de registros encontrados: {len(linhas)}")

        if not linhas:
            print("Nenhum registro encontrado para exportação.")
            return

        pasta_saida = garantir_pasta_saida()
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
        caminho_arquivo = pasta_saida / f"base_faturamento_os_{timestamp}.csv"

        salvar_csv(colunas, linhas, caminho_arquivo)

        print("-" * 100)
        print("Arquivo gerado com sucesso:")
        print(caminho_arquivo)
        print("-" * 100)

        # resumo rápido
        total_faturado = sum((linha[12] or 0) for linha in linhas)
        qtd_os = len(linhas)
        ticket_medio = total_faturado / qtd_os if qtd_os else 0

        print("RESUMO:")
        print(f"Qtd. OS faturadas : {qtd_os}")
        print(f"Faturamento total : {total_faturado}")
        print(f"Ticket médio OS   : {ticket_medio}")

        cur.close()
        conn.close()

        print("=" * 100)
        print("PROCESSO FINALIZADO")
        print("=" * 100)

    except Exception as e:
        print("\nERRO NA EXECUÇÃO:")
        print(type(e).__name__, "-", e)


if __name__ == "__main__":
    main()