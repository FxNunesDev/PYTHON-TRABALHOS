# -*- coding: utf-8 -*-
"""Aprendizado por conciliacao (Nivel 1) — SOMENTE LEITURA por padrao.

Le os lancamentos de OFX que JA foram classificados na conciliacao (tem
``category_id``) e que **nao casam com nenhuma regra YAML existente**; para cada
um propoe uma regra nova no schema do Numera.

Por padrao apenas gera a proposta em CSV. So grava no YAML com ``--aplicar``.

Regras de seguranca:
    - nao grava nada sem ``--aplicar``;
    - faz backup do ``regras_aprendidas_numera.yaml`` antes de gravar;
    - valida categoria/contato contra o catalogo do Numera;
    - ignora regra duplicada e detecta conflito (mesmos tokens, classificacao diferente).

Uso:
    python scripts/aprender_da_conciliacao.py --periodos 2026-09
    python scripts/aprender_da_conciliacao.py --periodos 2026-08 2026-09 --aplicar
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import yaml  # noqa: E402

from engine_regras.matcher_regras import match_regra  # noqa: E402
from engine_regras.normalizacao import (  # noqa: E402
    e_token_especifico,
    limpar_descricao_para_exibicao,
    normalizar_texto,
    tokens_para_regra,
)
from src.numera import classificador_numera as C  # noqa: E402
from src.numera import migrar_regras  # noqa: E402
from src.numera.sessao_numera import SessaoNumera  # noqa: E402

ARQ_REGRAS_NUMERA = PROJECT_ROOT / "Regras" / "regras_aprendidas_numera.yaml"
PASTA_SAIDA = PROJECT_ROOT / "03_Saidas"
MAX_TOKENS = 3


def _env(nome: str) -> str:
    return os.getenv(nome, "").strip()


def _caminhos_regras(args: argparse.Namespace) -> List[str]:
    if args.regras:
        return list(args.regras)
    return [
        _env("CASH_RULES_YAML"),
        _env("CASH_RULES_APRENDIDAS_YAML"),
        str(ARQ_REGRAS_NUMERA),
    ]


def _int_ou_none(valor: Any) -> Optional[int]:
    if valor in (None, ""):
        return None
    texto = str(valor).strip()
    if texto.endswith(".0"):
        texto = texto[:-2]
    return int(texto) if texto.lstrip("-").isdigit() else None


def montar_tokens(descricao: str) -> Tuple[List[str], bool]:
    limpo = limpar_descricao_para_exibicao(descricao) or descricao or ""
    tokens = tokens_para_regra(limpo)
    escolhidos: List[str] = []
    for t in tokens:
        if t not in escolhidos:
            escolhidos.append(t)
        if len(escolhidos) >= MAX_TOKENS:
            break
    tem_especifico = any(e_token_especifico(t) for t in escolhidos)
    return escolhidos, tem_especifico


def casar_colaborador_por_descricao(descricao: str, colaboradores: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    limpo = limpar_descricao_para_exibicao(descricao) or descricao or ""
    toks = {t for t in normalizar_texto(limpo).split() if e_token_especifico(t)}
    melhor = None
    melhor_score = 0
    for c in colaboradores:
        score = len(toks & c.get("_tokens", set()))
        if score > melhor_score:
            melhor_score = score
            melhor = c
    return melhor if melhor_score > 0 else None


def montar_set(tx: Dict[str, Any], cat_dre: Dict[str, Any]) -> Dict[str, Any]:
    category_id = _int_ou_none(tx.get("category_id"))
    dre = _int_ou_none(tx.get("dre_group_id"))
    if dre is None and category_id is not None:
        dre = _int_ou_none(cat_dre.get(str(category_id)))
    campos = {
        "category_id": category_id,
        "dre_group_id": dre,
        "contact_id": _int_ou_none(tx.get("contact_id")),
        "payment_method_id": _int_ou_none(tx.get("payment_method_id")),
        "cost_center_id": _int_ou_none(tx.get("cost_center_id")),
    }
    return {k: v for k, v in campos.items() if v is not None}


def main() -> int:
    ap = argparse.ArgumentParser(description="Aprende regras a partir da conciliacao (Nivel 1)")
    ap.add_argument("--periodos", nargs="*", help="Periodos YYYY-MM (default: mes atual)")
    ap.add_argument("--regras", nargs="*", help="YAMLs de regras existentes")
    ap.add_argument("--incluir-manual", action="store_true", help="Inclui lancamentos 'manual'")
    ap.add_argument("--aplicar", action="store_true", help="Grava as regras no YAML do Numera")
    ap.add_argument("--arquivo-saida", help="YAML de destino (default: Regras/regras_aprendidas_numera.yaml)")
    ap.add_argument("--mostrar-navegador", action="store_true")
    args = ap.parse_args()
    alvo = Path(args.arquivo_saida) if args.arquivo_saida else ARQ_REGRAS_NUMERA

    periodos = args.periodos or [datetime.now().strftime("%Y-%m")]
    caminhos = _caminhos_regras(args)
    regras = C.carregar_regras([c for c in caminhos if c])
    print("Regras existentes:", len(regras), "| periodos:", ", ".join(periodos))

    sessao = SessaoNumera(headless=not args.mostrar_navegador)
    sessao.abrir()
    try:
        catalogo = migrar_regras.catalogo_do_numera(sessao)
        props = sessao.props("/transactions")
        contatos = [c for c in ((props.get("report") or {}).get("contacts") or []) if isinstance(c, dict)]
        tipo_contato = {str(c.get("id")): c.get("type") for c in contatos}
        cat_dre = catalogo.get("cat_dre") or {}
        cat_nome = catalogo.get("cat") or {}
        con_nome = catalogo.get("con") or {}
        dre_nome = catalogo.get("dre") or {}

        transacoes: List[Dict[str, Any]] = []
        for periodo in periodos:
            for tx in sessao.listar_transacoes({"period": periodo, "per_page": 200}):
                origem = str(tx.get("import_source") or "").lower()
                if "ofx" not in origem and not args.incluir_manual:
                    continue
                if not tx.get("category_id"):
                    continue
                transacoes.append(tx)
    finally:
        sessao.fechar()

    propostas: Dict[Tuple[str, ...], Dict[str, Any]] = {}
    conflitos: List[Dict[str, Any]] = []
    sem_token = 0

    colaboradores = [c for c in contatos if str(c.get("type")) == "colaborador"]
    for c in colaboradores:
        # Casa apenas pelo NOME do colaborador (o apelido tem cargo: PREPARADOR,
        # ORCAMENTISTA... e geraria falso positivo com outra pessoa).
        c["_tokens"] = {t for t in normalizar_texto(c.get("name")).split() if e_token_especifico(t)}

    for tx in transacoes:
        desc = str(tx.get("description") or "").strip()
        if not desc:
            continue
        if match_regra(desc, regras):
            continue  # ja existe regra estrita
        tokens, tem_especifico = montar_tokens(desc)
        if not tokens:
            sem_token += 1
            continue
        set_dict = montar_set(tx, cat_dre)
        cat = set_dict.get("category_id")
        if cat is None:
            continue
        if catalogo.get("cat") and str(cat) not in catalogo["cat"]:
            continue
        con = set_dict.get("contact_id")
        if con is not None and catalogo.get("con") and str(con) not in catalogo["con"]:
            continue

        dre = dre_nome.get(str(set_dict.get("dre_group_id")), "")
        alerta: List[str] = []
        if not tem_especifico:
            alerta.append("TOKENS_GENERICOS")
        # Categoria Pessoal exige colaborador: troca fornecedor pelo colaborador de mesmo nome.
        if "pessoal" in str(dre).lower() and (con is None or tipo_contato.get(str(con)) != "colaborador"):
            colab = casar_colaborador_por_descricao(desc, colaboradores)
            if colab is not None:
                set_dict["contact_id"] = colab["id"]
                con = colab["id"]
                alerta.append("CONTATO_AJUSTADO_COLABORADOR")
            else:
                alerta.append("DRE_PESSOAL_SEM_COLABORADOR")
        smart = C.match_regra_inteligente(desc, regras)
        if smart:
            alerta.append("MATCH_FRACO_EXISTENTE:" + str(smart.get("id")))
        if "transferencia" in str(dre).lower():
            alerta.append("TRANSFERENCIA_ENTRE_CONTAS")

        chave = tuple(tokens)
        if chave in propostas:
            if propostas[chave]["set"] != set_dict:
                conflitos.append({"tokens": tokens, "descricao": desc, "set": set_dict})
            else:
                propostas[chave]["n"] += 1
            continue

        propostas[chave] = {
            "tokens": tokens,
            "descricao": desc,
            "set": set_dict,
            "n": 1,
            "categoria": cat_nome.get(str(cat), ""),
            "contato": con_nome.get(str(con), "") if con is not None else "",
            "tipo_contato": tipo_contato.get(str(con), "") if con is not None else "",
            "dre": dre,
            "alertas": ",".join(alerta),
        }

    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_saida = PASTA_SAIDA / ("regras_aprendidas_propostas_" + ts + ".csv")
    with open(csv_saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Tokens", "Exemplo", "Qtd", "category_id", "Categoria", "contact_id",
                    "Contato", "Tipo", "dre_group_id", "DRE", "payment_method_id",
                    "cost_center_id", "Alertas"])
        for p in sorted(propostas.values(), key=lambda x: x["tokens"]):
            s = p["set"]
            w.writerow([",".join(p["tokens"]), p["descricao"][:70], p["n"], s.get("category_id"),
                        p["categoria"], s.get("contact_id"), p["contato"], p["tipo_contato"],
                        s.get("dre_group_id"), p["dre"], s.get("payment_method_id"),
                        s.get("cost_center_id"), p["alertas"]])

    print("\nTransacoes OFX classificadas lidas:", len(transacoes))
    print("Propostas de regra:", len(propostas))
    print("Conflitos (mesmos tokens, classificacao diferente):", len(conflitos))
    print("Sem token utilizavel:", sem_token)
    print("Arquivo:", csv_saida)

    if args.aplicar and propostas:
        destino = PROJECT_ROOT / "Regras" / ("_backup_salarios_" + ts)
        destino.mkdir(parents=True, exist_ok=True)
        if alvo.exists():
            shutil.copy2(alvo, destino / alvo.name)
        texto = alvo.read_text(encoding="utf-8") if alvo.exists() else "rules:\n"
        if not texto.endswith("\n"):
            texto += "\n"
        existentes = {tuple(r.get("when_all") or []) for r in regras}
        blocos = []
        ignoradas = 0
        for i, p in enumerate(sorted(propostas.values(), key=lambda x: x["tokens"]), start=1):
            if tuple(p["tokens"]) in existentes:
                continue
            if "DRE_PESSOAL_SEM_COLABORADOR" in p["alertas"]:
                ignoradas += 1
                continue
            rid = "NUM_AUTO_%s_%02d" % (ts, i)
            linhas = ["  - id: %s" % rid, "    when_all:"]
            linhas += ["      - %s" % json.dumps(t, ensure_ascii=False) for t in p["tokens"]]
            linhas.append("    set:")
            for k in ("category_id", "dre_group_id", "contact_id", "payment_method_id", "cost_center_id"):
                if k in p["set"]:
                    linhas.append("      %s: %s" % (k, p["set"][k]))
            linhas.append("    stats:")
            linhas.append("      n: %d" % p["n"])
            linhas.append("    exemplo_detalhes: %s" % json.dumps(p["descricao"][:120], ensure_ascii=False))
            blocos.append("\n".join(linhas))
        if ignoradas:
            print("Ignoradas por falta de colaborador (DRE Pessoal):", ignoradas)
        if blocos:
            texto_novo = texto + "\n".join(blocos) + "\n"
            yaml.safe_load(texto_novo)  # valida em memoria antes de gravar
            alvo.write_text(texto_novo, encoding="utf-8")
            print("Regras gravadas em %s: %d (backup em %s)" % (alvo, len(blocos), destino))
        else:
            print("Nada novo para gravar.")
    elif not args.aplicar:
        print("(dry-run) Use --aplicar para gravar no YAML.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
