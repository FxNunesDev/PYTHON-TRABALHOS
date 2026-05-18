from __future__ import annotations

import csv
import os
import re
import sys
from pathlib import Path
from typing import Any

import psycopg2
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
ARQ_SAIDA = Path(__file__).resolve().parent / "saida" / "diagnostico_join_placa_final.csv"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from db import conectar as conectar_db  # type: ignore
except Exception:
    conectar_db = None


def log(msg: str) -> None:
    print(f"[diagnostico_join_placa_final] {msg}")


def carregar_env() -> None:
    caminho_env = BASE_DIR / ".env"
    if not caminho_env.exists():
        raise FileNotFoundError(f".env nao encontrado em: {caminho_env}")
    load_dotenv(dotenv_path=caminho_env)


def conectar():
    if conectar_db is not None:
        return conectar_db()

    carregar_env()
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        sslmode=os.getenv("DB_SSLMODE", "disable"),
    )


def normalizar_texto(valor: Any) -> str:
    if valor is None:
        return ""
    texto = str(valor).strip()
    if texto.lower() in {"nan", "none", "null"}:
        return ""
    return texto


def placa_valida(valor: Any) -> bool:
    return bool(normalizar_texto(valor))


def normalizar_placa(valor: Any) -> str:
    texto = normalizar_texto(valor).upper()
    texto = re.sub(r"[^A-Z0-9]", "", texto)
    return texto


def comparar_placas(a: Any, b: Any) -> bool:
    pa = normalizar_placa(a)
    pb = normalizar_placa(b)
    if not pa or not pb:
        return False
    return pa != pb


def executar_sql(cur, sql: str, params=None):
    cur.execute(sql, params or ())
    colunas = [desc[0] for desc in cur.description]
    linhas = cur.fetchall()
    return [dict(zip(colunas, linha)) for linha in linhas]


def obter_colunas(cur, schema: str, tabela: str) -> list[str]:
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = %s
          AND table_name = %s
        ORDER BY ordinal_position
        """,
        (schema, tabela),
    )
    return [row[0] for row in cur.fetchall()]


def descobrir_ponte_controleveiculo(cur) -> dict[str, str] | None:
    colunas_controle = obter_colunas(cur, "customizado", "controleveiculo")
    colunas_veiculo = {re.sub(r"[^a-z0-9]", "", c.lower()) for c in obter_colunas(cur, "dbo", "veiculo")}

    if not colunas_controle:
        return None

    prioridade = [
        ("codveiculo", "v_ctrl.codveiculo", "codveiculo"),
        ("idveiculo", "v_ctrl.codveiculo", "idveiculo"),
        ("veiculoid", "v_ctrl.codveiculo", "veiculoid"),
        ("codequipamentoouveiculo", "v_ctrl.codveiculo", "codequipamentoouveiculo"),
        ("placa", "v_ctrl.placa", "placa"),
        ("chassi", "v_ctrl.chassi", "chassi"),
    ]

    mapa_controle = {re.sub(r"[^a-z0-9]", "", c.lower()): c for c in colunas_controle}

    for chave_normalizada, join_expr, etiqueta in prioridade:
        if chave_normalizada in mapa_controle:
            coluna_controle = mapa_controle[chave_normalizada]
            if join_expr == "v_ctrl.placa" and "placa" not in colunas_veiculo:
                return None
            if join_expr == "v_ctrl.chassi" and "chassi" not in colunas_veiculo:
                return None
            return {
                "coluna_controle": coluna_controle,
                "join_expr": join_expr,
                "etiqueta": etiqueta,
            }

    for coluna in colunas_controle:
        chave = re.sub(r"[^a-z0-9]", "", coluna.lower())
        if chave in colunas_veiculo and chave != "codcontroleveiculo":
            if chave in {"placa", "chassi"}:
                return {
                    "coluna_controle": coluna,
                    "join_expr": f"v_ctrl.{chave}",
                    "etiqueta": chave,
                }

    return None


def sql_base_faturadas(limite: int = 500) -> str:
    return f"""
WITH base_os AS (
    SELECT
        os.codordemservico,
        os.codveiculo,
        os.codcontroleveiculo,
        os.placa AS placa_os,
        os.data AS data_abertura,
        os.datafaturamento,
        os.valortotalfaturado,
        COALESCE(c.nomefantasia, c.nome, os.nomecliente, 'SEM_INFORMACAO') AS cliente,
        COALESCE(gc.nome, c.nomefantasia, c.nome, 'SEM_GRUPO') AS grupo_cliente
    FROM dbo.ordemservico os
    LEFT JOIN dbo.cliente c
        ON c.codcliente = os.codcliente
    LEFT JOIN dbo.grupocliente gc
        ON gc.codgrupocliente = c.codgrupocliente
    WHERE os.status = 'F'
      AND os.datafaturamento IS NOT NULL
      AND COALESCE(os.valortotalfaturado, 0) > 0
    ORDER BY os.datafaturamento DESC, os.codordemservico DESC
    LIMIT {limite}
)
SELECT
    codordemservico,
    codveiculo,
    codcontroleveiculo,
    placa_os,
    data_abertura,
    cliente,
    grupo_cliente
FROM base_os
ORDER BY data_abertura DESC NULLS LAST, codordemservico DESC;
"""


def sql_join_veiculo(limite: int = 500) -> str:
    return f"""
WITH base_os AS (
    SELECT
        os.codordemservico,
        os.codveiculo,
        os.codcontroleveiculo,
        NULLIF(TRIM(BOTH FROM os.placa), '') AS placa_os,
        os.data AS data_abertura
    FROM dbo.ordemservico os
    WHERE os.status = 'F'
      AND os.datafaturamento IS NOT NULL
      AND COALESCE(os.valortotalfaturado, 0) > 0
    ORDER BY os.datafaturamento DESC, os.codordemservico DESC
    LIMIT {limite}
)
SELECT
    os.codordemservico,
    os.codveiculo,
    os.codcontroleveiculo,
    os.placa_os,
    v.placa AS placa_veiculo
FROM base_os os
LEFT JOIN dbo.veiculo v
    ON v.codveiculo = os.codveiculo
ORDER BY os.data_abertura DESC NULLS LAST, os.codordemservico DESC;
"""


def sql_join_controleveiculo(limite: int = 500, ponte: dict[str, str] | None = None) -> str:
    join_extra = ""
    placa_expr = "NULL::text"

    if ponte:
        join_extra = f"""
LEFT JOIN dbo.veiculo v_ctrl
    ON {ponte['join_expr']}
"""
        if ponte["etiqueta"] == "placa":
            placa_expr = f"NULLIF(TRIM(BOTH FROM cv.{ponte['coluna_controle']}), '')"
        elif ponte["etiqueta"] == "chassi":
            placa_expr = "NULL::text"
        else:
            placa_expr = "NULLIF(TRIM(BOTH FROM v_ctrl.placa), '')"

    return f"""
WITH base_os AS (
    SELECT
        os.codordemservico,
        os.codveiculo,
        os.codcontroleveiculo,
        NULLIF(TRIM(BOTH FROM os.placa), '') AS placa_os,
        os.data AS data_abertura
    FROM dbo.ordemservico os
    WHERE os.status = 'F'
      AND os.datafaturamento IS NOT NULL
      AND COALESCE(os.valortotalfaturado, 0) > 0
    ORDER BY os.datafaturamento DESC, os.codordemservico DESC
    LIMIT {limite}
)
SELECT
    os.codordemservico,
    os.codveiculo,
    os.codcontroleveiculo,
    os.placa_os,
    {placa_expr} AS placa_controle
FROM base_os os
LEFT JOIN customizado.controleveiculo cv
    ON cv.codcontroleveiculo = os.codcontroleveiculo
{join_extra}
ORDER BY os.data_abertura DESC NULLS LAST, os.codordemservico DESC;
"""


def contar_preenchidos(rows: list[dict[str, Any]], coluna: str) -> int:
    return sum(1 for row in rows if placa_valida(row.get(coluna)))


def inconsistencias(rows: list[dict[str, Any]], coluna: str) -> int:
    if coluna == "placa_os":
        return 0
    return sum(
        1
        for row in rows
        if comparar_placas(row.get("placa_os"), row.get(coluna))
    )


def escolher_ordem_fontes(rows: list[dict[str, Any]]) -> list[str]:
    metricas = {
        "os": contar_preenchidos(rows, "placa_os"),
        "veiculo": contar_preenchidos(rows, "placa_veiculo"),
        "controle": contar_preenchidos(rows, "placa_controle"),
    }

    if max(metricas.values(), default=0) == 0:
        return ["os", "veiculo", "controle"]

    ordenacao = sorted(
        metricas.keys(),
        key=lambda fonte: (
            -metricas[fonte],
            inconsistencias(rows, f"placa_{fonte}") if fonte != "os" else 0,
            {"veiculo": 0, "controle": 1, "os": 2}[fonte],
        ),
    )
    return ordenacao


def montar_saida(rows: list[dict[str, Any]], ordem_fontes: list[str]) -> list[dict[str, Any]]:
    saida: list[dict[str, Any]] = []

    for row in rows:
        fontes = {
            "veiculo": row.get("placa_veiculo"),
            "controle": row.get("placa_controle"),
            "os": row.get("placa_os"),
        }

        placa_final = ""
        origem_placa = "sem_placa"

        for fonte in ordem_fontes:
            valor = fontes.get(fonte)
            if placa_valida(valor):
                placa_final = normalizar_texto(valor)
                origem_placa = {
                    "veiculo": "dbo.veiculo.placa",
                    "controle": "customizado.controleveiculo",
                    "os": "dbo.ordemservico.placa",
                }[fonte]
                break

        saida.append(
            {
                "codordemservico": row.get("codordemservico"),
                "codveiculo": row.get("codveiculo"),
                "codcontroleveiculo": row.get("codcontroleveiculo"),
                "placa_os": normalizar_texto(row.get("placa_os")),
                "placa_veiculo": normalizar_texto(row.get("placa_veiculo")),
                "placa_controle": normalizar_texto(row.get("placa_controle")),
                "placa_final": placa_final,
                "origem_placa": origem_placa,
            }
        )

    return saida


def escolher_plataforma_resumo(rows: list[dict[str, Any]], ordem_fontes: list[str]) -> list[dict[str, Any]]:
    resumo = []
    metricas = {
        "os": contar_preenchidos(rows, "placa_os"),
        "veiculo": contar_preenchidos(rows, "placa_veiculo"),
        "controle": contar_preenchidos(rows, "placa_controle"),
    }
    inconsist = {
        "os": 0,
        "veiculo": inconsistencias(rows, "placa_veiculo"),
        "controle": inconsistencias(rows, "placa_controle"),
    }

    for fonte in ordem_fontes:
        resumo.append(
            {
                "fonte": fonte,
                "coluna": {
                    "os": "placa_os",
                    "veiculo": "placa_veiculo",
                    "controle": "placa_controle",
                }[fonte],
                "cobertura_preenchida": metricas[fonte],
                "inconsistencias_vs_os": inconsist[fonte],
            }
        )
    return resumo


def escrever_csv(linhas: list[dict[str, Any]]) -> None:
    ARQ_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with ARQ_SAIDA.open("w", newline="", encoding="utf-8-sig") as fp:
        writer = csv.DictWriter(
            fp,
            fieldnames=[
                "codordemservico",
                "codveiculo",
                "codcontroleveiculo",
                "placa_os",
                "placa_veiculo",
                "placa_controle",
                "placa_final",
                "origem_placa",
            ],
            delimiter=";",
        )
        writer.writeheader()
        writer.writerows(linhas)


def main() -> None:
    log("Iniciando diagnostico final da placa.")
    conn = conectar()
    cur = conn.cursor()

    try:
        cur.execute("SELECT current_database(), current_user;")
        banco, usuario = cur.fetchone()
        log(f"Banco: {banco} | Usuario: {usuario}")

        ponte_controle = descobrir_ponte_controleveiculo(cur)
        if ponte_controle is None:
            log("Nenhuma chave util em customizado.controleveiculo que ligue a dbo.veiculo foi encontrada.")
        else:
            log(
                "Ponte controle->veiculo encontrada: "
                f"{ponte_controle['coluna_controle']} -> {ponte_controle['join_expr']}"
            )

        rows_base = executar_sql(cur, sql_base_faturadas())
        rows_veiculo = executar_sql(cur, sql_join_veiculo())
        rows_controle = executar_sql(cur, sql_join_controleveiculo(ponte=ponte_controle))

        mapa_veiculo = {row["codordemservico"]: row for row in rows_veiculo}
        mapa_controle = {row["codordemservico"]: row for row in rows_controle}

        rows_unificados: list[dict[str, Any]] = []
        for row in rows_base:
            cod_os = row["codordemservico"]
            row_veiculo = mapa_veiculo.get(cod_os, {})
            row_controle = mapa_controle.get(cod_os, {})
            rows_unificados.append(
                {
                    "codordemservico": cod_os,
                    "codveiculo": row.get("codveiculo"),
                    "codcontroleveiculo": row.get("codcontroleveiculo"),
                    "placa_os": row.get("placa_os"),
                    "placa_veiculo": row_veiculo.get("placa_veiculo"),
                    "placa_controle": row_controle.get("placa_controle"),
                    "data_abertura": row.get("data_abertura"),
                    "cliente": row.get("cliente"),
                    "grupo_cliente": row.get("grupo_cliente"),
                }
            )

        metricas = {
            "os": contar_preenchidos(rows_unificados, "placa_os"),
            "veiculo": contar_preenchidos(rows_unificados, "placa_veiculo"),
            "controle": contar_preenchidos(rows_unificados, "placa_controle"),
        }
        inconsist = {
            "os": 0,
            "veiculo": inconsistencias(rows_unificados, "placa_veiculo"),
            "controle": inconsistencias(rows_unificados, "placa_controle"),
        }

        ordem_fontes = escolher_ordem_fontes(rows_unificados)
        saida = montar_saida(rows_unificados, ordem_fontes)
        resumo = escolher_plataforma_resumo(rows_unificados, ordem_fontes)

        escrever_csv(saida)

        log(f"Linhas faturadas analisadas: {len(rows_unificados)}")
        log(
            "Cobertura preenchida -> "
            f"os={metricas['os']} | veiculo={metricas['veiculo']} | controle={metricas['controle']}"
        )
        log(
            "Inconsistencias vs OS -> "
            f"os={inconsist['os']} | veiculo={inconsist['veiculo']} | controle={inconsist['controle']}"
        )
        log(f"Ordem de preferencia escolhida: {', '.join(ordem_fontes)}")
        log(f"CSV gerado em: {ARQ_SAIDA}")

        print("\n=== RESUMO FINAL ===")
        for item in resumo:
            print(
                f"{item['fonte']:<8} | coluna={item['coluna']:<16} | "
                f"cobertura={item['cobertura_preenchida']:<4} | "
                f"inconsistencias={item['inconsistencias_vs_os']:<4}"
            )

        print("\n=== AMOSTRA CSV ===")
        for row in saida[:20]:
            print(row)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
