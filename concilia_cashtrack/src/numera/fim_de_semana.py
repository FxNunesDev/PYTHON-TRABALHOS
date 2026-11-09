# -*- coding: utf-8 -*-
"""Retirada de socios de fim de semana.

No fluxo financeiro (seg-sex), o banco acumula o fim de semana e posta tudo no
1o dia util seguinte (ex.: sabado/domingo caem na segunda). Como o OFX nao tem a
data real do fim de semana, usamos o calendario financeiro para confirmar que o
lote e pos-fim-de-semana e tratamos como RETIRADA SOCIOS as linhas que:

    - sobraram SEM REGRA na classificacao (nao casaram nenhuma regra/alias), e
    - estao "SEM DADOS" (descricao so com PIX + CPF/CNPJ, sem nome/tipo de gasto).

A renomeacao do detalhes para "RETIRADA SOCIOS" faz a regra ``R113`` classificar
(Pessoal / PRO-LABORE / GUSTAVO AMANCIO / centro PRO LABORE).
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.numera.corrigir_texto import limpar_texto_movimentacao

DESCRICAO_RETIRADA = "RETIRADA SOCIOS"


def e_sem_dados(descricao: str) -> bool:
    """True quando a descricao nao tem texto util (só PIX + documento/marcador)."""
    limpo = limpar_texto_movimentacao(descricao or "")
    return not any(ch.isalpha() for ch in limpo)


def selecionar_candidatos(sem_regra: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Dos itens sem regra, separa os 'sem dados' (candidatos a RETIRADA SOCIOS)."""
    return [item for item in sem_regra if e_sem_dados(item.get("desc") or "")]
