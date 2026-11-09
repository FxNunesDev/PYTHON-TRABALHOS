# -*- coding: utf-8 -*-
"""Arquiva regras de salario de ex-colaboradores.

Le a lista de regras sem colaborador atual (03_Saidas/regras_salario_sem_colaborador.csv),
remove esses blocos de Regras/regras_auto.yaml e Regras/regras_aprendidas_auto.yaml e
salva tudo em Regras/_arquivadas/regras_salario_arquivadas_<ts>.yaml.

- Faz backup dos YAMLs antes de gravar.
- Casa por (id, when_all) para nao remover regra errada.
- Nao altera regras_aprendidas_numera.yaml.

Uso:
    python scripts/arquivar_regras_orfa_salario.py --dry-run
    python scripts/arquivar_regras_orfa_salario.py
"""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PASTA_REGRAS = PROJECT_ROOT / "Regras"
ORFAS_CSV = PROJECT_ROOT / "03_Saidas" / "regras_salario_sem_colaborador.csv"
PASTA_ARQUIVO = PASTA_REGRAS / "_arquivadas"

YAMLS = ["regras_auto.yaml", "regras_aprendidas_auto.yaml"]
RE_ID = re.compile(r"^\s*- id:\s*(\S+)")


def carregar_orfaos() -> Set[Tuple[str, Tuple[str, ...]]]:
    orfaos: Set[Tuple[str, Tuple[str, ...]]] = set()
    with open(ORFAS_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            rid = str(row.get("Regra") or "").strip()
            toks = tuple(t.strip() for t in str(row.get("Tokens") or "").split(",") if t.strip())
            if rid:
                orfaos.add((rid, toks))
    return orfaos


def blocos(linhas: List[str]) -> List[Tuple[int, int]]:
    inicios = [i for i, l in enumerate(linhas) if RE_ID.match(l)]
    faixas = []
    for bi, start in enumerate(inicios):
        fim = inicios[bi + 1] if bi + 1 < len(inicios) else len(linhas)
        faixas.append((start, fim))
    return faixas


def ler_id_tokens(bloco: List[str]) -> Tuple[str, Tuple[str, ...]]:
    rid = ""
    toks: List[str] = []
    dentro = False
    for l in bloco:
        if not rid:
            m = RE_ID.match(l)
            if m:
                rid = m.group(1)
        if l.strip() == "when_all:":
            dentro = True
            continue
        if dentro:
            m = re.match(r"^\s*-\s+(\S.*)$", l)
            if m:
                toks.append(m.group(1).strip())
            elif l.strip() and not l.strip().startswith("#"):
                dentro = False
    return rid, tuple(toks)


def processar(caminho: Path, orfaos: Set[Tuple[str, Tuple[str, ...]]], extra_ids: Set[str], dry: bool):
    linhas = caminho.read_text(encoding="utf-8").split("\n")
    faixas = blocos(linhas)
    remover: List[Tuple[str, Tuple[str, ...]]] = []
    manter_linhas: List[str] = []
    # preserva o preambulo antes da primeira regra
    if faixas:
        manter_linhas.extend(linhas[:faixas[0][0]])
    else:
        manter_linhas.extend(linhas)
    arquivados: List[str] = []
    for start, fim in faixas:
        bloco = linhas[start:fim]
        rid, toks = ler_id_tokens(bloco)
        if (rid, toks) in orfaos or rid in extra_ids:
            remover.append((rid, toks))
            arquivados.extend(bloco)
        else:
            manter_linhas.extend(bloco)
    if not dry:
        caminho.write_text("\n".join(manter_linhas), encoding="utf-8")
    return remover, arquivados


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ids", help="ids extras para arquivar, separados por virgula")
    args = ap.parse_args()

    orfaos = carregar_orfaos()
    extra_ids = {i.strip() for i in (args.ids or "").split(",") if i.strip()}
    print("Regras orfas na lista:", len(orfaos), "| ids extras:", sorted(extra_ids))

    if not args.dry_run:
        destino = PASTA_REGRAS / ("_backup_salarios_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
        destino.mkdir(parents=True, exist_ok=True)
        for nome in YAMLS:
            origem = PASTA_REGRAS / nome
            if origem.exists():
                shutil.copy2(origem, destino / nome)
        print("Backup em:", destino)

    total_arquivado: List[str] = []
    for nome in YAMLS:
        remover, arquivados = processar(PASTA_REGRAS / nome, orfaos, extra_ids, args.dry_run)
        total_arquivado.extend(arquivados)
        print("\n[%s] %d regra(s) removida(s)" % (nome, len(remover)))
        for rid, toks in remover:
            print("   - %-30s %s" % (rid, ",".join(toks)))

    if total_arquivado and not args.dry_run:
        PASTA_ARQUIVO.mkdir(parents=True, exist_ok=True)
        saida = PASTA_ARQUIVO / ("regras_salario_arquivadas_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".yaml")
        cabecalho = "# Regras de salario de ex-colaboradores arquivadas em %s\nrules:\n" % datetime.now().isoformat(timespec="seconds")
        saida.write_text(cabecalho + "\n".join(total_arquivado) + "\n", encoding="utf-8")
        print("\nArquivo:", saida)
    print("\nTotal de blocos arquivados:", len(total_arquivado))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
