# -*- coding: utf-8 -*-
"""Migracao de regras legadas (Cashtrack) para os IDs do Numera.

Estrategia data-driven: pega lancamentos **ja classificados** no Numera,
casa a descricao com as regras YAML antigas e vota o de/para de cada campo
(categoria, contato, centro, forma de pagamento).

Nada e escrito no Numera por este modulo: ele apenas gera um mapa e um YAML
novo para revisao.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine_regras.matcher_regras import match_regra  # noqa: E402
from src.numera.sessao_numera import SessaoNumera  # noqa: E402

CAMPOS = {
    "cat": "category_id",
    "con": "contact_id",
    "cen": "cost_center_id",
    "pm": "payment_method_id",
    "dre": "dre_group_id",
}
CAMPO_PARA_SIMBOLO = {v: k for k, v in CAMPOS.items()}
SET_PARA_SIMBOLO = {
    "categoria_id": "cat",
    "category_id": "cat",
    "fornecedor_id": "con",
    "contact_id": "con",
    "centro_id": "cen",
    "cost_center_id": "cen",
    "forma_pagamento": "pm",
    "payment_method_id": "pm",
    "tipo_id": "dre",
    "tipo_gasto_id": "dre",
    "dre_group_id": "dre",
}


def catalogo_do_numera(sessao: SessaoNumera) -> Dict[str, Any]:
    props: Dict[str, Any] = {}
    for url in ("/transactions", "/conciliador?card=todos&per_page=200"):
        try:
            props = sessao.props(url)
            if (props.get("report") or {}).get("categories"):
                break
        except Exception:
            continue
    rep = props.get("report") or {}
    catalogo: Dict[str, Any] = {}
    for simb, chave in (("cat", "categories"), ("con", "contacts"), ("cen", "costCenters"),
                        ("pm", "paymentMethods"), ("dre", "dreGroups")):
        itens = [i for i in (rep.get(chave) or []) if isinstance(i, dict)]
        catalogo[simb] = {str(i["id"]): i.get("name") for i in itens}
    catalogo["cat_dre"] = {
        str(i["id"]): i.get("dre_group_id") for i in (rep.get("categories") or []) if isinstance(i, dict)
    }
    return catalogo


def construir_mapa(
    sessao: SessaoNumera,
    regras: List[Dict[str, Any]],
    periods: Iterable[str],
    *,
    per_page: int = 200,
    min_votos: int = 1,
) -> Dict[str, Any]:
    votos: Dict[str, Dict[str, Counter]] = {
        "cat": {}, "con": {}, "cen": {}, "pm": {}, "dre": {}
    }
    vistos = 0
    casados = 0

    for period in periods:
        for transacao in sessao.listar_transacoes({"period": period, "per_page": per_page}):
            vistos += 1
            if not transacao.get("category_id"):
                continue
            regra = match_regra(transacao.get("description") or "", regras)
            if not regra:
                continue
            casados += 1
            for campo, valor in CAMPOS.items():
                novo = transacao.get(valor)
                if not novo:
                    continue
                set_antigo = (regra.get("set") or {})
                # descobre o ID antigo correspondente ao campo
                antigo = None
                for chave_set, simb in SET_PARA_SIMBOLO.items():
                    if simb != campo:
                        continue
                    v = set_antigo.get(chave_set)
                    if v not in (None, ""):
                        antigo = str(v).replace(".0", "").strip()
                        break
                if not antigo:
                    continue
                votos[campo].setdefault(antigo, Counter())[novo] += 1

    mapa: Dict[str, Any] = {k: {} for k in CAMPOS}
    for campo, por_antigo in votos.items():
        for antigo, contador in por_antigo.items():
            melhor, n = contador.most_common(1)[0]
            total = sum(contador.values())
            if n < min_votos:
                continue
            mapa[campo][antigo] = {
                "id": melhor,
                "votos": n,
                "total": total,
                "confianca": round(n / total, 3) if total else 0.0,
            }
    mapa["meta"] = {"transacoes_lidas": vistos, "transacoes_casadas": casados}
    return mapa


def salvar_mapa(mapa: Dict[str, Any], caminho: str | Path) -> Path:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(mapa, f, ensure_ascii=False, indent=2)
    return caminho


def carregar_mapa(caminho: str | Path) -> Dict[str, Any]:
    caminho = Path(caminho)
    if not caminho.exists():
        return {}
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def resolver_set(
    set_antigo: Dict[str, Any],
    mapa: Dict[str, Any],
    catalogo: Optional[Dict[str, Any]] = None,
) -> Dict[str, Optional[int]]:
    """Converte o ``set`` de uma regra antiga para IDs do Numera."""
    catalogo = catalogo or {}

    def novo_valor(chave_set_old: str, chave_set_new: str, simb: str) -> Optional[int]:
        valor = set_antigo.get(chave_set_old)
        if valor in (None, ""):
            valor = set_antigo.get(chave_set_new)
        if valor in (None, ""):
            return None
        texto = str(valor).replace(".0", "").strip()
        # 1) ja e um ID novo valido?
        existentes = catalogo.get(simb)
        if existentes and texto in existentes:
            return int(texto)
        # 2) aplica o de/para
        entrada = (mapa.get(simb) or {}).get(texto)
        if entrada:
            return int(entrada["id"])
        return int(texto) if texto.isdigit() else None

    category_id = novo_valor("categoria_id", "category_id", "cat")
    dre = None
    cat_dre = catalogo.get("cat_dre") or {}
    if category_id is not None and str(category_id) in cat_dre:
        dre = cat_dre[str(category_id)]
    if dre is None:
        dre = novo_valor("tipo_id", "dre_group_id", "dre")

    return {
        "category_id": category_id,
        "dre_group_id": dre,
        "contact_id": novo_valor("fornecedor_id", "contact_id", "con"),
        "payment_method_id": novo_valor("forma_pagamento", "payment_method_id", "pm"),
        "cost_center_id": novo_valor("centro_id", "cost_center_id", "cen"),
    }
