# -*- coding: utf-8 -*-
"""Corrige as regras de salario para apontarem o ``contact_id`` do colaborador.

Migra ``fornecedor_id`` (contato tipo fornecedor) -> ``contact_id`` (contato
tipo colaborador) nas regras de categoria 128352/SALARIOS, usando o de/para
derivado de 03_Saidas/auditoria_salarios.csv.

- Faz backup dos YAMLs antes de gravar.
- Nao altera regras de ex-funcionarios (sem colaborador atual).
- Nao altera o FELIPE MECANICO (fornecedor 12322), que e outra pessoa.

Uso:
    python scripts/corrigir_contact_salarios.py            # aplica
    python scripts/corrigir_contact_salarios.py --dry-run  # so mostra
"""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PASTA_REGRAS = PROJECT_ROOT / "Regras"
AUDIT_CSV = PROJECT_ROOT / "03_Saidas" / "auditoria_salarios.csv"

YAMLS = ["regras_auto.yaml", "regras_aprendidas_auto.yaml"]
EXCLUIR_FORNECEDORES = {"12322"}  # FELIPE MECANICO (nao e colaborador)

RE_CAT = re.compile(r"^\s*categoria_id:\s*'?\"?([0-9]+)")
RE_FORN = re.compile(r"^(\s*)fornecedor_id:\s*'?\"?([0-9]+)")
RE_ID = re.compile(r"^\s*- id:\s*(\S+)")


def carregar_mapa_auditoria() -> Dict[str, int]:
    mapa: Dict[str, int] = {}
    conflitos = []
    with open(AUDIT_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            colab = str(row.get("Colaborador_id") or "").strip()
            if not colab.isdigit():
                continue
            for fo in (row.get("Fornecedor_old") or "").split(","):
                fo = fo.strip()
                if not fo or fo in EXCLUIR_FORNECEDORES:
                    continue
                if fo in mapa and mapa[fo] != int(colab):
                    conflitos.append((fo, mapa[fo], int(colab)))
                mapa[fo] = int(colab)
    if conflitos:
        print("!! conflitos de fornecedor_old -> colaborador:", conflitos)
    return mapa


def processar(caminho: Path, mapa: Dict[str, int], dry: bool) -> List[str]:
    linhas = caminho.read_text(encoding="utf-8").split("\n")
    inicios = [i for i, l in enumerate(linhas) if l.startswith("- id:")]
    mudancas = []
    for bi, start in enumerate(inicios):
        fim = inicios[bi + 1] if bi + 1 < len(inicios) else len(linhas)
        cat = None
        forn = None
        idx_forn = None
        indent = ""
        rid = ""
        for j in range(start, fim):
            l = linhas[j]
            if not rid:
                m = RE_ID.match(l)
                if m:
                    rid = m.group(1)
            mc = RE_CAT.match(l)
            if mc:
                cat = mc.group(1)
            mf = RE_FORN.match(l)
            if mf:
                indent, forn = mf.group(1), mf.group(2)
                idx_forn = j
        if cat == "128352" and forn in mapa and idx_forn is not None:
            novo = mapa[forn]
            linhas[idx_forn] = "%scontact_id: %d" % (indent, novo)
            mudancas.append("%s: fornecedor_id %s -> contact_id %d" % (rid, forn, novo))
    if mudancas and not dry:
        caminho.write_text("\n".join(linhas), encoding="utf-8")
    return mudancas


def corrigir_numera(dry: bool) -> List[str]:
    caminho = PASTA_REGRAS / "regras_aprendidas_numera.yaml"
    if not caminho.exists():
        return []
    linhas = caminho.read_text(encoding="utf-8").split("\n")
    inicios = [i for i, l in enumerate(linhas) if re.match(r"^\s*- id:", l)]
    mudancas = []
    for bi, start in enumerate(inicios):
        fim = inicios[bi + 1] if bi + 1 < len(inicios) else len(linhas)
        bloco = "\n".join(linhas[start:fim])
        if "NUM_LEANDRO_ADIANTAMENTO" not in bloco:
            continue
        for j in range(start, fim):
            if re.match(r"^\s*contact_id:", linhas[j]):
                linhas[j] = re.sub(r"(contact_id:)\s*[0-9]+", r"\1 123452", linhas[j])
                mudancas.append("NUM_LEANDRO_ADIANTAMENTO: contact_id -> 123452")
    if mudancas and not dry:
        caminho.write_text("\n".join(linhas), encoding="utf-8")
    return mudancas


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    mapa = carregar_mapa_auditoria()
    print("Mapa fornecedor_old -> colaborador:", len(mapa), "entradas")

    if not args.dry_run:
        destino = PASTA_REGRAS / ("_backup_salarios_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
        destino.mkdir(parents=True, exist_ok=True)
        for nome in YAMLS + ["regras_aprendidas_numera.yaml"]:
            origem = PASTA_REGRAS / nome
            if origem.exists():
                shutil.copy2(origem, destino / nome)
        print("Backup em:", destino)

    total = 0
    for nome in YAMLS:
        mudancas = processar(PASTA_REGRAS / nome, mapa, args.dry_run)
        total += len(mudancas)
        print("\n[%s] %d alteracao(oes)" % (nome, len(mudancas)))
        for m in mudancas:
            print("   -", m)
    mudancas = corrigir_numera(args.dry_run)
    total += len(mudancas)
    for m in mudancas:
        print("   -", m)
    print("\nTOTAL de regras corrigidas:", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
