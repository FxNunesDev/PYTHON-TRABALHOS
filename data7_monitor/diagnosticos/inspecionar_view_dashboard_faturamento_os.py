from datetime import datetime
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import conectar, garantir_pasta
from queries_data7 import QUERY_DEFINICAO_VIEW_DASHBOARD_FATURAMENTO_OS


def salvar_texto(texto: str):
    pasta = garantir_pasta("saida")
    timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")
    caminho = pasta / f"vw_dashboard_faturamento_os_definicao_{timestamp}.sql"
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def main():
    conn = conectar()
    cur = conn.cursor()

    try:
        print("=" * 100)
        print("INSPECAO DA VIEW vw_dashboard_faturamento_os")
        print("=" * 100)

        cur.execute(QUERY_DEFINICAO_VIEW_DASHBOARD_FATURAMENTO_OS)
        linhas = cur.fetchall()

        if not linhas:
            print("View nao encontrada ou sem definicao acessivel no banco atual.")
            return

        for schema, viewname, definition in linhas:
            print(f"Schema  : {schema}")
            print(f"View    : {viewname}")
            print("-" * 100)
            print(definition)
            print("-" * 100)

            caminho = salvar_texto(definition)
            print(f"Definicao salva em: {caminho}")

        print("=" * 100)
        print("INSPECAO FINALIZADA")
        print("=" * 100)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
