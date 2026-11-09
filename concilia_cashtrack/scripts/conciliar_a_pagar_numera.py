# -*- coding: utf-8 -*-
"""Casamento de titulos "A pagar" (previstos) com os lancamentos do OFX.

Le o card ``a_pagar`` do conciliador, que ja traz para cada linha do OFX os
titulos candidatos (``compromisso.candidatos``) e confirma o casamento quando:

    - o valor/delta bate (``delta`` == 0), e
    - o NOME bate (tokens especificos em comum entre a descricao do OFX e a do
      titulo) -> evita casar "DOUGLAS ADIANTAMENTO" com "ENERGIA PATIO XODO".

Por padrao apenas gera o relatorio. So grava no Numera com ``--aplicar``, e o
casamento efetivo e feito por ``POST /conciliador/baixar``.

Uso:
    python scripts/conciliar_a_pagar_numera.py --periodo 2026-09
    python scripts/conciliar_a_pagar_numera.py --periodo 2026-09 --aplicar
    python scripts/conciliar_a_pagar_numera.py --periodo 2026-09 --aplicar --tx 2172587
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.numera import a_pagar  # noqa: E402
from src.numera.sessao_numera import SessaoNumera  # noqa: E402

PASTA_SAIDA = PROJECT_ROOT / "03_Saidas"


def main() -> int:
    ap = argparse.ArgumentParser(description="Casamento A pagar x OFX no Numera")
    ap.add_argument("--periodo", default=datetime.now().strftime("%Y-%m"), help="YYYY-MM")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--tx", type=int, help="Aplicar somente este tx_id (teste)")
    ap.add_argument("--fechar-restante", action="store_true", help="close_remainder=true")
    ap.add_argument("--mostrar-navegador", action="store_true")
    args = ap.parse_args()

    sessao = SessaoNumera(headless=not args.mostrar_navegador)
    sessao.abrir()
    try:
        props = sessao.props(f"/conciliador?card=a_pagar&per_page=200&period={args.periodo}")
        apagar = a_pagar._achar_apagar(props)
        ofx_itens = [o for o in (apagar.get("ofx") or []) if isinstance(o, dict)]
        print("Periodo %s | linhas OFX 'a pagar': %d | titulos: %d" % (
            args.periodo, apagar.get("ofxTotal"), apagar.get("payTotal")))

        propostas: List[Dict[str, Any]] = []
        sem_candidato = 0
        ambiguos = 0
        for o in ofx_itens:
            if args.tx and o.get("tx_id") != args.tx:
                continue
            cand = a_pagar.escolher_candidato(o)
            if not cand:
                if (o.get("compromisso") or {}).get("candidatos"):
                    ambiguos += 1
                else:
                    sem_candidato += 1
                continue
            propostas.append({"ofx": o, "cand": cand})

        PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_saida = PASTA_SAIDA / ("casamento_a_pagar_" + ts + ".csv")
        with open(csv_saida, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["tx_id", "descricao_ofx", "valor", "previsto_id", "titulo", "vencimento",
                        "valor_titulo", "prova"])
            for p in propostas:
                o, c = p["ofx"], p["cand"]
                w.writerow([o.get("tx_id"), (o.get("desc") or "")[:70], o.get("v"),
                            c.get("previsto_id"), c.get("descricao"), c.get("due_date"),
                            c.get("valor"), c.get("prova")])

        print("Casamentos propostos:", len(propostas))
        print("Sem candidato:", sem_candidato, "| ambiguos (nao casados):", ambiguos)
        print("Relatorio:", csv_saida)
        for p in propostas:
            o, c = p["ofx"], p["cand"]
            print("   tx %s  %-42s  ->  titulo %s  '%s'  (%s)" % (
                o.get("tx_id"), (o.get("desc") or "")[:42], c.get("previsto_id"),
                c.get("descricao"), c.get("due_date")))

        if args.aplicar and propostas:
            saida = a_pagar.aplicar(sessao, propostas, fechar_restante=args.fechar_restante)
            print("POST /conciliador/baixar ->", saida["resposta"])
            print("Total casado:", saida["pairs"])
        elif not args.aplicar:
            print("(dry-run) Use --aplicar para concluir a baixa no Numera.")
    finally:
        sessao.fechar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
