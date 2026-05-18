# -*- coding: utf-8 -*-
from __future__ import annotations

from datetime import date
from pathlib import Path
import os
import sys

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import executar_query


GRUPO_ALVO = "MOVIDA"
ARQUIVO_SAIDA = Path(__file__).resolve().parent / "saida" / "auditoria_receber_movida.csv"
ARQUIVO_SAIDA_CENARIOS = Path(__file__).resolve().parent / "saida" / "auditoria_receber_movida_cenarios.csv"
ARQUIVO_SAIDA_STATUS_C = Path(__file__).resolve().parent / "saida" / "auditoria_receber_movida_status_c.csv"


def log(msg: str) -> None:
    print(msg, flush=True)


def formatar_numero(valor) -> str:
    if pd.isna(valor):
        return "0"
    try:
        numero = int(valor)
    except Exception:
        numero = int(float(valor))
    return f"{numero:,}".replace(",", ".")


def formatar_brl(valor) -> str:
    if pd.isna(valor):
        return "0,00"
    try:
        numero = float(valor)
    except Exception:
        numero = 0.0
    texto = f"{numero:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_data(valor) -> str:
    if pd.isna(valor):
        return ""
    data = pd.to_datetime(valor, errors="coerce")
    if pd.isna(data):
        return ""
    return data.strftime("%d-%m-%Y")


def colunas_tabela(schema: str, tabela: str) -> list[str]:
    sql = """
        select column_name
        from information_schema.columns
        where table_schema = %(schema)s
          and table_name = %(tabela)s
        order by ordinal_position
    """
    df = executar_query(sql, {"schema": schema, "tabela": tabela})
    if df.empty:
        return []
    return [str(valor) for valor in df["column_name"].tolist()]


def _query_movida() -> pd.DataFrame:
    colunas = colunas_tabela("dbo", "contareceber")
    if not colunas:
        log("[AUDITORIA MOVIDA] tabela dbo.contareceber nao encontrada ou sem colunas")
        return pd.DataFrame()

    numero_venda_expr = "cr.numeropedido" if "numeropedido" in colunas else "NULL"
    sql = f"""
        select
            cr.codcontareceber,
            cr.codcliente,
            coalesce(c.nomefantasia, c.nome, concat('Cliente ', cr.codcliente::text)) as cliente,
            coalesce(gc.nome, 'Sem grupo') as grupo,
            cr.numerotitulo as numero_nota,
            {numero_venda_expr} as numero_venda,
            cr.dataemissao::date as data_emissao,
            cr.datavencimento::date as data_vencimento,
            cr.datavencimentooriginal::date as data_vencimento_original,
            cr.datarecebimento::date as data_recebimento,
            cr.valor as valor_original,
            cr.valorrecebido,
            coalesce(cr.saldoreceber, cr.valor - coalesce(cr.valorrecebido, 0)) as saldo,
            upper(coalesce(cr.status, '')) as status,
            cr.historico,
            cr.observacao
        from dbo.contareceber cr
        left join dbo.cliente c on c.codcliente = cr.codcliente
        left join dbo.grupocliente gc on gc.codgrupocliente = c.codgrupocliente
        where upper(coalesce(gc.nome, '')) like '%{GRUPO_ALVO}%'
        order by cr.datavencimento, cr.codcontareceber
    """
    return executar_query(sql)


def _normalizar_base(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    resultado = df.copy()
    for coluna in ["data_emissao", "data_vencimento", "data_vencimento_original", "data_recebimento"]:
        if coluna in resultado.columns:
            resultado[coluna] = pd.to_datetime(resultado[coluna], errors="coerce")

    for coluna in ["valor_original", "valorrecebido", "saldo", "numero_nota", "numero_venda"]:
        if coluna in resultado.columns:
            resultado[coluna] = pd.to_numeric(resultado[coluna], errors="coerce")

    resultado["cliente"] = resultado.get("cliente", pd.Series(index=resultado.index, dtype=object)).fillna("Cliente sem nome")
    resultado["grupo"] = resultado.get("grupo", pd.Series(index=resultado.index, dtype=object)).fillna("Sem grupo")
    resultado["status"] = resultado.get("status", pd.Series(index=resultado.index, dtype=object)).fillna("").astype(str).str.strip().str.upper()

    resultado["valor_original"] = resultado.get("valor_original", pd.Series(index=resultado.index, dtype=float)).fillna(0)
    resultado["valor_recebido"] = resultado.get("valorrecebido", pd.Series(index=resultado.index, dtype=float)).fillna(0)
    if "valorrecebido" in resultado.columns:
        resultado["valor_recebido"] = resultado["valorrecebido"].fillna(0)
    resultado["saldo"] = resultado.get("saldo", pd.Series(index=resultado.index, dtype=float)).fillna(resultado["valor_original"] - resultado["valor_recebido"]).fillna(0)
    resultado["saldo"] = resultado["saldo"].clip(lower=0)

    hoje = pd.Timestamp(date.today())

    def _situacao(row: pd.Series) -> str:
        status = str(row.get("status") or "").upper().strip()
        valor_recebido = float(row.get("valor_recebido") or 0)
        saldo = float(row.get("saldo") or 0)
        vencimento = row.get("data_vencimento")

        if valor_recebido > 0 and saldo > 0:
            return "Parcial"
        if status == "B" or (valor_recebido > 0 and saldo <= 0):
            return "Recebido"
        if pd.notna(vencimento) and pd.Timestamp(vencimento) < hoje:
            return "Em atraso"
        return "A vencer"

    resultado["situacao_calculada"] = resultado.apply(_situacao, axis=1)
    resultado["status_aplicado"] = resultado["status"].where(resultado["status"].isin(["A", "P", "B", "C"]), "OUTROS")
    resultado["carteira_ativa"] = resultado["status"].isin(["A", "P"]) & (resultado["saldo"] > 0)
    resultado["em_atraso"] = resultado["carteira_ativa"] & (resultado["data_vencimento"] < hoje)
    resultado["a_vencer"] = resultado["carteira_ativa"] & (resultado["data_vencimento"] >= hoje)
    resultado["recebido"] = (resultado["valor_recebido"] > 0) & (resultado["saldo"] <= 0)
    return resultado


def _status_counts(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df["status"]
        .fillna("NULL")
        .astype(str)
        .value_counts(dropna=False)
        .rename_axis("status")
        .reset_index(name="linhas")
        .sort_values("status")
    )


def _top20_saldos(df: pd.DataFrame) -> pd.DataFrame:
    colunas = [
        "codcontareceber",
        "codcliente",
        "cliente",
        "grupo",
        "numero_nota",
        "numero_venda",
        "data_emissao",
        "data_vencimento",
        "data_recebimento",
        "valor_original",
        "valor_recebido",
        "saldo",
        "status",
        "situacao_calculada",
    ]
    disponiveis = [col for col in colunas if col in df.columns]
    top = df.sort_values("saldo", ascending=False).head(20).copy()
    top = top[disponiveis]
    for coluna in ["data_emissao", "data_vencimento", "data_recebimento"]:
        if coluna in top.columns:
            top[coluna] = top[coluna].map(formatar_data)
    for coluna in ["valor_original", "valor_recebido", "saldo"]:
        if coluna in top.columns:
            top[coluna] = top[coluna].map(formatar_brl)
    return top


def _exportar_base(df: pd.DataFrame, path: Path) -> None:
    exportacao = df.copy()
    for coluna in ["data_emissao", "data_vencimento", "data_vencimento_original", "data_recebimento"]:
        if coluna in exportacao.columns:
            exportacao[coluna] = exportacao[coluna].map(formatar_data)
    for coluna in ["valor_original", "valor_recebido", "saldo"]:
        if coluna in exportacao.columns:
            exportacao[coluna] = exportacao[coluna].map(formatar_brl)
    path.parent.mkdir(parents=True, exist_ok=True)
    exportacao.to_csv(path, index=False, encoding="utf-8-sig")


def _exportar_status_c(df: pd.DataFrame) -> pd.DataFrame:
    colunas = [
        "codcontareceber",
        "cliente",
        "numero_nota",
        "numero_venda",
        "data_emissao",
        "data_vencimento",
        "data_vencimento_original",
        "valor_original",
        "valor_recebido",
        "saldo",
        "status",
        "historico",
        "observacao",
    ]
    status_c = df[df["status"] == "C"].copy()
    if status_c.empty:
        vazio = pd.DataFrame(columns=colunas)
        vazio.to_csv(ARQUIVO_SAIDA_STATUS_C, index=False, encoding="utf-8-sig")
        return vazio

    saida = status_c[[col for col in colunas if col in status_c.columns]].copy()
    for coluna in ["data_emissao", "data_vencimento", "data_vencimento_original"]:
        if coluna in saida.columns:
            saida[coluna] = saida[coluna].map(formatar_data)
    for coluna in ["valor_original", "valor_recebido", "saldo"]:
        if coluna in saida.columns:
            saida[coluna] = saida[coluna].map(formatar_brl)
    saida.to_csv(ARQUIVO_SAIDA_STATUS_C, index=False, encoding="utf-8-sig")
    return saida


def _construir_cenario(
    df: pd.DataFrame,
    nome: str,
    status_incluidos: list[str] | None = None,
    somente_saldo_positivo: bool = False,
    somente_vencidos: bool = False,
    somente_a_vencer: bool = False,
    campo_data: str = "data_vencimento",
) -> dict[str, object]:
    base = df.copy()
    status_incluidos = status_incluidos or []

    if status_incluidos:
        base = base[base["status"].isin(status_incluidos)].copy()
    if somente_saldo_positivo:
        base = base[base["saldo"] > 0].copy()

    campo_series = pd.to_datetime(base[campo_data], errors="coerce") if campo_data in base.columns else pd.Series(pd.NaT, index=base.index)
    hoje = pd.Timestamp(date.today())

    if somente_vencidos:
        base = base[campo_series < hoje].copy()
    elif somente_a_vencer:
        base = base[campo_series >= hoje].copy()

    campo_series = pd.to_datetime(base[campo_data], errors="coerce") if campo_data in base.columns else pd.Series(pd.NaT, index=base.index)
    vencidos = base[campo_series < hoje].copy() if not base.empty else base.iloc[0:0].copy()
    a_vencer = base[campo_series >= hoje].copy() if not base.empty else base.iloc[0:0].copy()
    clientes = sorted([str(v) for v in base["cliente"].dropna().astype(str).unique().tolist()]) if not base.empty else []

    return {
        "cenario": nome,
        "status_incluidos": ", ".join(status_incluidos) if status_incluidos else "todos",
        "campo_data": campo_data,
        "somente_saldo_positivo": somente_saldo_positivo,
        "somente_vencidos": somente_vencidos,
        "somente_a_vencer": somente_a_vencer,
        "quantidade_titulos": len(base),
        "saldo_total": float(base["saldo"].sum()) if not base.empty else 0.0,
        "total_em_atraso": float(vencidos["saldo"].sum()) if not vencidos.empty else 0.0,
        "total_a_vencer": float(a_vencer["saldo"].sum()) if not a_vencer.empty else 0.0,
        "clientes_distintos": len(clientes),
        "clientes": " | ".join(clientes),
        "top20": _top20_saldos(base),
        "base": base,
    }


def _resumo_cenario(cenario: dict[str, object]) -> dict[str, object]:
    return {
        "cenario": cenario["cenario"],
        "status_incluidos": cenario["status_incluidos"],
        "campo_data": cenario["campo_data"],
        "quantidade_titulos": cenario["quantidade_titulos"],
        "saldo_total": cenario["saldo_total"],
        "total_em_atraso": cenario["total_em_atraso"],
        "total_a_vencer": cenario["total_a_vencer"],
        "clientes_distintos": cenario["clientes_distintos"],
        "clientes": cenario["clientes"],
    }


def _resumo_periodo(df: pd.DataFrame, inicio: date, fim: date, rotulo: str) -> dict[str, object]:
    vencimento = pd.to_datetime(df["data_vencimento"], errors="coerce").dt.date
    recebimento = pd.to_datetime(df["data_recebimento"], errors="coerce").dt.date
    periodo_venc = df[vencimento.between(inicio, fim, inclusive="both")].copy()
    periodo_rec = df[recebimento.between(inicio, fim, inclusive="both") & (df["valor_recebido"] > 0)].copy()
    carteira = periodo_venc[periodo_venc["status"].isin(["A", "P"])].copy()
    hoje = pd.Timestamp(date.today())
    vencidos = carteira[pd.to_datetime(carteira["data_vencimento"], errors="coerce") < hoje].copy()
    a_vencer = carteira[pd.to_datetime(carteira["data_vencimento"], errors="coerce") >= hoje].copy()
    return {
        "periodo": rotulo,
        "inicio": inicio,
        "fim": fim,
        "linhas_vencimento": len(periodo_venc),
        "carteira_ativa": float(carteira["saldo"].sum()) if not carteira.empty else 0.0,
        "em_atraso": float(vencidos["saldo"].sum()) if not vencidos.empty else 0.0,
        "a_vencer": float(a_vencer["saldo"].sum()) if not a_vencer.empty else 0.0,
        "recebidos_periodo": float(periodo_rec["valor_recebido"].sum()) if not periodo_rec.empty else 0.0,
        "titulos_recebidos": len(periodo_rec),
    }


def _imprimir_top20_por_cenario(cenario: dict[str, object]) -> None:
    log(f"[AUDITORIA MOVIDA] top 20 do cenario: {cenario['cenario']}")
    top20 = cenario["top20"]
    if top20.empty:
        log("sem linhas")
    else:
        log(top20.to_string(index=False))


def _parsear_referencia_oficial() -> float | None:
    for nome_env in ("ALVO_RELATORIO_OFICIAL", "RELATORIO_OFICIAL_SALDO", "SOMATORIO_OFICIAL_RECEBER"):
        valor_env = os.getenv(nome_env)
        if not valor_env:
            continue
        try:
            return float(str(valor_env).replace(".", "").replace(",", "."))
        except Exception:
            continue
    return None


def main() -> None:
    log("[AUDITORIA MOVIDA] inicio")
    df_bruto = _query_movida()
    if df_bruto.empty:
        log("[AUDITORIA MOVIDA] nenhuma linha encontrada para Grupo Movida")
        return

    df = _normalizar_base(df_bruto)
    ARQUIVO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    _exportar_base(df, ARQUIVO_SAIDA)
    status_c_exportado = _exportar_status_c(df)

    total_linhas = len(df)
    total_carteira_ativa = float(df.loc[df["status"].isin(["A", "P"]), "saldo"].sum())
    total_em_atraso = float(df.loc[df["carteira_ativa"] & (df["data_vencimento"] < pd.Timestamp(date.today())), "saldo"].sum())
    total_a_vencer = float(df.loc[df["carteira_ativa"] & (df["data_vencimento"] >= pd.Timestamp(date.today())), "saldo"].sum())
    total_recebidos = float(df.loc[df["recebido"], "valor_recebido"].sum())

    log(f"[AUDITORIA MOVIDA] grupo={GRUPO_ALVO} | linhas={formatar_numero(total_linhas)}")
    log(f"[AUDITORIA MOVIDA] carteira_ativa={formatar_brl(total_carteira_ativa)}")
    log(f"[AUDITORIA MOVIDA] em_atraso={formatar_brl(total_em_atraso)}")
    log(f"[AUDITORIA MOVIDA] a_vencer={formatar_brl(total_a_vencer)}")
    log(f"[AUDITORIA MOVIDA] recebidos={formatar_brl(total_recebidos)}")

    status_counts = _status_counts(df)
    log("[AUDITORIA MOVIDA] quantidade por status")
    log(status_counts.to_string(index=False))
    log(f"[AUDITORIA MOVIDA] status_c_exportado={formatar_numero(len(status_c_exportado))} | arquivo={ARQUIVO_SAIDA_STATUS_C}")

    resumo_cliente = (
        df.groupby(["codcliente", "cliente"], dropna=False)
        .agg(
            linhas=("codcontareceber", "count"),
            valor_original=("valor_original", "sum"),
            valor_recebido=("valor_recebido", "sum"),
            saldo=("saldo", "sum"),
            carteira_ativa=("carteira_ativa", "sum"),
        )
        .reset_index()
        .sort_values("saldo", ascending=False)
    )
    log("[AUDITORIA MOVIDA] resumo por cliente")
    log(
        resumo_cliente.assign(
            linhas=resumo_cliente["linhas"].map(formatar_numero),
            valor_original=resumo_cliente["valor_original"].map(formatar_brl),
            valor_recebido=resumo_cliente["valor_recebido"].map(formatar_brl),
            saldo=resumo_cliente["saldo"].map(formatar_brl),
            carteira_ativa=resumo_cliente["carteira_ativa"].map(formatar_numero),
        ).to_string(index=False)
    )

    cenarios = [
        _construir_cenario(df, "1. A + P", status_incluidos=["A", "P"]),
        _construir_cenario(df, "2. A + C", status_incluidos=["A", "C"]),
        _construir_cenario(df, "3. A + P + C", status_incluidos=["A", "P", "C"]),
        _construir_cenario(df, "4. A + B + C", status_incluidos=["A", "B", "C"]),
        _construir_cenario(df, "5. Saldo > 0", somente_saldo_positivo=True),
        _construir_cenario(df, "6. Somente vencidos", somente_saldo_positivo=True, somente_vencidos=True, campo_data="data_vencimento"),
        _construir_cenario(df, "7. Somente a vencer", somente_saldo_positivo=True, somente_a_vencer=True, campo_data="data_vencimento"),
        _construir_cenario(df, "8. Saldo > 0 usando data_vencimento", somente_saldo_positivo=True, campo_data="data_vencimento"),
        _construir_cenario(df, "9. Saldo > 0 usando data_vencimento_original", somente_saldo_positivo=True, campo_data="data_vencimento_original"),
    ]

    resumo_cenarios = pd.DataFrame([_resumo_cenario(c) for c in cenarios])
    resumo_cenarios.to_csv(ARQUIVO_SAIDA_CENARIOS, index=False, encoding="utf-8-sig")
    log(f"[AUDITORIA MOVIDA] cenarios_exportados={ARQUIVO_SAIDA_CENARIOS}")
    log("[AUDITORIA MOVIDA] comparacao de cenarios")
    log(
        resumo_cenarios.assign(
            quantidade_titulos=resumo_cenarios["quantidade_titulos"].map(formatar_numero),
            saldo_total=resumo_cenarios["saldo_total"].map(formatar_brl),
            total_em_atraso=resumo_cenarios["total_em_atraso"].map(formatar_brl),
            total_a_vencer=resumo_cenarios["total_a_vencer"].map(formatar_brl),
            clientes_distintos=resumo_cenarios["clientes_distintos"].map(formatar_numero),
        ).to_string(index=False)
    )

    referencia_oficial = _parsear_referencia_oficial()
    if referencia_oficial is not None:
        ranking = resumo_cenarios.assign(
            diferenca=(resumo_cenarios["saldo_total"] - referencia_oficial).abs()
        ).sort_values("diferenca", ascending=True)
        log(f"[AUDITORIA MOVIDA] referencia oficial={formatar_brl(referencia_oficial)}")
        log("[AUDITORIA MOVIDA] ranking por proximidade")
        log(
            ranking.assign(
                saldo_total=ranking["saldo_total"].map(formatar_brl),
                diferenca=ranking["diferenca"].map(formatar_brl),
            )[["cenario", "saldo_total", "diferenca", "status_incluidos", "campo_data"]].to_string(index=False)
        )
        melhor = ranking.iloc[0]
        log(f"[AUDITORIA MOVIDA] cenario mais proximo={melhor['cenario']} | saldo={formatar_brl(melhor['saldo_total'])}")
    else:
        ranking = resumo_cenarios.sort_values("saldo_total", ascending=False)
        log("[AUDITORIA MOVIDA] referencia oficial nao informada; exibindo ranking bruto por saldo")
        log(
            ranking.assign(
                saldo_total=ranking["saldo_total"].map(formatar_brl),
            )[["cenario", "saldo_total", "status_incluidos", "campo_data"]].to_string(index=False)
        )

    for cenario in cenarios:
        _imprimir_top20_por_cenario(cenario)
        log(f"[AUDITORIA MOVIDA] clientes do cenario {cenario['cenario']}: {cenario['clientes']}")

    periodo_completo = _resumo_periodo(df, df["data_vencimento"].dt.date.min(), df["data_vencimento"].dt.date.max(), "Periodo completo")
    abril_fechado = _resumo_periodo(df, date(2026, 4, 1), date(2026, 4, 30), "Abril/2026 fechado")
    abril_ate_hoje = _resumo_periodo(df, date(2026, 4, 1), date.today(), "Abril/2026 ate hoje")
    periodos = pd.DataFrame([periodo_completo, abril_fechado, abril_ate_hoje])
    log("[AUDITORIA MOVIDA] comparacao por periodo")
    log(
        periodos.assign(
            linhas_vencimento=periodos["linhas_vencimento"].map(formatar_numero),
            carteira_ativa=periodos["carteira_ativa"].map(formatar_brl),
            em_atraso=periodos["em_atraso"].map(formatar_brl),
            a_vencer=periodos["a_vencer"].map(formatar_brl),
            recebidos_periodo=periodos["recebidos_periodo"].map(formatar_brl),
            titulos_recebidos=periodos["titulos_recebidos"].map(formatar_numero),
        ).to_string(index=False)
    )

    log("[AUDITORIA MOVIDA] top 20 titulos por saldo")
    log(_top20_saldos(df).to_string(index=False))

    log("[AUDITORIA MOVIDA] totais principais")
    log(
        "\n".join(
            [
                f"Total de linhas: {formatar_numero(total_linhas)}",
                f"Total carteira ativa: {formatar_brl(total_carteira_ativa)}",
                f"Total em atraso: {formatar_brl(total_em_atraso)}",
                f"Total a vencer: {formatar_brl(total_a_vencer)}",
                f"Total recebidos: {formatar_brl(total_recebidos)}",
                f"Arquivo CSV base: {ARQUIVO_SAIDA}",
                f"Arquivo CSV cenarios: {ARQUIVO_SAIDA_CENARIOS}",
                f"Arquivo CSV status C: {ARQUIVO_SAIDA_STATUS_C}",
            ]
        )
    )

    log("[AUDITORIA MOVIDA] status calculado por situacao")
    situacoes = (
        df["situacao_calculada"]
        .fillna("Sem situacao")
        .astype(str)
        .value_counts(dropna=False)
        .rename_axis("situacao_calculada")
        .reset_index(name="linhas")
        .sort_values("linhas", ascending=False)
    )
    log(situacoes.to_string(index=False))
    log("[AUDITORIA MOVIDA] fim")


if __name__ == "__main__":
    main()
