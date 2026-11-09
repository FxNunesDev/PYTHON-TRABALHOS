# -*- coding: utf-8 -*-
"""Adequa o contato dos lancamentos de salario para o colaborador correto.

Le os lancamentos de um periodo nas categorias ligadas a colaborador
(SALARIOS/DIARISTA/DOMESTICA/FUNC FAZENDA) e troca o ``contact_id`` pelo
colaborador homonimo, usando as regras YAML (que ja apontam para o colaborador)
e, como fallback, o nome do colaborador.

Por padrao apenas gera o relatorio. So grava no Numera com ``--aplicar``.
Ateh 2026-09 a maioria dos lancamentos usava contato tipo fornecedor.

Uso:
    python scripts/adequar_contatos_salarios_numera.py --periodos 2026-09
    python scripts/adequar_contatos_salarios_numera.py --periodos 2026-09 --aplicar
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine_regras.matcher_regras import match_regra  # noqa: E402
from engine_regras.normalizacao import (  # noqa: E402
    e_token_especifico,
    limpar_descricao_para_exibicao,
    normalizar_texto,
)
from src.numera import classificador_numera as C  # noqa: E402
from src.numera.sessao_numera import ROTA_BULK_CLASSIFY, SessaoNumera  # noqa: E402

CATEGORIAS_SALARIO = {"135834", "135941", "135885", "135887"}
PASTA_SAIDA = PROJECT_ROOT / "03_Saidas"


def _env(nome: str) -> str:
    return os.getenv(nome, "").strip()


def _caminhos_regras(args) -> List[str]:
    if args.regras:
        return list(args.regras)
    return [
        _env("CASH_RULES_YAML"),
        _env("CASH_RULES_APRENDIDAS_YAML"),
        str(PROJECT_ROOT / "Regras" / "regras_aprendidas_numera.yaml"),
    ]


def _int(valor: Any) -> Optional[int]:
    texto = str(valor).strip()
    if texto.endswith(".0"):
        texto = texto[:-2]
    return int(texto) if texto.lstrip("-").isdigit() else None


def casar_colaborador(descricao: str, colaboradores: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    limpo = limpar_descricao_para_exibicao(descricao) or descricao or ""
    toks = {t for t in normalizar_texto(limpo).split() if e_token_especifico(t)}
    melhor = None
    melhor_score = 0
    for c in colaboradores:
        score = len(toks & c["_tokens"])
        if score > melhor_score:
            melhor_score = score
            melhor = c
    return melhor if melhor_score > 0 else None


def main() -> int:
    ap = argparse.ArgumentParser(description="Adequa contato de salarios para colaborador")
    ap.add_argument("--periodos", nargs="*", help="Periodos YYYY-MM (default: mes atual)")
    ap.add_argument("--regras", nargs="*")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--mostrar-navegador", action="store_true")
    args = ap.parse_args()

    periodos = args.periodos or [datetime.now().strftime("%Y-%m")]
    regras = C.carregar_regras([c for c in _caminhos_regras(args) if c])
    print("Regras:", len(regras), "| periodos:", ", ".join(periodos))

    sessao = SessaoNumera(headless=not args.mostrar_navegador)
    sessao.abrir()
    try:
        props = sessao.props("/transactions")
        rep = props.get("report") or {}
        contatos = {str(c["id"]): c for c in (rep.get("contacts") or []) if isinstance(c, dict)}
        cats = {str(c["id"]): c for c in (rep.get("categories") or []) if isinstance(c, dict)}
        colaboradores = [c for c in contatos.values() if str(c.get("type")) == "colaborador"]
        for c in colaboradores:
            c["_tokens"] = {t for t in normalizar_texto(c.get("name")).split() if e_token_especifico(t)}
        ids_colab = {str(c["id"]) for c in colaboradores}

        transacoes: List[Dict[str, Any]] = []
        for periodo in periodos:
            for tx in sessao.listar_transacoes({"period": periodo, "per_page": 200}):
                if str(tx.get("category_id")) in CATEGORIAS_SALARIO:
                    transacoes.append(tx)

        mudancas: List[Dict[str, Any]] = []
        sem_colab = 0
        ja_ok = 0
        for tx in transacoes:
            desc = str(tx.get("description") or "").strip()
            atual = _int(tx.get("contact_id"))
            esperado = None
            regra = match_regra(desc, regras)
            if regra:
                cand = _int((regra.get("set") or {}).get("contact_id"))
                if cand is not None and str(cand) in ids_colab:
                    esperado = cand
            if esperado is None:
                colab = casar_colaborador(desc, colaboradores)
                if colab is not None:
                    esperado = colab["id"]
            if esperado is None:
                # Fallback conservador: o PRIMEIRO nome do contato atual (tipo
                # fornecedor) deve ser um colaborador unico (ex.: "DEIVID POLIDOR",
                # "LILIAN DIARISTA"). Evita "WILLIAN FELIPE POLIDOR" -> FELIPE.
                nome_atual = contatos.get(str(atual), {}).get("name", "")
                primeiro = (normalizar_texto(nome_atual).split() or [""])[0]
                cands = [c for c in colaboradores if primeiro and primeiro in c["_tokens"]]
                if len(cands) == 1:
                    esperado = cands[0]["id"]
            if esperado is None:
                sem_colab += 1
                continue
            if str(atual) == str(esperado):
                ja_ok += 1
                continue
            atual_tipo = contatos.get(str(atual), {}).get("type")
            mudancas.append({
                "tx": tx,
                "id": tx.get("id"),
                "desc": desc,
                "cat": tx.get("category_id"),
                "cat_nome": cats.get(str(tx.get("category_id")), {}).get("name", ""),
                "atual": atual,
                "atual_nome": contatos.get(str(atual), {}).get("name", ""),
                "atual_tipo": atual_tipo,
                "novo": esperado,
                "novo_nome": contatos.get(str(esperado), {}).get("name", ""),
            })

        PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_saida = PASTA_SAIDA / ("adequacao_contatos_salarios_" + ts + ".csv")
        with open(csv_saida, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["tx_id", "descricao", "categoria", "contato_atual", "nome_atual", "tipo_atual",
                        "contato_novo", "nome_novo"])
            for m in mudancas:
                w.writerow([m["id"], m["desc"][:70], m["cat_nome"], m["atual"], m["atual_nome"],
                            m["atual_tipo"], m["novo"], m["novo_nome"]])

        print("\nLancamentos de salario lidos:", len(transacoes))
        print("Ja com o colaborador correto:", ja_ok)
        print("A adequar:", len(mudancas))
        print("Sem colaborador correspondente (ignorados):", sem_colab)
        print("Relatorio:", csv_saida)
        for m in mudancas[:15]:
            print("   %s %-38s %s(%s) -> %s(%s)" % (
                m["id"], m["desc"][:38], m["atual_nome"][:18], m["atual_tipo"], m["novo_nome"], m["novo"]))

        if args.aplicar and mudancas:
            # agrupa por classificacao preservando os outros campos do lancamento
            grupos: Dict[tuple, List[int]] = {}
            for m in mudancas:
                tx = m["tx"]
                chave = (m["cat"], _int(tx.get("dre_group_id")), m["novo"],
                         _int(tx.get("payment_method_id")), _int(tx.get("cost_center_id")))
                grupos.setdefault(chave, []).append(int(m["id"]))
            aplicados = 0
            for (cat, dre, con, pm, cc), ids in grupos.items():
                body = {
                    "category_id": cat, "dre_group_id": dre, "contact_id": con,
                    "payment_method_id": pm, "cost_center_id": cc,
                    "transaction_ids": ids,
                }
                try:
                    sessao.post_json(ROTA_BULK_CLASSIFY, body)
                    aplicados += len(ids)
                    print("   OK", len(ids), "linha(s) -> contato", con)
                except Exception as exc:  # noqa: BLE001
                    print("   ERRO contato", con, ":", exc)
            print("Total adequado:", aplicados)
        elif not args.aplicar:
            print("(dry-run) Use --aplicar para gravar no Numera.")
    finally:
        sessao.fechar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
