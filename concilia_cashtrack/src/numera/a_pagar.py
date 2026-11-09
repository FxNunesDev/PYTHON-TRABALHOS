# -*- coding: utf-8 -*-
"""Casamento de titulos "A pagar" (previstos) com os lancamentos do OFX.

Le o card ``a_pagar`` do conciliador, que ja traz para cada linha do OFX os
titulos candidatos (``compromisso.candidatos``) e confirma o casamento quando:

    - o valor/delta bate (``delta`` == 0), e
    - o NOME bate (tokens especificos em comum entre a descricao do OFX e a do
      titulo) -> evita casar "DOUGLAS ADIANTAMENTO" com "ENERGIA PATIO XODO".

O casamento efetivo e feito por ``POST /conciliador/baixar``.

Este modulo e a fonte unica da logica: o CLI
(``scripts/conciliar_a_pagar_numera.py``) e o fluxo principal
(``src/cashtrack/conciliar_ofx_numera.py``) usam as mesmas funcoes.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from engine_regras.normalizacao import (
    e_token_especifico,
    limpar_descricao_para_exibicao,
    normalizar_texto,
)
from src.numera.importar_ofx import desembrulhar

ROTA_BAIXAR = "/conciliador/baixar"


# Termos que descrevem o "tipo" do titulo (acordo/parcela), nao a pessoa/
# fornecedor. Nao servem para decidir o casamento (senao todo ACORDO casaria
# com todo ACORDO).
_GENERICOS_TITULO = {"ACORDO", "TRAB", "TRABALHISTA", "PARC", "PARCELA", "PARCELADO"}


def _tokens_especificos(texto: str) -> set:
    limpo = limpar_descricao_para_exibicao(texto) or texto or ""
    return {
        t
        for t in normalizar_texto(limpo).split()
        if e_token_especifico(t) and t not in _GENERICOS_TITULO
    }


def _achar_apagar(props: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(props.get("apagar"), dict):
        return props["apagar"]
    return {}


def escolher_candidato(ofx: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    comp = ofx.get("compromisso") or {}
    candidatos = comp.get("candidatos") or []
    if not candidatos:
        return None
    tokens_fato = _tokens_especificos(ofx.get("desc") or "")
    pontuados = []
    for c in candidatos:
        try:
            delta = abs(float(str(c.get("delta") or 0)))
        except (TypeError, ValueError):
            delta = 999
        tokens_tit = _tokens_especificos(c.get("descricao") or "")
        score = len(tokens_fato & tokens_tit)
        if delta <= 0.005 and score > 0:
            pontuados.append((score, c))
    if not pontuados:
        return None
    pontuados.sort(key=lambda x: x[0], reverse=True)
    if len(pontuados) > 1 and pontuados[0][0] == pontuados[1][0]:
        return None  # empate de nome: nao arrisca
    return pontuados[0][1]


def listar_propostas(
    sessao: Any,
    periodos: Optional[List[str]] = None,
    *,
    per_page: int = 200,
    diag: Any = None,
) -> List[Dict[str, Any]]:
    """Retorna os casamentos propostos (somente leitura, nao grava nada)."""
    propostas: List[Dict[str, Any]] = []
    vistos = set()
    for periodo in periodos or []:
        props = sessao.props(
            f"/conciliador?card=a_pagar&per_page={per_page}&period={periodo}"
        )
        apagar = _achar_apagar(props)
        for o in apagar.get("ofx") or []:
            if not isinstance(o, dict):
                continue
            tx_id = o.get("tx_id")
            if tx_id in vistos:
                continue
            cand = escolher_candidato(o)
            if not cand:
                continue
            vistos.add(tx_id)
            propostas.append({"ofx": o, "cand": cand, "periodo": periodo})
    if diag is not None:
        diag.evento("a_pagar_propostas", periodos=periodos, qtd=len(propostas))
    return propostas


def aplicar(
    sessao: Any,
    propostas: List[Dict[str, Any]],
    *,
    fechar_restante: bool = False,
) -> Dict[str, Any]:
    """Conclui a baixa dos casamentos propostos via ``/conciliador/baixar``."""
    if not propostas:
        return {"pairs": 0, "resposta": None}
    pairs = []
    for p in propostas:
        pairs.append(
            {
                "ofx_ids": [int(p["ofx"]["tx_id"])],
                "previstos": [
                    {
                        "id": int(p["cand"]["previsto_id"]),
                        "close_remainder": bool(fechar_restante),
                    }
                ],
            }
        )
    resp = desembrulhar(sessao.post_json(ROTA_BAIXAR, {"pairs": pairs}))
    return {"pairs": len(pairs), "resposta": resp}
