import os
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional

import yaml

from engine_regras.normalizacao import (
    e_token_especifico,
    limpar_descricao_para_exibicao,
    normalizar_texto,
    stem_token,
    tokens_texto,
    tokens_texto_stems,
)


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


@lru_cache(maxsize=4096)
def _normalizar_tokens_regra(tokens: tuple[str, ...]) -> tuple[str, ...]:
    saida: List[str] = []
    vistos = set()
    for token in tokens:
        nt = normalizar_texto(token)
        if not nt or nt in vistos or nt.isdigit():
            continue
        vistos.add(nt)
        saida.append(nt)
    return tuple(saida)


def _tokens_normalizados_regra(regra: Dict[str, Any]) -> List[str]:
    """Tokens normalizados e sem duplicatas do when_all (números são ignorados)."""
    return list(_normalizar_tokens_regra(tuple(str(token) for token in (regra.get("when_all") or []))))


def _token_presente(token: str, texto_normalizado: str, texto_stems: set, texto_tokens: set) -> bool:
    """
    Token de regra casa de forma exata (com normalização leve de plural).
    Tokens longos (4+ letras) também casam por prefixo, cobrindo abreviações
    (SERV -> SERVICO, PARC -> PARCIAL) sem abrir espaço para tokens curtos
    (GT não casa em STG). Representações com espaço/hífen (CNPJ) valem substring.
    """
    if " " in token or "-" in token:
        return token in texto_normalizado
    st = stem_token(token)
    if st in texto_stems:
        return True
    if len(token) >= 4:
        return any(st in tt for tt in texto_tokens)
    return False


def _somente_digitos(valor: Any) -> str:
    return re.sub(r"\D", "", str(valor or ""))


def _documentos_da_regra(regra: Dict[str, Any]) -> set:
    """Documentos (CNPJ/CPF) explicitamente associados à regra, só dígitos."""
    cadastrados = regra.get("documentos") or regra.get("cnpjs") or []
    if isinstance(cadastrados, (str, int)):
        cadastrados = [cadastrados]
    saida = set()
    for valor in cadastrados:
        digitos = _somente_digitos(valor)
        if digitos:
            saida.add(digitos)
    return saida


def match_regra(detalhes: str, regras: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not detalhes or not regras:
        return None

    texto_base = limpar_descricao_para_exibicao(detalhes) or str(detalhes or "").strip()
    texto = normalizar_texto(texto_base)
    texto_stems = tokens_texto_stems(texto_base)
    texto_tokens = tokens_texto(texto_base)
    texto_digitos = _somente_digitos(detalhes)

    melhor = None
    melhor_score = -1

    for regra in regras:
        tokens = _tokens_normalizados_regra(regra)
        documentos_regra = _documentos_da_regra(regra)
        if not tokens and not documentos_regra:
            continue

        tokens_ok = bool(tokens) and not any(
            not _token_presente(token, texto, texto_stems, texto_tokens)
            for token in tokens
        )
        # PIX sem descrição do fornecedor: o OFX traz apenas o CNPJ pago.
        doc_ok = bool(documentos_regra) and any(
            doc in texto_digitos for doc in documentos_regra
        )
        if not tokens_ok and not doc_ok:
            continue

        stats = regra.get("stats") or {}
        n = int(float(stats.get("n", 0))) if stats.get("n", 0) else 0

        score = 0
        if tokens_ok:
            contexto = " ".join(
                str(regra.get(campo) or "").strip()
                for campo in ("exemplo_detalhes", "description", "descricao")
                if str(regra.get(campo) or "").strip()
            )
            contexto_tokens = tokens_texto(contexto) if contexto else set()

            # Prioridade: tokens que identificam fornecedor/pessoa vencem tokens
            # genéricos (PECAS, LAVA, JATO...). Empate: mais tokens, depois contexto.
            especificos = sum(1 for token in tokens if e_token_especifico(token))
            score += especificos * 1_000_000
            score += len(tokens) * 1_000
            score += len(contexto_tokens & texto_tokens) * 100
            score += n
        if doc_ok:
            # Documento (CNPJ/CPF) é o sinal mais definitivo: vence token de nome.
            score += 9_000_000 + n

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
