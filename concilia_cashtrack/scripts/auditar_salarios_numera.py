# -*- coding: utf-8 -*-
"""Auditoria SOMENTE-LEITURA de salarios x colaboradores no Numera OS.

O que faz (nao altera nada no sistema):
    1. Loga na sessao existente e le o catalogo de contatos (props de /transactions);
    2. Separa os contatos do tipo ``colaborador`` (o cadastro novo de colaboradores);
    3. Le as regras YAML de salario (categoria 128352) e tenta casar cada uma
       com um colaborador pelo nome/apelido;
    4. Compara o ``contact_id`` atual (vindo de Regras/mapa_numera.json) com o
       ``id`` real do colaborador no Numera;
    5. Gera:
        03_Saidas/auditoria_salarios.csv
        03_Saidas/regras_salario_sem_colaborador.csv

Uso:
    python scripts/auditar_salarios_numera.py
    python scripts/auditar_salarios_numera.py --mostrar-navegador
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import yaml  # noqa: E402

from src.numera.sessao_numera import SessaoNumera  # noqa: E402

CATEGORIA_SALARIO_OLD = "128352"
PASTA_SAIDA = PROJECT_ROOT / "03_Saidas"
ARQ_AUDITORIA = PASTA_SAIDA / "auditoria_salarios.csv"
ARQ_ORFAS = PASTA_SAIDA / "regras_salario_sem_colaborador.csv"


def norm(txt: Any) -> str:
    if txt is None:
        return ""
    t = unicodedata.normalize("NFKD", str(txt))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(t.upper().split())


def ler_contatos(sessao: SessaoNumera) -> List[Dict[str, Any]]:
    props = sessao.props("/transactions")
    return [c for c in ((props.get("report") or {}).get("contacts") or []) if isinstance(c, dict)]


def carregar_regras_salario() -> Dict[Tuple[str, tuple], Dict[str, Any]]:
    regras: Dict[Tuple[str, tuple], Dict[str, Any]] = {}
    for nome in ("regras_auto.yaml", "regras_aprendidas_auto.yaml", "regras_aprendidas_numera.yaml"):
        caminho = PROJECT_ROOT / "Regras" / nome
        if not caminho.exists():
            continue
        dados = yaml.safe_load(open(caminho, encoding="utf-8")) or {}
        for r in (dados.get("rules") or []):
            s = r.get("set") or {}
            cat = str(s.get("categoria_id") or s.get("category_id") or "")
            if cat == CATEGORIA_SALARIO_OLD or cat == "135834":
                regras[(str(r.get("id")), tuple(r.get("when_all") or []))] = r
    return regras


def carregar_mapa() -> Dict[str, Any]:
    caminho = PROJECT_ROOT / "Regras" / "mapa_numera.json"
    if not caminho.exists():
        return {}
    return json.load(open(caminho, encoding="utf-8"))


def casar_colaborador(tokens_regra: List[str], colaboradores: List[Dict[str, Any]]):
    """Casa uma regra a no maximo um colaborador pelo token de nome."""
    if not tokens_regra:
        return None, 0
    primeiro = tokens_regra[0]
    melhor = None
    melhor_score = 0
    for c in colaboradores:
        if primeiro not in c["_tokens"]:
            continue
        score = len(set(tokens_regra) & c["_tokens"])
        if score > melhor_score:
            melhor_score = score
            melhor = c
    return melhor, melhor_score


def main() -> int:
    ap = argparse.ArgumentParser(description="Auditoria de salarios x colaboradores (somente leitura)")
    ap.add_argument("--mostrar-navegador", action="store_true")
    args = ap.parse_args()

    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

    sessao = SessaoNumera(headless=not args.mostrar_navegador)
    sessao.abrir()
    try:
        contatos = ler_contatos(sessao)
    finally:
        sessao.fechar()

    colaboradores = [c for c in contatos if str(c.get("type")) == "colaborador"]
    for c in colaboradores:
        c["_tokens"] = set(norm(c.get("name")).split()) | set(norm(c.get("nickname")).split())
    print("Contatos lidos: %d | colaboradores: %d | fornecedores: %d | clientes: %d" % (
        len(contatos),
        len(colaboradores),
        sum(1 for c in contatos if c.get("type") == "fornecedor"),
        sum(1 for c in contatos if c.get("type") == "cliente"),
    ))

    regras = carregar_regras_salario()
    mapa = carregar_mapa().get("con") or {}
    print("Regras de salario (unicas): %d" % len(regras))

    colab_por_id = {c["id"]: c for c in colaboradores}
    regras_por_colab: Dict[Any, List[Tuple[str, tuple, Dict]]] = {c["id"]: [] for c in colaboradores}
    orfas: List[Tuple[str, tuple, Dict]] = []
    for (rid, wa), r in sorted(regras.items()):
        s = r.get("set") or {}
        cid = s.get("contact_id")
        colab = colab_por_id.get(int(cid)) if str(cid).strip().isdigit() else None
        if colab is None:
            toks = [norm(t) for t in wa if norm(t)]
            colab, _score = casar_colaborador(toks, colaboradores)
        if colab is not None:
            regras_por_colab[colab["id"]].append((rid, wa, r))
        else:
            orfas.append((rid, wa, r))

    # ---------------- auditoria por colaborador ----------------
    with open(ARQ_AUDITORIA, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([
            "Nome", "Apelido", "Regime", "Colaborador_id", "Tem_regra",
            "Qtd_regras", "Regras", "Contact_id_efetivo", "Alerta",
        ])
        for c in sorted(colaboradores, key=lambda x: norm(x.get("name"))):
            regs = regras_por_colab[c["id"]]
            contatos: List[str] = []
            for _, _, r in regs:
                s = r.get("set") or {}
                if s.get("contact_id") not in (None, ""):
                    contatos.append(str(s["contact_id"]))
                elif str(s.get("fornecedor_id")) in mapa:
                    contatos.append(str(mapa[str(s["fornecedor_id"])]["id"]))
            contatos = sorted(set(contatos))
            alertas = []
            if not regs:
                alertas.append("SEM_REGRA_SALARIO")
            if contatos and str(c["id"]) not in contatos:
                alertas.append("CONTATO_NAO_E_O_COLABORADOR")
            if len(contatos) > 1:
                alertas.append("REGRAS_APONTAM_PARA_CONTATOS_DIFERENTES")
            w.writerow([
                c.get("name"), c.get("nickname"), c.get("regime"), c["id"],
                "sim" if regs else "NAO", len(regs),
                ",".join(rid for rid, _, _ in regs),
                ",".join(contatos) or "-", ",".join(alertas),
            ])

    # ---------------- regras sem colaborador ----------------
    with open(ARQ_ORFAS, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Regra", "Tokens", "Fornecedor_old", "Contact_id_no_mapa"])
        for rid, wa, r in orfas:
            fo = str((r.get("set") or {}).get("fornecedor_id"))
            m = mapa.get(fo)
            w.writerow([rid, ",".join(wa), fo, m["id"] if m else "SEM_MAPA"])

    # ---------------- resumo ----------------
    sem_regra = [c for c in colaboradores if not regras_por_colab[c["id"]]]
    id_divergente = []
    for c in colaboradores:
        regs = regras_por_colab[c["id"]]
        contatos = set()
        for _, _, r in regs:
            s = r.get("set") or {}
            if s.get("contact_id") not in (None, ""):
                contatos.add(str(s["contact_id"]))
            elif str(s.get("fornecedor_id")) in mapa:
                contatos.add(str(mapa[str(s["fornecedor_id"])]["id"]))
        if regs and (not contatos or str(c["id"]) not in contatos):
            id_divergente.append(c)

    print("\n>> Colaboradores SEM regra de salario (%d):" % len(sem_regra))
    for c in sem_regra:
        print("   - %-22s %-26s (id %s)" % (c.get("name"), c.get("nickname"), c["id"]))
    print("\n>> Colaboradores cujas regras usam contact_id diferente do colaborador (%d):" % len(id_divergente))
    for c in id_divergente:
        print("   - %-22s id_colaborador=%s" % (c.get("name"), c["id"]))
    print("\n>> Regras de salario sem colaborador correspondente (%d) -> revisar" % len(orfas))
    print("Arquivos: %s | %s" % (ARQ_AUDITORIA, ARQ_ORFAS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
