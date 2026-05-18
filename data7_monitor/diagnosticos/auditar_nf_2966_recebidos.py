# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import executar_query


NF_ALVO = 2966


def log(msg: str) -> None:
    print(msg, flush=True)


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


def consultar_tabela(schema: str, tabela: str, numero_alvo: int, candidatos: list[str]) -> pd.DataFrame:
    colunas = colunas_tabela(schema, tabela)
    colunas_busca = [col for col in candidatos if col in colunas]
    if not colunas_busca:
        return pd.DataFrame()

    clausulas = [f'CAST("{col}" AS text) = %(numero)s' for col in colunas_busca]
    sql = f'SELECT * FROM "{schema}"."{tabela}" WHERE ' + " OR ".join(clausulas)
    try:
        return executar_query(sql, {"numero": str(numero_alvo)})
    except Exception as exc:  # pragma: no cover - diagnóstico operacional
        log(f"[NF 2966] erro ao consultar {schema}.{tabela}: {exc.__class__.__name__} | {exc}")
        return pd.DataFrame()


def _valor_primeiro_registro(df: pd.DataFrame, candidatos: list[str]):
    if df.empty:
        return None
    linha = df.iloc[0]
    for coluna in candidatos:
        if coluna in linha.index and pd.notna(linha[coluna]):
            return linha[coluna]
    return None


def _normalizar_registro(
    origem: str,
    df: pd.DataFrame,
    numero_alvo: int,
    campos: dict[str, list[str]],
) -> dict[str, object]:
    if df.empty:
        return {
            "origem_vinculo": origem,
            "cliente": None,
            "codcliente": None,
            "numero_nota": None,
            "numero_venda": None,
            "valor": None,
            "valor_recebido": None,
            "data_recebimento": None,
            "status_titulo": None,
            "status_fiscal_nota": None,
            "cancelada": None,
            "codcontareceber": None,
        }

    linha = df.iloc[0]
    return {
        "origem_vinculo": origem,
        "cliente": _valor_primeiro_registro(df, campos.get("cliente", [])),
        "codcliente": _valor_primeiro_registro(df, campos.get("codcliente", [])),
        "numero_nota": _valor_primeiro_registro(df, campos.get("numero_nota", [])) or numero_alvo,
        "numero_venda": _valor_primeiro_registro(df, campos.get("numero_venda", [])),
        "valor": _valor_primeiro_registro(df, campos.get("valor", [])),
        "valor_recebido": _valor_primeiro_registro(df, campos.get("valor_recebido", [])),
        "data_recebimento": _valor_primeiro_registro(df, campos.get("data_recebimento", [])),
        "status_titulo": _valor_primeiro_registro(df, campos.get("status_titulo", [])),
        "status_fiscal_nota": _valor_primeiro_registro(df, campos.get("status_fiscal_nota", [])),
        "cancelada": _valor_primeiro_registro(df, campos.get("cancelada", [])),
        "codcontareceber": _valor_primeiro_registro(df, campos.get("codcontareceber", [])),
    }


def _montar_campos() -> dict[str, list[str]]:
    return {
        "cliente": ["cliente", "cliente_nome", "nomecliente", "nomefantasia"],
        "codcliente": ["codcliente"],
        "numero_nota": ["numerotitulo", "numero", "numerodocumento", "numeronota", "nf", "numero_nf"],
        "numero_venda": ["vendaid", "numero_venda", "codvenda", "id"],
        "valor": ["valor", "valortotal", "valor_original", "valortotalnota", "valortotalnotafiscal", "valorproduto"],
        "valor_recebido": ["valorrecebido", "valor_recebido"],
        "data_recebimento": ["datarecebimento", "data_recebimento"],
        "status_titulo": ["status", "status_titulo", "situacao_titulo"],
        "status_fiscal_nota": ["situacao", "status_fiscal", "situacao_fiscal", "status_nota"],
        "cancelada": ["cancelada"],
        "codcontareceber": ["codcontareceber"],
    }


def auditar_nf_2966() -> pd.DataFrame:
    campos = _montar_campos()
    registros: list[dict[str, object]] = []

    consulta_conta = consultar_tabela(
        "dbo",
        "contareceber",
        NF_ALVO,
        [
            "codcontareceber",
            "numerotitulo",
            "numero",
            "numerodocumento",
            "numeronota",
            "nf",
            "numero_nf",
            "codfaturamento",
            "vendaid",
            "codvenda",
            "notafiscalid",
            "notafiscalservicoid",
        ],
    )
    if not consulta_conta.empty:
        registros.append(_normalizar_registro("dbo.contareceber", consulta_conta, NF_ALVO, campos))

    consulta_venda = consultar_tabela("venda", "venda", NF_ALVO, ["id", "codvenda", "numero_venda"])
    if not consulta_venda.empty:
        registros.append(_normalizar_registro("venda.venda", consulta_venda, NF_ALVO, campos))

    consulta_nfsv = consultar_tabela("venda", "notafiscalservicovenda", NF_ALVO, ["vendaid", "notafiscalservicoid"])
    if not consulta_nfsv.empty:
        for _, row in consulta_nfsv.iterrows():
            venda_id = row.get("vendaid")
            nota_id = row.get("notafiscalservicoid")
            fiscal = pd.DataFrame()
            if pd.notna(nota_id):
                fiscal = consultar_tabela("escritafiscal", "notafiscalservico", int(nota_id), ["id", "situacao", "cancelada", "numerodocumento", "numeronota"])
            if fiscal.empty and pd.notna(venda_id):
                venda_df = consultar_tabela("venda", "venda", int(venda_id), ["id", "codcliente"])
                if not venda_df.empty:
                    fiscal = venda_df
            registro = _normalizar_registro("venda.notafiscalservicovenda -> escritafiscal.notafiscalservico", fiscal if not fiscal.empty else consulta_nfsv.iloc[[0]], NF_ALVO, campos)
            registro["numero_venda"] = venda_id
            registro["numero_nota"] = nota_id
            registros.append(registro)

    consulta_nfv = consultar_tabela("venda", "notafiscalvenda", NF_ALVO, ["vendaid", "notafiscalid"])
    if not consulta_nfv.empty:
        for _, row in consulta_nfv.iterrows():
            venda_id = row.get("vendaid")
            nota_id = row.get("notafiscalid")
            fiscal = pd.DataFrame()
            if pd.notna(nota_id):
                fiscal = consultar_tabela("escritafiscal", "notafiscal", int(nota_id), ["id", "situacao", "cancelada", "numerodocumento", "numeronota", "numero"])
            if fiscal.empty and pd.notna(venda_id):
                venda_df = consultar_tabela("venda", "venda", int(venda_id), ["id", "codcliente"])
                if not venda_df.empty:
                    fiscal = venda_df
            registro = _normalizar_registro("venda.notafiscalvenda -> escritafiscal.notafiscal", fiscal if not fiscal.empty else consulta_nfv.iloc[[0]], NF_ALVO, campos)
            registro["numero_venda"] = venda_id
            registro["numero_nota"] = nota_id
            registros.append(registro)

    consulta_nfs = consultar_tabela(
        "escritafiscal",
        "notafiscalservico",
        NF_ALVO,
        ["id", "numerodocumento", "numeronota", "numero", "situacao", "cancelada"],
    )
    if not consulta_nfs.empty:
        registros.append(_normalizar_registro("escritafiscal.notafiscalservico", consulta_nfs, NF_ALVO, campos))

    consulta_nf = consultar_tabela(
        "escritafiscal",
        "notafiscal",
        NF_ALVO,
        ["id", "numerodocumento", "numeronota", "numero", "situacao", "cancelada"],
    )
    if not consulta_nf.empty:
        registros.append(_normalizar_registro("escritafiscal.notafiscal", consulta_nf, NF_ALVO, campos))

    if not registros:
        return pd.DataFrame(columns=[
            "origem_vinculo",
            "cliente",
            "codcliente",
            "numero_nota",
            "numero_venda",
            "valor",
            "valor_recebido",
            "data_recebimento",
            "status_titulo",
            "status_fiscal_nota",
            "cancelada",
            "codcontareceber",
        ])

    resultado = pd.DataFrame(registros)
    resultado["cancelada"] = resultado["cancelada"].fillna(False)
    return resultado


def main() -> None:
    log(f"[NF 2966] início da auditoria")
    df = auditar_nf_2966()
    if df.empty:
        log(f"[NF 2966] nenhuma linha encontrada")
        return

    cancelada = df["cancelada"].fillna(False)
    situacao = df["status_fiscal_nota"].dropna().astype(str).head(1).tolist()
    log(f"[NF 2966] situação={situacao[0] if situacao else 'indefinida'}")
    log(df.to_string(index=False))


if __name__ == "__main__":
    main()
