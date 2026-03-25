"""
Arquivo central de acesso ao banco Data7 (PostgreSQL)

Todos os scripts do projeto devem importar funções daqui
para acessar o banco de dados ou executar consultas SQL.

Uso recomendado:

from db import executar_query

df = executar_query("SELECT * FROM dbo.ordemservico LIMIT 10")
"""

import os
from pathlib import Path

import psycopg2
import pandas as pd
from dotenv import load_dotenv


# ---------------------------------------------------------
# Carregar variáveis do .env
# ---------------------------------------------------------

def carregar_env():
    caminho_env = Path(__file__).resolve().parent / ".env"

    if not caminho_env.exists():
        raise FileNotFoundError(f".env não encontrado em: {caminho_env}")

    load_dotenv(dotenv_path=caminho_env)


# ---------------------------------------------------------
# Conexão com banco
# ---------------------------------------------------------

def conectar():
    carregar_env()

    conn = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        sslmode=os.getenv("DB_SSLMODE", "disable"),
    )

    return conn


# ---------------------------------------------------------
# Executar query SQL e retornar DataFrame
# ---------------------------------------------------------

def executar_query(sql: str, params=None):
    conn = conectar()
    cur = conn.cursor()

    try:
        cur.execute(sql, params)
        colunas = [desc[0] for desc in cur.description]
        linhas = cur.fetchall()

        import pandas as pd
        df = pd.DataFrame(linhas, columns=colunas)
        return df

    finally:
        cur.close()
        conn.close()

# ---------------------------------------------------------
# Executar comando SQL sem retorno (INSERT/UPDATE/DELETE)
# ---------------------------------------------------------

def executar_comando(sql: str, params=None):
    """
    Executa comandos SQL que não retornam dados.
    """

    conn = conectar()
    cur = conn.cursor()

    try:
        cur.execute(sql, params)
        conn.commit()

    finally:
        cur.close()
        conn.close()


# ---------------------------------------------------------
# Testar conexão com banco
# ---------------------------------------------------------

def testar_conexao():
    """
    Testa a conexão com o banco Data7
    """

    conn = conectar()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT
            current_database(),
            current_user,
            version()
        """
    )

    resultado = cur.fetchone()

    print("\n✅ Conexão com Data7 OK")
    print("Banco   :", resultado[0])
    print("Usuário :", resultado[1])
    print("Versão  :", resultado[2])

    cur.close()
    conn.close()


# ---------------------------------------------------------
# Criar pasta automaticamente
# ---------------------------------------------------------

def garantir_pasta(nome_pasta: str):
    """
    Garante que uma pasta exista dentro do projeto.
    """

    pasta = Path(__file__).resolve().parent / nome_pasta
    pasta.mkdir(exist_ok=True)

    return pasta

if __name__ == "__main__":
    print("Testando conexão com banco...")
    conn = conectar()
    print("✅ Conexão criada com sucesso!")
    conn.close()
    print("✅ Conexão encerrada com sucesso!")