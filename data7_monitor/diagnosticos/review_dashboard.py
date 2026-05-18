from __future__ import annotations

import argparse
import csv
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import conectar, garantir_pasta
from queries_data7 import (
    QUERY_CONTAS_RECEBER_ABERTO_OFICIAL,
    QUERY_FATURAMENTO_FISCAL_OFICIAL,
    QUERY_OS_PENDENTES_FATURAMENTO,
)


PASTA_SAIDA = ROOT_DIR / "saida"
CSV_PADRAO = "base_faturamento_os_*.csv"


def log(msg: str) -> None:
    agora = datetime.now().strftime("%H:%M:%S")
    print(f"[{agora}] {msg}")


def to_float(valor: Any) -> float:
    if valor is None:
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    if not texto:
        return 0.0
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return 0.0


def to_datetime_series(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, errors="coerce", dayfirst=True)


def localizar_csv_base() -> Path:
    arquivos = list(PASTA_SAIDA.glob(CSV_PADRAO))
    if not arquivos:
        raise FileNotFoundError("Nenhum CSV base_faturamento_os_*.csv encontrado em saida.")
    return max(arquivos, key=lambda f: f.stat().st_mtime)


def carregar_base_dashboard(caminho: Path) -> pd.DataFrame:
    log(f"Carregando base do dashboard: {caminho}")
    df = pd.read_csv(caminho, sep=";", encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def garantir_colunas(base: pd.DataFrame, colunas: list[str]) -> None:
    faltantes = [c for c in colunas if c not in base.columns]
    if faltantes:
        raise ValueError(f"Colunas obrigatorias ausentes na base do dashboard: {faltantes}")


def resumir_dashboard(df: pd.DataFrame) -> dict[str, Any]:
    garantir_colunas(
        df,
        [
            "codordemservico",
            "datafaturamento",
            "status",
            "valortotalfaturado",
            "codcliente",
            "nomecliente_os",
            "nome_cliente_cadastro",
            "placa_final",
        ],
    )

    base = df.copy()
    base["datafaturamento_dt"] = to_datetime_series(base["datafaturamento"])
    base["valortotalfaturado_num"] = base["valortotalfaturado"].apply(to_float)

    qtd_linhas = len(base)
    qtd_os_unicas = int(base["codordemservico"].nunique(dropna=True))
    duplicidade_os = (
        base.groupby("codordemservico", dropna=False, as_index=False)
        .agg(
            qtd_linhas=("codordemservico", "size"),
            faturamento_soma=("valortotalfaturado_num", "sum"),
            faturamento_max=("valortotalfaturado_num", "max"),
        )
        .query("qtd_linhas > 1")
        .sort_values(["qtd_linhas", "faturamento_soma"], ascending=[False, False])
    )

    faturamento_total = round(float(base["valortotalfaturado_num"].sum()), 2)
    faturamento_total_sem_duplicidade = round(float(base.drop_duplicates("codordemservico")["valortotalfaturado_num"].sum()), 2)
    inflacao_por_duplicidade = round(faturamento_total - faturamento_total_sem_duplicidade, 2)

    status_resumo = (
        base.groupby("status", dropna=False, as_index=False)
        .agg(qtd_linhas=("codordemservico", "size"), faturamento=("valortotalfaturado_num", "sum"))
        .sort_values("faturamento", ascending=False)
    )

    grupo_col = "grupo_cliente" if "grupo_cliente" in base.columns else None
    grupo_resumo = pd.DataFrame()
    if grupo_col:
        grupo_resumo = (
            base.groupby(grupo_col, dropna=False, as_index=False)
            .agg(
                qtd_os=("codordemservico", "nunique"),
                faturamento=("valortotalfaturado_num", "sum"),
                clientes=("codcliente", "nunique"),
                placas=("placa_final", lambda s: s[s.notna() & (s.astype(str).str.strip() != "")].nunique()),
            )
            .sort_values("faturamento", ascending=False)
        )

    data_min = base["datafaturamento_dt"].min()
    data_max = base["datafaturamento_dt"].max()

    return {
        "base": base,
        "qtd_linhas": qtd_linhas,
        "qtd_os_unicas": qtd_os_unicas,
        "faturamento_total": faturamento_total,
        "faturamento_total_sem_duplicidade": faturamento_total_sem_duplicidade,
        "inflacao_por_duplicidade": inflacao_por_duplicidade,
        "duplicidade_os": duplicidade_os,
        "status_resumo": status_resumo,
        "grupo_resumo": grupo_resumo,
        "data_min": data_min,
        "data_max": data_max,
    }


def executar_sql_df(cur, sql: str, params: dict | None = None) -> pd.DataFrame:
    cur.execute(sql, params)
    colunas = [desc[0] for desc in cur.description]
    linhas = cur.fetchall()
    return pd.DataFrame(linhas, columns=colunas)


def buscar_fiscal_oficial(cur, data_inicio: date, data_fim: date) -> pd.DataFrame:
    return executar_sql_df(cur, QUERY_FATURAMENTO_FISCAL_OFICIAL, {"data_inicio": data_inicio, "data_fim": data_fim})


def buscar_os_pendentes(cur) -> pd.DataFrame:
    return executar_sql_df(cur, QUERY_OS_PENDENTES_FATURAMENTO)


def buscar_contas_receber(cur) -> pd.DataFrame:
    return executar_sql_df(cur, QUERY_CONTAS_RECEBER_ABERTO_OFICIAL)


def resumir_fiscal(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty:
        return {"qtd_linhas": 0, "valor_total": 0.0}

    base = df.copy()
    for col in ["valor_servico", "valor_peca", "valor_total"]:
        if col in base.columns:
            base[col] = base[col].apply(to_float)
    return {
        "qtd_linhas": len(base),
        "valor_total": round(float(base["valor_total"].sum()), 2) if "valor_total" in base.columns else 0.0,
        "valor_servico": round(float(base["valor_servico"].sum()), 2) if "valor_servico" in base.columns else 0.0,
        "valor_peca": round(float(base["valor_peca"].sum()), 2) if "valor_peca" in base.columns else 0.0,
    }


def resumir_os_pendentes(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty:
        return {"qtd_linhas": 0, "valor_total": 0.0}

    base = df.copy()
    if "valortotalfaturado" in base.columns:
        base["valortotalfaturado"] = base["valortotalfaturado"].apply(to_float)
    return {
        "qtd_linhas": len(base),
        "qtd_os_unicas": int(base["codordemservico"].nunique(dropna=True)) if "codordemservico" in base.columns else 0,
        "valor_total": round(float(base["valortotalfaturado"].sum()), 2) if "valortotalfaturado" in base.columns else 0.0,
        "qtd_status_aberto": int((base["status"].astype(str).str.upper() != "F").sum()) if "status" in base.columns else 0,
    }


def resumir_contas_receber(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty:
        return {"qtd_linhas": 0, "valor_total_aberto": 0.0}

    base = df.copy()
    for col in ["valor", "valorrecebido", "saldoreceber", "valordocumento"]:
        if col in base.columns:
            base[col] = base[col].apply(to_float)
    return {
        "qtd_linhas": len(base),
        "qtd_os_relacionadas": int(base["codordemservico"].nunique(dropna=True)) if "codordemservico" in base.columns else 0,
        "valor_total_aberto": round(float(base["saldoreceber"].sum()), 2) if "saldoreceber" in base.columns else 0.0,
    }


def salvar_relatorio_markdown(path: Path, payload: dict[str, Any]) -> None:
    linhas = []
    linhas.append("# Review do Dashboard")
    linhas.append("")
    linhas.append(f"- Base do dashboard: `{payload['arquivo_base']}`")
    linhas.append(f"- Período da base: {payload['data_inicio']} até {payload['data_fim']}")
    linhas.append("")
    linhas.append("## Dashboard operacional")
    linhas.append(f"- Linhas no CSV: {payload['dashboard']['qtd_linhas']}")
    linhas.append(f"- OS únicas: {payload['dashboard']['qtd_os_unicas']}")
    linhas.append(f"- Faturamento bruto: R$ {payload['dashboard']['faturamento_total']:.2f}")
    linhas.append(f"- Faturamento sem duplicidade: R$ {payload['dashboard']['faturamento_total_sem_duplicidade']:.2f}")
    linhas.append(f"- Inflação por duplicidade: R$ {payload['dashboard']['inflacao_por_duplicidade']:.2f}")
    linhas.append("")
    linhas.append("## Fiscal oficial")
    linhas.append(f"- Linhas fiscais: {payload['fiscal']['qtd_linhas']}")
    linhas.append(f"- Faturamento fiscal total: R$ {payload['fiscal']['valor_total']:.2f}")
    linhas.append(f"- Serviço: R$ {payload['fiscal']['valor_servico']:.2f}")
    linhas.append(f"- Produto: R$ {payload['fiscal']['valor_peca']:.2f}")
    linhas.append("")
    linhas.append("## OS pendentes")
    linhas.append(f"- Linhas de OS pendentes: {payload['os_pendentes']['qtd_linhas']}")
    linhas.append(f"- OS únicas pendentes: {payload['os_pendentes']['qtd_os_unicas']}")
    linhas.append(f"- Valor OS pendentes: R$ {payload['os_pendentes']['valor_total']:.2f}")
    linhas.append(f"- Status abertos: {payload['os_pendentes']['qtd_status_aberto']}")
    linhas.append("")
    linhas.append("## Contas a receber em aberto")
    linhas.append(f"- Títulos em aberto: {payload['contas_receber']['qtd_linhas']}")
    linhas.append(f"- OS relacionadas: {payload['contas_receber']['qtd_os_relacionadas']}")
    linhas.append(f"- Valor total em aberto: R$ {payload['contas_receber']['valor_total_aberto']:.2f}")
    linhas.append("")
    linhas.append("## Riscos observados")
    linhas.append("- Base operacional do dashboard ainda soma `valortotalfaturado` por linha de OS.")
    linhas.append("- Duplicidades em OS podem inflar faturamento e ticket médio.")
    linhas.append("- OS deve ser lida como controle operacional, não como faturamento real.")
    linhas.append("- Contas a receber não deve ser somada ao faturamento emitido.")
    path.write_text("\n".join(linhas), encoding="utf-8")


def salvar_csv_df(df: pd.DataFrame, caminho: Path) -> None:
    df.to_csv(caminho, sep=";", index=False, encoding="utf-8-sig")


def main() -> None:
    parser = argparse.ArgumentParser(description="Review do dashboard de faturamento")
    parser.add_argument("--dias", type=int, default=90, help="Janela de comparação fiscal em dias")
    args = parser.parse_args()

    arquivo_base = localizar_csv_base()
    dashboard = resumir_dashboard(carregar_base_dashboard(arquivo_base))

    data_fim = dashboard["data_max"].date() if pd.notna(dashboard["data_max"]) else datetime.now().date()
    data_inicio = dashboard["data_min"].date() if pd.notna(dashboard["data_min"]) else data_fim - timedelta(days=args.dias)

    conn = conectar()
    cur = conn.cursor()

    try:
        log(f"Buscando fiscal oficial de {data_inicio} a {data_fim}...")
        fiscal = resumir_fiscal(buscar_fiscal_oficial(cur, data_inicio, data_fim))

        log("Buscando OS pendentes...")
        os_pendentes = resumir_os_pendentes(buscar_os_pendentes(cur))

        log("Buscando contas a receber em aberto...")
        contas_receber = resumir_contas_receber(buscar_contas_receber(cur))

        saida = garantir_pasta("saida")
        timestamp = datetime.now().strftime("%d-%m-%Y_%H-%M-%S")

        duplicidade_csv = saida / f"review_dashboard_duplicidades_{timestamp}.csv"
        status_csv = saida / f"review_dashboard_status_{timestamp}.csv"
        grupo_csv = saida / f"review_dashboard_grupos_{timestamp}.csv"
        relatorio_md = saida / f"review_dashboard_{timestamp}.md"

        salvar_csv_df(dashboard["duplicidade_os"], duplicidade_csv)
        salvar_csv_df(dashboard["status_resumo"], status_csv)
        if not dashboard["grupo_resumo"].empty:
            salvar_csv_df(dashboard["grupo_resumo"], grupo_csv)
        else:
            grupo_csv.write_text("", encoding="utf-8")

        payload = {
            "arquivo_base": str(arquivo_base),
            "data_inicio": data_inicio.isoformat(),
            "data_fim": data_fim.isoformat(),
            "dashboard": dashboard,
            "fiscal": fiscal,
            "os_pendentes": os_pendentes,
            "contas_receber": contas_receber,
        }
        salvar_relatorio_markdown(relatorio_md, payload)

        print("=" * 110)
        print("REVIEW DO DASHBOARD")
        print("=" * 110)
        print(f"Base analisada                 : {arquivo_base}")
        print(f"Periodo base                   : {data_inicio} a {data_fim}")
        print(f"Linhas do dashboard            : {dashboard['qtd_linhas']}")
        print(f"OS unicas no dashboard         : {dashboard['qtd_os_unicas']}")
        print(f"Faturamento bruto dashboard    : R$ {dashboard['faturamento_total']:.2f}")
        print(f"Faturamento sem duplicidade    : R$ {dashboard['faturamento_total_sem_duplicidade']:.2f}")
        print(f"Inflacao por duplicidade       : R$ {dashboard['inflacao_por_duplicidade']:.2f}")
        print(f"Faturamento fiscal oficial     : R$ {fiscal['valor_total']:.2f}")
        print(f"OS pendentes / abertas         : {os_pendentes['qtd_linhas']}")
        print(f"Valor OS pendentes             : R$ {os_pendentes['valor_total']:.2f}")
        print(f"Titulos em aberto              : {contas_receber['qtd_linhas']}")
        print(f"Valor total em aberto          : R$ {contas_receber['valor_total_aberto']:.2f}")
        print("-" * 110)
        print("ARQUIVOS GERADOS")
        print(duplicidade_csv)
        print(status_csv)
        print(grupo_csv)
        print(relatorio_md)
        print("=" * 110)
        print("PROCESSO FINALIZADO")
        print("=" * 110)

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
