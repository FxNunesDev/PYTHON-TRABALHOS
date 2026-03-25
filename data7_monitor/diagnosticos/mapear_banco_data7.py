import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg2


PALAVRAS_CHAVE = [
    "os",
    "ordem",
    "servico",
    "veiculo",
    "placa",
    "cliente",
    "fatur",
    "venda",
    "produto",
    "item",
    "orcamento",
    "aprov",
    "moviment",
    "nota",
    "carro",
]


def carregar_env():
    caminho_env = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(dotenv_path=caminho_env)


def conectar():
    carregar_env()

    host = os.getenv("DB_HOST")
    port = os.getenv("DB_PORT")
    database = os.getenv("DB_NAME")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASS")
    sslmode = os.getenv("DB_SSLMODE", "disable")

    print("Parâmetros carregados:")
    print(f"HOST     : {host}")
    print(f"PORT     : {port}")
    print(f"DATABASE : {database}")
    print(f"USER     : {user}")
    print(f"SSLMODE  : {sslmode}")
    print(f"PASSWORD : {'OK' if password else 'VAZIO'}")
    print("-" * 90)

    conn = psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password,
        sslmode=sslmode
    )
    return conn


def buscar_tabelas_e_colunas(cur):
    cur.execute("""
        SELECT
            c.table_schema,
            c.table_name,
            c.column_name,
            c.data_type
        FROM information_schema.columns c
        WHERE c.table_schema NOT IN ('pg_catalog', 'information_schema')
        ORDER BY c.table_schema, c.table_name, c.ordinal_position;
    """)
    return cur.fetchall()


def pontuar_texto(texto):
    texto = texto.lower()
    pontos = 0
    encontrados = []

    for palavra in PALAVRAS_CHAVE:
        if palavra in texto:
            pontos += 1
            encontrados.append(palavra)

    return pontos, encontrados


def main():
    try:
        conn = conectar()
        cur = conn.cursor()

        cur.execute("SELECT current_database(), current_user;")
        banco, usuario = cur.fetchone()

        print("=" * 90)
        print("MAPEAMENTO DO BANCO DATA7")
        print(f"Banco   : {banco}")
        print(f"Usuário : {usuario}")
        print("=" * 90)

        registros = buscar_tabelas_e_colunas(cur)
        tabelas = {}

        for schema, tabela, coluna, tipo in registros:
            chave = (schema, tabela)

            if chave not in tabelas:
                tabelas[chave] = {
                    "colunas": [],
                    "pontos": 0,
                    "achados": set()
                }

            tabelas[chave]["colunas"].append((coluna, tipo))

            p_tabela, a_tabela = pontuar_texto(tabela)
            p_coluna, a_coluna = pontuar_texto(coluna)

            tabelas[chave]["pontos"] += p_tabela + p_coluna
            tabelas[chave]["achados"].update(a_tabela)
            tabelas[chave]["achados"].update(a_coluna)

        ranking = []

        for (schema, tabela), dados in tabelas.items():
            ranking.append({
                "schema": schema,
                "tabela": tabela,
                "pontos": dados["pontos"],
                "achados": sorted(list(dados["achados"])),
                "colunas": dados["colunas"]
            })

        ranking.sort(key=lambda x: x["pontos"], reverse=True)

        print("\nTOP TABELAS MAIS PROMISSORAS")
        print("-" * 90)

        top = [r for r in ranking if r["pontos"] > 0][:25]

        if not top:
            print("Nenhuma tabela com palavras-chave foi encontrada.")
        else:
            for i, item in enumerate(top, start=1):
                print(f"\n{i}. {item['schema']}.{item['tabela']}")
                print(f"   Pontos : {item['pontos']}")
                print(f"   Achados: {', '.join(item['achados']) if item['achados'] else '-'}")
                print("   Colunas relevantes:")

                colunas_relevantes = []
                for col, tipo in item["colunas"]:
                    p, _ = pontuar_texto(col)
                    if p > 0:
                        colunas_relevantes.append((col, tipo))

                if colunas_relevantes:
                    for col, tipo in colunas_relevantes[:15]:
                        print(f"      - {col} ({tipo})")
                else:
                    print("      - nenhuma coluna com palavra-chave")

        print("\n" + "=" * 90)
        print("MAPEAMENTO FINALIZADO")
        print("=" * 90)

        cur.close()
        conn.close()

    except Exception as e:
        print("\nERRO NA EXECUÇÃO:")
        print(type(e).__name__, "-", e)


if __name__ == "__main__":
    main()