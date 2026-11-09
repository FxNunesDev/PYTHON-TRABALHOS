# -*- coding: utf-8 -*-
"""Calendario financeiro (dias uteis) para sincronizar lotes OFX.

Regra do fluxo financeiro: **segunda a sexta sao dias uteis**; sabado e domingo
nao sao. Feriados podem ser cadastrados em ``FERIADOS`` (opcional).

Uso principal: ao ler o OFX de uma segunda (geralmente processado na terca), o
lote cobre na verdade o **fim de semana** (sabado/domingo) + a segunda. Este
modulo diz quais dias nao uteis existem entre o ultimo dia util e o lote.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Iterable, List, Optional, Set

# Feriados (opcional). Ex.: {date(2026, 10, 12)}
FERIADOS: Set[date] = set()


def _feriados(feriados: Optional[Iterable[date]]) -> Set[date]:
    return set(feriados) if feriados is not None else set(FERIADOS)


def e_dia_util(dia: date, feriados: Optional[Iterable[date]] = None) -> bool:
    """Segunda a sexta (e fora dos feriados) = dia util."""
    return dia.weekday() < 5 and dia not in _feriados(feriados)


def ultimo_dia_util_antes(dia: date, feriados: Optional[Iterable[date]] = None) -> Optional[date]:
    """Ultimo dia util imediatamente antes de ``dia``."""
    atual = dia - timedelta(days=1)
    limite = dia - timedelta(days=40)
    while atual >= limite:
        if e_dia_util(atual, feriados):
            return atual
        atual -= timedelta(days=1)
    return None


def dias_nao_uteis_entre(
    inicio: date, fim: date, feriados: Optional[Iterable[date]] = None
) -> List[date]:
    """Dias nao uteis no intervalo aberto (inicio, fim)."""
    saida: List[date] = []
    atual = inicio + timedelta(days=1)
    while atual < fim:
        if not e_dia_util(atual, feriados):
            saida.append(atual)
        atual += timedelta(days=1)
    return saida


def tem_fim_de_semana_antes(dia: date, feriados: Optional[Iterable[date]] = None) -> bool:
    """True quando o lote cobre/esta apos um fim de semana/feriado.

    - Se o proprio ``dia`` ja e nao-util (sabado/domingo/feriado) -> True.
    - Se ``dia`` e util, True quando ha dias nao uteis desde o ultimo util.
    """
    if not e_dia_util(dia, feriados):
        return True
    anterior = ultimo_dia_util_antes(dia, feriados)
    if anterior is None:
        return False
    return (dia - anterior).days > 1


def fim_de_semana_antes(dia: date, feriados: Optional[Iterable[date]] = None) -> List[date]:
    """Dias nao uteis que compoem o fim de semana/periodo do lote."""
    if not e_dia_util(dia, feriados):
        # O proprio dia ja e nao-util: inclui a sequencia nao-util ate ele.
        anterior = ultimo_dia_util_antes(dia, feriados)
        if anterior is None:
            return [dia]
        return dias_nao_uteis_entre(anterior, dia, feriados) or [dia]
    anterior = ultimo_dia_util_antes(dia, feriados)
    if anterior is None:
        return []
    return dias_nao_uteis_entre(anterior, dia, feriados)


def parse_data(valor) -> Optional[date]:
    """Aceita DD-MM-YYYY/DD/MM/YYYY, YYYY-MM-DD, YYYYMMDD e ISO."""
    texto = str(valor or "").strip()
    if not texto:
        return None

    # DD-MM-YYYY ou DD/MM/YYYY
    m = re.match(r"^(\d{2})[-/](\d{2})[-/](\d{4})", texto)
    if m:
        dia, mes, ano = (int(x) for x in m.groups())
        try:
            return date(ano, mes, dia)
        except ValueError:
            return None

    # DD-MM-YY ou DD/MM/YY
    m = re.match(r"^(\d{2})[-/](\d{2})[-/](\d{2})$", texto)
    if m:
        dia, mes, ano = (int(x) for x in m.groups())
        try:
            return date(2000 + ano, mes, dia)
        except ValueError:
            return None

    # YYYY-MM-DD ou YYYY/MM/DD
    m = re.match(r"^(\d{4})[-/](\d{2})[-/](\d{2})", texto)
    if m:
        ano, mes, dia = (int(x) for x in m.groups())
        try:
            return date(ano, mes, dia)
        except ValueError:
            return None

    # YYYYMMDD...
    if len(texto) >= 8 and texto[:8].isdigit():
        try:
            return date(int(texto[0:4]), int(texto[4:6]), int(texto[6:8]))
        except ValueError:
            return None

    try:
        return datetime.fromisoformat(texto.replace("Z", "+00:00")).date()
    except ValueError:
        return None
