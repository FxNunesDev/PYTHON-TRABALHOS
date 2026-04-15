import os
from typing import Any, Dict, List, Optional

import yaml

from engine_regras.normalizacao import normalizar_texto


def carregar_yaml_regras(path: str) -> List[Dict[str, Any]]:
    if not path or not os.path.exists(path):
        return []

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    regras = data.get("rules") or []
    saida: List[Dict[str, Any]] = []

    for i, regra in enumerate(regras, start=1):
        if not isinstance(regra, dict):
            continue

        item = dict(regra)
        item.setdefault("id", f"R{i:03d}")

        when_all = item.get("when_all") or []
        item["when_all"] = [str(x).strip() for x in when_all if str(x).strip()]

        set_data = item.get("set") or {}
        item["set"] = {
            str(k): str(v).replace(".0", "").strip()
            for k, v in set_data.items()
            if v is not None and str(v).strip()
        }

        saida.append(item)

    def peso(regra: Dict[str, Any]) -> tuple:
        stats = regra.get("stats") or {}
        n = int(float(stats.get("n", 0))) if stats.get("n", 0) else 0
        return (len(regra.get("when_all", [])), n)

    saida.sort(key=peso, reverse=True)
    return saida


def match_regra(detalhes: str, regras: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not detalhes or not regras:
        return None

    texto = normalizar_texto(detalhes)

    melhor = None
    melhor_score = -1

    for regra in regras:
        tokens = regra.get("when_all") or []
        if not tokens:
            continue

        ok = True
        for token in tokens:
            nt = normalizar_texto(token)
            if nt not in texto:
                ok = False
                break

        if not ok:
            continue

        stats = regra.get("stats") or {}
        n = int(float(stats.get("n", 0))) if stats.get("n", 0) else 0
        score = len(tokens) * 100000 + n

        if score > melhor_score:
            melhor = regra
            melhor_score = score

    return melhor


def build_valores_por_regra(detalhes: str, regras: List[Dict[str, Any]]) -> Dict[str, str]:
    base = {
        "rule_id": "",
        "tipo_id": "",
        "categoria_id": "",
        "fornecedor_id": "",
        "centro_id": "",
        "forma_pagamento": "",
    }

    regra = match_regra(detalhes, regras)
    if not regra:
        return base

    set_data = regra.get("set") or {}

    base["rule_id"] = str(regra.get("id", "")).strip()
    base["tipo_id"] = str(set_data.get("tipo_id", "")).strip()
    base["categoria_id"] = str(set_data.get("categoria_id", "")).strip()
    base["fornecedor_id"] = str(set_data.get("fornecedor_id", "")).strip()
    base["centro_id"] = str(set_data.get("centro_id", "")).strip()
    base["forma_pagamento"] = str(set_data.get("forma_pagamento", "")).strip()

    return base